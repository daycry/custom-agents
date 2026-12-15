---
verificacion: obligatoria
---

# Checklist de Tareas — Adaptadores opcionales de memoria

| Campo | Valor |
|---|---|
| **Estado** | en-progreso |
| **Fecha** | 2026-12-15 |
| **Plan** | [Plan](improvement-plan.md) |
| **Spec** | [Criterios](spec.md) |

> **⚠️ Ledger canónico de progreso.** Este fichero es la **fuente única de verdad** del avance del plan. **Cualquier** implementador —el agente `implementer`, el chat principal, o un orquestador SDD externo— **debe** marcar aquí cada tarea (checkbox + estado) al completarla y actualizar el resumen. Los ledgers propios de otras herramientas son **espejo**, no fuente.

## Resumen de progreso

| Fase | Completadas | Total | Progreso | H. humanas (real/est) | H. IA ejec. (real/est) | Supervisión (real/est) | Tokens (real/est) |
|------|------------|-------|----------|-----------------------|------------------------|------------------------|-------------------|
| Fase 1 · C-01 | 1 | 1 | 100% | 0 / 18,0h | 0 / 9,1h | — | 0 / 6,54M |
| Fase 2 · C-02 | 1 | 1 | 100% | 0 / 28,8h | 0 / 13,0h | — | 0 / 9,29M |
| Fase 3 · C-04 | 1 | 1 | 100% | 0 / 15,6h | 0 / 7,2h | — | 0 / 5,16M |
| Fase 4 · C-05 | 1 | 1 | 100% | 0 / 18,0h | 0 / 8,4h | — | 0 / 6,02M |
| Fase 5 · C-06 | 1 | 1 | 100% | 0 / 14,4h | 0 / 6,0h | — | 0 / 4,30M |
| Fase 6 · C-07 | 1 | 1 | 100% | 0 / 7,8h | 0 / 2,6h | — | 0 / 1,89M |
| Fase 7 · C-03 | 1 | 1 | 100% | 0 / 6,6h | 0 / 3,4h | — | 0 / 2,41M |
| Fase 8 · C-08 | 0 | 1 | 0% | 0 / 7,2h | 0 / 1,9h | — | 0 / 1,38M |
| **TOTAL** | **7** | **8** | **87.5%** | **0 / 116,4h** | **0 / 51,6h** | — | **0 / 37,0M** |

## Fase 1

**Estado**: completado · **Estimado**: 9,1h IA · **Real**: — · **Coste est.**: 952 € · **Tokens est.**: 6,54M

### T-01 — Validar la configuración y leer el worker

- **Descripción**: Validar sin red el proyecto, la sugerencia de puerto, la URL y el fichero privado. Sondear capacidades en un plazo común. Restringir la consulta al proyecto, filtrar observaciones ajenas y recomponer por ID en lotes de hasta 100. Dividir el lote si la respuesta supera 2 MiB.
- **Estado**: completado
- **Tiempo humano**: est. 18,0h · real —
- **Tiempo IA (ejec.)**: est. 9,1h · real —
- **Dependencias**: Kairos v4.1.0
- **Tipo**: backend
- **Archivos**: `skills/knowledge-services/backends/claude_mem.py`, `skills/knowledge-services/backends/claude_mem_assets/**`, `skills/knowledge-services/scripts/test_claude_mem*.py`, `skills/knowledge-services/scripts/test_optional_projections.py`, `skills/knowledge-services/scripts/fixtures/**`
- **Cubre (tests)**: E2E-01
- **Verificación**:
  - `python -m pytest -q skills/knowledge-services/scripts -k "optional_projections or claude_mem or nucleo_sin_backend_concreto"` → salida 0 con casos de CA-04, CA-13, CA-14, CA-15, CA-26

RED: test_project_order_and_untrusted_data falló por ausencia del lector de observaciones · 2026-12-15.

Se incorporó la consulta por índice y detalle en `backends/claude_mem_assets/observations.py`. Once pruebas pasan con transporte en memoria, incluidos el orden inverso, la omisión de identificadores, los lotes grandes, el agotamiento del plazo y las respuestas ambiguas. La validación del adaptador completo se recoge en el informe de pruebas.

Se verificaron los lotes de observaciones por ID, la identidad de proyecto y los diagnósticos de lectura sin escritura.

[Informe y alcance de las pruebas](testing/validacion.md)

**Criterios de aceptación**
- [x] CA-04 de la [especificación](spec.md) con evidencia de la fase 1
- [x] CA-13 de la [especificación](spec.md) con evidencia de la fase 1
- [x] CA-14 de la [especificación](spec.md) con evidencia de la fase 1
- [x] CA-15 de la [especificación](spec.md) con evidencia de la fase 1
- [x] CA-26 de la [especificación](spec.md) con evidencia de la fase 1

