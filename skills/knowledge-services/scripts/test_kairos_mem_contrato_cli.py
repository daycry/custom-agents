"""El adaptador y el doble de kairos-mem frente al contrato CLI v1 publicado por kairos-mem."""
import json
import shutil
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent / "fixtures"))
import kairos_mem_contrato as contrato  # noqa: E402
from kairos_mem_doble import crear_doble, crear_doble_cli, error_cli  # noqa: E402
from test_kairos_mem_delegacion import PROYECTO, STATUS, _cfg, _cliente, _fila, doble, kairos, llamadas  # noqa: E402,F401

pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="requiere Node")
EJEMPLOS = contrato.ejemplos()
URL = "https://kairos.example.com"
SIN_ENLACE = EJEMPLOS["status.not-logged-in-no-binding"]["stdout"]
# error, estado y remedio con los que sale cada fallo; `escritura` según la herramienta del ejemplo.
TRADUCCION = {
    "call.ok": None,
    "call.tool-error": ("tool_error", "permanente", None),
    "error.expired": ("expired", "configuracion", "kairos-mem login"),
    "error.insufficient-scope": ("insufficient_scope", "configuracion", "kairos-mem login --scope write"),
    "error.not-logged-in": ("not_logged_in", "configuracion", "kairos-mem login"),
    "error.project-mismatch": ("resource_mismatch", "configuracion", "kairos-mem setup"),
    "error.rejected": ("rejected", "incierto", None),        # 409 conflict: el motor concilia
    "error.transient": ("transient", "transitorio", None),
    "error.uncertain": ("uncertain", "incierto", None),
    "error.usage": ("usage", "configuracion", "KAIROS_MEM_RESOURCE"),
}


def _remedio(salud, nombre):
    return _fila(salud, nombre)["remedio"]


def test_la_copia_del_contrato_es_la_publicada_por_kairos_mem():
    esperados = contrato.cargar("PROCEDENCIA.json")["sha256"]
    assert contrato.huellas(contrato.CARPETA) == esperados


def test_repetir_la_copia_solo_cambia_la_procedencia_y_lo_que_cambie_el_origen(tmp_path):
    clon, destino = tmp_path / "clon", tmp_path / "copia"
    shutil.copytree(contrato.CARPETA, clon / "contracts/cli/v1", ignore=shutil.ignore_patterns("PROCEDENCIA.json"))
    (clon / "contracts/cli/v1/token.schema.json").write_bytes(b"{}\n")
    (clon / "package.json").write_text('{"version": "1.0.1"}', encoding="utf-8")
    contrato.copiar(clon, "a" * 40, "kairos-mem--v1.0.1", destino)
    ficha = json.loads((destino / "PROCEDENCIA.json").read_text(encoding="utf-8"))
    assert (ficha["commit"], ficha["etiqueta"], ficha["version"]) == ("a" * 40, "kairos-mem--v1.0.1", "1.0.1")
    previas = contrato.cargar("PROCEDENCIA.json")["sha256"]
    assert contrato.huellas(destino) == ficha["sha256"]
    assert {nombre for nombre, huella in ficha["sha256"].items() if previas.get(nombre) != huella} == {"token.schema.json"}


@pytest.mark.parametrize("valor,valido", [(True, True), (False, True), (None, True), ("no", False)])
def test_status_puede_decir_si_kairos_mem_capturo_la_sesion(valor, valido):
    estado = {**EJEMPLOS["status.logged-in-capturing"]["stdout"], "session_captured": valor}
    if valido:
        contrato.validar_respuesta("status", 0, estado)
    else:
        with pytest.raises(contrato.FueraDeContrato):
            contrato.validar_respuesta("status", 0, estado)


def test_cada_ejemplo_del_contrato_tiene_su_traduccion_comprobada():
    otros = {nombre for nombre in EJEMPLOS if nombre.split(".")[0] in ("status", "version", "token")}
    assert set(EJEMPLOS) == set(TRADUCCION) | otros


@pytest.mark.parametrize("nombre", sorted(EJEMPLOS))
def test_los_ejemplos_cumplen_su_esquema_y_su_codigo_de_salida(nombre):
    ejemplo = EJEMPLOS[nombre]
    contrato.validar_respuesta(ejemplo["command"][0], ejemplo["exit"], ejemplo["stdout"])


