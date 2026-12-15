---
design: n/a
test-plan: test-plan.md
generacion:
  inicio: 2026-12-10T11:47:42Z
  fin: 2026-12-10T11:58:40Z
  fuente: medido
  fuente_id: src-d2ceb5c719af848b4c213bb2d521d0f003976923acb613d7512912ccbeb6a09e
  ventana_id: win-c3030ce7c0a147878b32862bba2df968
  revision_medicion: 1
  medicion_persistida: true
  tokens_reales: { entrada: 42, salida: 72912, cache_creacion: 99585, cache_lectura: 4143823 }
  eur: 2.56
  horas_ia: 0.24
  duracion: 14m
  ratio_usado: 716989.5
---

# 2026-12-09-memoria-visible

> Plan conjunto de `memoria-visible` y `consola-ux`: memoria con frescura y procedencia, medición de la consola, contexto por fichero opt-in con piloto A/B, y una consola que dice qué significa cada dato y qué hacer después.

| | |
|---|---|
| **Fecha** | 2026-12-10 |
| **Estado** | en-progreso |
| **Tipo** | Nueva Funcionalidad |
| **Prioridad** | Media |
| **Solicitante** | Usuario (dueño del plugin) |
| **Responsable** | Usuario (dueño del plugin) |
| **Spec** | [`spec.md`](spec.md) (memoria-visible) · [`consola-ux/spec.md`](../2026-12-09-consola-ux/spec.md) |
| **Evaluación** | [`evaluation.md`](evaluation.md) (memoria-visible) · [`consola-ux/evaluation.md`](../2026-12-09-consola-ux/evaluation.md) |
| **Diseño** | n/a (sin paso de diseño) |

---

## Cuadro de mando

| Métrica | Estimado | Real | Confianza |
|--------|---------|------|-----------|
| Tiempo humano | **292,8h** (244,0h base +20 %) | 0h | Baja (las horas humanas nunca se han validado en este repo) |
| Tiempo IA (ejecución) | **97,6h** (+ 25,4h supervisión al 25 % + 1,0h de pasada manual con NVDA) | 0h | Media-Baja (la IA se desvía por el bucle de revisión, +9 % a +761 %) |
| Coste total | **15.198 €** (referencia humana; ciclo agéntico ≈ 1.828 €) | 0 € | Media |
| Tokens IA | **69,96M** facturables (in 64,36M / out 5,60M) + ≈ 839M de lectura de caché | 0 | Baja |
| Multiplicador productividad | **×2,38** | — | — |
| Tareas | **48** (de ellas 1 manual de una persona) | 0 hechas | — |

---

## Estimación por fase

| Fase | Estimado IA (h) | Humano (h) | Tokens (in / out) | Coste € |
|------|-----------------|-----------|-------------------|---------|
| Fase 1 — Línea base de la consola y P0 de Actividad | 7,1 | 23,2 | 4,67M in / 407k out | 1.200 |
| Fase 2 — Base común de la consola (contraste, foco, pie) | 5,2 | 16,0 | 3,43M in / 298k out | 830 |
| Fase 3 — Memoria en la consola (E1, E2) | 9,2 | 33,6 | 6,06M in / 526k out | 1.732 |
| Fase 4 — Actividad, errores y espera progresiva | 13,2 | 38,4 | 8,71M in / 758k out | 1.995 |
| Fase 5 — Sesiones | 5,2 | 17,6 | 3,43M in / 299k out | 910 |
| Fase 6 — Integraciones, Capacidades y ayuda | 9,8 | 34,8 | 6,47M in / 562k out | 1.795 |
| Fase 7 — Guía, pruebas y cierre de la consola | 9,5 | 32,0 | 6,26M in / 545k out | 1.655 |
| Fase 8 — Consulta por fichero sin hook (E4a, E4b, E5) | 10,15 | 30,8 | 6,66M in / 579k out | 1.597 |
| Fase 9 — Hook de contexto por fichero (E4c, opt-in apagado) | 13,65 | 36,8 | 9,04M in / 785k out | 1.917 |
| Fase 10 — Piloto en este repo y A/B | 11,4 | 19,2 | 7,52M in / 654k out | 1.024 |
| Fase 11 — Cierre conjunto | 3,2 | 10,4 | 2,12M in / 184k out | 538 |
| **Total** | **97,6h** | **292,8h** | **64,36M in / 5598k out** | **15.193 €** |

