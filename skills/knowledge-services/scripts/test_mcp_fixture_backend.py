"""CA-16: publicar y leer con un segundo contrato de herramientas MCP."""

import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

from fixtures.mcp_fake_server import mcp_fake_server


HERE = Path(__file__).resolve().parent
SHARED = HERE.parents[2] / "agent-kits" / "shared"
BACKENDS_DIR = HERE / "fixtures" / "mcp_fixture_backend"
BACKEND_TYPE = "mcp-fixture"  # El cargador lo resuelve a mcp_fixture.py.
BACKEND_ID = "shelf"
BEARER = "test-shelf-mcp"
PROJECT = "fixture-shelf"
INTENT = "catalogo"
KNOWLEDGE_ID = "fixture.DECISION.tarjeta"
APPROVED_PATH = "docs/knowledge/approved/adr/tarjeta.md"
MARKDOWN = "Contenido de la tarjeta de prueba."

TOOL_MAP = {"put": "shelf_put", "get": "shelf_get"}
PROFILE = {
    "conflict": "Card version conflict",
    "notFound": "Card missing",
    "stores": [{
        "write": TOOL_MAP["put"],
        "read": TOOL_MAP["get"],
        "payload": "card",
        "recordId": "card_key",
        "responses": {
            "receipt": {"saved_key": "$record.card_key"},
            "present": {"card": "$record"},
        },
    }],
}
LOOKUP = {"project_id": PROJECT, "card_key": KNOWLEDGE_ID}


@pytest.fixture
def shelf(tmp_path):
    tools = [{"name": name, "inputSchema": {"type": "object"}} for name in TOOL_MAP.values()]
    with mcp_fake_server(bearer=BEARER, tools=tools, profile=PROFILE) as server:
        base_url = f"http://{server.host}:{server.port}"
        taxonomy = {
            "version": 1,
            "id_prefix": "fixture",
            "categories": [{"key": "DECISION", "folder": "adr", "min_evidence": "observation",
                            "routing": {BACKEND_ID: True}}],
            "backends": {BACKEND_ID: {"type": BACKEND_TYPE, "enabled": True, "config": {
                "base_url": base_url,
                "bearer": BEARER,
                "project_id": PROJECT,
                "router": {"intents": {INTENT: True}},
                "read": {"enabled": True, "timeout_ms": 3000},
            }}},
        }
        policy = tmp_path / ".claude/knowledge-services/taxonomy.json"
        policy.parent.mkdir(parents=True)
        policy.write_text(json.dumps(taxonomy), encoding="utf-8")

        spec = importlib.util.spec_from_file_location("mcp_shelf_probe", SHARED / "mcp-client.py")
        mcp = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mcp)
        yield server, mcp.McpClient(base_url, bearer=BEARER)


def _cli(script, root, *args):
    return subprocess.run(
        [sys.executable, str(script), "--root", str(root), "--backends-dir", str(BACKENDS_DIR),
         "--json", *args],
        stdin=subprocess.DEVNULL, capture_output=True, encoding="utf-8", timeout=20,
    )


def _structured_reply(outcome):
    reply = outcome.get("result", {}).get("structuredContent")
    assert isinstance(reply, dict), outcome
    return reply


def test_publica_con_el_mapa_del_fixture(tmp_path, shelf):
    _, client = shelf
    approved = tmp_path / APPROVED_PATH
    approved.parent.mkdir(parents=True)
    approved.write_text(
        f"---\nid: {KNOWLEDGE_ID}\nversion: 1\ncategory: DECISION\n"
        f"estado: aprobado\nevidencia: observation\nfuentes: [fixture]\n"
        f"---\n\n{MARKDOWN}\n",
        encoding="utf-8",
    )

    sync = _cli(HERE / "knowledge-sync.py", tmp_path, "--backend", BACKEND_ID)

    assert sync.returncode == 0, sync.stderr
    assert json.loads(sync.stdout)["entradas"] == 1
    card = _structured_reply(client.call_tool(TOOL_MAP["get"], LOOKUP))["card"]
    assert card["card_key"] == KNOWLEDGE_ID
    assert card["version"] == 1
    assert MARKDOWN in card["markdown"]


def test_lee_con_el_mapa_del_fixture(tmp_path, shelf):
    server, client = shelf
    # Sembrar por MCP aísla la lectura del resultado de la prueba de publicación.
    card = {"card_key": KNOWLEDGE_ID, "version": 1, "markdown": MARKDOWN,
            "source_path": APPROVED_PATH, "status": "aprobado", "proof": "observation"}
    receipt = client.call_tool(TOOL_MAP["put"], {"project_id": PROJECT, "card": card}, write=True)
    assert _structured_reply(receipt) == {"saved_key": KNOWLEDGE_ID}
    assert _structured_reply(client.call_tool(TOOL_MAP["get"], LOOKUP)) == {
        "card": {**card, "project_id": PROJECT},
    }
    requests_before_cli = len(server.requests)

    find = _cli(SHARED / "knowledge-find.py", tmp_path, "--intent", INTENT, KNOWLEDGE_ID)

    assert find.returncode == 0, find.stderr
    data = json.loads(find.stdout)
    assert data["router"]["origen"] == "backend", data["router"]["motivo"]
    assert data["router"]["backend"] == BACKEND_ID
    assert [(hit["id"], hit["ruta"], hit["evidencia"]) for hit in data["aciertos"]] == [
        (KNOWLEDGE_ID, APPROVED_PATH, "observation"),
    ]
    messages = [json.loads(request.body) for request in server.requests[requests_before_cli:]]
    lookups = [message["params"]["arguments"] for message in messages
               if message["method"] == "tools/call" and message["params"]["name"] == TOOL_MAP["get"]]
    assert LOOKUP in lookups
