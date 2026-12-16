#!/usr/bin/env python3
"""La regla ramaPrincipal de guardrail-check.py juzga la rama del repositorio que contiene cada fichero escrito.

Con la disciplina `worktree`, el implementer escribe en un worktree en rama de trabajo mientras el checkout
principal del proyecto puede estar en `master`; y un fichero de otro repositorio en `main` no debe pasar porque
el proyecto esté en una rama. Los repositorios se crean con `git init` real: la rama se lee de `.git/HEAD`.
"""
import importlib.util
import os
import subprocess

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("guardrail_check_rama_fichero", os.path.join(HERE, "guardrail-check.py"))
gc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gc)


def _repo(ruta, rama):
    os.makedirs(ruta, exist_ok=True)
    subprocess.run(["git", "init", "-q", ruta], check=True)
    subprocess.run(["git", "-C", ruta, "symbolic-ref", "HEAD", f"refs/heads/{rama}"], check=True)
    return ruta


def _write(ruta):
    return {"tool_name": "Write", "tool_input": {"file_path": ruta, "content": "x"}}


def _decide(payload, proyecto):
    return gc.decide(payload, proyecto, None, branch_fn=gc.rama_barata)


@pytest.fixture
def repos(tmp_path):
    return {
        "principal_master": _repo(str(tmp_path / "principal"), "master"),
        "worktree_feature": _repo(str(tmp_path / "worktree"), "feature/x"),
        "ajeno_main": _repo(str(tmp_path / "ajeno"), "main"),
        "proyecto_feature": _repo(str(tmp_path / "proyecto"), "feature/y"),
        "fuera": str(tmp_path / "sin-repo"),
    }


def test_un_worktree_en_rama_de_trabajo_pasa_con_el_principal_en_master(repos):
    destino = os.path.join(repos["worktree_feature"], "src", "nuevo", "app.py")
    assert _decide(_write(destino), repos["principal_master"]) is None


def test_un_repositorio_ajeno_en_main_se_deniega_con_el_proyecto_en_rama(repos):
    destino = os.path.join(repos["ajeno_main"], "src", "app.py")
    razon = _decide(_write(destino), repos["proyecto_feature"])
    assert razon and "«main»" in razon


def test_dentro_del_proyecto_decide_la_rama_del_proyecto(repos):
    assert _decide(_write(os.path.join(repos["principal_master"], "src", "app.py")), repos["principal_master"])
    assert _decide(_write("src/app.py"), repos["principal_master"])
    assert _decide(_write(os.path.join(repos["proyecto_feature"], "src", "app.py")), repos["proyecto_feature"]) is None


def test_una_ruta_fuera_de_todo_repositorio_sigue_la_rama_del_proyecto(repos):
    destino = os.path.join(repos["fuera"], "notas.md")
    assert _decide(_write(destino), repos["principal_master"])
    assert _decide(_write(destino), repos["proyecto_feature"]) is None


def test_el_ledger_de_otro_repositorio_en_main_sigue_permitido(repos):
    destino = os.path.join(repos["ajeno_main"], "docs", "roadmap", "2026-12-14-x", "tasks.md")
    assert _decide(_write(destino), repos["proyecto_feature"]) is None


def test_un_git_worktree_real_en_rama_de_trabajo_pasa_con_el_principal_en_master(tmp_path):
    principal = _repo(str(tmp_path / "principal"), "master")
    git = ["git", "-C", principal, "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false"]
    subprocess.run(git + ["commit", "-q", "--allow-empty", "-m", "base"], check=True)
    worktree = str(tmp_path / "wt")
    subprocess.run(git + ["worktree", "add", "-q", "-b", "feature/z", worktree], check=True)
    assert os.path.isfile(os.path.join(worktree, ".git")), "un worktree enlaza su repositorio con un fichero .git"
    assert _decide(_write(os.path.join(worktree, "src", "app.py")), principal) is None
    assert _decide(_write(os.path.join(principal, "src", "app.py")), principal)


def _native():
    spec_n = importlib.util.spec_from_file_location("native_guardrail_rama_fichero", os.path.join(HERE, "native-guardrail.py"))
    modulo = importlib.util.module_from_spec(spec_n)
    spec_n.loader.exec_module(modulo)
    return modulo


_ROLES = {"schema_version": 1, "runtimes": {"codex": {r: "custom-agents-" + r for r in ("implementer", "architect", "planner")}}}


def _parche(*rutas):
    return "*** Begin Patch\n" + "".join(f"*** Add File: {r}\n+x\n" for r in rutas) + "*** End Patch"


