---
description: "Orquesta el ciclo de PRODUCTO de una iniciativa (spec → evaluación) y CIERRA ahí. Separa el rol PM (definir y presupuestar) del rol de desarrollo. Invoca al evaluator por nombre, aplica la puerta go/no-go y, si es go, ofrece el handoff a /dev-cycle sobre la misma carpeta (sin ejecutarlo)."
---
<!-- GENERADO por scripts/export-interop.py desde commands/pm-cycle.md — no lo edites a mano.
     Regenera con `python3 scripts/export-interop.py`; el porqué está en `docs/INTEROP.md`. -->

> **Adaptación a OpenCode** (fichero generado; la fuente es `commands/pm-cycle.md`).
> Este comando ORQUESTA agentes. En OpenCode no hay herramienta Agent: usa `subagent` con el campo `agent` igual al ID nativo, definido en `.opencode/agents/`.
> En el cuerpo, los roles propios se resuelven con este mapa: analyst → `custom-agents-analyst`; architect → `custom-agents-architect`; ci-triage → `custom-agents-ci-triage`; documenter → `custom-agents-documenter`; evaluator → `custom-agents-evaluator`; implementer → `custom-agents-implementer`; knowledge-curator → `custom-agents-knowledge-curator`; nemesis → `custom-agents-nemesis`; planner → `custom-agents-planner`; qa → `custom-agents-qa`; reviewer → `custom-agents-reviewer`. Conserva nombres y rutas de agentes del consumidor.
> Las skills se invocan con la herramienta `skill` (`skill({ id: "nombre" })`). Todo lo demás (puertas, artefactos, ledger) no cambia.

# /pm-cycle — orquestador del ciclo de producto

Cubre **solo el rol de producto (PM)** de una iniciativa: convertir una idea en una
**especificación** y una **evaluación** (coste, esfuerzo, veredicto) para **decidir**, y
**cerrar ahí**. No planifica, no implementa, no prueba, no documenta: eso es `/dev-cycle`.
Objetivo: **$ARGUMENTS**.

Comparte la **misma carpeta por iniciativa** que `/dev-cycle` — `docs/roadmap/<fecha>-<slug>/` —
para que, cuando se decida ejecutar, `/dev-cycle` recoja el testigo sin repetir trabajo
(ver reglas 7 y 8 de `docs/CONVENTIONS.md`).

## Contexto técnico compartido

Aplica `agent-kits/shared/read-discipline.md` y `output-discipline.md` del mismo
directorio. Cada rol recibe el objetivo, los criterios y restricciones completos,
las decisiones aprobadas y las rutas de artefactos vigentes; evita copiar el
historial o informes enteros. Reutiliza navegación verificada entre fases y deja
visibles las incógnitas. Cada rol conserva su análisis, permisos y gates propios.

Antes de despachar roles, aplica `agent-kits/shared/capability-check.md` sobre
el paquete y áreas del objetivo. Comparte selección/procedencia con los roles;
planner registra los IDs y escenarios por tarea. Implementer, reviewer y qa
usan los mismos criterios técnicos. Repite selección solo ante hechos nuevos.
Sin selector, avisa y sigue con guías disponibles; conserva las puertas del ciclo.
Este paso no inicia servicios ni genera piezas de proyecto.

## Fase 0 — Preparación
1. Deriva un `<slug>` corto en kebab-case del objetivo y fija/crea la carpeta `docs/roadmap/<fecha>-<slug>/` (reutilízala si ya existe; usa el mismo slug en toda la cadena).
2. Si el usuario pasa una spec ya existente en esa carpeta, se evaluará; si pasa la idea/requisitos por el prompt, el `evaluator` **creará primero** la `spec.md` (estado `borrador`) y luego la evaluará.
3. **Descubrimiento (opcional).** Si el objetivo llega **poco definido** (idea vaga, sin alcance/criterios claros), **ofrece** un paso previo con el agente **`analyst`**: afina la idea con preguntas dirigidas y deja una `spec.md` sólida antes de presupuestar (no se estima sobre ambigüedades) — es la puerta de entrada única al descubrimiento (`ADR-011`; antes existía una skill `discovery` separada, retirada por redundante). Si ya hay una spec madura, sáltalo y ve directo a evaluar.

