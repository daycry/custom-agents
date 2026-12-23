import json
import shutil
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent / "fixtures"))
from kairos_mem_doble import crear_doble_cli, error_cli, llamadas as _llamadas  # noqa: E402
from reloj_inspeccion import parar_reloj_de_inspeccion  # noqa: E402
from test_backends_init import binit  # noqa: E402

pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="requiere Node")
CANARIO = "mpo_canario_no_debe_salir_" + "x" * 12
PROYECTO = "mi-proyecto"
OK_BUSQUEDA = {"exit": 0, "stdout": {"content": [{"type": "text", "text": "{}"}],
                                      "structuredContent": {"items": []}, "isError": False}}


def llamadas(registro):
    """Solo las llamadas `call`: la negociación de `version` del arranque no cuenta."""
    return [x for x in _llamadas(registro) if x["argv"][0] != "version"]


@pytest.fixture
def kairos(monkeypatch):
    adaptador = binit.cargar_adaptador("kairos")
    parar_reloj_de_inspeccion(adaptador, monkeypatch)
    return adaptador


@pytest.fixture
def doble(tmp_path, monkeypatch):
    def montar(respuestas):
        _, registro, env = crear_doble_cli(tmp_path / "bin", respuestas)
        for clave, valor in env.items():
            monkeypatch.setenv(clave, valor)
        monkeypatch.setenv("HOME", str(tmp_path / "casa"))
        monkeypatch.setenv("USERPROFILE", str(tmp_path / "casa"))
        return registro
    return montar


def _cfg(tmp_path, **extra):
    return {"project_id": PROYECTO, "_root": str(tmp_path), **extra}


def _cliente(kairos, tmp_path, **extra):
    return kairos._cliente_kairos_mem(_cfg(tmp_path, **extra))


def test_una_lectura_llama_a_call_con_cuerpo_por_stdin_y_los_tres_flags(kairos, doble, tmp_path):
    registro = doble({"call:search": OK_BUSQUEDA})
    respuesta = _cliente(kairos, tmp_path).call_tool("search", {"project_ids": [PROYECTO], "q": "x"})
    assert respuesta["result"]["structuredContent"] == {"items": []}
    (llamada,) = llamadas(registro)
    assert llamada["argv"] == ["call", "search", "--json", "--root", str(tmp_path), "--project", PROYECTO,
                               "--timeout-ms", "5000"]
    assert json.loads(llamada["stdin"]) == {"project_ids": [PROYECTO], "q": "x"}


def test_una_escritura_usa_el_plazo_de_40_segundos(kairos, doble, tmp_path):
    registro = doble({"call:remember": OK_BUSQUEDA})
    _cliente(kairos, tmp_path).call_tool("remember", {"event": {}}, write=True)
    assert llamadas(registro)[0]["argv"][-2:] == ["--timeout-ms", "40000"]


def test_nunca_pide_el_token_ni_usa_el_cliente_mcp_propio(kairos, doble, tmp_path, monkeypatch):
    registro = doble({"*": OK_BUSQUEDA})
    monkeypatch.setattr(kairos, "_recursos_mcp", lambda: pytest.fail("importa mcp-client.py"))
    cliente = _cliente(kairos, tmp_path)
    cliente.call_tool("search", {})
    cliente.call_tool("remember", {}, write=True)
    assert all("token" not in llamada["argv"] for llamada in llamadas(registro))


@pytest.mark.parametrize("salida,codigo,remedio", [
    (2, "not_logged_in", "kairos-mem login"),
    (3, "expired", "kairos-mem login"),
    (6, "insufficient_scope", "kairos-mem login --scope write"),
])
def test_sin_sesion_caducada_o_sin_scope_se_queda_en_la_cola_con_el_remedio(kairos, doble, tmp_path, salida, codigo, remedio):
    doble({"call:remember": error_cli(codigo, salida)})
    respuesta = _cliente(kairos, tmp_path).call_tool("remember", {}, write=True)
    assert respuesta["error"] == codigo and respuesta["status"] == "configuracion"
    fallo = kairos._fallo_documental(respuesta, "remember", escritura=True)
    assert fallo["status"] == "configuracion" and remedio in fallo["causa"]


def test_un_proyecto_distinto_da_exit_4_y_se_explica_sin_enviar(kairos, doble, tmp_path):
    doble({"call:remember": error_cli("resource_mismatch", 4)})
    respuesta = _cliente(kairos, tmp_path).call_tool("remember", {}, write=True)
    fallo = kairos._fallo_documental(respuesta, "remember", escritura=True)
    assert fallo["status"] == "configuracion" and "proyecto" in fallo["causa"].lower()


