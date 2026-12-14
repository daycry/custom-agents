import json
from contextlib import contextmanager, suppress
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Event, Thread

import pytest

from test_mcp_client import (
    BODY_LIMIT,
    RESPONSE_LIMIT,
    Clock,
    client_for,
    local_network,
    mcp_client,
    mcp_server,
)


@pytest.fixture
def http_server(local_network):
    @contextmanager
    def run(*, status=200, body=b'{"ok":true}', headers=None, clock=None, delay=0,
            content_length=True, wait_for_close=None):
        requests = []

        class Handler(BaseHTTPRequestHandler):
            timeout = 5

            def log_message(self, format, *args):
                pass

            def serve(self):
                length = int(self.headers.get("Content-Length", "0"))
                if length > BODY_LIMIT:
                    self.send_error(413)
                    return
                requests.append((self.command, self.path, self.rfile.read(length), self.headers))
                if clock is not None:
                    clock.advance(delay)
                self.send_response(status if self.path != "/redirected" else 200)
                self.send_header("Content-Type", "application/json")
                if content_length:
                    self.send_header("Content-Length", str(len(body)))
                for name, value in (headers or {}).items():
                    self.send_header(name, value)
                with suppress(BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
                    self.end_headers()
                    self.wfile.write(body)
                    if wait_for_close is not None:
                        wait_for_close()

            do_GET = serve
            do_POST = serve
            do_DELETE = serve

        with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
            server.daemon_threads = False
            local_network.allowed.add(server.server_address)
            thread = Thread(target=server.serve_forever, kwargs={"poll_interval": 0.02})
            thread.start()
            try:
                yield f"http://127.0.0.1:{server.server_port}", requests
            finally:
                server.shutdown()
                thread.join()
                local_network.allowed.remove(server.server_address)

    return run


@pytest.mark.parametrize("method,body", [("GET", None), ("POST", b'{"value":7}'), ("DELETE", None)])
def test_http_publica_sirve_a_llamador_sin_mcp(mcp_client, http_server, method, body):
    with http_server() as (base, requests):
        outcome = mcp_client.http_request(
            base + "/api/items?limit=1",
            method=method,
            body=body,
            headers={"Accept": "application/json", "Content-Type": "application/json"},
            write=method != "GET",
        ) or {}

    assert [request[:3] for request in requests] == [(method, "/api/items?limit=1", body or b"")]
    assert requests[0][3]["Accept"] == "application/json"
    assert "Mcp-Session-Id" not in requests[0][3]
    assert "MCP-Protocol-Version" not in requests[0][3]
    assert outcome.get("status") == 200
    assert json.loads(outcome["body"]) == {"ok": True}
    assert mcp_client.http_request.__doc__


def test_mcp_delega_su_transporte_en_la_funcion_publica(mcp_client, mcp_server, monkeypatch):
    requested = []
    original = mcp_client.http_request

    def record(url, **options):
        requested.append(url)
        return original(url, **options)

    monkeypatch.setattr(mcp_client, "http_request", record)
    with mcp_server() as server:
        client = client_for(mcp_client, server)
        client.initialize()
        client.list_tools()

    endpoint = f"http://127.0.0.1:{server.port}/mcp/"
    assert len(requested) >= 2
    assert set(requested) == {endpoint}


def test_http_publica_rechaza_destino_publico_antes_de_conectar(mcp_client, local_network):
    outcome = mcp_client.http_request("https://public.example/api/items", method="GET") or {}

    assert local_network.attempts == []
    assert outcome.get("error") == "destination_rejected"


def test_http_publica_no_sigue_redireccion(mcp_client, http_server):
    with http_server(status=307, headers={"Location": "/redirected"}) as (base, requests):
        outcome = mcp_client.http_request(base + "/api/items", method="GET") or {}

    assert [request[1] for request in requests] == ["/api/items"]
    assert outcome.get("error") == "redirect"


def test_http_publica_ignora_proxy_del_entorno(mcp_client, http_server, monkeypatch):
    with http_server() as (proxy, proxy_requests), http_server() as (base, requests):
        for name in ("HTTP_PROXY", "http_proxy", "HTTPS_PROXY", "https_proxy"):
            monkeypatch.setenv(name, proxy)
        for name in ("NO_PROXY", "no_proxy"):
            monkeypatch.delenv(name, raising=False)
        outcome = mcp_client.http_request(base + "/api/items", method="GET") or {}

    assert proxy_requests == []
    assert [request[1] for request in requests] == ["/api/items"]
    assert outcome.get("status") == 200


def test_http_publica_rechaza_cuerpo_sobre_tope_antes_de_conectar(mcp_client, http_server, local_network):
    with http_server() as (base, _requests):
        outcome = mcp_client.http_request(
            base + "/api/items", method="POST", body="é".encode() * (BODY_LIMIT // 2 + 1), write=True,
        ) or {}

    assert local_network.attempts == []
    assert outcome.get("error") == "request_too_large"


@pytest.mark.parametrize("over_limit", [False, True], ids=["exactamente-2-mib", "2-mib-mas-un-byte"])
def test_http_publica_mide_el_tope_de_respuesta_sin_content_length(mcp_client, http_server, over_limit):
    empty = b'{"value":""}'
    size = RESPONSE_LIMIT + over_limit
    body = empty[:-2] + b"x" * (size - len(empty)) + empty[-2:]
    release = Event()
    waited_for_eof = Event()

    def hold_connection():
        if not release.wait(3):
            waited_for_eof.set()

    with http_server(
        body=body, content_length=False, wait_for_close=hold_connection if over_limit else None,
    ) as (base, requests):
        try:
            outcome = mcp_client.http_request(base + "/api/items", method="GET") or {}
        finally:
            release.set()

    assert [request[1] for request in requests] == ["/api/items"]
    if over_limit:
        assert not waited_for_eof.is_set(), "el cliente debe cortar la lectura antes del EOF"
        assert outcome.get("error") == "response_too_large"
        assert outcome.get("body") is None
    else:
        assert outcome.get("status") == 200
        assert outcome.get("body") == body


@pytest.mark.parametrize("write,seconds,error", [(False, 5.1, "timeout"), (True, 35, None), (True, 40.1, "timeout")])
def test_http_publica_comparte_plazos_lectura_y_escritura(mcp_client, http_server, write, seconds, error):
    clock = Clock()
    method = "POST" if write else "GET"
    with http_server(clock=clock, delay=seconds) as (base, requests):
        outcome = mcp_client.http_request(
            base + "/api/items", method=method, write=write, clock=clock,
        ) or {}

    assert [request[0] for request in requests] == [method]
    assert clock() == seconds
    assert outcome.get("error") == error
    assert (outcome.get("body") is not None) is (error is None)
