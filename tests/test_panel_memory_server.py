"""Explicit memory query transport validates input before invoking its owner."""
import http.client
import importlib.util
import json
from pathlib import Path
import socket
import threading
import types

import pytest


@pytest.fixture
def memory_server(tmp_path, monkeypatch):
    path = Path(__file__).resolve().parents[1] / 'skills/plugin-panel/scripts/serve_panel.py'
    spec = importlib.util.spec_from_file_location('memory_transport', path)
    service = importlib.util.module_from_spec(spec); spec.loader.exec_module(service)
    validator = service._load_shared('knowledge-view.py')
    calls = []
    def query(root, **args):
        assert root == tmp_path
        calls.append(args)
        return {'version': 1, 'source': 'canonical_knowledge', 'observed_at': '2026-10-09T10:00:00Z',
                'operation': args.get('operation', 'search'), 'status': 'ok', 'complete': True,
                'issues': [], 'entries': [], 'selected': None, 'related': None,
                'budget': {'files': 0, 'bytes': 0, 'entries': 0}}
    monkeypatch.setattr(service.D, '_load_memory', lambda: types.SimpleNamespace(
        query=query, valid_request=validator.valid_request), raising=False)
    data = {'counts': dict.fromkeys(('agents', 'skills', 'commands', 'tools', 'hooks'), 0),
            'agents': [], 'skills': [], 'commands': [], 'tools': [], 'hooks': [],
            'runtimes': {}, 'memory': {}, 'warnings': [], 'workflow': {'roles': {}}}
    server = service.create_server(tmp_path, data)
    server.test_service = service; server.test_calls = calls
    thread = threading.Thread(target=server.serve_forever, daemon=True); thread.start()
    yield server
    server.shutdown(); server.server_close(); thread.join(timeout=5)
    assert not thread.is_alive()


def send(server, payload=None, *, method='POST', suffix='api/memory', headers=None, raw=None, early=False):
    body = (json.dumps(payload).encode() if method == 'POST' else None) if raw is None else raw
    conn = http.client.HTTPConnection('127.0.0.1', server.server_port, timeout=5)
    request_headers = {'Content-Type': 'application/json', **(headers or {})}
    if early:
        # Rejected framing/origin needs only headers; leave no unread TCP payload.
        request_headers['Content-Length'] = str(len(body))
    conn.request(method, server.access_prefix + suffix, body=None if early else body,
                 headers=request_headers)
    response = conn.getresponse(); data = response.read()
    result = response.status, dict(response.getheaders()), data
    conn.close(); return result


def test_memory_query_is_explicit_and_delegated_to_shared_owner(memory_server):
    server = memory_server
    status, headers, raw = send(server, {'operation': 'search', 'text': 'routing'})
    assert status == 200 and json.loads(raw)['source'] == 'canonical_knowledge'
    assert server.test_calls == [{'operation': 'search', 'text': 'routing'}]
    assert headers['Cache-Control'] == 'no-store' and headers['Referrer-Policy'] == 'no-referrer'
    assert 'Access-Control-Allow-Origin' not in headers and 'Set-Cookie' not in headers


@pytest.mark.parametrize('operation', ['show', 'related'])
def test_selected_operations_preserve_full_id(memory_server, operation):
    identity = 'owned-project.DECISION.storage-policy.v2'
    assert send(memory_server, {'operation': operation, 'id': identity})[0] == 200
    assert memory_server.test_calls[-1]['id'] == identity


@pytest.mark.parametrize('payload', [None, [], 'query', {'root': '/outside'},
    {'operation': 'sync'}, {'operation': 'search', 'backend': 'arbitrary'},
    {'operation': 'search', 'text': []}, {'operation': 'search', 'text': 'x' * 1001},
    {'operation': 'search', 'limit': True}, {'operation': 'search', 'limit': 0},
    {'operation': 'search', 'limit': 21}, {'operation': 'show', 'id': []},
    {'operation': 'show', 'id': 'x' * 257}, {'operation': 'related', 'id': ''},
    {'operation': 'show', 'id': 'ADR-001', 'text': 'unexpected'}])
def test_invalid_request_never_invokes_query(memory_server, payload):
    assert send(memory_server, payload)[0] == 400
    assert memory_server.test_calls == []


@pytest.mark.parametrize('raw', [b'{broken', b'{"text":"\xff"}',
    b'{"operation":"search","operation":"show"}', b'{"limit":NaN}',
    b'[' * 1100 + b']' * 1100, b'{"text":"' + b'x' * 4096 + b'"}'])
def test_malformed_or_oversized_json_never_invokes_query(memory_server, raw):
    assert send(memory_server, raw=raw, early=len(raw) > 4096)[0] in (400, 413)
    assert memory_server.test_calls == []


@pytest.mark.parametrize('headers', [{'Origin': 'null'}, {'Origin': 'https://outside.invalid'},
    {'Host': 'outside.invalid'}, {'Sec-Fetch-Site': 'cross-site'}, {'Content-Type': 'text/plain'},
    {'Transfer-Encoding': 'chunked'}])