def test_la_guardia_nativa_consulta_la_rama_de_cada_repositorio_por_separado(repos):
    """Un parche que toca primero el worktree en rama y después el proyecto en master se deniega: la rama
    consultada para el worktree no puede quedarse como la del proyecto."""
    worktree = os.path.join(repos["worktree_feature"], "src", "a.py").replace(os.sep, "/")
    payload = {"agent_type": "custom-agents-implementer", "tool_name": "apply_patch",
               "tool_input": {"command": _parche(worktree, "src/b.py")}}
    resultado = _native().evaluate(payload, "codex", repos["principal_master"], roles=_ROLES,
                                   cfg={"alcance": True, "git": True, "ramaPrincipal": True})
    assert resultado["decision"] == "deny", resultado
    solo_worktree = {**payload, "tool_input": {"command": _parche(worktree)}}
    resultado = _native().evaluate(solo_worktree, "codex", repos["principal_master"], roles=_ROLES,
                                   cfg={"alcance": True, "git": True, "ramaPrincipal": True})
    assert resultado["decision"] != "deny", resultado


def _enlace_a(destino, enlace):
    """Junction en Windows (no exige privilegios) o symlink en POSIX; None si el sistema no deja crearlo."""
    try:
        if os.name == "nt":
            r = subprocess.run(["cmd", "/c", "mklink", "/J", enlace, destino], capture_output=True)
            return enlace if r.returncode == 0 and os.path.isdir(enlace) else None
        os.symlink(destino, enlace, target_is_directory=True)
        return enlace
    except OSError:
        return None


def _git_anidado_en_rama(proyecto, tmp_path):
    """`sub/` dentro del proyecto con un `.git` (fichero `gitdir:`) que apunta a un repositorio en rama de trabajo."""
    otro = _repo(str(tmp_path / "otro"), "feature/z")
    sub = os.path.join(proyecto, "sub")
    os.makedirs(sub)
    with open(os.path.join(sub, ".git"), "w", encoding="utf-8") as fh:
        fh.write("gitdir: " + os.path.join(otro, ".git").replace(os.sep, "/") + "\n")
    return sub


def test_un_git_anidado_en_rama_dentro_del_proyecto_en_main_no_abre_la_escritura(tmp_path):
    proyecto = _repo(str(tmp_path / "proyecto"), "main")
    sub = _git_anidado_en_rama(proyecto, tmp_path)
    assert _decide(_write(os.path.join(sub, "a.py")), proyecto), "ruta canónica: decide la rama del proyecto"


def test_un_alias_de_ruta_hacia_el_proyecto_en_main_no_abre_la_escritura(tmp_path):
    proyecto = _repo(str(tmp_path / "proyecto"), "main")
    _git_anidado_en_rama(proyecto, tmp_path)
    alias = _enlace_a(proyecto, str(tmp_path / "alias"))
    if alias is None:
        pytest.skip("el sistema no deja crear un junction ni un symlink")
    assert _decide(_write(os.path.join(alias, "sub", "a.py")), proyecto), "alias del proyecto con .git anidado en rama"
    assert _decide(_write(os.path.join(alias, "src", "b.py")), proyecto), "alias del proyecto sin .git anidado"


def test_un_repositorio_ajeno_en_main_alcanzado_con_puntos_se_deniega(repos):
    ajeno = os.path.basename(repos["ajeno_main"])
    relativa = f"../{ajeno}/src/a.py"
    absoluta = os.path.join(repos["proyecto_feature"], "..", ajeno, "src", "a.py")
    assert _decide(_write(relativa), repos["proyecto_feature"]), "ruta relativa con .."
    assert _decide(_write(absoluta), repos["proyecto_feature"]), "ruta absoluta con .."


def test_un_git_roto_fuera_del_proyecto_decide_con_la_rama_del_proyecto(tmp_path):
    proyecto = _repo(str(tmp_path / "proyecto"), "main")
    roto = tmp_path / "roto"
    roto.mkdir()
    (roto / ".git").write_text("basura\n", encoding="utf-8")
    assert _decide(_write(str(roto / "a.py")), proyecto), "rama ilegible: no puede abrir la escritura"


@pytest.mark.skipif(os.name != "nt", reason="la UNC solo existe en Windows; en POSIX `//` es una ruta absoluta")
def test_una_ruta_unc_no_se_recorre_en_busca_de_repositorio(monkeypatch, tmp_path):
    proyecto = _repo(str(tmp_path / "proyecto"), "feature/y")
    def prohibido(*_a, **_k):
        raise AssertionError("una ruta UNC no debe tocar el sistema de ficheros remoto")
    monkeypatch.setattr(gc.os.path, "exists", prohibido)
    monkeypatch.setattr(gc.os.path, "realpath", prohibido)
    assert gc._repositorio_externo("//nohost-xyz/share/dir/a.py", proyecto) is gc._NO_CLASIFICABLE