> El coste por fase es horas humanas × 50 €/h + tokens, sin el coste de proceso (≈ 5 €). La IA se reparte por tarea a partir de las partidas de cada evaluación (implementar + revisión de tres intentos + corrección); ver `tasks.md`.

---

## Presupuesto económico

**Coste = (horas × tarifa) + coste de tokens de IA.** Todos los importes en **EUR**.

### Supuestos (ajustables)

| Parámetro | Valor | Nota |
|-----------|-------|------|
| Tarifa de desarrollo | 50 €/h | `.claude/rates.json` (`tarifaHora`) |
| Modelo IA asumido | Codex gpt-6.2-sol (esfuerzo high) implementa; claude-opus-5-5 revisa | Regla permanente del usuario para este repo |
| Precio input | 4,60 € / 1M (escritura de caché) · lectura de caché 0,184 € | `rates.json`, verificado el 2026-10-20 (fiable < 90 días). **Codex: ⚠️ verificar**; su parte se valora a precio de Opus solo como referencia |
| Precio output | 18,40 € / 1M | Ídem |
| Tipo de cambio | 1 USD = 0,92 € | Supuesto (`_nota_fx` de `rates.json`) |
| Margen de contingencia | 20 % | Sobre horas base (humanas e IA) |
| Supervisión | 25 % de las horas IA, más 1,0 h de pasada manual con NVDA (la hace una persona) | `ratioSupervision` |
| Ratio tokens → hora | 716.990 tok/h | Mediana de `CALIBRATION.md`; para Codex es una aproximación |
| Partida de corrección | ≈ 50 % del real en código defensivo y estados; ≈ 20 % en UI y prosa | Retros `auditoria-astra` y `plugin-audit-2` |
| Revisión | 3 intentos por fase, Lentes A y B siempre; C en rutas/servidor; D en hooks y descubrimiento | Retros `plugin-audit-remediation`, `project-specialization` |

### Desglose

| Concepto | Cálculo | Importe |
|----------|---------|---------|
| Desarrollo (humano, base) | 244,0h × 50 €/h | 12.200 € |
| Margen de contingencia | +20 % sobre desarrollo base | 2.440 € |
| Tokens IA (input) | 64,36 M tok × 4,60 €/M | 296 € |
| Tokens IA (output) | 5,60 M tok × 18,40 €/M | 103 € |
| Tokens IA (lectura de caché) | ≈ 839,40 M tok × 0,184 €/M | 154 € |
| Coste de proceso (LES-008) | specs y evaluaciones medidas (≈ 4,64 €); este plan se mide aparte | ≈ 5 € |
| **Total estimado (con margen)** | | **15.198 €** |

**Lectura correcta (LES-007).** El desarrollo es la referencia de horas humanas equivalentes; la ejecución es íntegra por agentes. El desembolso previsto del ciclo agéntico es **≈ 1.828 €**: tokens ≈ 554 € (de ellos ≈ 464 € de Codex a precio de Opus como referencia, ⚠️ verificar), proceso ≈ 5 € y supervisión 25,4 h × 50 € = 1.270 €.

---

## Previsión de tokens (por fase)

Base: Codex gpt-6.2-sol (implementa y corrige) y claude-opus-5-5 (revisa); precios de la tabla de supuestos.

