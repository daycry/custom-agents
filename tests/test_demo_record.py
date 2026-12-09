"""Exercise the recorder CLI with local stand-ins for the video tools."""

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from scripts.demo.record import stage_windows_bash


ROOT = Path(__file__).resolve().parents[1]
RECORDER = Path("scripts/demo/record.py")
TAPE = Path("docs/demo/demo.tape")
FIXTURE = Path("scripts/demo/fixture")
SCRIPT = Path("scripts/demo/demo-script.json")
OUTPUTS = [Path(f"dist/demo/custom-agents-demo.{ext}") for ext in ("mp4", "gif")]
INSTALL_IDS = {
    "vhs": "charmbracelet.vhs",
    "ttyd": "tsl0922.ttyd",
    "ffmpeg": "Gyan.FFmpeg.Essentials",
}

FAKE_VHS = r'''
import argparse
import json
import os
import re
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument("tape", type=Path)
parser.add_argument("-o", "--output", action="append")
args = parser.parse_args()
tape = args.tape.read_text(encoding="utf-8")
outputs = args.output or [value.strip('"\'') for value in re.findall(r"^\s*Output\s+(.+?)\s*$", tape, re.M)]
paths = {Path(value).suffix: Path(value).resolve() for value in outputs}
assert paths.keys() == {".mp4", ".gif"}, "VHS needs both output formats"

repo = Path(os.environ["DEMO_TEST_REPO"])
home = Path(os.environ["HOME"])
profile = Path(os.environ["USERPROFILE"])
mode = os.environ["DEMO_TEST_MODE"]
staged = {}
for suffix, path in paths.items():
    if mode == "partial" and suffix == ".gif":
        continue
    path.parent.mkdir(parents=True, exist_ok=True)
    if suffix == ".mp4":
        sizes = {"small": 64, "large": 22 * 1024 * 1024}
        with path.open("wb") as video:
            video.write(b"test MP4")
            video.truncate(sizes.get(mode, 128 * 1024))
    else:
        path.write_bytes(b"GIF89a-test")
    stat = path.stat()
    staged[suffix] = {"path": str(path), "id": [stat.st_dev, stat.st_ino]}

published = {}
for path in json.loads(os.environ["DEMO_TEST_OUTPUTS"]):
    final = repo / path
    published[final.suffix] = None
    if final.is_file():
        with final.open("rb") as video:
            published[final.suffix] = video.read(32).hex()
Path(os.environ["DEMO_TEST_PROBE"]).write_text(json.dumps({
    "cwd": str(Path.cwd()), "home": str(home), "userprofile": str(profile),
    "fixture_files": [path.as_posix() for path in Path().rglob("*") if path.is_file()],
    "staged": staged, "published": published,
}), encoding="utf-8")
raise SystemExit(7 if mode == "partial" else 0)
'''


def _read_tape():
    exists = (ROOT / TAPE).is_file()
    assert exists, f"Missing VHS tape: {TAPE.as_posix()}"
    return (ROOT / TAPE).read_text(encoding="utf-8")


def _write_tool(directory, name, arguments):
    if os.name == "nt":
        (directory / f"{name}.cmd").write_text(f"@echo off\n{arguments}\n", encoding="ascii")
    else:
        executable = directory / name
        executable.write_text(f"#!/bin/sh\n{arguments}\n", encoding="utf-8")
        executable.chmod(0o755)


