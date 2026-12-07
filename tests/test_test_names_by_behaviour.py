"""Los tests se nombran por la conducta que comprueban, no por la historia que los creó.

Un nombre como `test_f4fix2_5_…`, `test_gap_i2_3_…` o el título Node `f4fix1 gap 6: …` cuenta en qué
intento de revisión nació el test y no qué comprueba; además ata las puertas de
`docs/agents/CONTRACTS.md` a una historia que nadie lee. Esta puerta recorre TODO `tests/`,
`agent-kits/`, `skills/` y `evals/` (ficheros `test_*.py`, sus funciones `test_*`, los ficheros de
test Node y sus títulos) y exige que ningún nombre case `HISTORY`; las excepciones solo pueden vivir
en `ALLOWED_HISTORY`, con su motivo. También exige que CONTRACTS cite tests que existen y ningún
selector histórico. Mapa del renombrado: `docs/roadmap/2026-11-10-plugin-audit-2/testing/renombrado.md`.
"""
from pathlib import Path
import re

import pytest

ROOT = Path(__file__).resolve().parents[1]

# iniciativa, fase, intento de revisión, tarea, gap, hallazgo o mutante en un nombre de test o de fichero:
# `f4`/`f4fix2`, `t9`/`t100`/`t10fix2`, `fix1`/`fix3b`/`fix18d`, `gap3`/`gap_3`/`gap_a01`/`gap_i2`/`gapt10`/`gaps_1`/`gap_b` (gap con una sola letra),
# `fase2fix2`, `h45` (hallazgo), `ca22` (criterio), `p5` (sonda, un solo dígito: `p50`/`p95` son percentiles) y
# `e4a` (mutante, con letra: `e2_e3` son huecos de CONTRACTS y `e2e` es una palabra). `prefix`, `suffix` o
# `fixture` no casan: `fix` exige dígitos detrás; `gap` exige dígitos o una sola letra (`a_gap_is_reported` es conducta).
HISTORY = re.compile(
    r'(?i)(?:^|_)(?:f\d+(?:fix\d*)?|t\d+(?:fix\d*)?|fix\d+[a-z]?|gaps?_?[a-z]?\d+|gap_[a-z]|h\d+|ca\d+|p\d[a-z]?'
    r'|(?!e2e)e\d+[a-z]|(?:fase|phase)\d+(?:fix\d*)?|intento\d+)(?=_|$|\.)'
    r'|plugin_?audit')

# raíces que recorre la puerta y directorios que no son tests del repo (datos de prueba, dependencias, cachés)
SCAN_ROOTS = ('tests', 'agent-kits', 'skills', 'evals')
SKIP_DIRS = {'fixtures', 'node_modules', '__pycache__', '.pytest_cache'}

# nombres que pueden casar HISTORY sin ser historia: `ruta` o `ruta::nombre` → motivo. La ideal es vacía.
ALLOWED_HISTORY = {}

# literales `test_…` que CONTRACTS cita y NO son tests: cada uno nombra el fichero donde vive y el motivo
NOT_TESTS_CITED = {
    'test_plan_na': ('agent-kits/qa/coverage-check.py', 'clave del --json de coverage-check (fila E1), no un test'),
}

NODE_TITLE_CALL = re.compile(r'(?<![\w.$])(?:test|it|describe)(?:\.(?:skip|only|todo))?\(')


def _walk(root, pattern):
    for base in SCAN_ROOTS:
        for path in sorted((root / base).rglob(pattern)):
            if path.is_file() and not SKIP_DIRS.intersection(path.relative_to(root).parts):
                yield path


def _py_test_files(root=ROOT):
    return list(_walk(root, 'test_*.py'))


def _node_test_files(root=ROOT):
    return list(_walk(root, '*.mjs'))


def _py_test_names(text):
    return re.findall(r'^\s*(?:async\s+)?def (test_\w+)', text, re.M)


def _string_end(text, i):
    """Index just past the JS string literal that starts at `text[i]` (quote, apostrophe or backtick)."""
    quote, i = text[i], i + 1
    while i < len(text) and text[i] != quote:
        i += 2 if text[i] == '\\' else 1
    return i + 1


def _node_titles(text):
    """The title of every `test(…)`/`it(…)`/`describe(…)`: the literal pieces of its first argument, joined.

    `'F001 '+view.id+' …'` gives `F001  …` (the variable parts are dropped, the literal ones kept), so a
    history token in any literal piece of a built title is still seen."""
    titles = []
    for match in NODE_TITLE_CALL.finditer(text):
        i, depth, pieces = match.end(), 0, []
        while i < len(text):
            char = text[i]
            if char in '\'"`':
                end = _string_end(text, i)
                pieces.append(text[i + 1:end - 1])
                i = end
                continue
            if char in '([{':
                depth += 1
            elif char in ')]}':
                if depth == 0:
                    break
                depth -= 1
            elif char == ',' and depth == 0:
                break
            i += 1
        if pieces:
            titles.append(' '.join(pieces))
    return titles


