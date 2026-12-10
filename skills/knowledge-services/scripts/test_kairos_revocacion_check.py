"""T-16: revocación y conciliación documental por las entradas públicas."""

import json
import os
import shutil
from collections import deque
from hashlib import sha256
from pathlib import Path
from uuid import NAMESPACE_URL, uuid5

import pytest

from test_kairos_entrega_documental import (
    CONTENT, DOCUMENT_ID, POLICY, PROJECT, SOURCE_HASH, WRITE_KEY, adapter, approved_entry,
    assert_plazo_diferido, calls, clock, config, configure_sync, destination, loopback_only,
    reanudar_sobre, reloj_documental, run_sync, sync,
)


LOCAL_ID = "fixture-entrada"
READ_KEY = "fixture-document-read"
DOCUMENT_WRITES = {"publish_document", "revoke_document"}
TOOL_NAMES = DOCUMENT_WRITES | {
    "capture_policy", "document_manifest", "document_status", "event_status",
    "context", "details", "remember", "search",
}
TOOLS = [{"name": name, "inputSchema": {"type": "object", "properties": {"project_id": {"type": "string"}}}}
         for name in sorted(TOOL_NAMES)]


def manifest_item(knowledge_id, *, project=PROJECT, generation=1, version=1,
                  deleted=False, source_hash=SOURCE_HASH, origin="custom-agents"):
    uri = f"{origin}:{project}/{knowledge_id}#g{generation}"
    return {"document_id": str(uuid5(NAMESPACE_URL, uri)), "version": version,
            "deleted": deleted, "canonical_hash": sha256(uri.encode()).hexdigest(),
            "source": {"uri": uri, "sha256": source_hash}, "source_sha256": source_hash}


class DocumentProjection:
    """Contrato de store_documents.py (repo knowledge-graphs), sobre el transporte falso local."""

    def __init__(self, server, project, *, pending_jobs=False):
        self.project = project
        self.items = {}
        self.documents = {}
        self.pending_jobs = pending_jobs
        self.worker_runs = False
        self.status_checks = {}
        self.result = server.format_tool_result
        server.writes.update(publish_document=self.publish, revoke_document=self.revoke)
        server.reads.update(document_status=self.status, document_manifest=self.manifest)

    def seed(self, *items):
        self.items.update((item["document_id"], item) for item in items)

    def error(self, tool, message):
        return self.result(f"Error executing tool {tool}: {message}", is_error=True)

    def receipt(self, doc_id, version):
        jobs = [doc_id] if self.pending_jobs and not self.items[doc_id]["deleted"] else []
        return self.result({"event_id": doc_id, "item_id": doc_id, "version": version,
                            "status": "accepted", "jobs": jobs})

    def publish(self, tool, args):
        if args["project_id"] != self.project:
            return self.error(tool, "Resource not found")
        doc = args["document"]
        doc_id, version = doc["document_id"], doc["version"]
        source_hash = sha256(doc["content"].encode()).hexdigest()
        if doc["source"]["sha256"] != source_hash:
            return self.error(tool, "Source SHA-256 must match the exact UTF-8 content")
        previous = self.items.get(doc_id, {})
        if previous.get("deleted"):
            return self.error(tool, "Conflicting event or version")
        if self.documents.get(doc_id) == doc:
            return self.receipt(doc_id, version)
        if version != previous.get("version", 0) + 1:
            return self.error(tool, "Conflicting event or version")
        canonical = json.dumps(doc, sort_keys=True).encode()
        self.items[doc_id] = {"document_id": doc_id, "version": version, "deleted": False,
                              "source": doc["source"], "source_sha256": source_hash,
                              "canonical_hash": sha256(canonical).hexdigest()}
        self.documents[doc_id] = doc
        return self.receipt(doc_id, version)

    def revoke(self, tool, args):
        doc_id, version = args["document_id"], args["version"]
        previous = self.items.get(doc_id)
        if args["project_id"] != self.project or previous is None:
            return self.error(tool, "Resource not found")
        if previous["deleted"] and version == previous["version"]:
            return self.receipt(doc_id, version)
        if version != previous["version"] + 1:
            return self.error(tool, "Conflicting event or version")
        canonical = sha256(f"{previous['canonical_hash']}:{version}".encode()).hexdigest()
        self.items[doc_id] = {**previous, "version": version, "deleted": True, "canonical_hash": canonical}
        return self.receipt(doc_id, version)

    def status(self, tool, args):
        doc_id = args["document_id"]
        row = self.items.get(doc_id)
        if args["project_id"] != self.project or row is None:
            return self.error(tool, "Resource not found")
        jobs = []
        if self.pending_jobs and not row["deleted"]:
            count = self.status_checks.get(doc_id, 0) + 1
            self.status_checks[doc_id] = count
            state = "succeeded" if self.worker_runs and count >= 3 else "pending"
            jobs = [{"id": doc_id, "destination": "embed", "operation": "upsert",
                     "state": state, "error_code": None}]
        status = {field: value for field, value in row.items() if field != "source"}
        return self.result({**status, "id": doc_id, "project_id": self.project, "jobs": jobs,
                            "untrusted": True})

    def manifest(self, tool, args):
        if args["project_id"] != self.project:
            return self.error(tool, "Resource not found")
        limit, cursor = args.get("limit", 50), args.get("cursor") or ""
        page = [self.items[doc_id] for doc_id in sorted(self.items) if doc_id > cursor][:limit + 1]
        items, more = page[:limit], len(page) > limit
        return self.result({"items": items, "next_cursor": items[-1]["document_id"] if more else None,
                            "has_more": more, "untrusted": True})


class FixtureCredentials:
    def __eq__(self, value):
        return value in (f"Bearer {READ_KEY}", f"Bearer {WRITE_KEY}")


@pytest.fixture
def projection(config):
    policy = {**POLICY, "capture_mode": "summary", "capture_allowed": True}
    with destination(config, tools=TOOLS, script={"capture_policy": [{"result": policy}] * 16}) as (server, cfg):
        server.bearer = FixtureCredentials()
        model = DocumentProjection(server, PROJECT)
        cfg["base_url"] = f"http://127.0.0.1:{server.port}"
        yield server, cfg, model


def sync_args(root, *options):
    return ["--backend", "fixture", "--root", str(root), *options]


def tool_calls(server, start=0):
    return [params for params, _ in calls(server)[start:]]


