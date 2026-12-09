"""Guard the first 40 lines of both README introductions."""

import re
from pathlib import Path
from urllib.parse import unquote, urlsplit

import pytest


ROOT = Path(__file__).resolve().parents[1]
DEMO = "docs/demo/demo.svg"
READMES = ("README.md", "README.es.md")
MD_LINK = re.compile(r"\]\(\s*(?:<([^>\n]+)>|([^\s)]+))")
MD_IMAGE = re.compile(r"!\[[^\]\n]*\]\(\s*<?([^\s)>]+)")
HTML_LINK = re.compile(r"""\b(?:href|src)\s*=\s*['"]([^'"]+)['"]""", re.I)
HTML_IMAGE = re.compile(r"""<img\b[^>]*\bsrc\s*=\s*['"]([^'"]+)['"]""", re.I)
NUMBER = re.compile(r"(?<!\w)\d+(?:[.,]\d+)*(?:[ \u00a0]*%)?(?!\w)")
SIZE = re.compile(r"\b(?:characters?|caracteres?|bytes?)\b", re.I)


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


@pytest.mark.parametrize("readme", READMES)
def test_intro_shows_one_command_for_each_runtime(readme):
    commands = {
        "Claude Code": r"\bclaude\s+--plugin-dir\b|/plugin\s+install\b",
        "Codex": r"\bcodex\s+plugin\s+(?:install|marketplace\s+add)\b",
        "OpenCode": r"\bopencode\s+(?:plugin\s+)?install\b",
    }
    intro = _intro(readme)
    for runtime, command in commands.items():
        slug = runtime.lower().replace(" ", "-")
        installer = rf"\bnpx\s+\S+\s+install[^\n\x60]*\b{slug}\b"
        shows_command = re.search(f"{command}|{installer}", intro) is not None
        assert shows_command, (
            f"{readme}: missing a one-command install for {runtime} in the first 40 lines"
        )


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
