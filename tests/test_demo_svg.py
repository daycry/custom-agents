"""Validate the demo artifact and exercise the renderer through its CLI."""

import json
import os
import re
import runpy
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
DEMO = Path("docs/demo/demo.svg")
RENDERER = Path("scripts/demo/render_terminal_svg.py")
SCRIPT = Path("scripts/demo/demo-script.json")
CAPTURE = ROOT / "scripts/demo/capture.py"
FIXTURE = ROOT / "scripts/demo/fixture"
ROADMAP = ROOT / "tests/fixtures/ledger-copies/demo"
INITIATIVE = ROADMAP / "2026-01-01-orders-csv"
DASHBOARD = ROOT / "skills/roadmap-dashboard/scripts/build_dashboard.py"
LEDGER_LINT = ROOT / "agent-kits/shared/ledger-lint.py"
VIDEO_SCRIPT = ROOT / "docs/en/demo/video-script.md"
SVG_NS = "{http://www.w3.org/2000/svg}"
SPECIAL_TEXT = """CSV <field> & "quotes" 'apostrophes'"""
SENSITIVE_PATTERNS = {
    "Windows absolute path": r"(?i)(?:\b[A-Z]:[/\\]|\\\\[^\\\s]+\\[^\\\s]+)",
    "POSIX absolute path": r"(?<![\w/:~])/(?:[\w.-]+/)+[\w.-]+",
    "file URL": r"(?i)\bfile:/",
    "email address or user@host prompt": r"[\w.+-]+@(?:[\w.-]+\.[A-Za-z]{2,}\b|[\w.-]+:)",
    "account label": r"(?i)\b(?:user(?:name)?|login)\s*[:=]\s*[\w.-]+",
    "credential": r"\b(?:gh[pousr]_|github_pat_|npm_|sk-)[A-Za-z0-9_-]{16,}\b",
    "bearer token": r"(?i)\bBearer\s+[A-Za-z0-9_.-]{16,}\b",
}


def _artifact():
    present = (ROOT / DEMO).is_file()
    assert present, f"Missing demo artifact: {DEMO.as_posix()}"
    return (ROOT / DEMO).read_bytes()


def _render(script, output):
    renderer_present = (ROOT / RENDERER).is_file()
    script_present = (ROOT / script).is_file()
    assert renderer_present, f"Missing render CLI: {RENDERER.as_posix()}"
    assert script_present, f"Missing demo script: {script.name}"
    result = subprocess.run(
        [sys.executable, str(RENDERER), str(script), "-o", str(output)],
        cwd=ROOT, capture_output=True, text=True, encoding="utf-8", timeout=15,
    )
    assert result.returncode == 0, result.stderr
    assert output.is_file(), "The render CLI did not write the requested output"
    return output.read_bytes()


@pytest.fixture
def sample_script(tmp_path):
    script = tmp_path / "session.json"
    script.write_text(json.dumps({
        "duration_seconds": 60,
        "scenes": [
            {"start": 0, "lines": [SPECIAL_TEXT], "illustrative": True},
            {"start": 30, "lines": ["All checks passed."], "illustrative": False},
        ],
    }), encoding="utf-8")
    return script


def test_demo_svg_is_valid_and_uses_only_css_animation():
    svg = ET.fromstring(_artifact())
    assert svg.tag == f"{SVG_NS}svg"
    css = "\n".join("".join(style.itertext()) for style in svg.iter(f"{SVG_NS}style"))
    assert re.search(r"@keyframes\s+[-\w]+\s*{", css)
    assert re.search(r"\banimation(?:-iteration-count)?\s*:[^;}]*\binfinite\b", css)
    animation = " ".join(re.findall(r"\banimation(?:-duration)?\s*:\s*([^;}]+)", css))
    durations = [float(value) for value in re.findall(r"(?<![-\w.])(\d+(?:\.\d+)?)s\b", animation)]
    assert any(55 <= seconds <= 65 for seconds in durations), "Expected an approximately 60 s loop"
    for element in svg.iter():
        assert element.tag.rsplit("}", 1)[-1].lower() not in {
            "script", "animate", "animatetransform", "animatemotion", "set", "foreignobject",
        }
        for name, value in element.attrib.items():
            assert not name.rsplit("}", 1)[-1].lower().startswith("on")
            assert not value.lstrip().lower().startswith("javascript:")


