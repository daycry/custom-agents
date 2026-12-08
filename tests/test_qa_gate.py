#!/usr/bin/env python3
"""Tests de qa-gate.py (veredicto determinista). Ejecuta: python tests/test_qa_gate.py"""
import codecs
import json
import os
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(ROOT, "agent-kits", "qa", "qa-gate.py")


def results(specs):
    """specs: lista de (titulo, [status_de_cada_intento], expectedStatus)."""
    return {
        "suites": [{
            "title": "suite",
            "specs": [{
                "title": t,
                "tests": [{
                    "expectedStatus": exp,
                    "results": [{"status": s} for s in statuses],
                }],
            } for t, statuses, exp in specs],
        }],
    }


def run(res_obj, justify=None, no_file=False):
    with tempfile.TemporaryDirectory() as tmp:
        rp = os.path.join(tmp, "results.json")
        if not no_file:
            if isinstance(res_obj, str):
                open(rp, "w").write(res_obj)          # contenido crudo (malformado)
            else:
                json.dump(res_obj, open(rp, "w"))
        cmd = [sys.executable, SCRIPT, rp]
        if justify is not None:
            jp = os.path.join(tmp, "justify.json")
            json.dump(justify, open(jp, "w"))
            cmd += ["--justify", jp]
        r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
        return r.returncode, r.stdout


def main():
    # 1) todo verde → exit 0
    code, out = run(results([("login ok", ["passed"], "passed")]))
    assert code == 0 and '"VERDE"' in out, out

    # 2) un failed → exit 1
    code, out = run(results([("login ok", ["passed"], "passed"),
                             ("form roto", ["failed"], "passed")]))
    assert code == 1 and '"NO-VERDE"' in out, out

    # 3) flaky SIN justificar → exit 1
    code, out = run(results([("inestable", ["failed", "passed"], "passed")]))
    assert code == 1 and "inestable" in out, out

    # 4) flaky JUSTIFICADO (texto real) → exit 0
    code, out = run(results([("inestable", ["failed", "passed"], "passed")]),
                    justify={"inestable": "animación de carga; timing conocido, ticket QA-12"})
    assert code == 0, out

    # 5) justificación vacía NO cuenta → exit 1
    code, out = run(results([("inestable", ["failed", "passed"], "passed")]),
                    justify={"inestable": "   "})
    assert code == 1, out

    # 6) results.json ausente → exit 1 (la ausencia de evidencia es rojo)
    code, out = run(None, no_file=True)
    assert code == 1 and "no existe" in out, out

    # 7) malformado → exit 1
    code, out = run("{esto no es json")
    assert code == 1 and "malformado" in out, out

    # 8) esquema con stats (formato del reporter real) coherente con los tests → verde
    #    (auditoria-astra T-01: los recuentos salen de results[]; stats solo se contrasta)
    con_stats = results([("a", ["passed"], "passed"), ("b", ["passed"], "passed"),
                         ("c", ["passed"], "passed"), ("d", ["skipped"], "passed")])
    con_stats["stats"] = {"expected": 3, "unexpected": 0, "flaky": 0, "skipped": 1}
    code, out = run(con_stats)
    assert code == 0 and '"passed": 3' in out, out

    # --- regresiones de la revisión adversarial de dos lentes (2026-08-10) ---

    # 9) stats declara flaky pero suites no permiten localizarlos → NO verde
    #    (desde auditoria-astra T-01, por «stats incoherente»)
    code, out = run({"stats": {"expected": 5, "unexpected": 0, "flaky": 2, "skipped": 0},
                     "suites": []})
    assert code == 1 and "stats incoherente" in out, out

    # 10) errores top-level del runner (forbidOnly, webserver caído) → NO verde
    code, out = run({"stats": {"expected": 0, "unexpected": 0, "flaky": 0, "skipped": 0},
                     "suites": [], "errors": [{"message": "focused item found"}]})
    assert code == 1 and "errores de ejecución" in out, out

    # 11) ejecución interrumpida (o test que nunca corrió) → NO verde
    code, out = run(results([("ok", ["passed"], "passed"),
                             ("cortado", ["interrupted"], "passed")]))
    assert code == 1 and '"interrupted": 1' in out, out

    # 12) 0 tests ejecutados (todo skipped) → NO verde
    code, out = run(results([("saltado", ["skipped"], "passed")]))
    assert code == 1, out

    # 13) dos flaky con el MISMO título: una justificación por título no vale para ambos
    dup = {"suites": [{"title": "s", "specs": [
        {"title": "guarda cambios", "file": "a.spec.mjs",
         "tests": [{"expectedStatus": "passed", "results": [{"status": "failed"}, {"status": "passed"}]}]},
        {"title": "guarda cambios", "file": "b.spec.mjs",
         "tests": [{"expectedStatus": "passed", "results": [{"status": "failed"}, {"status": "passed"}]}]},
    ]}]}
    code, out = run(dup, justify={"guarda cambios": "timing conocido"})
    assert code == 1, out
    #     …pero justificados por fichero::título sí
    code, out = run(dup, justify={"a.spec.mjs::guarda cambios": "timing conocido QA-1",
                                  "b.spec.mjs::guarda cambios": "timing conocido QA-2"})
    assert code == 0, out

    print("test_qa_gate: 13/13 OK")