| Fase | Input (tok) | Output (tok) | Total (tok) | Coste € |
|------|------------|-------------|-------------|---------|
| Fase 1 — Línea base de la consola y P0 de Actividad | 4,67M | 0,41M | 5,08M | 29 |
| Fase 2 — Base común de la consola (contraste, foco, pie) | 3,43M | 0,30M | 3,73M | 21 |
| Fase 3 — Memoria en la consola (E1, E2) | 6,06M | 0,53M | 6,59M | 38 |
| Fase 4 — Actividad, errores y espera progresiva | 8,71M | 0,76M | 9,47M | 54 |
| Fase 5 — Sesiones | 3,43M | 0,30M | 3,73M | 21 |
| Fase 6 — Integraciones, Capacidades y ayuda | 6,47M | 0,56M | 7,03M | 40 |
| Fase 7 — Guía, pruebas y cierre de la consola | 6,26M | 0,55M | 6,80M | 39 |
| Fase 8 — Consulta por fichero sin hook (E4a, E4b, E5) | 6,66M | 0,58M | 7,23M | 41 |
| Fase 9 — Hook de contexto por fichero (E4c, opt-in apagado) | 9,04M | 0,79M | 9,82M | 56 |
| Fase 10 — Piloto en este repo y A/B | 7,52M | 0,65M | 8,17M | 47 |
| Fase 11 — Cierre conjunto | 2,12M | 0,18M | 2,30M | 13 |
| **Total** | **64,36M** | **5,60M** | **69,96M** | **399 €** |

**Método de estimación:** horas IA con margen × 716.990 tok/h, repartidas 92 % entrada/escritura de caché y 8 % salida (heredado de las evaluaciones); la lectura de caché se estima en ×12 de los facturables (≈ 839 M, no incluida en la tabla por fase; coste en el desglose). Las 24 ejecuciones del A/B (≈ 3,6 M facturables) están dentro de T-45. Es una cota razonable, no una medida.

---

## Productividad IA (humano vs. IA)

| KPI | Valor |
|-----|-------|
| Horas humanas estimadas | 292,8 h (244,0 h base) |
| Horas IA (ejecución) | 97,6 h (81,33 h base) |
| Supervisión humana | 25,4 h (incluye 1,0 h de pasada NVDA) |
| **Horas totales (IA + supervisión)** | **123 h** |
| Horas ahorradas | 169,8 h |
| **Ahorro** | **58,0 %** |
| **Multiplicador de productividad** | **×2,38** |
| FTE equivalentes *(opcional)* | 1,06 |

> Horas **con el margen de contingencia (+20 %)** ya aplicado. La suma de IA (97,6 h) coincide con la de las dos evaluaciones (52,9 + 44,7 = 97,6 h). Las horas IA son una estimación aproximada; las humanas, un supuesto sin muestra real en este repo.

---

## Resumen ejecutivo

Se planifican juntas dos iniciativas aprobadas y evaluadas que comparten la consola local (`/plugin-catalog --serve`). **memoria-visible** muestra de cuándo y de dónde es cada dato de memoria, va del índice al detalle curado, mide si el sondeo basta, entrega a cada tarea la memoria aprobada que declara el fichero (brief y un hook opt-in apagado por defecto) y mide con un piloto A/B en este repo si ese hook merece ser el valor por defecto. **consola-ux** hace que cada vista restante diga qué significa cada dato y qué hacer después: resultado explícito en Actividad, textos llanos, plan y tarea en las transiciones, estados separados, accesibilidad y guía bilingüe. Todo sin servicios nuevos, sin red y sin relajar la seguridad de la consola.

### Objetivos

- La consola enseña la hora de lectura, la procedencia y la sucesión de cada entrada de memoria, con ≤ 2 peticiones y ≤ 64 KiB por detalle.
- Ninguna operación sin resultado comunicado se pinta como completada; las transiciones nombran su iniciativa sin tocar la fila v1.
- Contraste ≥ 4,5:1 y texto auxiliar ≥ 11 px, con tests calculados desde el CSS.
- `knowledge-find.py --fichero` y el brief por `Archivos` llegan a los tres runtimes; el hook por fichero queda opt-in y apagado.
- Una decisión escrita, con datos, sobre si el hook cambia su valor por defecto.

---

## Datos necesarios para un informe completo

