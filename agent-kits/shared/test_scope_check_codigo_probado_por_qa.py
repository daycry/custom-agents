#!/usr/bin/env python3
"""scope-check.py --marca-qa / --desde-qa: the close is blocked if and only if a relevant,
non-documentation file changed since the code qa tested. Ejecuta: pytest -q."""
import json
import os
from pathlib import Path
import subprocess
import sys

import pytest

HERE = Path(__file__).resolve().parent
SCRIPT = HERE / "scope-check.py"
INI = "docs/roadmap/2026-01-01-demo"
GIT_ENV = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t", GIT_COMMITTER_NAME="t",
               GIT_COMMITTER_EMAIL="t@t")
LEDGER = """---
tasks: demo
estado: en-progreso
flujo: rapido
---
# Checklist — demo

- **Retro**: exenta (vía rápida)

## Resumen de progreso

| Fase | Completadas | Total | Progreso |
|---|---|---|---|
| Fase 1 — Uno | 0 | 1 | 0% |

## Fase 1 — Uno

### T-01 — Código

- **Descripción**: x
- **Estado**: en-progreso
- **Archivos**: `src/`, `agents/uno.md`, `docs/guia.md`, `docs/openapi.yaml`

**Criterios de aceptación**
- [ ] c
"""


def git(root, *args):
    return subprocess.run(["git", *args], cwd=root, check=True, capture_output=True, env=GIT_ENV,
                          encoding="utf-8").stdout.strip()


def put(root, rel, content="x\n"):
    path = Path(root) / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8", newline="\n")


def commit(root, *paths, message="c"):
    git(root, "add", "--", *paths)
    git(root, "commit", "-qm", message, "--", *paths)


def run(root, *args, env=None):
    result = subprocess.run([sys.executable, str(SCRIPT), INI, *args, "--json"], cwd=root, env=env,
                            capture_output=True, encoding="utf-8", errors="replace")
    return result.returncode, (json.loads(result.stdout) if result.stdout.strip() else {}), result.stderr


def mark(root, *args):
    code, row, err = run(root, "--marca-qa", *args)
    assert code == 0, (row, err)
    return row


@pytest.fixture
def repo(tmp_path):
    root = tmp_path / "p"
    root.mkdir()
    git(root, "init", "-q", "-b", "main")
    git(root, "config", "core.autocrlf", "false")
    put(root, f"{INI}/tasks.md", LEDGER)
    put(root, "src/app.py", "uno\n")
    put(root, "agents/uno.md", "agente\n")
    put(root, "otro/lib.py", "lib\n")
    git(root, "add", "-A")
    git(root, "commit", "-qm", "init")
    git(root, "checkout", "-qb", "feature/demo")
    put(root, "src/app.py", "dos\n")
    commit(root, "src/app.py", message="T-01: x")
    return root


# ---------------------------------------------------------------- normal sequence


def test_the_whole_normal_sequence_closes_without_a_warning(repo):
    put(repo, ".claude/usage-state.json", "{}")                   # start the meter
    put(repo, "src/nuevo.py", "n\n")
    commit(repo, "src/nuevo.py", message="T-01: nuevo")
    mark(repo)                                                    # qa is dispatched here
    put(repo, ".claude/usage-state.json", '{"a": 1}')
    put(repo, f"{INI}/testing/report.md")
    put(repo, f"{INI}/testing/raw/results.json", "{}")
    ledger = repo / INI / "tasks.md"
    ledger.write_text(ledger.read_text(encoding="utf-8") + "\nqa verde\n", encoding="utf-8", newline="\n")
    put(repo, "docs/guia.md")
    put(repo, "docs/knowledge/candidates/pending/x.json", "{}")
    put(repo, "docs/roadmap/README.md")
    put(repo, "CHANGELOG.md")
    put(repo, "README.es.md")
    commit(repo, "docs", "CHANGELOG.md", "README.es.md", message="docs")
    code, row, err = run(repo, "--desde-qa")
    assert (code, row["estado"], row["cambiados"], row["pendientes"]) == (0, "sin-cambios", [], [])
    assert "⚠️" not in err


@pytest.mark.parametrize("committed", [False, True])
@pytest.mark.parametrize("path,content", [
    ("src/app.py", "tres\n"), ("src/otro.py", "nuevo\n"), ("src/app.py", None),
    ("agents/uno.md", "otra orden\n"), ("docs/openapi.yaml", "openapi: 3.0.0\n"),
])
def test_code_of_the_initiative_changed_after_qa_blocks_and_names_the_file(repo, path, content, committed):
    mark(repo)
    if content is None:
        (repo / path).unlink()
    else:
        put(repo, path, content)
    if committed:
        commit(repo, path)
    code, row, _ = run(repo, "--desde-qa")
    assert (code, row["estado"], row["cambiados"]) == (1, "codigo-cambiado", [path])


def test_a_new_mark_after_repeating_qa_ends_the_block(repo):
    mark(repo)
    put(repo, "src/app.py", "tres\n")
    commit(repo, "src/app.py")
    assert run(repo, "--desde-qa")[0] == 1
    mark(repo)
    assert run(repo, "--desde-qa")[0] == 0
    text = (repo / INI / "tasks.md").read_text(encoding="utf-8")
    assert text.count("Código probado por qa") == 1


