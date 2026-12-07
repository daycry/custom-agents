# T-30 — Mapa del renombrado de tests por conducta

Fecha: 2026-12-04 · Rama `feat/plugin-audit-2` · base `e47710f`. Renombrado puro: en cada test cambia solo el nombre (y el del fichero); las aserciones, los docstrings y los cuerpos no se tocan. Excepciones necesarias por referencia (no por conducta): la llamada de un test a otro por nombre (`test_the_published_figures_match_context_footprint_on_head()`), dos comentarios que citaban la ruta antigua de un fichero y el comentario de `tests/test_hook_network_egress.py` que nombra su test de la tabla del launcher.

## Alcance medido

- Antes: `python -m pytest --collect-only -q tests agent-kits/shared skills` → 15.491 nodos, 5.717 funciones; 952 funciones llevan `f4fix`/`fixN`/`gapN` en el nombre (1.245 con el patrón amplio de `tests/test_test_names_by_behaviour.py`, que suma `tNN`, `tNNfixN`, `faseN`, `phaseN`, `intentoN`).
- Pasa de ~300 funciones: según la nota de la tanda, se renombran los 8 ficheros `tests/test_f4fix*.py` (ficheros y funciones), lo que cita `docs/agents/CONTRACTS.md` y las funciones con nombre histórico de `tests/test_hook_network_egress.py`.
- Hecho: 8 ficheros y 75 funciones (49 de los ficheros `test_f4fix*`, 23 de `test_hook_network_egress.py`, 3 citadas por CONTRACTS), que son 145 nodos de pytest. El fix1 suma 2 de `tests/test_hook_network_egress.py` (`mutante_h6`/`h7`, que el patrón ampliado caza): 77 funciones.
- Después: 15.495 nodos (los mismos 15.491 con el mapa aplicado, sin ninguno perdido, más los 4 de la puerta nueva `tests/test_test_names_by_behaviour.py`).

## Pendiente (contado, no renombrado)

- **1.170 funciones** en **79 ficheros** siguen con nombre histórico según el patrón de la puerta (las 10 suites con más: `skills/training-data-services/scripts/test_case_recorder.py` 248, `skills/training-data-services/scripts/test_dataset_assembler.py` 140, `agent-kits/shared/test_roadmap_sync.py` 59, `agent-kits/shared/test_doctor.py` 57, `skills/training-data-services/scripts/test_dedup.py` 55, `skills/training-data-services/scripts/test_case_schema.py` 45, `agent-kits/shared/test_guardrail_check.py` 39, `agent-kits/shared/test_ledger_write_transitions.py` 34, `agent-kits/shared/test_knowledge_index_canonico.py` 33, `skills/code-health/scripts/test_code_health.py` 26).
- **38 ficheros** con nombre histórico (`agent-kits/shared/test_guardrail_fix7..25.py` y sus `_corpus`, `test_journal_fix14..16.py`, `tests/test_panel_fix1..4.py`, `tests/test_t42_fix*_roadmap*.py`, `tests/test_b2_fix1.py`, `tests/test_phase3_review_contract.py`, entre otros).
- **75 títulos** de tests Node (`tests/*.mjs`) con `fN fix`, `gap N` o `T-NN` en el título (p. ej. `tests/console-live.test.mjs`, `tests/opencode-plugin.test.mjs`).
- **Recorte decidido por el orquestador, no por el plan:** el plan pedía todas las funciones; la nota de la tanda C4 limitó el alcance a 75 funciones al pasar de ~300, y el usuario lo aceptó el 2026-12-04 moviendo el resto a **T-45** (alta en el ledger).
- **Invariantes de prosa al linter (segunda mitad de la Descripción de T-30), no hecho:** T-30 no midió ni movió los ficheros que fijan prosa (el plan dice 125); pasa entero a **T-45**.
- **Recuento con el patrón ampliado en el fix1** (caza también `f4`, `t9`/`t100`, `gap_3`, `h45`, `ca22`, `p5`, `e4a`): **1.358 funciones** en **92 ficheros** (con el patrón anterior, 1.170 en 79); ficheros con nombre histórico, los mismos 38.
- Fila E24 de `docs/agents/CONTRACTS.md`: sus seis tests (`test_t10_*`, `test_t10fix2_*`) no se renombran sueltos porque la puerta los elige por nombre (`-k t10`) junto a su familia; renombrarlos exige cambiar el selector con toda la familia. La puerta nueva los fija como única excepción permitida.

## Ficheros

| Antes | Después |
|---|---|
| `tests/test_f4fix1_kit.py` | `tests/test_kit_line_injection.py` |
| `tests/test_f4fix1_misc.py` | `tests/test_red_line_replay_and_doc_notes.py` |
| `tests/test_f4fix2_journal.py` | `tests/test_journal_initiative_at_capture.py` |
| `tests/test_f4fix2_kit.py` | `tests/test_kit_line_precedence_and_roles.py` |
| `tests/test_f4fix2_misc.py` | `tests/test_outbox_red_line_and_published_figures.py` |
| `tests/test_f4fix3_journal.py` | `tests/test_journal_single_current_initiative_rule.py` |
| `tests/test_f4fix3_kit.py` | `tests/test_kit_token_neutralised_in_consumer_text.py` |
| `tests/test_f4fix3_misc.py` | `tests/test_red_evidence_and_recipe_docs.py` |

## Funciones

| Fichero (después) | Antes | Después |
|---|---|---|
| `tests/test_kit_line_injection.py` | `test_f4fix1_1_the_hook_line_is_inert_in_bash` | `test_the_hook_line_is_inert_in_bash` |
| `tests/test_kit_line_injection.py` | `test_f4fix1_1_the_brief_line_is_inert_in_bash` | `test_the_brief_line_is_inert_in_bash` |
| `tests/test_kit_line_injection.py` | `test_f4fix1_1_a_path_with_control_characters_emits_no_line` | `test_a_path_with_control_characters_emits_no_line` |
| `tests/test_kit_line_injection.py` | `test_f4fix1_1_compose_with_a_hostile_directory_name` | `test_compose_with_a_hostile_directory_name` |
| `tests/test_kit_line_injection.py` | `test_f4fix1_7_the_generated_line_says_it_is_the_only_valid_one` | `test_the_generated_line_says_it_is_the_only_valid_one` |
| `tests/test_kit_line_injection.py` | `test_f4fix1_17_the_kit_line_is_emitted_even_with_an_empty_block` | `test_the_kit_line_is_emitted_even_with_an_empty_block` |
| `tests/test_kit_line_injection.py` | `test_f4fix1_2_the_agent_recipe_respects_an_injected_kit` | `test_the_agent_recipe_respects_an_injected_kit` |
| `tests/test_kit_line_injection.py` | `test_f4fix1_2_without_an_injected_kit_the_recipe_still_finds_one` | `test_without_an_injected_kit_the_recipe_still_finds_one` |
| `tests/test_kit_line_injection.py` | `test_f4fix1_2_the_orchestrators_pass_the_kit_line_in_every_dispatch` | `test_the_orchestrators_pass_the_kit_line_in_every_dispatch` |
| `tests/test_kit_line_injection.py` | `test_f4fix1_2_dev_cycle_names_every_dispatched_role` | `test_dev_cycle_names_every_dispatched_role` |
| `tests/test_kit_line_injection.py` | `test_f4fix1_2_evaluator_and_fast_path_budgets_hold` | `test_evaluator_and_fast_path_budgets_hold` |
| `tests/test_kit_line_injection.py` | `test_f4fix1_12_the_brief_declares_no_integrations_when_there_are_none` | `test_the_brief_declares_no_integrations_when_there_are_none` |
| `tests/test_red_line_replay_and_doc_notes.py` | `test_f4fix1_8_the_red_line_is_recognised_in_its_real_shapes` | `test_the_red_line_is_recognised_in_its_real_shapes` |
| `tests/test_red_line_replay_and_doc_notes.py` | `test_f4fix1_9_a_late_replay_from_the_queue_does_not_claim_the_current_initiative` | `test_a_late_replay_from_the_queue_does_not_claim_the_current_initiative` |
| `tests/test_red_line_replay_and_doc_notes.py` | `test_f4fix1_4_the_doctor_notes_travel_with_every_runtime` | `test_the_doctor_notes_travel_with_every_runtime` |
| `tests/test_red_line_replay_and_doc_notes.py` | `test_f4fix1_15_the_declared_growth_is_not_one_long_nested_sentence` | `test_the_declared_growth_is_not_one_long_nested_sentence` |
| `tests/test_red_line_replay_and_doc_notes.py` | `test_f4fix1_16_the_cache_is_not_attributed_to_codex` | `test_the_cache_is_not_attributed_to_codex` |
| `tests/test_red_line_replay_and_doc_notes.py` | `test_f4fix1_13_the_quick_path_margin_deviation_is_recorded` | `test_the_quick_path_margin_deviation_is_recorded` |
| `tests/test_journal_initiative_at_capture.py` | `test_f4fix2_2_an_old_envelope_without_initiative_uses_the_longer_threshold` | `test_an_old_envelope_without_initiative_uses_the_longer_threshold` |
| `tests/test_journal_initiative_at_capture.py` | `test_f4fix2_2_the_startup_block_says_when_it_omits_history` | `test_the_startup_block_says_when_it_omits_history` |
| `tests/test_kit_line_precedence_and_roles.py` | `test_f4fix2_1_plugin_root_wins_over_a_present_sharedkit` | `test_plugin_root_wins_over_a_present_sharedkit` |
| `tests/test_kit_line_precedence_and_roles.py` | `test_f4fix2_1_the_shared_recipe_has_the_same_precedence` | `test_the_shared_recipe_has_the_same_precedence` |
| `tests/test_kit_line_precedence_and_roles.py` | `test_f4fix2_1_the_brief_keeps_one_valid_kit_line_when_the_ledger_forges_one` | `test_the_brief_keeps_one_valid_kit_line_when_the_ledger_forges_one` |
| `tests/test_kit_line_precedence_and_roles.py` | `test_f4fix2_1_the_session_block_neutralises_a_forged_line_from_consumer_text` | `test_the_session_block_neutralises_a_forged_line_from_consumer_text` |
| `tests/test_kit_line_precedence_and_roles.py` | `test_f4fix2_4_the_kit_line_instruction_names_every_role_the_command_dispatches` | `test_the_kit_line_instruction_names_every_role_the_command_dispatches` |
| `tests/test_kit_line_precedence_and_roles.py` | `test_f4fix2_4_the_classic_implementer_without_a_brief_gets_the_kit_line` | `test_the_classic_implementer_without_a_brief_gets_the_kit_line` |
| `tests/test_kit_line_precedence_and_roles.py` | `test_f4fix2_4_budgets_hold` | `test_budgets_hold` |
| `tests/test_outbox_red_line_and_published_figures.py` | `test_f4fix2_6_the_outbox_is_drained_oldest_first` | `test_the_outbox_is_drained_oldest_first` |
| `tests/test_outbox_red_line_and_published_figures.py` | `test_f4fix2_10_the_red_line_accepts_several_words_before_the_parenthesis` | `test_the_red_line_accepts_several_words_before_the_parenthesis` |
| `tests/test_outbox_red_line_and_published_figures.py` | `test_f4fix2_11_conventions_document_the_quoted_line_the_only_valid_one_and_the_precedence` | `test_conventions_document_the_quoted_line_the_only_valid_one_and_the_precedence` |
| `tests/test_outbox_red_line_and_published_figures.py` | `test_f4fix2_13_the_english_doctor_mirror_names_where_the_command_points` | `test_the_english_doctor_mirror_names_where_the_command_points` |
| `tests/test_outbox_red_line_and_published_figures.py` | `test_f4fix2_5_the_published_figures_match_context_footprint_on_head` | `test_the_published_figures_match_context_footprint_on_head` |
| `tests/test_outbox_red_line_and_published_figures.py` | `test_f4fix2_5_does_not_read_the_closed_dated_record` | `test_does_not_read_the_closed_dated_record` |
| `tests/test_outbox_red_line_and_published_figures.py` | `test_f4fix2_14_perf_md_links_to_tokens_md_and_it_exists` | `test_perf_md_links_to_tokens_md_and_it_exists` |
| `tests/test_journal_single_current_initiative_rule.py` | `test_f4fix3_2_capture_reads_no_ledger_and_scans_no_roadmap` | `test_capture_reads_no_ledger_and_scans_no_roadmap` |
| `tests/test_journal_single_current_initiative_rule.py` | `test_f4fix3_2_without_a_marker_the_single_rule_decides_at_0_2_and_14_hours` | `test_without_a_marker_the_single_rule_decides_at_0_2_and_14_hours` |
| `tests/test_journal_single_current_initiative_rule.py` | `test_f4fix3_2_an_open_marker_is_the_initiative_even_if_the_work_moves_before_the_replay` | `test_an_open_marker_is_the_initiative_even_if_the_work_moves_before_the_replay` |
| `tests/test_journal_single_current_initiative_rule.py` | `test_f4fix3_2_a_folder_with_accent_or_space_goes_to_the_single_rule_not_to_dead_letter` | `test_a_folder_with_accent_or_space_goes_to_the_single_rule_not_to_dead_letter` |
| `tests/test_journal_single_current_initiative_rule.py` | `test_f4fix3_2_an_old_envelope_with_an_invalid_slug_is_not_dead_lettered` | `test_an_old_envelope_with_an_invalid_slug_is_not_dead_lettered` |
| `tests/test_journal_single_current_initiative_rule.py` | `test_f4fix3_2_capture_does_no_per_initiative_work_with_one_or_five_hundred_initiatives` | `test_capture_does_no_per_initiative_work_with_one_or_five_hundred_initiatives` |
| `tests/test_kit_token_neutralised_in_consumer_text.py` | `test_f4fix3_1_the_brief_keeps_one_executable_assignment_whatever_the_variant` | `test_the_brief_keeps_one_executable_assignment_whatever_the_variant` |
| `tests/test_kit_token_neutralised_in_consumer_text.py` | `test_f4fix3_1_the_session_block_neutralises_every_variant` | `test_the_session_block_neutralises_every_variant` |
| `tests/test_kit_token_neutralised_in_consumer_text.py` | `test_f4fix3_1_the_session_block_keeps_exactly_the_hook_line` | `test_the_session_block_keeps_exactly_the_hook_line` |
| `tests/test_kit_token_neutralised_in_consumer_text.py` | `test_f4fix3_10_a_relative_sharedkit_with_the_marker_is_not_accepted` | `test_a_relative_sharedkit_with_the_marker_is_not_accepted` |
| `tests/test_kit_token_neutralised_in_consumer_text.py` | `test_f4fix3_10_evaluator_still_fits_ca22` | `test_evaluator_still_fits_its_byte_budget` |
| `tests/test_kit_token_neutralised_in_consumer_text.py` | `test_f4fix3_5_the_drain_source_runs_only_the_replay` | `test_the_drain_source_runs_only_the_replay` |
| `tests/test_red_evidence_and_recipe_docs.py` | `test_f4fix3_6_prose_that_denies_the_red_is_not_evidence` | `test_prose_that_denies_the_red_is_not_evidence` |
| `tests/test_red_evidence_and_recipe_docs.py` | `test_f4fix3_8_token_efficiency_describes_the_recipe_as_it_is` | `test_token_efficiency_describes_the_recipe_as_it_is` |
| `tests/test_red_evidence_and_recipe_docs.py` | `test_f4fix3_9_archivos_name_the_files_the_fix_cycles_touched` | `test_archivos_name_the_files_the_fix_cycles_touched` |
| `tests/test_hook_network_egress.py` | `test_f4fix2_mutante_e4a_subprocess_run_con_curl_en_lista_no_pasa_la_puerta` | `test_subprocess_run_con_curl_en_lista_no_pasa_la_puerta` |
| `tests/test_hook_network_egress.py` | `test_f4fix2_mutante_e4b_popen_con_wget_en_tupla_no_pasa_la_puerta` | `test_popen_con_wget_en_tupla_no_pasa_la_puerta` |
| `tests/test_hook_network_egress.py` | `test_f4fix2_una_cadena_de_shell_pasada_a_subprocess_se_tokeniza` | `test_una_cadena_de_shell_pasada_a_subprocess_se_tokeniza` |
| `tests/test_hook_network_egress.py` | `test_f4fix2_el_cli_claude_p_desde_un_script_alcanzable_no_pasa_la_puerta` | `test_el_cli_claude_p_desde_un_script_alcanzable_no_pasa_la_puerta` |
| `tests/test_hook_network_egress.py` | `test_f4fix2_el_egress_del_journal_es_una_excepcion_nominal_y_condicionada` | `test_el_egress_del_journal_es_una_excepcion_nominal_y_condicionada` |
| `tests/test_hook_network_egress.py` | `test_f4fix2_mutante_journal_sin_la_condicion_sesion_resumen_rompe_la_excepcion` | `test_journal_sin_la_condicion_sesion_resumen_rompe_la_excepcion` |
| `tests/test_hook_network_egress.py` | `test_f4fix2_una_copia_del_journal_sin_guardia_pierde_la_excepcion` | `test_una_copia_del_journal_sin_guardia_pierde_la_excepcion` |
| `tests/test_hook_network_egress.py` | `test_f4fix2_mutante_e7_import_dinamico_de_socket_no_pasa_la_puerta` | `test_import_dinamico_de_socket_no_pasa_la_puerta` |
| `tests/test_hook_network_egress.py` | `test_f4fix2_import_module_literal_de_un_modulo_inocuo_no_es_ofensor` | `test_import_module_literal_de_un_modulo_inocuo_no_es_ofensor` |
| `tests/test_hook_network_egress.py` | `test_f4fix2_mutante_e8_un_hook_que_lanza_javascript_no_pasa_la_puerta` | `test_un_hook_que_lanza_javascript_no_pasa_la_puerta` |
| `tests/test_hook_network_egress.py` | `test_f4fix2_mutante_e8_un_script_alcanzable_que_cita_javascript_no_pasa` | `test_un_script_alcanzable_que_cita_javascript_no_pasa` |
| `tests/test_hook_network_egress.py` | `test_f4fix2_mutante_p5_una_cita_a_ruta_inexistente_no_resuelve_por_nombre` | `test_una_cita_a_ruta_inexistente_no_resuelve_por_nombre` |
| `tests/test_hook_network_egress.py` | `test_f4fix2_las_citas_por_nombre_del_repo_estan_declaradas_una_a_una` | `test_las_citas_por_nombre_del_repo_estan_declaradas_una_a_una` |
| `tests/test_hook_network_egress.py` | `test_f4fix2_probe_p2_un_comentario_final_no_es_un_binario_de_red` | `test_un_comentario_final_no_es_un_binario_de_red` |
| `tests/test_hook_network_egress.py` | `test_f4fix2_contraprueba_p1_quitar_comentarios_no_esconde_codigo` | `test_quitar_comentarios_no_esconde_codigo` |
| `tests/test_hook_network_egress.py` | `test_f4fix3_un_comentario_en_la_primera_linea_no_tapa_las_siguientes` | `test_un_comentario_en_la_primera_linea_no_tapa_las_siguientes` |
| `tests/test_hook_network_egress.py` | `test_f4fix3_subprocess_con_comentario_en_la_primera_linea_sigue_detectado` | `test_subprocess_con_comentario_en_la_primera_linea_sigue_detectado` |
| `tests/test_hook_network_egress.py` | `test_f4fix3_ningun_hook_fuerza_ia_on_tampoco_con_continuacion` | `test_ningun_hook_fuerza_ia_on_tampoco_con_continuacion` |
| `agent-kits/shared/test_capabilities.py` | `test_f1fix1_gap02_training_root_en_docs_knowledge_absoluto_o_capitalizado_es_error` | `test_training_root_en_docs_knowledge_absoluto_o_capitalizado_es_error` |
| `skills/training-data-services/scripts/test_propose_from_case.py` | `test_t09_puente_taxonomia_sin_knowledge_schema_exit_2` | `test_puente_taxonomia_sin_knowledge_schema_exit_2` |
| `skills/training-data-services/scripts/test_propose_from_case.py` | `test_t09_puente_taxonomia_ilegible_exit_2` | `test_puente_taxonomia_ilegible_exit_2` |
| `tests/test_hook_network_egress.py` | `test_t25_identidades_del_launcher_son_las_del_launcher` | `test_identidades_del_launcher_son_las_del_launcher` |
| `tests/test_hook_network_egress.py` | `test_t10_combined_hook_dependencies_are_scanned_for_egress` | `test_combined_hook_dependencies_are_scanned_for_egress` |
| `tests/test_hook_network_egress.py` | `test_t10_unreviewed_combined_loader_change_fails_closed` | `test_unreviewed_combined_loader_change_fails_closed` |
| `tests/test_hook_network_egress.py` | `test_t12_context_dependencies_are_scanned_for_egress` | `test_context_dependencies_are_scanned_for_egress` |
| `tests/test_hook_network_egress.py` | `test_t12_unreviewed_context_loader_change_fails_closed` | `test_unreviewed_context_loader_change_fails_closed` |
| `tests/test_hook_network_egress.py` | `test_mutante_h6_un_hook_que_pasa_intent_inline_no_pasa_la_puerta` | `test_un_hook_que_pasa_intent_inline_no_pasa_la_puerta` (fix1) |
| `tests/test_hook_network_egress.py` | `test_mutante_h7_un_hook_que_hace_curl_al_imds_no_pasa_la_puerta` | `test_un_hook_que_hace_curl_al_imds_no_pasa_la_puerta` (fix1) |

