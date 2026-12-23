"""Salud, remedios y entregas del adaptador cuando la instancia, el enlace o la llamada no son los esperados.

La configuración viaja en el repositorio: no autoriza salir a otro servidor ni cambiar un enlace por sí sola."""
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent / "fixtures"))
from kairos_mem_doble import error_cli  # noqa: E402
from test_kairos_mem_delegacion import PROYECTO, STATUS, _cfg, _fila, doble, kairos, llamadas  # noqa: E402,F401

NODE = shutil.which("node")
pytestmark = pytest.mark.skipif(not NODE, reason="requiere Node")
LOCAL = "http://127.0.0.1:8080"
REMOTA = "https://kairos.example.com"
OTRO = {"resource": "http://127.0.0.1:9999", "project_id": "el-de-siempre"}


def _status(**campos):
    return {"exit": 0, "stdout": {**STATUS, "resource": LOCAL, **campos}}


def _en_linea(registro):
    """Por cada `status` lanzado, si salió a la red."""
    return ["--online" in llamada["argv"] for llamada in llamadas(registro) if llamada["argv"][0] == "status"]


# --- a qué servidor sale la salud ---

@pytest.mark.parametrize("resource,permitir", [
    (REMOTA, False), ("http://kairos.example.com", True), ("http://169.254.169.254", True)])
def test_la_salud_no_sale_a_una_instancia_que_la_configuracion_no_autoriza(kairos, doble, tmp_path, resource, permitir):
    registro = doble({"status": _status(resource=resource)})
    salud = kairos.health(_cfg(tmp_path, allow_remote=permitir))
    fila = _fila(salud, "conexión")
    assert _en_linea(registro) == [False]
    assert fila["estado"] == "aviso" and "allow_remote" in fila["remedio"]
    assert _fila(salud, "lectura")["estado"] == "sano"      # lo último que supo kairos-mem


@pytest.mark.parametrize("resource,permitir", [(REMOTA, True), ("http://10.0.0.5", False), ("http://localhost", False)])
def test_la_salud_consulta_una_instancia_autorizada_o_local(kairos, doble, tmp_path, resource, permitir):
    registro = doble({"status": _status(resource=resource)})
    salud = kairos.health(_cfg(tmp_path, allow_remote=permitir))
    assert _en_linea(registro) == [False, True] and salud["estado"] == "sano"


def test_no_da_por_sanas_las_capacidades_de_otra_instancia(kairos, doble, tmp_path):
    registro = doble({"status": _status(resource=OTRO["resource"])})
    salud = kairos.health(_cfg(tmp_path, base_url=LOCAL))
    fila = _fila(salud, "instancia")
    assert fila["estado"] == salud["estado"] == "degradado"
    assert OTRO["resource"] in fila["detalle"] and LOCAL in fila["detalle"]
    assert _fila(salud, "lectura") is None and _en_linea(registro) == [False]


@pytest.mark.parametrize("base_url,resource", [
    (LOCAL + "/", LOCAL), (LOCAL + "/mcp/", LOCAL), ("HTTP://127.0.0.1:8080", LOCAL),
    ("http://localhost:80", "http://localhost"), ("http://localhost:8080", LOCAL), ("http://[::1]:8080", LOCAL),
    ("http://[::1]:8080", "http://localhost:8080")])
def test_dos_formas_de_la_misma_url_son_la_misma_instancia(kairos, doble, tmp_path, base_url, resource):
    doble({"status": _status(resource=resource)})
    salud = kairos.health(_cfg(tmp_path, base_url=base_url))
    assert _fila(salud, "instancia") is None and salud["estado"] == "sano"


@pytest.mark.parametrize("base_url", ["http://localhost:8081", "https://localhost:8080", "http://127.0.0.2:8080"])
def test_otro_puerto_esquema_o_direccion_es_otra_instancia(kairos, doble, tmp_path, base_url):
    doble({"status": _status()})
    assert _fila(kairos.health(_cfg(tmp_path, base_url=base_url)), "instancia")["estado"] == "degradado"


