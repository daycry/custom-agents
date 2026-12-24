"""`/doctor` avisa de la caducidad con el `expires_at` de `kairos-mem status`; nunca usa `token`."""

import importlib.util
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from fixtures.kairos_mem_doble import error_cli, llamadas
from test_kairos_config import escribir_clave_privada
from test_kairos_mem_delegacion import STATUS, _cfg, doble, kairos  # noqa: F401

RAIZ = Path(__file__).resolve().parents[3]
AHORA = datetime(2026, 12, 17, 12, 0, tzinfo=timezone.utc)


def _salud(kairos, doble, tmp_path, monkeypatch, caduca_en=None, **estado):
    datos = {**STATUS, **estado, "expires_at": None}
    if caduca_en is not None:
        datos["expires_at"] = (AHORA + caduca_en).strftime("%Y-%m-%dT%H:%M:%SZ")
    registro = doble({"status": {"exit": 0, "stdout": datos}})
    monkeypatch.setattr(kairos, "_ahora", lambda: AHORA)
    return kairos.health(_cfg(tmp_path)), registro


def _fila(salud, nombre):
    return next((f for f in salud["capacidades"] if f["nombre"] == nombre), None)


def test_a_14_dias_o_menos_avisa_y_el_remedio_es_login(kairos, doble, tmp_path, monkeypatch):
    salud, _ = _salud(kairos, doble, tmp_path, monkeypatch, caduca_en=timedelta(days=14))
    fila = _fila(salud, "credencial")
    assert fila["estado"] == "aviso" and "14" in fila["detalle"] and "kairos-mem login" in fila["remedio"]
    assert salud["estado"] == "sano"


def test_a_mas_de_14_dias_no_avisa(kairos, doble, tmp_path, monkeypatch):
    salud, _ = _salud(kairos, doble, tmp_path, monkeypatch, caduca_en=timedelta(days=15))
    assert _fila(salud, "credencial") is None


def test_una_sesion_caducada_segun_el_contrato_es_sin_sesion_con_remedio_de_login(kairos, doble, tmp_path, monkeypatch):
    doble({"status": {"exit": 0, "stdout": {**STATUS, "logged_in": False, "expires_at": None}}})
    monkeypatch.setattr(kairos, "_ahora", lambda: AHORA)
    salud = kairos.health(_cfg(tmp_path))
    fila = _fila(salud, "sesión")
    assert fila["estado"] == "degradado" and "kairos-mem login" in fila["remedio"]
    assert salud["estado"] != "sano" and _fila(salud, "credencial") is None


def test_un_expires_at_vencido_es_un_aviso_degradado_con_remedio_de_login_y_nunca_un_error(kairos, doble, tmp_path, monkeypatch):
    salud, _ = _salud(kairos, doble, tmp_path, monkeypatch, caduca_en=timedelta(hours=-1))
    fila = _fila(salud, "credencial")
    assert fila["estado"] == "degradado" and "kairos-mem login" in fila["remedio"]
    assert all(f["estado"] != "error" for f in salud["capacidades"])


def test_sin_expires_at_no_hay_error_ni_aviso(kairos, doble, tmp_path, monkeypatch):
    salud, _ = _salud(kairos, doble, tmp_path, monkeypatch)
    assert _fila(salud, "credencial") is None and salud["estado"] == "sano"


def test_un_expires_at_ilegible_no_genera_aviso(kairos, doble, tmp_path, monkeypatch):
    registro = doble({"status": {"exit": 0, "stdout": {**STATUS, "expires_at": "mañana"}, "fuera_de_contrato": True}})
    monkeypatch.setattr(kairos, "_ahora", lambda: AHORA)
    assert _fila(kairos.health(_cfg(tmp_path)), "credencial") is None


def test_sin_sesion_o_exit_3_el_remedio_es_login_y_no_hay_aviso_de_caducidad(kairos, doble, tmp_path, monkeypatch):
    salud, _ = _salud(kairos, doble, tmp_path, monkeypatch, caduca_en=timedelta(days=1), logged_in=False)
    assert _fila(salud, "credencial") is None and "kairos-mem login" in json.dumps(salud, ensure_ascii=False)
    doble({"status": error_cli("expired", 3)})
    assert "kairos-mem login" in json.dumps(kairos.health(_cfg(tmp_path)), ensure_ascii=False)


def test_solo_usa_status_y_nunca_token(kairos, doble, tmp_path, monkeypatch):
    _, registro = _salud(kairos, doble, tmp_path, monkeypatch, caduca_en=timedelta(days=3))
    comandos = [llamada["argv"][0] for llamada in llamadas(registro)]
    assert "status" in comandos and "token" not in comandos


