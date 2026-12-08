---
generacion:
  inicio: 2026-12-07T23:29:34Z
  fin: 2026-12-07T23:38:27Z
  fuente: medido          # replan 2026-12-08 (clave 2026-11-24-auditoria-astra/replan); la creación del 2026-11-24 fue estimada (30m, sin meter)
  tokens_reales: { entrada: 44, salida: 60604, cache_creacion: 119083, cache_lectura: 2216753, respuestas: 22 }
  eur: 2.07
  horas_ia: 0.34
  duracion: 20m
  duracion_reloj: 9m
  ratio_usado: 531798.5
  ratio_origen: "CALIBRATION.md (mediana de 6)"
  tokens_procedencia: transcript
  tokens_cobertura: completa
  coste_procedencia: estimado_tarifa
  fuente_id: src-d2ceb5c719af848b4c213bb2d521d0f003976923acb613d7512912ccbeb6a09e
  ventana_id: win-cd6ba6b402b2489d90910e3eb895e1c2
  revision_medicion: 1
  # ventana compartida con improvement-plan.md
tasks: auditoria-astra
estado: en-progreso
creado: 2026-11-24
verificacion: obligatoria
changelog: Fixed
---

# Checklist de Tareas — Corrección de la auditoría astra (gpt-6.2-astra sobre `78616e2`, revalidada sobre `1094b63`)

| | |
|---|---|
| **Estado** | en-progreso |
| **Fecha** | 2026-11-24 (replanificado el 2026-12-08) |
| **Plan** | [`improvement-plan.md`](./improvement-plan.md) |
| **Diseño** | n/a |

> **⚠️ Ledger canónico de progreso.** Este fichero es la **fuente única de verdad** del avance del plan. **Cualquier** implementador —el agente `implementer`, el chat principal, o un orquestador SDD externo— **debe** marcar aquí cada tarea (checkbox + estado) al completarla y actualizar el resumen. Los ledgers propios de otras herramientas son **espejo**, no fuente.

> **Autorización.** El orquestador dio el OK del plan el 2026-12-08 en virtud del objetivo del usuario («implementa todo el roadmap, toma las mejores decisiones para que sea un software de producción, robusto, con buen rendimiento y código limpio»), en la rama `feat/auditoria-astra` desde `b22dcba` (plan revalidado contra `1094b63`). T-12 (Fase 0) se implementó antes de registrar el OK (`1cad8bd`/`f237f85` y el OK en `9c9aad8`) para que el cambio de estado del plan no rompiera la suite. La decisión de T-13 está tomada (2026-11-24). Sin dependencias externas: `plugin-audit-2` está cerrada.

> **Puertas comunes.** *Runtimes* (todo funciona en Claude Code, Codex y OpenCode; la cierra toda tarea que toque un agente, comando, skill, hook, el instalador o un manifiesto): `python scripts/export-interop.py --check` → exit 0 · `pytest -q tests/test_export_interop.py tests/test_plugin_root_resolution.py tests/test_native_role_context.py tests/test_native_guardrail_dispatch.py tests/test_native_prefilter_parity.py` → verde · `node --test tests/opencode-plugin.test.mjs tests/codex-native-install.test.mjs tests/installer.test.mjs tests/hook-runtime.test.mjs` → verde. *Tokens* (toda tarea sobre `agents/`, `commands/` o `skills/`): `pytest -q agent-kits/shared/test_context_footprint.py agent-kits/shared/test_source_snapshot.py` → verde (vía rápida ≥ 6.000; `agents/evaluator.md` ≤ 15.513 bytes en LF; `--diet-check` sin párrafos perdidos) y `docs/TOKEN-EFFICIENCY.md` + `docs/en/TOKEN-EFFICIENCY.md` al día si cambia una cifra. *Bilingüe*: todo doc con espejo en `docs/en/` (README, INSTALL, CONVENTIONS, FLOWS, observability) y los `CHANGELOG*.md` se actualizan juntos. *TDD*: cada tarea escribe primero el test RED (falla por la razón correcta; se anota `RED:` en el ledger) y después el GREEN; los tests NO leen ledgers ni planes reales de iniciativas (T-12, fase 0). *Windows*: el entorno local es Windows; lo que solo se puede comprobar en POSIX (permisos `0600`, `umask`, `python3` sin `x`, symlinks) se prueba con la imagen `python:3.11-slim` (CRLF normalizado con `git -c core.autocrlf=false archive`) antes del push. *Implementación*: Claude Opus 5.5 (esfuerzo alto) implementa y revisa con `adversarial-review` (lentes A+B y las condicionales), decisión del usuario del 2026-11-26.

---

## Resumen de progreso

| Fase | Completadas | Total | Progreso | H. humanas (real/est) | H. IA ejec. (real/est) | Supervisión (real/est) | Tokens (real/est) |
|------|------------|-------|----------|-----------------------|------------------------|------------------------|-------------------|
| Fase 0 — Tests desacoplados de ledgers y planes reales | 1 | 1 | 100.0% | 0 / 12h | 0 / 2.91h | 0 / 0.73h | 0 / 1700k |
| Fase 1 — Puertas que aprueban lo que no deben | 3 | 3 | 100.0% | 0 / 27h | 0 / 5.58h | 0 / 1.39h | 0 / 3260k |
| Fase 2 — Alcance y rendimiento de la consola | 2 | 2 | 100.0% | 0 / 14h | 0 / 2.93h | 0 / 0.73h | 0 / 1710k |
| Fase 3 — Pérdida de datos y privacidad | 2 | 2 | 100.0% | 0 / 14h | 0 / 3.34h | 0 / 0.83h | 0 / 1950k |
| Fase 4 — Idempotencia, publicación y resto de Minor | 5 | 5 | 100.0% | 0 / 23h | 0 / 4.43h | 0 / 1.09h | 0 / 2595k |
| Fase 5 — Resolución de kits | 1 | 1 | 100.0% | 0 / 12h | 0 / 2.74h | 0 / 0.69h | 0 / 1600k |
| **TOTAL** | **14** | **14** | **100.0%** | **0 / 102h** | **0 / 21.93h** | **0 / 5.46h** | **0 / 12815k** |

> Estimaciones BASE (el +20 % de contingencia está en el plan). Tokens facturables (entrada + salida, con unas 3 rondas de revisión por tarea, lección de `plugin-audit-2` en `CALIBRATION.md`) al precio de `.claude/rates.json` (Claude Opus 5.5). Horas IA = tokens ÷ 584.271 tok/h (ratio vigente de `CALIBRATION.md`). Supervisión = 25 % de las horas IA.

---

## Fase 0 — Tests desacoplados de ledgers y planes reales

**Estado**: completado · **Estimado**: 12h · **Real**: — · **Coste est.**: 609.2 € · **Tokens est.**: 1700k

### T-12 — Tests desacoplados del ledger y el plan reales de una iniciativa (hallazgo del orquestador)

- **Descripción**: Unos 40 ficheros de test citan carpetas reales de `docs/roadmap/` y una veintena lee su contenido. Los más urgentes: `agent-kits/shared/test_roadmap_sync.py:386` copia el `improvement-plan.md` de ESTA iniciativa y comprueba que solo cambian dos tokens de `estado`, así que el primer cambio de estado del plan (`roadmap-sync` al arrancar) pone la suite en rojo. Además leen el ledger cerrado de `plugin-audit-2` `agent-kits/shared/test_ledger_write_transitions.py:250,264` (`test_ledger_records_verification`, `test_ledger_discloses_concurrent_doc_assertion`), `tests/test_review_phase_view_prose_contracts.py:11,54,72,94`, `tests/test_retired_backends_absent.py:96` y `tests/test_roadmap_la_prosa_y_el_panel_dicen_lo_que_hace_la_herramienta.py:42`; y otros ledgers reales `test_ledger_write_transitions.py:360` (panel-redesign) y `:546-548` (windows-console, plugin-audit-remediation). Hay que pasar todo eso a fixtures sintéticos o copias literales fijas, conservando lo que verifican, y poner una guardia que impida acoplamientos nuevos. Va primera (fase 0) porque protege a las demás.
- **Changelog**: Las pruebas del repo ya no dependen del ledger ni del plan reales de una iniciativa, así que cambiar su estado, cerrarla o archivarla no las rompe.
- **Estado**: completado
- **Cerrada**: 2026-12-08
- **Tiempo humano**: est. 12h · real —
- **Tiempo IA (ejec.)**: est. 2.91h · real 3.03h (medido: implementación 1.01h, 86k tok facturables, 8,32 €; fix1 1.60h, 181k tok facturables, 12,12 €, clave `T-12-fix1`; fix2 0.42h, 225k tok facturables, 3,33 €, clave `T-12-fix2` — solo la continuación: el tramo del implementer cortado por red antes de `3338c3b` no quedó medido)
- **Supervisión**: est. 0.73h (≈25 % IA) · real —
- **Previsión IA**: 1500k in / 200k out tok · 9.2 €
- **Dependencias**: ninguna
- **Tipo**: test
- **Archivos**: `tests/test_no_real_ledger_coupling.py` (nuevo), `tests/fixtures/**`, `agent-kits/shared/fixtures/**`, `agent-kits/shared/test_roadmap_sync.py` (línea 386), `agent-kits/shared/test_ledger_write_transitions.py` (líneas 250-275, 358-365, 540-560), `tests/test_review_phase_view_prose_contracts.py`, `tests/test_retired_backends_absent.py`, `tests/test_roadmap_la_prosa_y_el_panel_dicen_lo_que_hace_la_herramienta.py`, `agent-kits/shared/test_journal.py`, `agent-kits/shared/test_ledger_view.py`, `agent-kits/shared/test_work_resume.py`, `agent-kits/shared/test_task_brief.py`, `skills/jira-sync/scripts/test_jira_flow.py`, `tests/hook-runtime.test.mjs`, `tests/test_cifras_medidas.py`, `tests/test_console_encoding.py`, `tests/test_hook_processes.py`, `tests/test_hooks_shell.py`, `tests/test_native_guardrail_dispatch.py`, `tests/test_panel_console_perf.py`, `tests/test_quick_path_gates.py`, `tests/test_red_evidence_and_recipe_docs.py`, `tests/test_red_line_replay_and_doc_notes.py`, `tests/test_statusline_cache.py`, `tests/test_training_data_services.py`, `tests/test_codex_command_transport.py`, `CONTRIBUTING.md`, `agent-kits/shared/test_progress_report.py`, `agent-kits/shared/test_redact.py`, `skills/adversarial-review/scripts/test_review_lens_select.py`, `tests/test_knowledge_find.py` (añadidos en la implementación: citaban un slug real como cadena de ejemplo y pasan a uno sintético; `tests/test_review_jira_owner.py` y `tests/test_merged_pieces_keep_their_content.py` tratan las copias como historia, igual que `docs/roadmap/`), `tests/test_project_extensions_skill.py` (añadido en el fix1: su `git grep` de la skill retirada excluye las copias como historia, igual que `docs/roadmap/`)
- **Runtimes**: Solo tests y fixtures: sin diferencia entre runtimes; no se regenera `interop/` (`hook-runtime.test.mjs` cambia solo su fuente de datos).
- **Verificación**:
  - `python -m pytest -q tests/test_no_real_ledger_coupling.py` → `passed` (rojo antes: la guardia lista los tests que leen `tasks.md` o `improvement-plan.md` de carpetas reales fuera de la lista blanca)
  - `python -m pytest -q agent-kits/shared/test_roadmap_sync.py -k "conserva_el_resto_de_la_celda"` → `passed` también con `estado: aprobada` en `docs/roadmap/2026-11-24-auditoria-astra/improvement-plan.md` (se prueba sobre una copia del árbol, sin tocar el plan real)
  - `python -m pytest -q -n 3 agent-kits/shared/test_ledger_write_transitions.py tests/test_review_phase_view_prose_contracts.py tests/test_retired_backends_absent.py tests/test_roadmap_la_prosa_y_el_panel_dicen_lo_que_hace_la_herramienta.py` → verde también con la raíz de roadmap apuntada a un directorio vacío
  - `node --test tests/hook-runtime.test.mjs` → verde

- **RED**: `1cad8bd` — `tests/test_no_real_ledger_coupling.py::test_ningun_test_lee_una_iniciativa_real_fuera_de_la_lista_blanca` falló por assert con la lista de 26 ficheros acoplados, y `test_roadmap_sync.py::test_conserva_el_resto_de_la_celda_aunque_cambie_el_estado_del_plan_real` falló por assert («solo cambian los dos tokens»: el caso de celda, con el plan en `aprobada` en una copia del árbol) · 2026-12-08
- **RED (fix1)**: `eb8fdaf` — 13 casos nuevos de `tests/test_no_real_ledger_coupling.py` fallaron por assert (`shutil.copy`/`copytree`/`write_text(read_text())`/`join` con `# tmp` del original real no detectados; `.mjs` sin raíz `join(root, 'docs', 'roadmap')` ni `readdirSync('docs/roadmap')`, `cpSync(…, join(tmpdir(), …))` exento por la línea; `evals/test_evals.py` fuera del recorrido) y `tests/test_cifras_medidas.py::test_el_corpus_base_se_mide_sobre_copias_fijas` falló por assert (faltan 11 copias); `test_project_extensions_skill.py::test_ninguna_pieza_cita_ya_plugin_dev` ya fallaba en local (lista `tests/fixtures/ledger-copies/plugin-audit-2/tasks.md`) · 2026-12-08
- **RED (fix2)**: `3338c3b` — 6 casos nuevos de `tests/test_no_real_ledger_coupling.py` fallaron por assert con el GREEN parcial (`raiz-parametro`: `def _todos(repo)` llamado con `ROOT` → `[] == [(4, '*')]`; `.mjs` `parametro`, `flecha`, `reasignada` y `for-of` sin detectar, y `for-of-temporal` detectado de más); los 12 de colisión Python y 4 `.mjs` del commit (`parametro`, `flecha`, `reasignada`, `for-of`; `otro-bloque` ya pasaba) fallaban por assert contra `_variables_temporales` (exención por nombre en todo el fichero) · 2026-12-08
- **Evidencia** (GREEN):
  - `python -m pytest -q tests/test_no_real_ledger_coupling.py` → `3 passed`
  - `python -m pytest -q agent-kits/shared/test_roadmap_sync.py -k "conserva_el_resto_de_la_celda"` → `2 passed, 85 deselected` (el segundo arranca el caso sobre una copia del árbol con el plan en `aprobada`)
  - `python -m pytest -q -n 2 agent-kits/shared/test_ledger_write_transitions.py tests/test_review_phase_view_prose_contracts.py tests/test_retired_backends_absent.py tests/test_roadmap_la_prosa_y_el_panel_dicen_lo_que_hace_la_herramienta.py` → `160 passed` en el repo; sobre una copia con `docs/roadmap/` vacío → `159 passed, 1 skipped` (el recorrido del corpus se salta sin ledgers)
  - `node --test tests/hook-runtime.test.mjs` → `tests 27 · pass 27 · fail 0`
  - Los 29 ficheros tocados (`-n 2`, sin `serie`): antes 2.128 passed; después, en el repo, verdes salvo los 9 rojos que destaparon las copias (`retro-gate`/`roadmap-sync` exigen la carpeta bajo `docs/roadmap/` → proyecto en el taller; las copias citan backends retirados → historia en `test_retired_backends_absent`, `test_review_jira_owner` y `test_merged_pieces_keep_their_content`), corregidos y re-ejecutados: `160 passed` + `72 passed` (modos de consola) + `3 passed` + `5 passed`.
  - Criterio 5 (corregido en el fix1; la cifra anterior, «ninguno por el roadmap», era falsa: aquella pasada no incluía `test_cifras_medidas` ni `test_roadmap_index`): `git archive` del árbol de `c1077a4`, las 72 carpetas renombradas (`-archivada`) y el plan en `aprobada`; los 103 ficheros de test que citan `roadmap` (`-n 2`) → `86 failed, 5344 passed, 50 skipped, 8 errors`. `test_cifras_medidas`: 0 rojos (antes del fix1, 48). Por el roadmap: 70 de `test_roadmap_index` (lista blanca «corpus»: el índice enlaza carpetas que ya no existen, y ese rojo es el defecto) y 17 de las entradas «testing/» (`test_token_estimates` 6 + 7 errores, `test_code_context`, `test_native_python_compat`, `test_outbox_red_line_and_published_figures`, `test_token_efficiency_distribution`: su evidencia viaja con la carpeta; la categoría lo declara). Sin `.git` (no es del roadmap): 7 (`test_hook_processes`, `test_hooks_shell`, `test_merged_pieces_keep_their_content`, `test_knowledge_find`, `test_session_context` ×2, recolección de `test_console_encoding`). Fuera de la lista blanca: 0.
  - `ledger-lint` → 0 incoherencias · `scope-check --base b22dcba` → fuera de alcance 0, avisos 0 · `lint_plugin` → 0 errores · 16 avisos (los de siempre)
  - Fix1 (revisión intento 1, filas 1, 3, 4 y 5), GREEN `c1077a4`: `pytest -q tests/test_no_real_ledger_coupling.py` → `23 passed` · `pytest -q -n 2` de la guardia, `test_cifras_medidas`, `test_project_extensions_skill`, `test_retired_backends_absent`, `test_review_jira_owner` y `test_merged_pieces_keep_their_content` → `493 passed` · repo entero (`test_lint_plugin`, `test_test_names_by_behaviour`, `test_suites_no_pytest`, `test_session_context`, `test_roadmap_index`, `test_ledger_lint`, `test_ledger_single_parser`, `test_npm_payload`, `test_changelog_sync`; `-n 2`) → `464 passed` · las cuatro `Verificación` declaradas → `23 passed` · `2 passed, 85 deselected` · `160 passed` · `tests 27 · pass 27 · fail 0`.
  - Fix1, tests que excluyen `docs/roadmap/` como historia (`git grep` con «histor», «excluy» y `:!docs/roadmap`): `test_project_extensions_skill` (corregido), `test_retired_backends_absent`, `test_review_jira_owner` y `test_merged_pieces_keep_their_content` (ya excluían las copias); no hay más.
  - Fix2 (revisión intento 2, fila 1), GREEN `21adfef`: exención por temporal POR ÁMBITO en Python (`_TemporalesPy`: módulo, función/lambda, clase, comprensión; `=`, anotada, aumentada, `for`, `with`, `except`, `:=`, `import`, `global`/`nonlocal`, parámetros; solo `tmp_path`/`tmpdir`/`tmp_path_factory` como parámetro temporal) y en `.mjs` (`_TemporalesJs`: bloque, `for`, cuerpo de flecha; parámetros de `function`/flecha/método, `catch` y `for … in` nunca temporales). El ancla `*` también se deriva: una variable o un parámetro al que una llamada del fichero pasa `ROOT` ancla la ruta (`_todos(ROOT)`), no si recibe `tmp_path` (sin eso, `test_work_resume`, `test_export_cases` y `test_panel_large_roadmaps` daban 3 falsos `*`). Las cuatro `Verificación` → `50 passed` · `2 passed, 85 deselected` · `192 passed` (`-n 2`) · `tests 27 · pass 27 · fail 0`. Sondas del revisor (`probe.py`, `probe_js.py`): `param-colision (5)`, `for-colision (6)`, `with-colision (6)`, `raiz-param (5, '*')`, `js-param-colision (2)` → los 4+1 detectan. Inventario frente a `3338c3b`: idéntico salvo `test_task_brief.py` `*` (línea 887, `raiz = parents[2]` → `raiz / "docs" / "roadmap"`: recorrido real del corpus que antes se escapaba por el nombre en minúscula; entra en la lista blanca como «corpus»); fuera de la lista blanca: 0. Tiempo del detector sobre los 115 ficheros: 9,7 s (antes 8,4 s).
- **Inventario** (`git grep -nF -f <72 carpetas de docs/roadmap>` sobre `tests/`, `agent-kits/**/test_*.py`, `skills/**/test_*.py` y `*.test.mjs`, más las raíces `docs/roadmap` ancladas al repo; 36 ficheros con slug real + 12 de corpus; el 12.º, `agent-kits/shared/test_task_brief.py:887`, lo detectó el fix2):
  - *Lee contenido de un ledger, plan o historial real → copia literal fija en `tests/fixtures/ledger-copies/` (mismo blob que en `b22dcba`)* (23): `agent-kits/shared/test_roadmap_sync.py:386` (plan auditoria-astra) · `agent-kits/shared/test_ledger_write_transitions.py:251,265,360,547-548` (plugin-audit-2, panel-redesign, windows-console, plugin-audit-remediation) · `tests/test_review_phase_view_prose_contracts.py:11` · `tests/test_retired_backends_absent.py:96` · `tests/test_roadmap_la_prosa_y_el_panel_dicen_lo_que_hace_la_herramienta.py:42` (plugin-audit-2) · `agent-kits/shared/test_journal.py:27` · `tests/test_hook_processes.py:18` · `tests/test_hooks_shell.py:34` · `tests/hook-runtime.test.mjs:331` (adversarial-review) · `agent-kits/shared/test_ledger_view.py:316` (panel-redesign) · `agent-kits/shared/test_task_brief.py:1595` · `skills/jira-sync/scripts/test_jira_flow.py:1390` (knowledge-services; se quitan sus `skipif`) · `agent-kits/shared/test_work_resume.py:782` · `tests/test_native_guardrail_dispatch.py:28` · `tests/test_panel_console_perf.py:290` · `tests/test_quick_path_gates.py:106` · `tests/test_red_evidence_and_recipe_docs.py:24` · `tests/test_red_line_replay_and_doc_notes.py:75,86` · `tests/test_statusline_cache.py:329` (plugin-audit-remediation) · `tests/test_training_data_services.py:42,274` (training-data-services, dev-cycle-dataset) · `tests/test_console_encoding.py:374-375,993` (windows-console) · `tests/test_codex_command_transport.py:151` (historial de catalog-capabilities).
  - *Usa un fixture o evidencia de `testing/` de una iniciativa → lista blanca «testing/»/«doc»* (7): `tests/test_code_context.py:92` y `tests/test_native_python_compat.py:54` (workflow-integration) · `tests/test_outbox_red_line_and_published_figures.py:67` (plugin-audit-remediation) · `tests/test_token_efficiency_distribution.py:16`, `tests/test_token_estimates.py:11`, `tests/test_console_encoding.py:563` (token-efficiency) · `tests/test_cifras_medidas.py:80` (puerta documental; se salta si falta).
  - *Solo cita la ruta* (docstring, cadena de ejemplo o nombre de carpeta en un temporal): docstrings de `tests/test_hook_network_egress.py:3`, `tests/test_panel_api_servida_sin_datos_personales_y_rutas_cerradas.py:3`, `tests/test_panel_limpieza_de_la_exportacion_y_recorte_anonimizado.py:3`, `tests/test_test_names_by_behaviour.py:9` (sin cambio) · ejemplos que pasan a un slug sintético: `agent-kits/shared/test_redact.py:439`, `skills/adversarial-review/scripts/test_review_lens_select.py:461`, `tests/test_knowledge_find.py:813`, `agent-kits/shared/test_progress_report.py:366`, `tests/test_console_encoding.py:414,638,641` · carpeta con nombre real dentro de un temporal (sin cambio): `agent-kits/shared/test_task_brief.py:1610`, `skills/jira-sync/scripts/test_jira_flow.py:1403,1425`, `tests/test_training_data_services.py:87`.
  - *Recorre el corpus vivo sin nombrar ninguna iniciativa → lista blanca «corpus»* (12, con `agent-kits/shared/test_task_brief.py:887` del fix2): `tests/test_console_encoding.py:609`, `tests/test_dashboard_estado.py:102`, `tests/test_ledger_lint.py:495`, `tests/test_ledger_single_parser.py:115`, `tests/test_review_jira_owner.py:148`, `tests/test_roadmap_index.py:20`, `tests/test_roadmap_la_prosa_y_el_panel_dicen_lo_que_hace_la_herramienta.py:84`, `agent-kits/shared/test_ledger_archive.py:492`, `agent-kits/shared/test_progress_report.py:498`, `agent-kits/shared/test_retro_gate.py:16`, `skills/changelog-sync/scripts/test_changelog_sync.py:1143`.

**Criterios de aceptación**

- [x] El inventario de `git grep` sobre `tests/`, `agent-kits/**/test_*.py` y `skills/**/test_*.py` queda en el ledger (pegado como evidencia), con cada fichero clasificado: lee contenido de un ledger o plan real · usa un fixture o evidencia de `testing/` de una iniciativa · solo cita la ruta (docstring, cadena de ejemplo o `skipif`).
- [x] Los ficheros que leen el contenido de un `tasks.md` o `improvement-plan.md` real leen ahora un fixture sintético o una copia literal fija en `tests/fixtures/` o `agent-kits/shared/fixtures/`, y siguen comprobando lo mismo (límite de 2.500 bytes, recibo `reconcile`, divulgación, prosa de fase 3 y tokens de estado).
- [x] `test_roadmap_sync.py` ya no depende del estado del plan de esta iniciativa: cambiar `estado` del plan real a cualquier valor del vocabulario no lo rompe.
- [x] Una guardia (`tests/test_no_real_ledger_coupling.py`) falla si un test nuevo lee el contenido de un ledger o plan real fuera de una lista blanca revisada y justificada línea a línea.
- [x] Renombrar o archivar cualquier carpeta de `docs/roadmap/` (simulado sobre una copia) no hace fallar ninguna prueba fuera de la lista blanca.

**Subtareas**

- [x] Inventario `git grep` y clasificación (≈40 ficheros; ≈22 leen contenido)
- [x] RED: guardia del acoplamiento y caso de `test_roadmap_sync.py:386` con el estado cambiado
- [x] Fixtures sintéticos o copias literales fijas y reescritura de los tests que leen contenido
- [x] Lista blanca justificada para fixtures de `testing/` que no son ledgers
- [x] Nota en `CONTRIBUTING.md`

**Notas**: Hallazgo del orquestador, fuera de la auditoría de astra; ampliado en la revalidación del 2026-12-08 (antes, 3 tests y ~17 ficheros). Patrón a reflejar: `agent-kits/shared/fixtures/ledger-archived-attempt.md` (copia literal fija que introdujo `c08b9d8`) y `tests/fixtures/plugin-audit-2-review-attempt2-phase3.md`. El antiguo criterio «comprobación de cierre de T-40» desaparece: `plugin-audit-2` ya está cerrada.

---

## Fase 1 — Puertas que aprueban lo que no deben

**Estado**: completado · **Estimado**: 27h · **Real**: — · **Coste est.**: 1368.03 € · **Tokens est.**: 3260k

### T-01 — qa-gate: un verde que contradice sus propios resultados (hallazgos 1 y 6)

- **Descripción**: `agent-kits/qa/qa-gate.py` confía en `stats` aunque contradiga los `results[].status` individuales (un test `failed` con resumen de un aprobado da `VERDE`, exit 0), y una justificación de flaky cubre varias ejecuciones distintas del mismo `fichero::título` (móvil y escritorio). Además `stats.expected:"3"` lanza `TypeError`. La auditoría los dio como Critical; la verificación los reajusta a Important (el informe de entrada lo genera Playwright, no un tercero).
- **Changelog**: La puerta de QA ya no da verde cuando un test individual falló o cuando una justificación de flaky es ambigua entre proyectos.
- **Estado**: completado
- **Cerrada**: 2026-12-08
- **Tiempo humano**: est. 4h · real —
- **Tiempo IA (ejec.)**: est. 0.87h · real 0.36h (medido; usage-meter, 2026-12-08T01:14-01:21Z; la ventana se solapó con el implementer de T-12 fix1, puede incluir parte de sus tokens) + fix1 0.13h (medido; usage-meter `T-01-fix1`, 2026-12-08T01:31-01:46Z, 1.67 €; ventana solapada con el implementer de T-12 fix1) = 0.49h
- **Supervisión**: est. 0.22h (≈25 % IA) · real —
- **Previsión IA**: 450k in / 60k out tok · 2.76 €
- **Dependencias**: T-12
- **Tipo**: test
- **Archivos**: `agent-kits/qa/qa-gate.py` (líneas 38, 112-122, 133-139), `tests/test_qa_gate.py`, `agent-kits/qa/README.md`, `docs/agents/qa.md`, `agents/qa.md`, `interop/**` (añadidos en el fix1, gap 2 de la revisión: el prompt del agente describía la clave de `flaky-justify.json` como el título y el verde sin la coherencia de `stats`; al tocar `agents/` se regenera interop)
- **Runtimes**: `qa-gate.py` es un script de kit que llaman igual los tres runtimes. El fix1 cambia `agents/qa.md` (P4-bis): se regenera `interop/` (`custom-agents-qa` de Codex y OpenCode) y se pasan las puertas de runtimes y de tokens.
- **Verificación**:
  - `python -m pytest -q tests/test_qa_gate.py -k "stats_incoherente or flaky_ambiguo or recuentos_por_test"` → `passed` (rojo antes del arreglo: el informe con un `failed` y `stats` de un aprobado devuelve VERDE)
  - `python -m pytest -q tests/test_qa_gate.py` → sin regresiones (un informe coherente sigue en VERDE)
  - `python agent-kits/qa/qa-gate.py --help` → exit 0

**Criterios de aceptación**

- [x] Los recuentos se calculan siempre desde `results[]`; si contradicen `stats` el veredicto es NO-VERDE con el motivo «stats incoherente» y el exit de NO-VERDE.
- [x] `stats` ausente, con tipos no numéricos o negativos se rechaza con diagnóstico, no con `TypeError`.
- [x] La identidad de un test para flaky incluye `projectName` y la ruta de describes (`fichero::describes::título::projectName`).
- [x] Una justificación que casa con más de una ejecución distinta se rechaza como ambigua; una justificación por proyecto sigue valiendo.
- [x] Un informe coherente y sin flaky conserva VERDE (tests existentes intactos).

**Subtareas**

- [x] RED: fixture del informe `failed` + `stats` de un aprobado (`qa-gate.py:112-122`)
- [x] RED: móvil y escritorio con el mismo `fichero::título`, justificación solo para móvil (`qa-gate.py:38,133-139`)
- [x] RED: `stats.expected:"3"` sin `TypeError`
- [x] Recuentos desde `results[]` y validación de tipos
- [x] Identidad ampliada y rechazo de ambigüedad
- [x] Actualizar `docs/agents/qa.md` y el README del kit

- **Evidencia** (GREEN, 2026-12-08, salida real de la `Verificación`):
  - `python -m pytest -q tests/test_qa_gate.py -k "stats_incoherente or flaky_ambiguo or recuentos_por_test"` → `9 passed, 9 deselected in 3.47s` (exit 0)
  - `python -m pytest -q tests/test_qa_gate.py` → `18 passed in 8.01s` (exit 0)
  - `python agent-kits/qa/qa-gate.py --help` → exit 0
  - Sondas de la revalidación: `t01a` (failed + stats de un aprobado) → NO-VERDE «stats incoherente», exit 1; `t01b`+`t01j` (móvil y escritorio, `a.spec.ts::login`) → NO-VERDE con `justificaciones_ambiguas`, exit 1; `t01c` (`stats.expected:"3"`) → NO-VERDE «stats.expected no es un entero ≥ 0», exit 1, sin traceback.
  - `scope-check.py … --base b22dcba` → en alcance 50, fuera 0; `lint_plugin.py` → 0 errores, 16 avisos (sin nuevos); `test_context_footprint.py` + `test_source_snapshot.py` → 48 passed, 1 skipped.
- **Evidencia fix1** (GREEN, 2026-12-08, salida real):
  - `python -m pytest -q tests/test_qa_gate.py -k "stats_incoherente or flaky_ambiguo or recuentos_por_test"` → `12 passed, 9 deselected in 9.39s` (exit 0)
  - `python -m pytest -q tests/test_qa_gate.py` → `21 passed in 15.67s` (exit 0)
  - `python agent-kits/qa/qa-gate.py --help` → exit 0
  - Sonda del revisor (`rev/t01/probe.py`): `serial_sin_justif` → NO-VERDE exit 1, `stats` coherente, flaky 1 (`a.spec.ts::grupo::A::chromium`); `serial_justif_todo` → VERDE exit 0; `repeat_each` → VERDE exit 0 sin ambigüedad; `vacio_total` (sin `stats`) → NO-VERDE «stats ausente», exit 1.
  - Puertas: `export-interop.py` → 84 ficheros escritos; `--check` → `84 ficheros al día` (exit 0); runtimes pytest (5 ficheros, `-n 2`) → `155 passed`; tokens (`test_context_footprint.py` + `test_source_snapshot.py`) → `48 passed, 1 skipped`; `node --test` de los 4 `.mjs` → 74 pass, 1 fail: `installer.test.mjs` cortado por `timeout 500` en Windows (no termina aquí; pendiente de verificar en Linux por el orquestador; el fix1 no toca el instalador).
  - `scope-check.py … --base b22dcba` → en alcance 65, fuera 0, avisos 0; `lint_plugin.py` → 0 errores, 16 avisos (sin nuevos).

