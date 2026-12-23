"""Una sesión solo se descarta cuando el plugin que la captura lo confirma para ESA sesión.

Los hooks de turno y cierre guardan siempre; la pregunta se hace al convertir lo guardado en una entrada o al
encolar y enviar el episodio. Sin respuesta clara se conserva la nuestra: duplicar es mejor que perder."""

import ast
import calendar
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from test_captura_delegada_en_kairos_mem import (ACTIVACIONES, AVISO, DATOS, PLUGIN, ROOT, SHARED, cargar,  # noqa: F401
                                                 cfg, encolar_sesion, escribir, habilitar, hooks, kairos, proyecto)

sys.path.insert(0, str(DATOS))
import kairos_mem_contrato as contrato  # noqa: E402
from kairos_mem_doble import crear_doble_cli, error_cli, llamadas  # noqa: E402

NODE = shutil.which("node")
SID = "demo"
STATUS = contrato.ejemplos()["status.logged-in-capturing"]["stdout"]
con_node = pytest.mark.skipif(not NODE, reason="El doble de la CLI requiere Node")


def capturada(valor, **campos):
    return {"exit": 0, "stdout": {**STATUS, "session_captured": valor, **campos}}


@pytest.fixture
def cli(proyecto, tmp_path, monkeypatch):
    """Instala un doble de la CLI con la respuesta dada a `status`; devuelve el registro de llamadas."""
    escribir(proyecto / ".claude/dev.json", {"sesion": {"journal": {"replay": {"budgetMs": 5000, "max": 50}}}})
    monkeypatch.setenv("PATH", str(Path(NODE).parent) if NODE else "")

    def instalar(respuesta):
        _, registro, entorno = crear_doble_cli(tmp_path / "bin", {"status": respuesta})
        for clave, valor in entorno.items():
            monkeypatch.setenv(clave, valor)
        return registro

    return instalar


def turno(raiz, sid=SID, texto="Consultar el estado del plan"):
    return cargar(SHARED / "journal-prompt.py").capture(str(raiz), {"session_id": sid, "prompt": texto})


def cierre(raiz, sid=SID):
    return cargar(SHARED / "journal-capture.py").capture_end(str(raiz), hooks.session_end(raiz, sid))


def log(raiz, sid=SID):
    return raiz / f".claude/session-prompts-{sid}.log"


def reproducir(raiz, **opciones):
    return cargar(SHARED / "journal.py").replay(str(raiz), ia="no", **opciones)


def arrancar(raiz, runtime="claude"):
    contexto = cargar(ROOT / "hooks" / "session-context.py")
    return contexto.compose({"source": "startup", "session_id": "nueva"}, root=str(raiz), runtime=runtime)


def activar(runtime, tmp_path, raiz):
    if runtime == "codex":
        destino = tmp_path / ".codex/config.toml"
        destino.parent.mkdir()
        destino.write_text(f'[plugins."{PLUGIN}"]\nenabled = true', encoding="utf-8")
    else:
        ACTIVACIONES[runtime](tmp_path, raiz)


def huerfana(raiz, sid=SID):
    """Turno registrado hace dos días y sin cierre."""
    turno(raiz, sid)
    antes = time.time() - 2 * 86400
    os.utime(log(raiz, sid), (antes, antes))


def envejecer(raiz, segundos, *sesiones):
    """Retrasa la hora de los sobres y los registros que siguen en espera: como si el reloj avanzara."""
    for ruta in (raiz / ".claude/journal/outbox").glob("*.json"):
        sobre = json.loads(ruta.read_text(encoding="utf-8"))
        if not sesiones or sobre["session_id"] in sesiones:
            cerrada = calendar.timegm(time.strptime(sobre["captured_at"], "%Y-%m-%dT%H:%M:%SZ")) - segundos
            sobre["captured_at"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(cerrada))
            info = ruta.stat()
            ruta.write_text(json.dumps(sobre), encoding="utf-8")
            os.utime(ruta, (info.st_mtime, info.st_mtime))
    for ruta in (raiz / ".claude").glob("session-prompts-*.log"):
        if not sesiones or ruta.name in {f"session-prompts-{sid}.log" for sid in sesiones}:
            hora = ruta.stat().st_mtime - segundos
            os.utime(ruta, (hora, hora))


# --- no se pierde ninguna sesión que el otro plugin no capturó ---

