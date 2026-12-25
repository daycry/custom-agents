"""Clasificación genérica de errores HTTP del cliente MCP: credencial, permiso, proxy, límite y rechazo.

Las respuestas salen de las fixtures de contrato de Kairos (v0.7.0, commit 6227b5a) y de variantes con la
credencial repetida en el cuerpo. Ningún texto del servidor llega al resultado.
"""

import json
from pathlib import Path

import pytest

from test_mcp_client import (  # noqa: F401
    BEARER, ROOT, TOOL, TOOL_RESULT, Clock, client_for, local_network, mcp_client, mcp_server, requests_for,
)

FIXTURES = ROOT / "skills/knowledge-services/scripts/fixtures/kairos_contract"
TOOLS = [{"name": TOOL, "inputSchema": {"type": "object"}}]


def accion(nombre):
    respuesta = json.loads((FIXTURES / f"{nombre}.json").read_text(encoding="utf-8"))["respuesta"]
    cuerpo = respuesta.get("cuerpo_texto")
    if cuerpo is None:
        cuerpo = json.dumps(respuesta["cuerpo"])
    return {"status": respuesta["status"], "headers": respuesta["headers"], "body": cuerpo}


def llamar(mcp_client, mcp_server, action, *, write=False, extra=()):
    with mcp_server(tools=TOOLS, script={TOOL: [action, *extra]}) as server:
        client = client_for(mcp_client, server)
        outcome = client.call_tool(TOOL, {}, write=write)
        return outcome, server, client


def test_un_401_y_un_403_forbidden_son_causas_distintas_y_ninguno_se_reintenta(mcp_client, mcp_server):
    no_autorizado, s1, _ = llamar(mcp_client, mcp_server, accion("error_401_unauthorized"))
    prohibido, s2, _ = llamar(mcp_client, mcp_server, accion("error_403_forbidden"))

    assert no_autorizado["status"] == "credencial_rechazada" and no_autorizado["error_code"] == "unauthorized"
    assert prohibido["status"] == "configuracion" and prohibido["cause"] == "sin_permiso"
    assert prohibido["error_code"] == "forbidden"
    assert "cause" not in no_autorizado
    assert len(requests_for(s1, "tools/call")) == 1 and len(requests_for(s2, "tools/call")) == 1
    assert prohibido.get("retry_after") is None


@pytest.mark.parametrize("nombre", ["error_403_cloudflare_1010_json", "error_403_cloudflare_1010_texto"])
def test_un_403_de_cloudflare_se_explica_como_bloqueo_del_proxy_con_su_codigo(mcp_client, mcp_server, nombre):
    resultado, servidor, _ = llamar(mcp_client, mcp_server, accion(nombre))

    assert resultado["status"] == "configuracion"
    assert resultado["cause"] == "bloqueado_por_proxy" and resultado["proxy_code"] == 1010
    assert "Cloudflare 1010" in resultado["remedy"]
    assert "MEMORY_ALLOWED_ORIGINS" not in repr(resultado)
    assert resultado["cause"] != "sin_permiso"
    assert len(requests_for(servidor, "tools/call")) == 1


def test_un_403_sin_cuerpo_reconocible_conserva_su_clase_de_configuracion(mcp_client, mcp_server):
    resultado, _, _ = llamar(mcp_client, mcp_server, {"status": 403, "body": b"<html>Forbidden</html>"})

    assert resultado["status"] == "configuracion"
    assert "cause" not in resultado and "proxy_code" not in resultado


@pytest.mark.parametrize("nombre,codigo,espera", [
    ("error_429_rate_limited", "rate_limited", 30),
    ("error_429_quota_exceeded", "quota_exceeded", 3600),
    ("error_429_too_many_streams", "too_many_streams", 5),
])
def test_un_429_es_transitorio_respeta_retry_after_y_no_envia_antes_de_tiempo(
        mcp_client, mcp_server, nombre, codigo, espera):
    reloj = Clock()
    with mcp_server(tools=TOOLS, script={TOOL: [accion(nombre), {"result": TOOL_RESULT}]}) as server:
        client = client_for(mcp_client, server, clock=reloj)
        primero = client.call_tool(TOOL, {}, write=True)
        inmediato = client.call_tool(TOOL, {}, write=True)
        reloj.advance(espera)
        despues = client.call_tool(TOOL, {}, write=True)

    assert primero["status"] == "transitorio" and primero["retry_after"] == espera
    assert primero["error_code"] == codigo
    assert inmediato["error"] == "retry_pending" and inmediato["retry_after"] == espera
    assert despues["result"]["structuredContent"] == TOOL_RESULT
    assert len(requests_for(server, "tools/call")) == 2, "no debe enviar mientras dura la espera"


@pytest.mark.parametrize("codigo", [500, 501, 502, 503, 504])
def test_un_5xx_se_reintenta_al_leer_y_queda_incierto_tras_escribir(mcp_client, mcp_server, codigo):
    lectura, _, _ = llamar(mcp_client, mcp_server, {"status": codigo, "body": b""})
    escritura, _, _ = llamar(mcp_client, mcp_server, {"status": codigo, "body": b""}, write=True)

    assert lectura["status"] == "transitorio"
    assert escritura["status"] == "incierto"


