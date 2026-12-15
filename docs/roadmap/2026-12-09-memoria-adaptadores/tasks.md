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
| Fase 1 · C-01 | 0 | 1 | 0% | 0 / 18,0h | 0 / 9,1h | — | 0 / 6,54M |
| Fase 2 · C-02 | 0 | 1 | 0% | 0 / 28,8h | 0 / 13,0h | — | 0 / 9,29M |
| Fase 3 · C-04 | 0 | 1 | 0% | 0 / 15,6h | 0 / 7,2h | — | 0 / 5,16M |
| Fase 4 · C-05 | 0 | 1 | 0% | 0 / 18,0h | 0 / 8,4h | — | 0 / 6,02M |
| Fase 5 · C-06 | 0 | 1 | 0% | 0 / 14,4h | 0 / 6,0h | — | 0 / 4,30M |
| Fase 6 · C-07 | 0 | 1 | 0% | 0 / 7,8h | 0 / 2,6h | — | 0 / 1,89M |
| Fase 7 · C-03 | 0 | 1 | 0% | 0 / 6,6h | 0 / 3,4h | — | 0 / 2,41M |
| Fase 8 · C-08 | 0 | 1 | 0% | 0 / 7,2h | 0 / 1,9h | — | 0 / 1,38M |
| **TOTAL** | **0** | **8** | **0%** | **0 / 116,4h** | **0 / 51,6h** | — | **0 / 37,0M** |

## Fase 1

**Estado**: en-progreso · **Estimado**: 9,1h IA · **Real**: — · **Coste est.**: 952 € · **Tokens est.**: 6,54M

### T-01 — Validar la configuración y leer el worker

- **Descripción**: Validar sin red el proyecto, la sugerencia de puerto, la URL y el fichero privado. Sondear capacidades en un plazo común. Restringir la consulta al proyecto, filtrar observaciones ajenas y recomponer por ID en lotes de hasta 100. Dividir el lote si la respuesta supera 2 MiB.
- **Estado**: en-progreso
- **Tiempo humano**: est. 18,0h · real —
- **Tiempo IA (ejec.)**: est. 9,1h · real —
- **Dependencias**: Kairos v4.1.0
- **Tipo**: backend
- **Archivos**: `skills/knowledge-services/backends/claude_mem.py`, `skills/knowledge-services/backends/claude_mem_assets/**`, `skills/knowledge-services/scripts/test_claude_mem*.py`, `skills/knowledge-services/scripts/fixtures/**`
- **Cubre (tests)**: E2E-01
- **Verificación**:
  - `python -m pytest -q skills/knowledge-services/scripts -k "claude_mem or nucleo_sin_backend_concreto"` → salida 0 con casos de CA-04, CA-13, CA-14, CA-15, CA-26

RED: test_project_order_and_untrusted_data falló por ausencia del lector de observaciones · 2026-12-15.

Se incorporó la consulta por índice y detalle en `backends/claude_mem_assets/observations.py`. Once pruebas pasan con transporte en memoria, incluidos el orden inverso, la omisión de identificadores, los lotes grandes, el agotamiento del plazo y las respuestas ambiguas. Faltan validar la configuración y las operaciones contra el contrato completo, conectar el adaptador al enrutador y verificar la salida de diagnóstico. El lector por separado no habilita ningún servicio.

**Criterios de aceptación**
- [ ] CA-04 de la [especificación](spec.md) con evidencia de la fase 1
- [ ] CA-13 de la [especificación](spec.md) con evidencia de la fase 1
- [ ] CA-14 de la [especificación](spec.md) con evidencia de la fase 1
- [ ] CA-15 de la [especificación](spec.md) con evidencia de la fase 1
- [ ] CA-26 de la [especificación](spec.md) con evidencia de la fase 1

**Notas**: C-01 de la evaluación. Los errores transitorios se conservan para reintento.

## Fase 2

