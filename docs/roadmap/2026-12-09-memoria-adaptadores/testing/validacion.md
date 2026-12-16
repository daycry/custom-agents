# Validación de adaptadores opcionales

Revisión del 15 de diciembre de 2026 con Astra 6.3. Se trabajó sobre la base `d14e3e4` en la rama `codex/roadmap-integrado`. Kairos mantiene su configuración. Ambos adaptadores nuevos requieren activación explícita. El cambio conserva los diez ficheros del núcleo que enumera `test_nucleo_sin_backend_concreto.py`.

## Alcance comprobado

| Fase | Casos cubiertos | Evidencia |
|---|---|---|
| T-01 | Configuración, diagnóstico por operación, asociación de observaciones por ID y proyecto, orden, lotes y límites | `test_claude_mem_observations.py`, `test_project_diagnostics_and_token_isolation`, `test_cli_sync_check_router_and_session_policy` |
| T-02 | Publicar, detectar omisiones, repetir el mismo cuerpo tras perder la confirmación, evitar revocar un ID compartido, recuperar un borrado interrumpido, clasificar 400, 401, 403, 404, 413 y 503, reconstruir tras pérdida de la nota | `test_timeout_after_commit_replays_immutable_body`, `test_recover_after_write_before_delete`, `test_worker_deletion_outcomes`, `test_saved_413_is_permanent_and_not_retried`, `test_failed_rebuild_is_not_acknowledged_by_old_receipt` |
| T-03 | Verificar carpeta, corpus aprobado y ruta, versión, proyecto, huella y fuentes antes y después de consultar | `test_invalid_export_directory`, `test_real_corpus_and_query_binding` |
| T-04 | Reanudar una escritura, mantener el manifiesto y respetar ficheros ajenos. Advertir de indexación pendiente al superar 24 h | `test_export_resumes_after_partial_write`, `test_export_is_repeatable_only_removes_owned_and_never_touches_unrelated`, `test_bridge_age_and_ownership` |
| T-05 | Activación explícita, categorías separadas para tres destinos, respuestas no disponibles, carga sin red ni lectura de configuración y arneses con dobles | `test_independent_routing_in_one_project`, `test_unavailable_transports_preserve_pending_work`, `test_backends_init.py`, `test_local_harness` |
| T-06 | Guías bilingües, registro de cambios, inventario de distribución y límites del núcleo | `test_retired_backends_absent.py`, `test_nucleo_sin_backend_concreto.py`, interop y lint |
| T-07 | Se excluyen resúmenes de sesión. Cada ocurrencia genera una identidad propia. Las publicaciones ordinarias nunca drenan la cola de hitos | `test_worker_milestones_are_opt_in_and_distinguish_occurrences`, `test_disabled_milestones_not_replayed_during_publication` |
| T-08 | Se comprobó la ruta de omisión y se ejecutaron los dos contratos contra dobles. La comprobación de versiones instaladas queda pendiente | `tests/integration/claude-mem-it.py` y `tests/integration/kwipu-it.py` |

Los casos sin nombre de fichero se encuentran en [test_optional_projections.py](../../../../skills/knowledge-services/scripts/test_optional_projections.py). Las pruebas sustituyen el transporte y bloquean conexiones de socket. La de categorías verifica la selección que recibe cada adaptador y deja las operaciones de Kairos a su propia batería. El reloj simulado adelanta 61 segundos para probar la recuperación tras el aplazamiento del motor.

## Resultados

- La batería de publicación, registro de adaptadores y hooks terminó con 803 pruebas aprobadas y 8 omitidas en Linux. En Windows pasaron los 8 casos específicos de esa plataforma de las suites de contención, configuración y revocación. En Linux también pasaron las 1.116 pruebas del enrutador y la redacción de datos. El contenedor usó una copia aislada sin red.

- Windows con Python 3.13 y Linux con Python 3.11 sin red pasaron los 85 casos de adaptadores, observaciones, carga, núcleo, referencias históricas y contexto por fichero. Se añadieron y ejecutaron después dos pruebas del recorrido por comandos y la antigüedad de indexación.
- El grupo de regresión de consola, conocimiento, hooks y límites del contexto pasó 329 pruebas en Linux. El grupo de consola pasó 75 en Windows. También pasaron 79 casos Node y los 12 de E2E-09. Los recuentos se solapan.
- En Linux pasaron 18 controles seleccionados de codificación. Python emitió un aviso por una secuencia de escape en el análisis de fuentes. El linter del plugin informó de 16 avisos previos de documentación y cero errores. Se validaron 229 evaluaciones y 84 ficheros de interoperabilidad.
- El barrido de líneas añadidas y ficheros nuevos del cambio no encontró rutas de usuario ni direcciones de correo. La única coincidencia textual del filtro corresponde a los prefijos genéricos que describe el propio criterio CA-24 al marcar su casilla. El fichero de configuración local queda fuera del cambio.

## Reproducción

```text
python -m pytest -q skills/knowledge-services/scripts tests/test_retired_backends_absent.py tests/test_hook_network_egress.py
python -m pytest -q tests/test_file_context.py tests/test_knowledge_approved_retrieval.py
python -m pytest -q tests/test_knowledge_router.py tests/test_knowledge_router_multi.py tests/test_knowledge_router_read.py agent-kits/shared/test_redact_para.py agent-kits/shared/test_redact.py
python scripts/lint_plugin.py
python scripts/export-interop.py --check
python evals/check.py
python tests/integration/claude-mem-it.py
python tests/integration/kwipu-it.py
```

Ambos arneses salieron con código cero y `OMITIDO` porque no estaban definidas `CLAUDE_MEM_IT_URL` ni `KWIPU_IT_URL`. No se inició ningún servicio externo. El estado del worker, la versión del bridge y el reindexado real no quedan certificados. El [estudio de latencia](../../2026-12-09-memoria-visible/testing/p01.md) documenta por separado la consola y las lecturas repetidas.
