"""Contrato de captura y conciliación con proyectos y episodios sintéticos."""

import json
import os
import re
import socket
import time
from collections import Counter, deque
from contextlib import contextmanager
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock
from uuid import UUID

import pytest

from fixtures.consumidor_falso import ConsumidorFalso, identidad
from fixtures.mcp_fake_server import mcp_fake_server
from fixtures.reloj_inspeccion import parar_reloj_de_inspeccion
from test_delivery import PENDIENTE, Reloj, registro
from test_kairos_episodios import (
    ASSETS, HERE, MARKER, OBSERVATION, SUMMARY, adapter, assert_event_contract, datetime_py310, load_module, read_json,
)
from test_kairos_salud import READ, TOOLS, WRITE, FixtureCredentials, config


FECHA = "2026-12-01T15:00:00Z"
SESION = "sesion-ficticia-t20"
RESUMEN = "La sesión de prueba verificó un reintento."
DESTINO = "episodios"
PERFIL = read_json(ASSETS / "mcp-fixture.json")


@pytest.fixture(autouse=True)
def restringir_red(monkeypatch):
    resolve = socket.getaddrinfo

    def resolver(host, *args, **kwargs):
        assert host == "127.0.0.1", "Solo se permite resolver el servidor falso"
        return resolve(host, *args, **kwargs)

    def restringir(connect):
        def conectar(sock, address):
            assert address[0] == "127.0.0.1", "Solo se permite conectar al servidor falso"
            return connect(sock, address)
        return conectar

    monkeypatch.setattr(socket, "getaddrinfo", resolver)
    monkeypatch.setattr(socket.socket, "connect", restringir(socket.socket.connect))
    monkeypatch.setattr(socket.socket, "connect_ex", restringir(socket.socket.connect_ex))


@pytest.fixture
def reloj_simulado(monkeypatch):
    reloj = Reloj()
    monkeypatch.setattr(time, "time", reloj.time)
    return reloj


@pytest.fixture
def proyecto(config, monkeypatch):
    root = Path(config["_root"])
    monkeypatch.chdir(root)
    return root


@pytest.fixture
def cli():
    return load_module("prueba_sync_episodica", HERE / "episodic-sync.py")


@pytest.fixture
def ejecutar(capsys, proyecto, cli):
    def run(*args):
        code = cli.main(["--backend", DESTINO, *args])
        stdout, stderr = capsys.readouterr()
        return code, stdout + stderr

    return run


@pytest.fixture
def adaptador_cli(cli, adapter, monkeypatch):
    sync = cli._cargar_sync()
    cargar_por_ruta = sync._cargar_por_ruta

    def cargar(ruta, nombre):
        modulo = cargar_por_ruta(ruta, nombre)
        if nombre == "episodic_sync___init__":
            modulo.cargar_adaptador = lambda *args, **kwargs: adapter
        return modulo

    monkeypatch.setattr(sync, "_cargar_por_ruta", cargar)
    monkeypatch.setattr(cli, "_cargar_sync", lambda: sync)


def taxonomia(root, cfg, tipo="kairos"):
    path = root / ".claude/knowledge-services/taxonomy.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({
        "version": 1,
        "categories": [{"key": "DECISION", "folder": "adr", "min_evidence": "observation"}],
        "backends": {DESTINO: {"type": tipo, "enabled": True,
                              "config": {key: value for key, value in cfg.items() if not key.startswith("_")}}},
    }), encoding="utf-8")


def journal(root, *, fecha=FECHA, session_id=SESION, nombre="sesion-t20"):
    path = root / "docs/knowledge/journal" / f"{nombre}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"---\nfecha: {fecha}\nsession_id: {session_id}\n"
                    f"iniciativa: prueba-t20\nresumen: {RESUMEN}\n"
                    "---\n\n# Sesión de prueba\n", encoding="utf-8")
    return path