def _title_key(title):
    """A Node title as a test-name-like key: `T-40 fix1 gap 2: Activity…` → `t40_fix1_gap_2_activity…`."""
    title = re.sub(r'(?<=[A-Za-z])-(?=\d)', '', title.lower())
    return re.sub(r'[^a-z0-9]+', '_', title).strip('_')


def _history_offenders(root=ROOT):
    offenders = []
    for path in _py_test_files(root):
        rel = path.relative_to(root).as_posix()
        if HISTORY.search(path.name):
            offenders.append(rel)
        offenders += [f'{rel}::{name}' for name in _py_test_names(path.read_text(encoding='utf-8'))
                      if HISTORY.search(name)]
    for path in _node_test_files(root):
        rel = path.relative_to(root).as_posix()
        if HISTORY.search(_title_key(path.name)):
            offenders.append(rel)
        offenders += [f'{rel}::{title}' for title in _node_titles(path.read_text(encoding='utf-8'))
                      if HISTORY.search(_title_key(title))]
    return [name for name in offenders if name not in ALLOWED_HISTORY]


def _defined_tests(root=ROOT):
    """Every test name a citation can point to: the `test_*` functions of the walked Python files."""
    names = set()
    for path in _py_test_files(root):
        names.update(_py_test_names(path.read_text(encoding='utf-8')))
    return names


def _defined_node_titles(root=ROOT):
    return {title for path in _node_test_files(root) for title in _node_titles(path.read_text(encoding='utf-8'))}


# a cited test inside a backtick span: `test_x`, `test_x*` (prefix), `test_x[param]`, `path.py::test_x`,
# `-k test_x` or `-k "test_x or test_y"`; `tests/test_x.py` is a file path, not a test name
CITED_NAME = re.compile(r'(?:(?<=::)|(?<![\w/.\-]))(test_[A-Za-z0-9_]+\*?)(?:\[[^\]`]*\])?(?![\w.\-/])')


def _backtick_spans(text):
    return re.findall(r'`([^`\n]+)`', text)


def _cited_tests(text):
    """Every test name CONTRACTS cites (a `[param]` suffix cites its base test; `*` keeps the prefix mark)."""
    return {name for span in _backtick_spans(text) for name in CITED_NAME.findall(span)}


def _k_selectors(text):
    """The `-k` expressions of the commands CONTRACTS cites (quotes stripped)."""
    return [m.strip('"\'') for span in _backtick_spans(text)
            for m in re.findall(r'(?:^|\s)-k\s*("[^"]*"|\'[^\']*\'|\S+)', span)]


def _node_name_patterns(text):
    """The `--test-name-pattern` regexes of the Node commands CONTRACTS cites."""
    return [m.strip('"\'') for span in _backtick_spans(text)
            for m in re.findall(r'--test-name-pattern[= ]("[^"]*"|\'[^\']*\'|\S+)', span)]


def _unresolved_citations(text, defined, titles=frozenset()):
    """Cited names no test defines (a `test_x*` prefix needs one test that starts with it), minus NOT_TESTS_CITED,
    plus every `--test-name-pattern` no Node title matches."""
    unresolved = []
    for name in _cited_tests(text):
        if name.endswith('*'):
            found = any(test.startswith(name[:-1]) for test in defined)
        else:
            found = name in defined or name in NOT_TESTS_CITED
        if not found:
            unresolved.append(name.rstrip('*'))
    unresolved += [pattern for pattern in _node_name_patterns(text)
                   if not any(re.search(pattern, title) for title in titles)]
    return sorted(unresolved)


def _history_citations(text):
    """Cited test names and `-k` selector words that name history (the `*` of a prefix is not part of the name)."""
    words = {name.rstrip('*') for name in _cited_tests(text)}
    words |= {word for selector in _k_selectors(text) for word in re.findall(r'[A-Za-z0-9_]+', selector)}
    return sorted(word for word in words if HISTORY.search(word))


def test_no_test_file_function_or_node_title_names_its_history():
    assert _history_offenders() == []


