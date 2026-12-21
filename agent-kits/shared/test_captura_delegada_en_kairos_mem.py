"""La instalación de kairos-mem decide quién captura la sesión."""

import importlib.util
import json
import shutil
from pathlib import Path
from unittest.mock import Mock, patch

import pytest

SHARED = Path(__file__).resolve().parent
ROOT = SHARED.parents[1]
KS = ROOT / "skills" / "knowledge-services"
DATOS = KS / "scripts" / "fixtures"
AVISO = "captura de sesión delegada en kairos-mem"


def cargar(ruta):
    spec = importlib.util.spec_from_file_location("delegacion_" + ruta.stem, ruta)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


hooks = cargar(ROOT / "tests" / "test_hooks_shell.py")
doble = cargar(DATOS / "kairos_mem_doble.py")


@pytest.fixture
def proyecto(tmp_path, monkeypatch):
    raiz, _ = hooks.proyecto(tmp_path)
    for variable in ("HOME", "USERPROFILE"):
        monkeypatch.setenv(variable, str(tmp_path))
    monkeypatch.setenv("CLAUDE_PLUGIN_ROOT", str(ROOT))
    monkeypatch.setenv("CLAUDE_PROJECT_DIR", str(raiz))
    monkeypatch.delenv("KAIROS_MEM_BIN", raising=False)
    monkeypatch.setenv("PATH", str(tmp_path / "vacio"))
    return raiz


def instalar(raiz, monkeypatch):
    estado = {"logged_in": True, "project_id": "demo", "capture": True,
              "permissions": ["read", "write", "publish", "validate"]}
    _, registro, entorno = doble.crear_doble_cli(
        raiz / "bin", {"status": {"exit": 0, "stdout": estado}})
    for clave, valor in entorno.items():
        monkeypatch.setenv(clave, valor)
    return registro


@pytest.fixture(params=[True, False], ids=["con_kairos_mem", "sin_kairos_mem"])
def delegado(request, proyecto, monkeypatch):
    if request.param:
        registro = instalar(proyecto, monkeypatch)
    yield request.param
    if request.param:
        assert not doble.llamadas(registro), "La detección local no debe lanzar la CLI"


def test_turno_solo_se_registra_con_captura_propia(proyecto, delegado):
    turno = cargar(SHARED / "journal-prompt.py")
    turno.capture(str(proyecto), {"session_id": "demo", "prompt": "Consultar el estado del plan"})
    logs = list((proyecto / ".claude").glob("session-prompts-*.log"))
    assert len(logs) == (0 if delegado else 1)
    if logs:
        assert json.loads(logs[0].read_text(encoding="utf-8"))


def test_cierre_solo_deja_sobre_de_journal_con_captura_propia(proyecto, delegado):
    cierre = cargar(SHARED / "journal-capture.py")
    cierre.capture_end(str(proyecto), hooks.session_end(proyecto))
    assert len(hooks.outbox_pendientes(proyecto)) == (0 if delegado else 1)
    assert not list((proyecto / ".claude").glob("session-prompts-pendiente-*.json"))
    assert not hooks.entradas_journal(proyecto)


@pytest.mark.parametrize("origen", ["startup", "resume"])
def test_arranque_conserva_el_ledger_y_solo_reinyecta_el_journal_propio(proyecto, delegado, origen):
    hooks._owned_history(proyecto, "anterior.md", "demo", "Resumen del turno anterior")
    contexto = cargar(ROOT / "hooks" / "session-context.py")
    salida = contexto.compose({"source": origen, "session_id": "nueva"}, root=str(proyecto))
    texto = json.loads(salida)["hookSpecificOutput"]["additionalContext"]
    assert "Ledger canónico" in texto
    assert ("Resumen del turno anterior" in texto) is not delegado


@pytest.fixture
def kairos():
    return cargar(KS / "backends" / "kairos.py")


@pytest.fixture
def cfg(proyecto):
    return {"_root": str(proyecto), "project_id": "demo", "journal": True, "hitos": True}


def encolar_sesion(kairos, cfg):
    datos = (DATOS / "ledger_hitos" / "journal.jsonl").read_text(encoding="utf-8")
    sobres = {}
    with patch.object(kairos._motor_entrega(), "encolar_lote", lambda cola, lote: sobres.update(lote)):
        resultado = kairos.capturar([json.loads(datos.splitlines()[0])], cfg)
    assert not resultado["fallos"]
    return list(sobres.values())


def test_solo_se_encola_el_episodio_de_sesion_con_captura_propia(kairos, cfg, delegado):
    assert len(encolar_sesion(kairos, cfg)) == (0 if delegado else 1)


@pytest.mark.parametrize("instalado", [True, False], ids=["con_kairos_mem", "sin_kairos_mem"])
def test_solo_se_envia_la_sesion_ya_encolada_con_captura_propia(kairos, cfg, proyecto, monkeypatch, instalado):
    sobre, = encolar_sesion(kairos, cfg)
    if instalado:
        instalar(proyecto, monkeypatch)
    cliente = Mock(spec=kairos.ClienteKairosMem)
    evento = json.loads(sobre["cuerpo"])["params"]["arguments"]["event"]
    recibo = {clave: evento[clave] for clave in ("event_id", "item_id", "version")}
    cliente.call_tool.return_value = {"result": {"structuredContent": {**recibo, "status": "accepted"}}}
    monkeypatch.setattr(kairos, "_cliente_escritura", lambda cfg: (cliente, None))
    resultado = kairos.enviar(sobre, cfg)
    assert cliente.call_tool.call_count == (0 if instalado else 1)
    if not instalado:
        cliente.call_tool.assert_called_once_with("remember", {"event": evento}, write=True)
        assert resultado["status"] == "pendiente"


NODE = shutil.which("node")


@pytest.mark.skipif(not NODE, reason="El doble de la CLI requiere Node")
def test_doctor_informa_de_la_captura_delegada_con_kairos_mem(kairos, cfg, proyecto, monkeypatch):
    instalar(proyecto, monkeypatch)
    monkeypatch.setenv("PATH", str(Path(NODE).parent))
    doctor = cargar(SHARED / "doctor.py")
    salud = kairos.health(cfg)
    assert salud["estado"] == "sano", salud
    filas = doctor._lineas_capacidades_backend("memoria", salud["capacidades"])
    assert AVISO in json.dumps(filas, ensure_ascii=False).lower()
