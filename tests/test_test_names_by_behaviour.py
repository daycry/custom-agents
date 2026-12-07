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
# T-45 tanda A1: guardarrail, doctor y roadmap-sync (mapa en el mismo `renombrado.md`)
RENAMED_FILES_A1 = [
    'agent-kits/shared/test_guardrail_case_de_forma_simple_y_ansi_c.py',
    'agent-kits/shared/test_guardrail_case_dentro_de_sustituciones.py',
    'agent-kits/shared/test_guardrail_control_c_no_ascii.py',
    'agent-kits/shared/test_guardrail_delimitacion_ansi_c_y_coste_lineal.py',
    'agent-kits/shared/test_guardrail_envoltorios_xargs_y_salida_de_rama.py',
    'agent-kits/shared/test_guardrail_git_en_cualquier_posicion.py',
    'agent-kits/shared/test_guardrail_git_en_cualquier_posicion_corpus.py',
    'agent-kits/shared/test_guardrail_lectura_opaca_deniega_siempre.py',
    'agent-kits/shared/test_guardrail_lectura_opaca_deniega_siempre_corpus.py',
    'agent-kits/shared/test_guardrail_lista_blanca_de_opciones.py',
    'agent-kits/shared/test_guardrail_lista_blanca_de_subcomandos.py',
    'agent-kits/shared/test_guardrail_rama_sin_ambiguedad_de_ruta.py',
    'agent-kits/shared/test_guardrail_rama_sin_ambiguedad_de_ruta_corpus.py',
    'agent-kits/shared/test_guardrail_reanclaje_y_rama_por_lista_blanca.py',
    'agent-kits/shared/test_guardrail_reanclaje_y_rama_por_lista_blanca_corpus.py',
    'agent-kits/shared/test_guardrail_sustitucion_de_proceso_y_env_s_no_troceable.py',
    'agent-kits/shared/test_guardrail_tabla_de_envoltorios_y_punto_fijo.py',
    'agent-kits/shared/test_guardrail_tabla_de_envoltorios_y_punto_fijo_corpus.py',
    'agent-kits/shared/test_guardrail_xargs_por_stdin_y_env_s_con_comillas.py',
]
# T-45 tanda A2: el resto de `agent-kits/` (journal, ledger, medidor, brief, conocimiento; mapa en `renombrado.md`)
RENAMED_FILES_A2 = [
    'agent-kits/shared/test_journal_presupuesto_por_proceso_de_la_captura.py',
    'agent-kits/shared/test_journal_plazo_desde_el_arranque_del_proceso.py',
    'agent-kits/shared/test_journal_espera_minima_desde_la_primera_espera_real.py',
]
CLEAN_A2 = ['agent-kits/knowledge-curator/test_curator_gate.py'] + [f'agent-kits/shared/{name}.py' for name in (
    'test_git_verification', 'test_journal', 'test_knowledge_index_canonico', 'test_knowledge_schema',
    'test_ledger_archive', 'test_ledger_write_transitions', 'test_local_read', 'test_local_state', 'test_model_tier',
    'test_plan_review_feedback', 'test_plan_review_feedback_cleanup', 'test_plan_review_feedback_contract',
    'test_progress_report', 'test_redact', 'test_scope_check', 'test_skill_index', 'test_task_brief',
    'test_usage_meter', 'test_usage_meter_runtimes', 'test_usage_meter_task_states', 'test_work_resume')]
# T-45 tanda B: `skills/` y los tests de panel, actividad, statusline y hooks (mapa en `renombrado.md`)
RENAMED_FILES_B = [f'tests/{name}.py' for name in (
    'test_panel_limpieza_de_la_exportacion_y_recorte_anonimizado',
    'test_panel_api_servida_sin_datos_personales_y_rutas_cerradas',
    'test_panel_saneado_servido_por_lista_blanca',
    'test_panel_contrato_del_saneado_y_topes_tras_anonimizar',
    'test_panel_memoria_saneado_cupos_y_cache',
    'test_agent_activity_linea_cortada_sello_y_vista',
    'test_agent_activity_prefijo_real_pliegues_y_firma_bajo_cerrojo',
    'test_statusline_scan_lineal_bajo_el_tope')]