**Estado**: borrador · **Estimado**: 13,0h IA · **Real**: — · **Coste est.**: 1.514 € · **Tokens est.**: 9,29M

### T-02 — Publicar y revocar entradas aprobadas

- **Descripción**: Validar la huella y el destino antes del envío. Guardar primero la versión nueva, persistir la revocación y comprobar que el ID anterior es propio y distinto. Reanudar tras caída, probar exclusión y límites. Comprobar el mapa remoto sin volver a publicar.
- **Estado**: borrador
- **Tiempo humano**: est. 28,8h · real —
- **Tiempo IA (ejec.)**: est. 13,0h · real —
- **Dependencias**: T-01
- **Tipo**: backend
- **Archivos**: `skills/knowledge-services/backends/claude_mem.py`, `skills/knowledge-services/backends/claude_mem_assets/**`, `skills/knowledge-services/scripts/test_claude_mem*.py`, `skills/knowledge-services/scripts/fixtures/**`
- **Cubre (tests)**: E2E-02
- **Verificación**:
  - `python -m pytest -q skills/knowledge-services/scripts -k "claude_mem or nucleo_sin_backend_concreto"` → salida 0 con casos de CA-06, CA-07, CA-08, CA-11, CA-12, CA-26, CA-27, CA-28, CA-29

**Criterios de aceptación**
- [ ] CA-06 de la [especificación](spec.md) con evidencia de la fase 2
- [ ] CA-07 de la [especificación](spec.md) con evidencia de la fase 2
- [ ] CA-08 de la [especificación](spec.md) con evidencia de la fase 2
- [ ] CA-11 de la [especificación](spec.md) con evidencia de la fase 2
- [ ] CA-12 de la [especificación](spec.md) con evidencia de la fase 2
- [ ] CA-26 de la [especificación](spec.md) con evidencia de la fase 2
- [ ] CA-27 de la [especificación](spec.md) con evidencia de la fase 2
- [ ] CA-28 de la [especificación](spec.md) con evidencia de la fase 2
- [ ] CA-29 de la [especificación](spec.md) con evidencia de la fase 2

**Notas**: C-02 de la evaluación. Los errores transitorios se conservan para reintento.

## Fase 3

**Estado**: borrador · **Estimado**: 7,2h IA · **Real**: — · **Coste est.**: 821 € · **Tokens est.**: 5,16M

### T-03 — Validar el destino de exportación y vincular el snapshot

- **Descripción**: Validar export_dir sin modificarlo. Verificar todos los vínculos del snapshot y los hashes del manifiesto antes de consultar. Con una fuente ajena, degradar a local. Distinguir los fallos del bridge, índice, permiso de escritura y lectura.
- **Estado**: borrador
- **Tiempo humano**: est. 15,6h · real —
- **Tiempo IA (ejec.)**: est. 7,2h · real —
- **Dependencias**: T-02
- **Tipo**: backend
- **Archivos**: `skills/knowledge-services/backends/kwipu.py`, `skills/knowledge-services/backends/kwipu_assets/**`, `skills/knowledge-services/scripts/test_kwipu*.py`, `skills/knowledge-services/scripts/fixtures/**`
- **Cubre (tests)**: E2E-03
- **Verificación**:
  - `python -m pytest -q skills/knowledge-services/scripts -k "kwipu or nucleo_sin_backend_concreto"` → salida 0 con casos de CA-05, CA-18, CA-19

**Criterios de aceptación**
- [ ] CA-05 de la [especificación](spec.md) con evidencia de la fase 3
- [ ] CA-18 de la [especificación](spec.md) con evidencia de la fase 3
- [ ] CA-19 de la [especificación](spec.md) con evidencia de la fase 3

**Notas**: C-04 de la evaluación. Los errores transitorios se conservan para reintento.

## Fase 4

**Estado**: borrador · **Estimado**: 8,4h IA · **Real**: — · **Coste est.**: 948 € · **Tokens est.**: 6,02M

