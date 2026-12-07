# T-32 (plugin-audit-2) — fix2: verificación del intento 2 → 3

Commits: RED `13ab184` (16 tests en rojo por assert) · GREEN `32de4c7` · `58c708f` (SKILL sin citar `/root` como comando, aviso del linter). Decisión del usuario (2026-12-05) sobre Gold y la trayectoria aplicada tal cual.

## Por gap (traza del intento 2)

| # | Corrección | Test |
|---|---|---|
| 1 | `_limpio` ya no sustituye el literal de la raíz ni del HOME de quien exporta: anonimiza cualquier ruta de home por su FORMA (`C:\Users\<x>`, `C:/Users/<x>`, `/c/Users/<x>`, `/Users/<x>`, 8.3 `XXXXXX~1`, `/home/<x>`, `/root`) a `~`, empezando solo en límite de ruta; los correos siguen por `redact.anonimizar` sin raíz/home/usuario. `SKILL.md` «Garantías» actualizada. | `test_text_anonymization_depends_on_the_text_not_on_the_root_or_home_of_whoever_exports` (raíz `/w` + HOME `/root`, y raíz larga + HOME Windows), `test_the_content_hash_is_the_same_from_another_root_and_another_home` |
| 2 | Opciones FIJAS de `git log`: `--no-renames --diff-algorithm=myers --no-ext-diff --no-textconv` y `-c log.showRoot=true -c diff.relative=false -c i18n.logOutputEncoding=UTF-8 -c core.quotepath=false` (las de línea de órdenes mandan sobre la config). Un renombre cuenta como borrado + alta. | `test_git_log_figures_ignore_the_users_rename_and_diff_algorithm_settings` (`GIT_CONFIG_GLOBAL` con `diff.renames=false`, `diff.algorithm=patience`, `log.showRoot=false` → mismas cifras `(2,30,0),(2,20,20),(1,4,4)`) |
| 3 | `git rev-parse --is-shallow-repository` = `true` → `diff: null` + `diff_motivo` «clon superficial: la historia está recortada…». | `test_a_shallow_clone_says_its_diff_is_incomplete` (`git clone --depth 1`) |
| 4 | `trayectoria_hash` (sha256 de la trayectoria, `null` sin ella; fuera del `content_hash`); `gold.jsonl` puede traerlo; si no coincide o falta → `approved` + `validation.trayectoria: "no revisada"`. `SKILL.md` lo explica. | `test_a_gold_approved_with_the_same_trajectory_has_no_unreviewed_mark`, `test_a_gold_with_another_or_missing_trajectory_stays_approved_but_marks_it_unreviewed` (3 casos), `test_a_change_in_the_versioned_content_sends_a_gold_case_back_to_pending` |
| 5 | `_es_enlace`: `islink` o `os.lstat().st_reparse_tag` ∈ {MOUNT_POINT, SYMLINK} (Windows desde 3.8, sin `Path.is_junction`); un marcador de nube (OneDrive) NO es enlace. | `test_a_junction_is_detected_without_path_is_junction`, `test_a_cloud_placeholder_is_not_mistaken_for_a_link` |
| 6 | Transcripción ilegible (también la cabecera de un rollout) → `motivo` «N transcripción(es) ilegible(s) (PermissionError: …)», con los pasos de las legibles; `usage-state.json` ilegible o no-objeto → aviso por stderr y `trayectoria_motivo` «.claude/usage-state.json ilegible (…)». El fallo se memoiza (una vez por ejecución). | `test_an_unreadable_transcript_leaves_a_reason_not_a_silent_gap`, `test_an_unreadable_usage_state_warns_and_says_why` |
| 7 | Runtime sin lector → `motivo` «runtime sin lector (x)»; `trayectoria_motivo` sin ninguna fuente = unión de los motivos por ventana. | `test_a_runtime_without_a_reader_says_so_not_that_the_transcript_is_missing` |
| 8 | OpenCode itera el cursor y solo decodifica los mensajes dentro de alguna ventana de OpenCode (intervalos fusionados + `bisect`). | `test_opencode_only_decodes_the_messages_inside_a_window` |
| 9 | El test de aperturas fija N+M de Claude (3 transcripciones × 6 ventanas → 3 aperturas) y 1 SELECT de OpenCode (`set_trace_callback`). | `test_sources_are_opened_once_per_run_not_once_per_window` |

## Mediciones

- **Gap 8, pico `tracemalloc`** (base sintética de 87,9 MB, 20.000 mensajes de 4 KB, 20 en la ventana; script `t32f2-bench-opencode.py`): antes (8f830b5) **88,9 MB** → después **4,4 MB**; mismos 20 pasos.
- **Gap 9, mutantes**: `self._filas.clear()` al principio de `pasos_en` → falla `{6} == {1}` (aperturas de Claude); `ej._indices.pop("opencode")` por ventana → falla `6 == 1` (conexiones).

## Verificación

- Windows: `pytest -q -n 2 skills/training-data-services/scripts tests/test_training_data_services.py tests/test_test_names_by_behaviour.py tests/test_skill_size.py` + suites que leen el ledger real → **383 passed, 1 skipped** (exit 0).
- `lint_plugin.py` 0 errores (17 avisos, ninguno de la skill tras `58c708f`) · `evals/check.py` 0 errores · `export-interop.py --check` 84 al día · `ledger-lint` 0 incoherencias.
- Gate de cobertura (clon en 32de4c7, `--changed-only --base cbc8722 --min 90`, runner con `--cov-report=json`): capabilities 95,28 % · doctor 92,15 % · code-health 87,86 % · export-cases **96,6 %** → **92,97 %** ✅ (exit 0). Los 5 scripts retirados, sin datos.
- Export del repo real con HOME sintético vacío (ninguna transcripción real): 527 casos, ×2 bytes idénticos; desde un clon en otra raíz y con otro HOME → los 527 `content_hash` iguales. Nota: con la máquina cargada, `git log` sobre la copia de OneDrive superó una vez el timeout de 120 s (`diff_motivo` «git no disponible (TimeoutExpired)»); sin carga tarda ~63 s y el export sale completo.
- Linux `t23m:ci` (bundle + clone CON historia, `shallow=false`): la 1.ª pasada completa (`pytest skills/training-data-services tests agent-kits/shared -n 2`) destapó dos defectos reales, corregidos con test: `stat.IO_REPARSE_TAG_*` solo existe en Windows (el módulo no cargaba; `c00a504`, `test_the_exporter_loads_where_stat_has_no_windows_reparse_tags`) y una carpeta del runtime sin permiso (HOME=/root para la cuenta `ci`) paraba el export (`6fa5b14`, `test_an_unreadable_runtime_folder_degrades_to_a_reason_not_an_error`). 2.ª pasada completa (c00a504): 14.280 passed, 2 failed = ese test de permisos (arreglado en 6fa5b14) y `test_agent_activity_store.py::test_d2_burst_of_eight_parallel_tool_events_on_a_full_ring_loses_none` (intermitente: 3/3 en verde aislado). Pasada final en 6fa5b14 de las suites tocadas (`skills/training-data-services`, `test_training_data_services`, `test_test_names_by_behaviour`, `test_agent_activity_store`): **342 passed, 1 skipped**.
- `content_hash` Windows = Linux caso a caso: **527/527 iguales** (sin contar la trayectoria).
- Tiempo IA medido del fix2: 2,18 h (`usage-meter close`; abarca la sesión cortada). Ledger 249.490 B, LF, sin caracteres de control; `ledger-lint` 0 incoherencias; `scope-check --base 8f830b5` exit 0.
