"""Una tarea cancelada recibe `Cerrada` con la fecha de hoy, como una completada: el archivador la exige en las dos."""
import datetime
import json

from test_ledger_write_transitions import cli, ledger, source, writer  # noqa: F401

HOY = datetime.date.today().isoformat()


def _cancelar_a_mano(ledger, tarea="T-01"):
    """Un ledger ya existente: la tarea está cancelada pero sin `Cerrada`, como las del replan de kairos-cliente."""
    ledger.write_text(source(ledger).replace(f"### {tarea} — First\n\n- **Estado**: borrador",
                                             f"### {tarea} — First\n\n- **Estado**: cancelado"), encoding="utf-8")
    assert "cancelado" in source(ledger) and "Cerrada" not in source(ledger)


def test_pasar_una_tarea_a_cancelado_con_state_escribe_cerrada_con_la_fecha_de_hoy(ledger):
    resultado = writer(ledger, "state", "--task", "T-01", "--state", "cancelado")
    assert resultado.returncode == 0, resultado.stdout + resultado.stderr
    primera = source(ledger).split("### T-02")[0]
    assert f"- **Estado**: cancelado\n- **Cerrada**: {HOY}\n" in primera


def test_reconcile_anade_cerrada_a_una_tarea_cancelada_que_no_la_tiene_y_es_idempotente(ledger):
    _cancelar_a_mano(ledger)
    resultado = writer(ledger, "reconcile", "--tasks", "T-01")
    assert resultado.returncode == 0, resultado.stdout + resultado.stderr
    assert json.loads(resultado.stdout)["changed"] is True
    assert f"- **Estado**: cancelado\n- **Cerrada**: {HOY}\n" in source(ledger)
    antes = ledger.read_bytes()
    segundo = writer(ledger, "reconcile", "--tasks", "T-01")
    assert json.loads(segundo.stdout)["changed"] is False and ledger.read_bytes() == antes


def test_reconcile_conserva_la_fecha_de_una_cancelada_que_ya_la_tiene(ledger):
    _cancelar_a_mano(ledger)
    ledger.write_text(source(ledger).replace("- **Estado**: cancelado", "- **Estado**: cancelado\n- **Cerrada**: 2026-01-02"),
                      encoding="utf-8")
    resultado = writer(ledger, "reconcile", "--tasks", "T-01")
    assert json.loads(resultado.stdout)["changed"] is False
    assert "- **Cerrada**: 2026-01-02" in source(ledger) and HOY not in source(ledger)


def test_reconcile_no_toca_las_tareas_que_no_estan_canceladas_ni_las_que_no_se_piden(ledger):
    _cancelar_a_mano(ledger)
    writer(ledger, "reconcile", "--tasks", "T-02")
    assert "Cerrada" not in source(ledger)
    writer(ledger, "reconcile", "--tasks", "T-01")
    segunda = "### T-02" + source(ledger).split("### T-02")[1]
    assert "Cerrada" not in segunda


def test_reabrir_una_cancelada_retira_su_cerrada(ledger):
    assert writer(ledger, "state", "--task", "T-01", "--state", "cancelado").returncode == 0
    assert writer(ledger, "state", "--task", "T-01", "--state", "borrador").returncode == 0
    assert "Cerrada" not in source(ledger)


def test_la_cancelada_con_cerrada_pasa_el_linter(ledger):
    assert writer(ledger, "state", "--task", "T-01", "--state", "cancelado").returncode == 0
    lint = cli(ledger, "ledger-lint", str(ledger))
    assert lint.returncode == 0, lint.stdout + lint.stderr