# --- Auditoría 2026-11-09 (H-3, C4): sin falso verde y sin traceback ---

def _run_bytes(raw):
    with tempfile.TemporaryDirectory() as tmp:
        rp = os.path.join(tmp, "results.json")
        with open(rp, "wb") as f:
            f.write(raw)
        r = subprocess.run([sys.executable, SCRIPT, rp], capture_output=True, text=True,
                           encoding="utf-8", errors="replace")
        return r.returncode, r.stdout, r.stderr


def test_casos_historicos():
    main()


def test_saltado_sin_stats_no_cuenta_como_pasado():
    code, out = run(results([("pendiente", ["skipped"], "skipped")]))
    data = json.loads(out)
    assert data["counts"]["passed"] == 0 and data["counts"]["skipped"] == 1, data
    assert code == 1 and data["verdict"] == "NO-VERDE", data


def test_saltado_junto_a_pasado_sigue_verde_y_cuenta_bien():
    code, out = run(results([("ok", ["passed"], "passed"),
                             ("pendiente", ["skipped"], "skipped")]))
    data = json.loads(out)
    assert data["counts"]["passed"] == 1 and data["counts"]["skipped"] == 1, data
    assert code == 0, data


def test_results_con_bom_se_lee():
    raw = codecs.BOM_UTF8 + json.dumps(results([("ok", ["passed"], "passed")])).encode()
    code, out, err = _run_bytes(raw)
    assert code == 0 and json.loads(out)["verdict"] == "VERDE", (out, err)


def test_raiz_lista_es_rojo_con_motivo():
    code, out, err = _run_bytes(b"[]")
    assert code == 1 and "Traceback" not in err, err
    data = json.loads(out)
    assert data["verdict"] == "NO-VERDE" and "objeto" in data["reason"], data


def test_estructura_inesperada_es_rojo_sin_traceback():
    for raw in (b'{"suites": {"no": "lista"}}', b'{"suites": ["texto"]}',
                b'{"errors": ["texto plano"]}', b'{"stats": [], "suites": []}'):
        code, out, err = _run_bytes(raw)
        assert code == 1 and "Traceback" not in err, (raw, err)
        assert json.loads(out)["verdict"] == "NO-VERDE", (raw, out)


if __name__ == "__main__":
    main()


def test_fallo_seguido_de_saltado_no_desaparece():
    """Revisión intento 1 (gap 2): `[failed, skipped]` (test.skip(testInfo.retry > 0)) no es saltado."""
    for exp in ("skipped", "passed"):
        code, out = run(results([("reintento saltado", ["failed", "skipped"], exp)]))
        data = json.loads(out)
        assert code == 1 and data["verdict"] == "NO-VERDE", (exp, data)
        assert data["counts"]["skipped"] == 0, (exp, data)


def test_sin_ningun_passed_no_es_flaky_ni_se_justifica():
    """Revisión intento 2: `[failed, skipped]` con expectedStatus skipped NO es flaky (nunca pasó);
    una justificación de flaky no puede volverlo VERDE."""
    res = results([("ok", ["passed"], "passed"), ("nunca pasa", ["failed", "skipped"], "skipped")])
    code, out = run(res, justify={"nunca pasa": "timing conocido"})
    data = json.loads(out)
    assert code == 1 and data["verdict"] == "NO-VERDE", data
    assert data["counts"]["flaky"] == 0 and data["counts"]["failed"] == 1, data


