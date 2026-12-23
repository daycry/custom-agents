"""`scope-check.py` y `review-lens-select.py` parten del mismo merge-base con la rama principal: el más
reciente entre la copia local y su remoto ya descargado. El remoto de las pruebas es otra carpeta, que
además se borra antes de ejecutar los scripts: si alguno intentara descargar algo, fallaría."""
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCOPE = ROOT / "agent-kits/shared/scope-check.py"
LENSES = ROOT / "skills/adversarial-review/scripts/review-lens-select.py"
INI = "docs/roadmap/2026-01-01-demo"
LEDGER = """---
tasks: demo
estado: en-progreso
---
# Checklist — demo

## Fase 1 — Uno

### T-01 — Código

- **Estado**: en-progreso
- **Archivos**: `src/propio.py`

**Criterios de aceptación**
- [ ] c
"""
ENV = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t", GIT_COMMITTER_NAME="t",
           GIT_COMMITTER_EMAIL="t@t")


def git(cwd, *args):
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True,
                          encoding="utf-8", env=ENV).stdout.strip()


def commit(cwd, rel):
    path = Path(cwd) / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(LEDGER if rel.endswith("tasks.md") else rel + "\n", encoding="utf-8")
    git(cwd, "add", "-A")
    git(cwd, "commit", "-qm", rel)
    return git(cwd, "rev-parse", "HEAD")


def _writable(function, path, _info):
    os.chmod(path, stat.S_IRWXU)      # los objetos de git son de solo lectura en Windows
    function(path)


class Repo:
    """Clon con la rama principal en el commit inicial; `remote_commit` avanza solo la copia remota."""

    def __init__(self, tmp_path, main="master", remote="origin"):
        self.main, self.remote_name = main, remote
        self.remote, self.path = tmp_path / "remoto", tmp_path / "clon"
        self.remote.mkdir()
        git(self.remote, "init", "-q", "-b", main)
        self.initial = commit(self.remote, INI + "/tasks.md")
        git(tmp_path, "clone", "-q", "-o", remote, str(self.remote), str(self.path))

    def remote_commit(self, rel):
        sha = commit(self.remote, rel)
        git(self.path, "fetch", "-q", self.remote_name)
        return sha

    def branch(self, start):
        git(self.path, "checkout", "-q", "--no-track", "-b", "feature/demo", start)

    def check(self):
        """Resultado de `scope-check`, tras comprobar que los dos scripts muestran la misma base."""
        if self.remote.exists():
            shutil.rmtree(self.remote, onerror=_writable)
        scope, lenses = (subprocess.run([sys.executable, str(script), *args, "--json"], cwd=self.path, env=ENV,
                                        capture_output=True, text=True, encoding="utf-8")
                         for script, args in ((SCOPE, [INI]), (LENSES, [])))
        assert scope.stdout, scope.stderr
        scope, lenses = json.loads(scope.stdout), json.loads(lenses.stdout)
        assert scope["base_desc"] == lenses["base"], "los dos scripts muestran bases distintas"
        assert scope["cambiados"] == lenses["ficheros"] and lenses["avisos"] == []
        return scope


@pytest.mark.parametrize("main", ["master", "main"])
def test_a_file_already_merged_in_the_downloaded_remote_is_not_out_of_scope(tmp_path, main):
    repo = Repo(tmp_path, main)
    merged = repo.remote_commit("src/ajeno.py")
    repo.branch(f"origin/{main}")
    commit(repo.path, "src/propio.py")
    result = repo.check()
    assert (result["base"], result["fuera_de_alcance"], result["en_alcance"]) == (merged, [], ["src/propio.py"])
    assert f"origin/{main}" in result["base_desc"] and merged[:8] in result["base_desc"]


def test_unpushed_commits_in_the_local_main_branch_do_not_move_the_base_back(tmp_path):
    repo = Repo(tmp_path)
    local = commit(repo.path, "src/local.py")
    repo.branch("master")
    commit(repo.path, "src/propio.py")
    commit(repo.path, "src/olvidado.py")
    result = repo.check()
    assert result["base"] == local
    assert result["en_alcance"] == ["src/propio.py"] and result["fuera_de_alcance"] == ["src/olvidado.py"]


@pytest.mark.parametrize("start,expected", [("master", "local"), ("origin/master", "remote")])
def test_with_diverged_copies_the_base_is_the_one_the_branch_started_from(tmp_path, start, expected):
    repo = Repo(tmp_path)
    shas = {"local": commit(repo.path, "src/local.py"), "remote": repo.remote_commit("src/remoto.py")}
    repo.branch(start)
    commit(repo.path, "src/propio.py")
    result = repo.check()
    assert result["base"] == shas[expected]
    assert result["fuera_de_alcance"] == [] and result["en_alcance"] == ["src/propio.py"]


def test_a_branch_that_contains_both_diverged_copies_uses_the_remote_and_says_so(tmp_path):
    """Ninguna base es más reciente que la otra. Manda el remoto: los commits locales sin subir irían en
    la misma PR, así que sus ficheros cuentan como cambiados y no se pierde ninguno."""
    repo = Repo(tmp_path)
    commit(repo.path, "src/local.py")
    remote = repo.remote_commit("src/remoto.py")
    repo.branch("master")
    git(repo.path, "merge", "-q", "--no-edit", "origin/master")
    commit(repo.path, "src/propio.py")
    result = repo.check()
    assert result["base"] == remote and "divergido" in result["base_desc"]
    assert result["en_alcance"] == ["src/propio.py"] and result["fuera_de_alcance"] == ["src/local.py"]


def test_only_the_remote_copy_exists(tmp_path):
    repo = Repo(tmp_path)
    merged = repo.remote_commit("src/ajeno.py")
    repo.branch("origin/master")
    git(repo.path, "branch", "-q", "-D", "master")
    commit(repo.path, "src/propio.py")
    result = repo.check()
    assert (result["base"], result["fuera_de_alcance"]) == (merged, [])


def test_only_the_local_copy_exists(tmp_path):
    repo = Repo(tmp_path)
    git(repo.path, "remote", "remove", "origin")
    repo.branch("master")
    commit(repo.path, "src/propio.py")
    result = repo.check()
    assert result["base"] == repo.initial and "merge-base master" in result["base_desc"]


def test_the_remote_is_the_one_the_local_branch_follows(tmp_path):
    repo = Repo(tmp_path, remote="upstream")
    merged = repo.remote_commit("src/ajeno.py")
    repo.branch("upstream/master")
    commit(repo.path, "src/propio.py")
    result = repo.check()
    assert (result["base"], result["fuera_de_alcance"]) == (merged, [])
    assert "upstream/master" in result["base_desc"]


def test_a_remote_without_common_history_is_ignored(tmp_path):
    repo = Repo(tmp_path)
    git(repo.path, "checkout", "-q", "--orphan", "otra")
    alien = commit(repo.path, "src/otra.py")
    git(repo.path, "update-ref", "refs/remotes/origin/master", alien)
    repo.branch("master")
    commit(repo.path, "src/propio.py")
    result = repo.check()
    assert result["base"] == repo.initial and result["fuera_de_alcance"] == []


def test_on_the_main_branch_only_uncommitted_changes_count(tmp_path):
    repo = Repo(tmp_path)
    repo.remote_commit("src/ajeno.py")
    commit(repo.path, "src/local.py")
    (repo.path / "src/propio.py").write_text("x", encoding="utf-8")
    result = repo.check()
    assert result["base"] == "HEAD" and result["en_alcance"] == ["src/propio.py"]
    assert result["fuera_de_alcance"] == []