def _record(tmp_path, *, source="PATH", mode="ok", missing=None, previous=None):
    exists = (ROOT / RECORDER).is_file()
    assert exists, f"Missing demo recorder: {RECORDER.as_posix()}"
    repo = tmp_path / "sample repo"
    shutil.copytree(ROOT / "scripts/demo", repo / "scripts/demo")
    for path in (TAPE, Path("agent-kits/shared/ledger-lint.py"),
                 Path("skills/roadmap-dashboard/scripts/build_dashboard.py")):
        if (ROOT / path).is_file():
            (repo / path).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / path, repo / path)
    outputs = [repo / path for path in OUTPUTS]
    if previous is not None:
        outputs[0].parent.mkdir(parents=True)
        for output in outputs:
            output.write_bytes(previous)

    tools = tmp_path / "fake tools"
    other_tools = tmp_path / "other tools"
    home = tmp_path / "caller home"
    profile = tmp_path / "caller profile"
    for directory in (tools, other_tools, home, profile):
        directory.mkdir()
    fake_vhs = tmp_path / "fake_vhs.py"
    fake_vhs.write_text(FAKE_VHS, encoding="utf-8")
    if os.name == "nt":
        vhs_command = '"%DEMO_TEST_PYTHON%" "%DEMO_TEST_VHS%" %*'
        noop = "exit /b 0"
    else:
        vhs_command = 'exec "$DEMO_TEST_PYTHON" "$DEMO_TEST_VHS" "$@"'
        noop = "exit 0"
    for name in INSTALL_IDS:
        if name != missing:
            directory = other_tools if source == "DEMO_TOOLS_PATH" and name == "ffmpeg" else tools
            _write_tool(directory, name, vhs_command if name == "vhs" else noop)

    probe = tmp_path / "vhs-observation.json"
    env = {
        **os.environ,
        "PATH": str(tools if source == "PATH" else home),
        "DEMO_TOOLS_PATH": os.pathsep.join(map(str, (tools, other_tools))) if source != "PATH" else "",
        "HOME": str(home),
        "USERPROFILE": str(profile),
        "TMPDIR": str(tmp_path),
        "TEMP": str(tmp_path),
        "TMP": str(tmp_path),
        "PYTHONIOENCODING": "utf-8",
        "DEMO_TEST_REPO": str(repo),
        "DEMO_TEST_OUTPUTS": json.dumps([path.as_posix() for path in OUTPUTS]),
        "DEMO_TEST_MODE": mode,
        "DEMO_TEST_PROBE": str(probe),
        "DEMO_TEST_PYTHON": sys.executable,
        "DEMO_TEST_VHS": str(fake_vhs),
    }
    result = subprocess.run(
        [sys.executable, str(RECORDER)], cwd=repo, env=env, stdin=subprocess.DEVNULL,
        capture_output=True, encoding="utf-8", errors="replace", timeout=20,
    )
    observation = json.loads(probe.read_text(encoding="utf-8")) if probe.is_file() else None
    return result, outputs, observation


@pytest.mark.parametrize("source,previous", [("PATH", None), ("DEMO_TOOLS_PATH", b"old recording")])
def test_record_publishes_both_outputs_by_rename_after_vhs(tmp_path, source, previous):
    result, outputs, observation = _record(tmp_path, source=source, previous=previous)
    assert result.returncode == 0, result.stdout + result.stderr
    assert observation, "The recorder did not run the VHS stand-in"
    cwd = Path(observation["cwd"])
    assert cwd != tmp_path / "sample repo" / FIXTURE
    expected = {path.relative_to(ROOT / FIXTURE).as_posix()
                for path in (ROOT / FIXTURE).rglob("*") if path.is_file()}
    assert expected <= set(observation["fixture_files"]), "VHS did not run in a copy of the demo fixture"
    assert not cwd.parent.exists(), "Recording left temporary directories behind"

    mp4, gif = outputs
    assert mp4.is_file() and gif.is_file(), "The recorder did not publish both outputs in dist/demo"
    assert 100_000 < mp4.stat().st_size < 20_000_000
    assert gif.read_bytes() == b"GIF89a-test"
    for output in outputs:
        assert observation["published"][output.suffix] == (None if previous is None else previous.hex())
        staged = observation["staged"][output.suffix]
        assert Path(staged["path"]) != output
        stat = output.stat()
        assert [stat.st_dev, stat.st_ino] == staged["id"], "Publish the staged file by rename"


