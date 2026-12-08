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

# historia en un nombre de test o de fichero: el intento, la tarea, el gap, el hallazgo o el criterio que lo creó. Cada
# familia es un token entero (entre `_`, el principio, el final o la extensión), así que `prefix`, `fixture`,
# `a_gap_is_reported`, `fase_cerrada` o `el_primer_intento` no casan. Palabras con dígitos que SÍ son conducta y por eso
# no casan: `utf8`, `sha256`, `md5`, `base64`, `ipv4`, `x86_64`, `py311`, `v1`, `e2e`, `i18n`, `a11y`, `p50`/`p95`
# (percentiles), `h1`..`h6` (títulos HTML), `e2_e3`/`e17` (filas de CONTRACTS), `id16`, `exit_2` y los IDs de caso
# del test-plan de qa (`E2E-01`, `A11Y-01`).
_HISTORY_FAMILIES = (
    r'f\d+(?:fix\d*[a-z]?)?',                      # fase o iniciativa: f4, f4fix2, f4fix2b
    r't\d+[a-z]?(?:fix\d*[a-z]?)?',                # tarea: t9, t100, t45b, t10fix2
    r'fix_?\d+[a-z]?',                             # ciclo de corrección: fix1, fix3b, fix18d, fix_12
    r'gaps?_?[a-z]{0,2}\d+', r'gap_[a-z]',         # gap3, gap_3, gap_a01, gap_ab12, gapt10, gaps_1, gap_b
    r'(?:fase|phase)_?\d+(?:fix\d*)?',             # fase2, fase_3, phase_2, fase2fix2
    r'intento_?\d+',                               # intento de revisión: intento3, intento_3
    r'(?:criterio|ca)_?\d+',                       # criterio de aceptación: criterio_2, ca22, CA_15
    r'h(?:[7-9]|\d{2,})',                          # hallazgo: h7, h45 (h1..h6 son títulos HTML)
    r'p\d[a-z]?',                                  # sonda: p5, p5a (p50, p95 son percentiles)
    r'(?!e2e)e\d+[a-z]',                           # mutante: e4a (e2, e17 son filas de CONTRACTS)
    r'(?!a11y)[abcdnor]\d+(?:[a-z]\d+)?',          # hallazgo de revisión o auditoría: R5, r4a3, B23, N01, A22, c1, d01, o1
    r'(?:claude|block|fila)\d+',                   # etiqueta de hallazgo: Claude-05, block22, fila14
    r'qa(?:_?a11y)?\d+',                           # hallazgo de qa: QA2, qa-a11y01 (`A11Y-01` es un ID de test-plan)
    r'(?:bad|legit|paridad|parity|limite|propiedad|diferencial|differential|failclosed|scan)\d+',  # corpus de un intento
    r'review_fix(?:es)?',                          # el fichero de las correcciones de una revisión
    r'(?:review|revision|ronda|hallazgo|finding)s?_?\d+',  # revisión o hallazgo numerado: review1, ronda_2, hallazgo3
    r'(?<!no_)(?<!non_)regres(?:s?ion)(?:es|s)?',  # el fallo que lo creó: regresion_de_x, regressions (`no_regresion` y
                                                   # `non_regression` son un corpus que fija conducta, no un origen)
    r'follow_?ups?',                               # la tanda que lo añadió: followup, follow_up
    r'remedia(?:tion|cion)',                       # la iniciativa: plugin-audit-remediation, de_la_remediacion
    r'plugin_?audit',                              # la iniciativa
)
HISTORY = re.compile(r'(?i)(?:^|_)(?:' + '|'.join(_HISTORY_FAMILIES) + r')(?=_|$|\.)')

# historia que solo un NOMBRE DE FICHERO cuenta: `test_audit_<área>.py` dice qué auditoría lo creó, no qué comprueba. Como
# palabra dentro de una función (`audit.json`, la skill `capability-audit`) `audit` es conducta, y también lo es un fichero
# que comprueba un registro de auditoría (`test_audit_log.py`, `_trail`, `_hook`, `_record`, `_event`).
ORIGIN_FILE = re.compile(
    r'(?i)^(?:test_)?(?:audit|auditoria)(?!_(?:log|trail|hook|record|event)s?(?:_|$|\.))(?=_|$|\.)')


