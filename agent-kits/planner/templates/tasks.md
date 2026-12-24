<!--
  TEMPLATE: tasks.md  · usado por el agente `planner`
  Sustituye todos los {{PLACEHOLDER}}. Una fase agrupa varias tareas; cada tarea lleva ID T-XX.
  Estados (plan, fase y tarea): borrador · en-progreso · en-revision · completado · cancelado
  El bloque `generacion:` (frontmatter YAML, PRIMERA línea del fichero generado) registra el
  coste real de producir este documento; lo rellena `usage-meter.py close` (kit shared).
  Si el plan y este ledger comparten ventana (el caso normal), copia el bloque IDÉNTICO en
  ambos y anota `# ventana compartida con improvement-plan.md`: el dashboard lo cuenta una vez.
  En las tareas: el tiempo IA "real" puede venir MEDIDO por tarea (usage-meter, /dev-cycle
  Fase 3) — cuando así sea, márcalo con «(medido)»; si es a juicio, «(estimado)».
  Duraciones: las columnas real/est de tareas y resumen van en DECIMAL (X,Xh) porque las
  parsea máquina (dashboard/worklog) — NO las cambies a XhYm. El formato humano XhYm
  (usage-meter.py fmt: 32m · 1h 32m · 18h) va en el frontmatter (duracion) y en informes.
  Verificación (obligatoria): cada tarea lleva `- **Verificación**: <comando> → <resultado esperado>`
  (uno o varios; en tareas de prosa: «lectura: <qué comprobar>»). Dos formas válidas: EN LÍNEA, ítems
  separados por ` · ` (`- **Verificación**: \`a\` → 1 · \`b\` → 2`), o SUB-LISTA (`- **Verificación**:` y
  debajo `  - \`a\` → 1` / `  - \`b\` → 2`, indentados). Al ejecutarla, el implementer puede anotar
  `- **Verificación** (ejecutada <fecha> — salida: …): …` sin romper el parseo. El frontmatter declara
  `verificacion: obligatoria` y `ledger-lint.py` falla (exit 1) si una tarea no la tiene: sin
  verificación ejecutable la tarea no está bien definida. El implementer la ejecuta al cerrar la
  tarea y pega la salida; `task-brief.py` la inyecta en el brief del subagente.
  Replanificar (regla del planner): los IDs no se renumeran ni se reutilizan — lo nuevo toma el
  siguiente número libre; una tarea cancelada se queda con `Estado: cancelado` y el motivo
  autorizado en `Notas` (cuenta en el total del resumen); una `completado` no se reabre; la
  re-estimación cambia `est.` y deja el valor anterior en `Notas`; revalida las `Dependencias`
  que apuntaban a la tarea tocada. Nada de lo ejecutado (revisiones, `RED:`, salidas) se borra.
-->
---
generacion:
  inicio: {{ISO-8601}}
  fin: {{ISO-8601}}
  fuente: medido          # medido | estimado (degradación: nunca bloquea)
  # Si close devuelve fuente_id, ventana_id y revision_medicion, copia los tres
  # campos sin modificarlos. Omítelos si no aparecen; no inventes placeholders.
  # Conserva también medicion_persistida como booleano si aparece, junto con sus avisos.
  tokens_reales: { entrada: {{N}}, salida: {{N}}, cache_creacion: {{N}}, cache_lectura: {{N}} }
  eur: {{N.NN | null}}
  horas_ia: {{N.NN}}
  duracion: {{XhYm}}
  ratio_usado: {{N}}
verificacion: obligatoria   # cada T-XX lleva `- **Verificación**:`; lo exige ledger-lint (exit 1 si falta)
---

# Checklist de Tareas — {{Título del plan}}

| | |
|---|---|
| **Estado** | borrador |
| **Fecha** | {{YYYY-MM-DD}} |
| **Plan** | [`improvement-plan.md`](./improvement-plan.md) |
| **Diseño** | {{[`design.md`](./design.md) — opción O<n> — o «n/a»}} |

> **⚠️ Ledger canónico de progreso.** Este fichero es la **fuente única de verdad** del avance del plan. **Cualquier** implementador —el agente `implementer`, el chat principal, o un orquestador SDD externo— **debe** marcar aquí cada tarea (checkbox + estado) al completarla y actualizar el resumen; con brief lo hace el orquestador. Los ledgers propios de otras herramientas son **espejo**, no fuente.

