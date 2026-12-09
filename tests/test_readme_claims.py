"""Guard the first 40 lines of both README introductions."""

import re
from pathlib import Path
from urllib.parse import unquote, urlsplit

import pytest


ROOT = Path(__file__).resolve().parents[1]
DEMO = "docs/demo/demo.svg"
READMES = ("README.md", "README.es.md")
INSTALL_GUIDES = {"README.md": "docs/en/INSTALL.md", "README.es.md": "docs/INSTALL.md"}
RUNTIMES = ("Claude Code", "Codex", "OpenCode")
MD_LINK = re.compile(r"\]\(\s*(?:<([^>\n]+)>|([^\s)]+))")
MD_IMAGE = re.compile(r"!\[[^\]\n]*\]\(\s*<?([^\s)>]+)")
HTML_LINK = re.compile(r"""\b(?:href|src)\s*=\s*['"]([^'"]+)['"]""", re.I)
HTML_IMAGE = re.compile(r"""<img\b[^>]*\bsrc\s*=\s*['"]([^'"]+)['"]""", re.I)
NUMBER = re.compile(r"(?<!\w)\d+(?:[.,]\d+)*(?:[ \u00a0]*%)?(?!\w)")
SIZE = re.compile(r"\b(?:characters?|caracteres?|bytes?)\b", re.I)
PLANNING_SIZES = {"18136", "3034"}


def _intro(readme):
    return "\n".join((ROOT / readme).read_text(encoding="utf-8").splitlines()[:40])


def _relative_targets(intro):
    for target in [a or b for a, b in MD_LINK.findall(intro)] + HTML_LINK.findall(intro):
        url = urlsplit(target)
        if not (url.scheme or url.netloc):
            yield unquote(url.path)


def _size_figures(text):
    return {
        re.sub(r"[.,](?=\d{3}(?:\D|$))", "", re.sub(r"\s+", "", value))
        for value in NUMBER.findall(text)
    }


@pytest.mark.parametrize("readme", READMES)
def test_quickstart_has_no_gif_placeholder(readme):
    has_placeholder = "todo(gif)" in (ROOT / readme).read_text(encoding="utf-8").lower()
    assert not has_placeholder, f"{readme} still contains TODO(gif)"


@pytest.mark.parametrize("readme", READMES)
def test_intro_embeds_the_demo(readme):
    intro = _intro(readme)
    images = MD_IMAGE.findall(intro) + HTML_IMAGE.findall(intro)
    assert DEMO in {Path(urlsplit(image).path).as_posix() for image in images}, (
        f"{readme} must embed {DEMO} in its first 40 lines"
    )
    assert (ROOT / DEMO).is_file(), f"Missing README demo: {DEMO}"


@pytest.mark.parametrize("readme", READMES)
def test_relative_intro_links_resolve(readme):
    missing = {path for path in _relative_targets(_intro(readme)) if not (ROOT / path).exists()}
    assert not missing, f"{readme}: broken relative links: {sorted(missing)}"


@pytest.mark.parametrize("readme", READMES)
def test_intro_explains_the_workflow_and_links_to_installation(readme):
    intro = _intro(readme)
    assert re.search(r"^#\s+\S", intro, re.M), f"{readme}: missing headline"
    for concept in (
        r"requirements?|requisitos?|acceptance criteria|criterios de aceptación|spec[- ]driven",
        r"budget|estimat|presupuest|estimaci",
        r"\bplan\b",
        r"review|revisi",
        r"evidence|evidencia",
        r"ledger|registro",
    ):
        assert re.search(concept, intro, re.I), f"{readme}: missing workflow concept ({concept})"
    assert re.search(r"(?:^|/)INSTALL\.md$", "\n".join(_relative_targets(intro)), re.M)


def _install_commands(readme, runtime):
    row = re.search(rf"^\|\s*{runtime}\s*\|(.+)\|\s*$", _intro(readme), re.M)
    assert row, f"{readme}: missing installation row for {runtime}"
    commands = re.findall(r"`([^`]+)`", row[1])
    assert commands, f"{readme}: missing installation commands for {runtime}"
    return commands


@pytest.mark.parametrize("readme", READMES)
@pytest.mark.parametrize("runtime", RUNTIMES)
def test_install_table_commands_appear_verbatim_in_install(readme, runtime):
    guide = INSTALL_GUIDES[readme]
    install = (ROOT / guide).read_text(encoding="utf-8")
    documented = set(re.findall(r"`([^`\n]+)`", install))
    for block in re.findall(r"^\x60{3}[^\n]*\n(.*?)^\x60{3}\s*$", install, re.M | re.S):
        documented.update(re.split(r"\s+#", line, maxsplit=1)[0].strip()
                          for line in block.splitlines())
    commands = _install_commands(readme, runtime)
    assert set(commands) <= documented, f"{readme}: commands missing from {guide}: {set(commands) - documented}"
    if runtime == "Claude Code":
        assert commands == ["/plugin marketplace add daycry/custom-agents",
                            "/plugin install custom-agents@daycry"]
    else:
        assert any(re.search(rf"\b{runtime.lower()}\b", command) for command in commands), commands


