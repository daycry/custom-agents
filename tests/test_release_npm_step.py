"""Check the npm release contract without running the workflow or contacting npm."""

import base64
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import tarfile
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = ROOT / ".github/workflows/release.yml"
STAGE_SCRIPT = Path("scripts/release/npm-stage.sh")
PUBLISH = re.compile(r"\bnpm\s+stage\s+publish\b[^\n]*")
SECRET_REFERENCE = "${{ secrets.NPM_TOKEN }}"
VERSION = "4.5.6"
TAG = f"v{VERSION}"
FAKE_NPM = """#!/usr/bin/env bash
set -eu
case "$1 ${2-}" in
    'install --global')
        echo install >> npm.calls
        ;;
    'view @daycry/custom-agents@4.5.6')
        echo view >> npm.calls
        cat registry.json
        exit "$FIXTURE_VIEW_EXIT"
        ;;
    'stage list')
        echo list >> npm.calls
        cat staging.json
        ;;
    'stage publish')
        echo publish >> npm.calls
        cmp "$3" expected.tgz
        ;;
    *)
        echo "Unexpected npm command: $*" >&2
        exit 97
        ;;
esac
"""


@pytest.fixture(scope="module")
def release_workflow():
    yaml = pytest.importorskip("yaml")
    # BaseLoader keeps the GitHub Actions key 'on' as a string.
    return yaml.load(WORKFLOW.read_text(encoding="utf-8"), Loader=yaml.BaseLoader)


def _run(step):
    script = re.sub(r"(?m)^\s*#[^\n]*", "", step.get("run", ""))
    return re.sub(r"\\\n\s*", " ", script)


def _npm_step(workflow):
    for job in workflow["jobs"].values():
        for step in job.get("steps", []):
            script = _run(step)
            if STAGE_SCRIPT.as_posix() in script:
                assert (ROOT / STAGE_SCRIPT).is_file(), f"Missing {STAGE_SCRIPT}"
                script = (ROOT / STAGE_SCRIPT).read_text(encoding="utf-8")
                script = re.sub(r"\\\n\s*", " ", script)
            if command := PUBLISH.search(script):
                return job, step, command.group()
    assert False, "release.yml has no npm stage publish step"


def _all_steps(workflow):
    return [step for job in workflow["jobs"].values() for step in job.get("steps", [])]


def test_automatic_release_triggers_only_on_version_tags(release_workflow):
    triggers = release_workflow["on"]
    assert set(triggers) <= {"push", "workflow_dispatch"}
    assert triggers["push"] == {"tags": ["v*"]}


def test_release_actions_are_pinned_to_shas(release_workflow):
    for step in _all_steps(release_workflow):
        if action := step.get("uses"):
            assert re.fullmatch(r"[^@]+@[0-9a-f]{40}", action), action


def test_publishes_the_packed_tarball_with_provenance(release_workflow):
    _, _, command = _npm_step(release_workflow)
    assert re.search(r"\s--access(?:=|\s+)public\b", command)
    assert re.search(r"\s--provenance(?:\s|$)", command)
    assert not re.search(r"\s--(?:dry-run|force)\b", command)
    scripts = "\n".join(_run(step) for step in _all_steps(release_workflow))
    assert not re.search(r"\bnpm\s+publish\b", scripts), "The dual-use package requires staged publishing"
    assert re.search(r"\bnpm\s+pack\b", scripts)


def test_publish_job_uses_a_secret_and_job_level_oidc_permission(release_workflow):
    job, step, _ = _npm_step(release_workflow)
    assert job.get("permissions", {}).get("id-token") == "write"
    env = job.get("env", {}) | step.get("env", {})
    uses_secret = env.get("NODE_AUTH_TOKEN") == SECRET_REFERENCE
    assert uses_secret, "NODE_AUTH_TOKEN must reference secrets.NPM_TOKEN"


def test_workflow_calls_the_standalone_staging_script(release_workflow):
    _, step, _ = _npm_step(release_workflow)
    assert (ROOT / STAGE_SCRIPT).is_file() and STAGE_SCRIPT.as_posix() in _run(step), (
        f"Run the shared staging step from {STAGE_SCRIPT}"
    )


def _tarball(directory):
    assets = directory / "release-assets"
    assets.mkdir()
    tarball = assets / f"daycry-custom-agents-{VERSION}.tgz"
    manifest = json.dumps({"name": "@daycry/custom-agents", "version": VERSION}).encode()
    with tarfile.open(tarball, "w:gz") as archive:
        item = tarfile.TarInfo("package/package.json")
        item.size = len(manifest)
        archive.addfile(item, io.BytesIO(manifest))
    data = tarball.read_bytes()
    (directory / "expected.tgz").write_bytes(data)
    return data