## Citas de CONTRACTS (fix1)

- La puerta comprueba ya toda cita `test_…` y `fichero.py::test_…`, tenga o no nombre histórico. Destapó una rota: E18 citaba `tests/test_knowledge_router.py::test_el_nucleo_no_nombra_ningun_backend_concreto`, retirado en T-41; ahora cita su sustituto `tests/test_retired_backends_absent.py::test_ningun_fichero_vivo_nombra_los_backends_retirados`.
- Lista blanca explícita (`NOT_TESTS_CITED`): `test_plan_na`, clave del `--json` de `agent-kits/qa/coverage-check.py` (fila E1), no un test; la puerta exige que siga en ese fichero y en CONTRACTS.

## T-45 tanda A1

Fecha: 2026-12-07 · Rama `feat/plugin-audit-2` · base de la tanda `bbe11cf` (commit RED). Renombrado puro de 190 funciones y 19 ficheros: `agent-kits/shared/test_roadmap_sync.py` (59), `agent-kits/shared/test_doctor.py` (58), `agent-kits/shared/test_guardrail_check.py` (39) y los ficheros `test_guardrail_fix7..25.py` con sus `_corpus` (34 funciones en fix7, fix8, fix9 y fix25). Nodos de pytest de la tanda: 3.728 antes y 3.728 después.

Commits: RED `bbe11cf` (la puerta `FULLY_CLEAN` crece con los 22 ficheros de la tanda), GREEN `0b3e08c`. `rename_only.py 0b3e08c~1 0b3e08c` → exit 1: 13 ficheros de test puros y 10 con cambio no puro, que son exactamente las excepciones de abajo (8 ficheros de guardarrail por sus `import`, `test_roadmap_sync.py` por un docstring y `tests/test_t42_fix2_roadmap.py` por una cadena). Comprobación complementaria: aplicar SOLO este mapa (funciones, módulos y la cita de `test_t42_fix2_roadmap.py`) al fuente de la base da los 24 `.py` del commit (los 23 de test y `guardrail-check.py`) byte a byte (exit 0).

Excepciones necesarias por referencia (no por conducta), que `rename_only.py` marca como cambio no puro:

- los `import`/`from ... import` entre ficheros de guardarrail (el módulo `test_guardrail_fixN` pasa a su nombre nuevo, también los dos imports dentro de funciones);
- el docstring de `test_tope_de_carpetas_y_plazo` en `agent-kits/shared/test_roadmap_sync.py`, que nombra `test_plazo_sin_reloj`;
- `tests/test_t42_fix2_roadmap.py`, que comprueba que existe `def test_check_cubre_los_tipos_del_criterio_2` en `agent-kits/shared/test_roadmap_sync.py`;
- fuera de los tests (comentarios y doc, sin AST): el comentario de `agent-kits/shared/guardrail-check.py` y el de `test_guardrail_case_de_forma_simple_y_ansi_c.py` que citan una ruta, y las tres citas de ruta de `docs/agents/implementer.md`.

Sin tocar, a propósito: los nombres internos de `spec_from_file_location("guardrail_check_fixN", ...)` (literal de cuerpo, no un nombre de test ni de fichero) y la prosa de historia de los docstrings y de `docs/agents/implementer.md`. Los selectores `-k knowledge` y `-k panel_json` de CONTRACTS sobre `test_doctor.py` siguen eligiendo los mismos tests.

### Ficheros

| Antes | Después |
|---|---|
| `agent-kits/shared/test_guardrail_fix7.py` | `agent-kits/shared/test_guardrail_envoltorios_xargs_y_salida_de_rama.py` |
| `agent-kits/shared/test_guardrail_fix8.py` | `agent-kits/shared/test_guardrail_xargs_por_stdin_y_env_s_con_comillas.py` |
| `agent-kits/shared/test_guardrail_fix9.py` | `agent-kits/shared/test_guardrail_sustitucion_de_proceso_y_env_s_no_troceable.py` |
| `agent-kits/shared/test_guardrail_fix10.py` | `agent-kits/shared/test_guardrail_case_dentro_de_sustituciones.py` |
| `agent-kits/shared/test_guardrail_fix11.py` | `agent-kits/shared/test_guardrail_case_de_forma_simple_y_ansi_c.py` |
| `agent-kits/shared/test_guardrail_fix12.py` | `agent-kits/shared/test_guardrail_delimitacion_ansi_c_y_coste_lineal.py` |
| `agent-kits/shared/test_guardrail_fix13.py` | `agent-kits/shared/test_guardrail_control_c_no_ascii.py` |
| `agent-kits/shared/test_guardrail_fix14.py` | `agent-kits/shared/test_guardrail_lectura_opaca_deniega_siempre.py` |
| `agent-kits/shared/test_guardrail_fix14_corpus.py` | `agent-kits/shared/test_guardrail_lectura_opaca_deniega_siempre_corpus.py` |
| `agent-kits/shared/test_guardrail_fix15.py` | `agent-kits/shared/test_guardrail_tabla_de_envoltorios_y_punto_fijo.py` |
| `agent-kits/shared/test_guardrail_fix15_corpus.py` | `agent-kits/shared/test_guardrail_tabla_de_envoltorios_y_punto_fijo_corpus.py` |
| `agent-kits/shared/test_guardrail_fix16.py` | `agent-kits/shared/test_guardrail_git_en_cualquier_posicion.py` |
| `agent-kits/shared/test_guardrail_fix16_corpus.py` | `agent-kits/shared/test_guardrail_git_en_cualquier_posicion_corpus.py` |
| `agent-kits/shared/test_guardrail_fix17.py` | `agent-kits/shared/test_guardrail_reanclaje_y_rama_por_lista_blanca.py` |
| `agent-kits/shared/test_guardrail_fix17_corpus.py` | `agent-kits/shared/test_guardrail_reanclaje_y_rama_por_lista_blanca_corpus.py` |
| `agent-kits/shared/test_guardrail_fix18.py` | `agent-kits/shared/test_guardrail_rama_sin_ambiguedad_de_ruta.py` |
| `agent-kits/shared/test_guardrail_fix18_corpus.py` | `agent-kits/shared/test_guardrail_rama_sin_ambiguedad_de_ruta_corpus.py` |
| `agent-kits/shared/test_guardrail_fix24.py` | `agent-kits/shared/test_guardrail_lista_blanca_de_subcomandos.py` |
| `agent-kits/shared/test_guardrail_fix25.py` | `agent-kits/shared/test_guardrail_lista_blanca_de_opciones.py` |

