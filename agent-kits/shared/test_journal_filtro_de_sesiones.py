"""Filtro del journal: sin entrada para un subagente ni para una sesión de un turno sin cambios en el repo.

Decisión del usuario (2026-12-17, «filtro parcial»): se descarta por `agent_id` (nunca por `agent_type` solo) y la
sesión corta sin ficheros tocados; lo que no se puede distinguir se conserva con su motivo. Los payloads salen de
`fixtures/journal_payloads/` (T-08). El filtro no usa red ni git al capturar.
"""

import json
import os
import subprocess
from pathlib import Path

import pytest

from test_journal import GIT, cambia_tarea, journal, outbox_pendientes, proyecto

MUESTRAS = Path(__file__).resolve().parent / "fixtures" / "journal_payloads"
pytestmark = pytest.mark.skipif(not GIT, reason="el filtro de cambios necesita git")


def muestra(nombre, proj, **cambios):
    payload = json.loads((MUESTRAS / f"{nombre}.json").read_text(encoding="utf-8"))["payload"]
    payload.update(cwd=str(proj), **cambios)
    payload["transcript_path"] = str(proj / "no-existe.jsonl")
    return payload


def turno(proj, sid="s1", texto="Pregunta de prueba sin importancia", **extra):
    return journal.capture(str(proj), {"hook_event_name": "UserPromptSubmit", "session_id": sid, "prompt": texto,
                                       "cwd": str(proj), **extra})


def cierre(proj, sid="s1", **extra):
    payload = {"hook_event_name": "SessionEnd", "session_id": sid, "reason": "other", "cwd": str(proj),
               "transcript_path": str(proj / "no-existe.jsonl"), **extra}
    return journal.capture_end(str(proj), payload)


def ensure_log(proj, sid="s1"):
    return Path(journal.log_path(str(proj), sid))


# --- captura: los subagentes no dejan estado --------------------------------------------------------

def test_un_turno_dentro_de_un_subagente_no_se_registra(tmp_path):
    proj, _ = proyecto(tmp_path)

    assert turno(proj, agent_id="agent-abc123", agent_type="Explore") is None
    assert not ensure_log(proj).exists()


def test_el_mismo_turno_fuera_de_un_subagente_si_se_registra(tmp_path):
    proj, _ = proyecto(tmp_path)

    assert turno(proj) is not None and ensure_log(proj).exists()


def test_un_agent_type_sin_agent_id_no_descarta_la_sesion(tmp_path):
    proj, _ = proyecto(tmp_path)

    assert turno(proj, agent_type="security-reviewer") is not None
    assert cierre(proj, agent_type="security-reviewer") is not None


@pytest.mark.parametrize("agent_id", ["", None, 7])
def test_un_agent_id_vacio_o_que_no_es_texto_no_cuenta_como_marca(tmp_path, agent_id):
    proj, _ = proyecto(tmp_path)

    assert turno(proj, agent_id=agent_id) is not None


def test_el_cierre_de_un_subagente_no_deja_envelope(tmp_path):
    proj, _ = proyecto(tmp_path)

    assert cierre(proj, agent_id="agent-abc123", agent_type="Explore") is None
    assert outbox_pendientes(proj) == []


def test_las_muestras_de_la_investigacion_se_filtran_como_documenta_el_informe(tmp_path):
    proj, _ = proyecto(tmp_path)
    en_subagente = muestra("claude_userpromptsubmit_en_subagente", proj, session_id="s-sub", prompt="algo")
    principal = muestra("claude_userpromptsubmit_principal", proj, session_id="s-main", prompt="algo")

    assert journal.capture(str(proj), en_subagente) is None
    assert journal.capture(str(proj), principal) is not None


def test_la_captura_y_el_cierre_no_lanzan_git_ni_abren_red(tmp_path, monkeypatch):
    proj, _ = proyecto(tmp_path)

    def prohibido(*args, **kwargs):
        raise AssertionError("el camino caliente no puede lanzar procesos")

    monkeypatch.setattr(subprocess, "run", prohibido)
    monkeypatch.setattr(subprocess, "Popen", prohibido)
    monkeypatch.setattr(journal.subprocess, "run", prohibido)

    assert turno(proj, agent_id="agent-abc123") is None
    assert turno(proj) is not None
    assert cierre(proj, agent_id="agent-abc123") is None
    assert cierre(proj) is not None


# --- materialización: una sesión corta sin cambios no deja entrada ---------------------------------------

def materializar(proj):
    return journal.replay(str(proj))


def test_una_sesion_de_un_turno_sin_ficheros_tocados_no_crea_entrada_y_se_completa_su_cierre(tmp_path):
    proj, _ = proyecto(tmp_path)
    turno(proj)
    cierre(proj)

    resultado = materializar(proj)

    assert journal.entradas(str(proj)) == []
    assert resultado["descartadas"] == 1 and resultado["materializados"] == 0 and resultado["dead_letter"] == 0
    assert outbox_pendientes(proj) == [] and len(outbox_pendientes(proj, "done")) == 1
    assert ensure_log(proj).exists(), "el estado se conserva para contar los turnos de un tramo posterior"


