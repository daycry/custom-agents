#!/usr/bin/env python3
"""Los programas externos se buscan solo en las carpetas absolutas del PATH.

Dos partes:
- **Lista cerrada**: `LANZAN` y `LANZAN_JS` nombran cada fichero del plugin que lanza procesos. Uno nuevo falla
  hasta que se clasifica, y en Python cada uno lleva la misma instrucción (`GUARDA`) antes de cualquier función.
- **Conducta**: los scripts y el adaptador de OpenCode corren en un proyecto con ficheros llamados como los
  programas que usan (`SENUELOS`), que dejan una marca si alguien los ejecuta.

Ejecutar: python -m pytest -q tests/test_external_programs_come_from_the_path.py
"""
import ast
import importlib.util
import io
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import zipfile

import pytest

ROOT = Path(__file__).resolve().parents[1]
VARIABLE = "NoDefaultCurrentDirectoryInExePath"

# La instrucción única. Cada script la lleva escrita (no hay ayudante compartido: las skills viajan sin el kit).
GUARDA = '''
os.environ.update(NoDefaultCurrentDirectoryInExePath="1", PATH=os.pathsep.join(
    d for d in os.environ.get("PATH", os.defpath).split(os.pathsep) if os.path.isabs(d.strip('"'))) or os.sep)
'''
WHICH = '''
def _which(nombre):
    """`shutil.which` sin la carpeta actual, que en Windows gana al PATH antes de Python 3.12."""
    ruta = shutil.which(nombre)
    if ruta and os.path.dirname(ruta) in ("", os.curdir):
        ruta = shutil.which(nombre, path=os.environ["PATH"] + os.pathsep + os.curdir)
    return None if ruta and os.path.dirname(ruta) in ("", os.curdir) else ruta
'''

# fichero → "distribuido" (viaja con el plugin) o "desarrollo" (solo en el repositorio).
LANZAN = {
    "agent-kits/nemesis/tools/install-tools.py": "distribuido",
    "agent-kits/shared/commit-selection.py": "distribuido",   # solo nombra sus excepciones; lanza a través de scope-check
    "agent-kits/shared/doctor.py": "distribuido",
    "agent-kits/shared/execution-profile.py": "distribuido",
    "agent-kits/shared/guardrail-check.py": "distribuido",
    "agent-kits/shared/journal.py": "distribuido",
    "agent-kits/shared/ledger-write.py": "distribuido",
    "agent-kits/shared/model-tier.py": "distribuido",
    "agent-kits/shared/progress-report.py": "distribuido",
    "agent-kits/shared/scope-check.py": "distribuido",
    "agent-kits/shared/task-brief.py": "distribuido",
    "hooks/runtime-supervisor.py": "distribuido",
    "skills/adversarial-review/scripts/review-lens-select.py": "distribuido",
    "skills/changelog-sync/scripts/mutantes.py": "distribuido",
    "skills/code-health/scripts/code-health.py": "distribuido",
    "skills/dependency-upgrade/scripts/deps-inventory.py": "distribuido",
    "skills/knowledge-services/backends/kairos.py": "distribuido",
    "skills/plugin-panel/scripts/console_measure.py": "distribuido",
    "skills/plugin-panel/scripts/console_transport.py": "distribuido",
    "skills/training-data-services/scripts/export-cases.py": "distribuido",
    "skills/unit-tests/scripts/coverage-gate.py": "distribuido",
    "evals/run.py": "desarrollo",
    "scripts/bench-hooks.py": "desarrollo",
    "scripts/bench-session-end.py": "desarrollo",
    "scripts/build-handbook.py": "desarrollo",
    "scripts/demo/capture.py": "desarrollo",
    "scripts/demo/record.py": "desarrollo",
    "scripts/lint_plugin.py": "desarrollo",
    "scripts/release.py": "desarrollo",
}

