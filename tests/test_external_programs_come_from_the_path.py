#!/usr/bin/env python3
"""Los programas externos se buscan solo en las carpetas absolutas del PATH.

Dos partes:
- **Lista cerrada**: `LANZAN` y `LANZAN_JS` nombran cada fichero del plugin que lanza procesos. Uno nuevo falla
  hasta que se clasifica. En Python cada uno lleva la misma instrucción (`GUARDA`) antes de cualquier función; en
  JavaScript, `child_process` se importa solo con nombres y ningún lanzamiento recibe un nombre sin carpeta.
  Los adaptadores de memoria no pueden tocar el entorno al cargarse: aplican la misma regla al entorno de cada
  proceso que lanzan (`_problemas_adaptador` y las pruebas de su sección).
- **Conducta**: los scripts, el adaptador de OpenCode y el lanzador de hooks corren en un proyecto con ficheros de
  prueba (`SENUELOS`), que dejan una marca si alguien los ejecuta.

Ejecutar: python -m pytest -q tests/test_external_programs_come_from_the_path.py
Con otra versión de Node: `CUSTOM_AGENTS_TEST_NODE=<ruta de node>` (sin ella, el `node` del PATH).
"""
import ast
import importlib.util
import io
import json
import ntpath
import os
from pathlib import Path
import posixpath
import re
import shutil
import subprocess
import sys
from types import SimpleNamespace
import zipfile

import pytest

ROOT = Path(__file__).resolve().parents[1]
VARIABLE = "NoDefaultCurrentDirectoryInExePath"

