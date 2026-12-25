"""Fixtures de contrato de Kairos: forma, procedencia y fase `contratos` del arnés."""

import copy
import json
import os
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

from fixtures.kairos_contract import contrato

DIRECTORIO = Path(__file__).resolve().parent / "fixtures" / "kairos_contract"
RAIZ = Path(__file__).resolve().parents[3]
ARNES = RAIZ / "tests/integration/kairos-it.py"
FIXTURES = sorted(p for p in DIRECTORIO.glob("*.json"))
IDENTIDADES = [p for p in FIXTURES if p.name.startswith("auth_me_")]
ERRORES = [p for p in FIXTURES if p.name.startswith("error_")]


def cargar(ruta):
    return json.loads(ruta.read_text(encoding="utf-8"))


def test_hay_fixtures_de_identidad_y_de_error():
    assert len(IDENTIDADES) >= 3 and len(ERRORES) >= 8


@pytest.mark.parametrize("ruta", FIXTURES, ids=lambda p: p.stem)
def test_cada_fixture_declara_el_commit_de_origen_de_kairos(ruta):
    contrato.validar_origen(cargar(ruta))


@pytest.mark.parametrize("origen", [
    pytest.param(None, id="sin-origen"),
    pytest.param({"commit": "abc1234", "repositorio": "kairos", "procedencia": "x"}, id="otro-commit"),
    pytest.param({"repositorio": "kairos", "procedencia": "x"}, id="sin-commit"),
])
def test_una_fixture_sin_el_commit_acordado_se_rechaza(origen):
    fixture = copy.deepcopy(cargar(IDENTIDADES[0]))
    fixture.pop("origen")
    if origen is not None:
        fixture["origen"] = origen
    with pytest.raises(contrato.ContratoInvalido):
        contrato.validar_origen(fixture)


@pytest.mark.parametrize("ruta", IDENTIDADES, ids=lambda p: p.stem)
def test_las_respuestas_de_identidad_cumplen_el_contrato(ruta):
    respuesta = cargar(ruta)["respuesta"]
    assert respuesta["status"] == 200
    contrato.validar_identidad(respuesta["cuerpo"])


@pytest.mark.parametrize("ruta", ERRORES, ids=lambda p: p.stem)
def test_las_respuestas_de_error_cumplen_el_contrato(ruta):
    respuesta = cargar(ruta)["respuesta"]
    contrato.validar_error(respuesta["status"], respuesta.get("cuerpo"), respuesta["headers"])


def identidad(nombre):
    return copy.deepcopy(cargar(DIRECTORIO / f"{nombre}.json")["respuesta"]["cuerpo"])


def test_hay_identidades_con_y_sin_features_y_de_cada_clase_de_credencial():
    cuerpos = [cargar(p)["respuesta"]["cuerpo"] for p in IDENTIDADES]
    assert {"features" in c["capabilities"] for c in cuerpos} == {True, False}
    claves = [c["key"] for c in cuerpos if "key" in c]
    assert {k.get("kind") for k in claves} == {"oauth", "ci", "legacy", None} and len(claves) < len(cuerpos)
    assert any(k.get("expires_at") for k in claves) and any(not k.get("expires_at") for k in claves)
    assert any(k.get("client_name") for k in claves)


@pytest.mark.parametrize("cambio", [
    pytest.param(lambda c: c.update(extra=1), id="campo-desconocido-en-identity"),
    pytest.param(lambda c: c["key"].update(secreto="x"), id="campo-desconocido-en-key"),
    pytest.param(lambda c: c["capabilities"].update(nueva=True), id="campo-desconocido-en-capabilities"),
    pytest.param(lambda c: c["capabilities"]["actions"].append(7), id="accion-que-no-es-texto"),
    pytest.param(lambda c: c["capabilities"]["features"].update(nueva=1), id="campo-desconocido-en-features"),
    pytest.param(lambda c: c["capabilities"]["projects"]["kairos"].update(nuevo=1), id="campo-desconocido-en-el-proyecto"),
    pytest.param(lambda c: c["capabilities"]["projects"]["kairos"].pop("permissions"), id="proyecto-sin-permisos"),
    pytest.param(lambda c: c["actor"].pop("id"), id="actor-sin-id"),
    pytest.param(lambda c: c.pop("csrf_token"), id="sin-csrf"),
    pytest.param(lambda c: c["key"].pop("prefix"), id="key-sin-prefix"),
    pytest.param(lambda c: c["capabilities"].update(delegate=True), id="delegate-no-es-un-mapa"),
])
def test_la_deriva_del_contrato_de_identidad_se_detecta(cambio):
    cuerpo = identidad("auth_me_token_de_aplicacion")
    cambio(cuerpo)
    with pytest.raises(contrato.ContratoInvalido):
        contrato.validar_identidad(cuerpo)