def cierre(ocurrencia):
    return {"tarea": "T-01", "estado": "completado", "ocurrencia": ocurrencia,
            "fecha": FECHA, "runtime": "codex"}


def ledger(root, *, hito=True):
    path = root / "docs/roadmap/prueba-t20"
    (path / ".ledger-write").mkdir(parents=True)
    (path / "tasks.md").write_text(
        "# Tareas de prueba\n\n## Fase 1\n\n### T-01 — Medir reintentos\n\n"
        "- **Estado**: completado\n- **Descripción**: Se midió el backoff.\n\n"
        "### T-02 — Caso sin registrar\n\n- **Estado**: completado\n\n"
        "### T-03 — Caso abierto\n\n- **Estado**: borrador\n\n"
        "## Revisión adversarial Fase 1 — intento 1 (T-01)\n\n"
        "**Veredicto del plugin**: limpio\n", encoding="utf-8",
    )
    (path / "retro.md").write_text("# Retro de prueba\n\nMedir detectó el fallo.\n", encoding="utf-8")
    log = path / ".ledger-write/hitos.jsonl"
    if hito:
        log.write_text(json.dumps(cierre(1)) + "\n", encoding="utf-8")
    return log


@contextmanager
def servidor(cfg, *, modo="summary", permite=True, script=None):
    politica = {"project_id": cfg["project_id"], "capture_mode": modo, "capture_allowed": permite}
    tools = [{"name": name, "inputSchema": {"type": "object", "properties": {"project_id": {"type": "string"}}}}
             for name in TOOLS]
    acciones = {
        "capture_policy": [{"result": politica}] * 20,
        "document_manifest": [{"result": {"items": [], "has_more": False, "next_cursor": None}}] * 4,
        **(script or {}),
    }
    with mcp_fake_server(bearer=WRITE.removeprefix("Bearer "), tools=tools, script=acciones,
                         profile=PERFIL) as fake:
        fake.bearer = FixtureCredentials()
        cfg["base_url"] = f"http://127.0.0.1:{fake.port}"
        yield fake


def peticiones(fake, herramienta=None):
    result = []
    for request in fake.requests:
        message = json.loads(request.body)
        if message["method"] == "tools/call" and (
            herramienta is None or message["params"]["name"] == herramienta
        ):
            result.append(request)
    return result


def parametros(request):
    return json.loads(request.body)["params"]


def eventos(fake):
    return [parametros(request)["arguments"]["event"] for request in peticiones(fake, "remember")]


def test_journal_envia_un_resumen_valido(proyecto, config, ejecutar):
    journal(proyecto)
    with servidor(config) as fake:
        taxonomia(proyecto, config)
        code, salida = ejecutar()
        assert code == 0, salida
        code, salida = ejecutar()
        assert code == 0, salida

    enviados = eventos(fake)
    assert len(enviados) == 1, salida
    event, = enviados
    assert event["event_type"] == "summary" and event["generate"] is False
    assert event["session_id"] == SESION and event["agent_id"] == "custom-agents"
    assert all(0 < len(event[field]) <= 200 for field in ("session_id", "agent_id"))
    assert event["payload"]["content"] == RESUMEN and len(event["payload"]["content"]) <= 100_000
    assert 0 < len(event["payload"]["title"]) <= 500
    assert_event_contract(event, SUMMARY)
    calls = peticiones(fake)
    assert parametros(calls[0])["name"] == "capture_policy"
    assert all(request.headers["Authorization"] == WRITE for request in calls)


def test_py310_envia_fecha_de_calendario_del_journal(
    adaptador_cli, datetime_py310, proyecto, config, ejecutar,
):
    journal(proyecto, fecha="2026-12-01")
    with servidor(config) as fake:
        taxonomia(proyecto, config)
        code, salida = ejecutar()

    assert code == 0, salida
    assert [event["occurred_at"] for event in eventos(fake)] == ["2026-12-01T00:00:00Z"]


