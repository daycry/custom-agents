"""A curated proposal keeps the content origin it was proposed with."""
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def load(relative):
    spec = importlib.util.spec_from_file_location('audit_' + Path(relative).stem.replace('-', '_'), ROOT / relative)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_categoryless_agent_proposal_has_immutable_origin(tmp_path):
    mod = load('agent-kits/shared/knowledge-curation.py')
    root = tmp_path / 'project'
    (root / 'docs/roadmap').mkdir(parents=True)
    result, code = mod.propose(str(root), 'entry.md', '---\ntitle: Audit entry\n---\n\nSupported body.', producer='documenter')
    assert code == 0, result
    assert b'content_origin: agent' in (root / result['ruta']).read_bytes()
    final, code = mod.apply_decision(str(root), result['ruta'], 'approve', expected_sha256=result['sha256'],
        reason='Reviewed evidence.', decider='knowledge-curator', metadata={'id': 'ks.gotcha.one', 'content_origin': 'human'})
    assert code != 0 and final['status'] == 'changed_content_origin', final
