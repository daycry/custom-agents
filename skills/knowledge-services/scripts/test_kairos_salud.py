import importlib.util
import json
import re
from contextlib import contextmanager
from pathlib import Path
from unittest.mock import patch

import pytest

from fixtures.mcp_fake_server import _Handler, mcp_fake_server
from fixtures.reloj_inspeccion import parar_reloj_de_inspeccion
from test_backends_init import binit
from test_kairos_config import escribir_clave_privada


BACKENDS = Path(binit.HERE)
ASSETS = BACKENDS / "kairos_assets"
ERRORS = ASSETS / "errores.json"
PROJECT = "fixture-project"
READ = "Bearer fixture-read-only"
WRITE = "Bearer fixture-write-only"
CAPACITIES = {"lectura", "publicación", "revocación", "reconciliación", "captura"}
TOOLS = (
    "capture_policy", "search", "details", "context", "publish_document", "document_status",
    "revoke_document", "document_manifest", "remember", "event_status",
)
CONTRACT_FUNCTIONS = ("health", "plan", "apply", "verify", "rebuild", "revoke")


def load_kairos():
    try:
        return binit.cargar_adaptador("kairos"), None
    except binit.AdaptadorNoDisponible as error:
        return None, str(error)


def test_carga_el_contrato_completo_por_tipo():
    adapter, error = load_kairos()
    assert adapter is not None, error
    assert Path(adapter.__file__).resolve() == (BACKENDS / "kairos.py").resolve()
    assert all(callable(getattr(adapter, name, None)) for name in CONTRACT_FUNCTIONS)


