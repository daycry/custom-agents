# T-45 — Tests que fijan prosa: medición y qué pasa al linter

Fecha: 2026-12-07 · Rama `feat/plugin-audit-2` · medido sobre `a0b5566` (tras el movimiento al linter; el único invariante movido se cuenta aparte). Lo escribe la tanda D de T-45.

## Método (reproducible)

Script: `t45d_prosa_measure.py` (entero en el anexo; se reproduce con `python t45d_prosa_measure.py <repo>`, `--json` o `--md` para esta tabla). Pasos:

1. **Corpus de prosa:** todo `.md` versionado (`git ls-files '*.md'`) menos `docs/roadmap/`, `docs/knowledge/`, `CHANGELOG*.md`, `interop/` (generado) y `*/fixtures/` (datos de prueba): 365 ficheros.
2. **Aserción de prosa:** por AST (no por línea), toda comparación `<literal> in <expr>` o `<literal> not in <expr>` de un `test_*.py` de `tests/`, `agent-kits/`, `skills/` o `evals/` cuyo literal tiene 12 o más caracteres y aparece en algún `.md` del corpus. Cuenta las que van dentro de `all(...)`, de comprensiones y las de varias líneas, y las `not in`.
3. **Mejora sobre la medición del orquestador:** solo cuenta si el test LEE un `.md` (la función, o una constante o función de módulo que usa, nombra un `.md` o un directorio de piezas). Un literal que coincide con un `.md` pero se compara con la salida de un programa (p. ej. `'herramienta de edición' in salida_del_guardarraíl`) es una **coincidencia** y se cuenta aparte.
4. **Clase propuesta por fichero** (heurística, revisada a mano en la columna Nota): «clase» si alguna aserción recorre un conjunto de piezas (bucle o `parametrize` sobre `glob`/`iterdir`/`listdir`/`walk`; una tupla fija de rutas no es una clase); «pieza» si los literales viven en piezas (`agents/`, `commands/`, `skills/`, `agent-kits/`, `hooks/`) o el fichero de test es Puerta citada en `docs/agents/CONTRACTS.md`; «redacción» el resto (solo docs de usuario, sin contrato).

## Resultado

| Medición | Ficheros de test | Aserciones |
|---|---:|---:|
| Orquestador (`assert '<literal>' in …` en una línea, literal ≥ 12 en un `.md`) | 116 | 483 |
| La misma regla repetida aquí (`t45d_prosa_legacy.py`, sobre `7a949e6`) | 105 | 366 |
| AST sin filtrar por lectura de `.md` (paso 2) | 147 | 839 |
| **AST, solo tests que leen un `.md` (pasos 2 y 3)** | **109** | **651** (122 `not in`) |
| Coincidencias (literal en un `.md`, comparado con la salida de un programa) | 64 | 186 |

La diferencia con 116/483 no se puede reconstruir sin el script del orquestador (no está en el repo); la réplica por línea da 105/366, y la medición AST con filtro de lectura es la que se usa abajo.

Clase revisada (a mano sobre la propuesta: 100 pieza, 8 redacción, 1 clase): **invariante de clase con puerta: 1** (movido al linter, abajo; ya no cuenta en la tabla); **contrato de una pieza: 107 ficheros, 646 aserciones** (27 ficheros son Puerta citada en CONTRACTS); **redacción: 2 ficheros, 5 aserciones**. Seis de las ocho «redacción» propuestas eran coincidencias que el filtro del paso 3 no separa (la función lee un `.md` y además compara otra salida: HTML exportado, un `.toml`, un mensaje del linter, una línea del ledger); van a «pieza» con su nota. Ningún fichero de la tabla queda como «clase»: el único invariante de clase con puerta medido se movió.

## Lo que pasa al linter

Criterio: (1) vale para una CLASE de piezas, (2) tiene puerta declarada en CONTRACTS, `CLAUDE.md` o `docs/CONVENTIONS.md`, (3) se comprueba de forma determinista en `scripts/lint_plugin.py` con caso que pasa y caso que falla en `tests/test_lint_plugin.py`, (4) el test original solo se borra si el linter lo cubre exactamente.