### Funciones

| Fichero (después) | Antes | Después |
|---|---|---|
| `agent-kits/shared/test_roadmap_sync.py` | `test_t42_fix1_gap1_sync_no_cierra_la_evaluacion_sin_go` | `test_sync_no_cierra_la_evaluacion_sin_go` |
| `agent-kits/shared/test_roadmap_sync.py` | `test_t42_fix1_gap2_verdict_limpio_sin_cierre_deja_el_ledger_en_progreso` | `test_verdict_limpio_sin_cierre_deja_el_ledger_en_progreso` |
| `agent-kits/shared/test_roadmap_sync.py` | `test_t42_fix1_gap2_cerrar_exige_todas_las_tareas_cerradas_y_una_iniciativa` | `test_cerrar_exige_todas_las_tareas_cerradas_y_una_iniciativa` |
| `agent-kits/shared/test_roadmap_sync.py` | `test_t42_fix1_gap2_tarea_reabierta_devuelve_el_ledger_a_en_progreso` | `test_tarea_reabierta_devuelve_el_ledger_a_en_progreso` |
| `agent-kits/shared/test_roadmap_sync.py` | `test_t42_fix1_gap3_conserva_el_resto_de_la_celda_y_salta_cabeceras` | `test_conserva_el_resto_de_la_celda_y_salta_cabeceras` |
| `agent-kits/shared/test_roadmap_sync.py` | `test_t42_fix1_gap4_fila_propia_por_su_enlace_no_por_la_primera_mencion` | `test_fila_propia_por_su_enlace_no_por_la_primera_mencion` |
| `agent-kits/shared/test_roadmap_sync.py` | `test_t42_fix1_gap7_pipe_escapado_en_el_titulo` | `test_pipe_escapado_en_el_titulo` |
| `agent-kits/shared/test_roadmap_sync.py` | `test_t42_fix1_gap8_indice_grande_degrada_con_aviso_y_json` | `test_indice_grande_degrada_con_aviso_y_json` |
| `agent-kits/shared/test_roadmap_sync.py` | `test_t42_fix1_gap9_conserva_el_texto_tras_una_marca_previa` | `test_conserva_el_texto_tras_una_marca_previa` |
| `agent-kits/shared/test_roadmap_sync.py` | `test_t42_fix1_gap10_gate_escribe_ambos_o_ninguno` | `test_gate_escribe_ambos_o_ninguno` |
| `agent-kits/shared/test_roadmap_sync.py` | `test_t42_fix1_gap11_ledger_grande_sin_cerrar_avisa_no_verificable` | `test_ledger_grande_sin_cerrar_avisa_no_verificable` |
| `agent-kits/shared/test_roadmap_sync.py` | `test_t42_fix1_gap6_cache_por_firma_no_reanaliza_lo_que_no_cambia` | `test_cache_por_firma_no_reanaliza_lo_que_no_cambia` |
| `agent-kits/shared/test_roadmap_sync.py` | `test_t42_fix1_gap6_tope_de_carpetas_y_plazo` | `test_tope_de_carpetas_y_plazo` |
| `agent-kits/shared/test_roadmap_sync.py` | `test_t42_fix3_gap1_plazo_sin_reloj` | `test_plazo_sin_reloj` |
| `agent-kits/shared/test_roadmap_sync.py` | `test_t42_fix1_gap15_el_informe_trae_las_retros_abiertas` | `test_el_informe_trae_las_retros_abiertas` |
| `agent-kits/shared/test_roadmap_sync.py` | `test_t42_fix2_gap2_retro_gate_sync_cierra_ledger_plan_y_spec` | `test_retro_gate_sync_cierra_ledger_plan_y_spec` |
| `agent-kits/shared/test_roadmap_sync.py` | `test_t42_fix2_gap2_retro_gate_sync_con_tareas_abiertas_no_abre_la_puerta` | `test_retro_gate_sync_con_tareas_abiertas_no_abre_la_puerta` |
| `agent-kits/shared/test_roadmap_sync.py` | `test_t42_fix2_gap2_check_cuenta_el_cierre_olvidado_como_desfase` | `test_check_cuenta_el_cierre_olvidado_como_desfase` |
| `agent-kits/shared/test_roadmap_sync.py` | `test_t42_fix2_gap2_el_bloque_de_sesion_da_el_comando_exacto` | `test_el_bloque_de_sesion_da_el_comando_exacto` |
| `agent-kits/shared/test_roadmap_sync.py` | `test_t42_fix2_gap2_check_cubre_los_tipos_del_criterio_2` | `test_check_cubre_los_tipos_del_criterio_2` |
| `agent-kits/shared/test_roadmap_sync.py` | `test_t42_fix2_gap3_fila_con_el_enlace_en_iniciativa_no_se_duplica` | `test_fila_con_el_enlace_en_iniciativa_no_se_duplica` |
| `agent-kits/shared/test_roadmap_sync.py` | `test_t42_fix2_gap4_cache_con_entrada_incompleta_se_descarta` | `test_cache_con_entrada_incompleta_se_descarta` |
| `agent-kits/shared/test_roadmap_sync.py` | `test_t42_fix2_gap5_cerrar_sin_campo_estado_no_es_exito_silencioso` | `test_cerrar_sin_campo_estado_no_es_exito_silencioso` |
| `agent-kits/shared/test_roadmap_sync.py` | `test_t42_fix2_gap10_tarea_nueva_en_borrador_reabre_el_ledger` | `test_tarea_nueva_en_borrador_reabre_el_ledger` |
| `agent-kits/shared/test_roadmap_sync.py` | `test_t42_fix2_gap11_indice_con_columna_slug` | `test_indice_con_columna_slug` |
| `agent-kits/shared/test_roadmap_sync.py` | `test_t42_fix3_gap2_umask_022_la_cache_se_escribe_en_la_cache_de_usuario` | `test_umask_022_la_cache_se_escribe_en_la_cache_de_usuario` |
| `agent-kits/shared/test_roadmap_sync.py` | `test_t42_fix3_gap2_respeta_xdg_cache_home` | `test_respeta_xdg_cache_home` |
| `agent-kits/shared/test_roadmap_sync.py` | `test_t42_fix3_gap2_windows_usa_localappdata` | `test_windows_usa_localappdata` |
| `agent-kits/shared/test_roadmap_sync.py` | `test_t42_fix3_gap4_fifo_en_la_ruta_de_la_cache_no_cuelga` | `test_fifo_en_la_ruta_de_la_cache_no_cuelga` |
| `agent-kits/shared/test_roadmap_sync.py` | `test_t42_fix3_gap4_cache_no_confiable_se_ignora` | `test_cache_no_confiable_se_ignora` |
| `agent-kits/shared/test_roadmap_sync.py` | `test_t42_fix3_gap4_el_texto_de_la_cache_no_llega_al_aviso` | `test_el_texto_de_la_cache_no_llega_al_aviso` |
| `agent-kits/shared/test_roadmap_sync.py` | `test_t42_fix3_gap4_cache_enorme_se_ignora` | `test_cache_enorme_se_ignora` |
| `agent-kits/shared/test_roadmap_sync.py` | `test_t42_fix3_gap6_bytes_de_la_instantanea_distintos_no_dejan_un_plan_rancio` | `test_bytes_de_la_instantanea_distintos_no_dejan_un_plan_rancio` |
| `agent-kits/shared/test_roadmap_sync.py` | `test_t42_fix3_gap7_sin_directorio_privado_no_hay_cache_ni_en_el_proyecto` | `test_sin_directorio_privado_no_hay_cache_ni_en_el_proyecto` |
| `agent-kits/shared/test_roadmap_sync.py` | `test_t42_fix3_gap3_retro_gate_sync_no_abre_con_un_ledger_no_verificable` | `test_retro_gate_sync_no_abre_con_un_ledger_no_verificable` |
| `agent-kits/shared/test_roadmap_sync.py` | `test_t42_fix3_gap5_cerrar_es_todo_o_nada` | `test_cerrar_es_todo_o_nada` |
| `agent-kits/shared/test_roadmap_sync.py` | `test_t42_fix3_gap5_retro_gate_sync_no_abre_si_el_cierre_no_se_escribe` | `test_retro_gate_sync_no_abre_si_el_cierre_no_se_escribe` |
| `agent-kits/shared/test_roadmap_sync.py` | `test_t42_fix3_gap8_una_tabla_fecha_slug_anterior_no_secuestra_el_indice` | `test_una_tabla_fecha_slug_anterior_no_secuestra_el_indice` |
| `agent-kits/shared/test_roadmap_sync.py` | `test_t43_celda_estado_descriptiva_que_concuerda_no_es_desfase_ni_se_reescribe` | `test_celda_estado_descriptiva_que_concuerda_no_es_desfase_ni_se_reescribe` |
| `agent-kits/shared/test_roadmap_sync.py` | `test_t43_celda_estado_descriptiva_que_discrepa_solo_cambia_sus_tokens` | `test_celda_estado_descriptiva_que_discrepa_solo_cambia_sus_tokens` |
| `agent-kits/shared/test_roadmap_sync.py` | `test_t43_celda_descriptiva_sin_estados_antepone_la_palabra_y_no_borra_texto` | `test_celda_descriptiva_sin_estados_antepone_la_palabra_y_no_borra_texto` |
| `agent-kits/shared/test_roadmap_sync.py` | `test_t43_ledger_sin_tareas_txx_es_no_derivable_sin_escritura` | `test_ledger_sin_tareas_txx_es_no_derivable_sin_escritura` |
| `agent-kits/shared/test_roadmap_sync.py` | `test_t43_ledger_no_verificable_no_escribe_ni_propone_nada_indice_incluido` | `test_ledger_no_verificable_no_escribe_ni_propone_nada_indice_incluido` |
| `agent-kits/shared/test_roadmap_sync.py` | `test_t43_la_comprobacion_de_sesion_respeta_la_celda_descriptiva` | `test_la_comprobacion_de_sesion_respeta_la_celda_descriptiva` |
| `agent-kits/shared/test_roadmap_sync.py` | `test_t4143_fix1_gap4_no_verificable_con_retro_hecha_conserva_la_retro` | `test_no_verificable_con_retro_hecha_conserva_la_retro` |
| `agent-kits/shared/test_roadmap_sync.py` | `test_t4143_fix1_gap5_la_celda_nunca_rebaja_un_estado` | `test_la_celda_nunca_rebaja_un_estado` |
| `agent-kits/shared/test_roadmap_sync.py` | `test_t4143_fix1_gap5_la_prosa_de_la_celda_no_se_toca` | `test_la_prosa_de_la_celda_no_se_toca` |
| `agent-kits/shared/test_roadmap_sync.py` | `test_t4143_fix1_gap5_fuera_de_vocabulario_no_se_escribe_y_a_dice_lo_escrito` | `test_fuera_de_vocabulario_no_se_escribe_y_a_dice_lo_escrito` |
| `agent-kits/shared/test_roadmap_sync.py` | `test_t4143_fix1_gap6_mayusculas_concordantes_no_son_desfase` | `test_mayusculas_concordantes_no_son_desfase` |
| `agent-kits/shared/test_roadmap_sync.py` | `test_t4143_fix1_gap7_tabla_alineada_con_espacios` | `test_tabla_alineada_con_espacios` |
| `agent-kits/shared/test_roadmap_sync.py` | `test_t4143_fix1_gap8_etiqueta_inicial_y_token_suelto_se_actualizan` | `test_etiqueta_inicial_y_token_suelto_se_actualizan` |
| `agent-kits/shared/test_roadmap_sync.py` | `test_t4143_fix1_gap9_ledger_mixto_con_casillas_abiertas_no_se_cierra` | `test_ledger_mixto_con_casillas_abiertas_no_se_cierra` |
| `agent-kits/shared/test_roadmap_sync.py` | `test_t43_fix2_gap1_tarea_reabierta_rebaja_el_ledger_de_la_celda` | `test_tarea_reabierta_rebaja_el_ledger_de_la_celda` |
| `agent-kits/shared/test_roadmap_sync.py` | `test_t43_fix2_gap1_ledger_ya_reabierto_con_la_celda_atrasada_es_desfase` | `test_ledger_ya_reabierto_con_la_celda_atrasada_es_desfase` |
| `agent-kits/shared/test_roadmap_sync.py` | `test_t43_fix2_gap1_sin_reapertura_la_celda_sigue_sin_rebajar` | `test_sin_reapertura_la_celda_sigue_sin_rebajar` |
| `agent-kits/shared/test_roadmap_sync.py` | `test_t43_fix2_gap3_token_terminal_se_corrige_al_retomar` | `test_token_terminal_se_corrige_al_retomar` |
| `agent-kits/shared/test_roadmap_sync.py` | `test_t43_fix2_gap3_token_terminal_sin_retomar_no_se_toca` | `test_token_terminal_sin_retomar_no_se_toca` |
| `agent-kits/shared/test_roadmap_sync.py` | `test_t43_fix2_gap2_la_sesion_no_propone_un_cierre_que_fallara` | `test_la_sesion_no_propone_un_cierre_que_fallara` |
| `agent-kits/shared/test_roadmap_sync.py` | `test_t43_fix2_gap2_la_sesion_sigue_proponiendo_el_cierre_que_si_funciona` | `test_la_sesion_sigue_proponiendo_el_cierre_que_si_funciona` |
| `agent-kits/shared/test_doctor.py` | `test_t28_doctor_ya_no_comprueba_el_indice_fts5` | `test_doctor_ya_no_comprueba_el_indice_fts5` |
| `agent-kits/shared/test_doctor.py` | `test_t12_plugin_instalado_la_fila_dice_el_nombre_con_espacio_de_nombres` | `test_plugin_instalado_la_fila_dice_el_nombre_con_espacio_de_nombres` |
| `agent-kits/shared/test_doctor.py` | `test_t12_bundle_local_no_genera_ruido_y_dice_la_forma_corta` | `test_bundle_local_no_genera_ruido_y_dice_la_forma_corta` |
| `agent-kits/shared/test_doctor.py` | `test_t12_doc_viva_que_solo_cita_la_forma_corta_es_aviso_con_el_fichero` | `test_doc_viva_que_solo_cita_la_forma_corta_es_aviso_con_el_fichero` |
| `agent-kits/shared/test_doctor.py` | `test_t12_la_doc_viva_de_ESTE_repo_no_deja_aviso` | `test_la_doc_viva_de_ESTE_repo_no_deja_aviso` |
| `agent-kits/shared/test_doctor.py` | `test_gap3_backends_heredados_sin_adaptador_salen_en_doctor_con_el_aviso_generico` | `test_backends_heredados_sin_adaptador_salen_en_doctor_con_el_aviso_generico` |
| `agent-kits/shared/test_doctor.py` | `test_gap3_un_type_sin_adaptador_avisa_y_remite_a_la_guia` | `test_un_type_sin_adaptador_avisa_y_remite_a_la_guia` |
| `agent-kits/shared/test_doctor.py` | `test_gap3_un_adaptador_propio_en_backends_se_comprueba_en_vivo` | `test_un_adaptador_propio_en_backends_se_comprueba_en_vivo` |
| `agent-kits/shared/test_doctor.py` | `test_f1fix1_gap09_optin_sin_su_config_se_omite_salvo_verbose` | `test_optin_sin_su_config_se_omite_salvo_verbose` |
| `agent-kits/shared/test_doctor.py` | `test_f1fix1_gap09_todas_omitidas_deja_una_linea_informativa` | `test_todas_omitidas_deja_una_linea_informativa` |
| `agent-kits/shared/test_doctor.py` | `test_f1fix1_gap09_proyecto_sin_config_no_pinta_desactivadas_y_verbose_si` | `test_proyecto_sin_config_no_pinta_desactivadas_y_verbose_si` |
| `agent-kits/shared/test_doctor.py` | `test_t10_sin_training_json_doctor_no_reporta_nada_de_la_capacidad` | `test_sin_training_json_doctor_no_reporta_nada_de_la_capacidad` |
| `agent-kits/shared/test_doctor.py` | `test_t10_doctor_py_no_nombra_ninguna_capacidad_concreta` | `test_doctor_py_no_nombra_ninguna_capacidad_concreta` |
| `agent-kits/shared/test_doctor.py` | `test_t10fix1_164_el_reloj_del_bloque_arranca_antes_de_enumerar` | `test_el_reloj_del_bloque_arranca_antes_de_enumerar` |
| `agent-kits/shared/test_doctor.py` | `test_t10fix1_161_leer_json_correr_y_json_de_degradan_sin_lanzar` | `test_leer_json_correr_y_json_de_degradan_sin_lanzar` |
| `agent-kits/shared/test_doctor.py` | `test_t10fix1_161_cargar_linter_sin_plugin_o_roto_es_none` | `test_cargar_linter_sin_plugin_o_roto_es_none` |
| `agent-kits/shared/test_doctor.py` | `test_t10fix1_161_hooks_json_roto_ausente_o_sin_raiz` | `test_hooks_json_roto_ausente_o_sin_raiz` |
| `agent-kits/shared/test_doctor.py` | `test_t10fix1_161_entradas_plugin_y_ruta_real` | `test_entradas_plugin_y_ruta_real` |
| `agent-kits/shared/test_doctor.py` | `test_t10fix1_161_dev_guardrails_regla_desconocida_y_no_booleana` | `test_dev_guardrails_regla_desconocida_y_no_booleana` |
| `agent-kits/shared/test_doctor.py` | `test_t10fix1_161_marcadores_degradan_a_leer_el_estado` | `test_marcadores_degradan_a_leer_el_estado` |
| `agent-kits/shared/test_doctor.py` | `test_t10fix1_161_informes_de_evals` | `test_informes_de_evals` |
| `agent-kits/shared/test_doctor.py` | `test_t10fix1_161_lint_knowledge_index_ramas_de_error` | `test_lint_knowledge_index_ramas_de_error` |
| `agent-kits/shared/test_doctor.py` | `test_t10fix1_161_curadas_sin_knowledge_find_usa_el_parser_local` | `test_curadas_sin_knowledge_find_usa_el_parser_local` |
| `agent-kits/shared/test_doctor.py` | `test_t10fix1_161_main_rechaza_argumentos_invalidos` | `test_main_rechaza_argumentos_invalidos` |
| `agent-kits/shared/test_doctor.py` | `test_t10fix1_161_acepta_plazo_por_firma` | `test_acepta_plazo_por_firma` |
| `agent-kits/shared/test_doctor.py` | `test_t10fix2_167_un_error_de_config_nunca_se_pierde_por_el_presupuesto` | `test_un_error_de_config_nunca_se_pierde_por_el_presupuesto` |
| `agent-kits/shared/test_doctor.py` | `test_t10fix2_167_exit_1_con_config_invalida_aunque_el_bloque_se_agote` | `test_exit_1_con_config_invalida_aunque_el_bloque_se_agote` |
| `agent-kits/shared/test_doctor.py` | `test_t10fix2_167_una_capacidad_sin_red_detras_de_una_lenta_sale` | `test_una_capacidad_sin_red_detras_de_una_lenta_sale` |
| `agent-kits/shared/test_doctor.py` | `test_t10fix2_m7_requiere_red_es_la_misma_condicion_de_linea_capacidad` | `test_requiere_red_es_la_misma_condicion_de_linea_capacidad` |
| `agent-kits/shared/test_doctor.py` | `test_t10fix2_m7_la_entrada_del_backend_se_lee_una_vez_por_capacidad` | `test_la_entrada_del_backend_se_lee_una_vez_por_capacidad` |
| `agent-kits/shared/test_doctor.py` | `test_t10fix2_179_backends_que_no_son_objetos_es_error_de_config` | `test_backends_que_no_son_objetos_es_error_de_config` |
| `agent-kits/shared/test_doctor.py` | `test_t10fix3_185_modelos_sin_objeto_sin_script_y_sin_json` | `test_modelos_sin_objeto_sin_script_y_sin_json` |
| `agent-kits/shared/test_doctor.py` | `test_t10fix3_185_localizar_plugin_por_find_en_el_claude_del_proyecto` | `test_localizar_plugin_por_find_en_el_claude_del_proyecto` |
| `agent-kits/shared/test_doctor.py` | `test_t10fix3_185_main_errores_de_uso` | `test_main_errores_de_uso` |
| `agent-kits/shared/test_doctor.py` | `test_f3fix1_gap99_la_fila_de_backend_usa_el_id_que_declara_la_capacidad` | `test_la_fila_de_backend_usa_el_id_que_declara_la_capacidad` |
| `agent-kits/shared/test_doctor.py` | `test_f3fix1_gap99_una_fila_por_backend_habilitado` | `test_una_fila_por_backend_habilitado` |
| `agent-kits/shared/test_doctor.py` | `test_f3fix2_gap119_el_presupuesto_se_reevalua_dentro_del_bucle_por_backend` | `test_el_presupuesto_se_reevalua_dentro_del_bucle_por_backend` |
| `agent-kits/shared/test_doctor.py` | `test_f3fix2_gap119_el_tope_de_timeout_alcanza_al_timeout_ms_de_nivel_superior` | `test_el_tope_de_timeout_alcanza_al_timeout_ms_de_nivel_superior` |
| `agent-kits/shared/test_doctor.py` | `test_f3fix2_gap119_la_ventana_de_lectura_se_acota_para_el_diagnostico` | `test_la_ventana_de_lectura_se_acota_para_el_diagnostico` |
| `agent-kits/shared/test_doctor.py` | `test_f3fix2_gap122_la_etiqueta_multi_backend_sanea_la_clave` | `test_la_etiqueta_multi_backend_sanea_la_clave` |
| `agent-kits/shared/test_doctor.py` | `test_f3fix3_gap133_la_verificacion_incompleta_es_un_aviso_con_el_conteo` | `test_la_verificacion_incompleta_es_un_aviso_con_el_conteo` |
| `agent-kits/shared/test_doctor.py` | `test_f3fix3_gap133_el_aviso_de_un_verify_ok_llega_al_usuario` | `test_el_aviso_de_un_verify_ok_llega_al_usuario` |
| `agent-kits/shared/test_doctor.py` | `test_f3fix3_gap137_el_detalle_de_un_error_de_config_sale_saneado` | `test_el_detalle_de_un_error_de_config_sale_saneado` |
| `agent-kits/shared/test_doctor.py` | `test_f3fix4_gap148_el_detalle_no_repite_el_conteo_de_sin_confirmar` | `test_el_detalle_no_repite_el_conteo_de_sin_confirmar` |
| `agent-kits/shared/test_doctor.py` | `test_f3fix4_gap148_incompleto_dentro_de_la_ventana_de_doctor_sigue_siendo_aviso` | `test_incompleto_dentro_de_la_ventana_de_doctor_sigue_siendo_aviso` |
| `agent-kits/shared/test_doctor.py` | `test_f3fix4_gap152_verify_no_verificable_es_informativo_con_su_razon` | `test_verify_no_verificable_es_informativo_con_su_razon` |
| `agent-kits/shared/test_doctor.py` | `test_ca16_tope_ms_estricto_backend_lento_no_pasa_de_tope_mas_margen` | `test_tope_ms_estricto_backend_lento_no_pasa_de_tope_mas_margen` |
| `agent-kits/shared/test_doctor.py` | `test_ca16_backend_rapido_no_se_ve_afectado_por_el_tope_duro` | `test_backend_rapido_no_se_ve_afectado_por_el_tope_duro` |
| `agent-kits/shared/test_doctor.py` | `test_ca16_el_hilo_abandonado_es_daemon_y_no_bloquea_la_salida` | `test_el_hilo_abandonado_es_daemon_y_no_bloquea_la_salida` |
| `agent-kits/shared/test_doctor.py` | `test_ca16_el_margen_esta_documentado_en_contracts_e17` | `test_el_margen_esta_documentado_en_contracts_e17` |
| `agent-kits/shared/test_doctor.py` | `test_fix2_doctor_avisa_de_usage_state_ilegible_con_arreglo` | `test_doctor_avisa_de_usage_state_ilegible_con_arreglo` |
| `agent-kits/shared/test_doctor.py` | `test_fix3_doctor_distingue_estado_ilegible_de_marcador_corrupto` | `test_doctor_distingue_estado_ilegible_de_marcador_corrupto` |
| `agent-kits/shared/test_doctor.py` | `test_fix3_b5_doctor_avisa_de_un_ledger_ilegible_en_vez_de_decir_ninguna` | `test_doctor_avisa_de_un_ledger_ilegible_en_vez_de_decir_ninguna` |
| `agent-kits/shared/test_doctor.py` | `test_t21_sin_node_avisa_de_que_los_hooks_no_arrancan` | `test_sin_node_avisa_de_que_los_hooks_no_arrancan` |
| `agent-kits/shared/test_doctor.py` | `test_t21_con_node_y_sin_npm_solo_informa_de_to_pdf` | `test_con_node_y_sin_npm_solo_informa_de_to_pdf` |
| `agent-kits/shared/test_doctor.py` | `test_t21_con_node_y_npm_sigue_ok` | `test_con_node_y_npm_sigue_ok` |
| `agent-kits/shared/test_doctor.py` | `test_fix2_un_type_hostil_no_lleva_controles_a_la_fila_del_backend` | `test_un_type_hostil_no_lleva_controles_a_la_fila_del_backend` |
| `agent-kits/shared/test_doctor.py` | `test_fix2_la_fila_de_un_adaptador_no_disponible_dice_que_solo_mira_backends_del_plugin` | `test_la_fila_de_un_adaptador_no_disponible_dice_que_solo_mira_backends_del_plugin` |
| `agent-kits/shared/test_guardrail_check.py` | `test_fix1_evasiones_git_refspec_mas_shell_c_y_rm_punto` | `test_evasiones_git_refspec_mas_shell_c_y_rm_punto` |
| `agent-kits/shared/test_guardrail_check.py` | `test_fix1_normpath_resuelve_dotdot_sin_falsos_positivos` | `test_normpath_resuelve_dotdot_sin_falsos_positivos` |
| `agent-kits/shared/test_guardrail_check.py` | `test_fix1_formas_equivalentes_destructivas_se_deniegan` | `test_formas_equivalentes_destructivas_se_deniegan` |
| `agent-kits/shared/test_guardrail_check.py` | `test_fix1_formas_no_destructivas_siguen_permitidas` | `test_formas_no_destructivas_siguen_permitidas` |
| `agent-kits/shared/test_guardrail_check.py` | `test_fix2_guardarrail_cerrado_por_diseno_deniega` | `test_guardarrail_cerrado_por_diseno_deniega` |
| `agent-kits/shared/test_guardrail_check.py` | `test_fix2_formas_legitimas_siguen_permitidas` | `test_reset_push_clean_simulado_y_config_de_lectura_siguen_permitidos` |
| `agent-kits/shared/test_guardrail_check.py` | `test_fix3_guardarrail_lista_blanca_y_analisis_real_deniega` | `test_guardarrail_lista_blanca_y_analisis_real_deniega` |
| `agent-kits/shared/test_guardrail_check.py` | `test_fix3_formas_legitimas_permitidas` | `test_lista_blanca_de_config_entorno_y_opciones_globales_permitida` |
| `agent-kits/shared/test_guardrail_check.py` | `test_fix3_gap8_docs_describen_lista_blanca_y_que_no_es_sandbox` | `test_docs_describen_lista_blanca_y_que_no_es_sandbox` |
| `agent-kits/shared/test_guardrail_check.py` | `test_fix2_pathspec_no_literal_se_deniega` | `test_pathspec_no_literal_se_deniega` |
| `agent-kits/shared/test_guardrail_check.py` | `test_fix2_formas_acotadas_siguen_permitidas` | `test_formas_acotadas_siguen_permitidas` |
| `agent-kits/shared/test_guardrail_check.py` | `test_fix2_ruta_que_sale_del_directorio_actual_pero_queda_en_el_proyecto` | `test_ruta_que_sale_del_directorio_actual_pero_queda_en_el_proyecto` |
| `agent-kits/shared/test_guardrail_check.py` | `test_fix3_gap1_orden_git_incompleta_falla_cerrado` | `test_orden_git_incompleta_falla_cerrado` |
| `agent-kits/shared/test_guardrail_check.py` | `test_fix3_gap1_orden_git_incompleta_de_punta_a_punta_por_el_hook` | `test_orden_git_incompleta_de_punta_a_punta_por_el_hook` |
| `agent-kits/shared/test_guardrail_check.py` | `test_fix3_gap1_orden_incompleta_sin_git_ni_cambio_de_base_no_se_deniega` | `test_orden_incompleta_sin_git_ni_cambio_de_base_no_se_deniega` |
| `agent-kits/shared/test_guardrail_check.py` | `test_fix3_gap3_cambio_de_base_deniega_restauracion` | `test_cambio_de_base_deniega_restauracion` |
| `agent-kits/shared/test_guardrail_check.py` | `test_fix3_gap3_cambio_de_base_no_rompe_lo_no_destructivo` | `test_cambio_de_base_no_rompe_lo_no_destructivo` |
| `agent-kits/shared/test_guardrail_check.py` | `test_fix3_gap4_mensaje_dice_dentro_del_proyecto` | `test_mensaje_dice_dentro_del_proyecto` |
| `agent-kits/shared/test_guardrail_check.py` | `test_fix3_gap8_valor_de_source_no_es_pathspec` | `test_valor_de_source_no_es_pathspec` |
| `agent-kits/shared/test_guardrail_check.py` | `test_fix3_gap8_el_pathspec_sigue_validandose_con_source` | `test_el_pathspec_sigue_validandose_con_source` |
| `agent-kits/shared/test_guardrail_check.py` | `test_fix4_gap1_heredoc_no_traga_lo_que_sigue` | `test_heredoc_no_traga_lo_que_sigue` |
| `agent-kits/shared/test_guardrail_check.py` | `test_fix4_gap1_heredoc_de_punta_a_punta_por_el_hook` | `test_heredoc_de_punta_a_punta_por_el_hook` |
| `agent-kits/shared/test_guardrail_check.py` | `test_fix4_gap1_el_cuerpo_del_heredoc_son_datos` | `test_el_cuerpo_del_heredoc_son_datos` |
| `agent-kits/shared/test_guardrail_check.py` | `test_fix6_el_cuerpo_de_un_heredoc_fuera_de_las_formas_exactas_se_analiza` | `test_el_cuerpo_de_un_heredoc_fuera_de_las_formas_exactas_se_analiza` |
| `agent-kits/shared/test_guardrail_check.py` | `test_fix4_gap1_heredoc_sin_cierre_marca_la_orden_incompleta` | `test_heredoc_sin_cierre_marca_la_orden_incompleta` |
| `agent-kits/shared/test_guardrail_check.py` | `test_fix4_gap1_heredoc_sin_cierre_con_git_destructivo_falla_cerrado` | `test_heredoc_sin_cierre_con_git_destructivo_falla_cerrado` |
| `agent-kits/shared/test_guardrail_check.py` | `test_fix4_gap3_cambio_de_base_en_cualquier_punto` | `test_cambio_de_base_en_cualquier_punto` |
| `agent-kits/shared/test_guardrail_check.py` | `test_fix4_gap3_bash_c_hereda_el_cambio_de_base_del_exterior` | `test_bash_c_hereda_el_cambio_de_base_del_exterior` |
| `agent-kits/shared/test_guardrail_check.py` | `test_fix4_gap4_cd_al_propio_directorio_no_cuenta` | `test_cd_al_propio_directorio_no_cuenta` |
| `agent-kits/shared/test_guardrail_check.py` | `test_fix5_invariante_de_cierre_orden_incompleta_con_git_se_deniega_entera` | `test_invariante_de_cierre_orden_incompleta_con_git_se_deniega_entera` |
| `agent-kits/shared/test_guardrail_check.py` | `test_fix5_invariante_de_cierre_con_cambio_de_base` | `test_invariante_de_cierre_con_cambio_de_base` |
| `agent-kits/shared/test_guardrail_check.py` | `test_fix5_gaps_1_2_3_6_heredoc_aritmetica_y_sustituciones` | `test_git_destructivo_en_heredoc_aritmetica_o_sustitucion_se_deniega` |
| `agent-kits/shared/test_guardrail_check.py` | `test_fix5_lo_legitimo_sigue_permitido` | `test_heredoc_aritmetica_y_cd_como_texto_siguen_permitidos` |
| `agent-kits/shared/test_guardrail_check.py` | `test_fix5_gap7_cd_solo_cuenta_en_posicion_de_programa` | `test_cd_solo_cuenta_en_posicion_de_programa` |
| `agent-kits/shared/test_guardrail_check.py` | `test_fix5_gap4_el_analisis_es_acotado_y_lineal` | `test_el_analisis_es_acotado_y_lineal` |
| `agent-kits/shared/test_guardrail_check.py` | `test_fix5_gap4_tope_de_entrada_deniega_si_hay_git_o_base` | `test_tope_de_entrada_deniega_si_hay_git_o_base` |
| `agent-kits/shared/test_guardrail_check.py` | `test_fix5_el_anidamiento_profundo_falla_cerrado_no_con_una_excepcion` | `test_el_anidamiento_profundo_falla_cerrado_no_con_una_excepcion` |
| `agent-kits/shared/test_guardrail_check.py` | `test_fix6_gap11_subcomandos_que_descartan_trabajo_o_salen_de_la_rama` | `test_subcomandos_que_descartan_trabajo_o_salen_de_la_rama` |
| `agent-kits/shared/test_guardrail_check.py` | `test_fix6_gap11_lo_legitimo_cercano_sigue_permitido` | `test_lo_legitimo_cercano_a_descartar_trabajo_sigue_permitido` |
| `agent-kits/shared/test_guardrail_lista_blanca_de_opciones.py` | `test_fix25_deniega_la_clase` | `test_opciones_que_mueven_ramas_y_opciones_desconocidas_se_deniegan` |
| `agent-kits/shared/test_guardrail_lista_blanca_de_opciones.py` | `test_fix25_control_negativo_y_fluidez` | `test_ordenes_normales_y_rama_actual_siguen_permitidas` |
| `agent-kits/shared/test_guardrail_lista_blanca_de_opciones.py` | `test_fix25_cifras` | `test_el_corpus_de_opciones_no_falla_en_ningun_sentido` |
| `agent-kits/shared/test_guardrail_envoltorios_xargs_y_salida_de_rama.py` | `test_gap_11_la_lista_blanca_de_commit_es_lineal` | `test_la_lista_blanca_de_commit_es_lineal` |
| `agent-kits/shared/test_guardrail_envoltorios_xargs_y_salida_de_rama.py` | `test_gap_11_los_comentarios_no_prometen_lo_que_el_guard_no_cumple` | `test_los_comentarios_no_prometen_lo_que_el_guard_no_cumple` |
| `agent-kits/shared/test_guardrail_envoltorios_xargs_y_salida_de_rama.py` | `test_gap_3_el_cambio_de_base_dentro_de_un_envoltorio_se_ve` | `test_el_cambio_de_base_dentro_de_un_envoltorio_se_ve` |
| `agent-kits/shared/test_guardrail_envoltorios_xargs_y_salida_de_rama.py` | `test_gap_7_una_opcion_desconocida_de_un_envoltorio_con_git_se_deniega` | `test_una_opcion_desconocida_de_un_envoltorio_con_git_se_deniega` |
| `agent-kits/shared/test_guardrail_envoltorios_xargs_y_salida_de_rama.py` | `test_gap_4_xargs_con_un_subcomando_destructivo_de_ficheros_se_deniega` | `test_xargs_con_un_subcomando_destructivo_de_ficheros_se_deniega` |
| `agent-kits/shared/test_guardrail_envoltorios_xargs_y_salida_de_rama.py` | `test_gap_8_checkout_o_switch_fuera_de_la_rama_de_trabajo` | `test_checkout_o_switch_fuera_de_la_rama_de_trabajo` |
| `agent-kits/shared/test_guardrail_envoltorios_xargs_y_salida_de_rama.py` | `test_gap_8_crear_rama_o_quedarse_en_la_actual_sigue_permitido` | `test_crear_rama_o_quedarse_en_la_actual_sigue_permitido` |
| `agent-kits/shared/test_guardrail_envoltorios_xargs_y_salida_de_rama.py` | `test_gap_8_cambiar_a_otra_rama_de_trabajo_se_deniega_desde_fix17` | `test_cambiar_a_otra_rama_de_trabajo_se_deniega` |
| `agent-kits/shared/test_guardrail_envoltorios_xargs_y_salida_de_rama.py` | `test_gap_12_source_de_un_fichero_normal_no_es_un_cambio_de_base` | `test_source_de_un_fichero_normal_no_es_un_cambio_de_base` |
| `agent-kits/shared/test_guardrail_envoltorios_xargs_y_salida_de_rama.py` | `test_gap_12_el_mensaje_de_deny_nombra_la_causa_real` | `test_el_mensaje_de_deny_nombra_la_causa_real` |
| `agent-kits/shared/test_guardrail_xargs_por_stdin_y_env_s_con_comillas.py` | `test_gap1_xargs_hereda_rutas_por_stdin_al_recursar_en_la_shell` | `test_xargs_hereda_rutas_por_stdin_al_recursar_en_la_shell` |
| `agent-kits/shared/test_guardrail_xargs_por_stdin_y_env_s_con_comillas.py` | `test_gap1_xargs_con_shell_sin_git_destructivo_sigue_permitido` | `test_xargs_con_shell_sin_git_destructivo_sigue_permitido` |
| `agent-kits/shared/test_guardrail_xargs_por_stdin_y_env_s_con_comillas.py` | `test_gap2_opciones_largas_de_xargs_con_valor_opcional` | `test_opciones_largas_de_xargs_con_valor_opcional` |
| `agent-kits/shared/test_guardrail_xargs_por_stdin_y_env_s_con_comillas.py` | `test_gap2_xargs_con_opcion_opcional_y_git_inocuo_sigue_permitido` | `test_xargs_con_opcion_opcional_y_git_inocuo_sigue_permitido` |
| `agent-kits/shared/test_guardrail_xargs_por_stdin_y_env_s_con_comillas.py` | `test_gap4_env_s_con_comillas_dentro_del_valor` | `test_env_s_con_comillas_dentro_del_valor` |
| `agent-kits/shared/test_guardrail_xargs_por_stdin_y_env_s_con_comillas.py` | `test_gap4_env_s_legitimo_sigue_permitido` | `test_env_s_legitimo_sigue_permitido` |
| `agent-kits/shared/test_guardrail_xargs_por_stdin_y_env_s_con_comillas.py` | `test_gap4_env_s_hostil_cuesta_menos_de_0_2_s_de_cpu` | `test_env_s_hostil_cuesta_menos_de_0_2_s_de_cpu` |
| `agent-kits/shared/test_guardrail_xargs_por_stdin_y_env_s_con_comillas.py` | `test_gap12_el_estado_de_la_plantilla_se_calcula_una_vez` | `test_el_estado_de_la_plantilla_se_calcula_una_vez` |
| `agent-kits/shared/test_guardrail_xargs_por_stdin_y_env_s_con_comillas.py` | `test_gap12_tiene_guarda_su_resultado` | `test_tiene_cachea_su_resultado` |
| `agent-kits/shared/test_guardrail_sustitucion_de_proceso_y_env_s_no_troceable.py` | `test_gap1_xargs_con_sustitucion_de_proceso_se_deniega` | `test_xargs_con_sustitucion_de_proceso_se_deniega` |
| `agent-kits/shared/test_guardrail_sustitucion_de_proceso_y_env_s_no_troceable.py` | `test_gap1_sustitucion_de_proceso_sin_git_destructivo_sigue_permitida` | `test_sustitucion_de_proceso_sin_git_destructivo_sigue_permitida` |
| `agent-kits/shared/test_guardrail_sustitucion_de_proceso_y_env_s_no_troceable.py` | `test_gap1_el_interior_de_la_sustitucion_se_analiza_como_segmento_propio` | `test_el_interior_de_la_sustitucion_se_analiza_como_segmento_propio` |
| `agent-kits/shared/test_guardrail_sustitucion_de_proceso_y_env_s_no_troceable.py` | `test_gap1_el_segmento_exterior_conserva_sus_argumentos_tras_la_sustitucion` | `test_el_segmento_exterior_conserva_sus_argumentos_tras_la_sustitucion` |
| `agent-kits/shared/test_guardrail_sustitucion_de_proceso_y_env_s_no_troceable.py` | `test_gap1_una_sustitucion_dentro_de_comillas_dobles_es_texto` | `test_una_sustitucion_dentro_de_comillas_dobles_es_texto` |
| `agent-kits/shared/test_guardrail_sustitucion_de_proceso_y_env_s_no_troceable.py` | `test_gap4_env_s_no_troceable_se_deniega_siempre` | `test_env_s_no_troceable_se_deniega_siempre` |
| `agent-kits/shared/test_guardrail_sustitucion_de_proceso_y_env_s_no_troceable.py` | `test_gap4_env_s_anidado_se_deniega_con_git` | `test_env_s_anidado_se_deniega_con_git` |
| `agent-kits/shared/test_guardrail_sustitucion_de_proceso_y_env_s_no_troceable.py` | `test_gap4_sin_git_un_valor_no_troceable_tambien_se_deniega` | `test_sin_git_un_valor_no_troceable_tambien_se_deniega` |
| `agent-kits/shared/test_guardrail_sustitucion_de_proceso_y_env_s_no_troceable.py` | `test_gap4_escapes_de_gnu_env_antes_del_troceo` | `test_escapes_de_gnu_env_antes_del_troceo` |
| `agent-kits/shared/test_guardrail_sustitucion_de_proceso_y_env_s_no_troceable.py` | `test_gap4_env_s_legitimo_sigue_permitido` | `test_env_s_legitimo_sigue_permitido` |
| `agent-kits/shared/test_guardrail_sustitucion_de_proceso_y_env_s_no_troceable.py` | `test_gap4_trocea_s_aplica_los_escapes_de_env` | `test_trocea_s_aplica_los_escapes_de_env` |
| `agent-kits/shared/test_guardrail_sustitucion_de_proceso_y_env_s_no_troceable.py` | `test_gap4_valor_no_troceable_se_marca_distinto_de_una_opcion_desconocida` | `test_valor_no_troceable_se_marca_distinto_de_una_opcion_desconocida` |