---

## Resumen de progreso

| Fase | Completadas | Total | Progreso | H. humanas (real/est) | H. IA ejec. (real/est) | Supervisión (real/est) | Tokens (real/est) |
|------|------------|-------|----------|-----------------------|------------------------|------------------------|-------------------|
| Fase 1 — {{nombre}} | 0 | {{N}} | 0% | 0 / {{X}}h | 0 / {{X}}h | 0 / {{X}}h | 0 / {{X}} |
| Fase 2 — {{nombre}} | 0 | {{N}} | 0% | 0 / {{X}}h | 0 / {{X}}h | 0 / {{X}}h | 0 / {{X}} |
| Fase N — {{nombre}} | 0 | {{N}} | 0% | 0 / {{X}}h | 0 / {{X}}h | 0 / {{X}}h | 0 / {{X}} |
| **TOTAL** | **0** | **{{N}}** | **0%** | **0 / {{X}}h** | **0 / {{X}}h** | **0 / {{X}}h** | **0 / {{X}}** |

> **Imputación externa opcional.** El adaptador elegido recibe las mediciones disponibles y aplica su contrato de jornada, supervisión e idempotencia. No inventes tiempo real ni recalcules horas fuera de su dueño; sin integración los datos permanecen locales.

---

## Fase 1 — {{nombre}}

**Estado**: borrador · **Estimado**: {{X}}h · **Real**: — · **Coste est.**: {{X}} € · **Tokens est.**: {{X}}

<!-- ============ BLOQUE DE TAREA (copia uno por cada tarea) ============ -->

### T-01 — {{Título de la tarea}}

- **Descripción**: {{Qué hay que hacer y por qué, en 1-3 frases.}}
<!-- Changelog: OPCIONAL, lo rellena quien CIERRA la tarea. Va TAL CUAL al CHANGELOG
(skill `changelog-sync`, tope 200 caracteres): sin jerga del ledger ni nombres de
fichero. Sin el campo —o con el `{{…}}` sin sustituir— el bullet degrada al título. -->
- **Changelog**: {{qué cambia para quien USA el proyecto, en una frase}}
<!-- Cerrada: OPCIONAL, la escribe quien marca la tarea `completado` (implementer / /dev-cycle):
`- **Cerrada**: AAAA-MM-DD` con la fecha del día. Lo lee el burndown del panel; `ledger-lint`
valida solo el formato y que no sea anterior a la creación del ledger. Déjalo fuera al planificar. -->
<!-- Bloqueada: OPCIONAL y NO es un estado: solo mientras una tarea abierta espera a alguien.
`- **Bloqueada**: AAAA-MM-DD · <motivo> · <quién la desbloquea>`; bórrala al desbloquear. La muestran
el panel, la consola y la línea de progreso; mal escrita solo da un aviso. -->
- **Estado**: borrador
- **Tiempo humano**: est. {{0.5}}h · real —
- **Tiempo IA (ejec.)**: est. {{X}}h · real —
- **Supervisión**: est. {{X}}h (≈25 % IA) · real —
- **Previsión IA**: {{15k}} in / {{5k}} out tok · {{X}} €
- **Dependencias**: {{ninguna / T-00 / acceso a X}}
- **Tipo**: {{libre, sin lista cerrada — p. ej. frontend / backend / db / devops / test / docs / hooks; OPCIONAL: si la tarea tiene dominio claro, el despacho por subagentes usa la persona correspondiente (`.claude/personas/<tipo>.md` del proyecto, o el catálogo del plugin si no hay una propia); sin tipo → subagente genérico. Omite la línea si no aplica.}}
<!-- Archivos: TODO lo que la tarea toca, incluido lo GENERADO y lo que la DESCRIBE.
· E2 — si tocas `commands/`, `agents/` o `hooks/`, añade el patrón `interop/**` (no fichero
  a fichero: engorda el brief, GOT-009). Lo regenera `implementer` con
  `python3 scripts/export-interop.py` y lo comprueba la Lente A con `--check`.
