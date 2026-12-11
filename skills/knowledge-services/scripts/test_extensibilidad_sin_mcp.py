"""T-25: un adaptador de ficheros recorre las entradas genéricas de la memoria."""

import importlib.machinery
import importlib.util
import io
import json
import re
import shutil
import socket
import sys
from pathlib import Path

import pytest


SCRIPTS = Path(__file__).resolve().parent
ROOT = SCRIPTS.parents[2]
BACKENDS = SCRIPTS.parent / "backends"
ADAPTADORES = SCRIPTS / "fixtures" / "memoria_local_backend"
TIPO = "memoria-local"
DESTINO = "archivo"
ID = "fixture.DECISION.reintentos"
RESUMEN = "La sesión midió los reintentos"


def cargar(ruta):
    spec = importlib.util.spec_from_file_location(f"t25_{ruta.stem}", ruta)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def escribir(ruta, texto):
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(texto, encoding="utf-8")
    return ruta


@pytest.fixture(autouse=True)
def sin_red(monkeypatch):
    def bloquear(*args, **kwargs):
        raise AssertionError("El adaptador de ficheros intentó acceder a la red")

    monkeypatch.setattr(socket, "getaddrinfo", bloquear)
    monkeypatch.setattr(socket.socket, "connect", bloquear)
    monkeypatch.setattr(socket.socket, "connect_ex", bloquear)


@pytest.fixture
def proyecto(tmp_path):
    escribir(tmp_path / ".claude/knowledge-services/taxonomy.json", json.dumps({
        "version": 1,
        "id_prefix": "fixture",
        "categories": [{"key": "DECISION", "folder": "adr", "min_evidence": "observation",
                        "routing": {DESTINO: True}}],
        "backends": {DESTINO: {"type": TIPO, "enabled": True,
                              "config": {"directorio": "almacen", "journal": True, "hitos": True}}},
    }))
    return tmp_path


@pytest.fixture
def adaptadores(tmp_path):
    directorio = tmp_path / "adaptadores"
    directorio.mkdir()
    # El contrato traduce los guiones del type a guiones bajos en el nombre instalable.
    shutil.copyfile(ADAPTADORES / f"{TIPO}.py", directorio / "memoria_local.py")
    return directorio


@pytest.fixture
def ejecutar(proyecto, adaptadores, monkeypatch, capsys):
    def invocar(script, *args, entrada=""):
        with monkeypatch.context() as entorno:
            entorno.setattr(sys, "stdin", io.StringIO(entrada))
            codigo = cargar(SCRIPTS / script).main([
                "--root", str(proyecto), "--backends-dir", str(adaptadores), *args,
            ])
        salida, error = capsys.readouterr()
        return codigo, salida, error

    return invocar


def test_adaptador_carga_sin_cliente_y_declara_el_contrato(adaptadores, monkeypatch):
    cargas = []
    original = importlib.machinery.SourceFileLoader.exec_module

    def observar(loader, modulo):
        cargas.append(Path(loader.path).name.casefold())
        return original(loader, modulo)

    monkeypatch.setattr(importlib.machinery.SourceFileLoader, "exec_module", observar)
    adaptador = cargar(BACKENDS / "__init__.py").cargar_adaptador(TIPO, [adaptadores])
    assert "memoria_local.py" in cargas
    assert not {"mcp-client.py", "mcp_client.py"}.intersection(cargas), cargas
    fuente = (ADAPTADORES / f"{TIPO}.py").read_text(encoding="utf-8")
    assert not re.search(r"mcp[-_]client|kairos", fuente, re.IGNORECASE)
    obligatorias = ("health", "plan", "apply", "verify", "rebuild", "revoke")
    extensiones = ("campos_config", "validar_config", "enviar", "estado_remoto", "capturar")
    faltan = [nombre for nombre in (*obligatorias, *extensiones)
              if not callable(getattr(adaptador, nombre, None))]
    assert not faltan, faltan


def test_backend_config_lista_campos_del_tipo(ejecutar):
    codigo, salida, error = ejecutar("backend-config.py", "--type", TIPO, "--campos")
    assert codigo == 0, error
    campos = json.loads(salida)
    assert any(campo["nombre"] == "directorio" and campo["requerido"] for campo in campos), campos


def test_backend_config_nombra_el_campo_invalido(ejecutar):
    codigo, salida, error = ejecutar("backend-config.py", "--type", TIPO, "--validar", "-",
                                    entrada='{"directorio": 42}')
    assert codigo == 1 and "directorio" in salida + error, (codigo, salida, error)
    codigo, salida, error = ejecutar("backend-config.py", "--type", TIPO, "--validar", "-",
                                    entrada='{"directorio": "almacen"}')
    assert codigo == 0, salida + error