@pytest.mark.parametrize("cantidad", [2, 8])
def test_no_prepara_sesiones_encoladas_ni_enviadas(
    adaptador_cli, adapter, proyecto, config, ejecutar, reloj_simulado, monkeypatch, cantidad,
):
    for i in range(cantidad):
        nombre = f"sesion-fix1-{i}"
        journal(proyecto, session_id=nombre, nombre=nombre)

    mitad = cantidad // 2
    incierto = {"status": 504, "body": "Gateway Timeout"}
    with servidor(config, script={"remember": [incierto] * mitad}):
        taxonomia(proyecto, config)
        code, salida = ejecutar()
        assert code == 0, salida
        assert f"episodic-sync: {cantidad} episodios preparados" in salida

        reloj_simulado.avanzar(60)
        adapter.drenar_episodios(config, solo_conciliar=True)
        cola = cola_episodica(adapter, config)
        assert len(list(cola.glob("outbox/*.json"))) == mitad
        assert len(list(cola.glob("done/*.manifest.json"))) == mitad

        redactar = Mock(wraps=adapter._redactar_episodio)
        validar = Mock(wraps=adapter._validar_estructura_episodica)
        monkeypatch.setattr(adapter, "_redactar_episodio", redactar)
        monkeypatch.setattr(adapter, "_validar_estructura_episodica", validar)
        code, salida = ejecutar()

    assert code == 0, salida
    assert (redactar.call_count, validar.call_count,
            "episodic-sync: 0 episodios preparados" in salida) == (0, 0, True), salida


@pytest.mark.parametrize(("modo", "diagnostico"), [
    ("off", "captura del proyecto está apagada"),
    ("summary", "falta `write`"),
])
def test_captura_denegada_conserva_el_journal_y_explica_el_motivo(
    adapter, proyecto, config, ejecutar, modo, diagnostico,
):
    local = journal(proyecto)
    original = local.read_bytes()
    with servidor(config, modo=modo, permite=False) as fake:
        taxonomia(proyecto, config)
        ejecutar()
        sondeos = peticiones(fake, "capture_policy")
        assert sondeos and all(request.headers["Authorization"] == WRITE for request in sondeos)
        assert not eventos(fake)
        assert local.read_bytes() == original
        assert not list(proyecto.rglob("outbox/*.json"))
        captura = next(row for row in adapter.health(config)["capacidades"] if row["nombre"] == "captura")
    assert diagnostico in captura["detalle"]


def test_sin_clave_de_escritura_no_llama_herramientas_de_escritura(proyecto, config, ejecutar):
    journal(proyecto)
    del config["write_key_file"]
    with servidor(config) as fake:
        taxonomia(proyecto, config)
        _, salida = ejecutar()
    assert "sin clave de escritura" in salida.lower(), salida
    assert not peticiones(fake, "remember")
    assert all(request.headers["Authorization"] == READ for request in peticiones(fake))


def test_dry_run_anticipa_la_captura_sin_escribir(proyecto, config, ejecutar):
    journal(proyecto)
    with servidor(config) as fake:
        taxonomia(proyecto, config)
        code, salida = ejecutar("--dry-run")
    assert code == 0 and re.search(r"sesi[oó]n", salida, re.IGNORECASE), salida
    assert not eventos(fake)
    assert not list(proyecto.rglob("outbox/*.json"))


