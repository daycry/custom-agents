import re
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[3]
NUCLEO = ("agent-kits/shared/mcp-client.py",)
BACKENDS = ("kairos", "kwipu", "claude-mem", "claude_mem")
TOOLS = ("remember", "publish_document", "revoke_document", "document_status", "event_status")
ESPECIFICO = re.compile(
    r"(?<![a-z0-9])(?:" + "|".join(map(re.escape, BACKENDS + TOOLS)) + r")(?![a-z0-9])",
    re.IGNORECASE,
)


@pytest.mark.parametrize("path", NUCLEO)
def test_nucleo_sin_backend_concreto(path):
    source = (ROOT / path).read_text(encoding="utf-8")

    assert not ESPECIFICO.findall(source), f"{path} contiene referencias a un backend concreto"
