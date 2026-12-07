"""The docs-pending marker hook marks only the writes under the project's own `docs/`."""
import json
import os
from pathlib import Path
import subprocess

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize('path,marked', [
    ('mydocs/note.md', False), ('../outside/docs/note.md', False),
    ('docs/note.md', True), ('docs/confluence/note.md', False),
    ('docs/security-scan/note.md', False),
])
def test_document_marker_is_scoped_to_project_docs(tmp_path, path, marked):
    env = dict(os.environ, CLAUDE_PROJECT_DIR=str(tmp_path), CLAUDE_PLUGIN_ROOT=str(ROOT))
    result = subprocess.run(['node', str(ROOT / 'hooks/run-hook.mjs'), 'mark-docs-pending.sh', '--runtime=claude'],
                            input=json.dumps({'tool_name': 'Write', 'tool_input': {'file_path': path}}),
                            cwd=tmp_path, env=env, capture_output=True, text=True, encoding='utf-8', timeout=10)
    assert result.returncode == 0
    assert (tmp_path / '.claude/.confluence-pending').exists() is marked
