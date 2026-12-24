"""Remedios del adaptador para /doctor, con respuestas MCP simuladas en memoria."""

import importlib.util
import json
import re
import socket
from hashlib import sha256
from pathlib import Path

import pytest

from fixtures.consumidor_falso import ConsumidorFalso, identidad
from fixtures.reloj_inspeccion import parar_reloj_de_inspeccion
from test_delivery import PENDIENTE, motor, outbox, registro, reloj, sembrar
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
                 capture_mode="full", capture_allowed=True, proyectar=capacities, reloj_parado=True):
        peticiones = []
        tools = [{"name": nombre, "inputSchema": {"properties": {"project_id": {"type": "string"}}}}
                 for nombre in TOOLS]

        def responder(url, *, method, headers, body=None, write=False, **kwargs):
            if method == "GET":                 # la caducidad de las claves: la prueba `test_caducidad_credencial_aviso.py`
                assert url.endswith("/v1/auth/me") and not write
                return {"status": 404, "headers": {}, "body": b""}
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

        with monkeypatch.context() as parche:
            parche.setattr(mcp, "http_request", responder)
            if reloj_parado:
                parar_reloj_de_inspeccion(adapter_module, parche)
            informe = adapter_module.health({**config, "base_url": "http://127.0.0.1:1"})
        assert not intentos
        return proyectar(informe), peticiones

    return ejecutar


@pytest.mark.parametrize("modo,permitida,fragmentos", [
    pytest.param("off", False, ("captura", "apagada", "admin", "kairos"), id="captura-apagada"),
    pytest.param("full", False, ("clave de escritura", "usuario", "proyecto", "falta", "write"),
                 id="falta-write"),
])
def test_captura_distingue_politica_y_permiso(sondear, modo, permitida, fragmentos):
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
def test_http_host_u_origen_da_el_remedio_del_despliegue(sondear, http_status):
    filas, _ = sondear(http_status=http_status)
    fila = filas["lectura"]
    assert fila["estado"] == "degradado"
    remedio = (fila["remedio"] or "").casefold()
    for fragmento in ("origen exacto", "memory_allowed_origins", "kairos_allowed_origins",
                      "recrea", "mcp", "proxy", "host original"):
        assert fragmento in remedio, fila


@pytest.mark.parametrize("operacion", ["initialize", "notifications/initialized", "tools/list", "capture_policy"])
def test_deprecation_avisa_de_base_url_heredada(sondear, operacion):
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
    pytest.param('Operation not permitted: this key does not have the "read" permission. Use one that has it',
                 ("intersección", "scopes", "propietario", "falta", "read"), id="permiso-efectivo-kairos-0-7"),
])
def test_error_de_herramienta_da_el_remedio_de_permisos(sondear, error, fragmentos):
    filas, peticiones = sondear(tool_error=error)
    assert (READ, "capture_policy") in peticiones
    fila = filas["lectura"]
    assert fila["estado"] == "degradado"
    remedio = (fila["remedio"] or "").casefold()
    assert all(fragmento in remedio for fragmento in fragmentos), fila


@pytest.mark.parametrize("marca_corrupta", [
    pytest.param(False, id="marca-legible"),
    pytest.param(True, id="fix1-i3-con-marca-corrupta"),
])
def test_doctor_avisa_de_la_entrega_pendiente_antigua(
    sondear, adapter_module, config, motor, outbox, reloj, marca_corrupta,
):
    ruta_doctor = Path(__file__).resolve().parents[3] / "agent-kits" / "shared" / "doctor.py"
    spec = importlib.util.spec_from_file_location("doctor_m8", ruta_doctor)
    doctor = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(doctor)

    cola = adapter_module._cola_documental(Path(config["_root"]), {**config, "base_url": "http://127.0.0.1:1"})
    cuerpo = registro()
    sembrar(outbox, cola, cuerpo, reloj)
    falso = ConsumidorFalso()
    falso.programar("estado", identidad(cuerpo), PENDIENTE)
    huella = sha256(WRITE.removeprefix("Bearer ").encode()).hexdigest()
    motor.drenar(cola, falso, {"huella_credencial": huella, "project_id": PROJECT}, reloj, 1, 5)
    if marca_corrupta:
        sobre = sembrar(outbox, cola, registro("otra-entrega"), reloj)
        (cola / ".delivery" / f"{sobre.stem}.pendiente").write_text("no es un instante", encoding="ascii")

    def filas(informe):
        return doctor._lineas_capacidades_backend("memoria-externa", informe.get("capacidades"))

    def avisos_de_entrega(filas_doctor):
        return [fila for fila in filas_doctor if fila["estado"] == doctor.AVISO
                and "entrega" in fila["que"].casefold()]

    recientes, peticiones_recientes = sondear(proyectar=filas)
    reloj.avanzar(3 * 86400)
    antiguas, peticiones_antiguas = sondear(proyectar=filas)

    assert peticiones_recientes == peticiones_antiguas
    if not marca_corrupta:
        assert avisos_de_entrega(recientes) == []
    avisos = avisos_de_entrega(antiguas)
    assert len(avisos) == 1, antiguas
    fila, = avisos
    assert "pendiente" in fila["detalle"].casefold()
    assert re.search(r"\b(?:3\s*d(?:ías?)?|72\s*h(?:oras?)?|259200\s*s)\b", fila["detalle"], re.I)
    assert "el worker de kairos puede estar parado" in fila["arreglo"].casefold()


