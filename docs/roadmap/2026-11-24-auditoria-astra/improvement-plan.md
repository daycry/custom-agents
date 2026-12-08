---
design: n/a
test-plan: n/a (sin UI)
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
  # ventana compartida con tasks.md
plan: auditoria-astra
estado: en-progreso
creado: 2026-11-24
tasks: tasks.md
spec: n/a
evaluacion: n/a
rama: feat/auditoria-astra
---

# 2026-11-24-auditoria-astra

> Corregir los hallazgos verificados de la auditoría de código del plugin hecha por gpt-6.2-astra sobre `78616e2`, por orden de riesgo.

| | |
|---|---|
| **Fecha** | 2026-11-24 (replanificado el 2026-12-08 tras revalidar contra `1094b63`) |
| **Estado** | en-progreso |
| **Tipo** | Bugfix |
| **Prioridad** | Alta 🟠 |
| **Solicitante** | usuario del repo («crea un plan con las correcciones y las tareas detalladas») |
| **Responsable** | Claude Opus 5.5 implementa y revisa (esfuerzo alto; decisión del usuario del 2026-11-26) |
| **Spec** | n/a: iniciativa de corrección nacida de auditoría |
| **Evaluación** | n/a: iniciativa de corrección nacida de auditoría |
| **Diseño** | n/a (sin paso de diseño) |
| **Origen** | Informe de la auditoría gpt-6.2-astra (22 hallazgos) y su verificación por Claude Opus sobre HEAD (`verif-1-11` y `verif-12-22`); revalidación del 2026-12-08 sobre `1094b63` (los 14 defectos siguen abiertos; T-14 parcial, T-12 más amplio). Informes de trabajo en el scratchpad de la sesión, no versionados |
| **Ledger** | [`tasks.md`](tasks.md): 14 tareas en 6 fases (fase 0 a fase 5; reordenadas el 2026-12-08) |

---

## Cuadro de mando

| Métrica | Estimado | Real | Confianza |
|--------|---------|------|-----------|
| Tiempo humano | **122,4 h** (102 h base +20 %) | 0 h | Media |
| Tiempo IA (ejecución) | **26,3 h** (21,9 h base +20 %) (+ 6,6 h supervisión) | 0 h | Baja |
| Coste total | **6.191 €** | 0 € | Media |
| Tokens IA | **12.815k** (in 11.210k / out 1.605k) | 0 | Baja |
| Multiplicador productividad | **×3,7** | — | — |
| Tareas | **14** | 0 hechas | — |

Los tokens son una estimación del planner que ya incluye ~3 rondas de revisión por tarea (lección de `plugin-audit-2` en `docs/roadmap/CALIBRATION.md`). Las horas IA salen de esos tokens con el ratio vigente de `CALIBRATION.md` (584.271 tok/h), no a juicio. El precio de tokens es el de `.claude/rates.json` (Claude Opus 5.5, verificado el 2026-10-20; relanzar `rates-verify` si pasan 90 días).

---

## Estimación por fase

| Fase | Estimado (h humanas base) | Tokens (in / out) | Coste € (base) |
|------|-------------|-------------------|---------|
| 0 — Tests desacoplados de ledgers y planes reales (T-12) | 12 | 1.500k / 200k | 609,20 |
| 1 — Puertas que aprueban lo que no deben (T-01, T-14, T-02) | 27 | 2.850k / 410k | 1.368,03 |
| 2 — Alcance y rendimiento de la consola (T-06, T-08) | 14 | 1.500k / 210k | 709,38 |
| 3 — Pérdida de datos y privacidad (T-03, T-13) | 14 | 1.700k / 250k | 710,86 |
| 4 — Idempotencia, publicación y resto de Minor (T-05, T-07, T-09, T-04, T-11) | 23 | 2.260k / 335k | 1.164,48 |
| 5 — Resolución de kits (T-10) | 12 | 1.400k / 200k | 608,83 |
| **Total** | **102 h** | **11.210k / 1.605k** | **5.170,78 €** (sin margen) |

El coste base es `horas × 50 €/h + tokens`. El margen de contingencia (+20 % sobre las horas humanas: 1.020 €) lo lleva el total del presupuesto.

---

## Presupuesto económico