# La instrucción única. Cada script la lleva escrita (no hay ayudante compartido: las skills viajan sin el kit).
GUARDA = '''
vars(os).setdefault("_entorno_del_usuario", {
    k: os.environ.get(k) for k in ("PATH", "NoDefaultCurrentDirectoryInExePath")})
os.environ.update(NoDefaultCurrentDirectoryInExePath="1", PATH=os.pathsep.join(d for d in (
    e.strip('"') if os.name == "nt" else e for e in os.environ.get("PATH", os.defpath).split(os.pathsep))
    if os.path.isabs(d)) or os.sep)
'''
WHICH = '''
def _which(nombre):
    """`shutil.which` que solo devuelve rutas absolutas."""
    ruta = shutil.which(nombre)
    if ruta and not os.path.isabs(ruta):
        ruta = shutil.which(nombre, path=os.environ["PATH"] + os.pathsep + os.curdir)
    return ruta if ruta and os.path.isabs(ruta) else None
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
    "skills/knowledge-services/backends/kairos.py": "adaptador",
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
        "join(system", "commandInterpreter()", "process.execPath", "command", "process.execPath", "spec.file"],
    "hooks/opencode-plugin.js": ["taskkill", "nodeOutside(location.directory)"],
    "hooks/run-hook.mjs": ["launcher", "py", "py", "command", "py.command"],
    "install/install.mjs": ["cmdWin ? commandInterpreter() : real", "\"/bin/sh\"", "real", "python"],
    "interop/opencode/plugins/custom-agents/index.js": ["taskkill", "nodeOutside(location.directory)"],
}

_MODULOS = {"subprocess", "_winapi", "pty", "webbrowser", "multiprocessing"}
_OPACOS = {"os", "shutil"}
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
    """¿El módulo puede lanzar un proceso o buscar un programa? Basta con importar `subprocess`, o con usar `os` o
    `shutil` de una forma que no deja ver qué se llama: con alias, importados enteros o como un valor (salvo
    `getattr` y `hasattr` con el nombre escrito, si no es el de un lanzador)."""
    bases = {id(n.value) for n in ast.walk(arbol) if isinstance(n, ast.Attribute)}
    bases |= {id(n.args[0]) for n in ast.walk(arbol) if isinstance(n, ast.Call) and getattr(n.func, "id", "") in ("getattr", "hasattr")
              and len(n.args) > 1 and isinstance(n.args[1], ast.Constant)
              and not _DE_OS.match(str(n.args[1].value)) and n.args[1].value != "which"}
    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.Name) and nodo.id in _OPACOS and id(nodo) not in bases:
            return True
        if isinstance(nodo, ast.Import) and any(a.name.split(".")[0] in _MODULOS or a.name in _OPACOS and a.asname
                                                for a in nodo.names):
            return True
        if isinstance(nodo, ast.ImportFrom):
            nombres = {a.name for a in nodo.names}
            if ((nodo.module or "").split(".")[0] in _MODULOS or nodo.module in _OPACOS and "*" in nombres or nodo.module == "shutil" and "which" in nombres
                    or nodo.module == "os" and any(_DE_OS.match(n) for n in nombres)
                    or any(_POR_NOMBRE.match(n) for n in nombres)):
                return True
        if isinstance(nodo, ast.Attribute):
            de = nodo.value.id if isinstance(nodo.value, ast.Name) else ""
            if de == "os" and _DE_OS.match(nodo.attr) or de == "shutil" and nodo.attr == "which" or _POR_NOMBRE.match(nodo.attr):
                return True
        if isinstance(nodo, ast.Call) and nodo.args and isinstance(nodo.args[0], ast.Constant):
            quien = nodo.func.attr if isinstance(nodo.func, ast.Attribute) else getattr(nodo.func, "id", "")
            if quien in ("import_module", "__import__") and nodo.args[0].value in _MODULOS | _OPACOS:
                return True
    return False


def _solo_streams(bucle):
    """El bloque que reconfigura stdin, stdout y stderr: no llama a nada más."""
    return {ast.unparse(n.func) for n in ast.walk(bucle) if isinstance(n, ast.Call)} == {"_s.reconfigure"}


def _problemas(texto):
    """Por qué un módulo que lanza procesos no está protegido (lista vacía si lo está)."""
    arbol = ast.parse(texto)
    igual = [ast.dump(nodo) for nodo in ast.parse(GUARDA).body]
    cuerpo = [ast.dump(nodo) for nodo in arbol.body]
    sitio = next((i for i in range(len(cuerpo)) if cuerpo[i:i + len(igual)] == igual), None)
    if sitio is None:
        return ["falta la instrucción"]
    if any(not isinstance(nodo, (ast.Import, ast.ImportFrom)) and not (i == 0 and isinstance(nodo, ast.Expr))
           and not (isinstance(nodo, ast.For) and _solo_streams(nodo)) for i, nodo in enumerate(arbol.body[:sitio])):
        return ["la instrucción no va justo después de los import y del bloque de streams"]
    return []


def _which_sueltos(arbol):
    """Líneas que usan `which` fuera del envoltorio `_which` (idéntico en todos), o `shutil` con alias o entero."""
    dentro = set()
    canon = ast.dump(ast.parse(WHICH).body[0])
    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.FunctionDef) and nodo.name == "_which" and ast.dump(nodo) == canon:
            dentro.update(id(n) for n in ast.walk(nodo))
    return [n.lineno for n in ast.walk(arbol) if id(n) not in dentro and (
        isinstance(n, ast.Attribute) and n.attr == "which"
        or isinstance(n, ast.Import) and any(a.name == "shutil" and a.asname for a in n.names)
        or isinstance(n, ast.ImportFrom) and n.module == "shutil" and any(a.name in ("which", "*") for a in n.names))]


def test_every_python_file_that_starts_programs_is_listed():
    encontrados = {rel for rel, texto in _piezas(".py") if _lanza(ast.parse(texto))}
    assert encontrados == set(LANZAN), "clasifica en LANZAN lo nuevo y quita lo que ya no lanza"


@pytest.mark.parametrize("rel", sorted(r for r, clase in LANZAN.items() if clase != "adaptador"))
def test_the_search_rule_is_set_before_anything_can_start_a_program(rel):
    assert _problemas((ROOT / rel).read_text(encoding="utf-8")) == []


@pytest.mark.parametrize("rel", sorted(r for r, clase in LANZAN.items() if clase != "desarrollo"))
def test_programs_are_looked_up_only_through_the_wrapper(rel):
    assert _which_sueltos(ast.parse((ROOT / rel).read_text(encoding="utf-8"))) == []


@pytest.mark.parametrize("codigo", [
    "import subprocess", "import subprocess as sp", "from subprocess import run", "import os\nos.system('x')",
    "import os\nos.execvp('x', [])", "from os import popen", "import shutil\nshutil.which('x')",
    "from shutil import which", "import importlib\nimportlib.import_module('subprocess')",
    "import asyncio\nasyncio.create_subprocess_exec('x')", "def f():\n    import subprocess",
    "from concurrent.futures import ProcessPoolExecutor", "import ctypes\nctypes.windll.kernel32.CreateProcessW",
    "import os as o", "import shutil as sh", "from os import *", "from shutil import *", "from subprocess import *",
    "import os\ngetattr(os, nombre)", "import os\ngetattr(os, 'popen')", "import os\no = os", "import shutil\nvars(shutil)",
    "import importlib\nimportlib.import_module('os')"])
def test_the_scan_sees_these_ways_to_reach_a_launcher(codigo):
    assert _lanza(ast.parse(codigo))
    assert _problemas(codigo)


def test_a_late_or_different_rule_does_not_count():
    assert _problemas("import os, subprocess\n" + GUARDA) == []
    assert _problemas("import os, subprocess\nsubprocess.run(['x'])\n" + GUARDA)
    assert _problemas("import os, subprocess\ndef f():\n    pass\n" + GUARDA)
    assert _problemas("import os, subprocess\nos.environ.update(NoDefaultCurrentDirectoryInExePath='1')")
    assert _which_sueltos(ast.parse("import shutil\nshutil.which('x')")) == [2]
    assert _which_sueltos(ast.parse("import shutil as sh\nsh.which('x')")) == [1, 2]
    assert _which_sueltos(ast.parse("from shutil import which")) == [1]
    assert _which_sueltos(ast.parse(WHICH)) == []


def _sin_comentarios_js(texto):
    texto = re.sub(r"/\*.*?\*/", "", texto, flags=re.S)
    return "\n".join(re.sub(r"(^|\s)//.*$", "", linea) for linea in texto.split("\n"))


_LANZAMIENTO_JS = re.compile(r"(?<![\w.$])(?:launchSync|launch|spawnSync|spawn|execFileSync|execFile|execSync|exec|fork)\s*(?:\?\.\s*)?\(\s*([^,\n]+)")
_IMPORT_JS = re.compile(r"import\s*\{([^}]*)\}\s*from\s*(['\"])(?:node:)?child_process\2")
# lanzadores que se usan como valor (no como llamada): la inyección de dobles de `terminateProcessTree`
_VALORES_JS = {"agent-kits/shared/codex-plugin-state.mjs": ["spawn", "spawnSync"]}
_BUSCADORES_JS = re.compile(r"\b(?:candidates|rutaDe\w*|join)\((?:[^()]|\([^()]*\))*\)")
_SUELTO_JS = re.compile(r"(?:^|=|\?|:|\|\|)\s*(['\"`])[^'\"`/\\]+\1")
_PROCESOS_JS = re.compile(r"child_process|\bBun\s*\.\s*(?:spawn|\$)|\bDeno\s*\.\s*(?:Command|run)\b|process\s*\.\s*binding|worker_threads.*exec")


def _lanzamientos_js(texto):
    codigo = _sin_comentarios_js(texto)
    return [_hasta_el_cierre(m.group(1)).strip() for m in _LANZAMIENTO_JS.finditer(codigo)]


def _hasta_el_cierre(expresion):
    """El primer argumento, sin el paréntesis que cierra la llamada ni lo que venga detrás."""
    abiertos = 0
    for i, letra in enumerate(expresion):
        abiertos += {"(": 1, ")": -1}.get(letra, 0)
        if abiertos < 0:
            return expresion[:i]
    return expresion


def _importacion_opaca_js(texto):
    """¿`child_process` se carga de otra forma que `import { nombre, … }`, sin alias?"""
    codigo = _sin_comentarios_js(texto)
    resto = _IMPORT_JS.sub(lambda m: "" if re.fullmatch(r"\s*\w+(\s*,\s*\w+)*\s*,?\s*", m.group(1)) else m.group(0), codigo)
    return "child_process" in resto or "getBuiltinModule" in resto


def _valores_js(texto):
    """Los lanzadores importados que aparecen sin llamarlos: con otro nombre, la lista no los vería."""
    codigo = _sin_comentarios_js(texto)
    nombres = {n.strip() for m in _IMPORT_JS.finditer(codigo) for n in m.group(1).split(",") if n.strip()}
    codigo = _IMPORT_JS.sub("", codigo)
    return [m.group(1) for m in re.finditer(r"(?<![\w.$'\"])(\w+)\b(?!\s*(?:\?\.\s*)?\()", codigo) if m.group(1) in nombres]


def _nombres_sueltos_js(texto):
    """Lanzamientos que pueden recibir un nombre sin carpeta: escrito ahí, o en una asignación de lo que se lanza."""
    codigo = _sin_comentarios_js(texto)
    malos = []
    for lanzado in _lanzamientos_js(texto):
        expresiones = [lanzado]
        if re.fullmatch(r"\w+", lanzado):
            expresiones += [m.group(1) for m in re.finditer(rf"(?<![\w.$]){lanzado}\s*=(?![=>])([^;\n]*)", codigo)]
        malos += [e.strip() for e in expresiones if _SUELTO_JS.search(_BUSCADORES_JS.sub("R", e).strip())]
    return malos


def test_every_javascript_launch_is_listed():
    encontrados = {rel: _lanzamientos_js(texto) for rel, texto in _piezas(".js", ".mjs", ".cjs", ".ts")
                   if _PROCESOS_JS.search(_sin_comentarios_js(texto))}
    assert encontrados == LANZAN_JS, "revisa el lanzamiento: ruta ya resuelta, nunca un nombre suelto"


@pytest.mark.parametrize("rel", sorted(LANZAN_JS))
def test_no_javascript_launch_takes_a_name_without_a_folder(rel):
    texto = (ROOT / rel).read_text(encoding="utf-8")
    assert _nombres_sueltos_js(texto) == []
    assert not _importacion_opaca_js(texto)
    assert _valores_js(texto) == _VALORES_JS.get(rel, [])


def test_the_javascript_scan_sees_these_forms():
    trae = "import { spawn } from 'node:child_process';\n"
    assert not _importacion_opaca_js(trae) and _valores_js(trae + "spawn(ruta)") == []
    for codigo in ("import cp from 'child_process'", "import * as cp from 'node:child_process'",
                   "import { spawn as s } from 'node:child_process'", "const { spawn } = require('child_process')",
                   "const cp = await import('node:child_process')", "process.getBuiltinModule('child_' + 'process')"):
        assert _importacion_opaca_js(codigo), codigo
    assert _valores_js(trae + "const s = spawn; s(ruta)") == ["spawn"]
    assert _lanzamientos_js("spawn?.(ruta, [])") == ["ruta"]
    for codigo in ("spawn('x', [])", 'spawn("x")', "spawn(a || 'x', [])", "let c = a ? b : 'x';\nspawn(c, [])",
                   "c = 'x'\nspawn(c)"):
        assert _nombres_sueltos_js(codigo), codigo
    for codigo in ("spawn('/bin/sh', [])", "const c = join(d, 'x');\nspawn(c)", "spawn(process.execPath, ['x'])",
                   "let c = first(candidates(['x']));\nspawn(c)"):
        assert _nombres_sueltos_js(codigo) == [], codigo


# ------------------------------------------------------------------ la instrucción, por sí sola

def _aplicar_guarda(sistema, path, **resto):
    """La instrucción con las reglas de rutas de `sistema`, sin tocar el entorno de la prueba."""
    rutas = ntpath if sistema == "nt" else posixpath
    entorno = dict(resto) if path is None else dict(resto, PATH=path)
    falso = SimpleNamespace(name=sistema, path=rutas, pathsep=rutas.pathsep, sep=rutas.sep, defpath=rutas.defpath, environ=entorno)
    exec(compile(GUARDA, "guarda", "exec"), {"os": falso})
    return falso


@pytest.mark.parametrize("sistema, entradas, quedan", [
    ("nt", ["", ".", "C:\\una", "bin", "..", '"C:\\dos tres"', "C:cuatro", '"bin"'], ["C:\\una", "C:\\dos tres"]),
    ("posix", ["", ".", "/una", "bin", "..", "/dos tres", '"/cuatro"', '"/cinco', " /seis", "/siete "],
     ["/una", "/dos tres", "/siete "]),
])
def test_the_path_keeps_exactly_the_absolute_entries_it_checked(sistema, entradas, quedan):
    separador = ";" if sistema == "nt" else ":"
    resultado = _aplicar_guarda(sistema, separador.join(entradas)).environ
    assert resultado == {"PATH": separador.join(quedan), VARIABLE: "1"}


@pytest.mark.parametrize("sistema", ["nt", "posix"])
@pytest.mark.parametrize("path", ["", ".", None])
def test_a_path_without_absolute_entries_does_not_mean_the_current_folder(sistema, path):
    falso = _aplicar_guarda(sistema, path)
    resultado = falso.environ["PATH"]
    assert resultado and all(falso.path.isabs(d) or d == falso.sep for d in resultado.split(falso.pathsep))


def test_the_first_module_keeps_what_the_user_had_and_the_next_ones_do_not_change_it():
    falso = _aplicar_guarda("posix", "bin:/una", OTRA="x")
    exec(compile(GUARDA, "guarda", "exec"), {"os": falso})
    assert falso._entorno_del_usuario == {"PATH": "bin:/una", VARIABLE: None}
    assert falso.environ == {"PATH": "/una", VARIABLE: "1", "OTRA": "x"}


# ------------------------------------------------------------------ adaptadores de memoria

BACKENDS = "skills/knowledge-services/backends/"
ADAPTADORES = sorted(rel for rel, clase in LANZAN.items() if clase == "adaptador")
# adaptador → cada lanzamiento: función que lo hace, llamada y programa. `orden` lo comprueba el lanzador; `taskkill`
# sale de `_ruta_taskkill`.
LANZAMIENTOS = {
    BACKENDS + "kairos.py": [("_lanzar_con_plazo", "subprocess.Popen", "orden"),
                             ("_matar_arbol", "subprocess.run", "taskkill")],
}
_NO_LANZA = {"PIPE", "DEVNULL", "STDOUT", "TimeoutExpired", "SubprocessError", "CalledProcessError",
             "CREATE_NEW_PROCESS_GROUP", "CREATE_NO_WINDOW"}
_ENTORNO = {"environ", "environb", "getenv", "getenvb", "putenv", "unsetenv", "_entorno_del_usuario"}


def _al_cargar(nodo):
    """Los nodos que se ejecutan al cargar el módulo: todo menos el cuerpo de las funciones."""
    for campo, valor in ast.iter_fields(nodo):
        if campo == "body" and isinstance(nodo, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)):
            continue
        for hijo in valor if isinstance(valor, list) else [valor]:
            if isinstance(hijo, ast.AST):
                yield hijo
                yield from _al_cargar(hijo)


def _lanzamientos_adaptador(arbol):
    """(función, llamada, programa) de cada uso de `subprocess` que no sea una constante o una excepción."""
    usos = []
    funciones = [n for n in arbol.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]
    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.Attribute) and getattr(nodo.value, "id", "") == "subprocess" and nodo.attr not in _NO_LANZA:
            dueno = next((f for f in funciones if any(n is nodo for n in ast.walk(f))), arbol)
            llamada = next((n for n in ast.walk(dueno) if isinstance(n, ast.Call) and n.func is nodo and n.args), None)
            programa = llamada and llamada.args[0]
            if isinstance(programa, ast.List) and programa.elts:
                programa = programa.elts[0]
            usos.append((getattr(dueno, "name", ""), ast.unparse(nodo), ast.unparse(programa) if programa else ""))
    return sorted(usos)


def _problemas_adaptador(texto, lanzamientos):
    """Por qué un adaptador no cumple su regla (lista vacía si la cumple)."""
    arbol = ast.parse(texto)
    problemas = []
    if any(isinstance(n, ast.Attribute) and n.attr in _ENTORNO or isinstance(n, ast.Constant) and n.value in _ENTORNO
           or isinstance(n, ast.alias) and n.name in _ENTORNO for n in _al_cargar(arbol)):
        problemas.append("usa el entorno al cargarse")
    if _lanzamientos_adaptador(arbol) != sorted(lanzamientos):
        problemas.append("lanza algo que no está en LANZAMIENTOS")
    bases = {id(n.value) for n in ast.walk(arbol) if isinstance(n, ast.Attribute)}
    if any(isinstance(n, ast.Name) and n.id == "subprocess" and id(n) not in bases for n in ast.walk(arbol)):
        problemas.append("usa `subprocess` como un valor")
    arbol.body = [n for n in arbol.body if ast.unparse(n) != "import subprocess"]
    if _lanza(arbol):
        problemas.append("puede lanzar por otro camino")
    return problemas


def _cargador():
    spec = importlib.util.spec_from_file_location("cargador_de_adaptadores", ROOT / BACKENDS / "__init__.py")
    cargador = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(cargador)
    return cargador


def _cargar_adaptador(rel):
    return _cargador().cargar_adaptador(Path(rel).stem.replace("_", "-"), directorios=[str(ROOT / BACKENDS)])


def test_only_a_real_adapter_can_use_the_adapter_rule():
    """La clase «adaptador» es la de la carpeta de adaptadores, y cada uno pasa el contrato del cargador."""
    assert ADAPTADORES == sorted(rel for rel in LANZAN if rel.startswith(BACKENDS)) == sorted(LANZAMIENTOS)
    for rel in ADAPTADORES:
        assert Path(_cargar_adaptador(rel).__file__).resolve() == ROOT / rel


@pytest.mark.parametrize("rel", ADAPTADORES)
def test_an_adapter_starts_programs_only_where_it_is_listed(rel):
    assert _problemas_adaptador((ROOT / rel).read_text(encoding="utf-8"), LANZAMIENTOS[rel]) == []


@pytest.mark.parametrize("codigo", [
    GUARDA, "x = os.environ.get('PATH')", "def f(x=os.getenv('A')):\n    pass", "class C:\n    x = os.environ",
    "from os import environ", "x = getattr(os, 'environ')", "subprocess.run(['x'])",
    "def otra():\n    subprocess.Popen(orden)", "def lanzar():\n    subprocess.Popen(otra)",
    "def f():\n    p = subprocess.Popen\n    p(['x'])", "def f():\n    s = subprocess\n    s.run(['x'])",
    "def f():\n    import subprocess as s", "from subprocess import run", "def f():\n    os.system('x')",
    "def f():\n    return shutil.which('x')"])
def test_the_adapter_scan_sees_these_forms(codigo):
    base = "import os\nimport shutil\nimport subprocess\ndef lanzar(orden):\n    subprocess.Popen(orden, env=os.environ)\n"
    permitido = [("lanzar", "subprocess.Popen", "orden")]
    assert _problemas_adaptador(base, permitido) == []
    assert _problemas_adaptador(base + codigo, permitido)


@pytest.mark.parametrize("rel", ADAPTADORES)
def test_loading_an_adapter_leaves_the_environment_as_it_was(rel, monkeypatch):
    monkeypatch.setenv("PATH", os.pathsep.join(["bin", os.environ["PATH"], "."]))
    monkeypatch.delenv(VARIABLE, raising=False)
    antes = dict(os.environ)
    _cargar_adaptador(rel)
    assert dict(os.environ) == antes


@pytest.mark.parametrize("rel", ADAPTADORES)
@pytest.mark.parametrize("clave", [None, "PATH", "Path"])
def test_a_program_started_by_an_adapter_gets_only_the_absolute_folders(rel, clave, tmp_path, monkeypatch):
    """`clave` es el nombre del PATH en el dict del llamador; sin ella, el lanzador usa el entorno del proceso."""
    if clave == "Path" and os.name != "nt":
        pytest.skip("fuera de Windows, `Path` es otra variable")
    adaptador = _cargar_adaptador(rel)
    carpeta = str(tmp_path.resolve())
    path = os.pathsep.join(["", ".", "bin", carpeta, ".."])
    monkeypatch.setenv("PATH", path)
    monkeypatch.delenv(VARIABLE, raising=False)
    env = None if clave is None else {**{k: v for k, v in os.environ.items() if k != "PATH"}, clave: path}
    antes, del_llamador = dict(os.environ), env and dict(env)
    codigo, salida = adaptador._lanzar_con_plazo(
        [sys.executable, "-I", "-S", "-c", "import json, os; print(json.dumps(dict(os.environ)))"], None, env, 60)
    recibido = {k.upper(): v for k, v in json.loads(salida).items()}
    assert codigo == 0 and recibido["PATH"] == carpeta and recibido[VARIABLE.upper()] == "1"
    assert dict(os.environ) == antes and env == del_llamador


@pytest.mark.parametrize("rel", ADAPTADORES)
@pytest.mark.parametrize("sistema", ["nt", "posix"])
@pytest.mark.parametrize("path", [None, "", ".", "bin;C:\\una;\"C:\\dos tres\";C:cuatro", "bin:/una:\"/dos\": /tres:/cuatro "])
def test_the_adapter_rule_gives_the_same_path_as_the_common_one(rel, sistema, path, monkeypatch):
    adaptador = _cargar_adaptador(rel)
    comun = _aplicar_guarda(sistema, path, OTRA="x")
    entorno = {"OTRA": "x"} if path is None else {"OTRA": "x", "PATH": path}
    monkeypatch.setattr(adaptador, "os", comun)
    assert adaptador._entorno_del_hijo(entorno) == comun.environ
    if sistema == "nt" and path:      # un dict normal distingue mayúsculas; Windows no
        assert adaptador._entorno_del_hijo({"OTRA": "x", "Path": path, VARIABLE.upper(): "0"}) == comun.environ
        assert adaptador._entorno_del_hijo({"OTRA": "x", "Path": "C:\\otra", "PATH": path}) == comun.environ


@pytest.mark.parametrize("rel", ADAPTADORES)
def test_an_adapter_does_not_start_a_name_without_a_folder(rel, tmp_path, monkeypatch):
    adaptador = _cargar_adaptador(rel)
    with pytest.raises(OSError, match="ruta absoluta"):
        adaptador._lanzar_con_plazo([Path(sys.executable).name, "--version"], None, None, 60)
    herramienta = tmp_path / "sistema/System32/taskkill.exe"
    herramienta.parent.mkdir(parents=True)
    herramienta.touch()
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("SystemRoot", str(tmp_path / "sistema"))
    assert adaptador._ruta_taskkill() == str(herramienta)
    monkeypatch.setenv("SystemRoot", "sistema")
    assert adaptador._ruta_taskkill() is None


# ------------------------------------------------------------------ conducta

SENUELOS = ("git", "node", "npm", "bash", "jq", "go", "claude", "codex", "find", "python3")
_MARCA = "ejecutados.txt"
# Fuera de Windows, una entrada del PATH se lee tal como está escrita: comillas y espacios son parte del nombre.
_LITERALES = [] if os.name == "nt" else ['"/herramientas', " /herramientas"]


def _nodo():
    return os.environ.get("CUSTOM_AGENTS_TEST_NODE") or shutil.which("node")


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
    for carpeta in (raiz, *(raiz / literal for literal in _LITERALES)):
        carpeta.mkdir(parents=True, exist_ok=True)
        for nombre in SENUELOS:
            _senuelo(carpeta, nombre)
    return raiz


def _entorno(variante):
    """El entorno de la prueba, sin la variable (la sesión que lanza pytest puede traerla) y con un PATH corto."""
    env = {k: v for k, v in os.environ.items() if k.upper() not in (VARIABLE.upper(), "PATH", "CLAUDE_PROJECT_DIR",
                                                                   "CLAUDE_PLUGIN_ROOT", "ANTHROPIC_API_KEY")}
    carpetas = [str(Path(p).parent) for p in (_nodo(), shutil.which("git")) if p]
    relativas = {"path-con-entradas-relativas": [".", ""], "path-con-entradas-literales": _LITERALES}.get(variante, [])
    env["PATH"] = os.pathsep.join([*relativas, *dict.fromkeys(carpetas)])
    env["PYTHONUTF8"] = "1"
    return env


def _marcados(raiz):
    marcas = [carpeta / _MARCA for carpeta in (raiz, *(raiz / literal for literal in _LITERALES))]
    return sorted({nombre for m in marcas if m.exists() for nombre in m.read_text(encoding="utf-8").split()})


VARIANTES = [
    pytest.param("path-normal", marks=pytest.mark.skipif(os.name != "nt", reason="el caso es de Windows")),
    "path-con-entradas-relativas",
    pytest.param("path-con-entradas-literales", marks=pytest.mark.skipif(
        os.name == "nt", reason="el caso no es de Windows")),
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
def test_control_without_the_rule(proyecto, variante):
    """Control: la prueba distingue un script con la instrucción de uno sin ella."""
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
def test_the_wrapper_returns_an_absolute_path_or_nothing(rel, proyecto, monkeypatch):
    """Igual en todas las versiones de Python admitidas."""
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

def _adaptador(proyecto, env, mensajes=1):
    """Una sesión con el adaptador real y tantos mensajes como se pida; devuelve lo que dijo por stderr."""
    nodo = _nodo()
    if not nodo:
        pytest.skip("hace falta node")
    codigo = f"""
      import plugin from {(ROOT / 'hooks/opencode-plugin.js').as_uri()!r};
      import {{ opencodeContext }} from {(ROOT / 'tests/helpers/opencode-context.mjs').as_uri()!r};
      const ctx = opencodeContext(process.cwd()), cleanup = await plugin.setup(ctx);
      for (let i = 0; i < {mensajes}; i++) {{
        await ctx.hooks.get('session.prompt')({{ sessionID: 'demo', prompt: {{ text: 'Decidimos usar Python' }} }});
        await ctx.hooks.get('session.context')({{ sessionID: 'demo', system: [] }});
      }}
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


def test_the_opencode_adapter_says_once_why_the_hooks_do_not_run(proyecto):
    env = _entorno("path-normal")
    env["PATH"] = str(proyecto)
    avisos = [linea for linea in _adaptador(proyecto, env, mensajes=3).splitlines() if linea.strip()]
    assert len(avisos) == 1 and "node" in avisos[0] and "PATH" in avisos[0], avisos
    assert _marcados(proyecto) == []


@pytest.mark.skipif(os.name != "nt", reason="el intérprete de comandos es de Windows")
def test_the_codex_query_uses_the_command_interpreter_of_the_system(proyecto, tmp_path):
    if not _nodo():
        pytest.skip("hace falta node")
    _senuelo(proyecto, "cmd")
    programas = tmp_path / "programas"
    programas.mkdir()
    (programas / "codex.cmd").write_text('@echo {"installed":[],"available":[]}\n', encoding="utf-8")
    env = {k: v for k, v in _entorno("path-normal").items() if k.upper() != "COMSPEC"}
    env["PATH"] = str(programas)
    r = subprocess.run([_nodo(), str(ROOT / "agent-kits/shared/codex-plugin-state.mjs"), "--project", str(proyecto)],
                       cwd=proyecto, env=env, capture_output=True, encoding="utf-8", errors="replace", timeout=60)
    assert _marcados(proyecto) == []
    assert json.loads(r.stdout)["state"] == "absent", r.stdout + r.stderr


@pytest.mark.parametrize("variante", VARIANTES)
def test_the_hook_launcher_does_not_take_a_named_interpreter_from_the_project(proyecto, variante):
    if not _nodo():
        pytest.skip("hace falta node")
    env = _entorno(variante)
    env.update(CUSTOM_AGENTS_PYTHON="python3", CLAUDE_PROJECT_DIR=str(proyecto))
    subprocess.run([_nodo(), str(ROOT / "hooks/run-hook.mjs"), "user-prompt-capture.sh"], cwd=proyecto, env=env,
                   input=json.dumps({"session_id": "demo", "prompt": "hola", "cwd": str(proyecto)}),
                   capture_output=True, encoding="utf-8", errors="replace", timeout=60)
    assert _marcados(proyecto) == []


def test_the_hook_launcher_finds_a_named_interpreter_in_the_path(proyecto):
    if not _nodo():
        pytest.skip("hace falta node")
    env = _entorno("path-normal")
    interprete = Path(getattr(sys, "_base_executable", sys.executable))
    env.update(CUSTOM_AGENTS_PYTHON=interprete.stem if os.name == "nt" else interprete.name, CLAUDE_PROJECT_DIR=str(proyecto))
    env["PATH"] += os.pathsep + str(interprete.parent)
    r = subprocess.run([_nodo(), str(ROOT / "hooks/run-hook.mjs"), "user-prompt-capture.sh"], cwd=proyecto, env=env,
                       input=json.dumps({"session_id": "demo", "prompt": "Decidimos usar Python", "cwd": str(proyecto)}),
                       capture_output=True, encoding="utf-8", errors="replace", timeout=60)
    assert (proyecto / ".claude/session-prompts-demo.log").exists(), r.stderr


# ------------------------------------------------------------------ sesiones abiertas desde la consola

_SESIONES = """
import importlib.util, json, os, sys
from pathlib import Path
from types import SimpleNamespace
raiz, primero = sys.argv[1:]
def carga(rel):
    spec = importlib.util.spec_from_file_location('m' + str(len(sys.modules)), os.path.join(raiz, *rel.split('/')))
    m = importlib.util.module_from_spec(spec); sys.modules[spec.name] = m; spec.loader.exec_module(m); return m
antes, vistos = dict(os.environ), []
carga(primero)
class Par:
    def __init__(self, argv, cwd, *_, env=None): vistos.append(env)
    def start(self): raise RuntimeError
    def close(self): pass
espacio = SimpleNamespace(root=Path.cwd())
codex, opencode = (carga('skills/plugin-panel/scripts/' + n) for n in ('console_codex.py', 'console_opencode.py'))
codex.Driver(espacio, print, peer_factory=Par, command=['x'])
codex.discover(espacio, peer_factory=Par, command=['x'])
opencode.TRANSPORT.executable = lambda *_: ['x']
try: opencode.Driver(espacio, print, process_factory=Par)._connect()
except RuntimeError: pass
# sin `env`, como abre la consola las sesiones de Claude Code
hijo = [sys.executable, '-I', '-S', '-c', 'import json, os; print(json.dumps(dict(os.environ)))']
vistos.append(codex.TRANSPORT.capture_json(hijo, Path.cwd(), timeout=12))
propias = ('CUSTOM_AGENTS_RUNTIME', 'OPENCODE_PASSWORD', 'OPENCODE_SERVER_PASSWORD', 'LC_CTYPE')
quita = lambda e: {k: v for k, v in e.items() if k not in propias}
print(json.dumps([quita(e) == quita(antes) for e in vistos]))
"""


@pytest.mark.parametrize("primero", ["skills/plugin-panel/scripts/console_transport.py", "agent-kits/shared/progress-report.py"])
def test_a_console_session_gets_the_environment_the_user_had(tmp_path, primero):
    """Sea cual sea el primer módulo que se carga."""
    r = subprocess.run([sys.executable, "-c", _SESIONES, str(ROOT), primero], cwd=tmp_path, capture_output=True,
                       env=_entorno("path-con-entradas-relativas"), encoding="utf-8", errors="replace", timeout=120)
    assert r.returncode == 0, r.stderr
    assert json.loads(r.stdout) == [True] * 4


def test_the_console_only_opens_programs_by_their_absolute_path(tmp_path):
    spec = importlib.util.spec_from_file_location("transporte", ROOT / "skills/plugin-panel/scripts/console_transport.py")
    transporte = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(transporte)
    with pytest.raises(ValueError):
        transporte.LineProcess(["git"], tmp_path, print, print)


if __name__ == "__main__":
    sys.exit(pytest.main([__file__, "-q"]))