@con_node
@pytest.mark.parametrize("respuesta", [False, None], ids=["no", "no_se_sabe"])
@pytest.mark.parametrize("runtime", ["claude", "codex", "opencode"])
def test_con_el_plugin_habilitado_pero_sin_ejecutarse_la_sesion_acaba_en_una_entrada(
        proyecto, tmp_path, monkeypatch, cli, runtime, respuesta):
    # OpenCode puede cargar un plugin con una forma que no ejecuta; Codex, uno con los hooks sin aprobar.
    monkeypatch.setenv("CUSTOM_AGENTS_RUNTIME", runtime)
    activar(runtime, tmp_path, proyecto)
    cli(capturada(respuesta))
    turno(proyecto)
    cierre(proyecto)
    arrancar(proyecto, runtime)
    assert len(hooks.entradas_journal(proyecto)) == 1


@con_node
def test_habilitar_el_plugin_con_la_sesion_abierta_no_pierde_ni_deja_varado_nada(proyecto, tmp_path, cli):
    cli(capturada(False))
    turno(proyecto, "anterior")
    cierre(proyecto, "anterior")
    turno(proyecto)
    habilitar(tmp_path / ".claude")
    turno(proyecto, texto="Segundo turno")
    cierre(proyecto)
    for _ in range(2):   # cada arranque convierte lo que cabe en su presupuesto, al menos una sesión
        arrancar(proyecto)
    assert len(hooks.entradas_journal(proyecto)) == 2
    assert not hooks.outbox_pendientes(proyecto)


@con_node
@pytest.mark.parametrize("contenido", [b"\xef\xbb\xbf{}", b"{}", b'{"schema": 1,}'],
                         ids=["bom", "sin_schema", "coma_sobrante"])
def test_un_enlace_roto_del_plugin_no_pierde_la_sesion(proyecto, tmp_path, cli, contenido):
    habilitar(tmp_path / ".claude")
    escribir(proyecto / ".kairos/project.json", {})
    (proyecto / ".kairos/project.json").write_bytes(contenido)
    cli(error_cli("usage", 64))
    turno(proyecto)
    cierre(proyecto)
    arrancar(proyecto)
    assert len(hooks.entradas_journal(proyecto)) == 1


# --- qué respuestas descartan y cuáles no ---

@con_node
@pytest.mark.parametrize("camino", ["cierre", "huerfana", "manual"])
def test_una_sesion_confirmada_no_deja_entrada_ni_estado(proyecto, cli, camino, monkeypatch, capsys):
    monkeypatch.delenv("CUSTOM_AGENTS_RUNTIME")   # la pregunta no depende del runtime ni del perfil
    registro = cli(capturada(True))
    if camino == "huerfana":
        huerfana(proyecto)
    else:
        turno(proyecto)
    if camino == "manual":
        journal = cargar(SHARED / "journal.py")
        assert journal.main(["write", "--root", str(proyecto), "--session-id", SID]) == 0
        salida = capsys.readouterr()
        assert not salida.out and "kairos-mem" in salida.err
    else:
        if camino == "cierre":
            cierre(proyecto)
        resumen = reproducir(proyecto, con_recover=True)
        assert resumen["descartadas"] == 1 and "kairos-mem" in resumen["motivos_descartadas"][0]["motivo"]
    assert not hooks.entradas_journal(proyecto)
    assert not log(proyecto).exists()
    assert not hooks.outbox_pendientes(proyecto) and not hooks.outbox_pendientes(proyecto, "dead-letter")
    if camino == "cierre":
        manifiesto, = (proyecto / ".claude/journal/done").glob("*.manifest.json")
        assert "kairos-mem" in manifiesto.read_text(encoding="utf-8")
    orden, = [llamada["argv"] for llamada in llamadas(registro)]
    assert orden[:-1] == ["status", "--json", "--root", str(proyecto), "--session-id", SID, "--session-at"]
    assert cargar(SHARED / "captura-delegada.py").INSTANTE.fullmatch(orden[-1])


CONSERVAN = {
    "false": capturada(False),
    "null": capturada(None),
    "sin_el_campo": {"exit": 0, "stdout": STATUS},
    "version_anterior": error_cli("usage", 64),
    "error_con_true": {**capturada(True), "exit": 1, "fuera_de_contrato": True},
    "valor_raro": {**capturada("true"), "fuera_de_contrato": True},
    "numero": {**capturada(1), "fuera_de_contrato": True},
    "sin_capture": {"exit": 0, "fuera_de_contrato": True, "stdout": {"session_captured": True}},
    "no_es_json": {"exit": 0, "fuera_de_contrato": True, "stdout": "{"},
    "lista": {"exit": 0, "fuera_de_contrato": True, "stdout": "[true]"},
}


@con_node
@pytest.mark.parametrize("camino", ["cierre", "huerfana"])
@pytest.mark.parametrize("caso", sorted(CONSERVAN))
def test_cualquier_otra_respuesta_conserva_la_sesion(proyecto, tmp_path, cli, caso, camino):
    habilitar(tmp_path / ".claude")
    cli(CONSERVAN[caso])
    if camino == "huerfana":
        huerfana(proyecto)
    else:
        turno(proyecto)
        cierre(proyecto)
    reproducir(proyecto, con_recover=True)
    assert len(hooks.entradas_journal(proyecto)) == 1