| Invariante | (1) Clase | (2) Puerta | (3) Linter y test | (4) Test original |
|---|---|---|---|---|
| Ningún `agents/*.md` nombra `export-interop` ni `CONTRACTS.md` | todos los agentes | CONTRACTS E2/E3 (la receta vive en `skills/project-extensions/references/custom-agents-repo.md` desde la T-22) y `CLAUDE.md` (las reglas de ESTE repo viven en esa referencia) | comprobación 12, `lint_agentes_sin_reglas_del_repo`, ERROR; `test_un_agente_que_nombra_las_reglas_del_repo_es_error` (falla), `test_un_agente_sin_reglas_del_repo_pasa` (pasa) y `test_ningun_agente_del_repo_nombra_las_reglas_del_repo` (el repo real, también bajo pytest) | **borrado**: `tests/test_repo_rules_out_of_agents.py::test_no_agent_names_export_interop_or_contracts` (10 nodos, uno por agente) comprobaba el mismo predicado (`'export-interop' not in texto and 'CONTRACTS.md' not in texto`) sobre el mismo conjunto (`agents/*.md`) |

`python scripts/lint_plugin.py` → 0 errores y los mismos 16 avisos antes y después; `python evals/check.py` → 0 errores; `python scripts/export-interop.py --check` → 84 ficheros al día.

Candidatos revisados que **no** pasan (y por qué):

| Fichero | Lo que comprueba | Condición que falla |
|---|---|---|
| `tests/test_kit_line_precedence_and_roles.py::test_the_shared_recipe_has_the_same_precedence` | en todo agente, `[ -z "$R" ] && ` precede a `[ -f "$SHAREDKIT/${M##*/}" ]` (regla 5 de CONVENTIONS) | (4): el mismo test fija además `agent-kits/shared/capability-check.md`; moverlo duplicaría sin borrar nada, y es una receta de código, no prosa |
| `tests/test_knowledge_services.py::test_ningun_hook_invoca_el_nucleo_con_intent` | ningún hook pasa `--intent`/`--backends-dir` a `knowledge-find.py` | no es prosa (recorre el código de `hooks/`) y ya es la Puerta citada por `::` de E18 |
| `tests/test_plugin_root_resolution.py` (`_recetas_de_piezas`) | la receta de cada agente y comando resuelve el bundle en los tres runtimes | conducta (ejecuta la receta en bash); el literal solo localiza la línea |
| `tests/test_native_guardrail_dispatch.py::test_guides_describe_lite_as_a_subagents_preset_not_the_current_thread` | ninguna guía dice que lite implementa en el hilo actual | (1): las guías son docs de usuario, no una clase de piezas; heurística por párrafo, no determinista en el sentido del linter |
| `tests/test_export_interop.py` (bucle sobre `interop/codex/agents`) | claves de los `.toml` generados | no es prosa (salida del exportador) |

## Redacción (frágiles; no se borran en esta tarea)

| Fichero | Aserciones | Literal | Recomendación |
|---|---:|---|---|
| `tests/test_user_handbooks.py` | 3 | `--reasoning=high`, `Validar specs OpenAPI`, `cambios incompatibles entre versiones` (guías de usuario) | atar cada fila a la conducta que describe (la orden de Codex que existe, la salida de `openapi-lint.py --diff`) o dejar solo la negativa que protege de una afirmación falsa |
| `agent-kits/shared/test_journal_espera_minima_desde_la_primera_espera_real.py` | 2 | `max(_ARRANQUE + 0,35 s, primera espera + 0,10 s)` en `journal-io.py` y en `docs/agents/implementer.md` | la mitad de código ya se ata a las constantes (`_PRESUPUESTO_PROCESO`, `_ESPERA_MINIMA`); la de la doc debería derivar la frase de esas constantes en vez de copiar la fórmula |

## Tabla por fichero

