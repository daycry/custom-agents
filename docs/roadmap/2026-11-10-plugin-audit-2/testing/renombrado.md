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

## T-45 tanda B

Fecha: 2026-12-07 · Rama `feat/plugin-audit-2` · base de la tanda `4aec82d` (commit RED). Renombrado puro de 216 funciones en 25 ficheros (`skills/`: `test_code_health.py` 28, `test_knowledge_sync.py` 14, `test_jira_flow.py` 11, `test_review_lens_select.py` 9; `tests/` de panel, actividad, statusline y hooks: 154) y de 8 ficheros (`tests/test_panel_fix1..4.py`, `test_panel_memoria_fix1.py`, `test_agent_activity_fix24.py`, `test_agent_activity_fix25.py`, `test_statusline_scan_fix18.py`). Con el patrón `HISTORY` de la puerta no queda ninguna función ni fichero con nombre histórico en `skills/` (recuento: 0); en `tests/`, los 28 ficheros de la tanda quedan limpios. Nodos de pytest de la tanda: 1.059 antes y 1.059 después.

Commits: RED `4aec82d` (la puerta `FULLY_CLEAN` crece con `RENAMED_FILES_B` y `CLEAN_B`, 28 ficheros), GREEN `6fb13f3`. `rename_only.py 4aec82d 6fb13f3` → exit 1: 28 ficheros de test puros y 2 con cambio no puro, que son las dos excepciones de abajo (docstrings). Comprobación complementaria: aplicar SOLO este mapa (funciones y módulos) al fuente de la base da los 30 `.py` del commit byte a byte (exit 0).

Excepciones necesarias por referencia (no por conducta):

- el docstring de `tests/test_panel_review_panel_server.py` cita el módulo antiguo `test_panel_fix4`; pasa a citar `test_panel_contrato_del_saneado_y_topes_tras_anonimizar` (`rename_only.py` lo marca no puro);
- el docstring de `tests/test_session_context.py` cita por nombre el test `test_t25_fix1_gap2_el_bloque_del_indice_es_la_salida_de_skill_index`; pasa a `test_el_bloque_del_indice_es_la_salida_de_skill_index` (`rename_only.py` lo marca no puro);
- los imports entre ficheros de test pasan a los módulos nuevos (`rename_only.py` ya los normaliza): `from test_panel_fix2` en el antiguo `test_panel_fix3.py`, `from test_panel_fix3` en el antiguo `test_panel_fix4.py` y en `tests/test_panel_plan_ui.py` (fuera de la tanda, solo el import).

Sin tocar, a propósito: el nombre de módulo `'serve_panel_fix24'` que `tests/test_agent_activity_linea_cortada_sello_y_vista.py` pasa a `spec_from_file_location` (no es un test ni un fichero de test: es dato del cuerpo); la prosa de historia de los docstrings (`fix24`, `intento 19`, `gap #14`…). Fuera de los tests no hay ninguna cita de los nombres viejos ni de los ficheros (búsqueda `git grep -w` por cada nombre, excluidos roadmap, CHANGELOG y knowledge); `lint_plugin.py` da los mismos 16 avisos antes y después.

Nombres no derivados del prefijo: en `test_jira_flow.py` las tareas del fixture (`t01`, `t02`, `t04`, `t05`, `t07`) se describen por su papel (`…_de_la_segunda_tarea_de_la_celda`, `…_de_la_tarea_duena_de_la_seccion`, `test_fx3_aprobado_t01_rechaza_citando_el_critical_de_la_fase_1` → `test_aprobado_mira_el_intento_mas_alto_de_las_secciones_que_citan_la_tarea_y_no_el_global`, `test_m2b_gaps_de_t04_…` → `test_gaps_sin_seccion_propia_…`); `…_queda_en_t21` → `…_queda_en_el_ledger_de_la_remediacion` (consola y statusline); `test_csp_…_decidida_en_t03` → `test_csp_…_decidida`; `test_fixture_f1_dispara_lente_c_con_tipo_flujo` → `test_el_brief_real_de_task_brief_dispara_lente_c_con_tipo_flujo`; `test_f3fix3_gap133_check_…` → `test_check_…`; `test_statusline_caNN_en_curso_…` → `test_statusline_en_curso_…`. Las etiquetas de hallazgo de revisión (`b2`, `c1`, `ai1`, `d1`, `cd`, `a2`, `bnota`, `d01`…) se quitan como el resto de la historia.

### Ficheros

| Antes | Después |
|---|---|
| `tests/test_panel_fix1.py` | `tests/test_panel_limpieza_de_la_exportacion_y_recorte_anonimizado.py` |
| `tests/test_panel_fix2.py` | `tests/test_panel_api_servida_sin_datos_personales_y_rutas_cerradas.py` |
| `tests/test_panel_fix3.py` | `tests/test_panel_saneado_servido_por_lista_blanca.py` |
| `tests/test_panel_fix4.py` | `tests/test_panel_contrato_del_saneado_y_topes_tras_anonimizar.py` |
| `tests/test_panel_memoria_fix1.py` | `tests/test_panel_memoria_saneado_cupos_y_cache.py` |
| `tests/test_agent_activity_fix24.py` | `tests/test_agent_activity_linea_cortada_sello_y_vista.py` |
| `tests/test_agent_activity_fix25.py` | `tests/test_agent_activity_prefijo_real_pliegues_y_firma_bajo_cerrojo.py` |
| `tests/test_statusline_scan_fix18.py` | `tests/test_statusline_scan_lineal_bajo_el_tope.py` |

### Funciones

`skills/adversarial-review/scripts/test_review_lens_select.py` (9)

| Antes | Después |
|---|---|
| `test_f2_d01_minified_bundle_scans_text_linearly` | `test_minified_bundle_scans_text_linearly` |
| `test_fix1_files_conserva_prefijo_punto_solo_quita_dot_slash` | `test_files_conserva_prefijo_punto_solo_quita_dot_slash` |
| `test_fix1_git_roto_no_es_fuera_de_repo_y_falla_cerrado` | `test_git_roto_no_es_fuera_de_repo_y_falla_cerrado` |
| `test_fix1_linea_anadida_que_empieza_por_mas_mas_no_es_cabecera` | `test_linea_anadida_que_empieza_por_mas_mas_no_es_cabecera` |
| `test_fix1_repo_sin_commits_no_rompe` | `test_repo_sin_commits_no_rompe` |
| `test_fix1_revision_no_dict_avisa_y_degrada_a_auto` | `test_revision_no_dict_avisa_y_degrada_a_auto` |
| `test_fix1_ruta_anclada_a_inicio_de_token_y_sin_prosa_ni_docs` | `test_ruta_anclada_a_inicio_de_token_y_sin_prosa_ni_docs` |
| `test_fix1_ruta_no_ascii_con_quotepath_por_defecto` | `test_ruta_no_ascii_con_quotepath_por_defecto` |
| `test_fixture_f1_dispara_lente_c_con_tipo_flujo` | `test_el_brief_real_de_task_brief_dispara_lente_c_con_tipo_flujo` |

`skills/code-health/scripts/test_code_health.py` (28)

| Antes | Después |
|---|---|
| `test_fix1_gap12_la_cli_permite_quitar_o_cambiar_el_tope_por_ventana` | `test_la_cli_permite_quitar_o_cambiar_el_tope_por_ventana` |
| `test_fix1_gap13_las_carpetas_ocultas_versionadas_se_cuentan_y_avisan` | `test_las_carpetas_ocultas_versionadas_se_cuentan_y_avisan` |
| `test_fix1_gap17_un_fichero_enorme_se_omite_y_lineas_codigo_respeta_el_plazo` | `test_un_fichero_enorme_se_omite_y_lineas_codigo_respeta_el_plazo` |
| `test_fix1_gap18_con_el_plazo_vencido_los_duplicados_no_se_dan_como_cero` | `test_con_el_plazo_vencido_los_duplicados_no_se_dan_como_cero` |
| `test_fix1_gap18_el_tope_por_ventana_no_pierde_la_duplicacion_entre_ficheros` | `test_el_tope_por_ventana_no_pierde_la_duplicacion_entre_ficheros` |
| `test_fix1_gap5_baseline_parcial_contra_completo_no_es_comparable_en_los_dos_sentidos` | `test_baseline_parcial_contra_completo_no_es_comparable_en_los_dos_sentidos` |
| `test_fix1_gap5_la_cli_avisa_de_la_comparacion_parcial` | `test_la_cli_avisa_de_la_comparacion_parcial` |
| `test_fix1_gap6_el_tope_de_pares_es_un_parametro_y_el_aviso_lo_cita` | `test_el_tope_de_pares_es_un_parametro_y_el_aviso_lo_cita` |
| `test_fix1_gap6_la_memoria_del_emparejado_esta_acotada_con_copias_de_una_plantilla` | `test_la_memoria_del_emparejado_esta_acotada_con_copias_de_una_plantilla` |
| `test_fix1_gap7_git_blame_respeta_el_plazo_y_lo_declara` | `test_git_blame_respeta_el_plazo_y_lo_declara` |
| `test_fix2_gap2_dos_parciales_con_distinta_cobertura_no_son_comparables` | `test_dos_parciales_con_distinta_cobertura_no_son_comparables` |
| `test_fix2_gap2_la_cli_avisa_cuando_los_dos_son_parciales_con_distinta_cobertura` | `test_la_cli_avisa_cuando_los_dos_son_parciales_con_distinta_cobertura` |
| `test_fix2_gap3_los_L_del_blame_se_trocean_y_todas_las_edades_se_calculan` | `test_los_L_del_blame_se_trocean_y_todas_las_edades_se_calculan` |
| `test_fix2_gap3_un_blame_cortado_o_con_oserror_marca_parcial_y_avisa` | `test_un_blame_cortado_o_con_oserror_marca_parcial_y_avisa` |
| `test_fix2_gap3_un_fichero_sin_seguimiento_no_es_un_informe_parcial` | `test_un_fichero_sin_seguimiento_no_es_un_informe_parcial` |
| `test_fix2_gap4_los_pares_del_mismo_fichero_cuentan_para_el_tope` | `test_los_pares_del_mismo_fichero_cuentan_para_el_tope` |
| `test_fix2_gap4_sin_tope_por_ventana_el_plazo_acota_tambien_el_doble_bucle` | `test_sin_tope_por_ventana_el_plazo_acota_tambien_el_doble_bucle` |
| `test_fix3_gap6_dos_parciales_con_la_misma_cobertura_pero_distinto_motivo_no_son_comparables` | `test_dos_parciales_con_la_misma_cobertura_pero_distinto_motivo_no_son_comparables` |
| `test_fix3_gap6_un_informe_completo_declara_motivos_vacios` | `test_un_informe_completo_declara_motivos_vacios` |
| `test_fix3_gap7_un_blame_con_error_se_reintenta_por_linea_y_lo_que_queda_marca_parcial` | `test_un_blame_con_error_se_reintenta_por_linea_y_lo_que_queda_marca_parcial` |
| `test_fix4_gap5_la_numeracion_de_lineas_es_la_de_git_aunque_haya_x0c_o_x1c` | `test_la_numeracion_de_lineas_es_la_de_git_aunque_haya_x0c_o_x1c` |
| `test_fix4_gap5_leer_numera_como_git` | `test_leer_numera_como_git` |
| `test_fix5_gap8_crlf_y_lf_no_son_parciales` | `test_crlf_y_lf_no_son_parciales` |
| `test_fix5_gap8_un_fichero_con_separador_solo_cr_marca_el_informe_parcial_con_aviso` | `test_un_fichero_con_separador_solo_cr_marca_el_informe_parcial_con_aviso` |
| `test_fix6_gap14_cr_doble_o_suelto_dentro_de_una_linea_con_lf_no_marca_parcial` | `test_cr_doble_o_suelto_dentro_de_una_linea_con_lf_no_marca_parcial` |
| `test_fix6_gap14_un_fichero_solo_cr_sigue_siendo_parcial` | `test_un_fichero_solo_cr_sigue_siendo_parcial` |
| `test_h37_sin_comentario_igual_que_antes_en_el_codigo_del_repo` | `test_sin_comentario_igual_que_antes_en_el_codigo_del_repo` |
| `test_h37_sin_comentario_no_recorre_las_lineas_sin_marcador_ni_comillas` | `test_sin_comentario_no_recorre_las_lineas_sin_marcador_ni_comillas` |

`skills/jira-sync/scripts/test_jira_flow.py` (11)

| Antes | Después |
|---|---|
| `test_fx2_aprobado_t02_rechaza_por_la_misma_fila_combinada` | `test_aprobado_de_la_otra_tarea_de_la_celda_rechaza_por_la_misma_fila_combinada` |
| `test_fx2_aprobado_t04_rechaza_por_la_fila_combinada_pendiente` | `test_aprobado_rechaza_por_la_fila_combinada_pendiente` |
| `test_fx2_aprobado_t05_no_se_bloquea_por_el_critical_de_otras_tareas` | `test_aprobado_no_se_bloquea_por_el_critical_de_otras_tareas` |
| `test_fx2_gaps_fila_combinada_aparece_en_el_brief_de_t04` | `test_gaps_fila_combinada_aparece_en_el_brief_de_la_segunda_tarea_de_la_celda` |
| `test_fx2_gaps_fila_combinada_aparece_tambien_en_el_brief_de_t02` | `test_gaps_fila_combinada_aparece_tambien_en_el_brief_de_la_primera_tarea_de_la_celda` |
| `test_fx3_aprobado_t01_rechaza_citando_el_critical_de_la_fase_1` | `test_aprobado_mira_el_intento_mas_alto_de_las_secciones_que_citan_la_tarea_y_no_el_global` |
| `test_fx3_aprobado_t04_usa_su_propio_intento_2_sin_gaps` | `test_aprobado_usa_su_propio_intento_sin_gaps_aunque_otra_fase_tenga_un_critical` |
| `test_fxp_aprobado_t04_rechaza_por_el_critical_cruzado_de_otra_seccion_del_mismo_intento` | `test_aprobado_rechaza_por_el_critical_cruzado_de_otra_seccion_del_mismo_intento` |
| `test_fxp_aprobado_t05_no_se_bloquea_por_el_critical_cruzado_de_otra_tarea` | `test_aprobado_no_se_bloquea_por_el_critical_cruzado_de_otra_tarea` |
| `test_fxp_aprobado_t07_rechaza_por_el_mismo_critical_cruzado` | `test_aprobado_de_la_tarea_duena_de_la_seccion_rechaza_por_el_mismo_critical_cruzado` |
| `test_m2b_gaps_de_t04_elige_la_ultima_seccion_ajena_no_la_primera` | `test_gaps_sin_seccion_propia_elige_la_ultima_seccion_ajena_no_la_primera` |

`skills/knowledge-services/scripts/test_knowledge_sync.py` (14)

| Antes | Después |
|---|---|
| `test_f3fix3_gap133_check_imprime_el_veredicto_incompleto_y_sale_no_cero` | `test_check_imprime_el_veredicto_incompleto_y_sale_no_cero` |
| `test_f3fix3_gap133_check_sin_desfase_sigue_saliendo_cero` | `test_check_sin_desfase_sigue_saliendo_cero` |
| `test_fix1_4_avisos_grupo_sin_backend_nunca_bloquea` | `test_avisos_grupo_sin_backend_nunca_bloquea` |
| `test_fix1_4_avisos_grupo_sin_backend_recorre_los_que_avisan_y_sale_0` | `test_avisos_grupo_sin_backend_recorre_los_que_avisan_y_sale_0` |
| `test_fix1_4_setup_no_invoca_scripts_por_ruta_relativa_del_repo` | `test_setup_no_invoca_scripts_por_ruta_relativa_del_repo` |
| `test_fix1_4_sin_backend_fuera_de_avisos_grupo_es_error_de_uso` | `test_sin_backend_fuera_de_avisos_grupo_es_error_de_uso` |
| `test_fix2_22_avisos_grupo_sanea_el_id_del_backend` | `test_avisos_grupo_sanea_el_id_del_backend` |
| `test_fix4_gap72_causa_con_ansi_del_adaptador_se_sanea_antes_de_imprimirla` | `test_causa_con_ansi_del_adaptador_se_sanea_antes_de_imprimirla` |
| `test_fix4_gap77_propose_config_delega_en_la_funcion_opcional_del_adaptador` | `test_propose_config_delega_en_la_funcion_opcional_del_adaptador` |
| `test_fix4_gap77_propose_config_en_un_backend_que_no_la_define_lo_dice_sin_traceback` | `test_propose_config_en_un_backend_que_no_la_define_lo_dice_sin_traceback` |
| `test_fix5_gap93_la_causa_sanea_bidi_separadores_unicode_y_c1` | `test_la_causa_sanea_bidi_separadores_unicode_y_c1` |
| `test_t14_gap25_avisos_grupo_json_sin_backend_sale_en_ascii` | `test_avisos_grupo_json_sin_backend_sale_en_ascii` |
| `test_t14_gap25_la_causa_sanea_cc_cf_zl_zp_completos` | `test_la_causa_sanea_cc_cf_zl_zp_completos` |
| `test_t41_el_cargador_no_guarda_lista_de_retirados` | `test_el_cargador_no_guarda_lista_de_retirados` |

`tests/test_panel_memoria_saneado_cupos_y_cache.py` (27)

| Antes | Después |
|---|---|
| `test_f4_10_una_bandeja_demasiado_larga_se_recorta_antes_de_dejar_la_respuesta_no_disponible` | `test_una_bandeja_demasiado_larga_se_recorta_antes_de_dejar_la_respuesta_no_disponible` |
| `test_f4_10_una_url_que_anonimizar_alarga_se_descarta_y_la_pagina_sigue_valida` | `test_una_url_que_anonimizar_alarga_se_descarta_y_la_pagina_sigue_valida` |
| `test_f4_1_el_correo_en_iniciativa_y_sucesor_no_sale_en_claro_y_los_ids_cerrados_quedan` | `test_el_correo_en_iniciativa_y_sucesor_no_sale_en_claro_y_los_ids_cerrados_quedan` |
| `test_f4_1_el_servidor_no_sirve_el_correo` | `test_el_servidor_no_sirve_el_correo` |
| `test_f4_1_la_copia_exportada_no_lleva_el_correo_en_ningun_campo` | `test_la_copia_exportada_no_lleva_el_correo_en_ningun_campo` |
| `test_f4_3_la_pagina_avisa_de_lista_incompleta_y_nunca_dice_sin_sesiones` | `test_la_pagina_avisa_de_lista_incompleta_y_nunca_dice_sin_sesiones` |
| `test_f4_3_mas_de_128_ficheros_siguen_mostrando_sesiones` | `test_mas_de_128_ficheros_siguen_mostrando_sesiones` |
| `test_f4_3_un_frontmatter_roto_no_borra_las_sesiones_legibles` | `test_un_frontmatter_roto_no_borra_las_sesiones_legibles` |
| `test_f4_4_la_pagina_dice_host_no_local_y_no_enlaza_un_host_externo` | `test_la_pagina_dice_host_no_local_y_no_enlaza_un_host_externo` |
| `test_f4_4_la_url_de_interfaz_solo_se_ofrece_si_el_host_es_local` | `test_la_url_de_interfaz_solo_se_ofrece_si_el_host_es_local` |
| `test_f4_5_la_pagina_dice_se_muestran_n_de_m_y_si_la_lectura_es_incompleta` | `test_la_pagina_dice_se_muestran_n_de_m_y_si_la_lectura_es_incompleta` |
| `test_f4_5_ningun_grupo_se_queda_sin_cupo_y_el_recorte_se_declara` | `test_ningun_grupo_se_queda_sin_cupo_y_el_recorte_se_declara` |
| `test_f4_6_el_tipo_y_la_categoria_alargados_por_anonimizar_siguen_dentro_del_tope_de_la_pagina` | `test_el_tipo_y_la_categoria_alargados_por_anonimizar_siguen_dentro_del_tope_de_la_pagina` |
| `test_f4_6_los_separadores_unicode_son_controles` | `test_los_separadores_unicode_son_controles` |
| `test_f4_6_un_id_duplicado_es_una_sola_fila_y_un_aviso` | `test_un_id_duplicado_es_una_sola_fila_y_un_aviso` |
| `test_f4_6_un_sucesor_largo_o_con_controles_se_sanea_y_se_recorta` | `test_un_sucesor_largo_o_con_controles_se_sanea_y_se_recorta` |
| `test_f4_6_un_sustituto_de_mas_de_16_etiquetas_no_invalida_la_pagina` | `test_un_sustituto_de_mas_de_16_etiquetas_no_invalida_la_pagina` |
| `test_f4_6_una_fecha_de_entrada_con_digitos_unicode_o_imposible_es_sin_datos` | `test_una_fecha_de_entrada_con_digitos_unicode_o_imposible_es_sin_datos` |
| `test_f4_6_una_fecha_imposible_o_con_digitos_unicode_en_el_manifiesto_es_sin_datos` | `test_una_fecha_imposible_o_con_digitos_unicode_en_el_manifiesto_es_sin_datos` |
| `test_f4_7_la_pagina_dice_al_menos_si_es_parcial` | `test_la_pagina_dice_al_menos_si_es_parcial` |
| `test_f4_7_un_listado_completo_no_es_parcial` | `test_un_listado_completo_no_es_parcial` |
| `test_f4_7_un_listado_truncado_marca_la_fecha_como_parcial` | `test_un_listado_truncado_marca_la_fecha_como_parcial` |
| `test_f4_8_con_recorte_el_filtro_de_area_dice_que_cuenta_solo_lo_mostrado` | `test_con_recorte_el_filtro_de_area_dice_que_cuenta_solo_lo_mostrado` |
| `test_f4_9_la_pagina_reintenta_sola_si_el_servidor_aun_calcula` | `test_la_pagina_reintenta_sola_si_el_servidor_aun_calcula` |
| `test_f4_9_la_primera_peticion_responde_calculando_sin_esperar_y_luego_sirve_los_datos` | `test_la_primera_peticion_responde_calculando_sin_esperar_y_luego_sirve_los_datos` |
| `test_f4_9_un_recalculo_fallido_conserva_la_ultima_buena` | `test_un_recalculo_fallido_conserva_la_ultima_buena` |
| `test_f4_9_vencida_la_cache_sirve_la_vieja_con_un_solo_calculo_a_la_vez` | `test_vencida_la_cache_sirve_la_vieja_con_un_solo_calculo_a_la_vez` |

