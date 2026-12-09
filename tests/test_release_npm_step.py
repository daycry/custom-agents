"""Check the npm release contract without running the workflow or contacting npm."""

import re
from pathlib import Path

import pytest


WORKFLOW = Path(__file__).resolve().parents[1] / ".github/workflows/release.yml"
PUBLISH = re.compile(r"\bnpm\s+stage\s+publish\b[^\n]*")
SECRET_REFERENCE = "${{ secrets.NPM_TOKEN }}"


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
            if command := PUBLISH.search(script):
                return job, step, command.group(), script[:command.start()]
    assert False, "release.yml has no npm stage publish step"


def _all_steps(workflow):
    return [step for job in workflow["jobs"].values() for step in job.get("steps", [])]


def test_release_triggers_only_on_version_tags(release_workflow):
    triggers = release_workflow["on"]
    assert set(triggers) == {"push"}
    assert triggers["push"] == {"tags": ["v*"]}


def test_release_actions_are_pinned_to_shas(release_workflow):
    for step in _all_steps(release_workflow):
        if action := step.get("uses"):
            assert re.fullmatch(r"[^@]+@[0-9a-f]{40}", action), action


def test_publishes_the_packed_tarball_with_provenance(release_workflow):
    _, _, command, _ = _npm_step(release_workflow)
    assert re.search(r"\s--access(?:=|\s+)public\b", command)
    assert re.search(r"\s--provenance(?:\s|$)", command)
    assert not re.search(r"\s--(?:dry-run|force)\b", command)
    scripts = "\n".join(_run(step) for step in _all_steps(release_workflow))
    assert not re.search(r"\bnpm\s+publish\b", scripts), "The dual-use package requires staged publishing"
    assert re.search(r"\bnpm\s+pack\b", scripts)
    assert ".tgz" in command or (".tgz" in scripts and "$" in command)


def test_publish_job_uses_a_secret_and_job_level_oidc_permission(release_workflow):
    job, step, _, _ = _npm_step(release_workflow)
    assert job.get("permissions", {}).get("id-token") == "write"
    env = job.get("env", {}) | step.get("env", {})
    uses_secret = env.get("NODE_AUTH_TOKEN") == SECRET_REFERENCE
    assert uses_secret, "NODE_AUTH_TOKEN must reference secrets.NPM_TOKEN"


def test_publish_rejects_a_package_version_that_differs_from_the_tag(release_workflow):
    _, _, _, before_publish = _npm_step(release_workflow)
    assert re.search(r"\bpackage\.json\b", before_publish)
    assert re.search(r"\b(?:GITHUB_REF_NAME|github\.ref_name)\b", before_publish)
    assert re.search(r"(?:!=|-ne)[\s\S]*?\bexit\s+[1-9]\d*\b", before_publish)


def test_publish_checks_integrity_and_skips_an_existing_version(release_workflow):
    _, _, _, before_publish = _npm_step(release_workflow)
    lookup = re.search(r"\bnpm\s+view\b[^\n]*\bdist\.integrity\b", before_publish)
    assert lookup, "Check the registered tarball integrity before publishing"
    assert re.search(r"(?:==|!=|\s=\s)[\s\S]*?\bexit\s+0\b", before_publish[lookup.end():])


def test_publish_warns_and_skips_without_the_token(release_workflow):
    _, _, _, before_publish = _npm_step(release_workflow)
    assert re.search(
        r"-z\s+[^\n]*(?:NODE_AUTH_TOKEN|NPM_TOKEN)[\s\S]*?::warning::[\s\S]*?\bexit\s+0\b",
        before_publish,
    )


def test_workflow_does_not_store_a_cleartext_npm_token(release_workflow):
    scopes = [release_workflow, *release_workflow["jobs"].values(), *_all_steps(release_workflow)]
    for scope in scopes:
        for name, value in scope.get("env", {}).items():
            if name in {"NODE_AUTH_TOKEN", "NPM_TOKEN"}:
                is_secret_reference = value == SECRET_REFERENCE
                assert is_secret_reference, f"{name} contains a literal value"
    contains_literal = re.search(r"\bnpm_[A-Za-z0-9]{20,}\b", WORKFLOW.read_text(encoding="utf-8")) is not None
    assert not contains_literal, "release.yml contains a token-like literal"