def test_un_transitorio_se_reintenta_respetando_retry_after(kairos, doble, tmp_path):
    doble({"call:remember": error_cli("transient", 5, http_status=429, retry_after=30)})
    respuesta = _cliente(kairos, tmp_path).call_tool("remember", {}, write=True)
    fallo = kairos._fallo_documental(respuesta, "remember", escritura=True)
    assert fallo["status"] == "transitorio" and fallo["retry_after"] == 30


def test_un_rechazo_permanente_va_a_dead_letter_con_su_motivo(kairos, doble, tmp_path):
    doble({"call:remember": error_cli("rejected", 7, http_status=422, server_code="validation_error")})
    respuesta = _cliente(kairos, tmp_path).call_tool("remember", {}, write=True)
    fallo = kairos._fallo_documental(respuesta, "remember", escritura=True)
    assert fallo["status"] == "permanente" and "422" in fallo["causa"] and "validation_error" in fallo["causa"]


def test_una_escritura_incierta_nunca_se_descarta_y_se_concilia(kairos, doble, tmp_path):
    doble({"call:remember": error_cli("uncertain", 8)})
    respuesta = _cliente(kairos, tmp_path).call_tool("remember", {}, write=True)
    assert kairos._fallo_documental(respuesta, "remember", escritura=True)["status"] == "incierto"


def test_un_plazo_agotado_en_escritura_es_incierto_y_en_lectura_transitorio(kairos, doble, tmp_path, monkeypatch):
    monkeypatch.setattr(kairos.ClienteKairosMem, "holgura_s", 1)
    doble({"call:remember": {**OK_BUSQUEDA, "colgar": True}, "call:search": {**OK_BUSQUEDA, "colgar": True}})
    cliente = _cliente(kairos, tmp_path, timeout_ms=300, write_timeout_ms=300)
    assert kairos._fallo_documental(cliente.call_tool("remember", {}, write=True), "remember", escritura=True)["status"] == "incierto"
    assert kairos._fallo_documental(cliente.call_tool("search", {}), "search")["status"] == "transitorio"


def test_un_error_de_la_herramienta_con_exit_0_conserva_las_reglas_de_estado(kairos, doble, tmp_path):
    doble({"call:remember": {"exit": 0, "stdout": {"content": [{"type": "text",
           "text": "Error executing tool remember: Conflicting event or version"}], "isError": True}}})
    respuesta = _cliente(kairos, tmp_path).call_tool("remember", {}, write=True)
    assert respuesta["error"] == "tool_error" and respuesta["status"] == "permanente"


def test_el_secreto_del_stderr_no_aparece_en_la_respuesta_ni_en_el_error(kairos, doble, tmp_path):
    doble({"call:remember": {**error_cli("transient", 5), "stderr": f"token {CANARIO}"},
           "call:search": {"exit": 64, "stdout": "no json " + CANARIO, "fuera_de_contrato": True}})
    respuesta = _cliente(kairos, tmp_path).call_tool("remember", {}, write=True)
    assert CANARIO not in json.dumps(respuesta)
    respuesta = _cliente(kairos, tmp_path).call_tool("search", {})
    assert respuesta["error"] == "usage" and CANARIO not in json.dumps(respuesta)


def test_el_sobre_en_cola_se_envia_con_call_y_sus_argumentos(kairos, doble, tmp_path):
    registro = doble({"status": {"exit": 0, "stdout": STATUS}, "call:remember": OK_BUSQUEDA})
    mensaje = {"jsonrpc": "2.0", "id": 7, "method": "tools/call",
               "params": {"name": "remember", "arguments": {"project_id": PROYECTO, "event": {"a": 1}}}}
    cliente, huella = kairos._cliente_escritura(_cfg(tmp_path))
    kairos._enviar_sobre(cliente, _cfg(tmp_path), json.dumps(mensaje).encode(), mensaje)
    assert json.loads(llamadas(registro)[-1]["stdin"]) == mensaje["params"]["arguments"]
    assert isinstance(huella, str) and len(huella) == 64


def test_sin_claves_el_cliente_de_escritura_ya_no_pide_ficheros_de_credenciales(kairos, doble, tmp_path):
    doble({"status": {"exit": 0, "stdout": STATUS}})
    cliente, _ = kairos._cliente_escritura(_cfg(tmp_path))
    assert type(cliente).__name__ == "ClienteKairosMem"


STATUS = {"logged_in": True, "resource": "http://127.0.0.1:8080", "project_id": PROYECTO,
          "scopes": ["read", "write"], "expires_at": "2099-01-01T00:00:00Z", "capture": True,
          "kind": "oauth", "permissions": ["read", "write", "publish", "validate"],
          "features": None, "checked_at": "2026-12-16T10:00:00Z"}


