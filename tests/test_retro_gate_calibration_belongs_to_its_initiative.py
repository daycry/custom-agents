"""retro-gate matches a calibration row to its own initiative, without rescanning the roadmap for unrelated rows."""
import importlib.util
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]


def load(relative, name):
    spec = importlib.util.spec_from_file_location(name, ROOT / relative)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def test_old_calibration_cannot_close_a_new_initiative_with_same_slug(tmp_path):
    old = tmp_path / 'docs/roadmap/2026-01-10-auth'; old.mkdir(parents=True)
    new = tmp_path / 'docs/roadmap/2026-06-01-auth'; new.mkdir()
    (new / 'retro.md').write_text('# Retro\n\nCurrent retrospective.\n', encoding='utf-8')
    (new.parent / 'CALIBRATION.md').write_text('| 2026-02-01 | auth | previous work |\n', encoding='utf-8')
    rg = load('agent-kits/shared/retro-gate.py', 'audit_retro_identity')
    assert rg.veredicto(str(tmp_path), str(new))['abierta'] is False


def test_calibration_does_not_rescan_roadmap_for_unrelated_rows(tmp_path, monkeypatch):
    mod = load('agent-kits/shared/retro-gate.py', 'audit_retro_scan')
    roadmap = tmp_path / 'docs/roadmap'; folder = roadmap / '2026-11-05-audit'
    folder.mkdir(parents=True)
    rows = [f'| 2026-11-05 | unrelated-{n} | 0 | 0 |' for n in range(500)]
    rows.append('| 2026-11-05 | 2026-11-05-audit | 0 | 0 |')
    (roadmap / 'CALIBRATION.md').write_text('\n'.join(rows), encoding='utf8')
    real = mod.os.listdir; calls = []
    def listing(path):
        calls.append(str(path)); return real(path)
    monkeypatch.setattr(mod.os, 'listdir', listing)
    assert mod.fila_calibracion(str(tmp_path), str(folder))[0]
    assert len(calls) <= 1, 'Unrelated calibration rows trigger repeated full roadmap listings.'
