import http.client
import json
import socket
from contextlib import contextmanager
from io import BytesIO
from threading import Event
from unittest.mock import Mock

import pytest

from fixtures.mcp_fake_server import _Handler, mcp_fake_server


BEARER = "fixture-only"
HEADERS = {
    "Authorization": f"Bearer {BEARER}",
    "Content-Type": "application/json",
    "Accept": "application/json, text/event-stream",
}
LIMIT = 262_144
TRUNCATION = "\n[Output shortened at the UTF-8 byte budget; narrow the selection to retrieve more.]"
PROJECT = "fdfcc514-0586-47d1-86cf-7064e9a29e38"
RECORD = "6a52b038-4850-44ab-b949-d9c8b3c0c1f3"
EVENT = "62c4fbfa-21e7-4a05-aa3d-55c5a0b702a9"


@contextmanager
def running_server(**options):
    with mcp_fake_server(bearer=BEARER, **options) as server:
        assert server is not None, "el servidor MCP falso debe arrancar en loopback"
        yield server


def rpc(method, params=None, request_id=1):
    message = {"jsonrpc": "2.0", "method": method}
    if request_id is not None:
        message["id"] = request_id
    if params is not None:
        message["params"] = params
    return message


def call(name, arguments=None, request_id=1):
    return rpc("tools/call", {"name": name, "arguments": arguments or {}}, request_id)


def post(server, message, *, path="/mcp/", headers=HEADERS):
    body = json.dumps(message, ensure_ascii=False).encode("utf-8")
    connection = http.client.HTTPConnection("127.0.0.1", server.port, timeout=3)
    try:
        connection.request("POST", path, body=body, headers=headers)
        with connection.getresponse() as response:
            return response.status, response.headers, response.read()
    finally:
        connection.close()


def result(server, message):
    status, _, body = post(server, message)
    assert status == 200
    envelope = json.loads(body)
    assert envelope["jsonrpc"] == "2.0"
    assert envelope["id"] == message["id"]
    return envelope["result"]


def tool_error(result):
    assert result["isError"] is True
    assert len(result["content"]) == 1
    assert result["content"][0]["type"] == "text"
    return result["content"][0]["text"]


def test_arranca_en_loopback_y_libera_puerto_e_hilo():
    with running_server() as server:
        assert server.host == "127.0.0.1"
        assert server.port > 0
        assert server.thread.is_alive()
        with socket.create_connection(("127.0.0.1", server.port), timeout=1):
            pass

    assert not server.thread.is_alive()
    with pytest.raises(ConnectionRefusedError):
        # Windows puede tardar unos dos segundos en devolver WSAECONNREFUSED.
        socket.create_connection(("127.0.0.1", server.port), timeout=3).close()


def test_initialize_negocia_y_anuncia_tools():
    params = {"protocolVersion": "2025-03-26", "capabilities": {},
              "clientInfo": {"name": "fixture-client", "version": "1.0"}}
    with running_server() as server:
        initialized = result(server, rpc("initialize", params, request_id=7))

    assert initialized["protocolVersion"] == params["protocolVersion"]
    assert "tools" in initialized["capabilities"]
    assert initialized["serverInfo"]["name"]


def test_tools_list_es_configurable():
    tools = [{"name": "sample", "description": "Fixture", "inputSchema": {"type": "object"}}]
    with running_server(tools=tools) as server:
        assert result(server, rpc("tools/list"))["tools"] == tools


def test_tools_call_consumen_su_guion_y_registran_peticion():
    args = {"text": "Señal"}
    first = call("sample", args, request_id=7)
    error = "Error executing tool sample: Rate limit exceeded [code=rate_limited retry_after=17]"
    script = {
        "sample": [{"result": {"text": args["text"]}}, {"error": error}],
        "other": [{"result": {"ok": True}}],
    }
    with running_server(script=script) as server:
        assert result(server, first)["structuredContent"] == args
        assert result(server, call("other", request_id=8))["structuredContent"] == {"ok": True}
        assert tool_error(result(server, call("sample", request_id=9))) == error

    assert len(server.requests) == 3
    request = server.requests[0]
    assert request.path == "/mcp/"
    for name, value in HEADERS.items():
        assert request.headers[name] == value
    assert request.body == json.dumps(first, ensure_ascii=False).encode("utf-8")
    assert [json.loads(entry.body)["id"] for entry in server.requests] == [7, 8, 9]


@pytest.mark.parametrize(
    "header,value,expected",
    [
        ("Content-Type", None, 400),
        ("Accept", None, 406),
        ("Authorization", None, 401),
        ("Authorization", "Bearer invalid-fixture", 401),
        ("Origin", "http://127.0.0.1:1", 403),
        ("Host", "unexpected.invalid", 421),
        pytest.param("Content-Type", "text/plain", 415, id="415-probable-sin-confirmar"),
    ],
)
def test_valida_cabeceras_http(header, value, expected):
    headers = {**HEADERS, header: value}
    if value is None:
        del headers[header]
    with running_server() as server:
        status, _, body = post(server, rpc("tools/list"), headers=headers)

    assert status == expected
    if expected == 401:
        assert json.loads(body) == {
            "error": {"code": "unauthorized", "message": "Authentication required"},
            "request_id": "",
        }


def test_notificacion_initialized_responde_202_sin_cuerpo():
    with running_server() as server:
        status, _, body = post(server, rpc("notifications/initialized", request_id=None))

    assert (status, body) == (202, b"")