**Coste = (horas × tarifa) + coste de tokens de IA.** Todos los importes en **EUR**.

### Supuestos (ajustables)

| Parámetro | Valor | Nota |
|-----------|-------|------|
| Tarifa de desarrollo | 50 €/h | `.claude/rates.json` |
| Modelo IA asumido | Claude Opus 5.5 | Implementa y revisa (decisión del usuario del 2026-11-26) |
| Precio input | 4 USD / 1M tokens | Verificado el 2026-10-20; todo el input a precio estándar (sin caché: cota alta) |
| Precio output | 20 USD / 1M tokens | Verificado el 2026-10-20 |
| Tipo de cambio | 1 USD = 0,92 € | Supuesto fijo, no verificado |
| Margen de contingencia | 20 % | Sobre horas base humanas e IA |
| Supervisión | 25 % de las horas IA | `ratioSupervision` de `rates.json` |
| Ratio tokens/hora | 584.271 tok/h | Mediana vigente de `docs/roadmap/CALIBRATION.md`: horas IA = tokens facturables ÷ ratio |
| Rondas de revisión | ~3 por tarea, incluidas en los tokens | Lección de `plugin-audit-2` (IA +209 % con T-06; −22 % sin ella) |

### Desglose

| Concepto | Cálculo | Importe |
|----------|---------|---------|
| Desarrollo (humano, base) | 102 h × 50 €/h | 5.100,00 € |
| Margen de contingencia | +20 % sobre desarrollo base | 1.020,00 € |
| Tokens IA (input) | 11.210k tok × 4 USD/M × 0,92 | 41,25 € |
| Tokens IA (output) | 1.605k tok × 20 USD/M × 0,92 | 29,53 € |
| **Total estimado (con margen)** | | **6.190,78 €** |

---

## Previsión de tokens (por fase)

| Fase | Input (tok) | Output (tok) | Total (tok) | Coste € |
|------|------------|-------------|-------------|---------|
| 0 | 1.500k | 200k | 1.700k | 9,20 |
| 1 | 2.850k | 410k | 3.260k | 18,03 |
| 2 | 1.500k | 210k | 1.710k | 9,38 |
| 3 | 1.700k | 250k | 1.950k | 10,86 |
| 4 | 2.260k | 335k | 2.595k | 14,48 |
| 5 | 1.400k | 200k | 1.600k | 8,83 |
| **Total** | **11.210k** | **1.605k** | **12.815k** | **70,78 €** |

**Método de estimación:** por tarea, ficheros a leer (script + tests + docs + `interop/` cuando aplica) × tamaño medio, más generación de test RED, GREEN, docs ES/EN y ~3 rondas de revisión de Opus 5.5. Es una estimación del planner, no una medición; `usage-meter.py` medirá el real por tarea.

---

## Productividad IA (humano vs. IA)

| KPI | Valor |
|-----|-------|
| Horas humanas estimadas | 122,4 h (102 h base +20 %) |
| Horas IA (ejecución) | 26,3 h (21,9 h base +20 %), derivadas de tokens con el ratio calibrado |
| Supervisión humana | 6,6 h (25 % de las horas IA con margen) |
| **Horas totales (IA + supervisión)** | **32,9 h** |
| Horas ahorradas | 89,5 h |
| **Ahorro** | **73,1 %** |
| **Multiplicador de productividad** | **×3,7** |
| FTE equivalentes | 0,56 |

---

## Resumen ejecutivo

La auditoría de gpt-6.2-astra sobre `78616e2` dejó 22 hallazgos. Claude Opus los verificó contra HEAD: ninguno es un falso positivo, uno (el 16, rendimiento de `usage-meter`) ya está corregido en T-40 de `plugin-audit-2` y el resto sigue vivo. Con el grado reajustado, **ningún hallazgo es Critical**: 6 son Important (1, 2, 3, 6, 7 y 15) y los otros 15, Minor.

