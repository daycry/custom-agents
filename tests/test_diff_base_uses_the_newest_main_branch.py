"""`scope-check.py`, `review-lens-select.py` y `coverage-gate.py` parten del mismo merge-base con la rama principal: el más
reciente entre la copia local y su remoto ya descargado. El remoto de las pruebas es otra carpeta, que
además se borra antes de ejecutar los scripts: si alguno intentara descargar algo, fallaría."""
import importlib.util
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
COVERAGE = ROOT / "skills/unit-tests/scripts/coverage-gate.py"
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


def _module(script):
    spec = importlib.util.spec_from_file_location(script.stem.replace("-", "_") + "_base", script)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


MODULES = [_module(script) for script in (SCOPE, LENSES, COVERAGE)]


def _bases(path):
    """Las bases que eligen las tres puertas en el mismo repositorio (tiene que salir una sola)."""
    return {module.resolver_base(str(path), None)[0] for module in MODULES}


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
        assert scope["cambiados"] == lenses["ficheros"]
        assert scope["avisos"] == lenses["avisos"]
        assert _bases(self.path) == {scope["base"]}, "una de las tres puertas usa otra base"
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


# ---- Ninguna rama de trabajo puede ser la base: el diff saldría vacío y las puertas, apagadas ----

WORK_NAMES = ["wip/main", "wip/master", "main/wip", "a/b/main", "Main", "MASTER", "xmain", "main-2", "origin/main",
              "heads/main", "refs/heads/main", "refs/remotes/origin/main", "feature/demo"]
FOLLOWED = [("origin", "refs/remotes/origin/{}"), ("up/stream", "refs/remotes/up/stream/{}"), (".", "refs/heads/{}")]


@pytest.fixture(scope="module")
def work(tmp_path_factory):
    """Repo mínimo por rama principal: `<main>` en el commit inicial y HEAD en una rama con un commit propio."""
    repos = {}
    for main in ("main", "master"):
        path = tmp_path_factory.mktemp(main)
        git(path, "init", "-q", "-b", main)
        initial = commit(path, INI + "/tasks.md")
        for remote in ("origin", "up/stream"):
            git(path, "remote", "add", remote, "../no-existe")
        git(path, "checkout", "-q", "-b", "trabajo")
        repos[main] = (path, initial, commit(path, "src/olvidado.py"))
    return repos


@pytest.mark.parametrize("main", ["main", "master"])
@pytest.mark.parametrize("remote,template", FOLLOWED)
@pytest.mark.parametrize("name", WORK_NAMES)
def test_no_work_branch_can_be_the_base_whoever_follows_it(work, main, remote, template, name):
    path, initial, head = work[main]
    ref = template.format(name)
    if ref.lower() == f"refs/heads/{main}":      # en Windows sería el mismo fichero que la principal
        pytest.skip("la rama local no puede convivir con la principal")
    if name.startswith("main/") and remote == ".":
        pytest.skip("git no admite main/wip junto a main")
    git(path, "update-ref", ref, head)
    git(path, "config", f"branch.{main}.remote", remote)
    git(path, "config", f"branch.{main}.merge", f"refs/heads/{name}")
    try:
        assert _bases(path) == {initial}, "seguida por la rama principal local"
        git(path, "config", "--remove-section", f"branch.{main}")
        assert _bases(path) == {initial}, "sin seguimiento"
    finally:
        git(path, "update-ref", "-d", ref)
        subprocess.run(["git", "config", "--remove-section", f"branch.{main}"], cwd=path, capture_output=True)


def test_a_work_branch_that_differs_from_main_only_in_case_is_not_the_main_branch(tmp_path):
    """En un sistema de ficheros que no distingue mayúsculas, `refs/heads/main` abre el fichero de `Main`."""
    git(tmp_path, "init", "-q", "-b", "master")
    initial = commit(tmp_path, "base.txt")
    git(tmp_path, "checkout", "-q", "-b", "Main")
    commit(tmp_path, "src/olvidado.py")
    assert _bases(tmp_path) == {initial}


@pytest.mark.parametrize("reverse", [False, True])
def test_a_local_main_that_follows_the_other_main_name_is_valid(tmp_path, reverse):
    """Renombrar solo la copia local es legítimo: lo que cuenta es la rama en el remoto."""
    local, remote = ("master", "main") if reverse else ("main", "master")
    repo = Repo(tmp_path, remote)
    git(repo.path, "branch", "-m", remote, local)
    merged = repo.remote_commit("src/ajeno.py")
    repo.branch(f"origin/{remote}")
    commit(repo.path, "src/propio.py")
    result = repo.check()
    assert (result["base"], result["fuera_de_alcance"], result["avisos"]) == (merged, [], [])


def test_a_discarded_tracking_branch_is_reported_with_its_remedy(tmp_path):
    repo = Repo(tmp_path, "main")
    git(repo.path, "checkout", "-q", "-b", "wip/main")
    commit(repo.path, "src/olvidado.py")
    git(repo.path, "push", "-q", "-u", "origin", "HEAD")
    git(repo.path, "branch", "-q", "-u", "origin/wip/main", "main")
    result = repo.check()
    assert result["base"] == repo.initial and result["fuera_de_alcance"] == ["src/olvidado.py"]
    [notice] = result["avisos"]
    assert "wip/main" in notice and "--base" in notice
    assert notice in _module(COVERAGE).resolver_base(str(repo.path), None)[1]


def test_a_followed_main_branch_that_was_never_downloaded_leaves_the_local_one(tmp_path):
    repo = Repo(tmp_path)
    git(repo.path, "update-ref", "-d", "refs/remotes/origin/master")
    repo.branch("master")
    commit(repo.path, "src/propio.py")
    result = repo.check()
    assert (result["base"], result["avisos"]) == (repo.initial, [])