- [x] **Requisitos funcionales** confirmados por el solicitante (dos specs `aprobada`)
- [x] **Alcance** cerrado (listas «Fuera» de las dos specs; Memoria en memoria-visible, resto de la consola en consola-ux)
- [x] **Criterios de éxito / métricas** acordados (CA-01..CA-22 y CA-01..CA-32, 43 `[GWT]`)
- [x] **Accesos y credenciales** necesarios (ninguno; consola en `127.0.0.1`)
- [x] **Entornos** disponibles (local; Playwright solo local; `python:3.11-slim` para la suite)
- [ ] **Stakeholders** y disponibilidad: una persona con Windows y NVDA para T-30; la regla del A/B de T-42 fue confirmada el 15 de diciembre
- [x] **Dependencias externas** verificadas con Kairos 4.1.0 integrado en la base de trabajo
- [x] **Restricciones** conocidas (hooks que informan con exit 0, núcleo sin backends, multi-runtime, bilingüe, sin rutas absolutas)
- [x] **Tarifa/hora y supuestos de coste** confirmados (`rates.json`; Codex ⚠️ verificar)

---

## Análisis de impacto

- **`skills/plugin-panel/assets/`** (`console-context.js`, `console-sessions.js`, `console-dom.js`, `control-center.js`, `control-center.html`, `control-center.css`, `console-plans.js`) — todas las mejoras de UX y de Memoria; `console-context.js` y `control-center.css` son compartidos entre iniciativas: un dueño por fichero y fase.
- **`skills/plugin-panel/scripts/`** (`console_service.py`, `console_sessions.py`, `panel_data.py`, `console_measure.py` nuevo) — Memoria, transiciones, Integraciones, errores, espera progresiva y medición.
- **`agent-kits/shared/`** (`knowledge-view.py`, `ledger-write.py`, `agent-activity-store.py`, `agent-activity.py`, `knowledge-find.py`, `task-brief.py`, `file-context.py` nuevo, `doctor.py`) — detalle de memoria, índice lateral de transiciones, consulta por fichero, hook y diagnóstico. `knowledge-find.py` y `doctor.py` solo tras kairos-memory.
- **`hooks/`** (`session-context.py`, `run-hook.mjs`, `hooks.json`) y **`interop/**`** — procedencia en el arranque y el hook por fichero; interop se regenera.
- **`commands/setup.md`**, **`scripts/bench-hooks.py`**, **`skills/outcome-evals/scripts/`** — pregunta de `/setup`, medición del hook y extractor del piloto.
- **`docs/`** — guía de la consola (ES+EN), `observability`, `TOKEN-EFFICIENCY`, `INTEROP`, `CONVENTIONS`, CHANGELOG EN/ES.

---

## Cambios arquitectónicos

- **P-05 (consola-ux): índice lateral `hash → slug`.** Las transiciones nuevas y las antiguas se resuelven igual; la fila v1 de `task-transitions.json` no cambia, de modo que los escritores de versiones anteriores (caché instalada, Codex) no pierden transiciones en silencio. El índice lo escribe `ledger-write.py` y no reutiliza el nombre de la iniciativa dentro de la fila.
- **Orden de P-07 (consola-ux) y del piloto/hook (memoria-visible).** Medición → P0 de Actividad → base común (contraste, foco, pie) → Memoria (E1/E2) → resto de la consola → guía; después, por fichero, hook y piloto. La numeración P-07 de memoria-visible (canal de contexto en Codex/OpenCode) es otra pregunta: se resuelve en el spike T-37.
- **`--fichero` solo local.** No pasa por el router multibackend de kairos-memory y es incompatible con `--intent`: el núcleo no nombra backends.
- **El hook apagado no cuesta nada medible.** El launcher lee la bandera en node y no lanza Python si `sesion.contextoFichero` no es `true`.
- **Fuente única de «vigente».** La consola no calcula sucesión: la toma de `knowledge-find.py` `relaciones` vía `knowledge-view.py`.
- **Lo que ya existe no se duplica.** Se reutilizan `control_center.py`/`console_service.py`, `knowledge-view.py`, `knowledge-find.py`, `journal.py` (solo lectura, sin tocar su bloque replicado de `redact.py`), `task-brief.py`, `session-context.py`, `bench-hooks.py` y `outcome-evals`; el panel servido (`build_panel.py --serve`) queda fuera.