Este plan los corrige agrupados por dueño del fichero. Primero (fase 0) desacopla los tests de los ledgers y planes reales, porque uno de ellos lee el plan de esta misma iniciativa y el primer cambio de estado pondría la suite en rojo. Después vienen las puertas que aprueban lo que no deben (qa-gate y verdict limpio sin evidencia, sobre el registro estructurado de revisión), el alcance y el rendimiento de la consola, la pérdida de datos y la privacidad (instalador y journal), la idempotencia, la publicación y el resto de Minor. Al final, la resolución de kits, que toca 33 recetas. La revalidación del 2026-12-08 contra `1094b63` confirmó los 14 defectos abiertos: T-14 se reduce (T-44 y T-40 fix6 cubrieron parte) y T-12 y T-10 se amplían.

### Objetivos

- Cero casos conocidos de «verde con evidencia en contra» en `qa-gate.py` y en el cierre de revisión de `ledger-write.py`, cada uno con su regresión.
- El instalador no pierde ni amplía permisos sobre la configuración del usuario y la desinstalación de OpenCode deja la configuración como estaba.
- Cada hallazgo corregido tiene un test RED previo; nada se cierra solo con prosa.
- Todo lo tocado sigue funcionando en Claude Code, Codex y OpenCode (`export-interop.py --check` y puertas de runtimes en verde).
- Ninguna prueba del repo depende del ledger real de una iniciativa.

---

## Decisión del usuario (hallazgo 4) — tomada el 2026-11-24

El usuario la delegó en gpt-6.2-astra («lo que considere Astra»). Decisión: variante de la opción B — el texto de los turnos no se persiste nunca; en cada `UserPromptSubmit` se extraen en memoria decisiones y pendientes y solo eso (redactado y acotado) se guarda hasta confirmar el journal. Se descarta borrar el log en `SessionEnd` porque `replay`/`recover` lo necesitan para las sesiones huérfanas. Detalle en T-13.

### Opciones que se valoraron

`journal-prompt.py` conserva por defecto el texto literal de los turnos del usuario en `.claude/session-prompts-<session_id>.log` (local, no versionado, 30 días, opt-out `<private>` y `sesion.captura: false`; documentado en `ADR-010` y `ADR-013`). Choca con `docs/CONSTITUTION.md:34` («nunca se guardan conversaciones crudas»). La verificación lo reajusta a Minor y lo deja en manos del usuario. **`docs/CONSTITUTION.md` no se edita sin esta decisión.**

| Opción | Qué cambia | Coste | Efecto |
|---|---|---|---|
| **A. Excepción explícita en la Constitución** | Añadir a `docs/CONSTITUTION.md` §4 una excepción para el log local de turnos (fichero, no versionado, retención de 30 días, opt-out) y una nota en los ADR | ~1 h, solo docs ES/EN | El comportamiento actual pasa a ser política; el texto crudo sigue en disco hasta 30 días |
| **B. Borrar el log tras extraer el journal** | `SessionEnd` extrae `decisiones`/`pendientes` y elimina el log (o no lo persiste literal); toca `journal-prompt.py`, `journal.py` y los hooks | ~3 h, código + tests + `interop/` | Cumple la Constitución tal cual; se pierde la reextracción posterior desde el log |

T-13 ya no está condicionada (decisión del 2026-11-24, arriba).

---

## Datos necesarios para un informe completo

- [x] **Requisitos funcionales** confirmados: corregir los hallazgos verificados, con grado reajustado
- [x] **Alcance** cerrado: 21 hallazgos verificados + 1 del orquestador; el 16 queda fuera (descartado en HEAD, su residuo es de T-40)
- [x] **Criterios de éxito / métricas** acordados: test RED→GREEN por hallazgo y puertas del repo en verde
- [x] **Accesos y credenciales**: ninguno nuevo (Jira y Confluence no se tocan en vivo)
- [x] **Entornos** disponibles: Windows local y Linux (`python:3.11-slim`) para lo POSIX
- [x] **Stakeholders**: decisión del hallazgo 4 tomada el 2026-11-24 (variante de la opción B)
- [x] **Dependencias externas** mapeadas: ninguna (`plugin-audit-2` está cerrada; la rama `feat/auditoria-astra` nace de `feat/plugin-audit-2`, aún sin fusionar)
- [x] **Restricciones**: tres runtimes, bilingüe ES/EN, puertas de tokens, sin cambios de rama ni commits del planner
- [x] **Tarifa/hora y supuestos de coste** confirmados con `.claude/rates.json`

---

## Análisis de impacto