> **Modelo del agente (tiering configurable, capa 2).** Antes de despachar un agente por nombre, resuelve su tier efectivo y pasa `model` en el parámetro `model` del Agent tool (contrato oficial: el parámetro por invocación gana al frontmatter; el `effort` de `dev.json` es informativo porque el Agent tool no lo admite por invocación — el efectivo es el del frontmatter):
>
> ```bash
> R="${CLAUDE_PLUGIN_ROOT}"; M=agent-kits/shared/ledger-lint.py; case "$SHAREDKIT" in /*|?:*) R="${R:-${SHAREDKIT%/*/*}}";; esac; [ -f "$R/$M" ] || R="$(for r in "$PWD"/.{opencode,claude,codex} ~/.config/opencode ~/.{claude,codex}/plugins/cache/daycry ~/.{claude,codex}; do find "$r" -maxdepth 5 -path "*/$M" ! -path "$r/jobs/*" ! -path "$r/worktrees/*" 2>/dev/null | sort -V | tail -1 | grep . && break; done)"; R="${R%/$M}"; SHAREDKIT="${R:+$R/agent-kits/shared}"
> python3 "$SHAREDKIT/model-tier.py" evaluator --json     # {"model": "...", "effort": "...", "fuente": {...}}
> ```
>
> Pasa a `analyst`, `evaluator` y `architect` la línea `Kit activo: SHAREDKIT=…` del contexto de sesión (tal cual, si existe). En la puerta go/no-go reutiliza esa ruta absoluta: las variables no sobreviven entre llamadas de Bash.
> Sin `dev.json` `modelos.<agente>` (o sin el script — instalación parcial) → no pases `model`: el frontmatter del agente manda. Aplica a `evaluator` y, en Fase 2-bis, a `architect`.

## Fase 1 — Evaluar (agente `evaluator`)
Invoca **`evaluator`** con el objetivo. El agente:
- Crea/lee `spec.md` y produce `evaluation.md` (coste €, esfuerzo en horas, previsión de tokens, complejidad, riesgos, veredicto) con sus plantillas.
- Enlaza spec↔evaluación (bidireccional); la fila del índice `docs/roadmap/README.md` la escribe `roadmap-sync.py`.
- Al terminar de evaluar, deja la evaluación en `en-revision`.

> **Medición del coste de generación (usage-meter) — regla de no-solape.** Cada agente de la
> cadena mide su propio artefacto (`usage-meter.py start`/`close`, bloque `generacion:` del
> frontmatter). Como orquestador, asegúrate de que cada agente **cierra su marcador antes de
> invocar al siguiente** (analyst cierra la spec antes de que evaluator abra la evaluación):
> dos ventanas solapadas cuentan los mismos tokens en ambos artefactos y reparten mal el coste.

> El campo **Plan** de la evaluación y el `plan:` de la spec quedan **`pendiente`**: en pm-cycle
> el plan **no** se crea (eso es `/dev-cycle` → `planner`).

## Fase 2 — Puerta go/no-go y CIERRE
Muestra el veredicto y pregunta si se aprueba. Este es el **final del ciclo PM** en cualquier caso:

- **Go (aprobada):** `python3 "$SHAREDKIT/roadmap-sync.py" gate docs/roadmap/<fecha>-<slug> --decision go` aplica spec → `aprobada` y evaluación → `completado`, y pone al día la fila del índice. **Cierra** con un
  resumen (iniciativa, coste €, esfuerzo, tokens, nº de características, veredicto y ruta de los
  artefactos) y **ofrece el handoff** en una línea, sin ejecutarlo:

  > Evaluación aprobada. Para planificar e implementar, lanza `/dev-cycle` sobre esta iniciativa
  > (`docs/roadmap/<fecha>-<slug>/`): ya tiene la spec **aprobada** y la evaluación **completada**
  > (y el `design.md` **aprobado**, si hiciste el paso de diseño), así que arrancará directo en la
  > planificación (`planner`).

- **No-go (se descarta):** `roadmap-sync.py gate … --decision no-go` aplica evaluación → `cancelado`
  (añade `--descartar` si se descarta la idea: spec → `obsoleta`). Cierra explicando por qué no conviene y qué haría falta para reconsiderarla.

- **A revisar:** si el usuario pide ajustar la spec, itera con `evaluator` (spec sigue `borrador`
  / evaluación `en-revision`) y vuelve a esta puerta.

## Fase 2-bis — Diseño (opcional, agente `architect`, solo tras un *go*)
Tras el go y antes del handoff, **ofrece en una línea**: «¿Quieres explorar el diseño antes de planificar
(`architect`: 2-3 opciones con trade-offs, validadas contigo)?» — **recomiéndalo** si la evaluación marca
complejidad **Alta** en alguna característica o señala riesgo arquitectónico (integraciones, cambios de
modelo de datos, decisiones difíciles de revertir); para cambios acotados, di que puede saltarse. Si
acepta, el paso es **en dos pasadas** (un subagente devuelve un solo mensaje: la validación por trozos la
haces TÚ, igual que la puerta go/no-go):