def test_a_change_undone_after_qa_does_not_block(repo):
    mark(repo)
    put(repo, "src/app.py", "tres\n")
    commit(repo, "src/app.py")
    put(repo, "src/app.py", "dos\n")
    commit(repo, "src/app.py")
    assert run(repo, "--desde-qa")[0] == 0


# ------------------------------------------------ what was already there, uncommitted


def test_a_commit_still_pending_is_reported_and_does_not_block_before_or_after_committing(repo):
    put(repo, "src/app.py", "tres\n")
    put(repo, "src/nuevo.py", "n\n")
    mark(repo)
    code, row, _ = run(repo, "--desde-qa")
    assert (code, row["pendientes"]) == (0, ["src/app.py", "src/nuevo.py"])
    commit(repo, "src/app.py", "src/nuevo.py")
    code, row, _ = run(repo, "--desde-qa")
    assert (code, row["pendientes"]) == (0, [])


@pytest.mark.parametrize("path,after", [
    ("src/app.py", "cuatro\n"), ("src/app.py", "dos\n"), ("src/nuevo.py", "otro\n")])
def test_own_uncommitted_code_blocks_when_its_content_changes(repo, path, after):
    put(repo, path, "tres\n")
    mark(repo)
    put(repo, path, after)          # "dos" goes back to the commit qa started from: still not what it tested
    code, row, _ = run(repo, "--desde-qa")
    assert (code, row["cambiados"]) == (1, [path])


def test_an_own_new_file_tested_uncommitted_and_deleted_blocks(repo):
    put(repo, "src/nuevo.py", "n\n")
    mark(repo)
    (repo / "src/nuevo.py").unlink()
    code, row, _ = run(repo, "--desde-qa")
    assert code == 1 and len(row["cambiados"]) == 1


def test_foreign_files_do_not_block_while_they_stay_out_of_the_branch(repo):
    put(repo, "ajeno/nota con espacios.py", "a\n")
    put(repo, "otro/lib.py", "a medias\n")
    mark(repo)
    assert run(repo, "--desde-qa")[0] == 0
    put(repo, "ajeno/nota con espacios.py", "b\n")
    put(repo, "ajeno/mas.py", "b\n")
    put(repo, "otro/lib.py", "lib\n")
    code, row, _ = run(repo, "--desde-qa")
    assert (code, row["cambiados"]) == (0, [])
    assert set(row["ajenos"]) == {"ajeno/nota con espacios.py", "ajeno/mas.py", "otro/lib.py"}


def test_a_foreign_file_committed_as_qa_saw_it_does_not_block(repo):
    put(repo, "ajeno/x.py", "a\n")
    mark(repo)
    commit(repo, "ajeno/x.py")
    assert run(repo, "--desde-qa")[0] == 0


def test_code_that_enters_the_branch_after_qa_blocks_even_if_no_task_declares_it(repo):
    mark(repo)
    git(repo, "checkout", "-q", "--", f"{INI}/tasks.md")   # the merge needs a clean ledger
    mark_line = run(repo, "--marca-qa")[1]
    assert mark_line["estado"] == "marcado"
    commit(repo, f"{INI}/tasks.md", message="ledger")
    git(repo, "checkout", "-q", "main")
    put(repo, "otro/lib.py", "de la base\n")
    commit(repo, "otro/lib.py")
    git(repo, "checkout", "-q", "feature/demo")
    git(repo, "merge", "-q", "--no-edit", "main")
    code, row, _ = run(repo, "--desde-qa")
    assert (code, row["cambiados"]) == (1, ["otro/lib.py"])


# ------------------------------------------------ same exclusions as the scope gate


def test_the_exclusions_are_those_of_the_scope_gate_and_declaring_a_file_wins(repo):
    put(repo, ".claude/dev.json", json.dumps({"alcance": {"excluir": ["ruido/**"]}}))
    mark(repo)
    for path in (".claude/settings.json", "CONTINUE-HERE.md", "docs/knowledge/journal/a.md", "ruido/x.py"):
        put(repo, path)
        commit(repo, path)
    code, row, err = run(repo, "--desde-qa")
    assert (code, row["cambiados"]) == (0, [])
    assert "ruido/x.py" in err                 # what a user glob hides is always said
    ledger = repo / INI / "tasks.md"
    ledger.write_text(ledger.read_text(encoding="utf-8").replace("`src/`", "`src/`, `.claude/settings.json`"),
                      encoding="utf-8", newline="\n")
    code, row, _ = run(repo, "--desde-qa")
    assert (code, row["cambiados"]) == (1, [".claude/settings.json"])


def test_the_index_and_the_object_store_are_left_untouched(repo):
    put(repo, "src/app.py", "tres\n")
    put(repo, "src/nuevo.py", "contenido unico\n")
    git(repo, "add", "src/app.py")
    objects = sorted((repo / ".git/objects").rglob("*"))
    before = git(repo, "status", "--porcelain", "--", "src")
    mark(repo)
    run(repo, "--desde-qa")
    assert git(repo, "status", "--porcelain", "--", "src") == before
    assert sorted((repo / ".git/objects").rglob("*")) == objects