**Notas**: C-01 de la evaluación. Los errores transitorios se conservan para reintento.

## Fase 2

**Estado**: completado · **Estimado**: 13,0h IA · **Real**: — · **Coste est.**: 1.514 € · **Tokens est.**: 9,29M

### T-02 — Publicar y revocar entradas aprobadas

- **Descripción**: Validar la huella y el destino antes del envío. Guardar primero la versión nueva, persistir la revocación y comprobar que el ID anterior es propio y distinto. Reanudar tras caída, probar exclusión y límites. Comprobar el mapa remoto sin volver a publicar.
- **Estado**: completado
- **Tiempo humano**: est. 28,8h · real —
- **Tiempo IA (ejec.)**: est. 13,0h · real —
- **Dependencias**: T-01
- **Tipo**: backend
- **Archivos**: `skills/knowledge-services/backends/claude_mem.py`, `skills/knowledge-services/backends/claude_mem_assets/**`, `skills/knowledge-services/scripts/test_claude_mem*.py`, `skills/knowledge-services/scripts/test_optional_projections.py`, `skills/knowledge-services/scripts/fixtures/**`
- **Cubre (tests)**: E2E-02
- **Verificación**:
  - `python -m pytest -q skills/knowledge-services/scripts -k "optional_projections or claude_mem or nucleo_sin_backend_concreto"` → salida 0 con casos de CA-06, CA-07, CA-08, CA-11, CA-12, CA-26, CA-27, CA-28, CA-29

RED: test_recover_after_write_before_delete falló al dejar la revocación en espera tras una interrupción · 2026-12-15. Se recupera el registro bajo exclusión del destino y se conserva la nota actual.

[Informe y alcance de las pruebas](testing/validacion.md)

**Criterios de aceptación**
- [x] CA-06 de la [especificación](spec.md) con evidencia de la fase 2
- [x] CA-07 de la [especificación](spec.md) con evidencia de la fase 2
- [x] CA-08 de la [especificación](spec.md) con evidencia de la fase 2
- [x] CA-11 de la [especificación](spec.md) con evidencia de la fase 2
- [x] CA-12 de la [especificación](spec.md) con evidencia de la fase 2
- [x] CA-26 de la [especificación](spec.md) con evidencia de la fase 2
- [x] CA-27 de la [especificación](spec.md) con evidencia de la fase 2
- [x] CA-28 de la [especificación](spec.md) con evidencia de la fase 2
- [x] CA-29 de la [especificación](spec.md) con evidencia de la fase 2

**Notas**: C-02 de la evaluación. Los errores transitorios se conservan para reintento.

## Fase 3

**Estado**: completado · **Estimado**: 7,2h IA · **Real**: — · **Coste est.**: 821 € · **Tokens est.**: 5,16M

### T-03 — Validar el destino de exportación y vincular el snapshot

- **Descripción**: Validar export_dir sin modificarlo. Verificar todos los vínculos del snapshot y los hashes del manifiesto antes de consultar. Con una fuente ajena, degradar a local. Distinguir los fallos del bridge, índice, permiso de escritura y lectura.
- **Estado**: completado
- **Tiempo humano**: est. 15,6h · real —
- **Tiempo IA (ejec.)**: est. 7,2h · real —
- **Dependencias**: T-02
- **Tipo**: backend
- **Archivos**: `skills/knowledge-services/backends/kwipu.py`, `skills/knowledge-services/backends/kwipu_assets/**`, `skills/knowledge-services/scripts/test_optional_projections.py`, `skills/knowledge-services/scripts/fixtures/**`
- **Cubre (tests)**: E2E-03
- **Verificación**:
  - `python -m pytest -q skills/knowledge-services/scripts -k "optional_projections or nucleo_sin_backend_concreto"` → salida 0 con casos de CA-05, CA-18, CA-19

RED: test_invalid_export_directory falló al cargar el adaptador ausente · 2026-12-15. Se valida además el corpus real de prueba antes y después de consultar.

[Informe y alcance de las pruebas](testing/validacion.md)

**Criterios de aceptación**
- [x] CA-05 de la [especificación](spec.md) con evidencia de la fase 3
- [x] CA-18 de la [especificación](spec.md) con evidencia de la fase 3
- [x] CA-19 de la [especificación](spec.md) con evidencia de la fase 3

**Notas**: C-04 de la evaluación. Los errores transitorios se conservan para reintento.