def test_sin_la_cli_se_conserva_la_sesion(proyecto, tmp_path):
    habilitar(tmp_path / ".claude")
    turno(proyecto)
    cierre(proyecto)
    reproducir(proyecto)
    assert len(hooks.entradas_journal(proyecto)) == 1


@con_node
def test_si_no_contesta_a_tiempo_se_conserva_la_sesion_y_no_se_repite_la_pregunta(proyecto, cli):
    registro = cli({**capturada(True), "colgar": True})
    for sid in ("una", "dos"):
        turno(proyecto, sid)
        cierre(proyecto, sid)
    journal = cargar(SHARED / "journal.py")
    journal.CONSULTA_PLAZO_S = 1.5
    journal.replay(str(proyecto), ia="no")
    assert len(hooks.entradas_journal(proyecto)) == 2
    assert len(llamadas(registro)) <= 1


@con_node
@pytest.mark.parametrize("donde,entradas", [("repositorio", 0), ("enlace", 0), ("fuera", 1)])
def test_la_captura_apagada_en_el_otro_plugin_solo_vale_donde_podria_capturar(proyecto, tmp_path, cli, donde, entradas):
    habilitar(tmp_path / ".claude")
    if donde != "repositorio":
        (proyecto / ".git").rmdir()
    if donde == "enlace":
        escribir(proyecto / ".kairos/project.json", {"schema": 1, "capture": "off"})
    cli(capturada(None, capture=False))
    turno(proyecto)
    cierre(proyecto)
    reproducir(proyecto)
    assert len(hooks.entradas_journal(proyecto)) == entradas
    assert not log(proyecto).exists()


@pytest.mark.parametrize("camino", ["cierre", "huerfana"])
@pytest.mark.parametrize("cierra,arranca,entradas", [
    ("claude", "claude", 0), ("claude", "codex", 0), ("codex", "claude", 1), (None, "claude", 1)])
def test_la_captura_apagada_solo_vale_si_el_plugin_esta_habilitado_en_el_runtime_de_la_sesion(
        proyecto, tmp_path, monkeypatch, otro_plugin, camino, cierra, arranca, entradas):
    habilitar(tmp_path / ".claude")   # solo en Claude Code
    otro_plugin(0.1, capturada=None, captura=False)
    if cierra:
        monkeypatch.setenv("CUSTOM_AGENTS_RUNTIME", cierra)
    else:
        monkeypatch.delenv("CUSTOM_AGENTS_RUNTIME")   # un registro anterior no dice qué runtime lo escribió
    pendientes(proyecto, camino, SID)
    monkeypatch.setenv("CUSTOM_AGENTS_RUNTIME", arranca)
    reproducir(proyecto, con_recover=True)
    assert len(hooks.entradas_journal(proyecto)) == entradas


def test_un_enlace_con_la_captura_apagada_no_descarta_nada_sin_el_plugin_habilitado(proyecto, otro_plugin):
    escribir(proyecto / ".kairos/project.json", {"schema": 1, "capture": "off"})   # puede traerlo el repositorio
    otro_plugin(0.1, capturada=None, captura=False)
    pendientes(proyecto, "cierre", SID)
    reproducir(proyecto)
    assert len(hooks.entradas_journal(proyecto)) == 1


@pytest.mark.parametrize("respuesta", [{}, {"capturada": True}, {"captura": False}, [], "si", 1, True],
                         ids=["vacia", "sin_captura", "sin_capturada", "lista", "texto", "numero", "booleano"])
def test_una_respuesta_que_no_se_entiende_conserva_la_sesion(proyecto, tmp_path, monkeypatch, respuesta):
    habilitar(tmp_path / ".claude")
    monkeypatch.setitem(sys.modules, "consulta_de_sesionkairos",
                        SimpleNamespace(estado_de_sesion=lambda *a, **k: respuesta))
    pendientes(proyecto, "cierre", SID)
    resumen = reproducir(proyecto)
    assert len(hooks.entradas_journal(proyecto)) == 1
    assert not resumen["errores"] and not hooks.outbox_pendientes(proyecto, "dead-letter")


@con_node
def test_un_contenido_aportado_a_mano_se_guarda_aunque_la_sesion_este_capturada(proyecto, tmp_path, cli):
    registro = cli(capturada(True))
    escribir(tmp_path / "mio.json", {"resumen": "Lo escribo yo"})
    journal = cargar(SHARED / "journal.py")
    journal.main(["write", "--root", str(proyecto), "--session-id", SID, "--enrich", str(tmp_path / "mio.json")])
    assert len(hooks.entradas_journal(proyecto)) == 1
    assert not llamadas(registro)