def test_un_500_con_el_sobre_de_error_conserva_su_codigo_sin_el_mensaje(mcp_client, mcp_server):
    resultado, _, _ = llamar(mcp_client, mcp_server, accion("error_500_interno"), write=True)

    assert resultado["status"] == "incierto" and resultado["error_code"] == "internal_error"
    assert "mensaje ficticio" not in repr(resultado)


@pytest.mark.parametrize("write", [True])
def test_un_422_con_un_codigo_desconocido_es_un_rechazo_permanente_que_no_se_reencola(
        mcp_client, mcp_server, write):
    resultado, servidor, _ = llamar(
        mcp_client, mcp_server, accion("error_422_codigo_desconocido"), write=write,
        extra=[{"result": TOOL_RESULT}])

    assert resultado["status"] == "permanente" and resultado["cause"] == "rechazo_permanente"
    assert resultado["error_code"] == "codigo_desconocido_ficticio"
    assert resultado.get("retry_after") is None
    assert len(requests_for(servidor, "tools/call")) == 1


def test_un_422_sin_sobre_tambien_es_permanente(mcp_client, mcp_server):
    resultado, _, _ = llamar(mcp_client, mcp_server, {"status": 422, "body": b"<html>x</html>"}, write=True)

    assert resultado["status"] == "permanente" and "error_code" not in resultado


@pytest.mark.parametrize("estado,cabeceras", [
    (401, {}), (403, {}), (403, {"Server": "cloudflare"}), (422, {}), (429, {"Retry-After": "7"}), (500, {}),
])
def test_ninguna_clase_de_error_devuelve_la_credencial_ni_el_texto_del_servidor(
        mcp_client, mcp_server, estado, cabeceras):
    cuerpo = {"error": {"code": "forbidden", "message": f"texto-libre-del-servidor {BEARER}"}, "detalle": BEARER}
    for write in (False, True):
        resultado, _, _ = llamar(mcp_client, mcp_server, {"status": estado, "headers": cabeceras,
                                                          "body": json.dumps(cuerpo)}, write=write)
        assert BEARER not in repr(resultado)
        assert "texto-libre-del-servidor" not in repr(resultado)


def test_un_codigo_de_error_con_la_credencial_dentro_no_se_copia_al_resultado(mcp_client, mcp_server):
    cuerpo = {"error": {"code": f"forbidden_{BEARER}", "message": "m"}}
    resultado, _, _ = llamar(mcp_client, mcp_server, {"status": 403, "body": json.dumps(cuerpo)})

    assert BEARER not in repr(resultado) and "error_code" not in resultado


def test_un_codigo_de_error_enorme_o_con_caracteres_raros_se_descarta(mcp_client, mcp_server):
    for codigo in ("x" * 200, "con espacios", "<script>"):
        cuerpo = {"error": {"code": codigo, "message": "m"}}
        resultado, _, _ = llamar(mcp_client, mcp_server, {"status": 422, "body": json.dumps(cuerpo)})
        assert "error_code" not in resultado


def test_una_redireccion_a_otro_host_se_rechaza_sin_enviar_nada_alli(mcp_client, mcp_server):
    with mcp_server(tools=TOOLS) as destino:
        with mcp_server(tools=TOOLS, script={TOOL: [{"status": 307, "headers": {
                "Location": f"http://127.0.0.1:{destino.port}/mcp/"}}]}) as origen:
            resultado = client_for(mcp_client, origen).call_tool(TOOL, {}, write=True)
        recibidas = len(destino.requests)

    assert resultado["error"] == "redirect" and resultado["status"] == "configuracion"
    assert recibidas == 0


def test_el_cliente_solo_envia_al_host_del_resource_en_todas_sus_llamadas(mcp_client, mcp_server, monkeypatch):
    destinos = []
    real = mcp_client.http_request

    def espia(url, **kwargs):
        destinos.append(url)
        return real(url, **kwargs)

    monkeypatch.setattr(mcp_client, "http_request", espia)
    with mcp_server(tools=TOOLS, script={TOOL: [{"result": TOOL_RESULT}]}) as server:
        client = client_for(mcp_client, server)
        client.initialize()
        client.list_tools()
        client.call_tool(TOOL, {"url": "http://otro.example/x"}, write=True)

    assert destinos and set(destinos) == {f"http://127.0.0.1:{server.port}/mcp/"}


def test_un_403_forbidden_del_servidor_detras_de_cloudflare_sigue_siendo_falta_de_permiso(mcp_client, mcp_server):
    cabeceras = {"Server": "cloudflare", "CF-RAY": "8a1b2c3d4e5f-MAD", "Content-Type": "application/json"}
    cuerpo = json.dumps({"error": {"code": "forbidden", "message": "m"}})

    resultado, _, _ = llamar(mcp_client, mcp_server, {"status": 403, "headers": cabeceras, "body": cuerpo})

    assert resultado["cause"] == "sin_permiso" and resultado["error_code"] == "forbidden"
    assert "proxy_code" not in resultado and "proxy" not in resultado.get("remedy", "")