def test_the_walk_sees_every_kind_of_test_it_gates():
    py_files, node_files = _py_test_files(), _node_test_files()
    assert len(py_files) > 250 and len(node_files) > 30
    assert ROOT / 'evals/test_evals.py' in py_files
    assert ROOT / 'agent-kits/qa/runner/tests/E2E-example.spec.mjs' in node_files
    assert not any('fixtures' in path.parts for path in py_files + node_files)
    assert len(_defined_node_titles()) > 300


def test_every_allowed_history_name_still_exists_and_says_why():
    offenders = set()
    for path in _py_test_files():
        rel = path.relative_to(ROOT).as_posix()
        offenders |= {rel} | {f'{rel}::{name}' for name in _py_test_names(path.read_text(encoding='utf-8'))}
    for path in _node_test_files():
        rel = path.relative_to(ROOT).as_posix()
        offenders |= {rel} | {f'{rel}::{title}' for title in _node_titles(path.read_text(encoding='utf-8'))}
    for name, reason in ALLOWED_HISTORY.items():
        assert name in offenders and reason.strip(), name


def test_the_old_history_named_files_are_gone():
    assert sorted(p.name for p in (ROOT / 'tests').glob('test_f4fix*.py')) == []


def test_contracts_cite_existing_tests_and_no_history_selector():
    text = (ROOT / 'docs/agents/CONTRACTS.md').read_text(encoding='utf-8')
    assert _unresolved_citations(text, _defined_tests(), _defined_node_titles()) == []
    assert _history_citations(text) == []


def test_the_history_pattern_catches_the_old_shapes_and_spares_behaviour_words():
    for old in ('test_f4fix2_5_x', 'test_f1fix1_gap02_x', 'test_t09_x', 'test_t10fix2_f2_x',
                'test_f4fix3_misc.py', 'test_x_fase4', 'test_b2_fix1.py'):
        assert HISTORY.search(old), old
    for new in ('test_archivos_name_the_files_the_fix_cycles_touched', 'test_evaluator_still_fits_its_byte_budget',
                'test_without_a_marker_the_single_rule_decides_at_0_2_and_14_hours', 'test_kit_line_injection.py'):
        assert not HISTORY.search(new), new


@pytest.mark.parametrize('name', [
    'test_f4_the_x', 'test_mutante_e4a_x', 'test_p5_x', 'test_x_still_fits_ca22', 'test_t9_x', 'test_t100_x',
    'test_x_gap_3_y', 'test_h45_x', 'test_mutante_h7_x', 'test_b2_fix1.py'])
def test_the_history_pattern_catches_the_shapes_this_rename_removed(name):
    assert HISTORY.search(name), name


@pytest.mark.parametrize('name', [
    'test_gap_a01_x', 'test_gap_b1_x', 'test_gap_i2_10_x', 'test_gapT10_x', 'test_gaps_1_2_x', 'test_gaps_7_9_x',
    'test_fix3b_x', 'test_fix18d_x', 'test_fase2fix2_x', 'test_phase3fix1_x', 'test_gap_b_x', 'test_x_gap_d'])
def test_the_history_pattern_catches_gap_and_fix_with_a_letter(name):
    assert HISTORY.search(name), name


@pytest.mark.parametrize('name', [
    'test_prefix_is_kept', 'test_suffix_is_kept', 'test_fixture_loads', 'test_the_fix_is_applied',
    'test_bench_reporta_e2e_p50_informativo', 'test_repo_rules_keep_the_e2_e3_mechanism',
    'test_utf8_sha256_and_ipv4_are_words', 'test_a_gap_is_reported', 'test_the_phase_is_named',
    'test_gaps_are_listed', 'test_fixes_are_counted', 'test_the_gap_between_runs', 'test_fixed_width_rows',
    'test_en_seco_propone_solo_el_intento_1', 'test_fase_cerrada_archiva_sus_revisiones'])
def test_the_history_pattern_spares_behaviour_words(name):
    assert not HISTORY.search(name), name


@pytest.mark.parametrize('title, history', [
    ('f4fix1 gap 6: a poll with a new message only inserts that message', True),
    ('T-40 fix1 gap 2: Activity renders a transition', True),
    ('gap I3-1: la post-condicion NO escribe', True),
    ('gap B: concurrent edits survive reinstall', True),
    ('F3 installer parses an explicit consumer model config', True),
    ('Windows (fix18, gap 3): el barrido con la raiz MUERTA', True),
    ('process-tree-fix24.test.mjs', True),
    ('E2E-01 — la home responde y muestra el título', False),
    ('cleanup terminates its launcher tree and settles the pending hook', False),
    ('the cleanup confirmation is 10 s only for OpenCode informational hooks', False),
])
def test_a_node_title_is_read_as_a_name(title, history):
    assert bool(HISTORY.search(_title_key(title))) is history, title


