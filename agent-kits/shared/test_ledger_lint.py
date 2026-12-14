"""Comprobaciones del lector compartido de pendientes de revisión."""

import importlib.util
from pathlib import Path

import pytest


@pytest.fixture(scope="module")
def lint():
    spec = importlib.util.spec_from_file_location("ledger_lint_pendientes",
                                                 Path(__file__).with_name("ledger-lint.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


LEDGER = "# Checklist\n\n## Fase 1 — Prueba\n\n### T-01 — Una\n\n### T-02 — Otra\n\n"
PENDIENTE_MANUAL = (
    "## Revisión de dos lentes — intento 1: (T-01)\n\n"
    "| # | Grado | Gap | Tarea | Corrección | Evidencia |\n"
    "|---|---|---|---|---|---|\n"
    "| 1 | Important | Falta una validación | T-01 | pendiente: fix1 | prueba |\n\n"
)


def ronda_con_registro(lint, intento, tarea, veredicto, *, alcance=None, tareas_hallazgo=None):
    alcance = alcance or [tarea]
    tareas_hallazgo = tareas_hallazgo or [tarea]
    hallazgos = []
    if veredicto == "gaps":
        hallazgos.append({"id": "H1", "grado": "Critical", "reclasificado_desde": None,
                         "origen": ["A"], "tareas": tareas_hallazgo, "estado": "pendiente",
                         "gap": f"Validación del intento {intento}", "correccion": f"fix{intento}",
                         "evidencia": "prueba"})
    registro = {
        "registro": "revision", "version": 1, "id": f"R{intento}:{','.join(alcance)}",
        "intento": intento, "alcance": alcance, "hallazgos": hallazgos,
        "lentes": {"A": "hallazgos" if hallazgos else "sin-hallazgos", "B": "sin-hallazgos",
                   "C": "no-aplica", "D": "no-aplica"},
        "resultado": {t: "con-hallazgos" if hallazgos and t in tareas_hallazgo else "limpia"
                      for t in alcance},
        "seleccion": {"rango": "abc1234..HEAD", "C": {"marcada": False, "motivo": "sin motivos"},
                      "D": {"marcada": False, "motivo": "sin motivos"}},
    }
    sufijo = f" ({', '.join(tareas_hallazgo)})" if hallazgos else ""
    return (f"## Revisión de dos lentes — intento {intento}: ({', '.join(alcance)})\n\n"
            f"**Veredicto del plugin**: {veredicto}{sufijo}\n\n"
            + lint.render_registro(registro) + "\n")


@pytest.mark.parametrize(("intento", "tarea", "veredicto", "esperado"), [
    pytest.param(2, "T-01", "limpio", (2, []), id="limpio-posterior"),
    pytest.param(2, "T-01", "gaps", (2, [1, 2]), id="gaps-posteriores"),
    pytest.param(2, "T-02", "limpio", (1, [1]), id="limpio-de-otra-tarea"),
    pytest.param(1, "T-01", "limpio", (1, [1]), id="limpio-del-mismo-intento"),
])
def test_solo_un_veredicto_limpio_posterior_de_la_misma_tarea_supera_pendientes(
        lint, intento, tarea, veredicto, esperado):
    secciones = lint.secciones_revision(
        LEDGER + ronda_con_registro(lint, 1, "T-01", "gaps")
        + ronda_con_registro(lint, intento, tarea, veredicto))
    assert len(secciones) == 2 and all(s.get("registro") is not None for s in secciones)

    ultimo, filas = lint.filas_pendientes_de_tarea(secciones, "T-01")
    assert (ultimo, [fila["intento"] for fila in filas]) == esperado
    decision = lint.decision_revision(secciones, "T-01")
    assert [fila["intento"] for fila in decision["pendientes"]] == esperado[1]


def test_tabla_manual_sin_veredicto_del_plugin_conserva_el_pendiente(lint):
    cierre = "## Revisión de dos lentes — intento 2: (T-01) — sin gaps\n"
    secciones = lint.secciones_revision(LEDGER + PENDIENTE_MANUAL + cierre)

    ultimo, filas = lint.filas_pendientes_de_tarea(secciones, "T-01")
    assert ultimo == 2
    assert [(fila["intento"], fila["gap"]) for fila in filas] == [(1, "Falta una validación")]


@pytest.mark.parametrize(("alcance", "pendientes"), [
    pytest.param(["T-01"], [1], id="limpio-de-otra-fase-con-alcance-parcial"),
    pytest.param(["T-01", "T-02"], [], id="limpio-con-alcance-completo"),
])
def test_un_limpio_posterior_solo_supera_el_critical_si_cubre_toda_la_fila(lint, alcance, pendientes):
    base = LEDGER.replace("### T-02", "## Fase 2 — Otra fase\n\n### T-02")
    cruzado = ronda_con_registro(lint, 1, "T-02", "gaps", tareas_hallazgo=["T-01", "T-02"])
    cierre = ronda_con_registro(lint, 2, "T-01", "limpio", alcance=alcance)
    secciones = lint.secciones_revision(base + cruzado + cierre)
    assert len(secciones) == 2 and all(s.get("registro") is not None for s in secciones)

    for tarea in ("T-01", "T-02"):
        _, filas = lint.filas_pendientes_de_tarea(secciones, tarea)
        assert [f["intento"] for f in filas] == pendientes
        decision = lint.decision_revision(secciones, tarea)
        assert [f["intento"] for f in decision["pendientes"]] == pendientes


@pytest.mark.parametrize("cabecera", [
    pytest.param("sin gaps", id="cierre-anonimo"),
    pytest.param("Fase 1 (T-01)", id="cierre-con-tarea-en-cabecera"),
])
def test_un_veredicto_limpio_manual_no_supera_un_pendiente(lint, cabecera):
    cierre = f"## Revisión de dos lentes — intento 2: {cabecera}\n\n**Veredicto del plugin**: limpio\n"
    cruzado = PENDIENTE_MANUAL.replace("(T-01)", "(T-02)").replace("| T-01 |", "| T-01/T-02 |")
    secciones = lint.secciones_revision(LEDGER + cruzado + cierre)
    assert secciones[-1].get("registro") is None and secciones[-1]["veredicto"] == "limpio"

    ultimo, filas = lint.filas_pendientes_de_tarea(secciones, "T-01")
    assert ultimo == 2
    assert [(fila["intento"], fila["gap"]) for fila in filas] == [(1, "Falta una validación")]