## Fase 4

**Estado**: completado · **Estimado**: 8,4h IA · **Real**: — · **Coste est.**: 948 € · **Tokens est.**: 6,02M

### T-04 — Exportar con manifiesto y recuperación

- **Descripción**: Usar el formato de v3.3.0 con redacción previa, diario y manifiesto propios. Conservar ficheros ajenos y reanudar interrupciones. Registrar pendiente mientras falte el índice. No disparar la reindexación del servicio.
- **Estado**: completado
- **Tiempo humano**: est. 18,0h · real —
- **Tiempo IA (ejec.)**: est. 8,4h · real —
- **Dependencias**: T-03
- **Tipo**: backend
- **Archivos**: `skills/knowledge-services/backends/kwipu.py`, `skills/knowledge-services/backends/kwipu_assets/**`, `skills/knowledge-services/scripts/test_optional_projections.py`, `skills/knowledge-services/scripts/fixtures/**`
- **Cubre (tests)**: E2E-04
- **Verificación**:
  - `python -m pytest -q skills/knowledge-services/scripts -k "optional_projections or nucleo_sin_backend_concreto"` → salida 0 con casos de CA-12, CA-16, CA-17

RED: test_export_is_repeatable_only_removes_owned_and_never_touches_unrelated falló al cargar el módulo ausente · 2026-12-15. Se verifica la recuperación del diario tras una interrupción.

[Informe y alcance de las pruebas](testing/validacion.md)

**Criterios de aceptación**
- [x] CA-12 de la [especificación](spec.md) con evidencia de la fase 4
- [x] CA-16 de la [especificación](spec.md) con evidencia de la fase 4
- [x] CA-17 de la [especificación](spec.md) con evidencia de la fase 4

**Notas**: C-05 de la evaluación. Los errores transitorios se conservan para reintento.

## Fase 5

**Estado**: completado · **Estimado**: 6,0h IA · **Real**: — · **Coste est.**: 754 € · **Tokens est.**: 4,30M

### T-05 — Validar coexistencia, errores y arneses

- **Descripción**: Ejecutar pruebas con ambos servicios falsos y Kairos, categorías disjuntas, respuestas mal formadas y fallos temporales. Comprobar los límites de red local, la independencia del núcleo y la omisión de pruebas reales cuando no se configuren.
- **Estado**: completado
- **Tiempo humano**: est. 14,4h · real —
- **Tiempo IA (ejec.)**: est. 6,0h · real —
- **Dependencias**: T-04
- **Tipo**: test
- **Archivos**: `skills/knowledge-services/scripts/test_*`, `tests/integration/*-it.py`, `skills/knowledge-services/references/**`, `skills/knowledge-services/backends/README.md`, `tests/test_retired_backends_absent.py`, `CHANGELOG*.md`
- **Cubre (tests)**: E2E-05
- **Verificación**:
  - `python -m pytest -q skills/knowledge-services/scripts tests/test_retired_backends_absent.py tests/test_hook_network_egress.py` → salida 0 con casos de CA-01, CA-02, CA-03, CA-20, CA-21, CA-22, CA-25

RED: test_independent_routing_in_one_project falló al compartir el transporte simulado de dos servicios · 2026-12-15. Se separó el comportamiento por operación y se comprobaron las omisiones.

[Informe y alcance de las pruebas](testing/validacion.md)

**Criterios de aceptación**
- [x] CA-01 de la [especificación](spec.md) con evidencia de la fase 5
- [x] CA-02 de la [especificación](spec.md) con evidencia de la fase 5
- [x] CA-03 de la [especificación](spec.md) con evidencia de la fase 5
- [x] CA-20 de la [especificación](spec.md) con evidencia de la fase 5
- [x] CA-21 de la [especificación](spec.md) con evidencia de la fase 5
- [x] CA-22 de la [especificación](spec.md) con evidencia de la fase 5
- [x] CA-25 de la [especificación](spec.md) con evidencia de la fase 5

**Notas**: C-06 de la evaluación. Los errores transitorios se conservan para reintento.

## Fase 6

**Estado**: completado · **Estimado**: 2,6h IA · **Real**: — · **Coste est.**: 405 € · **Tokens est.**: 1,89M

### T-06 — Actualizar documentación, compatibilidad y distribución