def test_el_doctor_nunca_hace_salir_con_error_a_un_backend_externo():
    spec = importlib.util.spec_from_file_location("doctor_caducidad", RAIZ / "agent-kits/shared/doctor.py")
    doctor = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(doctor)
    filas = doctor._lineas_capacidades_backend("integracion", [
        {"nombre": "credencial", "estado": "degradado", "detalle": "caducó", "remedio": "Ejecuta `kairos-mem login`"},
        {"nombre": "credencial2", "estado": "aviso", "detalle": "caduca en 3 días", "remedio": "Ejecuta `kairos-mem login`"}])
    assert [f["estado"] for f in filas] == [doctor.AVISO, doctor.AVISO]


# ---- fichero de clave: un token de CI de Kairos 0.7.0 (`mpo_…`) caduca siempre -----------------------------------------
LECTURA, ESCRITURA = "mp" + "o_" + "L" * 43, "mp" + "o_" + "E" * 43      # inventados


@pytest.fixture
def con_ficheros(tmp_path, monkeypatch):
    """`salud(caducan)`: `health` con dos ficheros de clave y un servidor simulado que responde a `/v1/auth/me` lo que diga `caducan`."""
    spec = importlib.util.spec_from_file_location("kairos_caducidad_ficheros", RAIZ / "skills/knowledge-services/backends/kairos.py")
    adaptador = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(adaptador)
    mcp, _ = adaptador._recursos_mcp()
    monkeypatch.setattr(adaptador, "_ahora", lambda: AHORA)
    proyecto = tmp_path / "proyecto"
    proyecto.mkdir()

    def salud(caducan, *, escritura=ESCRITURA, estado_mcp=200, **cfg):
        consultas = []
        claves = {"read_key_file": LECTURA, "write_key_file": escritura}
        rutas = {campo: str(escribir_clave_privada(tmp_path / f"{campo}.key", clave + "\n")) for campo, clave in claves.items()}

        def responder(url, *, method, headers, body=None, deadline_at=None, **_):
            clave = headers["Authorization"].removeprefix("Bearer ")
            if method == "GET":
                consultas.append((url, clave))
                respuesta = caducan[clave]
                if callable(respuesta):
                    respuesta = respuesta(deadline_at)
                return respuesta if isinstance(respuesta, dict) and "status" in respuesta else {
                    "status": 200, "headers": {}, "body": json.dumps(respuesta).encode()}
            peticion = json.loads(body)
            if estado_mcp != 200:
                return {"status": estado_mcp, "headers": {"WWW-Authenticate": 'Bearer error="invalid_token"'}, "body": b""}
            if peticion["method"] == "notifications/initialized":
                return {"status": 202, "headers": {}, "body": b""}
            resultado = {"initialize": {"protocolVersion": "2025-03-26"}, "tools/list": {"tools": []}}.get(
                peticion["method"], {"structuredContent": {}})
            return {"status": 200, "headers": {}, "body": json.dumps({"jsonrpc": "2.0", "id": peticion["id"], "result": resultado}).encode()}

        monkeypatch.setattr(mcp, "http_request", responder)
        informe = adaptador.health({"_root": str(proyecto), "project_id": "p", "base_url": "http://127.0.0.1:1", **rutas, **cfg})
        return informe, consultas

    salud.adaptador = adaptador
    return salud


def _identidad(caduca_en=None, **clave):
    caduca = None if caduca_en is None else (AHORA + caduca_en).isoformat()
    return {"actor": {"id": "a", "scopes": [], "project_ids": []}, "csrf_token": "",
            "key": {"id": "k", "name": "n", "prefix": "mpo_LLLLLL", "expires_at": caduca, "kind": "ci", "client_name": None, **clave}}


def _credenciales(salud):
    return {f["nombre"]: f for f in salud["capacidades"] if f["nombre"].startswith("credencial")}


def test_un_fichero_con_un_token_mpo_se_acepta_y_su_caducidad_se_avisa_como_la_de_una_sesion(con_ficheros):
    salud, consultas = con_ficheros({LECTURA: _identidad(timedelta(days=14)), ESCRITURA: _identidad(timedelta(days=15))})
    filas = _credenciales(salud)
    assert list(filas) == ["credencial de lectura"]
    fila = filas["credencial de lectura"]
    assert fila["estado"] == "aviso" and "14" in fila["detalle"]
    assert "read_key_file" in fila["remedio"] and "token" in fila["remedio"] and "kairos-mem login" not in fila["remedio"]
    assert consultas == [("http://127.0.0.1:1/v1/auth/me", LECTURA), ("http://127.0.0.1:1/v1/auth/me", ESCRITURA)]
    assert LECTURA not in json.dumps(salud) and ESCRITURA not in json.dumps(salud)