1. **Pasada 1.** Invoca **`architect`** por nombre (tier: `model-tier.py architect`) con la carpeta de la
   iniciativa y SIN `elegida:`. Devuelve `design.md` en `borrador` (`opcion_elegida: pendiente`) y un
   resumen estructurado: una línea por opción + la recomendada + la pregunta.
2. **Presenta al usuario por trozos** (paridad de clientes): en Cowork/escritorio, una **AskUserQuestion**
   con una opción por entrada (título · complejidad · riesgo · coste · reversibilidad) y la recomendada
   marcada; en CLI/VS Code, la misma información como **lista numerada** en texto y una pregunta
   («¿1, 2, 3 o una variante?»). Una opción por bloque; nada de volcar `design.md` entero.
3. **Pasada 2.** Re-invoca **`architect`** con `elegida: O<n>` (o `variante: <texto>` → vuelve a la pasada 1
   con la opción nueva). Fija `opcion_elegida`, propone el ADR como candidato (`knowledge-curation.py propose`; elegir diseño no aprueba memoria, la aprueba el curator), enlaza `design:` en la spec y
   pasa `design.md` a `aprobado`. `/dev-cycle` lo recogerá en su Fase 2 y `planner` respetará la opción.

Sigue siendo rol PM: no se crea plan aquí.

## Fase 3 — Salidas opcionales del cierre (solo tras un *go*)
Ninguna es automática: **ofrécelas en una línea** y ejecútalas solo si el usuario acepta. No
bloquean el cierre del ciclo PM.

- **Brief de decisión (PDF).** Un one-pager para stakeholders con el veredicto y el presupuesto
  (título, resumen ejecutivo, cuadro de mando de la evaluación, riesgos clave y decisión). Genéralo
  a partir de `spec.md` + `evaluation.md` y conviértelo con la skill **`to-pdf`**;
  guárdalo como `docs/roadmap/<fecha>-<slug>/decision-brief.pdf`. Preséntalo al usuario.

- **Contenedor externo opcional.** La creación de tareas pertenece al plan de desarrollo. Si el usuario pide adelantar un contenedor, resuelve `plan.container` por `agent-kits/shared/project-integrations.md` con la spec aprobada y el presupuesto; el adaptador valida tipo, destino y permisos, presenta una vista previa y guarda el ID confirmado. No dupliques tareas ni inventes una épica universal. Una petición sin binding se resuelve localmente.

> Si el usuario no quiere ninguna, cierra sin más. Estas salidas convierten la decisión en algo
> accionable (documento para decidir / ticket para el equipo) sin salir del rol PM.

## Transiciones de estado (OBLIGATORIAS)
Los artefactos nacen en `borrador`; no dejes nada en `borrador` al cerrar. Vocabularios:
spec = `borrador · aprobada · implementada · obsoleta`; evaluación = `borrador · en-progreso ·
en-revision · completado · cancelado`. En pm-cycle solo se tocan **spec** y **evaluación**
(nunca plan/tasks, que son de `/dev-cycle`):

| Momento | spec | evaluación |
|---|---|---|
| Tras evaluar (Fase 1) | borrador | `en-revision` |
| Puerta **go** (Fase 2) | `aprobada` | `completado` |
| Puerta **no-go** | (`obsoleta` si se descarta) | `cancelado` |

Aplica la transición **en el mismo paso** en que se cruza la puerta con `roadmap-sync.py gate` (T-42):
escribe spec, evaluación y la fila del índice `docs/roadmap/README.md`; no los edites a mano. Una
decisión ya tomada no se reabre (exit 1). La transición final de la spec a `implementada` **no** ocurre aquí:
la aplica `/dev-cycle` al cerrar el desarrollo.

## Reglas del orquestador
- **Invoca al `evaluator` por nombre**; no dependas de la auto-delegación.
- **Cierra en la evaluación.** pm-cycle **no** invoca a `planner`, `implementer`, `qa` ni `documenter` (el trabajo de desarrollo es de `/dev-cycle`). Las únicas salidas extra son el diseño opt-in de Fase 2-bis (`architect`, que tampoco planifica) y las de Fase 3 (brief PDF con la skill `to-pdf`, handoff a la integración elegida), siempre opt-in y sin crear plan.
- **Handoff = puente, no ejecución.** En go, ofreces el comando siguiente en una línea; el usuario decide cuándo lanzarlo.
- **Misma carpeta y mismo slug** que usará `/dev-cycle`, para que la cadena `spec → evaluación → plan` sea trazable.
- **Documentación externa:** la proyección opt-in se resuelve por `project-integrations.md`; no fuerces publicaciones.