def test_demo_svg_stays_below_300_kb():
    assert len(_artifact()) < 300_000


def test_demo_svg_contains_no_local_paths_accounts_or_credentials():
    raw = _artifact()
    visible = "\n".join(ET.fromstring(raw).itertext())
    for category, pattern in SENSITIVE_PATTERNS.items():
        contains_sensitive_text = re.search(pattern, raw.decode("utf-8") + "\n" + visible) is not None
        assert not contains_sensitive_text, f"Possible {category} in {DEMO}"


def test_render_is_deterministic(sample_script, tmp_path):
    assert _render(sample_script, tmp_path / "first.svg") == _render(sample_script, tmp_path / "second.svg")


def test_render_preserves_escaped_terminal_text(sample_script, tmp_path):
    svg = ET.fromstring(_render(sample_script, tmp_path / "escaped.svg"))
    assert SPECIAL_TEXT in "".join(svg.itertext())


def test_illustrative_scene_is_labeled_in_the_svg(sample_script, tmp_path):
    svg = ET.fromstring(_render(sample_script, tmp_path / "illustrative.svg"))
    text = " ".join("".join(node.itertext()) for node in svg.iter(f"{SVG_NS}text"))
    assert re.search(r"\billustrative\b", text, re.I)


def test_committed_demo_matches_the_renderer(tmp_path):
    assert _render(SCRIPT, tmp_path / "demo.svg") == _artifact()


@pytest.fixture(scope="module")
def transcript():
    return json.loads((ROOT / SCRIPT).read_text(encoding="utf-8"))


def _scene_text(transcript, pattern):
    scenes = ["\n".join(scene["lines"]) for scene in transcript["scenes"]]
    matches = [scene for scene in scenes if re.search(pattern, scene, re.I | re.M)]
    assert matches, f"No demo scene matches {pattern}"
    return matches[0]


def _fixture_text(name):
    source = INITIATIVE / name
    assert source.is_file(), f"The example initiative needs {name}"
    return source.read_text(encoding="utf-8")


def _plain(line):
    return " ".join(line.translate(str.maketrans("", "", "*`|")).split()).casefold()


def test_demo_follows_the_product_workflow_in_order(transcript):
    patterns = [
        r"^/custom-agents:pm-cycle\b",
        r"\bspec\.md\b",
        r"\bevaluation\.md\b",
        r"\b(?:tasks\.md|dev-cycle)\b.*\n[\s\S]*\bT-01\b",
        r"\b(?:gap|finding)\b[\s\S]*\bverdict\b|\bverdict\b[\s\S]*\b(?:gap|finding)\b",
        r"\bledger-lint\b",
        r"\broadmap-status\b",
    ]
    scenes = ["\n".join(scene["lines"]) for scene in transcript["scenes"]]
    assert len(scenes) == len(patterns), "The demo needs seven scenes"
    for scene, pattern in zip(scenes, patterns):
        assert re.search(pattern, scene, re.I | re.M), f"Expected {pattern} in:\n{scene}"


def test_only_the_pm_cycle_request_is_illustrative(transcript):
    scenes = [scene for scene in transcript["scenes"] if scene["illustrative"]]
    assert len(scenes) == 1, "Only the opening request should be illustrative"
    assert scenes[0]["lines"][0].startswith("/custom-agents:pm-cycle ")
    assert len(scenes[0]["lines"]) == 1, "Capture the spec in its own scene"
    svg = ET.fromstring(_artifact())
    labels = ["".join(node.itertext()).strip() for node in svg.iter(f"{SVG_NS}text")]
    assert labels.count("Illustrative") == 1


