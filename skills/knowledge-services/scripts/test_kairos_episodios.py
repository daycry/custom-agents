"""RED T-19. Captura local de episodios y contrato de remember con datos sintéticos."""

import importlib.util
import json
import re
import socket
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from uuid import UUID

import pytest

from fixtures import mcp_fake_server


HERE = Path(__file__).resolve().parent
BACKENDS = HERE.parent / "backends"
ASSETS = BACKENDS / "kairos_assets"
SHARED = HERE.parents[2] / "agent-kits" / "shared"
FIXTURE = HERE / "fixtures" / "ledger_hitos"
PROJECT = "proyecto-fixture"
SLUG = "iniciativa-fixture"
OBSERVATION = "observation.v1"
SUMMARY = "session-summary.v1"
MARKER = "[REDACTADO]"


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def json_lines(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


privacy = load_module("episodic_privacy", SHARED / "fixtures" / "oraculo_privacidad.py")
schema_subset = load_module("episodic_schema", SHARED / "schema-subset.py")
SECRET_KEYS = {
    "proveedor": privacy.CASOS_19["ghp_"],
    "jwt": privacy.CASOS_19["JWT"],
    "mp": privacy.CASOS_19["mp_"].split()[-1],
    "mpo": privacy.CASOS_19["mpo_"].split()[-1],
}


@pytest.fixture(scope="module")
def adapter():
    return load_module("episodic_adapter", BACKENDS / "kairos.py")


@pytest.fixture
def cfg(tmp_path):
    return {"_root": str(tmp_path), "project_id": PROJECT, "journal": True, "hitos": True}


@pytest.fixture(autouse=True)
def loopback_only(monkeypatch):
    def guard(connect):
        def guarded(sock, address):
            assert address[0] == "127.0.0.1", "La prueba solo admite el servidor falso local"
            return connect(sock, address)

        return guarded

    monkeypatch.setattr(socket.socket, "connect", guard(socket.socket.connect))
    monkeypatch.setattr(socket.socket, "connect_ex", guard(socket.socket.connect_ex))


@pytest.fixture
def sessions():
    return json_lines(FIXTURE / "journal.jsonl")


@pytest.fixture
def milestones():
    ledger = (FIXTURE / "tasks.md").read_text(encoding="utf-8")
    title = ledger.split("### T-01 — ", 1)[1].splitlines()[0]
    transitions = [
        {"tipo": "hito", "slug": SLUG, "origen": "tarea", "title": title,
         "content": "Se verificó la espera entre reintentos.", **record}
        for record in json_lines(FIXTURE / ".ledger-write" / "hitos.jsonl")
    ]
    artifacts = [
        ("veredicto", "tasks.md", ledger.split("**Veredicto del plugin**: ", 1)[1].strip()),
        ("decision", "evaluation.md", (FIXTURE / "evaluation.md").read_text(encoding="utf-8")),
        ("decision", "design.md", (FIXTURE / "design.md").read_text(encoding="utf-8")),
        ("retro", "retro.md", (FIXTURE / "retro.md").read_text(encoding="utf-8")),
    ]
    return transitions + [
        {"tipo": "hito", "slug": SLUG, "origen": kind, "artefacto": name, "ocurrencia": 1,
         "fecha": "2026-12-01T15:00:00Z", "title": name, "content": content}
        for kind, name, content in artifacts
    ]


def hit(milestones, **fields):
    return {**milestones[0], **fields}


def observation(**fields):
    quote = "La espera era constante"
    return {
        "schema_version": OBSERVATION, "type": "change", "title": "Reintentos",
        "facts": [{"statement": "Se midió la espera", "evidence_quote": quote}],
        "narrative": f"{quote}. Se corrigió el intervalo.",
        "concepts": [], "files_read": [], "files_modified": [], **fields,
    }


def arguments_in_queue(cfg):
    paths = sorted(Path(cfg["_root"]).rglob("outbox/*.json"))
    messages = [json.loads(read_json(path)["cuerpo"]) for path in paths]
    assert all(message["params"]["name"] == "remember" for message in messages)
    return [message["params"]["arguments"] for message in messages]


def events_in_queue(cfg, count):
    queued = arguments_in_queue(cfg)
    assert len(queued) == count, f"Se esperaban {count} en la cola episódica"
    return [arguments["event"] for arguments in queued]


def captured(adapter, episodes, cfg, count=1):
    adapter.capturar(episodes, cfg)
    return events_in_queue(cfg, count)


def failure_causes(cfg):
    return [
        read_json(path)["causa"]
        for path in Path(cfg["_root"]).rglob("dead-letter/*.causa.json")
    ]


def assert_permanent_failure(adapter, cfg, monkeypatch, episode, path):
    enqueued = []
    monkeypatch.setattr(adapter._motor_entrega(), "encolar", lambda *args: enqueued.append(args))
    adapter.capturar([episode], cfg)
    assert not enqueued, "Se intentó encolar un evento inválido"
    assert not arguments_in_queue(cfg)
    causes = failure_causes(cfg)
    assert len(causes) == 1, f"Falta el fallo permanente para {path}"
    assert path in causes[0]


def assert_event_contract(event, version):
    payload = event["payload"]
    structured = payload["structured"]
    assert structured["schema_version"] == version
    schema = schema_subset.load_schema(ASSETS / f"{version}.schema.json")
    assert schema_subset.validate(structured, schema) is None
    assert payload["validation_status"] == "observed"
    assert payload.get("category") != "agent-activity"
    assert all(not tag.startswith("capture:") for tag in (payload.get("tags") or []))
    assert "capture" not in event
    if version == OBSERVATION:
        for fact in structured["facts"]:
            assert fact["evidence_quote"] in structured["narrative"]


def test_cada_evento_respeta_su_esquema(adapter, cfg, sessions, milestones):
    events = captured(adapter, sessions + milestones, cfg, count=8)
    for event in events:
        assert_event_contract(event, SUMMARY if event["event_type"] == "summary" else OBSERVATION)


def test_hitos_de_cierre_veredicto_decision_y_retro(adapter, cfg, milestones):
    events = captured(adapter, milestones, cfg, count=6)
    expected = [
        ("note", "change", "Se verificó la espera entre reintentos."),
        ("note", "change", "Se verificó la espera entre reintentos."),
        ("note", "decision", "limpio"),
        ("note", "decision", "go para medir los reintentos"),
        ("note", "decision", "Se aprobó la espera progresiva."),
        ("learning", "discovery", "Medir los reintentos permitió detectar la causa."),
    ]
    actual = [(e["event_type"], e["payload"]["structured"]["type"], e["payload"]["content"]) for e in events]
    for kind, observation_type, quote in expected:
        matches = [(k, t, text) for k, t, text in actual if (k, t) == (kind, observation_type) and quote in text]
        assert matches, (kind, observation_type, quote)
        actual.remove(matches[0])


def assert_stable_identity(first, second, other_project):
    for field in ("item_id", "event_id"):
        ids = {e[field] for e in first}
        assert len(ids) == len(first)
        assert all(UUID(identity).version == 5 for identity in ids)
        assert ids == {e[field] for e in second}
        assert ids.isdisjoint(e[field] for e in other_project)
    assert all(type(e["version"]) is int and e["version"] == 1 for e in first + second + other_project)


def independent_captures(adapter, cfg, episodes, count):
    root = Path(cfg["_root"])
    first, second, other = [
        {**cfg, "_root": str(root / "primera")},
        {**cfg, "_root": str(root / "segunda")},
        {**cfg, "_root": str(root / "otro-proyecto"), "project_id": "otro-proyecto"},
    ]
    for target in (first, second, other):
        Path(target["_root"]).mkdir()
    run = subprocess.run(
        [sys.executable, "-c", """
import json
import runpy
import sys
from unittest.mock import patch

# La captura prepara sobres locales. La prueba del servidor falso ocurre en el proceso padre.
with (
    patch("socket.socket.connect", side_effect=AssertionError("Captura intentó conectarse")),
    patch("socket.socket.connect_ex", side_effect=AssertionError("Captura intentó conectarse")),
):
    runpy.run_path(sys.argv[1])["capturar"](*json.loads(sys.argv[2]))
""",
         str(BACKENDS / "kairos.py"), json.dumps([episodes, second])],
        cwd=second["_root"], stdin=subprocess.DEVNULL, capture_output=True, text=True,
        encoding="utf-8", timeout=15,
    )
    assert run.returncode == 0, run.stderr
    return (
        events_in_queue(second, count),
        captured(adapter, episodes, first, count),
        captured(adapter, episodes, other, count),
    )


def test_uuidv5_estables_y_distintos_al_reabrir_o_cambiar_proyecto(adapter, cfg, milestones):
    assert_stable_identity(*independent_captures(adapter, cfg, milestones, count=6))


def test_identidad_de_cierre_depende_de_la_ocurrencia_aunque_el_texto_y_fecha_coincidan(adapter, cfg, milestones):
    first = hit(milestones)
    closed_again = {**first, "ocurrencia": 2}
    events = captured(adapter, [first, closed_again], cfg, count=2)
    assert len({event["event_id"] for event in events}) == 2
    assert len({event["item_id"] for event in events}) == 2


def test_identidad_de_sessionend_usa_la_entrada_aunque_el_texto_y_fecha_coincidan(adapter, cfg, sessions):
    first = sessions[0]
    resumed = {**first, "id_entrada": sessions[1]["id_entrada"]}
    events = captured(adapter, [first, resumed], cfg, count=2)
    assert len({event["event_id"] for event in events}) == 2
    assert len({event["item_id"] for event in events}) == 2


def test_sessionend_reanudado_tiene_dos_identidades_sin_conflicto(adapter, cfg, sessions):
    first, second, other = independent_captures(adapter, cfg, sessions, count=2)
    assert_stable_identity(first, second, other)
    assert {e["payload"]["content"] for e in first} == {s["resumen"] for s in sessions}
    profile = read_json(ASSETS / "mcp-fixture.json")
    bearer = "fixture-episodic-write"
    mcp, rules = adapter._recursos_mcp()
    with mcp_fake_server.mcp_fake_server(bearer=bearer, profile=profile) as server:
        client = mcp.McpClient(f"http://127.0.0.1:{server.port}", bearer=bearer, error_rules=rules)
        assert "error" not in client.initialize()
        for event in first + second:
            assert event["event_type"] == "summary"
            assert event["session_id"] == sessions[0]["session_id"]
            assert event["agent_id"] == "custom-agents"
            assert event["generate"] is False
            result = client.call_tool("remember", {"event": event}, write=True)
            assert "error" not in result, result
            assert result["result"]["structuredContent"]["event_id"] == event["event_id"]


@pytest.mark.parametrize("pattern", list(privacy.CASOS_19))
def test_redacta_cada_patron_en_ledger_journal_y_estructura(adapter, cfg, milestones, sessions, pattern):
    sample = privacy.CASOS_19[pattern]
    text = f"Hallazgo de prueba: {sample}"
    episodes = [
        hit(milestones, content=text, structured=observation(narrative=text, facts=[
            {"statement": text, "evidence_quote": sample},
        ])),
        {**sessions[0], "resumen": text, "continuidad": {"peticion": text}},
    ]
    events = captured(adapter, episodes, cfg, count=2)
    for event in events:
        payload = event["payload"]
        for written in (payload["content"], json.dumps(payload["structured"], ensure_ascii=False)):
            assert MARKER in written
            assert not privacy._SECRETOS_19.search(written)
        serialized = json.dumps(event, ensure_ascii=False)
        assert not privacy._SECRETOS_19.search(serialized)
        assert not privacy.oraculo_detecta(event)


def test_el_mismo_texto_redactado_conserva_el_sobre(adapter, cfg, milestones):
    root = Path(cfg["_root"])
    roots = (root / "primera", root / "segunda")
    secrets = ("Sup3rS3cr3t", "Zx8K2pQ9vL3mN7rT5wY1aB")
    envelopes = []
    for folder, secret in zip(roots, secrets, strict=True):
        folder.mkdir()
        target = {**cfg, "_root": str(folder)}
        text = f"Comprobación de configuración\npassword={secret}"
        event, = captured(adapter, [hit(milestones, content=text)], target)
        assert f"password={MARKER}" in event["payload"]["content"]
        path, = folder.rglob("outbox/*.json")
        envelopes.append(read_json(path))
    assert envelopes[0]["cuerpo"] == envelopes[1]["cuerpo"]
    assert envelopes[0]["revision"] == envelopes[1]["revision"]


@pytest.mark.parametrize("pattern", list(SECRET_KEYS))
def test_una_clave_sensible_de_structured_no_llega_al_evento(adapter, cfg, milestones, pattern):
    secret = SECRET_KEYS[pattern]
    valid = hit(milestones)
    invalid = hit(milestones, ocurrencia=2, structured=observation(**{secret: "valor de prueba"}))
    adapter.capturar([valid, invalid], cfg)
    arguments = arguments_in_queue(cfg)
    assert arguments, "El hito sano debe encolarse junto al caso de clave sensible"
    assert secret not in json.dumps(arguments)
    if len(arguments) == 1:
        causes = failure_causes(cfg)
        assert len(causes) == 1 and "/payload/structured" in causes[0]
        assert secret not in causes[0]
    else:
        assert len(arguments) == 2
        for entry in arguments:
            assert_event_contract(entry["event"], OBSERVATION)


@pytest.mark.parametrize("fields", [
    {"password": "Sup3rS3cr3t"},
    {"key": "Zx8K2pQ9vL3mN7rT5wY1aB"},
], ids=["nombre-sensible", "alta-entropia"])
def test_remember_no_propaga_fields_de_trabajos(adapter, cfg, milestones, fields):
    adapter.capturar([hit(milestones), hit(milestones, ocurrencia=2, fields=fields)], cfg)
    arguments = arguments_in_queue(cfg)
    assert arguments, "El hito sano debe encolarse junto al caso de fields sensibles"
    serialized = json.dumps(arguments)
    assert '"fields"' not in serialized
    assert all(secret not in serialized for secret in fields.values())
    if len(arguments) == 1:
        causes = failure_causes(cfg)
        assert len(causes) == 1 and "/fields" in causes[0]
        assert all(secret not in causes[0] for secret in fields.values())
    else:
        assert len(arguments) == 2


@pytest.mark.parametrize(("field", "limit", "prefix"), [
    ("title", 500, "/payload"), ("content", 100_000, "/payload"),
    ("session_id", 200, ""), ("agent_id", 200, ""),
])
def test_limites_externos_aceptan_el_maximo(adapter, cfg, milestones, field, limit, prefix):
    value = ("ensayo " * limit)[:limit]
    event, = captured(adapter, [hit(milestones, **{field: value})], cfg)
    container = event["payload"] if prefix else event
    assert container[field] == value


@pytest.mark.parametrize(("field", "limit", "prefix"), [
    ("title", 500, "/payload"), ("content", 100_000, "/payload"),
    ("session_id", 200, ""), ("agent_id", 200, ""),
])
def test_limites_externos_rechazan_exceso(adapter, cfg, monkeypatch, milestones, field, limit, prefix):
    value = ("ensayo " * limit)[:limit + 1]
    assert_permanent_failure(adapter, cfg, monkeypatch, hit(milestones, **{field: value}), f"{prefix}/{field}")


@pytest.mark.parametrize("field", ["session_id", "agent_id"])
@pytest.mark.parametrize("pattern", list(SECRET_KEYS))
def test_identificadores_con_forma_de_secreto_se_rechazan(adapter, cfg, monkeypatch, milestones, field, pattern):
    assert_permanent_failure(adapter, cfg, monkeypatch, hit(milestones, **{field: SECRET_KEYS[pattern]}), f"/{field}")


@pytest.mark.parametrize(("version", "example", "path"), [
    (OBSERVATION, "unknown-type", "/type"),
    (OBSERVATION, "missing-narrative", "/narrative"),
    (OBSERVATION, "title-too-long", "/title"),
    (OBSERVATION, "narrative-too-long", "/narrative"),
    (OBSERVATION, "quote-too-long", "/facts/0/evidence_quote"),
    (OBSERVATION, "too-many-facts", "/facts"),
    (OBSERVATION, "duplicate-concepts", "/concepts"),
    (OBSERVATION, "too-many-files", "/files_read"),
    (SUMMARY, "wrong-type-next-steps", "/next_steps"),
    (SUMMARY, "empty-request", "/request"),
])
def test_ejemplo_de_esquema_invalido_no_se_encola(adapter, cfg, monkeypatch, milestones, sessions,
                                                       version, example, path):
    example_path = ASSETS / "ejemplos" / version / "invalid" / f"invalid-{example}.json"
    structured = read_json(example_path)
    episode = hit(milestones) if version == OBSERVATION else sessions[0]
    assert_permanent_failure(adapter, cfg, monkeypatch, {**episode, "structured": structured},
                             f"/payload/structured{path}")


@pytest.mark.parametrize(("version", "example"), [
    (OBSERVATION, "bugfix"), (OBSERVATION, "unicode"),
    (SUMMARY, "complete"), (SUMMARY, "at-every-limit"),
])
def test_ejemplos_validos_respetan_el_esquema(adapter, cfg, milestones, sessions, version, example):
    structured = read_json(ASSETS / "ejemplos" / version / "valid" / f"valid-{example}.json")
    episode = hit(milestones) if version == OBSERVATION else sessions[0]
    event, = captured(adapter, [{**episode, "structured": structured}], cfg)
    assert_event_contract(event, version)


def test_observacion_en_limites_con_citas_literales(adapter, cfg, milestones):
    structured = read_json(ASSETS / "ejemplos" / OBSERVATION / "valid" / "valid-at-every-limit.json")
    # El ejemplo vendorizado prueba el esquema. Aquí también se anclan sus citas.
    quote = ("La espera creció. " * 120)[:2000]
    structured["narrative"] = quote * 10
    for fact in structured["facts"]:
        fact["evidence_quote"] = quote
    event, = captured(adapter, [hit(milestones, structured=structured)], cfg)
    assert_event_contract(event, OBSERVATION)
    projected = event["payload"]["structured"]
    assert len(projected["narrative"]) == 20_000
    assert len(projected["facts"]) == 20
    assert all(len(fact["evidence_quote"]) == 2_000 for fact in projected["facts"])


@pytest.mark.parametrize(("fields", "path"), [
    ({"facts": [{"statement": "Se midió", "evidence_quote": "Cita ausente"}]}, "/facts/0/evidence_quote"),
    ({"files_read": ["uno.py", "uno.py"]}, "/files_read"),
    ({"files_modified": ["uno.py", "uno.py"]}, "/files_modified"),
    ({"concepts": list(range(1001))}, ""),
    ({"concepts": [[[[[[[["concepto"]]]]]]]]}, ""),
], ids=["cita-ausente", "lecturas-duplicadas", "cambios-duplicados", "nodos", "profundidad"])
def test_estructura_invalida_con_ruta(adapter, cfg, monkeypatch, milestones, fields, path):
    episode = hit(milestones, structured=observation(**fields))
    assert_permanent_failure(adapter, cfg, monkeypatch, episode, f"/payload/structured{path}")


def grounded(**fields):
    return {"subject": "Cola", "predicate": "usa", "object": "espera", "evidence_quote": "La espera",
            "valid_from": "2026-12-01T09:00:00Z", "valid_until": "2026-12-01T10:00:00Z", **fields}


@pytest.fixture
def datetime_py310(adapter, monkeypatch):
    class DateTime310(datetime):
        @classmethod
        def fromisoformat(cls, value):
            fraction = re.match(r".{11}\d{2}:\d{2}:\d{2}\.(\d+)", value)
            if value.endswith("Z") or (fraction and len(fraction[1]) not in (3, 6)):
                raise ValueError(f"Invalid isoformat string: {value!r}")
            return super().fromisoformat(value)

    monkeypatch.setattr(adapter, "datetime", DateTime310, raising=False)


@pytest.mark.parametrize(("start_time", "end_time"), [
    pytest.param("09:00:00Z", "09:00:00-00:00", id="inicio-Z"),
    pytest.param("11:00:00+02:00", "09:00:00Z", id="fin-Z"),
    *[
        pytest.param(f"11:00:00.{fraction}+02:00", f"09:00:00.{fraction}-00:00",
                     id=f"{len(fraction)}-decimales")
        for fraction in ("1", "12", "123", "1234", "12345", "123456")
    ],
])
def test_py310_valida_fecha_de_sesion_y_vigencia(
    adapter, cfg, datetime_py310, sessions, milestones, start_time, end_time,
):
    start = f"2026-12-01T{start_time}"
    end = f"2026-12-01T{end_time}"
    fact = grounded(valid_from=start, valid_until=end)
    session = {**sessions[0], "fecha": start}
    milestone = hit(milestones, fecha="2026-12-01T10:00:00+00:00", content="La espera", facts=[fact])

    result = adapter.capturar([session, milestone], cfg)

    assert [failure["causa"] for failure in result["fallos"]] == []
    events = {event["event_type"]: event for event in events_in_queue(cfg, 2)}
    assert events["summary"]["occurred_at"] == start
    assert events["note"]["payload"]["facts"] == [fact]


@pytest.mark.parametrize("invalid", [
    "2026-02-30T09:00:00+02:00",
    "2026-12-01T09:00:00+25:00",
    "2026-12-01T09:00:00",
], ids=["fecha-imposible", "offset-imposible", "sin-zona"])
@pytest.mark.parametrize(("field", "path"), [
    ("fecha", "/occurred_at"),
    ("valid_from", "/payload/facts/0/valid_from"),
    ("valid_until", "/payload/facts/0/valid_until"),
])
def test_py310_rechaza_fecha_invalida_con_ruta(
    adapter, cfg, monkeypatch, datetime_py310, sessions, milestones, field, path, invalid,
):
    if field == "fecha":
        episode = {**sessions[0], field: invalid}
    else:
        dates = {"valid_from": "2026-12-01T09:00:00+00:00", "valid_until": "2026-12-01T10:00:00+00:00"}
        dates[field] = invalid
        episode = hit(milestones, fecha="2026-12-01T10:00:00+00:00",
                      content="La espera", facts=[grounded(**dates)])

    assert_permanent_failure(adapter, cfg, monkeypatch, episode, path)


@pytest.mark.parametrize(("value", "normalized"), [
    ("2026-12-01T09:00:00Z", "2026-12-01T09:00:00+00:00"),
    ("2026-12-01t09:00:00z", "2026-12-01T09:00:00+00:00"),
    ("2026-12-01 09:00-0200", "2026-12-01T09:00:00-02:00"),
    ("2026-12-01T09:00:00,1234567+0200", "2026-12-01T09:00:00.123456+02:00"),
    ("2026-12-01T09:00:00.12-00:00", "2026-12-01T09:00:00.120000+00:00"),
])
def test_fecha_episodica_normaliza_las_variantes_aceptadas_por_el_servidor(
    adapter, datetime_py310, value, normalized,
):
    assert adapter._fecha_episodica(value, "/occurred_at").isoformat() == normalized


@pytest.mark.parametrize("value", [
    "2026-12-01T09Z",
    "2026-12-01T09:00:00+02",
    "2026-12-01T09:00:00+02:00:30",
    "2026-12-01T09:00:00+00:60",
    "2026-12-01T09:00:00+24:00",
    "2026-12-01T09:00:00.５Z",
    "2026-12-01T09:00:00 Z",
    "2026-12-01T09:00:00Z\n",
    "2026-12-01X09:00:00Z",
    "20261201T090000Z",
    "2026-W48-2T09:00:00Z",
    "2026-02-30T09:00:00Z",
    "2026-12-31T23:59:60Z",
])
def test_fecha_episodica_rechaza_formatos_fuera_del_contrato(adapter, datetime_py310, value):
    with pytest.raises(adapter._EpisodioInvalido, match=r"^/occurred_at:"):
        adapter._fecha_episodica(value, "/occurred_at")


def test_las_citas_de_facts_se_anclan_en_los_tres_campos_redactados(adapter, cfg, milestones):
    sample = privacy.CASOS_19["JWT"]
    quote = f"Se midió\nSe halló {sample}\nSe corrigió"
    episode = hit(milestones, content="Se midió", problem=f"Se halló {sample}", correction="Se corrigió",
                  facts=[grounded(evidence_quote=quote)])
    event, = captured(adapter, [episode], cfg)
    payload = event["payload"]
    source = "\n".join(payload[key] for key in ("content", "problem", "correction"))
    evidence, = [fact["evidence_quote"] for fact in payload["facts"]]
    assert evidence == quote.replace(sample, MARKER)
    assert evidence in source
    assert sample not in json.dumps(event)


def test_facts_acepta_las_longitudes_y_cantidad_maximas(adapter, cfg, milestones):
    subject = ("La cola " * 40)[:300]
    predicate = ("espera " * 30)[:200]
    obj = ("cada vez más " * 160)[:2000]
    quote = ("La espera era constante. " * 160)[:4000]
    facts = [grounded(subject=subject, predicate=predicate, object=obj, evidence_quote=quote)
             for _ in range(30)]
    event, = captured(adapter, [hit(milestones, content=quote, facts=facts)], cfg)
    assert event["payload"]["facts"] == facts


@pytest.mark.parametrize(("facts", "path"), [
    ([grounded()] * 31, ""),
    ([grounded(subject="")], "/0/subject"),
    ([grounded(subject="a" * 301)], "/0/subject"),
    ([grounded(predicate="")], "/0/predicate"),
    ([grounded(predicate="a" * 201)], "/0/predicate"),
    ([grounded(object="")], "/0/object"),
    ([grounded(object="a" * 2001)], "/0/object"),
    ([grounded(evidence_quote="")], "/0/evidence_quote"),
    ([grounded(evidence_quote="a" * 4001)], "/0/evidence_quote"),
    ([grounded(evidence_quote="cita ajena")], "/0/evidence_quote"),
    ([grounded(valid_from="2026-12-01T09:00:00")], "/0/valid_from"),
    ([grounded(valid_until="2026-12-01T10:00:00")], "/0/valid_until"),
    ([grounded(valid_until="2026-12-01T08:00:00Z")], "/0"),
], ids=["31-facts", "sujeto-vacio", "sujeto-largo", "predicado-vacio", "predicado-largo", "objeto-vacio",
        "objeto-largo", "cita-vacia", "cita-larga", "cita-no-literal", "inicio-sin-zona", "fin-sin-zona",
        "fechas-invertidas"])
def test_facts_invalidos_no_se_encolan(adapter, cfg, monkeypatch, milestones, facts, path):
    episode = hit(milestones, content="La espera", facts=facts)
    assert_permanent_failure(adapter, cfg, monkeypatch, episode, f"/payload/facts{path}")
