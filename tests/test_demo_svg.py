"""Validate the demo artifact and exercise the renderer through its CLI."""

import json
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
DEMO = Path("docs/demo/demo.svg")
RENDERER = Path("scripts/demo/render_terminal_svg.py")
SCRIPT = Path("scripts/demo/demo-script.json")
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
