"""Task handoffs through the public plugin entry points."""
import datetime
import re
import importlib.util
import json
from pathlib import Path
import subprocess
import sys

import pytest

KIT = Path(__file__).resolve().parent
# Copias literales fijas de ledgers reales (b22dcba): el ledger vivo se archiva, cambia de estado o se renombra.
COPIES = KIT.parents[1] / "tests" / "fixtures" / "ledger-copies"
SLUG = "2026-11-24-fixture"
BASE = """# Fixture

> Ledger canónico.

## Resumen de progreso

| Fase | Completadas | Total | Progreso |
|---|---|---|---|
| Fase 1 — Fixture | 0 | 2 | 0.0% |
| **TOTAL** | **0** | **2** | **0.0%** |

## Fase 1 — Fixture

**Estado**: borrador · **Est.**: 1h

### T-01 — First

- **Estado**: borrador

**Criterios de aceptación**
- [x] Verified.

### T-02 — Second

- **Estado**: borrador

**Criterios de aceptación**
- [ ] Pending.
"""


@pytest.fixture
def ledger(tmp_path):
    path = tmp_path / "docs" / "roadmap" / SLUG / "tasks.md"
    path.parent.mkdir(parents=True)
    path.write_text(BASE, encoding="utf-8")
    return path


def cli(ledger, script, *args):
    return subprocess.run([sys.executable, str(KIT / (script + ".py")), *args],
                          cwd=ledger.parents[3], capture_output=True, encoding="utf-8", timeout=15)


def writer(ledger, operation, *args):
    return cli(ledger, "ledger-write", operation, str(ledger), *args, "--json")


def source(ledger):
    return ledger.read_text(encoding="utf-8")


def test_transicion_review_opens_header_with_states_and_phase(ledger):
    args = ("--tasks", "T-01,T-02", "--attempt", "1", "--summary", "Fixture")
    result = writer(ledger, "review", *args)
    assert result.returncode == 0, result.stderr
    assert source(ledger).count("- **Estado**: en-revision") == 2
    assert "**Estado**: en-revision · **Est.**: 1h" in source(ledger)
    assert "sin veredicto" in source(ledger)
    assert json.loads(writer(ledger, "review", *args).stdout)["changed"] is False


def test_verdict_clean_is_all_or_nothing_and_updates_summary(ledger, tmp_path):
    tasks = ("--tasks", "T-01,T-02", "--attempt", "1")
    assert writer(ledger, "review", *tasks, "--summary", "Fixture").returncode == 0
    ledger.write_text(source(ledger).replace("- [ ] Pending.", "- [x] Pending."), encoding="utf-8")
    before = ledger.read_bytes()
    # T-02: the boxes alone no longer close a review: without the lens record it is rejected.
    failed = writer(ledger, "verdict", *tasks, "--result", "limpio")
    assert (failed.returncode, json.loads(failed.stdout)["status"]) == (1, "review_record_missing"), failed.stdout
    assert ledger.read_bytes() == before
    assert writer(ledger, "record", *tasks, "--input", registro_entrada(tmp_path)).returncode == 0
    ledger.write_text(source(ledger).replace("- [x] Pending.", "- [ ] Pending."), encoding="utf-8")
    before = ledger.read_bytes()
    failed = writer(ledger, "verdict", *tasks, "--result", "limpio")
    assert (failed.returncode, json.loads(failed.stdout)["status"]) == (1, "unchecked_criteria"), failed.stdout
    assert ledger.read_bytes() == before
    ledger.write_text(source(ledger).replace("- [ ] Pending.", "- [x] Pending."), encoding="utf-8")
    clean = writer(ledger, "verdict", *tasks, "--result", "limpio")
    assert clean.returncode == 0, clean.stdout + clean.stderr
    assert source(ledger).count("- **Estado**: completado") == 2
    assert "**Estado**: completado · **Est.**: 1h" in source(ledger)
    assert "| **TOTAL** | **2** | **2** | **100.0%** |" in source(ledger)
    assert json.loads(writer(ledger, "verdict", *tasks, "--result", "limpio").stdout)["changed"] is False


def test_verdict_gaps_reopens_only_selected_tasks(ledger):
    tasks = ("--tasks", "T-01,T-02", "--attempt", "1")
    assert writer(ledger, "review", *tasks, "--summary", "Fixture").returncode == 0
    result = writer(ledger, "verdict", *tasks, "--result", "gaps", "--gap-tasks", "T-02")
    assert result.returncode == 0, result.stdout + result.stderr
    first, second = source(ledger).split("### T-02")
    assert "- **Estado**: en-revision" in first
    assert "- **Estado**: en-progreso" in second
    assert "sin veredicto" not in source(ledger)
    assert json.loads(writer(ledger, "verdict", *tasks, "--result", "gaps", "--gap-tasks", "T-02").stdout)["changed"] is False


def test_transicion_brief_only_writes_on_explicit_dispatch(ledger):
    args = (str(ledger.parent), "T-01", "--runtime", "codex", "--extensions-project-only")
    assert cli(ledger, "task-brief", *args).returncode == 0
    assert source(ledger) == BASE
    result = cli(ledger, "task-brief", *args, "--dispatch")
    assert result.returncode == 0, result.stderr
    assert "- **Estado**: en-progreso" in source(ledger)
    again = cli(ledger, "task-brief", *args, "--dispatch")
    assert again.returncode == 0
    assert source(ledger).count("- **Estado**: en-progreso") == 1


@pytest.mark.parametrize("correction, missing", [("corregido en fix1", True),
                                                 # T-14: a row still «pendiente» blocks writer, brief and
                                                 # Jira alike (union of the sections that cite the task)
                                                 ("pendiente", False)])
def test_transicion_reconcile_uses_latest_review_without_inventing_one(ledger, correction, missing):
    ledger.write_text(BASE + f"""
## Revisión de dos lentes — intento 1: Fase 1 (T-01) — 1 Important

| # | Grado | Gap | Tarea | Corrección | Evidencia |
| 1 | Important | Missing check | T-01 | {correction} | — |

## Revisión de dos lentes — intento 2: Fase 1 (T-01) — 0 Critical, 0 Important
""", encoding="utf-8")
    result = writer(ledger, "reconcile", "--tasks", "T-01,T-02")
    assert result.returncode == 0, result.stdout + result.stderr
    receipt = json.loads(result.stdout)
    # T-02 fix1: a clean decision read from prose only never closes; the receipt says why.
    assert receipt["states"] == {"T-01": "borrador", "T-02": "borrador"}
    assert any("T-01" in w and "review_record_missing" in w for w in receipt["warnings"]) is missing
    assert source(ledger).count("## Revisión de dos lentes") == 2


