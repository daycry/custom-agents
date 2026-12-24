"""Los hooks que cargan varias veces el mismo módulo lo compilan una sola vez por proceso, sin compartir
instancias, sin escribir `.pyc` y sin cambiar su salida.

Las pruebas lanzan el script del hook con las banderas del lanzador (`-I -S`) y sin el supervisor, que solo
interviene en Windows: así comprueban el mismo camino que recorre POSIX. Las compilaciones se cuentan con el
evento de auditoría `compile` del intérprete, no con un doble del cargador."""
import importlib.machinery
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
LEDGER = ROOT / 'tests/fixtures/ledger-copies/adversarial-review/tasks.md'
KNOWLEDGE = ROOT / 'tests/fixtures/knowledge-corpus/docs/knowledge'
MEMO = 'agent-kits/shared/code-memo.py'
# Prepara el proceso como el lanzador y anota en un fichero cada compilación de un `.py` del plugin.
RUNNER = '''
import json, os, runpy, sys
root, report, script, *args = sys.argv[1:]
root = os.path.normcase(os.path.realpath(root))
seen = []
def hook(event, values):
    if event == 'compile' and str(values[1]).endswith('.py'):
        path = os.path.normcase(os.path.realpath(str(values[1])))
        if path.startswith(root):
            seen.append(os.path.relpath(path, root).replace(os.sep, '/'))
sys.addaudithook(hook)
sys.argv = [script, *args]
try:
    runpy.run_path(script, run_name='__main__')
finally:
    with open(report, 'w', encoding='utf-8') as stream:
        json.dump(seen, stream)
'''


@pytest.fixture(scope='module')
def bundle(tmp_path_factory):
    root = tmp_path_factory.mktemp('bundle') / 'plugin'
    ignore = shutil.ignore_patterns('__pycache__', 'test_*.py')
    for part in ('hooks', 'agent-kits/shared', 'skills'):
        shutil.copytree(ROOT / part, root / part, ignore=ignore)
    return root


def _project(tmp_path):
    """Proyecto sintético con todo lo que lee SessionStart. Siempre en la misma ruta, recién creado."""
    project = tmp_path / 'proj'
    shutil.rmtree(project, ignore_errors=True)
    shutil.copytree(KNOWLEDGE, project / 'docs/knowledge')
    (project / 'docs/knowledge/journal').mkdir(exist_ok=True)
    ledger = project / 'docs/roadmap/2026-01-01-demo/tasks.md'
    ledger.parent.mkdir(parents=True)
    text = LEDGER.read_text(encoding='utf-8').replace('estado: completado', 'estado: en-progreso', 1)
    # El título decide qué memoria del corpus se consulta.
    ledger.write_text(text.replace('# Checklist de Tareas — ', '# Checklist de Tareas — journal de sesión y tiering: ', 1),
                      encoding='utf-8')
    (project / '.claude').mkdir()
    (project / '.claude/dev.json').write_text('{}', encoding='utf-8')
    return project, ledger


def _run(bundle, tmp_path, hook, payload, *args):
    """(salida, compilaciones) de un hook en un proceso propio."""
    project, ledger = _project(tmp_path)
    report = tmp_path / 'compiled.json'
    payload = {'session_id': 'demo', 'cwd': str(project), **payload}
    if hook == 'ledger-post.py':
        payload.update(tool_name='Edit', tool_input={'file_path': str(ledger)})
    env = {**os.environ, 'CLAUDE_PROJECT_DIR': str(project)}
    for name in ('PYTHONDONTWRITEBYTECODE', 'PYTHONPYCACHEPREFIX'):
        env.pop(name, None)
    result = subprocess.run([sys.executable, '-I', '-S', '-c', RUNNER, str(bundle), str(report),
                             str(bundle / 'hooks' / hook), *args, '--root', str(project)],
                            input=json.dumps(payload), cwd=project, env=env, capture_output=True, text=True,
                            encoding='utf-8', timeout=120)
    assert (result.returncode, result.stderr) == (0, '')
    assert not list(project.rglob('__pycache__')) and not list(bundle.rglob('*.pyc'))
    return result.stdout, json.loads(report.read_text(encoding='utf-8'))


def _repeated(compiled):
    return {path: compiled.count(path) for path in compiled if compiled.count(path) > 1}


