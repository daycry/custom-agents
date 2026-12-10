"""Remedios del adaptador para /doctor, con respuestas MCP simuladas en memoria."""

import json
import socket

import pytest

from test_kairos_salud import PROJECT, READ, TOOLS, WRITE, adapter_module, capacities, config


@pytest.fixture
def sondear(adapter_module, config, monkeypatch):
    mcp, _ = adapter_module._recursos_mcp()
    monkeypatch.setattr(adapter_module, "_acl_windows_privada", lambda ruta: True)
    intentos = []

    def bloquear_red(*args, **kwargs):
        intentos.append(args)
        raise AssertionError("La prueba intentó usar un socket real")

    monkeypatch.setattr(socket, "getaddrinfo", bloquear_red)
    monkeypatch.setattr(socket.socket, "connect", bloquear_red)
    monkeypatch.setattr(socket.socket, "connect_ex", bloquear_red)
    monkeypatch.setattr(socket.socket, "sendto", bloquear_red)

    def ejecutar(*, http_status=None, deprecation_at=None, tool_error=None,
                 capture_mode="full", capture_allowed=True):
        peticiones = []
        tools = [{"name": nombre, "inputSchema": {"properties": {"project_id": {"type": "string"}}}}
                 for nombre in TOOLS]

        def responder(url, *, method, body, headers, write, **kwargs):
            solicitud = json.loads(body)
            operacion = solicitud.get("params", {}).get("name", solicitud["method"])
            clave = headers["Authorization"]
            assert method == "POST" and not write
            assert clave in (READ, WRITE)
            peticiones.append((clave, operacion))
            if clave == READ and operacion == "initialize" and http_status is not None:
                return {"status": http_status, "headers": {}, "body": b"<html>Error HTTP</html>"}

            cabeceras = {"Deprecation": "true"} if clave == READ and operacion == deprecation_at else {}
            if operacion == "notifications/initialized":
                return {"status": 202, "headers": cabeceras, "body": b""}

            respuestas = {
                "initialize": {"protocolVersion": "2025-03-26"},
                "tools/list": {"tools": tools},
                "capture_policy": {"structuredContent": {"project_id": PROJECT,
                                                           "capture_mode": capture_mode if clave == WRITE else "full",
                                                           "capture_allowed": clave == WRITE and capture_allowed}},
                "document_manifest": {"structuredContent": {"items": [], "has_more": False}},
            }
            if clave == READ and operacion == "capture_policy" and tool_error:
                resultado = {"isError": True, "content": [{"type": "text", "text":
                    f"Error executing tool capture_policy: {tool_error}"}]}
            else:
                resultado = respuestas[operacion]
            payload = {"jsonrpc": "2.0", "id": solicitud["id"], "result": resultado}
            return {"status": 200, "headers": cabeceras, "body": json.dumps(payload).encode("utf-8")}

        monkeypatch.setattr(mcp, "http_request", responder)
        informe = adapter_module.health({**config, "base_url": "http://127.0.0.1:1"})
        assert not intentos
        return capacities(informe), peticiones

    return ejecutar


@pytest.mark.parametrize("modo,permitida,fragmentos", [
    pytest.param("off", False, ("captura", "apagada", "admin", "kairos"), id="captura-apagada"),
    pytest.param("full", False, ("clave de escritura", "usuario", "proyecto", "falta", "write"),
                 id="falta-write"),
])
def test_ca12_captura_distingue_politica_y_permiso(sondear, modo, permitida, fragmentos):
    filas, peticiones = sondear(capture_mode=modo, capture_allowed=permitida)
    assert (WRITE, "capture_policy") in peticiones
    captura = filas["captura"]
    assert captura["estado"] == "degradado"
    mensaje = f"{captura['detalle']} {captura['remedio']}".casefold()
    assert all(fragmento in mensaje for fragmento in fragmentos), captura


def test_publicacion_explica_que_los_permisos_no_son_verificables_sin_publicar(sondear):
    filas, _ = sondear()
    fila = filas["publicación"]
    mensaje = f"{fila['detalle']} {fila['remedio']}".casefold()
    assert "no verificable sin publicar" in mensaje, fila


@pytest.mark.parametrize("http_status", [421, 403])
def test_ca27_http_host_u_origen_da_el_remedio_del_despliegue(sondear, http_status):
    filas, _ = sondear(http_status=http_status)
    fila = filas["lectura"]
    assert fila["estado"] == "degradado"
    remedio = (fila["remedio"] or "").casefold()
    for fragmento in ("origen exacto", "memory_allowed_origins", "kairos_allowed_origins",
                      "recrea", "mcp", "proxy", "host original"):
        assert fragmento in remedio, fila


@pytest.mark.parametrize("operacion", ["initialize", "notifications/initialized", "tools/list", "capture_policy"])
def test_ca27_deprecation_avisa_de_base_url_heredada(sondear, operacion):
    filas, peticiones = sondear(deprecation_at=operacion)
    assert (READ, operacion) in peticiones
    fila = filas["lectura"]
    assert fila["estado"] == "degradado", fila
    remedio = (fila["remedio"] or "").casefold()
    assert all(fragmento in remedio for fragmento in ("base_url", "/mcp/", "kairos-mcp")), fila


def test_http_401_da_un_remedio_unico_y_no_reintenta_la_clave(sondear):
    filas, peticiones = sondear(http_status=401)
    assert [operacion for clave, operacion in peticiones if clave == READ] == ["initialize"]
    fila = filas["lectura"]
    assert fila["estado"] == "degradado"
    assert fila["remedio"] == "clave caducada, revocada o rotada: crea o rota la clave y actualiza el fichero"


def test_http_404_da_el_remedio_de_base_url(sondear):
    filas, _ = sondear(http_status=404)
    fila = filas["lectura"]
    assert fila["estado"] == "degradado"
    assert "`base_url` incorrecta" in (fila["remedio"] or ""), fila


@pytest.mark.parametrize("error,fragmentos", [
    pytest.param("Resource not found", ("no visible", "no existe", "propietario", "perdió el acceso", "project_ids"),
                 id="proyecto-no-visible"),
    pytest.param("Operation not permitted", ("intersección", "scopes", "propietario", "falta", "read"),
                 id="permiso-efectivo"),
])
def test_d02_error_de_herramienta_da_el_remedio_de_permisos(sondear, error, fragmentos):
    filas, peticiones = sondear(tool_error=error)
    assert (READ, "capture_policy") in peticiones
    fila = filas["lectura"]
    assert fila["estado"] == "degradado"
    remedio = (fila["remedio"] or "").casefold()
    assert all(fragmento in remedio for fragmento in fragmentos), fila