---

## Archivos a crear/modificar

| Archivo | Acción | Propósito |
|---------|--------|-----------|
| `skills/plugin-panel/scripts/console_measure.py` | Crear | Medición de latencia y carga de la consola (T-01) |
| `agent-kits/shared/file-context.py` | Crear | Hook de contexto por fichero (T-38) |
| `skills/outcome-evals/scripts/pilot_extract.py` | Crear | Extractor del piloto longitudinal (T-43) |
| `docs/guides/console.md`, `docs/en/guides/console.md` | Crear | Guía de uso y glosario (T-26) |
| `tests/test_console_measure.py`, `tests/test_console_contrast_and_text_size.py`, `tests/test_console_integrations_states.py`, `tests/test_file_context.py`, `tests/test_pilot_extract.py` | Crear | Pruebas nuevas |
| `skills/plugin-panel/assets/*.js`, `control-center.html`, `control-center.css` | Modificar | Mejoras de UX y Memoria en la consola |
| `skills/plugin-panel/scripts/console_service.py`, `console_sessions.py`, `panel_data.py` | Modificar | Servidor de la consola |
| `agent-kits/shared/knowledge-view.py`, `ledger-write.py`, `agent-activity-store.py`, `agent-activity.py`, `task-brief.py`, `doctor.py` | Modificar | Detalle, índice lateral, brief por `Archivos`, diagnóstico |
| `agent-kits/shared/knowledge-find.py` | Modificar (solo T-33, tras kairos-memory) | `--fichero` y campos nuevos |
| `hooks/session-context.py`, `hooks/run-hook.mjs`, `hooks/hooks.json`, `commands/setup.md`, `scripts/bench-hooks.py` | Modificar | Arranque, hook y `/setup` |
| `docs/**`, `CHANGELOG.md`, `CHANGELOG.es.md`, `interop/**` | Modificar | Documentación EN/ES y interop regenerado |
| `.claude/dev.json` | Modificar | `sesion.contextoFichero: true` solo en este repo (T-44, piloto) |

---

## Dependencias y prerequisitos

- **kairos-memory** (`docs/roadmap/2026-11-26-kairos-memory/`) sigue en curso (su Fase 6 en progreso y las Fases 7-9 en borrador; T-22 en borrador). Toca `knowledge-find.py` (router), `doctor.py`, `commands/setup.md` y `knowledge-services`. **Declarado: T-32..T-48 (Fases 8-11) se ordenan después de su cierre** (todas sus fases `completado` y fusionada en la rama base). T-32 y T-36 son puertas de revalidación. Las Fases 1-7 no dependen de ella.
- **Fase 3 y knowledge-find:** T-09/T-10 usan `relaciones` por la interfaz actual de `knowledge-find.py` y no la editan. Si `curador`/`fecha_aprobacion` no salen de los registros de `approved/`, esa proyección pasa a T-33.
- **Orden interno de consola:** línea base (T-02) antes de cualquier cambio de UX; base común (T-05..T-07) antes de E1/E2 (T-08..T-11); `console-context.js` y `control-center.css` serializados por fase.
- **Spike P-07 (Codex y OpenCode)** antes de T-38. Si Codex no admite contexto, el A/B del implementador mide E4b y el hook solo Claude Code.
- **Autorización** vigente para lanzar sesiones con coste antes de T-45 (`outcome-evals`).
- **memoria-adaptadores** no comparte ficheros de código; puede ir en paralelo. Si coinciden, su barrido de núcleo se aplica con `file-context.py` ya en `hooks/`.

---

## Criterios de aceptación (global)