# fichero → primer argumento de cada lanzamiento, en orden. Todos son una ruta ya resuelta, salvo lo que se anota.
LANZAN_JS = {
    "agent-kits/shared/codex-plugin-state.mjs": [
        "join(system", "process.env.COMSPEC || join(system", "process.execPath", "command", "process.execPath", "spec.file"],
    "hooks/opencode-plugin.js": ["taskkill", "nodeOutside(location.directory)"],
    "hooks/run-hook.mjs": ["launcher", "py", "py", "command", "py.command"],
    # el segundo es el Python de la proyección de modelos: corre con la carpeta del paquete, no la del proyecto
    "install/install.mjs": ["cmdWin ? CMD_EXE : real", "\"/bin/sh\"", "real", "python"],
    "interop/opencode/plugins/custom-agents/index.js": ["taskkill", "nodeOutside(location.directory)"],
}

_MODULOS = {"subprocess", "_winapi", "pty", "webbrowser", "multiprocessing"}
_DE_OS = re.compile(r"(system|popen|exec[lv]\w*|spawn[lv]\w*|posix_spawnp?|startfile)\Z")
_POR_NOMBRE = re.compile(r"(CreateProcess\w*|ShellExecute\w*|WinExec|create_subprocess_\w+|ProcessPoolExecutor)\Z")


def _piezas(*extensiones):
    """Los ficheros del plugin y del repositorio; fuera quedan las pruebas, lo de terceros y los registros."""
    for base in ("agent-kits", "hooks", "skills", "install", "interop", "statusline", "scripts", "evals", "docs"):
        for ruta in sorted((ROOT / base).rglob("*")):
            rel = ruta.relative_to(ROOT).as_posix()
            if (ruta.suffix not in extensiones or not ruta.is_file() or ruta.name.startswith("test_")
                    or "/node_modules/" in rel or "/assets/vendor/" in rel or rel.startswith("docs/roadmap/")):
                continue
            yield rel, ruta.read_text(encoding="utf-8")


def _lanza(arbol):
    """¿El módulo puede lanzar un proceso o buscar un programa? Basta con importar `subprocess`."""
    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.Import) and any(a.name.split(".")[0] in _MODULOS for a in nodo.names):
            return True
        if isinstance(nodo, ast.ImportFrom):
            nombres = {a.name for a in nodo.names}
            if ((nodo.module or "").split(".")[0] in _MODULOS or nodo.module == "shutil" and "which" in nombres
                    or nodo.module == "os" and any(_DE_OS.match(n) for n in nombres)
                    or any(_POR_NOMBRE.match(n) for n in nombres)):
                return True
        if isinstance(nodo, ast.Attribute):
            de = nodo.value.id if isinstance(nodo.value, ast.Name) else ""
            if de == "os" and _DE_OS.match(nodo.attr) or de == "shutil" and nodo.attr == "which" or _POR_NOMBRE.match(nodo.attr):
                return True
        if isinstance(nodo, ast.Call) and nodo.args and isinstance(nodo.args[0], ast.Constant):
            quien = nodo.func.attr if isinstance(nodo.func, ast.Attribute) else getattr(nodo.func, "id", "")
            if quien in ("import_module", "__import__") and nodo.args[0].value in _MODULOS:
                return True
    return False


def _solo_streams(bucle):
    """El bloque que reconfigura stdin, stdout y stderr: no llama a nada más."""
    return {ast.unparse(n.func) for n in ast.walk(bucle) if isinstance(n, ast.Call)} == {"_s.reconfigure"}


def _problemas(texto):
    """Por qué un módulo que lanza procesos no está protegido (lista vacía si lo está)."""
    arbol = ast.parse(texto)
    igual = ast.dump(ast.parse(GUARDA).body[0])
    sitio = next((i for i, nodo in enumerate(arbol.body) if ast.dump(nodo) == igual), None)
    if sitio is None:
        return ["falta la instrucción"]
    if any(not isinstance(nodo, (ast.Import, ast.ImportFrom)) and not (i == 0 and isinstance(nodo, ast.Expr))
           and not (isinstance(nodo, ast.For) and _solo_streams(nodo)) for i, nodo in enumerate(arbol.body[:sitio])):
        return ["la instrucción no va justo después de los import y del bloque de streams"]
    return []