## T-45 tanda A2

Fecha: 2026-12-07 · Rama `feat/plugin-audit-2` · base de la tanda `7597cd2` (commit RED). Renombrado puro de 226 funciones en 22 ficheros de `agent-kits/` y de 3 ficheros (`agent-kits/shared/test_journal_fix14.py`, `test_journal_fix15.py` y `test_journal_fix16.py`, sin funciones con nombre histórico). Con el patrón `HISTORY` de la puerta no queda ningún fichero ni función con nombre histórico en `agent-kits/` (recuento: 0). Nodos de pytest de la tanda: 1.802 antes y 1.802 después.

Commits: RED `7597cd2` (la puerta `FULLY_CLEAN` crece con `RENAMED_FILES_A2` y `CLEAN_A2`, 25 ficheros), GREEN `3688af3`. `rename_only.py 7597cd2 3688af3` → exit 1: 24 ficheros de test puros y 1 con cambio no puro, que es la excepción de abajo. Comprobación complementaria: aplicar SOLO este mapa (funciones y módulos `test_journal_fixN`) al fuente de la base da los 25 `.py` del commit byte a byte (exit 0).

Excepciones necesarias por referencia (no por conducta):

- el docstring de `agent-kits/shared/test_journal_presupuesto_por_proceso_de_la_captura.py` cita la ruta del antiguo `test_journal_fix15.py`; pasa a citar `test_journal_plazo_desde_el_arranque_del_proceso.py` (es lo único que `rename_only.py` marca como no puro);
- los `from test_journal_fix14 import _con_tmp_vivo` de los otros dos ficheros del journal pasan al módulo nuevo (`rename_only.py` ya los normaliza);
- `agent-kits/shared/test_plan_review_feedback_cleanup.py` llama por nombre a dos tests de `test_plan_review_feedback_contract.py` (`target.test_two_real_cli_processes_and_restart`, `target.test_real_cross_process_lock_busy_and_recovery`).