`tests/test_panel_large_roadmaps.py` (17)

| Antes | Después |
|---|---|
| `test_fix1_b2_con_140_carpetas_no_desaparecen_las_mas_nuevas` | `test_con_140_carpetas_no_desaparecen_las_mas_nuevas` |
| `test_fix1_b2_list_names_ordena_antes_de_cortar` | `test_list_names_ordena_antes_de_cortar` |
| `test_fix1_c1_resumen_con_miles_de_espacios_no_bloquea` | `test_resumen_con_miles_de_espacios_no_bloquea` |
| `test_fix2_ai1_con_140_carpetas_las_mas_nuevas_se_pueden_revisar` | `test_con_140_carpetas_las_mas_nuevas_se_pueden_revisar` |
| `test_fix2_c1_el_recuento_de_omitidas_no_toca_el_disco` | `test_el_recuento_de_omitidas_no_toca_el_disco` |
| `test_fix2_cd_los_topes_reales_estan_documentados` | `test_los_topes_reales_estan_documentados` |
| `test_fix2_d1_miles_de_carpetas_sin_ledger_no_se_recorren_enteras` | `test_miles_de_carpetas_sin_ledger_no_se_recorren_enteras` |
| `test_fix3_a2_no_se_lee_ninguna_de_las_76_omitidas` | `test_no_se_lee_ninguna_de_las_76_omitidas` |
| `test_fix3_b2_omitidas_solo_carpetas_de_iniciativa_por_nombre` | `test_omitidas_solo_carpetas_de_iniciativa_por_nombre` |
| `test_fix3_b_progreso_no_se_queda_vacio_con_muchas_carpetas_nuevas_sin_ledger` | `test_progreso_no_se_queda_vacio_con_muchas_carpetas_nuevas_sin_ledger` |
| `test_h17_cartera_recorta_las_mas_antiguas_y_lo_dice` | `test_cartera_recorta_las_mas_antiguas_y_lo_dice` |
| `test_h17_la_pagina_de_iniciativas_dice_cuantas_antiguas_quedan_fuera` | `test_la_pagina_de_iniciativas_dice_cuantas_antiguas_quedan_fuera` |
| `test_h18_progreso_sin_too_large_falso_y_de_la_mas_nueva_a_la_mas_antigua` | `test_progreso_sin_too_large_falso_y_de_la_mas_nueva_a_la_mas_antigua` |
| `test_h19_continuar_y_revisar_un_plan_grande_o_de_via_rapida` | `test_continuar_y_revisar_un_plan_grande_o_de_via_rapida` |
| `test_h19_la_consola_explica_los_errores_del_plan` | `test_la_consola_explica_los_errores_del_plan` |
| `test_h20_http_un_plan_creado_tras_arrancar_se_sirve_y_su_api_responde` | `test_http_un_plan_creado_tras_arrancar_se_sirve_y_su_api_responde` |
| `test_h20_un_plan_creado_tras_arrancar_tiene_pagina` | `test_un_plan_creado_tras_arrancar_tiene_pagina` |

`tests/test_panel_memoria_ui.py` (12)

| Antes | Después |
|---|---|
| `test_ca22_grafico_y_tabla_por_tipo_y_estado_con_filtro_de_area_por_teclado` | `test_grafico_y_tabla_por_tipo_y_estado_con_filtro_de_area_por_teclado` |
| `test_ca22_sin_memoria_incrustada_o_invalida_lo_dice` | `test_sin_memoria_incrustada_o_invalida_lo_dice` |
| `test_ca23_bandeja_en_solo_lectura_sin_botones_ni_formularios` | `test_bandeja_en_solo_lectura_sin_botones_ni_formularios` |
| `test_ca24_linea_de_tiempo_por_fecha_con_cadena_y_vigente_en_texto` | `test_linea_de_tiempo_por_fecha_con_cadena_y_vigente_en_texto` |
| `test_ca25_el_texto_hostil_entra_por_textcontent` | `test_el_texto_hostil_entra_por_textcontent` |
| `test_ca25_exportado_el_grafo_tiene_las_aristas_de_related_json_y_ningun_nodo_a_dos_saltos` | `test_exportado_el_grafo_tiene_las_aristas_de_related_json_y_ningun_nodo_a_dos_saltos` |
| `test_ca25_servido_usa_la_operacion_related_de_api_memory` | `test_servido_usa_la_operacion_related_de_api_memory` |
| `test_ca26_backend_no_configurado_y_ui_url_declarada` | `test_backend_no_configurado_y_ui_url_declarada` |
| `test_ca26_backends_con_fecha_de_la_fuente_sin_datos_y_sin_enlace_inventado` | `test_backends_con_fecha_de_la_fuente_sin_datos_y_sin_enlace_inventado` |
| `test_ca27_journal_con_continuidad_y_etiqueta_citas_no_instrucciones` | `test_journal_con_continuidad_y_etiqueta_citas_no_instrucciones` |
| `test_ca27_sin_journal_lo_dice` | `test_sin_journal_lo_dice` |
| `test_t4143_fix1_gap10_sin_adaptador_con_aviso_y_situacion_antigua_sin_tumbar_la_pagina` | `test_sin_adaptador_con_aviso_y_situacion_antigua_sin_tumbar_la_pagina` |

`tests/test_panel_console_perf.py` (10)

| Antes | Después |
|---|---|
| `test_fix1_a4_una_ruta_lenta_no_bloquea_la_portada` | `test_una_ruta_lenta_no_bloquea_la_portada` |
| `test_fix1_b3_sin_consultar_sesiones_el_recuento_de_inicio_es_parcial` | `test_sin_consultar_sesiones_el_recuento_de_inicio_es_parcial` |
| `test_fix2_4_la_deuda_del_e2e_de_la_consola_queda_en_t21` | `test_la_deuda_del_e2e_de_la_consola_queda_en_el_ledger_de_la_remediacion` |
| `test_fix2_7_dos_planes_nuevos_a_la_vez_conservan_su_id` | `test_dos_planes_nuevos_a_la_vez_conservan_su_id` |
| `test_h32_el_progreso_sin_cambios_no_se_recalcula_en_cada_sondeo` | `test_el_progreso_sin_cambios_no_se_recalcula_en_cada_sondeo` |
| `test_h32_un_progreso_lento_no_bloquea_el_resto_de_rutas` | `test_un_progreso_lento_no_bloquea_el_resto_de_rutas` |
| `test_h33_el_resumen_no_relanza_los_cli_de_sesiones_nativas` | `test_el_resumen_no_relanza_los_cli_de_sesiones_nativas` |
| `test_h33_sin_cambios_el_descubrimiento_espacia_los_relanzamientos` | `test_sin_cambios_el_descubrimiento_espacia_los_relanzamientos` |
| `test_h34_el_catalogo_sigue_cargando_su_constructor_de_nuevo` | `test_el_catalogo_sigue_cargando_su_constructor_de_nuevo` |
| `test_h34_runtimes_cacheado_y_modulos_hermanos_cargados_una_vez` | `test_runtimes_cacheado_y_modulos_hermanos_cargados_una_vez` |

`tests/test_panel_inicio_ui.py` (6)

| Antes | Después |
|---|---|
| `test_ca01_estados_iguales_a_dashboard_json_y_la_ilegible_aparte` | `test_estados_iguales_a_dashboard_json_y_la_ilegible_aparte` |
| `test_ca02_avance_global_igual_a_la_suma_de_progress_report_y_el_ledger_grande_va_aparte` | `test_avance_global_igual_a_la_suma_de_progress_report_y_el_ledger_grande_va_aparte` |
| `test_ca03_sin_estimacion_no_suma_cero_y_la_procedencia_se_cuenta_por_tipo` | `test_sin_estimacion_no_suma_cero_y_la_procedencia_se_cuenta_por_tipo` |
| `test_ca04_servido_con_la_captura_desactivada_dice_como_activarla` | `test_servido_con_la_captura_desactivada_dice_como_activarla` |
| `test_ca04_servido_muestra_los_ultimos_eventos_con_enlace_a_agentes` | `test_servido_muestra_los_ultimos_eventos_con_enlace_a_agentes` |
| `test_ca04_sin_eventos_y_datos_fuera_de_forma_no_se_pintan` | `test_sin_eventos_y_datos_fuera_de_forma_no_se_pintan` |

`tests/test_panel_server.py` (4)

| Antes | Después |
|---|---|
| `test_t29_caracterizacion_del_saneado_publico_no_cambia_al_moverlo` | `test_caracterizacion_del_saneado_publico_no_cambia_al_moverlo` |
| `test_t29_ninguna_ruta_que_piden_las_paginas_desaparece_del_servidor` | `test_ninguna_ruta_que_piden_las_paginas_desaparece_del_servidor` |
| `test_t29_plan_inventory_sin_llamantes_se_retira` | `test_plan_inventory_sin_llamantes_se_retira` |
| `test_t29_serve_panel_es_transporte_y_revision_de_plan` | `test_serve_panel_es_transporte_y_revision_de_plan` |

`tests/test_plugin_panel.py` (3)

| Antes | Después |
|---|---|
| `test_t25_alias_del_launcher_conservan_su_descripcion_en_el_panel_real` | `test_alias_del_launcher_conservan_su_descripcion_en_el_panel_real` |
| `test_t25_alias_sin_launcher_no_inventa_descripcion` | `test_alias_sin_launcher_no_inventa_descripcion` |
| `test_t25_fix1_gap3_alias_del_launcher_conservan_su_titulo_en_el_panel_real` | `test_alias_del_launcher_conservan_su_titulo_en_el_panel_real` |

`tests/test_panel_data.py` (2)

| Antes | Después |
|---|---|
| `test_t4143_fix1_gap10_un_type_sin_adaptador_del_plugin_lo_dice` | `test_un_type_sin_adaptador_del_plugin_lo_dice` |
| `test_t41_un_type_sin_adaptador_y_activo_sale_configurado_sin_lista_de_retirados` | `test_un_type_sin_adaptador_y_activo_sale_configurado_sin_lista_de_retirados` |

`tests/test_panel_pages.py` (1)

| Antes | Después |
|---|---|
| `test_csp_solo_en_exportado_con_la_politica_decidida_en_t03` | `test_csp_solo_en_exportado_con_la_politica_decidida` |

`tests/test_agent_activity_linea_cortada_sello_y_vista.py` (5)

| Antes | Después |
|---|---|
| `test_gap12_un_pliegue_entre_las_dos_lecturas_no_hace_perder_eventos` | `test_un_pliegue_entre_las_dos_lecturas_no_hace_perder_eventos` |
| `test_gap1_un_append_tras_una_linea_cortada_no_corrompe_la_cola` | `test_un_append_tras_una_linea_cortada_no_corrompe_la_cola` |
| `test_gap1_una_linea_intermedia_que_no_es_una_cortada_reconocible_sigue_fallando_cerrado` | `test_una_linea_intermedia_que_no_es_una_cortada_reconocible_sigue_fallando_cerrado` |
| `test_gap2_editar_dev_json_caduca_una_ventana_cuyo_start_sigue_en_la_cola` | `test_editar_dev_json_caduca_una_ventana_cuyo_start_sigue_en_la_cola` |
| `test_gap3_la_vista_recorta_a_500_como_el_pliegue` | `test_la_vista_recorta_a_500_como_el_pliegue` |

`tests/test_agent_activity_prefijo_real_pliegues_y_firma_bajo_cerrojo.py` (8)

| Antes | Después |
|---|---|
| `test_t23_fix25_gap1_lo_que_no_es_un_prefijo_de_json_sigue_fallando_cerrado` | `test_lo_que_no_es_un_prefijo_de_json_sigue_fallando_cerrado` |
| `test_t23_fix25_gap1_todo_corte_de_una_linea_real_es_un_prefijo_y_la_linea_entera_no` | `test_todo_corte_de_una_linea_real_es_un_prefijo_y_la_linea_entera_no` |
| `test_t23_fix25_gap1_un_prefijo_real_cortado_no_bloquea_la_cola` | `test_un_prefijo_real_cortado_no_bloquea_la_cola` |
| `test_t23_fix25_gap1_una_linea_cortada_intermedia_se_descarta_sin_depender_del_orden_de_claves` | `test_una_linea_cortada_intermedia_se_descarta_sin_depender_del_orden_de_claves` |
| `test_t23_fix25_gap2_dos_pliegues_entre_las_lecturas_no_reaplican_filas` | `test_dos_pliegues_entre_las_lecturas_no_reaplican_filas` |
| `test_t23_fix25_gap3_el_pliegue_tambien_usa_la_firma_vigente_bajo_el_cerrojo` | `test_el_pliegue_tambien_usa_la_firma_vigente_bajo_el_cerrojo` |
| `test_t23_fix25_gap3_el_sello_usa_la_firma_revalidada_bajo_el_cerrojo` | `test_el_sello_usa_la_firma_revalidada_bajo_el_cerrojo` |
| `test_t23_fix25_gap4_el_append_no_reabre_el_fichero_dentro_del_cerrojo` | `test_el_append_no_reabre_el_fichero_dentro_del_cerrojo` |

`tests/test_agent_activity_tail.py` (2)

| Antes | Después |
|---|---|
| `test_fix20_la_espera_del_cerrojo_cuenta_desde_que_acaba_la_preparacion_sin_cerrojo` | `test_la_espera_del_cerrojo_cuenta_desde_que_acaba_la_preparacion_sin_cerrojo` |
| `test_fix24_d2_rafaga_con_la_cola_cerca_del_umbral_el_pliegue_cae_dentro_de_la_rafaga` | `test_rafaga_con_la_cola_cerca_del_umbral_el_pliegue_cae_dentro_de_la_rafaga` |

`tests/test_audit_console.py` (2)

| Antes | Después |
|---|---|
| `test_p1_oversized_approval_is_not_scrubbed_under_the_session_lock` | `test_oversized_approval_is_not_scrubbed_under_the_session_lock` |
| `test_p2_pipe_reader_uses_bounded_buffer_fills` | `test_pipe_reader_uses_bounded_buffer_fills` |

`tests/test_control_center_http.py` (1)

| Antes | Después |
|---|---|
| `test_t21_cookie_is_scoped_by_port_so_two_consoles_do_not_overwrite_each_other` | `test_cookie_is_scoped_by_port_so_two_consoles_do_not_overwrite_each_other` |

`tests/test_statusline_cache.py` (10)

| Antes | Después |
|---|---|
| `test_fix1_d1_b2_cada_campo_se_lee_en_su_grupo_y_la_entrada_identica_acierta` | `test_cada_campo_se_lee_en_su_grupo_y_la_entrada_identica_acierta` |
| `test_fix2_b3_llaves_dentro_de_cadenas_dan_lo_mismo_que_python` | `test_llaves_dentro_de_cadenas_dan_lo_mismo_que_python` |
| `test_fix2_d_el_payload_real_con_current_usage_usa_el_atajo` | `test_el_payload_real_con_current_usage_usa_el_atajo` |
| `test_fix3_2_una_entrada_enorme_no_se_escanea_y_acierta_en_cache` | `test_una_entrada_enorme_no_se_escanea_y_acierta_en_cache` |
| `test_fix3_3_un_numero_que_no_es_el_texto_mas_corto_redondea_como_python` | `test_un_numero_que_no_es_el_texto_mas_corto_redondea_como_python` |
| `test_fix3_4_json_invalido_no_se_pinta_desde_bash` | `test_json_invalido_no_se_pinta_desde_bash` |
| `test_fix3_8_la_deuda_de_la_ruta_corta_8_3_queda_en_t21` | `test_la_deuda_de_la_ruta_corta_8_3_queda_en_el_ledger_de_la_remediacion` |
| `test_h39_bash_pinta_lo_mismo_que_python_y_reutiliza_la_cache` | `test_bash_pinta_lo_mismo_que_python_y_reutiliza_la_cache` |
| `test_t21_a_redirected_dot_claude_still_blocks_the_cache` | `test_a_redirected_dot_claude_still_blocks_the_cache` |
| `test_t21_cache_is_written_when_the_root_is_an_8_3_short_path` | `test_cache_is_written_when_the_root_is_an_8_3_short_path` |

`tests/test_session_context.py` (20)

| Antes | Después |
|---|---|
| `test_fix1_a5_ningun_documento_cita_el_matcher_sin_clear` | `test_ningun_documento_cita_el_matcher_sin_clear` |
| `test_fix1_b4_memoria_agrupa_al_final_solo_las_completas_de_verdad` | `test_memoria_agrupa_al_final_solo_las_completas_de_verdad` |
| `test_fix1_memoria_no_desaparece_si_la_en_curso_no_tiene_aciertos` | `test_memoria_no_desaparece_si_la_en_curso_no_tiene_aciertos` |
| `test_h14_compose_con_ledgers_grandes_y_dos_activas_reinyecta_el_journal` | `test_compose_con_ledgers_grandes_y_dos_activas_reinyecta_el_journal` |
| `test_h27_session_start_de_claude_reinyecta_tras_clear` | `test_session_start_de_claude_reinyecta_tras_clear` |
| `test_h28_compose_lee_cada_ledger_y_usage_state_una_sola_vez` | `test_compose_lee_cada_ledger_y_usage_state_una_sola_vez` |
| `test_h28_compose_lee_el_corpus_de_la_memoria_una_sola_vez` | `test_compose_lee_el_corpus_de_la_memoria_una_sola_vez` |
| `test_h48_memoria_consulta_primero_la_iniciativa_en_curso` | `test_memoria_consulta_primero_la_iniciativa_en_curso` |
| `test_h48_pie_de_memoria_sin_ruta_absoluta` | `test_pie_de_memoria_sin_ruta_absoluta` |
| `test_t20_runtime_claude_solo_trae_la_cabecera_del_indice` | `test_runtime_claude_solo_trae_la_cabecera_del_indice` |
| `test_t20_runtime_codex_y_runtime_opencode_conservan_el_indice_completo` | `test_runtime_codex_y_runtime_opencode_conservan_el_indice_completo` |
| `test_t20_runtime_sesion_indice_false_sigue_mandando` | `test_runtime_sesion_indice_false_sigue_mandando` |
| `test_t25_fix1_gap1_golden_lf_y_stdout_crlf_normalizado` | `test_golden_lf_y_stdout_crlf_normalizado` |
| `test_t25_fix1_gap1_log_de_prompts_del_fixture_igual_en_todas_las_plataformas` | `test_log_de_prompts_del_fixture_igual_en_todas_las_plataformas` |
| `test_t25_fix1_gap2_cambiar_una_description_no_rompe_el_golden` | `test_cambiar_una_description_no_rompe_el_golden` |
| `test_t25_fix1_gap2_el_bloque_del_indice_es_la_salida_de_skill_index` | `test_el_bloque_del_indice_es_la_salida_de_skill_index` |
| `test_t25_fix1_gap2_el_golden_caza_un_cambio_de_composicion` | `test_el_golden_caza_un_cambio_de_composicion` |
| `test_t25_fix1_gap2_el_golden_no_congela_el_catalogo` | `test_el_golden_no_congela_el_catalogo` |
| `test_t25_fix1_gap4_sin_bash_env_de_no_usa_bash_none` | `test_sin_bash_env_de_no_usa_bash_none` |
| `test_t25_golden_del_contexto_cubre_los_30_casos` | `test_golden_del_contexto_cubre_los_30_casos` |

`tests/test_hook_processes.py` (17)

| Antes | Después |
|---|---|
| `test_fix1_a6_flows_describen_los_hooks_reales` | `test_flows_describen_los_hooks_reales` |
| `test_fix1_b4_un_prompt_enorme_se_recorta_y_no_se_descarta` | `test_un_prompt_enorme_se_recorta_y_no_se_descarta` |
| `test_fix1_b4_utf8_invalido_se_lee_con_reemplazo` | `test_utf8_invalido_se_lee_con_reemplazo` |
| `test_fix1_b5_el_supervisor_conserva_el_codigo_original_si_no_marca` | `test_el_supervisor_conserva_el_codigo_original_si_no_marca` |
| `test_fix1_bnota_subagent_stop_no_se_calla_por_la_linea_del_ledger` | `test_subagent_stop_no_se_calla_por_la_linea_del_ledger` |
| `test_fix2_5_el_ultimo_estado_de_subagent_stop_no_se_versiona` | `test_el_ultimo_estado_de_subagent_stop_no_se_versiona` |
| `test_fix2_6_un_prompt_de_varios_mib_lleno_de_secretos_se_captura_rapido_y_redactado` | `test_un_prompt_de_varios_mib_lleno_de_secretos_se_captura_rapido_y_redactado` |
| `test_fix2_9_observability_nombra_la_captura_real` | `test_observability_nombra_la_captura_real` |
| `test_fix3_1_la_ventana_que_encoge_no_deja_ver_un_secreto_cortado` | `test_la_ventana_que_encoge_no_deja_ver_un_secreto_cortado` |
| `test_fix3_1_pem_largo_sin_end_en_la_ventana_no_deja_ver_el_begin` | `test_pem_largo_sin_end_en_la_ventana_no_deja_ver_el_begin` |
| `test_fix3_7_un_turno_de_31_mib_se_captura_recortado` | `test_un_turno_de_31_mib_se_captura_recortado` |
| `test_h29_con_un_descendiente_vivo_la_limpieza_sigue` | `test_con_un_descendiente_vivo_la_limpieza_sigue` |
| `test_h29_sin_python_de_limpieza_cuando_el_job_queda_vacio` | `test_sin_python_de_limpieza_cuando_el_job_queda_vacio` |
| `test_h30_subagent_stop_sin_activas_no_emite` | `test_subagent_stop_sin_activas_no_emite` |
| `test_h30_subagent_stop_sin_bash_misma_salida_y_con_debounce` | `test_subagent_stop_sin_bash_misma_salida_y_con_debounce` |
| `test_h31_la_captura_ligera_respeta_private_y_el_opt_out` | `test_la_captura_ligera_respeta_private_y_el_opt_out` |
| `test_h31_user_prompt_submit_captura_sin_cargar_journal_py` | `test_user_prompt_submit_captura_sin_cargar_journal_py` |

