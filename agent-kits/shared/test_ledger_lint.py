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


def ronda_con_registro(lint, intento, tarea, veredicto):
    hallazgos = []
    if veredicto == "gaps":
        hallazgos.append({"id": "H1", "grado": "Important", "reclasificado_desde": None,
                         "origen": ["A"], "tareas": [tarea], "estado": "pendiente",
                         "gap": f"Validación del intento {intento}", "correccion": f"fix{intento}",
                         "evidencia": "prueba"})
    registro = {
        "registro": "revision", "version": 1, "id": f"R{intento}:{tarea}",
        "intento": intento, "alcance": [tarea], "hallazgos": hallazgos,
        "lentes": {"A": "hallazgos" if hallazgos else "sin-hallazgos", "B": "sin-hallazgos",
                   "C": "no-aplica", "D": "no-aplica"},
        "resultado": {tarea: "con-hallazgos" if hallazgos else "limpia"},
        "seleccion": {"rango": "abc1234..HEAD", "C": {"marcada": False, "motivo": "sin motivos"},
                      "D": {"marcada": False, "motivo": "sin motivos"}},
    }
    sufijo = f" ({tarea})" if hallazgos else ""
    return (f"## Revisión de dos lentes — intento {intento}: ({tarea})\n\n"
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
