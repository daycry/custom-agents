"""Resumen determinista del journal: datos objetivos (turnos y ficheros), nunca una cita del turno (ADR-010)."""

from pathlib import Path

import pytest

from test_journal import GIT, cambia_tarea, journal, proyecto

DISTINTIVO = "TEXTO-DISTINTIVO-9f3a"
pytestmark = pytest.mark.skipif(not GIT, reason="los ficheros tocados salen de git")


def turno(proj, texto, sid="s1"):
    return journal.capture(str(proj), {"hook_event_name": "UserPromptSubmit", "session_id": sid, "prompt": texto,
                                       "cwd": str(proj)})


def tocar(proj, *nombres):
    for nombre in nombres:
        ruta = proj / "src" / nombre
        ruta.write_text("print(2)\n", encoding="utf-8")


def resumen_de(proj, sid="s1"):
    return journal.draft(str(proj), sid)["resumen"]


def test_una_sesion_sin_iniciativa_y_con_cambios_se_resume_con_turnos_y_ficheros(tmp_path):
    proj, _ = proyecto(tmp_path, activa=False)
    tocar(proj, "app.py")
    turno(proj, "Primera pregunta de prueba")
    turno(proj, "Segunda pregunta de prueba")

    assert resumen_de(proj) == "Sesión sin iniciativa: 2 turno(s), ficheros tocados: src/app.py"


@pytest.mark.parametrize("texto", [
    f"Decidimos usar SQLite para la cola, {DISTINTIVO}",
    f"Pendiente: revisar el diseño. {DISTINTIVO}",
    f"Vamos a usar PostgreSQL en producción {DISTINTIVO}",
], ids=["decision", "pendiente", "vamos-a-usar"])
@pytest.mark.parametrize("con_iniciativa", [False, True], ids=["sin-iniciativa", "con-iniciativa"])
def test_el_resumen_nunca_contiene_texto_literal_del_turno(tmp_path, texto, con_iniciativa):
    proj, led = proyecto(tmp_path, activa=con_iniciativa)
    tocar(proj, "app.py")
    turno(proj, texto)

    borrador = journal.draft(str(proj), "s1")

    assert borrador["decisiones"] or borrador["pendientes"], "el turno debía extraer una cita para que la prueba valga"
    assert DISTINTIVO not in borrador["resumen"]
    assert "—" not in borrador["resumen"]


def test_una_sesion_con_iniciativa_se_resume_con_recuentos_sin_la_decision(tmp_path):
    proj, led = proyecto(tmp_path)
    cambia_tarea(led)
    turno(proj, f"Decidimos usar SQLite {DISTINTIVO}")

    resumen = resumen_de(proj)

    assert resumen.startswith("Sesión sobre ") and "1 turno(s), 1 decisión(es)" in resumen
    assert DISTINTIVO not in resumen


def test_con_mas_de_tres_ficheros_el_resumen_cuenta_el_resto(tmp_path):
    proj, _ = proyecto(tmp_path, activa=False)
    tocar(proj, "a.py", "b.py", "c.py", "d.py", "e.py")
    turno(proj, "Pregunta"), turno(proj, "Otra pregunta")

    resumen = resumen_de(proj)

    assert resumen.startswith("Sesión sin iniciativa: 2 turno(s), ficheros tocados: ")
    assert resumen.endswith("(+2 más)") and DISTINTIVO not in resumen


def test_el_estado_del_propio_plugin_no_cuenta_como_fichero_tocado_en_el_resumen(tmp_path):
    proj, _ = proyecto(tmp_path, activa=False)
    turno(proj, "Pregunta"), turno(proj, "Otra pregunta")

    assert resumen_de(proj) == "Sesión sin iniciativa: 2 turno(s)"


def test_un_turno_privado_no_aporta_ni_turnos_ni_texto_al_resumen(tmp_path):
    proj, _ = proyecto(tmp_path, activa=False)
    tocar(proj, "app.py")
    assert turno(proj, f"<private> {DISTINTIVO}") is None
    turno(proj, "Pregunta visible")

    resumen = resumen_de(proj)

    assert resumen == "Sesión sin iniciativa: 1 turno(s), ficheros tocados: src/app.py"


def test_la_entrada_escrita_no_contiene_el_texto_del_turno_en_el_resumen(tmp_path):
    proj, _ = proyecto(tmp_path, activa=False)
    tocar(proj, "app.py")
    turno(proj, f"Decidimos usar SQLite {DISTINTIVO}")
    borrador = journal.draft(str(proj), "s1")

    ruta, _ = journal.escribir_sesion(str(proj), "s1", fuente="manual", entrada=borrador, ia="off")

    resumen = [linea for linea in Path(ruta).read_text(encoding="utf-8").splitlines() if linea.startswith("resumen:")]
    assert resumen and DISTINTIVO not in resumen[0]