| Fichero | Aserciones | `not in` | En bucle de clase | Citado en CONTRACTS | `.md` tocados | Clase | Nota |
|---|---:|---:|---:|:---:|---:|---|---|
| `agent-kits/shared/test_doctor.py` | 39 | 5 | 0 | sí | 173 | pieza |  |
| `agent-kits/shared/test_task_brief.py` | 35 | 13 | 0 | sí | 103 | pieza |  |
| `agent-kits/shared/test_roadmap_sync.py` | 29 | 2 | 0 | sí | 28 | pieza |  |
| `tests/test_dev_cycle_split.py` | 26 | 4 | 0 | no | 74 | pieza |  |
| `agent-kits/shared/test_journal.py` | 23 | 5 | 0 | sí | 71 | pieza |  |
| `tests/test_hooks_shell.py` | 21 | 8 | 0 | no | 98 | pieza |  |
| `tests/test_ledger_lint.py` | 18 | 10 | 0 | no | 67 | pieza |  |
| `agent-kits/shared/test_scope_check.py` | 17 | 2 | 0 | sí | 49 | pieza |  |
| `tests/test_coverage_check.py` | 17 | 5 | 0 | sí | 46 | pieza |  |
| `tests/test_review_jira_owner.py` | 16 | 1 | 0 | no | 94 | pieza |  |
| `tests/test_knowledge_prompt_split.py` | 15 | 1 | 0 | no | 81 | pieza |  |
| `tests/test_native_guardrail_dispatch.py` | 15 | 1 | 1 | no | 91 | pieza | el bucle recorre las guías de usuario (docs, no una clase de piezas) con una heurística por párrafo; el resto fija el despacho nativo |
| `agent-kits/shared/test_guardrail_check.py` | 13 | 0 | 0 | no | 58 | pieza |  |
| `tests/test_fragments_on_demand.py` | 13 | 5 | 0 | no | 82 | pieza |  |
| `tests/test_gate_de_cobertura_en_el_brief_y_commit_por_lista_blanca.py` | 13 | 2 | 0 | no | 38 | pieza |  |
| `skills/jira-sync/scripts/test_jira_flow.py` | 12 | 0 | 0 | no | 25 | pieza |  |
| `tests/test_lint_plugin.py` | 12 | 8 | 0 | no | 85 | pieza |  |
| `tests/test_review_phase_view_prose_contracts.py` | 12 | 2 | 0 | no | 40 | pieza |  |
| `evals/test_evals.py` | 11 | 1 | 0 | no | 16 | pieza |  |
| `tests/test_roadmap_dueno_unico_del_indice_y_cierre_del_ledger.py` | 11 | 0 | 0 | no | 31 | pieza |  |
| `tests/test_export_skills.py` | 10 | 1 | 0 | no | 76 | pieza |  |
| `tests/test_plugin_panel.py` | 10 | 4 | 0 | no | 118 | pieza |  |
| `tests/test_hook_network_egress.py` | 9 | 2 | 0 | no | 37 | pieza |  |
| `tests/test_integration_decoupling.py` | 9 | 1 | 0 | sí | 71 | pieza |  |
| `skills/changelog-sync/scripts/test_changelog_sync.py` | 8 | 3 | 0 | no | 18 | pieza |  |
| `tests/test_once_per_cycle_context.py` | 8 | 0 | 0 | no | 34 | pieza |  |
| `tests/test_quick_path_gates.py` | 8 | 0 | 0 | no | 39 | pieza |  |
| `tests/test_roadmap_la_prosa_y_el_panel_dicen_lo_que_hace_la_herramienta.py` | 8 | 2 | 0 | no | 26 | pieza |  |
| `agent-kits/shared/test_ledger_write_transitions.py` | 7 | 2 | 0 | no | 12 | pieza |  |
| `agent-kits/shared/test_work_resume.py` | 7 | 1 | 0 | no | 12 | pieza |  |
| `tests/test_docs_alignment_with_code_and_shipped_paths.py` | 7 | 0 | 0 | no | 14 | pieza |  |
| `tests/test_hook_processes.py` | 7 | 1 | 0 | no | 11 | pieza |  |
| `tests/test_project_extensions_skill.py` | 7 | 0 | 0 | no | 51 | pieza |  |
| `tests/test_rationalization_tables.py` | 7 | 1 | 0 | no | 26 | pieza |  |
| `tests/test_release.py` | 7 | 1 | 0 | no | 17 | pieza |  |
| `tests/test_confluence_scope.py` | 6 | 0 | 0 | no | 24 | pieza |  |
| `tests/test_review_cycle_owner.py` | 6 | 1 | 0 | no | 18 | pieza |  |
| `agent-kits/shared/test_retro_gate.py` | 5 | 0 | 0 | no | 31 | pieza |  |
| `agent-kits/shared/test_usage_meter.py` | 5 | 0 | 0 | no | 39 | pieza |  |
| `tests/test_export_interop.py` | 5 | 1 | 1 | sí | 12 | pieza | el bucle recorre los .toml GENERADOS (salida del exportador), no prosa |
| `tests/test_knowledge_services.py` | 5 | 0 | 0 | sí | 59 | pieza | el bucle de clase recorre el CÓDIGO de hooks/ (no prosa) y ya es la puerta citada de E18; el resto fija el contrato del router y de knowledge-sync |
| `tests/test_session_context.py` | 5 | 0 | 0 | no | 24 | pieza |  |
| `tests/test_lite_profile.py` | 4 | 0 | 0 | sí | 19 | pieza |  |
| `tests/test_panel_limpieza_de_la_exportacion_y_recorte_anonimizado.py` | 4 | 1 | 0 | no | 22 | pieza |  |
| `tests/test_plugin_root_resolution.py` | 4 | 0 | 1 | no | 48 | pieza | el bucle sobre agentes/comandos ejecuta su receta en bash: conducta, no prosa; el literal solo localiza la línea |
| `tests/test_retired_backends_absent.py` | 4 | 2 | 0 | sí | 25 | pieza |  |
| `tests/test_training_data_services.py` | 4 | 1 | 0 | no | 55 | pieza |  |
| `agent-kits/shared/test_journal_curation_handoff.py` | 3 | 1 | 0 | no | 43 | pieza |  |
| `agent-kits/shared/test_review_resume.py` | 3 | 0 | 0 | no | 11 | pieza |  |
| `tests/test_console_encoding.py` | 3 | 3 | 0 | no | 6 | pieza |  |
| `tests/test_doctor_notes_in_docs.py` | 3 | 0 | 0 | no | 42 | pieza |  |
| `tests/test_doctrina_viaja.py` | 3 | 0 | 0 | no | 10 | pieza |  |
| `tests/test_knowledge_find.py` | 3 | 0 | 0 | sí | 4 | pieza |  |
| `tests/test_knowledge_router_read.py` | 3 | 2 | 0 | no | 9 | pieza |  |
| `tests/test_merged_pieces_keep_their_content.py` | 3 | 0 | 0 | no | 22 | pieza |  |
| `tests/test_panel_live_ui.py` | 3 | 2 | 0 | sí | 7 | pieza |  |
| `tests/test_repo_rules_out_of_agents.py` | 3 | 0 | 0 | no | 11 | pieza | su invariante de clase (ningún agente nombra `export-interop` ni `CONTRACTS.md`) pasó al linter; lo que queda fija el mecanismo de custom-agents-repo.md y la referencia sin-ui de qa |
| `tests/test_user_handbooks.py` | 3 | 0 | 0 | no | 2 | redacción |  |
| `agent-kits/knowledge-curator/test_curator_gate.py` | 2 | 0 | 0 | sí | 12 | pieza |  |
| `agent-kits/shared/test_journal_espera_minima_desde_la_primera_espera_real.py` | 2 | 0 | 0 | no | 1 | redacción |  |
| `agent-kits/shared/test_knowledge_view.py` | 2 | 0 | 0 | sí | 5 | pieza |  |
| `agent-kits/shared/test_ledger_archive.py` | 2 | 1 | 0 | no | 18 | pieza |  |
| `agent-kits/shared/test_progress_report.py` | 2 | 0 | 0 | sí | 5 | pieza |  |
| `skills/adversarial-review/scripts/test_review_lens_select.py` | 2 | 0 | 0 | sí | 13 | pieza |  |
| `skills/knowledge-services/scripts/test_knowledge_sync.py` | 2 | 0 | 0 | sí | 12 | pieza |  |
| `skills/training-data-services/scripts/test_export_cases.py` | 2 | 0 | 0 | sí | 30 | pieza |  |
| `tests/test_artifact_renderer.py` | 2 | 0 | 0 | no | 6 | pieza |  |
| `tests/test_ci_skill_suites.py` | 2 | 0 | 0 | no | 11 | pieza |  |
| `tests/test_confluence_cli_additional.py` | 2 | 0 | 0 | no | 30 | pieza |  |
| `tests/test_hooks_config.py` | 2 | 0 | 0 | no | 5 | pieza |  |
| `tests/test_integration_adapters.py` | 2 | 0 | 0 | sí | 46 | pieza |  |
| `tests/test_journal_initiative_at_capture.py` | 2 | 1 | 0 | no | 3 | pieza |  |
| `tests/test_journal_single_current_initiative_rule.py` | 2 | 0 | 0 | no | 1 | pieza |  |
| `tests/test_knowledge_category_documentation.py` | 2 | 0 | 0 | no | 11 | pieza |  |
| `tests/test_model_runtime_projection.py` | 2 | 1 | 0 | no | 6 | pieza | coincidencia: las claves se comparan con el .toml proyectado, no con INTEROP |
| `tests/test_module_selection.py` | 2 | 1 | 0 | no | 41 | pieza |  |
| `tests/test_outbox_red_line_and_published_figures.py` | 2 | 0 | 0 | no | 6 | pieza |  |
| `tests/test_panel_activity_server.py` | 2 | 0 | 0 | sí | 39 | pieza |  |
| `tests/test_panel_plan_ui.py` | 2 | 1 | 0 | no | 11 | pieza |  |
| `tests/test_panel_vendor.py` | 2 | 0 | 0 | no | 1 | pieza |  |
| `tests/test_suites_no_pytest.py` | 2 | 1 | 0 | no | 7 | pieza |  |
| `skills/knowledge-services/scripts/test_backends_init.py` | 1 | 0 | 0 | no | 10 | pieza |  |
| `skills/knowledge-services/scripts/test_knowledge_sync_replay.py` | 1 | 0 | 0 | sí | 6 | pieza |  |
| `tests/test_bench_hooks.py` | 1 | 0 | 0 | no | 11 | pieza |  |
| `tests/test_ci_manual_copy.py` | 1 | 0 | 0 | sí | 1 | pieza |  |
| `tests/test_codex_command_transport.py` | 1 | 0 | 0 | no | 3 | pieza |  |
| `tests/test_control_center_http.py` | 1 | 1 | 0 | no | 1 | pieza |  |
| `tests/test_dashboard.py` | 1 | 0 | 0 | sí | 57 | pieza |  |
| `tests/test_implementer_core.py` | 1 | 0 | 0 | no | 4 | pieza |  |
| `tests/test_kit_line_injection.py` | 1 | 0 | 0 | no | 8 | pieza |  |
| `tests/test_kit_line_precedence_and_roles.py` | 1 | 0 | 0 | no | 11 | pieza |  |
| `tests/test_kit_path_injection.py` | 1 | 0 | 0 | no | 23 | pieza |  |
| `tests/test_knowledge_candidates.py` | 1 | 0 | 0 | no | 42 | pieza |  |
| `tests/test_knowledge_index.py` | 1 | 0 | 0 | no | 2 | pieza | coincidencia: «fuera de la tabla» es el mensaje de lint_knowledge_index |
| `tests/test_knowledge_router.py` | 1 | 0 | 0 | sí | 1 | pieza |  |
| `tests/test_ledger_single_parser.py` | 1 | 0 | 0 | no | 4 | pieza |  |
| `tests/test_memory_path.py` | 1 | 1 | 0 | no | 1 | pieza |  |
| `tests/test_nemesis_tools.py` | 1 | 0 | 0 | no | 1 | pieza |  |
| `tests/test_panel_console_perf.py` | 1 | 0 | 0 | no | 5 | pieza |  |
| `tests/test_panel_export.py` | 1 | 1 | 0 | no | 3 | pieza | coincidencia: `not in` sobre el HTML exportado, no sobre la doc |
| `tests/test_panel_memory_server.py` | 1 | 1 | 0 | sí | 1 | pieza |  |
| `tests/test_panel_review_panel_server.py` | 1 | 1 | 0 | sí | 3 | pieza |  |
| `tests/test_panel_review_ui.py` | 1 | 1 | 0 | no | 3 | pieza | coincidencia: `not in` sobre el HTML de la página, no sobre la doc |
| `tests/test_project_pieces.py` | 1 | 0 | 0 | no | 61 | pieza |  |
| `tests/test_red_line_replay_and_doc_notes.py` | 1 | 1 | 0 | no | 1 | pieza | coincidencia: `not in` sobre una línea del ledger y los CHANGELOG, no sobre docs/INSTALL.md |
| `tests/test_resume_curation.py` | 1 | 1 | 0 | no | 7 | pieza |  |
| `tests/test_test_names_by_behaviour.py` | 1 | 0 | 0 | no | 1 | pieza | precondición del test de mutación de citas (la cita existe para mutarla), no redacción |
| `tests/test_token_efficiency_distribution.py` | 1 | 0 | 0 | no | 1 | pieza |  |
| `tests/test_worklog.py` | 1 | 0 | 0 | no | 12 | pieza |  |