### T-04 — Exportar con manifiesto y recuperación

- **Descripción**: Usar el formato de v3.3.0 con redacción previa, diario y manifiesto propios. Conservar ficheros ajenos y reanudar interrupciones. Registrar pendiente mientras falte el índice. No disparar la reindexación del servicio.
- **Estado**: borrador
- **Tiempo humano**: est. 18,0h · real —
- **Tiempo IA (ejec.)**: est. 8,4h · real —
- **Dependencias**: T-03
- **Tipo**: backend
- **Archivos**: `skills/knowledge-services/backends/kwipu.py`, `skills/knowledge-services/backends/kwipu_assets/**`, `skills/knowledge-services/scripts/test_kwipu*.py`, `skills/knowledge-services/scripts/fixtures/**`
- **Cubre (tests)**: E2E-04
- **Verificación**:
  - `python -m pytest -q skills/knowledge-services/scripts -k "kwipu or nucleo_sin_backend_concreto"` → salida 0 con casos de CA-12, CA-16, CA-17

**Criterios de aceptación**
- [ ] CA-12 de la [especificación](spec.md) con evidencia de la fase 4
- [ ] CA-16 de la [especificación](spec.md) con evidencia de la fase 4
- [ ] CA-17 de la [especificación](spec.md) con evidencia de la fase 4

**Notas**: C-05 de la evaluación. Los errores transitorios se conservan para reintento.

## Fase 5

**Estado**: borrador · **Estimado**: 6,0h IA · **Real**: — · **Coste est.**: 754 € · **Tokens est.**: 4,30M

### T-05 — Validar coexistencia, errores y arneses

- **Descripción**: Ejecutar pruebas con ambos servicios falsos y Kairos, categorías disjuntas, respuestas mal formadas y fallos temporales. Comprobar los límites de red local, la independencia del núcleo y la omisión de pruebas reales cuando no se configuren.
- **Estado**: borrador
- **Tiempo humano**: est. 14,4h · real —
- **Tiempo IA (ejec.)**: est. 6,0h · real —
- **Dependencias**: T-04
- **Tipo**: test
- **Archivos**: `skills/knowledge-services/scripts/test_*`, `tests/integration/*-it.py`, `skills/knowledge-services/references/**`, `skills/knowledge-services/backends/README.md`, `tests/test_retired_backends_absent.py`, `CHANGELOG*.md`
- **Cubre (tests)**: E2E-05
- **Verificación**:
  - `python -m pytest -q skills/knowledge-services/scripts tests/test_retired_backends_absent.py tests/test_hook_network_egress.py` → salida 0 con casos de CA-01, CA-02, CA-03, CA-20, CA-21, CA-22, CA-25

**Criterios de aceptación**
- [ ] CA-01 de la [especificación](spec.md) con evidencia de la fase 5
- [ ] CA-02 de la [especificación](spec.md) con evidencia de la fase 5
- [ ] CA-03 de la [especificación](spec.md) con evidencia de la fase 5
- [ ] CA-20 de la [especificación](spec.md) con evidencia de la fase 5
- [ ] CA-21 de la [especificación](spec.md) con evidencia de la fase 5
- [ ] CA-22 de la [especificación](spec.md) con evidencia de la fase 5
- [ ] CA-25 de la [especificación](spec.md) con evidencia de la fase 5

**Notas**: C-06 de la evaluación. Los errores transitorios se conservan para reintento.

## Fase 6

**Estado**: borrador · **Estimado**: 2,6h IA · **Real**: — · **Coste est.**: 405 € · **Tokens est.**: 1,89M

### T-06 — Actualizar documentación, compatibilidad y distribución

