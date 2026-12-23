# Documentación del agente `evaluator`

[English](../en/agents/evaluator.md) · **Español**

Agente que **evalúa y presupuesta** el coste de implementar una **especificación (spec)**. Responde a "¿cuánto costaría esto y conviene hacerlo?" — para decidir, no para ejecutar. Es el eslabón central de la cadena **spec → evaluación → plan**: primero se especifica, luego se evalúa/decide con `evaluator`, y por último se planifica el detalle con `planner`.

> **Coste medido:** este agente arranca/cierra `usage-meter.py` sobre su artefacto: el frontmatter `generacion:` registra los tokens REALES consumidos al producirlo (fechas = contexto · tokens = medida · horas = tokens × ratio calibrado). `/roadmap-status --metrics` lo agrega como coste de proceso.

---

## 1. Entrada y salida

- **Entrada:** una spec en `docs/roadmap/<fecha>-<slug>/spec.md`. Si la especificación llega **por el prompt** (o solo llegan requisitos sueltos), el agente **crea primero la spec** en `docs/roadmap/<fecha>-<slug>/spec.md` (con la plantilla `spec.md`, estado inicial `borrador`) y luego la evalúa.
- **Salida:** `docs/roadmap/<YYYY-MM-DD>-<slug>/evaluation.md` (mismo `<slug>` que la spec), generado desde las plantillas de `agent-kits/evaluator/templates/` (`spec.md` y `evaluation.md`). Su fila del índice `docs/roadmap/README.md` la escribe `roadmap-sync.py` (dueño único).
- **Enlazado bidireccional:** la evaluación apunta a su spec y, al crearse, actualiza la spec para que apunte a la evaluación. El enlace al plan lo completa `planner` en el handoff.

---

## 2. Qué contiene la evaluación

El documento reúne, en formato fijo: cuadro de mando con los totales (esfuerzo humano, tiempo IA, coste €, tokens, multiplicador de productividad, confianza), resumen ejecutivo, un mapa de los **requerimientos recibidos** (con ambigüedades marcadas), el checklist de **datos necesarios para una evaluación completa**, los **supuestos económicos**, un **bloque de evaluación por característica** (`C-01`, `C-02`…), y — cuando hay varias — una **tabla comparativa** y una **recomendación** de orden. Cierra con el **presupuesto total**, los riesgos transversales y el **handoff a `planner`**.

Cada característica se evalúa con: requisito origen, descripción, complejidad, esfuerzo (h) y confianza, previsión de tokens (in/out) y coste €, impacto/áreas afectadas, dependencias, riesgos e incógnitas.

---

## 3. Estimaciones

Igual que `planner`, presupuesta en varios ejes: **tiempo** (horas humanas), **coste económico en EUR** (`horas × tarifa + tokens de IA`), **tokens de IA** (input/output) y **productividad IA** (horas IA + supervisión → horas totales, horas ahorradas, **ahorro %**, **multiplicador ×** y FTE equivalentes). Los supuestos (tarifa/hora, modelo, precio de tokens, tipo de cambio, ratio de supervisión, horas/empleado-mes) quedan escritos y son ajustables, de modo que el presupuesto es recalculable. Si el precio de tokens vigente no se conoce con certeza, se marca `⚠️ verificar` en lugar de inventar una cifra. Cuando la spec es ambigua o incompleta, el agente lo declara, presupuesta bajo supuestos explícitos y baja la confianza.

---

## 4. Relación con `planner`

`evaluator` no genera el plan de ejecución: al final indica qué características se aprueban para planificar y remite al agente **`planner`**, que creará `docs/roadmap/<fecha>-<slug>/` con `improvement-plan.md` + `tasks.md`. La dependencia queda declarada en el frontmatter (`agents: [planner]`).

| | `evaluator` | `planner` |
|---|-------------|-----------|
| Pregunta que responde | ¿Cuánto cuesta y conviene? | ¿Cómo se ejecuta, paso a paso? |
| Entrada | spec (`docs/roadmap/<fecha>-<slug>/`) | evaluación/spec aprobada |
| Salida | `docs/roadmap/…/evaluation.md` | `docs/roadmap/…/improvement-plan.md` + `tasks.md` |

Al crear el plan, `planner` rellena hacia atrás el `plan:` de la spec y la fila **Plan** de la evaluación, cerrando la cadena.

---

## 5. Cómo se invoca

Dentro del proyecto, en Claude Code:

- `usa el agente evaluator con docs/roadmap/<fecha>-login-magic-code/spec.md`
- `evaluator, presupuesta esta especificación: …` (si la pegas, crea primero la spec y luego evalúa)
- `evalúa el coste de estas tres características: …`

La primera vez confirma los parámetros de estimación (tarifa/hora, modelo, precios de tokens).

---

## 5-bis. Memoria técnica del proyecto

Antes de presupuestar (siempre activa, sin opt-in) el agente consulta dos fondos con `agent-kits/shared/knowledge-find.py`: la **doctrina del plugin** (`--doctrina --area estimacion`: las 9 lecciones de estimación/calibración `LES-001…009`, que viajan en `agent-kits/evaluator/assets/doctrina/` y están disponibles desde el primer día, también en un proyecto sin `docs/knowledge/` — `memory-retrieval` T-15/T-16) y, si el proyecto tiene `docs/knowledge/`, la **memoria del proyecto** (`--area estimacion --tipo lesson`), abriendo con `--show <ID>` solo la que aplique — paso compartido `agent-kits/shared/knowledge-check.md`. `evaluator` solo **lee** esta memoria: no escribe ADR ni gotchas.

---

## 6. Estados y prioridades

Vocabulario **único** del repo (una evaluación nace en `borrador`):

Estados: `borrador` 📝 · `en-progreso` 🚧 · `en-revision` 🔍 · `completado` ✅ · `cancelado` ❌

Prioridades (default `Media`): `Baja` 🟢 · `Media` 🟡 · `Alta` 🟠 · `Crítica` 🔴

## Contexto técnico común

Aplica `agent-kits/shared/capability-check.md` con tu rol y el paquete/áreas de
la tarea. La selección comparte criterios y escenarios del ledger; consulta
solo mapas/referencias pertinentes. Stack-practices consolida PHP/CodeIgniter,
Python y React. Los métodos, artefactos y puertas del rol conservan su dueño.
Sin selector o guía disponible, avisa del límite y continúa con el contrato de
la tarea; no confundas selección con ejecución, tools o permisos.

## Integraciones opcionales por proyecto

El rol usa `project-integrations.md` para sus eventos, sin exigir Jira ni Confluence. Consulta el [workflow detallado](../guides/core-workflows.md) y los [adaptadores del proyecto](../CUSTOMIZATION.md). Destino remoto, recibos y permisos pertenecen al adaptador; los gates locales mantienen su dueño.

## Contexto y lecturas

Aplica la [disciplina compartida](../../agent-kits/shared/read-discipline.md):
reutiliza navegación vigente, consulta fuentes pertinentes y conserva todos los
criterios y gates del rol. Los recibos no sustituyen análisis, aprobación o tests.
[Medición y ejemplos](../TOKEN-EFFICIENCY.md).