def test_spec_scene_shows_a_real_acceptance_criterion(transcript):
    source = _fixture_text("spec.md")
    scene = _scene_text(transcript, r"\bspec\.md\b")
    criteria = re.search(
        r"^#{2,6}\s+.*acceptance criteria[^\n]*\n([\s\S]*?)(?=^#{1,6}\s|\Z)", source, re.I | re.M
    )
    assert criteria, "The fixture spec must define acceptance criteria"
    candidates = [
        re.sub(r"^\s*[-*]\s+(?:\[[ xX]\]\s+)?", "", line).strip()
        for line in criteria[1].splitlines()
        if line.lstrip().startswith(("- ", "* ", "| "))
    ]
    assert any(len(_plain(line)) >= 15 and _plain(line) in _plain(scene) for line in candidates), (
        "Show an actual acceptance criterion from the fixture spec"
    )


def test_budget_scene_shows_estimated_hours_euros_tokens_and_go(transcript):
    source = _fixture_text("evaluation.md")
    scene = _scene_text(transcript, r"\bevaluation\.md\b")
    table_rows = [line for line in source.splitlines() if line.strip().startswith("|")]
    for measure in (r"\d\s*h\b", r"\d\s*(?:€|EUR\b)", r"\btokens?\b.*\d"):
        assert any(re.search(measure, row, re.I) and _plain(row) in _plain(scene)
                   for row in table_rows), f"Show the fixture budget row matching {measure}"
    verdict = re.search(r"^.*\bverdict\b.*:\s*\**go\b[^\n]*", source, re.I | re.M)
    assert verdict and _plain(verdict[0].lstrip("- ")) in _plain(scene), (
        "Show the go verdict from the fixture evaluation"
    )


def test_plan_scene_contains_ledger_tasks_with_states(transcript):
    ledger = _fixture_text("tasks.md")
    scene = _scene_text(transcript, r"\b(?:tasks\.md|dev-cycle)\b.*\n[\s\S]*\bT-01\b")
    tasks = re.findall(r"^###\s+(T-\d+[^\n]*)", ledger, re.M)
    assert len(tasks) >= 2
    displayed = re.split(r"(?=\bT-\d+\b)", scene)
    for title in tasks:
        assert any(
            _plain(title) in _plain(entry)
            and re.search(r"\b(?:pending|in[- ]progress|in[- ]review|completed|done|draft|planned)\b",
                          entry, re.I)
            for entry in displayed
        ), f"Show the ledger task with its state: {title}"


def test_review_scene_shows_a_recorded_gap_and_verdict(transcript):
    ledger = _fixture_text("tasks.md")
    review = re.search(
        r"^##\s+Revisión de dos lentes\s+—\s+intento 1\b([\s\S]*?)(?=^##\s|\Z)", ledger, re.M
    )
    assert review, "Record the first two-lens review in the fixture ledger"
    scene = _scene_text(transcript, r"\b(?:gap|finding)\b")
    scene_text = _plain(scene)
    findings = []
    for line in review[1].splitlines():
        if re.match(r"^\|\s*(?:\*\*)?[A-Z]?-?\d+\b", line):
            findings.extend(line.split("|")[1:-1])
        elif re.match(r"^\s*[-*]\s+.*\b(?:gap|finding)\b", line, re.I):
            findings.append(line.lstrip("-* "))
    assert any(len(_plain(finding)) >= 16 and _plain(finding) in scene_text for finding in findings), (
        "Show the text of an actual review finding"
    )
    verdict = re.search(r"^.*\b(?:verdict|veredicto(?: del plugin)?)\b\**:\s*\**([^\n*]+)",
                        review[1], re.I | re.M)
    assert verdict and _plain(verdict[1]) in scene_text, "Show the recorded review verdict"