`tests/test_hooks_shell.py` (5)

| Antes | Después |
|---|---|
| `test_fix1_12_todo_find_de_setup_excluye_los_temporales_de_jobs` | `test_todo_find_de_setup_excluye_los_temporales_de_jobs` |
| `test_h14_session_context_two_active_inject_only_the_initiative_in_progress` | `test_session_context_two_active_inject_only_the_initiative_in_progress` |
| `test_statusline_ca01_en_curso_varias_activas_marca_la_del_marcador_abierto` | `test_statusline_en_curso_varias_activas_marca_la_del_marcador_abierto` |
| `test_statusline_ca02_en_curso_sin_marcador_marca_el_tasks_md_mas_reciente` | `test_statusline_en_curso_sin_marcador_marca_el_tasks_md_mas_reciente` |
| `test_statusline_ca03_en_curso_una_sola_activa_salida_identica_sin_flecha` | `test_statusline_en_curso_una_sola_activa_salida_identica_sin_flecha` |

`tests/test_hooks_config.py` (2)

| Antes | Después |
|---|---|
| `test_t25_fix1_gap5_conventions_describen_la_suite_de_hooks_como_es` | `test_conventions_describen_la_suite_de_hooks_como_es` |
| `test_t25_los_cuatro_alias_shell_no_existen_y_conservan_su_identidad` | `test_los_cuatro_alias_shell_no_existen_y_conservan_su_identidad` |

## T-45 tanda C

Fecha: 2026-12-07 · Rama `feat/plugin-audit-2` · base de la tanda `853b734` (commit RED). Renombrado puro de 179 funciones en 33 ficheros de `tests/` (conocimiento: `test_knowledge_router.py` 18, `test_knowledge_find.py` 10, `test_knowledge_services.py` 9; ledger, roadmap, vía rápida, interop, guardarraíl, redacción y resto) y de 8 ficheros (`test_b2_fix1.py`, `test_redact_fix3.py`, `test_t42_fix1_roadmap_owner.py`, `test_t42_fix2_roadmap.py`, `test_phase3_review_contract.py`, y solo por nombre `test_docs_alignment_t21.py`, `test_fix9_plazos_inyectados.py`, `test_local_state_fix3.py`). Con el patrón `HISTORY` de la puerta no queda ninguna función ni fichero `.py` con nombre histórico en `tests/` (recuento: 0). Nodos de pytest de la tanda: 1.645 antes y 1.645 después (33 de ellos `serie`).

Commits: RED `853b734` (la puerta `FULLY_CLEAN` crece con `RENAMED_FILES_C` y `CLEAN_C`, 36 ficheros), GREEN `9aec6bd`. `rename_only.py 853b734 9aec6bd` → exit 1: 35 ficheros de test puros y 2 con cambio no puro, que son las dos excepciones de abajo (docstrings con la ruta del propio fichero). Comprobación complementaria: aplicar SOLO este mapa (funciones, ficheros y citas de ruta) al fuente de la base da los 40 ficheros del commit byte a byte, salvo `docs/agents/CONTRACTS.md` (cambio de selector de E18, abajo).

Puerta de E18 (`docs/agents/CONTRACTS.md`): elegía con `-k "router or f3fix1"` sobre `tests/test_knowledge_router.py tests/test_knowledge_services.py`: 45 nodos (los 41 del router, que casaban por el nombre del módulo, y 4 `test_f3fix1_*` de `test_knowledge_services.py`). Ahora: `tests/test_knowledge_router.py` entero más los 4 por `::` con su nombre nuevo (`test_el_contrato_de_adaptador_documenta_consultar`, `test_ningun_hook_invoca_el_nucleo_con_intent`, `test_doctor_md_cualifica_la_iniciativa_del_criterio`, `test_e18_declara_la_arista_de_lectura`). `--collect-only` antes y después: 45 y 45, y los nodos de antes con el mapa aplicado son exactamente los de después. La nota de la misma celda «va fuera del `-k`» pasa a «va fuera de esta puerta» (ya no hay `-k`).

Excepciones necesarias por referencia (no por conducta):

- el docstring de `tests/test_redact_corpus_de_no_regresion_y_coste_lineal.py` y el de `tests/test_local_state_one_posix_lock_type.py` citan su propia orden `Run: python -m pytest -q tests/<fichero>`; pasan a la ruta nueva (`rename_only.py` los marca no puros);
- fuera de los tests: el comentario de `agent-kits/shared/guardrail-check.py` (línea ~2785) y el docstring de `agent-kits/shared/ledger-lint.py` (línea ~882) citan la ruta del fichero renombrado; `tests/test_suites_no_pytest.py` nombra `test_redact_fix3.py` en dos conjuntos esperados (`rename_only.py` ya normaliza esas cadenas).

Sin tocar, a propósito: `tests/fixtures/plugin-audit-2-review-attempt2-phase3.md` (copia fechada fijada por SHA-256 que cita nombres viejos) y la aserción de `tests/test_review_phase_view_prose_contracts.py` que comprueba que esa fixture conserva `test_fix3_gap1_t21_conserva_medidas_y_traza_del_intento2` (es dato del cuerpo, no una referencia); los literales `test_b2_fix1.py` de `tests/test_test_names_by_behaviour.py` (ejemplos del patrón); el nombre de módulo `"redact_fix3"` que se pasa a `spec_from_file_location`; la prosa de historia de los docstrings, incluida la línea «Cada test nombra su gap: `test_b2_fix1_gapN_…`» del antiguo `test_b2_fix1.py`. `lint_plugin.py` da los mismos 16 avisos antes y después.

Nombres no derivados del prefijo: en `test_dev_cycle_split.py` `phase2`/`phase6` (los ficheros `phase2-planning.md` y `phase6-close.md`) pasan a `planning`/`close`/`closing`; `test_CLAUDE_FENCE_F1_*` → `test_CLAUDE_FENCE_*`; `test_gaps_a04_a05_phase3_…` → `test_review_phase_…`; `…_no_remite_a_p3` → `test_la_tabla_de_racionalizacion_no_remite_a_un_paso_por_numero`; `…_queda_como_deuda_en_t21` → `…_en_el_ledger_de_la_remediacion`; `test_fix3_gap1_t21_conserva_medidas_y_traza_del_intento2` → `test_la_evidencia_conserva_las_medidas_originales_y_la_correccion_las_revisadas`; `test_fix2_changelog_de_fase_1_recoge_los_cambios_del_intento_2` → `test_changelog_de_la_remediacion_recoge_exit_3_doctor_y_configuracion_git`; `test_fix4_idempotent` → `test_idempotent_on_the_apostrophe_and_slash_password_cases` (ya existe `test_idempotent_on_the_whole_corpus`); `…_de_t41_…` → `…_de_la_retirada_…`; `test_174_el_bullet_de_t11_…` → `test_el_bullet_de_la_tarea_de_ci_…`; `test_187_campos_changelog_de_t01_a_t11_…` → `test_campos_changelog_de_la_iniciativa_cortos_…`; `probe_p3`/`probe_p6_y_p4`, `m18`, `gap178` y las etiquetas de hallazgo (`a2`…`a4`, `a_m2`, `b01`, `b02`, `b3`, `b6`, `d2`, `a_f3_0N`, `b_f3_01`) se quitan como el resto de la historia.

Queda fuera del patrón y sin renombrar (no casa con `HISTORY`): `test_gap_a01_…`/`test_gap_a02_…`/`test_gap_a03_…` de `tests/test_integration_decoupling.py` y `test_fix3b_…` de `tests/test_native_guardrail_dispatch.py`.

### Ficheros

| Antes | Después |
|---|---|
| `tests/test_b2_fix1.py` | `tests/test_gate_de_cobertura_en_el_brief_y_commit_por_lista_blanca.py` |
| `tests/test_redact_fix3.py` | `tests/test_redact_corpus_de_no_regresion_y_coste_lineal.py` |
| `tests/test_t42_fix2_roadmap.py` | `tests/test_roadmap_la_prosa_y_el_panel_dicen_lo_que_hace_la_herramienta.py` |
| `tests/test_t42_fix1_roadmap_owner.py` | `tests/test_roadmap_dueno_unico_del_indice_y_cierre_del_ledger.py` |
| `tests/test_docs_alignment_t21.py` | `tests/test_docs_alignment_with_code_and_shipped_paths.py` |
| `tests/test_fix9_plazos_inyectados.py` | `tests/test_plazos_de_pared_inyectados.py` |
| `tests/test_local_state_fix3.py` | `tests/test_local_state_one_posix_lock_type.py` |
| `tests/test_phase3_review_contract.py` | `tests/test_review_phase_view_prose_contracts.py` |

### Funciones

`tests/test_gate_de_cobertura_en_el_brief_y_commit_por_lista_blanca.py` (11)

| Antes | Después |
|---|---|
| `test_b2_fix1_gap1_el_brief_lleva_el_gate_de_cobertura` | `test_el_brief_lleva_el_gate_de_cobertura` |
| `test_b2_fix1_gap1_las_referencias_al_gate_dicen_la_verdad` | `test_las_referencias_al_gate_dicen_la_verdad` |
| `test_b2_fix1_gap1_sin_umbral_valido_no_hay_gate_en_el_brief` | `test_sin_umbral_valido_no_hay_gate_en_el_brief` |
| `test_b2_fix1_gap2_el_nucleo_nombra_la_comprobacion_de_piezas_propias` | `test_el_nucleo_nombra_la_comprobacion_de_piezas_propias` |
| `test_b2_fix1_gap4_commit_restaura_hooks_y_abrevia_solo_en_la_lista_blanca` | `test_commit_restaura_hooks_y_abrevia_solo_en_la_lista_blanca` |
| `test_b2_fix1_gap4_lo_que_salta_hooks_o_no_es_unico_sigue_denegado` | `test_lo_que_salta_hooks_o_no_es_unico_sigue_denegado` |
| `test_b2_fix1_gap4_ninguna_opcion_real_fuera_de_la_lista_es_prefijo_de_una_permitida` | `test_ninguna_opcion_real_fuera_de_la_lista_es_prefijo_de_una_permitida` |
| `test_b2_fix1_gap5_work_context_apunta_al_detalle` | `test_work_context_apunta_al_detalle` |
| `test_b2_fix1_gap6_la_racionalizacion_no_remite_a_p3` | `test_la_tabla_de_racionalizacion_no_remite_a_un_paso_por_numero` |
| `test_b2_fix1_gap7_el_doc_no_cita_constitution_check_como_dependencia` | `test_el_doc_no_cita_constitution_check_como_dependencia` |
| `test_b2_fix1_gap8_sin_brief_incluye_dev_cycle_con_subagentes_false` | `test_sin_brief_incluye_dev_cycle_con_subagentes_false` |

`tests/test_copias_declaradas.py` (1)

| Antes | Después |
|---|---|
| `test_t26_no_quedan_copias_dentro_de_agent_kits_shared` | `test_no_quedan_copias_dentro_de_agent_kits_shared` |

`tests/test_dashboard_estado.py` (3)

| Antes | Después |
|---|---|
| `test_t42_fix1_gap14_contar_tareas_usa_el_parser_canonico_del_ledger` | `test_contar_tareas_usa_el_parser_canonico_del_ledger` |
| `test_t43_ledger_sin_tareas_txx_conserva_el_estado_que_declara_y_avisa` | `test_ledger_sin_tareas_txx_conserva_el_estado_que_declara_y_avisa` |
| `test_t43_ledger_sin_tareas_txx_es_no_derivable_nunca_via_rapida_ni_planificada` | `test_ledger_sin_tareas_txx_es_no_derivable_nunca_via_rapida_ni_planificada` |

`tests/test_dev_cycle_split.py` (7)

| Antes | Después |
|---|---|
| `test_default_phase2_load_leaves_the_optional_visual_review_out` | `test_default_planning_load_leaves_the_optional_visual_review_out` |
| `test_fix1_gap3_only_paragraphs_declared_with_after_file_phase6_leave_the_core` | `test_only_paragraphs_declared_with_after_file_close_leave_the_core` |
| `test_fix1_gap4_relative_links_in_kit_references_resolve` | `test_relative_links_in_kit_references_resolve` |
| `test_fix1_gap5_one_reading_condition_for_phase6_close` | `test_one_reading_condition_for_the_close_file` |
| `test_fix1_gap8_phase6_and_transition_sentences_are_short` | `test_closing_and_transition_sentences_are_short` |
| `test_phase6_closing_and_state_table_load_only_at_closing` | `test_closing_ritual_and_state_table_load_only_at_closing` |
| `test_t42_fix2_gap1_transitions_keep_the_reading_condition_with_the_gate` | `test_transitions_keep_the_reading_condition_with_the_gate` |

`tests/test_doctrina_viaja.py` (2)

| Antes | Después |
|---|---|
| `test_ca21_doctrina_en_un_proyecto_sin_memoria_y_la_memoria_sigue_naciendo_vacia` | `test_doctrina_en_un_proyecto_sin_memoria_y_la_memoria_sigue_naciendo_vacia` |
| `test_ca22_el_prompt_del_evaluator_no_engorda_y_cita_la_doctrina_en_vez_de_los_ficheros` | `test_el_prompt_del_evaluator_no_engorda_y_cita_la_doctrina_en_vez_de_los_ficheros` |

`tests/test_export_interop.py` (6)

| Antes | Después |
|---|---|
| `test_fix1_cabecera_orquesta_ignora_descripciones_de_roles` | `test_cabecera_orquesta_ignora_descripciones_de_roles` |
| `test_fix1_cabecera_orquesta_reconoce_redacciones_de_despacho` | `test_cabecera_orquesta_reconoce_redacciones_de_despacho` |
| `test_fix2_gap5_distingue_despachos_de_descripciones_y_negaciones` | `test_distingue_despachos_de_descripciones_y_negaciones` |
| `test_fix2_gap5_los_15_comandos_conservan_el_conjunto_despachan` | `test_los_15_comandos_conservan_el_conjunto_despachan` |
| `test_fix2_gap6_check_sanea_el_nombre_obsoleto_simulado` | `test_check_sanea_el_nombre_obsoleto_simulado` |
| `test_fix3_gap5_recupera_despachos_sin_avisos_ni_descripciones` | `test_recupera_despachos_sin_avisos_ni_descripciones` |

`tests/test_handbook_integrity.py` (3)

| Antes | Después |
|---|---|
| `test_CLAUDE_FENCE_F1_commonmark_line_endings_normalize_to_lf` | `test_CLAUDE_FENCE_commonmark_line_endings_normalize_to_lf` |
| `test_CLAUDE_FENCE_F1_non_commonmark_separator_cannot_close_outer_literal` | `test_CLAUDE_FENCE_non_commonmark_separator_cannot_close_outer_literal` |
| `test_CLAUDE_FENCE_F1_non_line_separator_bytes_remain_in_graph_body` | `test_CLAUDE_FENCE_non_line_separator_bytes_remain_in_graph_body` |

`tests/test_integration_decoupling.py` (1)

| Antes | Después |
|---|---|
| `test_gaps_a04_a05_phase3_descriptions_use_the_optional_adapter` | `test_review_phase_descriptions_use_the_optional_adapter` |

`tests/test_knowledge_find.py` (10)

| Antes | Después |
|---|---|
| `test_ca01_area_estimacion_devuelve_las_9_entradas_en_menos_de_1200_caracteres` | `test_area_estimacion_devuelve_las_9_entradas_en_menos_de_1200_caracteres` |
| `test_ca02_consola_windows_cp1252_pone_got005_primero` | `test_consola_windows_cp1252_pone_got005_primero` |
| `test_ca03_related_adr010_grafo_curado_en_menos_de_1600_caracteres` | `test_related_adr010_grafo_curado_en_menos_de_1600_caracteres` |
| `test_ca04_show_adr012_la_entrada_mas_grande_cabe_en_10800_caracteres` | `test_show_adr012_la_entrada_mas_grande_cabe_en_10800_caracteres` |
| `test_f3fix3_gap143_el_area_tambien_sale_del_tag_area_del_frontmatter` | `test_el_area_tambien_sale_del_tag_area_del_frontmatter` |
| `test_f3fix3_gap143_el_filtro_area_encuentra_la_entrada_que_solo_trae_el_tag` | `test_el_filtro_area_encuentra_la_entrada_que_solo_trae_el_tag` |
| `test_f3fix4_gap150_el_area_sale_del_tag_en_lista_de_bloque_como_en_approved` | `test_el_area_sale_del_tag_en_lista_de_bloque_como_en_approved` |
| `test_f3fix4_gap150_el_filtro_area_encuentra_la_entrada_con_tags_en_bloque` | `test_el_filtro_area_encuentra_la_entrada_con_tags_en_bloque` |
| `test_f3fix4_gap150_el_parser_de_tags_no_confunde_guiones_internos_ni_otros_tags` | `test_el_parser_de_tags_no_confunde_guiones_internos_ni_otros_tags` |
| `test_t28_la_consulta_no_crea_ningun_sqlite` | `test_la_consulta_no_crea_ningun_sqlite` |

`tests/test_knowledge_router.py` (18)

| Antes | Después |
|---|---|
| `test_f3fix1_gap101_el_argv_del_hook_no_carga_ningun_adaptador` | `test_el_argv_del_hook_no_carga_ningun_adaptador` |
| `test_f3fix1_gap102_cero_aciertos_sin_motivo_si_es_una_respuesta_autorizada` | `test_cero_aciertos_sin_motivo_si_es_una_respuesta_autorizada` |
| `test_f3fix1_gap102_cli_con_backend_caido_sirve_lo_local_y_avisa` | `test_cli_con_backend_caido_sirve_lo_local_y_avisa` |
| `test_f3fix1_gap102_un_backend_que_no_pudo_servir_cae_a_local` | `test_un_backend_que_no_pudo_servir_cae_a_local` |
| `test_f3fix1_gap103_el_enrutado_pasa_texto_derivado_y_claves_al_backend` | `test_el_enrutado_pasa_texto_derivado_y_claves_al_backend` |
| `test_f3fix1_gap103_si_el_backend_no_sirve_nada_se_sirve_lo_local` | `test_si_el_backend_no_sirve_nada_se_sirve_lo_local` |
| `test_f3fix1_gap104_el_nucleo_postfiltra_area_en_los_aciertos_remotos` | `test_el_nucleo_postfiltra_area_en_los_aciertos_remotos` |
| `test_f3fix1_gap104_el_nucleo_postfiltra_tipo_en_los_aciertos_remotos` | `test_el_nucleo_postfiltra_tipo_en_los_aciertos_remotos` |
| `test_f3fix1_gap110_el_docstring_documenta_intent_backends_dir_y_los_exit_2` | `test_el_docstring_documenta_intent_backends_dir_y_los_exit_2` |
| `test_f3fix1_gap114_limit_cero_no_trunca_los_aciertos_remotos` | `test_limit_cero_no_trunca_los_aciertos_remotos` |
| `test_f3fix1_gap115_el_json_publica_descartados_y_motivo_del_router` | `test_el_json_publica_descartados_y_motivo_del_router` |
| `test_f3fix1_gap116_m18_una_taxonomia_que_no_es_objeto_degrada_con_motivo` | `test_una_taxonomia_que_no_es_objeto_degrada_con_motivo` |
| `test_f3fix1_gap98_el_nucleo_sanea_el_texto_que_viene_del_backend` | `test_el_nucleo_sanea_el_texto_que_viene_del_backend` |
| `test_f3fix2_gap123_el_motivo_del_backend_sale_saneado` | `test_el_motivo_del_backend_sale_saneado` |
| `test_f3fix3_gap138_la_razon_de_puede_leer_sale_saneada_y_acotada` | `test_la_razon_de_puede_leer_sale_saneada_y_acotada` |
| `test_f3fix3_gap141_el_mensaje_desglosa_los_descartes_del_nucleo_y_del_post_filtro` | `test_el_mensaje_desglosa_los_descartes_del_nucleo_y_del_post_filtro` |
| `test_f3fix3_gap142_el_motivo_del_backend_que_sirvio_tambien_sale_en_texto` | `test_el_motivo_del_backend_que_sirvio_tambien_sale_en_texto` |
| `test_f3fix4_gap151_cada_descarte_sale_con_su_conteo_exacto_en_su_propia_linea` | `test_cada_descarte_sale_con_su_conteo_exacto_en_su_propia_linea` |

`tests/test_knowledge_services.py` (9)