# --- coste ---

@con_node
def test_turno_cierre_y_arranque_sin_pendientes_no_preguntan_nada(proyecto, tmp_path, cli):
    habilitar(tmp_path / ".claude")
    registro = cli(capturada(True))
    arrancar(proyecto)
    turno(proyecto)
    cierre(proyecto)
    cargar(SHARED / "journal.py").main(["status", "--json", "--root", str(proyecto)])
    assert len(hooks.outbox_pendientes(proyecto)) == 1
    assert not llamadas(registro)


@con_node
def test_se_pregunta_una_vez_por_sesion_y_ejecucion(proyecto, cli):
    registro = cli(capturada(False))
    for texto in ("Primer turno", "Segundo turno"):   # dos cierres de la misma sesión, uno por reanudación
        turno(proyecto, texto=texto)
        cierre(proyecto)
    assert len(hooks.outbox_pendientes(proyecto)) == 2
    reproducir(proyecto)
    assert len(llamadas(registro)) == 1


# --- plazo propio de la consulta ---

class OtroPlugin:
    """Contesta a las preguntas con un reloj controlado: cada una gasta `tarda` segundos."""

    def __init__(self, tarda, estado):
        self.ahora, self.tarda, self.estado, self.plazos = 1000.0, tarda, estado, []

    def estado_de_sesion(self, raiz, session_id, instante=None, *, plazo_s):
        self.plazos.append(round(plazo_s, 3))
        self.ahora += min(self.tarda, plazo_s)
        return self.estado if self.tarda < plazo_s else None


@pytest.fixture
def otro_plugin(monkeypatch):
    def instalar(tarda, capturada=True, captura=True):
        otro = OtroPlugin(tarda, {"capturada": capturada, "captura": captura})
        monkeypatch.setattr(time, "monotonic", lambda: otro.ahora)
        monkeypatch.setitem(sys.modules, "consulta_de_sesionkairos", otro)
        return otro

    return instalar


def pendientes(raiz, camino, *sesiones):
    for sid in sesiones:
        if camino == "huerfana":
            huerfana(raiz, sid)
        else:
            turno(raiz, sid)
            cierre(raiz, sid)


def sin_convertir(raiz, camino):
    if camino == "huerfana":
        return len(list((raiz / ".claude").glob("session-prompts-*.log")))
    return len(hooks.outbox_pendientes(raiz))


CAMINOS = pytest.mark.parametrize("camino", ["cierre", "huerfana"])


@CAMINOS
def test_preguntar_no_gasta_el_presupuesto_del_replay(proyecto, otro_plugin, camino):
    otro = otro_plugin(0.9, capturada=False)
    pendientes(proyecto, camino, "una", "dos")
    reproducir(proyecto, budget_ms=300, max_n=3, con_recover=True)
    assert otro.plazos == [4.0, 3.1]
    assert len(hooks.entradas_journal(proyecto)) == 2


@CAMINOS
def test_sin_dos_segundos_por_delante_la_sesion_espera_al_proximo_arranque(proyecto, otro_plugin, camino):
    otro = otro_plugin(1.5)
    pendientes(proyecto, camino, "una", "dos", "tres")
    primero = reproducir(proyecto, budget_ms=300, max_n=3, con_recover=True)
    assert otro.plazos == [4.0, 2.5]
    assert primero["descartadas"] == 2 and sin_convertir(proyecto, camino) == 1
    # Ni error, ni intento gastado, ni espera propia: queda para después, y el arranque lo dice.
    assert not primero["errores"] and not primero["reintentados"] and not primero["en_backoff"]
    aviso, = primero["avisos"]
    assert aviso.startswith("1 sesión(es) ") and "3 días" in aviso
    assert not hooks.entradas_journal(proyecto)
    assert not list((proyecto / ".claude/journal").rglob("*.intentos"))
    segundo = reproducir(proyecto, budget_ms=300, max_n=3, con_recover=True)
    assert segundo["descartadas"] == 1 and sin_convertir(proyecto, camino) == 0
    assert not segundo["avisos"]


@CAMINOS
def test_una_sesion_cerrada_hace_mas_de_tres_dias_no_espera_y_se_guarda_sin_preguntar(proyecto, otro_plugin, camino):
    otro = otro_plugin(3)
    pendientes(proyecto, camino, "una", "dos", "tres")
    envejecer(proyecto, 4 * 86400, "dos", "tres")
    for _ in range(2):   # en cada pasada solo hay tiempo para una pregunta
        reproducir(proyecto, budget_ms=300, max_n=3, con_recover=True)
    assert not sin_convertir(proyecto, camino)
    assert len(hooks.entradas_journal(proyecto)) == 3 - len(otro.plazos) >= 1   # lo no preguntado se guarda


