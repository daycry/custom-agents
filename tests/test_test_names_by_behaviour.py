"""Los tests se nombran por la conducta que comprueban, no por la historia que los creó.

Un nombre como `test_f4fix2_5_…` o `test_t09_…` cuenta en qué intento de revisión nació el test y
no qué comprueba; además ata las puertas de `docs/agents/CONTRACTS.md` a una historia que nadie
lee. Este test fija los ficheros ya renombrados (mapa en
`docs/roadmap/2026-11-10-plugin-audit-2/testing/renombrado.md`) y que CONTRACTS solo cite, con
nombre histórico, lo que aún depende de un selector por nombre (`-k t10`).
"""
import ast
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]

# iniciativa, fase, intento de revisión, tarea o gap en un nombre de test o de fichero
HISTORY = re.compile(
    r'(?i)(?:^|_)(?:f\d+fix\d*|t\d+fix\d*|fix\d+|gap\d+|t\d{2}|fase\d+|phase\d+|intento\d+)(?=_|$|\.)'
    r'|plugin_?audit')

RENAMED_FILES = [
    'tests/test_kit_line_injection.py',
    'tests/test_red_line_replay_and_doc_notes.py',
    'tests/test_journal_initiative_at_capture.py',
    'tests/test_kit_line_precedence_and_roles.py',
    'tests/test_outbox_red_line_and_published_figures.py',
    'tests/test_journal_single_current_initiative_rule.py',
    'tests/test_kit_token_neutralised_in_consumer_text.py',
    'tests/test_red_evidence_and_recipe_docs.py',
]
FULLY_CLEAN = RENAMED_FILES + ['tests/test_hook_network_egress.py']

# citas de CONTRACTS que siguen con nombre histórico porque su puerta las elige por nombre (`-k t10`):
# renombrarlas sueltas las sacaría de la puerta; van con su familia (pendiente en el mapa)
PENDING_IN_CONTRACTS = {
    'test_t10_training_doctor_pasa_su_tope_de_tiempo_al_recuento',
    'test_t10_resumen_cuenta_por_estado_desde_cases_nunca_desde_el_indice',
    'test_t10_estado_dataset_no_sigue_enlaces',
    'test_t10_doctor_py_no_nombra_ninguna_capacidad_concreta',
    'test_t10fix2_frescura_y_texto_vienen_del_ensamblador',
    'test_t10fix2_f2_el_ensamblado_real_escribe_la_marca_del_ultimo_ensamblado',
}


def _test_names(rel):
    tree = ast.parse((ROOT / rel).read_text(encoding='utf-8'))
    return [n.name for n in ast.walk(tree)
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name.startswith('test_')]


def _defined_tests():
    names = set()
    for base in ('tests', 'agent-kits', 'skills'):
        for path in (ROOT / base).rglob('test_*.py'):
            names.update(re.findall(r'^\s*(?:async\s+)?def (test_\w+)', path.read_text(encoding='utf-8'), re.M))
    return names


def test_the_history_pattern_catches_the_old_shapes_and_spares_behaviour_words():
    for old in ('test_f4fix2_5_x', 'test_f1fix1_gap02_x', 'test_t09_x', 'test_t10fix2_f2_x',
                'test_f4fix3_misc.py', 'test_x_fase4', 'test_b2_fix1.py'):
        assert HISTORY.search(old), old
    for new in ('test_archivos_name_the_files_the_fix_cycles_touched', 'test_evaluator_still_fits_its_byte_budget',
                'test_without_a_marker_the_single_rule_decides_at_0_2_and_14_hours', 'test_kit_line_injection.py'):
        assert not HISTORY.search(new), new


def test_the_old_history_named_files_are_gone():
    assert sorted(p.name for p in (ROOT / 'tests').glob('test_f4fix*.py')) == []


def test_renamed_files_and_their_tests_name_no_history():
    offenders = []
    for rel in FULLY_CLEAN:
        assert (ROOT / rel).is_file(), rel
        if HISTORY.search(Path(rel).name):
            offenders.append(rel)
        offenders += [f'{rel}::{name}' for name in _test_names(rel) if HISTORY.search(name)]
    assert offenders == []


def test_contracts_cite_existing_tests_and_no_new_history_names():
    text = (ROOT / 'docs/agents/CONTRACTS.md').read_text(encoding='utf-8')
    cited = set(re.findall(r'`(test_[a-z0-9_]+)\*?`', text))
    defined = _defined_tests()
    functions = {name for name in cited if name in defined or HISTORY.search(name)}
    assert {name for name in functions if name not in defined} == set()
    assert {name for name in functions if HISTORY.search(name)} == PENDING_IN_CONTRACTS