def assert_no_writes(observed):
    assert DOCUMENT_WRITES.isdisjoint(call["name"] for call in observed), observed


@pytest.mark.parametrize("remote_state", ["lapida", "ausente-con-acceso", "ausente-sin-acceso", "vigente"])
def test_ca08_revocacion_concilia_antes_de_escribir(adapter, projection, remote_state, run_sync):
    server, cfg, model = projection
    root = configure_sync(cfg)
    run_sync(root)
    assert DOCUMENT_ID in model.items, "El aprobado debe haberse publicado antes de retirarlo"
    (root / f"docs/knowledge/approved/gotchas/{LOCAL_ID}.md").unlink()

    if remote_state.startswith("ausente"):
        model.items.clear()
    else:
        model.seed(manifest_item(LOCAL_ID, version=7, deleted=remote_state == "lapida"))
    if remote_state == "ausente-sin-acceso":
        server.script["capture_policy"].clear()
        for tool in ("capture_policy", "document_manifest"):
            server.reads[tool] = lambda name, args: model.error(name, "Resource not found")

    start = len(calls(server))
    result = adapter.revoke(LOCAL_ID, cfg)
    observed = calls(server)[start:]
    assert observed and observed[0][0] == {"name": "document_status", "arguments": {
        "project_id": PROJECT, "document_id": DOCUMENT_ID}}, f"Falta la consulta previa: {result!r}"
    assert observed[0][1].headers["Authorization"] == f"Bearer {WRITE_KEY}"
    writes = [params for params, _ in observed if params["name"] in DOCUMENT_WRITES]

    if remote_state == "vigente":
        assert writes == [{"name": "revoke_document", "arguments": {
            "project_id": PROJECT, "document_id": DOCUMENT_ID, "version": 8}}]
        assert result["ok"] and model.items[DOCUMENT_ID]["deleted"]
    else:
        assert writes == []
        if remote_state == "ausente-sin-acceso":
            assert not result["ok"] and result["estado"] == "configuracion"
        else:
            assert result["ok"], result
        if remote_state == "ausente-con-acceso":
            assert any(params["name"] in {"capture_policy", "document_manifest"}
                       and params["arguments"]["project_id"] == PROJECT
                       and request.headers["Authorization"] == f"Bearer {WRITE_KEY}"
                       for params, request in observed[1:]), observed


def test_ca09_check_pagina_el_manifiesto_y_declara_igualdad_parcial(projection, sync, capsys, run_sync):
    server, cfg, model = projection
    root = configure_sync(cfg)
    run_sync(root)
    model.items[DOCUMENT_ID]["canonical_hash"] = "f" * 64
    model.seed(*(manifest_item(f"retirada-{number}", version=2, deleted=True) for number in range(52)))

    start = len(calls(server))
    status = sync(sync_args(root, "--check"))
    output = capsys.readouterr()
    observed = tool_calls(server, start)
    assert_no_writes(observed)
    assert "health: sano" in output.out, output
    pages = [call["arguments"] for call in observed if call["name"] == "document_manifest"]
    # La primera llamada con limit=1 es la sonda de health.
    assert len(pages) >= 3, f"Faltan páginas de verify: {pages!r}"
    cursor, document_ids = None, sorted(model.items)
    for page in pages[1:]:
        assert page["project_id"] == PROJECT and page.get("cursor") == cursor
        assert 1 <= page.get("limit", 50) <= 50
        size = page.get("limit", 50)
        cursor = document_ids[size - 1] if len(document_ids) > size else None
        document_ids = document_ids[size:]
    assert not document_ids
    assert status == 0, output
    assert "verify: ok" in output.out.casefold()
    assert all(term in output.out.casefold() for term in ("parcial", "content", "source_sha256")), output


@pytest.mark.parametrize("drift", ["ausente", "version", "hash", "lapida"])
def test_ca09_check_identifica_el_desfase_y_el_remedio(projection, sync, capsys, drift, run_sync):
    server, cfg, model = projection
    root = configure_sync(cfg)
    run_sync(root)
    item = model.items[DOCUMENT_ID]
    if drift == "ausente":
        del model.items[DOCUMENT_ID]
    elif drift == "version":
        item["version"] += 1
    elif drift == "hash":
        item.update(source_sha256="e" * 64, source={**item["source"], "sha256": "e" * 64})
    else:
        item.update(deleted=True, version=2)

    start = len(calls(server))
    status = sync(sync_args(root, "--check"))
    output = capsys.readouterr()
    assert_no_writes(tool_calls(server, start))
    assert "health: sano" in output.out, output
    assert status == 1, output
    assert "verify: desfase" in output.out.casefold(), output
    assert LOCAL_ID in output.out or DOCUMENT_ID in output.out, output
    assert "knowledge-sync" in output.out or "--rebuild" in output.out, output


@pytest.mark.parametrize("generation", [1, 2])
def test_ca06_check_recupera_generacion_y_document_id_sin_estado_local(
    adapter, projection, sync, capsys, generation, run_sync,
):
    server, cfg, model = projection
    root = configure_sync(cfg)
    remote = manifest_item(LOCAL_ID, generation=generation)
    if generation == 2:
        model.seed(manifest_item(LOCAL_ID, version=2, deleted=True))
    run_sync(root)
    run_sync(root)
    assert remote["document_id"] in model.items
    queue = adapter._cola_documental(root, cfg)
    shutil.rmtree(queue)

    start = len(calls(server))
    status = sync(sync_args(root, "--check"))
    output = capsys.readouterr()
    assert_no_writes(tool_calls(server, start))
    assert "health: sano" in output.out, output
    assert status == 0, output

    approved = root / f"docs/knowledge/approved/gotchas/{LOCAL_ID}.md"
    approved.write_bytes(approved.read_bytes().replace(CONTENT.encode(), b"Contenido actualizado.\n"))
    receipt, = (root / "docs/knowledge/candidates/.curation/receipts").glob("*.json")
    approval = json.loads(receipt.read_text(encoding="utf-8"))
    approval["target_sha256"] = sha256(approved.read_bytes()).hexdigest()
    receipt.write_text(json.dumps(approval), encoding="utf-8")
    assert sync(sync_args(root, "--dry-run", "--json")) == 0
    planned = json.loads(capsys.readouterr().out)["ops"]
    assert len(planned) == 1, planned
    envelope = json.loads(planned[0]["sobre"]["cuerpo"])
    document = envelope["params"]["arguments"]["document"]
    assert document["document_id"] == remote["document_id"]
    assert document["source"]["uri"] == remote["source"]["uri"]
    assert document["version"] == 2


