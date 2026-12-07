"""Local state normalizes a system path alias only when it is verified."""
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


def test_state_io_normalizes_only_verified_system_aliases():
    mod = load('agent-kits/shared/local-state.py', 'audit_system_alias')
    transform = getattr(mod, 'physical_system_path', lambda path, **kwargs: Path(path))
    assert transform('/var/project/untrusted-link/file', platform='darwin', resolve_link=lambda _: '/private/var').as_posix() == '/private/var/project/untrusted-link/file'
    with pytest.raises(ValueError):
        transform('/tmp/project/file', platform='darwin', resolve_link=lambda _: '/unrelated')
