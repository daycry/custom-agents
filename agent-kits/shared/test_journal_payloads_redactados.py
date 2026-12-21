"""Hooks del journal redactados, de documentación oficial y sesiones controladas de Claude Code."""

import importlib.util
import json
import re
import sys
from pathlib import Path

import pytest

AQUI = Path(__file__).resolve().parent
MUESTRAS = AQUI / "fixtures" / "journal_payloads"
sys.path.insert(0, str(AQUI))
from fixtures import oraculo_privacidad as privacidad  # noqa: E402

FICHEROS = sorted(MUESTRAS.glob("*.json"))
# Patrones genericos de datos locales. El nombre del usuario que ejecuta la suite se toma del entorno en tiempo de
# ejecucion, para que ningun identificador personal quede escrito en el repo.
_USUARIO = re.escape(Path.home().name) if len(Path.home().name) >= 3 else r"(?!x)x"
DATOS_LOCALES = re.compile(
    r"(?<!\w)[a-z]:[\\/]|\\\\|(?<![\w:/<])/(?!/)|onedrive|appdata|hook-probe|@\w+\.\w+|" + _USUARIO,
    re.I,
)
IDS = {
    "session_id": {"abc123"} | {f"00000000-0000-4000-8000-{i:012}" for i in range(1, 4)},
    "prompt_id": {f"10000000-0000-4000-8000-{i:012}" for i in range(1, 5)},
    "agent_id": {"agent-abc123", "a0000000000000001"},
    "turn_id": {"turn-abc123"},
    "id": {"a0000000000000001"},
}


def comprobar_redaccion(valor):
    if isinstance(valor, dict):
        for clave, dato in valor.items():
            assert clave.lower() not in {"user", "username", "user_name"}
            if clave == "id" or clave.endswith("_id"):
                assert dato in IDS[clave]
                continue
            if clave in {"cwd", "transcript_path", "agent_transcript_path", "scratchpad_dir"}:
                assert dato == "<RUTA-REDACTADA>"
            comprobar_redaccion(dato)
    elif isinstance(valor, list):
        for dato in valor:
            comprobar_redaccion(dato)
    elif isinstance(valor, str):
        assert not DATOS_LOCALES.search(valor)
        assert not re.search(r"(?i)\b[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}\b", valor)
        if "<task-notification>" in valor:
            assert "<task-id>a0000000000000001</task-id>" in valor
            assert "<tool-use-id>toolu_" + "0" * 24 + "</tool-use-id>" in valor
            assert "<output-file><RUTA-REDACTADA></output-file>" in valor


def cargar(ruta):
    return json.loads(ruta.read_text(encoding="utf-8"))


def modulo(nombre, fichero):
    spec = importlib.util.spec_from_file_location(nombre, AQUI / fichero)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_hay_muestras_de_claude_y_de_codex_para_cada_evento_investigado():
    cubiertos = {(cargar(f)["runtime"], cargar(f)["evento"]) for f in FICHEROS if not cargar(f)["origen"]["real"]}
    esperados = {("claude", "UserPromptSubmit"), ("claude", "SessionStart"), ("claude", "SessionEnd"),
                 ("claude", "SubagentStart"), ("codex", "UserPromptSubmit"), ("codex", "SubagentStart")}
    assert esperados <= cubiertos, esperados - cubiertos


@pytest.mark.parametrize("numero", [1, 2, 3])
def test_cada_captura_conserva_los_eventos_y_la_identidad_de_la_sesion(numero):
    eventos = ["sessionstart", "userpromptsubmit", "stop", "sessionend"]
    if numero == 2:
        eventos.extend(["subagentstop", "userpromptsubmit_2", "stop_2"])
    capturas = {e: cargar(MUESTRAS / f"claude_real_{numero}_{e}.json") for e in eventos}

    for evento, captura in capturas.items():
        assert captura["evento"].lower() == evento.removesuffix("_2")
        assert captura["payload"]["session_id"] == f"00000000-0000-4000-8000-{numero:012}"
    if numero == 2:
        agente = capturas["subagentstop"]["payload"]
        assert agente["agent_id"] == agente["background_tasks"][0]["id"]
        assert agente["agent_type"] == "general-purpose"


@pytest.mark.parametrize("ruta", FICHEROS, ids=lambda p: p.stem)
def test_cada_muestra_declara_su_procedencia(ruta):
    origen = cargar(ruta)["origen"]

    if ruta.stem.startswith("claude_real_"):
        assert origen["real"] is True
        assert origen["tipo"] == "captura-controlada"
        assert origen["consultada"] == "2026-12-21"
        assert origen["fuente"] == ("sesiones controladas con `claude -p` en un perfil de prueba limpio, "
                                    "Claude Code 2.1.353, 2026-12-21")
        return
    assert origen["real"] is False
    assert re.fullmatch(r"https://[^ ]+", origen["fuente"])
    assert origen["consultada"] == "2026-12-17"
    assert origen["tipo"] in {"ejemplo-literal-de-la-documentacion", "derivada-de-la-tabla-de-campos"}


@pytest.mark.parametrize("ruta", FICHEROS, ids=lambda p: p.stem)
def test_ninguna_muestra_lleva_rutas_locales_correos_ni_secretos(ruta):
    texto = ruta.read_text(encoding="utf-8")

    comprobar_redaccion(cargar(ruta))
    assert not privacidad.oraculo_detecta(texto)


@pytest.mark.parametrize("ruta", FICHEROS, ids=lambda p: p.stem)
def test_la_marca_declarada_coincide_con_los_campos_del_payload(ruta):
    muestra = cargar(ruta)
    payload = muestra["payload"]

    assert payload["hook_event_name"] == muestra["evento"]
    assert muestra["marca"] == {"campo": "agent_id", "presente": "agent_id" in payload}
    if muestra["caso"] == "subagente":
        assert payload.get("agent_id") and payload.get("agent_type")
    if muestra["caso"] == "principal":
        assert "agent_id" not in payload


def test_un_agent_type_sin_agent_id_no_es_un_subagente():
    muestra = cargar(MUESTRAS / "claude_sessionstart_con_flag_agent.json")

    assert muestra["caso"] == "sesion-con-agent"
    assert "agent_type" in muestra["payload"] and "agent_id" not in muestra["payload"]


@pytest.mark.parametrize("ruta", FICHEROS, ids=lambda p: p.stem)
def test_los_parsers_actuales_leen_el_identificador_de_sesion_de_cada_muestra(ruta):
    captura = modulo("journal_capture_payloads", "journal-capture.py")
    payload = cargar(ruta)["payload"]

    assert captura._session_id(payload) == payload["session_id"]


def test_el_ledger_cita_cada_caso_con_su_marca_o_su_ausencia_y_las_opciones():
    copia = AQUI.parents[1] / "tests/fixtures/ledger-copies/kairos-cliente/tasks-t08.md"  # copia literal fija de la sección
    seccion = copia.read_text(encoding="utf-8")

    for caso in ("Subagente", "Petición interna", "Turno sin cambios"):
        assert re.search(rf"^\|\s*{caso}", seccion, re.MULTILINE), caso
    assert "agent_id" in seccion and "sin marca documentada" in seccion and "Opciones" in seccion
