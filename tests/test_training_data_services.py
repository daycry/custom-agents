#!/usr/bin/env python3
"""Suite de REPO de `training-data-services`.

Desde plugin-audit-2 T-32 la captura en vivo (grabador, esquema, ensamblador, dedup y puente al
Curator) está retirada y la sustituye la exportación a posteriori (`scripts/export-cases.py`, con su
suite junto al script). Aquí quedan las invariantes que cruzan piezas:
  - el CHANGELOG de la iniciativa `training-data-services` (cerrada) sigue derivándose de su ledger;
  - la retirada: sin `training.json`, cero impacto en `/doctor`; con uno antiguo, un aviso (nunca un
    error) que apunta al exportador; el Knowledge Gate intacto; `/setup`, `/doctor`, `capabilities.py`
    y `qa.md` sin el grabador; `dev-cycle-dataset` cerrada como superada, con puntero.
Ejecutar: python3 -m pytest -q tests/test_training_data_services.py (la CI también lo lanza como
script: `python tests/test_training_data_services.py`).
"""
import importlib.util
import json
import os
import re
import subprocess
import sys

try:
    import pytest
except ImportError:  # el bucle de la CI ejecuta el fichero como script; sin pytest solo informa
    pytest = None

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILL = os.path.join(ROOT, "skills", "training-data-services")
SCRIPTS = os.path.join(SKILL, "scripts")
SHARED = os.path.join(ROOT, "agent-kits", "shared")


def _load(ruta, nombre):
    spec = importlib.util.spec_from_file_location(nombre, ruta)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# ------------------------------------------------------------------ #150/#151: el CHANGELOG de la iniciativa

SLUG = "training-data-services"
LEDGER = os.path.join(ROOT, "tests", "fixtures", "ledger-copies", "training-data-services", "tasks.md")  # copia fija


def _con_estado_completado(texto):
    """El ledger tal cual, con `estado: completado` en el frontmatter (simula el cierre sin tocarlo)."""
    cabeza, _sep, resto = texto.partition("\n---\n")
    lineas = [l for l in cabeza.split("\n") if not l.startswith("estado:")]
    return "\n".join(lineas + ["estado: completado"]) + "\n---\n" + resto


CABECERAS = {"CHANGELOG.md": f"— `{SLUG}` initiative", "CHANGELOG.es.md": f"— iniciativa `{SLUG}`"}


def _sin_seccion_de_la_iniciativa(texto, fn):
    """#166: el CHANGELOG sin la(s) seccion(es) `### <Categoria> — … `training-data-services` …` que
    `changelog-sync` escribe al cerrar (desde su cabecera hasta la siguiente `###`/`##`): el test es el
    mismo antes y despues del cierre."""
    fuera, saltando = [], False
    for linea in texto.split("\n"):
        if linea.startswith("### ") and CABECERAS[fn] in linea:
            saltando = True
            continue
        if saltando and (linea.startswith("### ") or linea.startswith("## ")):
            saltando = False
        if not saltando:
            fuera.append(linea)
    return "\n".join(fuera)


def _bloques(texto, fn):
    """Las tareas `T-NN` de cada seccion de la iniciativa (categoria -> [T-NN])."""
    out = {}
    for trozo in texto.split("\n### ")[1:]:
        cabecera, _sep, cuerpo = trozo.partition("\n")
        if CABECERAS[fn] in cabecera:
            cuerpo = cuerpo.split("\n## ", 1)[0].split("── ", 1)[0]
            out[cabecera.split(" ", 1)[0]] = re.findall(r"^- \*\*(T-\d+) — ", cuerpo, re.M)
    return out


def _simular_cierre(tmp_path, textos, ledger):
    """Copia (en `tmp_path`) de los dos CHANGELOG `textos` y del ledger con `estado: completado`."""
    for fn, texto in textos.items():
        with open(str(tmp_path / fn), "w", encoding="utf-8", newline="") as f:
            f.write(texto)
    destino = tmp_path / "docs" / "roadmap" / "2026-09-16-training-data-services"
    destino.mkdir(parents=True, exist_ok=True)
    (destino / "tasks.md").write_text(_con_estado_completado(ledger), encoding="utf-8")
    script = os.path.join(ROOT, "skills", "changelog-sync", "scripts", "changelog-sync.py")
    return [sys.executable, script, "--root", str(tmp_path), "--only", SLUG]


