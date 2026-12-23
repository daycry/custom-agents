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


SIN_CAMBIOS = "claude_real_1"
CON_CAMBIOS = "claude_real_3"
SID = "00000000-0000-4000-8000-000000000001"


def turno(proj, texto=None, sesion=SIN_CAMBIOS, **extra):
    if texto is not None:
        extra["prompt"] = texto
    return journal.capture(str(proj), muestra(f"{sesion}_userpromptsubmit", proj, **extra))


def cierre(proj, sesion=SIN_CAMBIOS, **extra):
    return journal.capture_end(str(proj), muestra(f"{sesion}_sessionend", proj, **extra))


def ensure_log(proj, sid=SID):
    return Path(journal.log_path(str(proj), sid))


# --- captura: los subagentes no dejan estado --------------------------------------------------------

def test_un_turno_dentro_de_un_subagente_no_se_registra(tmp_path):
    proj, _ = proyecto(tmp_path)

    payload = muestra("claude_userpromptsubmit_en_subagente", proj)
    assert journal.capture(str(proj), payload) is None
    assert not ensure_log(proj, payload["session_id"]).exists()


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

    payload = muestra("claude_real_2_subagentstop", proj)
    assert journal.capture_end(str(proj), payload) is None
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
    assert turno(proj) is not None
    assert cierre(proj) is not None

    resultado = materializar(proj)

    assert journal.entradas(str(proj)) == []
    assert resultado["descartadas"] == 1 and resultado["materializados"] == 0 and resultado["dead_letter"] == 0
    assert outbox_pendientes(proj) == [] and len(outbox_pendientes(proj, "done")) == 1
    assert ensure_log(proj).exists(), "el estado se conserva para contar los turnos de un tramo posterior"


def test_una_peticion_interna_sin_turnos_ni_cambios_no_crea_entrada(tmp_path):
    proj, _ = proyecto(tmp_path)
    # Sin marca específica de la app, se reproduce solo el cierre documentado.
    assert journal.capture_end(str(proj), muestra("claude_sessionend_principal", proj)) is not None

    resultado = materializar(proj)

    assert journal.entradas(str(proj)) == [] and resultado["descartadas"] == 1


def test_el_motivo_de_cada_descarte_queda_en_el_resultado_sin_texto_del_turno(tmp_path):
    proj, _ = proyecto(tmp_path)
    turno(proj, texto="TEXTO-DISTINTIVO-DEL-TURNO sin importancia")
    cierre(proj)

    resultado = materializar(proj)

    assert resultado["motivos_descartadas"] == [{"session_id": SID, "motivo": "sin_cambios_y_a_lo_sumo_un_turno"}]
    assert "TEXTO-DISTINTIVO" not in json.dumps(resultado)


def test_una_sesion_de_un_turno_con_un_fichero_tocado_se_conserva(tmp_path):
    proj, _ = proyecto(tmp_path)
    assert turno(proj, sesion=CON_CAMBIOS) is not None
    (proj / "nota.txt").write_text("prueba", encoding="utf-8")
    assert cierre(proj, sesion=CON_CAMBIOS) is not None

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


# --- fix2 de la Fase 4: el log de una sesion descartada y la busqueda de la entrada previa ----------------------

def test_al_purgar_el_envelope_de_una_sesion_descartada_se_purga_tambien_su_log(tmp_path):
    import time
    proj, _ = proyecto(tmp_path)
    turno(proj, session_id="app")
    cierre(proj, session_id="app")
    assert materializar(proj)["descartadas"] == 1
    log = ensure_log(proj, "app")
    assert log.exists(), "el log se conserva mientras la sesion pueda reanudarse"
    viejo = time.time() - 40 * 86400
    os.utime(log, (viejo, viejo))
    for manifiesto in proj.rglob("done/*.manifest.json"):
        datos = json.loads(manifiesto.read_text(encoding="utf-8"))
        datos["completado_en"] = "2000-01-01T00:00:00Z"
        manifiesto.write_text(json.dumps(datos), encoding="utf-8")

    materializar(proj)

    assert not log.exists() and not list(proj.rglob("done/*.json"))


def test_una_sesion_descartada_cuyo_envelope_se_purgo_no_resucita_con_el_arbol_sucio_de_otra(tmp_path):
    import time
    proj, _ = proyecto(tmp_path)
    turno(proj, session_id="app")
    cierre(proj, session_id="app")
    materializar(proj)
    viejo = time.time() - 40 * 86400
    os.utime(ensure_log(proj, "app"), (viejo, viejo))
    for manifiesto in proj.rglob("done/*.manifest.json"):
        datos = json.loads(manifiesto.read_text(encoding="utf-8"))
        datos["completado_en"] = "2000-01-01T00:00:00Z"
        manifiesto.write_text(json.dumps(datos), encoding="utf-8")
    materializar(proj)
    (proj / "otro.txt").write_text("cambio de otra sesion", encoding="utf-8")

    journal.recover(str(proj), ventana_min=0)

    assert journal.entradas(str(proj)) == []


def test_un_log_reciente_de_una_sesion_descartada_se_conserva_para_poder_reanudarla(tmp_path):
    proj, _ = proyecto(tmp_path)
    turno(proj, session_id="app")
    cierre(proj, session_id="app")
    materializar(proj)

    materializar(proj)

    assert ensure_log(proj, "app").exists()


def test_materializar_una_sesion_no_vuelve_a_leer_las_entradas_que_ya_leyo(tmp_path, monkeypatch):
    proj, _ = proyecto(tmp_path)
    for n in range(6):
        journal.write(str(proj), {"fecha": "2026-12-10", "session_id": f"previa-{n}", "reason": "other",
                                  "iniciativa": "demo", "resumen": f"Sesión {n}", "resumen_por": "determinista",
                                  "turnos": 3, "decisiones": [], "pendientes": [], "tareas_cambiadas": [],
                                  "marcadores_cerrados": [], "avisos": [],
                                  "ficheros_tocados": [{"path": "src/app.py", "cambio": "M"}]}, "hook")
    (proj / "src" / "app.py").write_text("print(2)\n", encoding="utf-8")
    for n in range(2):
        turno(proj, session_id="nueva", texto=f"turno {n}")
    cierre(proj, session_id="nueva")
    lecturas = []
    real = journal.parse_entry
    monkeypatch.setattr(journal, "parse_entry", lambda *a, **k: lecturas.append(a) or real(*a, **k))

    materializar(proj)

    leidas = [Path(a[0]).name for a in lecturas]
    assert len(leidas) == len(set(leidas)), leidas


def test_una_entrada_reescrita_se_ve_en_la_lectura_siguiente(tmp_path):
    proj, _ = proyecto(tmp_path)
    base = {"fecha": "2026-12-10", "session_id": "s1", "reason": "other", "iniciativa": "demo", "turnos": 3,
            "resumen_por": "determinista", "decisiones": [], "pendientes": [], "tareas_cambiadas": [],
            "marcadores_cerrados": [], "avisos": [], "ficheros_tocados": [{"path": "src/app.py", "cambio": "M"}]}
    journal.write(str(proj), {**base, "resumen": "Primero"}, "hook")
    assert journal.entradas(str(proj))[0]["resumen"] == "Primero"

    journal.write(str(proj), {**base, "resumen": "Segundo, mas largo que el primero"}, "hook")

    assert [e["resumen"] for e in journal.entradas(str(proj))] == ["Segundo, mas largo que el primero"]

