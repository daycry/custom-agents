"""Tests de `capabilities.py` (knowledge-services T-13, ADR-018 punto 7 / CA-14).

Contrato de una capacidad: {id, config_path, enabled, health, doctor, setup_step}. `enabled`,
`health` y `doctor` pueden ser valores estáticos o callables `f(root)`; el registro los evalúa
sin que `/doctor`/`/setup` necesiten saber cuál. Una capacidad cuyo `health`/`enabled` lanza
degrada a `error` sin tumbar la evaluación de las demás.
"""
import importlib.util
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def _load():
    spec = importlib.util.spec_from_file_location("capabilities", os.path.join(HERE, "capabilities.py"))
    mod = importlib.util.module_from_spec(spec)
    sys.modules["capabilities"] = mod
    spec.loader.exec_module(mod)
    return mod


cap_mod = _load()


def _taxonomy(root, backends=None):
    cfg = {
        "version": 1,
        "id_prefix": "ca",
        "categories": [{"key": "DECISION", "folder": "adr", "min_evidence": "human_confirmed_rule"}],
        "evidence_levels": ["observation", "single_case", "validated_case",
                             "multiple_validated_cases", "human_confirmed_rule"],
    }
    if backends is not None:
        cfg["backends"] = backends
    d = os.path.join(root, ".claude", "knowledge-services")
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, "taxonomy.json"), "w", encoding="utf-8") as f:
        json.dump(cfg, f)
    return cfg


# ------------------------------------------------------------------ contrato basico

def test_registro_base_declara_knowledge_gate_y_training():
    """plugin-audit-2 T-08: el registro conserva `REGISTRO`/`registrar()` con las capacidades del marco."""
    ids = {c["id"] for c in cap_mod.REGISTRO}
    assert {"knowledge-gate", "training"} <= ids
    assert callable(cap_mod.registrar)


def test_capacidad_tiene_las_seis_claves_del_contrato():
    for cap in cap_mod.REGISTRO:
        assert set(cap.keys()) >= {"id", "config_path", "enabled", "health", "doctor", "setup_step"}


def test_sin_dependencias_externas():
    with open(os.path.join(HERE, "capabilities.py"), "r", encoding="utf-8") as f:
        texto = f.read()
    for prohibido in ("import requests", "import yaml", "import jsonschema"):
        assert prohibido not in texto


# ------------------------------------------------------------------ evaluacion sobre un proyecto

def test_knowledge_gate_habilitado_sin_taxonomy_de_proyecto(tmp_path):
    root = str(tmp_path)
    resultado = cap_mod.enumerar(root)
    kg = next(c for c in resultado if c["id"] == "knowledge-gate")
    assert kg["enabled"] is True
    assert kg["health"]["estado"] == "ok"


def test_taxonomia_heredada_con_backends_sin_adaptador_no_rompe_el_registro(tmp_path):
    """plugin-audit-2 T-08: una taxonomia que aun declara backends sin adaptador se valida con las
    reglas genericas; el registro no inventa capacidades para ellos y `/doctor` sigue limpio."""
    root = str(tmp_path)
    _taxonomy(root, backends={"antiguo-a": {"type": "antiguo", "enabled": True, "config": {}},
                              "antiguo-b": {"type": "otro-antiguo", "enabled": True, "config": {}}})
    resultado = cap_mod.enumerar(root)
    assert {c["id"] for c in resultado} == {"knowledge-gate", "training"}
    kg = next(c for c in resultado if c["id"] == "knowledge-gate")
    assert kg["health"]["estado"] == "ok"
    # gap 3 (fix1 Fase 2): los backends declarados y activos llegan a `/doctor` por el contrato
    # generico `health.backends` (sin codigo por backend); los desactivados no.
    assert kg["health"]["backends"] == ["antiguo-a", "antiguo-b"]


def test_knowledge_gate_solo_lista_los_backends_activos(tmp_path):
    root = str(tmp_path)
    _taxonomy(root, backends={"a": {"type": "x", "enabled": True, "config": {}},
                              "b": {"type": "y", "enabled": False, "config": {}},
                              "c": {"type": "z", "config": {}}})
    kg = next(c for c in cap_mod.enumerar(root) if c["id"] == "knowledge-gate")
    assert kg["health"]["backends"] == ["a"]


