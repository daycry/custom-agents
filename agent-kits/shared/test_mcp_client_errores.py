import json
import socket
from base64 import b64encode
from unittest.mock import Mock
from urllib.parse import quote

import pytest

from test_mcp_client import (
    BEARER,
    TOOL,
    TOOL_RESULT,
    Clock,
    client_for,
    local_network,
    mcp_client,
    mcp_server,
    requests_for,
)


LIMIT_MESSAGE = f"Error executing tool {TOOL}: Fixture throttled [code=fixture_limit retry_after={{seconds}}]"
TOLERANT_RATE_RULE = {
    "pattern": r"(?s)Error executing tool .*: .* \[code=rate_limited retry_after=(?P<retry_after>[0-9]+)\]",
    "status": "transitorio",
}
ERROR_RULES = [
    {"pattern": rf"Error executing tool {TOOL}: Fixture resource unavailable", "status": "configuracion"},
    {"pattern": r"Fixture input error: expected an integer", "status": "permanente"},
    {"pattern": rf"(?s)Error executing tool {TOOL}: Invalid fixture details: .+\.", "status": "permanente"},
    {
        "pattern": rf"Error executing tool {TOOL}: Fixture throttled "
        r"\[code=fixture_limit retry_after=(?P<retry_after>[0-9]+)\]",
        "status": "transitorio",
    },
]


def configured_client(module, server, *, rules=ERROR_RULES, **options):
    client = client_for(module, server, **options)
    client.error_rules = rules
    return client


@pytest.mark.parametrize("body", [b"", b"<html>Fixture proxy error</html>"], ids=["empty", "html"])
@pytest.mark.parametrize(
    "code,status",
    [
        (307, "configuracion"),
        (400, "permanente"),
        (401, "credencial_rechazada"),
        (403, "configuracion"),
        (404, "configuracion"),
        (406, "permanente"),
        (413, "permanente"),
        (415, "permanente"),
        (421, "configuracion"),
        (429, "transitorio"),
        (502, "transitorio"),
        (503, "transitorio"),
        (504, "transitorio"),
    ],
)
def test_http_clasifica_por_codigo(mcp_client, mcp_server, code, status, body):
    headers = {"Location": "/redirected"} if code == 307 else {"Retry-After": "2"}
    action = {"status": code, "headers": headers, "body": body}
    with mcp_server(script={TOOL: [action]}) as server:
        outcome = client_for(mcp_client, server).call_tool(TOOL, {})

    assert outcome.get("http_status") == code
    assert outcome.get("error") and outcome.get("result") is None
    assert outcome.get("status") == status


@pytest.mark.parametrize(
    "code,remedy",
    [(307, "la base no termina en `/mcp/` o redirige"), (404, "`base_url` incorrecta")],
)
def test_http_remedio_de_configuracion(mcp_client, mcp_server, code, remedy):
    action = {"status": code, "headers": {"Location": "/redirected"}}
    with mcp_server(script={TOOL: [action]}) as server:
        outcome = client_for(mcp_client, server).call_tool(TOOL, {})

    assert [request.path for request in server.requests] == ["/mcp/"]
    assert remedy.replace("`", "") in outcome.get("remedy", "").replace("`", "")


def test_http_401_terminal_sin_espera_ni_cuerpo(mcp_client, mcp_server, caplog, capsys):
    clock = Clock()
    body = f"<html>Fixture rejected credential: {BEARER}</html>"
    action = {"status": 401, "body": body, "headers": {"Retry-After": "2"}}
    with mcp_server(script={TOOL: [action, {"result": TOOL_RESULT}]}) as server:
        outcome = client_for(mcp_client, server, clock=clock).call_tool(TOOL, {}, write=True)

    captured = capsys.readouterr()
    exposed = repr(outcome) + caplog.text + captured.out + captured.err
    assert len(requests_for(server, "tools/call")) == 1
    assert clock() == 0
    assert outcome.get("retry_after") is None
    assert BEARER not in exposed and body not in exposed
    assert outcome.get("status") == "credencial_rechazada"
    assert outcome.get("remedy") == "clave caducada, revocada o rotada: crea o rota la clave y actualiza el fichero"