| Antes | Después |
|---|---|
| `test_f3fix1_gap100_el_contrato_de_adaptador_documenta_consultar` | `test_el_contrato_de_adaptador_documenta_consultar` |
| `test_f3fix1_gap101_ningun_hook_invoca_el_nucleo_con_intent` | `test_ningun_hook_invoca_el_nucleo_con_intent` |
| `test_f3fix1_gap112_doctor_md_cualifica_la_iniciativa_del_criterio` | `test_doctor_md_cualifica_la_iniciativa_del_criterio` |
| `test_f3fix1_gap113_e18_declara_la_arista_de_lectura` | `test_e18_declara_la_arista_de_lectura` |
| `test_gap181_ciclo_de_invocaciones_no_cuelga` | `test_ciclo_de_invocaciones_no_cuelga` |
| `test_gap181_docstring_de_script_seguido_no_arrastra_menciones_de_otros_ficheros` | `test_docstring_de_script_seguido_no_arrastra_menciones_de_otros_ficheros` |
| `test_gap181_seguimiento_transitivo_de_dos_saltos_muere` | `test_seguimiento_transitivo_de_dos_saltos_muere` |
| `test_regresion_gap178_js_con_url_en_comillas_no_esconde_termino_posterior` | `test_regresion_js_con_url_en_comillas_no_esconde_termino_posterior` |
| `test_regresion_gap178_termino_tras_comilla_con_almohadilla_se_detecta` | `test_regresion_termino_tras_comilla_con_almohadilla_se_detecta` |

`tests/test_ledger_lint.py` (5)

| Antes | Después |
|---|---|
| `test_fix1_umbral_tokens_mide_en_bytes_sin_redondear` | `test_umbral_tokens_mide_en_bytes_sin_redondear` |
| `test_fix1_umbral_tokens_rechaza_valores_no_positivos` | `test_umbral_tokens_rechaza_valores_no_positivos` |
| `test_t21_la_evidencia_del_rojo_o_tdd_na_silencia_el_aviso` | `test_la_evidencia_del_rojo_o_tdd_na_silencia_el_aviso` |
| `test_t21_sin_tdd_true_no_hay_aviso` | `test_sin_tdd_true_no_hay_aviso` |
| `test_t21_tdd_true_avisa_de_la_tarea_completada_sin_red_ni_tdd_na` | `test_tdd_true_avisa_de_la_tarea_completada_sin_red_ni_tdd_na` |

`tests/test_ledger_post.py` (3)

| Antes | Después |
|---|---|
| `test_f2_b01_keeps_explicit_invalid_edit_paths_rejected` | `test_keeps_explicit_invalid_edit_paths_rejected` |
| `test_f2_b01_standard_multiedit_keeps_the_top_level_ledger` | `test_standard_multiedit_keeps_the_top_level_ledger` |
| `test_f2_b02_repeated_first_ledger_does_not_hide_second_progress` | `test_repeated_first_ledger_does_not_hide_second_progress` |

`tests/test_ledger_single_parser.py` (7)

| Antes | Después |
|---|---|
| `test_fix1_b6_copias_declaradas_en_copias_json` | `test_copias_declaradas_en_copias_json` |
| `test_fix1_b6_respaldos_sin_kit_siguen_el_criterio_de_bloques_de_tarea` | `test_respaldos_sin_kit_siguen_el_criterio_de_bloques_de_tarea` |
| `test_fix1_d2_batch_carga_ledger_lint_y_trocea_una_vez` | `test_batch_carga_ledger_lint_y_trocea_una_vez` |
| `test_h22_scope_check_ignora_archivos_en_bloques_de_codigo_y_secciones_posteriores` | `test_scope_check_ignora_archivos_en_bloques_de_codigo_y_secciones_posteriores` |
| `test_h23_coverage_check_no_crea_tareas_fantasma_desde_un_bloque_de_codigo` | `test_coverage_check_no_crea_tareas_fantasma_desde_un_bloque_de_codigo` |
| `test_h23_coverage_check_sin_el_kit_compartido_aplica_el_mismo_troceo` | `test_coverage_check_sin_el_kit_compartido_aplica_el_mismo_troceo` |
| `test_h26_jira_flow_lleva_la_verificacion_entera_y_no_cruza_lineas` | `test_jira_flow_lleva_la_verificacion_entera_y_no_cruza_lineas` |

`tests/test_ledger_write.py` (5)

| Antes | Después |
|---|---|
| `test_b_f3_01_review_sequence_covers_every_canonical_numeric_task_id` | `test_review_sequence_covers_every_canonical_numeric_task_id` |
| `test_fix1_b3_un_t_nn_dentro_de_la_cita_no_atribuye_el_intento_a_otra_tarea` | `test_un_t_nn_dentro_de_la_cita_no_atribuye_el_intento_a_otra_tarea` |
| `test_h24_dentro_del_ciclo_nuevo_no_se_repite_el_ok_y_al_sexto_vuelve_a_parar` | `test_dentro_del_ciclo_nuevo_no_se_repite_el_ok_y_al_sexto_vuelve_a_parar` |
| `test_h24_el_ok_es_una_cita_de_una_linea_sin_secretos` | `test_el_ok_es_una_cita_de_una_linea_sin_secretos` |
| `test_h24_seguir_abre_un_ciclo_nuevo_solo_con_el_ok_del_usuario` | `test_seguir_abre_un_ciclo_nuevo_solo_con_el_ok_del_usuario` |

`tests/test_lite_profile.py` (5)

| Antes | Después |
|---|---|
| `test_a_f3_01_descriptors_explain_lite_and_writer_contracts` | `test_descriptors_explain_lite_and_writer_contracts` |
| `test_a_f3_02_empty_approved_decision_cannot_dispatch_lite` | `test_empty_approved_decision_cannot_dispatch_lite` |
| `test_a_f3_02_lite_includes_the_approved_applicable_design` | `test_lite_includes_the_approved_applicable_design` |
| `test_a_f3_02_unavailable_design_file_blocks_without_a_partial_brief` | `test_unavailable_design_file_blocks_without_a_partial_brief` |
| `test_a_f3_02_unreadable_approved_design_section_blocks_lite_dispatch` | `test_unreadable_approved_design_section_blocks_lite_dispatch` |

`tests/test_model_runtime_projection.py` (5)

| Antes | Después |
|---|---|
| `test_f3_explicit_consumer_projection_contains_native_model_without_provider_override` | `test_explicit_consumer_projection_contains_native_model_without_provider_override` |
| `test_f3_invalid_explicit_mapping_fails_without_a_partial_projection` | `test_invalid_explicit_mapping_fails_without_a_partial_projection` |
| `test_f3_opencode_effort_is_not_silently_presented_as_applied` | `test_opencode_effort_is_not_silently_presented_as_applied` |
| `test_f3_oversized_explicit_config_is_rejected` | `test_oversized_explicit_config_is_rejected` |
| `test_f3_shared_hardlink_config_is_not_read_as_an_owned_input` | `test_shared_hardlink_config_is_not_read_as_an_owned_input` |

`tests/test_native_guardrail_dispatch.py` (5)

| Antes | Después |
|---|---|
| `test_fix2_changelog_de_fase_1_recoge_los_cambios_del_intento_2` | `test_changelog_de_la_remediacion_recoge_exit_3_doctor_y_configuracion_git` |
| `test_fix2_gap12_changelog_headers_carry_slug_for_changelog_sync` | `test_changelog_headers_carry_slug_for_changelog_sync` |
| `test_fix2_gap5_lens_select_doc_says_error_enables_c_and_d_in_auto` | `test_lens_select_doc_says_error_enables_c_and_d_in_auto` |
| `test_fix2_gap6_implementer_lists_name_every_denied_family` | `test_implementer_lists_name_every_denied_family` |
| `test_fix3_changelog_describe_la_lista_blanca_y_el_limite` | `test_changelog_describe_la_lista_blanca_y_el_limite` |

`tests/test_review_phase_view_prose_contracts.py` (8)

| Antes | Después |
|---|---|
| `test_fix2_gap7_modo_sin_plan_sustituye_el_texto_vigente_de_lente_a` | `test_modo_sin_plan_sustituye_el_texto_vigente_de_lente_a` |
| `test_fix2_gap9_changelogs_bilingues_en_changed_y_trazados_por_tarea` | `test_changelogs_bilingues_en_changed_y_trazados_por_tarea` |
| `test_fix3_gap1_t21_conserva_medidas_y_traza_del_intento2` | `test_la_evidencia_conserva_las_medidas_originales_y_la_correccion_las_revisadas` |
| `test_fix3_gap7_vista_documenta_cabecera_fase_intentos_y_rangos` | `test_vista_documenta_cabecera_fase_intentos_y_rangos` |
| `test_intento1_gap1_lente_a_y_reviewer_piden_la_vista_de_fase` | `test_lente_a_y_reviewer_piden_la_vista_de_fase` |
| `test_intento1_gap8_m_c_incluye_evals_reales_de_activacion` | `test_m_c_incluye_evals_reales_de_activacion` |
| `test_intento1_gap9_contratos_documentan_la_vista_de_fase` | `test_contratos_documentan_la_vista_de_fase` |
| `test_intento1_gap9_flujos_documentan_el_indice_por_runtime` | `test_flujos_documentan_el_indice_por_runtime` |

`tests/test_project_extensions_skill.py` (6)

| Antes | Después |
|---|---|
| `test_fix2_la_skill_exige_la_descripcion_en_una_linea` | `test_la_skill_exige_la_descripcion_en_una_linea` |
| `test_gap10_el_hook_de_plantilla_calla_con_una_entrada_que_no_es_el_contrato` | `test_el_hook_de_plantilla_calla_con_una_entrada_que_no_es_el_contrato` |
| `test_gap11_el_paso_3_dice_como_verificar_un_hook_que_el_inventario_no_lista` | `test_el_paso_3_dice_como_verificar_un_hook_que_el_inventario_no_lista` |
| `test_gap12_las_plantillas_mcp_fijan_la_version_y_opencode_no_nace_activo` | `test_las_plantillas_mcp_fijan_la_version_y_opencode_no_nace_activo` |
| `test_gap13_el_hook_de_plantilla_sanea_la_ruta_antes_del_mensaje` | `test_el_hook_de_plantilla_sanea_la_ruta_antes_del_mensaje` |
| `test_gap9_una_descripcion_con_comillas_dobles_no_invalida_el_frontmatter` | `test_una_descripcion_con_comillas_dobles_no_invalida_el_frontmatter` |

`tests/test_project_pieces.py` (2)

| Antes | Después |
|---|---|
| `test_fix2_claves_desconocidas_y_listas_sin_sangrar_no_avisan` | `test_claves_desconocidas_y_listas_sin_sangrar_no_avisan` |
| `test_fix2_una_linea_del_frontmatter_sin_clave_avisa_en_vez_de_truncar` | `test_una_linea_del_frontmatter_sin_clave_avisa_en_vez_de_truncar` |

`tests/test_qa_gate.py` (2)

| Antes | Después |
|---|---|
| `test_fix2_sin_ningun_passed_no_es_flaky_ni_se_justifica` | `test_sin_ningun_passed_no_es_flaky_ni_se_justifica` |
| `test_fix3_flaky_es_el_resultado_esperado_tras_un_fallo` | `test_flaky_es_el_resultado_esperado_tras_un_fallo` |

`tests/test_quick_path_gates.py` (10)

| Antes | Después |
|---|---|
| `test_fix1_a2_el_aviso_de_ledger_lint_sin_red_queda_como_deuda_en_t21` | `test_el_aviso_de_ledger_lint_sin_red_queda_como_deuda_en_el_ledger_de_la_remediacion` |
| `test_fix1_a3_la_via_rapida_con_interfaz_va_al_flujo_completo` | `test_la_via_rapida_con_interfaz_va_al_flujo_completo` |
| `test_fix1_a4_las_piezas_dicen_que_el_marcador_tambien_vale_en_tasks_md` | `test_las_piezas_dicen_que_el_marcador_tambien_vale_en_tasks_md` |
| `test_fix2_a_m2_modo_rapido_explicito_y_recomendacion_excluyen_la_interfaz` | `test_modo_rapido_explicito_y_recomendacion_excluyen_la_interfaz` |
| `test_h15_dev_cycle_qa_lee_el_marcador_del_ledger_ligero` | `test_dev_cycle_qa_lee_el_marcador_del_ledger_ligero` |
| `test_h15_implementer_acepta_el_ledger_ligero_sin_plan` | `test_implementer_acepta_el_ledger_ligero_sin_plan` |
| `test_h15_qa_acepta_el_marcador_en_el_tasks_md_ligero` | `test_qa_acepta_el_marcador_en_el_tasks_md_ligero` |
| `test_h15_quick_implement_resuelve_dev_cycle_en_el_plugin_de_codex` | `test_quick_implement_resuelve_dev_cycle_en_el_plugin_de_codex` |
| `test_h16_lente_a_comprueba_la_evidencia_tdd` | `test_lente_a_comprueba_la_evidencia_tdd` |
| `test_h16_tdd_apunta_al_criterio_real_de_la_lente_a` | `test_tdd_apunta_al_criterio_real_de_la_lente_a` |

`tests/test_recipe_once.py` (1)

| Antes | Después |
|---|---|
| `test_fix1_gap6_la_receta_avisa_de_reutilizar_la_ruta_si_hay_usos_en_otras_llamadas` | `test_la_receta_avisa_de_reutilizar_la_ruta_si_hay_usos_en_otras_llamadas` |

`tests/test_redact_corpus_de_no_regresion_y_coste_lineal.py` (9)

| Antes | Después |
|---|---|
| `test_fix4_apostrophe_and_option_value_naming_the_program` | `test_apostrophe_and_option_value_naming_the_program` |
| `test_fix4_idempotent` | `test_idempotent_on_the_apostrophe_and_slash_password_cases` |
| `test_fix4_slash_only_password_is_covered` | `test_slash_only_password_is_covered` |
| `test_fix8_la_confirmacion_x4_de_la_sonda_espera_la_pausa` | `test_la_confirmacion_x4_de_la_sonda_espera_la_pausa` |
| `test_fix8_margen_de_la_demo_entre_la_muestra_tipica_y_el_tope` | `test_margen_de_la_demo_entre_la_muestra_tipica_y_el_tope` |
| `test_fix8_un_grande_que_pasa_del_tope_en_las_dos_muestras_sigue_siendo_inf` | `test_un_grande_que_pasa_del_tope_en_las_dos_muestras_sigue_siendo_inf` |
| `test_fix8_un_inf_por_tope_se_confirma_con_una_segunda_muestra_tras_la_pausa` | `test_un_inf_por_tope_se_confirma_con_una_segunda_muestra_tras_la_pausa` |
| `test_fix9_la_demo_del_cuadratico_crece_lo_bastante_para_superar_el_umbral` | `test_la_demo_del_cuadratico_crece_lo_bastante_para_superar_el_umbral` |
| `test_fix9_la_sonda_x4_extrapola_al_crecimiento_real_y_no_siempre_a_x16` | `test_la_sonda_x4_extrapola_al_crecimiento_real_y_no_siempre_a_x16` |

`tests/test_release.py` (2)

| Antes | Después |
|---|---|
| `test_t21_copia_manual_pendiente_aborta_como_la_divergente` | `test_copia_manual_pendiente_aborta_como_la_divergente` |
| `test_t21_el_docstring_habla_de_los_cinco_manifiestos` | `test_el_docstring_habla_de_los_cinco_manifiestos` |

`tests/test_retired_backends_absent.py` (3)

| Antes | Después |
|---|---|
| `test_t4143_fix1_gap1_criterio_1_y_verificacion_de_t41_admiten_la_fixture_historica` | `test_criterio_1_y_verificacion_de_la_retirada_admiten_la_fixture_historica` |
| `test_t4143_fix1_gap2_los_textos_vivos_describen_el_aviso_generico_no_el_retirado` | `test_los_textos_vivos_describen_el_aviso_generico_no_el_retirado` |
| `test_t4143_fix1_gap3_el_recorrido_incluye_lo_versionado_de_claude_y_no_lo_local` | `test_el_recorrido_incluye_lo_versionado_de_claude_y_no_lo_local` |

`tests/test_review_cycle_owner.py` (2)

| Antes | Después |
|---|---|
| `test_h24_dev_cycle_y_la_skill_describen_el_ciclo_nuevo_con_el_writer` | `test_dev_cycle_y_la_skill_describen_el_ciclo_nuevo_con_el_writer` |
| `test_h25_un_solo_dueno_del_commit` | `test_un_solo_dueno_del_commit` |

`tests/test_sync_write_gate.py` (6)

| Antes | Después |
|---|---|
| `test_ca05_ninguna_pieza_ajena_invoca_el_sincronizador_en_modo_escritura` | `test_ninguna_pieza_ajena_invoca_el_sincronizador_en_modo_escritura` |
| `test_f4fix2_probe_p3_una_variable_en_prosa_no_es_una_invocacion` | `test_una_variable_en_prosa_no_es_una_invocacion` |
| `test_f4fix2_probe_p6_y_p4_la_invocacion_multilinea_no_evade_la_puerta` | `test_la_invocacion_multilinea_no_evade_la_puerta` |
| `test_f4fix2_un_bloque_que_parte_la_publicacion_en_dos_lineas_es_una_unidad` | `test_un_bloque_que_parte_la_publicacion_en_dos_lineas_es_una_unidad` |
| `test_f4fix2_una_invocacion_multilinea_de_solo_lectura_sigue_siendo_legitima` | `test_una_invocacion_multilinea_de_solo_lectura_sigue_siendo_legitima` |
| `test_f4fix3_una_valla_sin_cerrar_cuenta_como_bloque_hasta_el_final` | `test_una_valla_sin_cerrar_cuenta_como_bloque_hasta_el_final` |

`tests/test_roadmap_dueno_unico_del_indice_y_cierre_del_ledger.py` (5)

| Antes | Después |
|---|---|
| `test_t42_fix1_gap12_la_marca_es_la_fuente_del_indice` | `test_la_marca_es_la_fuente_del_indice` |
| `test_t42_fix1_gap13_un_solo_dueno_de_la_fila_del_indice` | `test_un_solo_dueno_de_la_fila_del_indice` |
| `test_t42_fix1_gap16_arista_ledger_write_roadmap_sync_en_contracts` | `test_arista_ledger_write_roadmap_sync_en_contracts` |
| `test_t42_fix1_gap2_el_ledger_lo_cierra_la_fase_6` | `test_el_ledger_lo_cierra_la_fase_6` |
| `test_t42_fix1_gap5_la_puerta_go_de_dev_cycle_usa_la_herramienta` | `test_la_puerta_go_de_dev_cycle_usa_la_herramienta` |

`tests/test_roadmap_la_prosa_y_el_panel_dicen_lo_que_hace_la_herramienta.py` (9)

| Antes | Después |
|---|---|
| `test_t42_fix2_gap10_la_doc_dice_que_una_tarea_nueva_reabre_el_ledger` | `test_la_doc_dice_que_una_tarea_nueva_reabre_el_ledger` |
| `test_t42_fix2_gap2_criterio_2_cita_los_tipos_que_cubre_el_test` | `test_criterio_2_cita_los_tipos_que_cubre_el_test` |
| `test_t42_fix2_gap2_el_ledger_se_cierra_antes_del_merge_y_el_paso_9_dice_la_verdad` | `test_el_ledger_se_cierra_antes_del_merge_y_el_paso_9_dice_la_verdad` |
| `test_t42_fix2_gap6_ninguna_pieza_escribe_el_indice_salvo_roadmap_sync` | `test_ninguna_pieza_escribe_el_indice_salvo_roadmap_sync` |
| `test_t42_fix2_gap6_puerta_de_tokens_del_evaluator` | `test_puerta_de_tokens_del_evaluator` |
| `test_t42_fix2_gap7_flows_muestra_gate_y_el_cierre_del_ledger` | `test_flows_muestra_gate_y_el_cierre_del_ledger` |
| `test_t42_fix2_gap9_el_panel_cuenta_con_el_parser_canonico_ligero` | `test_el_panel_cuenta_con_el_parser_canonico_ligero` |
| `test_t42_fix3_gap10_flows_exit_1_de_retro_gate_sync` | `test_flows_exit_1_de_retro_gate_sync` |
| `test_t42_fix3_gap9_el_detector_del_duenyo_unico_cubre_estas_lineas` | `test_el_detector_del_duenyo_unico_cubre_estas_lineas` |

`tests/test_training_data_services.py` (2)

| Antes | Después |
|---|---|
| `test_174_el_bullet_de_t11_cuenta_lo_nuevo_de_la_ci` | `test_el_bullet_de_la_tarea_de_ci_cuenta_lo_nuevo_de_la_ci` |
| `test_187_campos_changelog_de_t01_a_t11_sin_avisos_de_changelog_sync` | `test_campos_changelog_de_la_iniciativa_cortos_y_sin_avisos_de_changelog_sync` |

`tests/test_worklog.py` (6)

| Antes | Después |
|---|---|
| `test_fix1_campos_de_tipo_equivocado_exit2_sin_traceback` | `test_campos_de_tipo_equivocado_exit2_sin_traceback` |
| `test_fix1_horas_no_finitas_exit2` | `test_horas_no_finitas_exit2` |
| `test_fix1_replace_con_permission_error_reintenta_y_sale_limpio` | `test_replace_con_permission_error_reintenta_y_sale_limpio` |
| `test_fix2_campos_internos_de_tasks_invalidos_exit2` | `test_campos_internos_de_tasks_invalidos_exit2` |
| `test_fix2_contracts_describe_exit_real_de_usage_meter` | `test_contracts_describe_exit_real_de_usage_meter` |
| `test_fix2_numeros_de_config_invalidos_exit2` | `test_numeros_de_config_invalidos_exit2` |

## T-45 tanda D

