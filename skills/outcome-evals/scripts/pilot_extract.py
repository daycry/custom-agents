"""Resume los intentos de revisión por fase sin duplicar registros y agrega el consumo disponible."""
import argparse
import json
from pathlib import Path
import re
import runpy

import sys
for _s in (sys.stdin, sys.stdout, sys.stderr):
    try: _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception: pass


def extract(ledger):
    phases = {}
    for section in re.split(r"(?m)^## ", ledger):
        header, _, body = section.partition("\n")
        match = re.match(r"Revisión de dos lentes .*?intento (\d+).*?[Ff]ase (\d+)\b", header)
        if not match:
            continue
        attempt, phase = match.groups()
        block = re.search(r"(?ms)^```revision-registro\s*\n(.*?)^```", body)
        if block:
            records = json.loads(block[1])["hallazgos"]
            grades = [row["grado"] for row in records]
        else:
            grades = re.findall(r"(?mi)^\|\s*(?:H)?\d+\s*\|\s*\**(Critical|Important)\**\s*\|", body)
        phases.setdefault(phase, []).append({
            "attempt": int(attempt),
            **{grade: sum(value.casefold() == grade.casefold() for value in grades)
               for grade in ("Critical", "Important")}})
    return phases


def report(ledger, manifest=None):
    result = {"phases": extract(ledger)}
    if manifest:
        summary = runpy.run_path(str(Path(__file__).with_name("report_outcomes.py")))["summarize"](manifest)
        result.update(comparable=summary["comparable"], variants=summary["variants"])
        result["tokens"] = {}
        for variant in summary["variants"]:
            tokens = [(row["measurements"] or {}).get("tokens") for row in summary["runs"]
                      if row["variant"] == variant]
            result["tokens"][variant] = sum(tokens) if None not in tokens else "no medido"
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ledger", type=Path)
    parser.add_argument("--manifest", type=Path)
    args = parser.parse_args()
    print(json.dumps(report(args.ledger.read_text(encoding="utf-8-sig"), args.manifest), sort_keys=True))