def _comprobar_11_bajo_added(tmp_path, textos, ledger):
    base = _simular_cierre(tmp_path, {fn: _sin_seccion_de_la_iniciativa(t, fn) for fn, t in textos.items()}, ledger)
    for fn in textos:
        with open(str(tmp_path / fn), encoding="utf-8") as f:
            assert f"`{SLUG}`" not in f.read(), fn            # #150: nada fuera de su seccion cita el slug
    r = subprocess.run(base + ["--dry-run", "--json"], capture_output=True, text=True, encoding="utf-8", timeout=120)
    assert r.returncode == 0, r.stderr
    pend = json.loads(r.stdout)["pendientes"]
    assert [(p["slug"], p["categoria"], p["tareas"]) for p in pend] == [(SLUG, "Added", 11)], pend
    assert sorted(pend[0]["ficheros"]) == ["CHANGELOG.es.md", "CHANGELOG.md"]
    return base


def test_150_changelog_sync_generaria_las_11_entradas_bajo_added(tmp_path):
    """#150/#151/#166: invariante al cierre. Sobre COPIAS de los dos CHANGELOG (sin la seccion de la
    iniciativa, si ya se escribio) y del ledger con `estado: completado`, `changelog-sync --dry-run
    --only training-data-services --json` da UNA pendiente `Added` con 11 tareas en los dos ficheros
    (nada fuera de su seccion cita el slug entre comillas invertidas; `changelog: added` gana a
    «regresion»). Si los CHANGELOG reales ya tienen la seccion, trae T-01…T-11 bajo `Added`. El ledger
    real no cambia de estado."""
    textos = {}
    for fn in CABECERAS:
        with open(os.path.join(ROOT, fn), encoding="utf-8") as f:
            textos[fn] = f.read()
    with open(LEDGER, encoding="utf-8") as f:
        ledger = f.read()
    assert re.search(r"^changelog:\s*added\b", ledger.split("\n---\n", 1)[0], re.M), "falta `changelog: added`"
    base = _comprobar_11_bajo_added(tmp_path, textos, ledger)
    r = subprocess.run(base + ["--dry-run"], capture_output=True, text=True, encoding="utf-8", timeout=120)
    assert r.returncode == 0, r.stderr
    for cabecera in (f"### Added — `{SLUG}` initiative", f"### Added — iniciativa `{SLUG}`"):
        bloque = r.stdout.split(cabecera, 1)[1].split("\n### ", 1)[0].split("── ", 1)[0]
        tareas = re.findall(r"^- \*\*(T-\d+) — ", bloque, re.M)
        assert tareas == [f"T-{i:02d}" for i in range(1, 12)], (cabecera, tareas)
    for fn, texto in textos.items():                         # tras el cierre real: su seccion, entera
        if CABECERAS[fn] in texto:
            assert _bloques(texto, fn) == {"Added": [f"T-{i:02d}" for i in range(1, 12)]}, fn


def test_166_el_test_de_150_sigue_pasando_despues_del_cierre(tmp_path):
    """#166: el cierre REAL (`changelog-sync` escribiendo en una copia) no pone en rojo el test de
    #150: tras escribir, la copia trae T-01…T-11 bajo `Added` en los dos CHANGELOG y la misma
    comprobacion (quitando la seccion ya escrita) vuelve a dar las 11 pendientes."""
    textos = {}
    for fn in CABECERAS:
        with open(os.path.join(ROOT, fn), encoding="utf-8") as f:
            textos[fn] = _sin_seccion_de_la_iniciativa(f.read(), fn)
    with open(LEDGER, encoding="utf-8") as f:
        ledger = f.read()
    (tmp_path / "cierre").mkdir()
    base = _simular_cierre(tmp_path / "cierre", textos, ledger)
    r = subprocess.run(base,capture_output=True, text=True, encoding="utf-8", timeout=120)
    assert r.returncode == 0, r.stderr
    cerrados = {}
    for fn in CABECERAS:
        with open(str(tmp_path / "cierre" / fn), encoding="utf-8") as f:
            cerrados[fn] = f.read()
        assert _bloques(cerrados[fn], fn) == {"Added": [f"T-{i:02d}" for i in range(1, 12)]}, fn
    (tmp_path / "otra").mkdir()
    _comprobar_11_bajo_added(tmp_path / "otra", cerrados, ledger)


