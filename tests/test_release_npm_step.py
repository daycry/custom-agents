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
from fnmatch import fnmatchcase
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = ROOT / ".github/workflows/release.yml"
STAGE_SCRIPT = Path("scripts/release/npm-stage.sh")
PUBLISH = re.compile(r"\bnpm\s+stage\s+publish\b[^\n]*")
SECRET_REFERENCE = "${{ secrets.NPM_TOKEN }}"
VERSION = "4.5.6"
TAG = f"v{VERSION}"
FAKE_NPM = r"""#!/usr/bin/env bash
set -eu
case "$1 ${2-}" in
    'install --global')
        echo install >> npm.calls
        ;;
    "view @daycry/custom-agents@$FIXTURE_VERSION")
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
        printf '%s\n' "$@" > npm.publish.args
        ;;
    *)
        echo "Unexpected npm command: $*" >&2
        exit 97
        ;;
esac
"""
FAKE_GH = """#!/usr/bin/env bash
set -eu
case "$1 ${2-}" in
    'release view')
        echo view >> gh.calls
        echo false
        ;;
    'release download')
        echo download >> gh.calls
        mkdir -p release-assets
        cp expected.tgz "release-assets/daycry-custom-agents-$FIXTURE_VERSION.tgz"
        ;;
    'attestation verify')
        echo verify >> gh.calls
        cmp "$3" expected.tgz
        [[ "$*" == *" --repo $GITHUB_REPOSITORY"* ]]
        exit "$FIXTURE_VERIFY_EXIT"
        ;;
    *)
        echo "Unexpected gh command: $*" >&2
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


def _tarball(directory, version, package):
    tarball = directory / "expected.tgz"
    manifest = json.dumps({"name": package, "version": version}).encode()
    with tarfile.open(tarball, "w:gz") as archive:
        item = tarfile.TarInfo("package/package.json")
        item.size = len(manifest)
        archive.addfile(item, io.BytesIO(manifest))
    return tarball


def _fake_tool(directory, name, script):
    executable = directory / "bin" / name
    executable.parent.mkdir(exist_ok=True)
    executable.write_bytes(script.encode())
    executable.chmod(0o755)


def _setup_staging(directory, registry, staged, *, version=VERSION, package="@daycry/custom-agents",
                   release_asset=True):
    tarball = _tarball(directory, version, package)
    data = tarball.read_bytes()
    if release_asset:
        assets = directory / "release-assets"
        assets.mkdir()
        shutil.copyfile(tarball, assets / f"daycry-custom-agents-{version}.tgz")
    integrity = "sha512-" + base64.b64encode(hashlib.sha512(data).digest()).decode()
    shasum = hashlib.sha1(data).hexdigest()
    registry_error = "E404" if registry == "absent" else registry
    view = {"error": {"code": registry_error}} if registry_error.startswith("E") else {
        "version": version,
        "dist.integrity": integrity if registry == "same" else "sha512-other-bytes",
    }
    (directory / "registry.json").write_text(json.dumps(view), encoding="utf-8")
    (directory / "staging.json").write_text(json.dumps([
        {"version": version, "status": status, "shasum": shasum if same else "0" * 40}
        for status, same in staged
    ]), encoding="utf-8")
    _fake_tool(directory, "npm", FAKE_NPM)
    target = directory / STAGE_SCRIPT
    target.parent.mkdir(parents=True)
    shutil.copyfile(ROOT / STAGE_SCRIPT, target)
    target.chmod(0o755)
    return {"FIXTURE_VERSION": version, "FIXTURE_VIEW_EXIT": "1" if "error" in view else "0"}


def _run_step(directory, step, env):
    bash = shutil.which("bash")
    if not bash or not shutil.which("node"):
        pytest.skip("Bash and Node are needed to run the npm staging step")
    runner = directory / "run-step.sh"
    runner.write_bytes(('export PATH="$PWD/bin:$PATH"\n' + step["run"]).encode("utf-8"))
    return subprocess.run(
        [bash, "--noprofile", "--norc", "-eo", "pipefail", runner.name],
        cwd=directory, stdin=subprocess.DEVNULL, capture_output=True, encoding="utf-8",
        timeout=15, env={**os.environ, **env},
    )


def _calls(directory, tool):
    log = directory / f"{tool}.calls"
    return log.read_text(encoding="utf-8").splitlines() if log.is_file() else []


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
        pytest.param(TAG, "fixture-auth", "E403", [], 1, ["install", "view"], id="registry-forbidden"),
        pytest.param(TAG, "fixture-auth", "ETIMEDOUT", [], 1, ["install", "view"], id="registry-timeout"),
        pytest.param(TAG, "fixture-auth", "absent", [("pending", True), ("pending", False)], 1,
                     ["install", "view", "list"], id="conflicting-pending-tarballs"),
    ],
)
def test_staging_step_behavior(release_workflow, tmp_path, tag, token, registry, staged,
                               expected_exit, expected_calls):
    env = _setup_staging(tmp_path, registry, staged)
    _, step, _ = _npm_step(release_workflow)
    result = _run_step(tmp_path, step, {
        **env, "GITHUB_REF_NAME": tag, "NPM_RELEASE_TAG": tag, "NODE_AUTH_TOKEN": token,
    })
    assert (result.returncode, _calls(tmp_path, "npm")) == (expected_exit, expected_calls), (
        result.stdout + result.stderr
    )
    if not token:
        assert "::warning::" in result.stdout


@pytest.mark.parametrize("version,dist_tag", [(VERSION, "latest"), (f"{VERSION}-rc.1", "next")])
def test_staging_uses_the_dist_tag_for_the_package_version(release_workflow, tmp_path, version, dist_tag):
    env = _setup_staging(tmp_path, "absent", [], version=version)
    _, step, _ = _npm_step(release_workflow)
    result = _run_step(tmp_path, step, {
        **env, "GITHUB_REF_NAME": f"v{version}", "NPM_RELEASE_TAG": f"v{version}",
        "NODE_AUTH_TOKEN": "fixture-auth",
    })
    assert (result.returncode, _calls(tmp_path, "npm")) == (0, ["install", "view", "list", "publish"]), (
        result.stdout + result.stderr
    )
    args = (tmp_path / "npm.publish.args").read_text(encoding="utf-8").splitlines()
    assert f"--tag={dist_tag}" in args or (
        "--tag" in args and args[args.index("--tag") + 1:][:1] == [dist_tag]
    ), f"Expected --tag {dist_tag} for {version}"


def test_staging_rejects_a_tarball_for_another_package(release_workflow, tmp_path):
    env = _setup_staging(tmp_path, "absent", [], package="@example/another-package")
    _, step, _ = _npm_step(release_workflow)
    result = _run_step(tmp_path, step, {
        **env, "GITHUB_REF_NAME": TAG, "NPM_RELEASE_TAG": TAG, "NODE_AUTH_TOKEN": "fixture-auth",
    })
    assert (result.returncode, _calls(tmp_path, "npm")) == (1, []), result.stdout + result.stderr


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


def test_push_attests_the_uploaded_npm_tarball_before_staging(release_workflow):
    jobs = release_workflow["jobs"]
    build = jobs["build"]
    steps = build["steps"]
    assert "attest" in jobs, "Attest the npm tarball in a separate job"
    attest = jobs["attest"]
    assert attest.get("needs") == "build"
    assert attest.get("if") == build.get("if") == "github.event_name == 'push'"
    assert len(attest["steps"]) == 2 and all("run" not in step for step in attest["steps"])
    download, attestation = attest["steps"]
    assert re.fullmatch(r"actions/download-artifact@[0-9a-f]{40}", download.get("uses", ""))
    assert attestation.get("uses") == (
        "actions/attest-build-provenance@96278af6caaf10aea03fd8d33a09a777ca52d62f"
    )
    assert sum(step.get("uses", "").startswith("actions/attest-build-provenance@")
               for step in _all_steps(release_workflow)) == 1
    upload, = [step for step in steps if step.get("uses", "").startswith("actions/upload-artifact@")]
    assert any(re.search(r"\bnpm\s+pack\b.*--pack-destination\s+\./release-assets\b", _run(step))
               for step in steps[:steps.index(upload)])
    assert upload["with"]["path"] == "release-assets/"
    assert download["with"] == {"name": upload["with"]["name"], "path": "release-assets"}
    subject = attestation.get("with", {}).get("subject-path", "").removeprefix("./")
    tarball = f"release-assets/daycry-custom-agents-{VERSION}.tgz"
    assert fnmatchcase(tarball, subject)
    assert subject == "release-assets/daycry-custom-agents-*.tgz", "Attest only the downloaded npm tarball"
    stage_job, _, _ = _npm_step(release_workflow)
    assert set(stage_job["needs"]) == {"publish", "attest"}
    assert re.search(r"\bneeds\.attest\.result\s*==\s*'success'", stage_job["if"])
    assert jobs["publish"]["needs"] == "build"


def test_only_attestation_and_npm_staging_can_request_oidc_tokens(release_workflow):
    jobs = release_workflow["jobs"]
    assert release_workflow.get("permissions", {}).get("attestations") != "write"
    assert release_workflow.get("permissions", {}).get("id-token") != "write"
    assert jobs["build"].get("permissions") == {"contents": "read"}
    assert jobs.get("attest", {}).get("permissions") == {
        "contents": "read", "id-token": "write", "attestations": "write",
    }, "Grant the attestation job only the permissions it needs"
    assert {name for name, job in jobs.items()
            if job.get("permissions", {}).get("attestations") == "write"} == {"attest"}
    stage_job, _, _ = _npm_step(release_workflow)
    assert stage_job is jobs["stage-npm"]
    assert {name for name, job in jobs.items()
            if job.get("permissions", {}).get("id-token") == "write"} == {"attest", "stage-npm"}


def _dispatch_runs(job):
    dispatch = r"\bgithub\.event_name\s*==\s*['\"]workflow_dispatch['\"]"
    return [step for step in job["steps"] if step.get("run") and re.search(dispatch, step.get("if", ""))]


def test_dispatch_verifies_the_download_before_staging(release_workflow):
    job, stage, _ = _npm_step(release_workflow)
    dispatch_steps = _dispatch_runs(job)
    assert any(re.search(r"\bgh\s+attestation\s+verify\b", _run(step)) for step in dispatch_steps), (
        "Verify the GitHub Release asset's attestation on workflow_dispatch"
    )
    commands = "\n".join(_run(step) for step in dispatch_steps
                         if job["steps"].index(step) < job["steps"].index(stage))
    assert re.search(r"\bgh\s+release\s+download\b[\s\S]*\bgh\s+attestation\s+verify\b", commands), (
        "Verify the downloaded release asset before executing npm staging"
    )
    assert any(step.get("uses", "").startswith("actions/download-artifact@")
               and re.search(r"\bgithub\.event_name\s*==\s*['\"]push['\"]", step.get("if", ""))
               for step in job["steps"][:job["steps"].index(stage)]), (
        "Keep the same-workflow artifact as the normal push source"
    )


@pytest.mark.parametrize("verify_exit", [1, 0], ids=["unverified", "verified"])
def test_dispatch_only_stages_a_verified_tarball(release_workflow, tmp_path, verify_exit):
    env = _setup_staging(tmp_path, "absent", [], release_asset=False)
    _fake_tool(tmp_path, "gh", FAKE_GH)
    env.update(GITHUB_REPOSITORY="example/project", GITHUB_EVENT_NAME="workflow_dispatch",
               GITHUB_REF_NAME="main", RELEASE_TAG=TAG, NPM_RELEASE_TAG=TAG,
               GH_TOKEN="fixture-gh", NODE_AUTH_TOKEN="fixture-auth", FIXTURE_VERIFY_EXIT=str(verify_exit))
    job, stage, _ = _npm_step(release_workflow)
    dispatch_steps = _dispatch_runs(job)
    for step in job["steps"]:
        if step in dispatch_steps or step is stage:
            result = _run_step(tmp_path, step, env)
            if result.returncode:
                break
        if step is stage:
            break
    expected_npm = [] if verify_exit else ["install", "view", "list", "publish"]
    assert (result.returncode, _calls(tmp_path, "npm")) == (verify_exit, expected_npm), (
        "A failed attestation must stop the dispatch before npm staging.\n" + result.stdout + result.stderr
    )
    assert _calls(tmp_path, "gh") == ["view", "download", "verify"], (
        "The dispatch must verify the downloaded tarball against its source repository"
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


@pytest.mark.parametrize("guide", ["docs/INSTALL.md", "docs/en/INSTALL.md"])
def test_install_explains_attestation_verification_during_recovery(guide):
    text = (ROOT / guide).read_text(encoding="utf-8")
    assert any(
        re.search(r"\.tgz", paragraph)
        and re.search(r"\b(?:attestation|atestaci[oó]n)\b", paragraph, re.I)
        and re.search(r"\b(?:verif\w*|comprueba)\b", paragraph, re.I)
        for paragraph in re.split(r"\n\s*\n", text)
    ), f"{guide}: explain verification of the release tarball's attestation"


def test_workflow_does_not_store_a_cleartext_npm_token(release_workflow):
    scopes = [release_workflow, *release_workflow["jobs"].values(), *_all_steps(release_workflow)]
    for scope in scopes:
        for name, value in scope.get("env", {}).items():
            if name in {"NODE_AUTH_TOKEN", "NPM_TOKEN"}:
                is_secret_reference = value == SECRET_REFERENCE
                assert is_secret_reference, f"{name} contains a literal value"
    contains_literal = re.search(r"\bnpm_[A-Za-z0-9]{20,}\b", WORKFLOW.read_text(encoding="utf-8")) is not None
    assert not contains_literal, "release.yml contains a token-like literal"