**Notas**: Grado reajustado: Important (auditoría: Critical para #1). Agrupa #1+#6 por compartir fichero y fixtures. Patrón de tests: `tests/test_qa_gate.py` (fixtures de informe JSON en el propio fichero). **Fix1 (revisión intento 1, 2026-12-08):** gap 1 → `outcome_playwright` es ahora una copia regla a regla de `computeTestCaseOutcome` (Playwright `lib/common/index.js`; un `skipped` con expectedStatus ≠ skipped es didNotRun y no cuenta; `expected` y `unexpected` a 0 → skipped; sin `expected` ni `skipped` esperado → unexpected; si no, flaky) y `clasificar` descarta también los didNotRun, así que en serie A=[failed,passed] + B=[skipped,passed] da flaky 1 (solo A pide justificación), coherente con `stats`. Gap 2 → `agents/qa.md` P4-bis describe la identidad `fichero::describes::título::proyecto` (clave por proyecto) y el verde con `stats` coherente; interop regenerado. Gap 3 → sin `stats` el informe es NO-VERDE «stats ausente», exit 1 (sustituye la decisión 1 de abajo, a petición de la revisión y de C2; los helpers `results()`/`_informe()` de los tests emiten ahora el `stats` que construiría Playwright, con un oráculo `outcome_referencia` copiado del original, y los casos de la regla se comprueban con valores literales). Gap 4 → una clave es ambigua solo si casa con identidades DISTINTAS; las repeticiones de `--repeat-each` (misma identidad) quedan todas cubiertas. **Decisiones de implementación (2026-12-08):** (1) [sustituida por el fix1, gap 3] `stats` ausente no se rechaza: el resumen dice «ausente: recuentos derivados de results[]» y el veredicto sale de los tests; rechazarlo rompería el criterio 5 (los informes coherentes sin `stats` de los tests existentes conservan VERDE). `stats` presente pero no objeto, incompleto (sin expected/unexpected/flaky), con booleanos, decimales, cadenas o negativos → NO-VERDE con diagnóstico. (2) `stats` se contrasta con la regla `TestCase.outcome()` de Playwright (interrumpidos ignorados, todos saltados → skipped), no con la clasificación más estricta de la puerta, para no dar «incoherente» en informes legítimos. (3) La ambigüedad se mide sobre todas las ejecuciones del informe, no solo los flaky: un motivo de móvil no vale si la clave nombra también al escritorio que pasó. Una clave ambigua no justifica nada y se lista en `justificaciones_ambiguas`; las demás claves siguen valiendo. (4) Los casos históricos 8 y 9 de `tests/test_qa_gate.py` codificaban el defecto (verde y recuento desde `stats` sin tests): el 8 lleva ahora tests coherentes con su `stats` y el 9 espera «stats incoherente». (5) [resuelta en el fix1, gap 2] `agents/qa.md:89` sigue describiendo la clave como `{"<título del test>": …}`, que vale si el título es único; no se toca (fuera de `Archivos` y obligaría a regenerar interop): la salida del gate da la identidad exacta en `flaky_sin_justificar` y `justificaciones_ambiguas`.


RED: `tests/test_qa_gate.py::test_stats_incoherente_con_un_failed_no_es_verde (+7: stats_incoherente, recuentos_por_test, flaky_ambiguo)` falló con AssertionError: un failed con stats de un aprobado da VERDE exit 0; a.spec.ts::login justifica mobile y desktop (VERDE); stats.expected '3' -> Traceback TypeError; 8 failed, 10 passed · 2026-12-08.
RED: `tests/test_qa_gate.py::test_stats_incoherente_no_salta_con_skipped_no_final_serial (+3: regla_outcome_de_playwright_combinaciones, sin_stats_es_rojo_con_diagnostico, repeat_each_misma_identidad_se_cubre_entera)` falló con AssertionError: serial A=[failed,passed] B=[skipped,passed] da stats_incoherente flaky stats 1 / results 2; [skipped,passed] cuenta flaky; sin stats da VERDE; --repeat-each con la misma identidad sale en flaky_sin_justificar; 4 failed, 17 passed · 2026-12-08 (fix1, `86e0ca1`).

RED: `tests/test_qa_gate.py::test_flaky_ambiguo_proyectos_sin_nombre_se_distinguen_por_project_id` falló por assert (VERDE con una justificación que cubría dos proyectos sin nombre) en ab00a89 · 2026-12-08 (fix2 del orquestador, revisión intento 2, gap B1; GREEN `9c8b52c`, `tests/test_qa_gate.py` 23 passed).

### T-14 — Registro estructurado de revisión (reducido tras T-44 de plugin-audit-2; diseño común con T-02)

- **Descripción**: El veredicto de una revisión sigue saliendo de filas en prosa más la marca `**Veredicto del plugin**` (`agent-kits/shared/ledger-lint.py:241`, consumida en `:385-389`), no existe un resultado «indeterminada» y un recuento escrito en palabras pasa sin aviso (falla abierto). **Diseño común con T-02 (decisión del replan del 2026-12-08): T-14 define y escribe el registro; T-02 lo consume.** `ledger-write.py review` escribe en `tasks.md` un registro versionado por revisión (identificador, alcance explícito, lentes que corrieron, resultado por tarea, IDs de hallazgos) del que se generan la tabla y sus totales; tres resultados por tarea (limpia, con hallazgos, indeterminada). Una traza histórica incompleta impide aprobaciones nuevas sin cambiar el estado existente y se despeja con evidencia archivada verificable o una revisión posterior completa que cubra la tarea. `task-brief.py`, `jira-flow.py` y `reconcile` consumen esa decisión desde un lector único. Migración en seco tarea por tarea: nunca «fase cerrada ⇒ todas aprobadas». **Fuera de alcance** (ya resuelto): el resultado por tarea y el SHA en los punteros archivados de `ledger-archive.py` (T-44, `veredictos_archivados` en `ledger-lint.py:680`, consumido por `jira-flow.py:1051` y `ledger-write.py:322`) y el bloqueo sin convergencia de los recuentos de cabecera, que T-40 fix6 dejó como aviso (`ledger-lint.py:737-764`, `warnings.extend` en `:1281`).
- **Changelog**: Las revisiones se registran de forma estructurada y la aprobación de cada tarea ya no depende de interpretar la prosa de la cabecera.
- **Estado**: completado
- **Cerrada**: 2026-12-08
- **Tiempo humano**: est. 18h · real —
- **Tiempo IA (ejec.)**: est. 3.53h · real 2.17h (medido: 261k tok de salida, 894k de caché creada, 16,91 €, clave `2026-11-24-auditoria-astra/T-14`; incluye el implementer cortado por red y su continuación) + fix1 1.06h (medido: 153k tok de salida, 411k de caché creada, 10,22 €, clave `2026-11-24-auditoria-astra/T-14-fix1`) = 3.23h
- **Supervisión**: est. 0.88h (≈25 % IA) · real —
- **Previsión IA**: 1800k in / 260k out tok · 11.41 €
- **Dependencias**: T-12
- **Tipo**: scripts
- **Archivos**: `agent-kits/shared/ledger-write.py`, `agent-kits/shared/ledger-lint.py` (líneas 241, 385-389, 680, 737-764), `agent-kits/shared/task-brief.py`, `skills/jira-sync/scripts/jira-flow.py` (línea 1051), `agent-kits/shared/ledger-write.md`, `skills/adversarial-review/SKILL.md` (§6 «Salida y traza»), `agent-kits/shared/test_ledger_write_transitions.py`, `tests/test_ledger_lint.py`, `agent-kits/shared/test_task_brief.py`, `skills/jira-sync/scripts/test_jira_flow.py`, `tests/test_ledger_single_parser.py`, `docs/CONVENTIONS.md`, `docs/en/CONVENTIONS.md`, `interop/**` (regenerado si cambia la prosa exportada), `agent-kits/shared/ledger-archive.py` y `agent-kits/shared/test_ledger_archive.py` (fix1, fila 2: el veredicto final archivado sale del lector único), `docs/TOKEN-EFFICIENCY.md` y `docs/en/TOKEN-EFFICIENCY.md` (fix1: cifra publicada de `skills/adversarial-review/SKILL.md`, a petición del orquestador)
- **Runtimes**: Scripts de `agent-kits/shared/` que usan igual Claude Code, Codex y OpenCode; la skill `adversarial-review` viaja sin traducir y se comprueba `export-interop.py --check`. Skill tocada: puertas de runtimes y de tokens.
- **Verificación**:
  - `python -m pytest -q agent-kits/shared/test_ledger_write_transitions.py tests/test_ledger_lint.py skills/jira-sync/scripts/test_jira_flow.py -k "registro_estructurado or indeterminada or reclasificada or recuento_en_palabras"` → `passed` (rojo antes: la aprobación depende de la prosa de la cabecera y un recuento en palabras pasa sin aviso)
  - `python -m pytest -q -n 3 agent-kits/shared/test_ledger_write_transitions.py tests/test_ledger_lint.py tests/test_ledger_single_parser.py agent-kits/shared/test_task_brief.py skills/jira-sync/scripts/test_jira_flow.py` → sin regresiones
  - comparación en seco de la migración sobre todos los ledgers de `docs/roadmap/` → ninguna tarea pasa a aprobada sin evidencia identificable (salida pegada)
  - puertas de runtimes y de tokens (cabecera) → verde

**Criterios de aceptación**

- [x] El veredicto por tarea sale del registro estructurado mediante un lector único: variar la redacción de la cabecera no cambia el resultado (test).
- [x] El registro declara las lentes que corrieron y el resultado de cada una; es el contrato que consume `verdict` en T-02.
- [x] Una fila reclasificada de gravedad, una tabla parcial, un recuento en palabras o un Critical cruzado de otra fase se tratan correctamente (tests); ninguno falla abierto.
- [x] Una traza histórica incompleta deja la tarea «indeterminada»: impide aprobaciones nuevas sin bloquear para siempre; una revisión posterior completa o evidencia archivada verificable la despeja.
- [x] writer, lint, brief y Jira dan la misma decisión con y sin kit (copias declaradas); los punteros archivados de T-44 se siguen leyendo sin cambios.
- [x] Migración en seco revisada antes de aplicar; ninguna aprobación recuperada sin evidencia.

**Subtareas**

- [x] Diseño del registro con T-02 (formato, lentes, resultado por tarea) y nota en `ledger-write.md`
- [x] RED: prosa variada, recuento en palabras, tabla parcial y traza incompleta
- [x] Escritura del registro en `review` y lector único en `ledger-lint.py` (como subcomando propio `record` sobre la sección que abre `review`: el registro se escribe cuando las lentes ya han corrido)
- [x] Consumo en `task-brief.py`, `jira-flow.py` y `reconcile`
- [x] Migración en seco sobre `docs/roadmap/` y revisión
- [x] Alinear `adversarial-review` §6 y `CONVENTIONS` ES/EN; regenerar `interop/` (`--check` ya al día: la skill viaja sin traducir)

- **Evidencia** (GREEN `2d71087`, 2026-12-08, salida real de la `Verificación`):
  - `python -m pytest -q -n 2 agent-kits/shared/test_ledger_write_transitions.py tests/test_ledger_lint.py skills/jira-sync/scripts/test_jira_flow.py agent-kits/shared/test_task_brief.py -k "registro_estructurado or indeterminada or reclasificada or recuento_en_palabras or migracion or counts_only_warn or count_wording or real_reclassified_counts or reconcile_uses_latest"` → `62 passed in 29.53s` (exit 0; RED: 56 failed)
  - `python -m pytest -q -n 2 agent-kits/shared/test_ledger_write_transitions.py tests/test_ledger_lint.py tests/test_ledger_single_parser.py agent-kits/shared/test_task_brief.py skills/jira-sync/scripts/test_jira_flow.py` → `404 passed in 359.64s` (exit 0; `-n 2` por memoria)
  - Regresión vecina (`test_ledger_archive`, `test_roadmap_sync`, `test_ledger_offsets`, `test_ledger_view`, `tests/test_ledger_write`, `test_copias_declaradas`, `test_review_cycle_owner`, `test_review_jira_owner`, `test_review_phase_view_prose_contracts`, `test_test_names_by_behaviour`) → `418 passed, 10 skipped in 90.04s` (exit 0)
  - `python agent-kits/shared/ledger-lint.py --migracion-revisiones docs/roadmap/*/tasks.md` → `migración en seco: 614 tareas en 70 ledgers · con-hallazgos 1 · indeterminada 174 · limpia 161 · sin-evidencia 278 · pasan a aprobadas sin evidencia: 0` (exit 0). Los cambios listados van todos de `aprobable` a `indeterminada` (cabecera con más gaps que filas o fix sin revisión posterior, p. ej. `plugin-audit-remediation` T-20/T-21); ninguna tarea cambia de estado (no se reescribe ningún ledger).
  - Decisión de diseño visible: en la copia fija de `knowledge-services`, T-04 y T-10 cierran su último intento con un Important «corregido … (fixN)» sin revisión posterior; `reconcile` ya no las cerraba y ahora `jira-flow aprobado` tampoco concede Done (test ajustado en `test_jira_flow.py`; T-05/T-08 siguen dando Done).
  - Puertas: `export-interop.py --check` → `84 ficheros al día` (exit 0); runtimes pytest (5 ficheros) → `155 passed`; tokens (`test_context_footprint.py` + `test_source_snapshot.py`) → `48 passed, 1 skipped`; `node --test` de los 4 `.mjs` → `tests 202 · pass 198 · fail 1 · skipped 3`: el «fail» es `tests/installer.test.mjs` entero cortado por `timeout 900` (no termina en 15 min en Windows; ningún subtest falló; el instalador no se toca aquí) → **pendiente de verificar en Linux**.
  - `scope-check.py … --base b22dcba` → en alcance 74, fuera 0; `lint_plugin.py` → 0 errores, 16 avisos (sin nuevos); `ledger-lint.py` de este ledger → 0 incoherencias.

- **Evidencia fix1** (RED `aabf68a`, GREEN `e43443a`, 2026-12-08; filas 1-6 de la revisión intento 1):
  - `python -m pytest -q agent-kits/shared/test_ledger_write_transitions.py tests/test_ledger_lint.py skills/jira-sync/scripts/test_jira_flow.py agent-kits/shared/test_ledger_archive.py -k "registro_estructurado or indeterminada or reclasificada or recuento_en_palabras"` → `70 passed, 257 deselected in 66.26s` (exit 0; RED: 33 failed por AssertionError)
  - `python -m pytest -q -n 2 agent-kits/shared/test_ledger_write_transitions.py tests/test_ledger_lint.py tests/test_ledger_single_parser.py agent-kits/shared/test_task_brief.py skills/jira-sync/scripts/test_jira_flow.py` → `431 passed in 437.95s` (exit 0)
  - Regresión vecina (`test_ledger_archive`, `test_roadmap_sync`, `test_ledger_offsets`, `test_ledger_view`, `tests/test_ledger_write`, `test_copias_declaradas`, `test_review_cycle_owner`, `test_review_jira_owner`, `test_review_phase_view_prose_contracts`, `test_test_names_by_behaviour`, `test_outbox_red_line_and_published_figures`) → `427 passed, 10 skipped in 143.61s` (exit 0); `tests/test_copias_declaradas.py` → `26 passed` (copia de `secciones_revision` en `jira-flow.py` alineada, con su única sustitución declarada).
  - Sondas del revisor (`rev/t14`): P1 «Minor (reclasificado a Important)» → `('important','minor')` y `con-hallazgos` si está pendiente; P2 «an Important», «a Critical», «trece Important», «Important: dos» → `indeterminada` en lint y Jira; P3 (registro de ejemplo dentro de ```` ```` ```` y `~~~`) → `con-hallazgos`, Jira sin Done con y sin kit; P5 → aviso «alcance del registro distinto de las tareas de la cabecera», T-01 sigue `con-hallazgos`; probe8/probe8b → `ledger-archive --fases-cerradas --apply` no archiva la fase (sin «veredicto final») y T-01/T-02 siguen `indeterminada`. Fuera de las filas: «dos críticos» (plural español) sigue sin leerse como recuento; no se añade porque «importante(s)» es prosa corriente y dejaría indeterminadas cabeceras legítimas.
  - `python agent-kits/shared/ledger-lint.py --migracion-revisiones docs/roadmap/*/tasks.md` → `migración en seco: 614 tareas en 70 ledgers · con-hallazgos 1 · indeterminada 174 · limpia 162 · sin-evidencia 277 · pasan a aprobadas sin evidencia: 0` (exit 0; `a`/`an` no añade ninguna indeterminada real).
  - Puertas: `export-interop.py --check` → `84 ficheros al día` (exit 0); runtimes pytest (5 ficheros) → `155 passed`; tokens → `48 passed, 1 skipped`; `tests/test_outbox_red_line_and_published_figures.py` → `7 passed` (TOKEN-EFFICIENCY ES/EN publican 17.259 / 17,259 para `skills/adversarial-review/SKILL.md`); `node --test tests/opencode-plugin.test.mjs tests/codex-native-install.test.mjs tests/hook-runtime.test.mjs` → `tests 74 · pass 74 · fail 0`; `tests/installer.test.mjs` no se ejecuta aquí (no termina en Windows; el instalador no se toca) → **pendiente en Linux**.
  - `scope-check.py … --base b22dcba` → en alcance 82, fuera 0 (exit 0); `lint_plugin.py` → 0 errores, 16 avisos (sin nuevos); `ledger-lint.py` de este ledger → 0 incoherencias.

**Notas**: Rediseño propuesto por gpt-6.2-astra tras T-40 de `plugin-audit-2`; reducido en la revalidación del 2026-12-08 (de 32 h a 18 h) al quitar lo que ya cubrió T-44 y T-40 fix6. Va antes que T-02 en la fase: T-02 depende de él. Patrón a reflejar: `veredictos_archivados` (`ledger-lint.py:680`) para el lector único compartido por writer, brief y Jira. Parser con historial de rondas: presupuestadas ~3 rondas de revisión (`CALIBRATION.md`, `plugin-audit-2`).

**Diseño (2026-12-08, antes de codificar; contrato común con T-02):**
1. **Formato.** Cada sección `## Revisión de dos lentes — intento N` puede llevar UN registro: una valla ```` ```revision-registro ```` con JSON `{"registro": "revision", "version": 1, "id": "R<N>:<alcance>", "intento": N, "alcance": [T-…], "lentes": {"A","B","C","D"}, "hallazgos": [{"id": "H<k>", "grado", "reclasificado_desde", "origen", "tareas", "estado", "gap", "correccion", "evidencia"}], "resultado": {T-…: …}}`. Lentes: `sin-hallazgos`, `hallazgos`, `no-aplica` (solo C/D), `no-ejecutada` y `fallida`. Estado de un hallazgo: `pendiente` o `rebatido`; un Minor admite además `corregido` y `deuda`. El fix de un Critical/Important lo verifica la revisión siguiente. Versión desconocida, claves de más o de menos, o `resultado` distinto del derivado → registro inválido → `indeterminada` (falla cerrado). La valla la ignoran los parsers de prosa (`sin_vallas`), así que no se lee dos veces.
2. **Tabla y totales.** `ledger-write.py record --tasks … --attempt N --input <json|->` valida el registro (sin secretos, celdas que se vuelven a trocear igual) y escribe la región generada entre `<!-- registro de revisión … -->` y `<!-- fin del registro de revisión -->`: valla, tabla `# | Grado | Gap | Tarea | Corrección | Evidencia` y la línea «Lentes … · Resultado: X Critical, Y Important, Z Minor · Por tarea …». Solo con la sección abierta; repetirlo reemplaza la región y tras el veredicto da `record_after_verdict`. `ledger-lint` avisa si la región no coincide byte a byte con su render (tabla editada a mano); la decisión sale siempre del JSON, nunca de la tabla ni de la cabecera.
3. **Estados por tarea.** Un registro da `limpia` (A y B corrieron y no hay Critical/Important `pendiente` que la cite), `con-hallazgos` o `indeterminada` (lente `no-ejecutada`/`fallida`). El lector único `decision_revision(secciones, tarea, archivados)` (bloque replicado `secciones_revision`, con copia literal en `jira-flow.py`) parte del último registro válido que cubre la tarea: lo anterior queda superado y lo posterior se suma (Critical cruzado de otra fase). Sin registro, lee la prosa como hoy y falla cerrado ante una traza incompleta: revisión abierta, recuento de cabecera (cifras o palabras: «dos», «cero», «varios»…) mayor que las filas legibles, fila partida, grado no reconocido (un reclasificado `X → Y`, `~~X~~ Y` o `Y (reclasificado desde X)` vale Y), sección sin veredicto legible, marca `gaps` o `corregido en fixN` sin revisión posterior. Esa traza deja la tarea `indeterminada` y no cambia su estado. La despeja una revisión posterior completa que cite la tarea o un puntero archivado verificable de T-44 con un intento mayor.
4. **Migración en seco.** `ledger-lint.py --migracion-revisiones <tasks.md…>` compara, tarea por tarea, la aprobación antigua (filas pendientes + punteros) con la nueva decisión. Sale con exit 1 si alguna tarea pasa a aprobada. No reescribe ningún ledger: la prosa histórica se sigue leyendo en su sitio y una tarea `indeterminada` conserva su estado.
5. **Consumidores.** `ledger-write` (`verdict limpio` rechaza `review_indeterminate`/`blocking_gaps` según la decisión tras escribir la marca; `reconcile` solo cierra con `limpia` y deja intacta una `indeterminada`), `task-brief` (gaps = `pendientes` de la decisión), `jira-flow aprobado` (bloquea `indeterminada` y `con-hallazgos`; conserva el bloqueo previo por un Minor sin corregir) y `ledger-lint --decisiones`. T-02 hará que `verdict limpio` exija un registro con lentes A+B (y C/D aplicables) que no deje la tarea indeterminada.
6. **Fix1 (revisión intento 1, 2026-12-08).** *Fila 1:* el registro solo cuenta si su valla ```` ```revision-registro ```` está en el NIVEL SUPERIOR de la sección; un ejemplo citado dentro de otra valla (```` ``` ```` o `~~~`, de cualquier longitud) no es el registro (`_registro_de_nivel_superior`, misma regla de apertura/cierre que `sin_vallas`, que no se toca). *Fila 3:* el `alcance` del registro tiene que ser exactamente el conjunto de tareas de la cabecera de su sección (`ids_cabecera`); si no, `registro_error` y la tarea de la cabecera queda `indeterminada` con el motivo «alcance del registro distinto…». *Fila 4:* `X (reclasificado a Y)` / `X (reclassified to Y)` vale Y; un paréntesis que nombra más de un grado sigue sin reconocerse. *Fila 5:* `a`/`an` cuentan uno; un número escrito fuera del léxico (`trece`, `veinte`, `thirteen`, `hundred`, `docena`…) y cualquier valor tras `Grado:` que no sea un número (`Important: dos` sí lo es; `Important: muchos`, `Important: 1x` no) fallan cerrado (`indeterminada`). *Fila 6:* **se amplía v1, no se crea v2**: no hay ningún registro escrito en `docs/roadmap/` (`git grep revision-registro`, solo prosa de este ledger) y la rama no se ha publicado, así que una v2 añadiría una migración sin datos que migrar y un lector para una forma que nadie escribió. Clave nueva obligatoria `seleccion`: `{"rango": "<base>..<head>", "C": {"marcada": bool, "motivo": "…"}, "D": {…}}` (la salida de `review-lens-select`); una lente marcada no admite `no-aplica` y una marcada `no-ejecutada`/`fallida` deja la tarea `indeterminada`. El rango no admite espacios ni IDs de tarea (el render lo cita en prosa y la prosa alimenta las menciones). El render añade «Selección (`review-lens-select`, `<rango>`): C marcada|no marcada · D …». *Fila 2:* `ledger-archive --fases-cerradas` toma el veredicto final de `decision_revision` (`decision_de_archivo`); se elige la opción más segura, **no archivar la fase** si alguna tarea citada sale `con-hallazgos` o `indeterminada` (motivo «decisión de revisión no limpia … T-NN indeterminada»): el puntero «indeterminada» no lo lee nadie y archivar la sección borraría del ledger vivo la traza que hay que completar. Sin punteros previos (falla cerrado). Inventario de `git grep -n "veredicto_ultima_revision\|blocking_tasks\|review_status"`: `veredicto_ultima_revision` desaparece; los usos restantes no escriben aprobaciones: `ledger-write verdict` (compone la marca `gaps (…)` y, en `limpio`, decide con `decide()` → lector único), `reconcile` (solo reabre o deja en revisión con `blocking_tasks`/`review_status`; `completado` exige `decided(task) == limpia`), `handoff_current` (impide reabrir una revisión abierta), los avisos de `ledger-lint` (diagnóstico, no decisión) y `export-cases.py` (exporta el estado de cada sección, solo lectura).


RED: `agent-kits/shared/test_ledger_write_transitions.py, tests/test_ledger_lint.py, skills/jira-sync/scripts/test_jira_flow.py, agent-kits/shared/test_task_brief.py -k registro_estructurado|indeterminada|reclasificada|recuento_en_palabras|migracion (+ counts_only_warn, count_wording, real_reclassified_counts, reconcile_uses_latest)` falló con AssertionError contra HEAD: 56 failed, 5 passed; sin API de registro ni decision_revision, 'dos Important' y 'Important: 2' pasan sin aviso, una tabla parcial aprueba en Jira, 'Minor -> Important' no bloquea (RED 5953e4b) · 2026-12-08.

RED fix1: `agent-kits/shared/test_ledger_write_transitions.py, agent-kits/shared/test_ledger_archive.py -k registro_estructurado|indeterminada|reclasificada|recuento_en_palabras` falló con AssertionError contra HEAD: 33 failed, 27 passed; un registro de ejemplo dentro de ```` ```` ```` / `~~~` aprobaba, un registro con alcance ajeno superaba un Important, «Minor (reclasificado a Important)» no bloqueaba, «an Important»/«trece Important»/«Important: dos» pasaban, el registro no guardaba la selección de lentes y `--fases-cerradas` archivaba como aprobada una tarea indeterminada (RED aabf68a) · 2026-12-08.

RED: `agent-kits/shared/test_ledger_write_transitions.py -k "cero_en_palabras or preposicion_a or criticos_en_castellano"` falló con 11 AssertionError en 0152b58 · 2026-12-08 (fix2 del orquestador, revisión intento 2, gaps 1-3; GREEN `ef83807`: 366 passed, copias 26 passed, migración en seco con 0 aprobadas sin evidencia en 614 tareas). La justificación «la rama no se había publicado» de la fila 6 del fix1 era falsa (`origin/feat/auditoria-astra` contenía `2d71087`): la ampliación de v1 se sostiene porque no había PR, ni tag, ni registros escritos.

### T-02 — ledger-write: verdict limpio sin evidencia de las lentes y `Cerrada` obsoleta (hallazgos 2 y 18)

- **Descripción**: `ledger-write.py verdict` (`:187-224`) cierra una revisión como limpia con solo las casillas marcadas: tras `review` la sección dice «Pendiente de revisión; sin veredicto.» y `verdict --result limpio` da exit 0 con la tarea en `completado`; `test_verdict_clean_is_all_or_nothing_and_updates_summary` (`test_ledger_write_transitions.py:74`) incluso espera ese cierre. **Diseño común con T-14:** la evidencia de las lentes que exige `verdict` limpio ES el registro estructurado de T-14 (lentes que corrieron y su resultado por tarea); `verdict` rechaza el cierre si el registro falta, está incompleto o deja la tarea indeterminada. Además, una tarea reabierta conserva la `Cerrada` de su primer cierre porque solo se escribe si `cerrada is None` (`ledger-write.py:170-172`): la fecha debe ser la del cierre vigente.
- **Changelog**: Una revisión sin resultados de las lentes ya no cierra tareas, y la fecha de cierre refleja el último cierre.
- **Estado**: completado
- **Cerrada**: 2026-12-08
- **Tiempo humano**: est. 5h · real —
- **Tiempo IA (ejec.)**: est. 1.18h · real 0.99h (medido: 104k tok de salida, 422k de caché creada, 9,40 €, clave `2026-11-24-auditoria-astra/T-02`; la ventana leyó 4 transcripts de subagente y puede incluir parte del implementer de T-08, que corría en paralelo: es el defecto de atribución de T-11); fix1: 0.24h (medido: 44k tok de salida, 85k de caché creada, 3,51 €, clave `2026-11-24-auditoria-astra/T-02-fix1`)
- **Supervisión**: est. 0.29h (≈25 % IA) · real —
- **Previsión IA**: 600k in / 90k out tok · 3.86 €
- **Dependencias**: T-14 (registro estructurado de revisión = evidencia de lentes), T-12
- **Tipo**: backend
- **Archivos**: `agent-kits/shared/ledger-write.py` (líneas 170-172, 187-224), `agent-kits/shared/ledger-write.md`, `agent-kits/shared/test_ledger_write_transitions.py` (test de la línea 74), `agent-kits/shared/ledger-lint.py`, `tests/test_ledger_lint.py`, `skills/adversarial-review/SKILL.md` (§6 «Salida y traza»), `skills/adversarial-review/references/**`, `agent-kits/implementer/references/classic-flow.md` (línea 25), `docs/agents/implementer.md`, `docs/FLOWS.md`, `docs/en/FLOWS.md`, `interop/**` (regenerado si cambia la prosa exportada), `agent-kits/shared/test_ledger_offsets.py` y `agent-kits/shared/test_roadmap_sync.py` (nota T-02: sus pruebas de `verdict limpio` escriben antes el registro con `record`), `docs/TOKEN-EFFICIENCY.md` y `docs/en/TOKEN-EFFICIENCY.md` (cifra publicada de `skills/adversarial-review/SKILL.md`)
- **Runtimes**: Sin diferencia en el script (lo llaman los tres runtimes). La skill y la referencia del implementer viajan a Codex/OpenCode; comprobar `export-interop.py --check` y pasar las puertas de runtimes y de tokens.
- **Verificación**:
  - `python -m pytest -q agent-kits/shared/test_ledger_write_transitions.py -k "verdict_sin_lentes or reabierta_actualiza_cerrada or verdict_clean_is_all_or_nothing"` → `passed` (rojo antes: `verdict --result limpio` tras «sin veredicto» devuelve la tarea `completado`)
  - `python -m pytest -q -n 3 agent-kits/shared/test_ledger_write_transitions.py tests/test_ledger_lint.py` → sin regresiones
  - `python agent-kits/shared/ledger-lint.py docs/roadmap/2026-11-24-auditoria-astra/tasks.md` → exit 0
  - puertas de runtimes y de tokens (cabecera) → verde

**Criterios de aceptación**

- [x] `verdict` limpio rechaza (exit ≠ 0, motivo explícito) una revisión sin registro estructurado de T-14 o cuyo registro no cubre las lentes aplicables (A+B mínimo; C/D si `review-lens-select` las marcó) o deja la tarea indeterminada.
- [x] `test_verdict_clean_is_all_or_nothing_and_updates_summary` deja de esperar el cierre sin evidencia y pasa a esperar el rechazo; existe una regresión de «revisión vacía».
- [x] El cierre con evidencia completa sigue pasando a `completado` (flujo feliz intacto).
- [x] `Cerrada` es la fecha del cierre vigente: se retira al reabrir y se escribe en la transición final; los cierres anteriores quedan en el registro de revisiones del ledger, no se borran.
- [x] `adversarial-review` §6 y `agent-kits/implementer/references/classic-flow.md:25` describen la misma regla (fuente única, sin duplicar texto largo).

**Subtareas**

- [x] RED: revisión vacía y reapertura con `Cerrada` antigua
- [x] Validación de evidencia en `verdict` contra el registro de T-14
- [x] Fecha de cierre vigente en la transición final
- [x] Reescribir `test_verdict_clean_is_all_or_nothing_and_updates_summary`
- [x] Alinear skill, `classic-flow.md` y docs; regenerar `interop/`