def test_fix1_fase6_rebuild_conserva_documentos_desconocidos_del_mismo_proyecto(projection, sync, capsys):
    server, cfg, model = projection
    root = configure_sync(cfg)
    other_clone = manifest_item("aprobado-en-otro-clon", version=3)
    foreign = manifest_item("documento-externo", origin="otra-fuente")
    model.seed(other_clone, foreign)

    status = sync(sync_args(root, "--rebuild", "--json"))
    output = capsys.readouterr()
    assert status == 0, output
    assert json.loads(output.out)["rebuild"]["ok"], output
    assert {call["name"] for call in tool_calls(server)} >= {"publish_document", "document_manifest"}
    assert set(model.items) == {DOCUMENT_ID, other_clone["document_id"], foreign["document_id"]}
    # El índice de aprobados entrega el cuerpo sin whitespace exterior.
    assert model.items[DOCUMENT_ID]["source_sha256"] == sha256(CONTENT.strip().encode("utf-8")).hexdigest()
    assert not model.items[DOCUMENT_ID]["deleted"]
    assert model.items[other_clone["document_id"]] == other_clone
    assert model.items[foreign["document_id"]] == foreign
    assert all(call["name"] != "revoke_document" for call in tool_calls(server))


@pytest.mark.parametrize("dry_run", [True, False], ids=["plan", "sync"])
def test_fix1_fase6_retirar_un_aprobado_programa_su_revocacion(projection, sync, capsys, dry_run, run_sync):
    server, cfg, model = projection
    root = configure_sync(cfg)
    run_sync(root)
    assert DOCUMENT_ID in model.items and not model.items[DOCUMENT_ID]["deleted"]
    (root / f"docs/knowledge/approved/gotchas/{LOCAL_ID}.md").unlink()
    other_clone = manifest_item("otro-clon")
    model.seed(other_clone)
    start = len(calls(server))

    if dry_run:
        assert sync(sync_args(root, "--dry-run", "--json")) == 0
        ops = json.loads(capsys.readouterr().out)["ops"]
        assert_no_writes(tool_calls(server, start))
        assert [(op["accion"], op["id"]) for op in ops] == [("revoke", LOCAL_ID)]
    else:
        run_sync(root)
        assert model.items[DOCUMENT_ID]["deleted"], "La entrada retirada sigue vigente"
        assert model.items[other_clone["document_id"]] == other_clone


def test_fix1_fase6_revoke_recupera_la_generacion_vigente(adapter, projection, run_sync):
    server, cfg, model = projection
    root = configure_sync(cfg)
    tombstone = manifest_item(LOCAL_ID, version=2, deleted=True)
    current = manifest_item(LOCAL_ID, generation=2)
    model.seed(tombstone)
    run_sync(root)
    run_sync(root)
    doc_id = current["document_id"]
    assert doc_id in model.items and not model.items[doc_id]["deleted"]
    shutil.rmtree(adapter._cola_documental(root, cfg))
    (root / f"docs/knowledge/approved/gotchas/{LOCAL_ID}.md").unlink()
    start = len(calls(server))

    result = adapter.revoke(LOCAL_ID, cfg)

    assert result["ok"] and model.items[doc_id]["deleted"], result
    assert model.items[DOCUMENT_ID] == tombstone
    assert any(call["name"] == "document_status" and call["arguments"]["document_id"] == doc_id
               for call in tool_calls(server, start))


def test_fix1_fase6_revocacion_incierta_se_concilia_desde_la_cola(adapter, projection, clock, run_sync):
    server, cfg, model = projection
    root = configure_sync(cfg)
    run_sync(root)
    assert DOCUMENT_ID in model.items
    (root / f"docs/knowledge/approved/gotchas/{LOCAL_ID}.md").unlink()
    # El servidor pierde la respuesta después de aplicar la lápida.
    server.script["revoke_document"] = deque([{"status": 504, "commit_after_response": True}])
    start = len(calls(server))
    run_sync(root)
    server.wait_for_pending(timeout=3)

    pending = adapter._cola_documental(root, cfg) / "outbox"
    key = sha256(f"{DOCUMENT_ID}@v2#revoke".encode()).hexdigest()
    assert (pending / f"{key}.json").is_file(), "Falta la revocación incierta en la cola del motor"
    assert model.items[DOCUMENT_ID]["deleted"]
    before_retry = len(calls(server))
    clock.advance(61)
    run_sync(root)

    observed = tool_calls(server, start)
    assert sum(call["name"] == "revoke_document" for call in observed) == 1
    assert any(call["name"] == "document_status" and call["arguments"]["document_id"] == DOCUMENT_ID
               for call in tool_calls(server, before_retry))
    assert not (pending / f"{key}.json").exists()


@pytest.mark.parametrize("ya_borrado", [True, False], ids=["lapida-previa", "lapida-tras-el-post"])
def test_t16_plazo_al_guardar_la_lapida_de_una_retirada(
    adapter, projection, clock, sync, capsys, monkeypatch, reloj_documental, ya_borrado,
):
    server, cfg, model = projection
    root = configure_sync({**cfg, "write_timeout_ms": 1000})
    args = sync_args(root, "--json")
    assert_plazo_diferido(sync(args), capsys.readouterr())
    clock.advance(61)
    assert_plazo_diferido(sync(args), capsys.readouterr())
    (root / f"docs/knowledge/approved/gotchas/{LOCAL_ID}.md").unlink()
    if ya_borrado:
        model.seed(manifest_item(LOCAL_ID, version=2, deleted=True))

    queue = adapter._cola_documental(root, cfg)
    start = len(calls(server))
    state_io = type(adapter._io_versiones())
    write = state_io.write
    interrupciones = []

    def escribir(io, path, raw, deadline, *args, **kwargs):
        if path.name == f"{DOCUMENT_ID}.deleted" and not interrupciones:
            reclamados = [sobre.read_bytes() for sobre in (queue / "processing").glob("*.json")]
            interrupciones.append(reclamados)
            reloj_documental.advance(deadline - reloj_documental.monotonic())
        return write(io, path, raw, deadline, *args, **kwargs)

    with monkeypatch.context() as patch:
        patch.setattr(state_io, "write", escribir)
        code = sync(args)
        output = capsys.readouterr()

    assert len(interrupciones) == 1, output
    assert len(interrupciones[0]) == (0 if ya_borrado else 1), output
    assert model.items[DOCUMENT_ID]["deleted"]
    posts = [request.body for call, request in calls(server)[start:] if call["name"] == "revoke_document"]
    if ya_borrado:
        assert not posts
    else:
        original = interrupciones[0][0]
        assert posts == [json.loads(original)["cuerpo"].encode("utf-8")]
        reanudar_sobre(queue, clock, original)
    assert_plazo_diferido(code, output)

    start = len(calls(server))
    assert_plazo_diferido(sync(args), capsys.readouterr())
    assert_no_writes(tool_calls(server, start))
    assert (queue / ".versiones" / f"{DOCUMENT_ID}.deleted").is_file()
    assert not list((queue / "outbox").glob("*.json"))