- **`agent-kits/qa/qa-gate.py`** — recuentos desde `results[]` e identidad con proyecto (T-01).
- **`agent-kits/shared/ledger-write.py`, `ledger-lint.py`, `task-brief.py`, `jira-flow.py`, `skills/adversarial-review/`, `agent-kits/implementer/references/classic-flow.md`** — registro estructurado de revisión (T-14) y verdict que lo exige como evidencia de lentes, con `Cerrada` vigente (T-02).
- **`install/install.mjs`, `install/providers.mjs`** — escritura atómica, guardia de identidad, `0600`, retirada de la entrada de OpenCode (T-03).
- **`skills/jira-sync/`, `skills/knowledge-services/`, `agent-kits/shared/outbox.py`** — idempotencia por intención y por clave única (T-04, T-05).
- **`agent-kits/shared/scope-check.py`** — renombrados, espacios, presupuesto de llaves (T-06).
- **`scripts/release.py`, `scripts/export-interop.py`** — verificador obligatorio y misma validación en `--check` (T-07).
- **`skills/plugin-panel/`** — caché por firma del ledger (T-08).
- **`scripts/lint_plugin.py`, `hooks/run-hook.mjs`** — grupos de hooks y selección de Python (T-09).
- **33 recetas de `commands/`, `skills/` y `agent-kits/`** — preámbulo único de resolución de kits (T-10), con efecto en las puertas de tokens.
- **`agent-kits/shared/usage-meter.py`** — atribución por sesión (T-11).
- **Tests del repo (~40 ficheros)** — fixtures sintéticos y guardia anti-acoplamiento (T-12), incluido `agent-kits/shared/test_roadmap_sync.py:386`, que lee el plan de esta iniciativa.
- **`journal-prompt.py`, `journal.py` (y `hooks/` solo si cambia la llamada)** — extracción mínima sin texto crudo, según la decisión del 2026-11-24 (T-13).

---

## Cambios arquitectónicos

- **Una puerta nunca aprueba con evidencia en contra.** Los recuentos se derivan de los resultados individuales; los resúmenes solo se contrastan (T-01, T-02).
- **La revisión se registra estructurada y es la evidencia del cierre.** Diseño común T-14/T-02: T-14 escribe el registro (lentes, resultado por tarea, indeterminada) con un lector único; T-02 lo exige en `verdict` limpio. T-02 depende de T-14.
- **El instalador nunca escribe in situ sobre configuración ajena.** Si no puede reemplazar atómicamente, se detiene y avisa (T-03).
- **Las altas externas llevan identidad buscable antes de enviarse** (Jira, outbox), para reconciliar en vez de repetir (T-04, T-05).
- **Fuente única de resolución de kits** (`agent-kits/shared/kit-resolution.md`) referenciada por línea desde cada receta, para no crecer en tokens (T-10).
- **Los tests no leen ledgers reales de iniciativas** (T-12).
- **Memoria técnica:** candidatas al umbral de `knowledge-write.md` (cierra una alternativa y afecta a 2+ piezas): T-10 (preámbulo único) y el diseño común T-14/T-02. Si cruzan, el implementador las propone con `knowledge-curation.py propose` al cerrar la tarea; no se escriben ADR a mano.

---

## Archivos a crear/modificar