- **Evidencia** (RED `5056a78`, GREEN `948898a`, 2026-12-08, salida real de la `Verificación`):
  - `python -m pytest -q agent-kits/shared/test_ledger_write_transitions.py -k "verdict_sin_lentes or reabierta_actualiza_cerrada or verdict_clean_is_all_or_nothing"` → `14 passed, 195 deselected in 22.10s` (exit 0; RED: 15 failed por AssertionError, junto con `counts_only_warn` y `undeclared_task`)
  - `python -m pytest -q -n 2 agent-kits/shared/test_ledger_write_transitions.py tests/test_ledger_lint.py` → `234 passed in 78.07s` (exit 0; `-n 2` por memoria)
  - Regresión vecina (`test_ledger_offsets`, `test_ledger_archive`, `test_ledger_view`, `test_roadmap_sync`, `test_task_brief`, `test_usage_meter_task_states`, `test_jira_flow`, `tests/test_ledger_write`, `test_ledger_single_parser`, `test_copias_declaradas`, `test_outbox_red_line_and_published_figures`, `test_review_cycle_owner`, `test_review_jira_owner`, `test_review_phase_view_prose_contracts`) → `486 passed, 10 skipped, 3 failed`: dos de `test_outbox_red_line…` leyeron TOKEN-EFFICIENCY antes de actualizar la cifra y `test_cooperative_writers_preserve_each_others_red_evidence` (operación `red`, que T-02 no toca) agotó el lock con la máquina cargada; vueltos a correr → `8 passed` y el cooperativo 3/3 `passed`. `jira-flow.py` no cambia: `test_copias_declaradas` en verde.
  - Prosa: `test_fragments_on_demand`, `test_gate_de_cobertura…`, `test_implementer_core`, `test_quick_path_gates`, `test_review_cycle_owner`, `test_repo_rules_out_of_agents`, tokens → `114 passed, 1 skipped`. La línea fijada de `classic-flow.md` (huella de T-19 en `tests/fixtures/implementer-core-lines.json`) queda intacta; la regla nueva va en el punto siguiente y remite a `adversarial-review` §6 (fuente única).
  - Puertas: `export-interop.py --check` → `84 ficheros al día` (exit 0); runtimes y tokens pytest (`test_context_footprint`, `test_source_snapshot`, `test_outbox_red_line…`, los 5 de runtimes, `test_skill_size`) → `245 passed, 1 skipped`; `node --test tests/opencode-plugin.test.mjs tests/codex-native-install.test.mjs tests/hook-runtime.test.mjs` → `tests 74 · pass 74 · fail 0`; `tests/installer.test.mjs` no se ejecuta aquí (no termina en Windows; el instalador no se toca) → **pendiente en Linux**. TOKEN-EFFICIENCY ES/EN: `skills/adversarial-review/SKILL.md` 17.259 → 17.431 caracteres.
  - `scope-check.py … --base b22dcba` → fuera 0 tras añadir `test_ledger_offsets.py` a `Archivos`; `lint_plugin.py` → 0 errores, 16 avisos (sin nuevos); `ledger-lint.py` de este ledger → exit 0.
  - **Comando para el orquestador** (desde T-02, `verdict limpio` sin registro da `review_record_missing`, exit 1). Tras `review`, el JSON de `record` lleva las lentes fusionadas, los hallazgos y la `seleccion` que devolvió `review-lens-select` (una lente marcada no admite `no-aplica`):
    `printf '%s' '{"lentes":{"A":"sin-hallazgos","B":"sin-hallazgos","C":"no-aplica","D":"no-aplica"},"hallazgos":[],"seleccion":{"rango":"<base>..<head>","C":{"marcada":false,"motivo":"<motivo>"},"D":{"marcada":false,"motivo":"<motivo>"}}}' | python3 "$SHAREDKIT/ledger-write.py" record docs/roadmap/<slug>/tasks.md --tasks T-NN --attempt N --input -`
    y después `python3 "$SHAREDKIT/ledger-write.py" verdict docs/roadmap/<slug>/tasks.md --tasks T-NN --attempt N --result limpio --runtime claude`. Un hallazgo es `{"grado":"Important","tareas":["T-NN"],"origen":["B"],"estado":"pendiente","gap":"…","evidencia":"fichero:línea"}` con la lente de `origen` en `hallazgos`; con gaps, `--result gaps`. Comprobado en seco: sin `record` → `review_record_missing: verdict limpio exige el registro estructurado…` (exit 1); con `record` → `ok: changed`, tarea `completado` y `- **Cerrada**: 2026-12-08`.
  - **Fix1** (revisión intento 1, filas 1-3; RED `f0a2ede`, GREEN `67dd46d`, 2026-12-08):
    - Fila 1: `reconcile` solo cierra con la decisión `limpia` y la evidencia de las lentes: el registro de la ÚLTIMA revisión de la tarea (más estricto que «fuente `registro`»: un intento posterior solo en prosa no se apoya en un registro anterior) o un puntero archivado verificable (fuente `archivo`). Con prosa no cambia el estado y el recibo avisa `T-NN: no se cierra (review_record_missing): …` con el mismo motivo que `verdict`; una tarea ya `completado` no cambia ni avisa (sonda 5 igual). `roadmap-sync` no mueve tareas: deriva ledger/plan/spec de sus estados; las únicas vías a `completado` son `verdict`, `reconcile` y `state`. Los tests de `reconcile` sobre prosa esperan ahora el aviso; `reabierta_actualiza_cerrada[reconcile]` y `reconcile_writes_closing_date` parten de `review` + `record` + `verdict`.
    - Fila 2 (decisión): `state completado` sigue siendo la corrección manual (un rojo de QA, un ledger legado) y avisa que no sustituye `record` + `verdict` (`adversarial-review` §6); con una revisión ABIERTA de la tarea da `review_open` (exit 1, ledger intacto). Conviene: es la única vía que esquivaba la revisión en curso, y cerrar la revisión primero no quita la corrección manual fuera de ella; los demás estados siguen disponibles. `ledger-write.md` lo documenta en `state`.
    - Fila 3: `verdict` repetido con el mismo marcador sobre tareas ya `completado`/`cancelado` es no-op (exit 0, sin cambios), también sin registro; sobre una tarea abierta aplica `review_record_missing`.
    - Sondas `probe_b.py`: 1 y 2 → `reconcile` exit 0, `changed: false`, `en-revision`; 3 → `completado` con aviso de corrección manual; 4 → `invalid_record` (sin cambio); 5 → `verdict` exit 0 sin cambios y `reconcile` sin cambios (`completado`, `Cerrada` 2026-11-30).
    - `pytest -q agent-kits/shared/test_ledger_write_transitions.py -k "verdict_sin_lentes or reabierta_actualiza_cerrada or verdict_clean_is_all_or_nothing or reconcile or legado_cerrado or state_completado"` → `23 passed, 191 deselected in 30.00s`; `pytest -q -n 2 agent-kits/shared/test_ledger_write_transitions.py tests/test_ledger_lint.py` → `239 passed in 139.82s`.
    - Regresión: `test_ledger_offsets`, `test_ledger_archive`, `test_roadmap_sync`, `test_task_brief`, `test_jira_flow` → `341 passed, 8 skipped`; tokens y runtimes (`test_context_footprint`, `test_source_snapshot`, `test_outbox_red_line…`, `test_usage_meter_runtimes`, `test_model_runtime_projection`, `test_skill_size`) con `test_copias_declaradas`, `test_ledger_single_parser`, `tests/test_ledger_write`, `test_review_cycle_owner`, `test_review_jira_owner`, `test_review_phase_view_prose_contracts` → `215 passed, 3 skipped`. No cambian `ledger-lint.py`, `jira-flow.py` ni la skill: TOKEN-EFFICIENCY igual. `export-interop.py --check` → `84 ficheros al día`; `scope-check … --base b22dcba` → fuera 0; `lint_plugin.py` → 0 errores, 16 avisos.

**Notas**: Grado reajustado: #2 Important (auditoría: Critical), #18 Minor. Es la puerta que más importa de la fase 1: el cierre no puede apoyarse solo en casillas. La regla que antes estaba en `agents/implementer.md:102` vive ahora en `agent-kits/implementer/references/classic-flow.md:25` (plugin-audit-2 T-19).

**Diseño común con T-14 (fix1 de T-14, 2026-12-08; solo diseño, sin implementar):** el registro v1 lleva la `seleccion` de `review-lens-select` (C/D marcadas, motivo y rango del diff) y `validar_registro` ya rechaza una lente marcada declarada `no-aplica`; una marcada `no-ejecutada`/`fallida` deja la tarea `indeterminada`. Por eso «A+B y C/D si las marcó» se reduce, en `verdict limpio`, a exigir en la sección un registro VÁLIDO (nivel superior, alcance = cabecera) que cubra cada tarea con `decision_revision` = `limpia`; sin registro (solo prosa) o con `registro_error`, rechazo con motivo explícito. `verdict` no vuelve a calcular la selección: confía en la que guardó `record`, que es la salida del script.

RED: `agent-kits/shared/test_ledger_write_transitions.py -k "verdict_sin_lentes or reabierta_actualiza_cerrada or verdict_clean_is_all_or_nothing or counts_only_warn or undeclared_task"` falló con 15 AssertionError en 5056a78: `verdict --result limpio` tras «sin veredicto» o con traza solo en prosa cerraba la tarea, `review_indeterminate` no nombraba la lente, reabrir conservaba `Cerrada: 2026-01-01` y el cierre siguiente no la reescribía · 2026-12-08.
RED: `agent-kits/shared/test_ledger_write_transitions.py -k 'reconcile or reabierta_actualiza_cerrada or legado_cerrado or state_completado' (fix1, f0a2ede)` falló con 7 failed por AssertionError: reconcile cerraba con traza en prosa (sondas 1 y 2), state completado con revision abierta daba exit 0 sin remitir a adversarial-review 6, verdict limpio repetido sobre seccion legada cerrada daba review_record_missing · 2026-12-08.

---


## Fase 2 — Alcance y rendimiento de la consola

**Estado**: completado · **Estimado**: 14h · **Real**: — · **Coste est.**: 709.38 € · **Tokens est.**: 1710k

RED: `agent-kits/shared/test_ledger_write_transitions.py::test_state_completado_ve_la_revision_propia_abierta_aunque_otra_seccion_cite_la_tarea` falló por assert en af9af02 · 2026-12-08 (fix2 del orquestador, revisión intento 2, gap 1; GREEN en el commit siguiente: 352 passed).

### T-06 — scope-check: renombrados, rutas con espacios y presupuesto de llaves (hallazgos 7, 14 y 17)

- **Descripción**: `scope-check.py` descarta la ruta de origen de un renombrado (`:306-307`; el diff de `:300` no lleva `--no-renames`): `git mv secret/a.txt allowed/a.txt` con solo `allowed/a.txt` declarado sale «en alcance (2), fuera (0)», también con renombrados ya comiteados. No admite espacios en rutas entre acentos graves (`:344` descarta los tokens con espacio: `docs/User Guide.md` queda fuera de alcance) y expande las llaves del campo `Archivos` sin límite (`:316-323`; 20 grupos de 2 alternativas son 1.048.576 patrones).
- **Changelog**: La puerta de alcance ya no deja pasar renombrados desde fuera del alcance, acepta rutas con espacios y rechaza expansiones de llaves desproporcionadas.
- **Estado**: completado
- **Cerrada**: 2026-12-08
- **Tiempo humano**: est. 7h · real —
- **Tiempo IA (ejec.)**: est. 1.56h · real 0.76h (medido; ventana compartida con otros agentes en paralelo, cota superior: hallazgo 9, T-11)
- **Supervisión**: est. 0.39h (≈25 % IA) · real —
- **Previsión IA**: 800k in / 110k out tok · 4.97 €
- **Dependencias**: T-12
- **Tipo**: backend
- **Archivos**: `agent-kits/shared/scope-check.py` (líneas 300-348, ≈865, 910), `agent-kits/shared/test_scope_check.py`, `agent-kits/shared/test_scope_check_commit_selection.py`, `agent-kits/shared/test_scope_check_commit_selection_deep.py`, `agent-kits/qa/coverage-check.py` (consume los helpers de git, arista E12 de `docs/agents/CONTRACTS.md`), `docs/COMMIT-SELECTION.md`, `docs/agents/planner.md`, `docs/agents/implementer.md`
- **Runtimes**: Script de kit idéntico en los tres runtimes; `coverage-check.py` lo reutiliza, se comprueba que no se rompe la arista E12. No toca agentes ni comandos.
- **Verificación**:
  - `python -m pytest -q agent-kits/shared/test_scope_check.py -k "renombrado_origen or ruta_con_espacios or presupuesto_llaves"` → `passed` (rojo antes de cada arreglo)
  - `python -m pytest -q -n 3 agent-kits/shared/test_scope_check.py agent-kits/shared/test_scope_check_commit_selection.py agent-kits/shared/test_scope_check_commit_selection_deep.py` → sin regresiones
  - `python -m pytest -q tests/test_coverage_check.py` → sin regresiones de la arista con `coverage-check.py`

**Criterios de aceptación**

- [x] `git diff` y `git status` se invocan con `--no-renames` (o se clasifican ambos extremos), incluidos los renombrados comiteados; un movimiento desde una ruta no declarada sale como fuera de alcance. (`ficheros_cambiados`: los dos con `--no-renames`, que manda sobre `diff.renames`/`status.renames=copies`; un registro R residual cuenta su origen; 4 tests `renombrado_origen`)
- [x] Una ruta con espacios entre acentos graves en `Archivos` se declara y compara exacta con el nombre que devuelve Git. (`_es_ruta`, lista blanca: con `/` —en la raíz, `./`—, sin tramos con espacio al borde ni palabras `-x`; `docs/User  Guide.md` con dos espacios no casa; `git grep`, `pip install …` y `docs/ -k foo` siguen sin ser rutas)
- [x] Una entrada cuyo producto de llaves supera 1024 patrones termina con exit 2 y nombra la entrada que lo superó; antes de expandir se calcula el tamaño. (`tamano_llaves`, lineal y con la semántica de la expansión, también anidada; 1024 justos pasan; 11 grupos → exit 2 con «2048», la entrada y T-02; 20 grupos → exit 2 en < 1 s)
- [x] El JSON de 15 claves de `scope-check` (contrato E6) no cambia. (`main` no toca el `json.dumps`; los tests de claves del JSON siguen en verde y `patrones_del_ledger` da los mismos patrones que `HEAD` en los 70 ledgers reales de `docs/roadmap/`)

**Subtareas**

- [x] RED: renombrado cuyo origen está fuera de alcance (sin comitear y comiteado)
- [x] RED: `docs/User Guide.md` declarado
- [x] RED: 20 grupos de 2 alternativas
- [x] `--no-renames` y clasificación de ambos extremos
- [x] Parser de rutas con espacios
- [x] Presupuesto de expansión y mensaje

- **Evidencia** (GREEN `98e6bb9`, 2026-12-08, salida real de la `Verificación`):
  - `python -m pytest -q agent-kits/shared/test_scope_check.py -k "renombrado_origen or ruta_con_espacios or presupuesto_llaves"` → `10 passed, 34 deselected in 19.88s` (RED en `1ba5c70`: 9 failed por assert)
  - `python -m pytest -q -n 2 agent-kits/shared/test_scope_check.py agent-kits/shared/test_scope_check_commit_selection.py agent-kits/shared/test_scope_check_commit_selection_deep.py` → `70 passed, 2 skipped, 27 subtests passed in 92.94s` (`-n 2` y no `-n 3`: tope de memoria de la máquina)
  - `python -m pytest -q tests/test_coverage_check.py tests/test_ledger_single_parser.py tests/test_scope_check_reads_quoted_git_paths.py` → verde (36 passed junto con `test_copias_declaradas`, cuyo único rojo, `[secciones_revision]`, viene de los cambios sin comitear de T-14 en `ledger-lint.py`/`jira-flow.py`, no de T-06)
  - Corpus: `patrones_del_ledger` nuevo frente al de `HEAD` sobre los 70 `docs/roadmap/**/tasks.md` → 0 diferencias. Docs: `test_gate_de_cobertura…`, `test_lite_profile`, `test_roadmap_la_prosa…`, `test_docs_alignment…`, `test_red_evidence…` → `86 passed`.
  - `scope-check.py … --base b22dcba` → los ficheros de T-06 en alcance; fuera solo `agent-kits/shared/ledger-archive.py` y `test_ledger_archive.py` (fix1 de T-14 en curso, `aabf68a` y sin comitear). `lint_plugin.py` → 0 errores, 16 avisos (sin nuevos). No toca `agents/`, `commands/`, `skills/` ni `hooks/`: sin interop ni puertas de tokens.

**Notas**: Grados reajustados: #7 Important (CONFIRMADO+, afecta también a renombrados comiteados), #14 y #17 Minor. Es una puerta de alcance: diseñar por lista blanca desde el primer Important y presupuestar ~3 rondas (lección de `plugin-audit-2` T-06 en `CALIBRATION.md`). La verificación de la arista E12 usa `tests/test_coverage_check.py`, que es el test de `coverage-check.py` (antes se citaba `tests/test_qa_gate.py`).


RED: `agent-kits/shared/test_scope_check.py -k 'renombrado_origen or ruta_con_espacios or presupuesto_llaves' (1ba5c70)` falló con 9 failed por AssertionError: origen del renombrado ausente de fuera_de_alcance (sin comitear y comiteado), 'docs/User Guide.md' no declarado, 11 grupos de llaves dan exit 0, 20 grupos superan 20 s, tamano_llaves inexistente · 2026-12-08.

### T-08 — Consola: no releer ni reproyectar el ledger en cada sondeo (hallazgo 15)

- **Descripción**: La vista de detalle de la consola sondea cada 2 s (`control-center.js:327-331`, `console-plans.js:121`) y cada respuesta de `plan`/`task` llama a `DATA.plan`/`DATA.tarea` sin caché (`console_service.py:42-50`), así que vuelve a leer y proyectar el ledger completo (167-296 ms; 8-15 % de un núcleo por pestaña, con 200 KiB). Hay que cachear plan y tarea por firma del ledger, tomando como modelo la caché por firma de `panel_data.py:1790-1806` (`firma_ledger` en `:459`, `_vista` en `:441`), y responder a los sondeos sin cambios con una validación barata.
- **Changelog**: La consola deja de releer el ledger entero en cada sondeo y consume mucha menos CPU con varias pestañas abiertas.
- **Estado**: completado
- **Cerrada**: 2026-12-08
- **Tiempo humano**: est. 7h · real —
- **Tiempo IA (ejec.)**: est. 1.37h · real 0.53h (medido: 75k tok de salida, 207k de caché creada, 5,77 €, clave `2026-11-24-auditoria-astra/T-08`; ventana compartida con otros agentes en paralelo, cota superior: hallazgo 9, T-11)
- **Supervisión**: est. 0.34h (≈25 % IA) · real —
- **Previsión IA**: 700k in / 100k out tok · 4.42 €
- **Dependencias**: T-12
- **Tipo**: backend
- **Archivos**: `skills/plugin-panel/scripts/console_service.py` (líneas 42-50), `skills/plugin-panel/scripts/panel_data.py` (líneas 441, 459, 1790-1806), `skills/plugin-panel/assets/control-center.js` (líneas 327-331), `skills/plugin-panel/assets/console-plans.js` (línea 121), `tests/test_panel_console_perf.py`, `tests/test_console_service.py`, `tests/test_panel_large_roadmaps.py`, `tests/console-live.test.mjs`, `docs/PLUGIN-PANEL.md`, `docs/en/PLUGIN-PANEL.md` (espejo EN del párrafo de la caché, regla bilingüe)
- **Runtimes**: La consola es común y local; el origen de datos son ledgers y sesiones de los tres runtimes. El cambio no toca la lectura por runtime. Si cambia el `SKILL.md` de `plugin-panel`, puertas de tokens.
- **Verificación**:
  - `python -m pytest -q tests/test_panel_console_perf.py -k "cache_por_firma or sondeo_sin_cambios"` → `passed` (rojo antes: dos sondeos seguidos leen y proyectan dos veces)
  - `python -m pytest -q tests/test_console_service.py tests/test_panel_large_roadmaps.py tests/test_panel_plan_ui.py` → sin regresiones
  - `node --test tests/console-live.test.mjs` → verde

**Criterios de aceptación**

- [x] Con el ledger sin cambios, un segundo sondeo no vuelve a leer ni proyectar (contador de lecturas = 1) y responde con una validación por firma. (`Service.cached_ledger`: la firma de `firma_ledger` —mtime, tamaño y hash del contenido— se calcula en cada sondeo y, si coincide, se sirve la respuesta guardada; `_vista` = 1 en dos sondeos de plan y en dos de tarea; 5 sondeos de un plan de 250 KB → 1 proyección)
- [x] Un cambio del ledger invalida la caché y el sondeo siguiente devuelve el contenido nuevo (sin datos obsoletos). (la firma se toma ANTES de proyectar: un cambio durante la proyección deja otra firma para el siguiente sondeo; test con escritura atómica `os.replace`, mismo tamaño y mtime restaurado → plan y tarea nuevos; sin firma —`()` o excepción— no se guarda nada)
- [x] La caché está acotada (entradas y bytes) y no incluye rutas absolutas ni contenido sin redactar. (`LedgerCache`: LRU de 128 respuestas y 4 MiB, una respuesta mayor que el tope no se guarda, caducidad de 60 s como `CACHE_MAX_AGE`; guarda solo el valor ya pasado por `public()`; test con un token `ghp_` y la ruta del proyecto en el título: ninguno aparece en la caché)
- [x] Hay una medición reproducible antes/después con el ledger grande de prueba (`test_panel_large_roadmaps.py`); no se afirman cifras sin medirlas. (mismo banco sobre `ledger_text(padding=520)` de ese test, 250.522 bytes, y sobre una copia del ledger de `plugin-audit-2`, 252.505 bytes; cifras en la Evidencia)

**Subtareas**

- [x] RED: contador de lecturas y proyecciones por sondeo
- [x] Caché por `firma_ledger` en `console_service.py`, siguiendo `panel_data.py:1790-1806`
- [x] Validación barata de sondeo sin cambios en el cliente y el servicio
- [x] Medición antes/después

- **Evidencia** (GREEN `b236a51`, 2026-12-08, salida real de la `Verificación`):
  - `python -m pytest -q tests/test_panel_console_perf.py -k "cache_por_firma or sondeo_sin_cambios"` → `4 passed, 11 deselected in 4.57s` (RED en `73a21b4`: 2 failed por assert, `assert 2 == 1` proyecciones y caché ausente)
  - `python -m pytest -q tests/test_console_service.py tests/test_panel_large_roadmaps.py tests/test_panel_plan_ui.py` → `147 passed in 130.78s`; con `test_panel_console_perf.py`, `test_panel_data.py` y `test_panel_server.py` (`-n 2`) → `323 passed, 2 skipped`
  - `node --test tests/console-live.test.mjs` → `tests 9 · pass 9 · fail 0` (termina en Windows). No se toca JS: el cliente ya no repinta un sondeo igual (`detailSignature`, `console-plans.js:121`); el ahorro está en el servidor.
  - Medición (banco en proceso, 20 sondeos por caso, `Service.plan`/`Service.task` con `time.perf_counter` y `time.process_time`, código de `73a21b4` frente a `b236a51`):
    - `ledger_text(padding=520)`, 250.522 bytes: plan mediana 238,1 → 16,2 ms (CPU 214,1 → 15,6 ms por sondeo, 10,7 % → 0,78 % de un núcleo a un sondeo cada 2 s); tarea 260,3 → 14,8 ms (12,8 % → 0,70 %).
    - Copia del ledger de `plugin-audit-2`, 252.505 bytes: plan 214,2 → 17,9 ms (11,0 % → 0,98 %); tarea 267,2 → 18,8 ms (13,2 % → 0,90 %). Primer sondeo tras un cambio: 196-258 ms con el contenido nuevo.
    - Lo que queda por sondeo es la firma: listar `docs/roadmap`, la lectura protegida de `local-read.py` (`lstat` de los ancestores) y el sha256 del fichero. `firma_ledger` carga ahora `local-read.py` una vez en vez de dos.
  - Otros: `test_console_encoding.py`, `test_console_routes_a_long_plan_name_to_its_directory.py`, `test_control_center_http.py`, `test_docs_alignment_with_code_and_shipped_paths.py` y `test_plugin_panel_transitions.py` → `727 passed, 3 failed`. Ninguno es de T-08: 2 son de `qa-gate.py` (T-01: la salida del modo declarado en `MODOS` ya no lleva bytes no ASCII) y 1 es de `test_scope_check.py:777` (T-06: subproceso en modo texto sin `encoding=`).
  - `scope-check.py … --base b22dcba` → exit 0, 0 fuera de alcance. `export-interop.py --check` → `84 ficheros al día`. `lint_plugin.py` → 0 errores y 16 avisos, sin avisos nuevos. No cambia ningún `SKILL.md`, así que no aplican las puertas de tokens.