def test_doctor_pinta_las_capacidades_y_sus_remedios(proyecto, adaptadores, monkeypatch):
    doctor = cargar(ROOT / "agent-kits/shared/doctor.py")
    cargador, _ = doctor._cargar_backends_loader(ROOT)
    monkeypatch.setattr(doctor, "_cargar_backends_loader", lambda root: (cargador, adaptadores))

    filas = doctor.bloque_capacidades(str(ROOT), str(proyecto))["lineas"]
    diagnosticos = {fila["que"].partition(" (backend) · ")[2]: (fila["estado"], fila["arreglo"])
                    for fila in filas if " (backend) · " in fila["que"]}
    assert diagnosticos == {
        "publicación": (doctor.AVISO, "crea el directorio de memoria local"),
        "captura": (doctor.AVISO, "habilita la escritura de episodios en el directorio local"),
    }, filas


@pytest.fixture
def llamadas_entrega():
    eventos = []
    perfil_anterior = sys.getprofile()

    def observar(frame, evento, arg):
        if evento != "call":
            return
        codigo = frame.f_code
        if codigo.co_name not in {"drenar", "enviar", "estado_remoto"}:
            return
        fichero = codigo.co_filename.replace("\\", "/").rsplit("/", 1)[-1]
        if fichero == "_delivery.py" and codigo.co_name == "drenar":
            eventos.append("drenar")
        if fichero == "memoria_local.py" and codigo.co_name in {"enviar", "estado_remoto"}:
            eventos.append(codigo.co_name)

    sys.setprofile(observar)
    try:
        yield eventos
    finally:
        sys.setprofile(perfil_anterior)


def test_knowledge_sync_publica_verifica_y_revoca_con_el_motor(proyecto, ejecutar, llamadas_entrega):
    aprobado = escribir(proyecto / "docs/knowledge/approved/adr/reintentos.md",
                        f"---\nid: {ID}\nversion: 1\nestado: aprobado\ncategory: DECISION\n"
                        "evidencia: observation\nfuentes:\n  - observación\n---\n\n"
                        "# Medición de reintentos\n")
    documentos = proyecto / "almacen/documentos.json"

    def sincronizar(*args):
        llamadas_entrega.clear()
        codigo, salida, error = ejecutar("knowledge-sync.py", "--backend", DESTINO, "--json", *args)
        assert codigo == 0, salida + error
        return json.loads(salida)

    def documento():
        assert documentos.is_file(), "El adaptador no escribió la proyección documental"
        return json.loads(documentos.read_text(encoding="utf-8")).get(ID, {})

    sincronizar()
    publicado = documento()
    assert {"drenar", "estado_remoto", "enviar"} <= set(llamadas_entrega), llamadas_entrega
    assert publicado.get("revocado") is False
    assert "Medición de reintentos" in publicado.get("contenido", "")

    informe = sincronizar("--check")
    assert informe["verify"]["ok"] is True and "estado_remoto" in llamadas_entrega, informe
    assert "enviar" not in llamadas_entrega

    aprobado.unlink()
    sincronizar()
    assert {"drenar", "estado_remoto", "enviar"} <= set(llamadas_entrega), llamadas_entrega
    assert documento().get("revocado") is True
    assert sincronizar("--check")["verify"]["ok"] is True


def test_episodic_sync_entrega_journal_e_hito_a_capturar(proyecto, ejecutar):
    escribir(proyecto / "docs/knowledge/journal/sesion-t25.md",
             "---\nfecha: 2026-12-10\nsession_id: sesion-t25\niniciativa: prueba-t25\n"
             f"resumen: {RESUMEN}\n---\n\n# Sesión de prueba\n")
    iniciativa = proyecto / "docs/roadmap/prueba-t25"
    escribir(iniciativa / "tasks.md", "# Tareas\n\n## Fase 1\n\n### T-01 — Medir reintentos\n\n"
             "- **Estado**: completado\n- **Descripción**: Se midieron los reintentos.\n")
    escribir(iniciativa / ".ledger-write/hitos.jsonl", json.dumps({
        "tarea": "T-01", "estado": "completado", "ocurrencia": 1,
        "fecha": "2026-12-10", "runtime": "codex",
    }) + "\n")

    codigo, salida, error = ejecutar("episodic-sync.py", "--backend", DESTINO)
    episodios = proyecto / "almacen/episodios.json"
    assert codigo == 0 and episodios.is_file(), salida + error
    capturados = json.loads(episodios.read_text(encoding="utf-8"))
    assert [(e["session_id"], e["resumen"]) for e in capturados if e["tipo"] == "sesion"] == [
        ("sesion-t25", RESUMEN),
    ]
    assert [e["origen"] for e in capturados if e["tipo"] == "hito"] == ["tarea"]
