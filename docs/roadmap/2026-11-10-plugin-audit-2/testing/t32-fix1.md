# T-32 — fix1 (revisión de cuatro lentes, intento 1)

Rama `feat/plugin-audit-2`. RED `dbfb4cb` (16 tests nuevos en rojo por assert contra `e46a406`),
GREEN `11bf35a` (`export-cases.py`, `test_export_cases.py`, `SKILL.md`). Fecha: 2026-12-05.

## Gaps y corrección

| # | Corrección | Test |
|---|---|---|
| 1 | `_limpio` ya no usa `getpass.getuser()`: `anonimizar(redactar(t), raíz, home, "")` (solo rutas y correos). La trayectoria y `trayectoria_motivo` salen del `content_hash`: Gold no cubre la trayectoria (decisión en `SKILL.md`, «Formato del caso»). | `test_the_export_does_not_depend_on_the_account_or_home_of_whoever_runs_it`, `test_the_trajectory_is_outside_the_content_hash_so_gold_survives_another_machine` |
| 2 | Cada ventana lleva su entrada: `pasos: null` + `motivo` sin fuente (o runtime sin lector); `pasos: []` + `motivo` si la transcripción no tiene entradas en la ventana; `trayectoria_motivo` = «k de n ventanas sin pasos legibles». | `test_an_unreadable_window_keeps_its_reason_when_another_window_is_read`, `test_a_deleted_transcript_with_its_folder_present_is_not_an_empty_valid_trajectory` |
| 3 + 6 | Nombre de herramienta, `grado`, `approved_by`, `approved_at`, `ventana` y `runtime` pasan por `redact.py`; un nombre que no es cadena sale `<desconocida>` (nunca `str(...)`). | `test_tool_names_are_redacted_and_non_string_names_are_not_dumped`, `test_grade_gold_approval_and_runtime_pass_through_redaction` |
| 4 + 10 | `_Ejecucion`: `usage-state.json` leído una vez e indexado por tarea; directorio de Claude recorrido una vez; índice de rollouts una vez, poda por mtime antes de abrir y cabecera memoizada por fichero; una conexión y una consulta a OpenCode, ventanas por `bisect`. | `test_sources_are_opened_once_per_run_not_once_per_window` |
| 5 | Gate de cobertura (abajo). Tests en proceso de la CLI y de las degradaciones. | `test_the_cli_exports_in_process_and_prints_a_summary_without_paths` y 13 más |
| 7 | `_sin_enlaces` comprueba cada componente: `docs/`, `docs/roadmap/`, la carpeta y `tasks.md`; `.claude/` y `usage-state.json`; `~/.claude/projects/<cwd>`, el store de Codex (y año/mes/día) y el de OpenCode. Junctions con `mklink /J` en Windows (sin skip). | `test_a_linked_docs_or_roadmap_folder_is_not_followed[docs, docs/roadmap]`, `test_a_linked_claude_state_folder_is_not_followed`, `test_a_linked_runtime_projects_folder_is_not_followed` |
| 8 | `_json` captura `RecursionError` (aviso por stderr y se salta la línea) en transcripciones, cabeceras, OpenCode, `gold.jsonl` y `usage-state.json`. Exit 1 queda SOLO para «el destino ya existe»; cualquier otro fallo, exit 2 sin traceback (documentado en el docstring y en `SKILL.md`). | `test_a_deeply_nested_json_line_is_skipped_with_a_warning_not_a_traceback`, `test_a_deeply_nested_state_file_degrades_to_no_trajectory`, `test_an_unexpected_input_failure_exits_2_not_the_existing_destination_code` |
| 9 | Temporal `.<destino>.<aleatorio>.tmp` en el mismo directorio (creación exclusiva) y `os.link` al destino (atómico, falla si existe). Sin enlaces duros: copia en `xb` y borra solo su parcial. El temporal se borra siempre; nunca un destino ajeno. | `test_a_failed_write_leaves_neither_a_partial_export_nor_a_temporary`, `test_a_destination_created_by_someone_else_mid_export_is_kept`, `test_without_hard_links_the_export_is_copied_in_exclusive_mode`, `test_a_failed_copy_without_hard_links_removes_only_its_own_partial_export` |

## Medición del gap 4 (store sintético en un temporal)

N = 40 ventanas Codex, M = 1.000 rollouts (200 del proyecto, 21 líneas cada uno); aperturas
contadas con `sys.addaudithook` (evento `open`). Script: `t32f1-bench.py` (scratchpad).

| Versión | Aperturas | Fría | Caliente |
|---|---|---|---|
| antes (`e46a406`) | 40.261 | 170,60 s | 91,14 s |
| después (`11bf35a`) | 1.262 | 60,21 s | 1,78 s |

La vuelta fría la domina el primer análisis antivirus de cada fichero recién creado (~49 ms por
apertura, perfil con `cProfile`): por eso cae menos que las aperturas. Con N = 10: 80,44 s → 60,68 s.

## Cobertura (`dev.json` `tests.coberturaMinima: 90`)

`coverage-gate.py . --changed-only --base cbc8722 --min 90 --runner "<venv python> -m pytest … --cov-report=json skills/training-data-services/scripts agent-kits/shared/test_{capabilities,doctor,doctor_activity,doctor_local_models}.py skills/code-health/scripts"` → exit 0:
capabilities.py 95,28 % · doctor.py 92,15 % · code-health.py 87,86 % · export-cases.py 95,06 % →
**92,59 %** (cumple). Los 5 scripts retirados, sin datos (excluidos de la media).

## Export del repo real

Tres ejecuciones con HOME sintético vacío (no se leyó ninguna transcripción real): cuenta `alfa`
dos veces y cuenta `root` con otro HOME → 527 casos, los tres sha256 `60639e741da8674b…`, idénticos;
la cuarta sobre el mismo destino, exit 1 sin tocarlo.