@pytest.mark.parametrize("missing", INSTALL_IDS)
def test_missing_tool_exits_two_with_install_hint(tmp_path, missing):
    result, outputs, observation = _record(tmp_path, missing=missing)
    message = (result.stdout + result.stderr).lower()
    assert result.returncode == 2, message
    assert missing in message
    if os.name == "nt":
        assert "winget install" in message and INSTALL_IDS[missing].lower() in message
    else:
        assert re.search(r"\b(?:brew|apt(?:-get)?|dnf|pacman|zypper|apk)\s+(?:install|-s)\b", message)
    assert observation is None, "Missing tools should be detected before starting VHS"
    assert not any(path.exists() for path in outputs)


@pytest.mark.parametrize("mode,previous", [
    ("partial", None), ("partial", b"old recording"), ("small", None), ("large", None),
])
def test_failed_or_invalid_capture_leaves_no_partial_video(tmp_path, mode, previous):
    result, outputs, observation = _record(tmp_path, mode=mode, previous=previous)
    assert observation, result.stdout + result.stderr
    assert result.returncode != 0, "The recorder accepted an incomplete or invalid capture"
    for output in outputs:
        assert (output.read_bytes() if output.is_file() else None) == previous
    for staged in observation["staged"].values():
        assert not Path(staged["path"]).exists(), "A failed capture left a staging file behind"


def test_vhs_inherits_the_callers_home_and_userprofile(tmp_path):
    result, _, observation = _record(tmp_path)
    assert result.returncode == 0, result.stdout + result.stderr
    assert observation, "The recorder did not run the VHS stand-in"
    assert (Path(observation["home"]), Path(observation["userprofile"])) == (
        tmp_path / "caller home", tmp_path / "caller profile",
    ), "VHS and its browser must inherit HOME and USERPROFILE"


def test_windows_stages_ttyd_next_to_git_bash_before_system_bash(tmp_path):
    fixture = tmp_path / "sample fixture"
    git_bin = tmp_path / "Git for Windows" / "usr" / "bin"
    tools = tmp_path / "recording tools"
    for directory in (fixture, git_bin, tools):
        directory.mkdir(parents=True)
    (git_bin / "bash.exe").write_bytes(b"Git Bash")
    (git_bin / "msys-2.0.dll").touch()
    ttyd = tools / "ttyd.exe"
    ttyd.write_bytes(b"ttyd")
    ttyd.chmod(0o755)
    path = os.pathsep.join(map(str, (tools, git_bin)))

    recording_path = stage_windows_bash(fixture, path)

    assert (fixture / "ttyd.exe").is_file(), "Launch ttyd beside Git Bash so CreateProcessW finds it first"
    assert Path(shutil.which("ttyd.exe", path=recording_path)) == fixture / "ttyd.exe"
    assert (fixture / "ttyd.exe").read_bytes() == ttyd.read_bytes()
    assert (fixture / "bash.exe").read_bytes() == (git_bin / "bash.exe").read_bytes()


def test_tape_startup_wait_accepts_bash_before_prompt_setup():
    startup = _read_tape().split("\nEnter\n", 1)[0]
    for pattern in re.findall(r"^Wait\S*[ \t]+/(.*)/[ \t]*$", startup, re.M):
        for prompt in ("bash-5.3$", "> "):
            assert re.search(pattern, prompt), (
                f"The startup wait must accept {prompt!r} before the tape sets PS1"
            )


def test_tape_isolates_the_shell_in_a_hidden_block_before_the_first_scene():
    tape = _read_tape()
    request = re.search(r"^Type\b[^\n]*?/custom-agents:pm-cycle\b", tape, re.M)
    assert request, "The first scene must show the sample request"
    hidden = re.search(r"^Hide\s*$([\s\S]*)", tape[:request.start()], re.M)
    assert hidden and not re.search(r"^Show\s*$", hidden[1], re.M), (
        "Keep shell setup hidden before the first scene"
    )
    commands = "\n".join(re.findall(r"^Type(?:@\S+)?\s+([^\n]+)", hidden[1], re.M))
    assert re.search(r"\bHOME\s*=", commands), "Set the fixture HOME inside the recorded shell"
    assert re.search(r"\bPS1\s*=", commands), "Set a neutral prompt while the shell is hidden"