@pytest.mark.parametrize("path,expected", [("/mcp", 307), ("/mcpx", 404), ("/missing", 404)])
def test_distingue_barra_ausente_y_base_incorrecta(path, expected):
    with running_server() as server:
        status, headers, _ = post(server, rpc("tools/list"), path=path)

    assert status == expected
    if expected == 307:
        assert headers["Location"].endswith("/mcp/")


def test_413_en_html_si_el_cuerpo_http_supera_el_tope():
    message = call("sample", {"text": "é" * (LIMIT // 2)})
    with running_server() as server:
        status, headers, body = post(server, message)

    assert status == 413
    assert headers["Content-Type"].startswith("text/html")
    assert b"<html" in body.lower()


@pytest.mark.parametrize("method,length,expected,drained", [
    ("POST", LIMIT + 1, 413, LIMIT + 1),
    ("POST", 1024 * 1024 + 1, 413, 1024 * 1024),
    ("PUT", 16, 501, 16),
])
def test_drena_cuerpo_antes_de_enviar_respuesta_anticipada(method, length, expected, drained):
    headers = f"{method} /mcp/ HTTP/1.1\r\nContent-Length: {length}\r\n\r\n".encode("ascii")
    incoming = BytesIO(headers + b"x" * length)
    connection = Mock(spec=socket.socket)
    connection.makefile.return_value = incoming
    written = []
    connection.sendall.side_effect = lambda data: written.append((incoming.tell(), data))

    _Handler(connection, ("127.0.0.1", 0), Mock())

    offset, response_headers = written[0]
    assert offset - len(headers) == drained
    assert response_headers.startswith(f"HTTP/1.0 {expected} ".encode("ascii"))
    assert b"\r\nConnection: close\r\n" in response_headers


@pytest.mark.parametrize("status", [502, 503, 504])
def test_errores_del_proxy_sin_cuerpo(status):
    with running_server(script={"sample": [{"status": status}]}) as server:
        actual, _, body = post(server, call("sample"))

    assert (actual, body) == (status, b"")


def test_respuesta_con_retry_after():
    script = {"sample": [{"status": 429, "headers": {"Retry-After": "17"}}]}
    with running_server(script=script) as server:
        status, headers, _ = post(server, call("sample"))

    assert status == 429
    assert headers["Retry-After"] == "17"


def test_guion_inyecta_deprecation_y_retraso():
    delays = []
    script = {"sample": [{"result": {"ok": True}, "headers": {"Deprecation": "true"}, "delay": 35}]}
    with running_server(script=script, sleep=delays.append) as server:
        status, headers, _ = post(server, call("sample"))

    assert status == 200
    assert headers["Deprecation"] == "true"
    assert delays == [35]


def test_recorta_respuesta_estructurada_en_bytes_utf8_y_con_marca():
    value = {"text": "é" * LIMIT}
    with running_server(script={"sample": [{"result": value}]}) as server:
        response = result(server, call("sample"))

    assert "structuredContent" not in response
    shortened = response["content"][0]["text"]
    assert shortened.endswith(TRUNCATION)
    budget = LIMIT - len(TRUNCATION.encode("utf-8"))
    expected = json.dumps(value, ensure_ascii=False, indent=2).encode("utf-8")
    assert shortened.removesuffix(TRUNCATION) == expected[:budget].decode("utf-8", errors="ignore")


def write_args(tool, version):
    common = {"project_id": PROJECT, "version": version, "content": "original"}
    if tool == "publish_document":
        return {**common, "document_id": RECORD}
    return {**common, "item_id": RECORD, "event_id": EVENT if version == 1 else RECORD}


@pytest.mark.parametrize("tool", ["remember", "publish_document"])
def test_versiones_exigen_sucesora_y_admiten_reenvio_identico(tool):
    first = write_args(tool, 1)
    conflict = f"Error executing tool {tool}: Conflicting event or version"
    with running_server() as server:
        assert tool_error(result(server, call(tool, write_args(tool, 2)))) == conflict
        assert result(server, call(tool, first))["isError"] is False
        assert result(server, call(tool, first))["isError"] is False
        assert tool_error(result(server, call(tool, {**first, "content": "distinto"}))) == conflict
        assert tool_error(result(server, call(tool, write_args(tool, 3)))) == conflict
        assert result(server, call(tool, write_args(tool, 2)))["isError"] is False


@pytest.mark.parametrize("tool", ["remember", "publish_document"])
def test_confirma_escritura_despues_del_error(tool):
    delayed = Event()
    release = Event()

    def wait_for_release(seconds):
        assert seconds == 35
        delayed.set()
        assert release.wait(5)

    script = {tool: [{"status": 504, "commit_after_response": True, "delay": 35}]}
    args = write_args(tool, 1)
    with running_server(script=script, sleep=wait_for_release) as server:
        try:
            status, _, body = post(server, call(tool, args))
            assert (status, body) == (504, b"")
            assert delayed.wait(3)
            if tool == "remember":
                query = call("event_status", {"project_id": PROJECT, "event_id": EVENT})
                assert result(server, query)["structuredContent"]["found"] is False
            else:
                query = call("document_status", {"project_id": PROJECT, "document_id": RECORD})
                assert tool_error(result(server, query)) == (
                    "Error executing tool document_status: Resource not found"
                )
        finally:
            release.set()
        server.wait_for_pending(timeout=3)
        record = result(server, query)["structuredContent"]
        if tool == "remember":
            assert record["receipt"]["event_id"] == EVENT
        else:
            assert record["version"] == 1