**Notas**: Grado reajustado: Important. Único hallazgo de rendimiento vivo (#16 descartado; su residuo lo corrigió `plugin-audit-2` T-40). La caché de `serve_panel.py:876` que citaba el plan ya no existe (plugin-audit-2 T-29): el modelo vigente es `panel_data.py:1790-1806`.


RED: `tests/test_panel_console_perf.py -k "cache_por_firma or sondeo_sin_cambios"` (73a21b4) falló con 2 failed por AssertionError: dos sondeos seguidos de plan proyectan dos veces (`assert 2 == 1`) y la consola no tiene caché de plan/tarea (`assert None is not None`) · 2026-12-08.

---

## Fase 3 — Pérdida de datos y privacidad

**Estado**: completado · **Estimado**: 14h · **Real**: — · **Coste est.**: 710.86 € · **Tokens est.**: 1950k

RED: `tests/test_panel_console_perf.py -k "error_transitorio or cambio_mientras"` falló con 2 AssertionError en b4fd4e3 · 2026-12-08 (fix1 del orquestador, revisión intento 1, gaps B-1 y B-2; GREEN `97d3c4e`: suites de consola y panel, 166 passed).

### T-03 — Instalador: escritura atómica sin pérdida de datos y desinstalación de OpenCode (hallazgos 3, 10, 11 y 12)

- **Descripción**: `escribirAtomico` de `install/install.mjs` cae a escritura directa no atómica si fallan los reemplazos en Windows (`:261-268`; puede truncar `settings.json`) y avisa después de escribir; crea el temporal con `writeFileSync` sin `0600` (`:237`) y aplica el modo original con `chmod` tras el rename, con el fallo silenciado (`:244`, `:264`). El `merge` (`:2099-2122`) no revalida que la configuración no cambió entre leer y publicar (puede restaurar contenido anterior a la edición del usuario). Además `uninstall` de OpenCode (`install/providers.mjs:548-572`, que usa `merge`) deja en `plugins` la ruta del adaptador retirado y `notaDesinstalar` solo avisa.
- **Changelog**: El instalador ya no puede dejar una configuración truncada, pisar una edición concurrente ni ampliar permisos, y al desinstalar OpenCode retira su propia entrada.
- **Estado**: completado
- **Cerrada**: 2026-12-08
- **Tiempo humano**: est. 10h · real —
- **Tiempo IA (ejec.)**: est. 2.16h · real 1.18h (medido: 154k tok de salida, 473k de caché creada, 11,08 €, clave `2026-11-24-auditoria-astra/T-03`; la ventana leyó 5 transcripts de subagente y puede incluir parte del implementer de T-02, que corría en paralelo: defecto de atribución de T-11) + fix1 1.26h (medido: 112k tok de salida, 557k de caché creada, 9,47 €, clave `2026-11-24-auditoria-astra/T-03-fix1`, 30 min de reloj; la ventana leyó 4 transcripts de subagente y puede incluir parte del implementer de T-13, en paralelo)
- **Supervisión**: est. 0.54h (≈25 % IA) · real —
- **Previsión IA**: 1100k in / 160k out tok · 6.99 €
- **Dependencias**: T-12
- **Tipo**: devops
- **Archivos**: `install/install.mjs` (líneas 220-268, 2099-2122, ≈2292), `install/providers.mjs` (líneas 548-572), `tests/installer.test.mjs` (línea 1014), `tests/codex-native-install.test.mjs`, `docs/INSTALL.md`, `docs/en/INSTALL.md`, `docs/INTEROP.md`, `docs/en/INTEROP.md`
- **Runtimes**: El instalador es multi-proveedor: Claude Code, Codex y OpenCode pasan por `escribirAtomico`; la entrada del adaptador (#12) es solo de OpenCode y se prueba además con Codex y Claude para confirmar que no se tocan. No cambia `agents/`/`commands/`/`skills/`/`hooks/`, pero se corren las puertas de runtimes (incluye `installer.test.mjs`).
- **Verificación**:
  - `node --test --test-name-pattern="escrituraDirecta|conflicto de edicion|temporal 0600|desinstala plugins" tests/installer.test.mjs` → pasan (rojo antes de cada arreglo)
  - `node --test tests/installer.test.mjs tests/codex-native-install.test.mjs` → verde
  - en Linux (`python:3.11-slim` con Node) y `umask 022`: `node --test --test-name-pattern="temporal 0600" tests/installer.test.mjs` → pasa (el caso se salta en win32 con motivo explícito)
  - puertas de runtimes (cabecera) → verde

**Criterios de aceptación**

- [x] Si fallan los reemplazos atómicos NO se escribe in situ sobre la configuración del usuario: se conserva el original, se crea un `.bak` o se informa del bloqueo con opción de reintentar, y el aviso se emite antes de cualquier escritura.
- [x] Antes de publicar una fusión se revalida la identidad de la versión leída (tamaño/mtime/hash); si cambió, se repite la fusión o se devuelve conflicto sin pisar la edición.
- [x] El temporal nace `0600` (`openSync` con `wx` + `fchmod`) y se comprueba antes del rename; un fallo de `chmod` avisa, no se silencia.
- [x] El instalador registra como `json-set` con `scopedEntries` la entrada exacta que añade a `plugins` de OpenCode; `uninstall` la retira si sigue intacta y conserva las demás entradas del usuario; se actualiza el test de `installer.test.mjs:1014`, que hoy espera que la entrada quede colgando.
- [x] `docs/INSTALL.md` y su espejo EN describen el comportamiento ante bloqueo y la desinstalación.

**Subtareas**

- [x] RED: escritura directa tras los fallos de reemplazo (#3) y aviso ordenado
- [x] RED: edición concurrente entre lectura y publicación (#10)
- [x] RED: temporal con `umask 022` sobre un fichero `0600` (#11, POSIX)
- [x] RED: `uninstall` deja la ruta en `plugins` (#12)
- [x] Implementar `escribirAtomico` seguro y guardia de identidad
- [x] Registro `scopedEntries` y retirada en `providers.mjs`
- [x] Docs ES/EN

- **Evidencia** (RED `38c53f7`, GREEN `7a41c04`, 2026-12-08, salida real de la `Verificación`):
  - `node --test --test-name-pattern="escrituraDirecta|conflicto de edicion|temporal 0600|desinstala plugins" tests/installer.test.mjs` (win32) → `tests 10 · pass 9 · fail 0 · skipped 1` (exit 0; el caso POSIX `temporal 0600` se salta con motivo). Con `|OpenCode` → `tests 22 · pass 21 · fail 0 · skipped 1`.
  - Linux (`node:22-bookworm-slim`, `umask 022`, `git archive` de `7a41c04` con CRLF normalizado), mismo filtro → `# pass 10 · # fail 0 · # skipped 0` (el `temporal 0600` corre y pasa); sobre `38c53f7` → `# pass 1 · # fail 9` (el único verde es el del destino abierto, que en POSIX no bloquea).
  - `node --test tests/codex-native-install.test.mjs` → `tests 11 · pass 11 · fail 0`. `tests/installer.test.mjs` completo no termina en Windows: lo corre el orquestador en Linux. En Windows, por filtros: fusión/merge/json-set/manifiesto/permisos/rename/OpenCode → `tests 46 · pass 44 · fail 0 · skipped 2`; Claude/Codex/TOML/registro/settings/BOM/JSON/uninstall/actualiz → `tests 58 · pass 55 · fail 0 · skipped 3`.
  - Puertas de runtimes: `python scripts/export-interop.py --check` → `84 ficheros al día`; `pytest -q -n 2 tests/test_export_interop.py tests/test_plugin_root_resolution.py tests/test_native_role_context.py tests/test_native_guardrail_dispatch.py tests/test_native_prefilter_parity.py` → `155 passed`; `node --test tests/opencode-plugin.test.mjs tests/hook-runtime.test.mjs` → `tests 63 · pass 63 · fail 0`; `pytest -q tests/test_npm_payload.py tests/test_implementer_core.py tests/test_red_line_replay_and_doc_notes.py` → `18 passed`.
  - Decisiones: sin reemplazo atómico el paso falla con un error que nombra el fichero y dice «no lo he tocado» (sin `.bak`: el original no se modifica); 5 intentos de `rename` (50-400 ms) con el guard antes de cada uno. La identidad es la huella sha256 de los bytes leídos: `merge` repite la fusión hasta 3 veces y luego da `ECONFLICTO`; `json-set`, `toml-set` y `uninstall` no repiten (conflicto, o aviso en `uninstall`). Un fichero nuevo recibe `0666 & ~umask`, como antes. `notaDesinstalar` de OpenCode solo avisa si la entrada exacta sigue en `plugins` (manifiesto anterior a T-03 o conflicto). Clave de OpenCode (fix1, fila 4): el esquema oficial (https://opencode.ai/config.json) declara `plugins` («Ordered plugin enablement directives and external package declarations», lista de cadenas o entradas) y marca `plugin` con `"deprecated": true`; la guía https://opencode.ai/docs/plugins/ configura los plugins locales con `"plugins": ["./plugins/local", …]` y resuelve las rutas relativas desde el fichero de configuración. Se conserva `plugins`.
- **Evidencia fix1** (revisión intento 1, filas 1-4; RED `67e6c03`, 2026-12-08, win32, HOME sintético):
  - RED: `node --test --test-name-pattern="anterior a T-03|uninstall conserva en el manifiesto|solo lectura se diagnostica" tests/installer.test.mjs` → `tests 3 · pass 0 · fail 3` (los tres por AssertionError).
  - Verificación declarada tras el GREEN: `node --test --test-name-pattern="escrituraDirecta|conflicto de edicion|temporal 0600|desinstala plugins" tests/installer.test.mjs` → `tests 13 · pass 12 · fail 0 · skipped 1` (exit 0; el skip es el `temporal 0600` POSIX). Filtro fusión/merge/json-set/manifiesto/permisos/rename/OpenCode/status/estado → `tests 39 · pass 38 · fail 0 · skipped 1`; Claude/Codex/TOML/registro/settings/BOM/JSON/uninstall/actualiz → `tests 52 · pass 51 · fail 0 · skipped 1`; `node --test tests/codex-native-install.test.mjs` → `tests 11 · pass 11 · fail 0`; `--test-name-pattern "leerJsonEstricto"` → `pass 1 · fail 0`. La suite completa no termina en Windows: la pasa el orquestador en Linux.
  - Sonda del revisor (`probe1.mjs`): el original de solo lectura falla en 17 ms (antes 847 ms) con «es de solo lectura (atributo «Solo lectura» de Windows)», contenido intacto y sin temporales.
  - Decisiones fix1: (fila 1) la lista se infiere creada por el instalador solo si hay un manifiesto previo de este proveedor SIN apunte `scopedEntries` para la clave (instalador anterior a T-03, cuyo `merge` no apuntaba) Y la lista es exactamente `[entrada]`; cualquier otra entrada la hace del usuario y se conserva. Sin manifiesto previo no se infiere nada. (fila 2) los apuntes que un conflicto deja sin deshacer (`json-set` y `toml-set`) se recogen y el manifiesto se reescribe firmado solo con ellos, `files: []` y `estado: desinstalacion-pendiente` (`status` lo muestra); se borra cuando un reintento lo deshace todo; si ni eso se puede escribir, se conserva el original. Un JSON ilegible sigue en «quita a mano» (no es un conflicto). (fila 3) en win32, un EPERM/EACCES con el destino sin bits de escritura es el atributo de solo lectura: falla al primer intento, sin reintentos, con remedio `attrib -R` y el original intacto; en POSIX el rename no depende del modo del fichero y no se diagnostica así. (regresión Linux del orquestador) `leerJsonEstricto` devuelve `huella` (sha256 de los bytes, `null` si no existe) porque `json-set`, `merge` y `uninstall` la pasan a `escribirJson` para revalidar: es contrato, así que se actualizan las dos expectativas de `installer.test.mjs` que comparaban la forma exacta; no hay más comparaciones por forma de `leerJson*`/`leerTexto` en las suites.

**Notas**: Grados reajustados: #3 Important, #10-#12 Minor. Agrupa los cuatro por vivir en `escribirAtomico` y el manifiesto de desinstalación. Escribe en la configuración de runtimes ajenos: presupuestar 3 rondas de revisión y citar la doc del tercero antes de cerrar decisiones (lección de `installer-registro-real` en `CALIBRATION.md`). Si el revisor lo pide, #12 se separa.


RED: `tests/installer.test.mjs --test-name-pattern="escrituraDirecta|conflicto de edicion|temporal 0600|desinstala plugins"` falló con AssertionError en 38c53f7: 9 failed en win32 (1 skip POSIX con motivo) y 9 failed en Linux node:22 con umask 022 (el temporal 0600 incluido): rename bloqueado escribe in situ y avisa despues, un ENOSPC no detiene la escritura, falta la fusion que revalida la identidad, el chmod fallido no avisa, uninstall deja la entrada del adaptador en plugins · 2026-12-08.

RED: `tests/installer.test.mjs --test-name-pattern="anterior a T-03|uninstall conserva en el manifiesto|solo lectura se diagnostica"` falló con AssertionError en 67e6c03 (fix1): 3 failed en win32: tras actualizar desde un instalador anterior queda `plugins: []`, un conflicto en uninstall borra el manifiesto que el reintento necesita y el solo lectura se achaca a otro proceso · 2026-12-08.

### T-13 — Journal: el texto de los turnos no se persiste; solo la extracción mínima (hallazgo 4, decisión 2026-11-24)

- **Descripción**: `journal-prompt.py:279` guarda por defecto el texto de cada turno (redactado solo de secretos, `rec = {..., "prompt": texto}`) en `.claude/session-prompts-<sesión>.log`, y `journal.py:1605-1606` copia el primer turno o el primer prompt (`primer_prompt`, `:1487`) al resumen. Eso contradice `docs/CONSTITUTION.md:34` («nunca se guardan … conversaciones crudas») aunque luego se borre. **Decisión (2026-11-24): el usuario la delegó en gpt-6.2-astra («lo que considere Astra»), que eligió una variante de la opción B: extraer en memoria en cada `UserPromptSubmit` y persistir solo decisiones y pendientes (redactados y acotados), el contador y la marca de actividad; nunca el texto crudo.** No se borra el log en `SessionEnd` porque `SessionEnd` solo encola y `replay`/`recover` (`journal.py:1045`) lo necesitan para las sesiones huérfanas. La identidad de sesión la sirve `hooks/run-hook.mjs` (`:27`, `:175`, `:422`) y el hook está registrado en `hooks/hooks.json:94`. Los pendientes `session-prompts-pendiente-*.json` de plugin-audit-2 T-39 solo llevan el recuento de turnos (`journal.py:1631`), pero entran en las pruebas.
- **Changelog**: El plugin ya no guarda el texto de los turnos: solo las decisiones y los pendientes extraídos para el journal.
- **Estado**: completado
- **Cerrada**: 2026-12-08
- **Tiempo humano**: est. 4h · real —
- **Tiempo IA (ejec.)**: est. 1.18h · real 3.03h (medido: 205k tok de salida, 1408k de caché creada, 21,41 €, clave `2026-11-24-auditoria-astra/T-13`; la ventana leyó 8 transcripts, 7 de subagente, y puede incluir la revisión de T-03 que corría en paralelo) + fix1 1.77h (medido: 100k tok de salida, 841k de caché creada, 8,57 €, clave `2026-11-24-auditoria-astra/T-13-fix1`, 20 min de reloj; 7 transcripts, 6 de subagente: puede incluir el implementer paralelo de T-05)
- **Supervisión**: est. 0.29h (≈25 % IA) · real —
- **Previsión IA**: 600k in / 90k out tok · 3.86 €
- **Dependencias**: T-12
- **Tipo**: hooks
- **Archivos**: `agent-kits/shared/journal-prompt.py` (línea 279), `agent-kits/shared/journal.py` (líneas 1045, 1487, 1605-1606, 1631, 2243), `agent-kits/shared/test_journal.py`, `agent-kits/shared/test_journal_*.py`, `tests/test_journal_initiative_at_capture.py`, `hooks/run-hook.mjs` (solo si cambia la llamada a la captura), `hooks/hooks.json` (línea 94, ídem), `CLAUDE.md` (párrafo de memoria técnica), `docs/observability.md`, `docs/en/observability.md`, `interop/**` (regenerado si cambian hooks), `tests/test_hook_processes.py`, `tests/test_hooks_shell.py`, `tests/test_journal_capture_refuses_shared_paths_and_keeps_every_capture.py`, `scripts/bench-hooks.py`, `tests/test_bench_hooks.py`, `agent-kits/shared/README.md`, `docs/FLOWS.md`, `docs/en/FLOWS.md`, `docs/INSTALL.md`, `docs/en/INSTALL.md` (añadidos al implementar, 2026-12-08: las pruebas de los hooks y el banco leían la clave `prompt` del log, y esa doc describía el texto del turno en disco)
- **Runtimes**: La captura y el cierre corren como hooks en Claude Code, Codex y el adaptador de OpenCode: probar los tres con salida 0 y regenerar `interop/` si cambia algo de `hooks/`.
- **Verificación**:
  - `python -m pytest -q agent-kits/shared/test_journal.py agent-kits/shared/test_journal_selection.py -k "sin_texto_crudo or recover or replay or private or captura or pendiente"` → `passed` (rojo antes: el log guarda el turno literal)
  - prueba de punta a punta: cierre normal, corte sin `SessionEnd` + `recover`, reanudación de una sesión huérfana, fallo de escritura y reintento → journal correcto y ningún fichero con texto crudo del usuario
  - puertas de runtimes (cabecera) → verde

**Criterios de aceptación**

- [x] La decisión consta en el changelog del plan (2026-11-24, delegada en astra).
- [x] En cada turno, respetando `<private>` y `sesion.captura: false`, se extraen decisiones y pendientes en memoria y se guardan atómicamente solo esos campos (redactados y acotados), el contador y la marca de actividad; ningún fichero contiene el texto crudo del turno.
- [x] `replay`, `recover` y el resumen IA opt-in (`resumen_ia`, `journal.py:2243`) consumen ese estado; la copia del primer turno o del transcript (`journal.py:1605-1606`) se sustituye por un resumen basado en la iniciativa y los datos extraídos.
- [x] El estado se retira tras confirmar la escritura del journal; una sesión huérfana reanudada integra los turnos posteriores sin perder ni duplicar; los logs heredados se convierten y se borran solo tras confirmar la conversión; los pendientes `session-prompts-pendiente-*.json` siguen sin texto crudo (test).
- [x] Probado: cierre normal, corte sin `SessionEnd`, reanudación, fallo de escritura y reintento, ambos opt-outs, ausencia de texto crudo y salida 0 en los tres runtimes; `CLAUDE.md` y `observability` ES/EN actualizados y la revisión de ADR-010 propuesta con `knowledge-curation.py propose` (no se edita la memoria a mano).

**Subtareas**

- [x] RED: tests de ausencia de texto crudo, recover, reanudación y pendientes de T-39
- [x] Captura mínima en `journal-prompt.py`
- [x] `replay`/`recover`/resumen sobre el estado mínimo; migración de logs heredados
- [x] Docs ES/EN y `CLAUDE.md`; propuesta de revisión de ADR-010; interop si aplica

- **Evidencia** (RED `61fc820`, GREEN `59fd287`, 2026-12-08, win32, HOME y proyectos sintéticos en `tmp_path`; ninguna transcripción ni log real):
  - Verificación declarada: `python -m pytest -q agent-kits/shared/test_journal.py agent-kits/shared/test_journal_selection.py -k "sin_texto_crudo or recover or replay or private or captura or pendiente"` → `117 passed, 5 skipped, 201 deselected` (exit 0).
  - Punta a punta (12 tests nuevos en `test_journal.py`, un centinela que solo aparece en el texto de los turnos y `_ficheros_con` recorre TODO `tmp_path`): cierre normal (`replay_retira_el_estado`), corte sin `SessionEnd` + `recover` y reanudación de la huérfana (`recover_huerfana_reanudada`: 2 turnos → 3, misma entrada), fallo de escritura y reintento (`replay_fallo_de_escritura`: el estado sigue y el reintento da 3 turnos), corte entre la entrada y la retirada (`corte_entre_journal_y_retirada`: `captura_hasta` evita duplicar), logs heredados (`convierte_logs_heredados`, `lineas_heredadas_tras_registros_nuevos`, `se_conserva_si_la_conversion_falla`), pendientes de T-39 (`pendiente_t39_sin_texto_crudo`), `<private>` y ambos opt-outs (`private_y_opt_outs`), resumen e IA (`resumen_sin_texto_crudo`, `resumen_ia_sin_texto_crudo`) → `12 passed`; en todos, ningún fichero contiene el texto crudo.
  - Regresión: `pytest -q -n 2 agent-kits/shared/test_journal*.py tests/test_journal*.py tests/test_hook_processes.py tests/test_bench_hooks.py tests/test_hooks_shell.py tests/test_memory_local_recovery.py agent-kits/shared/test_doctor.py tests/test_hook_network_egress.py agent-kits/shared/test_redact.py agent-kits/shared/test_context_footprint.py agent-kits/shared/test_source_snapshot.py` → `1033 passed, 13 skipped` (exit 0). Corrección (fix1, fila 3): `test_redact.py` sí tiene tests `serie` (`:57`, `:629`); el resto de esos ficheros, no.
  - Runtimes (no cambia `hooks/`; captura y cierre por el lanzador real): `node --test tests/hook-runtime.test.mjs tests/opencode-plugin.test.mjs tests/session-end-budget.test.mjs tests/opencode-realpath-indeterminate.test.mjs tests/opencode-realpath-no-fail-open.test.mjs` → `tests 74 · pass 74 · fail 0` (incluye los presupuestos del lanzador y «a capture cut by the budget keeps the prompt log and journal recover materializes it»); `tests/test_hook_processes.py` y `tests/test_hooks_shell.py` lanzan `user-prompt-capture.sh` y `session-journal.sh` por `run-hook.mjs` con salida 0. `python scripts/export-interop.py --check` → `84 ficheros al día`; `python scripts/lint_plugin.py` → `0 errores · 16 avisos` (los de antes).
  - ADR-010: revisión propuesta con `knowledge-curation.py propose --producer implementer --origin agent` → `docs/knowledge/candidates/pending/2026-12-08-adr-010-journal-sin-texto-de-turnos.md`, sha256 `d722a19f51600e43dd0aa38baf49f4de4f5d35b84281820b991f1954d5471051` (pendiente de `knowledge-curator`; la memoria no se editó a mano).
  - Decisiones de implementación: (1) registro por turno `{ts, id, decisiones, pendientes[, transcript]}` (`CLAVES_REGISTRO`); el contador es el número de registros y `ts`/mtime la marca de actividad; la extracción (`DECISION_RE`, `PENDIENTE_RE`, `_acotar`) pasa a `journal-prompt.py` como fuente única y `journal.py` la reexporta. (2) La entrada guarda `captura_hasta` (id del último registro integrado); `draft` suma solo lo posterior a ese id y la retirada, bajo el cerrojo de la captura y con `JIO.update` (reemplazo atómico que reintenta ante un `capture` concurrente), quita hasta ese id y conserva lo llegado después; un fallo de la retirada no deshace la entrada. (3) Las líneas heredadas (`prompt`) reciben un id aleatorio que la conversión escribe en el log (sustituido en fix1: el id determinista sha256 de la línea permitía recuperar el turno); `recover` mira el log entero (otro runtime con un plugin anterior puede seguir añadiendo líneas con texto) y conserva el mtime. (4) `primer_prompt` se retira: `draft` acepta `transcript` por compatibilidad y no lo lee. (5) Al reescribir una entrada ya resumida por la IA, la base que se conserva son sus listas (las de la IA), porque el estado ya se retiró.
  - **Fix1** (revisión intento 1, filas 1-3; RED `28f287a`, GREEN `e5f4298`, 2026-12-08, win32, HOME sintético):
    - Fila 1 (CWE-759), **opción A**: el id de una línea heredada es aleatorio (`os.urandom`, como un turno nuevo) y `capturas` convierte el log en disco ANTES de leerlo; si quedan líneas heredadas sin convertir, lanza `OSError` y no se escribe la entrada (`replay` reencola, `recover` avisa sin texto) en vez de consumir un id que solo existe en memoria. Se descarta la B (HMAC con clave local): añade un secreto por instalación que gestionar y su pérdida o regeneración cambiaría los ids entre la lectura y la retirada; un id aleatorio no lleva información. `id_de_linea` desaparece. Datos versionados revisados: `captura_hasta` e ids (aleatorios), `turnos` (recuento), `log_hasta` (mtime), `decisiones`/`pendientes` (citas redactadas, por diseño); `event_id` y `sequence` derivan del contenido del log pero solo viven en la cola local y en los pendientes de T-39 (no versionados), y tras la conversión el log ya no lleva texto. Sonda `probe_hash.py` (adaptada a la fórmula antigua, porque `id_de_linea` ya no existe) → `captura_hasta = ea0686531ea537ce` · `no recuperado 518400` (los 86.400 s del día × 6 candidatos).
    - Fila 2 (CWE-359): con `journal: false` o `{"activo": false}` nadie consume el estado: `capture` (en cada turno), `recover` y `replay --con-recover` borran los logs de captura, heredados incluidos (`_purgar_logs(todos=True)`); con `captura: false`, `capture` aplica la retención de 30 días y `recover` sigue convirtiendo. Sonda `probe_optout.py` → `log retirado` en las tres configuraciones. Docs ES/EN (`INSTALL`, `observability`) dicen ahora lo que ocurre.
    - Tests nuevos (`heredada_id_aleatorio_persistido`, `heredada_sin_convertir_no_se_consume`, `journal_apagado_retira_los_logs` × 2 configuraciones × capture/recover/replay, `desactivada_purga_los_logs_caducados`) → RED 9 failed por assert (1 passed), GREEN `10 passed`.
    - Verificación declarada → `126 passed, 5 skipped, 201 deselected in 168.05s` (exit 0; incluye los 12 de T-13 y los de T-39).
    - Regresión (mismos ficheros, `-n 2 -m "not serie"`) → `1034 passed, 13 skipped in 524.83s` (exit 0); fila 3, `python -m pytest -q agent-kits/shared/test_redact.py -m serie` sin `-n` → `8 passed, 120 deselected in 13.80s`.
    - Runtimes: `node --test tests/hook-runtime.test.mjs tests/opencode-plugin.test.mjs tests/session-end-budget.test.mjs` → `tests 66 · pass 66 · fail 0`. Puertas de tokens: `test_source_snapshot.py` + `test_context_footprint.py` → `48 passed, 1 skipped`; `export-interop.py --check` → `84 ficheros al día`; `lint_plugin.py` → `0 errores · 16 avisos`; `scope-check.py --base b22dcba` → fuera de alcance (0).
  - Fuera de alcance, anotado: los turnos de una sesión ya `materializado` que se reanuda y queda huérfana sin un cierre posterior siguen sin reabrirse (igual que antes, ahora sin texto; se purgan a 30 días). El tiempo IA medido incluye transcripts de subagentes que corrían en paralelo (revisión de T-03): mismo defecto de atribución que en T-03.

**Notas**: Grado reajustado: Minor. El script shell de journal de `hooks/` que citaba el plan se retiró en plugin-audit-2 T-25 (ahora lo sirve `hooks/run-hook.mjs`). La estimación sube de 3 h a 4 h por la variante elegida y los pendientes de T-39.

RED: `agent-kits/shared/test_journal.py -k "sin_texto_crudo or huerfana_reanudada or heredado or corte_entre or fallo_de_escritura_conserva or pendiente_t39"` falló con AssertionError en 61fc820: 10 failed (1 passed, el de `<private>` y opt-outs, que ya se cumplía): el log guarda la clave `prompt` con el turno, el resumen copia el primer turno, la IA recibe los turnos por stdin y ni `replay` ni `recover` retiran el estado ni convierten los logs heredados · 2026-12-08.

RED fix1: `agent-kits/shared/test_journal.py -k "heredada or journal_apagado or desactivada_purga"` falló con AssertionError en 28f287a: 9 failed (1 passed): el log heredado no se convierte al leer, `draft` no lanza con líneas sin convertir, y con el journal apagado capture, recover y replay dejan los logs con texto; con `captura: false` no se purga el caducado · 2026-12-08.

---

## Fase 4 — Idempotencia, publicación y resto de Minor

**Estado**: completado · **Estimado**: 23h · **Real**: — · **Coste est.**: 1164.48 € · **Tokens est.**: 2595k

RED: `agent-kits/shared/test_journal.py::test_la_documentacion_avisa_de_que_apagar_el_journal_no_es_una_pausa` falló contra los docs de HEAD en afa41e3 · 2026-12-08 (fix2 del orquestador, revisión intento 2, gap 1; GREEN `cc02fb9`).

### T-05 — knowledge-sync y outbox: identidad única por publicación (hallazgo 8)

- **Descripción**: Dos procesos del mismo backend pueden generar la clave `sync-<ms>` en el mismo milisegundo (`knowledge-sync.py:532`); con la misma clave, `outbox.py:383-385` devuelve el sobre existente y el proceso aplica sus propias `ops` en memoria (`knowledge-sync.py:556`), dejando el recibo asociado al lote equivocado. Clave con pid y uuid, publicación del sobre con creación exclusiva y aplicación de las `ops` del sobre realmente reclamado.
- **Changelog**: Dos publicaciones simultáneas de conocimiento al mismo backend ya no se cruzan ni asocian el recibo al lote equivocado.
- **Estado**: completado
- **Cerrada**: 2026-12-08
- **Tiempo humano**: est. 5h · real —
- **Tiempo IA (ejec.)**: est. 0.89h · real 0.42h (medido; usage-meter, ventana de 16 min de reloj, 3 transcripts leídos: puede incluir el subagente paralelo de T-13) + fix1 1.87h (medido; clave `2026-11-24-auditoria-astra/T-05-fix1`, 104k tok de salida, 889k de caché creada, 9,79 €, ventana de 21 min de reloj con 8 transcripts, 7 de subagente: incluye el fix1 paralelo de T-13)
- **Supervisión**: est. 0.22h (≈25 % IA) · real —
- **Previsión IA**: 450k in / 70k out tok · 2.94 €
- **Dependencias**: T-12
- **Tipo**: backend
- **Archivos**: `skills/knowledge-services/scripts/knowledge-sync.py` (líneas 532-556 y docstring/constantes/helpers del lote), `agent-kits/shared/outbox.py` (líneas 383-385; también contrato del docstring y `reclamar`/`_reclamar` para el reclamo por clave), `skills/knowledge-services/scripts/test_knowledge_sync.py`, `skills/knowledge-services/scripts/test_knowledge_sync_replay.py`, `agent-kits/shared/test_outbox.py`, `skills/knowledge-services/SKILL.md`
- **Runtimes**: Scripts de kit sin dependencia de runtime. La skill `knowledge-services` solo si cambia prosa: entonces puertas de tokens y runtimes.
- **Verificación**:
  - `python -m pytest -q agent-kits/shared/test_outbox.py skills/knowledge-services/scripts/test_knowledge_sync.py -k "clave_unica or creacion_exclusiva or ops_del_sobre"` → `passed` (rojo antes: dos claves iguales en el mismo milisegundo reclaman el mismo sobre)
  - `python -m pytest -q skills/knowledge-services/scripts agent-kits/shared/test_outbox.py` → sin regresiones

**Criterios de aceptación**

- [x] La clave de sync es `sync-<ms>-<pid>-<uuid8>` y no colisiona aunque dos procesos arranquen en el mismo instante (test con reloj fijo).
- [x] El sobre se publica con creación exclusiva; una colisión reintenta o falla de forma explícita, nunca sobrescribe.
- [x] Las `ops` que se aplican son las del sobre efectivamente reclamado, y el recibo corresponde a ese lote.
- [x] El replay y la dead-letter existentes siguen en verde.

**Subtareas**

- [x] RED: reloj fijo y dos publicaciones concurrentes
- [x] Clave nueva y creación exclusiva en `outbox.py`
- [x] Aplicar el contenido reclamado en `knowledge-sync.py`

**Notas**: Grado reajustado: Minor (auditoría: Important). Implementación (2026-12-08): `outbox.crear` publica con temporal + `os.link` (exclusivo en POSIX y NTFS; sin enlaces duros, `os.rename` en Windows y error explícito en otro sistema); mismo contenido = idempotente, otro contenido = `ClaveOcupada` y `knowledge-sync` prueba otra clave (máx. 3). `escribir` usa la misma publicación exclusiva (el primero manda también en la carrera) salvo con E/S delegada (`with_io`, journal), que conserva su camino. `reclamar(..., clave=)` entrega solo el lote propio: desaparece el bucle de ceder el paso del sync fresco, que con dos corridas concurrentes dejaba el lote del otro en cortesía de 5 s y lo hacía fallar; como el cerrojo de `reclamar` no bloquea, la corrida reintenta con pausa de 50 ms hasta 10 s (reloj monotónico). Si el drenaje de una corrida concurrente ya completó el lote, la corrida informa ese recibo y sale 0. El recibo (`.manifest.json`) y la salida llevan `lote`, también en el drenaje. Un sobre reclamado ilegible o de otro backend va a dead-letter. Ajuste de test existente: `test_escribir_no_deja_tmp_a_medias_tras_fallo_a_mitad` simula el fallo en `os.link` (la publicación) además de `os.replace`, con `ENOSPC`.
  **Fix1 (2026-12-08, filas 1-5 del intento 1):** (1) se elige la opción (b): el drenaje sigue replanificando con su instantánea, porque un sobre en cola no es consentimiento vigente para publicar (docstring de `_drenar_outbox_propia`). Su recibo lleva `huellas` (sha256 corto de cada op aplicada). Si la corrida dueña encuentra su lote en `done/`, coteja sus `ops` con esas huellas; las que faltan van a un lote nuevo, hasta 3 rondas. Si no lo logra, sale con 1, sin recibo y con el número de operaciones sin aplicar; un recibo sin `huellas` cuenta como nada aplicado. La sonda P1 da ahora rc 1 con ese motivo; el test con un solo cruce publica las dos entradas. (2) `reclamar(..., motivo=[])` informa `cerrojo_ocupado`, `cerrojo_inutilizable`, `backoff` (con intento y `no_antes_de`) o `sin_pendientes`. La corrida sale al momento ante backoff o un cerrojo no usable, y solo espera los 10 s con el cerrojo ocupado o el lote en `processing/` de otra corrida. El mensaje nombra la causa (sonda P2: rc 1 en 0,1 s, «reencoló con backoff hasta …»). (3) En POSIX sin enlaces duros, `_reservar_y_reemplazar` reserva el destino con `O_CREAT|O_EXCL` y pone encima el temporal con `os.replace`; si eso falla, borra la reserva vacía. `_reclamar` ignora un sobre vacío reciente y, pasado `CLAIMING_TTL_S`, lo entrega como ilegible. Windows conserva `os.rename`. `EACCES` (SMB) cuenta como «sin enlaces». `escribir` ya no tiene el camino de reemplazo sin exclusividad. `SKILL.md` lo documenta. (4) El test `test_escribir_atomico_limpia_el_temporal_si_falla_el_reemplazo` mata el mutante de `_escribir_atomico`; el de `_publicar_sin_pisar` sigue muerto (8 failed). (5) Tests nuevos: clave nueva y propagación tras 3 intentos, cruce con la misma instantánea (sale 0 con su recibo), dead-letter de un sobre ilegible, de otro backend o con `ops` no lista, espera agotada con el cerrojo ocupado, backoff y cerrojo no usable.
- **Evidencia** (GREEN, 2026-12-08, salida real de la `Verificación`):
  - `python -m pytest -q agent-kits/shared/test_outbox.py skills/knowledge-services/scripts/test_knowledge_sync.py -k "clave_unica or creacion_exclusiva or ops_del_sobre"` → `7 passed, 102 deselected in 9.04s` (exit 0); el de dos procesos concurrentes, 5 de 5 en verde repetido.
  - `python -m pytest -q -n 2 skills/knowledge-services/scripts agent-kits/shared/test_outbox.py` → `137 passed, 2 skipped in 15.59s` (exit 0; incluye replay y dead-letter).
  - Consumidores de `outbox.py`/`knowledge-sync.py` (12 suites: journal capture, console encoding, redact, red evidence, knowledge-services, publication, memory recovery, hook egress, router, outbox red line, sync write gate, index canónico) → `1105 passed, 1 skipped in 370.23s` (exit 0).
  - Puertas de tokens (cambia prosa de `SKILL.md`): `agent-kits/shared/test_source_snapshot.py` + `test_context_footprint.py` → `48 passed, 1 skipped`; `python scripts/export-interop.py --check` → `84 ficheros al día` (exit 0); `python scripts/lint_plugin.py` → `0 errores · 16 avisos` (los mismos de antes).
- **Evidencia fix1** (2026-12-08, RED `2023609`, GREEN `0d5a7c5`, salida real):
  - `python -m pytest -q agent-kits/shared/test_outbox.py skills/knowledge-services/scripts/test_knowledge_sync.py -k "clave_unica or creacion_exclusiva or ops_del_sobre"` → `17 passed, 108 deselected in 5.39s` (exit 0). Los 23 tests nuevos y afectados, tres veces seguidas → `23 passed` en las tres. El test de dos procesos, cinco veces → `1 passed` en las cinco.
  - `python -m pytest -q -n 2 skills/knowledge-services/scripts agent-kits/shared/test_outbox.py` → `153 passed, 2 skipped in 15.97s` (exit 0).
  - Consumidores de `outbox.py` (13 suites: `test_journal`, `test_redact`, `test_doctor`, `test_knowledge_services`, outbox red line, sync write gate, memory local recovery, journal capture, publication, console encoding, hook egress, red evidence y replay de knowledge-sync) → `1506 passed, 12 skipped in 524.70s` (exit 0). Incluye el camino `with_io` del journal, con el fix1 de T-13 en curso en el árbol.
  - Mutantes del revisor, recreados sobre el código nuevo: sin la limpieza de `_escribir_atomico` → `1 failed` (`test_escribir_atomico_limpia_el_temporal_si_falla_el_reemplazo`); sin la de `_publicar_sin_pisar` → `8 failed`.
  - Sondas `probe_t05.py`. P1: rc 1 con «quedan 2 de 2 operación(es) sin aplicar», tres lotes y ningún recibo. La sonda planifica con `modo: full` y la corrida, con `completo`, así que ninguna op coincide. P2: rc 1 en 0,1 s, «lo reencoló con backoff hasta … (intento 1)». P3 en Windows: el lote se crea (reserva + replace), pero la sonda falsea `os.name = posix` y el cerrojo no encuentra `fcntl`, así que sale «`.claim.lock` no es usable (ModuleNotFoundError: fcntl)»; el test cubre ese camino en Windows y en Linux. P4: `ClaveOcupada` y `FileExistsError` en la carrera, sin pisar.
  - Puertas: `test_source_snapshot.py` + `test_context_footprint.py` → `48 passed, 1 skipped`; `export-interop.py --check` → `84 ficheros al día`; `lint_plugin.py` → `0 errores · 16 avisos`; `scope-check.py … --base b22dcba` → `112 en alcance, 0 fuera de alcance` (exit 0).


RED: `test_outbox.py + test_knowledge_sync.py -k 'clave_unica or creacion_exclusiva or ops_del_sobre'` falló con 7 failed por assert: escribir pisa el sobre publicado en la ventana TOCTOU ({'lote': 'B'} == {'lote': 'A'}); outbox sin crear ni reclamar por clave; con reloj fijo la segunda publicacion choca (1 == 0); se aplican las ops en memoria (1 == 3); dos procesos concurrentes: 'no se pudo reclamar el envelope propio' (1 == 0) · 2026-12-08.


RED: `test_outbox.py + test_knowledge_sync.py (fix1: drenaje_ajeno, motivo, espera_agotada, backoff_por_otra, cerrojo_no_usable, a_medio, sin_enlaces)` falló con fix1 2023609: 8 failed (7 por assert, 1 por PermissionError de crear con EACCES): drenaje ajeno con otra instantanea deja 1 lote y rc 0 (1 == 2, 0 == 1); espera de 10 s ante backoff y .claim.lock no usable (10.1 < 5); reclamar sin motivo (None == cerrojo_ocupado); sobre vacio a medio escribir reclamado · 2026-12-08.

### T-07 — Publicación: verificador obligatorio ausente y exports enlazados (hallazgos 13 y 22)

- **Descripción**: `scripts/release.py:313-315` trata un verificador requerido ausente (p. ej. `export-interop.py`) como «check omitido» y puede etiquetar con exports antiguos; `export-interop.py --check` (`comprobar`, `:984-987`) usa `os.path.isfile`, que sigue enlaces, sin `_regular_export_path` (`:887`), y declara al día un destino enlazado que el escritor rechaza. Ambos deben aplicar la misma regla estricta.
- **Changelog**: Una release ya no se publica si falta un verificador obligatorio y la comprobación de exports rechaza enlaces como lo hace el escritor.
- **Estado**: completado
- **Cerrada**: 2026-12-08
- **Tiempo humano**: est. 4h · real —
- **Tiempo IA (ejec.)**: est. 0.74h · real 0.38h (medido: 57k tok de salida, 144k de caché creada, 3,26 €, clave `2026-11-24-auditoria-astra/T-07`, 11 min de reloj; 4 transcripts, 3 de subagente: puede incluir el revisor paralelo de T-05)
- **Supervisión**: est. 0.18h (≈25 % IA) · real —
- **Previsión IA**: 380k in / 55k out tok · 2.41 €
- **Dependencias**: T-12
- **Tipo**: devops
- **Archivos**: `scripts/release.py` (líneas 313-315), `scripts/export-interop.py` (líneas ≈887-990: `_regular_export_path` y `comprobar`), `tests/test_release.py`, `tests/test_export_interop.py`, `docs/INTEROP.md`, `docs/en/INTEROP.md`
- **Runtimes**: `export-interop.py` es el generador de los dos runtimes no nativos: se verifica que `interop/` regenerado queda idéntico (`--check`) y que la regla endurecida no rompe los árboles de Codex y OpenCode.
- **Verificación**:
  - `python -m pytest -q tests/test_release.py tests/test_export_interop.py -k "verificador_ausente or destino_enlazado"` → `passed` (rojo antes: `run_checks` omite el verificador; `--check` acepta el enlace)
  - `python -m pytest -q tests/test_release.py tests/test_export_interop.py` → sin regresiones
  - `python scripts/export-interop.py --check` → exit 0 · `python scripts/release.py --dry-run` → sin error nuevo

**Criterios de aceptación**

- [x] En el repositorio del plugin, un verificador obligatorio ausente cuenta como fallo de `run_checks` con su nombre en el mensaje.
- [x] `--check` aplica `_regular_export_path` (tipo, enlaces y ancestros) igual que la escritura; un export enlazado ya no se declara al día.
- [x] `interop/` no cambia de contenido por esta tarea.

**Subtareas**

- [x] RED: simular la ausencia de `export-interop.py` y un export como symlink
- [x] Fallo por verificador ausente
- [x] Reusar `_regular_export_path` en `--check`
- [x] Nota en `docs/INTEROP.md` (+ EN)

**Notas**: Grado reajustado: ambos Minor. Un test con symlink se salta con motivo en Windows sin privilegios; confirmar en Linux.
- Decisión: `_regular_export_path` se apoya ahora en `_export_path_state` (`regular`/`ausente`/`irregular`) para que `--check` distinga `FALTA` de `NO REGULAR` con una sola regla; la escritura y `obsoletos` no cambian de comportamiento. Los tres verificadores de `run_checks` son obligatorios (no solo `export-interop.py`): el criterio habla de «un verificador obligatorio» y los tres lo son; `--skip-checks` sigue siendo la salida consciente. La fixture `repo` de `tests/test_release.py` gana un `scripts/export-interop.py` que sale 0.
- En Windows la variante `padre` usa una junction (sin privilegio) y la de hardlink, `os.link`: ambas corren aquí; solo `symlink` se salta (WinError 1314) y queda para Linux.

- **Evidencia** (RED `aa1d53c`, GREEN `47b24e7`, 2026-12-08, salida real de la `Verificación`):
  - `python -m pytest -q tests/test_release.py tests/test_export_interop.py -k "verificador_ausente or destino_enlazado" -rs` → `5 passed, 1 skipped, 132 deselected in 14.14s` (skip: `[WinError 1314] El cliente no dispone de un privilegio requerido`, variante symlink).
  - `python -m pytest -q -n 2 tests/test_release.py tests/test_export_interop.py` → `137 passed, 1 skipped in 85.29s`.
  - `python scripts/export-interop.py --check` → `export-interop --check: 84 ficheros al día`, exit 0; `git diff --stat aa1d53c~1 47b24e7 -- interop .codex-plugin .agents` → vacío.
  - `python scripts/release.py --dry-run` → exit 0 (versiones 3.3.0 coinciden, CHANGELOG con [3.3.0]); `python scripts/release.py 3.3.1 --dry-run` → exit 0, `scripts\lint_plugin.py: OK`, `evals\check.py: OK`, `scripts\export-interop.py: OK`, `changelog-sync --check: PENDIENTE` (aviso previo, no de esta tarea), `--dry-run: no se ha tocado nada.`
  - Puertas: `scope-check.py --base b22dcba` → exit 0, fuera de alcance (0); `lint_plugin.py` → 0 errores · 16 avisos (los de siempre); `test_context_footprint.py`, `test_source_snapshot.py`, `test_codex_command_transport.py`, `test_native_guard_escaner_del_rol_sin_tope.py` → `80 passed, 2 skipped`.


RED: `tests/test_release.py + tests/test_export_interop.py -k "verificador_ausente or destino_enlazado"` falló con AssertionError en aa1d53c: sin lint_plugin/evals check/export-interop el release etiqueta v1.2.3 (exit 0, «check omitido»); --check da «1 ficheros al día» con el export como hardlink o bajo una junction; 5 failed, 1 skipped (symlink sin privilegio en Windows) · 2026-12-08.

RED: `tests/test_export_interop.py -k "marcador_de_la_nube or no_es_directorio"` y `tests/test_release.py -k verificador_ausente` fallaron con 5 AssertionError en c731465 · 2026-12-08 (fix1 del orquestador, revisión intento 1, Minor 1-3; GREEN en el commit siguiente: 139 passed, `export-interop --check` 84 al día).

### T-09 — Hooks: validación de grupos en el linter y lanzador con Python no ejecutable (hallazgos 19 y 20)

- **Descripción**: `lint_plugin.py` acepta grupos de hooks inertes (`hooks: {}` y `hooks: []` no dan error) y lanza `TypeError` ante `hooks: null` (`:1614`); `hooks/run-hook.mjs` (`:263-273`) elige el primer `python3` existente del `PATH` sin comprobar el bit de ejecución y eclipsa a un intérprete válido posterior.
- **Changelog**: El linter da un error claro ante grupos de hooks inválidos y el lanzador de hooks salta un Python no ejecutable.
- **Estado**: completado
- **Cerrada**: 2026-12-08
- **Tiempo humano**: est. 4h · real —
- **Tiempo IA (ejec.)**: est. 0.74h · real 0.79h (medido: 113k tok de salida, 305k de caché creada, 10,93 €, clave `2026-11-24-auditoria-astra/T-09`, 25 min de reloj; 5 transcripts, 4 de subagente: puede incluir implementers paralelos) · fix1: real 0.94h (medido: 114k tok de salida, 383k de caché creada, 7,92 €, clave `2026-11-24-auditoria-astra/T-09-fix1`, 24 min de reloj; 5 transcripts, 4 de subagente: puede incluir el revisor paralelo de T-04) · fix2: real 1.47h (medido: 150k tok de salida, 630k de caché creada, 11,10 €, clave `2026-11-24-auditoria-astra/T-09-fix2`, 22 min de reloj; 6 transcripts, 5 de subagente: puede incluir el revisor de T-04 y otro implementer paralelo)
- **Supervisión**: est. 0.18h (≈25 % IA) · real —
- **Previsión IA**: 380k in / 55k out tok · 2.41 €
- **Dependencias**: T-12
- **Tipo**: hooks
- **Archivos**: `scripts/lint_plugin.py` (línea 1614), `tests/test_lint_plugin.py`, `hooks/run-hook.mjs` (líneas 263-273), `tests/hook-runtime.test.mjs`, `docs/observability.md`, `docs/en/observability.md`, `docs/agents/CONTRACTS.md` (fila del lanzador), `interop/**` (regenerado: `hooks/` tocados), `tests/hook-budget.test.mjs`, `tests/codex-plugin-state.test.mjs`, `tests/test_hook_network_egress.py` (nota: los tres fijan la forma del lanzador — marcador de descubrimiento `interpreters(`, `candidates` como generador, huella revisada del launcher), `agent-kits/shared/doctor.py` (líneas 365-389 y 2680-2706), `agent-kits/shared/test_doctor.py` (nota: añadidos en el fix1, fila 5 de la revisión: `doctor.py` repetía el `TypeError` de `hooks: null`)
- **Runtimes**: `run-hook.mjs` lo usan los tres runtimes (Claude, Codex y el adaptador JS de OpenCode): se prueba con `--runtime` de cada uno y se regenera `interop/`. El caso de `python3` sin `x` solo es probable en POSIX (Linux).
- **Verificación**:
  - `python -m pytest -q tests/test_lint_plugin.py -k "grupo_hooks_invalido"` → `passed` (rojo antes: `hooks: {}` sin error y `hooks: null` con `TypeError`)
  - `node --test --test-name-pattern="python no ejecutable" tests/hook-runtime.test.mjs` → pasa en Linux (rojo antes: elige el `python3` sin `x`)
  - `python scripts/lint_plugin.py` → sin errores nuevos · puertas de runtimes (cabecera) → verde

**Criterios de aceptación**

- [x] Un grupo cuyo `hooks` no es una lista no vacía de handlers produce un error con el evento afectado, nunca un `TypeError`.
- [x] El lanzador descarta candidatos que no sean fichero regular con permiso de ejecución y prueba el siguiente ante un fallo de arranque.
- [x] Los hooks siguen informando y terminando en exit 0 (invariante de `CLAUDE.md`); sin Python válido degradan en silencio.

**Subtareas**

- [x] RED del linter con `{}`, `null` y lista vacía
- [x] RED del lanzador con un `python3` sin `x` primero en `PATH`
- [x] Validación de tipos y mensaje
- [x] Selección de intérprete con reintento
- [x] Regenerar `interop/` y docs

**Notas**: Ambos Minor. Probar #20 en Linux (verificar en `python:3.11-slim` antes de push).
- Decisión (linter): un grupo es válido solo si `hooks` es una lista no vacía de objetos; si no, un error `hooks/hooks.json [<evento>] grupo <n>` y el grupo se salta (también grupo no objeto y `hooks` ausente).
- Decisión (lanzador): `candidates()` pasa a generador perezoso y filtra con `startable()` (fichero regular + `X_OK` en POSIX); `interpreters()` recorre override → `PATH` → `py.exe`. `launch()` alimenta stdin en el evento `spawn`, y un intérprete que no arranca (evento `error` antes de `spawn` o `spawn` que lanza) se reintenta con el siguiente sin consumir la entrada. `CUSTOM_AGENTS_PYTHON` sigue siendo el único candidato si está definido. Sin candidato: `Python unavailable` + guard `interpreter-missing`; con candidatos que no arrancan: `could not start` + guard `start-failed` (el diagnóstico previo de un override roto). Presupuestos de `childBudgetMs` intactos; el camino feliz hace menos `stat` que antes (para en el primer candidato).
- `docs/agents/CONTRACTS.md` no tiene fila propia del lanzador (solo E61, de actividad): sin cambio. `export-interop.py` no copia `run-hook.mjs`: la regeneración no cambia `interop/` y no requiere tocar el script (T-07).
- Fuera de alcance, para deuda: `agent-kits/shared/doctor.py:375` y `:2695` repiten `g.get("hooks", [])` y lanzan el mismo `TypeError` con `hooks: null`. → Resuelto en el fix1 (fila 5).
- Decisión (fix1, fila 3): el venv obsoleto se detecta ANTES de arrancar, no por el exit 103. En Windows, `startable()` lee el `pyvenv.cfg` junto al ejecutable o un nivel arriba (el primero que exista, ≤ 64 KiB) y descarta el candidato si su `home` no contiene `python.exe` ni un fichero con el nombre del candidato. Reintentar por `103` + «No Python at» volvería a ejecutar un hook que salió con 103 de verdad, y en los hooks que no son post/guard el stdin ya se habría consumido. Un cfg ilegible o sin `home` conserva el candidato. En POSIX no aplica: el `python` de un venv es un enlace (colgante = ya no es fichero regular) y una copia `--copies` cae al prefijo compilado.
- Decisión (fix1, fila 4): `main()` fija un único plazo absoluto (el del guard o `ahora + childBudgetMs`) antes del primer intento; el temporizador de cada hijo usa lo que queda, la consulta a `py.exe` se acota a `min(500 ms, lo que queda)` y, agotado el plazo tras un fallo, no se lanza otro candidato (`no interpreter started within the hook budget; hook skipped`; el guard deniega/continúa con `deadline`). El bloque `child-budget` no cambia: Claude 0,8 s (máx. 4,3 s), Codex 2,2 s, OpenCode 8 s.
- Decisión (fix1, fila 5): `doctor.py` comparte con el linter el criterio del grupo (`_handlers_de_grupo`) y el mensaje. El bloque de hooks lo muestra como «registro de hooks inválido» (ERROR) sin dar el ✅, también para un evento que no es lista (antes salía como «hook sin script»), y las automatizaciones añaden una fila `roto` `<evento>:grupo <n>`.

- **Evidencia** (RED `efcd1a5`, GREEN en el commit «T-09 … GREEN» que lo sigue, 2026-12-08, salida real de la `Verificación`):
  - `python -m pytest -q tests/test_lint_plugin.py -k "grupo_hooks_invalido"` → `2 passed, 12 deselected in 2.80s`; `tests/test_lint_plugin.py` completo → `14 passed`.
  - `node --test --test-name-pattern="python no ejecutable" tests/hook-runtime.test.mjs` → `pass 2, fail 0` en Windows (variantes directorio e imagen inválida; la de `python3` sin `x` corre solo en POSIX: pendiente de Linux).
  - `node --test --test-concurrency=1` de `hook-runtime`, `opencode-plugin`, `session-end-budget`, `hook-budget`, `codex-plugin-state`, `hook-guard-{failclosed,delivery,prefilter}`, `hook-post-preflight`, `hook-docs-marker` → `tests 299, pass 297, fail 0, skipped 2`.
  - `pytest -n 2` de `test_hook_launcher_security`, `test_hook_processes`, `test_hooks_config`, `test_export_interop`, `test_hook_network_egress`, `test_docs_pending_marker_is_scoped_to_project_docs`, `test_plugin_root_resolution`, `test_native_role_context`, `test_native_guardrail_dispatch`, `test_native_prefilter_parity` → verdes (300 passed, 1 skipped; la huella del launcher en `test_hook_network_egress` → `91 passed` tras revisarla); `test_hooks_shell` + `test_bench_hooks` → `112 passed`; `test_docs_alignment_with_code_and_shipped_paths` + `test_session_context` → `75 passed`.
  - `python scripts/export-interop.py --check` → `84 ficheros al día`; `python scripts/lint_plugin.py` → `0 errores · 16 avisos` (los mismos). `installer.test.mjs` no ejecutado aquí (Linux).

- **Evidencia fix1** (RED `a346616`, GREEN `7bb4d94`, 2026-12-08, Windows):
  - `node --test --test-name-pattern="python no ejecutable" tests/hook-runtime.test.mjs` → `tests 5, pass 5, fail 0` (en RED: 3 pass, 2 fail, el del venv obsoleto y el del plazo absoluto). Mutación `startable(path)` → `existsSync(path)` en `candidates()`: el test nuevo «… is never tried» falla (`could not start` en vez de `Python unavailable`).
  - `python -m pytest -q agent-kits/shared/test_doctor.py -k "grupo_hooks_invalido or evento_hooks_no_lista"` → `7 passed`; `test_doctor.py` + `test_doctor_activity.py` + `test_doctor_local_models.py` + `tests/test_copias_declaradas.py` (`-n 2`) → `304 passed, 1 skipped`.
  - `python -m pytest -q tests/test_lint_plugin.py -k "grupo_hooks_invalido"` → `2 passed, 12 deselected`; `tests/test_lint_plugin.py` → `14 passed`.
  - `node --test --test-concurrency=1` de `hook-runtime`, `opencode-plugin`, `session-end-budget`, `hook-budget`, `codex-plugin-state` → `tests 97, pass 96, fail 0, skipped 1`; de `hook-docs-marker`, `hook-guard-{delivery,failclosed,prefilter}`, `hook-post-preflight` → `tests 205, pass 204, fail 0, skipped 1`.
  - `tests/test_hook_network_egress.py` (huella del launcher revisada: `basename` es el único import nuevo, sin red) → `91 passed`; `test_hooks_shell` → `83 passed`; `test_hooks_config` + `test_export_interop` + `test_plugin_root_resolution` → `133 passed, 1 skipped`; `test_hook_launcher_security` + `test_docs_alignment_with_code_and_shipped_paths` → `13 passed`; `test_hook_processes` + `test_native_role_context` → `22 passed`; `test_context_footprint` + `test_source_snapshot` → `48 passed, 1 skipped`.
  - `python scripts/export-interop.py --check` → `84 ficheros al día` (sin cambios en `interop/`); `python scripts/lint_plugin.py` → `0 errores · 16 avisos`; `scope-check.py --base b22dcba` → exit 0. `installer.test.mjs` y el caso POSIX (`python3` sin `x`), pendientes de Linux.

- Decisión (fix2, filas 1-3 del intento 2; principio: la detección del venv obsoleto es una optimización y falla abierta, hacia «probar»):
  - (fila 2) `home` se lee como CPython: primera línea `clave = valor` cuya clave, recortada y en minúsculas, es `home` (`split('\n')` + `indexOf('=')`, sin regex: lineal). El cfg se lee una sola vez con `openSync`/`readSync` en un búfer de 64 KiB + 1 (sin `stat` previo ni `readFileSync`; más de 64 KiB conserva). Solo un `home` de unidad local (`X:\` o `X:/`) se comprueba; UNC, `\\?\`, `\\.\`, relativo (el redirector no lo resuelve contra el cfg: sonda `relhome.mjs`, exit 103) o vacío conservan el candidato sin ningún `stat`. La búsqueda de candidatos para al agotarse el plazo, así que los filtrados no retienen el hook.
  - (fila 1) Solo `ENOENT`/`ENOTDIR` para los dos nombres (`python3.exe`/`python.exe`) marcan el venv obsoleto; un `stat` con éxito o cualquier otro error (`EACCES` de los App Execution Alias, `EPERM`, `EBUSY`…) conserva. En `startable()` (el `statSync` del candidato), en Windows un error que no sea de ausencia deja la decisión a `spawn`, cuyo fallo de arranque ya se reintenta; en POSIX no cambia (sin `stat` no hay `X_OK`). El venv solo se mira en candidatos `python*` (antes también en `bash.exe`).
  - (fila 3) El plazo se comprueba antes de CADA intento, el primero incluido; agotado (también si la búsqueda paró en él) ningún candidato arranca y el aviso es `Python could not start before its deadline; hook skipped` (antes `no interpreter started within the hook budget`) o, en la guardia, `role guard could not start before its deadline` con `deadline`. Presupuestos de `childBudgetMs` intactos (Claude 0,8 s, Codex 2,2 s, OpenCode 8 s) y exit 0.
  - La lógica vive en el bloque `// venv-check:start … :end` de `run-hook.mjs` (patrón de `child-budget`/`activity-optin`): los tests lo evalúan con un `fs` inyectado y `path.win32`, así que corren también en Linux. `tests/codex-plugin-state.test.mjs` (ya en `Archivos`) acepta la nueva firma `candidates(names, deadline = Infinity)`.

- **Evidencia fix2** (RED `62938f3`, GREEN `ea4db1c`, 2026-12-08, Windows):
  - `node --test --test-name-pattern="python no ejecutable" tests/hook-runtime.test.mjs` → `13 pass, 0 fail` (en RED: 8 failed, 5 passed). La de la fila 3 calibra el coste de la búsqueda (3,8 ms por venv obsoleto aquí) y se salta si no cabe en un `PATH` de 32.000 caracteres; las del bloque `venv-check` corren en todas las plataformas.
  - Sondas del revisor (`rev/t09-i2`): `redosguard.mjs` → `deny` a los 837 ms (antes 29,8 s); `aliashome.mjs` → el hook funciona con el venv solo y con el venv y otro válido (`SessionStart`, stderr vacío); `aliasguard.mjs` → la guardia evalúa el `Read` y lo deja pasar (antes `interpreter-missing`); `uvvenv.mjs` → los dos venv de uv siguen siendo candidatos; `filter.mjs` → `Python unavailable` (el filtro sigue); `relhome.mjs` → el `home` relativo se conserva y se prueba (el redirector sale con 103).
  - `node --test --test-concurrency=1` de `hook-runtime`, `opencode-plugin`, `session-end-budget`, `hook-budget`, `codex-plugin-state` → `tests 105, pass 103, fail 1, skipped 1` (el fallo: el test estructural de `candidates()` en `codex-plugin-state`, corregido; tras él `pass 1, fail 0`); de `hook-guard-{delivery,failclosed,prefilter}` + `codex-plugin-state` → `tests 113, pass 112, fail 0, skipped 1`.
  - `tests/test_hook_network_egress.py` (huella revisada: ningún import nuevo, `statSync` ya importado pasa al objeto `fs`; sin procesos distintos ni red) → `91 passed`; `test_hook_launcher_security` + `test_hooks_config` + `test_export_interop` + `test_docs_alignment_with_code_and_shipped_paths` (`-n 2`) → `128 passed, 1 skipped`; `test_hook_processes` + `test_plugin_root_resolution` + `test_native_role_context` → `40 passed`; `test_hooks_shell` → `83 passed`; `test_context_footprint` + `test_source_snapshot` → `48 passed, 1 skipped`; `tests/test_lint_plugin.py -k grupo_hooks_invalido` → `2 passed`.
  - `python scripts/export-interop.py --check` → `84 ficheros al día` (sin cambios en `interop/`); `python scripts/lint_plugin.py` → `0 errores · 16 avisos`; `scope-check.py --base b22dcba` → exit 0. Pendiente de Linux: suite completa, `installer.test.mjs` y el caso POSIX.

RED: `tests/test_lint_plugin.py -k grupo_hooks` falló con AssertionError: `('objeto', [])` (hooks:{} sin error) y la salida del linter con `hooks: null` trae `Traceback` (TypeError); `tests/hook-runtime.test.mjs --test-name-pattern="python no ejecutable"` falló con AssertionError en Windows: stderr `spawn …/directory/python3.exe ENOENT` + `hook failed (-4058)` en vez de pasar al intérprete válido siguiente; 3 failed, 2 passed · 2026-12-08.

RED: `tests/hook-runtime.test.mjs --test-name-pattern="python no ejecutable"` (fix1, commit a346616) falló con AssertionError: el venv obsoleto da `hook failed (103)` en vez de pasar al siguiente y no aparece `no interpreter started within the hook budget`; `test_doctor.py -k grupo_hooks_invalido` falló con AssertionError (grupos inertes con ✅) y TypeError con `hooks: null`; 8 failed (2 node, 6 pytest) · 2026-12-08.


RED: `tests/hook-runtime.test.mjs --test-name-pattern="python no ejecutable" (fix2, commit 62938f3)` falló con AssertionError: venv-check block not found (5 tests del bloque), el venv con home en un alias de WindowsApps da «Python unavailable», la guardia con un pyvenv.cfg hostil de 64 KiB responde a los 12251 ms, y con el plazo agotado antes del primer intento sale «capture timed out» en vez de «could not start before its deadline»; 8 failed, 5 passed · 2026-12-08.

### T-04 — jira-sync: idempotencia de la creación tras un timeout (hallazgo 5)

- **Descripción**: Si Jira crea el issue de `T-01` pero se pierde la respuesta antes de guardar `issueKey` en el manifiesto, al reanudar el procedimiento vuelve a crearlo. Ni `jira-flow.py` ni `create-and-writeback.md:14-16` registran la intención antes de crear ni reconcilian por JQL: el alta es prosa de la skill, no del script. Hay que persistir la intención antes del envío con una identidad buscable (label + resumen) y reconciliar por JQL antes de repetir el alta.
- **Changelog**: Reanudar tras un corte ya no duplica issues en Jira: se reconcilian las altas inciertas antes de crear.
- **Estado**: completado
- **Cerrada**: 2026-12-08
- **Tiempo humano**: est. 5h · real —
- **Tiempo IA (ejec.)**: est. 0.98h · real 0.68h (medido: implementación 0.41h — 62k tok de salida, 154k de caché creada, 3,66 €, clave `2026-11-24-auditoria-astra/T-04`, 11 min de reloj, 4 transcripts, 3 de subagente; fix1 0.27h — 57k tok de salida, 87k de caché creada, 3,27 €, clave `2026-11-24-auditoria-astra/T-04-fix1`, 13 min de reloj, 3 transcripts, 2 de subagente; ambas pueden incluir el implementer paralelo de T-09)
- **Supervisión**: est. 0.24h (≈25 % IA) · real —
- **Previsión IA**: 500k in / 75k out tok · 3.22 €
- **Dependencias**: T-12
- **Tipo**: backend
- **Archivos**: `skills/jira-sync/SKILL.md`, `skills/jira-sync/references/create-and-writeback.md` (líneas 14-16), `skills/jira-sync/scripts/jira-flow.py`, `skills/jira-sync/scripts/test_jira_flow.py`, `tests/test_jira_flow_plan_honours_opt_in_roots_and_redacts_secrets.py`, `docs/CUSTOMIZATION.md`, `skills/jira-sync/references/config.md` (añadido al implementar: documenta el campo `tasks[<unidad>].alta` del manifiesto), `skills/jira-sync/references/progress-sync.md` (añadido en el fix1: decía que `plan` con estado corrupto avisa y sigue; ahora es exit 2 sin reescribirlo, fila 5)
- **Runtimes**: `jira-flow.py` y la skill son idénticos en los tres runtimes (los conectores los pone cada runtime; el script no llama a red). Skill tocada: puertas de runtimes y de tokens.
- **Verificación**:
  - `python -m pytest -q skills/jira-sync/scripts/test_jira_flow.py -k "intencion_pendiente or reconciliar_alta"` → `passed` (rojo antes: un manifiesto con alta incierta genera un segundo `create`)
  - `python -m pytest -q skills/jira-sync/scripts/test_jira_flow.py tests/test_jira_flow_plan_honours_opt_in_roots_and_redacts_secrets.py` → sin regresiones
  - puertas de runtimes y de tokens (cabecera) → verde

**Criterios de aceptación**

- [x] Antes de cada alta el manifiesto registra una intención pendiente con una identidad buscable (label + resumen estable).
- [x] Una tarea con intención pendiente y sin `issueKey` se reconcilia por JQL (label + resumen) antes de crear; si existe, se adopta la clave; si hay varias, se pide decisión.
- [x] El flujo sin interrupciones no cambia (idempotencia ya existente intacta) y sigue siendo opt-in de `.claude/jira.json`.
- [x] `SKILL.md` se mantiene ≤ 200 líneas; el detalle vive en `references/`.

**Subtareas**

- [x] RED: manifiesto con intención pendiente y sin clave
- [x] Campo de intención y label en `jira-flow.py`
- [x] Procedimiento de reconciliación en `create-and-writeback.md`
- [x] Pruebas con respuesta perdida simulada

- **Evidencia** (RED `787be81`, GREEN `406d7e7`, 2026-12-08, salida real de la `Verificación`):
  - `python -m pytest -q skills/jira-sync/scripts/test_jira_flow.py -k "intencion_pendiente or reconciliar_alta"` → `7 passed, 87 deselected in 5.93s` (rojo en `787be81`: 13 failed por assert, `exit 2` sin subcomando `alta`).
  - `python -m pytest -q -n 2 skills/jira-sync/scripts/test_jira_flow.py tests/test_jira_flow_plan_honours_opt_in_roots_and_redacts_secrets.py` → `98 passed in 37.36s` (los 13 de alta incluidos; el flujo `plan`/`confirmar` intacto).
  - Puertas: `export-interop.py --check` → `84 ficheros al día`, exit 0 (la skill viaja sin traducir); `test_context_footprint.py` + `test_source_snapshot.py` + `tests/test_skill_size.py` → `83 passed, 1 skipped`; `SKILL.md` 179 líneas; `tests/test_copias_declaradas.py` + `tests/test_ledger_single_parser.py` verdes (copias de `ledger-lint` sin tocar; el uso de `alta` va en el comentario de su sección y no en el docstring, cuyo rango declara `imports_de_cabecera`); `lint_plugin.py` → 0 errores · 16 avisos.
  - Decisión: la JQL busca solo por la label `ca-alta-<sha256(carpeta|unidad)[:12]>` (exacta y estable aunque cambie el título); el resumen se guarda en la intención y viaja en la op `buscar` para contrastar las coincidencias. Estado ilegible o intención no escribible → exit 2 sin op `crear` (fail-closed, a diferencia de `plan`, que degrada). `docs/CUSTOMIZATION.md` y `docs/guides/atlassian.md` (W-09, timeout de la cuarta tarjeta) ya describen la reconciliación: sin cambios.

- **Evidencia fix1** (RED `158e5c3`, GREEN `5d002d3`, 2026-12-08; filas 1-8 del intento 1, la 9 sin acción):
  - `python -m pytest -q skills/jira-sync/scripts/test_jira_flow.py -k "intencion_pendiente or reconciliar_alta"` → `7 passed, 98 deselected in 7.87s`.
  - `python -m pytest -q -n 2 skills/jira-sync/scripts/test_jira_flow.py tests/test_jira_flow_plan_honours_opt_in_roots_and_redacts_secrets.py` → `109 passed in 53.06s` (los 12 nuevos o reescritos del fix1 incluidos).
  - Puertas: `export-interop.py --check` → `84 ficheros al día`, exit 0; `tests/test_copias_declaradas.py` + `tests/test_ledger_single_parser.py` + `tests/test_skill_size.py` + `agent-kits/shared/test_context_footprint.py` + `agent-kits/shared/test_source_snapshot.py` → `119 passed, 1 skipped`; `SKILL.md` sin tocar (179 líneas); `lint_plugin.py` → 0 errores · 16 avisos.
  - Sondas del revisor: `probe2.py` → `ejecuciones con intención perdida: 0 de 10` (antes 8); `probe3.py` → `summary: T-01 · Rotar el token [secreto redactado]`, `en estado: False`; `probe.py` → 8 altas simultáneas de una unidad dan 1 `crear` y 7 `reconciliar`, y `plan` sobre el estado partido sale con exit 2 sin reescribirlo (la sonda cae después al leer ese mismo estado, que ya no se repara a `{}`).
  - Decisiones: (1) `summary`, `resumen` guardado y `resumen` de la op `buscar` pasan por `redact.py`, cargado como en `plan`; sin redactor, exit 2. (2) Toda escritura del manifiesto (`plan`, `confirmar`, `alta`, `alta-confirmar`) relee, decide y publica bajo el cerrojo cooperativo de `agent-kits/shared/local-state.py` (`<dir>/.jira-state/.lock`, con `.gitignore` propio, el mismo patrón que `ledger-write.py`) y con `StateIO.write` (temporal + replace con la identidad leída como precondición). (3) La op `buscar` pide todas las claves: manda la label, el resumen es solo informativo. (4) `--sin-coincidencias` ya no recrea a la primera: anota `primeraBusquedaVacia` y devuelve `reconfirmar` con `esperarSegundos` (60 s); solo otra búsqueda vacía pasada la espera devuelve `crear`. (5) `plan` con estado ilegible da exit 2 con diagnóstico y no escribe; la copia literal del lector no cambia. (6) La etiqueta guardada se valida contra `ca-alta-[0-9a-f]{12}` antes de la JQL y las labels; si no casa, exit 2 indicando la esperada. (7) `fase-0N` se normaliza a `fase-N` (clave, label y salida). (8) `alta --no-existe KEY` retira la clave mapeada (solo esa) tras un 404 de `getJiraIssue`, la guarda en `borrados` y vuelve a `crear` con la misma label.

**Notas**: Grado reajustado: Minor (auditoría: Important). El antiguo test de auditoría de Jira pasó a llamarse `tests/test_jira_flow_plan_honours_opt_in_roots_and_redacts_secrets.py` (plugin-audit-2 T-45, `17482c3`).


RED: `skills/jira-sync/scripts/test_jira_flow.py -k 'alta or intencion_pendiente or reconciliar_alta' (13 tests, commit 787be81)` falló con AssertionError: exit 2 (jira-flow.py no tenia alta/alta-confirmar: una alta incierta se volvia a crear) · 2026-12-08.

RED fix1: `skills/jira-sync/scripts/test_jira_flow.py` (12 tests de las filas 1-8, commit 158e5c3) falló con AssertionError: summary con el token en claro, intenciones perdidas y varios `crear` en paralelo, `--sin-coincidencias` recreaba a la primera, `plan` con estado corrupto salía con exit 0, etiqueta sin validar, `fase-01` distinta de `fase-1` y sin `--no-existe` · 2026-12-08.

RED: `skills/jira-sync/scripts/test_jira_flow.py -k "con_bom or documenta_los_campos"` falló por assert en 47f6dc5 y 3655492 · 2026-12-08 (fix2 del orquestador, revisión intento 2, gaps A1, B1 y B2; GREEN en el commit siguiente: 136 passed con copias declaradas).

### T-11 — usage-meter: atribución de tokens por sesión en tareas simultáneas (hallazgo 9)

- **Descripción**: Dos sesiones sobre tareas distintas del mismo checkout comparten ventana en `usage-meter.py` y ambas se imputan los eventos de las dos, publicándose como `medido`. En Codex (`:825-880`) se leen todos los `nearby` del mismo `cwd` y `CODEX_THREAD_ID` solo fuerza a incluir el activo; OpenCode (`:883-915`) suma todas las sesiones del directorio; `_procedencia` (`:1105-1113`) nunca marca `parcial` con varias sesiones. Con `CODEX_THREAD_ID` debe contar solo esa sesión (y sus subagentes); si hay varias sesiones sin identidad, atribuir por proyecto y marcar la cobertura como parcial, también para OpenCode. El residuo de sesiones antiguas reanudadas (#16) ya lo corrigió `plugin-audit-2` T-40.
- **Changelog**: La medición de tokens ya no atribuye a una tarea los eventos de otra sesión simultánea y avisa cuando solo puede atribuir por proyecto.
- **Estado**: completado
- **Cerrada**: 2026-12-08
- **Tiempo humano**: est. 5h · real —
- **Tiempo IA (ejec.)**: est. 1.08h · real 0.25h (medido: 51k tok de salida, 81k de caché creada, 2,80 €, clave `2026-11-24-auditoria-astra/T-11`, 18 min de reloj; `tokens_atribucion: agente`, 1 transcript de subagente — medido ya con la atribución de esta tarea: excluye al implementer paralelo de T-09 y al orquestador) + fix1 0.19h (medido: 35k tok de salida, 65k de caché creada, 1,83 €, clave `2026-11-24-auditoria-astra/T-11-fix1`; `tokens_atribucion: agente`, `completa`, 1 transcript de subagente, cerrado con el código del fix1) = 0.44h
- **Supervisión**: est. 0.27h (≈25 % IA) · real —
- **Previsión IA**: 550k in / 80k out tok · 3.5 €
- **Dependencias**: T-12
- **Tipo**: backend
- **Archivos**: `agent-kits/shared/usage-meter.py` (líneas 684-915, 1105-1113), `agent-kits/shared/test_usage_meter.py`, `agent-kits/shared/test_usage_meter_runtimes.py`, `agent-kits/shared/test_usage_meter_task_states.py`, `docs/agents/CONTRACTS.md` (arista E7), `docs/observability.md`, `docs/en/observability.md` (nota: añadidos en la implementación; el párrafo de procedencia y cobertura describe `tokens_cobertura` y ahora `tokens_atribucion`)
- **Runtimes**: La arista E7 cubre Claude (transcript), Codex (`CODEX_THREAD_ID`) y OpenCode: un test por runtime con dos sesiones solapadas; sin identidad de sesión, cobertura `parcial`.
- **Verificación**:
  - `python -m pytest -q agent-kits/shared/test_usage_meter_runtimes.py -k "sesiones_simultaneas"` → `passed` (rojo antes: la suma de las dos ventanas duplica los eventos solapados)
  - `python -m pytest -q -n 3 agent-kits/shared/test_usage_meter.py agent-kits/shared/test_usage_meter_runtimes.py agent-kits/shared/test_usage_meter_task_states.py` → sin regresiones
  - `python agent-kits/shared/usage-meter.py --help` → exit 0

**Criterios de aceptación**

- [x] Con `CODEX_THREAD_ID` la ventana incluye solo los eventos de esa sesión y sus subagentes.
- [x] Con varias sesiones y sin identidad, el resultado declara `tokens_cobertura: parcial` y atribución por proyecto, y no se publica como `completa`.
- [x] El mismo criterio vale para OpenCode (test).
- [x] La degradación no bloquea el ciclo (`fuente: estimado` con aviso).

**Subtareas**

- [x] RED: dos sesiones solapadas en el mismo directorio (Codex y OpenCode)
- [x] Vincular la ventana a la sesión
- [x] Cobertura parcial en `_procedencia` y aviso
- [x] Test por runtime

**Notas**: Grado reajustado: Minor (auditoría: Important).
- Decisión (identidad): `start` guarda en el marcador `sesion` = `CLAUDE_CODE_SESSION_ID` (Claude) o `CODEX_THREAD_ID` (Codex), validada `[A-Za-z0-9][A-Za-z0-9_-]{0,127}`; `close` usa la del marcador y, si falta (marcador anterior), la del entorno. Nueva clave plana `tokens_atribucion` (`agente` · `sesion` · `proyecto`; `null` sin medida) y `tokens_cobertura: parcial` cuando la atribución es ambigua.
- Decisión (Codex): cada rollout aporta `(sesión, padre)`: `session_meta.payload.id` (o el UUID del nombre) y `source.subagent.thread_spawn.parent_thread_id`; se guardan en el cursor para no reabrir ficheros sin cambios (un cursor antiguo sin `sesion` se relee una vez). Con identidad localizada cuentan el hilo y sus descendientes (cualquier profundidad); identidad no localizada → atribución por proyecto y `parcial`; sin identidad, más de un árbol de sesiones con uso en la ventana → `parcial`. Formato de `thread_spawn` tomado del protocolo de Codex sin poder contrastarlo con un rollout real (prohibido leer los del usuario): si no aparece, el subagente cuenta como sesión aparte (con identidad se excluye; sin ella, `parcial`).
- Decisión (OpenCode): no hay identidad de sesión en el entorno; se agrupa por `session_v2.parent_id` (o `parentID`) si la columna existe y, si no, cada sesión es su árbol. Más de un árbol → `parcial` con aviso.
- Decisión (Claude, el caso de esta iniciativa): el dueño de la ventana es el transcript con un `tool_use` de shell (`input.command`, nunca el `prompt` de un Agent) que ejecuta `usage-meter … start … --artefacto <clave>` (clave exacta, no prefijo), con la marca de tiempo más cercana antes de `inicio + 60 s`; se busca en los 256 KiB previos al offset y en la ventana. Dueño subagente → solo su transcript (`agente`); dueño la sesión principal → su carpeta entera (`sesion`, el lote del orquestador). Sin dueño: la sesión declarada (`sesion`, `parcial` si dos subagentes con uso se solapan en el tiempo) o el proyecto (`parcial` con dos sesiones). La clave escrita como variable (`--artefacto "$K"`) no se reconoce: degrada a sesión/proyecto con su cobertura real.
- Tests ajustados: `test_resumed_sessions` (el «sibling» pasa a ser subagente del hilo: con o sin `CODEX_THREAD_ID` sigue `completa`), `test_cold_history_warns_and_includes_thread` (con identidad solo cuenta el hilo: `respuestas == 1`, `parcial` por el histórico sin índice) y `test_procedencia_medida_completa_con_subagente_y_tarifa` (el subagente vive bajo la carpeta de SU sesión, como en Claude Code). Fixture autouse en `test_usage_meter.py` y `delenv` en el de runtimes: la identidad del runtime que lanza pytest no filtra los transcripts sintéticos. `test_codex_sesiones_simultaneas_idle_thread_degrades_to_estimate` se añadió en el GREEN (criterio 4).

- **Evidencia** (RED `fa0f942`, GREEN `9b94fd0`, 2026-12-08, Windows, salida real de la `Verificación`; datos solo sintéticos con HOME y transcripts de `tmp_path`):
  - `python -m pytest -q agent-kits/shared/test_usage_meter_runtimes.py -k "sesiones_simultaneas"` → `15 passed, 20 deselected` (en RED: `14 failed`, todos por `AssertionError`).
  - `python -m pytest -q -n 2 agent-kits/shared/test_usage_meter.py agent-kits/shared/test_usage_meter_runtimes.py agent-kits/shared/test_usage_meter_task_states.py` → `138 passed`.
  - `python agent-kits/shared/usage-meter.py --help` → exit 0.
  - Suites vecinas (`-n 2`): `test_implementer_core`, `test_console_encoding`, `test_worklog`, `test_dashboard`, `test_doctor`, `test_progress_report`, `test_ledger_write_transitions`, `test_context_footprint`, `test_source_snapshot` → `1283 passed, 2 skipped`.
  - `python scripts/lint_plugin.py` → `0 errores · 16 avisos` (los mismos); `scope-check.py --base b22dcba` → exit 0.
  - Medición real de esta tarea con el código nuevo: `tokens_atribucion: agente`, `transcripts_leidos: 1` (antes, el mismo cierre habría sumado los transcripts del orquestador y del implementer paralelo de T-09).

- **Fix1** (filas 1-7 de la revisión intento 1; RED `39d6c70`, GREEN `74b6381`, 2026-12-08):
  - Decisión (fila 1): la sesión principal dueña de la ventana con dos o más subagentes que se solapan en el tiempo → `parcial` con aviso, la misma regla que sin dueño. Se descarta excluir subagentes: nada en el transcript de un subagente lo ata a la clave (el `prompt` del Agent no cuenta y puede citar varias), así que excluir podría restar en silencio el trabajo del propio implementer; `parcial` no inventa. Un solo subagente a la vez sigue `completa` (orquestador + implementer secuencial).
  - Decisión (fila 2): causa en el código, no en la huella: la puerta de egress leía `_sesion_declarada("claude", …)` como «ejecutable claude» y `(?:\.py)` de la regex como cita de script. Ahora la llamada no lleva el literal (`_sesion_marcador`/`_sesion_entorno(runtime)`) y la regex usa `[.]py`; sin red ni procesos nuevos, la huella no cambia.
  - Decisión (filas 4-5): `close` solo atribuye con la identidad del marcador; la del entorno solo detecta un relevo. Marcador sin `sesion`: dueño por transcript o, sin él, proyecto (`parcial` con varias sesiones), como antes de T-11; en Codex el `CODEX_THREAD_ID` de quien cierra sigue localizando el rollout activo (comportamiento T-40), sin filtrar. Si la sesión que cierra no es la del marcador (o la del dueño, con marcador antiguo) → aviso «relevo entre sesiones» y `parcial`; cuenta la que abrió.
  - Decisión (fila 6): `start` y `--artefacto <clave>` en la misma orden: entre ambos, `[^\r\n;&|]*?` (sin `&&`, `;`, `|` ni salto de línea) y sin `re.S`.
  - Decisión (fila 7): Codex cuenta `transcripts_leidos` por sesión incluida; con identidad avisa de las sesiones excluidas y, si ningún rollout trae `thread_spawn` y hay más de un hilo con uso, `parcial`.
  - Test ajustado: `test_cold_history_warns_and_includes_thread` vuelve a la semántica previa a T-11 (marcador sin `sesion`: `respuestas == 2`, `proyecto`, `parcial`).
  - `python -m pytest -q agent-kits/shared/test_usage_meter_runtimes.py -k "sesiones_simultaneas"` → `26 passed, 20 deselected`.
  - `python -m pytest -q -n 2 agent-kits/shared/test_usage_meter.py agent-kits/shared/test_usage_meter_runtimes.py agent-kits/shared/test_usage_meter_task_states.py` → `149 passed`.
  - `python agent-kits/shared/usage-meter.py --help` → exit 0.
  - `python -m pytest -q tests/test_hook_network_egress.py` → `91 passed` (antes: `4 failed`).
  - Sondas del revisor (HOME y transcripts sintéticos): P2b `10210 sesion parcial` con aviso de subagentes simultáneos; P3 `700 sesion parcial` (relevo; antes 30 `completa`); P4 `200 sesion parcial` (relevo); P6 `100 agente completa` (antes 1000); P1, re-close y lente C sin cambios; Codex `leidos 3` (antes 4) y sin `thread_spawn` `100 parcial` con aviso.
  - `python scripts/lint_plugin.py` → `0 errores · 16 avisos`; `scope-check.py --base b22dcba` → mis ficheros en alcance (el único fuera, `tests/test_recipe_once.py`, es trabajo en curso de T-10, sin comitear).

---


RED: `agent-kits/shared/test_usage_meter_runtimes.py -k sesiones_simultaneas (commit fa0f942)` falló con AssertionError: 14 failed (Codex con CODEX_THREAD_ID suma la sesion ajena: entrada 5123 != 123; OpenCode y Claude sin identidad dan completa en vez de parcial y no emiten tokens_atribucion; el subagente paralelo cuenta 61100 en vez de 100) · 2026-12-08.
RED: `agent-kits/shared/test_usage_meter_runtimes.py::test_codex_sesiones_simultaneas_idle_thread_degrades_to_estimate (test de 9b94fd0 sobre el código de fa0f942, en un scratch con git archive)` falló con AssertionError: 'medido' == 'estimado' (sin la atribución, el hilo inactivo toma el uso de la sesión ajena) · 2026-12-08.
RED: `agent-kits/shared/test_usage_meter_runtimes.py (fix1, commit 39d6c70)` falló con AssertionError: 11 failed (P2b completa en vez de parcial; marcador antiguo 30 != 700 y 30 != 730; relevo 200 completa sin aviso; start cruzando órdenes 1000 != 100 en los 4 separadores; Codex leidos 4 != 3 y, sin thread_spawn, leidos 2 != 1) más test_cold_history (1 != 2) · 2026-12-08.

## Fase 5 — Resolución de kits

**Estado**: completado · **Estimado**: 12h · **Real**: — · **Coste est.**: 608.83 € · **Tokens est.**: 1600k

RED: `agent-kits/shared/test_usage_meter_runtimes.py -k "una_sola_orden or otra_clave_seguido"` falló con 4 AssertionError en e5873c3 · 2026-12-08 (fix2 del orquestador, revisión intento 2, gap B1; GREEN en el commit siguiente: 237 passed con egress).

### T-10 — Resolución de kits: un único preámbulo que respete `SHAREDKIT` (hallazgo 21)

- **Descripción**: `quick-implement` propaga `SHAREDKIT` al subagente pero su propia receta (`skills/quick-implement/SKILL.md:21`) resuelve `CLAUDE_PLUGIN_ROOT` → `$PWD` → `find`, sin `SHAREDKIT`: con el bundle en un directorio personalizado y sin `CLAUDE_PLUGIN_ROOT` declara instalación parcial y detiene el ciclo. El problema es sistémico: solo los agentes llevan `case "$SHAREDKIT"`; **33 recetas** resuelven sin él (inventario del 2026-12-08): 9 comandos (`dev-cycle`, `doctor`, `pm-backlog`, `pm-cycle`, `retro`, `roadmap-brief`, `roadmap-status`, `setup`, `work-resume`), 20 skills o referencias (`adversarial-review`, `api-contract`, `changelog-sync`, `code-health`, `debug-root-cause`, `dependency-upgrade`, `knowledge-services`, `quick-implement`, `roadmap-dashboard`, `tdd`, `to-pdf`, `unit-tests`, tres referencias de `confluence-publish`, cuatro de `jira-sync` y una de `project-extensions`) y 4 ficheros de `agent-kits/` (`agent-kits/dev-cycle/references/phase3-subagents.md`, `agent-kits/evaluator/references/code-health.md`, `agent-kits/shared/README.md`, `agent-kits/shared/knowledge-check-governed.md`). Hay que fijar un preámbulo único `CLAUDE_PLUGIN_ROOT` → `SHAREDKIT` → `find` en las raíces, aplicarlo a todas y vigilarlo con un test.
- **Changelog**: Las recetas del plugin resuelven sus kits desde `SHAREDKIT` cuando está definido, sin declarar una instalación parcial.
- **Estado**: completado
- **Cerrada**: 2026-12-08
- **Tiempo humano**: est. 12h · real —
- **Tiempo IA (ejec.)**: est. 2.74h · real 0.50h (medido: 80k tok de salida, 185k de caché creada, 16,4M de caché leída, 5,34 €, clave `2026-11-24-auditoria-astra/T-10`, 32 min de reloj; atribución `agente`, cobertura completa)
- **Supervisión**: est. 0.69h (≈25 % IA) · real —
- **Previsión IA**: 1400k in / 200k out tok · 8.83 €
- **Dependencias**: T-12
- **Tipo**: docs
- **Archivos**: `agent-kits/shared/kit-resolution.md` (nuevo, fuente única del preámbulo), `commands/dev-cycle.md`, `commands/doctor.md`, `commands/pm-backlog.md`, `commands/pm-cycle.md`, `commands/retro.md`, `commands/roadmap-brief.md`, `commands/roadmap-status.md`, `commands/setup.md`, `commands/work-resume.md`, `skills/adversarial-review/SKILL.md`, `skills/api-contract/SKILL.md`, `skills/changelog-sync/SKILL.md`, `skills/code-health/SKILL.md`, `skills/debug-root-cause/SKILL.md`, `skills/dependency-upgrade/SKILL.md`, `skills/knowledge-services/SKILL.md`, `skills/quick-implement/SKILL.md`, `skills/roadmap-dashboard/SKILL.md`, `skills/tdd/SKILL.md`, `skills/to-pdf/SKILL.md`, `skills/unit-tests/SKILL.md`, `skills/confluence-publish/references/{publish-and-sync,pull,wizard}.md`, `skills/jira-sync/references/{create-and-writeback,destination-and-types,progress-sync,review-publish}.md`, `skills/project-extensions/references/verify-inventory.md`, `agent-kits/dev-cycle/references/phase3-subagents.md`, `agent-kits/evaluator/references/code-health.md`, `agent-kits/shared/README.md`, `agent-kits/shared/knowledge-check-governed.md`, `tests/test_plugin_root_resolution.py`, `docs/CONVENTIONS.md` (regla 5), `docs/en/CONVENTIONS.md`, `docs/agents/CONTRACTS.md`, `docs/TOKEN-EFFICIENCY.md`, `docs/en/TOKEN-EFFICIENCY.md`, `evals/cases/**`, `interop/**` (regenerado: `commands/` tocados), `agents/{analyst,architect,documenter,evaluator,implementer,knowledge-curator,nemesis,planner,qa,reviewer}.md` y `agent-kits/shared/capability-check.md` (nota T-10: pasan a la forma corta del preámbulo único, −41 caracteres cada uno; sin ellos habría dos preámbulos), `tests/test_recipe_once.py` (nota T-10: la consulta de `$SHAREDKIT` del preámbulo no cuenta como uso de la variable)
- **Runtimes**: Tarea transversal a los tres runtimes: el orden `CLAUDE_PLUGIN_ROOT` → `SHAREDKIT` → `find` en las seis raíces (`.claude`/`.codex`/`.opencode`, proyecto y usuario) debe valer en cada uno; `test_plugin_root_resolution.py` se amplía con un caso por runtime. Regenerar `interop/` y pasar las puertas de tokens: la fuente única evita crecer el texto repetido.
- **Verificación**:
  - `python -m pytest -q tests/test_plugin_root_resolution.py -k "sharedkit_antes_de_find"` → `passed` (rojo antes: la receta de `quick-implement` sin `CLAUDE_PLUGIN_ROOT` ni raíces convencionales falla)
  - `python -m pytest -q tests/test_plugin_root_resolution.py tests/test_export_interop.py` → verde
  - `git grep -lE 'maxdepth [0-9]+ -path' -- commands skills agent-kits | xargs grep -L 'SHAREDKIT'` → vacío (o solo la lista blanca del test)
  - puertas de runtimes y de tokens (cabecera) → verde: la vía rápida no pierde su margen ≥ 6.000 y `--diet-check` sin párrafos perdidos


RED: `python -m pytest -q tests/test_plugin_root_resolution.py -k "sharedkit or preambulo"` (commit 99ce89e) falló con AssertionError: 9 failed (falta `kit-resolution.md`; `quick-implement` deja `DEVCYCLE` vacío con el bundle fuera de las raíces; cada receta del inventario, el comando de cada runtime y la receta PowerShell eligen la caché 10.1.0 del `find` en vez del kit inyectado) · 2026-12-08.

- Decisión (forma del preámbulo): `case "$SHAREDKIT" in /*|?:*) R="${R:-${SHAREDKIT%/*/*}}";; esac;` en vez de la de los agentes (`[ -z "$R" ] && [ -f "$SHAREDKIT/${M##*/}" ] && …`). Misma semántica: solo sin raíz y solo absoluto (gap 10 de T-19); el marcador lo comprueba el `[ -f "$R/$M" ]` que sigue, y un `SHAREDKIT` inválido cae al `find`. Son 65 caracteres por receta en vez de 106; los 10 agentes y `capability-check.md` pasan a ella para que haya un único preámbulo (−41 cada uno).
- Decisión (variante de desarrollo): la consulta va antes de `[ -f "$PWD/$M" ] && R="$PWD"`, así que en el repo del plugin sigue ganando la copia de trabajo (`test_en_el_propio_repo_gana_la_copia_de_trabajo`).
- Decisión (tamaño): seis recetas repetidas en la misma skill o referencia se funden (`adversarial-review`, `tdd`, `dependency-upgrade`: dos en una; `publish-and-sync.md`: tres en una al inicio de «Publicar»; `pull.md`: dos en una, con el aviso de que las variables no sobreviven entre llamadas de Bash), el README del kit cita el fragmento en vez de copiarlo (sigue en el inventario como puntero; el test lo comprueba) y las introducciones que reexplicaban la regla 5 pasan a una línea que cita `kit-resolution.md`. `context-footprint.py` sobre las 33 piezas: 311.976 → 311.925 caracteres (−51; +244 en las de entrada, −295 en las referencias). El fragmento (3.371) solo se lee para escribir o revisar una receta.
- Decisión (PowerShell): la receta de `/dev-cycle` añade `if (!$R -and $SHAREDKIT -match '^(/|\w:)') { $R = Split-Path (Split-Path $SHAREDKIT) }` tras la variante de desarrollo; la línea siguiente ya descarta una raíz sin marcador.
- Decisión (evals): no hay pieza nueva (el fragmento no es skill ni comando), así que no hay casos de activación que añadir.
- Nota (`--diet-check` HEAD): los únicos «párrafos perdidos» de las 12 skills son las líneas de receta reescritas y dos introducciones sustituidas por la cita del fragmento (`knowledge-services`, `roadmap-dashboard`); su contenido (seis raíces, nada de rutas fijas) vive en `kit-resolution.md`.
- **Evidencia** (RED `99ce89e`, GREEN `a040c4f`, 2026-12-08, Windows, salida real de la `Verificación`):
  - `python -m pytest -q tests/test_plugin_root_resolution.py -k "sharedkit_antes_de_find"` → `8 passed, 20 deselected in 20.27s` (exit 0; incluye los 3 de PowerShell, ejecutados con `pwsh`).
  - `python -m pytest -q tests/test_plugin_root_resolution.py tests/test_export_interop.py` (con las 3 suites nativas de la puerta de runtimes) → `169 passed, 1 skipped in 169.59s` (exit 0).
  - `git grep -lE 'maxdepth [0-9]+ -path' -- commands skills agent-kits | xargs grep -L 'SHAREDKIT'` → vacío.
  - `python scripts/export-interop.py --check` → `84 ficheros al día`.
  - Tokens: `test_context_footprint.py`, `test_source_snapshot.py`, `test_skill_size.py`, `test_outbox_red_line_and_published_figures.py`, `test_repo_rules_out_of_agents.py`, `test_recipe_once.py`, `test_quick_path_gates.py`, `test_export_skills.py` → verdes (`355 passed, 2 skipped` en la tanda, y `7 passed` en la de cifras tras actualizar TOKEN-EFFICIENCY ES/EN). Vía rápida: ahorro 7.710 (≥ 6.000); `agents/evaluator.md` 14.990 caracteres; `skills/adversarial-review/SKILL.md` 17.103 (193 líneas).
  - `node --test tests/opencode-plugin.test.mjs tests/codex-native-install.test.mjs tests/installer.test.mjs tests/hook-runtime.test.mjs` → en Windows, juntos, no terminan en 580 s (exit 124); por separado `opencode-plugin` y `codex-native-install` → exit 0. `installer` y `hook-runtime` quedan para Linux (T-10 no toca `.mjs`, `install/` ni `hooks/`).
  - `python scripts/lint_plugin.py` → `10 agentes · 0 errores · 16 avisos` (los mismos 16); `python evals/check.py` → `0 errores`.

**Criterios de aceptación**

- [x] Existe una fuente única del preámbulo; cada receta la referencia con una línea, no la copia entera.
- [x] Con `SHAREDKIT` válido y sin `CLAUDE_PLUGIN_ROOT` ni copia en las raíces, las recetas resuelven el comando desde el kit inyectado.
- [x] El test enumera las 33 recetas del inventario y falla si una receta nueva resuelve sin el preámbulo.
- [x] Los tres runtimes conservan sus raíces; el tamaño de las piezas tocadas no aumenta de forma neta (medido con `agent-kits/shared/context-footprint.py`: tamaño de fichero, no consumo facturado).

**Subtareas**

- [x] RED: el caso `SHAREDKIT`-solo para `quick-implement`
- [x] Redactar `agent-kits/shared/kit-resolution.md`
- [x] Sustitución mínima en las 33 recetas (comandos, skills y referencias, `agent-kits/`)
- [x] Ampliar el test y los casos de `evals/`
- [x] Regenerar `interop/` y medir tokens

**Notas**: Grado reajustado: Minor (sistémico). Va al final porque toca 9 comandos y 20 skills que otras tareas también editan (`adversarial-review`, `jira-sync`, `knowledge-services`). Patrón a reflejar: el `case "$SHAREDKIT"` de los agentes (p. ej. `agents/planner.md`). Inventario de 2026-12-08 con `git grep -lE 'maxdepth [0-9]+ -path'` sin `case "$SHAREDKIT"`; antes se estimaban 17. Si el revisor lo pide, se parte por comandos / skills.

RED: `tests/test_recipe_once.py` falló con 2 AssertionError en 7081377 · 2026-12-08 (fix1 del orquestador, revisión intento 1, gaps A1 y B1; GREEN en 9c9620f: 217 passed en las puertas).

## Revisión de dos lentes — intento 1: Fase 0 (T-12) — tests desacoplados de los ledgers reales (T-12)

**Veredicto del plugin**: gaps (T-12)

Lentes: A+B (Opus, contexto fresco) sobre `b22dcba..f237f85` y la parte de estado de `9c9aad8`. C y D no aplican: el diff es de tests y fixtures, sin código de producción. Verificación en Linux (réplica de CI, orquestador): `15081 passed`, `1 failed`. Las 11 copias tienen el mismo blob que sus originales; las aserciones no cambian y caen 5 `skip`. C1-C4 ✓, C5 ✗. Resultado: 0 Critical, 4 Important, 4 Minor.

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Important | C5 no se cumple: `test_cifras_medidas` (en la lista blanca solo por un ledger «doc») mide las cifras `base_*` sobre el corpus vivo vía `changelog-sync`. Con las 72 carpetas renombradas caen 48 tests suyos y 70 de `test_roadmap_index`; la Evidencia decía «ninguno por el roadmap» (A, sonda) | T-12 | corregido en fix1 (`eb8fdaf`/`c1077a4`; verificado en el intento 2) | `tests/test_cifras_medidas.py:103`; `tests/test_no_real_ledger_coupling.py:52-53` |
| 2 | Important | La línea de autorización seguía diciendo «Ninguna todavía: el plan está en `borrador`» tras el OK de `9c9aad8`, y no registraba que T-12 se implementó antes del OK (A) | T-12 | corregido (orquestador, 2026-12-08; en el commit de esta traza) | `tasks.md` (Autorización) |
| 3 | Important | La exención por temporal se aplica a toda la línea, comentarios incluidos. No caza `shutil.copy(ROOT/"docs/roadmap/<slug>/tasks.md", tmp_path/…)`, `copytree`, `write_text(…read_text())`, `cpSync(…, tmpdir())` en `.mjs`, ni una lectura real con `# tmp` detrás (B) | T-12 | corregido en fix1 (`eb8fdaf`/`c1077a4`; verificado en el intento 2) | `tests/test_no_real_ledger_coupling.py:155-159,174` |
| 4 | Important | CI rojo en Linux: `tests/test_project_extensions_skill.py::test_ninguna_pieza_cita_ya_plugin_dev` no excluye `tests/fixtures/ledger-copies/`, que son historia (orquestador) | T-12 | corregido en fix1 (`eb8fdaf`/`c1077a4`; verificado en el intento 2) | `tests/test_project_extensions_skill.py:175` |
| 5 | Minor | `evals/test_evals.py` no entra en el recorrido de la guardia aunque CI lo ejecuta; en los `.mjs` solo se detectan slugs, no la raíz `docs/roadmap` (B) | T-12 | corregido en fix1 (`eb8fdaf`/`c1077a4`; verificado en el intento 2) | `tests/test_no_real_ledger_coupling.py:169-182` |
| 6 | Minor | La raíz del corpus solo se reconoce en algunas formas: no caza `ROOT.glob("docs/roadmap/*")`, `joinpath`, `ROOT_DIR`, `Path("docs/roadmap")` relativo ni `--root=docs/roadmap` (B) | T-12 | deuda aceptada (criterio de cierre del usuario, 2026-11-20) | `tests/test_no_real_ledger_coupling.py:31-33,117-137` |
| 7 | Minor | La lista blanca es por (fichero, clave), no por línea: una lectura nueva en un fichero ya permitido no falla (B) | T-12 | deuda aceptada (criterio de cierre del usuario, 2026-11-20) | `tests/test_no_real_ledger_coupling.py:209` |
| 8 | Minor | Las pruebas de registro de iniciativas cerradas (`test_dev_cycle_dataset_is_closed_as_superseded_with_a_pointer`, `test_deuda_de_recover_registrada_en_su_ledger`, `test_ledger_records_verification`…) leen una copia fija y ya no pueden fallar (A y B, fuera de lente) | T-12 | deuda aceptada (criterio de cierre del usuario, 2026-11-20); consecuencia aceptada del desacoplamiento (registros cerrados) | `tests/fixtures/ledger-copies/README.md` |

## Revisión de dos lentes — intento 1: Fase 1 (T-01) — qa-gate: recuentos desde results[] y flaky por identidad completa (T-01)

**Veredicto del plugin**: gaps (T-01)

Lentes: A+B (Opus, contexto fresco, en un solo agente por el límite de dos en paralelo) sobre `364eae7` y `e84d9e8`. C y D no aplican: es un script de veredicto local, sin red ni datos de usuario. C1-C5 ✓: `tests/test_qa_gate.py` da 18 passed y `scope-check` no deja nada fuera de alcance; los casos históricos 8 y 9 se ajustan por C1 sin relajar ninguna puerta. Resultado: 0 Critical, 1 Important, 3 Minor (todos al fix1).

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Important | `outcome_playwright` cuenta un `skipped` no final como fallo cuando `expectedStatus` ≠ `skipped`. Playwright (`computeTestCaseOutcome`) lo ignora. En modo serial con reintentos (A=[failed,passed], B=[skipped,passed]), Playwright emite `flaky 1` y el gate calcula 2: «stats incoherente» y NO-VERDE sin salida, aunque los flaky estén justificados (B) | T-01 | corregido en fix1 (`86e0ca1`/`88c6ab3`; verificado en el intento 2) | `agent-kits/qa/qa-gate.py:80` |
| 2 | Minor | El prompt del agente (`agents/qa.md:89`) sigue diciendo que la clave de `flaky-justify.json` es el título y que el verde es «0 failed, 0 flaky sin justificar», sin la coherencia de `stats`; contradice la conducta y `docs/agents/qa.md` (A) | T-01 | corregido en fix1 (`86e0ca1`/`88c6ab3`; verificado en el intento 2); `agents/qa.md` entra en `Archivos` y se regenera interop | `agents/qa.md:89` |
| 3 | Minor | C2 pide rechazar `stats` ausente; el gate solo avisa «ausente» y da VERDE (A) | T-01 | corregido en fix1 (`86e0ca1`/`88c6ab3`; verificado en el intento 2): se rechaza (falla cerrado, como pide C2; el reporter JSON de Playwright siempre lo emite) | `agent-kits/qa/qa-gate.py:213-214` |
| 4 | Minor | Con `--repeat-each`, dos ejecuciones comparten identidad y una justificación sale ambigua frente a sí misma: NO-VERDE (falla cerrado) (B) | T-01 | corregido en fix1 (`86e0ca1`/`88c6ab3`; verificado en el intento 2) | `agent-kits/qa/qa-gate.py:99,136` |

## Revisión de dos lentes — intento 2: Fase 1 (T-01) — verificación del fix1 (T-01)

**Veredicto del plugin**: limpio

Lentes: A+B (Opus, contexto fresco, en un solo agente) sobre el fix1 (`86e0ca1`, `88c6ab3`). Filas 1-4 del intento 1 ✓:
- `outcome_playwright` coincide con `computeTestCaseOutcome` en todas las secuencias de hasta 4 resultados con cada `expectedStatus`, y `clasificar` nunca es más permisivo (B, fuerza bruta: 0 discrepancias);
- el prompt de `qa` explica la identidad y la coherencia de `stats`, y `export-interop --check` sale con exit 0;
- un informe sin `stats` da NO-VERDE;
- las repeticiones de `--repeat-each` no salen ambiguas.

`scope-check` no deja nada fuera de alcance ni criterios alterados. Resultado: 0 Critical, 0 Important, 2 Minor, los dos corregidos por el orquestador.

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Minor | El gap 2 del intento 1 (prompt de `qa`) se dio por corregido sin un test que lo nombre (`docs/CONSTITUTION.md:13`) (A) | T-01 | corregido (orquestador, 2026-12-08; RED `ab00a89`, GREEN `9c8b52c`): `test_el_prompt_de_qa_describe_la_identidad_del_flaky_y_la_coherencia_de_stats` | `agents/qa.md:90` |
| 2 | Minor | El fix1 mide la ambigüedad por `uid`, que solo usa `projectName`. Dos proyectos sin nombre (o con el nombre repetido) comparten `uid`, así que una justificación cubría los dos: VERDE falso, que antes del fix1 era NO-VERDE (B, reproducido) | T-01 | corregido (orquestador, 2026-12-08; RED `ab00a89`, GREEN `9c8b52c`): la ambigüedad se mide por (`uid`, `projectId`); la sonda `unnamed.py` da NO-VERDE y `brute.py`, 0 discrepancias | `agent-kits/qa/qa-gate.py:113-116,157-162` |

## Revisión de dos lentes — intento 2: Fase 0 (T-12) — verificación del fix1 (T-12)

**Veredicto del plugin**: gaps (T-12)

Lentes: A+B (Opus, contexto fresco, en un solo agente) sobre el fix1 (`eb8fdaf`, `c1077a4`, `15b5f62`). Filas 1, 3, 4 y 5 del intento 1 ✓:
- C5 rehecho con 72 carpetas renombradas y el plan en `aprobada`: `test_cifras_medidas` da 0 rojos y fuera de la lista blanca solo caen los 7 que ya fallan en el control sin `.git`;
- los 17 rojos de «testing/» cumplen C5 tal como está escrito: están en la lista blanca con la categoría que lo declara.

`scope-check` sale sin nada fuera de alcance ni criterios alterados. La Lente A no encuentra gaps. Resultado: 0 Critical, 1 Important (B), 0 Minor.

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Important | El fix1 abre un falso negativo que el intento 1 sí cazaba. `_variables_temporales` junta las asignaciones de todos los ámbitos del fichero e ignora parámetros, `for`, `with` y `AnnAssign`: con un `root = tmp_path / "r"` en un test, cualquier `root` del fichero cuenta como temporal, incluido `def _leer(root)` llamado con `ROOT`. En `.mjs` pasa lo mismo con `const dir = mkdtempSync(…)`. Hay 102 ficheros expuestos (B, reproducido contra `f237f85`) | T-12 | corregido en fix2 (`3338c3b`/`21adfef`; verificado en el intento 3) | `tests/test_no_real_ledger_coupling.py:143-157,281-288` |

## Revisión de dos lentes — intento 3: Fase 0 (T-12) — verificación del fix2 (T-12)

**Veredicto del plugin**: limpio

Lentes: A+B (Opus, contexto fresco, en un solo agente) sobre el fix2 (`3338c3b`, `21adfef`). La fila 1 del intento 2 queda ✓: la exención por temporal se decide por ámbito en Python y en `.mjs`, y las sondas del intento 2 detectan. La entrada nueva `test_task_brief.py:887` es un recorrido real del corpus. El inventario de `230fdbb` frente a `21adfef` solo difiere en ella. `scope-check` no deja nada fuera de alcance; el gap tiene su test (constitución, línea 13) y ninguna puerta se relaja. El detector tarda 6,6-7,0 s sobre 115 ficheros, asumible. Resultado: 0 Critical, 0 Important, 4 Minor.

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Minor | El Inventario (C1) seguía diciendo «11 de corpus» y no listaba `test_task_brief.py:887` (A) | T-12 | corregido (orquestador, 2026-12-08; en el commit de esta traza) | `tasks.md` (T-12, Inventario) |
| 2 | Minor | La línea RED del fix2 decía «5 `.mjs`»; fallaban 4 (A) | T-12 | corregido (orquestador, 2026-12-08; en el commit de esta traza) | `tasks.md` (T-12, RED fix2) |
| 3 | Minor | El ancla `*` derivada ignora la exclusión de `fixtures/`: `BASE = ROOT / "tests" / "fixtures" / "p"` y luego `(BASE / "docs" / "roadmap").glob(…)` da `*`. No ocurre hoy en el repo (B) | T-12 | deuda aceptada (criterio de cierre del usuario, 2026-11-20) | `tests/test_no_real_ledger_coupling.py:208-211,410-411` |
| 4 | Minor | `_argumentos` empareja llamadas por nombre suelto, incluidos métodos de otros objetos (`subprocess.run(…, cwd=ROOT)` con un `def run(root)` propio da `*`). No ocurre hoy en el repo (B) | T-12 | deuda aceptada (criterio de cierre del usuario, 2026-11-20) | `tests/test_no_real_ledger_coupling.py:220-225,301-302` |

## Revisión de dos lentes — intento 1: Fase 1 (T-14) — registro estructurado de revisión y lector único (T-14)

**Veredicto del plugin**: gaps (T-14)

Lentes: A+B (Opus, contexto fresco, en un solo agente) sobre `5953e4b`, `2d71087` y `79b58bf`. C y D no aplican: son herramientas locales del ledger, sin red ni datos de usuario; B midió el rendimiento. C1-C6 ✓ en tests. La migración en seco da 0 aprobaciones recuperadas en 614 tareas. La copia de `jira-flow` es literal. «Indeterminada» nunca aprueba en writer, brief ni Jira. En 833 tareas de 89 ledgers ninguna gana Done (217 lo pierden por el endurecimiento declarado). El lector tarda ≤ 0,06 s en ledgers reales y 6 `record` simultáneos dejan una sola región. Resultado: 0 Critical, 3 Important, 3 Minor.

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Important | `_leer_registro` busca la valla `revision-registro` en el texto original de la sección: un ejemplo de registro citado dentro de otra valla (```` ```` ```` o `~~~`) se toma por el real y aprueba una tarea con un Important `pendiente` (`decision_revision` → `limpia`; Jira da Done con y sin kit) (B, reproducido) | T-14 | corregido en fix1 (`aabf68a`/`e43443a`; verificado en el intento 2) | `agent-kits/shared/ledger-lint.py:886-893` (y la copia de `jira-flow.py`) |
| 2 | Important | `ledger-archive --fases-cerradas` escribe «veredicto final: aprobado» con el criterio antiguo (`veredicto_ultima_revision`): una tarea `indeterminada` pasa a `limpia` (fuente archivo) tras archivar. Es un escritor de decisiones fuera del lector único (rompe C4 y C5) (B, reproducido) | T-14 | corregido en fix1 (`aabf68a`/`e43443a`; verificado en el intento 2) | `agent-kits/shared/ledger-archive.py:270-286` |
| 3 | Important | `validar_registro` acepta en silencio un registro cuyo `alcance` no coincide con las tareas de la cabecera de su sección: un registro de T-01 en la sección de T-02 supera un Important pendiente (B, fuera de lente, reproducido; el orquestador lo gradúa Important porque falla abierto en la puerta de aprobación) | T-14 | corregido en fix1 (`aabf68a`/`e43443a`; verificado en el intento 2) | `agent-kits/shared/ledger-lint.py:826-851` |
| 4 | Minor | `grado_de_celda` toma siempre el paréntesis como el grado anterior: «Minor (reclasificado a Important)» no bloquea y desactiva el aviso de recuento (B) | T-14 | corregido en fix1 (`aabf68a`/`e43443a`; verificado en el intento 2) | `agent-kits/shared/ledger-lint.py:751,763-780` |
| 5 | Minor | El recuento en palabras deja pasar «an Important», «a Critical», «trece Important» e «Important: dos» (B) | T-14 | corregido en fix1 (`aabf68a`/`e43443a`; verificado en el intento 2) | `agent-kits/shared/ledger-lint.py:752-761` |
| 6 | Minor | El contrato del registro no sirve a T-02 para exigir «C/D si `review-lens-select` las marcó»: C y D se declaran `no-aplica` sin la selección ni el rango del diff, con claves v1 cerradas (A) | T-14 | corregido en fix1 (`aabf68a`/`e43443a`; verificado en el intento 2) | `agent-kits/shared/ledger-lint.py:826-851` |

## Revisión de dos lentes — intento 1: Fase 2 (T-06) — scope-check: renombrados, rutas con espacios y presupuesto de llaves (T-06)

**Veredicto del plugin**: limpio

Lentes: A+B (Opus, contexto fresco, en un solo agente) sobre `1ba5c70`, `98e6bb9` y `32ee24a`. C y D no se lanzan: B cubrió las fronteras de seguridad de la puerta y midió el coste del tope (60 entradas de 1024 patrones se analizan en 0,33 s).
- **Lente A:** C1-C4 ✓, con un test por criterio, la Verificación y la línea `RED:` en el ledger, y sin puertas relajadas.
- **Lente B, sin defectos:** probó renombrados y copias con `renames=copies` (preparados, comiteados, en cadena y de solo mayúsculas), unicode con `core.quotepath`, ficheros sin seguimiento anidados y submódulos, y comparó con la versión de `b22dcba`. Ninguna sonda abre un falso negativo nuevo. `tamano_llaves` coincide con la expansión en 200.000 tokens aleatorios y en el recorrido exhaustivo de longitud ≤ 7. En los 70 ledgers reales, los patrones no cambian.
- **Llamante E12:** `coverage-check.py` no sufre ninguna regresión.

Nota de A: el criterio C4 dice «15 claves» y la salida tiene 17, igual en `b22dcba` y en HEAD; es texto del plan y el contrato no cambia.

Resultado: 0 Critical, 0 Important, 0 Minor.

## Revisión de dos lentes — intento 2: Fase 1 (T-14) — verificación del fix1 (T-14)

**Veredicto del plugin**: limpio

Lentes: A+B (Opus, contexto fresco, en un solo agente) sobre el fix1 (`aabf68a`, `e43443a`, `e7e4e3b`). Filas 1-6 del intento 1 ✓:
- el registro solo cuenta en el nivel superior;
- el archivado usa el lector único y no archiva una fase con tareas `indeterminada` (decisión aceptada; quedan 174 tareas históricas sin archivar hasta una revisión posterior);
- el alcance tiene que coincidir con la cabecera;
- la reclasificación «X (reclasificado a Y)» cuenta Y;
- el recuento en palabras se lee;
- el registro lleva la `seleccion`.

Ningún escritor de decisiones queda fuera del lector único. La copia de `jira-flow` es literal y TOKEN-EFFICIENCY ES/EN publica la cifra (33 passed). `scope-check` no deja nada fuera de alcance. La ampliación de v1 se acepta, pero su justificación era falsa: la rama sí estaba publicada. Resultado: 0 Critical, 0 Important, 3 Minor, los tres corregidos por el orquestador.

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Minor | Regresión del fix1 que falla cerrado: el cero escrito («Important: cero», «Critical: ninguno», «Important: none») y el markdown tras `Grado:` («**Important:** 1») dejaban la tarea `indeterminada` (B) | T-14 | corregido (orquestador, 2026-12-08; RED `0152b58`, GREEN `ef83807`) | `agent-kits/shared/ledger-lint.py:774,824` |
| 2 | Minor | «a» contaba uno también como preposición castellana («subido de Minor a Important») y dejaba la tarea `indeterminada`; falla cerrado (B) | T-14 | corregido (orquestador, 2026-12-08; RED `0152b58`, GREEN `ef83807`): «a»/«an» solo cuentan al inicio de una cláusula | `agent-kits/shared/ledger-lint.py:762` |
| 3 | Minor | «dos críticos» y «un crítico» fallaban abierto: con solo filas Minor la tarea salía `limpia` y Jira daba Done (B) | T-14 | corregido (orquestador, 2026-12-08; RED `0152b58`, GREEN `ef83807`): `Cr[ií]tic[oa]s?` declara Critical | `agent-kits/shared/ledger-lint.py:774` |

## Revisión de dos lentes — intento 1: Fase 2 (T-08) — consola: caché por firma del ledger (T-08)

**Veredicto del plugin**: limpio

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-08"],"hallazgos":[{"correccion":"b4fd4e3/97d3c4e","estado":"corregido","evidencia":"docs/PLUGIN-PANEL.md:5","gap":"la doc decia que el sondeo no relee el ledger; lo lee para el hash","grado":"Minor","id":"H1","origen":["A"],"reclasificado_desde":null,"tareas":["T-08"]},{"correccion":"b4fd4e3/97d3c4e","estado":"corregido","evidencia":"skills/plugin-panel/scripts/console_service.py:93","gap":"un error transitorio de lectura quedaba en cache hasta 60 s","grado":"Minor","id":"H2","origen":["B"],"reclasificado_desde":null,"tareas":["T-08"]},{"correccion":"b4fd4e3/97d3c4e","estado":"corregido","evidencia":"skills/plugin-panel/scripts/console_service.py:88-94","gap":"proyeccion de un contenido intermedio guardada con la firma anterior","grado":"Minor","id":"H3","origen":["B"],"reclasificado_desde":null,"tareas":["T-08"]}],"id":"R1:T-08","intento":1,"lentes":{"A":"hallazgos","B":"hallazgos","C":"no-aplica","D":"sin-hallazgos"},"registro":"revision","resultado":{"T-08":"limpia"},"seleccion":{"C":{"marcada":false,"motivo":"sin superficie de seguridad: cache local de respuestas ya saneadas"},"D":{"marcada":true,"motivo":"tarea de rendimiento (criterio del orquestador)"},"rango":"b22dcba..c897f3d"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Minor | la doc decia que el sondeo no relee el ledger; lo lee para el hash (A) | T-08 | corregido: b4fd4e3/97d3c4e | docs/PLUGIN-PANEL.md:5 |
| 2 | Minor | un error transitorio de lectura quedaba en cache hasta 60 s (B) | T-08 | corregido: b4fd4e3/97d3c4e | skills/plugin-panel/scripts/console_service.py:93 |
| 3 | Minor | proyeccion de un contenido intermedio guardada con la firma anterior (B) | T-08 | corregido: b4fd4e3/97d3c4e | skills/plugin-panel/scripts/console_service.py:88-94 |

Selección (`review-lens-select`, `b22dcba..c897f3d`): C no marcada · D marcada.
Lentes: A con hallazgos · B con hallazgos · C no aplica · D sin hallazgos. Resultado: 0 Critical, 0 Important, 3 Minor. Por tarea: T-08 limpia.
<!-- fin del registro de revisión -->

Lentes: A+B+D (Opus, contexto fresco, en un solo agente) sobre `73a21b4`, `b236a51` y `c897f3d`. D se lanza porque la tarea es de rendimiento.
- **Lente A:** C1-C4 ✓, con un test por criterio, la Verificación y la línea `RED:` en el ledger. No toca interop.
- **Lente B:** un ledger borrado, sustituido por un directorio o con bytes inválidos nunca sirve la entrada vieja. Un rename atómico con el mismo tamaño y mtime invalida la entrada. 8 hilos × 4000 operaciones no dan errores. No se cruzan workspaces ni iniciativas. Se respetan los topes. Un acierto sale igual de saneado que una respuesta fresca.
- **Lente D, sin gaps:** el sondeo con un ledger de 250 KB pasa de 131-185 ms a 11-23 ms (de un 6,4-8,8 % a un 0,6-1,1 % de un núcleo). El hash cuesta 0,22 ms, el 1,8 % de la firma.

Resultado: 0 Critical, 0 Important, 3 Minor, los tres corregidos por el orquestador.

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Minor | La documentación decía que un sondeo sin cambios «no vuelve a leer ni proyectar el ledger»; sí lo lee entero, para el hash (A) | T-08 | corregido (orquestador, 2026-12-08; RED `b4fd4e3`, GREEN `97d3c4e`): PLUGIN-PANEL ES/EN corregido | `docs/PLUGIN-PANEL.md:5`, `docs/en/PLUGIN-PANEL.md:5` |
| 2 | Minor | Un error transitorio de la proyección (`sin_lectura` por un bloqueo de antivirus u OneDrive, con firma válida) quedaba guardado hasta 60 s; antes de T-08 se recuperaba en el sondeo siguiente (B) | T-08 | corregido (orquestador, 2026-12-08; RED `b4fd4e3`, GREEN `97d3c4e`): los estados transitorios no se guardan | `skills/plugin-panel/scripts/console_service.py:93` |
| 3 | Minor | La firma solo se tomaba antes de proyectar: con A→B→A y el mismo `mtime_ns`, la proyección de B quedaba guardada con la firma de A (B) | T-08 | corregido (orquestador, 2026-12-08; RED `b4fd4e3`, GREEN `97d3c4e`): se guarda solo si la firma sigue igual tras proyectar | `skills/plugin-panel/scripts/console_service.py:88-94` |

## Revisión de dos lentes — intento 1: Fase 1 (T-02) — verdict limpio con evidencia de las lentes y Cerrada vigente (T-02)

**Veredicto del plugin**: gaps (T-02)

Lentes: A+B (Opus, contexto fresco, en un solo agente) sobre `5056a78`, `948898a` y `f1f5e3d`. A ✓ en C1-C5: `verdict limpio` exige el registro y las lentes que tocan; la regla tiene una sola fuente (§6) con un puntero en `classic-flow`; FLOWS y TOKEN-EFFICIENCY ES/EN están al día (17.431, medido); interop da 84 al día; `scope-check` no deja nada fuera de alcance y la Verificación da 220 passed. B comprobó sin defecto: un registro de otro intento da `invalid_record`; `handoff` y `--new-cycle-ok` no cierran; `Cerrada` se retira al reabrir. Resultado: 0 Critical, 1 Important, 2 Minor.

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Important | `reconcile` cierra una tarea sin registro de lentes: lee una decisión `limpia` de una traza solo en prosa (fuente `prosa`) y escribe `completado` y `Cerrada`. Es la salida obvia cuando `verdict` responde `review_record_missing`, y un test fija esa conducta (B, sondas 1 y 2) | T-02 | corregido en fix1 (`f0a2ede`/`67dd46d`; verificado en el intento 2): cerrar exige fuente `registro` o `archivo`; las tareas legadas ya `completado` no cambian | `agent-kits/shared/ledger-write.py:303-306`; `agent-kits/shared/test_ledger_write_transitions.py:1224-1229` |
| 2 | Minor | `state --state completado` cierra con solo las casillas aunque haya una revisión abierta sin registro; está documentado como corrección explícita, pero no remite a la regla de §6 (B) | T-02 | corregido en fix1 (`f0a2ede`/`67dd46d`; verificado en el intento 2) | `agent-kits/shared/ledger-write.py:411-412,666-667`; `agent-kits/shared/ledger-write.md:16-19` |
| 3 | Minor | Repetir `verdict limpio` sobre una sección anterior a T-02 que ya tiene `**Veredicto del plugin**: limpio` devuelve `review_record_missing` en lugar de exit 0 idempotente (`ledger-write.md:98`) (B) | T-02 | corregido en fix1 (`f0a2ede`/`67dd46d`; verificado en el intento 2) | `agent-kits/shared/ledger-write.py:262-267` |

## Revisión de dos lentes — intento 2: Fase 1 (T-02) — verificación del fix1 (T-02)

**Veredicto del plugin**: limpio

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-02"],"hallazgos":[{"correccion":"af9af02 y su GREEN","estado":"corregido","evidencia":"agent-kits/shared/ledger-write.py:439-441","gap":"state completado miraba solo la ultima seccion que menciona la tarea y una seccion posterior de otra tarea tapaba su revision abierta","grado":"Minor","id":"H1","origen":["B"],"reclasificado_desde":null,"tareas":["T-02"]}],"id":"R2:T-02","intento":2,"lentes":{"A":"sin-hallazgos","B":"hallazgos","C":"no-aplica","D":"no-aplica"},"registro":"revision","resultado":{"T-02":"limpia"},"seleccion":{"C":{"marcada":false,"motivo":"herramienta local del ledger, sin red ni datos de usuario"},"D":{"marcada":false,"motivo":"sin bucles de E/S nuevos"},"rango":"b22dcba..e64ea2b"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Minor | state completado miraba solo la ultima seccion que menciona la tarea y una seccion posterior de otra tarea tapaba su revision abierta (B) | T-02 | corregido: af9af02 y su GREEN | agent-kits/shared/ledger-write.py:439-441 |

Selección (`review-lens-select`, `b22dcba..e64ea2b`): C no marcada · D no marcada.
Lentes: A sin hallazgos · B con hallazgos · C no aplica · D no aplica. Resultado: 0 Critical, 0 Important, 1 Minor. Por tarea: T-02 limpia.
<!-- fin del registro de revisión -->

Lentes: A+B (Opus, contexto fresco, en un solo agente) sobre el fix1 (`f0a2ede`, `67dd46d`, `e64ea2b`). Filas 1-3 del intento 1 ✓:
- `reconcile` exige el registro de la última revisión o un puntero archivado;
- `state completado` se rechaza con la revisión abierta;
- el `verdict` repetido no hace nada solo sobre tareas ya cerradas.

Cada fila tiene su test, `scope-check` no deja nada fuera de alcance y la Verificación da 23 passed. B comprobó sin defecto: un intento posterior en prosa no se apoya en un registro anterior; una sección anónima escrita a mano no abre ninguna vía de cierre; `roadmap-sync` y `handoff` no escriben `completado`.

B encontró 1 Minor, que corrigió el orquestador (RED `af9af02`, GREEN en el commit siguiente). `state completado` miraba solo la última sección que *menciona* la tarea, así que una sección posterior de otra tarea que la citaba en una fila tapaba su revisión propia abierta. Ahora cualquier revisión abierta cuya cabecera nombra la tarea bloquea el cierre manual.

Resultado: 0 Critical, 0 Important, 1 Minor, corregido.

## Revisión de dos lentes — intento 1: Fase 3 (T-03) — instalador: escritura atómica sin pérdida de datos y desinstalación de OpenCode (T-03)

**Veredicto del plugin**: gaps (T-03)

Lentes: A+B+C (Opus, contexto fresco, en un solo agente) sobre `38c53f7`, `7a41c04` y `e0fe2e4`. C se lanza porque el instalador escribe en el HOME y en los proyectos del usuario.
- **Lente A:** C1-C5 ✓; INSTALL e INTEROP ES/EN al día.
- **Lente C, sin hallazgos:** el temporal creado con `wx` no sigue un enlace plantado y `rename` no escribe a través de un enlace (CWE-59/367); el nombre es `pid` + `randomUUID` (CWE-377); el temporal nace 0600 y se publica con el modo del original (CWE-732); el diff no añade superficie de path traversal (CWE-22).
- **Clave `plugins` de OpenCode:** se contrastó con el esquema y la documentación oficiales (https://opencode.ai/config.json, https://opencode.ai/docs/plugins/): es la correcta, y `plugin` está obsoleta.

Resultado: 0 Critical, 0 Important, 4 Minor.

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Minor | Al actualizar desde un instalador anterior a T-03, `listaCreada` queda en false y desinstalar deja `"plugins": []` aunque esa lista la creó el instalador: es el camino de todos los usuarios actuales (B, sonda) | T-03 | corregido en fix1 (`67e6c03`/`590e084`; verificado en el intento 2) | `install/install.mjs:2415,2819` |
| 2 | Minor | Ante un conflicto en `uninstall`, el aviso dice «vuelve a ejecutar uninstall», pero el manifiesto se borra justo después: repetir el comando ya no puede quitar `enabledPlugins` ni la clave TOML (Claude y Codex) (B, leído) | T-03 | corregido en fix1 (`67e6c03`/`590e084`; verificado en el intento 2) | `install/install.mjs:2754,2831-2840` |
| 3 | Minor | En win32, un original de solo lectura da EPERM en el rename y el error lo achaca a «otro proceso lo tiene abierto», cuando la causa es el atributo de solo lectura (B, sonda) | T-03 | corregido en fix1 (`67e6c03`/`590e084`; verificado en el intento 2) | `install/install.mjs:272` |
| 4 | Minor | La decisión sobre la clave `plugins` (fichero de un tercero) se cerró sin citar su documentación, como exige la Nota de T-03 (A) | T-03 | corregido en fix1 (`67e6c03`/`590e084`; verificado en el intento 2): se añade la cita de arriba a la Evidencia | `tasks.md` (T-03, Decisiones) |

Observación del revisor fuera de lente, anterior a T-03 y sin verificar porque requiere un OpenCode real: OpenCode también descubre solo los directorios de `.opencode/plugins/` y `~/.config/opencode/plugins/`, así que el adaptador declarado además en `plugins` podría cargarse dos veces. Queda como pregunta al usuario.

## Revisión de dos lentes — intento 2: Fase 3 (T-03) — verificación del fix1 (T-03)

**Veredicto del plugin**: limpio

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-03"],"hallazgos":[{"correccion":"deuda aceptada (criterio de cierre del usuario, 2026-11-20)","estado":"deuda","evidencia":"install/install.mjs:496,2434","gap":"quien actualiza desde el adaptador mas antiguo (custom-agents-hooks.js, que retira el paso retire) acaba con plugins [] al desinstalar; sin efecto funcional","grado":"Minor","id":"H1","origen":["B"],"reclasificado_desde":null,"tareas":["T-03"]}],"id":"R2:T-03","intento":2,"lentes":{"A":"sin-hallazgos","B":"hallazgos","C":"sin-hallazgos","D":"no-aplica"},"registro":"revision","resultado":{"T-03":"limpia"},"seleccion":{"C":{"marcada":true,"motivo":"el instalador escribe en el HOME y en los proyectos del usuario (criterio del orquestador)"},"D":{"marcada":false,"motivo":"sin bucles de E/S nuevos"},"rango":"b22dcba..590e084"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Minor | quien actualiza desde el adaptador mas antiguo (custom-agents-hooks.js, que retira el paso retire) acaba con plugins [] al desinstalar; sin efecto funcional (B) | T-03 | deuda aceptada: deuda aceptada (criterio de cierre del usuario, 2026-11-20) | install/install.mjs:496,2434 |

Selección (`review-lens-select`, `b22dcba..590e084`): C marcada · D no marcada.
Lentes: A sin hallazgos · B con hallazgos · C sin hallazgos · D no aplica. Resultado: 0 Critical, 0 Important, 1 Minor. Por tarea: T-03 limpia.
<!-- fin del registro de revisión -->

Lentes: A+B+C (Opus, contexto fresco, en un solo agente) sobre el fix1 (`67e6c03`, `590e084`).

- **Lente A:** filas 1-4 del intento 1 ✓.
  - Al actualizar desde la versión anterior, la lista heredada solo se trata como del instalador si es exactamente `[entrada]` y el manifiesto previo no la apuntaba.
  - Ante un conflicto, el manifiesto pendiente, firmado, conserva solo los apuntes que quedan y `status` lo muestra.
  - El diagnóstico de solo lectura en win32 tarda 19 ms y deja el original intacto.
  - Se cita la documentación oficial de OpenCode.
  - Hay un test por fila; la regresión de `leerJsonEstricto` (campo `huella`) se corrige endureciendo la aserción.
- **Lente C:** sin hallazgos. El manifiesto pendiente lleva la misma HMAC y el mismo contexto, y un manifiesto manipulado da `unverified installation manifest` sin tocar la víctima. El rename no sigue enlaces. `attrib -R` solo aparece en el texto del error.
- **Lente B:** 1 Minor, aceptado como deuda.

Verificación en Linux (orquestador, imagen de CI): `node --test tests/*.test.mjs` sobre `590e084`: 621 tests, 587 pass, 0 fail, 34 skipped, `installer.test.mjs` incluido. Resultado: 0 Critical, 0 Important, 1 Minor.

## Revisión de dos lentes — intento 1: Fase 3 (T-13) — journal: el texto de los turnos no se persiste (T-13)

**Veredicto del plugin**: gaps (T-13)

Lentes: A+B+C (Opus, contexto fresco, en un solo agente) sobre `61fc820`, `59fd287` y `c43ff1d`. C se lanza porque la tarea es de privacidad.
- **Lente A:** C1-C5 ✓ (con los gaps de C), docs ES/EN al día, ADR-010 como propuesta, `scope-check` sin nada fuera de alcance.
- **Lente B, sin defectos de corrección:** `captura_hasta` usa la última aparición; la retirada va bajo cerrojo y conserva lo llegado después; un fallo de retirada no duplica; las ids heredadas son deterministas.
- **Lente C:** un registro nuevo solo lleva `ts`, `id` aleatorio, las frases con marcador ya redactadas y `transcript`; ningún texto llega a los pendientes, a la cuarentena, a stderr ni a los avisos; la IA recibe solo lo extraído, por stdin.
- **`unsafe_state` de `ledger-write state`:** reproducido. Es la conducta correcta ante otro escritor ajeno al cerrojo (la sincronización de OneDrive); basta con reintentar. No es un defecto de T-02.

Resultado: 0 Critical, 1 Important, 2 Minor.

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Important | El `id` de una línea heredada es `sha256(línea)[:16]` sin sal; la línea lleva `ts` y el texto del turno, y ese id pasa a `captura_hasta` en el frontmatter de la entrada del journal. Un turno corto o previsible se recupera por diccionario × segundos del día en menos de 1 s (C, sonda `probe_hash.py`; CWE-759) | T-13 | corregido en fix1 (`28f287a`/`e5f4298`; verificado en el intento 2) | `agent-kits/shared/journal-prompt.py:350-363`; `agent-kits/shared/journal.py:1671,1747` |
| 2 | Minor | Con `sesion.journal: false`, los logs heredados conservan el texto para siempre: `recover` y `replay` salen antes de convertir, y `capture` sale antes de purgar; las docs dicen que «se convierten al arrancar» (C, sonda `probe_optout.py`; CWE-359) | T-13 | corregido en fix1 (`28f287a`/`e5f4298`; verificado en el intento 2) | `agent-kits/shared/journal.py:625,1092`; `agent-kits/shared/journal-prompt.py:385,400` |
| 3 | Minor | El ledger dice que ninguno de los ficheros tocados tiene tests `serie`, pero `test_redact.py:57,629` los tiene: en serie pasan 8, así que la evidencia es inexacta (A) | T-13 | corregido en fix1 (`28f287a`/`e5f4298`; verificado en el intento 2) | `tasks.md` (T-13, Evidencia) |

## Revisión de dos lentes — intento 1: Fase 4 (T-05) — knowledge-sync y outbox: identidad única por publicación (T-05)

**Veredicto del plugin**: gaps (T-05)

Lentes: A+B (Opus, contexto fresco, en un solo agente) sobre `f67f5d0` y `133fdfd`. A: C1, C2 y C4 ✓; C3 ✓ en el camino principal. B, sin defecto en:
- la exclusividad de la publicación (`os.link`, y `os.rename` en Windows, con FS sin enlaces simulado);
- la limpieza de temporales;
- la idempotencia y `ClaveOcupada`;
- los sobres huérfanos, que recoge el drenaje siguiente;
- el camino `with_io` del journal;
- la prueba de dos procesos (15/15 en Windows; en Linux, según el orquestador, 138 passed tres veces seguidas).

Resultado: 0 Critical, 1 Important, 4 Minor.

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Important | La corrida B sale con código 0 y el recibo de su lote aunque sus `ops` nunca se aplicaron. El drenaje de una corrida concurrente A reclama el lote de B y replanifica con la instantánea de A, no con las `ops` del sobre, así que una entrada queda sin publicar con éxito declarado. Antes de T-05, B salía con 1 en ese cruce (B, sonda P1) | T-05 | corregido en fix1 (`2023609`/`0d5a7c5`; verificado en el intento 2) | `skills/knowledge-services/scripts/knowledge-sync.py:180-206,589-605` |
| 2 | Minor | Tras esperar 10 s, B achaca el fallo a «otra corrida mantiene el cerrojo» cuando el lote está reencolado con backoff (o `.claim.lock` no es usable). No se pierden datos (B, sonda P2) | T-05 | corregido en fix1 (`2023609`/`0d5a7c5`; verificado en el intento 2) | `skills/knowledge-services/scripts/knowledge-sync.py:235-249,606-609` |
| 3 | Minor | En un FS POSIX sin enlaces duros (vfat, exFAT, algunos FUSE), `crear` lanza `_SinCreacionExclusiva` y toda corrida sale con 1, cuando antes publicaba. El docstring lo documenta y `SKILL.md` no. Tampoco está verificado el errno de `os.link` en SMB (B, sonda P3) | T-05 | corregido en fix1 (`2023609`/`0d5a7c5`; verificado en el intento 2) | `agent-kits/shared/outbox.py:424-425,485-498` |
| 4 | Minor | El test modificado ya no caza lo mismo: antes cubría la limpieza del temporal de `_escribir_atomico`, que sigue en uso (manifiestos, `.causa.json`, sidecars), y ahora solo la de `_publicar_sin_pisar`. Un mutante sin esa limpieza pasa la suite (A) | T-05 | corregido en fix1 (`2023609`/`0d5a7c5`; verificado en el intento 2) | `agent-kits/shared/test_outbox.py:281-299` |
| 5 | Minor | Ramas nuevas sin test, contra la constitución §1 (TDD): reintento con clave nueva y propagación tras 3 intentos, salida 0 cuando otra corrida completó el lote, dead-letter de un sobre ilegible o de otro backend, y agotar la espera de 10 s (A) | T-05 | corregido en fix1 (`2023609`/`0d5a7c5`; verificado en el intento 2) | `skills/knowledge-services/scripts/knowledge-sync.py:219-229,589-613` |

## Revisión de dos lentes — intento 2: Fase 3 (T-13) — verificación del fix1 (T-13)

**Veredicto del plugin**: limpio

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-13"],"hallazgos":[{"correccion":"afa41e3/cc02fb9","estado":"corregido","evidencia":"docs/INSTALL.md:352","gap":"la documentacion no avisaba de que apagar el journal no es una pausa","grado":"Minor","id":"H1","origen":["A"],"reclasificado_desde":null,"tareas":["T-13"]}],"id":"R2:T-13","intento":2,"lentes":{"A":"hallazgos","B":"sin-hallazgos","C":"sin-hallazgos","D":"no-aplica"},"registro":"revision","resultado":{"T-13":"limpia"},"seleccion":{"C":{"marcada":true,"motivo":"tarea de privacidad del journal (criterio del orquestador)"},"D":{"marcada":false,"motivo":"sin bucles de E/S nuevos de coste relevante"},"rango":"b22dcba..8f0ae4d"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Minor | la documentacion no avisaba de que apagar el journal no es una pausa (A) | T-13 | corregido: afa41e3/cc02fb9 | docs/INSTALL.md:352 |

Selección (`review-lens-select`, `b22dcba..8f0ae4d`): C marcada · D no marcada.
Lentes: A con hallazgos · B sin hallazgos · C sin hallazgos · D no aplica. Resultado: 0 Critical, 0 Important, 1 Minor. Por tarea: T-13 limpia.
<!-- fin del registro de revisión -->

Lentes: A+B+C (Opus, contexto fresco, en un solo agente) sobre el fix1 (`28f287a`, `e5f4298`, `8f0ae4d`). Las filas 1-3 del intento 1 quedan ✓:
- el id de una línea heredada es aleatorio y se persiste en disco antes de consumirse; si quedan líneas sin convertir, salta `OSError` y la entrada no se escribe;
- con el journal apagado, `capture`, `recover` y `replay` borran los logs;
- la evidencia de los tests `serie` está corregida.

Lente B, sin defectos de corrección:
- `captura_hasta` es estable;
- reanudar con 2 turnos nuevos da 4 turnos en una sola entrada;
- 3 procesos concurrentes con 12 turnos cada uno, más 3 heredados, dan 39 turnos en 5 de 5 ejecuciones, también con un plugin anterior escribiendo a la vez.

Lente C, sin hallazgos de privacidad: lo versionado es aleatorio, un mtime, un recuento o citas redactadas; `event_id` y `sequence` solo viven en la cola local, que está ignorada.

La Lente A encontró 1 Minor, que corrigió el orquestador (RED `afa41e3`, GREEN `cc02fb9`): la documentación no avisaba de que apagar el journal no es una pausa (las sesiones sin entrada pierden su estado). Ahora lo dicen INSTALL y observability, en ES y en EN, con su test.

Resultado: 0 Critical, 0 Important, 1 Minor, corregido.

## Revisión de dos lentes — intento 2: Fase 4 (T-05) — verificación del fix1 (T-05)

**Veredicto del plugin**: limpio

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-05"],"hallazgos":[{"correccion":"deuda aceptada (criterio de cierre del usuario, 2026-11-20)","estado":"deuda","evidencia":"agent-kits/shared/outbox.py:966,998","gap":"si falla utime (SMB/FUSE) el motivo anotado es sin_pendientes y la corrida espera 10 s diciendo que el lote no esta en la outbox","grado":"Minor","id":"H1","origen":["B"],"reclasificado_desde":null,"tareas":["T-05"]},{"correccion":"deuda aceptada (criterio de cierre del usuario, 2026-11-20)","estado":"deuda","evidencia":"agent-kits/shared/outbox.py:951","gap":"una reserva vacia que aparenta mas de CLAIMING_TTL_S (escritor parado >30 s o reloj SMB atrasado) la reclama un drenaje como ilegible y ceder_paso puede pisarla; la corrida sale con 1, sin exito falso","grado":"Minor","id":"H2","origen":["B"],"reclasificado_desde":null,"tareas":["T-05"]},{"correccion":"deuda aceptada (criterio de cierre del usuario, 2026-11-20)","estado":"deuda","evidencia":"skills/knowledge-services/scripts/knowledge-sync.py:200","gap":"una reserva huerfana (escritor muerto entre O_EXCL y replace) nunca va a dead-letter: se cede para siempre con intentos 0","grado":"Minor","id":"H3","origen":["B"],"reclasificado_desde":null,"tareas":["T-05"]}],"id":"R2:T-05","intento":2,"lentes":{"A":"sin-hallazgos","B":"hallazgos","C":"no-aplica","D":"no-aplica"},"registro":"revision","resultado":{"T-05":"limpia"},"seleccion":{"C":{"marcada":false,"motivo":"cola local de publicacion, sin entrada externa nueva"},"D":{"marcada":false,"motivo":"esperas acotadas y sin bucles de E/S nuevos de coste relevante"},"rango":"b22dcba..47981cf"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Minor | si falla utime (SMB/FUSE) el motivo anotado es sin_pendientes y la corrida espera 10 s diciendo que el lote no esta en la outbox (B) | T-05 | deuda aceptada: deuda aceptada (criterio de cierre del usuario, 2026-11-20) | agent-kits/shared/outbox.py:966,998 |
| 2 | Minor | una reserva vacia que aparenta mas de CLAIMING_TTL_S (escritor parado >30 s o reloj SMB atrasado) la reclama un drenaje como ilegible y ceder_paso puede pisarla; la corrida sale con 1, sin exito falso (B) | T-05 | deuda aceptada: deuda aceptada (criterio de cierre del usuario, 2026-11-20) | agent-kits/shared/outbox.py:951 |
| 3 | Minor | una reserva huerfana (escritor muerto entre O_EXCL y replace) nunca va a dead-letter: se cede para siempre con intentos 0 (B) | T-05 | deuda aceptada: deuda aceptada (criterio de cierre del usuario, 2026-11-20) | skills/knowledge-services/scripts/knowledge-sync.py:200 |

Selección (`review-lens-select`, `b22dcba..47981cf`): C no marcada · D no marcada.
Lentes: A sin hallazgos · B con hallazgos · C no aplica · D no aplica. Resultado: 0 Critical, 0 Important, 3 Minor. Por tarea: T-05 limpia.
<!-- fin del registro de revisión -->

Lentes: A+B (Opus, contexto fresco, en un solo agente) sobre el fix1 (`2023609`, `0d5a7c5`, `47981cf`).
- **Lente A, sin defectos:** filas 1-5 del intento 1 ✓.
  - El recibo del drenaje lleva `huellas`; la corrida dueña publica lo que falte o sale con error.
  - `reclamar` informa el motivo.
  - En POSIX sin enlaces duros se usa `O_EXCL` + `replace`, con `EACCES` incluido.
  - El mutante de `_escribir_atomico` cae.
  - Las ramas nuevas tienen sus tests.
- **Lente B:** no hay éxito falso. Un recibo ilegible republica de forma conservadora (las `ops` son idempotentes por contrato). La reclamación por clave es exclusiva. Los tests concurrentes pasan 5 de 5.

Verificación en Linux (orquestador, réplica de CI): réplica de CI sobre `d54ef33`, con el fix1: pytest con 15308 passed; los 4 rojos eran de T-13/T-03, ya corregidos en `583129c`, y ninguno de T-05. Los tests de T-05 en Linux dan 138 passed tres veces seguidas.

Resultado: 0 Critical, 0 Important, 3 Minor, aceptados como deuda (caminos degradados y latentes).

## Revisión de dos lentes — intento 1: Fase 4 (T-07) — publicación: verificador obligatorio ausente y exports enlazados (T-07)

**Veredicto del plugin**: limpio

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-07"],"hallazgos":[{"correccion":"c731465 y su GREEN","estado":"corregido","evidencia":"scripts/export-interop.py:900","gap":"--check declaraba irregular un marcador de la nube de OneDrive que el escritor acepta","grado":"Minor","id":"H1","origen":["B"],"reclasificado_desde":null,"tareas":["T-07"]},{"correccion":"c731465 y su GREEN","estado":"corregido","evidencia":"scripts/export-interop.py:899","gap":"ENOTDIR/EACCES se tomaban por ausente","grado":"Minor","id":"H2","origen":["B"],"reclasificado_desde":null,"tareas":["T-07"]},{"correccion":"c731465 y su GREEN","estado":"corregido","evidencia":"scripts/release.py:319-320","gap":"la pista git checkout no servia con el borrado ya comiteado","grado":"Minor","id":"H3","origen":["B"],"reclasificado_desde":null,"tareas":["T-07"]}],"id":"R1:T-07","intento":1,"lentes":{"A":"sin-hallazgos","B":"hallazgos","C":"no-aplica","D":"no-aplica"},"registro":"revision","resultado":{"T-07":"limpia"},"seleccion":{"C":{"marcada":false,"motivo":"scripts de release locales; los enlaces se tratan como integridad de la comprobacion"},"D":{"marcada":false,"motivo":"sin bucles de E/S nuevos de coste relevante"},"rango":"b22dcba..193e5d9"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Minor | --check declaraba irregular un marcador de la nube de OneDrive que el escritor acepta (B) | T-07 | corregido: c731465 y su GREEN | scripts/export-interop.py:900 |
| 2 | Minor | ENOTDIR/EACCES se tomaban por ausente (B) | T-07 | corregido: c731465 y su GREEN | scripts/export-interop.py:899 |
| 3 | Minor | la pista git checkout no servia con el borrado ya comiteado (B) | T-07 | corregido: c731465 y su GREEN | scripts/release.py:319-320 |

Selección (`review-lens-select`, `b22dcba..193e5d9`): C no marcada · D no marcada.
Lentes: A sin hallazgos · B con hallazgos · C no aplica · D no aplica. Resultado: 0 Critical, 0 Important, 3 Minor. Por tarea: T-07 limpia.
<!-- fin del registro de revisión -->

Lentes: A+B (Opus, contexto fresco, en un solo agente) sobre `aa1d53c`, `47b24e7` y `193e5d9`.
- **Lente A:** C1-C3 ✓; INTEROP ES/EN en espejo; `interop/` intacto; ninguna puerta relajada.
- **Lente B:** aparte de `--skip-checks`, no queda otra vía para publicar sin verificar. En Linux (orquestador), los tests de T-07, incluida la variante symlink, dan 138 passed.

Resultado: 0 Critical, 0 Important, 3 Minor de la Lente B, que corrigió el orquestador (RED `c731465`, GREEN en el commit siguiente):
1. `--check` declaraba irregular un marcador de la nube de OneDrive (etiqueta CLOUD) que el escritor acepta; en un repo en OneDrive habría bloqueado el release. Ahora usa la misma regla de redirección que `local-read._redirected`.
2. ENOTDIR y EACCES se tomaban por `ausente` y el diagnóstico era engañoso. Ahora son `irregular`, y un componente intermedio que no es directorio también.
3. La pista `git checkout -- <rel>` no servía si el borrado ya estaba comiteado. Ahora indica `git log --diff-filter=D` y `git restore --source`.

## Revisión de dos lentes — intento 1: Fase 4 (T-09) — hooks: validación de grupos en el linter y lanzador con Python no ejecutable (T-09)

**Veredicto del plugin**: gaps (T-09)

Lentes: A+B+C (Opus, contexto fresco, en un solo agente) sobre `efcd1a5` y `aba3f80`. C se lanza porque el lanzador decide qué binario ejecutar.

- **Lente A:** C1-C3 ✓ en Windows (POSIX, en Linux). El linter no da falsos positivos sobre el `hooks.json` real. Los tests modificados siguen cazando lo mismo.
- **Lente B:** sin defectos de corrección en lo principal:
  - la búsqueda perezosa se detiene en el primer candidato válido;
  - el reintento cubre tanto el `error` como la excepción;
  - stdin se alimenta solo tras arrancar, sin pérdida;
  - `CUSTOM_AGENTS_PYTHON` es el único candidato;
  - el exit es siempre 0;
  - el plazo del guard es absoluto;
  - el linter cubre los 6 casos.
- **Lente C:** sin hallazgos. Las entradas relativas del PATH siguen excluidas y saltar a otra entrada solo ocurre si la anterior no arranca, como `execvp`.

Resultado: 0 Critical, 0 Important, 4 Minor (más uno de la misma clase, anotado como deuda por el implementer).

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Minor | Ningún test distingue el filtro de `startable()`: con `existsSync` en su lugar los dos tests siguen en verde, porque el reintento tapa el directorio y el fichero sin `x` (A, mutación) | T-09 | corregido en fix1 (`a346616`/`7bb4d94`; verificado en el intento 2; la fila 3 abre los gaps 1 y 2 del intento 2) | `tests/hook-runtime.test.mjs:414-460` |
| 2 | Minor | La documentación ES/EN dice «con permiso de ejecución» y en Windows no se comprueba; tampoco menciona el respaldo de `py.exe` (A) | T-09 | corregido en fix1 (`a346616`/`7bb4d94`; verificado en el intento 2; la fila 3 abre los gaps 1 y 2 del intento 2) | `docs/observability.md:19-23`; `hooks/run-hook.mjs:268` |
| 3 | Minor | Un `python.exe` de un venv obsoleto (con el `home` de `pyvenv.cfg` borrado) arranca y sale con 103: no se reintenta y eclipsa al intérprete válido que viene después. Ya pasaba antes y contradice la doc (B, sonda `stalevenv.mjs`) | T-09 | corregido en fix1 (`a346616`/`7bb4d94`; verificado en el intento 2; la fila 3 abre los gaps 1 y 2 del intento 2) | `hooks/run-hook.mjs:585-586` |
| 4 | Minor | Para los hooks que no son el guard, el temporizador del hijo empieza de cero en cada intento: los fallidos no se descuentan de `childBudgetMs` (unos 50-60 ms por candidato roto en Windows) (B) | T-09 | corregido en fix1 (`a346616`/`7bb4d94`; verificado en el intento 2; la fila 3 abre los gaps 1 y 2 del intento 2) | `hooks/run-hook.mjs:540-544` |
| 5 | Minor | `doctor.py` lanza `TypeError` con `hooks: null`, la misma clase que el hallazgo 19; anotado como deuda por el implementer y fuera de su `Archivos` (A y B) | T-09 | corregido en fix1 (`a346616`/`7bb4d94`; verificado en el intento 2; la fila 3 abre los gaps 1 y 2 del intento 2) | `agent-kits/shared/doctor.py:375,2695` |

## Revisión de dos lentes — intento 1: Fase 4 (T-04) — jira-sync: idempotencia de la creación tras un timeout (T-04)

**Veredicto del plugin**: gaps (T-04)

Lentes: A+B (Opus, contexto fresco, en un solo agente) sobre `787be81`, `406d7e7` y `ccc3a77`. Sin red. A da ✓ a C1-C4, a interop y a las puertas de tokens; `plan`/`confirmar` no cambian y la copia literal del lector sigue intacta. Resultado: 0 Critical, 2 Important, 7 Minor.

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Important | El `summary` que se envía a Jira y el `resumen` que se guarda en el estado no pasan por `redact.py` (constitución §4); un token en el título de la tarea viaja en claro (A, sonda) | T-04 | corregido en fix1 (`158e5c3`/`5d002d3`; verificado en el intento 2) | `skills/jira-sync/scripts/jira-flow.py:1873-1881`; `docs/CONSTITUTION.md:34` |
| 2 | Important | Lectura-modificación-escritura del manifiesto sin cerrojo: dos `alta` en paralelo pierden una intención (8 de 10 ejecuciones), y luego `alta-confirmar` sale con 2 y `alta` devuelve `crear`, con un issue duplicado (B, sonda `probe2.py`) | T-04 | corregido en fix1 (`158e5c3`/`5d002d3`; verificado en el intento 2) | `skills/jira-sync/scripts/jira-flow.py:1768-1813` |
| 3 | Minor | La op pide pasar solo las «claves cuyo resumen casa», cuando la decisión es que manda la label; si el issue se renombra en Jira, el agente lo descarta y duplica (A) | T-04 | corregido en fix1 (`158e5c3`/`5d002d3`; verificado en el intento 2) | `skills/jira-sync/scripts/jira-flow.py:1846`; `create-and-writeback.md:17` |
| 4 | Minor | Se acepta `--sin-coincidencias` justo tras un timeout, aunque la búsqueda de Jira puede tardar en indexar; la referencia no lo advierte (B, no verificable sin red) | T-04 | corregido en fix1 (`158e5c3`/`5d002d3`; verificado en el intento 2) | `create-and-writeback.md:17` |
| 5 | Minor | `plan` lee un estado corrupto como `{}` y lo reescribe sin escritura atómica, borrando intenciones e `issueKey` (defecto previo, adyacente) (B) | T-04 | corregido en fix1 (`158e5c3`/`5d002d3`; verificado en el intento 2) | `skills/jira-sync/scripts/jira-flow.py:1386-1397` |
| 6 | Minor | La `etiqueta` guardada entra sin validar en la JQL y en las labels (solo con el manifiesto editado a mano) (B) | T-04 | corregido en fix1 (`158e5c3`/`5d002d3`; verificado en el intento 2) | `skills/jira-sync/scripts/jira-flow.py:1838,1842` |
| 7 | Minor | `fase-1` y `fase-01` son unidades distintas para la misma fase: dos labels y dos issues (B) | T-04 | corregido en fix1 (`158e5c3`/`5d002d3`; verificado en el intento 2) | `skills/jira-sync/scripts/jira-flow.py:1725` |
| 8 | Minor | Si el issue se borró en Jira, no hay salida: `existe` no tiene rama de «no existe» y `--sin-coincidencias` se rechaza (B) | T-04 | corregido en fix1 (`158e5c3`/`5d002d3`; verificado en el intento 2) | `skills/jira-sync/scripts/jira-flow.py:1829-1832` |
| 9 | Minor | Nota del revisor: lanzó por error la suite completa con `-n 2` y paró su propio proceso a los 3 minutos; no dejó cambios (sin defecto del código) | T-04 | sin acción | — |

## Revisión de dos lentes — intento 2: Fase 4 (T-09) — verificación del fix1 (T-09)

**Veredicto del plugin**: gaps (T-09)

Lentes: A+B+C (Opus, contexto fresco, en un solo agente) sobre el fix1 (`a346616`, `7bb4d94`, `272d536`). Filas 1, 2 y 5 del intento 1 ✓:
- el test del filtro `startable()` cae con la mutación;
- la documentación ES/EN dice lo que hace el lanzador;
- `doctor.py` sigue el criterio del linter.

Las filas 3 y 4 abren gaps. Los venv de uv (normal y `--relocatable`) siguen siendo candidatos. Resultado: 0 Critical, 2 Important, 1 Minor.

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Important | Un venv válido cuyo `home` es una carpeta de App Execution Alias (Python de Microsoft Store, `%LOCALAPPDATA%\Microsoft\WindowsApps\PythonSoftwareFoundation.Python.3.X_…`) se descarta como obsoleto: `statSync` da `EACCES` sobre los alias y el `catch` lo toma por «no hay intérprete». A esos usuarios no les queda ninguna vía, y la guardia del implementer deniega hasta un `Read` (`interpreter-missing`). Es una regresión respecto a `aba3f80` (B, sondas `aliashome.mjs` y `aliasguard.mjs`) | T-09 | corregido en fix2 (`62938f3`/`ea4db1c`; verificado en el intento 3) | `hooks/run-hook.mjs:270,289` |
| 2 | Important | La regex de `home` tarda un tiempo cuadrático y corre síncrona antes de que pueda dispararse ningún temporizador. Un `pyvenv.cfg` de 64 KiB bloquea unos 13 s por candidato y la guardia responde después del timeout del anfitrión (10 s), que deja pasar la escritura (ADR-023). El rol protegido puede escribir `.venv/pyvenv.cfg`. Un `home` UNC inalcanzable bloquearía igual con el `statSync` síncrono (C, sondas `redos.mjs` y `redosguard.mjs`: 29,8 s hasta el `deny`; CWE-1333 → CWE-636) | T-09 | corregido en fix2 (`62938f3`/`ea4db1c`; verificado en el intento 3) | `hooks/run-hook.mjs:283,286` |
| 3 | Minor | El control del plazo solo actúa desde el segundo intento (`tried &&`): con el plazo ya agotado, el primer candidato se lanza igual y muere al instante, y el mensaje dice «timed out» en lugar de «could not start before its deadline» (B) | T-09 | corregido en fix2 (`62938f3`/`ea4db1c`; verificado en el intento 3) | `hooks/run-hook.mjs:511` |

## Revisión de dos lentes — intento 2: Fase 4 (T-04) — verificación del fix1 (T-04)

**Veredicto del plugin**: limpio

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-04"],"hallazgos":[{"correccion":"3655492 y su GREEN","estado":"corregido","evidencia":"skills/jira-sync/references/config.md:18","gap":"config.md no documentaba primeraBusquedaVacia ni borrados","grado":"Minor","id":"H1","origen":["A"],"reclasificado_desde":null,"tareas":["T-04"]},{"correccion":"47f6dc5 y su GREEN","estado":"corregido","evidencia":"skills/jira-sync/scripts/jira-flow.py:1372","gap":"un manifiesto con BOM se trataba como corrupto en plan/confirmar","grado":"Minor","id":"H2","origen":["B"],"reclasificado_desde":null,"tareas":["T-04"]},{"correccion":"3655492 y su GREEN","estado":"corregido","evidencia":"skills/jira-sync/references/create-and-writeback.md:15","gap":"un 404 por falta de permiso se trataba como borrado","grado":"Minor","id":"H3","origen":["B"],"reclasificado_desde":null,"tareas":["T-04"]}],"id":"R2:T-04","intento":2,"lentes":{"A":"hallazgos","B":"hallazgos","C":"no-aplica","D":"no-aplica"},"registro":"revision","resultado":{"T-04":"limpia"},"seleccion":{"C":{"marcada":false,"motivo":"sin red ni superficie nueva; la redaccion y la etiqueta validada ya estan cubiertas por B"},"D":{"marcada":false,"motivo":"sin bucles de E/S nuevos de coste relevante"},"rango":"b22dcba..6f373ed"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Minor | config.md no documentaba primeraBusquedaVacia ni borrados (A) | T-04 | corregido: 3655492 y su GREEN | skills/jira-sync/references/config.md:18 |
| 2 | Minor | un manifiesto con BOM se trataba como corrupto en plan/confirmar (B) | T-04 | corregido: 47f6dc5 y su GREEN | skills/jira-sync/scripts/jira-flow.py:1372 |
| 3 | Minor | un 404 por falta de permiso se trataba como borrado (B) | T-04 | corregido: 3655492 y su GREEN | skills/jira-sync/references/create-and-writeback.md:15 |

Selección (`review-lens-select`, `b22dcba..6f373ed`): C no marcada · D no marcada.
Lentes: A con hallazgos · B con hallazgos · C no aplica · D no aplica. Resultado: 0 Critical, 0 Important, 3 Minor. Por tarea: T-04 limpia.
<!-- fin del registro de revisión -->

Lentes: A+B (Opus, contexto fresco, en un solo agente) sobre el fix1 (`158e5c3`, `5d002d3`, `6f373ed`). Sin red.

Filas 1-8 del intento 1 ✓, cada una con su test:
- el `summary` y el `resumen` van redactados;
- un cerrojo de bytes del sistema operativo pierde 0 intenciones de 10, sin bloqueos mutuos, y se libera si el proceso muere;
- `reconfirmar` cuenta la espera en el propio script y no se puede saltar sin editar el manifiesto;
- `--no-existe` nunca retira una clave equivocada;
- `fase-01` se normaliza.

El cambio de contrato de `plan` con un estado corrupto (exit 2) no viola «lo opcional degrada»: Jira solo deja de publicar, con diagnóstico, y el ledger sigue. La copia literal del lector sigue intacta e interop da 84 al día.

Resultado: 0 Critical, 0 Important y 3 Minor, que corrigió el orquestador (RED `47f6dc5` y `3655492`, GREEN en el commit siguiente):
- A1: `config.md` no documentaba `primeraBusquedaVacia` ni `borrados`;
- B1: `plan` y `confirmar` leían el manifiesto con `utf-8` y la transacción con `utf-8-sig`, así que un manifiesto con BOM, como el que deja PowerShell 5.1 al repararlo a mano, se tomaba por corrupto;
- B2: la referencia no avisaba de que Jira también da 404 sin permiso de lectura antes de `--no-existe`.

Fuera de lente, anterior al fix1 y anotado: `plan` decide si un evento ya se publicó sin tener el cerrojo, así que dos `plan` simultáneos del mismo evento podrían publicar dos veces.

## Revisión de dos lentes — intento 3: Fase 4 (T-09) — verificación del fix2 (T-09)

**Veredicto del plugin**: limpio

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-09"],"hallazgos":[{"correccion":"deuda aceptada (criterio de cierre del usuario, 2026-11-20)","estado":"deuda","evidencia":"hooks/run-hook.mjs:553","gap":"ningun test cubre en exclusiva el control del plazo del bucle principal (camino py.exe)","grado":"Minor","id":"H1","origen":["A"],"reclasificado_desde":null,"tareas":["T-09"]},{"correccion":"deuda aceptada (criterio de cierre del usuario, 2026-11-20)","estado":"deuda","evidencia":"hooks/run-hook.mjs:297","gap":"pyvenv.cfg editado a mano con HOME y home en distinta mayuscula puede descartar un Python valido","grado":"Minor","id":"H2","origen":["B"],"reclasificado_desde":null,"tareas":["T-09"]},{"correccion":"deuda aceptada (criterio de cierre del usuario, 2026-11-20)","estado":"deuda","evidencia":"hooks/run-hook.mjs:323,325","gap":"una letra de unidad mapeada a red pasa el filtro y recibe hasta dos statSync sincronos","grado":"Minor","id":"H3","origen":["C"],"reclasificado_desde":null,"tareas":["T-09"]}],"id":"R3:T-09","intento":3,"lentes":{"A":"hallazgos","B":"hallazgos","C":"hallazgos","D":"no-aplica"},"registro":"revision","resultado":{"T-09":"limpia"},"seleccion":{"C":{"marcada":true,"motivo":"el lanzador decide que binario ejecutar y la guardia de rol depende de su plazo (criterio del orquestador)"},"D":{"marcada":false,"motivo":"el coste se mide en C y B (plazo y parseo lineal)"},"rango":"b22dcba..947d5d3"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Minor | ningun test cubre en exclusiva el control del plazo del bucle principal (camino py.exe) (A) | T-09 | deuda aceptada: deuda aceptada (criterio de cierre del usuario, 2026-11-20) | hooks/run-hook.mjs:553 |
| 2 | Minor | pyvenv.cfg editado a mano con HOME y home en distinta mayuscula puede descartar un Python valido (B) | T-09 | deuda aceptada: deuda aceptada (criterio de cierre del usuario, 2026-11-20) | hooks/run-hook.mjs:297 |
| 3 | Minor | una letra de unidad mapeada a red pasa el filtro y recibe hasta dos statSync sincronos (C) | T-09 | deuda aceptada: deuda aceptada (criterio de cierre del usuario, 2026-11-20) | hooks/run-hook.mjs:323,325 |

Selección (`review-lens-select`, `b22dcba..947d5d3`): C marcada · D no marcada.
Lentes: A con hallazgos · B con hallazgos · C con hallazgos · D no aplica. Resultado: 0 Critical, 0 Important, 3 Minor. Por tarea: T-09 limpia.
<!-- fin del registro de revisión -->

Lentes: A+B+C (Opus, contexto fresco, en un solo agente) sobre el fix2 (`62938f3`, `ea4db1c`, `947d5d3`). Último intento del ciclo. Filas 1-3 del intento 2 ✓:
- solo ENOENT/ENOTDIR descartan un candidato, así que los alias de WindowsApps se conservan;
- el parseo de `home` es lineal, la lectura se acota a 64 KiB y no se hace `stat` de rutas UNC ni relativas (sonda `redosguard`: `deny` a los 915 ms, antes 29,8 s);
- el plazo se comprueba antes de cada intento;
- el bloque `venv-check` que evalúan los tests es el mismo código que corre en producción;
- el test estructural de `candidates()` conserva su poder (la mutación cae).

Verificación en Linux (orquestador): sobre `947d5d3`, `node --test tests/*.test.mjs` da 634 tests (596 pass, 0 fail, 38 skipped) con un usuario no root; linter, egress y doctor dan 347 passed.

Resultado: 0 Critical, 0 Important y 3 Minor, aceptados como deuda (criterio de cierre del usuario, 2026-11-20):
- A1: ningún test cubre solo el control del plazo del bucle principal (camino de `py.exe`);
- B1: un `pyvenv.cfg` editado a mano con `HOME` y `home` en distintas mayúsculas puede descartar un Python válido (el redirector distingue mayúsculas);
- C1: una letra de unidad mapeada a red pasa el filtro y recibe hasta dos `statSync` síncronos.

Fuera de lente: el revisor detectó 4 fallos de `tests/test_hook_network_egress.py` causados por T-11 (`9b94fd0`); se tratan en la revisión de T-11.

## Revisión de dos lentes — intento 1: Fase 4 (T-11) — usage-meter: atribución de tokens por sesión en tareas simultáneas (T-11)

**Veredicto del plugin**: gaps (T-11)

Lentes: A+B+C (Opus, contexto fresco, en un solo agente) sobre `fa0f942`, `9b94fd0` y `3aa8534`, con transcripts sintéticos.
- **Lente A:** C1-C4 ✓, con un test por runtime; E7 y observability ES/EN al día.
- **Lente B:** sin defecto en claves que son prefijo de otra, transcripts truncados, re-close ni coste (como mucho 256 KiB por fichero, con prefiltro).
- **Lente C, sin hallazgos:** solo extrae la marca y la ruta relativa del propio `start`; no persiste ni imprime texto del usuario; la identidad solo va a `.claude/usage-state.json`, que está ignorado.

Resultado: 0 Critical, 2 Important, 5 Minor.

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Important | Cuando el dueño de la ventana es la sesión principal, cuenta toda su carpeta como `completa` sin comprobar subagentes solapados. El orquestador que lanza `start` y despacha dos implementers en paralelo mide los tokens de los dos (10210 en lugar de unos 210), sin aviso: es el hallazgo 9. Sin dueño, ese mismo caso sí da `parcial` (B, sonda P2b) | T-11 | corregido en fix1 (`39d6c70`/`74b6381`; verificado en el intento 2) | `agent-kits/shared/usage-meter.py:647-653` |
| 2 | Important | CI en rojo: `tests/test_hook_network_egress.py` da 4 fallos por `usage-meter.py` (cadenas «ejecutable claude» y `'\.py'` sin resolver en la huella de egress) desde `9b94fd0` (revisor del intento 3 de T-09, fuera de lente) | T-11 | corregido en fix1 (`39d6c70`/`74b6381`; verificado en el intento 2) | `agent-kits/shared/usage-meter.py:886,930,1097,1659` |
| 3 | Minor | El test de C4 se escribió en la fase GREEN, sin rojo evidenciado (constitución §1): la línea `RED:` cuenta 14 y la evidencia, 15 (A) | T-11 | corregido en fix1 (`39d6c70`/`74b6381`; verificado en el intento 2) | `agent-kits/shared/test_usage_meter_runtimes.py:605` |
| 4 | Minor | Un marcador antiguo, sin `sesion`, toma la identidad de quien cierra y `validos` descarta el `start` real hecho en otra sesión (antes daba 730 y ahora 30) (B, sonda P3) | T-11 | corregido en fix1 (`39d6c70`/`74b6381`; verificado en el intento 2) | `agent-kits/shared/usage-meter.py:531,641-645,1530` |
| 5 | Minor | Si la tarea sigue en otra sesión, el cierre cuenta solo la sesión del marcador como `completa`, sin avisar de que la identidad del entorno es otra (relevo entre sesiones) (B, sonda P4) | T-11 | corregido en fix1 (`39d6c70`/`74b6381`; verificado en el intento 2) | `agent-kits/shared/usage-meter.py:531,655` |
| 6 | Minor | El `.*?` de `_patron_start` (con `re.S`) salta entre órdenes: un `start` de otra clave seguido de `--artefacto <clave>` en el mismo comando se toma como el arranque de esa clave (B, sonda P6) | T-11 | corregido en fix1 (`39d6c70`/`74b6381`; verificado en el intento 2) | `agent-kits/shared/usage-meter.py:579` |
| 7 | Minor | En Codex, `transcripts_leidos` incluye las sesiones excluidas; con identidad se excluye sin aviso el uso de otras sesiones; si el formato `thread_spawn` (sin contrastar) no aparece, los subagentes se pierden y sale `completa` (B) | T-11 | corregido en fix1 (`39d6c70`/`74b6381`; verificado en el intento 2) | `agent-kits/shared/usage-meter.py:563-564,1063` |

## Revisión de dos lentes — intento 2: Fase 4 (T-11) — verificación del fix1 (T-11)

**Veredicto del plugin**: limpio

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-11"],"hallazgos":[{"correccion":"e5873c3 y su GREEN","estado":"corregido","evidencia":"agent-kits/shared/usage-meter.py:610","gap":"un start valido en una sola orden con continuacion, 2>&1 o & entre comillas no se reconocia como dueno","grado":"Minor","id":"H1","origen":["B"],"reclasificado_desde":null,"tareas":["T-11"]},{"correccion":"deuda aceptada (criterio de cierre del usuario, 2026-11-20)","estado":"deuda","evidencia":"agent-kits/shared/usage-meter.py:574-575","gap":"en Codex _relevo toma por relevo un hilo hijo y su padre (falso aviso y parcial)","grado":"Minor","id":"H2","origen":["B"],"reclasificado_desde":null,"tareas":["T-11"]},{"correccion":"deuda aceptada (criterio de cierre del usuario, 2026-11-20)","estado":"deuda","evidencia":"agent-kits/shared/usage-meter.py:583-593","gap":"en Codex la regla de subagentes solapados de la fila 1 aun no se aplica","grado":"Minor","id":"H3","origen":["B"],"reclasificado_desde":null,"tareas":["T-11"]}],"id":"R2:T-11","intento":2,"lentes":{"A":"sin-hallazgos","B":"hallazgos","C":"sin-hallazgos","D":"no-aplica"},"registro":"revision","resultado":{"T-11":"limpia"},"seleccion":{"C":{"marcada":true,"motivo":"el medidor lee transcripts del usuario (criterio del orquestador)"},"D":{"marcada":false,"motivo":"lectura acotada a 256 KiB por fichero; medida en B"},"rango":"b22dcba..9eb53c5"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Minor | un start valido en una sola orden con continuacion, 2>&1 o & entre comillas no se reconocia como dueno (B) | T-11 | corregido: e5873c3 y su GREEN | agent-kits/shared/usage-meter.py:610 |
| 2 | Minor | en Codex _relevo toma por relevo un hilo hijo y su padre (falso aviso y parcial) (B) | T-11 | deuda aceptada: deuda aceptada (criterio de cierre del usuario, 2026-11-20) | agent-kits/shared/usage-meter.py:574-575 |
| 3 | Minor | en Codex la regla de subagentes solapados de la fila 1 aun no se aplica (B) | T-11 | deuda aceptada: deuda aceptada (criterio de cierre del usuario, 2026-11-20) | agent-kits/shared/usage-meter.py:583-593 |

Selección (`review-lens-select`, `b22dcba..9eb53c5`): C marcada · D no marcada.
Lentes: A sin hallazgos · B con hallazgos · C sin hallazgos · D no aplica. Resultado: 0 Critical, 0 Important, 3 Minor. Por tarea: T-11 limpia.
<!-- fin del registro de revisión -->

Lentes: A+B+C (Opus, contexto fresco, en un solo agente) sobre el fix1 (`39d6c70`, `74b6381`, `9eb53c5`), con transcripts sintéticos. Filas 1-7 del intento 1 ✓:
- la sesión principal dueña con subagentes solapados da `parcial`; la decisión de no excluirlos es correcta, porque nada ata un subagente a la clave;
- la puerta de egress queda verde corrigiendo el código, sin debilitar su detección;
- el RED de C4 se reprodujo;
- el relevo entre sesiones y los marcadores antiguos dan `parcial`;
- `start` y `--artefacto` van en la misma orden;
- `transcripts_leidos` en Codex cuenta solo lo incluido.

`test_cold_history` se endurece. La Lente C no encuentra hallazgos.

Resultado: 0 Critical, 0 Important y 3 Minor de la Lente B:
- **1, corregido por el orquestador** (RED `e5873c3`, GREEN en el commit siguiente). La clase de caracteres de la fila 6 rechazaba un `start` válido escrito en una sola orden: continuación de bash o PowerShell, `2>&1`, o un `&` entre comillas. Sin dueño, el cierre sumaba la sesión principal como `completa`. Ahora `_ordenes` parte el comando orden a orden, fuera de comillas.
- **2 y 3, deuda aceptada** (criterio de cierre del usuario, 2026-11-20):
  - en Codex, `_relevo` toma por relevo un hilo hijo y su padre, lo que da un falso aviso y `parcial` aunque se cuenta el árbol correcto;
  - en Codex, la regla de subagentes solapados de la fila 1 aún no se aplica (`completa` con dos hijos solapados). No es verificable contra Codex real.

## Revisión de dos lentes — intento 1: Fase 5 (T-10) — resolución de kits: un único preámbulo que respeta SHAREDKIT (T-10)

**Veredicto del plugin**: limpio

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-10"],"hallazgos":[{"correccion":"7081377 y 9c9620f","estado":"corregido","evidencia":"agent-kits/shared/kit-resolution.md","gap":"kit-resolution.md no recogia la prohibicion de rutas fijas","grado":"Minor","id":"H1","origen":["A"],"reclasificado_desde":null,"tareas":["T-10"]},{"correccion":"7081377 y 9c9620f","estado":"corregido","evidencia":"skills/confluence-publish/references/publish-and-sync.md","gap":"el staging de confluence-publish con $SCOPE vacio en otra llamada salia en silencio","grado":"Minor","id":"H2","origen":["B"],"reclasificado_desde":null,"tareas":["T-10"]}],"id":"R1:T-10","intento":1,"lentes":{"A":"hallazgos","B":"hallazgos","C":"no-aplica","D":"no-aplica"},"registro":"revision","resultado":{"T-10":"limpia"},"seleccion":{"C":{"marcada":false,"motivo":"review-lens-select.py: sin rutas ni lineas sensibles (receta en prosa)"},"D":{"marcada":false,"motivo":"review-lens-select.py: sin rutas ni patrones de rendimiento"},"rango":"b22dcba..8262789"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Minor | kit-resolution.md no recogia la prohibicion de rutas fijas (A) | T-10 | corregido: 7081377 y 9c9620f | agent-kits/shared/kit-resolution.md |
| 2 | Minor | el staging de confluence-publish con $SCOPE vacio en otra llamada salia en silencio (B) | T-10 | corregido: 7081377 y 9c9620f | skills/confluence-publish/references/publish-and-sync.md |

Selección (`review-lens-select`, `b22dcba..8262789`): C no marcada · D no marcada.
Lentes: A con hallazgos · B con hallazgos · C no aplica · D no aplica. Resultado: 0 Critical, 0 Important, 2 Minor. Por tarea: T-10 limpia.
<!-- fin del registro de revisión -->

Lentes: A+B (Opus, contexto fresco, en un solo agente) sobre `b22dcba..8262789`. `review-lens-select.py` no marca C ni D: el diff cambia la receta de prosa de agentes, skills y kits, sin rutas sensibles ni bucles. El revisor ejecutó el preámbulo único en bash y en PowerShell con SHAREDKIT válido, vacío, relativo y con `CLAUDE_PLUGIN_ROOT` fijado: la precedencia se conserva y el `find` sigue como red.

Resultado: 0 Critical, 0 Important y 2 Minor, los dos corregidos por el orquestador (RED `7081377`, GREEN `9c9620f`):

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| A1 | Minor | `kit-resolution.md`, ahora fuente única de la receta, no recogía la prohibición de rutas fijas que llevaban las skills antes de fundirse | T-10 | corregido en fix1 (`7081377`/`9c9620f`) | `agent-kits/shared/kit-resolution.md` |
| B1 | Minor | al fundir las recetas de `confluence-publish`, el bloque de staging que usa `$SCOPE` en otra llamada de Bash salía con exit 1 en silencio y no publicaba | T-10 | corregido en fix1 (`7081377`/`9c9620f`): avisa por stderr si `$SCOPE` llega vacío | `skills/confluence-publish/references/publish-and-sync.md` |

La réplica de CI en Linux sobre `8262789` sacó además 3 regresiones de pruebas, corregidas en `19cfa20` sin tocar código:
- el test de precedencia aún buscaba la forma antigua `[ -z "$R" ] && …`; ahora comprueba la forma `case "$SHAREDKIT"` en `capability-check.md` y en los agentes;
- el fixture de párrafos de `knowledge-check` encadena el reemplazo antiguo de la receta y registra el nuevo, cada uno con su motivo;
- un test de `jira-flow` llevaba su historia en el nombre; ahora se nombra por su comportamiento.