@pytest.mark.parametrize(
    "message,status",
    [
        (f"Error executing tool {TOOL}: Fixture resource unavailable", "configuracion"),
        ("Fixture input error: expected an integer", "permanente"),
        (f"Error executing tool {TOOL}: Invalid fixture details: expected integer\nreceived string.", "permanente"),
        (LIMIT_MESSAGE.format(seconds=2), "transitorio"),
    ],
    ids=["resource", "input", "multiline", "limit"],
)
@pytest.mark.parametrize(
    "extra",
    ["{}", "prefix {}", "{} suffix", "{}\n"],
    ids=["exact", "prefix", "suffix", "newline"],
)
def test_is_error_aplica_reglas_sobre_el_texto_entero(mcp_client, mcp_server, message, status, extra):
    with mcp_server(script={TOOL: [{"error": extra.format(message)}]}) as server:
        outcome = configured_client(mcp_client, server).call_tool(TOOL, {})

    assert outcome.get("status") == (status if extra == "{}" else "fallo")
    assert outcome.get("error") and outcome.get("result") is None
    if extra != "{}":
        assert outcome.get("retry_after") is None


@pytest.mark.parametrize("rules", [[], ERROR_RULES], ids=["without-rules", "unmatched"])
def test_is_error_desconocido_es_fallo(mcp_client, mcp_server, rules):
    with mcp_server(script={TOOL: [{"error": "Unexpected fixture error"}]}) as server:
        outcome = configured_client(mcp_client, server, rules=rules).call_tool(TOOL, {})

    assert outcome.get("status") == "fallo"
    assert outcome.get("error") and outcome.get("result") is None


def test_fix1_acota_el_trabajo_de_la_regla_tolerante(mcp_client, mcp_server, monkeypatch):
    # Una cota fija del texto entregado a la regex evita el coste cuadrático
    # respecto al tamaño de la respuesta, sin depender de tiempos de CI.
    budget = 8 * 1024
    prefix = f"Error executing tool {TOOL}"
    suffix = " [code=rate_limited retry_after=17]"
    valid = prefix + ": Rate limit exceeded" + suffix
    messages = [prefix + ": " * repetitions for repetitions in (8_192, 32_768, 65_536)]
    messages.append(prefix + ": " + "x" * (2 * budget) + suffix)
    lengths = []
    original = mcp_client.re

    def observe(pattern, text, *args, **kwargs):
        if pattern == TOLERANT_RATE_RULE["pattern"]:
            lengths.append(len(text))
            if len(text) > budget:
                # Registrar la infracción sin ejecutar la regex sobre textos largos.
                return None
        return original.fullmatch(pattern, text, *args, **kwargs)

    matcher = Mock(wraps=original)
    matcher.fullmatch.side_effect = observe
    monkeypatch.setattr(mcp_client, "re", matcher)
    script = {TOOL: [{"error": message} for message in [*messages, valid]]}
    with mcp_server(script=script) as server:
        client = configured_client(mcp_client, server, rules=[TOLERANT_RATE_RULE])
        oversized = [client.call_tool(TOOL, {}) for _ in messages]
        control = client.call_tool(TOOL, {})

    assert [outcome.get("status") for outcome in oversized] == ["fallo"] * len(messages)
    assert (control.get("status"), control.get("retry_after")) == ("transitorio", 17)
    assert len(valid) in lengths
    assert max(lengths) <= budget, lengths


@pytest.mark.parametrize("source", ["http", "tool"])
@pytest.mark.parametrize("seconds,expected", [(0, 1), (2, 2), (90_000, 86_400)])
def test_retry_after_esta_acotado(mcp_client, mcp_server, source, seconds, expected):
    action = limited_response(source, seconds)
    with mcp_server(script={TOOL: [action]}) as server:
        outcome = configured_client(mcp_client, server).call_tool(TOOL, {}, write=True)

    assert outcome.get("status") == "transitorio"
    assert outcome.get("retry_after") == expected
    assert len(requests_for(server, "tools/call")) == 1


def limited_response(source, seconds):
    if source == "http":
        return {"status": 429, "headers": {"Retry-After": str(seconds)}}
    return {"error": LIMIT_MESSAGE.format(seconds=seconds)}