| Archivo | Acción | Propósito |
|---------|--------|-----------|
| `tests/test_no_real_ledger_coupling.py`, `tests/fixtures/**`, `agent-kits/shared/fixtures/**` | Crear | T-12 |
| ~22 tests que leen ledgers o planes reales (inventario en T-12), `CONTRIBUTING.md` | Modificar | T-12 |
| `agent-kits/qa/qa-gate.py`, `tests/test_qa_gate.py` | Modificar | T-01 |
| `agent-kits/shared/ledger-write.py`, `ledger-lint.py`, `task-brief.py`, `skills/jira-sync/scripts/jira-flow.py` y sus tests | Modificar | T-14 |
| `agent-kits/shared/ledger-write.py`, `test_ledger_write_transitions.py`, `skills/adversarial-review/SKILL.md`, `agent-kits/implementer/references/classic-flow.md` | Modificar | T-02 |
| `agent-kits/shared/scope-check.py` y sus tests | Modificar | T-06 |
| `skills/plugin-panel/scripts/console_service.py`, `panel_data.py` y assets | Modificar | T-08 |
| `install/install.mjs`, `install/providers.mjs`, `tests/installer.test.mjs` | Modificar | T-03 |
| `agent-kits/shared/journal-prompt.py`, `journal.py` y sus tests | Modificar | T-13 |
| `skills/knowledge-services/scripts/knowledge-sync.py`, `agent-kits/shared/outbox.py` | Modificar | T-05 |
| `scripts/release.py`, `scripts/export-interop.py` y sus tests | Modificar | T-07 |
| `scripts/lint_plugin.py`, `hooks/run-hook.mjs` y sus tests | Modificar | T-09 |
| `skills/jira-sync/**` | Modificar | T-04 |
| `agent-kits/shared/usage-meter.py` y sus tests | Modificar | T-11 |
| `agent-kits/shared/kit-resolution.md` | Crear | T-10 |
| 33 recetas de `commands/`, `skills/` y `agent-kits/`, `tests/test_plugin_root_resolution.py` | Modificar | T-10 |
| `interop/**` | Regenerar | T-09 y T-10 (y T-02, T-13, T-14 si cambia lo exportado) |
| `CHANGELOG.md`, `CHANGELOG.es.md`, espejos `docs/en/*` | Modificar | Los dos CHANGELOG por tarea (`changelog-sync`) y cada doc con espejo |

---

## Dependencias y prerequisitos

- Sin dependencias externas: `plugin-audit-2` está cerrada (T-40 `completado`; su fix5 corrigió el residuo del hallazgo 16).
- **T-12 va primero (fase 0)** y todas las demás dependen de ella: `agent-kits/shared/test_roadmap_sync.py:386` lee este plan, y el primer cambio de estado lo pondría en rojo.
- **T-02 depende de T-14** (diseño común): el registro estructurado de revisión de T-14 es la evidencia de lentes que T-02 exige para un `verdict` limpio.
- T-13: decidida el 2026-11-24 (sin dependencia).
- Orden de ejecución (revalidación del 2026-12-08): fase 0 T-12 → fase 1 T-01, T-14, T-02 → fase 2 T-06, T-08 → fase 3 T-03, T-13 → fase 4 T-05, T-07, T-09, T-04, T-11 → fase 5 T-10, al final porque toca recetas que otras tareas también editan.
- **Implementación:** Claude Opus 5.5 (esfuerzo alto) implementa y revisa con `adversarial-review` (lentes A+B y las condicionales), decisión del usuario del 2026-11-26. Tope de 3 bucles revisor→implementador por tarea; 0 Critical/Important cierra la fase y los Minor van a deuda.

---

## Criterios de aceptación (global)

- [ ] Los 21 hallazgos verificados tienen un test RED registrado y su GREEN; el hallazgo 4 queda resuelto por la opción elegida.
- [ ] `python scripts/export-interop.py --check` → exit 0 tras la última tarea.
- [ ] `python scripts/lint_plugin.py`, `python evals/check.py` y las suites de `tests/` y `agent-kits/**` en verde en Linux (`python:3.11-slim`), no solo en Windows.
- [ ] Puertas de tokens en verde (`agent-kits/shared/test_context_footprint.py` y `agent-kits/shared/test_source_snapshot.py`: vía rápida ≥ 6.000, `agents/evaluator.md` ≤ 15.513 bytes en LF, `--diet-check` sin párrafos perdidos) tras T-02, T-14 y T-10.
- [ ] `python agent-kits/shared/ledger-lint.py docs/roadmap/2026-11-24-auditoria-astra/tasks.md` → 0 incoherencias.
- [ ] `python agent-kits/shared/scope-check.py docs/roadmap/2026-11-24-auditoria-astra` → exit 0.
- [ ] Cambiar el estado de este plan, o archivar cualquier carpeta de `docs/roadmap/` (simulado sobre una copia), no rompe ninguna prueba fuera de la lista blanca de T-12.

---

## Riesgos y mitigaciones