def _is_history_file(name):
    """A test file name (`test_x.py`, or a Node file name read as a key) that names its history."""
    return bool(HISTORY.search(name) or ORIGIN_FILE.search(name))

# raíces que recorre la puerta y directorios que no son tests del repo (datos de prueba, dependencias, cachés)
SCAN_ROOTS = ('tests', 'agent-kits', 'skills', 'evals')
SKIP_DIRS = {'fixtures', 'node_modules', '__pycache__', '.pytest_cache'}

# nombres que pueden casar HISTORY sin ser historia: `ruta` o `ruta::nombre` → motivo. La ideal es vacía.
ALLOWED_HISTORY = {}

# literales `test_…` que CONTRACTS cita y NO son tests: cada uno nombra el fichero donde vive y el motivo
NOT_TESTS_CITED = {
    'test_plan_na': ('agent-kits/qa/coverage-check.py', 'clave del --json de coverage-check (fila E1), no un test'),
}

# `test(`/`it(`/`describe(`/`suite(` (y `.skip`/`.only`/`.todo`) y `<ctx>.test(`, el subtest de node:test; un `.test(`
# precedido de `/`, `.` o de un nombre que no es un contexto de test es un `RegExp.test` o un método ajeno
NODE_TITLE_CALL = re.compile(
    r'(?<![\w.$/])(?:(?P<recv>[A-Za-z_$][\w$]*)\.)?(?:test|it|describe|suite)(?:\.(?:skip|only|todo))?\(')
# el primer parámetro del callback de una llamada de test: el contexto con el que se abren subtests (`t.test(…)`)
NODE_CONTEXT_PARAM = re.compile(
    r'(?:async\s*)?(?:function\b[\s\w$]*\(\s*(?P<a>[A-Za-z_$][\w$]*)|\(\s*(?P<b>[A-Za-z_$][\w$]*)'
    r'|(?P<c>[A-Za-z_$][\w$]*)\s*=>)')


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


def _skip_balanced(text, i):
    """Index just past the bracketed group that opens at `text[i]` (strings inside it are skipped whole)."""
    depth = 0
    while i < len(text):
        char = text[i]
        if char in '\'"`':
            i = _string_end(text, i)
            continue
        if char in '([{':
            depth += 1
        elif char in ')]}':
            depth -= 1
            if depth == 0:
                return i + 1
        i += 1
    return i


def _first_argument(text, i):
    """The literal pieces of the call argument that starts at `text[i]`, and the index of the `,` or `)` that ends it."""
    depth, pieces = 0, []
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
    return pieces, i


def _context_param(text, i):
    """The first parameter of the callback that follows the title (after an optional options object), if any."""
    if text[i:i + 1] != ',':
        return None
    i += 1
    while i < len(text) and text[i].isspace():
        i += 1
    if text[i:i + 1] == '{':
        i = _skip_balanced(text, i)
        while i < len(text) and text[i] in ', \t\r\n':
            i += 1
    match = NODE_CONTEXT_PARAM.match(text, i)
    return match and (match['a'] or match['b'] or match['c'])


def _node_titles(text):
    """The title of every `test(…)`/`it(…)`/`describe(…)`/`suite(…)` and of every subtest `<ctx>.test(…)`: the literal
    pieces of its first argument, joined.

    `'F001 '+view.id+' …'` gives `F001  …` (the variable parts are dropped, the literal ones kept), so a history token
    in any literal piece of a built title is still seen. A `<ctx>.test(…)` is a subtest only when `ctx` is the first
    parameter of the callback of a test seen before it and its first argument opens with a string: `/re/.test(x)`,
    `RE.test('x')` and `t.test(scope, …)` are not titles."""
    titles, contexts = [], set()
    for match in NODE_TITLE_CALL.finditer(text):
        start = match.end()
        while start < len(text) and text[start].isspace():
            start += 1
        if match['recv'] and (match['recv'] not in contexts or text[start:start + 1] not in ('\'', '"', '`')):
            continue
        pieces, end = _first_argument(text, start)
        context = _context_param(text, end)
        if context:
            contexts.add(context)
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
        if _is_history_file(path.name):
            offenders.append(rel)
        offenders += [f'{rel}::{name}' for name in _py_test_names(path.read_text(encoding='utf-8'))
                      if HISTORY.search(name)]
    for path in _node_test_files(root):
        rel = path.relative_to(root).as_posix()
        if _is_history_file(_title_key(path.name)):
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
    return [m.strip('"\'') for span in _backtick_spans(text) for m in K_SELECTOR.findall(span)]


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