- **Descripción**: Publicar las instrucciones de configuración y diagnóstico en ambos idiomas. Validar que la retirada histórica solo se reabre dentro del adaptador autorizado. Verificar interop y ausencia de datos locales.
- **Estado**: completado
- **Tiempo humano**: est. 7,8h · real —
- **Tiempo IA (ejec.)**: est. 2,6h · real —
- **Dependencias**: T-05
- **Tipo**: docs
- **Archivos**: `skills/knowledge-services/scripts/test_*`, `tests/integration/*-it.py`, `skills/knowledge-services/references/**`, `skills/knowledge-services/backends/README.md`, `tests/test_retired_backends_absent.py`, `CHANGELOG*.md`
- **Cubre (tests)**: E2E-06
- **Verificación**:
  - `python -m pytest -q skills/knowledge-services/scripts tests/test_retired_backends_absent.py tests/test_hook_network_egress.py` → salida 0 con casos de CA-23, CA-24

TDD n/a: documentación, registro de cambios y validación de distribución. Se actualizó el inventario exacto de módulos y se mantuvo el control del núcleo.

[Informe y alcance de las pruebas](testing/validacion.md)

**Criterios de aceptación**
- [x] CA-23 de la [especificación](spec.md) con evidencia de la fase 6
- [x] CA-24 de la [especificación](spec.md) con evidencia de la fase 6

**Notas**: C-07 de la evaluación. Los errores transitorios se conservan para reintento.

## Fase 7

**Estado**: completado · **Estimado**: 3,4h IA · **Real**: — · **Coste est.**: 349 € · **Tokens est.**: 2,41M

### T-07 — Emitir hitos con autorización explícita

- **Descripción**: Excluir el resumen de sesión. Con hitos activos, separar cada cierre, veredicto y retro por ocurrencia. Comprobar la reapertura, los duplicados y la redacción antes de guardar.
- **Estado**: completado
- **Tiempo humano**: est. 6,6h · real —
- **Tiempo IA (ejec.)**: est. 3,4h · real —
- **Dependencias**: T-06
- **Tipo**: backend
- **Archivos**: `skills/knowledge-services/backends/claude_mem.py`, `skills/knowledge-services/backends/claude_mem_assets/**`, `skills/knowledge-services/scripts/test_claude_mem*.py`, `skills/knowledge-services/scripts/test_optional_projections.py`, `skills/knowledge-services/scripts/fixtures/**`
- **Cubre (tests)**: E2E-07
- **Verificación**:
  - `python -m pytest -q skills/knowledge-services/scripts -k "optional_projections or claude_mem or nucleo_sin_backend_concreto"` → salida 0 con casos de CA-09, CA-10, CA-12

RED: test_disabled_milestones_not_replayed_during_publication falló al reintentar antes de que terminase el aplazamiento · 2026-12-15. La prueba adelanta el reloj del servicio simulado.

[Informe y alcance de las pruebas](testing/validacion.md)

**Criterios de aceptación**
- [x] CA-09 de la [especificación](spec.md) con evidencia de la fase 7
- [x] CA-10 de la [especificación](spec.md) con evidencia de la fase 7
- [x] CA-12 de la [especificación](spec.md) con evidencia de la fase 7

**Notas**: C-03 de la evaluación. Los errores transitorios se conservan para reintento.

## Fase 8

**Estado**: en-progreso · **Estimado**: 1,9h IA · **Real**: — · **Coste est.**: 371 € · **Tokens est.**: 1,38M

### T-08 — Comprobar servicios externos opcionales

- **Descripción**: Ejecutar cada arnés con opt-in y un proyecto de prueba aislado cuando su servicio esté disponible. Identificar versión, comprobaciones y evidencia depurada. Registrar las omisiones por separado.
- **Estado**: en-progreso
- **Tiempo humano**: est. 7,2h · real —
- **Tiempo IA (ejec.)**: est. 1,9h · real —
- **Dependencias**: T-07
- **Tipo**: test
- **Archivos**: `skills/knowledge-services/scripts/test_*`, `tests/integration/*-it.py`, `skills/knowledge-services/references/**`, `skills/knowledge-services/backends/README.md`, `tests/test_retired_backends_absent.py`, `CHANGELOG*.md`
- **Cubre (tests)**: E2E-08
- **Verificación**:
  - `python -m pytest -q skills/knowledge-services/scripts tests/test_retired_backends_absent.py tests/test_hook_network_egress.py` → salida 0 con casos de CA-25

Los dos arneses se probaron con dobles. La ejecución local sin variables imprimió OMITIDO para ambos. La validación externa es opcional y sigue pendiente de servicios de prueba expresamente configurados.

[Informe y alcance de las pruebas](testing/validacion.md)

**Criterios de aceptación**
- [ ] CA-25 de la [especificación](spec.md) con evidencia de la fase 8

**Notas**: C-08 de la evaluación. La prueba real es opcional y no condiciona la publicación técnica.