def test_line_ending_conversion_is_not_a_change(repo):
    git(repo, "config", "core.autocrlf", "true")
    (repo / "src/app.py").write_bytes(b"tres\r\n")
    mark(repo)
    commit(repo, "src/app.py")
    assert run(repo, "--desde-qa")[0] == 0


def test_the_executable_bit_set_only_in_the_commit_is_not_a_change_where_the_disk_has_none(repo):
    git(repo, "config", "core.fileMode", "false")
    put(repo, "src/orden.sh", "#!/bin/sh\n")
    mark(repo)
    git(repo, "add", "--chmod=+x", "--", "src/orden.sh")
    git(repo, "commit", "-qm", "T-01: orden")
    assert git(repo, "ls-files", "-s", "src/orden.sh").startswith("100755")
    assert run(repo, "--desde-qa")[0] == 0


def test_an_untracked_nested_repository_does_not_break_the_check(repo):
    nested = repo / "ajeno" / "clon"
    nested.mkdir(parents=True)
    git(nested, "init", "-q")
    mark(repo)
    assert run(repo, "--desde-qa")[0] == 0


# ------------------------------------------------ explicit exits, no loop


def test_without_a_mark_the_exit_is_its_own_and_marking_solves_it(repo):
    code, row, err = run(repo, "--desde-qa")
    assert (code, row["estado"]) == (3, "sin-marca") and "--marca-qa" in err
    mark(repo)
    assert run(repo, "--desde-qa")[0] == 0


def test_qa_skipped_by_the_user_compares_with_the_reviewed_code_and_never_asks_for_qa(repo):
    mark(repo, "--sin-qa")
    code, row, _ = run(repo, "--desde-qa")
    assert (code, row["qa"]) == (0, "omitida")
    put(repo, "src/app.py", "tres\n")
    code, row, err = run(repo, "--desde-qa")
    assert (code, row["qa"]) == (1, "omitida")
    assert "--marca-qa --sin-qa" in err


@pytest.mark.parametrize("args", [("--desde-qa",), ("--marca-qa",)])
def test_without_git_the_exit_is_its_own_and_nothing_is_written(tmp_path, args):
    root = tmp_path / "sin"
    put(root, f"{INI}/tasks.md", LEDGER)
    env = dict(os.environ, GIT_CEILING_DIRECTORIES=str(tmp_path))
    code, row, _ = run(root, *args, env=env)
    assert (code, row["estado"]) == (3, "sin-git")
    assert (root / INI / "tasks.md").read_text(encoding="utf-8") == LEDGER


def test_a_mark_whose_commit_is_gone_has_its_own_exit(repo):
    mark(repo)
    ledger = repo / INI / "tasks.md"
    sha = git(repo, "rev-parse", "HEAD")
    ledger.write_text(ledger.read_text(encoding="utf-8").replace(sha, "0" * 40), encoding="utf-8", newline="\n")
    code, row, _ = run(repo, "--desde-qa")
    assert (code, row["estado"]) == (3, "marca-inalcanzable")


def test_a_squash_of_the_same_content_does_not_block(repo):
    put(repo, "src/app.py", "tres\n")
    commit(repo, "src/app.py")
    mark(repo)
    git(repo, "reset", "-q", "--soft", "main")
    commit(repo, "src/app.py", message="todo junto")
    assert run(repo, "--desde-qa")[0] == 0


def test_the_mark_carries_no_paths_and_keeps_the_ledger_valid(repo):
    put(repo, "ajeno/nombre-privado.py", "a\n")
    put(repo, "src/nuevo.py", "n\n")
    mark(repo)
    line = next(ln for ln in (repo / INI / "tasks.md").read_text(encoding="utf-8").splitlines()
                if "Código probado por qa" in ln)
    assert "privado" not in line and "nuevo" not in line and "/" not in line and "\\" not in line
    lint = subprocess.run([sys.executable, str(HERE / "ledger-lint.py"), f"{INI}/tasks.md"], cwd=repo,
                          capture_output=True, encoding="utf-8", errors="replace")
    assert lint.returncode == 0, lint.stdout


def test_the_mark_is_read_from_the_header_only(repo):
    ledger = repo / INI / "tasks.md"
    sha = git(repo, "rev-parse", "HEAD")
    ledger.write_text(ledger.read_text(encoding="utf-8") + f"\n- **Código probado por qa**: `{sha}`\n",
                      encoding="utf-8", newline="\n")
    assert run(repo, "--desde-qa")[1]["estado"] == "sin-marca"


@pytest.mark.parametrize("args", [
    ("--marca-qa", "--desde-qa"), ("--sin-qa",), ("--desde-qa", "--base", "main"), ("--desde-qa", "--warn-only")])
def test_incompatible_options_are_a_usage_error(repo, args):
    assert run(repo, *args)[0] == 2