def _which_sueltos(arbol):
    """Líneas con `shutil.which` fuera del envoltorio `_which` (idéntico en todos los scripts)."""
    dentro = set()
    canon = ast.dump(ast.parse(WHICH).body[0])
    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.FunctionDef) and nodo.name == "_which" and ast.dump(nodo) == canon:
            dentro.update(id(n) for n in ast.walk(nodo))
    return [n.lineno for n in ast.walk(arbol) if id(n) not in dentro and isinstance(n, ast.Attribute)
            and n.attr == "which" and isinstance(n.value, ast.Name) and n.value.id == "shutil"]


def test_every_python_file_that_starts_programs_is_listed():
    encontrados = {rel for rel, texto in _piezas(".py") if _lanza(ast.parse(texto))}
    assert encontrados == set(LANZAN), "clasifica en LANZAN lo nuevo y quita lo que ya no lanza"


@pytest.mark.parametrize("rel", sorted(LANZAN))
def test_the_search_rule_is_set_before_anything_can_start_a_program(rel):
    assert _problemas((ROOT / rel).read_text(encoding="utf-8")) == []


@pytest.mark.parametrize("rel", sorted(r for r, clase in LANZAN.items() if clase == "distribuido"))
def test_programs_are_looked_up_only_through_the_wrapper(rel):
    assert _which_sueltos(ast.parse((ROOT / rel).read_text(encoding="utf-8"))) == []


@pytest.mark.parametrize("codigo", [
    "import subprocess", "import subprocess as sp", "from subprocess import run", "import os\nos.system('x')",
    "import os\nos.execvp('x', [])", "from os import popen", "import shutil\nshutil.which('x')",
    "from shutil import which", "import importlib\nimportlib.import_module('subprocess')",
    "import asyncio\nasyncio.create_subprocess_exec('x')", "def f():\n    import subprocess",
    "from concurrent.futures import ProcessPoolExecutor", "import ctypes\nctypes.windll.kernel32.CreateProcessW"])
def test_the_scan_sees_every_way_to_start_a_program(codigo):
    assert _lanza(ast.parse(codigo))
    assert _problemas(codigo)


def test_a_late_or_different_rule_does_not_count():
    assert _problemas("import os, subprocess\n" + GUARDA) == []
    assert _problemas("import os, subprocess\nsubprocess.run(['x'])\n" + GUARDA)
    assert _problemas("import os, subprocess\ndef f():\n    pass\n" + GUARDA)
    assert _problemas("import os, subprocess\nos.environ.update(NoDefaultCurrentDirectoryInExePath='1')")
    assert _which_sueltos(ast.parse("import shutil\nshutil.which('x')")) == [2]
    assert _which_sueltos(ast.parse(WHICH)) == []


def _sin_comentarios_js(texto):
    texto = re.sub(r"/\*.*?\*/", "", texto, flags=re.S)
    return "\n".join(re.sub(r"(^|\s)//.*$", "", linea) for linea in texto.split("\n"))


_LANZAMIENTO_JS = re.compile(r"(?<![\w.$])(?:launchSync|launch|spawnSync|spawn|execFileSync|execFile|execSync|exec|fork)\(\s*([^,\n]+)")
_PROCESOS_JS = re.compile(r"child_process|\bBun\s*\.\s*(?:spawn|\$)|\bDeno\s*\.\s*(?:Command|run)\b|process\s*\.\s*binding|worker_threads.*exec")


def _lanzamientos_js(texto):
    codigo = _sin_comentarios_js(texto)
    return [m.group(1).strip() for m in _LANZAMIENTO_JS.finditer(codigo)]


def test_every_javascript_launch_is_listed():
    encontrados = {rel: _lanzamientos_js(texto) for rel, texto in _piezas(".js", ".mjs", ".cjs", ".ts")
                   if _PROCESOS_JS.search(_sin_comentarios_js(texto))}
    assert encontrados == LANZAN_JS, "revisa el lanzamiento: ruta ya resuelta, nunca un nombre suelto"


