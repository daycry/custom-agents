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