@CAMINOS
def test_con_dos_cierres_por_arranque_la_espera_no_crece_sin_fin_ni_se_pierde_ninguna(
        proyecto, otro_plugin, camino, monkeypatch):
    monkeypatch.setattr(os, "fsync", lambda fd: None)   # la durabilidad se prueba aparte y aquí cuesta minutos
    otro_plugin(3)   # cada pregunta gasta el tiempo de la siguiente: solo cabe una por arranque
    journal = cargar(SHARED / "journal.py")
    journal._git = lambda *a, **k: None
    prompt, final = cargar(SHARED / "journal-prompt.py"), cargar(SHARED / "journal-capture.py")
    en_espera, descartadas = [], 0
    for arranque in range(40):
        for n in "ab":
            sid = f"s{arranque:02}{n}"
            prompt.capture(str(proyecto), {"session_id": sid, "prompt": "Consultar el estado del plan"})
            if camino == "cierre":
                final.capture_end(str(proyecto), hooks.session_end(proyecto, sid))
        envejecer(proyecto, 8 * 3600)   # tres arranques al día
        resumen = journal.replay(str(proyecto), ia="no", budget_ms=300, max_n=3, con_recover=True)
        descartadas += resumen.get("descartadas", 0)
        en_espera.append(sin_convertir(proyecto, camino))
    assert max(en_espera) <= 2 * (3 * 3 + 1)   # lo que llega en tres días, más el último arranque
    assert max(en_espera[-10:]) <= max(en_espera[:30])
    assert descartadas + len(hooks.entradas_journal(proyecto)) + en_espera[-1] == 80


# --- el registro de una sesión pendiente no se borra por antigüedad ---

@pytest.mark.parametrize("pendiente", ["huerfana", "en_la_cola"])
def test_el_registro_antiguo_de_una_sesion_pendiente_no_se_borra(proyecto, pendiente):
    turno(proyecto, "vieja")
    if pendiente == "en_la_cola":
        cierre(proyecto, "vieja")
    envejecer(proyecto, 60 * 86400)
    reproducir(proyecto, max_n=0)   # ni la convierte ni la recupera
    turno(proyecto, "otra")
    assert log(proyecto, "vieja").exists()
    reproducir(proyecto, con_recover=True)
    assert [e["session_id"] for e in cargar(SHARED / "journal.py").entradas(str(proyecto))] == ["vieja"]


def test_el_registro_antiguo_de_una_sesion_con_entrada_se_borra_al_arrancar(proyecto):
    turno(proyecto, "vieja")
    cierre(proyecto, "vieja")
    reproducir(proyecto)
    turno(proyecto, "vieja")   # se reanudó y no volvió a cerrarse
    envejecer(proyecto, 60 * 86400)
    assert log(proyecto, "vieja").exists()
    reproducir(proyecto)
    assert not log(proyecto, "vieja").exists()


@CAMINOS
def test_una_pregunta_que_vence_conserva_la_sesion_y_es_la_ultima(proyecto, otro_plugin, camino):
    otro = otro_plugin(60)
    pendientes(proyecto, camino, "una", "dos")
    inicio = otro.ahora
    reproducir(proyecto, budget_ms=300, max_n=3, con_recover=True)
    assert len(hooks.entradas_journal(proyecto)) == 2
    assert otro.plazos == [4.0]
    assert otro.ahora - inicio <= 4.3   # lo que puede durar tomado el cerrojo: la consulta más el presupuesto


@pytest.mark.parametrize("orden", ["replay", "recover"])
def test_a_demanda_hay_cinco_segundos_por_pregunta_y_ningun_total(proyecto, otro_plugin, orden):
    otro = otro_plugin(3)
    pendientes(proyecto, "huerfana" if orden == "recover" else "cierre", "una", "dos", "tres")
    if orden == "replay":
        reproducir(proyecto)
    else:
        cargar(SHARED / "journal.py").recover(str(proyecto))
    assert otro.plazos == [5.0, 5.0, 5.0]


def test_recover_con_presupuesto_tambien_tiene_plazo_propio_para_preguntar(proyecto, otro_plugin):
    otro = otro_plugin(1.5)
    pendientes(proyecto, "huerfana", "una", "dos", "tres")
    resumen = cargar(SHARED / "journal.py").recover(str(proyecto), budget_ms=300)
    assert otro.plazos == [4.0, 2.5] and resumen["descartadas"] == 2
    assert [aviso.split()[0] for aviso in resumen["avisos"]] == ["1"]


