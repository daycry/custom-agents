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
