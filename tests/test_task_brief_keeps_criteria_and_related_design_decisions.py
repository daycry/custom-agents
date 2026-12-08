"""The task brief keeps a task's criteria and verification, and the design decisions related to its files."""
import importlib.util
from pathlib import Path
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]


def load(relative, name):
    spec = importlib.util.spec_from_file_location(name, ROOT / relative)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def test_brief_preserves_heading_criteria_and_following_verification(tmp_path):
    tb = load('agent-kits/shared/task-brief.py', 'audit_brief_headers')
    lint = load('agent-kits/shared/ledger-lint.py', 'audit_brief_lint')
    text = ('## Fase 1\n\n### T-01 — Work\n- **Estado**: borrador\n'
            '### Criterios de aceptación\n- [ ] Unique required behavior.\n'
            '- **Verificación**: python check.py → exit 0\n\n### T-02 — Other\n')
    parsed = lint.parse_ledger(text)
    assert parsed['tareas'][0]['criterios'] == ['Unique required behavior.']
    chunk, _ = tb._seccion_tarea(text, 'T-01')
    assert 'Unique required behavior.' in chunk
    assert 'python check.py' in chunk
    assert 'T-02' not in chunk


@pytest.mark.parametrize('design,task', [
    ('src/adapter/', 'src/adapter/client.py'),
    ('src/adapter.py', './src/adapter.py'),
    ('src/adapter/**', 'src/adapter/client.py'),
    ('src/adapter.py', 'src/'),
    ('src/adapter.py', '.'),
])
def test_design_paths_retain_related_approved_decisions(tmp_path, design, task):
    tb = load('agent-kits/shared/task-brief.py', 'audit_brief_design')
    (tmp_path / 'design.md').write_text(
        '## 5. Impacto en módulos y ficheros\n\n| Módulo | Cambio |\n|---|---|\n'
        f'| `{design}` | updated |\n', encoding='utf-8')
    assert tb._tarea_toca_diseno(str(tmp_path), f'- **Archivos**: `{task}`\n')