def _fila(salud, nombre):
    return next((f for f in salud.get("capacidades", []) if f["nombre"] == nombre), None)


@pytest.mark.parametrize("features,avisa", [
    ({"server_extraction": False, "fact_predicates": 1}, True),
    ({"server_extraction": False, "fact_predicates": 1, "temporal_projection": False}, True),
    ({"server_extraction": False, "fact_predicates": 1, "temporal_projection": True}, False),
    (None, False),
])
def test_doctor_avisa_de_temporal_projection_solo_si_status_lo_declara_ausente(kairos, doble, tmp_path, features, avisa):
    estado = dict(STATUS)
    if features is not None:
        estado["features"] = features
    # Sin la clave no lo permite el contrato (la da en null): se conserva la tolerancia acordada en CA-71.
    doble({"status": {"exit": 0, "stdout": estado, "fuera_de_contrato": "temporal_projection" not in (features or STATUS)},
           "*": OK_BUSQUEDA})
    salud = kairos.health(_cfg(tmp_path))
    fila = _fila(salud, "hechos")
    assert (fila is not None and fila["estado"] == "aviso") is avisa
    assert salud["estado"] == "sano"


def test_doctor_muestra_el_remedio_cuando_status_sale_con_exit_2(kairos, doble, tmp_path):
    doble({"status": error_cli("not_logged_in", 2)})
    salud = kairos.health(_cfg(tmp_path))
    assert salud["estado"] != "sano" and "kairos-mem login" in json.dumps(salud, ensure_ascii=False)


def test_la_configuracion_con_kairos_mem_no_pide_url_ni_ficheros_de_clave(kairos, tmp_path):
    assert kairos.validar_config({"project_id": PROYECTO, "journal": True, "hitos": True}, tmp_path) == []
    assert kairos.validar_config({"project_id": "Mal Id"}, tmp_path) != []
    campos = {c["nombre"]: c for c in kairos.campos_config()}
    assert not campos["base_url"]["requerido"] and not campos["read_key_file"]["requerido"]


def test_un_409_conflict_pasa_por_la_conciliacion_de_conflicto_como_en_la_via_mcp(kairos, doble, tmp_path):
    doble({"call:remember": error_cli("rejected", 7, http_status=409, server_code="conflict")})
    respuesta = _cliente(kairos, tmp_path).call_tool("remember", {}, write=True)
    assert kairos._fallo_documental(respuesta, "remember", escritura=True) == {"status": "incierto", "error_code": "conflict"}


def test_un_retry_after_de_un_dia_o_mas_se_acota_en_lugar_de_descartarse(kairos, doble, tmp_path):
    doble({"call:remember": error_cli("transient", 5, http_status=429, retry_after=90000)})
    respuesta = _cliente(kairos, tmp_path).call_tool("remember", {}, write=True)
    assert respuesta["retry_after"] == 86400


def test_la_salud_sigue_sana_si_no_dio_tiempo_a_inspeccionar_la_cola(kairos, doble, tmp_path, monkeypatch):
    doble({"status": {"exit": 0, "stdout": STATUS}})
    estado = {"pendiente_mas_antiguo_s": None, "marcas_ilegibles": 0, "parcial": True}
    monkeypatch.setattr(kairos._motor_entrega(), "estado", lambda *args, **kwargs: estado)
    salud = kairos.health(_cfg(tmp_path))
    assert salud["estado"] == "sano", salud
    assert _fila(salud, "entrega")["estado"] == "aviso"


def test_la_salud_avisa_si_el_project_id_de_status_no_es_el_configurado(kairos, doble, tmp_path):
    for otro in ("otro-proyecto", None):
        doble({"status": {"exit": 0, "stdout": {**STATUS, "project_id": otro}}})
        salud = kairos.health(_cfg(tmp_path))
        fila = _fila(salud, "proyecto")
        assert fila["estado"] == "degradado" and "kairos-mem setup" in fila["remedio"] and PROYECTO in fila["detalle"]
        assert salud["estado"] != "sano"


def test_temporal_projection_null_es_no_informado_y_no_avisa(kairos, doble, tmp_path):
    doble({"status": {"exit": 0, "stdout": {**STATUS, "features": {"server_extraction": False, "fact_predicates": 1,
                                                                    "temporal_projection": None}}}})
    salud = kairos.health(_cfg(tmp_path))
    assert _fila(salud, "hechos") is None and salud["estado"] == "sano"
