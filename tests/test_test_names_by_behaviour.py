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

import pytest

ROOT = Path(__file__).resolve().parents[1]

# iniciativa, fase, intento de revisión, tarea, gap, hallazgo o mutante en un nombre de test o de fichero:
# `f4`/`f4fix2`, `t9`/`t100`/`t10fix2`, `fix1`, `gap3`/`gap_3`, `h45` (hallazgo), `ca22` (criterio), `p5` (sonda,
# un solo dígito: `p50`/`p95` son percentiles) y `e4a` (mutante, con letra: `e2_e3` son huecos de CONTRACTS y
# `e2e` es una palabra). `prefix`, `suffix` o `fixture` no casan: `fix` exige dígitos detrás.
HISTORY = re.compile(
    r'(?i)(?:^|_)(?:f\d+(?:fix\d*)?|t\d+(?:fix\d*)?|fix\d+|gap_?\d+|h\d+|ca\d+|p\d[a-z]?|(?!e2e)e\d+[a-z]'
    r'|fase\d+|phase\d+|intento\d+)(?=_|$|\.)'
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


# literales `test_…` que CONTRACTS cita y NO son tests: cada uno nombra el fichero donde vive y el motivo
NOT_TESTS_CITED = {
    'test_plan_na': ('agent-kits/qa/coverage-check.py', 'clave del --json de coverage-check (fila E1), no un test'),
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


def _cited_tests(text):
    """Every test name CONTRACTS cites: `test_x`, `test_x*` (prefix) or `path.py::test_x`."""
    return set(re.findall(r'(?:`|::)(test_[a-z0-9_]+\*?)`', text))


def _unresolved_citations(text, defined):
    """Cited names no test defines (a `test_x*` prefix needs one test that starts with it), minus NOT_TESTS_CITED."""
    unresolved = []
    for name in _cited_tests(text):
        if name.endswith('*'):
            found = any(test.startswith(name[:-1]) for test in defined)
        else:
            found = name in defined or name in NOT_TESTS_CITED
        if not found:
            unresolved.append(name.rstrip('*'))
    return sorted(unresolved)


def test_contracts_cite_existing_tests_and_no_new_history_names():
    text = (ROOT / 'docs/agents/CONTRACTS.md').read_text(encoding='utf-8')
    defined = _defined_tests()
    assert _unresolved_citations(text, defined) == []
    assert {name for name in _cited_tests(text) if HISTORY.search(name)} == PENDING_IN_CONTRACTS


@pytest.mark.parametrize('name', [
    'test_f4_the_x', 'test_mutante_e4a_x', 'test_p5_x', 'test_x_still_fits_ca22', 'test_t9_x', 'test_t100_x',
    'test_x_gap_3_y', 'test_h45_x', 'test_mutante_h7_x', 'test_b2_fix1.py'])
def test_the_history_pattern_catches_the_shapes_this_rename_removed(name):
    assert HISTORY.search(name), name


@pytest.mark.parametrize('name', [
    'test_prefix_is_kept', 'test_suffix_is_kept', 'test_fixture_loads', 'test_the_fix_is_applied',
    'test_bench_reporta_e2e_p50_informativo', 'test_repo_rules_keep_the_e2_e3_mechanism',
    'test_utf8_sha256_and_ipv4_are_words', 'test_a_gap_is_reported', 'test_the_phase_is_named'])
def test_the_history_pattern_spares_behaviour_words(name):
    assert not HISTORY.search(name), name


def test_a_cited_name_that_no_test_defines_is_reported_even_without_history():
    text = (ROOT / 'docs/agents/CONTRACTS.md').read_text(encoding='utf-8')
    assert '`test_puente_taxonomia_ilegible_exit_2`' in text
    defined = _defined_tests()
    mutated = text.replace('test_puente_taxonomia_ilegible_exit_2', 'test_puente_que_ya_no_existe')
    assert _unresolved_citations(mutated, defined) == ['test_puente_que_ya_no_existe']
    assert _unresolved_citations('`tests/test_x.py::test_tampoco_existe`', defined) == ['test_tampoco_existe']


def test_every_non_test_citation_is_cited_and_lives_where_it_says():
    text = (ROOT / 'docs/agents/CONTRACTS.md').read_text(encoding='utf-8')
    for name, (rel, reason) in NOT_TESTS_CITED.items():
        assert reason and f'`{name}`' in text, name
        assert name in (ROOT / rel).read_text(encoding='utf-8'), (name, rel)
        assert name not in _defined_tests(), name