def test_un_token_ya_caducado_degrada_y_nombra_su_fichero(con_ficheros):
    salud, _ = con_ficheros({LECTURA: _identidad(), ESCRITURA: _identidad(timedelta(hours=-1))})
    filas = _credenciales(salud)
    assert list(filas) == ["credencial de escritura"] and filas["credencial de escritura"]["estado"] == "degradado"
    assert "write_key_file" in filas["credencial de escritura"]["remedio"]


def test_el_mismo_token_en_los_dos_ficheros_se_pregunta_y_se_avisa_una_vez(con_ficheros):
    salud, consultas = con_ficheros({LECTURA: _identidad(timedelta(days=3))}, escritura=LECTURA)
    assert len(consultas) == 1 and len(_credenciales(salud)) == 1


@pytest.mark.parametrize("respuesta", [
    {"actor": {}, "csrf_token": ""}, _identidad(), _identidad(expires_at="mañana"), {"key": "x"}, [], {"key": {"expires_at": 7}},
    {"status": 404, "headers": {}, "body": b"no"}, {"status": 200, "headers": {}, "body": b"<html>"},
    {"error": "timeout", "status": "transitorio"},
], ids=["sin-clave", "sin-caducidad", "ilegible", "clave-rara", "lista", "numero", "404", "no-json", "sin-respuesta"])
def test_sin_una_fecha_valida_no_hay_aviso_ni_error(con_ficheros, respuesta):
    salud, _ = con_ficheros({LECTURA: respuesta, ESCRITURA: respuesta})
    assert not _credenciales(salud) and salud["estado"] != "error"


@pytest.mark.parametrize("url,esperada", [("http://127.0.0.1:1/kairos/mcp/", "http://127.0.0.1:1/kairos/v1/auth/me"),
                                          ("http://127.0.0.1:1/otra-ruta", None)])
def test_con_un_endpoint_exacto_solo_se_pregunta_si_acaba_en_mcp(con_ficheros, url, esperada):
    identidad = _identidad(timedelta(days=3))
    _, consultas = con_ficheros({LECTURA: identidad, ESCRITURA: identidad}, base_url=url, base_url_is_endpoint=True)
    assert [c[0] for c in consultas] == ([esperada] * 2 if esperada else [])


def test_una_credencial_rechazada_con_www_authenticate_no_se_pregunta_y_conserva_su_remedio(con_ficheros):
    salud, consultas = con_ficheros({}, estado_mcp=401)
    lectura = next(f for f in salud["capacidades"] if f["nombre"] == "lectura")
    assert not consultas and lectura["estado"] == "degradado" and "actualiza el fichero" in lectura["remedio"]


@pytest.mark.parametrize("escritura", [ESCRITURA, LECTURA], ids=["dos-tokens", "un-token"])
def test_una_consulta_de_caducidad_colgada_no_quita_tiempo_a_la_cola_ni_pasa_de_su_tope(con_ficheros, monkeypatch, escritura):
    adaptador = con_ficheros.adaptador
    inicio = adaptador.monotonic()
    reloj = [inicio]
    monkeypatch.setattr(adaptador, "monotonic", lambda: reloj[0])

    def colgada(deadline_at):
        reloj[0] = deadline_at
        return {"error": "timeout", "status": "transitorio"}
    cola = []
    real = adaptador._fila_entrega
    monkeypatch.setattr(adaptador, "_fila_entrega", lambda cfg, fin: cola.append(fin - reloj[0]) or real(cfg, fin))
    salud, consultas = con_ficheros({LECTURA: colgada, ESCRITURA: colgada}, escritura=escritura)
    assert consultas and cola == [pytest.approx(5.0)], "la cola se mira antes, con el plazo entero"
    assert not any("sin comprobar" in f["detalle"] for f in salud["capacidades"])
    assert reloj[0] - inicio <= adaptador._TOPE_CADUCIDAD_S + 1e-6 and adaptador._TOPE_CADUCIDAD_S <= 1.0


def test_las_guias_y_la_ayuda_piden_lectura_y_escritura_en_write_key_file():
    """`capture_policy`, que se consulta antes de capturar o publicar, necesita `read`: un token de solo escritura no sirve."""
    for ruta, frase in (("docs/guides/migration-5.0.md", "`write_key_file` necesita un token de **Lectura y escritura**, también si solo capturas"),
                        ("docs/en/guides/migration-5.0.md", "`write_key_file` needs a **Read and write** token, even if you only capture"),
                        ("skills/knowledge-services/references/kairos.md", "`write_key_file` necesita un token de **Lectura y escritura**, también si solo capturas")):
        assert frase in " ".join((RAIZ / ruta).read_text(encoding="utf-8").split()), ruta
    spec = importlib.util.spec_from_file_location("kairos_ayuda", RAIZ / "skills/knowledge-services/backends/kairos.py")
    adaptador = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(adaptador)
    ayuda = {c["nombre"]: c["ayuda"] for c in adaptador.campos_config()}
    assert "lectura y escritura" in ayuda["write_key_file"]
