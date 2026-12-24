"""The commands that the review and close instructions hand over do what they are there for.

Only what can be executed is tested here: the commands are taken from the text and run in a real
repository, so rewording a sentence passes and handing over a command that hides changes fails.
What decides whether the code changed after qa is `scope-check.py` (test_scope_check_codigo_probado_por_qa.py)
and what rejects a range without SHA is `ledger-write.py record` (test_ledger_write_transitions.py).
Rules that are only prose are judged by the review: a test on their wording would not protect them.
"""

from pathlib import Path
import re
import shlex
import subprocess
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
REFS = ROOT / "skills/adversarial-review/references"
INI = "docs/roadmap/2026-01-01-demo"
LEDGER = """---
tasks: demo
estado: en-progreso
flujo: rapido
---
# Checklist — demo

## Fase 1 — Uno

### T-01 — Código

- **Estado**: en-progreso
- **Archivos**: `src/`

**Criterios de aceptación**
- [ ] c
"""


def _git(root, *args):
    return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *args], cwd=root, check=True,
                          capture_output=True, encoding="utf-8").stdout


def _put(root, rel, content):
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8", newline="\n")


@pytest.fixture
def repo(tmp_path):
    root = tmp_path / "p"
    _put(root, f"{INI}/tasks.md", LEDGER)
    _put(root, "src/comiteado.py", "uno\n")
    _put(root, "src/pendiente.py", "uno\n")
    _git(root, "init", "-q", "-b", "main")
    _git(root, "config", "core.autocrlf", "false")
    _git(root, "add", "-A")
    _git(root, "commit", "-qm", "init")
    return root


def _sources():
    """What every lens receives: the quoted contract line and the agent's own instructions."""
    prompts = (REFS / "lens-prompts.md").read_text(encoding="utf-8")
    quoted = "\n".join(re.findall(r"^> ?(.*)$", prompts, re.M)).split("»", 1)[0]
    return {"contract": quoted, "reviewer": (ROOT / "agents/reviewer.md").read_text(encoding="utf-8")}


def test_every_diff_a_lens_is_given_shows_committed_and_pending_changes(repo):
    base = _git(repo, "rev-parse", "HEAD").strip()
    _put(repo, "src/comiteado.py", "dos\n")
    _git(repo, "commit", "-qam", "T-01: x")
    _put(repo, "src/pendiente.py", "dos\n")
    for source, text in _sources().items():
        commands = re.findall(r"`(git diff [^`\n]*<[^`\n]*)`", text)
        assert commands, source
        for command in commands:
            shown = _git(repo, *shlex.split(re.sub(r"<[^>]+>", base, command))[1:])
            assert "src/comiteado.py" in shown and "src/pendiente.py" in shown, (source, command)


def test_the_contract_gives_a_command_that_lists_the_files_the_diff_cannot_show(repo):
    _put(repo, "src/carpeta/nuevo.py", "n\n")
    commands = re.findall(r"`(git (?:status|ls-files) [^`\n]*)`", _sources()["contract"])
    assert any("src/carpeta/nuevo.py" in _git(repo, *shlex.split(command)[1:]) for command in commands), commands


def test_the_documented_commands_mark_what_qa_tests_and_stop_the_close_when_code_changes(repo):
    text = (REFS / "correction-loop.md").read_text(encoding="utf-8")
    orders = re.findall(r'^python3 "\$SHAREDKIT/scope-check\.py" \S+ (--\S+(?: --\S+)*)', text, re.M)
    marks = [flags.split() for flags in orders if "--marca-qa" in flags]
    checks = [flags.split() for flags in orders if "--desde-qa" in flags]
    assert marks and len(checks) == 1, orders

    def run(flags):
        return subprocess.run([sys.executable, str(ROOT / "agent-kits/shared/scope-check.py"), INI, *flags],
                              cwd=repo, capture_output=True, encoding="utf-8", errors="replace").returncode

    for flags in marks:
        _put(repo, "src/comiteado.py", "uno\n")
        assert (run(flags), run(checks[0])) == (0, 0), flags
        _put(repo, "src/comiteado.py", "dos\n")
        assert run(checks[0]) == 1, flags
