"""T-07: combinar lecturas de varios adaptadores por el mismo intent."""

import importlib.util
import json
from pathlib import Path
from threading import Event
from time import monotonic, sleep
from types import SimpleNamespace

import pytest


SHARED = Path(__file__).resolve().parents[1] / "agent-kits/shared"
INTENT = "temporal"
COMMON = "fixture.DECISION.compartida"
ONLY_A = "fixture.DECISION.alfa"
ONLY_B = "fixture.DECISION.beta"


def hit(identity):
    return {"id": identity, "estado": "aprobado", "evidencia": "observation", "version": 2,
            "ruta": f"docs/knowledge/approved/adr/{identity.rsplit('.', 1)[-1]}.md",
            "tipo": "adr", "titular": identity}


def response(*identities, motivo=""):
    return {"aciertos": [hit(identity) for identity in identities], "descartados": 0, "motivo": motivo}


def adapter(query, *, may_read=True):
    return SimpleNamespace(
        consultar=query,
        puede_leer=lambda cfg: {"puede": may_read, "razon": "permiso de lectura denegado"},
    )


@pytest.fixture
def router(tmp_path, monkeypatch):
    spec = importlib.util.spec_from_file_location("router_multi_fixture", SHARED / "knowledge-find.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    original_load = module._cargar_modulo
    adapters = {}

    def load(path, name):
        if Path(path).name == "__init__.py":
            return SimpleNamespace(cargar_adaptador=lambda kind, directorios: adapters[kind])
        return original_load(path, name)

    monkeypatch.setattr(module, "_cargar_modulo", load)
    policy = tmp_path / ".claude/knowledge-services/taxonomy.json"
    policy.parent.mkdir(parents=True)

    def configure(first, second, *, timeout_ms=1000):
        adapters.update(alpha=first, beta=second)
        cfg = {"router": {"intents": {INTENT: True}}, "timeout_ms": timeout_ms,
               "read": {"enabled": True, "timeout_ms": timeout_ms}}
        # Declara beta primero para que el orden de configuración difiera del orden alfabético.
        settings = {"version": 1, "backends": {
            name: {"type": kind, "enabled": True, "config": cfg}
            for name, kind in (("b", "beta"), ("a", "alpha"))
        }}
        policy.write_text(json.dumps(settings), encoding="utf-8")
        return module, tmp_path

    return configure


def cli_json(module, root, capsys, limit):
    code = module.main(["--root", str(root), "--intent", INTENT, "--limit", str(limit), "--json", "memoria"])
    out, err = capsys.readouterr()
    assert code == 0, err
    return json.loads(out)


def sources(remote_hit):
    ids = remote_hit.get("backends", remote_hit.get("backend"))
    if isinstance(ids, str):
        return {ids}
    assert isinstance(ids, list), remote_hit
    return set(ids)


def test_combina_y_deduplica_con_procedencia_de_ambos(router, capsys):
    module, root = router(adapter(lambda cfg, q: response(COMMON, ONLY_A)),
                          adapter(lambda cfg, q: response(COMMON, ONLY_B)))
    data = cli_json(module, root, capsys, limit=10)
    ids = [row["id"] for row in data["aciertos"]]
    assert sorted(ids) == sorted((COMMON, ONLY_A, ONLY_B))
    assert {row["id"]: sources(row) for row in data["aciertos"]} == {
        COMMON: {"a", "b"}, ONLY_A: {"a"}, ONLY_B: {"b"},
    }


def test_consulta_ambos_a_la_vez_y_orden_no_depende_de_quien_termina_primero(router, capsys):
    def configure(first_to_finish):
        ready = {name: Event() for name in ("a", "b")}
        overlap = []

        def consult(name, other, identity):
            def query(cfg, q):
                if name != first_to_finish:
                    concurrent = ready[other].wait(timeout=0.6)
                    overlap.append(concurrent)
                    if concurrent:
                        sleep(0.03)
                ready[name].set()
                return response(identity)
            return adapter(query)

        module, root = router(consult("a", "b", ONLY_A), consult("b", "a", ONLY_B))
        data = cli_json(module, root, capsys, limit=10)
        assert overlap == [True], "El backend lento esperó al otro, pero el router no lo consultó a tiempo"
        return [row["id"] for row in data["aciertos"]]

    first = configure("b")
    second = configure("a")
    assert set(first) == {ONLY_A, ONLY_B}
    assert first == second


def test_limit_se_aplica_despues_de_combinar_y_deduplicar(router, capsys):
    module, root = router(adapter(lambda cfg, q: response(COMMON, ONLY_A)),
                          adapter(lambda cfg, q: response(COMMON, ONLY_B)))
    combined = cli_json(module, root, capsys, limit=10)["aciertos"]
    limited = cli_json(module, root, capsys, limit=2)["aciertos"]
    assert len(combined) == 3, "Falta el resultado exclusivo del segundo backend"
    assert limited == combined[:2]


@pytest.mark.parametrize("problem", ["caído", "denegado"])
def test_un_backend_no_disponible_deja_motivo_y_el_otro_responde(router, capsys, problem):
    consulted = []

    def unavailable(cfg, query):
        consulted.append(True)
        return response(motivo="servidor caído")

    module, root = router(adapter(lambda cfg, q: response(ONLY_A)),
                          adapter(unavailable, may_read=problem == "caído"))
    data = cli_json(module, root, capsys, limit=10)
    assert data["router"]["origen"] == "backend"
    assert [row["id"] for row in data["aciertos"]] == [ONLY_A]
    assert consulted == ([True] if problem == "caído" else [])
    assert problem in data["router"]["motivo"]


def test_un_backend_agota_su_plazo_y_el_acierto_del_otro_se_conserva(router, capsys):
    entered, release = Event(), Event()

    def stalled(cfg, query):
        entered.set()
        release.wait(timeout=3)
        return response(ONLY_B)

    module, root = router(adapter(lambda cfg, q: response(ONLY_A)), adapter(stalled), timeout_ms=200)
    start = monotonic()
    try:
        data = cli_json(module, root, capsys, limit=10)
    finally:
        release.set()

    assert entered.is_set(), "El router omitió el segundo backend"
    assert monotonic() - start < 1.5, "El router esperó más allá del plazo del backend"
    assert [row["id"] for row in data["aciertos"]] == [ONLY_A]
    assert data["router"]["motivo"].strip()
