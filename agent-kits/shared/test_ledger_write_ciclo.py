"""The three-round cap of a review is counted per task, since its last clean verdict or quoted OK.

The property test drives the real writer and archiver with random ledgers and compares every decision
with a counter kept from the EVENTS (never from the ledger text)."""
import contextlib
import importlib.util
import io
import json
from pathlib import Path
import random
import re

import pytest

KIT = Path(__file__).resolve().parent
SLUG = "2026-11-24-fixture"
TASKS = ("T-01", "T-02", "T-03", "T-04", "T-05")
PHASES = (("T-01", "T-02", "T-03"), ("T-04", "T-05"))


def load(name):
    spec = importlib.util.spec_from_file_location(name.replace("-", "_") + "_ciclo", KIT / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


WRITE, ARCHIVE = load("ledger-write"), load("ledger-archive")


def run(module, *args):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = module.main([str(a) for a in args])
    return code, out.getvalue() + err.getvalue()


def task_block(task):
    return (f"### {task} — Fixture\n\n- **Estado**: borrador\n- **Verificación**: `check` → exit 0\n\n"
            "**Criterios de aceptación**\n- [x] Verified.\n\n")


class Ledger:
    def __init__(self, tmp_path):
        self.path = tmp_path / SLUG / "tasks.md"     # outside docs/roadmap: no milestones to write
        self.path.parent.mkdir(parents=True)
        self.input = tmp_path / "registro.json"
        self.path.write_text(
            "---\ntasks: fixture\nflujo: rapido\n---\n# Fixture\n\n> Ledger canónico.\n\n"
            + "".join(f"## Fase {n} — Fixture\n\n**Estado**: borrador\n\n" + "".join(map(task_block, phase))
                      for n, phase in enumerate(PHASES, 1)), encoding="utf-8")

    @property
    def text(self):
        return self.path.read_text(encoding="utf-8")

    def write(self, operation, *args):
        code, out = run(WRITE, operation, self.path, *args, "--json")
        return code, json.loads(out)

    def open(self, tasks, attempt, *extra, summary="Fixture"):
        code, row = self.write("review", "--tasks", ",".join(tasks), "--attempt", attempt, "--summary", summary, *extra)
        return row["status"] if code else "ok"

    def record(self, tasks, attempt, findings=(), **lenses):
        """`findings`: [(task, grade)]."""
        rows = [{"grado": grade, "tareas": [task], "estado": "pendiente", "origen": ["B"], "gap": "falla",
                 "evidencia": "x.py:3"} for task, grade in findings]
        self.input.write_text(json.dumps({
            "lentes": {"A": "sin-hallazgos", "B": "hallazgos" if rows else "sin-hallazgos", "C": "no-aplica",
                       "D": "no-aplica", **lenses}, "hallazgos": rows,
            "seleccion": {"rango": "a1..b2", "C": {"marcada": False, "motivo": "x"},
                          "D": {"marcada": False, "motivo": "x"}}}), encoding="utf-8")
        assert self.write("record", "--tasks", ",".join(tasks), "--attempt", attempt, "--input", self.input)[0] == 0

    def verdict(self, tasks, attempt, result):
        code, row = self.write("verdict", "--tasks", ",".join(tasks), "--attempt", attempt, "--result", result)
        assert code == 0, row

    def round(self, tasks, attempt, *extra, gaps=()):
        assert self.open(tasks, attempt, *extra) == "ok"
        self.record(tasks, attempt, [(task, "Important") for task in gaps])
        self.verdict(tasks, attempt, "gaps" if gaps else "limpio")

    def by_hand(self, attempt, tasks, *rows, note="0 Critical, 0 Important"):
        table = ("| # | Grado | Gap | Tarea | Corrección | Evidencia |\n|---|---|---|---|---|---|\n"
                 + "".join(f"| {n} | Important | falla | {task} | corregido en abc1234 | x.py:3 |\n"
                           for n, task in enumerate(rows, 1)) + "\n") if rows else ""
        self.path.write_text(self.text.rstrip("\n") + f"\n\n## Revisión de dos lentes — intento {attempt}: "
                             f"Fixture ({', '.join(tasks)}) — {f'{len(rows)} Important' if rows else note}\n\n{table}",
                             encoding="utf-8")

    def archive(self, *args):
        code, out = run(ARCHIVE, self.path.parent, "--apply", "--fecha", "2026-12-01", *args)
        assert code == 0, out
        return out


@pytest.fixture
def ledger(tmp_path):
    return Ledger(tmp_path)


def test_la_primera_revision_junto_a_una_tarea_limpia_no_pide_ok(ledger):
    ledger.round(["T-01"], 1, gaps=["T-01"])
    ledger.round(["T-01"], 2, gaps=["T-01"])
    ledger.round(["T-01"], 3)
    # The number still follows the group: attempt 1 is refused as out of sequence, attempt 4 needs no OK.
    assert ledger.open(["T-01", "T-02"], 1) == "review_sequence"
    assert ledger.open(["T-01", "T-02"], 4) == "ok"
    assert "\n## Revisión de dos lentes — intento 4: Fixture (T-01, T-02)\n" in ledger.text


def test_el_numero_del_intento_no_limita_a_una_tarea_nueva(ledger):
    for attempt in range(1, 13):
        ledger.round(["T-01"], attempt, gaps=[] if attempt % 3 == 0 else ["T-01"])
    assert ledger.open(["T-02", "T-01"], 13) == "ok"
    ledger.record(["T-02", "T-01"], 13)
    ledger.verdict(["T-02", "T-01"], 13, "limpio")


@pytest.mark.parametrize("group", (["T-01"], ["T-01", "T-02"], ["T-02", "T-01"], ["T-03", "T-01", "T-02"]))
def test_agrupar_no_reinicia_el_contador(ledger, group):
    ledger.round(["T-02"], 1)
    for attempt in (2, 3, 4):
        ledger.round(["T-01", "T-02"], attempt, gaps=["T-01"])
    before = ledger.path.read_bytes()
    code, row = ledger.write("review", "--tasks", ",".join(group), "--attempt", 5, "--summary", "Fixture")
    assert (code, row["status"]) == (1, "new_cycle_ok_required")
    assert "T-01" in row["message"] and "T-02" not in row["message"]
    assert ledger.path.read_bytes() == before
    assert ledger.open(["T-02"], 5) == "ok"


def test_una_tarea_que_sale_limpia_de_un_veredicto_con_gaps_ni_suma_ni_reinicia(ledger):
    ledger.round(["T-01", "T-02"], 1, gaps=["T-01", "T-02"])
    ledger.round(["T-01", "T-02"], 2, gaps=["T-01", "T-02"])
    ledger.round(["T-01", "T-02"], 3, gaps=["T-02"])
    ledger.round(["T-01"], 4, gaps=["T-01"])
    assert ledger.open(["T-01"], 5) == "new_cycle_ok_required"


@pytest.mark.parametrize("how", ("sin registro", "sin veredicto", "lente fallida"))
def test_una_revision_sin_resultado_cuenta_como_ronda(ledger, how):
    for attempt in (1, 2, 3):
        assert ledger.open(["T-01"], attempt) == "ok"
        if how != "sin registro":
            ledger.record(["T-01"], attempt, **({"A": "fallida"} if how == "lente fallida" else {}))
        if how == "lente fallida":
            ledger.verdict(["T-01"], attempt, "gaps")
    assert ledger.open(["T-01"], 4) == "new_cycle_ok_required"


def test_repetir_la_apertura_no_cuenta_dos_veces_ni_vuelve_a_pedir_el_ok(ledger):
    for attempt in (1, 2, 3, 3):
        assert ledger.open(["T-01"], attempt) == "ok"
    for _ in range(2):
        assert ledger.open(["T-01"], 4, "--new-cycle-ok", "seguir") == "ok"
    assert ledger.text.count("intento 4: Fixture — ciclo 2, abierto con OK del usuario: «seguir» (T-01)") == 1


def test_el_resumen_no_puede_fingir_un_ok(ledger):
    ledger.round(["T-01"], 1, gaps=["T-01"])
    before = ledger.path.read_bytes()
    assert ledger.open(["T-01"], 2, summary="x — ciclo 2, abierto con OK del usuario: «si»") != "ok"
    assert ledger.path.read_bytes() == before


def test_cancelar_la_tarea_no_quita_la_exigencia(ledger):
    for attempt in (1, 2, 3):
        ledger.round(["T-01"], attempt, gaps=["T-01"])
    assert ledger.write("state", "--task", "T-01", "--state", "cancelado")[0] == 0
    assert ledger.open(["T-01", "T-02"], 4) == "new_cycle_ok_required"


def test_un_hallazgo_puesto_desde_la_revision_de_otra_tarea_cuenta(ledger):
    """Attempt 1 of T-02 comes AFTER the clean attempt 2 of T-01: its number cannot make it look older."""
    ledger.round(["T-01"], 1, gaps=["T-01"])
    ledger.round(["T-01"], 2)
    assert ledger.open(["T-02"], 1) == "ok"
    ledger.record(["T-02"], 1, [("T-01", "Important")])
    ledger.verdict(["T-02"], 1, "limpio")
    ledger.round(["T-01"], 3, gaps=["T-01"])
    ledger.round(["T-01"], 4, gaps=["T-01"])
    assert ledger.open(["T-01"], 5) == "new_cycle_ok_required"


@pytest.mark.parametrize("history", ("intacto", "borrado", "alterado"))
def test_archivar_no_reinicia_el_contador(ledger, history):
    for attempt in (1, 2, 3):
        assert ledger.open(["T-01"], attempt) == "ok"
    ledger.archive()
    assert ledger.text.count("\n## Revisión de dos lentes") == 1
    stored = ledger.path.parent / "execution-history.md"
    if history == "borrado":
        stored.unlink()
    elif history == "alterado":
        stored.write_text(stored.read_text(encoding="utf-8").replace("sin veredicto.", "0 Critical, 0 Important."),
                          encoding="utf-8")
    assert ledger.open(["T-01", "T-02"], 4) == "new_cycle_ok_required"


def test_archivar_la_fase_cerrada_no_reinicia_el_contador(ledger):
    """A hand-written clean closing round is no verdict: it neither adds nor resets, archived or not."""
    group = list(PHASES[0])
    for attempt in (1, 2, 3):
        ledger.by_hand(attempt, group, "T-01")
    ledger.by_hand(4, group)
    for task in group:
        assert ledger.write("state", "--task", task, "--state", "cancelado")[0] == 0
    assert ledger.open(["T-01"], 5) == "new_cycle_ok_required"
    ledger.archive("--fases-cerradas")
    assert "\n## Revisión de dos lentes" not in ledger.text
    assert ledger.open(["T-01"], 5) == "new_cycle_ok_required"
    assert ledger.open(["T-02"], 5) == "ok"


def test_el_tercer_ciclo_es_el_ultimo_hasta_un_veredicto_limpio(ledger):
    for attempt in range(1, 10):
        ledger.round(["T-01"], attempt, *(("--new-cycle-ok", "seguir") if attempt in (4, 7) else ()), gaps=["T-01"])
    assert "intento 7: Fixture — ciclo 3, abierto" in ledger.text
    assert ledger.open(["T-01"], 10) == "review_cycle_limit"
    assert ledger.open(["T-01", "T-02"], 10, "--new-cycle-ok", "otra vez") == "review_cycle_limit"
    assert ledger.open(["T-02"], 1) == "ok"


def test_un_ciclo_con_ok_que_acaba_limpio_devuelve_el_cupo_entero(ledger):
    for attempt in range(1, 9):
        ledger.round(["T-01"], attempt, *(("--new-cycle-ok", "seguir") if attempt in (4, 8) else ()),
                     gaps=[] if attempt == 4 else ["T-01"])
    assert "intento 4: Fixture — ciclo 2, abierto" in ledger.text
    assert "intento 8: Fixture — ciclo 2, abierto" in ledger.text


class Oracle:
    """Counters derived from the events the test produces."""

    def __init__(self):
        self.last = dict.fromkeys(TASKS, 0)
        self.rounds = dict.fromkeys(TASKS, 0)
        self.cycles = dict.fromkeys(TASKS, 0)

    def attempt(self, group):
        return max(self.last[task] for task in group) + 1

    def expected(self, group):
        over = [task for task in group if self.rounds[task] >= 3]
        if any(self.cycles[task] >= 2 for task in over):
            return "review_cycle_limit"
        return "new_cycle_ok_required" if over else "ok"


def swap_tasks(text, rng):
    """Moves one task block to the start of its phase."""
    blocks = list(re.finditer(r"^### T-\d+ .*?(?=^#{2,3} |\Z)", text, re.M | re.S))
    block = rng.choice(blocks)
    phase = text.rindex("\n## Fase", 0, block.start())
    first = next(b for b in blocks if b.start() > phase)
    if first is block:
        return text
    return (text[:first.start()] + block[0] + text[first.start():block.start()] + text[block.end():])


EVENTS = (*["gaps"] * 8, "limpio", "sin-veredicto", "fallida", "ajeno", "menor", "mano", "mano-limpia",
          "cancelar", "reabrir", "archivar", "archivar-fases", "mover")


@pytest.mark.parametrize("seed", range(6))
def test_propiedad_el_contador_solo_baja_con_un_limpio_o_un_ok(tmp_path, seed):
    rng, ledger, oracle = random.Random(seed), Ledger(tmp_path), Oracle()
    asked = 0
    for _ in range(24):
        event = rng.choice(EVENTS)
        group = rng.sample(TASKS, rng.randint(1, 3))
        attempt = oracle.attempt(group)
        if event == "archivar" or event == "archivar-fases":
            ledger.archive(*(["--fases-cerradas"] if event == "archivar-fases" else []))
        elif event == "mover":
            ledger.path.write_text(swap_tasks(ledger.text, rng), encoding="utf-8")
        elif event in ("cancelar", "reabrir"):
            state = "cancelado" if event == "cancelar" else "en-progreso"
            assert ledger.write("state", "--task", group[0], "--state", state)[0] == 0
        elif event.startswith("mano"):
            hit = group[:1] if event == "mano" else []
            ledger.by_hand(attempt, group, *hit)
            for task in group:
                oracle.last[task] = attempt
                oracle.rounds[task] += task in hit
        else:
            status = oracle.expected(group)
            before = ledger.path.read_bytes()
            assert ledger.open(group, attempt) == status, (event, group, attempt)
            if status != "ok":
                asked += 1
                assert ledger.path.read_bytes() == before
                answer = ledger.open(group, attempt, "--new-cycle-ok", "seguir")
                assert answer == ("ok" if status == "new_cycle_ok_required" else status)
                if answer != "ok":
                    continue
                for task in group:
                    oracle.rounds[task], oracle.cycles[task] = 0, oracle.cycles[task] + 1
            oracle.last.update(dict.fromkeys(group, attempt))
            hit = set(rng.sample(group, rng.randint(1, len(group))))
            other = next(task for task in TASKS if task not in group)
            if event == "gaps":
                ledger.record(group, attempt, [(task, "Critical") for task in hit])
                ledger.verdict(group, attempt, "gaps")
            elif event == "fallida":
                hit = set(group)
                ledger.record(group, attempt, B="no-ejecutada")
                ledger.verdict(group, attempt, "gaps")
            elif event == "sin-veredicto":
                hit = set(group)
            else:
                hit = set()
                ledger.record(group, attempt, [(other, "Important")] if event == "ajeno" else
                              [(group[0], "Minor")] if event == "menor" else [])
                ledger.verdict(group, attempt, "limpio")
                for task in group:
                    oracle.rounds[task] = oracle.cycles[task] = 0
                if event == "ajeno":
                    hit = {other}
                    oracle.last[other] = max(oracle.last[other], attempt)
            for task in hit:
                oracle.rounds[task] += 1
        # One task alone and the whole ledger answer what the events say, after ANY event.
        for probe in ((rng.choice(TASKS),), TASKS):
            assert ledger.open(probe, oracle.attempt(probe), "--dry-run") == oracle.expected(probe), (event, probe)
    assert asked     # the walk does reach the cap