Sin tocar, a propósito: `tests/fixtures/plugin-audit-2-review-attempt2-phase3.md` cita cuatro nombres viejos de `test_task_brief.py` (es un registro de revisión copiado como fixture: dato, no referencia); la prosa de historia de los docstrings (`fix14`, `intento 15`, `gap 9`…). Fuera de los tests no hay ninguna cita de los nombres viejos (búsqueda `git grep -w` por cada nombre, excluidos roadmap, CHANGELOG y knowledge).

Nombres no derivados del prefijo: `test_prefijo_t1_vs_t13` → `test_id_prefijo_de_otro_elige_su_propia_tarea`; `test_fix6_gap4_attempt18_archived_task_results` → `test_archived_attempt_keeps_per_task_results`; `…_cell_blocks_T16_and_the_section` → `…_cell_blocks_its_scope_task_and_the_section`; `test_fix3_deuda_de_recover_registrada_en_t21` → `…_en_el_ledger_de_la_remediacion`. Las etiquetas de hallazgo de revisión (`b4`, `a_m3`, `bi1`, `bm3`, `cd`, `minor_b_t01`…) se quitan como el resto de la historia.

### Ficheros

| Antes | Después |
|---|---|
| `agent-kits/shared/test_journal_fix14.py` | `agent-kits/shared/test_journal_presupuesto_por_proceso_de_la_captura.py` |
| `agent-kits/shared/test_journal_fix15.py` | `agent-kits/shared/test_journal_plazo_desde_el_arranque_del_proceso.py` |
| `agent-kits/shared/test_journal_fix16.py` | `agent-kits/shared/test_journal_espera_minima_desde_la_primera_espera_real.py` |

