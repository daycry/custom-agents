"""User-Agent propio del cliente MCP: sin él, el proxy delante de Kairos bloquea `Python-urllib`."""

import builtins
import json
from pathlib import Path

import pytest

from test_mcp_client import (  # noqa: F401
    ROOT, TOOL, TOOL_RESULT, client_for, local_network, mcp_client, mcp_server, requests_for,
)

MANIFIESTO = json.loads((ROOT / "package.json").read_text(encoding="utf-8"))
ESPERADO = f"custom-agents/{MANIFIESTO['version']}"
TOOLS = [{"name": TOOL, "inputSchema": {"type": "object"}}]


def test_toda_peticion_del_cliente_lleva_el_user_agent_propio_una_sola_vez(mcp_client, mcp_server):
    with mcp_server(tools=TOOLS, script={TOOL: [{"result": TOOL_RESULT}]}) as server:
        client = client_for(mcp_client, server)
        client.initialize()
        client.list_tools()
        client.call_tool(TOOL, {})
        vistas = server.requests

    assert len(vistas) >= 4
    for peticion in vistas:
        assert peticion.headers.get_all("User-Agent") == [ESPERADO]


def test_un_proxy_que_bloquea_python_urllib_deja_pasar_al_cliente(mcp_client, mcp_server):
    with mcp_server(tools=TOOLS, script={TOOL: [{"result": TOOL_RESULT}]}, bloquea_user_agent="Python-urllib") as server:
        client = client_for(mcp_client, server)
        iniciado = client.initialize()
        llamada = client.call_tool(TOOL, {})

    assert iniciado.get("error") is None, iniciado
    assert llamada["result"]["structuredContent"] == TOOL_RESULT


def test_el_servidor_falso_bloquea_de_verdad_al_agente_por_defecto_de_python(mcp_client, mcp_server):
    with mcp_server(tools=TOOLS, bloquea_user_agent="Python-urllib") as server:
        respuesta = mcp_client.http_request(
            f"http://127.0.0.1:{server.port}/mcp/", method="POST", body=b"{}",
            headers={"Authorization": "Bearer fixture-only", "Content-Type": "application/json",
                     "Accept": "application/json, text/event-stream", "User-Agent": "Python-urllib/3.13"})

    assert respuesta["status"] == 403


def test_http_request_sin_user_agent_declarado_envia_el_propio(mcp_client, mcp_server):
    with mcp_server(tools=TOOLS) as server:
        mcp_client.http_request(
            f"http://127.0.0.1:{server.port}/mcp/", method="POST", body=b"{}",
            headers={"Authorization": "Bearer fixture-only", "Content-Type": "application/json",
                     "Accept": "application/json, text/event-stream"})
        vistas = server.requests

    assert [p.headers.get_all("User-Agent") for p in vistas] == [[ESPERADO]]


def test_la_version_del_user_agent_coincide_con_package_json(mcp_client):
    assert mcp_client._user_agent() == ESPERADO


def test_sin_manifiesto_la_version_es_desconocida(mcp_client, tmp_path):
    assert mcp_client._plugin_version(tmp_path) == "desconocida"


def test_un_manifiesto_ilegible_no_rompe_la_importacion(mcp_client, tmp_path):
    (tmp_path / "package.json").write_text("{no es json", encoding="utf-8")
    assert mcp_client._plugin_version(tmp_path) == "desconocida"


def test_sin_package_json_se_usa_el_manifiesto_del_plugin(mcp_client, tmp_path):
    (tmp_path / ".claude-plugin").mkdir()
    (tmp_path / ".claude-plugin" / "plugin.json").write_text('{"version": "9.8.7"}', encoding="utf-8")
    assert mcp_client._plugin_version(tmp_path) == "9.8.7"


def test_tras_la_primera_peticion_enviar_otra_no_abre_ficheros(mcp_client, mcp_server, monkeypatch):
    with mcp_server(tools=TOOLS, script={TOOL: [{"result": TOOL_RESULT}]}) as server:
        client = client_for(mcp_client, server)
        client.initialize()  # la primera petición del proceso resuelve la versión una vez
        abiertos = []
        real = builtins.open

        def espia(archivo, *args, **kwargs):
            abiertos.append(archivo)
            return real(archivo, *args, **kwargs)

        monkeypatch.setattr(builtins, "open", espia)
        monkeypatch.setattr(Path, "read_text", lambda *a, **k: abiertos.append(a) or "")
        client.list_tools()
        client.call_tool(TOOL, {})

    assert abiertos == []
    assert requests_for(server, "tools/call")


def test_importar_el_cliente_no_abre_ficheros(monkeypatch):
    import importlib.util
    abiertos = []
    real = builtins.open

    def espia(archivo, *args, **kwargs):
        abiertos.append(archivo)
        return real(archivo, *args, **kwargs)

    monkeypatch.setattr(builtins, "open", espia)
    monkeypatch.setattr(Path, "read_text", lambda *a, **k: abiertos.append(a) or "")
    spec = importlib.util.spec_from_file_location("mcp_client_import_sin_ficheros", ROOT / "agent-kits/shared/mcp-client.py")
    spec.loader.exec_module(importlib.util.module_from_spec(spec))

    assert abiertos == []