def test_memory_request_origin_and_encoding_are_checked(memory_server, headers):
    assert send(memory_server, {'operation': 'search'}, headers=headers, early=True)[0] in (400, 403, 415)
    assert memory_server.test_calls == []


@pytest.mark.parametrize('method', ['GET', 'PUT', 'PATCH', 'DELETE', 'OPTIONS'])
def test_memory_route_cannot_mutate_or_query_via_other_methods(memory_server, method):
    assert send(memory_server, {'operation': 'search'}, method=method)[0] in (400, 404, 405)
    assert memory_server.test_calls == []


def test_wrong_capability_never_queries(memory_server):
    conn = http.client.HTTPConnection('127.0.0.1', memory_server.server_port, timeout=5)
    conn.request('POST', '/wrong/api/memory', headers={'Content-Type': 'application/json'})
    response = conn.getresponse(); assert response.status == 404
    response.read(); conn.close(); assert memory_server.test_calls == []


def test_reader_unavailable_degrades_opaquely(memory_server, monkeypatch):
    def absent():raise ImportError('PRIVATE_EXPLANATION')
    monkeypatch.setattr(memory_server.test_service.D, '_load_memory', absent)
    status, _, raw = send(memory_server, {'operation': 'search'})
    assert status == 200 and json.loads(raw)['status'] == 'unavailable'
    assert b'PRIVATE_EXPLANATION' not in raw and memory_server.test_calls == []


def test_response_budget_never_sends_oversized_data(memory_server, monkeypatch):
    monkeypatch.setattr(memory_server.test_service.D, '_load_memory',
                        lambda: types.SimpleNamespace(valid_request=lambda **kw: True,
                            query=lambda *a, **kw: {'oversized': 'x' * 70000}))
    status, _, raw = send(memory_server, {'operation': 'search'})
    assert status == 200 and len(raw) <= 65536
    assert json.loads(raw)['status'] == 'unavailable'


def test_duplicate_length_rejected_before_reader(memory_server):
    server = memory_server
    with socket.create_connection(('127.0.0.1', server.server_port), timeout=5) as sock:
        sock.sendall(('POST ' + server.access_prefix + 'api/memory HTTP/1.1\r\n'
            + f'Host: 127.0.0.1:{server.server_port}\r\nContent-Type: application/json\r\n'
            + 'Content-Length: 2\r\nContent-Length: 2\r\n\r\n').encode())
        raw = sock.recv(4096)
    assert b'400' in raw and server.test_calls == []


@pytest.mark.parametrize('seconds_per_chunk, expected', [(1, 200), (2, 400)])
def test_accumulated_body_deadline(memory_server, monkeypatch, seconds_per_chunk, expected):
    # Deliver a complete request over HTTP. Advance only the handler clock so the
    # outcome never depends on scheduling a second client write before a TCP close.
    service = memory_server.test_service
    original = service.PanelHandler._do_post
    now = [100.0]
    timeouts = []
    monkeypatch.setattr(service, 'BODY_TIMEOUT', 3)
    monkeypatch.setattr(service, 'time', types.SimpleNamespace(monotonic=lambda: now[0]))

    def split_body(handler):
        stream = handler.rfile

        def read1(size):
            timeouts.append(handler.connection.gettimeout())
            data = stream.read(1 if len(timeouts) == 1 else size)
            now[0] += seconds_per_chunk
            return data

        handler.rfile = types.SimpleNamespace(read1=read1)
        try:
            return original(handler)
        finally:
            handler.rfile = stream

    monkeypatch.setattr(service.PanelHandler, '_do_post', split_body)
    payload = {'operation': 'search', 'text': 'routing'}
    assert send(memory_server, payload)[0] == expected
    assert timeouts == [3, 3 - seconds_per_chunk]
    assert memory_server.test_calls == ([payload] if expected == 200 else [])


@pytest.mark.parametrize('operation', ['search', 'show', 'related'])
def test_real_shared_reader_runs_from_http_without_cache_or_writes(memory_server, monkeypatch, operation):
    server = memory_server
    path = server.project / 'docs/knowledge/adr/ADR-001-store.md'
    path.parent.mkdir(parents=True)
    source = ('---\nid: project.ADR-001.store\nestado: aceptada\narea: storage\n'
              'version: 2\nevidencia: owned-fixture\n---\n# Storage policy\n\nUse canonical storage.\n')
    path.write_text(source, encoding='utf8')
    before = {p.relative_to(server.project).as_posix(): p.read_bytes()
              for p in server.project.rglob('*') if p.is_file()}
    monkeypatch.setattr(server.test_service.D, '_load_memory',
                        lambda: server.test_service._load_shared('knowledge-view.py'))
    payload = {'operation': operation}
    if operation == 'search': payload['text'] = 'storage'
    else: payload['id'] = 'project.ADR-001.store'
    status, _, raw = send(server, payload)
    result = json.loads(raw)
    assert status == 200 and result['source'] == 'canonical_knowledge'
    assert result['complete'] and result['status'] == 'ok'
    if operation == 'search':
        assert result['entries'][0]['id'] == 'project.ADR-001.store'
        assert 'texto' not in result['entries'][0]
    elif operation == 'show':
        assert result['selected']['version'] == 2
        assert 'canonical storage' in result['selected']['texto']
    else:
        assert result['related'] is not None and result['selected'] is None
    assert before == {p.relative_to(server.project).as_posix(): p.read_bytes()
                      for p in server.project.rglob('*') if p.is_file()}
    assert server.test_calls == []