### Funciones

`agent-kits/knowledge-curator/test_curator_gate.py` (2)

| Antes | Después |
|---|---|
| `test_ca10_utility_alto_sin_evidencia_sigue_sin_aprobar` | `test_utility_alto_sin_evidencia_sigue_sin_aprobar` |
| `test_ca10_utility_alto_con_evidencia_suficiente_aprueba_por_la_evidencia_no_por_el_score` | `test_utility_alto_con_evidencia_suficiente_aprueba_por_la_evidencia_no_por_el_score` |

`agent-kits/shared/test_git_verification.py` (4)

| Antes | Después |
|---|---|
| `test_fix2_any_git_config_environment_is_denied` | `test_any_git_config_environment_is_denied` |
| `test_fix2_ambiguous_git_verify_abbreviation_is_denied` | `test_ambiguous_git_verify_abbreviation_is_denied` |
| `test_fix2_noncanonical_config_key_index_is_denied_by_design` | `test_noncanonical_config_key_index_is_denied_by_design` |
| `test_fix2_invalid_git_config_counter_is_denied_by_design` | `test_invalid_git_config_counter_is_denied_by_design` |

`agent-kits/shared/test_journal.py` (2)

| Antes | Después |
|---|---|
| `test_t21_recover_huerfana_no_lleva_la_marca_de_iniciativa_vigente` | `test_recover_huerfana_no_lleva_la_marca_de_iniciativa_vigente` |
| `test_t21_draft_de_un_cierre_normal_conserva_la_marca` | `test_draft_de_un_cierre_normal_conserva_la_marca` |

`agent-kits/shared/test_knowledge_index_canonico.py` (33)

| Antes | Después |
|---|---|
| `test_gap4_knowledge_schema_ausente_degrada_sin_traceback` | `test_knowledge_schema_ausente_degrada_sin_traceback` |
| `test_gap6_symlink_fuera_de_la_carpeta_aprobada_falla` | `test_symlink_fuera_de_la_carpeta_aprobada_falla` |
| `test_gap8_entrada_con_bom_se_lee_igual` | `test_entrada_con_bom_se_lee_igual` |
| `test_gap9_enlaces_en_lista_de_bloque_se_parsean` | `test_enlaces_en_lista_de_bloque_se_parsean` |
| `test_gap17_entrada_en_subcarpeta_se_indexa` | `test_entrada_en_subcarpeta_se_indexa` |
| `test_gap3_estado_invalido_en_entrada_aprobada_falla` | `test_estado_invalido_en_entrada_aprobada_falla` |
| `test_gap43_estado_ausente_en_entrada_aprobada_falla` | `test_estado_ausente_en_entrada_aprobada_falla` |
| `test_gap3_fuentes_vacia_declarada_falla` | `test_fuentes_vacia_declarada_falla` |
| `test_gap3_tags_lista_valida_no_falla` | `test_tags_lista_valida_no_falla` |
| `test_gap25_enlaces_en_lista_de_bloque_sin_sangria_se_parsean` | `test_enlaces_en_lista_de_bloque_sin_sangria_se_parsean` |
| `test_gap25_fuentes_en_lista_de_bloque_sin_sangria_no_es_falso_positivo` | `test_fuentes_en_lista_de_bloque_sin_sangria_no_es_falso_positivo` |
| `test_gap26_entrada_con_encoding_invalido_no_tumba_el_indice` | `test_entrada_con_encoding_invalido_no_tumba_el_indice` |
| `test_gap30_carpetas_anidadas_no_duplican_el_mismo_fichero` | `test_carpetas_anidadas_no_duplican_el_mismo_fichero` |
| `test_gap31_ruta_segura_dentro_degrada_sin_traceback_si_commonpath_revienta` | `test_ruta_segura_dentro_degrada_sin_traceback_si_commonpath_revienta` |
| `test_gap38_carpetas_anidadas_asignan_el_folder_mas_especifico` | `test_carpetas_anidadas_asignan_el_folder_mas_especifico` |
| `test_gap37_dedupe_no_debe_consumir_una_ruta_rechazada_por_contencion` | `test_dedupe_no_debe_consumir_una_ruta_rechazada_por_contencion` |
| `test_gap37_dedupe_con_junction_real_si_la_plataforma_lo_soporta` | `test_dedupe_con_junction_real_si_la_plataforma_lo_soporta` |
| `test_gap33_estado_presente_sin_valor_tiene_mensaje_propio` | `test_estado_presente_sin_valor_tiene_mensaje_propio` |
| `test_gap84_category_obligatoria_en_approved_falta` | `test_category_obligatoria_en_approved_falta` |
| `test_gap84_category_no_declarada_en_taxonomia_falla` | `test_category_no_declarada_en_taxonomia_falla` |
| `test_gap84_category_valida_indexa_el_campo` | `test_category_valida_indexa_el_campo` |
| `test_gap96_id_con_ruta_de_escape_falla_y_no_se_escribe_nada` | `test_id_con_ruta_de_escape_falla_y_no_se_escribe_nada` |
| `test_gap110_resumen_explicito_del_frontmatter_se_propaga_al_indice` | `test_resumen_explicito_del_frontmatter_se_propaga_al_indice` |
| `test_gap143_comentario_tras_guion_solo_no_produce_item_basura` | `test_comentario_tras_guion_solo_no_produce_item_basura` |
| `test_gap143_comentario_inline_tras_dos_espacios_se_recorta_del_item` | `test_comentario_inline_tras_dos_espacios_se_recorta_del_item` |
| `test_gap143_enlace_con_comentario_inline_no_es_falso_enlace_roto` | `test_enlace_con_comentario_inline_no_es_falso_enlace_roto` |
| `test_gap172_comentario_inline_con_un_solo_espacio_se_recorta` | `test_comentario_inline_con_un_solo_espacio_se_recorta` |
| `test_gap173_comentario_inline_tras_dos_espacios_sigue_funcionando` | `test_comentario_inline_tras_dos_espacios_sigue_funcionando` |
| `test_gap173_comentario_dentro_de_comillas_no_se_recorta` | `test_comentario_dentro_de_comillas_no_se_recorta` |
| `test_gap173_hash_pegado_al_valor_url_con_fragmento_no_se_recorta` | `test_hash_pegado_al_valor_url_con_fragmento_no_se_recorta` |
| `test_gap173_hash_pegado_al_valor_lenguaje_csharp_no_se_recorta` | `test_hash_pegado_al_valor_lenguaje_csharp_no_se_recorta` |
| `test_gap173_hash_pegado_al_valor_ancla_de_seccion_no_se_recorta` | `test_hash_pegado_al_valor_ancla_de_seccion_no_se_recorta` |
| `test_gap183_apostrofo_en_medio_del_valor_no_abre_comillas` | `test_apostrofo_en_medio_del_valor_no_abre_comillas` |

`agent-kits/shared/test_knowledge_schema.py` (8)

| Antes | Después |
|---|---|
| `test_fix1_3_mismo_nombre_no_ascii_en_rutas_distintas_da_valores_distintos` | `test_mismo_nombre_no_ascii_en_rutas_distintas_da_valores_distintos` |
| `test_fix1_2_la_propuesta_siempre_es_texto_en_yaml` | `test_la_propuesta_siempre_es_texto_en_yaml` |
| `test_fix1_18_temporal_no_predecible_ni_sigue_lo_plantado` | `test_temporal_no_predecible_ni_sigue_lo_plantado` |
| `test_fix1_18_si_falla_el_reemplazo_no_quedan_temporales` | `test_si_falla_el_reemplazo_no_quedan_temporales` |
| `test_fix2_24_id_prefix_valido_rechaza_lo_que_yaml_no_lee_como_texto` | `test_id_prefix_valido_rechaza_lo_que_yaml_no_lee_como_texto` |
| `test_fix2_24_id_prefix_valido_admite_texto` | `test_id_prefix_valido_admite_texto` |
| `test_fix2_24_preparar_id_prefix_rechaza_un_id_prefix_numerico` | `test_preparar_id_prefix_rechaza_un_id_prefix_numerico` |
| `test_fix1_3_carpetas_no_ascii_dan_id_prefix_distintos_estables_y_nunca_ca` | `test_carpetas_no_ascii_dan_id_prefix_distintos_estables_y_nunca_ca` |

`agent-kits/shared/test_ledger_archive.py` (6)

