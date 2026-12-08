# T-25 — destino de los 74 casos de `tests/test_hooks_shell.py`

74 funciones antes y 74 después (83 casos con la parametrización). Ninguna se retira entera.

| Casos | Destino | Motivo |
|---|---|---|
| 36 de las 43 funciones que lanzan los alias (de las 43: `session_context` 29 con H-14, `session_journal` 7, `user_prompt_capture` 4, `subagent_progress` 2, `hooks_no_tocan_el_case_store` 1) | **pasan al lanzador** sin cambiar el aserto: `hook()` delega en `lanzador()` (`node hooks/run-hook.mjs <identidad> [--runtime=…]`) | es el camino real de Claude Code, Codex y OpenCode |
| `test_session_context_startup_indice_mas_roadmap_bajo_el_tope` (×3) | lanzador; el contexto empieza por la línea del kit y después «Plugin custom-agents» | el compositor real antepone la línea del kit (H-45, T-19), que el shell no tenía |
| `test_session_context_sin_activas_e_indice_off_vacio` → `…_solo_la_linea_de_kit` | lanzador; solo la línea del kit | f4fix1 gap 17: el bloque vacío lleva la línea del kit |
| `test_session_context_sin_python3_silencio` → `…_no_emite_contexto`; `test_user_prompt_capture_sin_python3_silencio` → `…_no_escribe`; `test_session_journal_stdin_vacio_…_sin_python3` | lanzador; stdout vacío, exit 0 y un aviso en stderr | sin Python el launcher avisa una vez en stderr (el shell callaba) |
| `test_session_context_resuelve_el_kit_del_repo_del_plugin_antes_que_una_copia_instalada` → `test_session_context_usa_el_kit_de_su_plugin_y_nunca_una_copia_ajena` | lanzador: ni el kit plantado en el proyecto ni una copia instalada ganan al del plugin | «sin CLAUDE_PLUGIN_ROOT» ya no existe: el launcher fija su raíz y `session-context.py` lee el kit junto a sí mismo |
| `test_session_journal_sin_claude_project_dir_no_aborta_bajo_set_u` | lanzador; se retira la mitad que leía el fuente del shell (`ROOT_ARGS[@]` bajo `set -u`) | el shell no existe; el launcher solo añade `--root` si la variable existe |
| las 31 restantes: shells que quedan (`progress-line`, `ledger-lint-warn`, `mark-docs-pending`, las dos guardias, statusline, `hooks.json`) | **siguen** igual, con `bash` | sus ficheros se conservan |

Otras suites que leían los cuatro ficheros: `test_session_context.py` (oráculo shell → referencia fija `tests/fixtures/session-context-golden.json`, 30 casos, SHA-256 785d6ffa…), `test_memory_path.py`, `test_native_role_context.py`, `test_hook_network_egress.py` (identidades → Python que lanza el launcher, atadas al código del launcher por un test) y `test_plugin_panel.py` (descripción pública conservada).