@pytest.mark.parametrize('runtime', ['claude', 'codex', 'opencode'])
@pytest.mark.parametrize('source', ['startup', 'resume', 'compact'])
def test_session_start_compiles_each_file_at_most_once(bundle, tmp_path, source, runtime):
    output, compiled = _run(bundle, tmp_path, 'session-context.py', {'source': source}, '--runtime', runtime)
    context = json.loads(output)['hookSpecificOutput']['additionalContext']
    assert 'Memoria técnica del área activa' in context, 'el proyecto de prueba no ejercita todos los servicios'
    assert 'agent-kits/shared/journal.py' in compiled and 'agent-kits/shared/local-read.py' in compiled
    assert _repeated(compiled) == {}


@pytest.mark.parametrize('hook', ['subagent-progress.py', 'ledger-post.py'])
def test_ledger_hooks_compile_each_file_at_most_once(bundle, tmp_path, hook):
    output, compiled = _run(bundle, tmp_path, hook, {})
    assert 'systemMessage' in json.loads(output) and 'agent-kits/shared/ledger-lint.py' in compiled
    assert _repeated(compiled) == {}


@pytest.mark.parametrize('hook,payload', [
    *(('session-context.py', {'source': source}) for source in ('startup', 'resume', 'compact')),
    ('subagent-progress.py', {}), ('ledger-post.py', {})])
def test_the_output_is_the_same_with_and_without_the_memo(bundle, tmp_path, hook, payload):
    """Sin el módulo (instalación parcial) el hook compila como antes: es la salida de referencia."""
    memo, aside = bundle / MEMO, tmp_path / 'code-memo.py'
    with_memo, _ = _run(bundle, tmp_path, hook, payload)
    shutil.move(memo, aside)
    try:
        without_memo, compiled = _run(bundle, tmp_path, hook, payload)
    finally:
        shutil.move(aside, memo)
    assert _repeated(compiled), 'la referencia tenía que compilar repetido'
    assert with_memo == without_memo


@pytest.fixture
def load(monkeypatch):
    """Cargador por ruta, como los de los hooks, con la memoria activa solo durante la prueba."""
    loader = importlib.machinery.SourceFileLoader
    original = loader.source_to_code
    monkeypatch.setattr(sys, 'dont_write_bytecode', True)

    def load(path):
        spec = importlib.util.spec_from_file_location('sample', path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module
    load(ROOT / MEMO).install()
    load.compilations = []
    active = [True]                       # un hook de auditoría no se puede retirar: se apaga al acabar
    sys.addaudithook(lambda event, values: load.compilations.append(str(values[1]))
                     if active and event == 'compile' else None)
    yield load
    active.clear()
    if 'source_to_code' in vars(loader):
        del loader.source_to_code
    assert loader.source_to_code is original


def test_each_load_keeps_its_own_state(load, tmp_path):
    path = tmp_path / 'sample.py'
    path.write_text('STATE = []\ndef add(x):\n    STATE.append(x)\n    return STATE\n', encoding='utf-8')
    first, second = load(path), load(path)
    assert load.compilations.count(str(path)) == 1
    assert first is not second and first.add is not second.add
    first.add(1)
    assert (first.STATE, second.STATE) == ([1], [])
    assert first.__file__ == second.__file__ == str(path)


def test_a_changed_file_is_compiled_again_even_with_the_same_size_and_time(load, tmp_path):
    path = tmp_path / 'sample.py'
    path.write_text('VALUE = 1\n', encoding='utf-8')
    info = path.stat()
    assert load(path).VALUE == 1
    path.write_text('VALUE = 2\n', encoding='utf-8')
    os.utime(path, ns=(info.st_atime_ns, info.st_mtime_ns))
    assert load(path).VALUE == 2


def test_two_files_with_the_same_content_keep_their_own_paths(load, tmp_path):
    paths = [tmp_path / 'one.py', tmp_path / 'two.py']
    for path in paths:
        path.write_text('def where():\n    return where.__code__.co_filename\n', encoding='utf-8')
    assert [load(path).where() for path in paths] == [str(path) for path in paths]


def test_a_broken_file_fails_every_time_and_recovers_when_fixed(load, tmp_path):
    path = tmp_path / 'sample.py'
    path.write_text('def broken(:\n', encoding='utf-8')
    for _ in range(2):
        with pytest.raises(SyntaxError):
            load(path)
    path.write_text('VALUE = 3\n', encoding='utf-8')
    assert load(path).VALUE == 3
