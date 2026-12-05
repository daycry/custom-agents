# T-32 — Inventario de la retirada de la captura en vivo (plugin-audit-2)

> Lo escribió el implementer y lo copió el orquestador (la guardia del implementer reserva `testing/` a qa). Fecha: 2026-12-05. Líneas medidas con
> `wc -l` sobre `HEAD` antes de borrar.

## Medida

| Retirado | Líneas |
|---|---:|
| Código: `case-recorder.py` 3.343 · `case_schema.py` 661 · `dataset-assembler.py` 1.455 · `dedup.py` 659 · `propose-from-case.py` 282 | 6.400 |
| Tests de la skill: `test_case_recorder.py` 6.414 · `test_case_schema.py` 954 · `test_dataset_assembler.py` 2.743 · `test_dedup.py` 842 · `test_propose_from_case.py` 700 · `test_assets.py` 244 | 11.897 |
| `tests/test_gold_handoff_additional.py` | 154 |
| `assets/` (case store de ejemplo, `training.example.json`, README) + `references/` (case-schema, recorder, dataset) | 675 |
| Tests de repo y kit retirados o reescritos (`git diff --numstat`): `test_training_data_services.py` −409/+20 · `test_capabilities.py` −487/+29 · `test_doctor.py` −37/+26 · `test_console_encoding.py` −25/+2 | −958/+77 |
| `capabilities.py` −153/+19 · `copias.json` −19 (bloque `shingles_ventana`) · `code-health.py` −2 (marcas del bloque) | −174/+19 |

Añadido: `export-cases.py` (≈ 430 líneas) + `test_export_cases.py` (17 tests) + 6 fixtures sintéticas.

## Dónde acaba cada conducta

| Conducta de la captura en vivo | Destino |
|---|---|
| Petición literal del caso (`request`) | `request` = Descripción de la tarea (ledger). |
| Contexto y restricciones (`context`, `constraints`) | `brief`: criterios, `Archivos`, `Verificación` (los campos que inyecta `task-brief.py`). |
| Trayectoria sin chain-of-thought (`trajectory`, `CLAVES_COT`) | `trayectoria`: pasos y nombres de herramienta por ventana medida, leídos de la transcripción local de Claude Code / Codex / OpenCode; `thinking`, `redacted_thinking` y `reasoning` se descartan, y tampoco sale el texto de la conversación (más estricto que antes). Sin fuente: `null` + motivo. |
| `outcome` / `supersedes_case` (success · failure · corrected) | `veredictos` (trazas de revisión por intento, gaps con grado y estado) + ventanas `T-XX-fixN` dentro de `trayectoria`. |
| `artifacts` (referencias `{path, hash, kind}`) | `diff`: commits de la tarea (sha, asunto, tamaño), nunca el parche. |
| Gold humano atado al contenido (`approved_by_human`, `content_hash`, `firma_gold`, `es_gold`/`atado`) | `gold.jsonl` humano `{case_id, content_hash, approved_by, approved_at}`; `approved` solo con hash vigente, si no `pending`. |
| Redacción fail-closed (`RedaccionNoDisponible`) | `redact.py` (`redactar` + `anonimizar`); sin él, exit 2 (`SinRedaccion`). |
| Nunca sobrescribe ni borra un export (`_abrir_exclusivo`, `_enlazar_sin_sobrescribir`) | Destino abierto con `open(..., "xb")`; si existe, exit 1 y no se toca. |
| Rutas de terceros no se siguen (enlaces, traversal) | Lectores sin enlaces simbólicos (`os.walk(followlinks=False)`, `islink`/`is_junction`), solo dentro de la carpeta del runtime; la `transcriptDir` del estado no se usa. |
| Determinismo (ids, índice, manifiesto con hashes) | JSONL con orden estable, claves ordenadas y sin fecha de ejecución: dos ejecuciones → mismos bytes. |
| Puente Gold → `knowledge-curator` (`propose-from-case.py`, `bridge_to_curator`) | Se retira el puente específico; el rol se conserva en el servicio común `agent-kits/shared/knowledge-curation.py propose` (proponer, nunca aprobar) y `knowledge-curator` sigue siendo el único que aprueba. Gold no aprueba conocimiento. |
| Capacidad `training` en `/setup` y `/doctor` | `/setup` ya no la ofrece; `capabilities.py` la registra como **retirada**: sin `training.json`, cero impacto; con uno antiguo, ⚠️ (nunca ❌) con el arreglo «exporta con `export-cases.py`». Regla genérica nueva en `doctor.py`: `health.estado == "retirada"` → aviso saneado. |
| Presupuesto de `/doctor` para capacidades lentas (`plazo_restante`, #164) | Se conserva en `capabilities.py`; su test pasa a una capacidad sintética (`test_enumerar_passes_the_remaining_budget_to_a_capability`). |
| Hooks nunca capturan casos ni tocan el store | `tests/test_hooks_shell.py` conserva los dos tests (sin red, sin nombrar el store ni el exportador; un store antiguo intacto). |
| Near-duplicates (`dedup.py`, PPJoin) y partición benchmark por familia | **Se pierden** (decisión del usuario 2026-12-04, opción (a)); `code-health` conserva su función `shingles` (deja de ser copia declarada). |
| Caso genérico de dominio (`metrics` opacas, peticiones que no son T-XX) | **Se pierde** (aceptado por el usuario, `evaluacion-training.md` §1). |
| `dev-cycle-dataset` (consumidor previsto, 0/8) | Ledger `cancelado`, tareas `cancelado`, nota «Superada por evaluación» con puntero a T-31/T-32; índice `· estado: cancelada`. Pendiente del orquestador: spec `obsoleta`, design `obsoleto`, plan `Estado` `cancelado` (la guardia bloquea esos ficheros al implementer). |

## Memoria

ADR-019 (`propuesta`, case store fuera de Git y de `docs/knowledge/`) queda obsoleto por esta decisión:
ya no hay case store. No se edita aquí (es de `knowledge-curator`, T-37).