def test_fix1_fase6_sync_retira_una_publicacion_confirmada_despues_de_un_504(projection, clock, run_sync):
    server, cfg, model = projection
    root = configure_sync(cfg)
    server.script["publish_document"] = deque([{"status": 504, "commit_after_response": True}])
    run_sync(root)
    server.wait_for_pending(timeout=3)
    assert DOCUMENT_ID in model.items and not model.items[DOCUMENT_ID]["deleted"]

    (root / f"docs/knowledge/approved/gotchas/{LOCAL_ID}.md").unlink()
    clock.advance(61)
    run_sync(root)

    assert model.items[DOCUMENT_ID]["deleted"], "La retirada perdió la publicación con respuesta incierta"


def poblar_proyeccion(cfg, model, total):
    root = configure_sync(cfg)
    model.seed(manifest_item(LOCAL_ID, source_hash=sha256(CONTENT.strip().encode()).hexdigest()))
    for number in range(total - 1):
        local_id = f"entrada-{number:04d}"
        content = f"Contenido {number}."
        approved_entry(root, local_id=local_id, content=content)
        model.seed(manifest_item(local_id, source_hash=sha256(content.encode()).hexdigest()))
    return root


@pytest.fixture
def recibos_lentos(adapter, reloj_documental, monkeypatch):
    reader = adapter._motor_entrega()._cargar_compartido("local-read")
    read_text = reader.read_text

    def read(root, relative, **options):
        if relative.startswith("docs/knowledge/candidates/.curation/receipts/"):
            reloj_documental.advance(0.032)
        return read_text(root, relative, **options)

    monkeypatch.setattr(reader, "read_text", read)


@pytest.fixture
def aprobados_lentos(adapter, reloj_documental, monkeypatch):
    reader = adapter._motor_entrega()._cargar_compartido("local-read")
    read_text = reader.read_text

    def read(root, relative, **options):
        if relative.startswith("docs/knowledge/approved/"):
            # Mil lecturas en frío rebasarían el plazo de verify.
            reloj_documental.advance(0.006)
        return read_text(root, relative, **options)

    monkeypatch.setattr(reader, "read_text", read)


def test_fix1_fase6_verify_respeta_el_plazo_local_de_doctor(
        adapter, projection, reloj_documental, recibos_lentos):
    server, cfg, model = projection
    poblar_proyeccion(cfg, model, 200)
    now = reloj_documental.monotonic
    deadline = now() + 2.0
    report = adapter.verify({**cfg, "_deadline_at": deadline, "_read_only": True})

    assert now() <= deadline + 0.032, "La lectura local de recibos agotó el plazo de /doctor"
    assert report["estado"] in {"ok", "incompleto"}, report
    assert_no_writes(tool_calls(server))


def test_fix1_fase6_check_de_mil_aprobados_reserva_tiempo_para_el_manifiesto(
        projection, sync, capsys, recibos_lentos, aprobados_lentos):
    server, cfg, model = projection
    root = poblar_proyeccion(cfg, model, 1000)
    status = sync(sync_args(root, "--check", "--json"))
    output = capsys.readouterr()
    assert output.out, output.err
    report = json.loads(output.out)["verify"]
    observed = tool_calls(server)
    assert_no_writes(observed)
    assert any(call["name"] == "document_manifest" and call["arguments"]["limit"] > 1
               for call in observed), report
    assert report["estado"] in {"ok", "incompleto"}, report
    if report["estado"] == "incompleto":
        assert status != 0 and (report.get("no_verificado") or report.get("aviso")), report


def test_fix1_fase6_verify_reutiliza_recibos_y_detecta_un_cambio(
        adapter, projection, reloj_documental, recibos_lentos):
    _, cfg, model = projection
    root = poblar_proyeccion(cfg, model, 12)
    now = reloj_documental.monotonic
    start = now()
    cold = adapter.verify(cfg)
    after_cold = now()
    warm = adapter.verify(cfg)
    assert cold["estado"] == warm["estado"] == "ok", (cold, warm)
    assert now() - after_cold < after_cold - start, "Se volvieron a leer todos los recibos"

    receipts = root / "docs/knowledge/candidates/.curation/receipts"
    for path in receipts.glob("*.json"):
        receipt = json.loads(path.read_bytes())
        if receipt["target"].endswith(f"/{LOCAL_ID}.md"):
            receipt["target_sha256"] = "e" * 64
            path.write_text(json.dumps(receipt, indent=2), encoding="utf-8")
            break
    changed = adapter.verify(cfg)
    assert changed["estado"] == "desfase", changed
    assert any(drift["id"] == LOCAL_ID for drift in changed["desfase"]), changed


def test_fix2_fase6_check_completa_mil_aprobados_en_la_segunda_pasada(
        projection, sync, capsys, reloj_documental, aprobados_lentos):
    server, cfg, model = projection
    root = poblar_proyeccion(cfg, model, 1000)
    options = sync_args(root, "--check", "--json")

    # Cada llamada al CLI carga un módulo nuevo y empieza sin su caché en memoria.
    cold_status = sync(options)
    cold_output = capsys.readouterr()
    assert cold_output.out, cold_output.err
    cold = json.loads(cold_output.out)["verify"]
    assert cold["estado"] in {"ok", "incompleto"}, cold
    if cold["estado"] == "incompleto":
        assert cold_status != 0 and cold.get("no_verificado"), cold

    start = len(calls(server))
    started = reloj_documental.monotonic()
    warm_status = sync(options)
    elapsed = reloj_documental.monotonic() - started
    warm_output = capsys.readouterr()
    assert warm_output.out, warm_output.err
    warm = json.loads(warm_output.out)["verify"]
    assert_no_writes(tool_calls(server))
    assert sum(call["name"] == "document_manifest" and call["arguments"]["limit"] > 1
               for call in tool_calls(server, start)) >= 20
    assert warm_status == 0 and warm["estado"] == "ok", f"Segunda pasada ({elapsed:.2f} s): {warm}"