@pytest.mark.parametrize("base_url", ["http://127.0.0.1:9999/mp_" + "a" * 40, "http://127.0.0.1:9999/$(orden)"])
def test_una_url_configurada_que_no_se_puede_repetir_no_se_muestra(kairos, doble, tmp_path, base_url):
    doble({"status": _status()})
    salud = kairos.health(_cfg(tmp_path, base_url=base_url))
    assert _fila(salud, "instancia")["estado"] == "degradado"
    assert "mp_" not in str(salud) and "$(" not in str(salud) and "que no se muestra" in str(salud)


@pytest.mark.parametrize("extra,valida", [
    ({}, True), ({"base_url": LOCAL}, True), ({"base_url": REMOTA}, False),
    ({"base_url": REMOTA, "allow_remote": True}, True), ({"base_url": "file:///etc"}, False)])
def test_la_configuracion_con_kairos_mem_tambien_valida_la_url(kairos, tmp_path, extra, valida):
    errores = kairos.validar_config(_cfg(tmp_path, **extra), tmp_path)
    assert (errores == []) is valida and all("base_url" in error for error in errores)


# --- la consulta en línea falla: se conserva lo guardado ---

def test_un_servidor_que_no_contesta_no_impide_leer_lo_guardado(kairos, doble, tmp_path, monkeypatch):
    doble({"status": _status(), "status --online": {**_status(), "colgar": True}})
    lanzar, ordenes = kairos._lanzar_con_plazo, []

    def con_plazo(orden, entrada, env, plazo):
        ordenes.append("--online" in orden)
        return lanzar(orden, entrada, env, 1 if ordenes[-1] else 60)

    monkeypatch.setattr(kairos, "_lanzar_con_plazo", con_plazo)
    salud = kairos.health(_cfg(tmp_path, _deadline_at=kairos.time.monotonic() + 60))
    assert _fila(salud, "conexión")["estado"] == "degradado"
    assert _fila(salud, "lectura")["estado"] == "sano"
    assert ordenes[-2:] == [False, True]      # la colgada va la última: no le quita el plazo a la otra


@pytest.mark.parametrize("http,pista", [(302, "proxy"), (403, "acceso"), (404, "versión")])
def test_un_rechazo_al_consultar_se_explica_y_conserva_lo_guardado(kairos, doble, tmp_path, http, pista):
    doble({"status": _status(), "status --online": error_cli("rejected", 7, http_status=http)})
    salud = kairos.health(_cfg(tmp_path))
    fila = _fila(salud, "conexión")
    assert fila["estado"] == "degradado" and str(http) in fila["detalle"]
    assert pista in (fila["detalle"] + fila["remedio"]).lower()
    assert "contenido" not in json.dumps(salud, ensure_ascii=False)
    assert _fila(salud, "lectura")["estado"] == "sano"


# --- el remedio de enlace ---

def _remedio_de_enlace(salud):
    return _fila(salud, "proyecto")["remedio"]


def _orden(texto):
    return re.search(r"`kairos-mem (setup [^`]+)`", texto)[1]


ORDEN = "setup --url <URL de Kairos> --project <proyecto>"


def test_el_remedio_ensena_primero_la_vista_previa(kairos, doble, tmp_path):
    doble({"status": _status(resource=None, project_id=None, logged_in=False)})
    fila = _fila(kairos.health(_cfg(tmp_path, base_url=LOCAL)), "proyecto")
    remedio = fila["remedio"]
    assert _orden(remedio) == ORDEN and remedio.startswith("Ejecuta")
    assert remedio.index("vista previa") < remedio.index("`--yes`") < remedio.index("`kairos-mem login`")
    assert LOCAL in fila["detalle"] and PROYECTO in fila["detalle"]      # los valores se ven, pero como dato


def test_con_un_enlace_previo_se_nombran_el_actual_y_el_pedido_como_dato(kairos, doble, tmp_path):
    doble({"status": _status(**OTRO), "call:search": error_cli("resource_mismatch", 4)})
    cfg = _cfg(tmp_path, base_url=LOCAL)
    fila = _fila(kairos.health(cfg), "proyecto")
    fallo = kairos._cliente_kairos_mem(cfg).call_tool("search", {})
    for texto, remedio in ((fila["detalle"], fila["remedio"]), (fallo["causa"], fallo["remedio"])):
        for dato in (OTRO["resource"], OTRO["project_id"], LOCAL, PROYECTO):
            assert dato in texto and dato not in remedio
        assert "`.kairos/project.json`" in remedio and _orden(remedio) == ORDEN