def test_cierre_veredicto_y_retro_son_idempotentes_y_reabrir_cambia_identidad(
    proyecto, config, ejecutar,
):
    config["journal"] = False
    hitos = ledger(proyecto)
    with servidor(config) as fake:
        taxonomia(proyecto, config)
        code, salida = ejecutar()
        assert code == 0, salida
        primeros = eventos(fake)
        assert len(primeros) == 3, salida
        mapeo = Counter((event["event_type"], event["payload"]["structured"]["type"]) for event in primeros)
        assert mapeo == {("note", "change"): 1, ("note", "decision"): 1, ("learning", "discovery"): 1}
        assert all(event["version"] == 1 for event in primeros)
        for event in primeros:
            assert_event_contract(event, OBSERVATION)
            assert "Caso sin registrar" not in event["payload"]["content"]
            assert "Caso abierto" not in event["payload"]["content"]

        assert ejecutar()[0] == 0
        assert eventos(fake) == primeros
        reapertura = {**cierre(1), "estado": "en-progreso"}
        with hitos.open("a", encoding="utf-8") as log:
            for record in (reapertura, cierre(2)):
                log.write(json.dumps(record) + "\n")
        code, salida = ejecutar()
        assert code == 0 and "Conflicting event or version" not in salida, salida
        nuevos = eventos(fake)
        assert len(nuevos) == 4, salida
        nuevo = nuevos[-1]
        assert (nuevo["version"], nuevo["event_type"], nuevo["payload"]["structured"]["type"]) == (1, "note", "change")
        assert all(nuevo[key] not in {event[key] for event in primeros} for key in ("item_id", "event_id"))
        assert UUID(nuevo["item_id"]).version == 5
        assert nuevo["event_id"] in fake.writes["remember"].__self__.events


def episodio(**fields):
    return {"tipo": "sesion", "fecha": FECHA, "session_id": SESION, "id_entrada": "sesion-t20",
            "resumen": RESUMEN, **fields}


def cola_episodica(adapter, cfg):
    return adapter._cola_destino(Path(cfg["_root"]), cfg, "episodica")


def encolar(adapter, cfg, episodio_local=None):
    adapter.capturar([episodio_local or episodio()], cfg)
    ruta, = cola_episodica(adapter, cfg).glob("outbox/*.json")
    cuerpo = read_json(ruta)
    return cuerpo, json.loads(cuerpo["cuerpo"])["params"]["arguments"]["event"]


def drenar(adapter, cfg, reloj):
    _, huella = adapter._cliente_escritura(cfg)
    consumidor = SimpleNamespace(estado_remoto=adapter.estado_remoto, enviar=adapter.enviar)
    return adapter._motor_entrega().drenar(cola_episodica(adapter, cfg), consumidor,
                                          dict(cfg, huella_credencial=huella), reloj, 10, 5)


def test_timeout_respeta_60_s_y_reenvia_los_mismos_bytes_aunque_cambie_la_redaccion(
    adapter, config, reloj_simulado, monkeypatch,
):
    local = episodio(resumen="password=valor-ficticio-t20")
    with servidor(config, script={"remember": [{"status": 504, "body": "Gateway Timeout"}]}) as fake:
        cuerpo, event = encolar(adapter, config, local)
        assert MARKER in event["payload"]["content"] and "valor-ficticio-t20" not in cuerpo["cuerpo"]
        drenar(adapter, config, reloj_simulado)
        primero = peticiones(fake, "remember")
        assert [request.body for request in primero] == [cuerpo["cuerpo"].encode("utf-8")]

        redactar = adapter._redactar_episodio

        def nuevos_patrones(value, path):
            result = redactar(value, path)
            return result.replace(MARKER, "[CAMBIO]") if isinstance(result, str) else result

        monkeypatch.setattr(adapter, "_redactar_episodio", nuevos_patrones)
        adapter.capturar([local], config)
        reloj_simulado.avanzar(59)
        antes = peticiones(fake)
        drenar(adapter, config, reloj_simulado)
        assert peticiones(fake) == antes, "Se concilió o reenvió dentro de la ventana de incertidumbre"
        reloj_simulado.avanzar(1)
        drenar(adapter, config, reloj_simulado)
        nuevos = [parametros(request) for request in peticiones(fake)[len(antes):]]
        assert [call["name"] for call in nuevos[:2]] == ["event_status", "remember"]
        assert nuevos[0]["arguments"] == {"project_id": config["project_id"], "event_id": event["event_id"]}
        assert [request.body for request in peticiones(fake, "remember")] == [primero[0].body] * 2