- **Descripción**: Publicar las instrucciones de configuración y diagnóstico en ambos idiomas. Validar que la retirada histórica solo se reabre dentro del adaptador autorizado. Verificar interop y ausencia de datos locales.
- **Estado**: borrador
- **Tiempo humano**: est. 7,8h · real —
- **Tiempo IA (ejec.)**: est. 2,6h · real —
- **Dependencias**: T-05
- **Tipo**: docs
- **Archivos**: `skills/knowledge-services/scripts/test_*`, `tests/integration/*-it.py`, `skills/knowledge-services/references/**`, `skills/knowledge-services/backends/README.md`, `tests/test_retired_backends_absent.py`, `CHANGELOG*.md`
- **Cubre (tests)**: E2E-06
- **Verificación**:
  - `python -m pytest -q skills/knowledge-services/scripts tests/test_retired_backends_absent.py tests/test_hook_network_egress.py` → salida 0 con casos de CA-23, CA-24

**Criterios de aceptación**
- [ ] CA-23 de la [especificación](spec.md) con evidencia de la fase 6
- [ ] CA-24 de la [especificación](spec.md) con evidencia de la fase 6

**Notas**: C-07 de la evaluación. Los errores transitorios se conservan para reintento.

## Fase 7

**Estado**: borrador · **Estimado**: 3,4h IA · **Real**: — · **Coste est.**: 349 € · **Tokens est.**: 2,41M

### T-07 — Emitir hitos con autorización explícita

- **Descripción**: Excluir el resumen de sesión. Con hitos activos, separar cada cierre, veredicto y retro por ocurrencia. Comprobar la reapertura, los duplicados y la redacción antes de guardar.
- **Estado**: borrador
- **Tiempo humano**: est. 6,6h · real —
- **Tiempo IA (ejec.)**: est. 3,4h · real —
- **Dependencias**: T-06
- **Tipo**: backend
- **Archivos**: `skills/knowledge-services/backends/claude_mem.py`, `skills/knowledge-services/backends/claude_mem_assets/**`, `skills/knowledge-services/scripts/test_claude_mem*.py`, `skills/knowledge-services/scripts/fixtures/**`
- **Cubre (tests)**: E2E-07
- **Verificación**:
  - `python -m pytest -q skills/knowledge-services/scripts -k "claude_mem or nucleo_sin_backend_concreto"` → salida 0 con casos de CA-09, CA-10, CA-12

**Criterios de aceptación**
- [ ] CA-09 de la [especificación](spec.md) con evidencia de la fase 7
- [ ] CA-10 de la [especificación](spec.md) con evidencia de la fase 7
- [ ] CA-12 de la [especificación](spec.md) con evidencia de la fase 7

**Notas**: C-03 de la evaluación. Los errores transitorios se conservan para reintento.

## Fase 8

**Estado**: borrador · **Estimado**: 1,9h IA · **Real**: — · **Coste est.**: 371 € · **Tokens est.**: 1,38M

### T-08 — Comprobar servicios externos opcionales

- **Descripción**: Ejecutar cada arnés con opt-in y un proyecto de prueba aislado cuando su servicio esté disponible. Identificar versión, comprobaciones y evidencia depurada. Registrar las omisiones por separado.
- **Estado**: borrador
- **Tiempo humano**: est. 7,2h · real —
- **Tiempo IA (ejec.)**: est. 1,9h · real —
- **Dependencias**: T-07
- **Tipo**: test
- **Archivos**: `skills/knowledge-services/scripts/test_*`, `tests/integration/*-it.py`, `skills/knowledge-services/references/**`, `skills/knowledge-services/backends/README.md`, `tests/test_retired_backends_absent.py`, `CHANGELOG*.md`
- **Cubre (tests)**: E2E-08
- **Verificación**:
  - `python -m pytest -q skills/knowledge-services/scripts tests/test_retired_backends_absent.py tests/test_hook_network_egress.py` → salida 0 con casos de CA-25

**Criterios de aceptación**
- [ ] CA-25 de la [especificación](spec.md) con evidencia de la fase 8

**Notas**: C-08 de la evaluación. La prueba real es opcional y no condiciona la publicación técnica.