Fecha: 2026-12-07 · Rama `feat/plugin-audit-2` · base de la tanda `ac28b47`. La puerta de nombres (`tests/test_test_names_by_behaviour.py`) deja las listas por tanda (`FULLY_CLEAN`, `RENAMED_FILES_*`, `CLEAN_*`) y recorre TODO `tests/`, `agent-kits/`, `skills/` y `evals/` (sin `fixtures/`): 285 ficheros `test_*.py` y sus funciones, 38 `.mjs` y sus 406 títulos `test(…)`/`it(…)`/`describe(…)` (el título se lee con todas sus piezas literales, también los construidos con `+` o plantilla). `ALLOWED_HISTORY` (lista blanca con motivo) queda vacía. `HISTORY` caza además `gap` con letra y dígitos (`gap_a01`, `gap_i2_10`, `gapT10`, `gaps_1_2`), `gap` con una sola letra (`gap_b`), `fix` con letra (`fix3b`, `fix18d`) y `fase2fix2`; sin falsos positivos en `a_gap_is_reported`, `the_gap_between_runs`, `gaps_are_listed`, `fixes_are_counted`, `fixed_width_rows`, `intento_1` ni `fase_cerrada`.

Renombrado puro: 142 títulos Node en 15 ficheros (`installer.test.mjs` 95, `console-live` 9, `opencode-plugin` 9, `opencode-realpath-*` 8, `process-tree-windows-sweep` 5 y el resto; el mensaje del commit GREEN dice 93 para `installer`: la cifra buena es 95), 10 ficheros `.mjs` y 42 funciones Python en 10 ficheros. Títulos Node: 406 antes y 406 después (recuento estático con el lector de la puerta, fichero a fichero, y `node --test` de los 17 ficheros tocados con el mismo número de tests que antes). Nodos de pytest (`tests agent-kits/shared agent-kits/knowledge-curator skills`): 15.040 antes; 15.071 después = +38 de la puerta (25 → 63), +3 del linter y −10 del test parametrizado que pasa al linter (uno por agente).

Commits: RED `89dadba` (la puerta general falla por aserción: 188 nombres), GREEN `7a949e6`; linter: RED `78e8015`, GREEN `a0b5566`. `rename_only.py 89dadba 7a949e6` → 10 ficheros de test puros (el único no puro es la propia puerta). En los `.mjs` solo cambia la cadena del título; excepción por forma: en `tests/artifact-dom-security.test.mjs` el título era `'F001 '+view.id+…` y queda `view.id+…` (se quita la pieza literal entera, no se deja `''+`). Fuera de los tests: el comentario de `tests/codex-staging-isolated-home.test.mjs` que citaba `mkdir-p-fix19.test.mjs`. Ninguna referencia en `package.json`, CI, CONTRACTS ni docs (`node --test tests/*.test.mjs` usa el glob; el único `--test-name-pattern` del repo, en `tests/opencode-plugin.test.mjs`, apunta a un título sin historia).

Citas de `docs/agents/CONTRACTS.md` (Minor 4-6 del intento 2 de T-30): el extractor lee dentro de cada tramo entre comillas invertidas `test_x`, `test_x*` (prefijo), `test_x[param]` (cita su test base), `ruta.py::test_x`, `-k test_x` y `-k "test_x or test_y"`, con mayúsculas (`test_CLAUDE_…`); una ruta `tests/test_x.py` no es una cita. `_defined_tests` recorre también `evals/`, y un `--test-name-pattern` citado tiene que casar con algún título Node. `HISTORY` se aplica a las citas sin el `*` y a cada palabra de los selectores `-k`. Cada caso con su test. CONTRACTS: 0 citas sin resolver y ningún selector histórico; E18 elige por fichero y `::` con nombres de conducta (tanda C) y E24 está retirada (no tiene selector).

Fuera del patrón y sin renombrar (no casan `HISTORY` ni el criterio, que nombra iniciativa, fase, `fixN`, `gapN` y `T-NN`): etiquetas opacas de hallazgo en 162 funciones de 48 ficheros (`test_r11_…`, `test_review_b23_b1_…`, `test_N01_…`, `test_fila14_…`, `test_c1_…`, `test_139_…`, `test_diferencial12_…`/`limite15`/`paridad6`…), 5 ficheros (`test_guardrail_differential7.py`, `test_native_guard_failclosed7.py`, `test_native_guard_parity9.py`, `test_native_guard_scan8.py`, `test_knowledge_portability_review_fixes.py`) y 15 títulos Node (`R1 …`, `B6 …`, `B12: …`, `(D-A1)`…). Un patrón general de «letra(s) + dígitos» chocaría con `v1`/`v2`, `x4`, `utf8`, `sha256`, `cp1252`, `e2e`; se recomienda una tanda propia que las renombre a mano y amplíe `HISTORY` con las familias concretas.

### Ficheros

| Antes | Después |
|---|---|
| `tests/codex-staging-fix19.test.mjs` | `tests/codex-staging-isolated-home.test.mjs` |
| `tests/install-promover-fix24.test.mjs` | `tests/install-codex-entry-promotion.test.mjs` |
| `tests/mkdir-p-fix19.test.mjs` | `tests/mkdir-p-through-links.test.mjs` |
| `tests/native-guard-adapter-fix8.test.mjs` | `tests/native-guard-adapter-real-path-location.test.mjs` |
| `tests/native-guard-adapter-fix9.test.mjs` | `tests/native-guard-adapter-realpath-cache.test.mjs` |
| `tests/opencode-realpath-fix10.test.mjs` | `tests/opencode-realpath-no-fail-open.test.mjs` |
| `tests/opencode-realpath-fix11.test.mjs` | `tests/opencode-realpath-indeterminate.test.mjs` |
| `tests/process-tree-fix17.test.mjs` | `tests/process-tree-identity-and-deadlines.test.mjs` |
| `tests/process-tree-fix18.test.mjs` | `tests/process-tree-windows-sweep.test.mjs` |
| `tests/process-tree-fix24.test.mjs` | `tests/process-tree-taskkill-failure.test.mjs` |

### Funciones

`tests/test_agent_activity_tail.py` (3)

| Antes | Después |
|---|---|
| `test_fix18d_el_camino_caliente_no_lee_ni_lista_bajo_el_cerrojo` | `test_el_camino_caliente_no_lee_ni_lista_bajo_el_cerrojo` |
| `test_fix18d_si_cambia_el_propietario_entre_la_validacion_y_el_cerrojo_se_revalida_dentro` | `test_si_cambia_el_propietario_entre_la_validacion_y_el_cerrojo_se_revalida_dentro` |
| `test_fix18d_un_opt_out_entre_la_validacion_y_el_cerrojo_impide_la_escritura` | `test_un_opt_out_entre_la_validacion_y_el_cerrojo_impide_la_escritura` |

`tests/test_integration_decoupling.py` (3)

| Antes | Después |
|---|---|
| `test_gap_a01_confluence_skill_map_respects_constitution` | `test_confluence_skill_map_respects_constitution` |
| `test_gap_a02_documenter_contract_has_no_direct_provider_callback` | `test_documenter_contract_has_no_direct_provider_callback` |
| `test_gap_a03_core_outputs_degrade_without_optional_presentation_modules` | `test_core_outputs_degrade_without_optional_presentation_modules` |

`tests/test_native_guardrail_dispatch.py` (1)

| Antes | Después |
|---|---|
| `test_fix3b_changelog_y_docs_dicen_que_commit_gpgsign_solo_vale_verdadero` | `test_changelog_y_docs_dicen_que_commit_gpgsign_solo_vale_verdadero` |

`tests/test_panel_review_server.py` (1)

| Antes | Después |
|---|---|
| `test_gap_b1_c1_http_comments_do_not_reveal_tokens_or_poison_state` | `test_http_comments_do_not_reveal_tokens_or_poison_state` |

`tests/test_sync_write_gate.py` (2)

| Antes | Después |
|---|---|
| `test_fase2fix2_forma_con_igual_y_cadenas_de_ordenes_no_evaden_la_puerta` | `test_forma_con_igual_y_cadenas_de_ordenes_no_evaden_la_puerta` |
| `test_fase2fix2_controles_negativos_de_la_cadena` | `test_la_solo_lectura_con_igual_encadenada_o_comentada_sigue_permitida` |

`agent-kits/shared/test_doctor.py` (21)

| Antes | Después |
|---|---|
| `test_gap_b1_un_alta_de_otro_proyecto_no_registra_esta_raiz` | `test_un_alta_de_otro_proyecto_no_registra_esta_raiz` |
| `test_gap_b1_el_alta_de_ESTE_proyecto_si_cuenta_y_dice_su_scope_real` | `test_el_alta_de_ESTE_proyecto_si_cuenta_y_dice_su_scope_real` |
| `test_gap_b3_otro_marketplace_no_influye_ni_para_bien_ni_para_mal` | `test_otro_marketplace_no_influye_ni_para_bien_ni_para_mal` |
| `test_gap_a3_un_false_del_scope_que_manda_gana_a_cualquier_alta` | `test_un_false_del_scope_que_manda_gana_a_cualquier_alta` |
| `test_gap_a3_el_scope_project_manda_sobre_el_de_usuario` | `test_el_scope_project_manda_sobre_el_de_usuario` |
| `test_gap_a4_con_el_registro_en_error_los_hooks_no_pueden_salir_en_verde` | `test_con_el_registro_en_error_los_hooks_no_pueden_salir_en_verde` |
| `test_gap_b7_en_enabled_plugins_solo_true_habilita` | `test_en_enabled_plugins_solo_true_habilita` |
| `test_gap_b6_el_json_trae_modo_y_registro_tambien_sin_raiz` | `test_el_json_trae_modo_y_registro_tambien_sin_raiz` |
| `test_gap_a2_codex_y_opencode_tienen_su_fila_de_registro` | `test_codex_y_opencode_tienen_su_fila_de_registro` |
| `test_gap_i2_1_el_apagado_en_settings_local_manda_sobre_el_alta_de_user_y_de_project` | `test_el_apagado_en_settings_local_manda_sobre_el_alta_de_user_y_de_project` |
| `test_gap_i2_1_el_alta_en_settings_local_gana_al_false_del_settings_compartido` | `test_el_alta_en_settings_local_gana_al_false_del_settings_compartido` |
| `test_gap_i2_1_managed_settings_manda_sobre_todos_los_demas` | `test_managed_settings_manda_sobre_todos_los_demas` |
| `test_gap_i2_1_sin_managed_settings_la_ruta_es_una_cadena_y_no_estorba` | `test_sin_managed_settings_la_ruta_es_una_cadena_y_no_estorba` |
| `test_gap_i2_2_un_project_path_que_no_es_cadena_no_tumba_el_doctor` | `test_un_project_path_que_no_es_cadena_no_tumba_el_doctor` |
| `test_gap_i2_6_local_es_scope_de_proyecto_y_un_scope_desconocido_no_cuenta` | `test_local_es_scope_de_proyecto_y_un_scope_desconocido_no_cuenta` |
| `test_gap_i2_7_la_misma_carpeta_por_un_enlace_casa` | `test_la_misma_carpeta_por_un_enlace_casa` |
| `test_gap_i2_10_el_mismo_settings_por_dos_caminos_se_cuenta_una_vez` | `test_el_mismo_settings_por_dos_caminos_se_cuenta_una_vez` |
| `test_gap_i2_5_la_fila_de_codex_mira_la_clave_que_escribe_el_instalador` | `test_la_fila_de_codex_mira_la_clave_que_escribe_el_instalador` |
| `test_gap_i2_11_la_fila_informativa_de_codex_nombra_lo_detectado` | `test_la_fila_informativa_de_codex_nombra_lo_detectado` |
| `test_gap_i2_3_el_alta_de_opencode_se_compara_por_ruta_resuelta_no_por_nombre` | `test_el_alta_de_opencode_se_compara_por_ruta_resuelta_no_por_nombre` |
| `test_gap_i2_8_un_opencode_json_ilegible_se_distingue_de_uno_ausente` | `test_un_opencode_json_ilegible_se_distingue_de_uno_ausente` |

`agent-kits/shared/test_guardrail_check.py` (2)

| Antes | Después |
|---|---|
| `test_fix3b_commit_gpgsign_solo_con_valor_verdadero` | `test_commit_gpgsign_solo_con_valor_verdadero` |
| `test_fix3b_commit_gpgsign_verdadero_permitido` | `test_commit_gpgsign_verdadero_permitido` |

`agent-kits/shared/test_guardrail_envoltorios_xargs_y_salida_de_rama.py` (4)

| Antes | Después |
|---|---|
| `test_gaps_1_2_la_forma_exacta_no_vale_si_bash_la_lee_distinto` | `test_la_forma_exacta_no_vale_si_bash_la_lee_distinto` |
| `test_gaps_7_9_envoltorios_con_el_valor_de_la_opcion_separado` | `test_envoltorios_con_el_valor_de_la_opcion_separado` |
| `test_gaps_5_6_regresiones_del_tokenizador` | `test_el_tokenizador_deniega_las_formas_que_antes_dejaba_pasar` |
| `test_gaps_5_6_lo_que_ya_se_leia_bien_sigue_igual` | `test_el_tokenizador_sigue_permitiendo_lo_que_ya_leia_bien` |

`agent-kits/shared/test_knowledge_index_canonico.py` (3)

| Antes | Después |
|---|---|
| `test_gapT10_comentario_en_medio_de_lista_de_bloque_no_trunca` | `test_comentario_en_medio_de_lista_de_bloque_no_trunca` |
| `test_gapT10_item_vacio_en_medio_de_lista_de_bloque_no_trunca` | `test_item_vacio_en_medio_de_lista_de_bloque_no_trunca` |
| `test_gapT10_realpath_de_la_carpeta_base_se_calcula_una_vez_por_carpeta` | `test_realpath_de_la_carpeta_base_se_calcula_una_vez_por_carpeta` |

`agent-kits/shared/test_plan_review.py` (2)

| Antes | Después |
|---|---|
| `test_gap_b1_c1_sanitized_plan_is_redacted_before_display` | `test_sanitized_plan_is_redacted_before_display` |
| `test_gap_b1_c1_comment_roundtrip_keeps_receipts_readable` | `test_comment_roundtrip_keeps_receipts_readable` |

### Títulos Node

`tests/artifact-dom-security.test.mjs` (1)

| Antes | Después |
|---|---|
| F001    metadata : remote metadata stays literal and cannot run handlers |   metadata : remote metadata stays literal and cannot run handlers |

`tests/codex-query-deadline.test.mjs` (1)

| Antes | Después |
|---|---|
| Codex state: a slow worker start does not consume the native query budget (fix16, gap 21) | Codex state: a slow worker start does not consume the native query budget |

`tests/console-live.test.mjs` (9)

| Antes | Después |
|---|---|
| f4fix1 gap 6: a poll with a new message only inserts that message | a poll with a new message only inserts that message |
| f4fix1 gap 6: an unchanged list is not touched and a dropped node is the only removal | an unchanged list is not touched and a dropped node is the only removal |
| f4fix1 gap 6: only the new assistant messages are announced, once | only the new assistant messages are announced, once |
| f4fix1 gap 6: the log is not a live region and a separate one carries the news | the log is not a live region and a separate one carries the news |
| f4fix2 gap 3: a streamed answer is announced as it grows, never only its first fragment | a streamed answer is announced as it grows, never only its first fragment |
| f4fix2 gap 3: an empty first fragment does not hide the answer | an empty first fragment does not hide the answer |
| T-40 fix1 gap 2: Activity renders a transition and keeps its row on an unchanged poll | Activity renders a transition and keeps its row on an unchanged poll |
| T-40 fix2 gap 5: transition-only polling replaces one leading panel with the newest 20 rows | transition-only polling replaces one leading panel with the newest 20 rows |
| T-40 fix3 gap 2: new activity keeps the unchanged transitions panel | new activity keeps the unchanged transitions panel |

`tests/hook-budget.test.mjs` (1)

| Antes | Después |
|---|---|
| hook budget: the cleanup confirmation is 10 s only for OpenCode informational hooks (fix16, gap 22); guard and the other runtimes keep 500 ms | hook budget: the cleanup confirmation is 10 s only for OpenCode informational hooks; guard and the other runtimes keep 500 ms |

`tests/install-auth.test.mjs` (2)

| Antes | Después |
|---|---|
| H-11 a linked trust anchor (HOME or dotfile) is resolved, not rejected | a linked trust anchor (HOME or dotfile) is resolved, not rejected |
| H-11 a link below the anchor keeps failing with a dedicated error | a link below the anchor keeps failing with a dedicated error |

`tests/install-codex-entry-promotion.test.mjs` (3)

| Antes | Después |
|---|---|
| gap 14: si fallan el rename a destino Y la vuelta atras, la entrada anterior se conserva | si fallan el rename a destino Y la vuelta atras, la entrada anterior se conserva |
| gap 17: en el mismo volumen se mueve por rename, sin copiar | en el mismo volumen se mueve por rename, sin copiar |
| gap 17: si el rename no es posible (otro volumen), se copia como respaldo | si el rename no es posible (otro volumen), se copia como respaldo |

`tests/installer.test.mjs` (95)

