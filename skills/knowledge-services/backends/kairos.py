"""Adaptador Kairos para el contrato de knowledge-services."""

import importlib.util
import json
import os
import re
import stat
from functools import lru_cache
from pathlib import Path
from time import monotonic


_CAPACIDADES = (
    ("lectura", ("capture_policy", "search", "details", "context")),
    ("publicaci\u00f3n", ("publish_document", "document_status")),
    ("revocaci\u00f3n", ("revoke_document",)),
    ("reconciliaci\u00f3n", ("document_manifest", "event_status")),
    ("captura", ("capture_policy", "remember", "event_status")),
)
_PENDIENTE = "Operaci\u00f3n no implementada todav\u00eda"
_MAX_CLAVE_BYTES = 4096


@lru_cache(maxsize=1)
def _recursos_mcp():
    directorio = Path(__file__).resolve().parent
    cliente = directorio.parents[2] / "agent-kits" / "shared" / "mcp-client.py"
    spec = importlib.util.spec_from_file_location("knowledge_services_mcp_client", cliente)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    with (directorio / "kairos_assets" / "errores.json").open(encoding="utf-8") as archivo:
        reglas = json.load(archivo)["rules"]
    return modulo.McpClient, reglas


def _leer_clave(cfg, campo, raiz):
    valor = cfg.get(campo)
    if not isinstance(valor, str) or not valor.strip():
        raise ValueError(f"`{campo}` debe indicar un fichero de clave")
    try:
        ruta = (raiz / Path(valor).expanduser()).resolve(strict=True)
        if ruta.is_relative_to(raiz):
            raise ValueError
        modo = ruta.stat().st_mode
        if not stat.S_ISREG(modo) or (os.name == "posix" and modo & 0o077):
            raise ValueError
        with ruta.open("rb") as archivo:
            datos = archivo.read(_MAX_CLAVE_BYTES + 1)
        clave = datos.strip()
        if len(datos) > _MAX_CLAVE_BYTES or not re.fullmatch(rb"[!-~]+", clave):
            raise ValueError
        return clave.decode("ascii")
    except (OSError, RuntimeError, ValueError):
        raise ValueError(f"`{campo}` debe ser un fichero privado con una clave, fuera del proyecto") from None


def _plazo(cfg):
    timeout = cfg.get("timeout_ms", 5000)
    salud = cfg.get("health", {})
    if not isinstance(salud, dict):
        raise ValueError("`health` debe ser un objeto")
    plazos = (timeout, salud.get("timeout_ms", timeout))
    if any(type(ms) not in (int, float) or not 0 < ms < float("inf") for ms in plazos):
        raise ValueError("`timeout_ms` debe ser un plazo positivo")
    return min(*plazos, 5000) / 1000


def _clientes(cfg, inicio):
    if not isinstance(cfg, dict):
        raise ValueError("La configuraci\u00f3n debe ser un objeto")
    proyecto = cfg.get("project_id")
    if not isinstance(proyecto, str) or not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,63}", proyecto):
        raise ValueError("`project_id` no tiene el formato esperado")
    remota = cfg.get("allow_remote", False)
    if type(remota) is not bool:
        raise ValueError("`allow_remote` debe ser booleano")
    vencimiento = inicio + _plazo(cfg)
    cliente, reglas = _recursos_mcp()
    raiz = Path(cfg.get("_root", ".")).resolve()
    opciones = {"allow_remote": remota, "deadline_at": vencimiento, "error_rules": reglas}
    url = cfg.get("base_url")
    lectura = cliente(url, bearer=_leer_clave(cfg, "read_key_file", raiz), **opciones)
    if not lectura.valid_base_url:
        raise ValueError("`base_url` debe ser una URL HTTP(S) sin credenciales, consulta ni fragmento")
    escritura = None
    if "write_key_file" in cfg:
        escritura = cliente(url, bearer=_leer_clave(cfg, "write_key_file", raiz), **opciones)
    return lectura, escritura


def _herramientas(respuesta):
    herramientas = respuesta.get("result", {}).get("tools")
    if not isinstance(herramientas, list):
        return {}
    return {item["name"]: item for item in herramientas
            if isinstance(item, dict) and isinstance(item.get("name"), str)}