# ------------------------------------------------------------------ la instrucción, por sí sola

def _aplicar_guarda(monkeypatch, path):
    monkeypatch.delenv(VARIABLE, raising=False)
    if path is None:
        monkeypatch.delenv("PATH", raising=False)
    else:
        monkeypatch.setenv("PATH", path)
    exec(compile(GUARDA, "guarda", "exec"), {"os": os})   # monkeypatch restaura PATH y la variable
    return os.environ["PATH"]


def test_only_absolute_path_entries_are_kept_and_in_order(monkeypatch, tmp_path):
    una, dos = str(tmp_path / "una"), str(tmp_path / "dos")
    unir = os.pathsep.join
    assert _aplicar_guarda(monkeypatch, unir(["", ".", una, "bin", "..", f'"{dos}"', ""])) == unir([una, f'"{dos}"'])
    assert os.environ[VARIABLE] == "1"


@pytest.mark.parametrize("path", ["", ".", None])
def test_a_path_without_absolute_entries_does_not_mean_the_current_folder(monkeypatch, path):
    resultado = _aplicar_guarda(monkeypatch, path)
    assert resultado and all(os.path.isabs(d) or d == os.sep for d in resultado.split(os.pathsep))


# ------------------------------------------------------------------ conducta

SENUELOS = ("git", "node", "npm", "bash", "jq", "go", "claude", "codex", "find", "python3")
_MARCA = "ejecutados.txt"


def _senuelo(carpeta, nombre):
    """Un programa inofensivo que solo anota su nombre en `ejecutados.txt`, junto a él.

    En Windows es el lanzador de consola que Python trae con `ensurepip`, con un script propio dentro."""
    if os.name != "nt":
        fichero = carpeta / nombre
        fichero.write_text(f'#!/bin/sh\necho {nombre} >> "$(dirname "$0")/{_MARCA}"\n', encoding="utf-8")
        fichero.chmod(0o755)
        return
    import ensurepip
    rueda = next((Path(ensurepip.__file__).parent / "_bundled").glob("pip-*.whl"))
    lanzador = zipfile.ZipFile(rueda).read("pip/_vendor/distlib/t64.exe")
    dentro = io.BytesIO()
    with zipfile.ZipFile(dentro, "w") as paquete:
        paquete.writestr("__main__.py", "import os, sys\n"
                         f"with open(os.path.join(os.path.dirname(os.path.abspath(sys.argv[0])), {_MARCA!r}), 'a') as f:\n"
                         f"    f.write({nombre + chr(10)!r})\n")
    interprete = getattr(sys, "_base_executable", sys.executable)
    (carpeta / f"{nombre}.exe").write_bytes(lanzador + f'#!"{interprete}" -I -S\r\n'.encode() + dentro.getvalue())


def _git(carpeta, *args):
    subprocess.run([shutil.which("git"), "-c", "user.name=t", "-c", "user.email=t@example.test", "-c", "commit.gpgsign=false", *args],
                   cwd=carpeta, check=True, capture_output=True)


@pytest.fixture
def proyecto(tmp_path):
    if not shutil.which("git"):
        pytest.skip("hace falta git")
    raiz = tmp_path / "proyecto"
    iniciativa = raiz / "docs/roadmap/2026-01-01-demo"
    iniciativa.mkdir(parents=True)
    (raiz / ".codex").mkdir()          # con ella, `doctor.py` consulta el estado nativo a través de node
    (iniciativa / "tasks.md").write_text(
        "---\nestado: en-progreso\n---\n\n## Fase 1\n\n### T-01 — Demo\n\n- **Estado**: en-progreso\n"
        "- **Archivos**: `app.py`\n", encoding="utf-8")
    (raiz / "go.mod").write_text("module example.test/demo\n\ngo 1.21\n", encoding="utf-8")
    (raiz / "app.py").write_text("print(1)\n", encoding="utf-8")
    _git(raiz, "init", "-q", "-b", "main")
    _git(raiz, "add", "docs", "go.mod", "app.py")
    _git(raiz, "commit", "-q", "-m", "inicio")
    _git(raiz, "switch", "-q", "-c", "trabajo")
    (raiz / "app.py").write_text("print(2)\n", encoding="utf-8")
    for nombre in SENUELOS:
        _senuelo(raiz, nombre)
    return raiz