| Antes | Después |
|---|---|
| gap B: concurrent edits after the first profile checkpoint survive reinstall | concurrent edits after the first profile checkpoint survive reinstall |
| gap D: a complete profile writes bounded manifest checkpoints | a complete profile writes bounded manifest checkpoints |
| gap B02: an aborted upgrade can retry without adopting or orphaning unchanged old files | an aborted upgrade can retry without adopting or orphaning unchanged old files |
| gap B02: SIGTERM during module retirement keeps ownership and resumes the selected profile | SIGTERM during module retirement keeps ownership and resumes the selected profile |
| gap 1: un JSON del registro que no parsea es un ERROR, no una excusa para sustituirlo | un JSON del registro que no parsea es un ERROR, no una excusa para sustituirlo |
| gap 1: el BOM se tolera al leer y se conserva al escribir | el BOM se tolera al leer y se conserva al escribir |
| gap 1: leerJsonEstricto y ponerRutaEstricta fallan donde el `\|\| {}` tragaba | leerJsonEstricto y ponerRutaEstricta fallan donde el `\|\| {}` tragaba |
| gap 2: con el layout de npm (shim sin extensión + .cmd) se elige el .cmd, nunca el shim | con el layout de npm (shim sin extensión + .cmd) se elige el .cmd, nunca el shim |
| gap 2: un `claude` que solo es shim degrada al respaldo diciéndolo, no revienta | un `claude` que solo es shim degrada al respaldo diciéndolo, no revienta |
| gap 3: `./mi-clon` es una ruta, no un repo de GitHub | `./mi-clon` es una ruta, no un repo de GitHub |
| gap 4: instalar como plugin encima de un `--mode copy` no deja huérfanos | instalar como plugin encima de un `--mode copy` no deja huérfanos |
| gap 4: sin `-y`, el bundle previo no se borra: se avisa con el comando | sin `-y`, el bundle previo no se borra: se avisa con el comando |
| gap 4: `status`/`uninstall` miran los dos nombres de manifiesto | `status`/`uninstall` miran los dos nombres de manifiesto |
| gap 5: si un paso revienta, queda un manifiesto `incompleto` que uninstall acepta | si un paso revienta, queda un manifiesto `incompleto` que uninstall acepta |
| gap 6: desinstalar no borra directorios vacíos que no son nuestros | desinstalar no borra directorios vacíos que no son nuestros |
| gap 7: el marketplace del usuario NO se borra sin permiso; --force-marketplace lo permite | el marketplace del usuario NO se borra sin permiso; --force-marketplace lo permite |
| gap 5 (fix15): ${senal} al instalador con una CLI colgada mata al instalador y a su grupo en menos de 3 s | ${senal} al instalador con una CLI colgada mata al instalador y a su grupo en menos de 3 s |
| gap 8: una CLI colgada no bloquea el instalador (timeout) y se dice qué se está ejecutando | una CLI colgada no bloquea el instalador (timeout) y se dice qué se está ejecutando |
| gap 8: el timeout por defecto son 120 s y se cambia por entorno | el timeout por defecto son 120 s y se cambia por entorno |
| gap 9: las filas del menú se recortan al ancho de la terminal (una fila, una línea física) | las filas del menú se recortan al ancho de la terminal (una fila, una línea física) |
| gap 20: Enter sin marcar nada no es «no he detectado ningún proveedor» | Enter sin marcar nada no es «no he detectado ningún proveedor» |
| gap 10: si `stdout.write` revienta a media tecla, el modo raw y el cursor vuelven | si `stdout.write` revienta a media tecla, el modo raw y el cursor vuelven |
| gap 11: la cabecera de tabla se compara normalizada (comillas y espacios) | la cabecera de tabla se compara normalizada (comillas y espacios) |
| gap 11: un `[[tabla]]` con ese nombre es un error, no algo que tocar a ciegas | un `[[tabla]]` con ese nombre es un error, no algo que tocar a ciegas |
| gap 17: la clave no cae dentro de un array ni de una cadena multilínea | la clave no cae dentro de un array ni de una cadena multilínea |
| gap 18: al cambiar el valor se conserva el comentario de la línea | al cambiar el valor se conserva el comentario de la línea |
| gap 16: desinstalar no RE-CREA la tabla que el usuario había borrado | desinstalar no RE-CREA la tabla que el usuario había borrado |
| gap 14: un `%VAR%` en un argumento llega literal, no expandido | un `%VAR%` en un argumento llega literal, no expandido |
| gap 15: los avisos acumulados se imprimen aunque el paso siguiente reviente | los avisos acumulados se imprimen aunque el paso siguiente reviente |
| gap 19: un fichero del registro que YA existía se conserva (con su `version`) | un fichero del registro que YA existía se conserva (con su `version`) |
| gap B-1: una clave con punto se modifica DONDE está, no se duplica la tabla | una clave con punto se modifica DONDE está, no se duplica la tabla |
| gap B-1: una tabla en línea se edita DENTRO de las llaves | una tabla en línea se edita DENTRO de las llaves |
| gap B-1: instalar sobre una clave con punto deja un config.toml que PARSEA | instalar sobre una clave con punto deja un config.toml que PARSEA |
| gap B-1: instalar sobre una tabla en línea deja un config.toml que PARSEA | instalar sobre una tabla en línea deja un config.toml que PARSEA |
| gap B-1: si la tabla NO está declarada, se crea la cabecera (comportamiento de siempre) | si la tabla NO está declarada, se crea la cabecera (comportamiento de siempre) |
| gap B-1: lo que no se puede editar con seguridad es error del paso y NO toca el fichero | lo que no se puede editar con seguridad es error del paso y NO toca el fichero |
| gap B-1: partirAsignacion lee claves con `@`, puntos y comillas | partirAsignacion lee claves con `@`, puntos y comillas |
| gap B-2/B-13: un manifiesto autenticado de copy sin `files` avisa y NO impide instalar los demás | un manifiesto autenticado de copy sin `files` avisa y NO impide instalar los demás |
| gap B-13: un manifiesto de copy ILEGIBLE se avisa con su ruta, no se ignora en silencio | un manifiesto de copy ILEGIBLE se avisa con su ruta, no se ignora en silencio |
| gap B-3: dos fallos seguidos no pierden el registro del primero (nada de plugin fantasma) | dos fallos seguidos no pierden el registro del primero (nada de plugin fantasma) |
| gap B-3: fusionarRegistro une sin duplicar y conserva `creado` | fusionarRegistro une sin duplicar y conserva `creado` |
| gap B-4: matar el instalador a mitad de la copia deja manifiesto; uninstall no deja huérfanos | matar el instalador a mitad de la copia deja manifiesto; uninstall no deja huérfanos |
| gap B-4: los manejadores de señal se ponen al empezar y se sueltan al terminar | los manejadores de señal se ponen al empezar y se sueltan al terminar |
| gap B-5: una extensión que `correr()` no lanza es `no-ejecutable`, no `si` | una extensión que `correr()` no lanza es `no-ejecutable`, no `si` |
| gap B-5: con un `claude.ps1` en el PATH se usa el respaldo, no se intenta lanzar | con un `claude.ps1` en el PATH se usa el respaldo, no se intenta lanzar |
| gap B-6: se recorre en el ORDEN de PATHEXT, que es el del intérprete de comandos | se recorre en el ORDEN de PATHEXT, que es el del intérprete de comandos |
| gap B-7: un fichero del registro VACÍO que ya existía es un error, no un `{}` | un fichero del registro VACÍO que ya existía es un error, no un `{}` |
| gap B-7: un fichero que NO existe se crea (y no quedan temporales de la escritura atómica) | un fichero que NO existe se crea (y no quedan temporales de la escritura atómica) |
| gap B-8: al migrar de copy a plugin, un fichero EDITADO por el usuario no se borra | al migrar de copy a plugin, un fichero EDITADO por el usuario no se borra |
| gap A-1/B-10: uninstall retires the project instance and preserves populated shared caches | uninstall retires the project instance and preserves populated shared caches |
| gap A-1/B-10: prefijoComun no se sube por encima de lo razonable | prefijoComun no se sube por encima de lo razonable |
| gap B-9: una ruta acabada en barra invertida no se come el argumento siguiente | una ruta acabada en barra invertida no se come el argumento siguiente |
| gap B-11: un timeout que no es un entero > 0 avisa y cae al defecto | un timeout que no es un entero > 0 avisa y cae al defecto |
| gap B-12: al expirar se mata el ÁRBOL y el mensaje dice cómo subir el timeout | al expirar se mata el ÁRBOL y el mensaje dice cómo subir el timeout |
| gap I3-1: forma «${forma.nombre}» — dos pasadas y uninstall dejan el TOML sano | forma «${forma.nombre}» — dos pasadas y uninstall dejan el TOML sano |
| gap I3-1: `features.hooks` con [features.web] declarado cae en features, no en features.web | `features.hooks` con [features.web] declarado cae en features, no en features.web |
| gap I3-1: la post-condicion NO escribe si la clave no habria quedado unica | la post-condicion NO escribe si la clave no habria quedado unica |
| gap I3-1: instalar de verdad sobre la sub-tabla implicita — dos pasadas y uninstall | instalar de verdad sobre la sub-tabla implicita — dos pasadas y uninstall |
| gap I3-2: con el destino abierto por otro proceso se escribe igual, y se dice | con el destino abierto por otro proceso se escribe igual, y se dice |
| gap I3-3: el rename no puede cambiarle los permisos al fichero del usuario | el rename no puede cambiarle los permisos al fichero del usuario |
| gap B-5: fusionar una lista sobre un valor del usuario no lo hace desaparecer | fusionar una lista sobre un valor del usuario no lo hace desaparecer |
| gap A-3: leerRegistro mira TODOS los descriptores y un `false` explícito manda | leerRegistro mira TODOS los descriptores y un `false` explícito manda |
| gap B-1: una entrada de `installed_plugins.json` solo vale para SU scope y SU proyecto | una entrada de `installed_plugins.json` solo vale para SU scope y SU proyecto |
| gap B-2: instalado por la vía sin CLI en scope project, `status` lo ve (y el de otro proyecto, no) | instalado por la vía sin CLI en scope project, `status` lo ve (y el de otro proyecto, no) |
| gap A-3: `status` dice que está APAGADO en vez de un «no» a secas | `status` dice que está APAGADO en vez de un «no» a secas |
| gap I2-1: un `false` en `local` manda sobre el `true` de `project` y de `user` | un `false` en `local` manda sobre el `true` de `project` y de `user` |
| gap I2-1: `status` ve el apagado de `.claude/settings.local.json` | `status` ve el apagado de `.claude/settings.local.json` |
| gap I2-6: `local` es scope de proyecto (exige `projectPath`) y un scope raro no cuenta | `local` es scope de proyecto (exige `projectPath`) y un scope raro no cuenta |
| gap I2-2/I2-7: `mismaRuta` no lanza con un valor que no es cadena y resuelve enlaces | `mismaRuta` no lanza con un valor que no es cadena y resuelve enlaces |
| gap I2-4: los pasos `exec` se lanzan EN `--dir`, así que la CLI registra ese proyecto | los pasos `exec` se lanzan EN `--dir`, así que la CLI registra ese proyecto |
| gap I2-4: ningún paso `exec` de ningún proveedor se queda sin `cwd` | ningún paso `exec` de ningún proveedor se queda sin `cwd` |
| CA-12: uninstall (copy y plugin) nunca toca `.claude/journal/` — es estado, no payload del instalador | uninstall (copy y plugin) nunca toca `.claude/journal/` — es estado, no payload del instalador |
| F3 installer parses an explicit consumer model config | installer parses an explicit consumer model config |
| F3 native plan uses the projected model content and an explicit owned binding | native plan uses the projected model content and an explicit owned binding |
| F3 a recorded unchanged model binding permits updating only the owned agent | a recorded unchanged model binding permits updating only the owned agent |
| F3 explicit model config survives reinstall and clears through valid empty modelos | explicit model config survives reinstall and clears through valid empty modelos |
| F3 invalid explicit model input fails before any installation writes | invalid explicit model input fails before any installation writes |
| F3 Codex model binding lifecycle preserves global provider and consumer edits | Codex model binding lifecycle preserves global provider and consumer edits |
| F3 Codex refuses a binding edited while native registration was running | Codex refuses a binding edited while native registration was running |
| F3 Codex clears local selection and uninstalls its unchanged explicit binding | Codex clears local selection and uninstalls its unchanged explicit binding |
| auditoría H-4: una CLI plantada en el directorio actual no se resuelve ni se ejecuta | una CLI plantada en el directorio actual no se resuelve ni se ejecuta |
| auditoría H-9: un paso merge sobre JSON ilegible falla sin reescribir el fichero | un paso merge sobre JSON ilegible falla sin reescribir el fichero |
| auditoría H-10: un manifiesto no verificable no impide desinstalar los demás proveedores | un manifiesto no verificable no impide desinstalar los demás proveedores |
| auditoría H-11: un HOME enlazado y un dotfile enlazado no bloquean la instalación | un HOME enlazado y un dotfile enlazado no bloquean la instalación |
| auditoría H-11: un enlace DENTRO del proyecto sigue rechazado, con un error propio | un enlace DENTRO del proyecto sigue rechazado, con un error propio |
| auditoría H-13: desde un clon no se copian tests ni cachés de pytest (misma exclusión que npm) | desde un clon no se copian tests ni cachés de pytest (misma exclusión que npm) |
| auditoría menor: avisa al escribir una ruta absoluta en configuración de proyecto compartida | avisa al escribir una ruta absoluta en configuración de proyecto compartida |
| revisión intento 1 (gap 9): un manifiesto plugin no verificable no impide desinstalar la copy del mismo proveedor | un manifiesto plugin no verificable no impide desinstalar la copy del mismo proveedor |
| revisión intento 1 (gap 10): correr no lanza el nombre pelado si la CLI no está en el PATH absoluto | correr no lanza el nombre pelado si la CLI no está en el PATH absoluto |
| revisión intento 2 (C8): correr lanza las CLIs con NoDefaultCurrentDirectoryInExePath=1 | correr lanza las CLIs con NoDefaultCurrentDirectoryInExePath=1 |
| fix16 (gap 11): Ctrl+C durante `codex plugin marketplace add` deja el manifiesto `incompleto` y uninstall lo encuentra | Ctrl+C durante `codex plugin marketplace add` deja el manifiesto `incompleto` y uninstall lo encuentra |
| fix16 (gap 11): los restos `custom-agents-codex-*` de una ejecucion muerta se limpian al arrancar, sin seguir el enlace y sin tocar los de un instalador vivo | los restos `custom-agents-codex-*` de una ejecucion muerta se limpian al arrancar, sin seguir el enlace y sin tocar los de un instalador vivo |
| fix16 (gap 11): la copia temporal del config.toml es solo del usuario (0600 en un directorio 0700) y lleva su marca de propietario | la copia temporal del config.toml es solo del usuario (0600 en un directorio 0700) y lleva su marca de propietario |
| T-27 dentroDeRaiz es la unica comprobacion de raiz del instalador | dentroDeRaiz es la unica comprobacion de raiz del instalador |
| T-27 OpenCode: el manifiesto de la instalacion es exactamente lo que crea y lo que retira la desinstalacion | OpenCode: el manifiesto de la instalacion es exactamente lo que crea y lo que retira la desinstalacion |

`tests/native-guard-adapter-realpath-cache.test.mjs` (1)

| Antes | Después |
|---|---|
| la ubicacion del plugin no se canoniza al cargar: pasa por la cache como las demas rutas (fix10) | la ubicacion del plugin no se canoniza al cargar: pasa por la cache como las demas rutas |

`tests/opencode-plugin.test.mjs` (9)

| Antes | Después |
|---|---|
| the cached context is invalidated by its signature, not by events (H-46) | the cached context is invalidated by its signature, not by events |
| fix15 gap 13: activity events launch no handler  | activity events launch no handler  |
| fix15 gap 13: with sesion.actividad true the activity handler is launched for events and tool calls | with sesion.actividad true the activity handler is launched for events and tool calls |
| f4fix1 gap 3: the context survives real turn events when what it quotes did not change | the context survives real turn events when what it quotes did not change |
| f4fix1 gap 11: a delegated session does not evict the parent context | a delegated session does not evict the parent context |
| f4fix1 gap 10: a medium project tree still yields a reusable signature | a medium project tree still yields a reusable signature |
| f4fix2 gap 6: a cache hit still drains a non-empty outbox, in the background | a cache hit still drains a non-empty outbox, in the background |
| f4fix2 gap 7: the transient replay notice is not cached and the cost markers sign as present or absent | the transient replay notice is not cached and the cost markers sign as present or absent |
| f4fix2 gaps 8 and 9: deep testing/ evidence and the confluence marker do not disable or invalidate the cache | deep testing/ evidence and the confluence marker do not disable or invalidate the cache |

`tests/opencode-realpath-indeterminate.test.mjs` (4)

| Antes | Después |
|---|---|
| fix11 gap 9: a failed first realpath and another path form still saves the own session | a failed first realpath and another path form still saves the own session |
| fix11 gap 9: a failure on the session side only is also indeterminate | a failure on the session side only is also indeterminate |
| fix11 gap 9: a path that does not exist (ENOENT) is a different project, not an indeterminate one | a path that does not exist (ENOENT) is a different project, not an indeterminate one |
| fix11 gap 9: two existing different projects stay different when every realpath works | two existing different projects stay different when every realpath works |

`tests/opencode-realpath-no-fail-open.test.mjs` (4)

| Antes | Después |
|---|---|
| fix10 gap 2: a failed first realpath never leaves the project foreign for good | a failed first realpath never leaves the project foreign for good |
| fix10 gap 2: equal paths still match when every realpath fails (union with resolve()) | equal paths still match when every realpath fails (union with resolve()) |
| fix10 gap 3: a re-pointed link is followed once the cached entry expires | a re-pointed link is followed once the cached entry expires |
| fix10 gap 4: a path that cannot be resolved costs one realpath per window | a path that cannot be resolved costs one realpath per window |

`tests/process-tree-identity-and-deadlines.test.mjs` (3)

| Antes | Después |
|---|---|
| Windows (fix17, gap 3): un proceso ANTERIOR al lanzamiento que cuelga del pid del arbol NO es un descendiente y sobrevive (pid reutilizado) | Windows: un proceso ANTERIOR al lanzamiento que cuelga del pid del arbol NO es un descendiente y sobrevive (pid reutilizado) |
| Consulta nativa: codex colgado con un descendiente y un worker lento (+3 s) no deja huerfanos (gap 4) | Consulta nativa: codex colgado con un descendiente y un worker lento (+3 s) no deja huerfanos |
| /doctor (fix18, gap 14): el arranque lento del helper se descuenta del plazo de la consulta y el total cabe en 10 s | /doctor: el arranque lento del helper se descuenta del plazo de la consulta y el total cabe en 10 s |

`tests/process-tree-taskkill-failure.test.mjs` (2)

| Antes | Después |
|---|---|
| Windows (fix24, gap 15): taskkill falla y la raiz ya murio -> el barrido va con rootAlive=false y un tope de fecha | Windows: taskkill falla y la raiz ya murio -> el barrido va con rootAlive=false y un tope de fecha |
| Windows (fix24, gap 15): taskkill falla y la raiz sigue viva -> el barrido conserva rootAlive=true | Windows: taskkill falla y la raiz sigue viva -> el barrido conserva rootAlive=true |

`tests/process-tree-windows-sweep.test.mjs` (5)

| Antes | Después |
|---|---|
| Windows (fix18, gap 3): el barrido con la raiz MUERTA sobrevive al worker que sale y mata al descendiente huerfano | Windows: el barrido con la raiz MUERTA sobrevive al worker que sale y mata al descendiente huerfano |
| Windows (fix18, gap 3): el barrido se lanza FUERA del job del worker (cmd /c start /b, detached) con -EncodedCommand y el pid ajeno no se mata | Windows: el barrido se lanza FUERA del job del worker (cmd /c start /b, detached) con -EncodedCommand y el pid ajeno no se mata |
| Windows (fix18, gap 3): con la raiz VIVA se confia en taskkill /T: si acierta NO se lanza el barrido y si falla se cae a el | Windows: con la raiz VIVA se confia en taskkill /T: si acierta NO se lanza el barrido y si falla se cae a el |
| Windows (fix18, gap 15): `correr(cmd, ["--version"])` no arranca un worker de node; una orden larga sigue con su worker | Windows: `correr(cmd, ["--version"])` no arranca un worker de node; una orden larga sigue con su worker |
| Windows (fix18, gap 3): el proceso ajeno que reutiliza el pid de la raiz y su hijo sobreviven al barrido | Windows: el proceso ajeno que reutiliza el pid de la raiz y su hijo sobreviven al barrido |

`tests/profile-delivery.test.mjs` (2)

| Antes | Después |
|---|---|
| gap D: profile checkpoints scale with payload groups, not file count | profile checkpoints scale with payload groups, not file count |
| gap B: a profile write revalidates ownership after preflight | a profile write revalidates ownership after preflight |

## T-45 fix1

Renombrado puro (solo el nombre) de lo que la puerta ampliada caza: etiquetas de hallazgo de revisión o auditoría (`R<n>`, `B<n>`, `N01`, `A22`, `c1`, `d01`, `o1`, `Claude06`, `QA2`, `block22`, `fila14`, `qa_a11y01`), corpus numerados de un intento (`bad6`, `legit7`, `paridad7`, `limite15`, `diferencial12`, `propiedad7`), `CA_14`/`criterio_2`, `intento_3`, `fase_6` y los ficheros `*failclosed7`/`*parity9`/`*scan8`/`*differential7`/`*review_fixes`.

### Ficheros

| Antes | Después |
|---|---|
| `tests/test_native_guard_failclosed7.py` | `tests/test_native_guard_clave_del_rol_tras_tool_input_y_evaluador_caido.py` |
| `tests/test_native_guard_parity9.py` | `tests/test_native_guard_escaneres_del_rol_coinciden.py` |
| `tests/test_native_guard_scan8.py` | `tests/test_native_guard_escaner_del_rol_sin_tope.py` |
| `agent-kits/shared/test_guardrail_differential7.py` | `agent-kits/shared/test_guardrail_differential_tokenizador.py` |
| `agent-kits/shared/test_knowledge_portability_review_fixes.py` | `agent-kits/shared/test_knowledge_portability_git_metadata_and_stage_failures.py` |

### Funciones (177)