def test_tape_configures_a_readable_terminal_without_private_data():
    tape = _read_tape()
    for option, value in (("Shell", r'"?bash"?'), ("Width", "1280"), ("Height", "720")):
        assert re.search(rf"^Set\s+{option}\s+{value}\s*$", tape, re.M)
    font = re.search(r"^Set\s+FontSize\s+(\d+)\s*$", tape, re.M)
    assert font and int(font[1]) >= 20
    prompt = re.search(r"\bPS1\s*=([^\n]+)", tape)
    assert prompt and not re.search(r"@|\\+[hHuUwW]", prompt[1]), "Set a generic terminal prompt"
    patterns = {
        "drive or UNC path": r"(?i)\b[A-Z]:[/\\]|\\{2,4}[\w.-]+\\{1,4}[\w.$-]+",
        "absolute POSIX path": r"(?<![\w./$:\\-])/(?!custom-agents:)[\w.~+-]+",
        "file URL": r"(?i)\bfile:/",
        "email or account prompt": r"[\w.+-]+@(?:[\w.-]+\.[A-Za-z]{2,}\b|[\w.-]+:)",
        "account label": r"(?i)\b(?:user(?:name)?|login)\s*[:=]\s*[\w.-]+",
        "credential": r"\b(?:gh[pousr]_|github_pat_|npm_|sk-)[A-Za-z0-9_-]{16,}\b",
    }
    for name, pattern in patterns.items():
        found = re.search(pattern, tape) is not None
        assert not found, f"Possible {name} in the demo tape"


def test_tape_limits_framerate_to_preserve_scene_duration():
    settings = _read_tape().split("\nHide\n", 1)[0]
    framerate = re.search(r"^Set\s+Framerate\s+(\d+)\s*$", settings, re.M)
    assert framerate and 0 < int(framerate[1]) <= 20, (
        "VHS encodes at the configured rate even if screen capture cannot keep up"
    )


def test_tape_replays_the_seven_svg_scenes_in_order():
    tape = _read_tape()
    scenes = json.loads((ROOT / SCRIPT).read_text(encoding="utf-8"))["scenes"]
    assert len(scenes) == 7 and [scene["illustrative"] for scene in scenes] == [True] + [False] * 6
    commands = "\n".join(re.findall(r"^\s*Type(?:@\S+)?\s+([^\n]+)", tape, re.M))
    read_file = r"\b(?:cat|head|sed|grep|awk)\b[^\n]*\b"
    cues = [
        ("/custom-agents:pm-cycle", r"\b(?:printf|echo)\b[^\n]*" + re.escape(scenes[0]["lines"][0])),
        ("spec.md", read_file + r"spec\.md\b"),
        ("evaluation.md", read_file + r"evaluation\.md\b"),
        ("improvement-plan.md", read_file + r"improvement-plan\.md\b"),
        ("Two-lens review", read_file + r"tasks\.md\b"),
        ("ledger-lint", r"\bcheck_csv\.py\b[\s\S]*?\bledger-lint\b"),
        ("/custom-agents:roadmap-status", r"\bbuild_dashboard\.py\b"),
    ]
    for scene, (transcript_cue, tape_cue) in zip(scenes, cues):
        assert transcript_cue in "\n".join(scene["lines"]), "The SVG transcript changed scene order"
        match = re.search(tape_cue + r"[^\n]*", commands)
        assert match, f"Missing or out-of-order scene from demo-script.json at {scene['start']} seconds"
        if scene["illustrative"]:
            assert re.search(r"\billustrative\b", commands[:match.end()], re.I)
        commands = commands[match.end():]