@pytest.mark.parametrize("campo", ["project_ids", "scopes", "kind", "client_name"])
def test_los_campos_aditivos_de_la_clave_son_opcionales(campo):
    cuerpo = identidad("auth_me_token_de_aplicacion")
    del cuerpo["key"][campo]
    contrato.validar_identidad(cuerpo)


def test_una_clase_de_credencial_y_una_accion_nuevas_se_admiten_porque_kairos_las_declara_abiertas():
    cuerpo = identidad("auth_me_token_de_aplicacion")
    cuerpo["key"]["kind"] = "clase_nueva"
    cuerpo["capabilities"]["actions"].append("accion.nueva")
    contrato.validar_identidad(cuerpo)


@pytest.mark.parametrize("cabeceras", [{}, {"WWW-Authenticate": "Basic realm=x"}], ids=["sin-cabecera", "otro-esquema"])
def test_un_401_sin_www_authenticate_bearer_es_deriva(cabeceras):
    with pytest.raises(contrato.ContratoInvalido):
        contrato.validar_error(401, {"error": {"code": "unauthorized", "message": "m"}, "request_id": "r"}, cabeceras)


@pytest.mark.parametrize("status,codigo", [(401, "forbidden"), (403, "unauthorized"), (429, "conflict"),
                                           (404, "no_encontrado")])
def test_un_codigo_conocido_en_el_estado_equivocado_se_rechaza(status, codigo):
    with pytest.raises(contrato.ContratoInvalido):
        contrato.validar_error(status, {"error": {"code": codigo, "message": "m"}},
                               {"WWW-Authenticate": "Bearer", "Retry-After": "1"})


def test_un_422_con_codigo_desconocido_es_valido_porque_el_conjunto_es_abierto():
    contrato.validar_error(422, {"error": {"code": "cualquiera", "message": "m"}}, {})


def test_el_conjunto_cerrado_de_event_type_es_el_del_contrato():
    assert contrato.EVENT_TYPES == ("note", "summary", "learning", "correction", "session_start",
                                    "session_end", "delete")


def test_las_constantes_del_validador_coinciden_con_el_fichero_congelado():
    congelado = cargar(DIRECTORIO / "contrato_cerrado.json")
    contrato.validar_origen(congelado)
    assert tuple(congelado["event_type"]) == contrato.EVENT_TYPES
    assert {int(k): set(v) for k, v in congelado["codigos_error"].items()} == contrato.CODIGOS
    aditivos = set(congelado["campos_opcionales_aditivos"])
    assert aditivos == contrato.CAMPOS_ADITIVOS
    assert contrato._KEY == {"id", "name", "prefix", "expires_at"} | {c.split(".")[1] for c in aditivos if c.startswith("key.")}
    assert contrato._CAPABILITIES == {"actions", "delegate", "delegate_keys"} | {
        c.split(".")[1] for c in aditivos if c.startswith("capabilities.")}


@pytest.mark.parametrize("cambio", [
    pytest.param(lambda c: c["key"].update(expires_at=None), id="expires_at"),
    pytest.param(lambda c: c.update(key=None), id="key"),
    pytest.param(lambda c: c.update(capabilities=None), id="capabilities"),
    pytest.param(lambda c: c["capabilities"].update(features=None), id="features"),
    pytest.param(lambda c: c["key"].update(project_ids=None, scopes=None), id="project_ids-y-scopes"),
    pytest.param(lambda c: c["key"].update(kind=None, client_name=None), id="kind-y-client_name"),
])
def test_un_opcional_con_null_se_acepta_como_ausente(cambio):
    cuerpo = identidad("auth_me_token_de_aplicacion")
    cambio(cuerpo)
    contrato.validar_identidad(cuerpo)


@pytest.mark.parametrize("cambio", [
    pytest.param(lambda c: c["key"].update(project_ids="x"), id="project_ids-texto"),
    pytest.param(lambda c: c["key"].update(project_ids=[1]), id="project_ids-no-textos"),
    pytest.param(lambda c: c["key"].update(scopes=42), id="scopes-numero"),
    pytest.param(lambda c: c["key"].update(scopes=[None]), id="scopes-con-null"),
    pytest.param(lambda c: c.update(actor=False), id="actor-falso"),
    pytest.param(lambda c: c.update(actor=[]), id="actor-lista"),
    pytest.param(lambda c: c.update(actor=7), id="actor-numero"),
    pytest.param(lambda c: c["key"].update(id=7), id="id-numerico"),
    pytest.param(lambda c: c["key"].update(kind=7), id="kind-numerico"),
    pytest.param(lambda c: c["key"].update(client_name=[]), id="client_name-lista"),
])
def test_un_opcional_con_tipo_equivocado_se_rechaza(cambio):
    cuerpo = identidad("auth_me_token_de_aplicacion")
    cambio(cuerpo)
    with pytest.raises(contrato.ContratoInvalido):
        contrato.validar_identidad(cuerpo)