def test_capture_runs_ledger_lint_and_roadmap_dashboard_on_the_fixture(monkeypatch, transcript):
    calls = []
    run = subprocess.run
    scripts = {LEDGER_LINT.name: LEDGER_LINT, DASHBOARD.name: DASHBOARD}

    def observe(args, **kwargs):
        result = run(args, **kwargs)
        if Path(args[0]).name == Path(sys.executable).name:
            for arg in args[1:]:
                tool = scripts.get(Path(arg).name)
                if tool:
                    calls.append((tool, args, kwargs, result))
        return result

    with monkeypatch.context() as patch:
        patch.setattr(subprocess, "run", observe)
        captured = runpy.run_path(str(CAPTURE))["capture"]()

    assert captured == transcript, "The committed demo transcript must match a fresh capture"
    for tool in (LEDGER_LINT, DASHBOARD):
        assert any(called == tool and result.returncode == 0
                   and (Path(options.get("cwd") or ROOT) == FIXTURE
                        or any(str(FIXTURE) in arg for arg in map(str, args)))
                   for called, args, options, result in calls), f"Capture must run {tool.name} on the fixture"
    lint = next(result for tool, _, _, result in calls if tool == LEDGER_LINT)
    scene = _scene_text(captured, r"\bledger-lint\b")
    shown = [line.strip() for line in scene.splitlines() if re.search(r"\bledger-lint\b", line, re.I)]
    stdout = set(lint.stdout.strip().splitlines())
    labeled_status = r"\bledger-lint\b.*\bexit (?:status|code)\s*[:=]\s*0\b"
    labeled_summary = (r"\bledger-lint\b.*\b(?:English summary|translated (?:excerpt|summary|output))\b"
                       r".*\b(?:0|no) (?:issues|errors|inconsistencies)\b.*\b(?:0|no) warnings\b")
    assert any(line in stdout or re.search(labeled_status, line, re.I)
               or re.search(labeled_summary, line, re.I) for line in shown), (
        "Show ledger-lint stdout, a labeled English summary, or an explicitly labeled exit status"
    )


def test_video_script_identifies_how_the_ledger_lint_line_is_produced():
    script = VIDEO_SCRIPT.read_text(encoding="utf-8")
    assert any(
        re.search(r"\bledger[- ]lint\b", paragraph, re.I)
        and re.search(r"\b(?:stdout|verbatim|translation|translated|English (?:summary|excerpt))\b",
                      paragraph, re.I)
        or re.search(r"\bledger[- ]lint\b", paragraph, re.I)
        and re.search(r"\bexit (?:status|code)\b", paragraph, re.I)
        and re.search(r"\b(?:capture|recorder|script)\b", paragraph, re.I)
        for paragraph in re.split(r"\n\s*\n", script)
    ), "Explain which text comes from ledger-lint and which is added by the capture"


def test_roadmap_scene_contains_the_initiative_title_and_completion_from_dashboard(transcript):
    result = subprocess.run(
        [sys.executable, str(DASHBOARD), "--root", str(ROADMAP), "--json"],
        cwd=FIXTURE, stdin=subprocess.DEVNULL, capture_output=True, encoding="utf-8",
        env={**os.environ, "PYTHONIOENCODING": "utf-8"}, timeout=15,
    )
    assert result.returncode == 0, result.stderr
    initiative = next((item for item in json.loads(result.stdout) if item["slug"] == INITIATIVE.name), None)
    assert initiative, "The dashboard did not find the fixture initiative"
    scene = _scene_text(transcript, r"\broadmap-status\b")
    assert initiative["titulo"] in scene, "Show the initiative title reported by the dashboard"
    counts = initiative["tareas"]
    assert counts["completadas"] == counts["total"], "The roadmap should show a completed example"
    done, total = counts["completadas"], counts["total"]
    assert re.search(rf"\b{done}\s*(?:/|of)\s*{total}\b", scene)


def test_demo_does_not_show_spanish_cli_output(transcript):
    svg = ET.fromstring(_artifact())
    visible = ["".join(node.itertext()) for node in svg.iter(f"{SVG_NS}text")]
    visible.extend(line for scene in transcript["scenes"] for line in scene["lines"])
    spanish = r"\b(?:incoherencias|avisos|completad[oa]s?|en-revisi[oó]n|en curso|fase|veredicto|borrador)\b"
    assert not (match := re.search(spanish, "\n".join(visible), re.I)), (
        f"Spanish text is visible in the English demo: {match[0]}"
    )
