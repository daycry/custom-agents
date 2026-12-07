"""Canonical ledger writes against real files: Unicode inside a fence does not shift a state change, and the archive
bounds its history, rejects an interleaved update and a redirected parent, and keeps the ledger mode.
"""
import importlib.util
import os
from pathlib import Path
import subprocess
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]


def load(relative, name):
    spec = importlib.util.spec_from_file_location(name, ROOT / relative)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def test_unicode_inside_fence_cannot_shift_state_mutation(tmp_path):
    fixture = load('tests/test_ledger_write.py', 'audit_writer_fixture')
    text = fixture.BASE.replace('### T-01', '```text\nfoo\u2028bar\n```\n\n### T-01', 1)
    text = text.replace('### T-02 — Second\n\n- **Estado**',
                        '### T-02 — Second\n\n- **Descripción**: Original description.\n- **Estado**')
    path = tmp_path / 'tasks.md'; path.write_text(text, encoding='utf-8')
    result = fixture.call(path, 'state', '--task', 'T-02', '--state', 'en-progreso')
    assert result.returncode == 0, result.stderr
    after = path.read_text(encoding='utf-8')
    assert 'Original description.' in after
    lint = load('agent-kits/shared/ledger-lint.py', 'audit_writer_lint')
    assert lint.parse_ledger(after)['tareas'][1]['estado'] == 'en-progreso'
    assert 'foo\u2028bar' in after


def archive_fixture(tmp_path):
    module = load('agent-kits/shared/ledger-archive.py', 'audit_archive')
    fixture = load('agent-kits/shared/test_ledger_archive.py', 'audit_archive_fixture')
    path = tmp_path / 'tasks.md'; path.write_text(fixture.ledger(), encoding='utf-8')
    return module, path


def test_archive_large_history_has_an_explicit_bounded_continuation(tmp_path):
    module, path = archive_fixture(tmp_path)
    history = tmp_path / 'execution-history.md'
    original = b'# Execution history\n' + b'x' * (8 * 1024 * 1024) + b'\n'
    history.write_bytes(original)
    plan = module.planificar(str(tmp_path), 600, '2026-11-05')
    before = path.read_bytes()
    with pytest.raises((ValueError, OSError), match='history-max-bytes'):
        module.aplicar(plan, str(tmp_path), '2026-11-05')
    assert path.read_bytes() == before
    assert history.read_bytes() == original
    module.aplicar(plan, str(tmp_path), '2026-11-05', history_max_bytes=16 * 1024 * 1024)
    after = history.read_bytes()
    assert after.startswith(original) and len(after) > len(original)
    plan = module.planificar(str(tmp_path), 600, '2026-11-05')
    module.aplicar(plan, str(tmp_path), '2026-11-05', history_max_bytes=16 * 1024 * 1024)
    assert history.read_bytes() == after


def test_archive_rejects_a_successful_interleaved_ledger_update(tmp_path):
    module, path = archive_fixture(tmp_path)
    plan = module.planificar(str(tmp_path), 600, '2026-11-05')
    result = subprocess.run([sys.executable, str(ROOT / 'agent-kits/shared/ledger-write.py'),
                             'state', str(path), '--task', 'T-01', '--state', 'en-revision'],
                            capture_output=True, text=True, encoding='utf-8')
    assert result.returncode == 0, result.stderr
    updated = path.read_bytes()
    with pytest.raises((ValueError, OSError)):
        module.aplicar(plan, str(tmp_path), '2026-11-05')
    assert path.read_bytes() == updated
    assert not (tmp_path / 'execution-history.md').exists()


@pytest.mark.skipif(os.name == 'nt', reason='POSIX permissions')
def test_archive_preserves_ledger_mode(tmp_path):
    module, path = archive_fixture(tmp_path)
    path.chmod(0o640)
    plan = module.planificar(str(tmp_path), 600, '2026-11-05')
    module.aplicar(plan, str(tmp_path), '2026-11-05')
    assert path.stat().st_mode & 0o777 == 0o640


def test_archive_rejects_a_redirected_parent(tmp_path):
    source = tmp_path / 'source'; source.mkdir()
    module, path = archive_fixture(source)
    redirected = tmp_path / 'redirected'
    if os.name == 'nt':
        import _winapi
        _winapi.CreateJunction(str(source), str(redirected))
    else:
        redirected.symlink_to(source, target_is_directory=True)
    before = path.read_bytes()
    with pytest.raises((ValueError, OSError)):
        module.planificar(str(redirected), 600, '2026-11-05')
    assert path.read_bytes() == before
