import runpy
from pathlib import Path


def test_extract_counted_rows_not_headline():
    extract = runpy.run_path(str(Path(__file__).parents[1] / "skills/outcome-evals/scripts/pilot_extract.py"))["extract"]
    ledger = """
## Revisión de dos lentes — intento 1: Fase 8 - 1 Important
| # | Grado | Evidencia |
|---|---|---|
| 1 | Important | prueba |
| 2 | Critical | prueba |
| 3 | Minor | prueba |
## Revisión de dos lentes — intento 2: Fase 8
sin hallazgos
## Fase 9
| 1 | Important | otra tabla |
"""
    expected = {"8": [{"attempt": 1, "Critical": 1, "Important": 1},
                      {"attempt": 2, "Critical": 0, "Important": 0}]}
    assert extract(ledger) == extract(ledger) == expected

def test_report_preserves_unmeasured_usage_and_is_repeatable(tmp_path):
    import json
    report = runpy.run_path(str(Path(__file__).parents[1] / "skills/outcome-evals/scripts/pilot_extract.py"))["report"]
    manifest = tmp_path / "manifest.json"
    runs = []
    for arm in ("off", "on"):
        result = tmp_path / (arm + ".xml")
        result.write_text('<testsuite tests="1"><testcase name="case"/></testsuite>', encoding="utf-8")
        runs.append({"id": "run-" + arm, "case": "case", "variant": arm,
                     "revision": "a" * 40, "fixture_sha256": "b" * 64, "conditions": "local",
                     "result": result.name,
                     "measurements": None if arm == "on" else {"source": "runner", "tokens": 123,
                                                              "duration_seconds": 1, "cost_eur": None}})
    manifest.write_text(json.dumps({"version": 1, "runs": runs}), encoding="utf-8")
    first = report("", manifest)
    assert first["tokens"] == {"off": 123, "on": "no medido"}
    assert json.dumps(first, sort_keys=True) == json.dumps(report("", manifest), sort_keys=True)