| Riesgo | Probabilidad | Impacto | Mitigación |
|--------|-------------|---------|------------|
| El primer cambio de estado del plan rompe `test_roadmap_sync.py:386` | Alta | Medio | T-12 en la fase 0, antes de cualquier transición del plan |
| El registro estructurado de T-14 no converge (la regla de recuentos de T-40 necesitó 6 intentos) | Media | Alto | Diseño común con T-02 y lector único; ~3 rondas presupuestadas; migración en seco revisada antes de aplicar |
| Endurecer `verdict` rompe flujos de `/dev-cycle` ya en curso | Media | Alto | Mantener el cierre con evidencia completa; probar el flujo feliz y publicar la regla en `adversarial-review` §6 |
| Los fallos POSIX (`0600`, `python3` sin `x`, symlinks) no se ven en Windows | Alta | Medio | Pruebas con `skip` explícito en win32 y verificación obligatoria en `python:3.11-slim` antes del push |
| T-10 (33 recetas) aumenta los tokens o dispara el linter de tamaño | Media | Medio | Fuente única con una línea por receta; puertas de tokens y `--diet-check` como criterio de aceptación |
| T-03 es grande (4 hallazgos) | Media | Medio | Partir #12 en otra tarea si el revisor lo pide |
| Las horas IA reales superan la estimación (plugin-audit-2: +209 %) | Media | Medio | Horas IA derivadas de tokens con el ratio calibrado y ~3 rondas incluidas; cerrar el marcador del medidor durante esperas |

---

## Métricas de éxito

- 0 hallazgos verificados abiertos al cierre, medidos con el RED→GREEN de cada tarea.
- `qa-gate.py` y `ledger-write.py verdict` rechazan los casos reproducidos por la auditoría (informe con `failed` y revisión vacía).
- Sondeos sin cambios de la consola: 1 lectura y proyección del ledger por cambio, no por sondeo (medido antes/después en T-08).
- 0 pruebas que lean ledgers reales de iniciativas fuera de la lista blanca (T-12).
- Real vs estimado: se registra en `/retro` con el ratio tokens/hora medido.

---

## Changelog del plan

| Fecha | Cambio | Autor |
|-------|--------|-------|
| 2026-11-24 | Creación del plan: 13 tareas en 5 fases. Excluye el hallazgo 16 (descartado en HEAD; residuo en `plugin-audit-2` T-40). Hallazgo 4 pendiente de decisión del usuario | planner |
| 2026-11-24 | Decisión del hallazgo 4 (T-13) delegada por el usuario en gpt-6.2-astra: no persistir el texto de los turnos, solo la extracción mínima hasta confirmar el journal. T-13 deja de estar condicionada | orquestador |
| 2026-11-24 | T-14 añadida a la Fase 5 por decisión del usuario («Cerrar T-40 y tarea nueva»): registros estructurados de revisión, diseño de gpt-6.2-astra tras 6 intentos sin converger de la regla de recuentos de plugin-audit-2 T-40 (est. 32 h humanas / 8 h IA). Depende de T-40 cerrada y de T-02. Total: 14 tareas | orquestador |
| 2026-12-08 | Replan tras la revalidación contra `1094b63` (14 defectos abiertos): rutas, tests y líneas corregidos; dependencias de T-40 retiradas; T-12 ampliada (~40 ficheros, incluido `test_roadmap_sync.py:386`) y movida a una fase 0, sin dependencia de T-02 (4 h → 12 h); T-14 reducida a lo que no cubrieron T-44 y T-40 fix6 (32 h → 18 h) y adelantada a la fase 1 como diseño común con T-02, que pasa a depender de ella (7 h → 5 h); T-10 con inventario de 33 recetas (8 h → 12 h); T-13 de 3 h a 4 h. Fases reordenadas (0-5). Responsable: Claude Opus 5.5 implementa y revisa (decisión del 2026-11-26); `rama: feat/auditoria-astra`. Horas IA derivadas de tokens con el ratio de `CALIBRATION.md` (584.271 tok/h). Total: 102 h base, 6.191 € con margen, 12.815k tokens | planner |

---

## Siguiente paso

Con el **OK del plan**, el agente **`implementer`** (Claude Opus 5.5) lo ejecuta fase a fase sobre `feat/auditoria-astra`, empezando por T-12, y marca `tasks.md` como **ledger canónico**; la revisión la hace también Claude Opus 5.5. Con `test-plan: n/a (sin UI)`, `qa` corre sus puertas deterministas y sale limpio sin pedir test-plan (ADR-017).
