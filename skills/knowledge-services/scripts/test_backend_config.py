import io
import json
import re
import runpy
import sys
from pathlib import Path

import pytest


CLI = Path(__file__).with_name("backend-config.py")
ROOT = CLI.resolve().parents[3]
CONTRATO_MINIMO = """
def health(cfg): return {"estado": "off", "detalle": "fixture"}
def plan(entries, cfg): return []
def apply(ops, cfg): return {"ok": True}
def verify(cfg): return {"ok": True, "desfase": []}
def rebuild(entries, cfg): return {"ok": True}
def revoke(knowledge_id, cfg): return {"ok": True}
"""
CAMPOS = [{"nombre": "etiqueta", "tipo": "string", "ayuda": "Nombre visible", "secreto": False}]


@pytest.fixture
def sin_red(monkeypatch):
    intentos = []

    def bloquear(*args, **kwargs):
        intentos.append(True)
        raise AssertionError("la configuración intentó usar la red")

    for acceso in ("socket.getaddrinfo", "socket.gethostbyname", "socket.gethostbyname_ex",
                   "socket.socket.connect", "socket.socket.connect_ex", "socket.socket.sendto"):
        monkeypatch.setattr(acceso, bloquear)
    return intentos


def invocar(monkeypatch, capsys, tipo, *args, cfg=None, directorios=None):
    assert CLI.is_file(), "falta el comando de validación backend-config.py"
    argv = [str(CLI), "--type", tipo, *map(str, args)]
    if directorios is not None:
        argv.extend(("--backends-dir", str(directorios)))
    with monkeypatch.context() as entorno:
        entorno.setattr(sys, "argv", argv)
        entorno.setattr(sys, "stdin", io.StringIO(json.dumps(cfg) if cfg is not None else ""))
        try:
            runpy.run_path(str(CLI), run_name="__main__")
        except SystemExit as error:
            codigo = error.code
        else:
            codigo = 0
    captura = capsys.readouterr()
    return codigo, captura.out, captura.err


@pytest.fixture
def adaptadores(tmp_path):
    directorio = tmp_path / "adaptadores"
    directorio.mkdir()
    (directorio / "solo_contrato.py").write_text(CONTRATO_MINIMO, encoding="utf-8")
    (directorio / "config_local.py").write_text(CONTRATO_MINIMO + f"""
def campos_config():
    return {CAMPOS!r}

def validar_config(cfg, raiz):
    from pathlib import Path
    errores = []
    if cfg.get("etiqueta") != "visible":
        errores.append("etiqueta debe ser visible")
    if not (Path(raiz) / "marcador").is_file():
        errores.append("root no contiene el marcador del proyecto")
    return errores
""", encoding="utf-8")
    return directorio


def test_campos_del_tipo_seleccionado(adaptadores, monkeypatch, capsys, sin_red):
    codigo, salida, error = invocar(monkeypatch, capsys, "config-local", "--campos",
                                   directorios=adaptadores)
    assert codigo == 0, salida + error
    assert '"etiqueta"' in salida and '"Nombre visible"' in salida
    assert not sin_red


@pytest.mark.parametrize("etiqueta,esperado", [("visible", 0), ("incorrecta", 1)])
def test_valida_por_stdin_sin_tocar_taxonomia(adaptadores, tmp_path, monkeypatch, capsys,
                                             sin_red, etiqueta, esperado):
    raiz = tmp_path / "proyecto"
    taxonomia = raiz / ".claude" / "knowledge-services" / "taxonomy.json"
    taxonomia.parent.mkdir(parents=True)
    contenido = b'{"backends": {}}\n'
    taxonomia.write_bytes(contenido)
    (raiz / "marcador").touch()

    codigo, salida, error = invocar(monkeypatch, capsys, "config-local", "--validar", "-",
                                   "--root", raiz, cfg={"etiqueta": etiqueta}, directorios=adaptadores)

    assert codigo == esperado, salida + error
    if esperado == 1:
        assert "etiqueta debe ser visible" in salida + error
    assert taxonomia.read_bytes() == contenido
    assert not sin_red