def test_knowledge_gate_sin_backends_no_declara_la_clave_o_la_deja_vacia(tmp_path):
    kg = next(c for c in cap_mod.enumerar(str(tmp_path)) if c["id"] == "knowledge-gate")
    assert not kg["health"].get("backends")


def test_knowledge_gate_reporta_error_con_taxonomy_invalida(tmp_path):
    root = str(tmp_path)
    d = os.path.join(root, ".claude", "knowledge-services")
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, "taxonomy.json"), "w", encoding="utf-8") as f:
        json.dump({"categories": []}, f)  # falta version, categories vacia
    resultado = cap_mod.enumerar(root)
    kg = next(c for c in resultado if c["id"] == "knowledge-gate")
    assert kg["health"]["estado"] == "error"
    assert kg["doctor"]  # trae algo legible para /doctor


# ------------------------------------------------------------------ registrar() extensible y degradacion

def test_registrar_anade_una_capacidad_sin_tocar_las_demas(tmp_path):
    registro = list(cap_mod.REGISTRO)
    cap_mod.registrar({
        "id": "fixture-ok",
        "config_path": ".claude/fixture.json",
        "enabled": True,
        "health": lambda root: {"estado": "ok"},
        "doctor": lambda root: "fixture-ok: sano",
        "setup_step": "nada que configurar",
    }, registro=registro)
    assert any(c["id"] == "fixture-ok" for c in registro)
    resultado = cap_mod.enumerar(str(tmp_path), registro=registro)
    assert any(c["id"] == "fixture-ok" and c["health"]["estado"] == "ok" for c in resultado)


def test_capacidad_rota_degrada_a_error_sin_tumbar_el_resto(tmp_path):
    registro = list(cap_mod.REGISTRO)

    def _rompe(root):
        raise RuntimeError("boom")

    cap_mod.registrar({
        "id": "fixture-rota",
        "config_path": ".claude/fixture-rota.json",
        "enabled": True,
        "health": _rompe,
        "doctor": _rompe,
        "setup_step": "n/a",
    }, registro=registro)
    resultado = cap_mod.enumerar(str(tmp_path), registro=registro)
    por_id = {c["id"]: c for c in resultado}
    assert por_id["fixture-rota"]["health"]["estado"] == "error"
    assert "boom" in por_id["fixture-rota"]["health"]["detalle"]
    # las demas capacidades del registro base siguen evaluandose con normalidad
    assert por_id["knowledge-gate"]["health"]["estado"] == "ok"


def test_registrar_no_duplica_id(tmp_path):
    registro = list(cap_mod.REGISTRO)
    n_antes = len(registro)
    cap_mod.registrar({
        "id": "knowledge-gate",
        "config_path": ".claude/knowledge-services/taxonomy.json",
        "enabled": True,
        "health": lambda root: {"estado": "ok"},
        "doctor": lambda root: "duplicado",
        "setup_step": "n/a",
    }, registro=registro)
    assert len(registro) == n_antes  # sobrescribe, no duplica


# ------------------------------------------------------------------ CLI

def test_cli_lista_capacidades(capsys, tmp_path):
    assert cap_mod.main(["--root", str(tmp_path)]) == 0
    salida = capsys.readouterr().out
    assert "knowledge-gate" in salida


# ------------------------------------------------------------------ revisión intento 1 (fix2)

def test_registrar_sin_id_levanta_valueerror():
    """Gap 16: `registrar()` con una capacidad sin `id` (o `id` vacío) falla con un mensaje claro
    en el momento de registrar, no con un `KeyError` a mitad del bucle de comparación."""
    import pytest
    registro = []
    with pytest.raises(ValueError):
        cap_mod.registrar({"config_path": "x"}, registro=registro)
    with pytest.raises(ValueError):
        cap_mod.registrar({"id": ""}, registro=registro)
    assert registro == []


def test_enumerar_memoiza_la_taxonomia_por_llamada(tmp_path, monkeypatch):
    """Gap 22: dentro de una sola `enumerar()`, `taxonomy.json` se lee/valida UNA vez (el
    `knowledge-gate` la usa en `health` y en `doctor`: sin memoizar serian 2 lecturas)."""
    root = str(tmp_path)
    _taxonomy(root)

    llamadas = {"n": 0}
    original = cap_mod._cargar_knowledge_schema

    def _contando():
        llamadas["n"] += 1
        return original()

    monkeypatch.setattr(cap_mod, "_cargar_knowledge_schema", _contando)
    cap_mod.enumerar(root)
    assert llamadas["n"] == 1