def test_flaky_es_el_resultado_esperado_tras_un_fallo():
    """Revisión intento 3 (B10): con test.fail() (expectedStatus failed), `[timedOut, failed]` es
    flaky (obtuvo lo esperado al reintentar), no unexpected; `[failed, skipped]` sigue sin serlo."""
    code, out = run(results([("falla a propósito", ["timedOut", "failed"], "failed")]))
    data = json.loads(out)
    assert data["counts"]["flaky"] == 1 and data["counts"]["failed"] == 0, data
    code, out = run(results([("falla a propósito", ["timedOut", "failed"], "failed")]),
                    justify={"falla a propósito": "timeout conocido QA-9"})
    assert code == 0, out
    code, out = run(results([("nunca pasa", ["failed", "skipped"], "skipped")]),
                    justify={"nunca pasa": "x"})
    assert code == 1 and json.loads(out)["counts"]["flaky"] == 0, out


# --- auditoria-astra T-01 (hallazgos 1 y 6): los recuentos salen de results[] y la
# identidad de un flaky incluye describes y proyecto ---

def _spec(title, tests, file="a.spec.ts"):
    """tests: lista de (projectName, [status de cada intento])."""
    return {"title": title, "file": file, "tests": [
        {"projectName": p, "expectedStatus": "passed", "results": [{"status": s} for s in st]}
        for p, st in tests]}


def _informe(specs, stats=None, describes=()):
    """Informe con la forma del reporter json: suite de fichero y, dentro, los describes."""
    hoja = {"title": describes[-1] if describes else "a.spec.ts", "file": "a.spec.ts",
            "specs": specs}
    for d in reversed(describes[:-1]):
        hoja = {"title": d, "file": "a.spec.ts", "suites": [hoja]}
    raiz = ({"title": "a.spec.ts", "file": "a.spec.ts", "suites": [hoja]} if describes else hoja)
    data = {"suites": [raiz]}
    if stats is not None:
        data["stats"] = stats
    return data


def test_stats_incoherente_con_un_failed_no_es_verde():
    """Hallazgo 1: un test `failed` con `stats` de un aprobado daba VERDE con exit 0."""
    res = _informe([_spec("login", [("chromium", ["failed"])])],
                   stats={"expected": 1, "unexpected": 0, "flaky": 0, "skipped": 0})
    code, out = run(res)
    data = json.loads(out)
    assert code == 1 and data["verdict"] == "NO-VERDE", data
    assert "stats incoherente" in data.get("reason", ""), data
    assert data["counts"]["failed"] == 1 and data["counts"]["passed"] == 0, data


def test_stats_incoherente_sin_tests_que_lo_respalden():
    """`stats` que declara aprobados que results[] no contiene: NO-VERDE, no un verde de resumen."""
    code, out = run({"stats": {"expected": 3, "unexpected": 0, "flaky": 0, "skipped": 0},
                     "suites": []})
    data = json.loads(out)
    assert code == 1 and "stats incoherente" in data.get("reason", ""), data


def test_recuentos_por_test_coherentes_conservan_verde():
    res = _informe([_spec("login", [("chromium", ["passed"]), ("firefox", ["passed"])]),
                    _spec("perfil", [("chromium", ["skipped"])])],
                   stats={"expected": 2, "unexpected": 0, "flaky": 0, "skipped": 1})
    code, out = run(res)
    data = json.loads(out)
    assert code == 0 and data["verdict"] == "VERDE", data
    assert data["counts"]["passed"] == 2 and data["counts"]["skipped"] == 1, data