| Antes | Después |
|---|---|
| `test_h36_bloques_revision_no_recorre_el_ledger_caracter_a_caracter` | `test_bloques_revision_no_recorre_el_ledger_caracter_a_caracter` |
| `test_h36_split_fila_md_trocea_sin_recorrer_cada_caracter` | `test_split_fila_md_trocea_sin_recorrer_cada_caracter` |
| `test_h36_mismas_secciones_y_bloques_en_todos_los_ledgers_del_repo` | `test_mismas_secciones_y_bloques_en_todos_los_ledgers_del_repo` |
| `test_fase_cerrada_fix1_gap1_ultima_revision_con_gaps_no_se_archiva_y_el_lint_sigue_avisando` | `test_fase_cerrada_ultima_revision_con_gaps_no_se_archiva_y_el_lint_sigue_avisando` |
| `test_fase_cerrada_fix1_gap1_veredicto_del_puntero_sale_de_la_seccion_no_del_estado` | `test_fase_cerrada_veredicto_del_puntero_sale_de_la_seccion_no_del_estado` |
| `test_fase_cerrada_fix1_gap2_puntero_inventado_no_cuenta_como_veredicto` | `test_fase_cerrada_puntero_inventado_no_cuenta_como_veredicto` |

`agent-kits/shared/test_ledger_write_transitions.py` (34)

| Antes | Después |
|---|---|
| `test_fix1_gap4_reconcile_requires_later_verification_covering_task` | `test_reconcile_requires_later_verification_covering_task` |
| `test_fix1_gap5_start_and_dispatch_preserve_open_review` | `test_start_and_dispatch_preserve_open_review` |
| `test_fix1_gap6_review_rejects_summary_with_undeclared_task` | `test_review_rejects_summary_with_undeclared_task` |
| `test_fix1_gap7_reconcile_writes_closing_date` | `test_reconcile_writes_closing_date` |
| `test_fix1_gap8_task_cell_context_does_not_participate_in_review` | `test_task_cell_context_does_not_participate_in_review` |
| `test_fix1_gap9_phase_state_uses_all_nonterminal_tasks` | `test_phase_state_uses_all_nonterminal_tasks` |
| `test_fix1_gap10_writer_validates_each_input_snapshot_once` | `test_writer_validates_each_input_snapshot_once` |
| `test_fix1_gap1_implementer_docs_describe_plugin_owned_states` | `test_implementer_docs_describe_plugin_owned_states` |
| `test_fix1_gap11_shared_readme_documents_runtime_handoffs` | `test_shared_readme_documents_runtime_handoffs` |
| `test_fix2_gap1_ledger_records_verification` | `test_ledger_records_verification` |
| `test_fix2_gap6_ledger_discloses_concurrent_doc_assertion` | `test_ledger_discloses_concurrent_doc_assertion` |
| `test_fix2_gap2_task_cells_count_ids_unless_explicit_context` | `test_task_cells_count_ids_unless_explicit_context` |
| `test_fix2_gap2_critical_cell_blocks_clean_verdict_brief_and_jira` | `test_critical_cell_blocks_clean_verdict_brief_and_jira` |
| `test_fix3_gap1_task_cell_whitelist` | `test_task_cell_whitelist` |
| `test_fix3_gap1_section_wide_or_range_blocks_all_consumers` | `test_section_wide_or_range_blocks_all_consumers` |
| `test_fix4_gap1_real_panel_redesign_cell_blocks_T16_and_the_section` | `test_real_panel_redesign_cell_blocks_its_scope_task_and_the_section` |
| `test_fix4_gap1_ambiguous_cell_blocks_its_ids_and_section` | `test_ambiguous_cell_blocks_its_ids_and_section` |
| `test_fix4_gap2_range_expansion_is_bounded_and_warns` | `test_range_expansion_is_bounded_and_warns` |
| `test_fix4_gap2_brief_queries_do_not_reparse_review_rows` | `test_brief_queries_do_not_reparse_review_rows` |
| `test_fix4_gap3_numeric_aliases_and_chained_ranges` | `test_numeric_aliases_and_chained_ranges` |
| `test_fix4_gap3_unknown_id_warns_with_its_line` | `test_unknown_id_warns_with_its_line` |
| `test_fix4_gap4_header_range_is_a_mention_without_rows` | `test_header_range_is_a_mention_without_rows` |
| `test_fix2_gap3_noop_handoff_only_reads_once` | `test_noop_handoff_only_reads_once` |
| `test_fix2_gap3_changed_handoff_validates_once` | `test_changed_handoff_validates_once` |
| `test_fix2_gap4_phase_state_respects_cancellation` | `test_phase_state_respects_cancellation` |
| `test_fix6_gap1_real_reclassified_counts` | `test_real_reclassified_counts` |
| `test_fix6_gap1_counts_only_warn` | `test_counts_only_warn` |
| `test_fix6_gap2_count_wording_preserves_rows` | `test_count_wording_preserves_rows` |
| `test_fix6_gap2_later_evidence_covers_warning` | `test_later_evidence_covers_warning` |
| `test_fix7_gap3_minor_rows_without_verdict_cannot_hide_warning` | `test_minor_rows_without_verdict_cannot_hide_warning` |
| `test_fix6_gap2_archived_attempt_no_synthetic_block` | `test_archived_attempt_no_synthetic_block` |
| `test_fix6_gap4_attempt18_archived_task_results` | `test_archived_attempt_keeps_per_task_results` |
| `test_fix5_gap3_embedded_ranges` | `test_embedded_ranges` |
| `test_fix5_gap4_ambiguous_alias` | `test_ambiguous_alias` |

`agent-kits/shared/test_local_read.py` (1)

| Antes | Después |
|---|---|
| `test_fix3_root_behind_a_link_is_the_trust_anchor_and_below_links_stay_refused` | `test_root_behind_a_link_is_the_trust_anchor_and_below_links_stay_refused` |

`agent-kits/shared/test_local_state.py` (1)

| Antes | Después |
|---|---|
| `test_fix2_yield_waits_for_an_announced_intent_and_the_rest_ignore_it` | `test_yield_waits_for_an_announced_intent_and_the_rest_ignore_it` |

`agent-kits/shared/test_model_tier.py` (5)

| Antes | Después |
|---|---|
| `test_f3_runtime_local_model_cli_keeps_provider_separate` | `test_runtime_local_model_cli_keeps_provider_separate` |
| `test_f3_claude_default_does_not_pass_a_local_id_to_agent_tool` | `test_claude_default_does_not_pass_a_local_id_to_agent_tool` |
| `test_f3_unsafe_local_id_is_rejected_without_changing_the_native_model` | `test_unsafe_local_id_is_rejected_without_changing_the_native_model` |
| `test_f3_namespaced_local_id_and_explicit_effort_survive_projection` | `test_namespaced_local_id_and_explicit_effort_survive_projection` |
| `test_f3_claude_alias_has_no_implicit_native_equivalent` | `test_claude_alias_has_no_implicit_native_equivalent` |

`agent-kits/shared/test_plan_review_feedback.py` (3)

| Antes | Después |
|---|---|
| `test_gap_f24_deadline_retry_after_durable_expires_without_losing_receipt` | `test_deadline_retry_after_durable_expires_without_losing_receipt` |
| `test_gap_f24_corruption_reason_nontext_is_invalid_state_before_limits` | `test_corruption_reason_nontext_is_invalid_state_before_limits` |
| `test_gap_f24_record_reason_uses_contracted_state_budget` | `test_record_reason_uses_contracted_state_budget` |

`agent-kits/shared/test_plan_review_feedback_cleanup.py` (5)

| Antes | Después |
|---|---|
| `test_minor_b_t01_finish_timeout_kills_and_drains` | `test_finish_timeout_kills_and_drains` |
| `test_minor_b_t01_holder_readiness_timeout_closes_reader_and_child` | `test_holder_readiness_timeout_closes_reader_and_child` |
| `test_minor_b_t01_pair_failed_setup_or_barrier_closes_all` | `test_pair_failed_setup_or_barrier_closes_all` |
| `test_minor_b_t01_holder_bad_setup_and_communication_timeout_closes` | `test_holder_bad_setup_and_communication_timeout_closes` |
| `test_minor_a_t02_done_before_reader_exit_does_not_kill_valid_holder` | `test_done_before_reader_exit_does_not_kill_valid_holder` |

`agent-kits/shared/test_plan_review_feedback_contract.py` (14)

| Antes | Después |
|---|---|
| `test_f07_two_real_cli_processes_and_restart` | `test_two_real_cli_processes_and_restart` |
| `test_f21_original_stdin_16384_bytes` | `test_original_stdin_16384_bytes` |
| `test_f21_text_actual_boundaries` | `test_text_actual_boundaries` |
| `test_f21_real_redactor_expansion_rechecked` | `test_real_redactor_expansion_rechecked` |
| `test_f21_input_limit_precedes_control_removal` | `test_input_limit_precedes_control_removal` |
| `test_f21_feedback_aggregate_boundaries` | `test_feedback_aggregate_boundaries` |
| `test_f21_record_writer_actual_98304_bytes` | `test_record_writer_actual_98304_bytes` |
| `test_f21_envelope_actual_524288_bytes` | `test_envelope_actual_524288_bytes` |
| `test_f21_envelope_optional_history_trims_without_truncating_current` | `test_envelope_optional_history_trims_without_truncating_current` |
| `test_f21_history_actual_65536_bytes_whole_rows` | `test_history_actual_65536_bytes_whole_rows` |
| `test_f21_inventory_accepts_64th_and_rejects_65th_without_purge` | `test_inventory_accepts_64th_and_rejects_65th_without_purge` |
| `test_f23_deadline_before_commit_preserves_exact_bytes` | `test_deadline_before_commit_preserves_exact_bytes` |
| `test_f23_real_cross_process_lock_busy_and_recovery` | `test_real_cross_process_lock_busy_and_recovery` |
| `test_f23_io_failure_and_exact_retry_truth` | `test_io_failure_and_exact_retry_truth` |

`agent-kits/shared/test_progress_report.py` (13)

| Antes | Después |
|---|---|
| `test_ca01_en_curso_marcador_abierto_gana_con_las_dos_formas_de_clave` | `test_en_curso_marcador_abierto_gana_con_las_dos_formas_de_clave` |
| `test_ca02_en_curso_sin_marcador_usa_el_tasks_md_mas_reciente` | `test_en_curso_sin_marcador_usa_el_tasks_md_mas_reciente` |
| `test_ca03_una_sola_activa_salida_json_identica_sin_iniciativa_en_curso` | `test_una_sola_activa_salida_json_identica_sin_iniciativa_en_curso` |
| `test_h48_session_compacta_las_iniciativas_al_100` | `test_session_compacta_las_iniciativas_al_100` |
| `test_h48_session_sin_linea_opaca_de_revisiones` | `test_session_sin_linea_opaca_de_revisiones` |
| `test_fix1_b4_ledger_canonico_es_la_pendiente_aunque_la_de_100_sea_mas_reciente` | `test_ledger_canonico_es_la_pendiente_aunque_la_de_100_sea_mas_reciente` |
| `test_fix1_b5_revisiones_omitidas_por_ledger_grande_se_dicen` | `test_revisiones_omitidas_por_ledger_grande_se_dicen` |
| `test_h28_estado_ledger_coincide_con_parse_ledger_en_los_ledgers_del_repo` | `test_estado_ledger_coincide_con_parse_ledger_en_los_ledgers_del_repo` |
| `test_h28_lector_una_vez_sirve_prefijos_y_lectura_entera_como_local_read` | `test_lector_una_vez_sirve_prefijos_y_lectura_entera_como_local_read` |
| `test_t42_pendiente_de_cierre_excluye_las_que_tienen_retro` | `test_pendiente_de_cierre_excluye_las_que_tienen_retro` |
| `test_t42_session_avisa_del_desfase_sin_escribir` | `test_session_avisa_del_desfase_sin_escribir` |
| `test_t42_fix1_gap15_session_reutiliza_el_veredicto_de_retro_del_informe` | `test_session_reutiliza_el_veredicto_de_retro_del_informe` |
| `test_t42_fix1_gap6_session_degrada_por_plazo_sin_romper_el_bloque` | `test_session_degrada_por_plazo_sin_romper_el_bloque` |

`agent-kits/shared/test_redact.py` (8)

| Antes | Después |
|---|---|
| `test_t10fix2_178_cli_en_proceso_capture_replay_status_recover_purge` | `test_cli_en_proceso_capture_replay_status_recover_purge` |
| `test_t10fix2_178_cli_en_proceso_draft_write_latest_index_candidatas` | `test_cli_en_proceso_draft_write_latest_index_candidatas` |
| `test_t10fix2_178_status_con_cola_degradada_y_sin_outbox` | `test_status_con_cola_degradada_y_sin_outbox` |
| `test_t10fix2_178_ultimo_dead_letter_ramas` | `test_ultimo_dead_letter_ramas` |
| `test_t10fix2_178_transcript_seguro_ramas` | `test_transcript_seguro_ramas` |
| `test_t10fix2_178_redactar_y_cerrojos` | `test_redactar_y_cerrojos` |
| `test_t10fix2_178_dir_de_la_cola_y_enrich_ramas` | `test_dir_de_la_cola_y_enrich_ramas` |
| `test_t26_journal_sin_redact_redacta_todo_y_avisa` | `test_journal_sin_redact_redacta_todo_y_avisa` |

`agent-kits/shared/test_scope_check.py` (4)

| Antes | Después |
|---|---|
| `test_fix1_doble_asterisco_cero_o_mas_directorios_y_asterisco_un_nivel` | `test_doble_asterisco_cero_o_mas_directorios_y_asterisco_un_nivel` |
| `test_h35_clasificar_consulta_el_disco_una_vez_por_patron` | `test_clasificar_consulta_el_disco_una_vez_por_patron` |
| `test_h49_every_warning_prints_its_own_remedy` | `test_every_warning_prints_its_own_remedy` |
| `test_h49_roles_do_not_repeat_the_remedy_the_script_prints` | `test_roles_do_not_repeat_the_remedy_the_script_prints` |

