"""Check what an actual subprocess inherits after monkeypatch teardown."""
import os
from pathlib import Path
import shutil
import subprocess
import sys

import pytest


@pytest.mark.skipif(os.name != "nt", reason="Windows CRT environment semantics")
def test_empty_git_value_survives_fixture_cleanup(tmp_path):
    shutil.copyfile(Path(__file__).resolve().parents[1] / "conftest.py", tmp_path / "conftest.py")
    probe = tmp_path / "test_probe.py"
    probe.write_text("""
import os
import subprocess
import sys

def test_change(monkeypatch):
    monkeypatch.delenv('GIT_CONFIG_VALUE_9999')

def test_inherit():
    script = "import os; assert os.getenv('GIT_CONFIG_VALUE_9999') == ''"
    subprocess.run([sys.executable, '-c', script], check=True)
""", encoding="utf-8")
    env = dict(os.environ, GIT_CONFIG_VALUE_9999="", PYTEST_DISABLE_PLUGIN_AUTOLOAD="1")
    env.pop("PYTEST_ADDOPTS", None)
    proc = subprocess.run([sys.executable, "-m", "pytest", "-q", probe.name], cwd=tmp_path,
                          env=env, capture_output=True, encoding="utf-8", errors="replace", timeout=60)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "2 passed" in proc.stdout