@pytest.fixture(scope="module")
def adapter_module():
    # La sonda se puede probar durante RED aunque el cargador rechace el esqueleto.
    spec = importlib.util.spec_from_file_location("fixture_kairos_health", BACKENDS / "kairos.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def health(adapter_module):
    return adapter_module.health


@pytest.fixture(autouse=True)
def inspeccion_sin_reloj_real(adapter_module, monkeypatch):
    parar_reloj_de_inspeccion(adapter_module, monkeypatch)


@pytest.fixture
def config(tmp_path):
    project = tmp_path / "project"
    project.mkdir()
    cfg = {"_root": str(project), "project_id": PROJECT, "journal": True, "hitos": True}
    for kind, authorization in (("read", READ), ("write", WRITE)):
        key_file = escribir_clave_privada(tmp_path / f"{kind}.key",
                                          authorization.removeprefix("Bearer ") + "\n")
        cfg[f"{kind}_key_file"] = str(key_file)
    return cfg


class FixtureCredentials:
    def __eq__(self, value):
        return value in (READ, WRITE)


@contextmanager
def diagnostic_server(*, version="0.4.1", missing=None, extras=False, read_error=None, reject_read_key=False):
    class DiagnosticHandler(_Handler):
        def _rpc_response(self, message, *, result=None, error=None, headers=None):
            if message.get("method") == "initialize":
                result["serverInfo"]["version"] = version
            super()._rpc_response(message, result=result, error=error, headers=headers)

        def _tool_response(self, message, name, args, action):
            if name == "capture_policy" and self.headers.get("Authorization") == READ:
                if read_error:
                    action = {"error": read_error}
                elif "result" in action:
                    action = {"result": {**action["result"], "capture_allowed": False}}
            super()._tool_response(message, name, args, action)

    tools = [
        {"name": name, "inputSchema": {"type": "object", "properties": {"project_id": {"type": "string"}}}}
        for name in TOOLS if name != missing
    ]
    policy = {"project_id": PROJECT, "capture_mode": "full", "capture_allowed": True}
    manifest = {"items": [], "next_cursor": None, "has_more": False}
    if extras:
        tools.append({"name": "fixture_extra", "inputSchema": {"type": "object"}, "extra": True})
        policy.update(extraction={"extra": True}, redacted=False, capture_hash="fixture", untrusted=True,
                      warning="datos no confiables")
        manifest.update(extra=True, untrusted=True, warning="datos no confiables")
    script = {"capture_policy": [{"result": policy}, {"result": policy}],
              "document_manifest": [{"result": manifest}]}
    profile = json.loads((ASSETS / "mcp-fixture.json").read_text(encoding="utf-8"))
    with patch("fixtures.mcp_fake_server._Handler", DiagnosticHandler):
        with mcp_fake_server(bearer=WRITE.removeprefix("Bearer "), tools=tools, script=script,
                             profile=profile) as server:
            assert server is not None
            if not reject_read_key:
                server.bearer = FixtureCredentials()
            yield server


def call_health(health, cfg, server):
    return health({"base_url": f"http://127.0.0.1:{server.port}", **cfg})


def capacities(report):
    assert isinstance(report.get("detalle"), str)
    rows = report.get("capacidades")
    assert isinstance(rows, list) and len(rows) == len(CAPACITIES)
    for row in rows:
        assert {"nombre", "estado", "detalle", "remedio"} <= row.keys()
    indexed = {row["nombre"].casefold(): row for row in rows}
    assert indexed.keys() == CAPACITIES
    return indexed


def tool_calls(server):
    calls = []
    for request in server.requests:
        body = json.loads(request.body)
        if body["method"] == "tools/call":
            params = body["params"]
            calls.append((request.headers["Authorization"], params["name"], params["arguments"]))
    return calls


@pytest.mark.parametrize(
    "options,degraded",
    [
        pytest.param({}, {}, id="completo"),
        pytest.param({"version": "0.0.0"}, {}, id="version-ignorada"),
        pytest.param({"missing": "revoke_document", "version": "0.0.0"},
                     {"revocación": "revoke_document"}, id="solo-revocacion-degradada"),
        pytest.param({"extras": True}, {}, id="herramientas-y-campos-extra"),
        pytest.param({"read_error": "Error executing tool capture_policy: Memory service temporarily unavailable"},
                     {"lectura": ""}, id="falla-la-sonda-con-tools-list-sano"),
    ],
)
def test_salud_por_capacidad_usa_sondas_de_solo_lectura(health, config, options, degraded):
    with diagnostic_server(**options) as server:
        report = call_health(health, config, server)

    assert report.get("estado") == ("degradado" if degraded else "sano")
    for name, row in capacities(report).items():
        assert row["estado"] == ("degradado" if name in degraded else "sano"), row
        if name in degraded:
            assert row["detalle"] and degraded[name] in row["detalle"]
            assert row["remedio"]
    assert {request.headers["Authorization"] for request in server.requests
            if json.loads(request.body)["method"] == "tools/list"} >= {READ}
    assert sorted(tool_calls(server)) == sorted([
        (READ, "capture_policy", {"project_id": PROJECT}),
        (WRITE, "capture_policy", {"project_id": PROJECT}),
        (WRITE, "document_manifest", {"project_id": PROJECT, "limit": 1}),
    ])


def test_401_de_lectura_no_degrada_las_capacidades_de_escritura(health, config):
    with diagnostic_server(reject_read_key=True) as server:
        report = call_health(health, config, server)

    rows = capacities(report)
    assert report["estado"] == "degradado"
    assert rows["lectura"]["estado"] == "degradado" and rows["lectura"]["remedio"]
    assert {name: row["detalle"] for name, row in rows.items()
            if name != "lectura" and row["estado"] != "sano"} == {}


def test_sin_clave_de_escritura_conserva_lectura_y_no_reutiliza_su_clave(health, config):
    del config["write_key_file"]
    with diagnostic_server() as server:
        report = call_health(health, config, server)

    rows = capacities(report)
    assert rows["lectura"]["estado"] == "sano"
    for name in CAPACITIES - {"lectura"}:
        assert rows[name]["estado"] != "sano"
        assert "sin clave de escritura" in rows[name]["detalle"].casefold()
    assert tool_calls(server) == [(READ, "capture_policy", {"project_id": PROJECT})]
    assert all(request.headers["Authorization"] == READ for request in server.requests)


@pytest.mark.parametrize("invalid", [
    {"project_id": "invalid/project"}, {"base_url": "file:///fixture"}, {"read_key_file": ""},
])
def test_configuracion_invalida_falla_antes_de_abrir_red(health, config, invalid, monkeypatch):
    attempts = []

    def block_network(*args, **kwargs):
        attempts.append(args)
        raise AssertionError("la configuración inválida intentó abrir red")

    monkeypatch.setattr("socket.getaddrinfo", block_network)
    monkeypatch.setattr("socket.socket.connect", block_network)
    report = health({"base_url": "http://127.0.0.1:1", **config, **invalid})

    assert not attempts
    assert report.get("estado") == "error"
    assert report.get("detalle")


def test_apply_rechaza_operaciones_distintas_de_publicar_sin_llamar_mcp(adapter_module, config):
    with diagnostic_server() as server:
        result = adapter_module.apply([{"accion": "revoke", "id": "ADR-001"}],
                                      {**config, "base_url": f"http://127.0.0.1:{server.port}"})

    assert not server.requests
    assert "no implementad" in str(result).casefold()


@pytest.fixture(scope="module")
def error_rules():
    if not ERRORS.is_file():
        return []
    return json.loads(ERRORS.read_text(encoding="utf-8"))["rules"]


def test_tabla_de_errores_documenta_origen_fecha_y_limite_de_flujos():
    assert ERRORS.is_file(), "falta la tabla de errores del adaptador"
    table = json.loads(ERRORS.read_text(encoding="utf-8"))
    metadata = json.dumps({key: value for key, value in table.items() if key != "rules"}, ensure_ascii=False)
    assert "0.4.1" in metadata and "hito b" in metadata.casefold()
    assert re.search(r"\b20\d\d-\d\d-\d\d\b", metadata)
    assert "inalcanzable por mcp" in json.dumps(table, ensure_ascii=False).casefold()


PERMANENT_MESSAGES = (
    "Request does not match the API contract",
    "Timezone is required",
    "Structured observation does not match its schema: 'type' is a required property",
    "Structured observation does not match its schema: additionalProperties at /payload/structured",
    "Structured observation does not match its schema: required at /payload/structured/schema_version",
    "Fact evidence must quote its source literally",
    "Invalid grounded fact",
    "At most 30 grounded facts are permitted",
    "Source SHA-256 must match the exact UTF-8 content",
    "Published documents require source hash and validation evidence",
    "Published content must be valid UTF-8 text",
    "Approved sources require privacy review before publication",
    "Validated sources require privacy review before capture",
    "Sensitive capture metadata requires privacy review",
    "Sensitive source metadata requires privacy review",
    "Generated capture metadata requires privacy review",
    "Document source.label requires privacy review",
    "Private blocks must use balanced private tags",
    "Private key blocks must be complete before redaction",
    "Privacy input exceeds its supported bound",
    "Secret assignments must have balanced quotes",
    "Capture text exceeds its supported bound",
    "Serialized privacy input is too deeply nested",
    "Fact validity requires timezone-aware timestamps",
    "Fact validity interval is reversed",
)
TRANSIENT_MESSAGES = (
    "Memory service temporarily unavailable",
    "The store is busy; retry shortly",
    "The store took too long to answer; retry shortly",
    "Semantic query exceeded its time budget",
)
UUID_ERROR = (
    "Error executing tool event_status: 1 validation error for event_statusArguments\n"
    "event_id\n  Input should be a valid UUID [type=uuid_parsing, input_value='bad', input_type=str]"
)


def match_error(rules, text):
    for rule in rules:
        match = re.fullmatch(rule["pattern"], text)
        if match:
            return rule["status"], match.groupdict().get("retry_after")
    return "fallo", None


# Textos de `mcp/tests/test_refusals.py` de Kairos 0.7.0: el MCP dice qué permiso le falta a la credencial.
FALTA_PERMISO = [
    'this key does not have the "write" permission. Use one that has it',
    'this key does not have the "publish" and "validate" permissions. Use one that has them',
    'this key does not have the "validate" permission, which this call may need. Use one that has it',
    'this application does not have the "write" permission. Connect it to Kairos again and choose an access level that includes writing',
    'this application does not have the "read" and "write" permissions. Connect it to Kairos again and choose an access level that includes reading and writing',
]


@pytest.mark.parametrize("message,status,retry_after", [
    *[(f"Error executing tool remember: Operation not permitted: {message}", "configuracion", None) for message in FALTA_PERMISO],
    *[(f"Error executing tool remember: {message}", "permanente", None) for message in PERMANENT_MESSAGES],
    *[(f"Error executing tool search: {message}", "transitorio", None) for message in TRANSIENT_MESSAGES],
    ("Input validation error: 'project_id' is a required property", "permanente", None),
    ("Unknown tool: sample", "configuracion", None),
    ("Error executing tool sample: Unknown tool: sample", "permanente", None),
    (UUID_ERROR, "permanente", None),
    ("Error executing tool remember: Conflicting event or version", "permanente", None),
    ("Error executing tool publish_document: Conflicting event or version", "incierto", None),
    ("Error executing tool revoke_document: Conflicting event or version", "incierto", None),
    ("Error executing tool event_status: Resource not found", "configuracion", None),
    ("Error executing tool capture_policy: Resource not found", "configuracion", None),
    ("Error executing tool capture_policy: Operation not permitted", "configuracion", None),
    ("Error executing tool remember: Capture is disabled for this project", "configuracion", None),
    ("Error executing tool remember: Capture is disabled for this project [code=capture_disabled]", "configuracion", None),
    ("Error executing tool search: Rate limit exceeded [code=rate_limited retry_after=17]", "transitorio", "17"),
    ("Error executing tool remember: Daily write quota exceeded [code=quota_exceeded retry_after=46]",
     "transitorio", "46"),
    ("Error executing tool remember: Daily write quota exceeded for this key [code=quota_exceeded retry_after=46]",
     "transitorio", "46"),
    ("Error executing tool sample: Too many activity streams [code=too_many_streams retry_after=2]",
     "transitorio", "2"),
])
def test_tabla_clasifica_el_mensaje_entero_y_extrae_la_espera(error_rules, message, status, retry_after):
    assert match_error(error_rules, message) == (status, retry_after)
    for extended in (f"[extra] {message}", f"{message} [extra]", f"{message}\n"):
        assert match_error(error_rules, extended) == ("fallo", None)


def test_tabla_clasifica_el_presupuesto_de_reescaneo_por_fullmatch(error_rules):
    mensaje = "Error executing tool remember: Serialized privacy input exceeds its scan budget"
    assert match_error(error_rules, mensaje) == ("permanente", None)
    for variante in (f"prefijo {mensaje}", f"{mensaje} extra", f"{mensaje}\n"):
        assert match_error(error_rules, variante) == ("fallo", None)


@pytest.mark.parametrize("message", [
    "Rate limit exceeded",
    "Daily write quota exceeded",
    "Too many activity streams",
    "Rate limit exceeded [code=rate_limited]",
    "Daily write quota exceeded [code=other retry_after=46]",
    "Too many activity streams [code=too_many_streams retry_after=soon]",
    "Unexpected MCP error",
])
def test_tabla_rechaza_429_sin_sufijo_valido_y_errores_desconocidos(error_rules, message):
    assert match_error(error_rules, f"Error executing tool sample: {message}") == ("fallo", None)