@pytest.mark.parametrize("readme", READMES)
def test_quickstart_uses_install_commands_and_links_without_pinned_versions(readme):
    intro = _intro(readme)
    assert not re.search(r"(?:releases/tag/|custom-agents[#@])v?\d+\.\d+\.\d+", intro), (
        f"{readme}: quickstart pins a release version"
    )


@pytest.mark.parametrize("readme", READMES)
def test_quickstart_explains_when_the_generic_npm_install_becomes_available(readme):
    intro = _intro(readme)
    assert "`npx @daycry/custom-agents install`" in intro
    assert any(re.search(r"\bnpm\b", line, re.I) and re.search(r"stag(?:e|ed|ing)", line, re.I)
               and re.search(r"approv|aprob", line, re.I) for line in intro.splitlines()), (
        f"{readme}: explain that npm gets the release after staging approval"
    )


def _opening_and_resources(readme):
    return re.split(r"^##\s+", (ROOT / readme).read_text(encoding="utf-8"), maxsplit=1, flags=re.M)


@pytest.mark.parametrize("readme", READMES)
def test_opening_has_three_separate_reasons_to_use_the_workflow(readme):
    opening, _ = _opening_and_resources(readme)
    bullets = re.findall(r"^\s*[-*+]\s+(.+)$", opening, re.M)
    reasons = [
        r"(?=.*(?:budget|estimat|presupuest|estim))(?=.*(?:before|antes))(?=.*(?:build|cod|implement|program))",
        r"(?=.*(?:approv|aprob))(?=.*\bplan\b)",
        r"(?=.*(?:evidence|evidencia))(?=.*(?:ledger|registro))",
    ]
    matches = [{index for index, line in enumerate(bullets) if re.search(reason, line, re.I)}
               for reason in reasons]
    assert all(matches) and len(set.union(*matches)) >= 3, (
        f"{readme}: give estimation, plan approval and ledger evidence their own lines"
    )


@pytest.mark.parametrize("readme", READMES)
def test_planning_size_measurement_moves_to_the_resources(readme):
    opening, resources = _opening_and_resources(readme)
    assert not PLANNING_SIZES & _size_figures(opening), f"{readme}: size figures still in the opening"
    assert any(
        PLANNING_SIZES <= _size_figures(line) and SIZE.search(line)
        and "TOKEN-EFFICIENCY.md" in line
        and not re.search(r"\b(?:save[sd]?|savings|ahorr\w*|tokens?|costs?|costes?|costos?)\b",
                          MD_LINK.sub("]", line), re.I)
        for line in resources.splitlines()
    ), f"{readme}: keep the measured character counts and source under resources"


@pytest.mark.parametrize("readme", READMES)
def test_intro_size_claims_use_figures_from_the_context_size_document(readme):
    intro = _intro(readme)
    size_doc = (ROOT / "docs/TOKEN-EFFICIENCY.md").read_text(encoding="utf-8")
    measured_figures = _size_figures(size_doc)
    prose = re.sub(r"<!--.*?-->|<[^>]+>", "", intro, flags=re.S)
    prose = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", prose)
    prose = MD_LINK.sub("]", prose)
    # Versions and the demo runtime are labels, not measurements of context size.
    prose = re.sub(r"\bv?\d+\.\d+\.\d+\b", "", prose)
    prose = re.sub(r"\b60[- ](?:segundos?|seconds?)\b", "", prose, flags=re.I)
    for sentence in re.split(r"(?<=[.!?])\s+|\n", prose):
        figures = _size_figures(sentence)
        if figures:
            assert SIZE.search(sentence), f"{readme}: figure has no character or byte unit: {sentence}"
            assert not re.search(r"\b(?:tokens?|costs?|costes?|costos?)\b", sentence, re.I), (
                f"{readme}: context-size figures cannot substantiate usage or cost claims"
            )
            assert figures <= measured_figures, (
                f"{readme}: figures absent from docs/TOKEN-EFFICIENCY.md: "
                f"{sorted(figures - measured_figures)}"
            )
            assert re.search(r"(?:^|/)TOKEN-EFFICIENCY\.md$", "\n".join(_relative_targets(intro)), re.M)