def _test_index(root=ROOT):
    """relpath → (the tests it defines, every name a pytest `-k` word can match in it: tests, classes and module)."""
    index = {}
    for path in _py_test_files(root):
        text = path.read_text(encoding='utf-8')
        tests = set(_py_test_names(text))
        index[path.relative_to(root).as_posix()] = (
            tests, tests | set(re.findall(r'^\s*class (\w+)', text, re.M)) | {path.stem, path.name})
    return index


# `path.py::test_x` (a `[param]` suffix cites its base test)
PATH_NODE = re.compile(r'(?<![\w./-])([\w./-]+\.py)::(test_[A-Za-z0-9_]+)(?:\[[^\]`]*\])?')
K_SELECTOR = re.compile(r'(?:^|\s)-k\s*("[^"]*"|\'[^\']*\'|\S+)')
K_OPERATORS = {'and', 'or', 'not'}


def _span_scope(span, index):
    """The files a cited command collects: the `.py` files and directories it names, or every file if it names none."""
    targets = [word.split('::')[0] for word in K_SELECTOR.sub(' ', span).split() if not word.startswith('-')]
    targets = [target for target in targets if target.endswith('.py') or target.endswith('/')]
    if not targets:
        return list(index)
    return [rel for rel in index
            if any(rel == target or (target.endswith('/') and rel.startswith(target)) for target in targets)]


def _unresolved_scoped_citations(text, index):
    """`path.py::test_x` citations whose test is not defined IN that file, and `-k` words (minus `and`/`or`/`not`)
    that no test, class or module of the files the command collects contains (case-insensitive, as pytest does)."""
    unresolved = []
    for span in _backtick_spans(text):
        for path, name in PATH_NODE.findall(span):
            if name not in index.get(path, (set(), set()))[0]:
                unresolved.append(f'{path}::{name}')
        selectors = K_SELECTOR.findall(span)
        if not selectors:
            continue
        names = [name.casefold() for rel in _span_scope(span, index) for name in index[rel][1]]
        for selector in selectors:
            for word in re.findall(r'[A-Za-z0-9_]+', selector.strip('"\'')):
                if word not in K_OPERATORS and not any(word.casefold() in name for name in names):
                    unresolved.append(f'-k {word}')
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
    assert _unresolved_scoped_citations(text, _test_index()) == []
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
    'test_en_seco_propone_solo_el_primer_intento', 'test_fase_cerrada_archiva_sus_revisiones',
    'test_the_page_has_one_h1_and_h2_to_h6_headings', 'test_md5_base64_and_x86_64_are_words', 'test_py311_and_i18n',
    'test_aria_label_passes_a11y', 'test_bench_p95_is_informative', 'test_unknown_id16_is_404', 'test_cli_exit_2',
    'test_el_margen_esta_documentado_en_contracts_e17', 'test_marcador_version2_y_python3', 'test_0o700_directo',
    'test_la_sonda_x4_extrapola_a_x16', 'test_consola_cp1252_y_utf16', 'test_reviews_are_listed', 'test_review_controller',
    'test_the_criterio_is_cited', 'test_nowait_hace_un_solo_intento', 'test_a_scan_of_the_tree', 'test_bad_input_is_denied',
    'test_limite_documentado_bash_lo_ejecuta', 'test_claude_md_states_the_rule', 'test_cache_and_caps'])
def test_the_history_pattern_spares_behaviour_words(name):
    assert not HISTORY.search(name), name