def test_fix3_fase6_check_relee_solo_el_aprobado_modificado(
        adapter, projection, sync, capsys, monkeypatch):
    server, cfg, model = projection
    root = poblar_proyeccion(cfg, model, 1000)
    options = sync_args(root, "--check", "--json")
    prefix = "docs/knowledge/approved/"
    edited = f"{prefix}gotchas/{LOCAL_ID}.md"
    reads = []
    reader = adapter._motor_entrega()._cargar_compartido("local-read")
    read_text = reader.read_text

    def count_approved(root, relative, **options):
        if relative.startswith(prefix):
            reads.append(relative)
        return read_text(root, relative, **options)

    monkeypatch.setattr(reader, "read_text", count_approved)

    def check():
        reads.clear()
        sync(options)
        output = capsys.readouterr()
        assert output.out, output.err
        return json.loads(output.out)["verify"]

    cold = check()
    assert cold["estado"] == "ok", cold
    assert len(set(reads)) == 1000, "La instrumentación debe observar el índice completo en frío"
    warm = check()
    assert warm["estado"] == "ok", warm
    warm_reads = len(reads)

    approved = root / edited
    stamp = approved.stat()
    approved.write_bytes(approved.read_bytes() + b"\nContenido editado.\n")
    os.utime(approved, ns=(stamp.st_atime_ns, stamp.st_mtime_ns + 2_000_000_000))
    changed = check()
    assert changed["estado"] == "desfase", changed
    assert any(drift["id"] == LOCAL_ID for drift in changed["desfase"]), changed
    assert_no_writes(tool_calls(server))
    assert (warm_reads, len(reads), reads.count(edited)) == (0, 1, 1), (
        "Lecturas en caliente, tras editar y de la ruta editada, respectivamente"
    )


@pytest.mark.parametrize("cambio", ["ruta", "mtime", "tamano", "aprobado"])
def test_fix2_fase6_check_invalida_la_cache_documental(projection, sync, capsys, cambio):
    _, cfg, model = projection
    root = poblar_proyeccion(cfg, model, 1)
    options = sync_args(root, "--check", "--json")
    for _ in range(2):
        assert sync(options) == 0, capsys.readouterr()
        capsys.readouterr()

    receipt, = (root / "docs/knowledge/candidates/.curation/receipts").glob("*.json")
    stamp = receipt.stat()
    if cambio == "ruta":
        receipt.rename(receipt.with_suffix(".old"))
    elif cambio == "mtime":
        raw = receipt.read_bytes()
        digest = json.loads(raw)["target_sha256"].encode("ascii")
        receipt.write_bytes(raw.replace(digest, b"e" * len(digest)))
        os.utime(receipt, ns=(stamp.st_atime_ns, stamp.st_mtime_ns + 2_000_000_000))
    elif cambio == "tamano":
        receipt.write_bytes(receipt.read_bytes() + b"x")
        os.utime(receipt, ns=(stamp.st_atime_ns, stamp.st_mtime_ns))
    else:
        approved = root / f"docs/knowledge/approved/gotchas/{LOCAL_ID}.md"
        approved.write_bytes(approved.read_bytes().replace(b"de prueba", b"de ensayo"))

    assert sync(options) != 0
    report = json.loads(capsys.readouterr().out)["verify"]
    assert report["estado"] == "desfase", report
    assert any(drift["id"] == LOCAL_ID for drift in report["desfase"]), report


def test_fix3_fase6_check_detecta_un_recibo_reescrito_con_mismo_tamano_y_mtime(projection, sync, capsys):
    server, cfg, model = projection
    root = poblar_proyeccion(cfg, model, 1)
    options = sync_args(root, "--check", "--json")
    for _ in range(2):
        assert sync(options) == 0, capsys.readouterr()
        capsys.readouterr()

    receipt, = (root / "docs/knowledge/candidates/.curation/receipts").glob("*.json")
    stamp = receipt.stat()
    raw = receipt.read_bytes()
    digest = json.loads(raw)["target_sha256"].encode("ascii")
    receipt.write_bytes(raw.replace(digest, b"0" * len(digest), 1))
    os.utime(receipt, ns=(stamp.st_atime_ns, stamp.st_mtime_ns))
    current = receipt.stat()
    assert receipt.read_bytes() != raw
    assert (current.st_size, current.st_mtime_ns) == (stamp.st_size, stamp.st_mtime_ns)

    status = sync(options)
    output = capsys.readouterr()
    assert output.out, output.err
    report = json.loads(output.out)["verify"]
    assert_no_writes(tool_calls(server))
    assert status != 0 and report["estado"] == "desfase", report
    assert any(drift["id"] == LOCAL_ID for drift in report["desfase"]), report


def test_fix4_fase6_check_expulsa_solo_lo_que_no_cabe_y_avisa(adapter, projection, sync, capsys, monkeypatch):
    server, cfg, model = projection
    root = poblar_proyeccion(cfg, model, 1)
    padding = " " * (980 * 1024)
    source_hash = sha256(CONTENT.strip().encode()).hexdigest()
    large_paths = set()
    for number in range(13):
        local_id = f"entrada-grande-{number:02d}"
        # El relleno ocupa espacio en el índice sin ampliar el contenido publicado.
        relative, _ = approved_entry(root, local_id=local_id, content=CONTENT + padding)
        large_paths.add(relative)
        model.seed(manifest_item(local_id, source_hash=source_hash))

    cache_limit = 12 * 1024 * 1024
    assert (len(large_paths) - 1) * len(padding) < cache_limit < len(large_paths) * len(padding)
    approved_prefix = "docs/knowledge/approved/"
    approved_paths = large_paths | {f"{approved_prefix}gotchas/{LOCAL_ID}.md"}
    reader = adapter._motor_entrega()._cargar_compartido("local-read")
    read_text = reader.read_text
    reads = []

    def count_approved(root, relative, **options):
        if relative.startswith(approved_prefix):
            reads.append(relative)
        return read_text(root, relative, **options)

    monkeypatch.setattr(reader, "read_text", count_approved)

    def check():
        status = sync(sync_args(root, "--check"))
        output = capsys.readouterr()
        assert status == 0, output
        assert "verify: ok" in output.out, output
        return f"{output.out}\n{output.err}".casefold()

    cold_warning = check()
    assert set(reads) == approved_paths, reads
    reads.clear()
    warm_warning = check()

    assert_no_writes(tool_calls(server))
    warning = cold_warning + warm_warning
    cache_warning = "cach" in warning and any(
        word in warning for word in ("límite", "tope", "12 mib", "expuls", "capacidad")
    )
    assert (len(reads), cache_warning) == (1, True), (reads, warning)