@pytest.mark.parametrize("camino", ["salud", "llamada"])
def test_con_una_credencial_de_entorno_se_revisa_el_enlace_y_nunca_la_variable(
        kairos, doble, tmp_path, monkeypatch, camino):
    """El enlace puede venir con el repositorio: llevar la credencial a su servidor sería entregarla."""
    monkeypatch.setenv("KAIROS_MEM_TOKEN", "mk_" + "a" * 40)
    monkeypatch.setenv("KAIROS_MEM_RESOURCE", "http://127.0.0.1:7777")
    no_coincide = error_cli("resource_mismatch", 4)
    doble({"status": no_coincide, "*": no_coincide})
    lanzar = kairos._lanzar_con_plazo

    def sin_credencial_contesta(orden, entrada, env, plazo):
        if "status" in orden and "KAIROS_MEM_TOKEN" not in env and "KAIROS_MEM_RESOURCE" not in env:
            return 0, json.dumps({**STATUS, **OTRO, "logged_in": False}).encode()
        return lanzar(orden, entrada, env, plazo)

    monkeypatch.setattr(kairos, "_lanzar_con_plazo", sin_credencial_contesta)
    cfg = _cfg(tmp_path, base_url=LOCAL)
    if camino == "salud":
        fila = kairos.health(cfg)["capacidades"][0]
        dato, remedio = fila["detalle"], fila["remedio"]
        assert len(dato) <= 200
    else:
        fallo = kairos._cliente_kairos_mem(cfg).call_tool("search", {})
        dato, remedio = fallo["causa"], fallo["remedio"]
    assert OTRO["resource"] in dato and "http://127.0.0.1:7777" in dato
    assert "KAIROS_MEM_RESOURCE" not in remedio and "mk_" not in dato + remedio
    assert "`.kairos/project.json`" in remedio


@pytest.mark.parametrize("enlace", [{"project_id": "mp_" + "a" * 40}, {"resource": "http://127.0.0.1:9999/mp_" + "a" * 40}])
def test_un_enlace_con_forma_de_credencial_no_se_muestra(kairos, doble, tmp_path, enlace):
    doble({"status": _status(**{**OTRO, **enlace})})
    salud = json.dumps(kairos.health(_cfg(tmp_path, base_url=LOCAL)), ensure_ascii=False)
    assert "mp_" not in salud and "otro, que no se muestra" in salud


REAL = os.environ.get("CUSTOM_AGENTS_KAIROS_MEM_DIR")


@pytest.mark.skipif(not REAL, reason="CUSTOM_AGENTS_KAIROS_MEM_DIR no apunta a una copia de kairos-mem")
def test_la_orden_del_remedio_ensena_y_no_aplica_nada_en_el_programa_real(kairos, tmp_path, monkeypatch):
    raiz = tmp_path / "proyecto"
    (raiz / ".git").mkdir(parents=True)
    for nombre in ("HOME", "USERPROFILE", "LOCALAPPDATA", "XDG_STATE_HOME"):
        monkeypatch.setenv(nombre, str(tmp_path / "casa"))
    binario = Path(REAL) / "bin/kairos-mem.mjs"
    monkeypatch.setenv("KAIROS_MEM_BIN", str(binario))
    remedio = _remedio_de_enlace(kairos.health(_cfg(raiz, base_url=LOCAL)))

    def ejecutar(*mas):
        orden = _orden(remedio).replace("<URL de Kairos>", LOCAL).replace("<proyecto>", PROYECTO)
        hecho = subprocess.run([NODE, str(binario), *shlex.split(orden), *mas], cwd=raiz, timeout=60,
                               stdin=subprocess.DEVNULL, capture_output=True, encoding="utf-8")
        assert hecho.returncode == 0, hecho.stdout
        return json.loads(hecho.stdout)

    previa = ejecutar()
    assert previa["status"] == "preview" and previa["project"]["url"] == LOCAL
    assert not (raiz / ".kairos").exists()
    assert ejecutar("--yes")["status"] == "applied" and (raiz / ".kairos/project.json").is_file()