def test_un_arranque_simultaneo_no_espera_a_que_termine_la_consulta(proyecto, monkeypatch):
    """El segundo arranque encuentra el cerrojo tomado mientras el primero pregunta, y sigue."""
    segundo = []

    def estado_de_sesion(*args, **opciones):
        segundo.append(reproducir(proyecto, budget_ms=300, max_n=3, con_recover=True))
        return {"capturada": True, "captura": True}

    monkeypatch.setitem(sys.modules, "consulta_de_sesionkairos", SimpleNamespace(estado_de_sesion=estado_de_sesion))
    pendientes(proyecto, "cierre", SID)
    reproducir(proyecto, budget_ms=300, max_n=3, con_recover=True)
    assert [resumen["bloqueado"] for resumen in segundo] == [True]
    assert not hooks.entradas_journal(proyecto)


@con_node
def test_con_la_configuracion_por_defecto_da_tiempo_a_un_programa_lento(proyecto, cli):
    registro = cli({**capturada(True), "tardar_ms": 1500})
    (proyecto / ".claude/dev.json").unlink()   # presupuesto por defecto
    turno(proyecto)
    cierre(proyecto)
    arrancar(proyecto)
    assert not hooks.entradas_journal(proyecto) and not hooks.outbox_pendientes(proyecto)
    assert len(llamadas(registro)) == 1


# --- episodios de sesión hacia la memoria externa ---

def simular_envios(kairos, monkeypatch):
    cliente = Mock(spec=kairos.ClienteKairosMem)
    cliente.call_tool.side_effect = lambda nombre, argumentos, write: {"result": {"structuredContent": {
        **{clave: argumentos["event"][clave] for clave in ("event_id", "item_id", "version")}, "status": "accepted"}}}
    monkeypatch.setattr(kairos, "_cliente_escritura", lambda cfg, **_: (cliente, "huella"))
    return cliente.call_tool


@con_node
@pytest.mark.parametrize("respuesta,llega", [(True, False), (False, True), (None, True)], ids=["si", "no", "no_se_sabe"])
def test_solo_se_encola_y_se_envia_la_sesion_que_el_otro_plugin_no_capturo(
        kairos, cfg, cli, tmp_path, monkeypatch, respuesta, llega):
    monkeypatch.delenv("CUSTOM_AGENTS_RUNTIME")   # `episodic-sync.py` se lanza desde un terminal, sin runtime
    habilitar(tmp_path / ".claude")
    cli(capturada(None))
    sobre, = encolar_sesion(kairos, cfg)
    registro = cli(capturada(respuesta))
    otro = cargar(ROOT / "skills/knowledge-services/backends/kairos.py")   # otra ejecución: vuelve a preguntar
    assert len(encolar_sesion(otro, cfg)) == int(llega)
    envios = simular_envios(otro, monkeypatch)
    resultado = otro.enviar(sobre, cfg)
    assert envios.call_count == int(llega)
    assert resultado["status"] == ("pendiente" if llega else "terminal")
    assert len(llamadas(registro)) == 1   # la misma sesión al encolar y al enviar


@con_node
def test_el_informe_de_episodios_da_el_motivo_del_descarte(kairos, cfg, cli):
    cli(capturada(True))
    episodio = json.loads((DATOS / "ledger_hitos/journal.jsonl").read_text(encoding="utf-8").splitlines()[0])
    motivo = kairos.motivo_episodio(episodio, cfg)
    assert motivo["accion"] == "descartar" and "kairos-mem" in motivo["motivo"]


def test_un_resumen_escrito_a_mano_que_no_se_envia_se_cuenta_con_su_motivo(
        kairos, cfg, proyecto, tmp_path, otro_plugin, monkeypatch, capsys):
    otro_plugin(0.1)
    escribir(tmp_path / "mio.json", {"resumen": "Lo escribo yo"})
    cargar(SHARED / "journal.py").main(
        ["write", "--root", str(proyecto), "--session-id", SID, "--enrich", str(tmp_path / "mio.json")])
    assert len(hooks.entradas_journal(proyecto)) == 1
    capsys.readouterr()
    sync = cargar(ROOT / "skills/knowledge-services/scripts/episodic-sync.py")
    episodios = list(sync._sesiones(proyecto, cargar(SHARED / "journal.py")))
    adaptador = SimpleNamespace(capturar=kairos.capturar)
    assert sync._sincronizar(kairos.capturar, adaptador, cfg, episodios, str) == 0
    salida = capsys.readouterr().out
    assert "1 sesión(es) sin enviar: sesión capturada por kairos-mem" in salida