| Fichero | Antes | Después |
|---|---|---|
| `agent-kits/shared/test_doctor.py` | `test_b45_la_mención_en_negrita_markdown_si_es_un_comando_tecleable` | `test_la_mención_en_negrita_markdown_si_es_un_comando_tecleable` |
| `agent-kits/shared/test_doctor.py` | `test_r4a10_sin_carpeta_commands_la_fila_lo_dice_y_no_inventa_un_nombre` | `test_sin_carpeta_commands_la_fila_lo_dice_y_no_inventa_un_nombre` |
| `agent-kits/shared/test_doctor.py` | `test_r4a18_la_fila_dice_de_que_runtime_es_el_espacio_de_nombres` | `test_la_fila_dice_de_que_runtime_es_el_espacio_de_nombres` |
| `agent-kits/shared/test_doctor.py` | `test_r4a25_una_ruta_con_glob_no_cuenta_como_mencion_de_comando` | `test_una_ruta_con_glob_no_cuenta_como_mencion_de_comando` |
| `agent-kits/shared/test_doctor.py` | `test_r4a37_una_ruta_relativa_o_del_home_tampoco_es_un_comando` | `test_una_ruta_relativa_o_del_home_tampoco_es_un_comando` |
| `agent-kits/shared/test_doctor.py` | `test_r4a3_la_nota_al_pie_ya_no_satisface_la_comprobacion` | `test_la_nota_al_pie_ya_no_satisface_la_comprobacion` |
| `agent-kits/shared/test_git_verification.py` | `test_review_b12_command_boundaries_and_wrapper_clusters_cannot_hide_denial` | `test_command_boundaries_and_wrapper_clusters_cannot_hide_denial` |
| `agent-kits/shared/test_git_verification.py` | `test_review_b12_quoted_text_and_line_continuation_preserve_permission` | `test_quoted_text_and_line_continuation_preserve_permission` |
| `agent-kits/shared/test_guardrail_control_c_no_ascii.py` | `test_diferencial13_si_bash_ejecuta_git_con_c_no_ascii_el_guardarrail_deniega` | `test_diferencial_si_bash_ejecuta_git_con_c_no_ascii_el_guardarrail_deniega` |
| `agent-kits/shared/test_guardrail_delimitacion_ansi_c_y_coste_lineal.py` | `test_diferencial12_si_bash_ejecuta_git_el_guardarrail_deniega` | `test_diferencial_si_bash_ejecuta_git_el_guardarrail_deniega` |
| `agent-kits/shared/test_guardrail_differential.py` | `test_bad6_el_guardarrail_deniega` | `test_heredocs_interpretes_y_envoltorios_se_deniegan` |
| `agent-kits/shared/test_guardrail_differential.py` | `test_legit6_el_flujo_normal_sigue_permitido` | `test_heredocs_redirecciones_y_envoltorios_legitimos_siguen_permitidos` |
| `agent-kits/shared/test_guardrail_differential.py` | `test_paridad6_cada_bad_cambia_el_centinela_en_bash_real` | `test_paridad_cada_heredoc_interprete_o_envoltorio_cambia_el_centinela_en_bash_real` |
| `agent-kits/shared/test_guardrail_differential7.py` | `test_bad7_el_guardarrail_deniega` | `test_el_corpus_del_tokenizador_se_deniega` |
| `agent-kits/shared/test_guardrail_differential7.py` | `test_falso_deny_aceptado_7` | `test_falso_deny_aceptado_de_la_linea_que_empieza_por_el_delimitador` |
| `agent-kits/shared/test_guardrail_differential7.py` | `test_legit7_el_flujo_normal_sigue_permitido` | `test_el_flujo_normal_del_corpus_del_tokenizador_sigue_permitido` |
| `agent-kits/shared/test_guardrail_differential7.py` | `test_limite7_bash_lo_ejecuta_y_el_guardarrail_no_lo_ve` | `test_limite_del_tokenizador_bash_lo_ejecuta_y_el_guardarrail_no_lo_ve` |
| `agent-kits/shared/test_guardrail_differential7.py` | `test_paridad7_cada_bad_cambia_el_centinela_en_bash_real` | `test_paridad_cada_forma_del_tokenizador_cambia_el_centinela_en_bash_real` |
| `agent-kits/shared/test_guardrail_differential7.py` | `test_propiedad7_si_el_guardarrail_permite_bash_no_toca_el_centinela` | `test_propiedad_del_tokenizador_si_el_guardarrail_permite_bash_no_toca_el_centinela` |
| `agent-kits/shared/test_guardrail_git_en_cualquier_posicion.py` | `test_diferencial16_las_sondas_de_las_lentes_a_y_b_con_bash_real` | `test_diferencial_cada_sonda_que_bash_ejecuta_con_git_se_deniega` |
| `agent-kits/shared/test_guardrail_git_en_cualquier_posicion.py` | `test_diferencial16_si_bash_ejecuta_git_el_guardarrail_deniega` | `test_diferencial_si_bash_ejecuta_git_el_guardarrail_deniega` |
| `agent-kits/shared/test_guardrail_git_en_cualquier_posicion.py` | `test_limite16_el_guardarrail_no_ve_estas_formas` | `test_limite_el_guardarrail_no_ve_estas_formas` |
| `agent-kits/shared/test_guardrail_lectura_opaca_deniega_siempre.py` | `test_diferencial14_si_bash_ejecuta_git_el_guardarrail_deniega` | `test_diferencial_si_bash_ejecuta_git_el_guardarrail_deniega` |
| `agent-kits/shared/test_guardrail_rama_sin_ambiguedad_de_ruta.py` | `test_diferencial18_si_bash_ejecuta_git_el_guardarrail_deniega_todas_las_formas_malas` | `test_diferencial_si_bash_ejecuta_git_el_guardarrail_deniega_todas_las_formas_malas` |
| `agent-kits/shared/test_guardrail_rama_sin_ambiguedad_de_ruta.py` | `test_limite18_bash_ejecuta_git_y_el_guardarrail_lo_permite_con_programas_con_shim` | `test_limite_bash_ejecuta_git_y_el_guardarrail_lo_permite_con_programas_con_shim` |
| `agent-kits/shared/test_guardrail_rama_sin_ambiguedad_de_ruta.py` | `test_limite18_el_guardarrail_no_ve_las_cadenas_de_programas_fuera_de_la_tabla` | `test_limite_el_guardarrail_no_ve_las_cadenas_de_programas_fuera_de_la_tabla` |
| `agent-kits/shared/test_guardrail_reanclaje_y_rama_por_lista_blanca.py` | `test_diferencial17_si_bash_ejecuta_git_el_guardarrail_deniega` | `test_diferencial_si_bash_ejecuta_git_el_guardarrail_deniega` |
| `agent-kits/shared/test_guardrail_tabla_de_envoltorios_y_punto_fijo.py` | `test_diferencial15_si_bash_ejecuta_git_el_guardarrail_deniega` | `test_diferencial_si_bash_ejecuta_git_el_guardarrail_deniega` |
| `agent-kits/shared/test_guardrail_tabla_de_envoltorios_y_punto_fijo.py` | `test_limite15_bash_ejecuta_las_formas_de_llaves_y_parametros` | `test_limite_bash_ejecuta_las_formas_de_llaves_y_parametros` |
| `agent-kits/shared/test_guardrail_tabla_de_envoltorios_y_punto_fijo.py` | `test_limite15_el_guardarrail_no_ve_la_expansion_en_la_palabra_de_mando` | `test_limite_el_guardarrail_no_ve_la_expansion_en_la_palabra_de_mando` |
| `agent-kits/shared/test_knowledge_curation.py` | `test_review_b23_b1_does_not_adopt_foreign_record_hardlink` | `test_does_not_adopt_foreign_record_hardlink` |
| `agent-kits/shared/test_knowledge_curation.py` | `test_review_b23_b1_recovers_record_link_before_staging_cleanup` | `test_recovers_record_link_before_staging_cleanup` |
| `agent-kits/shared/test_knowledge_curation.py` | `test_review_b23_b3_comparison_alias_is_not_a_destination` | `test_comparison_alias_is_not_a_destination` |
| `agent-kits/shared/test_knowledge_curation.py` | `test_review_b23_b3_comparison_aliases_reserve_legacy_names` | `test_comparison_aliases_reserve_legacy_names` |
| `agent-kits/shared/test_knowledge_curation.py` | `test_review_b23_b3_invalid_comparison_aliases_have_no_effect` | `test_invalid_comparison_aliases_have_no_effect` |
| `agent-kits/shared/test_knowledge_curation.py` | `test_review_b23_b4_invalid_metadata_diagnostics_redact_secrets` | `test_invalid_metadata_diagnostics_redact_secrets` |
| `agent-kits/shared/test_knowledge_curation.py` | `test_review_d23_d1_apply_does_not_reload_unrelated_completed_history` | `test_apply_does_not_reload_unrelated_completed_history` |
| `agent-kits/shared/test_knowledge_curation.py` | `test_review_d23_d1_recovery_rejects_misplaced_or_duplicate_intent` | `test_recovery_rejects_misplaced_or_duplicate_intent` |
| `agent-kits/shared/test_knowledge_schema.py` | `test_CA_14_carpeta_sin_alfanumericos_no_propone_ca` | `test_carpeta_sin_alfanumericos_no_cae_al_prefijo_comun` |
| `agent-kits/shared/test_knowledge_schema.py` | `test_CA_14_cli_setup_id_prefix_exit_codes` | `test_cli_setup_id_prefix_exit_codes` |
| `agent-kits/shared/test_knowledge_schema.py` | `test_CA_14_id_prefix_invalido_rechaza_y_no_guarda` | `test_id_prefix_invalido_rechaza_y_no_guarda` |
| `agent-kits/shared/test_knowledge_schema.py` | `test_CA_14_instalacion_nueva_guarda_el_id_prefix_y_nada_mas` | `test_instalacion_nueva_guarda_el_id_prefix_y_nada_mas` |
| `agent-kits/shared/test_knowledge_schema.py` | `test_CA_14_preparar_no_escribe_sin_aplicar` | `test_preparar_no_escribe_sin_aplicar` |
| `agent-kits/shared/test_knowledge_schema.py` | `test_CA_14_propone_el_slug_de_la_carpeta_y_valida_la_forma` | `test_propone_el_slug_de_la_carpeta_y_valida_la_forma` |
| `agent-kits/shared/test_knowledge_schema.py` | `test_CA_14_sin_taxonomy_json_lo_crea_desde_la_plantilla` | `test_sin_taxonomy_json_lo_crea_desde_la_plantilla` |
| `agent-kits/shared/test_knowledge_schema.py` | `test_CA_14_taxonomy_ilegible_o_invalida_no_se_pisa` | `test_taxonomy_ilegible_o_invalida_no_se_pisa` |
| `agent-kits/shared/test_ledger_archive.py` | `test_en_seco_no_escribe_nada_y_propone_solo_el_intento_1` | `test_en_seco_no_escribe_nada_y_propone_solo_el_primer_intento` |
| `agent-kits/shared/test_native_guardrail.py` | `test_r5_claude_nel_filename_does_not_hide_later_multiedit_target` | `test_claude_nel_filename_does_not_hide_later_multiedit_target` |
| `agent-kits/shared/test_native_guardrail.py` | `test_r5_nel_filename_does_not_hide_later_patch_target` | `test_nel_filename_does_not_hide_later_patch_target` |
| `agent-kits/shared/test_native_guardrail.py` | `test_r5_nel_filename_preserved_in_supported_path_schema` | `test_nel_filename_preserved_in_supported_path_schema` |
| `agent-kits/shared/test_native_guardrail.py` | `test_r6_large_native_heredoc_returns_bounded_decision_after_ready` | `test_large_native_heredoc_returns_bounded_decision_after_ready` |
| `agent-kits/shared/test_native_guardrail.py` | `test_r6_native_heredoc_keeps_last_literal_closer_and_body_exact` | `test_native_heredoc_keeps_last_literal_closer_and_body_exact` |
| `agent-kits/shared/test_redact.py` | `test_c1_argumentos_corrientes_no_se_tocan` | `test_argumentos_corrientes_no_se_tocan` |
| `agent-kits/shared/test_redact.py` | `test_c1_clave_sensible_tras_prefijo_o_guion_bajo_se_redacta` | `test_clave_sensible_tras_prefijo_o_guion_bajo_se_redacta` |
| `agent-kits/shared/test_redact.py` | `test_c1_curl_usuario_y_clave_se_redacta` | `test_curl_usuario_y_clave_se_redacta` |
| `agent-kits/shared/test_redact.py` | `test_c1_mysql_clave_pegada_a_p_se_redacta` | `test_mysql_clave_pegada_a_p_se_redacta` |
| `agent-kits/shared/test_redact.py` | `test_c1_redactar_dos_veces_es_una` | `test_redactar_dos_veces_es_una` |
| `agent-kits/shared/test_roadmap_sync.py` | `test_check_cubre_los_tipos_del_criterio_2` | `test_check_ve_ledger_rancio_reabierto_cierre_olvidado_plan_spec_e_indice` |
| `agent-kits/shared/test_scope_check_commit_selection.py` | `test_fila14_A_change_after_preview_invalidates_without_writes` | `test_A_change_after_preview_invalidates_without_writes` |
| `agent-kits/shared/test_scope_check_commit_selection.py` | `test_fila14_HEAD_change_after_preview_invalidates_even_if_A_is_unchanged` | `test_HEAD_change_after_preview_invalidates_even_if_A_is_unchanged` |
| `agent-kits/shared/test_scope_check_commit_selection.py` | `test_fila14_builtin_only_commits_reviewed_A_and_preserves_exact_B_staging` | `test_builtin_only_commits_reviewed_A_and_preserves_exact_B_staging` |
| `agent-kits/shared/test_scope_check_commit_selection.py` | `test_fila14_custom_clean_filter_is_reported_before_projecting_a_commit_blob` | `test_custom_clean_filter_is_reported_before_projecting_a_commit_blob` |
| `agent-kits/shared/test_scope_check_commit_selection.py` | `test_fila14_descriptor_metadata_matches_safe_reader` | `test_descriptor_metadata_matches_safe_reader` |
| `agent-kits/shared/test_scope_check_commit_selection.py` | `test_fila14_external_diff_and_textconv_are_not_executed_by_reader` | `test_external_diff_and_textconv_are_not_executed_by_reader` |
| `agent-kits/shared/test_scope_check_commit_selection.py` | `test_fila14_foreign_staging_in_A_is_conflict_and_not_silently_replaced` | `test_foreign_staging_in_A_is_conflict_and_not_silently_replaced` |
| `agent-kits/shared/test_scope_check_commit_selection.py` | `test_fila14_index_change_after_preview_invalidates_even_if_A_is_unchanged` | `test_index_change_after_preview_invalidates_even_if_A_is_unchanged` |
| `agent-kits/shared/test_scope_check_commit_selection.py` | `test_fila14_invalid_selections_are_rejected_without_repo_effects` | `test_invalid_selections_are_rejected_without_repo_effects` |
| `agent-kits/shared/test_scope_check_commit_selection.py` | `test_fila14_malformed_and_altered_snapshots_are_rejected_readonly` | `test_malformed_and_altered_snapshots_are_rejected_readonly` |
| `agent-kits/shared/test_scope_check_commit_selection.py` | `test_fila14_missing_index_returns_explicit_invalid_without_recreating_it` | `test_missing_index_returns_explicit_invalid_without_recreating_it` |
| `agent-kits/shared/test_scope_check_commit_selection.py` | `test_fila14_mode_only_foreign_staging_is_conflict_even_when_blob_is_same` | `test_mode_only_foreign_staging_is_conflict_even_when_blob_is_same` |
| `agent-kits/shared/test_scope_check_commit_selection.py` | `test_fila14_new_selected_file_requires_explicit_intent_to_add_then_preserves_B` | `test_new_selected_file_requires_explicit_intent_to_add_then_preserves_B` |
| `agent-kits/shared/test_scope_check_commit_selection.py` | `test_fila14_non_UTF8_plaintext_patch_keeps_exact_bytes_as_base64_and_SHA` | `test_non_UTF8_plaintext_patch_keeps_exact_bytes_as_base64_and_SHA` |
| `agent-kits/shared/test_scope_check_commit_selection.py` | `test_fila14_preview_is_readonly_and_separates_chosen_staged_and_excluded` | `test_preview_is_readonly_and_separates_chosen_staged_and_excluded` |
| `agent-kits/shared/test_scope_check_commit_selection.py` | `test_fila14_reader_pins_optional_locks_itself_when_caller_omits_them` | `test_reader_pins_optional_locks_itself_when_caller_omits_them` |
| `agent-kits/shared/test_scope_check_commit_selection.py` | `test_fila14_rehashed_snapshot_cannot_hide_other_staged_paths` | `test_rehashed_snapshot_cannot_hide_other_staged_paths` |
| `agent-kits/shared/test_scope_check_commit_selection.py` | `test_fila14_replaced_selected_directory_returns_explicit_invalid` | `test_replaced_selected_directory_returns_explicit_invalid` |
| `agent-kits/shared/test_scope_check_commit_selection.py` | `test_fila14_selected_deletion_is_reviewed_and_only_commit_preserves_B` | `test_selected_deletion_is_reviewed_and_only_commit_preserves_B` |
| `agent-kits/shared/test_scope_check_commit_selection.py` | `test_fila14_selected_hardlink_and_oversize_are_explicit_conflicts` | `test_selected_hardlink_and_oversize_are_explicit_conflicts` |
| `agent-kits/shared/test_scope_check_commit_selection.py` | `test_fila14_unselected_FIFO_is_metadata_only` | `test_unselected_FIFO_is_metadata_only` |
| `agent-kits/shared/test_scope_check_commit_selection.py` | `test_fila14_unselected_custom_filter_is_not_executed_to_list_other_changes` | `test_unselected_custom_filter_is_not_executed_to_list_other_changes` |
| `agent-kits/shared/test_scope_check_commit_selection.py` | `test_fila14_unselected_huge_bodies_are_not_read_by_Python` | `test_unselected_huge_bodies_are_not_read_by_Python` |
| `agent-kits/shared/test_scope_check_commit_selection.py` | `test_fila14_unselected_parent_redirect_is_metadata_only` | `test_unselected_parent_redirect_is_metadata_only` |
| `agent-kits/shared/test_usage_meter.py` | `test_b4_con_90s_de_separacion_no_hay_solape` | `test_con_90s_de_separacion_no_hay_solape` |
| `agent-kits/shared/test_usage_meter.py` | `test_b4_marcadores_encadenados_dentro_de_60s_duplican_solape` | `test_marcadores_encadenados_dentro_de_60s_duplican_solape` |
| `evals/test_evals.py` | `test_A23_QA4_1_cleanup_diagnostic_and_retained_cwd_use_real_shared_redactor` | `test_cleanup_diagnostic_and_retained_cwd_use_real_shared_redactor` |
| `evals/test_evals.py` | `test_A23_QA4_1_cleanup_redactor_failure_never_persists_consumer_text` | `test_cleanup_redactor_failure_never_persists_consumer_text` |
| `skills/knowledge-category-template/scripts/test_category_template.py` | `test_B2_policy_snapshot_supports_declared_backends_without_config_writes` | `test_policy_snapshot_supports_declared_backends_without_config_writes` |
| `skills/knowledge-category-template/scripts/test_category_template.py` | `test_B2_proposals_work_when_valid_taxonomy_omits_id_prefix` | `test_proposals_work_when_valid_taxonomy_omits_id_prefix` |
| `skills/knowledge-category-template/scripts/test_category_template.py` | `test_D2_proposals_reuse_the_original_policy_bytes_snapshot` | `test_proposals_reuse_the_original_policy_bytes_snapshot` |
| `skills/knowledge-services/scripts/test_knowledge_sync.py` | `test_CA_15_aviso_grupo_adaptador_sin_la_funcion_sale_2` | `test_aviso_grupo_adaptador_sin_la_funcion_sale_2` |
| `skills/knowledge-services/scripts/test_knowledge_sync.py` | `test_CA_15_aviso_grupo_delegado_en_el_adaptador_y_exit_0` | `test_aviso_grupo_delegado_en_el_adaptador_y_exit_0` |
| `skills/knowledge-services/scripts/test_knowledge_sync.py` | `test_CA_15_aviso_grupo_es_excluyente_con_los_otros_modos` | `test_aviso_grupo_es_excluyente_con_los_otros_modos` |
| `skills/knowledge-services/scripts/test_knowledge_sync.py` | `test_CA_15_consultar_servidor_sin_avisos_grupo_es_error_de_uso` | `test_consultar_servidor_sin_avisos_grupo_es_error_de_uso` |
| `skills/knowledge-services/scripts/test_knowledge_sync.py` | `test_CA_15_un_estado_grupo_que_lanza_degrada_a_no_verificado_exit_0` | `test_un_estado_grupo_que_lanza_degrada_a_no_verificado_exit_0` |
| `skills/knowledge-services/scripts/test_knowledge_sync.py` | `test_la_causa_sanea_bidi_separadores_unicode_y_c1` | `test_la_causa_sanea_bidi_separadores_unicode_y_controles_u0080_a_u009f` |
| `tests/test_agent_activity_store.py` | `test_a2_codex_mcp_publishes_events_without_replace_retries` | `test_codex_mcp_publishes_events_without_replace_retries` |
| `tests/test_agent_activity_store.py` | `test_a2_ordinary_tool_events_keep_the_bounded_replace_retries` | `test_ordinary_tool_events_keep_the_bounded_replace_retries` |
| `tests/test_agent_activity_store.py` | `test_a2_single_attempt_on_a_windows_sharing_violation` | `test_single_attempt_on_a_windows_sharing_violation` |
| `tests/test_agent_activity_store.py` | `test_c1_prefixed_and_argument_secrets_are_redacted_in_events_and_history` | `test_prefixed_and_argument_secrets_are_redacted_in_events_and_history` |
| `tests/test_agent_activity_store.py` | `test_c2_patch_summary_keeps_the_trailing_space_and_cr_trim` | `test_patch_summary_keeps_the_trailing_space_and_cr_trim` |
| `tests/test_agent_activity_store.py` | `test_c2_patch_summary_with_a_long_whitespace_run_is_linear` | `test_patch_summary_with_a_long_whitespace_run_is_linear` |
| `tests/test_agent_activity_store.py` | `test_d2_burst_of_eight_parallel_tool_events_on_a_full_ring_loses_none` | `test_burst_of_eight_parallel_tool_events_on_a_full_ring_loses_none` |
| `tests/test_agent_activity_tail.py` | `test_d2_rafaga_sobre_el_anillo_lleno_con_la_espera_REAL_no_pierde_ninguno` | `test_rafaga_sobre_el_anillo_lleno_con_la_espera_REAL_no_pierde_ninguno` |
| `tests/test_artifact_renderer.py` | `test_Claude06_renderer_references_explicitly_pass_a_json_file_path` | `test_renderer_references_explicitly_pass_a_json_file_path` |
| `tests/test_audit_briefs.py` | `test_R4_document_marker_is_scoped_to_project_docs` | `test_document_marker_is_scoped_to_project_docs` |
| `tests/test_audit_briefs.py` | `test_R5_brief_preserves_heading_criteria_and_following_verification` | `test_brief_preserves_heading_criteria_and_following_verification` |
| `tests/test_audit_briefs.py` | `test_R6_design_paths_retain_related_approved_decisions` | `test_design_paths_retain_related_approved_decisions` |
| `tests/test_audit_console.py` | `test_r13_dead_driver_is_closed_and_detached_before_resuming` | `test_dead_driver_is_closed_and_detached_before_resuming` |
| `tests/test_audit_console.py` | `test_r13_failed_turn_allows_a_new_explicit_message` | `test_failed_turn_allows_a_new_explicit_message` |
| `tests/test_audit_console.py` | `test_r13_verified_idle_poll_recovers_after_transient_monitor_failure` | `test_verified_idle_poll_recovers_after_transient_monitor_failure` |
| `tests/test_audit_console.py` | `test_r14_long_plan_name_routes_to_the_canonical_directory` | `test_long_plan_name_routes_to_the_canonical_directory` |
| `tests/test_audit_exports.py` | `test_r18_portable_router_has_a_catalog_matching_delivered_skills` | `test_portable_router_has_a_catalog_matching_delivered_skills` |
| `tests/test_audit_exports.py` | `test_r19_preflight_rejects_hardlink_before_any_export_is_written` | `test_preflight_rejects_hardlink_before_any_export_is_written` |
| `tests/test_audit_jira.py` | `test_r20_planned_comment_redacts_recognized_secret` | `test_planned_comment_redacts_recognized_secret` |
| `tests/test_audit_jira.py` | `test_r22_generated_commands_keep_config_and_state_from_foreign_cwd` | `test_generated_commands_keep_config_and_state_from_foreign_cwd` |
| `tests/test_audit_jira.py` | `test_r22_nested_invocation_finds_parent_opt_in` | `test_nested_invocation_finds_parent_opt_in` |
| `tests/test_audit_journal.py` | `test_r23_capability_probe_does_not_write_bytecode_or_leak_global_flag` | `test_capability_probe_does_not_write_bytecode_or_leak_global_flag` |
| `tests/test_audit_journal.py` | `test_r24_capture_does_not_append_to_hardlinked_gitignore` | `test_capture_does_not_append_to_hardlinked_gitignore` |
| `tests/test_audit_journal.py` | `test_r24_default_queue_cannot_follow_a_junction` | `test_default_queue_cannot_follow_a_junction` |
| `tests/test_audit_journal.py` | `test_r24_entry_reader_is_bounded_and_rejects_hardlinks` | `test_entry_reader_is_bounded_and_rejects_hardlinks` |
| `tests/test_audit_journal.py` | `test_r24_materialization_cannot_follow_journal_parent_junction` | `test_materialization_cannot_follow_journal_parent_junction` |
| `tests/test_audit_journal.py` | `test_r24_prompt_reader_does_not_follow_a_shared_log` | `test_prompt_reader_does_not_follow_a_shared_log` |
| `tests/test_audit_journal.py` | `test_r24_unowned_readme_is_preserved_before_materialization` | `test_unowned_readme_is_preserved_before_materialization` |
| `tests/test_audit_knowledge.py` | `test_r11_staging_excludes_security_reports_without_user_excludes` | `test_staging_excludes_security_reports_without_user_excludes` |
| `tests/test_audit_knowledge.py` | `test_r12_categoryless_agent_proposal_has_immutable_origin` | `test_categoryless_agent_proposal_has_immutable_origin` |
| `tests/test_audit_knowledge.py` | `test_r9_replay_revalidates_before_sending` | `test_replay_revalidates_before_sending` |
| `tests/test_audit_ledger.py` | `test_R16_unicode_inside_fence_cannot_shift_state_mutation` | `test_unicode_inside_fence_cannot_shift_state_mutation` |
| `tests/test_audit_ledger.py` | `test_R17_archive_preserves_ledger_mode` | `test_archive_preserves_ledger_mode` |
| `tests/test_audit_ledger.py` | `test_R17_archive_rejects_a_redirected_parent` | `test_archive_rejects_a_redirected_parent` |
| `tests/test_audit_ledger.py` | `test_R17_archive_rejects_a_successful_interleaved_ledger_update` | `test_archive_rejects_a_successful_interleaved_ledger_update` |
| `tests/test_audit_ledger.py` | `test_R7_git_quoted_unicode_and_literal_arrow_are_real_paths` | `test_git_quoted_unicode_and_literal_arrow_are_real_paths` |
| `tests/test_audit_ledger.py` | `test_R8_old_calibration_cannot_close_a_new_initiative_with_same_slug` | `test_old_calibration_cannot_close_a_new_initiative_with_same_slug` |
| `tests/test_code_context.py` | `test_d01_reuses_source_availability_within_each_query` | `test_reuses_source_availability_within_each_query` |
| `tests/test_code_context.py` | `test_d01_reuses_unavailable_source_failures` | `test_reuses_unavailable_source_failures` |
| `tests/test_codex_command_transport.py` | `test_A22_1_documented_native_invocations_resolve_to_packaged_adapters` | `test_documented_native_invocations_resolve_to_packaged_adapters` |
| `tests/test_codex_command_transport.py` | `test_A22_2_block22_review_header_and_rows_reach_ledger_consumers` | `test_review_header_and_rows_reach_ledger_consumers` |
| `tests/test_export_interop.py` | `test_review_b23_b2_curator_keeps_service_decisions_without_direct_edit_permissions` | `test_curator_keeps_service_decisions_without_direct_edit_permissions` |
| `tests/test_hook_network_egress.py` | `test_B23_QA2_1_parser_identity_mutation_does_not_hide_argv` | `test_parser_identity_mutation_does_not_hide_argv` |
| `tests/test_knowledge_approved_retrieval.py` | `test_a1_compatibility_fallback_is_forwarded_without_new_definition` | `test_compatibility_fallback_is_forwarded_without_new_definition` |
| `tests/test_knowledge_approved_retrieval.py` | `test_b1_local_reader_rejects_non_scalar_tags_without_changing_full_index` | `test_local_reader_rejects_non_scalar_tags_without_changing_full_index` |
| `tests/test_knowledge_approved_retrieval.py` | `test_b1_optional_lists_degrade_approved_and_preserve_legacy` | `test_optional_lists_degrade_approved_and_preserve_legacy` |
| `tests/test_knowledge_approved_retrieval.py` | `test_b2_partial_shared_kit_cli_and_api_fail_closed_without_traceback` | `test_partial_shared_kit_cli_and_api_fail_closed_without_traceback` |
| `tests/test_knowledge_category_documentation.py` | `test_A2_curator_contract_and_catalog_descriptions_expose_new_fields` | `test_curator_contract_and_catalog_descriptions_expose_new_fields` |
| `tests/test_knowledge_category_documentation.py` | `test_A3_category_index_links_resolve_to_existing_workflow_headings` | `test_category_index_links_resolve_to_existing_workflow_headings` |
| `tests/test_memory_local_recovery.py` | `test_N01_restore_preserves_bytes_authority_queries_and_queue_states` | `test_restore_preserves_bytes_authority_queries_and_queue_states` |
| `tests/test_memory_local_recovery.py` | `test_N02_cache_rebuild_and_readonly_view` | `test_cache_rebuild_and_readonly_view` |
| `tests/test_memory_local_recovery.py` | `test_N03_cut_before_capture_publish_is_unconfirmed_and_log_recoverable` | `test_cut_before_capture_publish_is_unconfirmed_and_log_recoverable` |
| `tests/test_memory_local_recovery.py` | `test_N04_confirmed_capture_survives_cut_and_restart_once` | `test_confirmed_capture_survives_cut_and_restart_once` |
| `tests/test_memory_local_recovery.py` | `test_N05_manifest_failure_visible_then_restored_replay_idempotent` | `test_manifest_failure_visible_then_restored_replay_idempotent` |
| `tests/test_memory_local_recovery.py` | `test_N06_torn_or_tampered_backup_rejected_before_destination_mutation` | `test_torn_or_tampered_backup_rejected_before_destination_mutation` |
| `tests/test_memory_local_recovery.py` | `test_N07_candidate_exclusion_legacy_authority_and_collision_after_restore` | `test_candidate_exclusion_legacy_authority_and_collision_after_restore` |
| `tests/test_memory_local_recovery.py` | `test_N08_view_status_are_readonly_offline_and_missing_outbox_is_degraded` | `test_view_status_are_readonly_offline_and_missing_outbox_is_degraded` |
| `tests/test_memory_local_recovery.py` | `test_N09_project_scope_private_turn_and_redaction_survive_restore` | `test_project_scope_private_turn_and_redaction_survive_restore` |
| `tests/test_nemesis_tools.py` | `test_A01_catalog_describes_current_pinned_installer` | `test_catalog_describes_current_pinned_installer` |
| `tests/test_nemesis_tools.py` | `test_B1_source_python_imports_its_verified_sibling_with_isolation` | `test_source_python_imports_its_verified_sibling_with_isolation` |
| `tests/test_nemesis_tools.py` | `test_B2_requirements_checkout_is_explicitly_lf` | `test_requirements_checkout_is_explicitly_lf` |
| `tests/test_nemesis_tools.py` | `test_Claude04_agent_passes_only_explicitly_authorized_tool_names` | `test_agent_passes_only_explicitly_authorized_tool_names` |
| `tests/test_outcome_evals.py` | `test_b02_cli_redacts_quoted_secret_before_json_serialization` | `test_cli_redacts_quoted_secret_before_json_serialization` |
| `tests/test_outcome_evals.py` | `test_b02_redaction_collision_cannot_drop_a_variant` | `test_redaction_collision_cannot_drop_a_variant` |
| `tests/test_outcome_evals.py` | `test_b03_cli_rejects_extreme_negative_metric_without_traceback` | `test_cli_rejects_extreme_negative_metric_without_traceback` |
| `tests/test_panel_activity_server.py` | `test_d1_history_validation_loads_agent_activity_once_per_request` | `test_history_validation_loads_agent_activity_once_per_request` |
| `tests/test_panel_inicio_ui.py` | `test_b1_actividad_reanuda_el_sondeo_al_volver_la_pestana` | `test_actividad_reanuda_el_sondeo_al_volver_la_pestana` |
| `tests/test_panel_inicio_ui.py` | `test_b1_respuesta_llegada_con_la_pestana_oculta_no_detiene_el_sondeo` | `test_respuesta_llegada_con_la_pestana_oculta_no_detiene_el_sondeo` |
| `tests/test_panel_memoria_ui.py` | `test_aria_label_solo_en_elementos_con_rol_fix_qa_a11y01` | `test_aria_label_solo_en_elementos_con_rol` |
| `tests/test_panel_server.py` | `test_review_b1_title_budget_marks_projection_partial` | `test_title_budget_marks_projection_partial` |
| `tests/test_panel_server.py` | `test_review_b1_unknown_task_state_is_explicit` | `test_unknown_task_state_is_explicit` |
| `tests/test_plan_review_caller.py` | `test_B1_invalid_open_exit_zero_never_starts_server` | `test_invalid_open_exit_zero_never_starts_server` |
| `tests/test_plan_review_open.py` | `test_B1_resume_validates_real_owner_historical_consumer` | `test_resume_validates_real_owner_historical_consumer` |
| `tests/test_plan_review_open.py` | `test_B3_json_boundaries_fail_closed` | `test_json_boundaries_fail_closed` |
| `tests/test_project_pieces.py` | `test_o1_property_uses_full_content_lf_hash_and_detects_modification` | `test_property_uses_full_content_lf_hash_and_detects_modification` |
| `tests/test_redact_corpus_de_no_regresion_y_coste_lineal.py` | `test_non_regression_list_of_intento_3` | `test_non_regression_secrets_stay_redacted` |
| `tests/test_retired_backends_absent.py` | `test_criterio_1_y_verificacion_de_la_retirada_admiten_la_fixture_historica` | `test_el_criterio_y_la_verificacion_de_la_retirada_admiten_la_fixture_historica` |
| `tests/test_roadmap_dueno_unico_del_indice_y_cierre_del_ledger.py` | `test_el_ledger_lo_cierra_la_fase_6` | `test_el_ledger_lo_cierra_la_fase_de_cierre` |
| `tests/test_roadmap_la_prosa_y_el_panel_dicen_lo_que_hace_la_herramienta.py` | `test_criterio_2_cita_los_tipos_que_cubre_el_test` | `test_el_criterio_de_check_cita_los_tipos_que_cubre_el_test` |
| `tests/test_token_efficiency_distribution.py` | `test_A1_delegation_transmits_read_rules_and_returns_findings` | `test_delegation_transmits_read_rules_and_returns_findings` |
| `tests/test_user_handbooks.py` | `test_B1_codex_cli_effort_uses_documented_model_command` | `test_codex_cli_effort_uses_documented_model_command` |
| `tests/test_user_handbooks.py` | `test_B2_api_contract_is_not_presented_as_response_validation` | `test_api_contract_is_not_presented_as_response_validation` |