# --- la salida 64 al entregar ---

def _hito(tarea):
    return {"tipo": "hito", "slug": "2026-12-23-demo", "origen": "tarea", "tarea": tarea, "estado": "completado",
            "ocurrencia": 1, "fecha": "2026-12-23T10:00:00+00:00", "title": f"Tarea {tarea}", "content": "Contenido",
            "relaciones": []}


def _drenar(kairos, cfg, tareas=("T-01", "T-02")):
    assert kairos.capturar([_hito(tarea) for tarea in tareas], cfg)["ok"]
    return kairos.drenar_episodios(cfg)


def _adelantar(kairos, monkeypatch, segundos):
    """Deja pasar la espera entre intentos."""
    reloj = kairos._motor_entrega().outbox.time
    ahora = reloj.time() + segundos
    monkeypatch.setattr(reloj, "time", lambda: ahora)


def _intentados(registro):
    return [json.loads(llamada["stdin"]).get("event_id") for llamada in llamadas(registro) if llamada["argv"][0] == "call"]


def _cola(kairos, cfg):
    return kairos._motor_entrega().outbox.estado(kairos._cola_episodica(Path(cfg["_root"]), cfg))


def test_una_llamada_que_kairos_mem_no_acepta_se_explica_y_no_corta_las_demas(kairos, doble, tmp_path):
    registro = doble({"status": _status(), "*": error_cli("usage", 64)})
    cfg = _cfg(tmp_path, hitos=True)
    informe = _drenar(kairos, cfg)
    assert len(set(_intentados(registro))) == 2             # el rechazo de una no impide probar la otra
    assert "actualiza" in informe["detalle"].lower() and "KAIROS_MEM_TOKEN" not in informe["detalle"]
    assert "status --json" not in informe["detalle"]        # `status` no falla: no enseñaría nada
    estado = kairos.estado_episodico(cfg)
    assert estado["rechazadas"] == 2 and informe["detalle"].startswith(estado["causa"])
    assert (_cola(kairos, cfg)["outbox"], _cola(kairos, cfg)["dead-letter"]) == (2, 0)
    fila = _fila(kairos.health(cfg), "entrega")
    assert fila["estado"] == "degradado" and "2" in fila["detalle"] and estado["causa"] in fila["detalle"]
    assert fila["remedio"].startswith("Actualiza")


def test_un_entorno_mal_configurado_nombra_sus_causas_y_conserva_el_sobre(kairos, doble, tmp_path):
    doble({"status": error_cli("usage", 64), "*": error_cli("usage", 64)})
    cfg = _cfg(tmp_path, hitos=True)
    informe = _drenar(kairos, cfg)
    assert informe["motivo"] == "configuracion"
    for texto in ("`.kairos/project.json`", "KAIROS_MEM_TOKEN", "KAIROS_MEM_RESOURCE"):
        assert texto in informe["detalle"]
    assert kairos.estado_episodico(cfg)["rechazadas"] == 1
    assert (_cola(kairos, cfg)["outbox"], _cola(kairos, cfg)["dead-letter"]) == (2, 0)


def test_al_aceptarse_la_llamada_la_entrega_deja_de_contarse(kairos, doble, tmp_path, monkeypatch):
    cfg = _cfg(tmp_path, hitos=True)
    doble({"status": _status(), "*": error_cli("usage", 64)})
    _drenar(kairos, cfg, ["T-01"])
    assert kairos.estado_episodico(cfg)["rechazadas"] == 1
    doble({"status": _status(), "*": error_cli("transient", 5)})
    _adelantar(kairos, monkeypatch, 3600)
    kairos.drenar_episodios(cfg)
    assert kairos.estado_episodico(cfg)["rechazadas"] == 0


def test_cada_rechazo_seguido_espera_mas(kairos, doble, tmp_path, monkeypatch):
    cfg = _cfg(tmp_path, hitos=True)
    registro = doble({"status": _status(), "*": error_cli("usage", 64)})
    _drenar(kairos, cfg, ["T-01"])
    intentos = []
    for segundos in (61, 61, 61):
        _adelantar(kairos, monkeypatch, segundos)
        kairos.drenar_episodios(cfg)
        intentos.append(len(_intentados(registro)))
    assert intentos == [2, 2, 3]          # tras el segundo rechazo la espera se duplica