def test_una_sesion_sin_turnos_ni_cambios_la_peticion_interna_de_la_app_tampoco_crea_entrada(tmp_path):
    proj, _ = proyecto(tmp_path)
    cierre(proj)

    resultado = materializar(proj)

    assert journal.entradas(str(proj)) == [] and resultado["descartadas"] == 1


def test_el_motivo_de_cada_descarte_queda_en_el_resultado_sin_texto_del_turno(tmp_path):
    proj, _ = proyecto(tmp_path)
    turno(proj, texto="TEXTO-DISTINTIVO-DEL-TURNO sin importancia")
    cierre(proj)

    resultado = materializar(proj)

    assert resultado["motivos_descartadas"] == [{"session_id": "s1", "motivo": "sin_cambios_y_a_lo_sumo_un_turno"}]
    assert "TEXTO-DISTINTIVO" not in json.dumps(resultado)


def test_una_sesion_de_un_turno_con_un_fichero_tocado_se_conserva(tmp_path):
    proj, led = proyecto(tmp_path)
    cambia_tarea(led)
    turno(proj)
    cierre(proj)

    resultado = materializar(proj)

    assert len(journal.entradas(str(proj))) == 1 and resultado.get("descartadas", 0) == 0


def test_una_sesion_corta_sin_cambios_pero_con_una_decision_extraida_se_conserva(tmp_path):
    proj, _ = proyecto(tmp_path)
    turno(proj, texto="Decidimos usar SQLite para la cola local de eventos")
    cierre(proj)

    resultado = materializar(proj)

    assert len(journal.entradas(str(proj))) == 1 and resultado.get("descartadas", 0) == 0


def test_una_sesion_de_varios_turnos_sin_cambios_se_conserva(tmp_path):
    proj, _ = proyecto(tmp_path)
    for n in range(3):
        turno(proj, texto=f"Pregunta {n} sin importancia")
    cierre(proj)

    resultado = materializar(proj)

    assert len(journal.entradas(str(proj))) == 1 and resultado.get("descartadas", 0) == 0


def test_sin_git_no_se_puede_saber_si_hubo_cambios_y_la_sesion_se_conserva_con_su_motivo(tmp_path):
    proj, _ = proyecto(tmp_path, con_git=False)
    turno(proj)
    cierre(proj)

    resultado = materializar(proj)

    (entrada,) = journal.entradas(str(proj))
    assert resultado.get("descartadas", 0) == 0
    assert "git no disponible" in Path(entrada["_path"]).read_text(encoding="utf-8")


def test_la_escritura_manual_de_una_entrada_no_se_filtra(tmp_path):
    proj, _ = proyecto(tmp_path)
    borrador = journal.draft(str(proj), "manual-1")

    ruta, _ = journal.escribir_sesion(str(proj), "manual-1", fuente="manual", entrada=borrador)

    assert ruta is not None and len(journal.entradas(str(proj))) == 1


def test_un_resultado_sin_descartes_conserva_sus_claves_de_siempre(tmp_path):
    proj, led = proyecto(tmp_path)
    cambia_tarea(led)
    cierre(proj)

    resultado = materializar(proj)

    assert "descartadas" not in resultado and "motivos_descartadas" not in resultado


# --- fix1: ante la duda se conserva --------------------------------------------------------------------

def sin_captura(proj):
    (proj / ".claude" / "dev.json").write_text(json.dumps({"sesion": {"captura": False}}), encoding="utf-8")
    subprocess.run(["git", "-C", str(proj), "add", "-A"], capture_output=True)
    subprocess.run(["git", "-C", str(proj), "commit", "-qm", "config"], capture_output=True,
                   env={**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@x",
                        "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@x"})


def test_con_la_captura_apagada_no_se_conocen_los_turnos_y_la_sesion_se_conserva_con_su_motivo(tmp_path):
    proj, _ = proyecto(tmp_path)
    sin_captura(proj)
    for n in range(5):
        turno(proj, texto=f"turno {n}")
    cierre(proj)

    resultado = materializar(proj)

    (entrada,) = journal.entradas(str(proj))
    assert resultado.get("descartadas", 0) == 0
    assert "captura apagada" in Path(entrada["_path"]).read_text(encoding="utf-8")


def test_una_sesion_reanudada_cuenta_los_turnos_de_todos_sus_tramos(tmp_path):
    proj, _ = proyecto(tmp_path)
    turno(proj, texto="primer tramo")
    cierre(proj)
    primero = materializar(proj)
    assert journal.entradas(str(proj)) == [] and primero["descartadas"] == 1
    turno(proj, texto="segundo tramo")
    cierre(proj)

    segundo = materializar(proj)

    (entrada,) = journal.entradas(str(proj))
    assert entrada["turnos"] == "2" and segundo.get("descartadas", 0) == 0


def test_el_descarte_no_repite_el_escaneo_completo_del_journal(tmp_path, monkeypatch):
    proj, _ = proyecto(tmp_path)
    turno(proj)
    cierre(proj)
    llamadas = []
    real = journal._entrada_de_sesion
    monkeypatch.setattr(journal, "_entrada_de_sesion", lambda *a, **k: llamadas.append(a) or real(*a, **k))

    resultado = materializar(proj)

    assert resultado["descartadas"] == 1 and len(llamadas) == 1, llamadas
