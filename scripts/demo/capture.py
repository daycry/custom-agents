"""Capture the demo transcript from the fixture, using local helpers only."""

import json
import os
from pathlib import Path
import subprocess
import sys


DEMO = Path(__file__).resolve().parent
ROOT = DEMO.parent.parent
FIXTURE = DEMO / "fixture"
SHARED = ROOT / "agent-kits" / "shared"
LEDGER = "docs/roadmap/2026-01-01-orders-csv/tasks.md"


def run(script, *args):
    result = subprocess.run(
        [sys.executable, "-B", str(script), *args],
        cwd=FIXTURE,
        env={**os.environ, "PYTHONIOENCODING": "utf-8"},
        capture_output=True,
        encoding="utf-8",
        check=True,
    )
    return result.stdout.splitlines()


def capture():
    ledger_excerpt = [
        line.removeprefix("- **Estado**: ") if line.startswith("- **Estado**: ")
        else line.removeprefix("### ")
        for line in (FIXTURE / LEDGER).read_text(encoding="utf-8").splitlines()
        if line.startswith(("### T-", "- **Estado**: "))
    ]
    return {
        "duration_seconds": 60,
        "scenes": [
            {"start": 0, "illustrative": True, "lines": [
                "/custom-agents:pm-cycle Add CSV export for orders",
                "Spec: preserve header order and quote fields correctly.",
                'Example note: red, "large"',
            ]},
            {"start": 10, "illustrative": True, "lines": [
                "evaluation.md",
                "Estimate: 30 minutes at EUR 40/hour = EUR 20.",
                "Owner decision: go, with the CSV round-trip check.",
            ]},
            {"start": 20, "illustrative": True, "lines": [
                "/custom-agents:dev-cycle",
                "Approved plan: implement the exporter, then review it.",
                "Keep acceptance criteria and checks in tasks.md.",
            ]},
            {"start": 30, "illustrative": False, "lines": [
                "$ python check_csv.py",
                *run(FIXTURE / "check_csv.py"),
            ]},
            {"start": 41, "illustrative": False, "lines": [
                "tasks.md (excerpt)",
                *ledger_excerpt,
                "",
                "$ ledger-lint.py <fixture tasks.md>",
                *run(SHARED / "ledger-lint.py", LEDGER),
            ]},
            {"start": 48, "illustrative": True, "lines": [
                "/custom-agents:roadmap-status",
                "Show the current state from the project ledger.",
            ]},
            {"start": 53, "illustrative": False, "lines": [
                "$ progress-report.py line <fixture tasks.md>",
                *run(SHARED / "progress-report.py", "line", LEDGER),
            ]},
        ],
    }


if __name__ == "__main__":
    text = json.dumps(capture(), ensure_ascii=False, indent=2)
    (DEMO / "demo-script.json").write_bytes((text + "\n").encode("utf-8"))