@pytest.mark.parametrize(("mensaje", "esperado"), [
    ("Resource not found", "configuracion"),
    ("Operation not permitted", "configuracion"),
    ("Memory service temporarily unavailable", "transitorio"),
])
def test_iserror_en_event_status_no_es_ausencia(adapter, config, mensaje, esperado):
    with servidor(config, script={"event_status": [{"error": f"Error executing tool event_status: {mensaje}"}]}) as fake:
        cuerpo, _ = encolar(adapter, config)
        resultado = adapter.estado_remoto(cuerpo, config)
    assert resultado["status"] == esperado, resultado
    assert len(peticiones(fake, "event_status")) == 1
    assert not eventos(fake)


def estado_evento(event, *, estado="accepted", jobs=(), complete=False, error_code=None):
    recibo = {key: event[key] for key in ("event_id", "item_id", "version")}
    recibo["status"] = estado
    if error_code:
        recibo["error_code"] = error_code
    return {"receipt": recibo, "jobs": list(jobs), "complete": complete}


@pytest.mark.parametrize(("estado", "jobs", "esperado"), [
    ("accepted", (), "completo"),
    ("accepted", ("succeeded",), "completo"),
    ("accepted", ("pending",), "pendiente"),
    ("accepted", ("running",), "pendiente"),
    ("accepted", ("unknown",), "pendiente"),
    ("duplicate", (), "terminal"),
    ("no-documentado", (), "permanente"),
])
def test_event_status_decide_por_receipt_y_jobs(adapter, config, estado, jobs, esperado):
    with servidor(config) as fake:
        cuerpo, event = encolar(adapter, config)
        remoto = estado_evento(event, estado=estado, jobs=[{"state": job} for job in jobs],
                               complete=esperado == "completo")
        fake.script["event_status"] = deque([{"result": remoto}])
        resultado = adapter.estado_remoto(cuerpo, config)
    assert resultado["status"] == esperado, resultado
    consultas = peticiones(fake, "event_status")
    assert len(consultas) == 1, "No se consultó el estado de la identidad episódica"
    consulta = consultas[0]
    assert parametros(consulta)["arguments"] == {"project_id": config["project_id"], "event_id": event["event_id"]}
    assert consulta.headers["Authorization"] == WRITE


@pytest.mark.parametrize(("estado", "jobs", "codigo"), [
    ("accepted", [{"state": "pending"}, {"state": "failed", "error_code": "embedding_failed"}], "embedding_failed"),
    ("superseded", [], "superseded"),
])
def test_terminal_con_error_code_sale_de_la_cola(
    adapter, config, reloj_simulado, estado, jobs, codigo,
):
    with servidor(config) as fake:
        _, event = encolar(adapter, config)
        fake.script["event_status"] = deque([{"result": estado_evento(event, estado=estado, jobs=jobs)}])
        drenar(adapter, config, reloj_simulado)
        reloj_simulado.avanzar(90_200)
        drenar(adapter, config, reloj_simulado)
    cola = cola_episodica(adapter, config)
    recibos = [read_json(path) for path in cola.glob("done/*.manifest.json")]
    assert [(r["status"], r.get("error_code")) for r in recibos] == [("terminal", codigo)], recibos
    assert len(peticiones(fake, "event_status")) == 1 and not eventos(fake)
    assert not list(cola.glob("outbox/*.json")) and not list(cola.glob("dead-letter/*.json"))


def test_remember_con_captura_apagada_retiene_en_configuracion(adapter, config, reloj_simulado):
    error = {"error": "Error executing tool remember: Capture is disabled for this project"}
    with servidor(config, script={"remember": [error]}) as fake:
        encolar(adapter, config)
        informe = drenar(adapter, config, reloj_simulado)
    assert informe["motivo"] == "configuracion", informe
    assert len(eventos(fake)) == 1
    cola = cola_episodica(adapter, config)
    assert len(list(cola.glob("outbox/*.json"))) == 1
    assert not list(cola.glob("dead-letter/*")) and not list(cola.glob("done/*"))