## Anexo: scripts de la medición

El scratchpad no es durable: los dos scripts van aquí enteros. Se ejecutan desde cualquier sitio con la raíz del repo como argumento (`python t45d_prosa_measure.py <repo> [--json|--md]`, `python t45d_prosa_legacy.py <repo>`).

### `t45d_prosa_measure.py`

```python
"""Medición de los tests que fijan prosa (T-45 tanda D). Reproducible: `python t45d_prosa.py <repo> [--json]`.

Método:
1. Corpus de prosa: todo `.md` versionado (`git ls-files '*.md'`) menos `docs/roadmap/`, `docs/knowledge/`,
   `CHANGELOG*.md`, `interop/` (generado) y `tests/fixtures/`/`evals/fixtures/` (datos de prueba).
2. Aserciones de prosa: por AST, toda comparación `<literal> in <expr>` o `<literal> not in <expr>` de un test
   (`tests/`, `agent-kits/`, `skills/`, `evals/`, ficheros `test_*.py`) cuyo lado izquierdo es una cadena de 12 o
   más caracteres que aparece literalmente en algún `.md` del corpus. Cuenta también las que no van en un `assert`
   (p. ej. dentro de `all(...)`); la medición del orquestador solo veía `assert '<literal>' in …` en una línea.
   Y solo si el test LEE un `.md`: la función (o una función o constante de módulo que usa) nombra un `.md` o un
   directorio de piezas. Un literal que coincide con un `.md` pero se compara con la salida de un programa (p. ej.
   `'herramienta de edición' in salida_del_guardarrail`) es una coincidencia y se cuenta aparte.
3. Por aserción: `.md` donde aparece el literal, si va dentro de un bucle `for` sobre un conjunto de piezas
   (iterable que ENUMERA ficheros con `glob`/`rglob`/`iterdir`/`listdir`/`walk` o un generador de piezas del
   propio test; una tupla fija de rutas no es una clase) y si es `not in`.
4. Por fichero: recuento, piezas tocadas y una clase PROPUESTA (heurística, revisada a mano en `prosa.md`):
   - «clase»: alguna aserción recorre un conjunto de piezas;
   - «pieza»: los literales viven en piezas (`agents/`, `commands/`, `skills/`, `agent-kits/`, `hooks/`) o en un
     contrato citado por `docs/agents/CONTRACTS.md` (el fichero de test aparece en su columna Puerta);
   - «redacción»: el resto (los literales solo viven en docs de usuario sin contrato).
"""
import ast, json, re, subprocess, sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(sys.argv[1]).resolve()
MIN = 12

def git_ls(*patterns):
    return subprocess.run(['git', 'ls-files', *patterns], cwd=ROOT, capture_output=True, text=True,
                          encoding='utf-8').stdout.split('\n')

def in_corpus(rel):
    return rel.endswith('.md') and not (rel.startswith(('docs/roadmap/', 'docs/knowledge/', 'interop/'))
                                        or re.match(r'(.*/)?CHANGELOG[^/]*\.md$', rel) or '/fixtures/' in rel)

CORPUS = {rel: (ROOT / rel).read_text(encoding='utf-8', errors='replace') for rel in git_ls('*.md') if rel and in_corpus(rel)}
PIECE = re.compile(r'^(agents|commands|skills|agent-kits|hooks)/')
CONTRACTS = (ROOT / 'docs/agents/CONTRACTS.md').read_text(encoding='utf-8')
TEST_FILES = [rel for rel in git_ls('tests/*.py', 'agent-kits/*.py', 'skills/*.py', 'evals/*.py')
              if rel and Path(rel).name.startswith('test_') and '/fixtures/' not in rel]

def loops_over_pieces(node):
    src = ast.unparse(node.iter)
    return bool(re.search(r'glob|iterdir|listdir|walk|_piezas|_recetas', src))

MD_HINT = re.compile(r"\.md(?!\w)|'(?:agents|commands|skills)'|SKILL|README|CONVENTIONS|CONTRACTS|FLOWS")

def md_names(tree):
    """Module-level names (constants and helpers) whose source names a `.md` or a pieces directory."""
    names = set()
    for node in tree.body:
        src = ast.unparse(node)
        if not MD_HINT.search(src):
            continue
        if isinstance(node, (ast.Assign, ast.AnnAssign)):
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            names |= {t.id for t in targets if isinstance(t, ast.Name)}
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and not node.name.startswith('test_'):
            names.add(node.name)
    return names

class Finder(ast.NodeVisitor):
    def __init__(self, md):
        self.stack, self.hits, self.md, self.reads = [], [], md, [False]
    def visit_FunctionDef(self, node):
        src = ast.unparse(node)
        self.reads.append(bool(MD_HINT.search(src)) or any(re.search(r'(?<!\w)' + re.escape(n) + r'(?!\w)', src) for n in self.md))
        # `@pytest.mark.parametrize('agent', sorted(p.name for p in (ROOT / 'agents').glob('*.md')))`: el test entero
        # recorre una clase de piezas
        param = any('parametrize' in ast.unparse(d) and re.search(r'glob|iterdir|listdir', ast.unparse(d))
                    for d in node.decorator_list)
        self.stack.append(param); self.generic_visit(node); self.stack.pop(); self.reads.pop()
    visit_AsyncFunctionDef = visit_FunctionDef
    def visit_For(self, node):
        self.stack.append(loops_over_pieces(node)); self.generic_visit(node); self.stack.pop()
    def visit_comprehension(self, node):
        self.stack.append(loops_over_pieces(node)); self.generic_visit(node); self.stack.pop()
    def visit_Compare(self, node):
        if (len(node.ops) == 1 and isinstance(node.ops[0], (ast.In, ast.NotIn))
                and isinstance(node.left, ast.Constant) and isinstance(node.left.value, str)
                and len(node.left.value) >= MIN):
            lit = node.left.value
            docs = sorted(rel for rel, text in CORPUS.items() if lit in text)
            if docs:
                self.hits.append({'line': node.lineno, 'literal': lit, 'not_in': isinstance(node.ops[0], ast.NotIn),
                                  'class_loop': any(self.stack), 'docs': docs, 'reads_md': self.reads[-1]})
        self.generic_visit(node)

rows, COINCIDENCES = [], []
for rel in TEST_FILES:
    try:
        tree = ast.parse((ROOT / rel).read_text(encoding='utf-8'))
    except SyntaxError:
        continue
    finder = Finder(md_names(tree)); finder.visit(tree)
    COINCIDENCES.extend((rel, h) for h in finder.hits if not h['reads_md'])
    finder.hits = [h for h in finder.hits if h['reads_md']]
    if not finder.hits:
        continue
    docs = Counter(d for h in finder.hits for d in h['docs'])
    pieces = sorted({d for d in docs if PIECE.match(d)})
    cited = Path(rel).name in CONTRACTS
    if any(h['class_loop'] and any(PIECE.match(d) for d in h['docs']) for h in finder.hits):
        kind = 'clase'
    elif pieces or cited:
        kind = 'pieza'
    else:
        kind = 'redacción'
    rows.append({'file': rel, 'asserts': len(finder.hits), 'not_in': sum(h['not_in'] for h in finder.hits),
                 'class_loop': sum(h['class_loop'] for h in finder.hits), 'cited_in_contracts': cited,
                 'docs': len(docs), 'top_docs': [d for d, _ in docs.most_common(3)], 'kind': kind,
                 'hits': finder.hits})
rows.sort(key=lambda r: (-r['asserts'], r['file']))
# revisión a mano de la clase propuesta (paso 4): lo que la heurística no puede saber
REVIEWED = {
    'tests/test_repo_rules_out_of_agents.py': ('pieza', 'su invariante de clase (ningún agente nombra `export-interop` '
        'ni `CONTRACTS.md`) pasó al linter; lo que queda fija el mecanismo de custom-agents-repo.md y la referencia '
        'sin-ui de qa'),
    'tests/test_model_runtime_projection.py': ('pieza', 'coincidencia: las claves se comparan con el .toml proyectado, '
        'no con INTEROP'),
    'tests/test_knowledge_index.py': ('pieza', 'coincidencia: «fuera de la tabla» es el mensaje de lint_knowledge_index'),
    'tests/test_panel_export.py': ('pieza', 'coincidencia: `not in` sobre el HTML exportado, no sobre la doc'),
    'tests/test_panel_review_ui.py': ('pieza', 'coincidencia: `not in` sobre el HTML de la página, no sobre la doc'),
    'tests/test_red_line_replay_and_doc_notes.py': ('pieza', 'coincidencia: `not in` sobre una línea del ledger y los '
        'CHANGELOG, no sobre docs/INSTALL.md'),
    'tests/test_test_names_by_behaviour.py': ('pieza','precondición del test de mutación de citas (la cita existe para '
        'mutarla), no redacción'),
    'tests/test_knowledge_services.py': ('pieza', 'el bucle de clase recorre el CÓDIGO de hooks/ (no prosa) y ya es la '
        'puerta citada de E18; el resto fija el contrato del router y de knowledge-sync'),
    'tests/test_plugin_root_resolution.py': ('pieza', 'el bucle sobre agentes/comandos ejecuta su receta en bash: conducta, '
        'no prosa; el literal solo localiza la línea'),
    'tests/test_native_guardrail_dispatch.py': ('pieza', 'el bucle recorre las guías de usuario (docs, no una clase de '
        'piezas) con una heurística por párrafo; el resto fija el despacho nativo'),
    'tests/test_export_interop.py': ('pieza', 'el bucle recorre los .toml GENERADOS (salida del exportador), no prosa'),
}
for r in rows:
    r['kind_reviewed'], r['why'] = REVIEWED.get(r['file'], (r['kind'], ''))
if '--md' in sys.argv:
    print('| Fichero | Aserciones | `not in` | En bucle de clase | Citado en CONTRACTS | `.md` tocados | Clase | Nota |')
    print('|---|---:|---:|---:|:---:|---:|---|---|')
    for r in rows:
        print(f"| `{r['file']}` | {r['asserts']} | {r['not_in']} | {r['class_loop']} | {'sí' if r['cited_in_contracts'] else 'no'} "
              f"| {r['docs']} | {r['kind_reviewed']} | {r['why']} |")
    sys.exit(0)
if '--json' in sys.argv:
    json.dump(rows, sys.stdout, ensure_ascii=False, indent=1)
else:
    print(f"corpus: {len(CORPUS)} .md · ficheros de test con prosa: {len(rows)} · aserciones: {sum(r['asserts'] for r in rows)}"
          f" · coincidencias (no leen un .md): {len(COINCIDENCES)} en {len({f for f, _ in COINCIDENCES})} ficheros")
    print('propuesta', Counter(r['kind'] for r in rows), 'revisada', Counter(r['kind_reviewed'] for r in rows))
    for r in rows:
        print(r['asserts'], r['not_in'], r['class_loop'], r['cited_in_contracts'], r['kind'], r['file'], r['top_docs'])
```

