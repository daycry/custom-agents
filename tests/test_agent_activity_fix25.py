"""plugin-audit-2, T-23 fix25 (intento 20, gaps 1-4 del almacen de actividad): linea REAL cortada en la cola, dos pliegues entre lecturas,
sello con la firma revalidada bajo el cerrojo y append sin reabrir el fichero."""
import importlib.util
import json
from pathlib import Path

import pytest

SHARED = Path(__file__).resolve().parents[1] / 'agent-kits' / 'shared'


@pytest.fixture(autouse=True)
def _plazos_inyectados(monkeypatch):
    monkeypatch.setenv('CUSTOM_AGENTS_ACTIVITY_DEADLINE_SCALE', '20')


@pytest.fixture
def api():
    spec = importlib.util.spec_from_file_location('agent_activity_store', SHARED / 'agent-activity-store.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def project(tmp_path):
    root = tmp_path / 'project'
    (root / '.claude').mkdir(parents=True)
    (root / '.claude' / 'dev.json').write_text('{"sesion":{"actividad":true}}', encoding='utf-8')
    return root


def tail(project):
    return project / '.claude' / 'agent-activity' / 'events.tail'


def native(root):
    return {'hook_event_name': 'SubagentStart', 'session_id': 'session-secret-id', 'agent_id': 'agent-secret-id', 'agent_type': 'custom-agents:qa', 'cwd': str(root)}


def entry(**changes):
    row = dict(runtime='claude', scope='subagent', session='session-secret-id', agent='agent-secret-id', role='qa',
        tool='Bash', resumen='git status', duracion_ms=12, resultado='ok', window=None, nowait=False)
    row.update(changes)
    return row


def boot(api, project):
    assert api.capture(project, runtime='claude', payload=native(project))['status'] == 'ok'


def tools(history):
    return [e['tool'] for e in history['events']]


@pytest.mark.parametrize('cut', [40, 1, 7, 120])
def test_t23_fix25_gap1_un_prefijo_real_cortado_no_bloquea_la_cola(api, project, cut):
    boot(api, project)
    assert api.record(project, entry(tool='T0'))['status'] == 'ok'
    real = tail(project).read_bytes()
    assert real.startswith(b'{"at":')                     # `_json` ordena las claves: una linea real empieza por {"at":
    with open(tail(project), 'ab') as handle:
        handle.write(real[:cut])                          # append cortado por una caida: prefijo REAL de una linea
    h = api.history(project)
    assert h['status'] == 'ok' and tools(h) == ['T0'], h  # la ultima linea sin \n se ignora
    assert api.record(project, entry(tool='T1'))['status'] == 'ok'
    h = api.history(project)
    assert h['status'] == 'ok' and tools(h) == ['T0', 'T1'], h
    assert all(json.loads(line) for line in tail(project).read_bytes().splitlines())  # reparada: ninguna linea pegada
    assert api.fold_tail(project)['status'] == 'ok'
    assert tools(api.history(project)) == ['T0', 'T1']
    assert api.record(project, entry(tool='T2'))['status'] == 'ok'
    assert tools(api.history(project)) == ['T0', 'T1', 'T2']


@pytest.mark.parametrize('reordenar', [False, True])
def test_t23_fix25_gap1_una_linea_cortada_intermedia_se_descarta_sin_depender_del_orden_de_claves(api, project, reordenar):
    boot(api, project)
    assert api.record(project, entry(tool='T0'))['status'] == 'ok'
    assert api.record(project, entry(tool='T1'))['status'] == 'ok'
    first, second = tail(project).read_bytes().splitlines(keepends=True)
    torn = second
    if reordenar:  # el mismo registro con otro orden de claves: la deteccion no puede depender de que empiece por {"at":
        value = json.loads(second)
        torn = json.dumps({k: value[k] for k in ('id', 'e', 'c', 'at')}, separators=(',', ':')).encode()
    tail(project).write_bytes(first + torn[:40] + b'\n' + second)  # cola de un escritor anterior: linea cortada en medio
    h = api.history(project)
    assert h['status'] == 'ok' and tools(h) == ['T0', 'T1'], h
    assert api.fold_tail(project)['status'] == 'ok'
    assert tools(api.history(project)) == ['T0', 'T1']


def test_t23_fix25_gap1_lo_que_no_es_un_prefijo_de_json_sigue_fallando_cerrado(api, project):
    boot(api, project)
    assert api.record(project, entry(tool='T0'))['status'] == 'ok'
    good = tail(project).read_bytes()
    for bad in (b'{"at":1}}', b'{"at" 1', b'{"at":trx', b'xx', b'{"at":01', b'{"a\x01', b'{"at":"\\q'):
        tail(project).write_bytes(bad + b'\n' + good)
        assert api.history(project)['status'] == 'unavailable', bad


def test_t23_fix25_gap2_dos_pliegues_entre_las_lecturas_no_reaplican_filas(api, project, monkeypatch):
    boot(api, project)
    for i in range(3):
        assert api.record(project, entry(tool='T%d' % i))['status'] == 'ok'
    original, done = api._read_tail, []

    def read_tail(*a, **k):
        rows = original(*a, **k)
        if not done:
            done.append(True)
            assert api.fold_tail(project)['status'] == 'ok'            # otro proceso pliega T0..T2
            assert api.record(project, entry(tool='X'))['status'] == 'ok'
            assert api.fold_tail(project)['status'] == 'ok'            # y vuelve a plegar (X)
        return rows
    monkeypatch.setattr(api, '_read_tail', read_tail)
    h = api.history(project)
    assert h['status'] == 'ok' and tools(h) == ['T0', 'T1', 'T2', 'X'], tools(h)


def test_t23_fix25_gap3_el_sello_usa_la_firma_revalidada_bajo_el_cerrojo(api, project, monkeypatch):
    boot(api, project)
    assert api.fold_tail(project)['status'] == 'ok'
    vieja = api._enabled(project, api._io())
    dev = project / '.claude' / 'dev.json'
    import time
    time.sleep(0.05)
    dev.write_text('{"sesion":{"actividad":true},"x":1}', encoding='utf-8')
    assert api.record(project, entry(tool='S', window=('start', 'plan/T-01')))['status'] == 'ok'
    real, calls = api._enabled, []

    def stale(root, io):  # W1 leyo dev.json antes de la edicion y obtuvo el cerrojo despues de W2
        calls.append(1)
        value = real(root, io)
        return vieja if len(calls) == 1 else value
    monkeypatch.setattr(api, '_enabled', stale)
    assert api.record(project, entry(tool='W1'))['status'] == 'ok'
    monkeypatch.setattr(api, '_enabled', real)
    assert api.record(project, entry(tool='E'))['status'] == 'ok'
    assert api.fold_tail(project)['status'] == 'ok'
    h = api.history(project)
    assert [(w['tarea'], w['estado']) for w in h['ventanas']] == [('plan/T-01', 'abierta')], h['ventanas']


def test_t23_fix25_gap4_el_append_no_reabre_el_fichero_dentro_del_cerrojo(api, project, monkeypatch):
    boot(api, project)
    assert api.record(project, entry(tool='T0'))['status'] == 'ok'
    opened = []
    real_open = api._state_io.os.open

    def counting(path, flags, *a):
        opened.append((str(path), flags))
        return real_open(path, flags, *a)

    def no_reopen(*a, **k):
        raise AssertionError('StateIO.append reabre el fichero: %r' % (a,))
    monkeypatch.setattr(api._state_io, 'open', no_reopen, raising=False)
    monkeypatch.setattr(api._state_io.os, 'open', counting)
    assert api.record(project, entry(tool='T1'))['status'] == 'ok'
    monkeypatch.undo()
    assert [p for p, _ in opened].count(str(api._state_io.physical_system_path(tail(project)))) == 1, opened
    assert tools(api.history(project)) == ['T0', 'T1']


def test_t23_fix25_gap1_todo_corte_de_una_linea_real_es_un_prefijo_y_la_linea_entera_no(api, project):
    boot(api, project)
    assert api.record(project, entry(tool='T0', resumen='linea con acentos \u00f1\u00e1 y "comillas" \\ barra'))['status'] == 'ok'
    line = tail(project).read_bytes().rstrip(b'\n')
    value = json.loads(line)
    reordered = json.dumps({k: value[k] for k in reversed(sorted(value))}, ensure_ascii=False, separators=(', ', ': ')).encode()
    for record in (line, reordered):
        assert all(api._json_prefix(record[:cut]) for cut in range(1, len(record))), record
        assert not api._json_prefix(record)


def test_t23_fix25_gap3_el_pliegue_tambien_usa_la_firma_vigente_bajo_el_cerrojo(api, project, monkeypatch):
    boot(api, project)
    vieja = api._enabled(project, api._io())
    import time
    time.sleep(0.05)
    (project / '.claude' / 'dev.json').write_text('{"sesion":{"actividad":true},"x":1}', encoding='utf-8')
    assert api.record(project, entry(tool='S', window=('start', 'plan/T-01')))['status'] == 'ok'
    assert api.fold_tail(project)['status'] == 'ok'          # el anillo ya lleva la firma nueva y la ventana abierta
    real, calls = api._enabled, []

    def stale(root, io):  # un plegador que leyo dev.json antes de la edicion
        calls.append(1)
        value = real(root, io)
        return vieja if len(calls) == 1 else value
    monkeypatch.setattr(api, '_enabled', stale)
    assert api.count_oversize(project)['status'] == 'ok'
    monkeypatch.setattr(api, '_enabled', real)
    h = api.history(project)
    assert [(w['tarea'], w['estado']) for w in h['ventanas']] == [('plan/T-01', 'abierta')], h['ventanas']
