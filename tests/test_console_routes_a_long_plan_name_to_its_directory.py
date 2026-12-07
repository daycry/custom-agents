"""The console routes a plan whose folder name is long to its canonical roadmap directory."""
import hashlib
from types import SimpleNamespace

from test_console_sessions import load
from test_ledger_write import BASE


def test_long_plan_name_routes_to_the_canonical_directory(tmp_path):
    mod = load('console_service.py'); registry = load('console_workspaces.py')
    folder = '2026-11-05-' + 'long-plan-' * 12 + 'audit'
    path = tmp_path / 'docs/roadmap' / folder
    path.mkdir(parents=True)
    (path / 'tasks.md').write_text(BASE, encoding='utf8')
    (path / 'improvement-plan.md').write_text('# Plan\n\nCanonical plan.', encoding='utf8')
    ident = hashlib.sha256(folder.encode()).hexdigest()[:16]
    service = mod.Service({'one': registry.Workspace('one', 'One', tmp_path, ())}, sessions=SimpleNamespace(close=lambda: None))
    try:
        assert service.document('one', ident, 'plan')['source'] == f'docs/roadmap/{folder}/improvement-plan.md'
        result = service.prepare('one', ident, 'continue', None)
        assert f'docs/roadmap/{folder}/tasks.md' in result['sources']
    finally:
        service.close()