@pytest.mark.parametrize("nombre", sorted(TRADUCCION))
def test_el_adaptador_traduce_cada_respuesta_del_contrato(kairos, doble, tmp_path, nombre):
    ejemplo = EJEMPLOS[nombre]
    herramienta = ejemplo["command"][1]
    doble({f"call:{herramienta}": {"exit": ejemplo["exit"], "stdout": ejemplo["stdout"]}})
    escritura = herramienta == "remember"
    respuesta = _cliente(kairos, tmp_path).call_tool(herramienta, {}, write=escritura)
    if TRADUCCION[nombre] is None:
        assert respuesta["result"] == ejemplo["stdout"]
        return
    error, estado, remedio = TRADUCCION[nombre]
    fallo = kairos._fallo_documental(respuesta, herramienta, escritura=escritura)
    assert (respuesta["error"], fallo["status"]) == (error, estado)
    if remedio:
        assert remedio in fallo["causa"]
    if "retry_after" in ejemplo["stdout"].get("error", {}):
        assert fallo["retry_after"] == ejemplo["stdout"]["error"]["retry_after"]


@pytest.mark.parametrize("orden,salida,stdout", [
    ("status", 0, {campo: valor for campo, valor in SIN_ENLACE.items() if campo != "features"}),
    ("status", 0, {**SIN_ENLACE, "permissions": "read"}),
    ("call:search", 0, {}),
    ("call:search", 5, {"error": "transient"}),
    ("call:search", 7, error_cli("transient", 5)["stdout"]),
    ("version", 0, {"version": "1.0", "contract": "1"}),
])
def test_el_doble_rechaza_una_respuesta_fuera_del_contrato(tmp_path, orden, salida, stdout):
    respuesta = {"exit": salida, "stdout": stdout}
    with pytest.raises(contrato.FueraDeContrato):
        crear_doble_cli(tmp_path / "bin", {orden: respuesta})
    crear_doble_cli(tmp_path / "bin", {orden: {**respuesta, "fuera_de_contrato": True}})


def test_el_doble_sencillo_tambien_cumple_el_contrato(tmp_path):
    with pytest.raises(contrato.FueraDeContrato):
        crear_doble(tmp_path / "bin", salida=5, cuerpo={"error": "transient"})


def test_el_doble_contesta_con_un_error_del_contrato_a_lo_que_no_tiene_preparado(kairos, doble, tmp_path):
    registro = doble({})
    cliente = _cliente(kairos, tmp_path)
    salida, datos = cliente._ejecutar(lambda ms: ["status", "--json"], None, 5000, False)
    contrato.validar_respuesta("status", salida, datos)
    assert salida == 64 and llamadas(registro)


def test_sin_enlace_la_salud_pide_enlazar_antes_de_iniciar_sesion(kairos, doble, tmp_path):
    doble({"status": {"exit": 0, "stdout": SIN_ENLACE}})
    salud = kairos.health(_cfg(tmp_path, base_url=f"{URL}/mcp/", allow_remote=True))
    remedio = _remedio(salud, "proyecto")
    assert "`kairos-mem setup --url <URL de Kairos> --project <proyecto>`" in remedio and URL not in remedio
    assert URL in _fila(salud, "proyecto")["detalle"]
    assert remedio.index("setup") < remedio.index("kairos-mem login")
    assert _fila(salud, "sesión") is None and salud["estado"] == "degradado"


@pytest.mark.parametrize("base_url", [None, "https://kairos.example.com/$(orden)", "https://kairos.example.com/`orden`"])
def test_una_url_que_no_es_literal_no_aparece_en_la_salud(kairos, doble, tmp_path, base_url):
    doble({"status": {"exit": 0, "stdout": SIN_ENLACE}})
    cfg = _cfg(tmp_path) if base_url is None else _cfg(tmp_path, base_url=base_url, allow_remote=True)
    salud = kairos.health(cfg)
    assert "--url <URL de Kairos> --project <proyecto>" in _remedio(salud, "proyecto")
    assert "orden" not in json.dumps(salud["capacidades"])


def test_con_enlace_y_sin_sesion_la_salud_pide_iniciar_sesion(kairos, doble, tmp_path):
    doble({"status": {"exit": 0, "stdout": {**SIN_ENLACE, "resource": URL, "project_id": PROYECTO}}})
    assert "kairos-mem login" in _remedio(kairos.health(_cfg(tmp_path)), "sesión")


def test_la_salud_pide_los_permisos_al_servidor(kairos, doble, tmp_path):
    registro = doble({"status": {"exit": 0, "stdout": STATUS}})
    assert kairos.health(_cfg(tmp_path))["estado"] == "sano"
    assert [llamada["argv"][:3] for llamada in llamadas(registro)] == [["status", "--json", "--root"], ["status", "--json", "--online"]]