### `t45d_prosa_legacy.py`

```python
"""Réplica de la medición del orquestador: `assert '<literal>' in …` en una línea, literal >= 12 caracteres
presente en algún .md del corpus (mismo corpus que t45d_prosa.py)."""
import re, subprocess, sys
from pathlib import Path
ROOT = Path(sys.argv[1]).resolve()
ls = lambda *p: [l for l in subprocess.run(['git', 'ls-files', *p], cwd=ROOT, capture_output=True, text=True, encoding='utf-8').stdout.split('\n') if l]
corpus = [(ROOT / r).read_text(encoding='utf-8', errors='replace') for r in ls('*.md')
          if not (r.startswith(('docs/roadmap/', 'docs/knowledge/', 'interop/')) or re.match(r'(.*/)?CHANGELOG[^/]*\.md$', r) or '/fixtures/' in r)]
RX = re.compile(r'''assert\s+(['"])((?:(?!\1).){12,}?)\1\s+in\b''')
files = n = 0
for rel in ls('tests/*.py', 'agent-kits/*.py', 'skills/*.py'):
    if not Path(rel).name.startswith('test_'):
        continue
    hits = [m[2] for m in RX.finditer((ROOT / rel).read_text(encoding='utf-8')) if any(m[2] in t for t in corpus)]
    if hits:
        files += 1; n += len(hits)
print(f'legacy: {files} ficheros, {n} aserciones')
```
