"""The notices of the ledger scripts say what to do: the command that shrinks the file, the finding and the
field to rewrite, and the same words in the review table and in the input of `record`."""
import json
import os
from pathlib import Path
import shlex
import subprocess
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))  # also when another suite loads this file
from test_ledger_write_ciclo import ARCHIVE, KIT, PHASES, WRITE, Ledger, load, run  # noqa: E402

LINT = load("ledger-lint")
SECRET = "token=caducado-largo-123"
OLD_WORDS = {"rebatido": "descartado (rebatido)", "deuda": "deuda aceptada"}


@pytest.fixture
def ledger(tmp_path):
    return Ledger(tmp_path / "carpeta con espacios")


def finding(**fields):
    return {"grado": "Minor", "tareas": ["T-01"], "estado": "pendiente", "origen": ["B"], "gap": "falla",
            "correccion": "", "evidencia": "x.py:3", **fields}


def record(ledger, attempt, *findings, tasks=("T-01",)):
    entry = {"lentes": {"A": "sin-hallazgos", "B": "hallazgos" if findings else "sin-hallazgos", "C": "no-aplica",
                        "D": "no-aplica"}, "hallazgos": list(findings),
             "seleccion": {"rango": "a1a1a1a..b2b2b2b", "C": {"marcada": False, "motivo": "x"},
                           "D": {"marcada": False, "motivo": "x"}}}
    ledger.input.write_text(json.dumps(entry), encoding="utf-8")
    return ledger.write("record", "--tasks", ",".join(tasks), "--attempt", attempt, "--input", ledger.input)


def closed_phase(ledger, *rounds):
    """Closes phase 1 after one review per item of `rounds` (its findings); the last one is clean."""
    for attempt, findings in enumerate(rounds, 1):
        assert ledger.open(PHASES[0], attempt) == "ok"
        code, row = record(ledger, attempt, *findings, tasks=PHASES[0])
        assert code == 0, row
        ledger.verdict(PHASES[0], attempt, "limpio" if attempt == len(rounds) else "gaps")


def size_warning(ledger):
    """The notice as the command line of `ledger-lint.py` prints it."""
    done = subprocess.run([sys.executable, str(KIT / "ledger-lint.py"), str(ledger.path), "--umbral-bytes", "1000"],
                          capture_output=True, encoding="utf-8", env={**os.environ, "PYTHONUTF8": "1"},
                          timeout=60, check=False)
    return next(line for line in done.stdout.splitlines() if "ledger de " in line)


def test_el_aviso_no_recomienda_archivar_si_no_reduce_nada(ledger):
    ledger.round(["T-01"], 1, gaps=["T-01"])
    warning = size_warning(ledger)
    assert "--apply" not in warning and "no lo reduce" in warning
    assert "tarea(s) abierta(s): T-01" in warning
    # Hooks and writer do not compute the plan: they send to the command that does.
    assert "ledger-lint.py" in next(w for w in LINT.lint(str(ledger.path), umbral_bytes=10)[1] if "ledger de " in w)


def test_un_hallazgo_de_dos_tareas_dice_que_revision_conjunta_lo_cierra(ledger):
    assert ledger.open(PHASES[0], 1) == "ok"
    assert record(ledger, 1, finding(grado="Important", tareas=["T-01", "T-02"]), tasks=PHASES[0])[0] == 0
    ledger.verdict(PHASES[0], 1, "gaps")
    for task in PHASES[0]:
        assert ledger.write("state", "--task", task, "--state", "cancelado")[0] == 0
    assert "revisión limpia que incluya juntas T-01, T-02" in ledger.archive("--fases-cerradas")
    ledger.round(["T-02", "T-01"], 2)
    ledger.archive("--fases-cerradas")
    assert ledger.live == 0


@pytest.mark.parametrize("closed", (True, False))
def test_review_dice_que_la_causa_es_el_tamano(ledger, closed):
    """Over the reading cap the writer names the size, and archives or says why archiving does not help."""
    closed_phase(ledger, [finding(grado="Important")], [])
    anchor = "**Veredicto del plugin**: gaps (T-01)" if closed else "> Ledger canónico."
    ledger.path.write_text(ledger.text.replace(anchor, anchor + "\n\n" + "relleno del registro\n" * 14000, 1),
                           encoding="utf-8")
    code, row = ledger.write("review", "--tasks", "T-04", "--attempt", 1, "--summary", "Fixture")
    assert (code, row["status"]) == (2, "ledger_budget")
    assert "262144" in row["message"]
    assert ("--apply" in row["message"] and "por encima" not in row["message"]) is closed
    if closed:
        ledger.archive("--fases-cerradas")
        assert ledger.open(["T-04"], 1) == "ok"


