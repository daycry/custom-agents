import importlib.util
import json
import logging
import socket
import sys
import traceback
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, HTTPServer
from ipaddress import ip_address
from pathlib import Path
from threading import Thread

import pytest


ROOT = Path(__file__).resolve().parents[2]
BEARER = "test-mcp-bearer-672914"
BODY_LIMIT = 262_144
RESPONSE_LIMIT = 2 * 1024 * 1024
TOOL = "fixture_echo"
TOOL_RESULT = {"echo": "sample"}


def load_module(monkeypatch, name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    monkeypatch.setitem(sys.modules, name, module)
    spec.loader.exec_module(module)
    return module


class LocalNetwork:
    def __init__(self):
        self.attempts = []
        self.allowed = set()


@pytest.fixture
def local_network(monkeypatch):
    """Intercepta DNS y permite conexiones solo a los servidores del test."""
    network = LocalNetwork()
    getaddrinfo = socket.getaddrinfo
    connect = socket.socket.connect
    connect_ex = socket.socket.connect_ex

    def local_address(host, *args, **kwargs):
        if host.lower().rstrip(".") == "localhost" or host == "2130706433":
            address = "127.0.0.1"
        else:
            try:
                address = str(ip_address(host))
            except ValueError:
                address = "93.184.216.34"
        return getaddrinfo(address, *args, **kwargs)

    def record(target):
        network.attempts.append(target)
        if target not in network.allowed:
            pytest.fail(f"Conexión fuera del falso local: {target!r}")

    def local_connect(sock, target):
        record(target)
        return connect(sock, target)

    def local_connect_ex(sock, target):
        record(target)
        return connect_ex(sock, target)

    monkeypatch.setattr(socket, "getaddrinfo", local_address)
    monkeypatch.setattr(socket.socket, "connect", local_connect)
    monkeypatch.setattr(socket.socket, "connect_ex", local_connect_ex)
    return network


@pytest.fixture
def mcp_client(monkeypatch, local_network):
    return load_module(monkeypatch, "fixture_mcp_client", Path(__file__).with_name("mcp-client.py"))


@pytest.fixture
def mcp_server(monkeypatch, local_network):
    path = ROOT / "skills/knowledge-services/scripts/fixtures/mcp_fake_server.py"
    module = load_module(monkeypatch, "fixture_mcp_server", path)

    @contextmanager
    def start(**options):
        with module.mcp_fake_server(bearer=BEARER, profile={"stores": []}, **options) as server:
            local_network.allowed.add(server.server_address)
            try:
                yield server
            finally:
                local_network.allowed.remove(server.server_address)

    return start


class Clock:
    def __init__(self):
        self.seconds = 0

    def __call__(self):
        return self.seconds

    def advance(self, seconds):
        self.seconds += seconds


def client_for(module, server, *, base=None, **options):
    base = base or f"http://127.0.0.1:{server.port}"
    return module.McpClient(base, bearer=BEARER, **options)


def requests_for(server, method):
    return [req for req in server.requests if req.body and json.loads(req.body)["method"] == method]


@pytest.mark.parametrize("base_suffix", ["", "/"], ids=["sin-barra", "con-barra"])
def test_destino_exacto_y_cabeceras_sin_sesion(mcp_client, mcp_server, base_suffix):
    tools = [{"name": TOOL, "inputSchema": {"type": "object"}}]
    with mcp_server(tools=tools, script={TOOL: [{"result": TOOL_RESULT}]}) as server:
        base = f"http://127.0.0.1:{server.port}{base_suffix}"
        client = client_for(mcp_client, server, base=base)
        initialized = client.initialize()
        listed = client.list_tools()
        called = client.call_tool(TOOL, {"text": "sample"})
        seen = server.requests

    methods = [json.loads(req.body)["method"] for req in seen]
    assert [method for method in methods if method != "notifications/initialized"] == [
        "initialize", "tools/list", "tools/call",
    ]
    assert listed["result"]["tools"] == tools
    assert called["result"]["structuredContent"] == TOOL_RESULT
    assert json.loads(seen[-1].body)["params"] == {"name": TOOL, "arguments": {"text": "sample"}}
    for request in seen:
        assert request.path == "/mcp/"
        assert request.headers.get_all("Authorization") == [f"Bearer {BEARER}"]
        assert request.headers.get_content_type() == "application/json"
        assert request.headers["Accept"] == "application/json, text/event-stream"
        assert request.headers.get_all("Host") == [f"127.0.0.1:{server.port}"]
        assert "Origin" not in request.headers
        assert "Mcp-Session-Id" not in request.headers
        protocol = request.headers.get("MCP-Protocol-Version")
        if protocol is not None:
            assert protocol == initialized["result"]["protocolVersion"]


@pytest.mark.parametrize(
    "url,allow_remote",
    [
        ("https://public.example", False),
        ("http://public.example", True),
        ("https://PUBLIC.EXAMPLE", False),
        ("http://169.254.169.254", False),
        ("https://169.254.169.254", True),
        ("https://169.254.10.20", True),
        ("https://[fe80::1]", True),
        ("https://[::ffff:169.254.169.254]", True),
        ("http://[::ffff:127.0.0.1]", False),
        ("http://2130706433", False),
        ("http://localhost.", False),
        ("http://account@127.0.0.1", False),
    ],
)
def test_rechaza_destino_antes_de_conectar(mcp_client, local_network, url, allow_remote):
    client = mcp_client.McpClient(url, bearer=BEARER, allow_remote=allow_remote)
    outcome = client.initialize() or {}

    assert local_network.attempts == []
    assert outcome.get("error") == "destination_rejected"


@pytest.mark.parametrize("path", ["/gateway/rpc", "/gateway/rpc/"])
@pytest.mark.parametrize("exact_endpoint", [False, True])
def test_compone_la_ruta_mcp_segun_exact_endpoint(mcp_client, monkeypatch, path, exact_endpoint):
    requests = []

    def record_request(url, **options):
        requests.append(url)
        return {"status": "transitorio", "error": "timeout"}

    monkeypatch.setattr(mcp_client, "http_request", record_request)
    host = "http://127.0.0.1:8051"
    client = mcp_client.McpClient(host + path, bearer=BEARER, exact_endpoint=exact_endpoint)
    client.initialize()

    expected_path = path if exact_endpoint else "/gateway/rpc/mcp/"
    assert requests == [host + expected_path]


def test_endpoint_exacto_rechaza_un_host_remoto_sin_opt_in(mcp_client, local_network):
    client = mcp_client.McpClient("https://8.8.8.8/gateway/rpc/", bearer=BEARER, exact_endpoint=True)
    outcome = client.initialize()

    assert outcome.get("error") == "destination_rejected"
    assert local_network.attempts == []


def test_no_sigue_redireccion_mcp(mcp_client, mcp_server):
    redirect = {"status": 307, "headers": {"Location": "/redirected"}}
    with mcp_server(script={TOOL: [redirect]}) as server:
        client = client_for(mcp_client, server)
        client.initialize()
        outcome = client.call_tool(TOOL, {}) or {}

    assert len(requests_for(server, "tools/call")) == 1
    assert all(req.path == "/mcp/" for req in server.requests)
    assert outcome.get("error") == "redirect"


def test_ignora_proxy_del_entorno(mcp_client, mcp_server, monkeypatch):
    with mcp_server() as proxy, mcp_server() as server:
        proxy_url = f"http://127.0.0.1:{proxy.port}"
        for name in ("HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY"):
            monkeypatch.setenv(name, proxy_url)
            monkeypatch.setenv(name.lower(), proxy_url)
        for name in ("NO_PROXY", "no_proxy"):
            monkeypatch.delenv(name, raising=False)

        outcome = client_for(mcp_client, server).initialize() or {}

    assert proxy.requests == []
    assert requests_for(server, "initialize")
    assert outcome.get("error") is None


def test_no_expone_la_credencial_en_errores_repr_ni_logs(mcp_client, mcp_server, capsys, caplog):
    secret = "test-rejected-bearer-947205"
    with mcp_server() as server, caplog.at_level(logging.DEBUG):
        client = mcp_client.McpClient(f"http://127.0.0.1:{server.port}", bearer=secret)
        try:
            outcome = client.initialize() or {}
        except Exception as error:
            assert secret not in "".join(traceback.format_exception(error)), "la excepción filtró la credencial"
            raise
        finally:
            stdout, stderr = capsys.readouterr()
            captured = "\n".join((stdout, stderr, caplog.text, repr(client)))
            assert secret not in captured, "la credencial se filtró al diagnóstico"

    assert secret not in repr(outcome), "la credencial se filtró al resultado"
    assert outcome.get("http_status") == 401


def test_tope_del_cuerpo_mide_todo_el_json_rpc_en_utf8(mcp_client, mcp_server):
    scripted = [{"result": TOOL_RESULT}] * 2
    with mcp_server(script={TOOL: scripted}) as server:
        def initialized_client():
            client = client_for(mcp_client, server)
            client.initialize()
            return client

        initialized_client().call_tool(TOOL, {"text": ""}, write=True)
        calls = requests_for(server, "tools/call")
        assert len(calls) == 1, "el envío de control debe registrar el sobre JSON-RPC"
        overhead = len(calls[0].body)
        pairs, remainder = divmod(BODY_LIMIT - overhead - 1, 2)
        text = "é" * pairs + "a" * remainder

        below = initialized_client().call_tool(TOOL, {"text": text}, write=True) or {}
        oversized_client = initialized_client()
        before_oversized = len(server.requests)
        above = oversized_client.call_tool(TOOL, {"text": text + "é"}, write=True) or {}
        calls = requests_for(server, "tools/call")

    assert len(server.requests) == before_oversized, "el cuerpo por encima del tope no debe salir"
    assert len(calls) == 2
    assert len(calls[-1].body) == BODY_LIMIT - 1
    assert "é".encode() in calls[-1].body
    assert below.get("result", {}).get("structuredContent") == TOOL_RESULT
    assert above.get("error") == "request_too_large"
    assert above.get("status") == "permanente"


def test_descarta_respuesta_mcp_de_mas_de_dos_mib(mcp_client, mcp_server):
    tools = [{"name": TOOL, "description": "x" * RESPONSE_LIMIT}]
    with mcp_server(tools=tools) as server:
        client = client_for(mcp_client, server)
        client.initialize()
        outcome = client.list_tools() or {}

    assert requests_for(server, "tools/list")
    assert outcome.get("error") == "response_too_large"
    assert outcome.get("result") is None


@pytest.mark.parametrize(
    "write,seconds,error",
    [(False, 4.9, None), (False, 5.1, "timeout"),
     (True, 35, None), (True, 39.9, None), (True, 40.1, "timeout")],
)
def test_plazos_mcp_con_reloj_inyectado(mcp_client, mcp_server, write, seconds, error):
    clock = Clock()
    script = {TOOL: [{"result": TOOL_RESULT, "delay": seconds}]}
    with mcp_server(script=script, sleep=clock.advance) as server:
        client = client_for(mcp_client, server, clock=clock)
        client.initialize()
        outcome = client.call_tool(TOOL, {}, write=write) or {}

    assert len(requests_for(server, "tools/call")) == 1
    assert clock() == seconds
    assert outcome.get("error") == error
    if error is None:
        assert outcome.get("result", {}).get("structuredContent") == TOOL_RESULT
    else:
        assert outcome.get("result") is None
        assert (outcome.get("status") == "incierto") is write


def test_todos_los_resultados_se_marcan_como_no_confiables(mcp_client, mcp_server):
    script = {TOOL: [{"result": {**TOOL_RESULT, "untrusted": False}}]}
    with mcp_server(script=script) as server:
        client = client_for(mcp_client, server)
        outcomes = [client.initialize(), client.list_tools(), client.call_tool(TOOL, {})]

    assert [(outcome or {}).get("untrusted") for outcome in outcomes] == [True, True, True]


@pytest.mark.parametrize("response", ["sin-cabeceras", "cuerpo-truncado"])
def test_escritura_incierta_si_se_corta_la_respuesta(mcp_client, local_network, response):
    received = []

    class Handler(BaseHTTPRequestHandler):
        timeout = 3

        def do_POST(self):
            received.append(self.rfile.read(int(self.headers["Content-Length"])))
            if response == "cuerpo-truncado":
                self.send_response_only(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", "200")
                self.end_headers()
                self.wfile.write(b'{"jsonrpc":"2.0"')

    with HTTPServer(("127.0.0.1", 0), Handler) as server:
        local_network.allowed.add(server.server_address)
        worker = Thread(target=server.serve_forever, kwargs={"poll_interval": 0.02})
        worker.start()
        try:
            host, port = server.server_address
            client = mcp_client.McpClient(f"http://{host}:{port}", bearer=BEARER)
            outcome = client.call_tool(TOOL, {"text": "sample"}, write=True)
        finally:
            server.shutdown()
            worker.join()
            local_network.allowed.remove(server.server_address)

    assert [json.loads(body)["params"] for body in received] == [
        {"name": TOOL, "arguments": {"text": "sample"}},
    ]
    assert outcome.get("http_status") == (200 if response == "cuerpo-truncado" else None)
    assert outcome.get("result") is None
    assert outcome.get("status") == "incierto"


@pytest.mark.parametrize(
    "failure,error",
    [(TimeoutError, "timeout"), (ConnectionRefusedError, "transport_error")],
    ids=["timeout-conexion", "conexion-rechazada"],
)
def test_conexion_fallida_antes_del_envio_es_transitoria(mcp_client, monkeypatch, failure, error):
    connect_attempts = []
    sent = []

    def fail_connect(sock, address):
        connect_attempts.append(address)
        raise failure

    monkeypatch.setattr(socket.socket, "connect", fail_connect)
    monkeypatch.setattr(socket.socket, "sendall", lambda sock, data: sent.append(data))
    client = mcp_client.McpClient("http://127.0.0.1:1", bearer=BEARER)
    outcome = client.call_tool(TOOL, {}, write=True)

    assert connect_attempts == [("127.0.0.1", 1)]
    assert sent == []
    assert outcome.get("error") == error
    assert outcome.get("result") is None
    assert outcome.get("status") == "transitorio"