@pytest.mark.parametrize("root", [".", "hijo/.."])
def test_fix2_entrega_al_adaptador_la_raiz_absoluta_y_resuelta(
        adaptadores, tmp_path, monkeypatch, capsys, sin_red, root):
    (adaptadores / "verifica_raiz.py").write_text(CONTRATO_MINIMO + """
def validar_config(cfg, raiz):
    from pathlib import Path
    if raiz != Path(cfg["raiz_esperada"]):
        return ["raiz debe ser un Path absoluto y resuelto"]
    return []
""", encoding="utf-8")
    raiz = tmp_path / "proyecto"
    (raiz / "hijo").mkdir(parents=True)
    monkeypatch.chdir(raiz)

    codigo, salida, error = invocar(monkeypatch, capsys, "verifica-raiz", "--validar", "-",
                                   "--root", root, cfg={"raiz_esperada": str(raiz.resolve())},
                                   directorios=adaptadores)

    assert codigo == 0, salida + error
    assert not sin_red


@pytest.mark.parametrize("opcion,funcion", [("--campos", "campos_config"),
                                            ("--validar", "validar_config")])
def test_adaptador_anterior_sin_funciones_opcionales(adaptadores, tmp_path, monkeypatch, capsys,
                                                       opcion, funcion):
    argumentos = (opcion,) if opcion == "--campos" else (opcion, "-", "--root", tmp_path)
    _, salida, error = invocar(monkeypatch, capsys, "solo-contrato", *argumentos, cfg={},
                              directorios=adaptadores)
    assert funcion in salida + error
    assert "Traceback" not in salida + error


def test_setup_guia_la_validacion_local_y_remite_a_doctor():
    setup = (ROOT / "commands" / "setup.md").read_text(encoding="utf-8")
    paso = setup.split("\n5-sexies.", 1)[1].split("\n6.", 1)[0]
    assert all(texto in paso for texto in ("backend-config.py", "--campos", "--validar -", "/doctor"))
    antes, despues = paso.split("--validar -", 1)
    validacion = antes[-500:] + despues[:500]
    assert re.search(r"(?:exit|código(?: de salida)?)\s+`?0\b", validacion, re.IGNORECASE)
    assert "taxonomy.json" in validacion


@pytest.mark.parametrize("ruta", [
    "skills/knowledge-services/backends/README.md",
    "docs/agents/CONTRACTS.md",
])
def test_fix1_documenta_el_contrato_opcional_de_configuracion(ruta):
    doc = (ROOT / ruta).read_text(encoding="utf-8")
    elementos = ("campos_config", "validar_config", "nombre", "tipo", "ayuda", "secreto",
                 "requerido", "predeterminado", "cfg", "raiz", "[]", "errores")
    faltan = [elemento for elemento in elementos if elemento not in doc]
    assert not faltan, (ruta, faltan)


@pytest.mark.parametrize("ruta", [
    "skills/knowledge-services/backends/README.md",
    "docs/agents/CONTRACTS.md",
])
def test_fix2_el_contrato_garantiza_la_raiz_absoluta_y_resuelta(ruta):
    doc = (ROOT / ruta).read_text(encoding="utf-8")
    contrato = doc.partition("`validar_config(cfg, raiz)`")[2].split("\n\n", 1)[0]

    assert all(re.search(patron, contrato) for patron in (r"`Path`", r"\babsolut[ao]\b", r"\bresuelt[ao]\b")), (
        f"{ruta} debe garantizar que validar_config recibe la raíz como Path absoluto y resuelto"
    )


def test_fix1_setup_conserva_la_consulta_opt_in_solo_loopback():
    setup = (ROOT / "commands" / "setup.md").read_text(encoding="utf-8")
    paso = setup.split("\n5-sexies.", 1)[1].split("\n6.", 1)[0]
    aviso = paso.split("estado_grupo", 1)[1].split("\n   - ", 1)[0]
    assert re.search(r"--avisos-grupo[^\n]*--consultar-servidor", aviso)
    assert "opt-in" in aviso and "loopback" in aviso
    assert "nada de auto-discovery de red" in paso