def test_la_orden_del_aviso_de_tamano_reduce_un_ledger_con_la_fase_cerrada(ledger):
    important = finding(grado="Important", gap="falla " * 60)
    closed_phase(ledger, [important], [important], [])
    before = ledger.path.stat().st_size
    warning = size_warning(ledger)
    # The shell expands `$HOME` and nothing else: the command works without `SHAREDKIT`.
    command = shlex.split(warning.split("`")[1].replace('"$HOME/', f'"{Path.home().as_posix()}/'))
    assert not any("$" in word for word in command)
    assert command[0] == "python3" and "--apply" in command
    done = subprocess.run([sys.executable, *command[1:]], capture_output=True, text=True, encoding="utf-8",
                          env={**os.environ, "PYTHONUTF8": "1"}, timeout=60, check=False)
    assert done.returncode == 0, done.stderr
    assert ledger.path.stat().st_size < before * 0.7
    assert "\n## Revisión de dos lentes" not in ledger.text


def test_la_orden_del_aviso_no_escribe_la_carpeta_personal(ledger, monkeypatch, tmp_path):
    """The notice is pasted into ledgers: under the home folder it says `$HOME`, under the project nothing."""
    monkeypatch.setattr(LINT, "__file__", str(tmp_path / "casa" / "kit" / "ledger-lint.py"))
    for name in ("HOME", "USERPROFILE"):
        monkeypatch.setenv(name, str(tmp_path / "casa"))
    monkeypatch.chdir(ledger.path.parent.parent)
    order = f'"{ledger.path.parent.name}" --fases-cerradas'
    for advice, expected in ((None, f'`python3 "$HOME/kit/ledger-lint.py" "{ledger.path.parent.name}/tasks.md"`'),
                             (LINT.consejo_de_archivado, f'`python3 "$HOME/kit/ledger-archive.py" {order}`')):
        warning = next(w for w in LINT.lint(str(ledger.path), umbral_bytes=10, consejo=advice)[1] if "ledger de " in w)
        assert expected in warning
        assert tmp_path.as_posix() not in warning and str(tmp_path) not in warning


def test_el_recibo_del_archivado_lista_los_menores_que_quedan(ledger):
    closed_phase(
        ledger,
        [finding(grado="Important"), finding(gap="nombre confuso"), finding(gap="mensaje sin clave", tareas=["T-02"]),
         finding(gap="falso", estado="rebatido"), finding(gap="ya corregido", estado="corregido")],
        [finding(gap="mensaje sin clave", tareas=["T-02"], estado="corregido"),
         finding(gap="sin límite", tareas=["T-03"], estado="deuda", correccion="se acepta")])
    plan = run(ARCHIVE, ledger.path.parent, "--fases-cerradas", "--json")
    receipt = json.loads(plan[1])
    left = [(m["tarea"], m["gap"], m["estado"], m["intento"]) for m in receipt["hallazgos_sin_cerrar"]]
    assert left == [("T-01", "nombre confuso", "pendiente", 1), ("T-03", "sin límite", "deuda", 2)]
    printed = ledger.archive("--fases-cerradas")
    assert "nombre confuso" in printed and "sin límite" in printed and "mensaje sin clave" not in printed


@pytest.mark.parametrize("states", (("pendiente", "corregido"), ("corregido", "pendiente"), ("deuda", "rebatido")))
def test_un_hallazgo_solo_lo_cierra_otro_de_una_revision_posterior(ledger, states):
    """Two findings with the same text and task in one review: the closed one does not hide the other."""
    same = [finding(gap="repetido", estado=state) for state in states]
    closed_phase(ledger, [finding(grado="Important"), *same], [])
    receipt = json.loads(run(ARCHIVE, ledger.path.parent, "--fases-cerradas", "--json")[1])
    left = [m["estado"] for m in receipt["hallazgos_sin_cerrar"]]
    assert left == [state for state in states if state in ("pendiente", "deuda")]


def test_el_recibo_lista_los_menores_de_una_tabla_antigua(ledger):
    group = list(PHASES[0])
    ledger.by_hand(1, group, "T-01")
    ledger.path.write_text(ledger.text.replace("| 1 | Important | falla | T-01 | corregido en abc1234 |",
                                               "| 1 | Minor | falla | T-01, T-02 | deuda aceptada: más tarde |"),
                           encoding="utf-8")
    ledger.by_hand(2, group)
    for task in group:
        assert ledger.write("state", "--task", task, "--state", "cancelado")[0] == 0
    receipt = json.loads(run(ARCHIVE, ledger.path.parent, "--fases-cerradas", "--json")[1])
    assert [(m["tarea"], m["estado"]) for m in receipt["hallazgos_sin_cerrar"]] == [("T-01, T-02", "deuda")]