CLEAN_B = [
    'skills/adversarial-review/scripts/test_review_lens_select.py',
    'skills/code-health/scripts/test_code_health.py',
    'skills/jira-sync/scripts/test_jira_flow.py',
    'skills/knowledge-services/scripts/test_knowledge_sync.py',
] + [f'tests/{name}.py' for name in (
    'test_panel_large_roadmaps', 'test_panel_memoria_ui', 'test_panel_console_perf', 'test_panel_inicio_ui',
    'test_panel_server', 'test_plugin_panel', 'test_panel_data', 'test_panel_pages', 'test_agent_activity_tail',
    'test_audit_console', 'test_control_center_http', 'test_statusline_cache', 'test_session_context',
    'test_hook_processes', 'test_hooks_shell', 'test_hooks_config')]
# T-45 tanda C: el resto de `tests/` (conocimiento, ledger, roadmap, interop, guardarrail y docs; mapa en `renombrado.md`)
RENAMED_FILES_C = [f'tests/{name}.py' for name in (
    'test_gate_de_cobertura_en_el_brief_y_commit_por_lista_blanca',
    'test_docs_alignment_with_code_and_shipped_paths',
    'test_plazos_de_pared_inyectados',
    'test_local_state_one_posix_lock_type',
    'test_review_phase_view_prose_contracts',
    'test_redact_corpus_de_no_regresion_y_coste_lineal',
    'test_roadmap_dueno_unico_del_indice_y_cierre_del_ledger',
    'test_roadmap_la_prosa_y_el_panel_dicen_lo_que_hace_la_herramienta')]
CLEAN_C = [f'tests/{name}.py' for name in (
    'test_copias_declaradas', 'test_dashboard_estado', 'test_dev_cycle_split', 'test_doctrina_viaja',
    'test_export_interop', 'test_handbook_integrity', 'test_integration_decoupling', 'test_knowledge_find',
    'test_knowledge_router', 'test_knowledge_services', 'test_ledger_lint', 'test_ledger_post',
    'test_ledger_single_parser', 'test_ledger_write', 'test_lite_profile', 'test_model_runtime_projection',
    'test_native_guardrail_dispatch', 'test_project_extensions_skill', 'test_project_pieces', 'test_qa_gate',
    'test_quick_path_gates', 'test_recipe_once', 'test_release', 'test_retired_backends_absent',
    'test_review_cycle_owner', 'test_sync_write_gate', 'test_training_data_services', 'test_worklog')]
FULLY_CLEAN = RENAMED_FILES + ['tests/test_hook_network_egress.py'] + [
    'agent-kits/shared/test_roadmap_sync.py',
    'agent-kits/shared/test_doctor.py',
    'agent-kits/shared/test_guardrail_check.py',
] + RENAMED_FILES_A1 + RENAMED_FILES_A2 + CLEAN_A2 + RENAMED_FILES_B + CLEAN_B + RENAMED_FILES_C + CLEAN_C

# citas de CONTRACTS que siguen con nombre histórico porque su puerta las elige por nombre: ninguna desde
# plugin-audit-2 T-32 (la familia `-k t10` era la de la arista E24, retirada con la captura de casos en vivo)
PENDING_IN_CONTRACTS = set()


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
    assert '`test_a_gold_entry_with_a_stale_hash_leaves_the_case_pending`' in text
    defined = _defined_tests()
    mutated = text.replace('test_a_gold_entry_with_a_stale_hash_leaves_the_case_pending', 'test_gold_que_ya_no_existe')
    assert _unresolved_citations(mutated, defined) == ['test_gold_que_ya_no_existe']
    assert _unresolved_citations('`tests/test_x.py::test_tampoco_existe`', defined) == ['test_tampoco_existe']


def test_every_non_test_citation_is_cited_and_lives_where_it_says():
    text = (ROOT / 'docs/agents/CONTRACTS.md').read_text(encoding='utf-8')
    for name, (rel, reason) in NOT_TESTS_CITED.items():
        assert reason and f'`{name}`' in text, name
        assert name in (ROOT / rel).read_text(encoding='utf-8'), (name, rel)
        assert name not in _defined_tests(), name