def test_fix5_fase6_check_poda_aprobados_y_recibos_borrados(adapter, projection, monkeypatch):
    server, cfg, model = projection
    root = poblar_proyeccion(cfg, model, 1)
    cache_path = adapter._cola_documental(root.resolve(), cfg) / ".versiones" / ".check-v1.json"
    receipt_dir = root / adapter._RECIBOS
    byte_limit = 13 * 1024
    monkeypatch.setattr(adapter, "_MAX_CACHE_DOCUMENTAL", byte_limit)

    def add_approvals(batch):
        paths = set()
        for number in range(3):
            local_id = f"entrada-{batch}-{number}"
            relative, _ = approved_entry(root, local_id=local_id, content=CONTENT + " " * (3 * 1024))
            paths.add(relative)
            model.seed(manifest_item(local_id, source_hash=sha256(CONTENT.strip().encode()).hexdigest()))
        return paths

    def verify_cache():
        report = adapter.verify(cfg)
        assert report["estado"] == "ok", report
        assert cache_path.is_file()
        return json.loads(cache_path.read_bytes())

    deleted = add_approvals("retirada")
    before = verify_cache()
    assert 3 * byte_limit // 4 < cache_path.stat().st_size <= byte_limit
    assert deleted < before["aprobados"].keys()
    deleted_receipts = {receipt for receipt in receipt_dir.glob("*.json")
                        if json.loads(receipt.read_bytes())["target"] in deleted}
    assert {receipt.stem for receipt in deleted_receipts} < before["recibos"].keys()
    assert len(deleted_receipts) == len(deleted)
    for relative in deleted:
        (root / relative).unlink()
        del model.items[manifest_item(Path(relative).stem)["document_id"]]
    for receipt in deleted_receipts:
        receipt.unlink()
    added = add_approvals("nueva")

    after = verify_cache()

    assert_no_writes(tool_calls(server))
    expected_approvals = (before["aprobados"].keys() - deleted) | added
    expected_receipts = {receipt.stem for receipt in receipt_dir.glob("*.json")}
    differences = {
        "aprobados": after["aprobados"].keys() ^ expected_approvals,
        "recibos": after["recibos"].keys() ^ expected_receipts,
    }
    assert differences == {"aprobados": set(), "recibos": set()}


def test_fix5_fase6_cache_documental_conserva_los_recibos_mas_recientes(adapter):
    limit = adapter._MAX_RECIBOS
    # La antigüedad sigue el orden de inserción y las claves nuevas cruzan el cero.
    total = limit + 5
    operations = [f"{(index + 3) % total:064x}" for index in range(total)]
    receipts = dict.fromkeys(operations, ["firma", ["aprobado.md", "0" * 64]])

    raw, evicted = adapter._serializar_cache_documental({"recibos": receipts}, "revision")

    kept = json.loads(raw)["recibos"].keys()
    newest = set(operations[-limit:])
    assert (evicted, len(kept), kept - newest, newest - kept) == (5, limit, set(), set())


def test_fix5_fase6_cache_documental_conserva_los_aprobados_mas_recientes_por_bytes(adapter, monkeypatch):
    byte_limit = 3500
    monkeypatch.setattr(adapter, "_MAX_CACHE_DOCUMENTAL", byte_limit)
    paths = [f"aprobado-{index}.md" for index in (3, 0, 4, 1, 2)]
    approved = dict.fromkeys(paths, ["firma", "0" * 64, "x" * 1024])

    raw, evicted = adapter._serializar_cache_documental({"aprobados": approved}, "revision")

    assert len(raw) <= byte_limit
    assert (evicted, json.loads(raw)["aprobados"].keys()) == (2, set(paths[-3:]))


@pytest.mark.skipif(os.name != "nt", reason="La firma sin sello de cambio es específica de Windows")
def test_fix4_fase6_check_lee_texto_nuevo_en_windows_sin_sello(adapter, projection, sync, capsys, monkeypatch):
    server, cfg, model = projection
    root = poblar_proyeccion(cfg, model, 1)
    options = sync_args(root, "--check", "--json")
    reader = adapter._motor_entrega()._cargar_compartido("local-read")
    stamp_calls = set()

    def no_change_stamps(directory, max_entries, checkpoint):
        stamp_calls.add(directory)
        return {}

    monkeypatch.setattr(reader, "windows_change_stamps", no_change_stamps)
    assert sync(options) == 0, capsys.readouterr()
    capsys.readouterr()

    approved = root / f"docs/knowledge/approved/gotchas/{LOCAL_ID}.md"
    previous = approved.read_bytes()
    stamp = approved.stat()
    content = CONTENT.replace("de prueba", "de ensayo")
    approved_entry(root, local_id=LOCAL_ID, content=content)
    os.utime(approved, ns=(stamp.st_atime_ns, stamp.st_mtime_ns))
    current = approved.stat()
    assert approved.read_bytes() != previous
    assert (current.st_size, current.st_mtime_ns) == (stamp.st_size, stamp.st_mtime_ns)
    model.seed(manifest_item(LOCAL_ID, source_hash=sha256(content.strip().encode()).hexdigest()))

    status = sync(options)
    output = capsys.readouterr()
    assert approved.resolve().parent in stamp_calls
    assert_no_writes(tool_calls(server))
    report = json.loads(output.out)["verify"]
    assert status == 0 and report["estado"] == "ok", report