@pytest.mark.parametrize(
    "tag, token, registry, staged, expected_exit, expected_calls",
    [
        pytest.param("v0.0.0", "fixture-auth", "absent", [], 1, [], id="tag-mismatch"),
        pytest.param(TAG, "fixture-auth", "same", [], 0, ["install", "view"], id="already-published"),
        pytest.param(TAG, "fixture-auth", "different", [], 1, ["install", "view"], id="published-other-bytes"),
        pytest.param(TAG, "fixture-auth", "absent", [], 0, ["install", "view", "list", "publish"], id="e404"),
        pytest.param(TAG, "fixture-auth", "absent", [("pending", True)], 0,
                     ["install", "view", "list"], id="already-pending"),
        pytest.param(TAG, "fixture-auth", "absent", [("pending", False)], 1,
                     ["install", "view", "list"], id="pending-other-bytes"),
        pytest.param(TAG, "", "absent", [], 0, [], id="no-token"),
        pytest.param(TAG, "fixture-auth", "absent", [("rejected", True)], 0,
                     ["install", "view", "list", "publish"], id="rejected-is-ignored"),
        pytest.param(TAG, "fixture-auth", "absent", [("rejected", False), ("pending", True)], 0,
                     ["install", "view", "list"], id="find-pending-after-rejected"),
    ],
)
def test_staging_step_behavior(release_workflow, tmp_path, tag, token, registry, staged,
                               expected_exit, expected_calls):
    bash = shutil.which("bash")
    if not bash or not shutil.which("node"):
        pytest.skip("Bash and Node are needed to run the npm staging step")
    data = _tarball(tmp_path)
    integrity = "sha512-" + base64.b64encode(hashlib.sha512(data).digest()).decode()
    shasum = hashlib.sha1(data).hexdigest()
    view = {"error": {"code": "E404"}} if registry == "absent" else {
        "version": VERSION,
        "dist.integrity": integrity if registry == "same" else "sha512-other-bytes",
    }
    (tmp_path / "registry.json").write_text(json.dumps(view), encoding="utf-8")
    (tmp_path / "staging.json").write_text(json.dumps([
        {"version": VERSION, "status": status, "shasum": shasum if same else "0" * 40}
        for status, same in staged
    ]), encoding="utf-8")
    fake_npm = tmp_path / "bin" / "npm"
    fake_npm.parent.mkdir()
    fake_npm.write_bytes(FAKE_NPM.encode())
    fake_npm.chmod(0o755)
    _, step, _ = _npm_step(release_workflow)
    if STAGE_SCRIPT.as_posix() in _run(step):
        target = tmp_path / STAGE_SCRIPT
        target.parent.mkdir(parents=True)
        shutil.copyfile(ROOT / STAGE_SCRIPT, target)
        target.chmod(0o755)
    runner = tmp_path / "run-stage.sh"
    runner.write_bytes(('export PATH="$PWD/bin:$PATH"\n' + step["run"]).encode("utf-8"))
    result = subprocess.run(
        [bash, "--noprofile", "--norc", "-eo", "pipefail", runner.name],
        cwd=tmp_path, stdin=subprocess.DEVNULL, capture_output=True, encoding="utf-8",
        timeout=15, env={**os.environ, "GITHUB_REF_NAME": tag, "NODE_AUTH_TOKEN": token,
                         "FIXTURE_VIEW_EXIT": "1" if registry == "absent" else "0"},
    )
    log = tmp_path / "npm.calls"
    calls = log.read_text(encoding="utf-8").splitlines() if log.is_file() else []
    assert (result.returncode, calls) == (expected_exit, expected_calls), result.stdout + result.stderr
    if not token:
        assert "::warning::" in result.stdout


def test_manual_staging_reuses_a_published_release_asset(release_workflow):
    dispatch = release_workflow["on"].get("workflow_dispatch", {})
    tag_input = dispatch.get("inputs", {}).get("tag", {})
    assert tag_input.get("required", "").lower() == "true", "Manual staging requires a release tag"
    jobs = release_workflow["jobs"]
    stage_job, _, _ = _npm_step(release_workflow)
    recovery_jobs = [
        job for job in jobs.values()
        if any(re.search(r"\bgh\s+release\s+download\b", _run(step))
               and ".tgz" in _run(step) for step in job.get("steps", []))
    ]
    assert recovery_jobs, "Download the existing npm tarball from the GitHub Release"
    for job in recovery_jobs:
        steps = "\n".join(_run(step) for step in job["steps"])
        env = job.get("env", {}) | {key: value for step in job["steps"]
                                   for key, value in step.get("env", {}).items()}
        assert re.search(r"\binputs\.tag\b", steps + str(env)), "Download the supplied release tag"
        assert not re.search(r"\bnpm\s+pack\b", steps)
        assert (job is stage_job or STAGE_SCRIPT.as_posix() in steps
                or any(name in stage_job.get("needs", []) and dependency is job
                       for name, dependency in jobs.items()))
        assert "write" not in {value for permission, value in job.get("permissions", {}).items()
                               if permission != "id-token"}
    for job in jobs.values():
        if job.get("permissions", {}).get("contents") == "write" or any(
            re.search(r"\bnpm\s+pack\b", _run(step)) for step in job.get("steps", [])
        ):
            assert re.search(r"\bgithub\.event_name\s*==\s*['\"]push['\"]", job.get("if", "")), (
                "The manual run must bypass build and GitHub publication"
            )


@pytest.mark.parametrize("guide", ["docs/INSTALL.md", "docs/en/INSTALL.md"])
def test_install_documents_manual_staging_of_a_skipped_release(guide):
    text = (ROOT / guide).read_text(encoding="utf-8")
    assert any(
        re.search(r"workflow_dispatch|gh workflow run|Run workflow", paragraph, re.I)
        and re.search(r"\btag\b", paragraph, re.I)
        and re.search(r"\.tgz", paragraph)
        and re.search(r"NPM_TOKEN|skip|omit", paragraph, re.I)
        for paragraph in re.split(r"\n\s*\n", text)
    ), f"{guide}: document restaging the release tarball after npm was skipped"


def test_workflow_does_not_store_a_cleartext_npm_token(release_workflow):
    scopes = [release_workflow, *release_workflow["jobs"].values(), *_all_steps(release_workflow)]
    for scope in scopes:
        for name, value in scope.get("env", {}).items():
            if name in {"NODE_AUTH_TOKEN", "NPM_TOKEN"}:
                is_secret_reference = value == SECRET_REFERENCE
                assert is_secret_reference, f"{name} contains a literal value"
    contains_literal = re.search(r"\bnpm_[A-Za-z0-9]{20,}\b", WORKFLOW.read_text(encoding="utf-8")) is not None
    assert not contains_literal, "release.yml contains a token-like literal"