@pytest.mark.parametrize("source", ["http", "tool"])
def test_retry_after_impide_llamar_antes_del_plazo(mcp_client, mcp_server, source):
    clock = Clock()
    actions = [limited_response(source, 2), {"result": TOOL_RESULT}]
    with mcp_server(script={TOOL: actions}) as server:
        client = configured_client(mcp_client, server, clock=clock)
        initial = client.call_tool(TOOL, {}, write=True)
        clock.advance(1)
        early = client.call_tool(TOOL, {}, write=True)
        calls_before_deadline = len(requests_for(server, "tools/call"))
        clock.advance(1)
        ready = client.call_tool(TOOL, {}, write=True)

    assert calls_before_deadline == 1
    assert len(requests_for(server, "tools/call")) == 2
    assert (initial.get("status"), initial.get("retry_after")) == ("transitorio", 2)
    assert (early.get("status"), early.get("retry_after")) == ("transitorio", 1)
    assert ready.get("result", {}).get("structuredContent") == TOOL_RESULT


@pytest.mark.parametrize("header", ["true", "false"])
def test_deprecation_se_devuelve_como_aviso(mcp_client, mcp_server, header):
    action = {"result": TOOL_RESULT, "headers": {"Deprecation": header}}
    with mcp_server(script={TOOL: [action]}) as server:
        outcome = client_for(mcp_client, server).call_tool(TOOL, {})

    assert outcome.get("result", {}).get("structuredContent") == TOOL_RESULT
    assert bool(outcome.get("warnings")) is (header == "true")


def test_202_vacio_se_acepta_para_notificacion(mcp_client, mcp_server):
    with mcp_server(script={TOOL: [{"status": 202}]}) as server:
        client = client_for(mcp_client, server)
        initialized = client.initialize()
        called = client.call_tool(TOOL, {})

    assert len(requests_for(server, "notifications/initialized")) == 1
    assert initialized.get("result", {}).get("protocolVersion")
    assert "error" not in initialized
    assert called.get("error") and called.get("result") is None


@pytest.mark.parametrize("errno,status", [
    (socket.EAI_AGAIN, "transitorio"), (socket.EAI_NONAME, "fallo"),
], ids=["temporal", "definitivo"])
def test_error_dns_distingue_temporal_y_definitivo(mcp_client, local_network, monkeypatch, errno, status):
    def fail_resolution(host, port, **kwargs):
        raise socket.gaierror(errno, "fixture DNS failure")

    monkeypatch.setattr(socket, "getaddrinfo", fail_resolution)
    client = mcp_client.McpClient("http://localhost:1", bearer=BEARER)
    outcome = client.call_tool(TOOL, {}, write=True)

    assert local_network.attempts == []
    assert outcome.get("status") == status


def test_plazo_total_vencido_no_abre_red(mcp_client, mcp_server, local_network):
    with mcp_server() as server:
        client = mcp_client.McpClient(f"http://127.0.0.1:{server.port}", bearer=BEARER,
                                      clock=lambda: 10, deadline_at=10)
        outcome = client.initialize()

    assert outcome.get("error") == "timeout"
    assert outcome.get("status") == "transitorio"
    assert not server.requests
    assert not local_network.attempts


@pytest.mark.parametrize("encode", [
    pytest.param(str, id="literal"),
    pytest.param(lambda value: json.dumps(value)[1:-1], id="json"),
    pytest.param(lambda value: quote(value, safe=""), id="url"),
    pytest.param(lambda value: b64encode(value.encode()).decode("ascii"), id="base64"),
])
def test_error_de_herramienta_redacta_bearer_literal_y_escapado(mcp_client, mcp_server, capsys, caplog, encode):
    secret = 'fixture+/"and\\tail=='
    encoded = encode(secret)
    prefix = "Fixture echoed a credential: "
    with mcp_server(script={TOOL: [{"error": prefix + encoded}]}) as server:
        server.bearer = f"Bearer {secret}"
        client = mcp_client.McpClient(f"http://127.0.0.1:{server.port}", bearer=secret)
        outcome = client.call_tool(TOOL, {})

    assert outcome.get("error") == "tool_error"
    message = outcome.get("message", "")
    assert message.startswith(prefix)
    captured = capsys.readouterr()
    exposed = "\n".join((message, repr(outcome), captured.out, captured.err, caplog.text))
    assert secret not in exposed and encoded not in exposed, "se filtró la credencial de prueba"