def test_politica_apagada_permite_conciliar_un_evento_ya_encolado(
    adapter, proyecto, config, ejecutar,
):
    journal(proyecto)
    with servidor(config, modo="off", permite=False) as fake:
        taxonomia(proyecto, config)
        _, event = encolar(adapter, config)
        fake.script["event_status"] = deque([{
            "result": estado_evento(event, complete=True),
        }])
        ejecutar()
        cola = cola_episodica(adapter, config)
        completados = [read_json(path)["status"] for path in cola.glob("done/*.manifest.json")]
    assert completados == ["completo"]
    assert len(peticiones(fake, "event_status")) == 1 and not eventos(fake)
    assert not list(cola.glob("outbox/*.json"))


def dejar_pendiente(motor, cola, previsto, reloj):
    consumidor = ConsumidorFalso()
    consumidor.programar("estado", identidad(previsto), PENDIENTE)
    motor.drenar(cola, consumidor, {"huella_credencial": "fixture-pendiente"}, reloj, 10, 5)


def pendiente_episodico(adapter, config, reloj):
    cuerpo, _ = encolar(adapter, config)
    dejar_pendiente(adapter._motor_entrega(), cola_episodica(adapter, config), cuerpo, reloj)


def test_status_muestra_cierres_sin_hito_y_pendientes_antiguos(
    adapter, proyecto, config, ejecutar, reloj_simulado, adaptador_cli, monkeypatch,
):
    parar_reloj_de_inspeccion(adapter, monkeypatch)
    ledger(proyecto)
    with servidor(config) as fake:
        taxonomia(proyecto, config)
        pendiente_episodico(adapter, config, reloj_simulado)
        reloj_simulado.avanzar(90_200)
        code, salida = ejecutar("--status")
    assert code == 0, salida
    assert "T-02" in salida and "T-01" not in salida and "T-03" not in salida, salida
    assert re.search(r"pendiente[^\n]*\b25\s*h", salida, re.IGNORECASE), salida
    assert not eventos(fake)


def test_doctor_lee_la_cola_episodica_sin_colision_con_knowledge_sync(
    adapter, proyecto, config, reloj_simulado, monkeypatch,
):
    parar_reloj_de_inspeccion(adapter, monkeypatch)
    config["project_id"] = DESTINO
    motor = adapter._motor_entrega()
    documental = proyecto / ".claude/knowledge-services/_sync-outbox" / DESTINO
    cuerpo = registro()
    motor.encolar(documental, identidad(cuerpo), cuerpo)
    dejar_pendiente(motor, documental, cuerpo, reloj_simulado)
    reloj_simulado.avanzar(90_200)
    with servidor(config):
        assert adapter._fila_entrega(config, float("inf")) is None, "M8 leyó la cola de knowledge-sync"
        pendiente_episodico(adapter, config, reloj_simulado)
        reloj_simulado.avanzar(90_200)
        fila = adapter._fila_entrega(config, float("inf"))
    assert fila and "pendiente" in fila["detalle"].lower()
    assert cola_episodica(adapter, config) != documental


def test_el_productor_encola_un_lote_con_una_conexion_y_una_transaccion(adapter, config, monkeypatch):
    sqlite = adapter._motor_entrega().sqlite3
    conectar = sqlite.connect
    consultas = []

    def conexion_contada(*args, **kwargs):
        connection = conectar(*args, **kwargs)
        consultas.append([])
        connection.set_trace_callback(consultas[-1].append)
        return connection

    monkeypatch.setattr(sqlite, "connect", conexion_contada)
    lote = [episodio(id_entrada=f"sesion-t20-{i}") for i in range(8)]
    with servidor(config):
        adapter.capturar(lote, config)

    assert len(list(cola_episodica(adapter, config).glob("outbox/*.json"))) == len(lote)
    transacciones = sum(sql.upper().startswith("BEGIN") for statements in consultas for sql in statements)
    confirmaciones = sum(sql.upper() == "COMMIT" for statements in consultas for sql in statements)
    assert (len(consultas), transacciones, confirmaciones) == (1, 1, 1)