@pytest.mark.parametrize('name', [
    'test_R5_brief_preserves_x', 'test_r13_failed_turn_x', 'test_r4a3_la_nota_x', 'test_N01_restore_x', 'test_n01_x',
    'test_review_b23_b2_curator_x', 'test_B1_resume_x', 'test_b45_x', 'test_A22_2_block22_review_header_x',
    'test_A23_QA4_1_cleanup_x', 'test_c1_curl_x', 'test_d01_reuses_x', 'test_o1_property_x', 'test_Claude06_renderer_x',
    'test_fila14_preview_x', 'test_x_con_rol_fix_qa_a11y01', 'test_CA_15_aviso_x', 'test_check_cubre_el_criterio_2',
    'test_non_regression_list_of_intento_3', 'test_en_seco_propone_solo_el_intento_1', 'test_x_cierra_la_fase_6',
    'test_x_phase_2', 'test_x_fix_12', 'test_x_gap_ab12', 'test_t45b_x', 'test_f4fix2b_x',
    'test_diferencial12_si_bash_x', 'test_limite7_x', 'test_bad6_x', 'test_legit7_x', 'test_paridad6_x',
    'test_propiedad7_x', 'test_native_guard_failclosed7.py', 'test_native_guard_parity9.py', 'test_native_guard_scan8.py',
    'test_guardrail_differential7.py', 'test_knowledge_portability_review_fixes.py'])
def test_the_history_pattern_catches_review_and_audit_labels(name):
    assert HISTORY.search(name), name


@pytest.mark.parametrize('name', [
    'test_changelog_de_la_remediacion_recoge_x', 'test_x_queda_en_el_ledger_de_la_remediacion',
    'test_plugin_audit_remediation_x', 'test_regresion_de_las_tres_ramas_x', 'test_regresion_js_con_url_x',
    'test_quoted_links_regression_same_identity', 'test_knowledge_portability_regressions.py', 'test_x_regresiones',
    'test_x_followup', 'test_x_follow_up', 'test_followups.py', 'test_review1_x', 'test_x_revision_2',
    'test_ronda2_x', 'test_hallazgo3_x', 'test_findings_12_x'])
def test_the_history_pattern_catches_origin_families(name):
    assert HISTORY.search(name), name


@pytest.mark.parametrize('name', [
    'test_non_regression_secrets_stay_redacted', 'test_redact_corpus_de_no_regresion_y_coste_lineal.py',
    'test_audit_and_outcomes_tables_prevent_unmeasured_verdicts', 'test_child_finally_propagates_first_audit_failure',
    'test_marker_does_not_follow_an_existing_file_symlink', 'test_redirected_state_not_followed',
    'test_delegation_transmits_read_rules_and_returns_findings', 'test_el_hallazgo_se_reporta_con_su_linea',
    'test_review_controller', 'test_plan_review_open.py', 'test_la_revision_queda_en_el_ledger'])
def test_the_history_pattern_spares_origin_words_that_are_behaviour(name):
    assert not HISTORY.search(name), name


@pytest.mark.parametrize('name, history', [
    ('test_audit_briefs.py', True), ('test_audit_ledger.py', True), ('test_auditoria_de_hooks.py', True),
    ('test_audit.py', True), (_title_key('audit-console.test.mjs'), True),
    ('test_audit_log.py', False), ('test_audit_trail_is_appended.py', False), ('test_audit_hooks.py', False),
    ('test_capability_audit.py', False), ('test_audited_paths.py', False), ('test_auditor_role.py', False),
    (_title_key('audit-log.test.mjs'), False),
])
def test_an_audit_prefix_names_the_origin_of_a_file_unless_it_tests_an_audit_record(name, history):
    assert _is_history_file(name) is history, name


def test_a_test_function_may_say_audit_when_it_tests_an_audit(tmp_path):
    (tmp_path / 'tests').mkdir()
    (tmp_path / 'tests' / 'test_audit_trail.py').write_text(
        'def test_audit_and_outcomes_tables_prevent_unmeasured_verdicts():\n    pass\n', encoding='utf-8')
    (tmp_path / 'tests' / 'test_audit_console.py').write_text('def test_x():\n    pass\n', encoding='utf-8')
    assert _history_offenders(tmp_path) == ['tests/test_audit_console.py']