def _escribir_taxonomia_cruda(root, texto):
    d = os.path.join(root, ".claude", "knowledge-services")
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, "taxonomy.json"), "w", encoding="utf-8") as f:
        f.write(texto)


def test_enumerar_no_sirve_taxonomia_obsoleta_entre_llamadas(tmp_path):
    """La cache de `enumerar()` (gap 22) no debe sobrevivir a la llamada: una taxonomia editada
    entre dos `enumerar()` se refleja en la segunda."""
    root = str(tmp_path)
    _escribir_taxonomia_cruda(root, json.dumps({"categories": []}))
    primero = cap_mod.enumerar(root)
    assert next(c for c in primero if c["id"] == "knowledge-gate")["health"]["estado"] == "error"

    _taxonomy(root)
    segundo = cap_mod.enumerar(root)
    assert next(c for c in segundo if c["id"] == "knowledge-gate")["health"]["estado"] == "ok"


def test_evaluar_capacidad_no_sirve_taxonomia_obsoleta_entre_llamadas_directas(tmp_path):
    """Gap 32: `evaluar_capacidad()` es API PUBLICA, usable fuera de `enumerar()`; antes solo
    `enumerar()` vaciaba `_CACHE_TAXONOMIA`, asi que dos llamadas DIRECTAS a
    `evaluar_capacidad()` entre las que se edita `taxonomy.json` servian la taxonomia obsoleta a
    la segunda."""
    root = str(tmp_path)
    gate = next(c for c in cap_mod.REGISTRO if c["id"] == "knowledge-gate")

    _escribir_taxonomia_cruda(root, json.dumps({"categories": []}))
    assert cap_mod.evaluar_capacidad(gate, root)["health"]["estado"] == "error"

    _taxonomy(root)
    assert cap_mod.evaluar_capacidad(gate, root)["health"]["estado"] == "ok"


# ------------------------------------------------------------------ `training`, retirada (plugin-audit-2 T-32)

def _training_json(root):
    d = os.path.join(root, ".claude", "knowledge-services")
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, "training.json"), "w", encoding="utf-8") as f:
        json.dump({"version": 1, "enabled": True, "root": "../store", "id_prefix": "demo"}, f)


def test_training_retired_is_disabled_and_silent_without_its_old_config(tmp_path):
    t = next(c for c in cap_mod.enumerar(str(tmp_path)) if c["id"] == "training")
    assert t["enabled"] is False and t["health"] == {"estado": "deshabilitado"}
    assert os.listdir(tmp_path) == []


def test_an_old_training_json_is_reported_as_retired_with_the_exporter_and_never_read(tmp_path):
    _training_json(str(tmp_path))
    t = next(c for c in cap_mod.enumerar(str(tmp_path)) if c["id"] == "training")
    assert t["enabled"] is False
    assert t["health"]["estado"] == "retirada"
    assert "export-cases.py" in t["health"]["arreglo"] and "export-cases.py" in t["doctor"]
    assert not (tmp_path / "store").exists()


def test_the_registry_no_longer_loads_the_live_capture_scripts():
    with open(os.path.join(HERE, "capabilities.py"), encoding="utf-8") as f:
        texto = f.read()
    assert not re.search(r"case[-_](?:recorder|schema)|dataset-assembler|_cargar_tds|_cargar_por_ruta\(\"tds_", texto)


def test_enumerar_passes_the_remaining_budget_to_a_capability(tmp_path):
    """#164 (regla generica): `enumerar(plazo_s=...)` acota lo que una capacidad puede gastar: recibe el
    MENOR entre su tope propio y lo que queda del bloque; sin `plazo_s`, su tope tal cual."""
    vistos = []
    registro = []
    cap_mod.registrar({"id": "lenta", "config_path": None, "enabled": True, "setup_step": "",
                       "health": {"estado": "ok"}, "doctor": lambda _r: vistos.append(cap_mod.plazo_restante(2.0))},
                      registro)
    cap_mod.enumerar(str(tmp_path), registro, plazo_s=0.4)
    cap_mod.enumerar(str(tmp_path), registro, plazo_s=0)
    cap_mod.enumerar(str(tmp_path), registro)
    assert 0 <= vistos[0] <= 0.4 and vistos[1] == 0 and vistos[2] == 2.0