@pytest.mark.parametrize("header, table, warned", (
    ("flujo: rapido\n", "", False),
    ("", "", True),
    ("flujo: completo\n", "", True),
    ("flujo: rapido\n", "## Resumen de progreso\n\n| Fase | Hechas |\n|---|---|\n| Uno | 0 |\n\n", True)))
def test_solo_se_pide_la_tabla_de_resumen_a_quien_la_lleva(ledger, header, table, warned):
    text = ledger.text.replace("flujo: rapido\n", header).replace("## Fase 1", table + "## Fase 1", 1)
    ledger.path.write_text(text, encoding="utf-8")
    assert any("Resumen de progreso" in w for w in LINT.lint(str(ledger.path))[1]) is warned


@pytest.mark.parametrize("field", ("gap", "correccion", "evidencia"))
def test_el_rechazo_nombra_el_hallazgo_y_el_campo_sin_repetir_el_texto(ledger, field):
    assert ledger.open(["T-01"], 1) == "ok"
    code, row = record(ledger, 1, finding(), finding(**{field: f"se registra {SECRET} en claro"}))
    assert (code, row["status"]) == (2, "unsafe_evidence")
    assert "hallazgo 2" in row["message"] and f"`{field}`" in row["message"]
    assert SECRET not in json.dumps(row) and "se registra" not in row["message"]


@pytest.mark.parametrize("field, args", (
    ("--summary", ("review", "--tasks", "T-01", "--attempt", "1", "--summary", SECRET)),
    ("--test", ("red", "--task", "T-01", "--test", SECRET, "--error", "x", "--date", "2026-12-01")),
    ("--error", ("red", "--task", "T-01", "--test", "x", "--error", SECRET, "--date", "2026-12-01"))))
def test_el_rechazo_de_un_argumento_lo_nombra(ledger, field, args):
    code, row = ledger.write(*args)
    assert (code, row["status"]) == (2, "unsafe_evidence")
    assert f"`{field}`" in row["message"] and SECRET not in json.dumps(row)


def correction_cells(text):
    return [LINT.split_fila_md(line)[4] for line in text.splitlines() if line.startswith("| ") and "x.py:3" in line]


def test_la_tabla_dice_el_estado_con_la_misma_palabra_que_admite_el_registro(ledger):
    assert ledger.open(["T-01"], 1) == "ok"
    states = list(LINT.ESTADOS_HALLAZGO)
    code, row = record(ledger, 1, *(finding(estado=state) for state in states))
    assert code == 0, row
    assert correction_cells(ledger.text) == states
    # What the table says can be written back as the next record.
    assert record(ledger, 1, *(finding(estado=cell) for cell in correction_cells(ledger.text)))[0] == 0


def test_un_estado_no_admitido_dice_cuales_lo_son(ledger):
    assert ledger.open(["T-01"], 1) == "ok"
    code, row = record(ledger, 1, finding(), finding(estado="aplazado"))
    assert (code, row["status"]) == (1, "invalid_record") and "hallazgo 2" in row["message"]
    assert all(state in row["message"] for state in LINT.ESTADOS_HALLAZGO)


def test_una_tabla_con_las_palabras_antiguas_se_lee_igual(ledger):
    assert ledger.open(["T-01"], 1) == "ok"
    assert record(ledger, 1, *(finding(estado=state, correccion="nota") for state in LINT.ESTADOS_HALLAZGO))[0] == 0
    now = ledger.text
    old = now
    for new, previous in OLD_WORDS.items():
        old = old.replace(f"| {new}: nota |", f"| {previous}: nota |")
    assert old != now
    ledger.path.write_text(old, encoding="utf-8")
    assert not [w for w in LINT.lint(str(ledger.path))[1] if "editados a mano" in w]
    assert LINT.decisiones(old) == LINT.decisiones(now)
    rows = [[LINT.gap_pendiente(f) for f in LINT.secciones_revision(text)[0]["filas"]] for text in (old, now)]
    assert rows[0] == rows[1] == [state == "pendiente" for state in LINT.ESTADOS_HALLAZGO]
    # A table edited by hand is still reported, with either vocabulary.
    ledger.path.write_text(old.replace("| deuda aceptada: nota |", "| corregido: nota |"), encoding="utf-8")
    assert [w for w in LINT.lint(str(ledger.path))[1] if "editados a mano" in w]