def test_una_sesion_ya_encolada_que_no_se_envia_se_cuenta_con_su_motivo(
        kairos, cfg, otro_plugin, monkeypatch, capsys):
    encolada = {"id": "demo"}
    otro_plugin(0.1, capturada=False)
    datos = json.loads((DATOS / "ledger_hitos/journal.jsonl").read_text(encoding="utf-8").splitlines()[0])
    assert kairos.capturar([datos], cfg)["encolados"], encolada
    otro_plugin(0.1)
    otro = cargar(ROOT / "skills/knowledge-services/backends/kairos.py")
    envios = simular_envios(otro, monkeypatch)
    monkeypatch.setattr(otro, "_estado_episodico", lambda *a: {"status": "ausente"})
    monkeypatch.setattr(time, "monotonic", time.perf_counter)
    informe = otro.drenar_episodios(cfg)
    assert not envios.call_count and informe["cerrados_sin_enviar"] == {"sesión capturada por kairos-mem": 1}
    sync = cargar(ROOT / "skills/knowledge-services/scripts/episodic-sync.py")
    adaptador = SimpleNamespace(drenar_episodios=lambda cfg: informe)
    sync._sincronizar(lambda episodios, cfg: {"ok": True}, adaptador, cfg, [], str)
    assert "1 sesión(es) sin enviar: sesión capturada por kairos-mem" in capsys.readouterr().out


# --- limpieza de lo guardado ---

@pytest.mark.parametrize("journal_apagado", [False, True], ids=["antiguos", "sin_journal"])
def test_los_registros_antiguos_se_purgan_con_el_plugin_habilitado(proyecto, tmp_path, journal_apagado):
    turno(proyecto, "vieja")
    assert log(proyecto, "vieja").exists()
    habilitar(tmp_path / ".claude")
    if journal_apagado:
        escribir(proyecto / ".claude/dev.json", {"sesion": {"journal": False}})
    else:
        log(proyecto, "vieja").write_text("{}\n", encoding="utf-8")   # sin turnos no hay nada que recuperar
        antes = time.time() - 60 * 86400
        os.utime(log(proyecto, "vieja"), (antes, antes))
    turno(proyecto, "otra")
    assert not log(proyecto, "vieja").exists()


# --- presentación ---

@pytest.mark.parametrize("activo", [True, False])
def test_doctor_dice_quien_captura_sin_memoria_externa_configurada(proyecto, tmp_path, activo):
    if activo:
        habilitar(tmp_path / ".claude")
    doctor = cargar(SHARED / "doctor.py")
    lineas = json.dumps(doctor.bloque_journal(str(ROOT), str(proyecto)), ensure_ascii=False)
    assert (AVISO in lineas) is activo
    assert ("salvo que ese plugin capturara" in lineas) is activo   # no promete la entrada: depende de que el otro plugin no la capture


def test_doctor_no_da_por_averiado_un_journal_vacio_si_captura_otro_plugin(proyecto, tmp_path):
    doctor = cargar(SHARED / "doctor.py")
    assert doctor._journal(str(proyecto), 3)[0]["estado"] == doctor.AVISO
    habilitar(tmp_path / ".claude")
    assert doctor._journal(str(proyecto), 3)[0]["estado"] == doctor.INFO


def test_doctor_avisa_de_que_el_plugin_habilitado_no_captura_fuera_de_un_repositorio(proyecto, tmp_path):
    habilitar(tmp_path / ".claude")
    (proyecto / ".git").rmdir()
    lineas = json.dumps(cargar(SHARED / "doctor.py").bloque_journal(str(ROOT), str(proyecto)), ensure_ascii=False)
    assert AVISO not in lineas and "kairos-mem no captura en esta carpeta" in lineas


def test_un_plugin_registrado_sin_su_carpeta_no_se_da_por_habilitado(proyecto, tmp_path):
    habilitar(tmp_path / ".claude")
    detector = cargar(SHARED / "captura-delegada.py")
    registro = tmp_path / ".claude/plugins/installed_plugins.json"
    for carpeta, esperado in ((tmp_path, True), (tmp_path / "ausente", False)):
        escribir(registro, {"plugins": {PLUGIN: [{"scope": "user", "installPath": str(carpeta)}]}})
        assert (detector.delegada(str(proyecto), "claude") is not None) is esperado


@pytest.mark.parametrize("relleno", ['{"a": "' + '\\"' * 40000, "{" + "/*a" * 40000], ids=["comilla", "comentario"])
def test_leer_la_configuracion_de_opencode_tiene_coste_lineal(tmp_path, relleno):
    detector = cargar(SHARED / "captura-delegada.py")
    ruta = tmp_path / "opencode.jsonc"
    tiempos = []
    for kib in (16, 32, 64):
        ruta.write_text(relleno[:kib * 1024], encoding="ascii")
        muestras = []
        for _ in range(3):
            inicio = time.process_time_ns()
            with pytest.raises(ValueError):
                detector._json(str(ruta))
            muestras.append(time.process_time_ns() - inicio)
            if muestras[-1] > 10**9:
                break
        tiempos.append(min(muestras))
    # Al cuadruplicar el tamaño, un coste lineal se multiplica por 4 y uno cuadrático por 16. El reloj de CPU de
    # Windows avanza de 15,6 en 15,6 ms: por debajo de un paso la proporción no dice nada.
    assert tiempos[2] <= 8 * max(tiempos[0], 15_625_000), tiempos