def load_script(path):
    spec = importlib.util.spec_from_file_location(path.stem, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    if path.name == "task-brief.py":
        # plugin-audit-2 T-26: task-brief ya no replica el parser de revisiones; el que usa es el de
        # ledger-lint.py que carga por ruta (mismo kit). Se prueba ESE módulo, el que el brief consulta.
        return module._ledger_lint_mod()
    return module


def review_table(cell, correction):
    return ("\n| # | Grado | Gap | Tarea | Corrección | Evidencia |\n"
            f"| 1 | Important | Missing check | {cell} | {correction} | — |\n")


def test_reconcile_requires_later_verification_covering_task(ledger):
    active = BASE.replace("- **Estado**: borrador", "- **Estado**: en-progreso", 1)
    attempt = "\n## Revisión de dos lentes — intento "
    ledger.write_text(active + attempt + "1: Fase 1 (T-01) — 1 Important\n"
                      + review_table("T-01", "corregido en fix24")
                      + attempt + "2: Fase 2 (T-02) — 0 Critical, 0 Important\n", encoding="utf-8")
    args = ("--tasks", "T-01", "--dry-run")
    assert json.loads(writer(ledger, "reconcile", *args).stdout)["states"] == {"T-01": "en-progreso"}
    ledger.write_text(source(ledger) + attempt + "3: Fase 1 (T-01) — 0 Critical, 0 Important\n", encoding="utf-8")
    receipt = json.loads(writer(ledger, "reconcile", *args).stdout)
    # The later verification clears the fix (decision `limpia`), but prose is not lens evidence (T-02 fix1).
    assert receipt["states"] == {"T-01": "en-progreso"}
    assert any("review_record_missing" in w for w in receipt["warnings"])


def test_start_and_dispatch_preserve_open_review(ledger):
    review = ("--tasks", "T-01", "--attempt", "1")
    assert writer(ledger, "review", *review, "--summary", "Fixture").returncode == 0
    pending = source(ledger)
    commands = [("task-brief", str(ledger.parent), "T-01", "--sin-lint", "--dispatch", "--runtime", "codex"),
                ("usage-meter", "start", "--artefacto", f"{SLUG}/T-01-fix1", "--state", "usage.json")]
    for script, *args in commands:
        result = cli(ledger, script, *args)
        assert result.returncode == 0, result.stderr
        assert source(ledger) == pending
        assert "review_open" in result.stdout + result.stderr
    assert writer(ledger, "verdict", *review, "--result", "gaps", "--gap-tasks", "T-01").returncode == 0
    assert writer(ledger, "handoff", "--task", "T-01", "--state", "en-revision", "--source", "usage-meter").returncode == 0
    assert cli(ledger, *commands[0]).returncode == 0
    assert "- **Estado**: en-progreso" in source(ledger)


def test_review_rejects_summary_with_undeclared_task(ledger, tmp_path):
    args = ("--tasks", "T-01", "--attempt", "1")
    result = writer(ledger, "review", *args, "--summary", "A reference to T-02")
    assert result.returncode == 2
    assert "summary_task_outside_tasks" in result.stdout
    assert source(ledger) == BASE
    assert writer(ledger, "review", *args, "--summary", "A check for T-01").returncode == 0
    assert writer(ledger, "record", *args, "--input", registro_entrada(tmp_path)).returncode == 0
    assert writer(ledger, "verdict", *args, "--result", "limpio").returncode == 0


def closed_by_record(ledger, tmp_path):
    """T-01 closed through review + record + verdict limpio, the only clean close (T-02)."""
    first = ("--tasks", "T-01", "--attempt", "1")
    assert writer(ledger, "review", *first, "--summary", "Fase 1").returncode == 0
    assert writer(ledger, "record", *first, "--input", registro_entrada(tmp_path)).returncode == 0
    assert writer(ledger, "verdict", *first, "--result", "limpio").returncode == 0
    return source(ledger)


def test_reconcile_writes_closing_date(ledger, tmp_path):
    closed = closed_by_record(ledger, tmp_path)
    # A manual reopening (correction) leaves the recorded clean review as the latest evidence.
    assert writer(ledger, "state", "--task", "T-01", "--state", "en-revision").returncode == 0
    assert "- **Cerrada**: " not in source(ledger).split("### T-02")[0]
    args = ("--tasks", "T-01")
    assert writer(ledger, "reconcile", *args).returncode == 0
    assert source(ledger) == closed
    assert json.loads(writer(ledger, "reconcile", *args).stdout)["changed"] is False


@pytest.mark.parametrize("marker", ["Lentes A+B sin gaps.", "**Veredicto del plugin**: limpio"])
def test_reconcile_no_cierra_con_traza_en_prosa(ledger, marker):
    """T-02 fix1 (B, sondas 1 y 2): after `review_record_missing`, rewriting the open line in prose or
    by hand with the plugin marker does not let `reconcile` close the task."""
    args = ("--tasks", "T-01", "--attempt", "1")
    assert writer(ledger, "review", *args, "--summary", "Fase 1").returncode == 0
    first = writer(ledger, "verdict", *args, "--result", "limpio")
    assert json.loads(first.stdout)["status"] == "review_record_missing"
    ledger.write_text(source(ledger).replace("Pendiente de revisión; sin veredicto.", marker), encoding="utf-8")
    before = source(ledger)
    again = writer(ledger, "verdict", *args, "--result", "limpio")
    assert again.returncode == 1 and json.loads(again.stdout)["status"] == "review_record_missing"
    result = writer(ledger, "reconcile", "--tasks", "T-01")
    assert result.returncode == 0, result.stdout
    receipt = json.loads(result.stdout)
    assert receipt["states"] == {"T-01": "en-revision"} and receipt["changed"] is False
    warning = next(w for w in receipt["warnings"] if w.startswith("T-01"))
    assert "review_record_missing" in warning and "`ledger-write.py record`" in warning
    assert source(ledger) == before


def legacy_closed(ledger):
    """Section before T-02: plugin marker without a record, task already closed (sonda 5)."""
    assert writer(ledger, "review", "--tasks", "T-01", "--attempt", "1", "--summary", "Fase 1").returncode == 0
    text = source(ledger).replace("Pendiente de revisión; sin veredicto.", "**Veredicto del plugin**: limpio")
    text = text.replace("- **Estado**: en-revision", "- **Estado**: completado\n- **Cerrada**: 2026-11-30", 1)
    text = (text.replace("| Fase 1 — Fixture | 0 |", "| Fase 1 — Fixture | 1 |")
            .replace("| **TOTAL** | **0** | **2** | **0.0%** |", "| **TOTAL** | **1** | **2** | **50.0%** |"))
    ledger.write_text(text, encoding="utf-8")
    return text


def test_legado_cerrado_sin_registro_es_idempotente(ledger):
    before = legacy_closed(ledger)
    args = ("--tasks", "T-01", "--attempt", "1")
    rerun = writer(ledger, "verdict", *args, "--result", "limpio")
    assert rerun.returncode == 0, rerun.stdout                    # ledger-write.md: exit 0 idempotente
    assert json.loads(rerun.stdout)["changed"] is False
    result = json.loads(writer(ledger, "reconcile", "--tasks", "T-01").stdout)
    assert result["changed"] is False and result["states"] == {"T-01": "completado"}
    assert not any("review_record_missing" in w for w in result["warnings"])
    assert source(ledger) == before
    # The legacy marker never closes a task that is not closed already.
    ledger.write_text(before.replace("- **Estado**: completado\n- **Cerrada**: 2026-11-30", "- **Estado**: en-revision", 1)
                      .replace("| Fase 1 — Fixture | 1 |", "| Fase 1 — Fixture | 0 |")
                      .replace("| **TOTAL** | **1** | **2** | **50.0%** |", "| **TOTAL** | **0** | **2** | **0.0%** |"),
                      encoding="utf-8")
    reopened = source(ledger)
    refused = writer(ledger, "verdict", *args, "--result", "limpio")
    assert json.loads(refused.stdout)["status"] == "review_record_missing"
    assert source(ledger) == reopened


def test_state_completado_con_revision_abierta_se_rechaza(ledger):
    args = ("--tasks", "T-01", "--attempt", "1")
    assert writer(ledger, "review", *args, "--summary", "Fase 1").returncode == 0
    before = source(ledger)
    result = writer(ledger, "state", "--task", "T-01", "--state", "completado")
    assert result.returncode == 1
    row = json.loads(result.stdout)
    assert row["status"] == "review_open"
    assert "`adversarial-review` §6" in row["message"] and "`verdict`" in row["message"]
    assert source(ledger) == before
    # Other states stay available as corrections while the review is open.
    assert writer(ledger, "state", "--task", "T-01", "--state", "en-progreso").returncode == 0


def test_state_completado_ve_la_revision_propia_abierta_aunque_otra_seccion_cite_la_tarea(ledger):
    """Revisión intento 2 de T-02, gap 1: una sección posterior de OTRA tarea que cita T-01 en una fila no tapa
    la revisión propia de T-01, que sigue abierta: `state completado` la rechaza igual."""
    assert writer(ledger, "review", "--tasks", "T-01", "--attempt", "1", "--summary", "Fase 1").returncode == 0
    assert writer(ledger, "review", "--tasks", "T-02", "--attempt", "1", "--summary", "Fase 1").returncode == 0
    text = source(ledger)
    i = text.index("## Revisión de dos lentes — intento 1: Fase 1 (T-02)")
    text = text[:i] + text[i:].replace("Pendiente de revisión; sin veredicto.",
        "**Veredicto del plugin**: limpio\n\n| # | Grado | Gap | Tarea | Corrección | Evidencia |\n"
        "|---|---|---|---|---|---|\n| 1 | Minor | x | T-01 | deuda | a.py:1 |", 1)
    ledger.write_text(text, encoding="utf-8")
    before = source(ledger)
    result = writer(ledger, "state", "--task", "T-01", "--state", "completado")
    assert result.returncode == 1 and json.loads(result.stdout)["status"] == "review_open", result.stdout
    assert source(ledger) == before


def test_state_completado_manual_remite_a_la_regla_de_revision(ledger):
    result = writer(ledger, "state", "--task", "T-01", "--state", "completado")
    assert result.returncode == 0, result.stdout
    assert any("corrección manual" in w and "`adversarial-review` §6" in w
               for w in json.loads(result.stdout)["warnings"])
    doc = (KIT / "ledger-write.md").read_text(encoding="utf-8")
    bullet = doc.split("- `state`", 1)[1].split("\n- `", 1)[0]
    assert "`adversarial-review` §6" in bullet and "`review_open`" in bullet


@pytest.mark.parametrize("script", ["agent-kits/shared/ledger-lint.py", "agent-kits/shared/task-brief.py",
                                    "skills/jira-sync/scripts/jira-flow.py"])
def test_task_cell_context_does_not_participate_in_review(script):
    module = load_script(KIT.parents[1] / script)
    text = "## Revisión de dos lentes — intento 1: Fase 1 (T-21)\n"
    sections = module.secciones_revision(text + review_table("`T-21`/T-04 (origen T-03)", "pendiente"))
    assert module.ultimo_intento_para(sections, {"T-03"}) is None
    assert module.filas_pendientes_de_tarea(sections, "T-03") == (None, [])
    assert module.ultimo_intento_para(sections, {"T-04"}) == 1
    assert len(module.filas_pendientes_de_tarea(sections, "T-04")[1]) == 1


@pytest.mark.parametrize("states,expected", [
    (("borrador", "en-revision"), "en-progreso"), (("borrador", "completado"), "en-progreso"),
    (("borrador", "en-progreso"), "en-progreso"),
    (("en-revision", "completado"), "en-revision"), (("en-revision", "cancelado"), "en-revision"),
    (("borrador", "borrador"), "borrador"),
])
def test_phase_state_uses_all_nonterminal_tasks(states, expected):
    module = load_script(KIT / "ledger-write.py")
    assert module.phase_state([{"estado": state} for state in states]) == expected


def test_writer_validates_each_input_snapshot_once(ledger, monkeypatch):
    module = load_script(KIT / "ledger-write.py")
    calls = []
    lint = module.LINT.lint

    def counted(path, *, text, **kwargs):
        calls.append(text)
        return lint(path, text=text, **kwargs)

    monkeypatch.setattr(module.LINT, "lint", counted)
    assert module.main(["state", str(ledger), "--task", "T-01", "--state", "en-progreso"]) == 0
    assert calls == [BASE, source(ledger)]


def test_implementer_docs_describe_plugin_owned_states():
    root = KIT.parents[1]
    doc = (root / "docs/agents/implementer.md").read_text(encoding="utf-8")
    for fragment in ("`en-progreso`", "`en-revision`", "`completado`", "`ledger-write.py verdict`", "`Cerrada`"):
        assert fragment in doc
    assert "checkbox + estado" not in doc
    for rel in ("docs/PLUGIN-PANEL.md", "docs/en/PLUGIN-PANEL.md"):
        panel = (root / rel).read_text(encoding="utf-8").split("### `ledger-view.py`", 1)[0]
        closing_field = panel.rsplit("\n### ", 1)[-1]
        assert all(fragment in closing_field for fragment in ("`Cerrada`", "`ledger-write.py`", "`reconcile`"))


def test_shared_readme_documents_runtime_handoffs():
    rows = (KIT / "README.md").read_text(encoding="utf-8").splitlines()
    writer_row = next(row for row in rows if row.startswith("| `ledger-write.py`"))
    brief_row = next(row for row in rows if row.startswith("| `task-brief.py`"))
    assert all(f"`{operation}`" in writer_row for operation in ("handoff", "verdict", "reconcile"))
    assert "`--dispatch`" in brief_row and "`--runtime`" in brief_row


def test_ledger_records_verification():
    path = COPIES / "plugin-audit-2" / "tasks.md"
    task = source(path).split("### T-40 —", 1)[1].split("\n## Fase 4", 1)[0]
    _, separator, block = task.partition("**Fix2**")
    assert separator, "missing T-40 Fix2 block"
    assert len((separator + block.strip()).encode("utf-8")) <= 2500
    assert "passed" in block and "export-interop --check" in block
    receipt = next(json.loads(line.strip("`")) for line in block.splitlines() if line.startswith('`{"'))
    assert receipt["operation"] == "reconcile" and receipt["dry_run"] is True
    assert receipt["status"] == "ok" and receipt["input_sha256"] and receipt["output_sha256"]
    assert set(receipt["states"]) == {f"T-{n:02}" for n in range(12, 24)} | {"T-40"}
    assert isinstance(receipt["warnings"], list)


def test_ledger_discloses_concurrent_doc_assertion():
    path = COPIES / "plugin-audit-2" / "tasks.md"
    task = source(path).split("### T-40 —", 1)[1].split("\n## Fase 4", 1)[0]
    assert "TDD n/a: aserción de texto añadida con su doc" in task


@pytest.mark.parametrize("cell,expected", [
    ("T-01; T-02", {"T-01", "T-02"}), ("T-01 + T-02", {"T-01", "T-02"}),
    ("T-01 → T-02", {"T-01", "T-02"}), ("(T-01)", None),
    ("Fase 1 (T-01)", None), ("T-21 (origen T-03)", {"T-21"}),
    ("T-01 (mensaje de `T-02`) (ver T-03) (cf. T-04)", {"T-01"}),
    ("T-01 (origen T-02; T-03)", None),
])
def test_task_cells_count_ids_unless_explicit_context(cell, expected):
    for script in (KIT / "ledger-lint.py", KIT / "task-brief.py",
                   KIT.parents[1] / "skills/jira-sync/scripts/jira-flow.py"):
        assert load_script(script).ids_de_celda_tarea(cell) == expected, script.name


@pytest.mark.parametrize("cell", ["T-02; T-01", "T-02 + T-01", "T-02 → T-01", "(T-01)",
                                  "Fase 1 (T-01)", "T-01 (origen T-02; T-03)"])
def test_critical_cell_blocks_clean_verdict_brief_and_jira(ledger, cell):
    review = ("--tasks", "T-01", "--attempt", "1")
    assert writer(ledger, "review", *review, "--summary", "Fixture").returncode == 0
    content = source(ledger).replace("- [ ] Pending.", "- [x] Verified.")
    content += review_table(cell, "pendiente").replace("| Important |", "| Critical |")
    ledger.write_text(content, encoding="utf-8")
    result = writer(ledger, "verdict", *review, "--result", "limpio")
    assert json.loads(result.stdout)["status"] == "blocking_gaps"
    assert source(ledger) == content
    brief = load_script(KIT / "task-brief.py")
    sections = brief.secciones_revision(content)
    if cell == "T-01 (origen T-02; T-03)":
        assert brief.tareas_de_fila(sections[-1]["filas"][0]) == {"T-01", "T-02", "T-03"}
    assert len(brief.filas_pendientes_de_tarea(sections, "T-01")[1]) == 1
    jira = load_script(KIT.parents[1] / "skills/jira-sync/scripts/jira-flow.py")
    approved, reason = jira.evidencia_aprobado(content, ["T-01"], qa_verde=True)
    assert approved is None and "1 gap(s)" in reason


@pytest.mark.parametrize("cell,expected", [
    ("T-01..T-03", {"T-01", "T-02", "T-03"}),
    ("T-01 a T-03", {"T-01", "T-02", "T-03"}),
    ("T-01–T-03", {"T-01", "T-02", "T-03"}),
    ("T-01-T-03", {"T-01", "T-02", "T-03"}),
    ("`T-03-fix2` & T-01/T-02 y T-04, T-05 + T-06; T-07 → T-08",
     {f"T-{n:02}" for n in range(1, 9)}),
    ("T-01 (origen T-09), `T-02` (ver T-10) (mensaje de T-11) (cf. T-12)",
     {"T-01", "T-02"}),
    ("todas", set()), ("Fase 3", set()),
    ("", None), ("T-01/02", None), ("T-01, 02", None),
    ("(T-01)", None), ("Fase 1 (T-01)", None), ("T-01 (alcance)", None),
    ("T-03..T-01", None), ("T-01…T-03", None), ("T-01—T-03", None),
    ("T-01 al T-03", None), ("T-01 hasta T-03", None),
    ("T-01 (origen T-02; T-03)", None), ("T-01 (origen T-02", None),
    ("T-01 y", None), ("y T-01", None), ("T-01 T-02", None),
    ("T-01 && T-02", None), ("T-01foo", None), ("pre T-01", None),
    ("T-01-fixx", None), ("`T-01", None), ("(ver T-01)", None),
    ("T-16 (alcance), T-01..T-15", None),
])
def test_task_cell_whitelist(cell, expected):
    for script in (KIT / "ledger-lint.py", KIT / "task-brief.py",
                   KIT.parents[1] / "skills/jira-sync/scripts/jira-flow.py"):
        assert load_script(script).ids_de_celda_tarea(cell) == expected, script.name


@pytest.mark.parametrize("cell,warns", [
    ("T-01..T-03", False), ("todas", False), ("Fase 1", False),
    ("T-01 (alcance), T-01..T-03", True), ("T-01/03", True), ("(ver T-01)", True),
])
def test_section_wide_or_range_blocks_all_consumers(ledger, cell, warns):
    review = ("--tasks", "T-01,T-02,T-03", "--attempt", "1")
    third = BASE[BASE.index("### T-02"):].replace("T-02", "T-03")
    content = (BASE + "\n" + third).replace("| 0 | 2 |", "| 0 | 3 |").replace("**2**", "**3**")
    ledger.write_text(content.replace("- [ ] Pending.", "- [x] Verified."), encoding="utf-8")
    assert writer(ledger, "review", *review, "--summary", "Fixture").returncode == 0
    content = source(ledger) + review_table(cell, "pendiente").replace("| Important |", "| Critical |")
    ledger.write_text(content, encoding="utf-8")
    result = writer(ledger, "verdict", *review, "--result", "limpio")
    assert json.loads(result.stdout)["status"] == "blocking_gaps"
    assert source(ledger) == content
    brief = load_script(KIT / "task-brief.py")
    lint = load_script(KIT / "ledger-lint.py")
    jira = load_script(KIT.parents[1] / "skills/jira-sync/scripts/jira-flow.py")
    sections = brief.secciones_revision(content)
    for task in ("T-01", "T-02", "T-03"):
        assert lint.blocking_tasks(sections[-1], {task}) == {task}
        assert len(brief.filas_pendientes_de_tarea(sections, task)[1]) == 1
        approved, reason = jira.evidencia_aprobado(content, [task], qa_verde=True)
        assert approved is None and "1 gap(s)" in reason
    line = next(i for i, text in enumerate(content.splitlines(), 1) if f"| {cell} |" in text)
    warnings = lint.lint(ledger)[1]
    assert any(f"línea {line}:" in warning and cell in warning for warning in warnings) == warns


def test_real_panel_redesign_cell_blocks_its_scope_task_and_the_section():
    path = COPIES / "panel-redesign" / "tasks.md"
    lint = load_script(KIT / "ledger-lint.py")
    sections = lint.secciones_revision(source(path))
    section, row = next((section, row) for section in sections for row in section["filas"]
                        if row["tarea"] == "T-16 (alcance), T-01..T-15")
    assert lint.ids_de_celda_tarea(row["tarea"]) is None
    assert lint.blocking_tasks(
        {**section, "filas": [{**row, "correccion": "pendiente"}]}, {"T-07", "T-16"}
    ) == {"T-07", "T-16"}


@pytest.mark.parametrize("cell,extra", [
    ("T-03 (regresión)", {"T-03"}), ("T-03/T-01 (#1)", {"T-03"}),
    ("T-03 al T-04", {"T-03", "T-04"}),
])
def test_ambiguous_cell_blocks_its_ids_and_section(cell, extra):
    text = BASE + """\n### T-03 — Third
### T-04 — Fourth
### T-05 — Fifth
## Revisión de dos lentes — intento 1: Fase 2 (T-03) — sin gaps
**Veredicto del plugin**: limpio
## Revisión de dos lentes — intento 2: Fase 1 (T-01, T-02)
"""
    text += review_table(cell, "pendiente").replace("| Important |", "| Critical |")
    text += "\n| 2 | Minor | Cross-reference | T-05 | corregido | a.py:2 |\n"
    lint = load_script(KIT / "ledger-lint.py")
    brief = load_script(KIT / "task-brief.py")
    jira = load_script(KIT.parents[1] / "skills/jira-sync/scripts/jira-flow.py")
    affected = {"T-01", "T-02", "T-05"} | extra
    section = lint.secciones_revision(text)[-1]
    assert lint.blocking_tasks(section, affected) == affected
    sections = brief.secciones_revision(text)
    for task in affected:
        assert brief.filas_pendientes_de_tarea(sections, task)[0] == 2
        approved, reason = jira.evidencia_aprobado(text, [task], qa_verde=True)
        assert approved is None and "1 gap(s)" in reason


def test_range_expansion_is_bounded_and_warns(ledger):
    cell = "T-01..T-9999"
    text = BASE + "\n## Revisión de dos lentes — intento 1: (T-01)\n"
    text += review_table(cell, "pendiente")
    lint = load_script(KIT / "ledger-lint.py")
    section = lint.secciones_revision(text)[0]
    assert lint.ids_de_celda_tarea("T-01..T-500") == {f"T-{n:02}" for n in range(1, 501)}
    assert lint.ids_de_celda_tarea("T-01..T-501") is None
    assert lint.blocking_tasks(section, {"T-01", "T-02", "T-9999"}) == {"T-01", "T-02", "T-9999"}
    line = next(i for i, row in enumerate(text.splitlines(), 1) if f"| {cell} |" in row)
    assert any(f"línea {line}:" in w and cell in w and "no reconocida" in w
               for w in lint.lint(ledger, text=text)[1])


def test_brief_queries_do_not_reparse_review_rows(monkeypatch):
    brief = load_script(KIT / "task-brief.py")
    parse = brief.ids_de_celda_tarea
    calls = 0

    def counted(*args, **kwargs):
        nonlocal calls
        calls += 1
        return parse(*args, **kwargs)

    monkeypatch.setattr(brief, "ids_de_celda_tarea", counted)
    text = BASE + "\n## Revisión de dos lentes — intento 1: (T-01)\n"
    text += review_table("T-01..T-500", "pendiente")
    text += "".join(f"| {n} | Critical | Gap | T-01..T-9999 | pendiente | a.py:1 |\n"
                    for n in range(2, 101))
    sections = brief.secciones_revision(text)
    parsed_calls = calls
    for number in range(1, 41):
        brief.filas_pendientes_de_tarea(sections, f"T-{number:02}")
    assert calls == parsed_calls
    assert parsed_calls <= 100


@pytest.mark.parametrize("cell,expected", [
    ("T-001", {"T-01"}), ("T-1", {"T-01"}), ("T-001..T-2", {"T-01", "T-02"}),
    ("T-01–T-03–T-05", {"T-01", "T-02", "T-03", "T-04", "T-05"}),
])
def test_numeric_aliases_and_chained_ranges(cell, expected):
    text = BASE + """\n### T-03 — Third
### T-04 — Fourth
### T-05 — Fifth
## Revisión de dos lentes — intento 1: (T-004)
"""
    text += review_table(cell, "pendiente")
    lint = load_script(KIT / "ledger-lint.py")
    section = lint.secciones_revision(text)[-1]
    assert lint.tareas_de_fila(section["filas"][0]) == expected
    assert "T-04" in lint.latest_reviews([section])
    assert ("linea_tarea_no_reconocida" in section["filas"][0]) == ("–" in cell)


def test_unknown_id_warns_with_its_line(ledger):
    text = BASE + "\n## Revisión de dos lentes — intento 1: (T-99)\n"
    text += review_table("T-0999 (revisar)", "pendiente")
    lint = load_script(KIT / "ledger-lint.py")
    warnings = lint.lint(ledger, text=text)[1]
    for fragment, task in (("(T-99)", "T-99"), ("T-0999 (revisar)", "T-0999")):
        line = next(i for i, row in enumerate(text.splitlines(), 1) if fragment in row)
        assert any(f"línea {line}:" in warning and "desconocido" in warning and task in warning
                   for warning in warnings)


def test_header_range_is_a_mention_without_rows():
    text = BASE + """\n### T-03 — Third
## Revisión de dos lentes — intento 1: (T-01..T-03) — sin gaps
**Veredicto del plugin**: limpio
## Revisión de dos lentes — intento 1: (T-03)
"""
    text += review_table("T-02", "corregido")
    lint = load_script(KIT / "ledger-lint.py")
    brief = load_script(KIT / "task-brief.py")
    jira = load_script(KIT.parents[1] / "skills/jira-sync/scripts/jira-flow.py")
    for parser in (lint, brief, jira):
        own, other = parser.secciones_revision(text)
        assert parser.menciones(own) == {"T-01", "T-02", "T-03"}
        assert parser.seleccionar_seccion([own, other], 1, ["T-02"]) == (own, None)
        assert parser.filas_pendientes_de_tarea([own], "T-02") == (1, [])
    own_review = text.rsplit("## Revisión", 1)[0]
    assert jira.evidencia_aprobado(own_review, ["T-02"], qa_verde=True)[0] is not None


@pytest.mark.parametrize("current,target,open_review,status", [
    ("en-progreso", "en-progreso", False, "ok"),
    ("en-revision", "en-revision", False, "ok"),
    ("en-revision", "en-progreso", True, "review_open"),
])
def test_noop_handoff_only_reads_once(ledger, monkeypatch, capsys,
                                               current, target, open_review, status):
    content = BASE.replace("- **Estado**: borrador", f"- **Estado**: {current}", 1)
    if open_review:
        content += "\n## Revisión de dos lentes — intento 1: Fixture (T-01)\n\nPendiente de revisión; sin veredicto.\n"
    ledger.write_text(content, encoding="utf-8")
    module = load_script(KIT / "ledger-write.py")
    read = module.IO.read
    reads = []

    def counted(path, *args, **kwargs):
        reads.append(path)
        return read(path, *args, **kwargs)

    def unexpected(*args, **kwargs):
        pytest.fail("full parse, lint or lock on a no-op handoff")

    monkeypatch.setattr(module.IO, "read", counted)
    monkeypatch.setattr(module.LINT, "parse_ledger", unexpected)
    monkeypatch.setattr(module.LINT, "lint", unexpected)
    monkeypatch.setattr(module.IO, "locked", unexpected)
    rc = module.main(["handoff", str(ledger), "--task", "T-01", "--state", target,
                      "--source", "usage-meter", "--json"])
    assert rc == (0 if status == "ok" else 1)
    assert json.loads(capsys.readouterr().out)["status"] == status
    assert reads == [ledger] and source(ledger) == content


def test_changed_handoff_validates_once(ledger, monkeypatch):
    module = load_script(KIT / "ledger-write.py")
    lint = module.LINT.lint
    calls = []

    def counted(*args, **kwargs):
        calls.append(kwargs["text"])
        return lint(*args, **kwargs)

    monkeypatch.setattr(module.LINT, "lint", counted)
    assert module.main(["handoff", str(ledger), "--task", "T-01", "--state", "en-progreso",
                        "--source", "usage-meter"]) == 0
    assert "- **Estado**: en-progreso" in source(ledger)
    assert len(calls) == 1


@pytest.mark.parametrize("states,expected", [
    (("cancelado", "cancelado"), "cancelado"), (("completado", "cancelado"), "completado"),
    (("borrador", "cancelado"), "borrador"),
])
def test_phase_state_respects_cancellation(states, expected):
    module = load_script(KIT / "ledger-write.py")
    assert module.phase_state([{"estado": state} for state in states]) == expected


def test_real_reclassified_counts(monkeypatch):
    jira = load_script(KIT.parents[1] / "skills/jira-sync/scripts/jira-flow.py")
    brief = load_script(KIT / "task-brief.py")
    monkeypatch.setattr(jira, "_cargar_ledger_lint", lambda: None)
    # T-14: the plugin-audit-remediation Phase 4 heading of attempt 3 declares 3 Important and its
    # table keeps 2 (the third was reclassified without saying so): an incomplete trace is
    # `indeterminada` and blocks a NEW approval; its tasks keep their state.
    for slug, tasks, approvable in (
        ("windows-console", ["T-04"], True),
        ("plugin-audit-remediation", [f"T-{n:02}" for n in range(17, 22)], False),
    ):
        text = source(COPIES / slug / "tasks.md")
        sections = brief.secciones_revision(text)
        for task in tasks:
            assert not brief.filas_pendientes_de_tarea(sections, task)[1], (slug, task)
            info, reason = jira.evidencia_aprobado(text, [task], qa_verde=True)
            assert (info is not None) == approvable, (slug, task, reason)
            assert approvable or "declara mas gaps que filas legibles" in reason
            assert api(brief, "decision_revision")(sections, task)["resultado"] == (
                "limpia" if approvable else "indeterminada")
            assert jira.evidencia_aprobado(text, [task], qa_verde=False)[0] is None


@pytest.mark.parametrize("heading,rows,warns", [
    ("2 Important, 1 Minor", [("Important", "pendiente")], True),
    ("1 Important", [("Minor", "pendiente")], True),
    ("1 Critical", [], True),
    ("1 Important", [("Important", "corregido")], False),
    ("1 Important", [("Important", "pendiente")], False),
    ("0 Critical, 1 Minor", [], False),
    ("1 Critical, 1 Important", [("Critical", "corregido")] * 2, False),
])
def test_counts_only_warn(ledger, heading, rows, warns):
    text = BASE.replace("- [ ] Pending.", "- [x] Verified.")
    text += f"\n## Revisión de dos lentes — intento 1: (T-01..T-02) — {heading}\n"
    header_line = len(text.splitlines())
    for severity, correction in rows:
        text += review_table("T-01", correction).replace("| Important |", f"| {severity} |")
    ledger.write_text(text, encoding="utf-8")
    lint = load_script(KIT / "ledger-lint.py")
    brief = load_script(KIT / "task-brief.py")
    jira = load_script(KIT.parents[1] / "skills/jira-sync/scripts/jira-flow.py")
    assert not brief.filas_pendientes_de_tarea(brief.secciones_revision(text), "T-02")[1]
    # T-14: a heading that declares more gaps than readable rows (or a section with no readable
    # verdict) leaves the trace `indeterminada`: no new approval, no clean verdict.
    approvable = not warns and bool(rows)
    assert (jira.evidencia_aprobado(text, ["T-02"], qa_verde=True)[0] is not None) == approvable
    assert any(f"línea {header_line}:" in w and "recuento" in w for w in lint.lint(ledger)[1]) == warns
    blocked = ("Important", "pendiente") in rows
    result = writer(ledger, "verdict", "--tasks", "T-01,T-02", "--attempt", "1", "--result", "limpio")
    # T-02: a prose-only trace never closes; the reason stays the most specific one.
    status = "blocking_gaps" if blocked else "review_indeterminate" if warns else "review_record_missing"
    assert result.returncode == 1, result.stdout + result.stderr
    assert json.loads(result.stdout)["status"] == status and source(ledger) == text


@pytest.mark.parametrize("heading", ["2 Important", "dos Important", "2 Importantes", "Important: 2"])
@pytest.mark.parametrize("correction", ["pendiente", "corregido"])
def test_count_wording_preserves_rows(heading, correction, monkeypatch):
    brief = load_script(KIT / "task-brief.py")
    jira = load_script(KIT.parents[1] / "skills/jira-sync/scripts/jira-flow.py")
    monkeypatch.setattr(jira, "_cargar_ledger_lint", lambda: None)
    text = BASE + f"\n## Revisión de dos lentes — intento 1: (T-01) — {heading}\n"
    text += review_table("T-01", correction)
    rows = brief.filas_pendientes_de_tarea(brief.secciones_revision(text), "T-01")[1]
    assert [row["num"] for row in rows] == (["1"] if correction == "pendiente" else [])
    # T-14: «dos Important», «2 Importantes» or «Important: 2» against one readable row no longer
    # passes: the corrected row leaves the trace indeterminate, the pending one blocks it.
    decision = api(brief, "decision_revision")(brief.secciones_revision(text), "T-01")["resultado"]
    assert decision == ("con-hallazgos" if rows else "indeterminada")
    assert jira.evidencia_aprobado(text, ["T-01"], qa_verde=True)[0] is None


@pytest.mark.parametrize("later, warns", [
    ("(T-01)\n\n**Veredicto del plugin**: limpio\n", True),
    ("(T-01..T-02)\n\n**Veredicto del plugin**: limpio\n", False),
    ("(T-01..T-02)\n\nPendiente de revisión; sin veredicto.\n", True),
    ("(T-01)\n" + review_table("T-01,T-02", "pendiente"), True),
    ("(T-01..T-02) — 0 Critical, 0 Important, 1 Minor\n", False),
])
def test_later_evidence_covers_warning(ledger, later, warns):
    text = BASE + "\n## Revisión de dos lentes — intento 9: (T-01..T-02) — 2 Important\n"
    header_line = len(text.splitlines())
    text += f"\n## Revisión de dos lentes — intento 1: {later}"
    lint = load_script(KIT / "ledger-lint.py")
    warnings = lint.lint(ledger, text=text)[1]
    assert (f"línea {header_line}: recuento de gaps sin filas legibles suficientes" in warnings) == warns


def test_minor_rows_without_verdict_cannot_hide_warning(ledger):
    text = (BASE + "\n## Revisión de dos lentes — intento 1: (T-01) — 1 Critical, 1 Minor\n"
            "\n- C1 (Critical): borra datos en a.py:3 — pendiente\n"
            "\n## Revisión de dos lentes — intento 2: (T-01) — 1 Minor\n"
            + review_table("T-01", "corregido").replace("| Important |", "| Minor |"))
    lint = load_script(KIT / "ledger-lint.py")
    assert any("recuento de gaps" in warning for warning in lint.lint(ledger, text=text)[1])


ARCHIVED_ATTEMPT = KIT / "fixtures" / "ledger-archived-attempt.md"


@pytest.fixture
def archived_ledger(ledger):
    ledger.write_text(ARCHIVED_ATTEMPT.read_text(encoding="utf-8"), encoding="utf-8")
    return ledger


def test_archived_attempt_no_synthetic_block(archived_ledger):
    ledger = archived_ledger
    lint = load_script(KIT / "ledger-lint.py")
    sections = lint.secciones_revision(source(ledger))
    archived = next(s for s in sections if s["intento"] == 18)
    for task in ("T-06", "T-07", "T-23"):
        assert not lint.blocking_tasks(archived, {task})
        assert all(row["intento"] != 18 for row in lint.filas_pendientes_de_tarea(sections, task)[1])


def test_archived_attempt_keeps_per_task_results(archived_ledger):
    ledger = archived_ledger
    lint = load_script(KIT / "ledger-lint.py")
    text = source(ledger)
    attempt = next(s for s in lint.secciones_revision(text) if s["intento"] == 18)
    assert "Resultado archivado por tarea" in attempt["resumen"]
    assert "T-07 sin gaps" in attempt["resumen"]
    assert [(r["num"], r["tarea"], r["correccion"]) for r in attempt["filas"]] == [
        ("1", "T-06", "corregido en fix18"), ("2", "T-06", "corregido en fix18"),
        ("3", "T-23", "corregido en fix18"), ("4", "T-23", "corregido en fix18"),
        ("5", "T-06", "límite conocido"),
    ]
    line = next(i for i, line in enumerate(text.splitlines(), 1) if line == attempt["cabecera"])
    assert not any(w.startswith((f"línea {line}:", "T-07:")) for w in lint.lint(ledger)[1])


@pytest.mark.parametrize("cell", ["T-05..T-01", "T-01–T-03–T-05", "nota T-01..T-05",
                                  "T-01..T-99999999999999999999"])
def test_embedded_ranges(cell):
    text = BASE + "\n### T-03 — Third\n### T-04 — Fourth\n### T-05 — Fifth\n"
    text += "## Revisión de dos lentes — intento 1: (T-01)\n" + review_table(cell, "pendiente")
    lint = load_script(KIT / "ledger-lint.py")
    tasks = {f"T-{n:02}" for n in range(1, 6)}
    assert lint.blocking_tasks(lint.secciones_revision(text)[0], tasks) == tasks


@pytest.mark.parametrize("alias", ["T-001", "T-1", "T-01"])
def test_ambiguous_alias(ledger, alias):
    text = BASE + "\n### T-1 — Duplicate number\n## Revisión de dos lentes — intento 1: (T-02)\n"
    text += review_table(alias, "pendiente")
    lint = load_script(KIT / "ledger-lint.py")
    section = lint.secciones_revision(text)[0]
    assert lint.blocking_tasks(section, {"T-01", "T-1"}) == {"T-01", "T-1"}
    line = len(text.rstrip().splitlines())
    assert any(f"línea {line}:" in w and "ambigu" in w and "T-01" in w and "T-1" in w
               for w in lint.lint(ledger, text=text)[1])


# ---------------------------------------------------------------------------------------------
# T-14 (auditoria-astra): registro estructurado de revisión y lector único de la decisión.

def api(module, name):
    """La API de T-14 existe (un RED que falla por assert, no por AttributeError)."""
    assert hasattr(module, name), f"falta {name} (T-14)"
    return getattr(module, name)


def seleccion(c=False, d=False, rango="b22dcba..c897f3d"):
    """Selección de `review-lens-select` que el registro conserva (T-14 fix1, fila 6)."""
    return {"rango": rango, "C": {"marcada": c, "motivo": "ruta x.py" if c else "sin motivos"},
            "D": {"marcada": d, "motivo": "bucle con E/S" if d else "sin motivos"}}


def registro_entrada(tmp_path, hallazgos=(), sel=None, **lentes):
    data = {"lentes": {"A": "sin-hallazgos", "B": "sin-hallazgos", "C": "no-aplica", "D": "no-aplica",
                       **lentes}, "hallazgos": list(hallazgos), "seleccion": sel or seleccion()}
    path = tmp_path / f"registro-{len(list(tmp_path.iterdir()))}.json"
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    return str(path)


def hallazgo(grado="Important", tareas=("T-02",), estado="pendiente", origen=("B",), **extra):
    return {"grado": grado, "tareas": list(tareas), "estado": estado, "origen": list(origen),
            "gap": "falta validar `a|b`", "evidencia": "x.py:3", **extra}


def test_un_hallazgo_escrito_despues_se_muestra_aunque_su_intento_sea_menor(ledger, tmp_path):
    """T-01 cierra en el intento 2; luego el intento 1 de T-02 deja un Important sobre T-01: la puerta y la vista lo ven."""
    def ronda(tarea, intento, hallazgos, *veredicto):
        args = ("--tasks", tarea, "--attempt", str(intento))
        entrada = registro_entrada(tmp_path, hallazgos, **({"B": "hallazgos"} if hallazgos else {}))
        for paso in (("review", *args, "--summary", "Fixture"), ("record", *args, "--input", entrada),
                     *([("verdict", *args, "--result", *veredicto)] if veredicto else [])):
            result = writer(ledger, *paso)
            assert result.returncode == 0, result.stdout + result.stderr

    vista, lint = load_script(KIT / "ledger-view.py"), load_script(KIT / "ledger-lint.py")
    ronda("T-01", 1, [hallazgo(tareas=("T-01",))], "gaps", "--gap-tasks", "T-01")
    ronda("T-01", 2, [], "limpio")
    assert vista.hallazgos_abiertos(source(ledger)) == 0
    ronda("T-02", 1, [hallazgo(tareas=("T-01",))])
    text = source(ledger)
    assert lint.decision_revision(lint.secciones_revision(text), "T-01")["resultado"] == "con-hallazgos"
    assert vista.hallazgos_abiertos(text) == 1
    assert [len(t["gaps"]) for t in vista.proyectar(text)["tareas"]] == [1, 0]


def decisiones_de_todos(ledger, task, monkeypatch, sin_kit=False):
    """(lint, brief con gaps, Jira aprueba, writer reconcile en seco) sobre el MISMO ledger."""
    text = source(ledger)
    lint = load_script(KIT / "ledger-lint.py")
    jira = load_script(KIT.parents[1] / "skills/jira-sync/scripts/jira-flow.py")
    if sin_kit:
        monkeypatch.setattr(jira, "_cargar_ledger_lint", lambda: None)
    spec = importlib.util.spec_from_file_location("tb_t14", KIT / "task-brief.py")
    brief = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(brief)
    decision = api(lint, "decision_revision")(lint.secciones_revision(text), task)
    info, _razon = jira.evidencia_aprobado(text, [task], qa_verde=True)
    return decision["resultado"], bool(brief._gaps_pendientes_de_tarea(text, task)), info is not None


@pytest.mark.parametrize("summary", ["Fixture sin gaps", "Fixture — 0 Critical, 0 Important",
                                     "Fixture — 3 Important, dos Critical", "Fixture — varios Important"])
def test_registro_estructurado_decide_sin_leer_la_cabecera(ledger, tmp_path, monkeypatch, summary):
    tasks = ("--tasks", "T-01,T-02", "--attempt", "1")
    assert writer(ledger, "review", *tasks, "--summary", summary).returncode == 0
    entrada = registro_entrada(tmp_path, [hallazgo()], B="hallazgos")
    result = writer(ledger, "record", *tasks, "--input", entrada)
    assert result.returncode == 0, result.stdout + result.stderr
    text = source(ledger)
    assert "```revision-registro" in text
    assert "| 1 | Important | falta validar `a|b` (B) | T-02 | pendiente | x.py:3 |" in text
    assert "Resultado: 0 Critical, 1 Important, 0 Minor. Por tarea: T-01 limpia, T-02 con hallazgos." in text
    assert json.loads(writer(ledger, "record", *tasks, "--input", entrada).stdout)["changed"] is False
    for sin_kit in (False, True):
        assert decisiones_de_todos(ledger, "T-02", monkeypatch, sin_kit) == ("con-hallazgos", True, False)
        assert decisiones_de_todos(ledger, "T-01", monkeypatch, sin_kit) == ("indeterminada", False, False)
    failed = writer(ledger, "verdict", *tasks, "--result", "limpio")
    assert json.loads(failed.stdout)["status"] == "blocking_gaps"
    wrong = writer(ledger, "verdict", *tasks, "--result", "gaps", "--gap-tasks", "T-01")
    assert json.loads(wrong.stdout)["status"] == "invalid_gap_tasks"
    assert writer(ledger, "verdict", *tasks, "--result", "gaps").returncode == 0
    assert "- **Estado**: en-progreso" in source(ledger).split("### T-02")[1]
    for sin_kit in (False, True):
        assert decisiones_de_todos(ledger, "T-01", monkeypatch, sin_kit) == ("limpia", False, True)
        assert decisiones_de_todos(ledger, "T-02", monkeypatch, sin_kit) == ("con-hallazgos", True, False)
    after = writer(ledger, "record", *tasks, "--input", entrada)
    assert json.loads(after.stdout)["status"] == "record_after_verdict"
    lint = load_script(KIT / "ledger-lint.py")
    assert not any("recuento" in w or "registro" in w for w in lint.lint(ledger)[1])


def test_registro_estructurado_rerecord_replaces_region_and_lint_sees_hand_edits(ledger, tmp_path):
    tasks = ("--tasks", "T-01,T-02", "--attempt", "1")
    assert writer(ledger, "review", *tasks, "--summary", "Fixture").returncode == 0
    first = registro_entrada(tmp_path, [hallazgo()], B="hallazgos")
    assert writer(ledger, "record", *tasks, "--input", first).returncode == 0
    assert writer(ledger, "record", *tasks, "--input", registro_entrada(tmp_path)).returncode == 0
    text = source(ledger)
    assert text.count("```revision-registro") == 1 and "| 1 |" not in text
    assert "Por tarea: T-01 limpia, T-02 limpia." in text
    lint = load_script(KIT / "ledger-lint.py")
    assert not any("registro" in w for w in lint.lint(ledger)[1])
    ledger.write_text(text.replace("T-02 limpia.", "T-02 limpia, revisada."), encoding="utf-8")
    assert any("no coinciden con el registro" in w for w in lint.lint(ledger)[1])


@pytest.mark.parametrize("lentes, hallazgos, resultado, motivo", [
    ({"B": "hallazgos"}, [hallazgo()], {"T-01": "limpia", "T-02": "limpia"}, "resultado"),
    ({"A": "no-aplica"}, [], None, "lentes"),
    ({"B": "hallazgos"}, [hallazgo(estado="corregido")], None, "revision posterior"),
    ({}, [hallazgo()], None, "no declara hallazgos"),
    ({"B": "hallazgos"}, [hallazgo(tareas=("T-09",))], None, "tareas"),
])
def test_registro_estructurado_rechaza_un_registro_incoherente(ledger, tmp_path, lentes, hallazgos, resultado, motivo):
    tasks = ("--tasks", "T-01,T-02", "--attempt", "1")
    assert writer(ledger, "review", *tasks, "--summary", "Fixture").returncode == 0
    before = ledger.read_bytes()
    data = {"lentes": {"A": "sin-hallazgos", "B": "sin-hallazgos", "C": "no-aplica", "D": "no-aplica", **lentes},
            "hallazgos": hallazgos, "seleccion": seleccion()}
    if resultado:
        data["resultado"] = resultado
    path = tmp_path / "malo.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    result = writer(ledger, "record", *tasks, "--input", str(path))
    assert result.returncode == 1, result.stdout + result.stderr
    row = json.loads(result.stdout)
    assert (result.returncode, row["status"]) == (1, "invalid_record") and motivo in row["message"], row
    assert ledger.read_bytes() == before


def test_indeterminada_por_lente_fallida_y_se_despeja_con_revision_posterior(ledger, tmp_path):
    ledger.write_text(source(ledger).replace("- [ ] Pending.", "- [x] Pending."), encoding="utf-8")
    first = ("--tasks", "T-01,T-02", "--attempt", "1")
    assert writer(ledger, "review", *first, "--summary", "Fixture").returncode == 0
    assert writer(ledger, "record", *first, "--input", registro_entrada(tmp_path, B="fallida")).returncode == 0
    assert "Por tarea: T-01 indeterminada, T-02 indeterminada." in source(ledger)
    refused = writer(ledger, "verdict", *first, "--result", "limpio")
    assert json.loads(refused.stdout)["status"] == "review_indeterminate"
    assert writer(ledger, "verdict", *first, "--result", "gaps", "--gap-tasks", "T-01,T-02").returncode == 0
    second = ("--tasks", "T-01,T-02", "--attempt", "2")
    assert writer(ledger, "review", *second, "--summary", "Fixture").returncode == 0
    assert writer(ledger, "record", *second, "--input", registro_entrada(tmp_path)).returncode == 0
    clean = writer(ledger, "verdict", *second, "--result", "limpio")
    assert clean.returncode == 0, clean.stdout
    assert source(ledger).count("- **Estado**: completado") == 2


HISTORICA = """
## Revisión de dos lentes — intento 1: Fase 1 (T-01) — {cabecera}

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | {grado} | Missing check | T-01 | {correccion} | a.py:1 |
"""
CERRADA = (BASE.replace("- **Estado**: borrador", "- **Estado**: completado", 1)
           .replace("| Fase 1 — Fixture | 0 |", "| Fase 1 — Fixture | 1 |")
           .replace("| **TOTAL** | **0** | **2** | **0.0%** |", "| **TOTAL** | **1** | **2** | **50.0%** |"))


@pytest.mark.parametrize("cabecera, grado, correccion", [
    ("2 Important", "Important", "corregido"),                 # tabla parcial
    ("dos Important", "Important", "corregido"),               # recuento en palabras
    ("varios Critical", "Critical", "corregido"),              # cuantificador sin número
    ("1 Important", "Minor (Important)", "deuda aceptada"),    # grado ambiguo
    ("1 Important", "Important", "corregido en fix2"),         # fix sin revisión posterior
])
def test_indeterminada_historica_no_cambia_estado_y_se_despeja(ledger, monkeypatch, cabecera, grado, correccion):
    ledger.write_text(CERRADA + HISTORICA.format(cabecera=cabecera, grado=grado, correccion=correccion),
                      encoding="utf-8")
    before = source(ledger)
    for sin_kit in (False, True):
        resultado, _gaps, aprobado = decisiones_de_todos(ledger, "T-01", monkeypatch, sin_kit)
        assert resultado in ("indeterminada", "con-hallazgos") and not aprobado
    assert writer(ledger, "reconcile", "--tasks", "T-01").returncode == 0
    assert source(ledger) == before                              # el estado existente no cambia
    lint = load_script(KIT / "ledger-lint.py")
    assert not lint.lint(ledger)[0]
    ledger.write_text(before + "\n## Revisión de dos lentes — intento 2: Fase 1 (T-01) — 0 Critical, 0 Important\n",
                      encoding="utf-8")
    assert decisiones_de_todos(ledger, "T-01", monkeypatch) == ("limpia", False, True)


@pytest.mark.parametrize("grado, esperado", [
    ("Important → Minor", ("minor", "important")),
    ("~~Critical~~ Minor", ("minor", "critical")),
    ("Minor (reclasificado desde Important)", ("minor", "important")),
    ("Minor → Important", ("important", "minor")),
    ("**Important**", ("important", None)),
    ("Minor (D)", ("minor", None)),
    ("Minor (Important)", (None, None)),
    ("Minor (reclasificado a Important)", ("important", "minor")),     # fix1, fila 4
    ("Minor (reclassified to Important)", ("important", "minor")),
    ("Important (reclasificada a Minor)", ("minor", "important")),
    ("Minor (reclasificado a Important desde Critical)", (None, None)),
    ("Minor (sube a Important)", (None, None)),
    ("T-08", (None, None)),
])
def test_reclasificada_grado_efectivo(grado, esperado):
    lint = load_script(KIT / "ledger-lint.py")
    assert api(lint, "grado_de_celda")(grado) == esperado


@pytest.mark.parametrize("grado, resultado", [
    ("Important → Minor", "limpia"),                    # reclasificada hacia abajo: no bloquea
    ("Minor (reclasificado desde Important)", "limpia"),
    ("Minor → Important", "con-hallazgos"),             # hacia arriba: bloquea (antes pasaba)
    ("Minor (reclasificado a Important)", "con-hallazgos"),   # fix1, fila 4
])
def test_reclasificada_cuenta_en_la_cabecera_y_decide_por_su_grado(ledger, monkeypatch, grado, resultado):
    ledger.write_text(BASE + HISTORICA.format(cabecera="1 Important", grado=grado, correccion="pendiente"),
                      encoding="utf-8")
    lint = load_script(KIT / "ledger-lint.py")
    assert not any("recuento" in w for w in lint.lint(ledger)[1])
    assert decisiones_de_todos(ledger, "T-01", monkeypatch)[0] == resultado


def test_registro_estructurado_supera_lo_anterior_y_suma_un_critical_cruzado(ledger, tmp_path, monkeypatch):
    ledger.write_text(BASE + HISTORICA.format(cabecera="1 Important", grado="Important", correccion="pendiente"),
                      encoding="utf-8")
    assert decisiones_de_todos(ledger, "T-01", monkeypatch) == ("con-hallazgos", True, False)
    tasks = ("--tasks", "T-01", "--attempt", "2")
    assert writer(ledger, "review", *tasks, "--summary", "Fase 1").returncode == 0
    assert writer(ledger, "record", *tasks, "--input", registro_entrada(tmp_path)).returncode == 0
    assert writer(ledger, "verdict", *tasks, "--result", "gaps", "--gap-tasks", "T-01").returncode == 1
    assert writer(ledger, "verdict", *tasks, "--result", "limpio").returncode == 0
    assert decisiones_de_todos(ledger, "T-01", monkeypatch) == ("limpia", False, True)
    ledger.write_text(source(ledger) + "\n## Revisión de dos lentes — intento 1: Fase 2 (T-02) — 1 Critical\n"
                      + review_table("T-02/T-01", "pendiente").replace("| Important |", "| Critical |"),
                      encoding="utf-8")
    for sin_kit in (False, True):
        assert decisiones_de_todos(ledger, "T-01", monkeypatch, sin_kit) == ("con-hallazgos", True, False)


def test_indeterminada_se_despeja_con_puntero_archivado_de_intento_mayor():
    lint = load_script(KIT / "ledger-lint.py")
    sections = lint.secciones_revision(BASE + HISTORICA.format(cabecera="2 Important", grado="Important",
                                                                correccion="corregido"))
    assert api(lint, "decision_revision")(sections, "T-01")["resultado"] == "indeterminada"
    older = {"T-01": {"veredicto": "aprobado", "intento": 1}}
    assert lint.decision_revision(sections, "T-01", older)["resultado"] == "indeterminada"
    newer = {"T-01": {"veredicto": "aprobado", "intento": 2}}
    decision = lint.decision_revision(sections, "T-01", newer)
    assert (decision["resultado"], decision["fuente"], decision["intento"]) == ("limpia", "archivo", 2)


def test_indeterminada_por_fila_partida():
    text = BASE + HISTORICA.format(cabecera="1 Important", grado="Important", correccion="corregido")
    text = text.replace("| a.py:1 |", "\n| a.py:1 |")
    lint = load_script(KIT / "ledger-lint.py")
    assert api(lint, "decision_revision")(lint.secciones_revision(text), "T-01")["resultado"] == "indeterminada"


def test_registro_estructurado_por_stdin_y_json_anidado_no_rompe_lectores(ledger, tmp_path):
    tasks = ("--tasks", "T-01,T-02", "--attempt", "1")
    assert writer(ledger, "review", *tasks, "--summary", "Fixture").returncode == 0
    entrada = open(registro_entrada(tmp_path), encoding="utf-8").read()
    result = subprocess.run([sys.executable, str(KIT / "ledger-write.py"), "record", str(ledger), *tasks,
                             "--input", "-", "--json"], input=entrada, cwd=ledger.parents[3],
                            capture_output=True, encoding="utf-8", timeout=15)
    assert result.returncode == 0 and json.loads(result.stdout)["changed"] is True, result.stdout + result.stderr
    lint = load_script(KIT / "ledger-lint.py")
    nested = source(ledger).replace(source(ledger).split("```revision-registro\n")[1].split("\n```")[0],
                                    "[" * 30000 + "]" * 30000)
    section = lint.secciones_revision(nested)[0]
    assert "registro_error" in section
    assert lint.decision_revision([section], "T-01")["resultado"] == "indeterminada"


# ---------------------------------------------------------------------------------------------
# T-14 fix1 (revisión intento 1, filas 1, 3, 4, 5 y 6).

PENDIENTE_EN_PROSA = """
## Revisión de dos lentes — intento 1: Fase 1 (T-01) — 1 Important

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Important | Missing check | T-01 | pendiente | a.py:1 |

**Veredicto del plugin**: gaps (T-01)
"""


def registro_valido(lint, intento, alcance, **lentes):
    r = {"registro": "revision", "version": 1, "id": f"R{intento}:{','.join(alcance)}", "intento": intento,
         "alcance": list(alcance), "lentes": {"A": "sin-hallazgos", "B": "sin-hallazgos", "C": "no-aplica",
                                              "D": "no-aplica", **lentes},
         "hallazgos": [], "resultado": {}, "seleccion": seleccion()}
    r["resultado"] = {t: lint.resultado_de_registro(r, t) for t in alcance}
    assert lint.validar_registro(r) is None, lint.validar_registro(r)
    return r


@pytest.mark.parametrize("apertura, cierre", [("````markdown", "````"), ("~~~", "~~~"),
                                              ("~~~~md", "~~~~"), ("`````", "`````")])
def test_registro_estructurado_citado_dentro_de_otra_valla_no_cuenta(ledger, monkeypatch, apertura, cierre):
    lint = load_script(KIT / "ledger-lint.py")
    ejemplo = json.dumps(registro_valido(lint, 1, ["T-01"]))
    ledger.write_text(BASE + PENDIENTE_EN_PROSA + f"\nEjemplo del formato:\n\n{apertura}\n```revision-registro\n"
                      f"{ejemplo}\n```\n{cierre}\n", encoding="utf-8")
    section = lint.secciones_revision(source(ledger))[0]
    assert "registro" not in section and "registro_error" not in section
    for sin_kit in (False, True):
        assert decisiones_de_todos(ledger, "T-01", monkeypatch, sin_kit) == ("con-hallazgos", True, False)


def test_registro_estructurado_de_nivel_superior_tras_una_valla_cerrada_si_cuenta(ledger, monkeypatch):
    lint = load_script(KIT / "ledger-lint.py")
    real = lint.render_registro(registro_valido(lint, 2, ["T-01"]))
    ledger.write_text(BASE + PENDIENTE_EN_PROSA + "\n## Revisión de dos lentes — intento 2: Fase 1 (T-01) — "
                      "sin gaps\n\n~~~\n```revision-registro\n{}\n```\n~~~\n\n" + real
                      + "\n**Veredicto del plugin**: limpio\n", encoding="utf-8")
    section = lint.secciones_revision(source(ledger))[1]
    assert section["registro"]["alcance"] == ["T-01"] and "registro_error" not in section
    assert decisiones_de_todos(ledger, "T-01", monkeypatch)[0] == "limpia"


def test_registro_estructurado_con_alcance_distinto_de_la_cabecera_deja_indeterminada(ledger, monkeypatch):
    lint = load_script(KIT / "ledger-lint.py")
    ajeno = lint.render_registro(registro_valido(lint, 2, ["T-01"]))
    ledger.write_text(BASE + PENDIENTE_EN_PROSA + "\n## Revisión de dos lentes — intento 2: Fase 1 (T-02) — "
                      "sin gaps\n\n" + ajeno + "\n**Veredicto del plugin**: limpio\n", encoding="utf-8")
    section = lint.secciones_revision(source(ledger))[1]
    assert "registro" not in section and "alcance" in section["registro_error"][1]
    for sin_kit in (False, True):
        assert decisiones_de_todos(ledger, "T-01", monkeypatch, sin_kit) == ("con-hallazgos", True, False)
    decision = lint.decision_revision(lint.secciones_revision(source(ledger)), "T-02")
    assert decision["resultado"] == "indeterminada"
    assert any("alcance" in motivo for motivo in decision["motivos"]), decision["motivos"]
    assert any("alcance" in w for w in lint.lint(ledger)[1])


@pytest.mark.parametrize("cabecera", ["an Important", "a Critical", "trece Important", "Important: dos",
                                      "Critical: one", "thirteen Important", "veinte Critical",
                                      "Important: muchos", "Important: 1x"])
def test_recuento_en_palabras_no_reconocible_deja_indeterminada(ledger, monkeypatch, cabecera):
    ledger.write_text(CERRADA + HISTORICA.format(cabecera=cabecera, grado="Minor", correccion="deuda aceptada"),
                      encoding="utf-8")
    for sin_kit in (False, True):
        resultado, _gaps, aprobado = decisiones_de_todos(ledger, "T-01", monkeypatch, sin_kit)
        assert (resultado, aprobado) == ("indeterminada", False), cabecera


@pytest.mark.parametrize("cabecera", ["an Important", "Important: uno", "Critical: 0, Important: 1",
                                      "one Important", "1 Important"])
def test_recuento_en_palabras_que_cuadra_queda_limpia(ledger, monkeypatch, cabecera):
    ledger.write_text(CERRADA + HISTORICA.format(cabecera=cabecera, grado="Important", correccion="corregido"),
                      encoding="utf-8")
    assert decisiones_de_todos(ledger, "T-01", monkeypatch)[0] == "limpia", cabecera


@pytest.mark.parametrize("cabecera", ["Important: cero", "Critical: ninguno", "Important: none",
                                      "**Important:** 0", "cero Important", "ningún Critical"])
def test_recuento_cero_en_palabras_o_con_markdown_queda_limpia(ledger, monkeypatch, cabecera):
    """Revisión intento 2 de T-14, gap 1: el cero escrito y el markdown tras `Grado:` son un
    recuento legible (antes, cualquier valor no numérico tras `Grado:` quedaba indeterminado)."""
    ledger.write_text(CERRADA + HISTORICA.format(cabecera=cabecera, grado="Minor", correccion="deuda aceptada"),
                      encoding="utf-8")
    assert decisiones_de_todos(ledger, "T-01", monkeypatch)[0] == "limpia", cabecera


@pytest.mark.parametrize("cabecera", ["1 Important (subido de Minor a Important)",
                                      "1 Important; se pasó a Important la fila 1"])
def test_la_preposicion_a_no_cuenta_como_un_recuento(ledger, monkeypatch, cabecera):
    """Revisión intento 2 de T-14, gap 2: «a» solo cuenta uno como artículo al inicio de un
    recuento («— an Important»), no como preposición detrás de otra palabra («de Minor a Important»)."""
    ledger.write_text(CERRADA + HISTORICA.format(cabecera=cabecera, grado="Important", correccion="corregido"),
                      encoding="utf-8")
    assert decisiones_de_todos(ledger, "T-01", monkeypatch)[0] == "limpia", cabecera


@pytest.mark.parametrize("cabecera", ["dos críticos", "un crítico", "2 críticos", "dos criticos",
                                      "Críticos: 1"])
def test_recuento_de_criticos_en_castellano_no_falla_abierto(ledger, monkeypatch, cabecera):
    """Revisión intento 2 de T-14, gap 3: «dos críticos» declara Critical; con solo filas Minor la
    tarea no puede quedar limpia (antes daba `limpia` y Jira, Done)."""
    ledger.write_text(CERRADA + HISTORICA.format(cabecera=cabecera, grado="Minor", correccion="deuda aceptada"),
                      encoding="utf-8")
    for sin_kit in (False, True):
        resultado, _gaps, aprobado = decisiones_de_todos(ledger, "T-01", monkeypatch, sin_kit)
        assert (resultado, aprobado) == ("indeterminada", False), cabecera


def test_registro_estructurado_conserva_la_seleccion_de_lentes(ledger, tmp_path, monkeypatch):
    tasks = ("--tasks", "T-01,T-02", "--attempt", "1")
    assert writer(ledger, "review", *tasks, "--summary", "Fixture").returncode == 0
    marcada = writer(ledger, "record", *tasks, "--input",
                     registro_entrada(tmp_path, sel=seleccion(c=True)))
    row = json.loads(marcada.stdout)
    assert (marcada.returncode, row["status"]) == (1, "invalid_record") and "C" in row["message"], row
    sin = tmp_path / "sin-seleccion.json"
    sin.write_text(json.dumps({"lentes": {"A": "sin-hallazgos", "B": "sin-hallazgos", "C": "no-aplica",
                                          "D": "no-aplica"}, "hallazgos": []}), encoding="utf-8")
    row = json.loads(writer(ledger, "record", *tasks, "--input", str(sin)).stdout)
    assert row["status"] == "invalid_record" and "seleccion" in row["message"], row
    for malo in ("b22dcba HEAD", "T-01..HEAD", ""):
        row = json.loads(writer(ledger, "record", *tasks, "--input",
                                registro_entrada(tmp_path, sel=seleccion(rango=malo))).stdout)
        assert row["status"] == "invalid_record" and "rango" in row["message"], (malo, row)
    ok = writer(ledger, "record", *tasks, "--input",
                registro_entrada(tmp_path, sel=seleccion(c=True, d=True), C="sin-hallazgos", D="no-ejecutada"))
    assert ok.returncode == 0, ok.stdout + ok.stderr
    text = source(ledger)
    assert "Selección (`review-lens-select`, `b22dcba..c897f3d`): C marcada · D marcada." in text
    lint = load_script(KIT / "ledger-lint.py")
    record = lint.secciones_revision(text)[0]["registro"]
    assert record["seleccion"]["C"] == {"marcada": True, "motivo": "ruta x.py"}
    for sin_kit in (False, True):   # D marcada y no ejecutada: falla cerrado
        assert decisiones_de_todos(ledger, "T-01", monkeypatch, sin_kit)[0] == "indeterminada"


# ---------------------------------------------------------------------------------------------
# T-02 (auditoria-astra): `verdict limpio` exige el registro de T-14 y `Cerrada` es la del cierre vigente.

def test_verdict_sin_lentes_rechaza_la_revision_vacia_con_motivo(ledger):
    ledger.write_text(BASE.replace("- [ ] Pending.", "- [x] Pending."), encoding="utf-8")
    tasks = ("--tasks", "T-01,T-02", "--attempt", "1")
    assert writer(ledger, "review", *tasks, "--summary", "Fixture").returncode == 0
    assert "sin veredicto" in source(ledger)
    before = ledger.read_bytes()
    result = writer(ledger, "verdict", *tasks, "--result", "limpio")
    row = json.loads(result.stdout)
    assert (result.returncode, row["status"]) == (1, "review_record_missing"), row
    assert "record" in row["message"] and "A y B" in row["message"], row
    assert ledger.read_bytes() == before and "- **Estado**: completado" not in source(ledger)
    human = cli(ledger, "ledger-write", "verdict", str(ledger), *tasks, "--result", "limpio")
    assert human.returncode == 1 and "review_record_missing:" in human.stderr and "record" in human.stderr


@pytest.mark.parametrize("prose", [
    "| # | Grado | Gap | Tarea | Corrección | Evidencia |\n|---|---|---|---|---|---|\n"
    "| 1 | Minor | Texto | T-01 | deuda aceptada | a.py:1 |\n",
    "Lentes A+B sin gaps.\n",
])
def test_verdict_sin_lentes_rechaza_una_traza_solo_en_prosa(ledger, prose):
    ledger.write_text(BASE.replace("- [ ] Pending.", "- [x] Pending."), encoding="utf-8")
    tasks = ("--tasks", "T-01,T-02", "--attempt", "1")
    assert writer(ledger, "review", *tasks, "--summary", "Fixture — 0 Critical, 0 Important").returncode == 0
    ledger.write_text(source(ledger).replace("Pendiente de revisión; sin veredicto.",
                                             prose + "\nPendiente de revisión; sin veredicto."), encoding="utf-8")
    before = ledger.read_bytes()
    result = writer(ledger, "verdict", *tasks, "--result", "limpio")
    assert json.loads(result.stdout)["status"] == "review_record_missing", result.stdout
    assert ledger.read_bytes() == before


@pytest.mark.parametrize("sel, lentes, status, needle", [
    # C/D marcadas por review-lens-select y declaradas no ejecutadas o fallidas: la tarea no se cierra.
    ({"c": True}, {"C": "no-ejecutada"}, "review_indeterminate", "C"),
    ({"d": True}, {"D": "fallida"}, "review_indeterminate", "D"),
    ({}, {"B": "no-ejecutada"}, "review_indeterminate", "B"),
    # Marcadas y con resultado: cierra.
    ({"c": True, "d": True}, {"C": "sin-hallazgos", "D": "sin-hallazgos"}, None, None),
    ({}, {}, None, None),
])
def test_verdict_sin_lentes_exige_las_lentes_marcadas(ledger, tmp_path, sel, lentes, status, needle):
    ledger.write_text(BASE.replace("- [ ] Pending.", "- [x] Pending."), encoding="utf-8")
    tasks = ("--tasks", "T-01,T-02", "--attempt", "1")
    assert writer(ledger, "review", *tasks, "--summary", "Fixture").returncode == 0
    entrada = registro_entrada(tmp_path, sel=seleccion(**sel), **lentes)
    assert writer(ledger, "record", *tasks, "--input", entrada).returncode == 0
    before = ledger.read_bytes()
    result = writer(ledger, "verdict", *tasks, "--result", "limpio")
    row = json.loads(result.stdout)
    if status is None:
        assert result.returncode == 0, row
        assert source(ledger).count("- **Estado**: completado") == 2
        return
    assert (result.returncode, row["status"]) == (1, status), row
    assert f"lente {needle}" in row["message"], row
    assert ledger.read_bytes() == before


def test_verdict_sin_lentes_rechaza_un_registro_editado_a_mano(ledger, tmp_path):
    ledger.write_text(BASE.replace("- [ ] Pending.", "- [x] Pending."), encoding="utf-8")
    tasks = ("--tasks", "T-01,T-02", "--attempt", "1")
    assert writer(ledger, "review", *tasks, "--summary", "Fixture").returncode == 0
    entrada = registro_entrada(tmp_path, sel=seleccion(c=True), C="sin-hallazgos")
    assert writer(ledger, "record", *tasks, "--input", entrada).returncode == 0
    text = source(ledger)
    assert text.count('"C":"sin-hallazgos"') == 1
    ledger.write_text(text.replace('"C":"sin-hallazgos"', '"C":"no-aplica"'), encoding="utf-8")
    before = ledger.read_bytes()
    row = json.loads(writer(ledger, "verdict", *tasks, "--result", "limpio").stdout)
    assert row["status"] == "invalid_record" and "C" in row["message"], row
    assert ledger.read_bytes() == before


def cerradas(text, task):
    block = text.split(f"### {task}", 1)[1].split("\n### ", 1)[0].split("\n## ", 1)[0]
    return re.findall(r"^- \*\*Cerrada\*\*: (.*)$", block, re.M)


CLOSED_T01 = (BASE.replace("- **Estado**: borrador", "- **Estado**: completado\n- **Cerrada**: 2026-01-01", 1)
              .replace("| Fase 1 — Fixture | 0 |", "| Fase 1 — Fixture | 1 |")
              .replace("| **TOTAL** | **0** | **2** | **0.0%** |", "| **TOTAL** | **1** | **2** | **50.0%** |"))


def test_reabierta_actualiza_cerrada_en_el_cierre_vigente(ledger, tmp_path):
    today = datetime.date.today().isoformat()
    ledger.write_text(CLOSED_T01, encoding="utf-8")
    first = ("--tasks", "T-01", "--attempt", "1")
    assert writer(ledger, "review", *first, "--summary", "Fase 1").returncode == 0
    assert cerradas(source(ledger), "T-01") == []          # reabrir retira la fecha del cierre anterior
    gap = registro_entrada(tmp_path, [hallazgo(tareas=("T-01",))], B="hallazgos")
    assert writer(ledger, "record", *first, "--input", gap).returncode == 0
    assert writer(ledger, "verdict", *first, "--result", "gaps").returncode == 0
    assert "- **Estado**: en-progreso" in source(ledger).split("### T-02")[0]
    assert cerradas(source(ledger), "T-01") == []
    second = ("--tasks", "T-01", "--attempt", "2")
    assert writer(ledger, "review", *second, "--summary", "Fase 1").returncode == 0
    assert writer(ledger, "record", *second, "--input", registro_entrada(tmp_path)).returncode == 0
    clean = writer(ledger, "verdict", *second, "--result", "limpio")
    assert clean.returncode == 0, clean.stdout
    text = source(ledger)
    assert cerradas(text, "T-01") == [today]               # la fecha es la del cierre vigente
    assert text.count("## Revisión de dos lentes") == 2   # los cierres anteriores siguen en el registro
    lint = load_script(KIT / "ledger-lint.py")
    assert not lint.lint(ledger)[0]


@pytest.mark.parametrize("operation", ["state", "reconcile"])
def test_reabierta_actualiza_cerrada_sin_fecha_rancia(ledger, tmp_path, operation):
    today = datetime.date.today().isoformat()
    if operation == "state":
        ledger.write_text(CLOSED_T01, encoding="utf-8")
        assert writer(ledger, "state", "--task", "T-01", "--state", "en-progreso").returncode == 0
        assert cerradas(source(ledger), "T-01") == []
        return
    # Una fecha rancia en una tarea abierta (copiada a mano) se sustituye en el cierre, no se conserva.
    # T-02 fix1: el cierre de reconcile parte del registro estructurado, no de una sección en prosa.
    closed = closed_by_record(ledger, tmp_path)
    stale = re.sub(r"- \*\*Estado\*\*: completado\n- \*\*Cerrada\*\*: \S+",
                   "- **Estado**: en-revision\n- **Cerrada**: 2026-01-01", closed, count=1)
    ledger.write_text(stale.replace("| Fase 1 — Fixture | 1 |", "| Fase 1 — Fixture | 0 |")
                      .replace("| **TOTAL** | **1** | **2** | **50.0%** |", "| **TOTAL** | **0** | **2** | **0.0%** |"),
                      encoding="utf-8")
    assert cerradas(source(ledger), "T-01") == ["2026-01-01"]
    assert writer(ledger, "reconcile", "--tasks", "T-01").returncode == 0
    assert "- **Estado**: completado" in source(ledger).split("### T-02")[0]
    assert cerradas(source(ledger), "T-01") == [today]


def test_verdict_sin_lentes_la_regla_tiene_una_sola_fuente():
    root = KIT.parents[1]
    skill = (root / "skills/adversarial-review/SKILL.md").read_text(encoding="utf-8")
    rule = skill.split("### 6. Salida y traza", 1)[1].split("\n### ", 1)[0].split("\n## ", 1)[0]
    for fragment in ("`ledger-write.py record`", "`--result limpio`", "`review_record_missing`"):
        assert fragment in rule, fragment
    flow = (root / "agent-kits/implementer/references/classic-flow.md").read_text(encoding="utf-8")
    line = next(text for text in flow.splitlines() if "`ledger-write.py record`" in text)
    assert "`adversarial-review` §6" in line and "`review_record_missing`" not in line
    assert "cierre vigente" in line


@pytest.mark.parametrize("stage,exit_code,reads", [
    ("initial", 0, 3), ("persistent", 3, 2), ("locked", 3, 2), ("pinned", 3, 1),
])
def test_writer_retries_only_initial_unpinned_conflict(ledger, monkeypatch, stage, exit_code, reads):
    module = load_script(KIT / "ledger-write.py")
    read = module.IO.read
    calls = []

    def competing_read(path, *args, **kwargs):
        if path == ledger:
            calls.append(path)
            if stage == "persistent" or len(calls) == (2 if stage == "locked" else 1):
                raise module.WriteError("conflict", 3)
        return read(path, *args, **kwargs)

    monkeypatch.setattr(module.IO, "read", competing_read)
    args = ["state", str(ledger), "--task", "T-01", "--state", "en-progreso"]
    if stage == "pinned":
        args += ["--expected-sha256", module.digest(ledger.read_bytes())]
    assert module.main(args) == exit_code
    assert len(calls) == reads
    assert source(ledger).count("- **Estado**: en-progreso") == int(exit_code == 0)


@pytest.mark.parametrize("rango,vale", [
    ("b22dcba..HEAD", False), ("HEAD..b22dcba", False), ("b22dcba..feature/x", False), ("main..b22dcba", False),
    ("origin/main...b22dcba", False), ("b22dcba..b22dcba~1", True), ("b44adf9~1..c31b33c", True),
    ("b22dcba...c897f3d", True), ("a" * 40 + ".." + "b" * 40, True), ("sin-git..sin-git", True)])
def test_record_solo_acepta_un_rango_que_no_se_mueve(ledger, tmp_path, rango, vale):
    """gastar-menos T-03, fix2: the next attempt starts at the end of the range, so it cannot be HEAD or a branch."""
    tasks = ("--tasks", "T-01,T-02", "--attempt", "1")
    assert writer(ledger, "review", *tasks, "--summary", "Fixture").returncode == 0
    before = source(ledger)
    result = writer(ledger, "record", *tasks, "--input", registro_entrada(tmp_path, sel=seleccion(rango=rango)))
    row = json.loads(result.stdout)
    if vale:
        assert result.returncode == 0, row
    else:
        assert (result.returncode, row["status"]) == (1, "invalid_record") and "SHA" in row["message"], row
        assert source(ledger) == before