def test_el_bullet_de_la_tarea_de_ci_cuenta_lo_nuevo_de_la_ci(tmp_path):
    """#174: el campo **Changelog** de T-11 nombra lo nuevo de #94: la CI ejecuta tambien las suites de
    `training-data-services` y `knowledge-services` (y un test de repo lo vigila)."""
    with open(LEDGER, encoding="utf-8") as f:
        ledger = f.read()
    t11 = ledger.split("### T-11 - ", 1)[1].split("\n## ", 1)[0]
    campo = re.search(r"^- \*\*Changelog\*\*: (.+)$", t11, re.M).group(1)
    for palabra in ("CI", "training-data-services", "knowledge-services"):
        assert palabra in campo, (palabra, campo)
    assert len(campo) <= 200, len(campo)
    textos = {}
    for fn in CABECERAS:
        with open(os.path.join(ROOT, fn), encoding="utf-8") as f:
            textos[fn] = _sin_seccion_de_la_iniciativa(f.read(), fn)
    base = _simular_cierre(tmp_path, textos, ledger)
    r = subprocess.run(base + ["--dry-run"], capture_output=True, text=True, encoding="utf-8", timeout=120)
    assert r.returncode == 0, r.stderr
    bullet = next(l for l in r.stdout.splitlines() if l.startswith("- **T-11 — "))
    assert "CI" in bullet and "knowledge-services" in bullet, bullet


# ------------------------------------------------------------------ #187: campos **Changelog** <= 200
# `changelog-sync` avisa de un campo **Changelog** de mas de 200 caracteres (lo respeta, pero pide
# acortarlo). La fila #187 reescribe los de T-08 y T-09 y el orquestador los de T-01 y T-04…T-07: el
# test vigila las 11 tareas de la iniciativa.
TAREAS_CHANGELOG_CORTO = tuple(f"T-{n:02d}" for n in range(1, 12))


def test_campos_changelog_de_la_iniciativa_cortos_y_sin_avisos_de_changelog_sync(tmp_path):
    """#187: los campos **Changelog** de T-01…T-11 tienen <= 200 caracteres (una o dos frases) y
    `changelog-sync --dry-run --only training-data-services` no da ningun aviso para ellos."""
    with open(LEDGER, encoding="utf-8") as f:
        ledger = f.read()
    for t in TAREAS_CHANGELOG_CORTO:
        bloque = ledger.split(f"### {t} - ", 1)[1].split("\n### ", 1)[0]
        campo = re.search(r"^- \*\*Changelog\*\*: (.+)$", bloque, re.M).group(1)
        assert len(campo) <= 200, (t, len(campo))
    textos = {}
    for fn in CABECERAS:
        with open(os.path.join(ROOT, fn), encoding="utf-8") as f:
            textos[fn] = _sin_seccion_de_la_iniciativa(f.read(), fn)
    base = _simular_cierre(tmp_path, textos, ledger)
    r = subprocess.run(base + ["--dry-run", "--json"], capture_output=True, text=True, encoding="utf-8", timeout=120)
    assert r.returncode == 0, r.stderr
    avisos = [a for a in json.loads(r.stdout)["avisos"]
              if any(a.startswith(f"{SLUG} {t}:") for t in TAREAS_CHANGELOG_CORTO)]
    assert avisos == [], avisos


# ------------------------------------------------------------------ retirada de la captura en vivo
# La captura en vivo (grabador, esquema, ensamblador, dedup, puente) se retira y la sustituye la
# exportación a posteriori (`export-cases.py`). Lo que se conserva: cero impacto sin `training.json`,
# el Knowledge Gate intacto y un aviso (nunca un error) para el proyecto con un `training.json` antiguo.

