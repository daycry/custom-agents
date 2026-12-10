"""Adaptador de prueba para el almacén MCP de tarjetas."""

import importlib.util
from pathlib import Path
from time import monotonic


_SHARED = Path(__file__).resolve().parents[5] / "agent-kits" / "shared"
_SPEC = importlib.util.spec_from_file_location("mcp_fixture_client", _SHARED / "mcp-client.py")
_MCP = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(_MCP)

_TOOLS = {"put": "shelf_put", "get": "shelf_get"}


def _client(cfg, *, deadline_at=None):
    return _MCP.McpClient(cfg.get("base_url", ""), bearer=cfg.get("bearer", ""),
                          deadline_at=deadline_at)


def health(cfg):
    result = _client(cfg).list_tools().get("result", {})
    tools = result.get("tools")
    names = {tool.get("name") for tool in tools if isinstance(tool, dict)
             and isinstance(tool.get("name"), str)} if isinstance(tools, list) else set()
    if not set(_TOOLS.values()) <= names:
        return {"estado": "degradado", "detalle": "Herramientas de tarjetas no disponibles"}
    return {"estado": "sano", "detalle": "Herramientas de tarjetas disponibles"}


def plan(entries, cfg):
    cards = []
    for entry in entries:
        markdown = entry["cuerpo"]
        if entry["modo"] == "resumen":
            markdown = entry["resumen"] or markdown.split("\n\n", 1)[0].strip()
        cards.append({"card_key": entry["id"], "version": entry["version"], "markdown": markdown,
                      "source_path": entry["ruta"], "status": "aprobado", "proof": entry["evidencia"]})
    return cards


def _structured(reply):
    content = reply.get("result", {}).get("structuredContent")
    return content if isinstance(content, dict) else {}


def apply(ops, cfg):
    client = _client(cfg)
    for card in ops:
        args = {"project_id": cfg["project_id"], "card": card}
        receipt = _structured(client.call_tool(_TOOLS["put"], args, write=True))
        if receipt.get("saved_key") != card["card_key"]:
            raise RuntimeError("El MCP no confirmó la publicación de la tarjeta")
    return {"aplicadas": len(ops)}


def verify(cfg):
    """El fixture solo puede verificar la disponibilidad de sus herramientas."""
    result = health(cfg)
    ok = result["estado"] == "sano"
    return {"ok": ok, "desfase": [] if ok else [result["detalle"]]}


def rebuild(entries, cfg):
    return apply(plan(entries, cfg), cfg)


def revoke(knowledge_id, cfg):
    """No-op declarado: el almacén de prueba solo admite guardar y consultar."""
    return {"revocado": False}


def puede_leer(cfg):
    read = cfg.get("read")
    enabled = isinstance(read, dict) and read.get("enabled") is True
    return {"puede": enabled, "razon": "" if enabled else "Habilita read.enabled"}


def consultar(cfg, consulta):
    permit = puede_leer(cfg)
    if not permit["puede"]:
        return {"aciertos": [], "descartados": 0, "motivo": permit["razon"]}
    project = cfg.get("project_id")
    card_key = consulta["texto"]
    deadline = monotonic() + cfg["read"].get("timeout_ms", 3000) / 1000
    reply = _client(cfg, deadline_at=deadline).call_tool(
        _TOOLS["get"], {"project_id": project, "card_key": card_key})
    card = _structured(reply).get("card")
    if (not isinstance(card, dict) or card.get("card_key") != card_key
            or card.get("project_id") != project):
        return {"aciertos": [], "descartados": 0, "motivo": "Tarjeta no disponible"}
    hit = {"id": card_key, "ruta": card.get("source_path"), "estado": card.get("status"),
           "evidencia": card.get("proof"), "version": card.get("version"), "untrusted": True}
    return {"aciertos": [hit], "descartados": 0, "motivo": ""}