def test_health_limita_la_inspeccion_al_tiempo_restante(
    sondear, adapter_module, config, outbox, reloj, monkeypatch,
):
    cola = adapter_module._cola_episodica(Path(config["_root"]), {**config, "base_url": "http://127.0.0.1:1"})
    marcas = cola / ".delivery"
    marcas.mkdir(parents=True)
    for i in range(4):
        sobre = sembrar(outbox, cola, registro(f"pendiente-{i}"), reloj)
        (marcas / f"{sobre.stem}.pendiente").write_text(str(reloj.time() - 90_000), encoding="ascii")

    mcp, _ = adapter_module._recursos_mcp()
    entrega = adapter_module._motor_entrega()
    llamar = mcp.McpClient.call_tool
    leer_marca = entrega._IO.read
    lecturas = []

    def llamada_con_coste(cliente, nombre, argumentos, **kwargs):
        respuesta = llamar(cliente, nombre, argumentos, **kwargs)
        if nombre == "document_manifest":
            reloj.avanzar(0.75)
        return respuesta

    def lectura_con_coste(ruta, *args, **kwargs):
        lecturas.append(ruta)
        reloj.avanzar(0.125)
        return leer_marca(ruta, *args, **kwargs)

    monkeypatch.setitem(config, "timeout_ms", 1000)
    monkeypatch.setattr(adapter_module, "monotonic", reloj.monotonic)
    monkeypatch.setattr(mcp, "monotonic", reloj.monotonic)
    monkeypatch.setattr(entrega.time, "monotonic", reloj.monotonic)
    monkeypatch.setattr(mcp.McpClient, "call_tool", llamada_con_coste)
    monkeypatch.setattr(entrega._IO, "read", lectura_con_coste)

    _, peticiones = sondear(proyectar=lambda informe: informe["capacidades"], reloj_parado=False)

    assert (WRITE, "document_manifest") in peticiones
    assert len(lecturas) <= 2 and reloj.monotonic() <= 1.0, (len(lecturas), reloj.monotonic())


def test_health_informa_de_la_entrega_si_las_sondas_agotan_el_plazo(
    sondear, adapter_module, config, reloj, monkeypatch,
):
    cola = adapter_module._cola_episodica(Path(config["_root"]), {**config, "base_url": "http://127.0.0.1:1"})
    entrega = adapter_module._motor_entrega()
    cuerpo = registro()
    entrega.encolar(cola, identidad(cuerpo), cuerpo)
    falso = ConsumidorFalso()
    falso.programar("estado", identidad(cuerpo), PENDIENTE)
    entrega.drenar(cola, falso, {"huella_credencial": "de-prueba", "project_id": PROJECT}, reloj, 1, 5)
    reloj.avanzar(3 * 86400)

    mcp, _ = adapter_module._recursos_mcp()
    llamar = mcp.McpClient.call_tool

    def llamada_que_agota_su_plazo(cliente, nombre, argumentos, **kwargs):
        respuesta = llamar(cliente, nombre, argumentos, **kwargs)
        if nombre == "document_manifest":
            reloj.avanzar(max(0, cliente._deadline_at - reloj.monotonic()))
        return respuesta

    monkeypatch.setitem(config, "timeout_ms", 1000)
    monkeypatch.setattr(adapter_module, "monotonic", reloj.monotonic)
    monkeypatch.setattr(mcp, "monotonic", reloj.monotonic)
    monkeypatch.setattr(entrega.time, "monotonic", reloj.monotonic)
    monkeypatch.setattr(mcp.McpClient, "call_tool", llamada_que_agota_su_plazo)

    inicio = reloj.monotonic()
    filas, peticiones = sondear(proyectar=lambda informe: informe["capacidades"], reloj_parado=False)

    assert (WRITE, "document_manifest") in peticiones
    assert reloj.monotonic() - inicio <= 1.0
    filas_entrega = [fila for fila in filas if fila["nombre"] == "entrega"]
    assert len(filas_entrega) == 1, [fila["nombre"] for fila in filas]
    fila, = filas_entrega
    assert fila["estado"] != "sano"
    assert re.search(r"pendiente|sin comprobar|no (?:se (?:pudo )?)?comprob\w*", fila["detalle"], re.I)