@pytest.mark.parametrize('title, history', [
    ('f4fix1 gap 6: a poll with a new message only inserts that message', True),
    ('T-40 fix1 gap 2: Activity renders a transition', True),
    ('gap I3-1: la post-condicion NO escribe', True),
    ('gap B: concurrent edits survive reinstall', True),
    ('F3 installer parses an explicit consumer model config', True),
    ('Windows (fix18, gap 3): el barrido con la raiz MUERTA', True),
    ('process-tree-fix24.test.mjs', True),
    ('R1 unverified manifest cannot delete external files', True),
    ('B6 canonical system alias ${alias} remains usable', True),
    ('Codex command adapters: B22-2 direct legacy uninstall', True),
    ('el panel viaja con sus assets y Chart.js vendorizado (D-A1)', True),
    ('Claude-05 Jira JQL keeps label as one quoted literal: ', True),
    ('E2E-01 — la home responde y muestra el título', False),
    ('A11Y-01 — {{página o flujo}}', False),
    ('the page keeps one H1 and the A11Y labels', False),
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


def test_a_subtest_and_a_suite_are_titles_and_a_regexp_test_is_not():
    source = ("test('parent', async (t) => {\n"
              "  await t.test('child one', () => {})\n"
              "  await t.test(scope, () => {})\n"
              "  if (/^x$/i.test('regex literal')) {}\n"
              "  if (RE.test('constant regex')) {}\n"
              "  assert.ok(re.test(value) && other.test('not a context'))\n"
              "})\n"
              "suite('a suite', () => { it('in suite', {skip}, async t2 => { await t2.test('grandchild') }) })\n"
              "describe('group', function (ctx) { ctx.test(`ctx child`) })\n")
    assert _node_titles(source) == ['parent', 'child one', 'a suite', 'in suite', 'grandchild', 'group', 'ctx child']


def test_a_subtest_title_with_history_is_an_offender_and_a_regexp_test_is_not(tmp_path):
    (tmp_path / 'tests').mkdir()
    (tmp_path / 'tests' / 'x.test.mjs').write_text(
        "test('parent', async (t) => { await t.test('fix3 child', () => {}); /r1/.test('R1 literal') })\n"
        "suite('B6 suite', () => {})\n", encoding='utf-8')
    assert _history_offenders(tmp_path) == ['tests/x.test.mjs::fix3 child', 'tests/x.test.mjs::B6 suite']


def test_a_path_citation_must_name_a_test_of_that_file():
    text = (ROOT / 'docs/agents/CONTRACTS.md').read_text(encoding='utf-8')
    real = 'tests/test_knowledge_services.py::test_el_contrato_de_adaptador_documenta_consultar'
    assert real in text
    index = _test_index()
    assert _unresolved_scoped_citations(text, index) == []
    moved = 'tests/test_knowledge_router.py::test_el_contrato_de_adaptador_documenta_consultar'
    assert _unresolved_scoped_citations(text.replace(real, moved), index) == [moved]
    index = {'tests/test_a.py': ({'test_x'}, {'test_x', 'test_a', 'test_a.py'}),
             'tests/test_b.py': ({'test_y'}, {'test_y', 'test_b', 'test_b.py'})}
    assert _unresolved_scoped_citations('`tests/test_a.py::test_x[case-1]`', index) == []
    assert _unresolved_scoped_citations('`tests/test_a.py::test_y`', index) == ['tests/test_a.py::test_y']
    assert _unresolved_scoped_citations('`tests/test_z.py::test_x`', index) == ['tests/test_z.py::test_x']


def test_every_k_word_must_select_a_test_of_the_files_the_command_collects():
    text = (ROOT / 'docs/agents/CONTRACTS.md').read_text(encoding='utf-8')
    index = _test_index()
    for real, dead in (('-k fase_lente_a`', '-k fase_lente_inexistente`'), ('-k knowledge`', '-k sin_tal_conducta`'),
                       ('-k panel_json`', '-k panel_yaml`')):
        assert real in text, real
        assert _unresolved_scoped_citations(text.replace(real, dead), index) == [dead[:-1]], dead
    index = {'tests/test_a.py': ({'test_router_x'}, {'test_router_x', 'TestGroup', 'test_a', 'test_a.py'}),
             'tests/test_b.py': ({'test_only_in_b'}, {'test_only_in_b', 'test_b', 'test_b.py'}),
             'skills/s/test_c.py': ({'test_c_x'}, {'test_c_x', 'test_c', 'test_c.py'})}
    assert _unresolved_scoped_citations('`pytest -k "ROUTER and not group or test_a" tests/test_a.py`', index) == []
    assert _unresolved_scoped_citations('`pytest -k only_in_b tests/test_a.py`', index) == ['-k only_in_b']
    assert _unresolved_scoped_citations('`pytest -k only_in_b tests/`', index) == []
    assert _unresolved_scoped_citations('`pytest -k c_x tests/`', index) == ['-k c_x']
    assert _unresolved_scoped_citations('`pytest -k c_x`', index) == []
