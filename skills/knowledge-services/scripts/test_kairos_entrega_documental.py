"""T-15: conciliación documental y entrega con el motor y un MCP en loopback."""

import importlib.util
import json
import socket
import time
from contextlib import contextmanager
from functools import partial
from hashlib import sha256
from pathlib import Path
from threading import Event
from types import SimpleNamespace
from uuid import NAMESPACE_URL, uuid5

import pytest

from fixtures import mcp_fake_server as mcp_fake


BACKENDS = Path(__file__).resolve().parents[1] / "backends"
PROJECT = "proyecto-fixture"
WRITE_KEY = "fixture-document-write"
OTHER_ACTOR_KEY = "fixture-document-other-actor"
POLICY = {"project_id": PROJECT, "capture_mode": "off", "capture_allowed": False}
CONFLICT = "Error executing tool publish_document: Conflicting event or version"
UNAVAILABLE = "Error executing tool publish_document: Memory service temporarily unavailable"
CONTENT = "Café de prueba.\n"
SOURCE_HASH = sha256(CONTENT.encode()).hexdigest()
DOCUMENT_ID = str(uuid5(NAMESPACE_URL, f"custom-agents:{PROJECT}/fixture-entrada#g1"))


@pytest.fixture(scope="module")
def adapter():
    spec = importlib.util.spec_from_file_location("fixture_kairos_delivery", BACKENDS / "kairos.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_rechazo_privacidad_422_no_se_reintenta_sin_correccion(adapter):
    failure = dict(status="fallo", http_status=422, error="http_error")
    for tool in ("publish_document", "record_event"):
        result = adapter._fallo_documental(failure, tool, escritura=True)
        assert result["status"] == "permanente" and result["http_status"] == 422
        assert "corrige" in result["causa"].lower()


@pytest.fixture(scope="module")
def sync():
    spec = importlib.util.spec_from_file_location("fixture_knowledge_sync", Path(__file__).with_name("knowledge-sync.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.main


@pytest.fixture(autouse=True)
def loopback_only(monkeypatch):
    def guarded_connector(connect):
        def guarded(sock, address):
            assert address[0] == "127.0.0.1", f"Destino fuera del servidor falso: {address[0]}"
            return connect(sock, address)
        return guarded

    monkeypatch.setattr(socket.socket, "connect", guarded_connector(socket.socket.connect))
    monkeypatch.setattr(socket.socket, "connect_ex", guarded_connector(socket.socket.connect_ex))


@pytest.fixture
def config(tmp_path, adapter):
    project = tmp_path / "project"
    project.mkdir()
    keys = tmp_path / "keys"
    adapter._motor_entrega()._ruta_estado_privada(keys)
    read_key, write_key = keys / "read.key", keys / "write.key"
    for path, key in ((read_key, "fixture-document-read"), (write_key, WRITE_KEY)):
        path.write_text(key, encoding="ascii")
        path.chmod(0o600)
    return {"_root": str(project), "project_id": PROJECT, "read_key_file": str(read_key),
            "write_key_file": str(write_key), "huella_credencial": sha256(WRITE_KEY.encode()).hexdigest()}


@pytest.fixture
def clock(monkeypatch):
    class Clock:
        now = 1_800_000_000

        def time(self):
            return self.now

        def monotonic(self):
            return self.now - 1_800_000_000

        def advance(self, seconds):
            self.now += seconds

    clock = Clock()
    monkeypatch.setattr(time, "time", clock.time)
    return clock


@pytest.fixture(autouse=True)
def reloj_documental(adapter, sync, monkeypatch, request):
    if request.node.get_closest_marker("serie"):
        return time

    now = time.monotonic()

    def monotonic():
        return now

    def advance(seconds):
        nonlocal now
        now += seconds

    # Los plazos monotónicos y el backoff de `clock` avanzan por separado.
    reloj = SimpleNamespace(monotonic=monotonic, advance=advance, time=lambda: time.time())

    def patch_clock(module):
        monkeypatch.setattr(module, "monotonic", reloj.monotonic)
        monkeypatch.setattr(module, "time", reloj)
        mcp, _ = module._recursos_mcp()
        monkeypatch.setattr(mcp, "monotonic", reloj.monotonic)
        motor = module._motor_entrega()
        monkeypatch.setattr(motor, "estado", partial(motor.estado, reloj=reloj))
        return module

    patch_clock(adapter)
    # El CLI vuelve a cargar el adaptador en cada llamada, incluso con la caché en disco.
    load = sync.__globals__["_cargar_por_ruta"]

    def load_with_clock(path, name):
        module = load(path, name)
        if name == "ks_backends_init":
            load_adapter = module.cargar_adaptador

            def load_fresh_adapter(*args, **kwargs):
                return patch_clock(load_adapter(*args, **kwargs))

            module.cargar_adaptador = load_fresh_adapter
        return module

    monkeypatch.setitem(sync.__globals__, "_cargar_por_ruta", load_with_clock)
    return reloj


@contextmanager
def destination(config, *, script=None, **options):
    profile = json.loads((BACKENDS / "kairos_assets/mcp-fixture.json").read_text(encoding="utf-8"))
    script = {"capture_policy": [{"result": POLICY}] * 8, **(script or {})}
    with mcp_fake.mcp_fake_server(bearer=WRITE_KEY, script=script, profile=profile, **options) as server:
        yield server, {**config, "base_url": f"http://127.0.0.1:{server.port}/mcp/"}


def record(version=1, operation="publish"):
    arguments = {"project_id": PROJECT}
    if operation == "publish":
        arguments["document"] = {
            "document_id": DOCUMENT_ID, "version": version, "title": "Café de prueba",
            "content": CONTENT, "category": "GOTCHA", "tags": ["café", "edición"],
            "source": {"uri": f"custom-agents:{PROJECT}/fixture-entrada#g1", "sha256": SOURCE_HASH},
            "validation": {"status": "validated", "evidence": ["validated_case"],
                           "validated_by": "knowledge-curator"},
        }
    else:
        arguments.update(document_id=DOCUMENT_ID, version=version)
    rpc = {"jsonrpc": "2.0", "id": 2 ** 48 + version, "method": "tools/call",
           "params": {"name": f"{operation}_document", "arguments": arguments}}
    return {"grupo": DOCUMENT_ID, "orden": version, "operacion": operation,
            "revision": sha256(str(version).encode()).hexdigest(),
            "cuerpo": json.dumps(rpc, ensure_ascii=False)}


def remote(version=1, *, source_hash=SOURCE_HASH, deleted=False, jobs=()):
    return {"id": DOCUMENT_ID, "document_id": DOCUMENT_ID, "project_id": PROJECT,
            "version": version, "source_sha256": source_hash, "canonical_hash": "f" * 64,
            "deleted": deleted, "jobs": list(jobs), "untrusted": True}


def job(state, error_code=None):
    return {"id": f"job-{state}", "destination": "embed", "operation": "upsert",
            "state": state, "error_code": error_code}


def calls(server):
    result = []
    for request in server.requests:
        if request.body:
            message = json.loads(request.body)
            if message.get("method") == "tools/call":
                result.append((message["params"], request))
    return result


def called_tools(server):
    return [params["name"] for params, _ in calls(server)]


def call_adapter(adapter, method, *args):
    operation = getattr(adapter, method, None)
    assert callable(operation), f"Falta {method} en el consumidor documental"
    return operation(*args)


def enqueue(adapter, cfg, envelope):
    motor = adapter._motor_entrega()
    queue = adapter._cola_documental(Path(cfg["_root"]), cfg)
    key = f"{envelope['grupo']}@v{envelope['orden']}#{envelope['operacion']}"
    return queue, Path(motor.encolar(queue, key, envelope))


def drain(adapter, queue, cfg, clock, **limits):
    for operation in ("enviar", "estado_remoto", "probar_acceso"):
        assert callable(getattr(adapter, operation, None)), f"Falta {operation} para drenar con Kairos"
    return adapter._motor_entrega().drenar(queue, adapter, cfg, clock, max_registros=10,
                                           max_segundos=5, **limits)


def queue_counts(adapter, queue):
    counts = adapter._motor_entrega().outbox.estado(str(queue))
    return tuple(counts[state] for state in ("outbox", "done", "dead-letter"))


@pytest.mark.parametrize("local_version,operation,response,expected,error_code", [
    pytest.param(1, "publish", remote(), "completo", None, id="sin-jobs"),
    pytest.param(1, "publish", remote(jobs=[job("succeeded")]), "completo", None, id="jobs-succeeded"),
    pytest.param(1, "publish", remote(jobs=[job("pending")]), "pendiente", None, id="job-pending"),
    pytest.param(1, "publish", remote(jobs=[job("running")]), "pendiente", None, id="job-running"),
    pytest.param(1, "publish", remote(jobs=[job("unknown")]), "pendiente", None, id="job-unknown"),
    pytest.param(1, "publish", remote(jobs=[job("pending"), job("failed", "superseded")]),
                 "terminal", "superseded", id="failed-gana-a-pending"),
    pytest.param(1, "publish", remote(source_hash="e" * 64), "permanente", None, id="otro-source-hash"),
    pytest.param(2, "publish", remote(), "ausente", None, id="predecesora-publicacion"),
    pytest.param(2, "revoke", remote(), "ausente", None, id="predecesora-revocacion"),
    pytest.param(1, "publish", remote(2), "terminal", None, id="superada-publicacion"),
    pytest.param(1, "revoke", remote(2), "terminal", None, id="superada-revocacion"),
    pytest.param(1, "publish", remote(2, deleted=True), "terminal", None, id="lapida-publicacion"),
    pytest.param(1, "revoke", remote(2, deleted=True), "completo", None, id="lapida-revocacion"),
])
def test_tabla_document_status(adapter, config, local_version, operation, response, expected, error_code):
    with destination(config, script={"document_status": [{"result": response}]}) as (server, cfg):
        result = call_adapter(adapter, "estado_remoto", record(local_version, operation), cfg)

    assert result["status"] == expected
    if error_code is not None:
        assert result["error_code"] == error_code
    assert [(params, request.headers["Authorization"]) for params, request in calls(server)] == [
        ({"name": "document_status", "arguments": {"project_id": PROJECT, "document_id": DOCUMENT_ID}},
         f"Bearer {WRITE_KEY}")
    ]


@pytest.mark.parametrize("operation", ["publish", "revoke"])
@pytest.mark.parametrize("proof,expected", [
    pytest.param("matching", "ausente", id="acceso-probado"),
    pytest.param(None, "configuracion", id="sin-acceso"),
    pytest.param("other-key", "configuracion", id="otra-huella"),
    pytest.param("other-project", "configuracion", id="otro-proyecto"),
])
def test_resource_not_found_depende_de_la_pareja_credencial_proyecto(adapter, config, operation, proof, expected):
    with destination(config) as (server, cfg):
        identities = {"matching": (cfg["huella_credencial"], PROJECT),
                      "other-key": ("otra-huella", PROJECT),
                      "other-project": (cfg["huella_credencial"], "otro-proyecto")}
        if proof is not None:
            cfg["acceso_probado"] = lambda fingerprint, project: (fingerprint, project) == identities[proof]
        result = call_adapter(adapter, "estado_remoto", record(operation=operation), cfg)

    assert result["status"] == expected
    assert called_tools(server) == ["document_status"]


@pytest.mark.parametrize("operation", ["publish", "revoke"])
@pytest.mark.parametrize("predecessor_dead", [False, True], ids=["en-cola", "en-dead-letter"])
def test_hueco_de_version_nunca_autoriza_envio(adapter, config, operation, predecessor_dead):
    with destination(config, script={"document_status": [{"result": remote(1)}]}) as (server, cfg):
        queue, predecessor = enqueue(adapter, cfg, record(2))
        if predecessor_dead:
            outbox = adapter._motor_entrega().outbox
            claimed = outbox.reclamar(str(queue), clave=predecessor.stem)
            outbox.dead_letter(claimed, "La versión predecesora falló")
        successor = record(3, operation)
        enqueue(adapter, cfg, successor)
        result = call_adapter(adapter, "estado_remoto", successor, cfg)

    assert result["status"] == ("permanente" if predecessor_dead else "pendiente")
    assert called_tools(server) == ["document_status"]


@pytest.mark.parametrize("action,expected", [
    pytest.param({"result": POLICY}, "completo", id="acceso-con-captura-apagada"),
    pytest.param({"error": "Error executing tool capture_policy: Resource not found"},
                 "configuracion", id="proyecto-inaccesible"),
    pytest.param({"error": "Error executing tool capture_policy: Operation not permitted"},
                 "configuracion", id="permiso-denegado"),
])
def test_probar_acceso_usa_capture_policy_con_clave_de_escritura(adapter, config, action, expected):
    with destination(config, script={"capture_policy": [action]}) as (server, cfg):
        result = call_adapter(adapter, "probar_acceso", cfg)

    assert result["status"] == expected
    assert [(params, request.headers["Authorization"]) for params, request in calls(server)] == [
        ({"name": "capture_policy", "arguments": {"project_id": PROJECT}}, f"Bearer {WRITE_KEY}")
    ]


def test_motor_sonda_el_acceso_y_respeta_su_presupuesto(adapter, config, clock):
    with destination(config) as (server, cfg):
        queue, _ = enqueue(adapter, cfg, record())
        first = drain(adapter, queue, cfg, clock, max_llamadas=1)
        assert first["llamadas"] == 1
        assert called_tools(server) == ["capture_policy"]
        assert queue_counts(adapter, queue) == (1, 0, 0)
        drain(adapter, queue, cfg, clock)

    assert called_tools(server) == ["capture_policy", "capture_policy", "document_status", "publish_document"]


def test_sonda_denegada_retiene_el_sobre_sin_consultarlo(adapter, config, clock):
    script = {"capture_policy": [{"error": "Error executing tool capture_policy: Resource not found"}]}
    with destination(config, script=script) as (server, cfg):
        queue, path = enqueue(adapter, cfg, record())
        original = path.read_bytes()
        result = drain(adapter, queue, cfg, clock)

    assert result["motivo"] == "configuracion"
    assert called_tools(server) == ["capture_policy"]
    assert queue_counts(adapter, queue) == (1, 0, 0)
    assert path.read_bytes() == original


def test_job_fallido_sale_de_la_cola_con_error_code(adapter, config, clock):
    response = remote(jobs=[job("running"), job("failed", "indexing_failed")])
    with destination(config, script={"document_status": [{"result": response}]}) as (server, cfg):
        queue, path = enqueue(adapter, cfg, record())
        drain(adapter, queue, cfg, clock)

    assert called_tools(server) == ["capture_policy", "document_status"]
    assert queue_counts(adapter, queue) == (0, 1, 0)
    manifest = json.loads((queue / "done" / f"{path.name}.manifest.json").read_text(encoding="utf-8"))
    assert (manifest["status"], manifest["error_code"]) == ("terminal", "indexing_failed")


def approved_entry(root, *, local_id="fixture-entrada", content=CONTENT):
    relative = f"docs/knowledge/approved/gotchas/{local_id}.md"
    markdown = (f"---\nid: {local_id}\nversion: 1\nestado: aprobado\ncategory: GOTCHA\n"
                "title: Café de prueba\nevidencia: validated_case\nfuentes:\n  - docs/prueba.md\n"
                f"---\n\n{content}")
    approved = root / relative
    approved.parent.mkdir(parents=True, exist_ok=True)
    approved.write_bytes(markdown.encode())
    operation = sha256(f"fixture-approval:{relative}".encode()).hexdigest()
    receipt = root / f"docs/knowledge/candidates/.curation/receipts/{operation}.json"
    receipt.parent.mkdir(parents=True, exist_ok=True)
    receipt.write_text(json.dumps({"operation_id": operation, "status": "complete", "target": relative,
                                   "target_sha256": sha256(approved.read_bytes()).hexdigest()}), encoding="utf-8")
    return relative, markdown


def test_lapida_publica_la_entrada_aprobada_con_una_generacion_nueva(adapter, config, capsys):
    root = Path(config["_root"])
    relative, markdown = approved_entry(root)
    local_id = Path(relative).stem
    approved = root / relative
    local = adapter._motor_entrega()._cargar_compartido("knowledge-local")
    entries, errors = local.index_snapshot([(relative, "gotchas", markdown)],
                                            {"categories": [{"key": "GOTCHA"}]})
    assert not errors
    entry = {**entries[local_id], "id": local_id, "ruta": str(approved), "modo": "full"}

    with destination(config, script={"document_status": [{"result": remote(2, deleted=True)}]}) as (server, cfg):
        tombstone = adapter.apply(adapter.plan([entry], cfg), cfg)
        assert tombstone["estado"] == "encolado"
        queue = adapter._cola_documental(root, cfg)
        assert queue_counts(adapter, queue) == (0, 1, 0)
        republish = adapter.apply(adapter.plan([entry], cfg), cfg)

    documents = [params["arguments"]["document"] for params, _ in calls(server)
                 if params["name"] == "publish_document"]
    uri = f"custom-agents:{PROJECT}/{local_id}#g2"
    assert [(doc["document_id"], doc["version"], doc["source"]["uri"]) for doc in documents] == [
        (str(uuid5(NAMESPACE_URL, uri)), 1, uri)
    ]
    output = capsys.readouterr()
    assert "generaci" in f"{output.out} {output.err} {tombstone} {republish}".casefold()


def configure_sync(cfg):
    root = Path(cfg["_root"])
    approved_entry(root)
    taxonomy = {
        "version": 1, "id_prefix": "fixture",
        "evidence_levels": ["observation", "validated_case"],
        "categories": [{"key": "GOTCHA", "folder": "gotchas", "min_evidence": "observation",
                        "routing": {"fixture": True}}],
        "backends": {"fixture": {"type": "kairos", "enabled": True, "config": {
            key: value for key, value in cfg.items() if key not in ("_root", "huella_credencial")
        }}},
    }
    path = root / ".claude/knowledge-services/taxonomy.json"
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps(taxonomy), encoding="utf-8")
    return root


@pytest.fixture
def run_sync(sync, capsys, reloj_documental):
    def execute(root, *, limit=5):
        started = reloj_documental.monotonic()
        status = sync(["--backend", "fixture", "--root", str(root), "--json"])
        elapsed = reloj_documental.monotonic() - started
        output = capsys.readouterr()
        assert status == 0, output.err
        assert elapsed < limit, f"El sync tardó {elapsed:.2f} s, por encima de {limit} s"
        return json.loads(output.out)["apply"]

    return execute


def assert_deferred(adapter, root, queue, clock, delay):
    outbox = adapter._motor_entrega().outbox
    assert queue_counts(adapter, queue) == (1, 0, 0)
    assert outbox.estado(str(queue))["en_backoff"] == 1, "El sync no aplicó el backoff documental"
    pending, = (queue / "outbox").glob("*.json")
    sidecar = json.loads(pending.with_suffix(".json.intentos").read_bytes())
    assert sidecar == {"intentos": 0, "no_antes_de": clock.time() + delay}
    assert outbox.estado(str(root / ".claude/knowledge-services/_sync-outbox/fixture"))["dead-letter"] == 0
    return pending.read_bytes()


def assert_plazo_diferido(code, output):
    assert (code, "Traceback" in output.err, "_PlazoDocumental" in output.err) == (0, False, False), output.err


def reanudar_sobre(queue, clock, original):
    pendientes = list((queue / "outbox").glob("*.json"))
    assert len(pendientes) == 1 and not list((queue / "processing").glob("*.json"))
    pendiente = pendientes[0]
    assert pendiente.read_bytes() == original
    sidecar = json.loads(pendiente.with_suffix(".json.intentos").read_bytes())
    assert sidecar["intentos"] == 0
    assert not list((queue / "dead-letter").glob("*.json"))
    clock.advance(max(0, sidecar["no_antes_de"] - clock.time()))
    return pendiente


@pytest.mark.parametrize("punto", [
    "testigo-antes-del-post", "confirmacion-tras-el-post", "limpieza-tras-rechazo",
    "aprobacion-obsoleta", "lapida-al-conciliar",
])
def test_plazo_en_el_estado_local_de_publicacion(
    adapter, config, clock, sync, capsys, monkeypatch, reloj_documental, punto,
):
    busy = {"error": "Error executing tool publish_document: The store is busy; retry shortly"}
    script = {}
    if punto in ("limpieza-tras-rechazo", "aprobacion-obsoleta"):
        script["publish_document"] = [busy]
    if punto == "lapida-al-conciliar":
        script["document_status"] = [{"result": remote(deleted=True)}] * 2
    with destination({**config, "write_timeout_ms": 1000}, script=script) as (server, cfg):
        root = configure_sync(cfg)
        queue = adapter._cola_documental(root, cfg)
        args = ["--backend", "fixture", "--root", str(root), "--json"]
        if punto == "aprobacion-obsoleta":
            assert_plazo_diferido(sync(args), capsys.readouterr())
            (root / "docs/knowledge/approved/gotchas/fixture-entrada.md").unlink()
            clock.advance(61)
        start = len(calls(server))
        state_io = type(adapter._io_versiones())
        write, locked = state_io.write, state_io.locked
        originales = []

        def agotar(fin):
            reclamados = list((queue / "processing").glob("*.json"))
            assert len(reclamados) == 1 and fin > reloj_documental.monotonic()
            originales.append(reclamados[0].read_bytes())
            reloj_documental.advance(fin - reloj_documental.monotonic())

        def escribir(io, path, raw, deadline, *args, **kwargs):
            escritura = {".retry": "aprobacion-obsoleta", ".deleted": "lapida-al-conciliar"}.get(path.suffix)
            if path.suffix == ".publication":
                escritura = "testigo-antes-del-post" if len(json.loads(raw)) == 3 else "confirmacion-tras-el-post"
            if escritura == punto and not originales:
                agotar(deadline)
            return write(io, path, raw, deadline, *args, **kwargs)

        def bloquear(io, path, deadline, initialize, *args, **kwargs):
            if punto == "limpieza-tras-rechazo" and not originales and path.name == ".versiones" and not initialize:
                agotar(deadline)
            return locked(io, path, deadline, initialize, *args, **kwargs)

        with monkeypatch.context() as patch:
            patch.setattr(state_io, "write", escribir)
            patch.setattr(state_io, "locked", bloquear)
            code = sync(args)
            output = capsys.readouterr()

        assert len(originales) == 1, output
        original = originales[0]
        body = json.loads(original)["cuerpo"].encode("utf-8")
        pendiente = reanudar_sobre(queue, clock, original)
        primer_post = [body] if punto in ("confirmacion-tras-el-post", "limpieza-tras-rechazo") else []
        assert [request.body for params, request in calls(server)[start:] if params["name"] == "publish_document"] == primer_post

        start = len(calls(server))
        assert_plazo_diferido(sync(args), capsys.readouterr())
        posteriores = calls(server)[start:]
        assert any(params["name"] == "document_status" for params, _ in posteriores)
        posts = [request.body for params, request in posteriores if params["name"] == "publish_document"]
        reenvia = punto in ("testigo-antes-del-post", "limpieza-tras-rechazo")
        assert posts == ([body] if reenvia else [])
        if not reenvia:
            assert not pendiente.exists()
        assert_plazo_diferido(code, output)


@contextmanager
def failing_destination(config, tool, action, monkeypatch):
    if tool is None:
        with socket.socket() as sock, monkeypatch.context() as patch:
            sock.bind(("127.0.0.1", 0))
            endpoint = sock.getsockname()
            connect = socket.socket.connect

            def refuse_connection(client, address):
                if address == endpoint:
                    raise ConnectionRefusedError("Puerto de prueba sin servicio")
                return connect(client, address)

            # Simula el rechazo sin esperar a que el TCP de Windows agote sus reintentos.
            patch.setattr(socket.socket, "connect", refuse_connection)
            yield None, {**config, "base_url": f"http://127.0.0.1:{endpoint[1]}/mcp/"}
    else:
        with destination(config, script={tool: [action] * 4}) as target:
            yield target


@pytest.mark.parametrize("tool,action", [
    pytest.param(None, None, id="caido"),
    pytest.param("document_status", {"error": "Error executing tool document_status: Memory service temporarily unavailable"},
                 id="servicio-no-disponible"),
    pytest.param("document_status", {"error": "Error executing tool document_status: Semantic query exceeded its time budget"},
                 id="presupuesto-semantico"),
    pytest.param("publish_document", {"error": "Error executing tool publish_document: The store is busy; retry shortly"},
                 id="busy"),
    pytest.param("publish_document", {"error": "Error executing tool publish_document: The store took too long to answer; retry shortly"},
                 id="took-too-long"),
    *(pytest.param("document_status", {"status": code, "body": "<html>Proxy error</html>"}, id=f"http-{code}-antes")
      for code in (502, 503, 504)),
])
def test_sync_reencola_transitorios_sin_agotar_intentos(
    adapter, config, clock, tool, action, monkeypatch, run_sync,
):
    with failing_destination(config, tool, action, monkeypatch) as (server, cfg):
        root = configure_sync(cfg)
        queue = adapter._cola_documental(root, cfg)
        original = None
        for attempt in range(4):
            receipt = run_sync(root)
            assert receipt["aplicados"] == (["fixture-entrada"] if attempt == 0 else [])
            body = assert_deferred(adapter, root, queue, clock, 60)
            if attempt == 0:
                original = body
                before = called_tools(server) if server else []
                clock.advance(59)
                run_sync(root)
                if server:
                    assert called_tools(server) == before
                clock.advance(2)
            else:
                assert body == original
                clock.advance(61)
        if server:
            assert called_tools(server).count(tool) == 4
            assert called_tools(server).count("publish_document") == (4 if tool == "publish_document" else 0)


@pytest.mark.parametrize("cambio", ["retirada", "editada", "reaprobada"])
def test_no_envia_una_publicacion_obsoleta(adapter, config, clock, cambio, run_sync):
    busy = {"error": "Error executing tool publish_document: The store is busy; retry shortly"}
    with destination(config, script={"publish_document": [busy]}) as (server, cfg):
        root = configure_sync(cfg)
        queue = adapter._cola_documental(root, cfg)
        run_sync(root)
        assert_deferred(adapter, root, queue, clock, 60)
        assert called_tools(server).count("publish_document") == 1

        approved = root / "docs/knowledge/approved/gotchas/fixture-entrada.md"
        if cambio == "retirada":
            approved.unlink()
        else:
            approved.write_bytes(approved.read_bytes().replace(CONTENT.encode(), b"Contenido actualizado.\n"))
            if cambio == "reaprobada":
                receipt, = (root / "docs/knowledge/candidates/.curation/receipts").glob("*.json")
                approval = json.loads(receipt.read_bytes())
                approval["target_sha256"] = sha256(approved.read_bytes()).hexdigest()
                receipt.write_text(json.dumps(approval), encoding="utf-8")

        start = len(calls(server))
        clock.advance(61)
        run_sync(root)
        if cambio == "reaprobada":
            run_sync(root)

    documents = [params["arguments"]["document"] for params, _ in calls(server)[start:]
                 if params["name"] == "publish_document"]
    if cambio == "reaprobada":
        assert [doc["content"] for doc in documents] == ["Contenido actualizado."], documents
    else:
        assert documents == [], "Se envió la instantánea que dejó de estar aprobada"


@pytest.mark.parametrize("code", [502, 503, 504])
def test_sync_concilia_5xx_despues_de_enviar(adapter, config, clock, code, run_sync):
    confirm = Event()
    script = {"publish_document": [{"status": code, "body": "<html>Proxy error</html>",
                                    "commit_after_response": True, "delay": 1}]}
    with destination(config, script=script, sleep=lambda _: confirm.wait(5)) as (server, cfg):
        root = configure_sync(cfg)
        queue = adapter._cola_documental(root, cfg)
        try:
            run_sync(root)
            saved = assert_deferred(adapter, root, queue, clock, 60)
            initial_calls = ["capture_policy", "document_status", "publish_document"]
            assert called_tools(server) == initial_calls
            assert calls(server)[-1][1].body == json.loads(saved)["cuerpo"].encode("utf-8")
            clock.advance(59)
            run_sync(root)
            assert called_tools(server) == initial_calls
        finally:
            confirm.set()
        server.wait_for_pending(timeout=3)
        clock.advance(2)
        assert run_sync(root)["aplicados"] == []

    assert called_tools(server) == initial_calls + ["capture_policy", "document_status"]
    assert queue_counts(adapter, queue) == (0, 1, 0)
    assert set(server.writes["publish_document"].__self__.records) == {(PROJECT, DOCUMENT_ID)}


def test_sync_limita_la_espera_de_un_servidor_bloqueado(adapter, config, clock, sync, capsys, run_sync, reloj_documental):
    """El plazo de escritura se mide con el reloj inyectado: solo avanza cuando el servidor bloquea el envío, así que
    la carga de la máquina no puede agotar el plazo antes de llegar a `publish_document`. La espera real sigue
    acotada: sin el plazo, el cliente esperaría los 30 s del servidor."""
    release = Event()

    def bloquear(_):
        reloj_documental.advance(2)  # el plazo de 1 s vence mientras el socket está bloqueado
        release.wait(30)

    script = {"publish_document": [{"delay": 1}]}
    with destination(config, script=script, sleep=bloquear) as (server, cfg):
        root = configure_sync({**cfg, "write_timeout_ms": 1000})
        try:
            # Carga el CLI y prepara el plan antes de medir el primer envío.
            status = sync(["--backend", "fixture", "--root", str(root), "--dry-run"])
            assert status == 0, capsys.readouterr()
            capsys.readouterr()
            assert called_tools(server) == []
            inicio_real = time.monotonic()
            run_sync(root, limit=3)
            assert time.monotonic() - inicio_real < 15, "El sync esperó al servidor bloqueado más que su plazo"
            assert called_tools(server) == ["capture_policy", "document_status", "publish_document"]
            assert_deferred(adapter, root, adapter._cola_documental(root, cfg), clock, 60)
        finally:
            release.set()


@pytest.mark.parametrize("action,expected", [
    pytest.param({"error": UNAVAILABLE}, "incierto", id="servicio-no-disponible"),
    pytest.param({"status": 502, "body": "<html>Bad gateway</html>"}, "incierto", id="http-502"),
    pytest.param({"status": 503}, "incierto", id="http-503"),
    pytest.param({"status": 504}, "incierto", id="http-504"),
    pytest.param({"error": "Error executing tool publish_document: The store is busy; retry shortly"},
                 "transitorio", id="busy"),
    pytest.param({"error": "Error executing tool publish_document: The store took too long to answer; retry shortly"},
                 "transitorio", id="took-too-long"),
    pytest.param({"error": "Error executing tool publish_document: Resource not found"},
                 "configuracion", id="ausencia-en-envio-retiene"),
])
def test_m3_clasifica_la_respuesta_al_cuerpo_persistido(adapter, config, action, expected):
    envelope = record()
    with destination(config, script={"publish_document": [action]}) as (server, cfg):
        result = call_adapter(adapter, "enviar", envelope, cfg)

    assert result["status"] == expected
    [(params, request)] = calls(server)
    assert params["name"] == "publish_document"
    assert request.body == envelope["cuerpo"].encode("utf-8")
    assert request.headers["Authorization"] == f"Bearer {WRITE_KEY}"


@pytest.mark.parametrize("matching", [True, False], ids=["confirmado-tras-error", "otro-contenido"])
def test_m2_concilia_inmediatamente_el_conflicto(adapter, config, clock, monkeypatch, matching):
    class Handler(mcp_fake._Handler):
        def _tool_response(self, message, name, args, action):
            if action.get("wait_for_commit"):
                self.server.wait_for_pending(timeout=3)
            super()._tool_response(message, name, args, action)

    monkeypatch.setattr(mcp_fake, "_Handler", Handler)
    status = {"wait_for_commit": True} if matching else {"result": remote(source_hash="e" * 64)}
    script = {"document_status": [{}, status],
              "publish_document": [{"error": CONFLICT, "commit_after_response": matching}]}
    with destination(config, script=script) as (server, cfg):
        queue, _ = enqueue(adapter, cfg, record())
        drain(adapter, queue, cfg, clock)

    assert called_tools(server) == ["capture_policy", "document_status", "publish_document", "document_status"]
    assert queue_counts(adapter, queue) == ((0, 1, 0) if matching else (0, 0, 1))


@pytest.mark.parametrize("same_actor", [True, False], ids=["misma-clave", "otro-actor"])
@pytest.mark.parametrize("failure", [{"status": 504}, {"error": UNAVAILABLE}], ids=["http-504", "servicio"])
def test_m3_confirma_despues_del_error_y_concilia_sin_duplicar(adapter, config, clock, same_actor, failure):
    confirm = Event()
    action = {**failure, "commit_after_response": True, "delay": 1}
    with destination(config, script={"publish_document": [action]}, sleep=lambda _: confirm.wait(5)) as (server, cfg):
        queue, path = enqueue(adapter, cfg, record())
        original = path.read_bytes()
        try:
            drain(adapter, queue, cfg, clock)
            assert queue_counts(adapter, queue) == (1, 0, 0)
            assert path.read_bytes() == original
            clock.advance(59)
            drain(adapter, queue, cfg, clock)
            assert called_tools(server) == ["capture_policy", "document_status", "publish_document"]
        finally:
            confirm.set()
        server.wait_for_pending(timeout=3)

        if not same_actor:
            Path(cfg["write_key_file"]).write_text(OTHER_ACTOR_KEY, encoding="ascii")
            cfg["huella_credencial"] = sha256(OTHER_ACTOR_KEY.encode()).hexdigest()
            server.bearer = f"Bearer {OTHER_ACTOR_KEY}"
        clock.advance(2)
        drain(adapter, queue, cfg, clock)

    assert called_tools(server) == ["capture_policy", "document_status", "publish_document",
                                    "capture_policy", "document_status"]
    assert calls(server)[-1][1].headers["Authorization"] == (
        f"Bearer {WRITE_KEY if same_actor else OTHER_ACTOR_KEY}"
    )
    assert queue_counts(adapter, queue) == (0, 1, 0)
    assert set(server.writes["publish_document"].__self__.records) == {(PROJECT, DOCUMENT_ID)}


@pytest.mark.parametrize("interruption", [
    # El timeout se produce mientras el socket espera, con un plazo real de 1 s.
    pytest.param("timeout", marks=pytest.mark.serie),
    "connection-cut",
])
def test_m3_tras_corte_o_timeout_reintenta_solo_si_ausente_y_con_los_mismos_bytes(
    adapter, config, clock, monkeypatch, interruption, reloj_documental,
):
    release = Event()

    class Handler(mcp_fake._Handler):
        def _tool_response(self, message, name, args, action):
            if action.get("interrupt"):
                if interruption == "timeout":
                    release.wait(5)
                self.close_connection = True
                return
            super()._tool_response(message, name, args, action)

    monkeypatch.setattr(mcp_fake, "_Handler", Handler)
    with destination(config, script={"publish_document": [{"interrupt": True}]}) as (server, cfg):
        envelope = record()
        queue, path = enqueue(adapter, cfg, envelope)
        try:
            started = reloj_documental.monotonic()
            drain(adapter, queue, {**cfg, "_deadline_at": started + 1}, reloj_documental)
            assert reloj_documental.monotonic() - started < 5, "El cliente esperó a que el falso cerrara la conexión"
            assert queue_counts(adapter, queue) == (1, 0, 0)
            assert json.loads(path.read_bytes()) == envelope
            assert called_tools(server) == ["capture_policy", "document_status", "publish_document"]
        finally:
            release.set()
        clock.advance(61)
        drain(adapter, queue, cfg, clock)
        clock.advance(86_401)
        drain(adapter, queue, cfg, clock)

    observed = called_tools(server)
    assert observed[:6] == ["capture_policy", "document_status", "publish_document",
                            "capture_policy", "document_status", "publish_document"]
    assert observed[6:] in ([], ["capture_policy", "document_status"])
    assert [(request.body, request.headers["Authorization"]) for params, request in calls(server)
            if params["name"] == "publish_document"] == [(envelope["cuerpo"].encode(), f"Bearer {WRITE_KEY}")] * 2
    assert queue_counts(adapter, queue) == (0, 1, 0)
    assert set(server.writes["publish_document"].__self__.records) == {(PROJECT, DOCUMENT_ID)}