def test_recuentos_por_test_stats_tipos_invalidos_con_diagnostico():
    """`stats.expected:"3"` lanzaba TypeError; también negativos, booleanos y stats no objeto."""
    for stats in ({"expected": "3", "unexpected": 0, "flaky": 0},
                  {"expected": -1, "unexpected": 0, "flaky": 0, "skipped": 0},
                  {"expected": True, "unexpected": 0, "flaky": 0, "skipped": 0},
                  {"expected": 1.5, "unexpected": 0, "flaky": 0, "skipped": 0},
                  {"unexpected": 0},
                  "texto"):
        res = _informe([_spec("login", [("chromium", ["passed"])])], stats=stats)
        with tempfile.TemporaryDirectory() as tmp:
            rp = os.path.join(tmp, "results.json")
            with open(rp, "w", encoding="utf-8") as f:
                json.dump(res, f)
            r = subprocess.run([sys.executable, SCRIPT, rp], capture_output=True, text=True,
                               encoding="utf-8", errors="replace")
        assert r.returncode == 1 and "Traceback" not in r.stderr, (stats, r.stderr)
        data = json.loads(r.stdout)
        assert data["verdict"] == "NO-VERDE" and "stats" in data["reason"], (stats, data)


def test_recuentos_por_test_sin_stats_derivan_de_results_con_diagnostico():
    code, out = run(_informe([_spec("login", [("chromium", ["passed"])])]))
    data = json.loads(out)
    assert code == 0 and data["verdict"] == "VERDE", data
    assert "ausente" in data.get("stats", ""), data


def test_flaky_ambiguo_entre_proyectos_no_se_justifica_de_golpe():
    """Hallazgo 6: móvil y escritorio con el mismo `fichero::título`; justificación solo móvil."""
    res = _informe([_spec("login", [("mobile", ["failed", "passed"]),
                                    ("desktop", ["failed", "passed"])])])
    code, out = run(res, justify={"a.spec.ts::login": "solo movil: red lenta"})
    data = json.loads(out)
    assert code == 1 and data["verdict"] == "NO-VERDE", data
    assert "a.spec.ts::login" in data.get("justificaciones_ambiguas", {}), data
    assert sorted(data["flaky_sin_justificar"]) == ["a.spec.ts::login::desktop",
                                                    "a.spec.ts::login::mobile"], data


def test_flaky_ambiguo_justificacion_por_proyecto_sigue_valiendo():
    res = _informe([_spec("login", [("mobile", ["failed", "passed"]),
                                    ("desktop", ["failed", "passed"])])])
    code, out = run(res, justify={"a.spec.ts::login::mobile": "red lenta en móvil QA-3",
                                  "a.spec.ts::login::desktop": "animación de carga QA-4"})
    data = json.loads(out)
    assert code == 0 and data["verdict"] == "VERDE", data
    #     solo uno justificado → el otro sigue sin justificar
    code, out = run(res, justify={"a.spec.ts::login::mobile": "red lenta en móvil QA-3"})
    data = json.loads(out)
    assert code == 1 and data["flaky_sin_justificar"] == ["a.spec.ts::login::desktop"], data


def test_flaky_ambiguo_identidad_incluye_describes():
    """Mismo título y proyecto en dos describes distintos: la identidad los separa."""
    dentro = _informe([_spec("guarda", [("chromium", ["failed", "passed"])])],
                      describes=("perfil",))
    fuera = _informe([_spec("guarda", [("chromium", ["failed", "passed"])])],
                     describes=("ajustes",))
    res = {"suites": dentro["suites"] + fuera["suites"]}
    code, out = run(res, justify={"a.spec.ts::guarda::chromium": "x"})
    data = json.loads(out)
    assert code == 1 and data.get("justificaciones_ambiguas"), data
    code, out = run(res, justify={"a.spec.ts::perfil::guarda::chromium": "timing QA-5",
                                  "a.spec.ts::ajustes::guarda::chromium": "timing QA-6"})
    data = json.loads(out)
    assert code == 0, data


def test_flaky_ambiguo_justificacion_que_casa_con_otra_ejecucion_no_flaky():
    """La ambigüedad se mide sobre todas las ejecuciones: un motivo para móvil no vale si
    `fichero::título` también nombra al escritorio, aunque este pasara."""
    res = _informe([_spec("login", [("mobile", ["failed", "passed"]),
                                    ("desktop", ["passed"])])])
    code, out = run(res, justify={"a.spec.ts::login": "red lenta"})
    assert code == 1, out
    code, out = run(res, justify={"a.spec.ts::login::mobile": "red lenta QA-7"})
    assert code == 0, out