# --- T-30: `api/memoria` (GET, <= 64 KiB) es distinta de `api/memory` (POST, search/show/related) -----------------

def _memoria_falsa(**fila):
    def memoria(project, relaciones=False):
        base = {'version': 1, 'source': 'memoria_panel', 'observed_at': '2026-10-16T10:00:00Z', 'status': 'ok',
                'complete': True, 'issues': [], 'total': 1, 'recortado': 0, 'conteos': {'adr': {'aceptada': 1}},
                'entradas': [dict({'id': 'ADR-001', 'tipo': 'adr', 'estado': 'aceptada', 'area': 'a', 'titular': 't',
                                   'fecha': '2026-01-01', 'iniciativa': '', 'origen': 'proyecto', 'vigente': True,
                                   'sustituida_por': [], 'sustituye_a': []}, **fila)],
                'bandeja': {}, 'backends': [], 'journal': {'status': 'empty', 'sesiones': []}}
        return base
    return types.SimpleNamespace(memoria=memoria)


def _get_memoria(server):
    """`api/memoria` se calcula en un hilo de fondo (F4-9): la primera peticion contesta `calculando`; se espera al hilo."""
    send(server, method='GET', suffix='api/memoria')
    hilo = getattr(server, '_memoria_hilo', None)
    if hilo is not None:
        hilo.join(10)
    return send(server, method='GET', suffix='api/memoria')


def test_api_memoria_es_un_get_json_acotado_y_no_toca_api_memory(memory_server, monkeypatch):
    monkeypatch.setattr(memory_server.test_service, '_load_data', lambda: _memoria_falsa())
    status, headers, raw = _get_memoria(memory_server)
    assert status == 200 and json.loads(raw)['source'] == 'memoria_panel' and json.loads(raw)['status'] == 'ok' and len(raw) <= 65536
    assert headers['Content-Type'].startswith('application/json') and headers['Cache-Control'] == 'no-store'
    assert memory_server.test_calls == []                      # el lector de api/memory no se invoca
    assert send(memory_server, {'operation': 'search'}, suffix='api/memoria')[0] == 405   # POST no
    assert send(memory_server, method='GET', suffix='api/memory')[0] == 404               # api/memory sigue siendo solo POST
    assert send(memory_server, {'operation': 'search', 'text': 'x'})[0] == 200 and len(memory_server.test_calls) == 1


def test_api_memoria_redacta_antes_de_recortar_y_no_pasa_de_64_kib(memory_server, monkeypatch):
    secreto = 'sk-ant-api03-ABCDEFGHIJKLMNOPQRSTUV0123456789'
    servicio = memory_server.test_service
    redactor = servicio._load_shared('redact.py')
    memory_server.scrub = lambda t: redactor.redactar(t)
    filas = [{'id': f'LES-{n:03d}', 'titular': 'x' * 150 + ' token=' + secreto} for n in range(600)]

    def memoria(project, relaciones=False):
        base = _memoria_falsa().memoria(project)
        base['entradas'] = [dict(base['entradas'][0], **f) for f in filas]
        base['total'] = len(filas)
        return base
    monkeypatch.setattr(servicio, '_load_data', lambda: types.SimpleNamespace(memoria=memoria))
    memory_server._memoria = None
    status, _, raw = _get_memoria(memory_server)
    cuerpo = json.loads(raw)
    assert status == 200 and len(raw) <= 65536 and secreto[:12].encode() not in raw
    assert cuerpo['recortado'] > 0 and cuerpo['status'] == 'partial' and cuerpo['complete'] is False
    assert all(len(e['titular']) <= 160 for e in cuerpo['entradas'])


def test_api_memoria_degrada_sin_filtrar_la_causa(memory_server, monkeypatch):
    def roto():
        raise ImportError('PRIVATE_EXPLANATION')
    monkeypatch.setattr(memory_server.test_service, '_load_data', roto)
    memory_server._memoria = None
    status, _, raw = _get_memoria(memory_server)
    assert status == 200 and json.loads(raw)['status'] == 'unavailable' and b'PRIVATE_EXPLANATION' not in raw
    assert {'status': 'calculando'} not in json.loads(raw)['issues']       # es el fallo, no la espera