def test_node_titles_keep_every_literal_piece_of_a_built_title():
    source = ("test('plain title', () => {})\n"
              "for (const v of vs) test('F001 ' + v.id + ' ' + (v.mode || 'meta') + ': stays literal', {skip}, () => {})\n"
              "test(`gap 5 (fix15): ${senal} kills`, async () => {})\n"
              "describe.skip(\"a group\", () => { it('one case', () => {}) })\n"
              "latest('not a test')\n")
    assert _node_titles(source) == ['plain title', "F001    meta : stays literal", 'gap 5 (fix15): ${senal} kills',
                                     'a group', 'one case']


def test_a_cited_name_that_no_test_defines_is_reported_even_without_history():
    text = (ROOT / 'docs/agents/CONTRACTS.md').read_text(encoding='utf-8')
    assert '`test_a_gold_entry_with_a_stale_hash_leaves_the_case_pending`' in text
    defined = _defined_tests()
    mutated = text.replace('test_a_gold_entry_with_a_stale_hash_leaves_the_case_pending', 'test_gold_que_ya_no_existe')
    assert _unresolved_citations(mutated, defined) == ['test_gold_que_ya_no_existe']
    assert _unresolved_citations('`tests/test_x.py::test_tampoco_existe`', defined) == ['test_tampoco_existe']


def test_a_parametrised_citation_resolves_to_its_base_test():
    defined = {'test_x'}
    assert _cited_tests('`tests/test_a.py::test_x[case-1]` y `test_x[otro]`') == {'test_x'}
    assert _unresolved_citations('`tests/test_a.py::test_x[case-1]`', defined) == []
    assert _unresolved_citations('`test_y[case-1]`', defined) == ['test_y']


def test_a_k_selector_cites_its_test_names_and_is_checked_for_history():
    defined = {'test_x', 'test_y'}
    text = '`pytest -k test_x tests/test_a.py` y `python -m pytest -k "test_y or test_z" tests/`'
    assert _cited_tests(text) == {'test_x', 'test_y', 'test_z'}
    assert _unresolved_citations(text, defined) == ['test_z']
    assert _history_citations('`pytest -k "router or f3fix1" tests/test_a.py`') == ['f3fix1']
    assert _history_citations('`pytest -k t10 tests/`') == ['t10']
    assert _history_citations('`pytest -k fase_lente_a tests/`') == []


def test_an_uppercase_citation_is_read_whole():
    defined = {'test_CLAUDE_FENCE_keeps_x'}
    assert _cited_tests('`test_CLAUDE_FENCE_keeps_x`') == {'test_CLAUDE_FENCE_keeps_x'}
    assert _unresolved_citations('`test_CLAUDE_FENCE_keeps_x`', defined) == []
    assert _unresolved_citations('`test_CLAUDE_FENCE_gone`', defined) == ['test_CLAUDE_FENCE_gone']


def test_a_file_path_is_not_a_cited_test_name():
    assert _cited_tests('`tests/test_x.py`, `agent-kits/shared/test_y.py` y `test_z.py`') == set()


def test_a_prefix_citation_is_checked_for_history_without_its_star():
    assert _history_citations('`test_t10*`') == ['test_t10']
    assert _unresolved_citations('`test_x*`', {'test_x_y'}) == []
    assert _unresolved_citations('`test_q*`', {'test_x_y'}) == ['test_q']


def test_tests_defined_in_evals_are_citable():
    assert 'test_check_repo_real_exit_0_y_minimo_90_casos' in _defined_tests()
    assert _unresolved_citations('`evals/test_evals.py::test_check_repo_real_exit_0_y_minimo_90_casos`',
                                 _defined_tests()) == []


def test_a_node_name_pattern_resolves_against_the_node_titles():
    titles = _defined_node_titles()
    real = '`node --test --test-name-pattern="^cleanup terminates its launcher tree and settles the pending hook$" x`'
    assert _unresolved_citations(real, set(), titles) == []
    assert _unresolved_citations('`node --test --test-name-pattern="^no such title$" x`', set(), titles) == [
        '^no such title$']


def test_every_non_test_citation_is_cited_and_lives_where_it_says():
    text = (ROOT / 'docs/agents/CONTRACTS.md').read_text(encoding='utf-8')
    for name, (rel, reason) in NOT_TESTS_CITED.items():
        assert reason and f'`{name}`' in text, name
        assert name in (ROOT / rel).read_text(encoding='utf-8'), (name, rel)
        assert name not in _defined_tests(), name