def test_fix2_fase6_check_propone_adoptar_la_identidad_sin_marca(projection, sync, capsys):
    server, cfg, model = projection
    root = configure_sync(cfg)
    (root / f"docs/knowledge/approved/gotchas/{LOCAL_ID}.md").unlink()
    historical = manifest_item(LOCAL_ID, generation=2, version=3)
    model.seed(historical)

    assert sync(sync_args(root, "--check", "--json")) != 0
    output = capsys.readouterr()
    assert output.out, output.err
    report = json.loads(output.out)["verify"]
    assert_no_writes(tool_calls(server))
    identity = historical["document_id"]
    assert any(drift["id"] == identity and "revocar_sin_atribucion" in drift["remedio"]
               and identity in drift["remedio"] for drift in report["desfase"]), report


@pytest.mark.parametrize("options", [(), ("--rebuild",)], ids=["sync", "rebuild"])
def test_fix2_fase6_revoca_sin_marca_solo_la_identidad_adoptada(projection, sync, capsys, options):
    server, cfg, model = projection
    root = configure_sync(cfg)
    (root / f"docs/knowledge/approved/gotchas/{LOCAL_ID}.md").unlink()
    historical = manifest_item(LOCAL_ID, generation=2, version=3)
    other_clone = manifest_item("otro-clon")
    model.seed(historical, other_clone)
    adopted_id = historical["document_id"]

    arguments = sync_args(root, *options, "--json")
    assert sync(arguments) == 0, capsys.readouterr()
    capsys.readouterr()
    assert_no_writes(tool_calls(server))
    assert not model.items[adopted_id]["deleted"]

    taxonomy = root / ".claude/knowledge-services/taxonomy.json"
    settings = json.loads(taxonomy.read_bytes())
    settings["backends"]["fixture"]["config"]["revocar_sin_atribucion"] = [adopted_id]
    taxonomy.write_text(json.dumps(settings), encoding="utf-8")
    status = sync(arguments)
    output = capsys.readouterr()

    assert status == 0, output
    assert model.items[adopted_id]["deleted"], output
    assert model.items[other_clone["document_id"]] == other_clone
    writes = [call for call in tool_calls(server) if call["name"] in DOCUMENT_WRITES]
    assert writes == [{"name": "revoke_document", "arguments": {
        "project_id": PROJECT, "document_id": adopted_id, "version": 4,
    }}]


def test_fix3_fase6_apply_drena_la_retirada_ordinaria_aunque_falle_la_adopcion(adapter, projection, sync, capsys):
    server, cfg, model = projection
    root = configure_sync(cfg)
    assert sync(sync_args(root, "--json")) == 0, capsys.readouterr()
    capsys.readouterr()
    assert not model.items[DOCUMENT_ID]["deleted"]
    relative = f"docs/knowledge/approved/gotchas/{LOCAL_ID}.md"
    (root / relative).unlink()

    historical = manifest_item("historica", version=3)
    adopted_id = historical["document_id"]
    model.seed(historical)
    cfg = {**cfg, "revocar_sin_atribucion": [adopted_id]}

    def status_after_manifest(tool, args):
        if args["document_id"] == adopted_id:
            model.seed({**historical, "version": historical["version"] + 1})
        return model.status(tool, args)

    server.reads["document_status"] = status_after_manifest
    ops = adapter.plan([], cfg)
    assert {op["document_id"]: op["ruta"] for op in ops} == {DOCUMENT_ID: relative, adopted_id: None}
    start = len(calls(server))
    report = adapter.apply(ops, cfg)
    diagnostic = json.dumps(report, ensure_ascii=False) + capsys.readouterr().err

    assert adopted_id in diagnostic and "cambió desde el manifiesto" in diagnostic, diagnostic
    assert LOCAL_ID in report["aplicados"], report
    writes = [call for call in tool_calls(server, start) if call["name"] in DOCUMENT_WRITES]
    assert [(call["name"], call["arguments"]["document_id"]) for call in writes] == [
        ("revoke_document", DOCUMENT_ID)
    ]
    assert model.items[DOCUMENT_ID]["deleted"]
    assert not model.items[adopted_id]["deleted"]


@pytest.mark.parametrize("punto", ["manifiesto", "indice-previo", "indice-del-sobre"])
def test_t16_plazo_al_preparar_o_entregar_una_revocacion_adoptada(
    adapter, projection, clock, sync, capsys, monkeypatch, reloj_documental, punto,
):
    server, cfg, model = projection
    historical = manifest_item(LOCAL_ID, version=3)
    model.seed(historical)
    root = configure_sync({**cfg, "revocar_sin_atribucion": [historical["document_id"]], "write_timeout_ms": 1000})
    (root / f"docs/knowledge/approved/gotchas/{LOCAL_ID}.md").unlink()
    queue = adapter._cola_documental(root, cfg)
    local = adapter._motor_entrega()._cargar_compartido("knowledge-local")
    build_index = local.build_index
    interrupciones = []

    def agotar():
        interrupciones.append([sobre.read_bytes() for sobre in (queue / "processing").glob("*.json")])
        reloj_documental.advance(1)

    def manifiesto(tool, arguments):
        if not interrupciones:
            agotar()
        return model.manifest(tool, arguments)

    def construir(*args, checkpoint=None, **kwargs):
        if checkpoint is not None and not interrupciones:
            reclamado = any((queue / "processing").glob("*.json"))
            if (punto, reclamado) in (("indice-previo", False), ("indice-del-sobre", True)):
                agotar()
        return build_index(*args, checkpoint=checkpoint, **kwargs)

    args = sync_args(root, "--json")
    with monkeypatch.context() as patch:
        if punto == "manifiesto":
            patch.setitem(server.reads, "document_manifest", manifiesto)
        patch.setattr(local, "build_index", construir)
        code = sync(args)
        output = capsys.readouterr()

    assert len(interrupciones) == 1, output
    reclamados = interrupciones[0]
    assert len(reclamados) == (1 if punto == "indice-del-sobre" else 0), output
    assert_no_writes(tool_calls(server))
    if reclamados:
        reanudar_sobre(queue, clock, reclamados[0])
    assert_plazo_diferido(code, output)

    assert_plazo_diferido(sync(args), capsys.readouterr())
    posts = [request.body for call, request in calls(server) if call["name"] == "revoke_document"]
    assert len(posts) == 1 and model.items[DOCUMENT_ID]["deleted"]
    if reclamados:
        assert posts[0] == json.loads(reclamados[0])["cuerpo"].encode("utf-8")