@pytest.mark.skipif(os.name != "nt", reason="prefijos de dispositivo y recursos administrativos de Windows")
def test_un_prefijo_de_dispositivo_hacia_un_repositorio_ajeno_en_main_se_deniega(repos):
    ajeno = os.path.abspath(repos["ajeno_main"])
    unidad, resto = os.path.splitdrive(ajeno)
    destinos = {
        "ruta larga": "\\\\?\\" + ajeno + "\\src\\a.py",
        "ruta larga con barras": "//?/" + ajeno.replace("\\", "/") + "/src/a.py",
        "dispositivo": "\\\\.\\" + ajeno + "\\src\\a.py",
        "recurso administrativo local": "\\\\?\\UNC\\localhost\\" + unidad[0] + "$" + resto + "\\src\\a.py",
        "recurso administrativo directo": "\\\\localhost\\" + unidad[0] + "$" + resto + "\\src\\a.py",
    }
    for nombre, destino in destinos.items():
        assert _decide(_write(destino), repos["proyecto_feature"]), nombre


def test_una_unc_de_red_no_se_recorre_ni_con_prefijo_de_dispositivo(monkeypatch, tmp_path):
    proyecto = _repo(str(tmp_path / "proyecto"), "feature/y")
    def prohibido(*_a, **_k):
        raise AssertionError("una UNC de red no debe tocar el sistema de ficheros remoto")
    monkeypatch.setattr(gc.os.path, "exists", prohibido)
    monkeypatch.setattr(gc.os.path, "realpath", prohibido)
    if os.name != "nt":
        pytest.skip("la UNC solo existe en Windows")
    for destino in ("//nohost-xyz/share/a.py", "\\\\?\\UNC\\nohost-xyz\\share\\a.py", "//?/UNC/nohost-xyz/share/a.py"):
        assert gc._repositorio_externo(destino, proyecto) is gc._NO_CLASIFICABLE, destino


@pytest.mark.skipif(os.name != "nt", reason="formas de ruta de Windows")
def test_toda_unc_se_deniega_sin_tocar_la_red_aunque_el_proyecto_este_en_rama(repos):
    ajeno = os.path.abspath(repos["ajeno_main"])
    unidad, resto = os.path.splitdrive(ajeno)
    recurso = unidad[0] + "$" + resto
    for destino in ("\\\\.\\UNC\\localhost\\" + recurso + "\\src\\a.py", "\\\\127.0.0.2\\" + recurso + "\\a.py",
                    "\\\\127.1\\" + recurso + "\\a.py", "\\\\localhost.\\" + recurso + "\\a.py", "//nohost-xyz/share/a.py"):
        razon = _decide(_write(destino), repos["proyecto_feature"])
        assert razon and "red" in razon, destino


@pytest.mark.skipif(os.name != "nt", reason="formas de ruta de Windows")
def test_un_volumen_por_guid_hacia_un_repositorio_ajeno_en_main_se_deniega(repos):
    ajeno = os.path.abspath(repos["ajeno_main"])
    unidad, resto = os.path.splitdrive(ajeno)
    r = subprocess.run(["mountvol", unidad + "\\", "/L"], capture_output=True,
                       encoding="oem", errors="replace")
    guid = r.stdout.strip()
    if r.returncode != 0 or not guid.startswith("\\\\?\\Volume{"):
        pytest.skip("mountvol no da el GUID del volumen")
    assert _decide(_write(guid.rstrip("\\") + resto + "\\src\\a.py"), repos["proyecto_feature"])


@pytest.mark.skipif(os.name != "nt", reason="formas de ruta de Windows")
def test_una_forma_de_ruta_que_no_se_puede_clasificar_se_deniega(repos):
    for destino in ("//?/GLOBALROOT/Device/NoExiste/x/a.py", "\\\\.\\PhysicalDrive99\\a.py"):
        assert _decide(_write(destino), repos["proyecto_feature"]), destino


@pytest.mark.skipif(os.name == "nt", reason="en POSIX la doble barra inicial es una ruta absoluta")
def test_una_doble_barra_en_posix_es_una_ruta_absoluta(repos):
    destino = "/" + os.path.abspath(repos["ajeno_main"]) + "/src/a.py"
    assert _decide(_write(destino), repos["proyecto_feature"])


@pytest.mark.skipif(os.name != "nt", reason="proyecto abierto por una ruta de red de Windows")
def test_un_proyecto_en_una_ruta_de_red_puede_escribir_dentro_de_si_mismo(tmp_path):
    en_rama = _repo(str(tmp_path / "proyecto"), "feature/y")
    en_main = _repo(str(tmp_path / "principal"), "main")
    def por_red(ruta):
        unidad, resto = os.path.splitdrive(os.path.abspath(ruta))
        return "\\\\localhost\\" + unidad[0] + "$" + resto
    if not os.path.isdir(por_red(en_rama)):
        pytest.skip("el recurso administrativo local no está accesible")
    assert _decide(_write("src/a.py"), por_red(en_rama)) is None, "relativa en un proyecto de red en rama"
    assert _decide(_write(por_red(en_rama) + "\\src\\a.py"), por_red(en_rama)) is None, "absoluta en el proyecto de red"
    assert _decide(_write("src/a.py"), por_red(en_main)), "el proyecto de red en main sigue protegido"
