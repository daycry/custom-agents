"""scope-check reads the paths Git quotes (non-ASCII names, a literal ` -> `) as the real paths they are."""
import importlib.util
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def load(relative, name):
    spec = importlib.util.spec_from_file_location(name, ROOT / relative)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def test_git_quoted_unicode_and_literal_arrow_are_real_paths(tmp_path):
    def git(*args):
        result = subprocess.run(['git', '-c', 'user.name=Fixture', '-c', 'user.email=fixture@example.invalid',
                                 '-c', 'core.quotePath=true', *args], cwd=tmp_path, capture_output=True,
                                text=True, encoding='utf-8', check=True,
                                env=dict(os.environ, GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM='1'))
        return result.stdout.strip()
    git('init', '-q')
    (tmp_path / 'base.txt').write_text('base', encoding='utf-8')
    git('add', '.'); git('commit', '-qm', 'base')
    base = git('rev-parse', 'HEAD')
    (tmp_path / 'guía.md').write_text('committed', encoding='utf-8')
    git('add', '.'); git('commit', '-qm', 'accent')
    untracked = 'other -> gu\u00eda.txt' if os.name != 'nt' else 'other gu\u00eda.txt'
    (tmp_path / untracked).write_text('untracked', encoding='utf-8')
    sc = load('agent-kits/shared/scope-check.py', 'audit_scope_paths')
    assert sc.ficheros_cambiados(str(tmp_path), base) == ['gu\u00eda.md', untracked]