# Los cinco scripts retirados (grabador, esquema, ensamblador, dedup y puente), por patron: la puerta de
# T-32 exige que sus nombres literales no queden en el repo fuera del roadmap y los CHANGELOG.
CITAS_DEL_GRABADOR = re.compile(r"\bcase[-_](?:recorder|schema)\b|\bdataset-assembler\b|\bpropose-from-case\b|\bdedup\.py\b")


def _proyecto_vacio(tmp_path, monkeypatch):
    home = tmp_path / "usuario"
    home.mkdir()
    for name in ("HOME", "USERPROFILE"):
        monkeypatch.setenv(name, str(home))
    proj = tmp_path / "proj"
    (proj / ".claude").mkdir(parents=True)
    return proj


def _cargar_cap_doctor():
    return (_load(os.path.join(SHARED, "capabilities.py"), "capabilities_retirada"),
            _load(os.path.join(SHARED, "doctor.py"), "doctor_retirada"))


def test_a_project_without_training_json_sees_no_training_row_in_doctor(tmp_path, monkeypatch):
    proj = _proyecto_vacio(tmp_path, monkeypatch)
    _cap, doc = _cargar_cap_doctor()
    assert [l for l in doc.bloque_capacidades(None, str(proj))["lineas"] if "training" in l["que"]] == []


def test_the_knowledge_gate_capability_is_still_registered_and_healthy(tmp_path, monkeypatch):
    proj = _proyecto_vacio(tmp_path, monkeypatch)
    cap, _doc = _cargar_cap_doctor()
    gate = next(c for c in cap.enumerar(str(proj)) if c["id"] == "knowledge-gate")
    assert gate["enabled"] is True and gate["health"]["estado"] == "ok"


def test_the_live_capture_scripts_are_gone():
    scripts = sorted(n for n in os.listdir(SCRIPTS) if n.endswith(".py"))
    assert scripts == ["export-cases.py", "test_export_cases.py"], scripts
    assert not os.path.exists(os.path.join(SKILL, "assets")) and not os.path.exists(os.path.join(SKILL, "references"))


def test_a_legacy_training_json_gets_a_retirement_warning_pointing_to_the_exporter(tmp_path, monkeypatch):
    proj = _proyecto_vacio(tmp_path, monkeypatch)
    d = proj / ".claude" / "knowledge-services"
    d.mkdir()
    (d / "training.json").write_text(json.dumps({"version": 1, "enabled": True, "root": "../store",
                                                 "id_prefix": "demo"}), encoding="utf-8")
    _cap, doc = _cargar_cap_doctor()
    filas = [l for l in doc.bloque_capacidades(None, str(proj))["lineas"] if "training" in l["que"]]
    assert len(filas) == 1, filas
    [fila] = filas
    assert fila["estado"] == doc.AVISO, fila
    assert "retirad" in fila["detalle"] and "export-cases.py" in f"{fila['detalle']} {fila['arreglo']}", fila
    assert not (tmp_path / "store").exists()


def test_setup_doctor_capabilities_and_qa_no_longer_mention_the_recorder():
    for rel in ("commands/setup.md", "commands/doctor.md", "agent-kits/shared/capabilities.py", "agents/qa.md"):
        with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
            texto = f.read()
        assert not CITAS_DEL_GRABADOR.findall(texto), rel
    with open(os.path.join(ROOT, "agents", "qa.md"), encoding="utf-8") as f:
        assert "training-data-services" not in f.read()


def test_dev_cycle_dataset_is_closed_as_superseded_with_a_pointer():
    ruta = os.path.join(ROOT, "tests", "fixtures", "ledger-copies", "dev-cycle-dataset", "tasks.md")  # copia fija
    with open(ruta, encoding="utf-8") as f:
        texto = f.read()
    assert re.search(r"^\| \*\*Estado\*\* \| cancelado", texto, re.M), "el ledger sigue abierto"
    assert "plugin-audit-2" in texto and "T-32" in texto and "export-cases.py" in texto
    assert not re.search(r"^- \*\*Estado\*\*: borrador", texto, re.M)


if __name__ == "__main__":
    sys.exit(pytest.main([__file__, "-q"]) if pytest else 0)