### Títulos Node (16)

| Fichero | Antes (prefijo) | Después |
|---|---|---|
| `tests/artifact-dom-security.test.mjs` | `Claude-05 Jira JQL keeps label` | `Jira JQL keeps label` |
| `tests/install-auth.test.mjs` | `B6 canonical system alias` | `canonical system alias` |
| `tests/install-auth.test.mjs` | `B6 resolving a system alias` | `resolving a system alias` |
| `tests/install-auth.test.mjs` | `B6 unexpected system alias` | `unexpected system alias` |
| `tests/installer.test.mjs` | `B5 shared fallback cache` | `shared fallback cache` |
| `tests/installer.test.mjs` | `Codex command adapters: B01 home A to B` | `Codex command adapters: home A to B` |
| `tests/installer.test.mjs` | `Codex command adapters: B22-2 direct legacy` | `Codex command adapters: direct legacy` |
| `tests/installer.test.mjs` | `Chart.js vendorizado (D-A1)` | `Chart.js vendorizado` |
| `tests/installer.test.mjs` | `B12: ${variant} hard kill` | `${variant} hard kill` |
| `tests/installer.test.mjs` | `R1 unverified manifest` | `unverified manifest` |
| `tests/installer.test.mjs` | `R1 install rejects` | `install rejects` |
| `tests/installer.test.mjs` | `R1 a modified authentic manifest` | `a modified authentic manifest` |
| `tests/installer.test.mjs` | `R1 authentic receipts` | `authentic receipts` |
| `tests/installer.test.mjs` | `R2 default complete copy does not` | `default complete copy does not` |
| `tests/installer.test.mjs` | `R2 default complete copy uninstall` | `default complete copy uninstall` |
| `tests/installer.test.mjs` | `R3 invalid uninstall scope` | `invalid uninstall scope` |

### Citas actualizadas fuera de su fichero (cambio no puro, explicado)

- `agent-kits/shared/copias.json` (`guardarrail_previo`): cita `tests/test_knowledge_approved_retrieval.py::test_a1_…` → `test_compatibility_fallback_is_forwarded_without_new_definition`.
- `tests/test_roadmap_la_prosa_y_el_panel_dicen_lo_que_hace_la_herramienta.py`: la cadena `"def test_check_cubre_los_tipos_del_criterio_2"` que busca el test renombrado.
- Docstrings de `test_guardrail_case_de_forma_simple_y_ansi_c.py` y `test_guardrail_case_dentro_de_sustituciones.py`, y el `import … as d7` de `test_guardrail_xargs_por_stdin_y_env_s_con_comillas.py`: ruta del corpus renombrado.

## T-45 fix2

Filas 1 y 3 de la revisión intento 2. RED `f7a6869`; GREEN en el commit siguiente.

### Puerta (`tests/test_test_names_by_behaviour.py`)

- `HISTORY` gana cuatro familias de origen, siempre como token entero:
  - `(review|revision|ronda|hallazgo|finding)s?_?N`: una revisión o un hallazgo con número;
  - `regression`/`regresion` y sus plurales, salvo `no_regresion`/`non_regression` (un corpus de no regresión fija conducta, no un origen);
  - `followup`/`follow_up`;
  - `remediation`/`remediacion` (la iniciativa).
- `ORIGIN_FILE` es nuevo y solo mira nombres de fichero. `test_audit_<área>` y `test_auditoria_…` son historia. `audit` es conducta cuando le sigue `_log`, `_trail`, `_hook`, `_record` o `_event`. Dentro de una función no se mira (por `audit.json` o la skill `capability-audit`).
- Tests nuevos: positivos y negativos de las familias, del prefijo de fichero y de un repo sintético. Suman 40 nodos. `ALLOWED_HISTORY` sigue vacía.

### Fila 1: reparto de los 7 `test_audit_*.py` (movimiento literal)

| Antes | Después | Funciones |
|---|---|---|
| `tests/test_audit_briefs.py` | `tests/test_task_brief_keeps_criteria_and_related_design_decisions.py` | `test_brief_preserves_heading_criteria_and_following_verification`, `test_design_paths_retain_related_approved_decisions` |
| | `tests/test_docs_pending_marker_is_scoped_to_project_docs.py` | `test_document_marker_is_scoped_to_project_docs` |
| `tests/test_audit_console.py` | `tests/test_console_native_turns_recover_and_admit_one_at_a_time.py` | `test_failed_turn_allows_a_new_explicit_message`, `test_dead_driver_is_closed_and_detached_before_resuming`, `test_verified_idle_poll_recovers_after_transient_monitor_failure`, `test_idle_poll_cannot_release_a_message_waiting_for_driver_admission`, `test_opencode_rejects_a_second_turn_until_the_first_finishes` |
| | `tests/test_console_bounds_large_approvals_and_pipe_reads.py` | `test_oversized_approval_is_not_scrubbed_under_the_session_lock`, `test_pipe_reader_uses_bounded_buffer_fills` |
| | `tests/test_console_routes_a_long_plan_name_to_its_directory.py` | `test_long_plan_name_routes_to_the_canonical_directory` |
| `tests/test_audit_exports.py` | `tests/test_exports_carry_the_router_catalog_and_refuse_hardlinks.py` | las 2 |
| `tests/test_audit_jira.py` | `tests/test_jira_flow_plan_honours_opt_in_roots_and_redacts_secrets.py` | las 4 |
| `tests/test_audit_journal.py` | `tests/test_journal_capture_refuses_shared_paths_and_keeps_every_capture.py` | las 15 de journal, journal-capture, journal-io y outbox |
| | `tests/test_capability_probe_writes_no_bytecode.py` | `test_capability_probe_does_not_write_bytecode_or_leak_global_flag` |
| `tests/test_audit_knowledge.py` | `tests/test_publication_revalidates_and_excludes_security_reports.py` | `test_replay_revalidates_before_sending`, `test_staging_excludes_security_reports_without_user_excludes` |
| | `tests/test_curation_keeps_the_content_origin_of_a_proposal.py` | `test_categoryless_agent_proposal_has_immutable_origin` |
| `tests/test_audit_ledger.py` | `tests/test_scope_check_reads_quoted_git_paths.py` | `test_git_quoted_unicode_and_literal_arrow_are_real_paths` |
| | `tests/test_retro_gate_calibration_belongs_to_its_initiative.py` | `test_old_calibration_cannot_close_a_new_initiative_with_same_slug`, `test_calibration_does_not_rescan_roadmap_for_unrelated_rows` |
| | `tests/test_ledger_state_and_archive_writes_are_guarded.py` | `test_unicode_inside_fence_cannot_shift_state_mutation` y las 4 `test_archive_*` |
| | `tests/test_local_state_verifies_system_aliases.py` | `test_state_io_normalizes_only_verified_system_aliases` |

- Cada función, helper (`load`, `fixture`, `plan`, `redirect`, `project`, `entry`, `archive_fixture`) y constante (`ROOT`, `SHARED`, `SCRIPT`) se copia con el texto exacto de su origen. `load` va duplicado en cada fichero que lo usa.
- Cada fichero nuevo importa solo lo que usa, y siempre un subconjunto de los imports de su origen.
- Docstrings:
  - los que citaban R4-R6 o R7/R8/R16/R17 (briefs y ledger) se reescriben por conducta;
  - el de knowledge se conserva tal cual en el fichero de publicación;
  - el de console no cita R<n>, pero se reparte entre tres ficheros: cada uno dice su propia conducta;
  - los ficheros sin docstring (exports, jira, journal) siguen sin él.
- Las cadenas internas `audit_*`, como los nombres de módulo de `load(...)`, `AUD-1` o `AuditSecret…`, son cuerpo de test y no se tocan.

### Misma clase en el resto del repo (funciones y un fichero)

| Fichero | Antes | Después |
|---|---|---|
| `agent-kits/shared/test_knowledge_portability_regressions.py` | (fichero) | `agent-kits/shared/test_knowledge_portability_receipts_and_reservations.py` |
| `tests/test_knowledge_approved_retrieval.py` | `test_quoted_links_regression_same_identity_related_and_readonly` | `test_quoted_links_keep_identity_and_relations_read_only` |
| | `test_quoted_links_regression_unknown_or_malformed_fail_closed` | `test_quoted_links_unknown_or_malformed_fail_closed` |
| `tests/test_knowledge_services.py` | `test_regresion_termino_tras_comilla_con_almohadilla_se_detecta` | `test_termino_tras_comilla_con_almohadilla_se_detecta` |
| | `test_regresion_js_con_url_en_comillas_no_esconde_termino_posterior` | `test_js_con_url_en_comillas_no_esconde_termino_posterior` |
| `agent-kits/shared/test_guardrail_delimitacion_ansi_c_y_coste_lineal.py` | `test_regresion_de_las_tres_ramas_de_deny_declaradas_sin_red` | `test_una_orden_con_lectura_incompleta_se_deniega_como_incompleta_u_opaca` |
| `tests/test_native_guardrail_dispatch.py` | `test_changelog_de_la_remediacion_recoge_exit_3_doctor_y_configuracion_git` | `test_changelog_recoge_exit_3_doctor_y_configuracion_git` |
| `tests/test_panel_console_perf.py` | `test_la_deuda_del_e2e_de_la_consola_queda_en_el_ledger_de_la_remediacion` | `test_la_deuda_del_e2e_de_la_consola_queda_en_su_ledger` |
| `tests/test_quick_path_gates.py` | `test_el_aviso_de_ledger_lint_sin_red_queda_como_deuda_en_el_ledger_de_la_remediacion` | `test_el_aviso_de_ledger_lint_sin_red_queda_como_deuda_en_su_ledger` |
| `tests/test_statusline_cache.py` | `test_la_deuda_de_la_ruta_corta_8_3_queda_en_el_ledger_de_la_remediacion` | `test_la_deuda_de_la_ruta_corta_8_3_queda_en_su_ledger` |
| `agent-kits/shared/test_work_resume.py` | `test_deuda_de_recover_registrada_en_el_ledger_de_la_remediacion` | `test_deuda_de_recover_registrada_en_su_ledger` |
| `agent-kits/shared/test_guardrail_check.py` | `test_git_deny_operaciones_destructivas_auditoria` (a criterio: la puerta no caza `auditoria` suelto) | `test_git_deny_operaciones_que_borran_trabajo_ramas_remotas_o_stashes` |
| `tests/test_redact_corpus_de_no_regresion_y_coste_lineal.py` | `test_probe_of_the_review_leaves_no_secret_in_clear` (a criterio) | `test_every_probe_secret_is_redacted_and_redaction_is_idempotent` |
| `tests/test_cifras_medidas.py` (fila 3) | `test_las_cifras_que_la_revision_cazo_siguen_marcadas` (a criterio) | `test_cada_cifra_obligatoria_sigue_marcada_en_algun_fichero` |

Se quedan por conducta:
- `review` como función del plugin: `test_plan_review_*`, `test_review_jira_owner.py`, `test_review_controller`, `reviewer`.
- `audit.json` y `first_audit_failure` (`test_memory_recovery_protocol.py`: un registro de auditoría).
- `test_audit_and_outcomes_tables_prevent_unmeasured_verdicts` (las tablas de la skill `capability-audit`).
- `non_regression` y el fichero `…_de_no_regresion_…`: un corpus de no regresión.
- `follow` de enlaces simbólicos y `findings` sin número.

Ninguna cita viva apuntaba a estos nombres; se comprobó con `git grep` fuera de `docs/roadmap`, CHANGELOG y `docs/knowledge`. No cambia ni CONTRACTS, ni CI, ni `copias.json`, ni `test_suites_no_pytest.py`.