def test_un_403_con_server_cloudflare_pero_sin_cuerpo_reconocible_no_se_declara_bloqueo_del_proxy(
        mcp_client, mcp_server):
    resultado, _, _ = llamar(mcp_client, mcp_server, {
        "status": 403, "headers": {"Server": "cloudflare", "CF-RAY": "x"}, "body": b"<html>Forbidden</html>"})

    assert resultado["status"] == "configuracion" and "cause" not in resultado


def test_un_403_de_cloudflare_con_la_pagina_de_error_se_declara_bloqueo_aunque_falte_su_cabecera(
        mcp_client, mcp_server):
    resultado, _, _ = llamar(mcp_client, mcp_server, {"status": 403, "body": b"<html>error code: 1020</html>"})

    assert resultado["cause"] == "bloqueado_por_proxy" and resultado["proxy_code"] == 1020


def test_un_422_al_leer_conserva_su_clase_anterior_y_solo_al_enviar_un_evento_es_permanente(
        mcp_client, mcp_server):
    lectura, _, _ = llamar(mcp_client, mcp_server, accion("error_422_codigo_desconocido"), write=False)
    escritura, _, _ = llamar(mcp_client, mcp_server, accion("error_422_codigo_desconocido"), write=True)

    assert lectura["status"] == "fallo" and "cause" not in lectura
    assert escritura["status"] == "permanente" and escritura["cause"] == "rechazo_permanente"


@pytest.mark.parametrize("codigo,se_conserva", [
    ("forbidden", True), ("rate_limited", True), ("a" * 40, True),
    ("a" * 41, False), ("hay_digitos_123", False), ("con-guion", False), ("Mayusculas", False),
    ("a" * 64, False), ("0123456789abcdef" * 4, False), ("", False),
])
def test_el_codigo_de_error_solo_se_copia_con_la_forma_de_un_codigo(mcp_client, mcp_server, codigo, se_conserva):
    cuerpo = json.dumps({"error": {"code": codigo, "message": "m"}})
    resultado, _, _ = llamar(mcp_client, mcp_server, {"status": 422, "body": cuerpo}, write=True)

    assert ("error_code" in resultado) is se_conserva
    assert resultado.get("error_code", codigo) == codigo


def test_un_codigo_de_error_nunca_contiene_un_fragmento_de_la_credencial(mcp_client, mcp_server):
    fragmento = "bearer"  # BEARER = test-mcp-bearer-672914
    assert fragmento in BEARER
    cuerpo = json.dumps({"error": {"code": f"rechazo_{fragmento}_x", "message": "m"}})
    resultado, _, _ = llamar(mcp_client, mcp_server, {"status": 422, "body": cuerpo}, write=True)

    assert "error_code" not in resultado and fragmento not in repr(resultado)


CABECERAS_CLOUDFLARE = {"Server": "cloudflare", "CF-RAY": "8a1b2c3d4e5f-MAD"}


def test_la_clasificacion_directa_de_un_403_forbidden_con_cabeceras_de_cloudflare_es_falta_de_permiso(mcp_client):
    cuerpo = json.dumps({"error": {"code": "forbidden", "message": "m"}}).encode()

    resultado = mcp_client._http_failure(403, CABECERAS_CLOUDFLARE, write=False, body=cuerpo)

    assert resultado["cause"] == "sin_permiso" and "proxy_code" not in resultado
    assert "proxy" not in resultado.get("remedy", "")


@pytest.mark.parametrize("cuerpo", [b"<html>Forbidden</html>", b"", b'{"otro": 1}'])
def test_la_clasificacion_directa_con_server_cloudflare_y_sin_cuerpo_reconocible_no_declara_bloqueo(
        mcp_client, cuerpo):
    resultado = mcp_client._http_failure(403, CABECERAS_CLOUDFLARE, write=False, body=cuerpo)

    assert "cause" not in resultado and "proxy_code" not in resultado


@pytest.mark.parametrize("cuerpo", [b'{"error_code": 1010}', b"error code: 1020", b"<html>... error code: 1015 ...</html>"])
def test_la_clasificacion_directa_de_la_pagina_de_error_de_cloudflare_es_bloqueo_del_proxy(mcp_client, cuerpo):
    resultado = mcp_client._http_failure(403, {}, write=False, body=cuerpo)

    assert resultado["cause"] == "bloqueado_por_proxy" and 1000 <= resultado["proxy_code"] < 2000


def test_un_cuerpo_con_el_json_de_error_del_servicio_y_un_error_code_de_cloudflare_es_del_servicio(mcp_client):
    cuerpo = json.dumps({"error": {"code": "forbidden", "message": "m"}, "error_code": 1010}).encode()

    resultado = mcp_client._http_failure(403, CABECERAS_CLOUDFLARE, write=False, body=cuerpo)

    assert resultado["cause"] == "sin_permiso"