def _entorno(variante):
    """El entorno de la prueba, sin la variable (la sesión que lanza pytest puede traerla) y con un PATH corto."""
    env = {k: v for k, v in os.environ.items() if k.upper() not in (VARIABLE.upper(), "PATH", "CLAUDE_PROJECT_DIR",
                                                                   "CLAUDE_PLUGIN_ROOT", "ANTHROPIC_API_KEY")}
    carpetas = [str(Path(shutil.which(p)).parent) for p in ("git", "node") if shutil.which(p)]
    relativas = [".", ""] if variante == "path-con-entradas-relativas" else []
    env["PATH"] = os.pathsep.join([*relativas, *dict.fromkeys(carpetas)])
    env["PYTHONUTF8"] = "1"
    return env


def _marcados(raiz):
    marca = raiz / _MARCA
    return sorted(set(marca.read_text(encoding="utf-8").split())) if marca.exists() else []


VARIANTES = [
    pytest.param("path-normal", marks=pytest.mark.skipif(os.name != "nt", reason="solo Windows mira la carpeta actual")),
    "path-con-entradas-relativas",
]
ORDENES = {
    "scope-check": ["agent-kits/shared/scope-check.py", "docs/roadmap/2026-01-01-demo", "--json"],
    "review-lens-select": ["skills/adversarial-review/scripts/review-lens-select.py", "--json"],
    "doctor": ["agent-kits/shared/doctor.py", "--json"],
    "code-health": ["skills/code-health/scripts/code-health.py", ".", "--json"],
    "journal": ["agent-kits/shared/journal.py", "draft", "--root", ".", "--session-id", "demo"],
    "coverage-gate": ["skills/unit-tests/scripts/coverage-gate.py", ".", "--changed-only", "--json"],
    "deps-inventory": ["skills/dependency-upgrade/scripts/deps-inventory.py", ".", "--json"],
    "export-cases": ["skills/training-data-services/scripts/export-cases.py", "--out", "casos.jsonl"],
}


@pytest.mark.parametrize("variante", VARIANTES)
def test_the_decoys_would_run_without_the_rule(proyecto, variante):
    """Control: sin la instrucción, el mismo entorno sí ejecuta el fichero del proyecto."""
    codigo = "import subprocess; subprocess.run(['git', '--version'])"
    subprocess.run([sys.executable, "-c", codigo], cwd=proyecto, env=_entorno(variante), capture_output=True, timeout=60)
    assert _marcados(proyecto) == ["git"]


@pytest.mark.parametrize("variante", VARIANTES)
@pytest.mark.parametrize("orden", sorted(ORDENES))
def test_scripts_use_the_program_from_the_path_and_not_the_one_in_the_project(proyecto, orden, variante):
    script, *args = ORDENES[orden]
    r = subprocess.run([sys.executable, str(ROOT / script), *args], cwd=proyecto, env=_entorno(variante),
                       capture_output=True, encoding="utf-8", errors="replace", timeout=180)
    assert _marcados(proyecto) == [], r.stderr[-2000:]
    assert "Traceback" not in r.stderr
    if orden == "scope-check":        # y el git de verdad sí contestó
        assert "app.py" in r.stdout


