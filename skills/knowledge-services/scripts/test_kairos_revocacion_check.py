"""T-16: revocación y conciliación documental por las entradas públicas."""

import json
import shutil
from hashlib import sha256
from pathlib import Path
from uuid import NAMESPACE_URL, uuid5

import pytest

from test_kairos_entrega_documental import (
    CONTENT, DOCUMENT_ID, POLICY, PROJECT, SOURCE_HASH, WRITE_KEY, adapter, calls,
    config, configure_sync, destination, loopback_only, run_sync, sync,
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
def test_ca08_revocacion_concilia_antes_de_escribir(adapter, projection, sync, capsys, remote_state):
    server, cfg, model = projection
    root = configure_sync(cfg)
    run_sync(sync, root, capsys)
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


def test_ca09_check_pagina_el_manifiesto_y_declara_igualdad_parcial(projection, sync, capsys):
    server, cfg, model = projection
    root = configure_sync(cfg)
    run_sync(sync, root, capsys)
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
def test_ca09_check_identifica_el_desfase_y_el_remedio(projection, sync, capsys, drift):
    server, cfg, model = projection
    root = configure_sync(cfg)
    run_sync(sync, root, capsys)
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


def test_ca06_check_recupera_generacion_y_document_id_sin_estado_local(adapter, projection, sync, capsys):
    server, cfg, model = projection
    root = configure_sync(cfg)
    generation_two = manifest_item(LOCAL_ID, generation=2)
    model.seed(manifest_item(LOCAL_ID, version=2, deleted=True))
    run_sync(sync, root, capsys)
    run_sync(sync, root, capsys)
    assert generation_two["document_id"] in model.items, "La lápida debe llevar a la generación 2"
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
    assert document["document_id"] == generation_two["document_id"]
    assert document["source"]["uri"] == generation_two["source"]["uri"]
    assert document["version"] == 2


def test_ca06_rebuild_reconstruye_toda_la_proyeccion(projection, sync, capsys):
    server, cfg, model = projection
    root = configure_sync(cfg)
    obsolete = manifest_item("ya-no-aprobado", version=3)
    foreign = manifest_item("documento-externo", origin="otra-fuente")
    model.seed(obsolete, foreign)

    status = sync(sync_args(root, "--rebuild", "--json"))
    output = capsys.readouterr()
    assert status == 0, output
    assert json.loads(output.out)["rebuild"]["ok"], output
    assert {call["name"] for call in tool_calls(server)} >= DOCUMENT_WRITES | {"document_manifest"}
    assert set(model.items) == {DOCUMENT_ID, obsolete["document_id"], foreign["document_id"]}
    # El índice de aprobados entrega el cuerpo sin whitespace exterior.
    assert model.items[DOCUMENT_ID]["source_sha256"] == sha256(CONTENT.strip().encode("utf-8")).hexdigest()
    assert not model.items[DOCUMENT_ID]["deleted"]
    assert model.items[obsolete["document_id"]]["deleted"]
    assert model.items[obsolete["document_id"]]["version"] == 4
    assert model.items[foreign["document_id"]] == foreign