- [ ] Las dos specs cumplen todos sus criterios: memoria-visible CA-01..CA-22 y consola-ux CA-01..CA-32 (trazabilidad en `test-plan.md` y en cada tarea).
- [ ] `python agent-kits/shared/ledger-lint.py docs/roadmap/2026-12-09-memoria-visible/tasks.md` → exit 0 y todas las tareas `completado` con su `Verificación` ejecutada.
- [ ] Suite completa verde en Windows y en `python:3.11-slim`; `export-interop.py --check`, `lint_plugin.py` y `evals/check.py` en verde.
- [ ] Seguridad de la consola intacta (`tests/test_control_center_http.py`, `tests/test_panel_privacy.py`) y sin rutas absolutas ni datos personales.
- [x] La cifra de medición y la decisión sobre E3b están publicadas, y la decisión del A/B aplica la regla escrita antes de ejecutar.

---

## Riesgos y mitigaciones

| Riesgo | Probabilidad | Impacto | Mitigación |
|--------|-------------|---------|------------|
| Bucle de revisión mayor de lo presupuestado (+9 % a +761 %) | Alta | Alto | Corrección del 50 %/20 %; 3 intentos por fase; 0 Critical/Important cierra la fase y los Minor van a deuda |
| Choque en `knowledge-find.py` con kairos-memory | Media | Alto | Fases 8-11 tras su cierre; una sola tarea (T-33) toca el fichero; `--fichero` fuera del router |
| P-05 rompe a escritores de versiones anteriores | Alta si se añade campo | Alto | Índice lateral; test con versiones mezcladas (T-13) |
| Variables de color y tamaños globales cambian otras vistas | Alta | Medio | Base común antes de E1/E2; snapshots en la misma tarea; comprobación a 1.000 y 760 px |
| El hook no llega al implementador (Codex sin canal) | Media | Alto | Spike T-37; A/B sobre E4b en ese caso |
| Latencia en cada `Read`/`Edit` con el hook apagado | Alta sin mitigar | Medio | Cortocircuito en node; caso apagado en `bench-hooks.py` |
| Carrera en el estado de deduplicación | Media | Medio | Escritura atómica o cerrojo; test concurrente (LES-016) |
| A/B con pocas muestras o brazos contaminados | Alta | Medio | Configuración fija salvo la bandera; regla previa; publicar casos y fallos |
| Medición de Codex degradada | Media | Medio | «No medido» explícito |
| E2E sin navegador; pasada NVDA sin persona | Media | Medio | Pasada real de Playwright como tarea (T-28); T-30 con fecha o «no ejecutado» (CA-31) |
| Conflictos entre iniciativas en `console-context.js`/`control-center.css` | Media | Medio | Un dueño por fichero y fase; tareas serializadas |

---

## Métricas de éxito

- Retraso cambio→pantalla, peticiones y bytes por minuto publicados con commit y fecha (CA-10).
- 0 filas de Actividad con la marca de completada sin resultado comunicado.
- 0 pares de contraste por debajo de 4,5:1 y 0 reglas auxiliares por debajo de 11 px.
- Defectos que llegan a revisión, intentos por fase y tokens con y sin hook en 6 casos × 2 repeticiones, con la decisión escrita.
- p95 del hook medido con `bench-hooks.py`, apagado y encendido, frente al umbral de P-03 (≤ 300 ms, a confirmar).

---

## Changelog del plan

| Fecha | Cambio | Autor |
|-------|--------|-------|
| 2026-12-10 | Creación del plan conjunto: 11 fases y 48 tareas; kairos-memory declarada como puerta de las Fases 8-11 | planner |
| 2026-12-15 | T-32 y T-36 verificadas sobre Kairos 4.1.0 integrado. Se añaden file-context.py, su launcher, pruebas y extractor. P-01 confirmado. El piloto autorizado no justifica T-44 persistente. | Codex |

---

## Siguiente paso

Consultar el [registro actualizado](tasks.md). Quedan pendientes las validaciones humanas y el cierre de pruebas. El contexto por fichero sigue siendo opcional tras el [piloto](testing/ab/informe.md).