def test_permisos_desconocidos_quedan_sin_comprobar_y_no_como_falta_de_acceso(kairos, doble, tmp_path):
    doble({"status": {"exit": 0, "stdout": {**STATUS, "permissions": None, "features": None, "checked_at": None}}})
    salud = kairos.health(_cfg(tmp_path, hitos=True))
    fila = _fila(salud, "lectura")
    assert fila["estado"] == "aviso" and "sin comprobar" in fila["detalle"].lower()
    assert "no cubre" not in json.dumps(salud, ensure_ascii=False) and salud["estado"] == "sano"


def test_un_acceso_que_no_llega_al_proyecto_si_degrada(kairos, doble, tmp_path):
    doble({"status": {"exit": 0, "stdout": {**STATUS, "permissions": []}}})
    assert _fila(kairos.health(_cfg(tmp_path)), "lectura")["estado"] == "degradado"


def test_si_el_servidor_no_responde_la_salud_lo_dice_y_conserva_lo_ultimo_conocido(kairos, doble, tmp_path):
    registro = doble({"status --online": error_cli("transient", 5), "status": {"exit": 0, "stdout": STATUS}})
    salud = kairos.health(_cfg(tmp_path))
    assert _fila(salud, "conexión")["estado"] == "degradado" and salud["estado"] == "degradado"
    assert _fila(salud, "lectura")["estado"] == "sano" and len(llamadas(registro)) == 2


def test_status_no_supera_el_plazo_del_diagnostico(kairos, doble, tmp_path, monkeypatch):
    doble({"status": {"exit": 0, "stdout": STATUS}})
    plazos = []
    lanzar = kairos._lanzar_con_plazo
    monkeypatch.setattr(kairos, "_lanzar_con_plazo", lambda orden, entrada, env, plazo: (
        plazos.append((orden, plazo)), lanzar(orden, entrada, env, 60))[1])
    kairos.health(_cfg(tmp_path, _deadline_at=kairos.time.monotonic() + 30))
    plazos_status = [plazo for orden, plazo in plazos if "status" in orden]
    assert len(plazos_status) == 2 and max(plazos_status) <= 30
    plazos.clear()
    cliente = _cliente(kairos, tmp_path, _deadline_at=kairos.time.monotonic() + 3)
    cliente.status()
    assert plazos[-1][1] <= 3


def test_la_captura_apagada_en_kairos_mem_no_degrada_los_hitos(kairos, doble, tmp_path):
    doble({"status": {"exit": 0, "stdout": {**STATUS, "capture": False}}})
    salud = kairos.health(_cfg(tmp_path, hitos=True))
    assert _fila(salud, "captura")["estado"] == "sano" and salud["estado"] == "sano"


def test_el_comodin_del_doble_solo_contesta_a_call(kairos, doble, tmp_path):
    """Su respuesta se valida como `call`: si la usara `status` saldría una forma que el contrato no permite."""
    doble({"*": {"exit": 0, "stdout": EJEMPLOS["call.ok"]["stdout"]}})
    assert "result" in _cliente(kairos, tmp_path).call_tool("search", {})
    assert _cliente(kairos, tmp_path).status()["error"] == "usage"


def test_un_error_de_uso_nombra_sus_causas(kairos, doble, tmp_path):
    """Que el sobre siga en la cola se prueba drenando de verdad en `test_kairos_mem_instancia_y_remedios.py`."""
    doble({"*": error_cli("usage", 64), "status": error_cli("usage", 64)})
    fallo = kairos._fallo_documental(_cliente(kairos, tmp_path).call_tool("remember", {}, write=True),
                                     "remember", escritura=True)
    salud = json.dumps(kairos.health(_cfg(tmp_path)), ensure_ascii=False)
    lectura = kairos.consultar(_cfg(tmp_path, read={"enabled": True}), {"texto": "x", "limit": 1})
    assert fallo["status"] == "configuracion"
    for texto in (fallo["causa"], salud, lectura["motivo"]):
        assert ".kairos/project.json" in texto and "KAIROS_MEM_TOKEN" in texto and "KAIROS_MEM_RESOURCE" in texto
        assert "del plugin" not in texto


@pytest.mark.parametrize("codigo,limite", [("quota_exceeded", "escritura"), ("rate_limited", "total"),
                                           ("too_many_streams", "total")])
def test_el_limite_del_servidor_conserva_su_codigo_y_bloquea_solo_lo_que_toca(kairos, doble, tmp_path, codigo, limite):
    doble({"call:remember": error_cli("transient", 5, http_status=429, server_code=codigo, retry_after=600)})
    respuesta = _cliente(kairos, tmp_path).call_tool("remember", {}, write=True)
    fallo = kairos._fallo_documental(respuesta, "remember", escritura=True)
    assert respuesta["server_code"] == codigo and fallo["status"] == "transitorio"
    assert kairos._motor_entrega()._limite_credencial(fallo) == (limite, 600)
