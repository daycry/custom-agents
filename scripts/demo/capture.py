"""Capture the demo transcript from the fixture, using local helpers only."""

import json
import os
from pathlib import Path
import re
import subprocess
import sys

for _s in (sys.stdin, sys.stdout, sys.stderr):
    try: _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception: pass

# Los programas externos se buscan solo en las carpetas absolutas del PATH.
vars(os).setdefault("_entorno_del_usuario", {
    k: os.environ.get(k) for k in ("PATH", "NoDefaultCurrentDirectoryInExePath")})
os.environ.update(NoDefaultCurrentDirectoryInExePath="1", PATH=os.pathsep.join(d for d in (
    e.strip('"') if os.name == "nt" else e for e in os.environ.get("PATH", os.defpath).split(os.pathsep))
    if os.path.isabs(d)) or os.sep)

DEMO = Path(__file__).resolve().parent
ROOT = DEMO.parent.parent
FIXTURE = DEMO / "fixture"
SHARED = ROOT / "agent-kits" / "shared"
ROADMAP = Path("docs/roadmap")
INITIATIVE = ROADMAP / "2026-01-01-orders-csv"
LEDGER = INITIATIVE / "tasks.md"
DASHBOARD = ROOT / "skills" / "roadmap-dashboard" / "scripts" / "build_dashboard.py"


def run(script, *args):
    result = subprocess.run(
        [sys.executable, "-B", str(script), *args],
        cwd=FIXTURE,
        env={**os.environ, "PYTHONIOENCODING": "utf-8"},
        stdin=subprocess.DEVNULL,
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        check=True,
    )
    return result.stdout.splitlines()


def excerpt(filename, heading, prefix):
    source = (FIXTURE / INITIATIVE / filename).read_text(encoding="utf-8")
    sections = re.split(r"^## ", source, flags=re.MULTILINE)
    section = next(section for section in sections if section.partition("\n")[0] == heading)
    return [
        line.removeprefix("- [x] ").removeprefix("- ").replace("**", "")
        for line in section.splitlines()[1:] if line.startswith(prefix)
    ]


def capture():
    csv_result = run(FIXTURE / "check_csv.py")
    # A failed run aborts the capture. The scene labels the successful exit
    # status explicitly because the linter writes its summary in Spanish.
    run(SHARED / "ledger-lint.py", LEDGER)
    initiatives = json.loads("\n".join(run(DASHBOARD, "--root", ROADMAP, "--json")))
    initiative = next(item for item in initiatives if item["slug"] == INITIATIVE.name)
    counts = initiative["tareas"]
    roadmap_row = f"{initiative['titulo']} | {counts['completadas']}/{counts['total']} tasks complete"
    return {
        "duration_seconds": 60,
        "scenes": [
            {"start": 0, "illustrative": True, "lines": [
                "/custom-agents:pm-cycle Add CSV export for orders",
            ]},
            {"start": 7, "illustrative": False, "lines": [
                "spec.md | Acceptance criteria",
                *excerpt("spec.md", "Acceptance criteria", "- [x] "),
            ]},
            {"start": 15, "illustrative": False, "lines": [
                "evaluation.md | Budget summary",
                *excerpt("evaluation.md", "Budget summary", "|"),
                *excerpt("evaluation.md", "Recommendation", "- **Verdict**"),
            ]},
            {"start": 25, "illustrative": False, "lines": [
                "improvement-plan.md → tasks.md",
                *excerpt("improvement-plan.md", "Approved plan", "|"),
            ]},
            {"start": 34, "illustrative": False, "lines": [
                "tasks.md | Two-lens review",
                *excerpt("tasks.md", "Revisión de dos lentes — intento 1", "- "),
            ]},
            {"start": 43, "illustrative": False, "lines": [
                *excerpt("tasks.md", "Review follow-up", "- **Resolved**"),
                "$ python check_csv.py",
                *csv_result,
                "ledger-lint exit status: 0",
            ]},
            {"start": 54, "illustrative": False, "lines": [
                "/custom-agents:roadmap-status",
                roadmap_row,
            ]},
        ],
    }


if __name__ == "__main__":
    text = json.dumps(capture(), ensure_ascii=False, indent=2)
    (DEMO / "demo-script.json").write_bytes((text + "\n").encode("utf-8"))