· E3 — añade las piezas que DESCRIBEN a la pieza tocada, copiadas de la columna
  «Piezas que describen» de `docs/agents/CONTRACTS.md` (no se improvisan por tarea);
  si la pieza no sale en ninguna arista: `docs/agents/<x>.md`, la fila de
  `docs/README.md`, `docs/FLOWS.md` (+`docs/en/FLOWS.md`) si cambia un flujo y
  `evals/cases/<kind>-<nombre>.json` si cambia la `description`.
Ejemplo real: `agents/planner.md`, `docs/agents/planner.md`, `evals/cases/agent-planner.json`,
`interop/**` (regenerado: `agents/` tocados). Lo que falte aquí sale como gap de alcance
en `python3 agent-kits/shared/scope-check.py <iniciativa>`. -->
- **Archivos**: `{{ruta}}`, `{{ruta}}`{{, `interop/**` (regenerado: `agents/`|`commands/`|`hooks/` tocados) si aplica}}
- **Cubre (tests)**: {{si es tarea de UI: E2E-0X / M-0X del `test-plan.md`; si no aplica: —}}
- **Verificación**: `{{comando exacto, p. ej. python3 -m pytest -q tests/test_x.py}}` → {{resultado esperado, p. ej. `3 passed`}} {{· otro comando → resultado; en prosa/docs: «lectura: <qué comprobar>»}}

**Criterios de aceptación**
- [ ] {{Criterio verificable 1}}
- [ ] {{Criterio verificable 2}}

**Subtareas**
- [ ] {{Paso 1}}
- [ ] {{Paso 2}}

**Notas**: {{decisiones, enlaces o bloqueos relevantes — opcional}}

<!-- ==================================================================== -->

### T-02 — {{Título de la tarea}}

- **Descripción**: {{...}}
- **Estado**: borrador
- **Tiempo humano**: est. {{X}}h · real —
- **Tiempo IA (ejec.)**: est. {{X}}h · real —
- **Supervisión**: est. {{X}}h (≈25 % IA) · real —
- **Previsión IA**: {{X}} in / {{X}} out tok · {{X}} €
- **Dependencias**: {{T-01}}
- **Archivos**: `{{ruta}}`
- **Verificación**:
  - `{{comando 1}}` → {{resultado esperado}}
  - `{{comando 2}}` → {{resultado esperado}}   <!-- forma sub-lista; la forma en línea con ` · ` también vale -->

**Criterios de aceptación**
- [ ] {{Criterio 1}}
- [ ] {{Criterio 2}}

**Subtareas**
- [ ] {{Paso 1}}
- [ ] {{Paso 2}}

**Notas**: {{...}}

---

## Fase 2 — {{nombre}}

**Estado**: borrador · **Estimado**: {{X}}h · **Real**: — · **Coste est.**: {{X}} € · **Tokens est.**: {{X}}

### T-03 — {{Título de la tarea}}

- **Descripción**: {{...}}
- **Estado**: borrador
- **Tiempo humano**: est. {{X}}h · real —
- **Tiempo IA (ejec.)**: est. {{X}}h · real —
- **Supervisión**: est. {{X}}h (≈25 % IA) · real —
- **Previsión IA**: {{X}} in / {{X}} out tok · {{X}} €
- **Dependencias**: {{...}}
- **Archivos**: `{{ruta}}`
- **Verificación**: `{{comando}}` → {{resultado esperado}}

**Criterios de aceptación**
- [ ] {{Criterio 1}}

**Subtareas**
- [ ] {{Paso 1}}

**Notas**: {{...}}

---

## Fase N — Testing y validación

**Estado**: borrador · **Estimado**: {{X}}h · **Real**: — · **Coste est.**: {{X}} € · **Tokens est.**: {{X}}

### T-NN — {{Título}}

- **Descripción**: {{...}}
- **Estado**: borrador
- **Tiempo humano**: est. {{X}}h · real —
- **Tiempo IA (ejec.)**: est. {{X}}h · real —
- **Supervisión**: est. {{X}}h (≈25 % IA) · real —
- **Previsión IA**: {{X}} in / {{X}} out tok · {{X}} €
- **Dependencias**: {{tareas previas}}
- **Archivos**: `{{ruta}}`
- **Verificación**: `{{comando}}` → {{resultado esperado}}

**Criterios de aceptación**
- [ ] {{Todos los tests pasan}}
- [ ] {{Cobertura ≥ {{X}}%}}

**Subtareas**
- [ ] {{...}}

**Notas**: {{...}}
