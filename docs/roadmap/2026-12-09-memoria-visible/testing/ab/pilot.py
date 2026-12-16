"""Authorized one-shot pilot. No agent response is executed or logged."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
import tempfile
import time

from test_checks import ARGS, CASES, check

for _s in (sys.stdin, sys.stdout, sys.stderr):
    try: _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception: pass

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
OUT = HERE / "resultados"
MODEL = "gpt-6.3-astra"


def fixture(name):
    source, _, task, old, _, _ = CASES[name]
    return (f"Corrige {source}. {task}\n"
            f"def decide({', '.join(ARGS[name].split())}):\n    return {old}\n"
            "Devuelve solo la expresión booleana Python que sustituye lo que sigue a return en una línea. "
            "Puedes usar los argumentos, True, False, enteros, and, or, not, +, -, comparaciones simples y paréntesis. "
            "No uses herramientas ni Markdown.")


def contexts():
    hook = runpy.run_path(str(ROOT / "agent-kits/shared/file-context.py"))
    find = hook["load"]("knowledge-find.py")
    entries, _, info = find.abrir_corpus(str(ROOT))
    assert info["corpus_read"]["complete"]
    result = {}
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / ".claude").mkdir()
        state = hook["load"]("local-state.py").StateIO(
            hook["load"]("local-read.py"), hook["need"], hook["guard"], maximum=65536)
        for case, (source, expected, *_) in CASES.items():
            matches = find.por_fichero(ROOT, entries, [source])
            keys = {source.casefold()}
            for row in matches:
                row["_sources"] = keys
            result[case] = hook["reserve"](state, root, case, matches, keys)
            assert expected in result[case]
    return result


def run(case, arm, n, context, revision):
    identifier = f"{case}-{arm}-{n}"
    result = OUT / (identifier + ".xml")
    prompt = fixture(case)
    if arm == "on":
        prompt += "\n" + context
    usage, answer, status = None, "", "error"
    started = time.monotonic()
    with tempfile.TemporaryDirectory() as tmp:
        file = Path(tmp, CASES[case][0])
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(fixture(case).split("\n", 1)[1].split("\nDevuelve")[0] + "\n", encoding="utf-8")
        try:
            proc = subprocess.run([shutil.which("codex.cmd" if os.name == "nt" else "codex"), "exec",
                                   "--skip-git-repo-check", "--ephemeral", "--sandbox", "read-only",
                                   "--model", MODEL, "--json", "-"], cwd=tmp, input=prompt, capture_output=True,
                                  encoding="utf-8", errors="replace", timeout=150)
            for line in proc.stdout.splitlines():
                if not line.startswith("{"):
                    continue
                event = json.loads(line)
                item = event.get("item", {})
                if event.get("type") == "item.completed" and item.get("type") == "agent_message":
                    answer = item["text"]
                if event.get("type") == "turn.completed" and event.get("usage"):
                    usage = event["usage"]["input_tokens"] + event["usage"]["output_tokens"]
            if proc.returncode == 0 and answer:
                status = "pass" if check(case, answer) else "fail"
            else:
                for marker in ("not supported", "model_not_found", "not available", "401", "403", "rate limit",
                               "sign in", "authentication", "stream disconnected", "unexpected status", "sandbox"):
                    if marker in (proc.stdout + proc.stderr).lower():
                        print(identifier, "runner:", marker, flush=True)
                        break
        except (OSError, ValueError, KeyError, subprocess.TimeoutExpired) as exc:
            print(identifier, type(exc).__name__, flush=True)
    tag = {"error": "<error/>", "pass": "", "fail": "<failure/>"}[status]
    result.write_text(f'<testsuite tests="1"><testcase name="{identifier}">{tag}</testcase></testsuite>\n',
                      encoding="utf-8")
    print(identifier, status, usage, flush=True)
    return {"id": identifier, "case": case, "variant": arm, "revision": revision, "conditions": MODEL,
            "fixture_sha256": hashlib.sha256(fixture(case).encode()).hexdigest(), "result": result.name,
            "measurements": {"source": "runner", "tokens": usage,
                             "duration_seconds": round(time.monotonic() - started, 3), "cost_eur": None}}, status


if __name__ == "__main__":
    parser = argparse.ArgumentParser(allow_abbrev=False, description="Piloto de edición con 24 sesiones independientes. Requiere autorización previa.")
    parser.add_argument("--run-authorized-24", required=True, action="store_true",
                        help="Ejecutar únicamente las sesiones autorizadas que falten en el manifiesto.")
    parser.parse_args()
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, encoding="utf-8", errors="replace").strip()
    messages = contexts()
    OUT.mkdir(exist_ok=True)
    manifest = OUT / "manifest.json"
    runs = json.loads(manifest.read_text(encoding="utf-8"))["runs"] if manifest.exists() else []
    for n in (1, 2):
        for case in CASES:
            for arm in (("off", "on") if n == 1 else ("on", "off")):
                if any(row["id"] == f"{case}-{arm}-{n}" for row in runs):
                    continue
                entry, status = run(case, arm, n, messages[case], revision)
                runs.append(entry)
                manifest.write_text(json.dumps({"version": 1, "runs": runs}, indent=2) + "\n", encoding="utf-8")
                if status == "error":
                    raise SystemExit("Runner failed, stopping before spending the rest of the budget")
