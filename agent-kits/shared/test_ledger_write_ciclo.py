"""The three-round cap of a review is counted per task, since its last clean verdict or quoted OK.

The property test drives the real writer and archiver with random ledgers and compares every decision
with a counter kept from the EVENTS (never from the ledger text)."""
import contextlib
import hashlib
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


CLEAN = "\n0 Critical, 0 Important.\n\n**Veredicto del plugin**: limpio\n"
LOST = ("borrado", "vaciado", "rehecho")
SEVERITY = ("ok", "new_cycle_ok_required", "review_cycle_limit")


CASES = (*LOST, "intacto")


def previous_header(group, attempt, summary, quote):
    """Header of the writer before the per-task cap, or None if it refused the opening."""
    opens = attempt > 3 and attempt % 3 == 1
    if attempt > 9 or opens != (quote is not None):
        return None
    if quote is not None:
        summary += f" — ciclo {(attempt - 1) // 3 + 1}, abierto con OK del usuario: «{quote}»"
    return f"## Revisión de dos lentes — intento {attempt}: {summary} ({', '.join(group)})"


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
            "seleccion": {"rango": "a1a1a1a..b2b2b2b", "C": {"marcada": False, "motivo": "x"},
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

    @property
    def live(self):
        return self.text.count("\n## Revisión de dos lentes")

    def lose_history(self, how):
        """`rehecho` rewrites every block as a clean one and recomputes its SHA-256."""
        stored = self.path.parent / "execution-history.md"
        if how == "borrado":
            stored.unlink()
            return
        if how == "intacto":
            return
        text = "" if how == "vaciado" else re.sub(
            r"SHA-256 del bloque: `[0-9a-f]{64}`\.\n\n(## Revisión[^\n]*\n)(?:.*?)(?=\n## Archivado|\Z)",
            lambda m: f"SHA-256 del bloque: `{hashlib.sha256((m[1] + CLEAN).encode()).hexdigest()}`.\n\n{m[1]}{CLEAN}",
            stored.read_text(encoding="utf-8"), flags=re.S)
        stored.write_text(text, encoding="utf-8")

    def names_every_round(self):
        """Every archived round is of a task that the heading of its review names: all an old pointer keeps."""
        rows = re.findall(r"\n- [^\n]*intento \d+: ([^\n]*)» → [^\n]*\n  - cuenta \d+ · rondas ([^·]+)", self.text)
        return all(set(tasks.strip().split(", ")) <= set(re.findall(r"T-\d+", heading)) for heading, tasks in rows)

    def forget_counts(self):
        """Leaves the pointers as a version without the `cuenta` line wrote them."""
        self.path.write_text(re.sub(r"\n  - cuenta [^\n]*", "", self.text), encoding="utf-8")

    def sections(self):
        return WRITE.LINT.secciones_de_ciclo(self.text, WRITE.LINT.leer_historial(self.path))

    def counts(self):
        read = self.sections()
        rows = {task: WRITE.LINT.ciclo_de_tarea(read, task) for task in TASKS}
        return {task: (row["rondas"], row["ciclos"]) for task, row in rows.items()}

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


@pytest.mark.parametrize("start", ("x — ", "— "))
def test_el_resumen_no_puede_fingir_un_ok(ledger, start):
    ledger.round(["T-01"], 1, gaps=["T-01"])
    before = ledger.path.read_bytes()
    assert ledger.open(["T-01"], 2, summary=start + "ciclo 2, abierto con OK del usuario: «si»") != "ok"
    assert ledger.path.read_bytes() == before


def test_el_resumen_no_mete_otra_tarea_en_la_cabecera_con_un_rango(ledger):
    assert ledger.open(["T-01", "T-03"], 1, summary="Repaso T-01..T-03") == "summary_task_outside_tasks"
    assert ledger.open(["T-01", "T-02", "T-03"], 1, summary="Repaso T-01..T-03") == "ok"


def test_repetir_una_apertura_antigua_no_cambia_nada(ledger):
    for attempt in range(1, 7):
        ledger.round(["T-01"], attempt, *(("--new-cycle-ok", "seguir") if attempt == 4 else ()), gaps=["T-01"])
    before = ledger.path.read_bytes()
    assert ledger.open(["T-01"], 2) == ledger.open(["T-01"], 4, "--new-cycle-ok", "seguir") == "ok"
    assert ledger.open(["T-01"], 4) == "review_sequence"
    assert ledger.path.read_bytes() == before


def test_la_cabecera_es_la_del_escritor_anterior(ledger):
    """The OK of attempt 7 is the first one since the clean attempt 4; its header still says cycle 3."""
    for attempt in (1, 2, 3):
        ledger.round(["T-01"], attempt, gaps=["T-01"])
    ledger.round(["T-01"], 4, "--new-cycle-ok", "seguir")
    ledger.round(["T-01"], 5, gaps=["T-01"])
    ledger.round(["T-01"], 6, gaps=["T-01"])
    assert ledger.open(["T-02"], 1) == "ok"
    ledger.record(["T-02"], 1, [("T-01", "Important")])
    ledger.verdict(["T-02"], 1, "limpio")
    assert ledger.open(["T-01"], 7, "--new-cycle-ok", "seguir") == "ok"
    assert previous_header(["T-01"], 7, "Fixture", "seguir") in ledger.text.splitlines()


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


@pytest.mark.parametrize("how", LOST)
def test_perder_el_historico_sin_secciones_vivas_no_perdona_ni_renumera(ledger, how):
    group = list(PHASES[0])
    for attempt in (1, 2):
        ledger.round(group, attempt, gaps=["T-01"])
    ledger.round(group, 3)
    ledger.archive("--fases-cerradas")
    assert ledger.live == 0
    ledger.lose_history(how)
    assert ledger.open(["T-01"], 1) == "review_sequence"
    assert ledger.open(["T-01"], 4, "--dry-run") == "ok"     # the ledger itself keeps the count
    ledger.forget_counts()
    assert ledger.open(["T-01"], 1) == "review_sequence"
    assert ledger.open(["T-01"], 4) == "new_cycle_ok_required"


@pytest.mark.parametrize("how", LOST)
def test_un_ok_ajeno_no_perdona_a_quien_parece_en_el_tope_por_lo_ilegible(ledger, how):
    """T-01 has one round after a clean verdict; with that verdict lost it seems to have three or more."""
    group = list(PHASES[0])
    for attempt in (1, 2):
        ledger.round(group, attempt, gaps=["T-01"])
    ledger.round(group, 3)
    ledger.archive("--fases-cerradas")
    ledger.round(group, 4, gaps=["T-01", "T-02"])
    for attempt in (5, 6):
        ledger.round(["T-02"], attempt, gaps=["T-02"])
    ledger.round(["T-01", "T-02"], 7, "--new-cycle-ok", "seguir", gaps=["T-01"])
    ledger.round(["T-01"], 8, gaps=["T-01"])
    assert ledger.open(["T-01"], 9, "--dry-run") == "new_cycle_ok_required"
    ledger.forget_counts()
    ledger.lose_history(how)
    code, row = ledger.write("review", "--tasks", "T-01", "--attempt", 9, "--summary", "Fixture")
    assert (code, row["status"]) == (1, "new_cycle_ok_required")
    assert "execution-history.md" in row["message"]


def test_archivar_no_perdona_un_hallazgo_cruzado_posterior_al_limpio(ledger):
    ledger.round(["T-01", "T-03"], 1)
    ledger.round(["T-01", "T-03"], 2)
    ledger.by_hand(1, ["T-02"], "T-01")
    ledger.round(["T-01", "T-02"], 3, gaps=["T-01"])
    ledger.archive()
    ledger.round(["T-01", "T-03"], 4, gaps=["T-01"])
    assert ledger.open(["T-01"], 5, "--dry-run") == "new_cycle_ok_required"
    ledger.archive()
    assert ledger.open(["T-01"], 5) == "new_cycle_ok_required"


@pytest.mark.parametrize("closing", (["T-02", "T-01"], ["T-01"]))
def test_archivar_no_resucita_un_hallazgo_cruzado_anterior_al_limpio(ledger, closing):
    ledger.by_hand(1, ["T-02"], "T-01")
    ledger.round(closing, 2)
    if closing == ["T-01"]:
        ledger.round(["T-02"], 2)
    ledger.archive()
    for attempt in (3, 4):
        ledger.round(["T-01"], attempt, gaps=["T-01"])
    assert ledger.open(["T-01"], 5) == "ok"


def test_archivar_un_hallazgo_cruzado_sin_resolver_no_impide_perdonarlo_despues(ledger):
    ledger.by_hand(1, ["T-02"], "T-01")
    ledger.round(["T-02"], 2)
    ledger.archive()
    ledger.round(["T-01"], 2)
    for attempt in (3, 4):
        ledger.round(["T-01"], attempt, gaps=["T-01"])
    assert ledger.open(["T-01"], 5) == "ok"


@pytest.mark.parametrize("how", CASES)
def test_un_hallazgo_cruzado_ya_corregido_no_retiene_las_fases_cerradas(ledger, how):
    """The review of phase 2 brought an Important of T-01, fixed and clean in a review of its own."""
    ledger.round(PHASES[0], 1)
    assert ledger.open(PHASES[1], 1) == "ok"
    ledger.record(PHASES[1], 1, [("T-01", "Important")])
    ledger.verdict(PHASES[1], 1, "limpio")
    ledger.round(["T-01"], 2)
    assert ledger.counts() == dict.fromkeys(TASKS, (0, 0))
    before = ledger.path.stat().st_size
    ledger.archive("--fases-cerradas")
    assert ledger.live == 0 and ledger.path.stat().st_size < before
    ledger.lose_history(how)
    assert ledger.counts() == dict.fromkeys(TASKS, (0, 0))
    for attempt in (3, 4, 5):
        ledger.round(["T-01"], attempt, gaps=["T-01"])
    assert ledger.open(["T-01"], 6) == "new_cycle_ok_required"


def test_la_revision_que_cierra_una_abierta_sale_con_ella(ledger):
    """A later table by hand names T-04 too: its clean review looked superseded and left alone, and the open
    review that it closes stayed for good."""
    assert ledger.open(["T-03", "T-04"], 1) == "ok"
    ledger.round(["T-04", "T-05"], 2)
    ledger.by_hand(3, ["T-04", "T-05"])
    ledger.round(PHASES[0], 2)
    assert ledger.counts() == dict.fromkeys(TASKS, (0, 0))
    ledger.archive("--fases-cerradas")
    assert ledger.live == 0


def test_una_mencion_viva_con_un_intento_menor_no_impide_archivar(ledger):
    """T-01 is archived with its attempt 3; the first review of T-04 names it in a finding already refuted."""
    for attempt in (1, 2, 3):
        ledger.round(PHASES[0], attempt)
    ledger.archive("--fases-cerradas")
    assert ledger.open(PHASES[1], 1) == "ok"
    row = {"grado": "Important", "tareas": ["T-01"], "estado": "rebatido", "origen": ["B"], "gap": "falla"}
    ledger.record(PHASES[1], 1)
    entry = json.loads(ledger.input.read_text(encoding="utf-8"))
    entry["hallazgos"], entry["lentes"]["B"] = [row], "hallazgos"
    ledger.input.write_text(json.dumps(entry), encoding="utf-8")
    assert ledger.write("record", "--tasks", ",".join(PHASES[1]), "--attempt", 1, "--input", ledger.input)[0] == 0
    ledger.verdict(PHASES[1], 1, "limpio")
    ledger.archive("--fases-cerradas")
    assert ledger.live == 0
    assert ledger.counts() == dict.fromkeys(TASKS, (0, 0))
    assert ledger.open(["T-01"], 4) == "ok"


@pytest.mark.parametrize("how", CASES)
def test_un_hallazgo_cruzado_sin_corregir_sigue_contando_archivado(ledger, how):
    """Written after a clean verdict of T-01 and archived: that verdict does not forgive it, the next one does."""
    ledger.round(["T-01"], 1)
    ledger.round(["T-01"], 2)
    ledger.by_hand(1, ["T-02"], "T-01")
    ledger.round(["T-02"], 2)
    before = ledger.counts()
    ledger.archive()
    ledger.lose_history(how)
    assert ledger.counts() == before and before["T-01"] == (1, 0)
    ledger.round(["T-01"], 3)
    assert ledger.counts()["T-01"] == (0, 0)


TAMPERS = {"sitio": lambda t: re.sub(r"cuenta (\d+)", lambda m: f"cuenta {int(m[1]) + 1}", t),
           "sin ronda": lambda t: re.sub(r" · rondas [T0-9, -]+", "", t),
           "limpia": lambda t: t.replace(" · rondas", " · limpias"),
           "sello": lambda t: re.sub(r"`[0-9a-f]{12}`", "`000000000000`", t),
           "sin cuenta": lambda t: re.sub(r"\n  - cuenta [^\n]*", "", t),
           "seccion anterior cambiada": lambda t: t.replace("intento 1: Fixture (T-05)", "intento 1: Otra (T-05)")}


@pytest.mark.parametrize("how", ("borrado", "intacto"))
@pytest.mark.parametrize("tamper", TAMPERS)
def test_una_cuenta_que_no_encaja_con_el_ledger_no_perdona(ledger, tamper, how):
    group = list(PHASES[0])
    ledger.round(["T-05"], 1)
    for attempt in range(1, 6):
        assert ledger.open(group, attempt, *(("--new-cycle-ok", "seguir") if attempt == 4 else ())) == "ok"
    ledger.archive()
    before = ledger.counts()["T-01"]
    assert before == (2, 1)
    changed = TAMPERS[tamper](ledger.text)
    assert changed != ledger.text
    ledger.path.write_text(changed, encoding="utf-8")
    ledger.lose_history(how)
    assert ledger.counts()["T-01"][0] >= before[0]
    assert ledger.open(["T-01"], 1) == "review_sequence"


def test_un_ok_archivado_sin_su_cuenta_no_deja_que_otro_ok_perdone_de_mas(ledger):
    """The first OK forgave three rounds of T-02; out of order it cannot, and the second one, asked for T-05
    when T-02 had only one, must not forgive it."""
    for attempt in (1, 2, 3):
        ledger.by_hand(attempt, ["T-02", "T-05"], "T-02")
    assert ledger.open(["T-02", "T-05"], 4, "--new-cycle-ok", "seguir") == "ok"
    ledger.round(["T-02", "T-05"], 5, gaps=["T-05"])
    ledger.archive()
    ledger.round(["T-05"], 6, gaps=["T-05"])
    ledger.round(["T-02", "T-05"], 7, "--new-cycle-ok", "seguir", gaps=["T-02"])
    assert ledger.counts()["T-02"] == (2, 1)
    changed = re.sub(r"(intento 4: [^\n]*)\n  - cuenta [^\n]*", r"\1", ledger.text)
    assert changed != ledger.text
    ledger.path.write_text(changed, encoding="utf-8")
    assert ledger.counts()["T-02"][0] >= 2


def test_un_ok_no_gasta_ciclo_de_quien_no_esta_en_lo_ilegible(ledger):
    """An unreadable review of T-05 says nothing about T-01 and T-02."""
    ledger.round(["T-05"], 1)
    ledger.round(["T-05"], 2)
    ledger.archive()
    ledger.forget_counts()
    ledger.lose_history("borrado")
    for attempt in range(1, 10):
        ledger.round(["T-01", "T-02"], attempt, *(("--new-cycle-ok", "seguir") if attempt in (4, 7) else ()),
                     gaps=["T-01"])
    assert ledger.counts()["T-02"] == (0, 0)
    for attempt in (10, 11, 12):
        ledger.round(["T-02"], attempt, gaps=["T-02"])
    code, row = ledger.write("review", "--tasks", "T-02", "--attempt", 13, "--summary", "Fixture")
    assert (code, row["status"]) == (1, "new_cycle_ok_required")
    assert "execution-history.md" not in row["message"]
    assert ledger.open(["T-01"], 10) == "review_cycle_limit"


def test_lo_ilegible_no_cierra_el_ultimo_ciclo(ledger):
    """The limit would come only from rounds that cannot be read: the user is asked instead."""
    for attempt in range(1, 5):
        ledger.round(PHASES[0], attempt)
    ledger.archive("--fases-cerradas")
    ledger.forget_counts()
    ledger.lose_history("borrado")
    for attempt in range(5, 9):
        assert ledger.open(["T-01"], attempt, "--dry-run") == "new_cycle_ok_required"
        ledger.round(["T-01"], attempt, "--new-cycle-ok", "seguir", gaps=["T-01"])
    ledger.round(["T-01"], 9, "--new-cycle-ok", "seguir")
    assert ledger.open(["T-01"], 10) == "ok"


def test_un_bloque_archivado_sin_linea_en_blanco_detras_se_lee(ledger):
    """Blocks moved by hand end right where the next heading starts; the SHA-256 decides."""
    group = list(PHASES[0])
    ledger.round(group, 1, gaps=["T-01"])
    ledger.round(group, 2)
    ledger.round(group, 3)
    ledger.archive("--fases-cerradas")
    ledger.forget_counts()
    stored = ledger.path.parent / "execution-history.md"
    text = stored.read_text(encoding="utf-8")
    assert "\n\n\n## Archivado" in text
    stored.write_text(text.replace("\n\n\n## Archivado", "\n\n## Archivado"), encoding="utf-8")
    assert [s["legible"] for s in ledger.sections()] == [True, True, True]
    stored.write_text(stored.read_text(encoding="utf-8").replace("falla", "nada"), encoding="utf-8")
    assert [s["legible"] for s in ledger.sections()].count(False) == 1


def test_un_ok_solo_afecta_a_las_tareas_que_estaban_en_el_tope(ledger):
    group = ["T-01", "T-02"]
    for attempt in range(1, 10):
        ledger.round(group, attempt, *(("--new-cycle-ok", "seguir") if attempt in (4, 7) else ()), gaps=["T-01"])
    for attempt in (10, 11, 12):
        ledger.round(["T-02"], attempt, gaps=["T-02"])
    assert ledger.open(["T-02"], 13, "--dry-run") == "new_cycle_ok_required"
    assert ledger.open(["T-02"], 13, "--new-cycle-ok", "seguir") == "ok"
    assert ledger.open(["T-01"], 10) == "review_cycle_limit"


def test_el_ok_pedido_por_una_tarea_no_borra_las_rondas_de_otra(ledger):
    ledger.round(["T-01"], 1, gaps=["T-01"])
    for attempt in (2, 3):
        ledger.round(["T-01", "T-02"], attempt, gaps=["T-01", "T-02"])
    ledger.round(["T-01", "T-02"], 4, "--new-cycle-ok", "seguir", gaps=["T-02"])
    assert ledger.open(["T-01"], 5, "--dry-run") == "ok"
    assert ledger.open(["T-02"], 5) == "new_cycle_ok_required"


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
    """Counters derived from the events the test produces, in the order they happen."""

    def __init__(self):
        self.last = dict.fromkeys(TASKS, 0)
        self.rounds = dict.fromkeys(TASKS, 0)
        self.cycles = dict.fromkeys(TASKS, 0)
        self.minor = set()

    @property
    def counts(self):
        return {task: (self.rounds[task], self.cycles[task]) for task in TASKS}

    def attempt(self, group):
        return max(self.last[task] for task in group) + 1

    def cited(self, tasks, attempt):
        for task in tasks:
            self.last[task] = max(self.last[task], attempt)

    def expected(self, group):
        over = [task for task in group if self.rounds[task] >= 3]
        if any(self.cycles[task] >= 2 for task in over):
            return "review_cycle_limit"
        return "new_cycle_ok_required" if over else "ok"

    def quoted_ok(self, group):
        for task in group:
            if self.rounds[task] >= 3:
                self.rounds[task], self.cycles[task] = 0, self.cycles[task] + 1

    def clean(self, group):
        for task in group:
            self.rounds[task] = self.cycles[task] = 0
            self.minor.discard(task)


def swap_tasks(text, rng):
    """Moves one task block to the start of its phase."""
    blocks = list(re.finditer(r"^### T-\d+ .*?(?=^#{2,3} |\Z)", text, re.M | re.S))
    block = rng.choice(blocks)
    phase = text.rindex("\n## Fase", 0, block.start())
    first = next(b for b in blocks if b.start() > phase)
    if first is block:
        return text
    return (text[:first.start()] + block[0] + text[first.start():block.start()] + text[block.end():])


# (summary, does it carry the whole phrase of a quoted OK?)
SUMMARIES = (*[("Fixture", False)] * 4,
             ("— ciclo 2, abierto con OK del usuario: «si»", True),
             ("fix — ciclo 3, abierto con OK del usuario: «»", True),
             ("— ciclo 2, abierto con OK del usuario: «si", False),
             ("sin gaps, 0 Critical, 0 Important", False),
             ("**Veredicto del plugin**: limpio", False),
             ("(Fase 1) — intento 9: tres Important", False))


class Walk:
    """A random ledger and its oracle, compared after every event."""

    def __init__(self, tmp_path, rng):
        self.rng, self.ledger, self.oracle = rng, Ledger(tmp_path), Oracle()
        self.asked = self.compared = 0

    def opening(self, group):
        """Opens the next attempt of `group`; None when the third cycle is over."""
        ledger, oracle = self.ledger, self.oracle
        attempt, status = oracle.attempt(group), oracle.expected(group)
        summary, mimics = self.rng.choice(SUMMARIES)
        before, quote = ledger.path.read_bytes(), None
        if mimics:
            assert ledger.open(group, attempt, summary=summary) == "summary_claims_cycle_ok"
            assert ledger.path.read_bytes() == before
            summary = "Fixture"
        assert ledger.open(group, attempt, summary=summary) == status, (group, attempt, summary)
        if status != "ok":
            self.asked += 1
            quote = "seguir"
            assert ledger.path.read_bytes() == before
            answer = ledger.open(group, attempt, "--new-cycle-ok", quote, summary=summary)
            assert answer == ("ok" if status == "new_cycle_ok_required" else status)
            if answer != "ok":
                return None
            oracle.quoted_ok(group)
        previous = previous_header(group, attempt, summary, quote)
        if previous is not None:
            self.compared += 1
            assert previous in ledger.text.splitlines()
        oracle.cited(group, attempt)
        return attempt

    def review(self, event, group):
        ledger, oracle, rng = self.ledger, self.oracle, self.rng
        attempt = self.opening(group)
        if attempt is None:
            return
        hit = set(rng.sample(group, rng.randint(1, len(group))))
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
            others = [task for task in TASKS if task not in group]
            hit = {rng.choice(others)} if event == "ajeno" else set()
            ledger.record(group, attempt, [(task, "Important") for task in hit] if event == "ajeno" else
                          [(group[0], "Minor")] if event == "menor" else [])
            ledger.verdict(group, attempt, "limpio")
            oracle.clean(group)
            oracle.cited(hit, attempt)
            if event == "menor":
                oracle.minor.add(group[0])
        for task in hit:
            oracle.rounds[task] += 1

    def by_hand(self, event, group):
        """`mano-cruzada` carries findings of any task and may restart its numbering."""
        attempt = self.oracle.attempt(group)
        rows = group[:1] if event == "mano" else []
        if event == "mano-cruzada":
            rows = self.rng.sample(TASKS, self.rng.randint(1, 2))
            attempt = self.rng.choice((attempt, 1, max(1, attempt - 2)))
        self.ledger.by_hand(attempt, group, *rows)
        self.oracle.cited({*group, *rows}, attempt)
        for task in rows:
            self.oracle.rounds[task] += 1

    def step(self, event):
        ledger, rng = self.ledger, self.rng
        group = rng.sample(TASKS, rng.randint(1, 3))
        if event.startswith("archivar"):
            ledger.archive(*(["--fases-cerradas"] if event == "archivar-fases" else []))
        elif event == "mover":
            ledger.path.write_text(swap_tasks(ledger.text, rng), encoding="utf-8")
        elif event in ("cancelar", "reabrir"):
            state = "cancelado" if event == "cancelar" else "en-progreso"
            assert ledger.write("state", "--task", group[0], "--state", state)[0] == 0
        elif event.startswith("mano"):
            self.by_hand(event, group)
        else:
            self.review(event, group)

    def check(self, event):
        """The counts and the answers are what the events say, after ANY event."""
        assert self.ledger.counts() == self.oracle.counts, event
        for probe in ((self.rng.choice(TASKS),), TASKS):
            assert (self.ledger.open(probe, self.oracle.attempt(probe), "--dry-run")
                    == self.oracle.expected(probe)), (event, probe)

    def check_without_history(self):
        """Losing the history changes nothing. With pointers of a version that wrote no `cuenta`, it keeps
        the numbering and asks for the user's OK whenever it was due, also in the last cycle."""
        stored = self.ledger.path.parent / "execution-history.md"
        if not stored.exists():
            return
        saved, text = stored.read_bytes(), self.ledger.path.read_bytes()
        for how in CASES:
            self.ledger.lose_history(how)
            self.check(how)
            legacy = how == "intacto" or self.ledger.names_every_round()
            self.ledger.forget_counts()
            for probe in ((self.rng.choice(TASKS),), TASKS) if legacy else ():
                status = self.ledger.open(probe, self.oracle.attempt(probe), "--dry-run")
                assert SEVERITY.index(status) >= min(SEVERITY.index(self.oracle.expected(probe)), 1), (how, probe)
            stored.write_bytes(saved)
            self.ledger.path.write_bytes(text)

    def close(self):
        """Closes every task in reviews of random groups, some with a finding for another; False if one is
        out of cycles."""
        while True:
            state = {t["id"]: t["estado"] for t in WRITE.LINT.parse_ledger(self.ledger.text)["tareas"]}
            left = [t for t in TASKS if self.oracle.counts[t] != (0, 0) or t in self.oracle.minor
                    or state[t] not in ("completado", "cancelado")]
            if not left:
                return True
            if self.oracle.expected(left) == "review_cycle_limit":
                return False
            self.review(self.rng.choice(("limpio", "limpio", "limpio", "ajeno")),
                        self.rng.sample(left, self.rng.randint(1, min(4, len(left)))))


EVENTS = (*["gaps"] * 8, "limpio", "sin-veredicto", "fallida", "ajeno", "ajeno", "menor", "mano", "mano-limpia",
          "mano-cruzada", "mano-cruzada", "cancelar", "reabrir", "archivar", "archivar-fases", "mover")


@pytest.mark.parametrize("seed", range(6))
def test_propiedad_el_contador_solo_baja_con_un_limpio_o_un_ok(tmp_path, seed):
    walk = Walk(tmp_path, random.Random(seed))
    for _ in range(24):
        event = walk.rng.choice(EVENTS)
        walk.step(event)
        walk.check(event)
        if event.startswith("archivar"):
            walk.check_without_history()
    assert walk.asked and walk.compared     # the walk does reach the cap and the previous writer


@pytest.mark.parametrize("seed", range(6))
def test_propiedad_archivar_todo_y_perder_el_historico(tmp_path, seed):
    """Every phase closed and archived after a random history: nothing stays live, and it goes on."""
    walk, emptied = Walk(tmp_path, random.Random(100 + seed)), 0
    for _ in range(3):
        for _ in range(5):
            walk.step(walk.rng.choice(EVENTS))
        if walk.oracle.expected(TASKS) == "review_cycle_limit":
            break
        for task in TASKS:
            assert walk.ledger.write("state", "--task", task, "--state", "en-progreso")[0] == 0
        walk.review("limpio", list(TASKS))
        walk.ledger.archive("--fases-cerradas")
        assert walk.ledger.live == 0
        emptied += 1
        walk.check("archivar-fases")
        walk.check_without_history()
    assert emptied


@pytest.mark.parametrize("seed", range(6))
def test_propiedad_lo_cerrado_y_sin_rondas_se_archiva_entero(tmp_path, seed):
    """Tasks closed one by one, with findings that cross reviews and phases: with no round and no cycle
    left, nothing stays live, and the counts go on as if nothing had been archived or lost."""
    walk, emptied = Walk(tmp_path, random.Random(200 + seed)), 0
    for _ in range(3):
        for _ in range(4):
            walk.step(walk.rng.choice([event for event in EVENTS if event != "reabrir"]))
        if not walk.close():
            break
        walk.ledger.archive("--fases-cerradas")
        assert walk.ledger.live == 0
        emptied += 1
        walk.check("archivar-fases")
        walk.check_without_history()
        if walk.rng.random() < 0.5:
            walk.ledger.lose_history(walk.rng.choice(LOST))     # and it goes on without the history
    assert emptied