def _fila(nombre, detalle="Sonda de solo lectura correcta", remedio=None):
    return {"nombre": nombre, "estado": "degradado" if remedio else "sano",
            "detalle": detalle, "remedio": remedio}


def _fila_sondeada(nombre, requisitos, herramientas, sonda):
    if "error" in sonda:
        return _fila(nombre, f"Fall\u00f3 la sonda de {nombre} ({sonda['error']})",
                     sonda.get("remedy") or "Comprueba el servicio y el acceso de la clave al proyecto")
    faltan = [herramienta for herramienta in requisitos if herramienta not in herramientas]
    if faltan:
        return _fila(nombre, f"Falta en tools/list: {', '.join(faltan)}", "Revisa las herramientas del servidor MCP")
    if nombre == "reconciliaci\u00f3n":
        esquema = herramientas["event_status"].get("inputSchema")
        propiedades = esquema.get("properties") if isinstance(esquema, dict) else None
        if not isinstance(propiedades, dict) or "project_id" not in propiedades:
            return _fila(nombre, "event_status no anuncia project_id", "Revisa el esquema MCP de event_status")
    if nombre == "captura":
        politica = sonda["result"].get("structuredContent")
        if not isinstance(politica, dict) or type(politica.get("capture_allowed")) is not bool:
            return _fila(nombre, "capture_policy devolvi\u00f3 una pol\u00edtica inv\u00e1lida", "Revisa la respuesta del servidor MCP")
        if politica.get("capture_mode") == "off":
            return _fila(nombre, "La captura del proyecto est\u00e1 apagada", "Pide a un administrador que habilite la captura")
        if not politica["capture_allowed"]:
            return _fila(nombre, "La clave o su propietario no tienen permiso write", "Revisa los permisos de escritura en el proyecto")
    if nombre in {"publicaci\u00f3n", "revocaci\u00f3n"}:
        return _fila(nombre, "Acceso al proyecto confirmado; permisos de publicaci\u00f3n sin comprobar")
    return _fila(nombre)


def health(cfg):
    """Sondea las capacidades con sus propias credenciales y un plazo total."""
    try:
        lectura, escritura = _clientes(cfg, monotonic())
    except (OSError, TypeError, RuntimeError):
        return {"estado": "error", "detalle": "No se pudo cargar la configuraci\u00f3n del adaptador"}
    except ValueError as error:
        return {"estado": "error", "detalle": str(error)}

    args = {"project_id": cfg["project_id"]}
    inicio = lectura.initialize()
    listado = inicio if "error" in inicio else lectura.list_tools()
    herramientas = _herramientas(listado)
    politica_lectura = listado if "error" in listado else lectura.call_tool("capture_policy", args)
    filas = [_fila_sondeada("lectura", _CAPACIDADES[0][1], herramientas, politica_lectura)]
    if escritura is None:
        filas.extend(_fila(nombre, "Sin clave de escritura", "Configura write_key_file")
                     for nombre, _ in _CAPACIDADES[1:])
    else:
        inicio = escritura.initialize()
        politica = inicio if "error" in inicio else escritura.call_tool("capture_policy", args)
        manifiesto = politica
        if "error" not in inicio and politica.get("http_status") != 401:
            manifiesto = escritura.call_tool("document_manifest", {**args, "limit": 1})
        filas.extend(_fila_sondeada(nombre, requisitos, herramientas,
                                    manifiesto if nombre == "reconciliaci\u00f3n" else politica)
                     for nombre, requisitos in _CAPACIDADES[1:])

    sanas = sum(fila["estado"] == "sano" for fila in filas)
    return {"estado": "sano" if sanas == len(filas) else "degradado",
            "detalle": f"{sanas} de {len(filas)} capacidades sanas", "capacidades": filas}


def plan(entries, cfg):
    """No genera operaciones hasta que est\u00e9 implementada la publicaci\u00f3n."""
    return []


def apply(ops, cfg):
    return {"ok": False, "aplicados": [], "estado": "no_implementado", "detalle": _PENDIENTE}


def verify(cfg):
    return {"ok": False, "estado": "no_verificable", "desfase": [], "detalle": _PENDIENTE}


def rebuild(entries, cfg):
    return {"ok": False, "estado": "no_implementado", "detalle": _PENDIENTE}


def revoke(knowledge_id, cfg):
    return {"ok": False, "revocado": False, "estado": "no_implementado", "detalle": _PENDIENTE}