def test_fix1_fase6_rebuild_publica_solo_lo_ausente_o_distinto(projection, sync, capsys):
    server, cfg, model = projection
    root = poblar_proyeccion(cfg, model, 3)
    missing = manifest_item("entrada-0000")["document_id"]
    different = manifest_item("entrada-0001")["document_id"]
    del model.items[missing]
    model.items[different]["source_sha256"] = "e" * 64

    assert sync(sync_args(root, "--rebuild", "--json")) == 0, capsys.readouterr()
    writes = [call["arguments"]["document"]["document_id"]
              for call in tool_calls(server) if call["name"] == "publish_document"]
    assert sorted(writes) == sorted([missing, different])
    assert model.items[DOCUMENT_ID]["version"] == 1
    assert model.items[different]["source_sha256"] == sha256(b"Contenido 1.").hexdigest()


def test_fix1_fase6_rebuild_reanuda_los_documentos_faltantes(adapter, projection, reloj_documental):
    server, cfg, model = projection
    root = poblar_proyeccion(cfg, model, 4)
    expected_ids = set(model.items)
    model.items.clear()
    entries = adapter._entradas_verificables(root, cfg)

    def publish(tool, args):
        response = model.publish(tool, args)
        reloj_documental.advance(15)
        return response

    server.writes["publish_document"] = publish

    def rebuild():
        try:
            return adapter.rebuild(entries, cfg)
        except (ValueError, OSError) as exc:
            return str(exc)

    first = rebuild()
    completed = set(model.items)
    assert 0 < len(completed) < len(expected_ids), first
    start = len(calls(server))
    second = rebuild()

    assert set(model.items) == expected_ids, second
    retried = {call["arguments"]["document"]["document_id"]
               for call in tool_calls(server, start) if call["name"] == "publish_document"}
    assert retried == expected_ids - completed
    assert all(item["version"] == 1 for item in model.items.values())


def test_t16_plazo_al_persistir_la_publicacion_de_rebuild(
    adapter, projection, sync, capsys, monkeypatch, reloj_documental,
):
    server, cfg, model = projection
    root = configure_sync({**cfg, "write_timeout_ms": 1000})
    state_io = type(adapter._io_versiones())
    locked = state_io.locked
    confirmaciones = []

    def bloquear(io, path, deadline, initialize, *args, **kwargs):
        if path.name == ".versiones" and DOCUMENT_ID in model.items and not confirmaciones:
            confirmaciones.append(model.items[DOCUMENT_ID]["version"])
            reloj_documental.advance(deadline - reloj_documental.monotonic())
        return locked(io, path, deadline, initialize, *args, **kwargs)

    args = sync_args(root, "--rebuild", "--json")
    with monkeypatch.context() as patch:
        patch.setattr(state_io, "locked", bloquear)
        code = sync(args)
        output = capsys.readouterr()

    assert confirmaciones == [1], output
    assert [call["name"] for call in tool_calls(server) if call["name"] in DOCUMENT_WRITES] == ["publish_document"]
    assert_plazo_diferido(code, output)
    assert json.loads(output.out)["rebuild"]["estado"] == "incompleto"

    start = len(calls(server))
    assert_plazo_diferido(sync(args), capsys.readouterr())
    assert_no_writes(tool_calls(server, start))
    assert model.items[DOCUMENT_ID]["version"] == 1


def test_fix1_f7_f2_rebuild_recupera_la_version_dos_confirmada_tras_el_plazo(
    adapter, projection, sync, capsys, monkeypatch, reloj_documental, clock,
):
    server, cfg, model = projection
    root = configure_sync({**cfg, "write_timeout_ms": 1000})
    assert sync(sync_args(root, "--json")) == 0, capsys.readouterr()
    assert model.items.get(DOCUMENT_ID, {}).get("version") == 1
    check = sync_args(root, "--check", "--json")
    assert sync(check) == 0, capsys.readouterr()
    capsys.readouterr()

    approved_entry(root, content="Contenido nuevo.\n")
    state_io = type(adapter._io_versiones())
    locked = state_io.locked
    vencimientos = []

    def bloquear(io, path, deadline, initialize, *args, **kwargs):
        version = model.items.get(DOCUMENT_ID, {}).get("version")
        if path.name == ".versiones" and version == 2 and not vencimientos:
            vencimientos.append(version)
            reloj_documental.advance(deadline - reloj_documental.monotonic())
        return locked(io, path, deadline, initialize, *args, **kwargs)

    start = len(calls(server))
    rebuild = sync_args(root, "--rebuild", "--json")
    with monkeypatch.context() as patch:
        patch.setattr(state_io, "locked", bloquear)
        code = sync(rebuild)
        output = capsys.readouterr()

    assert vencimientos == [2]
    writes = [call["name"] for call in tool_calls(server, start) if call["name"] in DOCUMENT_WRITES]
    assert writes == ["publish_document"]
    assert_plazo_diferido(code, output)
    assert json.loads(output.out)["rebuild"]["estado"] == "incompleto"

    start = len(calls(server))
    assert_plazo_diferido(sync(rebuild), capsys.readouterr())
    assert_no_writes(tool_calls(server, start))
    assert model.items[DOCUMENT_ID]["version"] == 2

    code = sync(check)
    assert code == 0, capsys.readouterr().out


def test_fix1_fase6_check_informa_de_la_version_pendiente_de_entrega(projection, sync, clock, capsys, run_sync):
    server, cfg, model = projection
    root = configure_sync(cfg)
    run_sync(root)
    approved = root / f"docs/knowledge/approved/gotchas/{LOCAL_ID}.md"
    approved.write_bytes(approved.read_bytes().replace(b"title: ", b"title: Revisado "))
    receipt, = (root / "docs/knowledge/candidates/.curation/receipts").glob("*.json")
    approval = json.loads(receipt.read_bytes())
    approval["target_sha256"] = sha256(approved.read_bytes()).hexdigest()
    receipt.write_text(json.dumps(approval), encoding="utf-8")
    server.script["publish_document"] = deque([
        {"error": "Error executing tool publish_document: The store is busy; retry shortly"},
    ])
    run_sync(root)
    assert model.items[DOCUMENT_ID]["version"] == 1
    start = len(calls(server))

    sync(sync_args(root, "--check", "--json"))
    output = capsys.readouterr()
    assert_no_writes(tool_calls(server, start))
    report = json.loads(output.out)["verify"]
    detail = json.dumps(report, ensure_ascii=False).casefold()
    assert "pendiente de entrega" in detail and "--rebuild" not in detail, report
