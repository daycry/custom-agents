"""Prose contracts of the correction loop: what a reviewer reads, who settles the scope gate
and what may change after qa. Each test names the behaviour a reader of those files depends on."""

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
REFS = "skills/adversarial-review/references"


def _flat(path):
    return " ".join((ROOT / path).read_text(encoding="utf-8").replace("\n> ", " ").split())


def test_every_attempt_reads_the_diff_plus_the_untracked_files():
    prompts = _flat(f"{REFS}/lens-prompts.md")
    contract = prompts.split("Eres la Lente", 1)[1].split("»", 1)[0]
    assert "`git diff <desde>`" in contract and "ficheros sin seguimiento" in contract
    assert "git status --porcelain -uall" in contract
    # One source: no later instruction narrows the diff again, in the prompts or in the loop rules.
    assert "sustituye al rango" not in prompts and "SOLO el diff `<base>..HEAD`" not in prompts
    loop = _flat(f"{REFS}/correction-loop.md")
    assert "línea de contrato de `lens-prompts.md`" in loop and "`git diff <revisado>`" not in loop
    assert "ficheros sin seguimiento incluidos, en cualquier intento" in _flat("agents/reviewer.md")


def test_with_a_brief_the_orchestrator_settles_undeclared_files():
    core = _flat("agents/implementer.md")
    assert "un exit 1 debido SOLO a ficheros listados así en tu informe no impide `DONE`" in core
    done = _flat("agent-kits/dev-cycle/references/phase3-subagents.md").split("`DONE` (valida", 1)[1]
    done = done.split("`DONE_WITH_CONCERNS", 1)[0]
    assert "repites `scope-check.py` hasta exit 0 antes de revisar" in done


def test_no_code_changes_between_the_last_green_qa_and_the_close():
    step = _flat("commands/dev-cycle.md").split("3. **`qa`** →", 1)[1]
    assert step.index("pasada de menores de seguridad") < step.index("Pruebas E2E")
    loop = _flat(f"{REFS}/correction-loop.md")
    assert "antes de qa" in loop.split("## 3.", 1)[1][:60]
    assert "SHA que va a probar qa" in loop
    close = _flat("agent-kits/dev-cycle/references/phase6-close.md")
    assert "Ningún cambio de código posterior a la última qa verde llega al cierre" in close
    assert "pasada de menores de seguridad y después `qa`" in _flat("skills/quick-implement/SKILL.md")
    for flow, label in (("docs/FLOWS.md", "pasada de menores de seguridad"),
                        ("docs/en/FLOWS.md", "security-minors pass")):
        arrow = next(line for line in (ROOT / flow).read_text(encoding="utf-8").splitlines() if "| I[" in line)
        assert label in arrow, flow


@pytest.mark.parametrize("path", ["agents/qa.md", "agent-kits/implementer/references/classic-flow.md"])
def test_a_ledger_without_that_phase_section_is_read_whole(path):
    assert re.search(r"exit 1[^.]*no hay `## Fase N`", _flat(path))


def test_the_reviewed_range_is_recorded_with_sha():
    text = _flat("agent-kits/shared/ledger-write.md")
    assert "Los dos extremos de `rango` son SHA" in text and "nunca `HEAD` ni una rama" in text


def test_new_pieces_are_indexed_in_the_docs_and_not_in_claude_md():
    guide = _flat("skills/project-extensions/references/custom-agents-repo.md")
    table = guide.split("## Documentación (la pieza", 1)[1].split("Bilingüe EN/ES", 1)[0]
    assert "docs/README.md" in table and "CLAUDE.md" not in table


@pytest.mark.parametrize("path,with_brief", [
    ("docs/guides/quality-playbook.md", "el orquestador si hay brief"),
    ("docs/en/guides/quality-playbook.md", "the orchestrator writes the ledger when there is a brief"),
    ("docs/reference/core-workflows.md", "con brief los devuelve en su informe"),
    ("docs/en/reference/core-workflows.md", "with a brief it returns them in its report"),
    ("docs/agents/implementer.md", "en su informe con brief, en el ledger sin él"),
    ("docs/en/agents/implementer.md", "in its report with a brief, in the ledger without one"),
])
def test_docs_say_who_writes_the_ledger_with_a_brief(path, with_brief):
    assert with_brief in _flat(path)
