"""Payloads de hooks de la investigación del journal: redactados, con su fuente y legibles por los parsers actuales.

Las muestras NO son sesiones reales: se construyen con los ejemplos y las tablas de campos de la documentación
oficial de cada runtime y cada una declara su origen. No hay muestra de la petición interna de una app ni de un
turno sin cambios porque la documentación no describe ninguna marca para ellos.
"""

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
RUTA_REAL = re.compile(r"(?<![A-Za-z])[A-Za-z]:[\\/]|/Users/(?!\.\.\.)|/home/\w|\\Users\\|OneDrive|@\w+\.\w+")


def cargar(ruta):
    return json.loads(ruta.read_text(encoding="utf-8"))


def modulo(nombre, fichero):
    spec = importlib.util.spec_from_file_location(nombre, AQUI / fichero)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_hay_muestras_de_claude_y_de_codex_para_cada_evento_investigado():
    cubiertos = {(cargar(f)["runtime"], cargar(f)["evento"]) for f in FICHEROS}
    esperados = {("claude", "UserPromptSubmit"), ("claude", "SessionStart"), ("claude", "SessionEnd"),
                 ("claude", "SubagentStart"), ("codex", "UserPromptSubmit"), ("codex", "SubagentStart")}
    assert esperados <= cubiertos, esperados - cubiertos


@pytest.mark.parametrize("ruta", FICHEROS, ids=lambda p: p.stem)
def test_cada_muestra_declara_su_fuente_oficial_y_que_no_es_una_sesion_real(ruta):
    origen = cargar(ruta)["origen"]

    assert origen["real"] is False
    assert re.fullmatch(r"https://[^ ]+", origen["fuente"])
    assert origen["consultada"] == "2026-12-17"
    assert origen["tipo"] in {"ejemplo-literal-de-la-documentacion", "derivada-de-la-tabla-de-campos"}


@pytest.mark.parametrize("ruta", FICHEROS, ids=lambda p: p.stem)
def test_ninguna_muestra_lleva_rutas_locales_correos_ni_secretos(ruta):
    texto = ruta.read_text(encoding="utf-8")

    assert not RUTA_REAL.search(texto), RUTA_REAL.search(texto).group(0)
    assert not privacidad.oraculo_detecta(texto)


@pytest.mark.parametrize("ruta", FICHEROS, ids=lambda p: p.stem)
def test_la_marca_declarada_coincide_con_los_campos_del_payload(ruta):
    muestra = cargar(ruta)
    payload = muestra["payload"]

    assert payload["hook_event_name"] == muestra["evento"]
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
    ledger = AQUI.parents[1] / "docs/roadmap/2026-12-16-kairos-cliente/tasks.md"
    texto = ledger.read_text(encoding="utf-8")
    seccion = texto[texto.index("### T-08 "):texto.index("### T-09 ")]

    for caso in ("Subagente", "Petición interna", "Turno sin cambios"):
        assert re.search(rf"^\|\s*{caso}", seccion, re.MULTILINE), caso
    assert "agent_id" in seccion and "sin marca documentada" in seccion and "Opciones" in seccion