`agent-kits/shared/test_skill_index.py` (9)

| Antes | Después |
|---|---|
| `test_h21_indice_del_repo_prioriza_las_piezas_del_ciclo_dentro_del_tope` | `test_indice_del_repo_prioriza_las_piezas_del_ciclo_dentro_del_tope` |
| `test_h21_orden_de_prioridad_y_despues_alfabetico` | `test_orden_de_prioridad_y_despues_alfabetico` |
| `test_h21_dev_json_con_bom_respeta_indice_false` | `test_dev_json_con_bom_respeta_indice_false` |
| `test_fix1_a1_todos_los_agentes_y_los_comandos_del_ciclo_siempre_visibles` | `test_todos_los_agentes_y_los_comandos_del_ciclo_siempre_visibles` |
| `test_fix2_a_m3_rama_proporcional_conserva_agentes_y_comandos_del_ciclo` | `test_rama_proporcional_conserva_agentes_y_comandos_del_ciclo` |
| `test_fix2_a_m4_docstrings_sin_cesion_proporcional_del_ciclo` | `test_docstrings_sin_cesion_proporcional_del_ciclo` |
| `test_t20_cabecera_sola_son_las_tres_lineas_de_cabecera_sin_listado` | `test_cabecera_sola_son_las_tres_lineas_de_cabecera_sin_listado` |
| `test_t20_solo_cabecera_respeta_sesion_indice_false` | `test_solo_cabecera_respeta_sesion_indice_false` |
| `test_fix1_solo_cabecera_rechaza_json` | `test_solo_cabecera_rechaza_json` |

`agent-kits/shared/test_task_brief.py` (22)

| Antes | Después |
|---|---|
| `test_t19_el_brief_sustituye_al_flujo_clasico_del_implementer` | `test_el_brief_sustituye_al_flujo_clasico_del_implementer` |
| `test_prefijo_t1_vs_t13` | `test_id_prefijo_de_otro_elige_su_propia_tarea` |
| `test_ca08_el_brief_completo_cabe_en_el_tope_sobre_un_ledger_de_tmp_path` | `test_el_brief_completo_cabe_en_el_tope_sobre_un_ledger_de_tmp_path` |
| `test_ca08_el_brief_cubre_todos_los_ledgers_con_y_sin_design` | `test_el_brief_cubre_todos_los_ledgers_con_y_sin_design` |
| `test_aviso_ca08_mide_sobre_el_brief_montado_no_reestima_fragmentos` | `test_aviso_mide_sobre_el_brief_montado_no_reestima_fragmentos` |
| `test_h38_el_brief_valida_el_ledger_sin_lanzar_ledger_lint` | `test_el_brief_valida_el_ledger_sin_lanzar_ledger_lint` |
| `test_h38_un_ledger_invalido_se_sigue_rechazando_en_proceso` | `test_un_ledger_invalido_se_sigue_rechazando_en_proceso` |
| `test_fix1_fase_lente_a_ignora_encabezados_cercados` | `test_fase_lente_a_ignora_encabezados_cercados` |
| `test_fix1_fase_lente_a_delimita_y_neutraliza_la_cita` | `test_fase_lente_a_delimita_y_neutraliza_la_cita` |
| `test_fix1_fase_lente_a_usa_umbral_configurable_y_bytes_crlf` | `test_fase_lente_a_usa_umbral_configurable_y_bytes_crlf` |
| `test_fix1_fase_lente_a_rechaza_umbral_no_positivo` | `test_fase_lente_a_rechaza_umbral_no_positivo` |
| `test_fix2_gap1_cercados_y_reparto_por_fase_como_ledger_lint` | `test_cercados_y_reparto_por_fase_como_ledger_lint` |
| `test_fix2_gap1_cercado_sin_cerrar_antes_de_la_fase` | `test_cercado_sin_cerrar_antes_de_la_fase` |
| `test_fix2_gap3_marcas_del_ledger_quedan_dentro_de_la_cita` | `test_marcas_del_ledger_quedan_dentro_de_la_cita` |
| `test_fix2_gap4_neutraliza_encabezados_solo_fuera_de_cercados` | `test_neutraliza_encabezados_solo_fuera_de_cercados` |
| `test_fix3_gap2_solo_un_cercado_valido_protege_encabezados` | `test_solo_un_cercado_valido_protege_encabezados` |
| `test_fix3_gap4_verificacion_con_blanco_cercado_conserva_dos_items` | `test_verificacion_con_blanco_cercado_conserva_dos_items` |
| `test_fix3_gap4_verificacion_real_t08_historica_conserva_cuatro_items` | `test_verificacion_real_historica_conserva_cuatro_items` |
| `test_fix2_gap10_vista_incluye_intentos_en_orden_con_rangos_y_ahorra_50_por_ciento` | `test_vista_incluye_intentos_en_orden_con_rangos_y_ahorra_50_por_ciento` |
| `test_fix2_gap10_ledger_pequeno_con_intentos_se_cita_entero` | `test_ledger_pequeno_con_intentos_se_cita_entero` |
| `test_t26_sin_ledger_lint_degrada_con_aviso_y_sin_copia_local` | `test_sin_ledger_lint_degrada_con_aviso_y_sin_copia_local` |
| `test_t26_kit_suelto_sin_ledger_lint_genera_el_brief` | `test_kit_suelto_sin_ledger_lint_genera_el_brief` |

`agent-kits/shared/test_usage_meter.py` (12)

| Antes | Después |
|---|---|
| `test_fix1_state_ilegible_no_se_sobrescribe` | `test_state_ilegible_no_se_sobrescribe` |
| `test_fix1_state_con_bom_conserva_marcadores` | `test_state_con_bom_conserva_marcadores` |
| `test_fix3_status_marca_solo_el_estado_ilegible_como_fatal` | `test_status_marca_solo_el_estado_ilegible_como_fatal` |
| `test_h40_close_poda_los_offsets_de_transcripts_sin_cambios` | `test_close_poda_los_offsets_de_transcripts_sin_cambios` |
| `test_h40_migracion_poda_los_marcadores_cerrados_existentes_sin_perder_la_medicion` | `test_migracion_poda_los_marcadores_cerrados_existentes_sin_perder_la_medicion` |
| `test_fix1_b1_un_timestamp_anidado_no_es_la_fecha_del_registro` | `test_un_timestamp_anidado_no_es_la_fecha_del_registro` |
| `test_fix1_d2_la_migracion_abre_un_transcript_cada_vez_y_reintenta_tras_un_error` | `test_la_migracion_abre_un_transcript_cada_vez_y_reintenta_tras_un_error` |
| `test_fix2_b1_una_linea_larga_sin_fecha_en_la_raiz_no_da_la_anidada` | `test_una_linea_larga_sin_fecha_en_la_raiz_no_da_la_anidada` |
| `test_fix2_b1_una_linea_larga_con_fecha_en_la_raiz_si_la_da` | `test_una_linea_larga_con_fecha_en_la_raiz_si_la_da` |
| `test_fix2_d_un_transcript_ilegible_no_se_reintenta_hasta_que_cambia` | `test_un_transcript_ilegible_no_se_reintenta_hasta_que_cambia` |
| `test_fix3_5_un_transcript_que_desaparece_tras_el_error_se_poda` | `test_un_transcript_que_desaparece_tras_el_error_se_poda` |
| `test_fix3_5_un_error_pasajero_en_un_transcript_viejo_tiene_tope` | `test_un_error_pasajero_en_un_transcript_viejo_tiene_tope` |

`agent-kits/shared/test_usage_meter_runtimes.py` (13)

| Antes | Después |
|---|---|
| `test_fix3_gap4_codex_measures_window_and_project_without_duplicate_tokens` | `test_codex_measures_window_and_project_without_duplicate_tokens` |
| `test_fix3_gap4_codex_explicit_close_recovers_pre_fix_marker` | `test_codex_explicit_close_recovers_pre_fix_marker` |
| `test_fix5_gap1_resumed_sessions` | `test_resumed_sessions` |
| `test_fix6_gap3_index_is_private_and_legacy_index_is_ignored` | `test_index_is_private_and_legacy_index_is_ignored` |
| `test_fix6_gap3_prunes_expired_closed_index_and_preserves_repeat` | `test_prunes_expired_closed_index_and_preserves_repeat` |
| `test_fix7_gap2_no_home_keeps_start_and_close_markers` | `test_no_home_keeps_start_and_close_markers` |
| `test_fix7_gap4_prune_race_does_not_discard_new_index` | `test_prune_race_does_not_discard_new_index` |
| `test_fix7_gap4_prunes_abandoned_open_index` | `test_prunes_abandoned_open_index` |
| `test_fix4_gap5_codex_limits_days_and_skips_stale_files` | `test_codex_limits_days_and_skips_stale_files` |
| `test_fix5_gap1_cold_history_warns_and_includes_thread` | `test_cold_history_warns_and_includes_thread` |
| `test_fix4_gap5_explicit_claude_runtime_overrides_global_codex` | `test_explicit_claude_runtime_overrides_global_codex` |
| `test_fix3_gap4_opencode_measures_completed_messages_for_project_and_window` | `test_opencode_measures_completed_messages_for_project_and_window` |
| `test_fix3_gap4_missing_native_source_never_reports_measured_zero` | `test_missing_native_source_never_reports_measured_zero` |

`agent-kits/shared/test_usage_meter_task_states.py` (3)

| Antes | Después |
|---|---|
| `test_fix1_gap3_parallel_close_and_start_preserve_both_markers` | `test_parallel_close_and_start_preserve_both_markers` |
| `test_fix2_gap7_start_reports_unsaved_marker_when_state_locked` | `test_start_reports_unsaved_marker_when_state_locked` |
| `test_fix2_gap3_meter_handoff_avoids_second_interpreter` | `test_meter_handoff_avoids_second_interpreter` |

`agent-kits/shared/test_work_resume.py` (24)

| Antes | Después |
|---|---|
| `test_h48_history_only_failure_injects_no_opaque_line` | `test_history_only_failure_injects_no_opaque_line` |
| `test_h14_history_only_with_more_than_1_mib_of_ledgers_reinjects_journal` | `test_history_only_with_more_than_1_mib_of_ledgers_reinjects_journal` |
| `test_h14_history_only_with_two_active_uses_the_initiative_in_progress` | `test_history_only_with_two_active_uses_the_initiative_in_progress` |
| `test_h14_history_only_never_injects_history_of_a_non_active_initiative` | `test_history_only_never_injects_history_of_a_non_active_initiative` |
| `test_fix1_b1_escritor_y_lector_del_journal_eligen_la_misma_iniciativa` | `test_escritor_y_lector_del_journal_eligen_la_misma_iniciativa` |
| `test_fix1_b1_marcador_abierto_manda_en_escritor_y_lector` | `test_marcador_abierto_manda_en_escritor_y_lector` |
| `test_fix1_c2_la_seleccion_usa_el_lector_acotado_y_no_el_escaneo_completo` | `test_la_seleccion_usa_el_lector_acotado_y_no_el_escaneo_completo` |
| `test_fix1_d1_usage_state_se_lee_una_vez_por_proceso_si_no_cambia` | `test_usage_state_se_lee_una_vez_por_proceso_si_no_cambia` |
| `test_fix2_bi1_estado_en_la_tabla_de_cabecera_cuenta` | `test_estado_en_la_tabla_de_cabecera_cuenta` |
| `test_fix2_bi1_estado_fuera_del_prefijo_no_se_da_por_inactivo` | `test_estado_fuera_del_prefijo_no_se_da_por_inactivo` |
| `test_fix2_bi2_el_marcador_abierto_manda_aunque_este_al_100` | `test_el_marcador_abierto_manda_aunque_este_al_100` |
| `test_fix2_bi2_empate_determinista_por_nombre` | `test_empate_determinista_por_nombre` |
| `test_fix2_bm3_session_y_active_usan_la_misma_instantanea_acotada` | `test_session_y_active_usan_la_misma_instantanea_acotada` |
| `test_fix2_bm4_solo_se_reinyectan_entradas_con_la_regla_vigente` | `test_solo_se_reinyectan_entradas_con_la_regla_vigente` |
| `test_fix2_cd_el_tope_de_la_regla_esta_documentado` | `test_el_tope_de_la_regla_esta_documentado` |
| `test_fix3_a_session_nombra_la_vigente_con_marcador_abierto` | `test_session_nombra_la_vigente_con_marcador_abierto` |
| `test_fix3_b_la_raiz_del_proyecto_bajo_un_enlace_es_ancla_de_confianza` | `test_la_raiz_del_proyecto_bajo_un_enlace_es_ancla_de_confianza` |
| `test_fix3_b3_activa_mayor_de_256_kib_se_lee_entera` | `test_activa_mayor_de_256_kib_se_lee_entera` |
| `test_fix3_b4_listado_recortado_se_avisa` | `test_listado_recortado_se_avisa` |
| `test_fix3_b5_ledger_con_codificacion_invalida_se_avisa` | `test_ledger_con_codificacion_invalida_se_avisa` |
| `test_fix3_c1_la_firma_no_atraviesa_una_carpeta_enlazada` | `test_la_firma_no_atraviesa_una_carpeta_enlazada` |
| `test_fix3_a3_la_retoma_explicita_cita_entradas_sin_regla` | `test_la_retoma_explicita_cita_entradas_sin_regla` |
| `test_fix3_a4_docs_con_la_regla_real_y_el_campo_del_journal` | `test_docs_con_la_regla_real_y_el_campo_del_journal` |
| `test_fix3_deuda_de_recover_registrada_en_t21` | `test_deuda_de_recover_registrada_en_el_ledger_de_la_remediacion` |