@pytest.mark.parametrize("rel", sorted(r for r in LANZAN if "def _which(" in (ROOT / r).read_text(encoding="utf-8")) or ["ninguno"])
def test_a_lookup_that_always_starts_in_the_current_folder_is_discarded(rel, proyecto, monkeypatch):
    """Antes de Python 3.12, `shutil.which` pone siempre delante la carpeta actual en Windows."""
    assert rel != "ninguno", "ningún script lleva el envoltorio"
    monkeypatch.chdir(proyecto)
    monkeypatch.setenv("PATH", str(Path(shutil.which("git")).parent))
    spec = importlib.util.spec_from_file_location("con_envoltorio", ROOT / rel)
    modulo = importlib.util.module_from_spec(spec)
    monkeypatch.setitem(sys.modules, "con_envoltorio", modulo)
    spec.loader.exec_module(modulo)
    if hasattr(shutil, "_win_path_needs_curdir"):
        monkeypatch.setattr(shutil, "_win_path_needs_curdir", lambda *_: True)
        if os.name == "nt":
            assert os.path.dirname(shutil.which("git")) == os.curdir
    ruta = modulo._which("git")
    assert ruta is None or os.path.isabs(ruta) and Path(ruta).parent != proyecto
    assert modulo._which("claude") is None


# ------------------------------------------------------------------ adaptador de OpenCode y lanzador de hooks

def _adaptador(proyecto, env):
    """Un turno con el adaptador real; devuelve lo que dijo por stderr."""
    nodo = shutil.which("node")
    if not nodo:
        pytest.skip("hace falta node")
    codigo = f"""
      import plugin from {(ROOT / 'hooks/opencode-plugin.js').as_uri()!r};
      import {{ opencodeContext }} from {(ROOT / 'tests/helpers/opencode-context.mjs').as_uri()!r};
      const ctx = opencodeContext(process.cwd()), cleanup = await plugin.setup(ctx);
      await ctx.hooks.get('session.prompt')({{ sessionID: 'demo', prompt: {{ text: 'Decidimos usar Python' }} }});
      await cleanup();
    """
    (proyecto / ".claude").mkdir(exist_ok=True)
    r = subprocess.run([nodo, "--input-type=module", "-e", codigo], cwd=proyecto, env=env, capture_output=True,
                       encoding="utf-8", errors="replace", timeout=120)
    assert r.returncode == 0, r.stderr
    return r.stderr


@pytest.mark.parametrize("variante", VARIANTES)
def test_the_opencode_adapter_starts_the_node_of_the_path(proyecto, variante):
    env = _entorno(variante)
    env["CUSTOM_AGENTS_PYTHON"] = sys.executable
    _adaptador(proyecto, env)
    assert _marcados(proyecto) == []
    assert (proyecto / ".claude/session-prompts-demo.log").exists(), "el hook de verdad no corrió"


@pytest.mark.parametrize("hogar", ["fuera", "dentro"])
def test_the_opencode_adapter_skips_a_path_folder_inside_the_project(proyecto, hogar):
    """Salvo que el proyecto contenga la carpeta personal: ahí viven los programas del usuario."""
    env = _entorno("path-normal")
    env["CUSTOM_AGENTS_PYTHON"] = sys.executable
    dentro = proyecto / "herramientas"
    dentro.mkdir()
    _senuelo(dentro, "node")
    env["PATH"] = str(dentro) + os.pathsep + env["PATH"]
    if hogar == "dentro":
        env["HOME"] = env["USERPROFILE"] = str(proyecto)
    _adaptador(proyecto, env)
    assert _marcados(proyecto) == []
    assert _marcados(dentro) == (["node"] if hogar == "dentro" else [])


@pytest.mark.parametrize("variante", VARIANTES)
def test_the_hook_launcher_does_not_take_a_named_interpreter_from_the_project(proyecto, variante):
    if not shutil.which("node"):
        pytest.skip("hace falta node")
    env = _entorno(variante)
    env.update(CUSTOM_AGENTS_PYTHON="python3", CLAUDE_PROJECT_DIR=str(proyecto))
    subprocess.run([shutil.which("node"), str(ROOT / "hooks/run-hook.mjs"), "user-prompt-capture.sh"], cwd=proyecto, env=env,
                   input=json.dumps({"session_id": "demo", "prompt": "hola", "cwd": str(proyecto)}),
                   capture_output=True, encoding="utf-8", errors="replace", timeout=60)
    assert _marcados(proyecto) == []


if __name__ == "__main__":
    sys.exit(pytest.main([__file__, "-q"]))