@pytest.mark.parametrize("cabeceras,cuerpo", [
    pytest.param({}, {"error": {"code": "rate_limited", "message": "m", "retry_after": 3}}, id="solo-retry_after-en-cuerpo"),
    pytest.param({}, {"error": {"code": "quota_exceeded", "message": "m"}}, id="sin-ninguna-espera"),
])
def test_un_429_sin_la_cabecera_retry_after_se_rechaza(cabeceras, cuerpo):
    with pytest.raises(contrato.ContratoInvalido):
        contrato.validar_error(429, cuerpo, cabeceras)


@pytest.mark.parametrize("nombre", ["error_500_interno", "error_403_cloudflare_1010_json",
                                    "error_403_cloudflare_1010_texto", "error_422_codigo_desconocido"])
def test_las_fixtures_con_valores_inventados_los_declaran_ilustrativos(nombre):
    ilustrativo = cargar(DIRECTORIO / f"{nombre}.json").get("ilustrativo")
    assert isinstance(ilustrativo, list) and ilustrativo and all(isinstance(x, str) and x for x in ilustrativo)


# --- fase `contratos` del arnés -------------------------------------------------------

def ejecutar_arnes(entorno_extra=None):
    entorno = {n: os.environ[n] for n in ("PATH", "SystemRoot", "WINDIR", "ComSpec", "PATHEXT") if n in os.environ}
    entorno.update(entorno_extra or {})
    return subprocess.run([sys.executable, str(ARNES), "--fase", "contratos"], cwd=RAIZ, env=entorno,
                          stdin=subprocess.DEVNULL, capture_output=True, encoding="utf-8", timeout=30)


def test_sin_pila_aislada_la_fase_contratos_se_omite_con_motivo():
    resultado = ejecutar_arnes()
    assert resultado.returncode == 0
    assert "OMITIDO" in resultado.stdout and "KAIROS_IT_" in resultado.stdout


def test_sin_pila_aislada_la_fase_contratos_no_resuelve_nombres_ni_conecta(tmp_path):
    guardia = tmp_path / "sitecustomize.py"
    guardia.write_text("import socket\n"
                       "def _no(*a, **k): raise OSError('red prohibida en la fase contratos sin pila')\n"
                       "socket.socket.connect = _no\nsocket.getaddrinfo = _no\n", encoding="utf-8")
    resultado = ejecutar_arnes({"PYTHONPATH": str(tmp_path)})
    assert resultado.returncode == 0 and "OMITIDO" in resultado.stdout


class PilaFalsa(ThreadingHTTPServer):
    def __init__(self, identidad_servida, clave_valida):
        super().__init__(("127.0.0.1", 0), self.Manejador)
        self.identidad_servida, self.clave_valida, self.rutas = identidad_servida, clave_valida, []

    class Manejador(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_GET(self):
            self.server.rutas.append(self.path)
            if self.path == "/v1/auth/me" and self.headers.get("Authorization") == f"Bearer {self.server.clave_valida}":
                estado, cuerpo = 200, self.server.identidad_servida
            else:
                estado, cuerpo = 401, {"error": {"code": "unauthorized", "message": "m"}, "request_id": "r"}
            datos = json.dumps(cuerpo).encode()
            self.send_response(estado)
            self.send_header("Content-Type", "application/json")
            if estado == 401:
                self.send_header("WWW-Authenticate", 'Bearer resource_metadata="https://kairos.example.test/x", error="invalid_token"')
            self.send_header("Content-Length", str(len(datos)))
            self.end_headers()
            self.wfile.write(datos)


def con_pila(identidad_servida):
    clave = "fixture-only-contratos-lectura"
    pila = PilaFalsa(identidad_servida, clave)
    hilo = threading.Thread(target=pila.serve_forever, daemon=True)
    hilo.start()
    entorno = {"KAIROS_IT_URL": f"http://127.0.0.1:{pila.server_port}", "KAIROS_IT_PROJECT": "p",
               "KAIROS_IT_READ_KEY": clave, "KAIROS_IT_WRITE_KEY": "fixture-only-contratos-escritura"}
    try:
        return ejecutar_arnes(entorno), pila, clave
    finally:
        pila.shutdown()
        hilo.join()
        pila.server_close()


def test_la_fase_contratos_acepta_una_pila_que_cumple_las_fixtures():
    resultado, pila, _ = con_pila(identidad("auth_me_token_de_aplicacion"))
    assert resultado.returncode == 0, resultado.stdout
    assert "OK" in resultado.stdout.splitlines()[-1]
    assert "/v1/auth/me" in pila.rutas


def test_la_fase_contratos_detecta_la_deriva_de_la_pila_sin_imprimir_la_clave():
    deriva = identidad("auth_me_token_de_aplicacion")
    deriva["campo_nuevo"] = 1
    resultado, _, clave = con_pila(deriva)
    assert resultado.returncode == 1
    assert "FALLO" in resultado.stdout
    assert clave not in resultado.stdout + resultado.stderr