def test_el_acceso_documental_tambien_da_la_causa(kairos, doble, tmp_path):
    doble({"status": error_cli("usage", 64), "*": error_cli("usage", 64)})
    acceso = kairos.probar_acceso(_cfg(tmp_path))
    assert acceso["status"] == "configuracion" and "KAIROS_MEM_TOKEN" in acceso["causa"]


# --- la entrega solo sale a la instancia configurada y autorizada ---

@pytest.mark.parametrize("resource,extra,codigo", [
    ("http://127.0.0.1:9999", {"base_url": LOCAL}, "instancia_distinta"),
    (REMOTA, {}, "instancia_no_autorizada"),
    (REMOTA, {"base_url": REMOTA}, "instancia_no_autorizada"),
    (None, {}, "resource_mismatch"),
])
def test_un_hito_no_sale_a_una_instancia_que_la_configuracion_no_pide_o_no_autoriza(
        kairos, doble, tmp_path, resource, extra, codigo):
    registro = doble({"status": _status(resource=resource), "*": error_cli("transient", 5)})
    cfg = _cfg(tmp_path, hitos=True, **extra)
    informe = _drenar(kairos, cfg)
    assert not [llamada for llamada in llamadas(registro) if llamada["argv"][0] == "call"]
    assert not any(_en_linea(registro)) and len(_en_linea(registro)) == 1      # se mira una vez por drenaje
    assert informe["motivo"] == "configuracion"
    assert (_cola(kairos, cfg)["outbox"], _cola(kairos, cfg)["dead-letter"]) == (2, 0)
    assert kairos.estado_episodico(cfg)["codigo"] == codigo
    politica = kairos.politica_captura(cfg)
    assert politica["permitida"] is False and politica["conciliar"] is True      # así queda contada
    with pytest.raises(ValueError):
        kairos._cliente_escritura(cfg)


@pytest.mark.parametrize("resource,extra", [
    (LOCAL, {}), (LOCAL, {"base_url": "http://localhost:8080/mcp/"}), (REMOTA, {"allow_remote": True})])
def test_un_hito_sale_a_la_instancia_configurada_y_autorizada(kairos, doble, tmp_path, resource, extra):
    registro = doble({"status": _status(resource=resource), "*": error_cli("transient", 5)})
    _drenar(kairos, _cfg(tmp_path, hitos=True, **extra))
    assert _intentados(registro) and len(_en_linea(registro)) == 1


def test_la_configuracion_no_puede_dar_por_comprobada_la_instancia(kairos, doble, tmp_path):
    registro = doble({"status": _status(resource=REMOTA)})
    _drenar(kairos, _cfg(tmp_path, hitos=True, _enlace=True, _enlace_comprobado=True))
    assert not [llamada for llamada in llamadas(registro) if llamada["argv"][0] == "call"]


@pytest.mark.parametrize("politica", [
    {"exit": 0, "stdout": {"content": [], "isError": False, "structuredContent": {
        "project_id": PROYECTO, "capture_mode": "summary", "capture_allowed": True}}},
    error_cli("usage", 64)], ids=["solo_la_entrega", "tambien_la_politica"])
def test_episodic_sync_cuenta_las_entregas_rechazadas_y_su_causa(kairos, doble, tmp_path, capsys, politica):
    from test_episodic_sync import load_module
    sync = load_module("sync_rechazos", Path(__file__).with_name("episodic-sync.py"))
    doble({"status": _status(), "call:capture_policy": politica, "*": error_cli("usage", 64)})
    cfg = _cfg(tmp_path, hitos=True)
    kairos.capturar([_hito("T-01")], cfg)      # ya esperaba en la cola
    sync._sincronizar(kairos.capturar, kairos, cfg, [_hito("T-01")], str)
    assert "no aceptó" in capsys.readouterr().err
    (tmp_path / "docs/roadmap").mkdir(parents=True)
    sync._informar_estado(tmp_path, cfg, kairos, None, None, str)
    salida = capsys.readouterr().out
    assert "1 entrega" in salida and "no aceptó" in salida
