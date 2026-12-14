"""T-07: combinar lecturas de varios adaptadores por el mismo intent."""

import importlib.util
import json
import queue
import threading
import time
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


def hit(identity, *, version=2):
    return {"id": identity, "estado": "aprobado", "evidencia": "observation", "version": version,
            "ruta": f"docs/knowledge/approved/adr/{identity.rsplit('.', 1)[-1]}.md",
            "tipo": "adr", "titular": identity}


def response(*identities, motivo="", version=2):
    return {"aciertos": [hit(identity, version=version) for identity in identities],
            "descartados": 0, "motivo": motivo}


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

    def configure(first, second, *, timeout_ms=1000, additional=()):
        adapters.update(alpha=first, beta=second)
        adapters.update(additional)
        cfg = {"router": {"intents": {INTENT: True}}, "timeout_ms": timeout_ms,
               "read": {"enabled": True, "timeout_ms": timeout_ms}}
        # Declara beta primero para que el orden de configuración difiera del orden alfabético.
        kinds = {"b": "beta", "a": "alpha"}
        kinds.update((name, name) for name, _ in additional)
        settings = {"version": 1, "backends": {
            name: {"type": kind, "enabled": True, "config": cfg}
            for name, kind in kinds.items()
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


def test_deduplica_por_id_y_version_con_procedencia_por_version(router, capsys):
    v1 = adapter(lambda cfg, q: response(COMMON, version=1))
    v2 = adapter(lambda cfg, q: response(COMMON, version=2))
    module, root = router(v1, v2, additional=(("c", v2),))

    hits = cli_json(module, root, capsys, limit=10)["aciertos"]

    assert [(row["id"], row["version"], sources(row)) for row in hits] == [
        (COMMON, 1, {"a"}), (COMMON, 2, {"b", "c"}),
    ]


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


@pytest.mark.serie
def test_ocho_backends_bloqueados_no_impiden_responder_al_noveno(router, capsys):
    release = Event()

    def stalled(cfg, query):
        release.wait(timeout=5)
        return response()

    blocker = adapter(stalled)
    stalled_backends = [(f"h{index}", blocker) for index in range(6)]
    fast_backend = ("z", adapter(lambda cfg, q: response(ONLY_B)))
    module, root = router(blocker, blocker, additional=(*stalled_backends, fast_backend))

    start = monotonic()
    try:
        data = cli_json(module, root, capsys, limit=10)
        elapsed = monotonic() - start
    finally:
        release.set()

    assert [row["id"] for row in data["aciertos"]] == [ONLY_B], data["router"]
    assert data["router"]["backend"] == "z"
    assert elapsed < 2.5, "El router excedió el plazo común de un segundo"


@pytest.mark.parametrize("coste_arranque", [0.0, 1.0], ids=["tope-con-aviso", "plazo-de-arranque"])
def test_m5_acota_el_arranque_con_1550_backends_colgados(router, monkeypatch, coste_arranque):
    bloqueado = adapter(lambda cfg, q: pytest.fail("el planificador simulado debe dejarlo colgado"))
    rapido = adapter(lambda cfg, q: response(ONLY_A))
    colgados = tuple((f"h{index:04}", bloqueado) for index in range(1549))
    module, root = router(rapido, bloqueado, additional=colgados)
    reloj = 0.0
    arranques = []
    cola_real = queue.SimpleQueue

    class ColaSimulada:
        def __init__(self):
            self.resultados = cola_real()

        def put(self, resultado):
            self.resultados.put(resultado)

        def get(self, *, timeout):
            nonlocal reloj
            try:
                return self.resultados.get_nowait()
            except queue.Empty:
                reloj += timeout
                raise

    class HiloSimulado:
        def __init__(self, *, target, args, daemon):
            self.target = target
            self.args = args

        def start(self):
            nonlocal reloj
            arranques.append(reloj)
            # El primer backend responde de inmediato. Los demás quedan pendientes
            # sin ocupar hilos reales ni devolver resultados a la cola.
            if len(arranques) == 1:
                self.target(*self.args)
            reloj += coste_arranque

    with monkeypatch.context() as entorno:
        entorno.setattr(threading, "Thread", HiloSimulado)
        entorno.setattr(queue, "SimpleQueue", ColaSimulada)
        entorno.setattr(time, "monotonic", lambda: reloj)
        aciertos, info = module.consultar_intent(str(root), INTENT, texto="memoria", limit=10)

    assert [fila["id"] for fila in aciertos or []] == [ONLY_A]
    if coste_arranque:
        assert arranques == [0.0], f"{len(arranques) - 1} arranques tras vencer el plazo común"
    else:
        assert 1 < len(arranques) < 1551, f"se arrancaron {len(arranques)} hilos sin tope"
        assert any(palabra in info["motivo"].casefold()
                   for palabra in ("tope", "límite", "recort")), info["motivo"]
    assert reloj <= 1.0, f"el router agotó {reloj} s de un plazo común de 1 s"
