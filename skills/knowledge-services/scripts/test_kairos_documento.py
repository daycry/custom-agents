"""T-14: del aprobado enrutado al cuerpo MCP persistido por el motor documental."""

import hashlib
import importlib.util
import json
import socket
import sys
from pathlib import Path
from uuid import UUID

import pytest


SKILL = Path(__file__).resolve().parents[1]
SHARED = SKILL.parents[1] / "agent-kits" / "shared"
sys.path.insert(0, str(SHARED))
from fixtures import oraculo_privacidad as privacy

KNOWLEDGE = Path("docs/knowledge")
RECEIPTS = KNOWLEDGE / "candidates/.curation/receipts"
PROJECT = "proyecto-fixture"
BACKEND = "kairos"
LIMIT = 262_144
TAGS = ('café, té', 'dice "sí"', "edición")


def load(path):
    spec = importlib.util.spec_from_file_location(path.stem, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


kairos = load(SKILL / "backends/kairos.py")
index = load(SHARED / "knowledge-index.py")
taxonomy = load(SHARED / "knowledge-taxonomy-local.py")


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def json_text(value):
    return json.dumps(value, ensure_ascii=False)


def write(root, relative, text):
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(text.encode("utf-8"))
    return path


class Project:
    def __init__(self, root):
        self.root = root
        self.cfg = {
            "_root": str(root),
            "base_url": "http://127.0.0.1:1/mcp",
            "project_id": PROJECT,
            "read_key_file": ".claude/keys/read",
            "write_key_file": ".claude/keys/write",
        }
        for field in ("read_key_file", "write_key_file"):
            write(root, self.cfg[field], "fixture-key").chmod(0o600)
        self.taxonomy = {
            "version": 1,
            "id_prefix": "fixture",
            "evidence_levels": ["observation", "validated_case"],
            "categories": [
                {"key": "GOTCHA", "folder": "gotchas", "min_evidence": "observation",
                 "routing": {BACKEND: True}},
                {"key": "LOCAL", "folder": "gotchas", "min_evidence": "observation"},
            ],
            "backends": {BACKEND: {"type": BACKEND, "enabled": True, "config": {
                key: value for key, value in self.cfg.items() if not key.startswith("_")
            }}},
        }
        self.save_taxonomy()

    def save_taxonomy(self):
        write(self.root, ".claude/knowledge-services/taxonomy.json", json_text(self.taxonomy))

    def entry(self, local_id, *, content="Café de prueba.", title="Título de prueba",
              category="GOTCHA", tags=TAGS, sources=("docs/prueba.md",), version=1,
              receipt="valid", candidate=False):
        folder = "candidates" if candidate else "approved"
        target = KNOWLEDGE / folder / "gotchas" / f"{local_id}.md"
        source = f"docs/knowledge/candidates/gotchas/{local_id}.md"
        state = "propuesta" if candidate else "aprobado"
        path = write(self.root, target, (
            f"---\nid: {local_id}\nversion: {version}\nestado: {state}\n"
            f"category: {json_text(category)}\ntitle: {json_text(title)}\n"
            "evidencia: validated_case\nfuentes:\n"
            + "".join(f"  - {value}\n" for value in sources)
            + f"tags: {json_text(tags)}\n---\n\n{content}\n"
        ))
        operation = sha256(f"fixture:{local_id}:{version}".encode())
        if receipt != "missing" and not candidate:
            target_hash = sha256(path.read_bytes())
            record = {
                "operation_id": operation, "status": "complete", "source": source,
                "source_sha256": sha256(source.encode()), "target": target.as_posix(),
                "target_sha256": target_hash,
            }
            if receipt == "incomplete":
                record["status"] = "pending"
            write(self.root, RECEIPTS / f"{operation}.json", json_text(record))
            if receipt == "stale":
                with path.open("ab") as stream:
                    stream.write(b"Edicion posterior a la aprobacion.\n")
        return operation

    def entries(self):
        approved, errors = index.build_index(str(self.root))
        assert not errors, errors
        entries, errors, _ = taxonomy.entradas_enrutadas(self.taxonomy, BACKEND, approved)
        assert not errors, errors
        return entries

    def publish(self):
        ops = kairos.plan(self.entries(), self.cfg)
        # knowledge-sync persists ops in JSON before invoking apply.
        return kairos.apply(json.loads(json_text(ops)), self.cfg)


@pytest.fixture
def enqueue(tmp_path, monkeypatch):
    def no_network(*args, **kwargs):
        raise AssertionError("T-14 observes publication at the queue boundary, without network")

    monkeypatch.setattr(socket.socket, "connect", no_network)
    monkeypatch.setattr(socket.socket, "connect_ex", no_network)
    motor = kairos._motor_entrega()
    original = motor.encolar
    paths = set()

    def write_envelope(queue, key, record):
        assert Path(queue).resolve().is_relative_to(tmp_path.resolve())
        path = Path(original(queue, key, record))
        assert path.name == sha256(key.encode("utf-8")) + ".json"
        paths.add(path)
        return str(path)

    def envelopes():
        return {path: path.read_bytes() for path in sorted(paths)}

    monkeypatch.setattr(motor, "encolar", write_envelope)
    return envelopes


def publications(envelopes):
    result = []
    for path, raw in envelopes.items():
        record = json.loads(raw)
        body = record["cuerpo"].encode("utf-8")
        rpc = json.loads(body)
        assert rpc["jsonrpc"] == "2.0"
        assert rpc["method"] == "tools/call"
        assert "id" in rpc
        assert rpc["params"]["name"] == "publish_document"
        args = rpc["params"]["arguments"]
        doc = args["document"]
        assert record["grupo"] == doc["document_id"]
        assert record["orden"] == doc["version"]
        assert record["operacion"] == "publish"
        identity = f'{doc["document_id"]}@v{doc["version"]}#publish'
        assert path.name == sha256(identity.encode("utf-8")) + ".json"
        result.append((body, args["project_id"], doc))
    return result


def only_publication(envelopes):
    result = publications(envelopes())
    assert len(result) == 1, "La entrada publicable debe producir un sobre documental"
    return result[0]


def test_ca05_encola_dos_publicaciones_solo_de_aprobadas_enrutadas(tmp_path, enqueue):
    project = Project(tmp_path)
    project.entry("uno")
    project.entry("dos")
    project.entry("local", category="LOCAL")
    project.entry("candidata-1", candidate=True)
    project.entry("candidata-2", candidate=True)

    project.publish()

    assert sorted(doc["source"]["uri"] for _, _, doc in publications(enqueue())) == [
        f"custom-agents:{PROJECT}/dos#g1", f"custom-agents:{PROJECT}/uno#g1",
    ]


def test_ca06_uuidv5_estable_por_proyecto_id_y_generacion_inicial(tmp_path, enqueue):
    observed = {}
    for name, project_id, local_id in (
        ("initial", PROJECT, "uno"), ("fresh", PROJECT, "uno"),
        ("other-project", "otro-proyecto", "uno"), ("other-id", PROJECT, "dos"),
    ):
        project = Project(tmp_path / name)
        project.cfg["project_id"] = project_id
        project.entry(local_id, version=7)
        before = set(enqueue())
        project.publish()
        added = {path: raw for path, raw in enqueue().items() if path not in before}
        assert len(added) == 1, f"Falta la publicación de {name}"
        _, sent_project, doc = publications(added)[0]
        assert sent_project == project_id
        assert doc["source"]["uri"] == f"custom-agents:{project_id}/{local_id}#g1"
        assert doc["version"] == 1
        identifier = UUID(doc["document_id"])
        assert identifier.version == 5
        observed[name] = identifier

    assert observed["initial"] == observed["fresh"]
    assert len({observed["initial"], observed["other-project"], observed["other-id"]}) == 3


def test_ca06_sha256_del_content_utf8_y_tags_sin_perdidas(tmp_path, enqueue):
    project = Project(tmp_path)
    project.entry("uno", content="Café y edición.")
    project.publish()

    body, _, doc = only_publication(enqueue)
    assert doc["title"] == "Título de prueba"
    assert doc["category"] == "GOTCHA"
    assert doc["tags"] == list(TAGS)
    assert "Café y edición.".encode() in body
    assert doc["source"]["sha256"] == sha256(doc["content"].encode("utf-8"))


def test_ca28_evidencia_vincula_recibo_fuentes_y_nivel(tmp_path, enqueue):
    project = Project(tmp_path)
    sources = ("docs/" + "a" * 3995, *(f"docs/fuente-{n}.md" for n in range(17)))
    operation = project.entry("uno", sources=sources)
    project.publish()

    _, _, doc = only_publication(enqueue)
    validation = doc["validation"]
    evidence = validation["evidence"]
    assert validation["status"] == "validated"
    assert isinstance(validation["validated_by"], str) and validation["validated_by"]
    assert 1 <= len(evidence) <= 20
    assert all(1 <= len(item) <= 4000 for item in evidence)
    assert f"curator:operation:{operation}" in evidence
    assert set(sources) <= set(evidence)
    assert any("validated_case" in item for item in evidence)


@pytest.mark.parametrize(("receipt", "sources"), [
    ("missing", ("docs/prueba.md",)),
    ("stale", ("docs/prueba.md",)),
    ("incomplete", ("docs/prueba.md",)),
    ("valid", tuple(f"docs/fuente-{n}.md" for n in range(19))),
    ("valid", ("docs/" + "a" * 3996,)),
], ids=["sin-recibo", "editada", "recibo-incompleto", "21-evidencias", "4001-caracteres"])
def test_ca28_rechaza_entrada_con_aviso_y_remedio(tmp_path, enqueue, capsys, receipt, sources):
    project = Project(tmp_path)
    project.entry("rechazada", receipt=receipt, sources=sources)
    outcome = project.publish()

    assert not enqueue()
    captured = capsys.readouterr()
    diagnostics = json_text(outcome) + captured.out + captured.err
    assert "rechazada" in diagnostics and "knowledge-curator" in diagnostics, (
        "Se debe identificar la entrada omitida e indicar cómo volver a aprobarla"
    )


def test_ca19_redacta_todos_los_patrones_del_corpus_antes_del_hash(tmp_path, enqueue):
    project = Project(tmp_path)
    project.entry("uno", content="Introducción de prueba.\n\n" + "\n\n".join(privacy.CASOS_19.values()))
    project.publish()

    _, _, doc = only_publication(enqueue)
    assert "Introducción de prueba." in doc["content"]
    assert "[REDACTADO]" in doc["content"]
    assert not privacy._SECRETOS_19.search(doc["content"])
    assert not privacy.oraculo_detecta(doc)
    assert doc["source"]["sha256"] == sha256(doc["content"].encode("utf-8"))


@pytest.mark.parametrize("field", ["title", "category", "tags", "evidence", "json-key"])
def test_b2_redacta_documento_entero_antes_de_encolar(tmp_path, enqueue, field):
    project = Project(tmp_path)
    secret = "ValueForTheFixture123"
    url = f"https://example.test/origen?token={secret}&modo=prueba"
    assert privacy.oraculo_detecta(url)
    extras = {
        "title": {"title": url},
        "category": {"category": url},
        "tags": {"tags": (*TAGS, url)},
        "evidence": {"sources": (url,)},
        "json-key": {"sources": (json_text({url: "fuente"}),)},
    }
    if field == "category":
        project.taxonomy["categories"][0]["key"] = url
        project.save_taxonomy()
    operation = project.entry("uno", **extras[field])
    project.publish()

    body, _, doc = only_publication(enqueue)
    fields = {
        "title": doc["title"], "category": doc["category"], "tags": doc["tags"],
        "evidence": doc["validation"]["evidence"], "json-key": doc["validation"]["evidence"],
    }
    assert secret.encode() not in body
    assert "[REDACTADO]" in json_text(fields[field])
    assert not privacy.oraculo_detecta(doc)
    assert not privacy.oraculo_detecta(json_text(doc))
    assert f"curator:operation:{operation}" in doc["validation"]["evidence"]
    assert doc["source"]["sha256"] == sha256(doc["content"].encode("utf-8"))


def test_ca25_documento_excesivo_falla_permanentemente_y_no_se_encola(tmp_path, enqueue, capsys):
    project = Project(tmp_path)
    project.entry("excesivo", content="é" * 140_000)
    outcome = project.publish()

    assert not enqueue()
    captured = capsys.readouterr()
    diagnostics = (json_text(outcome) + captured.out + captured.err).lower()
    assert "excesivo" in diagnostics and "permanente" in diagnostics


def test_fix1_fase6_identifica_el_tope_del_contenido_redactado(tmp_path, enqueue, capsys):
    project = Project(tmp_path)
    content = "Linea normal token=abc.\n" * 8_000
    assert len(content) < 200_000
    project.entry("excesivo", content=content)

    outcome = project.publish()

    assert not enqueue()
    captured = capsys.readouterr()
    diagnostics = (json_text(outcome) + captured.out + captured.err).casefold()
    assert "excesivo" in diagnostics and "permanente" in diagnostics
    assert "contenido redactado supera el tope" in diagnostics, diagnostics


@pytest.mark.parametrize("offset", [-1, 0, 1], ids=["debajo", "exacto", "encima"])
def test_ca25_mide_el_sobre_rpc_completo_en_bytes_utf8(tmp_path, enqueue, capsys, offset):
    sample = Project(tmp_path / "sample")
    sample.entry("medida", content="é")
    sample.publish()
    sample_body, _, _ = only_publication(enqueue)
    sample_paths = set(enqueue())

    project = Project(tmp_path / "boundary")
    extra = LIMIT + offset - len(sample_body)
    project.entry("medida", content="é" * (1 + extra // 2) + "a" * (extra % 2))
    outcome = project.publish()
    added = {path: raw for path, raw in enqueue().items() if path not in sample_paths}

    if offset <= 0:
        assert len(added) == 1
        body, _, doc = publications(added)[0]
        assert len(body) == LIMIT + offset
        assert len(doc["content"]) < 200_000
    else:
        assert not added
        captured = capsys.readouterr()
        diagnostics = (json_text(outcome) + captured.out + captured.err).lower()
        assert "medida" in diagnostics and "permanente" in diagnostics


def test_edicion_encola_version_siguiente_y_conserva_el_cuerpo_entero(tmp_path, enqueue):
    project = Project(tmp_path)
    project.entry("uno", content="El mismo contenido.")
    project.publish()
    _, _, first_doc = only_publication(enqueue)
    first = enqueue()
    project.publish()
    assert enqueue() == first

    project.entry("uno", content="El mismo contenido.", title="Otro título",
                  tags=("etiqueta nueva",), sources=("docs/otra-fuente.md",), version=2)
    project.publish()

    after = enqueue()
    assert len(after) == 2
    assert {path: after[path] for path in first} == first
    docs = sorted((doc for _, _, doc in publications(after)), key=lambda doc: doc["version"])
    previous, current = docs
    assert previous == first_doc
    assert current["version"] == 2
    assert current["document_id"] == previous["document_id"]
    assert current["source"]["uri"] == previous["source"]["uri"]
    assert current["source"]["sha256"] == previous["source"]["sha256"]
    assert current["title"] == "Otro título"
    assert current["tags"] == ["etiqueta nueva"]
    assert "docs/otra-fuente.md" in current["validation"]["evidence"]