def adaptador_local(tmp_path, captura):
    directorio = tmp_path / "adaptadores"
    directorio.mkdir()
    archivo = directorio / "memoria_local.py"
    source = "\n".join(f"def {name}(*args): pass" for name in ("health", "plan", "apply", "verify", "rebuild", "revoke"))
    if captura:
        source += """
import json
from pathlib import Path

def capturar(episodios, cfg):
    Path(cfg["_root"], "capturados.json").write_text(json.dumps(list(episodios)), encoding="utf-8")
    return {"ok": True, "encolados": [], "fallos": []}
"""
    archivo.write_text(source, encoding="utf-8")
    return directorio


def test_entrega_episodios_neutros_a_un_adaptador_no_mcp(tmp_path, proyecto, ejecutar):
    journal(proyecto)
    ledger(proyecto)
    taxonomia(proyecto, {"journal": True, "hitos": True}, tipo="memoria-local")
    adaptadores = adaptador_local(tmp_path, True)
    code, salida = ejecutar("--backends-dir", str(adaptadores))
    capturados = proyecto / "capturados.json"
    assert code == 0 and capturados.exists(), salida
    episodes = read_json(capturados)
    sesiones = [item for item in episodes if item["tipo"] == "sesion"]
    assert [(item["session_id"], item["resumen"]) for item in sesiones] == [(SESION, RESUMEN)]
    assert {item["origen"] for item in episodes if item["tipo"] == "hito"} == {"tarea", "veredicto", "retro"}
    assert not re.search(r"session-summary\.v1|observation\.v1|remember|event_status|capture_policy|kairos",
                         json.dumps(episodes), re.IGNORECASE)


def test_un_adaptador_sin_capturar_informa_sin_fallar(tmp_path, proyecto, ejecutar):
    taxonomia(proyecto, {}, tipo="memoria-local")
    adaptadores = adaptador_local(tmp_path, False)
    code, salida = ejecutar("--backends-dir", str(adaptadores))
    assert code == 0 and "no captura" in salida.lower(), salida


@pytest.mark.parametrize("campo_ausente", ["permitida", "detalle", "conciliar"])
def test_una_politica_de_captura_incompleta_avisa_y_deja_los_episodios_en_local(
    tmp_path, cli, capsys, campo_ausente,
):
    sesion = journal(tmp_path)
    antes = sesion.read_bytes()
    taxonomia(tmp_path, {"journal": True}, tipo="memoria-local")
    adaptadores = adaptador_local(tmp_path, True)
    politica = {"permitida": False, "detalle": "Captura desactivada", "conciliar": False}
    del politica[campo_ausente]
    with (adaptadores / "memoria_local.py").open("a", encoding="utf-8") as adaptador:
        adaptador.write(f"""

def politica_captura(cfg):
    return {politica!r}

def drenar_episodios(cfg, *, solo_conciliar=False):
    Path(cfg["_root"], "drenado").touch()
    return {{}}
""")

    code = cli.main(["--backend", DESTINO, "--root", str(tmp_path), "--backends-dir", str(adaptadores)])
    _, aviso = capsys.readouterr()

    assert code == 0, aviso
    assert "KeyError" not in aviso and "Traceback" not in aviso, aviso
    assert re.search(rf"{campo_ausente}|pol[ií]tica.*(?:incomplet|inv[aá]lid)", aviso, re.IGNORECASE), aviso
    assert not (tmp_path / "capturados.json").exists()
    assert not (tmp_path / "drenado").exists()
    assert sesion.read_bytes() == antes