# --- el límite entre los hooks y el otro plugin ---

def codigo_alcanzable(codigo, entrada):
    """El texto de `entrada` y de todo lo que nombra del mismo módulo, directa o indirectamente."""
    definidos = {}
    for nodo in ast.parse(codigo).body:
        for nombre in ([nodo.name] if hasattr(nodo, "name") else
                       [n.id for n in ast.walk(nodo) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store)]):
            definidos[nombre] = nodo
    vistos, pendientes = set(), [entrada]
    while pendientes:
        nombre = pendientes.pop()
        if nombre in definidos and nombre not in vistos:
            vistos.add(nombre)
            pendientes += [n.id for n in ast.walk(definidos[nombre]) if isinstance(n, ast.Name)]
    assert entrada in vistos
    return "\n".join(ast.unparse(definidos[nombre]) for nombre in sorted(vistos))


def test_lo_que_lanzan_los_hooks_para_preguntar_no_puede_usar_la_red():
    """La consulta se elige en la declaración de proveedores: el recorrido estático de los hooks no la ve."""
    egreso = cargar(ROOT / "tests/test_hook_network_egress.py")
    declaracion = ROOT / "skills/knowledge-services/backends/proveedores-sesion.json"
    consultas = [proveedor["consulta"] for proveedor in json.loads(declaracion.read_text(encoding="utf-8"))["proveedores"]
                 if "consulta" in proveedor]
    assert consultas
    for nombre in consultas:
        ruta = str(declaracion.with_name(nombre + ".py"))
        assert not {modulo.split(".")[0] for modulo in egreso._modulos_importados(ruta) - {"urllib.parse"}} & {
            "socket", "urllib", "http", "ssl", "requests", "httpx", "asyncio"}   # urllib.parse solo trocea texto
        assert not egreso._egress_por_ast(ruta)
        codigo = codigo_alcanzable(egreso._codigo(ruta), "estado_de_sesion")
        assert "'status'" in codigo and "Popen" in codigo   # el recorrido llega hasta el lanzador
        assert "--online" not in codigo and "'call'" not in codigo and "'token'" not in codigo


# --- hooks reales de los dos plugins ---

REAL = os.environ.get("CUSTOM_AGENTS_KAIROS_MEM_DIR")


@con_node
@pytest.mark.skipif(not REAL, reason="CUSTOM_AGENTS_KAIROS_MEM_DIR no apunta a una copia de kairos-mem")
@pytest.mark.parametrize("ejecutado,entradas", [(True, 0), (False, 1)], ids=["capturada", "no_capturada"])
def test_con_los_hooks_reales_de_los_dos_plugins_hay_una_sola_captura(proyecto, tmp_path, ejecutado, entradas):
    binario = Path(REAL) / "bin/kairos-mem.mjs"
    entorno = hooks.env_de(proyecto, tmp_path)
    casa = str(tmp_path / "home")
    entorno.update({clave: casa for clave in ("HOME", "USERPROFILE", "LOCALAPPDATA", "APPDATA", "XDG_STATE_HOME",
                                              "XDG_CONFIG_HOME", "CLAUDE_CONFIG_DIR", "CODEX_HOME")},
                   KAIROS_MEM_BIN=str(binario), PATH=entorno["PATH"] + os.pathsep + str(Path(NODE).parent))
    comun = {"session_id": SID, "cwd": str(proyecto), "transcript_path": str(proyecto / "no-existe.jsonl")}
    for evento, propio, datos in (
            ("SessionStart", None, {"source": "startup"}),
            ("UserPromptSubmit", "user-prompt-capture.sh", {"prompt": "Consultar el estado del plan"}),
            ("SessionEnd", "session-journal.sh", {"reason": "other"})):
        carga = {**comun, "hook_event_name": evento, **datos}
        if ejecutado:
            subprocess.run([NODE, str(binario), "hook", "--runtime", "claude", "--event", evento], env=entorno,
                           cwd=proyecto, input=json.dumps(carga), text=True, encoding="utf-8", capture_output=True,
                           timeout=60, check=True)
        if propio:
            assert hooks.lanzador(propio, carga, entorno)[0] == 0
    assert len(hooks.outbox_pendientes(proyecto)) == 1
    codigo, _, errores = hooks.replay(proyecto, entorno)
    assert codigo == 0, errores
    assert len(hooks.entradas_journal(proyecto)) == entradas