@pytest.fixture
def inspeccion(adapter_module, config, reloj, monkeypatch):
    """La inspección de la cola usa el reloj falso; `vencer_tras` agota su plazo al terminar la función indicada."""
    motor = adapter_module._motor_entrega()
    inspeccionar = motor.estado
    monkeypatch.setattr(motor, "estado", lambda cola, **kwargs: inspeccionar(cola, reloj, **kwargs))

    def vencer_tras(nombre):
        original = getattr(motor, nombre)

        def con_coste(*args, **kwargs):
            try:
                return original(*args, **kwargs)
            finally:
                reloj.avanzar(1)

        monkeypatch.setattr(motor, nombre, con_coste)

    return motor, vencer_tras


def comprobar_sin_tiempo(fila):
    assert fila["estado"] == "aviso", fila
    assert "no dio tiempo" in fila["detalle"].casefold()
    assert "repite el diagnóstico" in fila["remedio"].casefold()


def test_una_cola_vacia_que_no_dio_tiempo_a_inspeccionar_queda_sin_comprobar(adapter_module, config, inspeccion):
    _, vencer_tras = inspeccion
    assert adapter_module._fila_entrega(config, float("inf")) is None
    vencer_tras("_pendiente_indexado")
    comprobar_sin_tiempo(adapter_module._fila_entrega(config, float("inf")))


def test_sin_plazo_para_empezar_la_inspeccion_la_entrega_queda_sin_comprobar(adapter_module, config):
    comprobar_sin_tiempo(adapter_module._fila_entrega(config, float("-inf")))


@pytest.mark.parametrize("hallazgo", ["pendiente_antigua", "marca_ilegible"])
def test_un_hallazgo_degrada_aunque_la_inspeccion_quede_a_medias(
    adapter_module, config, inspeccion, outbox, reloj, hallazgo,
):
    motor, vencer_tras = inspeccion
    cola = adapter_module._cola_episodica(Path(config["_root"]), config)
    cuerpo = registro()
    if hallazgo == "pendiente_antigua":
        motor.encolar(cola, identidad(cuerpo), cuerpo)
        falso = ConsumidorFalso()
        falso.programar("estado", identidad(cuerpo), PENDIENTE)
        motor.drenar(cola, falso, {"huella_credencial": "de-prueba", "project_id": PROJECT}, reloj, 1, 5)
        reloj.avanzar(3 * 86400)
        vencer_tras("_pendiente_indexado")
    else:
        for i in range(2):
            sobre = sembrar(outbox, cola, registro(f"entrega-{i}"), reloj)
            marcas = cola / ".delivery"
            marcas.mkdir(exist_ok=True)
            (marcas / f"{sobre.stem}.pendiente").write_text("no es un instante", encoding="ascii")
        vencer_tras("_leer_marca")
    inspeccionada = motor.estado
    estados = []
    motor.estado = lambda *args, **kwargs: estados.append(inspeccionada(*args, **kwargs)) or estados[-1]
    fila = adapter_module._fila_entrega(config, float("inf"))
    motor.estado = inspeccionada
    assert any(estado["parcial"] for estado in estados)
    assert fila["estado"] == "degradado", fila
    assert ("pendiente desde" if hallazgo == "pendiente_antigua" else "ilegibles") in fila["detalle"]
