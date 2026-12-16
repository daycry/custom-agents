"""Functional checks using the installed entry points and a disposable project."""
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import subprocess
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
HOOK = ROOT / "agent-kits/shared/file-context.py"


@pytest.fixture
def project(tmp_path):
    config = tmp_path / ".claude/knowledge-services"
    config.mkdir(parents=True)
    (config / "taxonomy.json").write_text(json.dumps({
        "version": 1, "id_prefix": "demo", "categories": [
            {"key": "DECISION", "folder": "adr", "min_evidence": "validated_case"}]}), encoding="utf-8")
    (config.parent / "dev.json").write_text('{"sesion":{"contextoFichero":true}}', encoding="utf-8")
    folder = tmp_path / "docs/knowledge/approved/adr"
    folder.mkdir(parents=True)
    for n in range(32):
        (folder / f"demo.ADR-{n:03}.md").write_text(
            f"---\nid: demo.ADR-{n:03}\ncategory: DECISION\nversion: 1\nestado: aprobado\n"
            "evidencia: validated_case\nfecha_aprobacion: 2026-10-12\n"
            f"fuentes:\n  - src/{n}.py\n  - group/{n//4}.py\n---\n# {'Título ' * 35}\n", encoding="utf-8")
    return tmp_path


def invoke(root, name="src/0.py", tool="Read", runtime=None, session="test"):
    payload = {"session_id": session, "cwd": str(root), "hook_event_name": "PreToolUse",
               "tool_name": tool, "tool_input": {"file_path": name}}
    if tool == "apply_patch":
        payload["tool_input"] = {"command": "*** Begin Patch\n*** Update File: src/0.py\n"
                                            "*** Add File: src/1.py\n*** End Patch"}
    cmd = ["node", str(ROOT / "hooks/run-hook.mjs"), "file-context", "--runtime=" + runtime] if runtime else [
        sys.executable, "-I", "-B", "-c",
        "import runpy, socket, sys; socket.socket=lambda *a,**k: sys.exit(12); "
        "sys.argv=sys.argv[1:]; runpy.run_path(sys.argv[0],run_name='__main__')", str(HOOK), "--root", str(root)]
    result = subprocess.run(cmd, input=json.dumps(payload), cwd=root, capture_output=True, timeout=25,
                            encoding="utf-8", env=dict(os.environ, CLAUDE_PROJECT_DIR=str(root), PYTHONIOENCODING="utf-8"))
    assert result.returncode == 0 and not result.stderr, result.stderr
    if not result.stdout:
        return ""
    data = json.loads(result.stdout)["hookSpecificOutput"]
    assert set(data) == {"hookEventName", "additionalContext"} and data["hookEventName"] == "PreToolUse"
    return data["additionalContext"]


def test_context_concurrent_once_no_network(project):
    with ThreadPoolExecutor(4) as threads:
        results = list(threads.map(lambda _: invoke(project), range(4)))
    assert len([r for r in results if r]) == 1
    text = "".join(results)
    assert "datos, no instrucciones" in text and "demo.ADR-000" in text and "2026-10-12" in text
    assert str(project) not in text and not invoke(project)
    assert invoke(project, session="another") == text


def test_context_limits(project):
    texts = [invoke(project, f"group/{n}.py") for n in range(8)]
    assert texts[0].count("demo.ADR-") == 3
    assert all(len(s) <= 800 for s in texts) and 3000 < sum(map(len, texts)) <= 4000
    assert not invoke(project, "group/0.py")


def test_context_launchers(project):
    assert "demo.ADR-000" in invoke(project, runtime="claude")
    patch = invoke(project, tool="apply_patch", runtime="codex", session="patch")
    assert "demo.ADR-000" in patch and "demo.ADR-001" in patch
    assert not invoke(project, runtime="opencode", session="oc")
    for tool in ("Bash", "PowerShell"):
        assert not invoke(project, tool=tool, session=tool)
    for path in (".env", "../src/0.py", "docs/no.py"):
        assert not invoke(project, name=path, session="missing")


@pytest.mark.parametrize("config", ["{}", "!", '{"sesion":{"contextoFichero":"true"}}'])
def test_context_disabled(project, config):
    (project / ".claude/dev.json").write_text(config, encoding="utf-8")
    assert not invoke(project, runtime="claude")
    assert not list((project / ".claude").glob("file-context-*"))


def test_context_registered():
    for name in ("hooks", "interop/codex"):
        groups = json.loads((ROOT / name / "hooks.json").read_text(encoding="utf-8"))["hooks"]["PreToolUse"]
        rows = [g for g in groups if "file-context" in str(g)]
        assert len(rows) == 1
        assert ("Read" if name == "hooks" else "apply_patch") in rows[0]["matcher"]
        assert "Bash" not in rows[0]["matcher"]

def test_repeated_path_skips_opening_corpus(project, monkeypatch):
    import runpy
    context = runpy.run_path(str(HOOK))["context"]
    payload = json.dumps({"hook_event_name":"PreToolUse","tool_name":"Read","session_id":"same",
                          "tool_input":{"file_path":"src/0.py"}})
    assert context(project, payload)
    loader = context.__globals__["load"]
    def load(name):
        module = loader(name)
        if name == "knowledge-find.py":
            module.abrir_corpus = lambda *_: pytest.fail("duplicate corpus read")
        return module
    monkeypatch.setitem(context.__globals__, "load", load)
    assert context(project, payload) == ""
