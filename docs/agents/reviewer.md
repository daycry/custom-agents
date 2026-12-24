# Agente: reviewer (una lente, solo lectura)

[English](../en/agents/reviewer.md) · **Español**

## Propósito
Dar cuerpo a las **lentes** de la skill `adversarial-review` con un agente de contexto fresco que
revisa sin modificar el código: `tools: Read, Grep, Glob, Bash` (Bash solo para ejecutar
tests/scripts como evidencia; Write/Edit no están en la lista de Claude). Esa lista no
constituye un sandbox completo: una shell conserva los permisos del runtime. En Codex
0.161.0 el subagente hereda permisos del padre; un campo sandbox_mode en el TOML de su
rol no impone solo lectura. OpenCode declara deny para herramientas de edición, con
sus límites documentados en [INTEROP](../INTEROP.md). Antes las
lentes iban a subagentes genéricos con las herramientas del padre; ahora el revisor es una pieza con
tier propio (`opus` · `effort: high`, override en `dev.json` `modelos.reviewer`) y contrato de salida fijo.

## Entrada / salida
- **Entrada (la da la skill):** la lente (`A` conformidad con spec/plan/constitución — y `docs-style.md`
  en iniciativas de prosa —, `B` corrección/robustez con persona de dominio, `C` seguridad introducida por
  el diff, `D` rendimiento del diff), el diff/rango, los artefactos (`improvement-plan.md`, `design.md` si existe y la vista `task-brief.py <carpeta> --fase N` para la Lente A con ledger) y, si
  N > 1, la tabla del intento anterior y el diff desde lo ya revisado (`correction-loop.md` de la skill, sección 4). En cualquier intento lee además los ficheros sin seguimiento. El prompt literal viene de
  `skills/adversarial-review/references/lens-prompts.md`.
- **Salida (estructura fija que la skill fusiona):** tabla por criterio ✓/✗/no verificable con evidencia
  (`fichero:línea` o comando → salida), gaps graduados `Critical/Important/Minor` con escenario concreto
  (y CWE en C), lo ejecutado, y «fuera de mi lente» para enrutar lo que vio de otra lente. «Sin
  defectos» es una salida válida.

## Cómo lo usa la cadena
- `adversarial-review` §2 despacha **una llamada al Agent tool por lente** con `subagent_type: reviewer`
  y el `model` de `model-tier.py reviewer` (si viene de `dev.json`); las 2-4 llamadas van en paralelo.
- **Fallback:** si el agente no está disponible (instalación parcial), la skill lanza un subagente
  genérico con el mismo prompt y lo anota — degradación, no bloqueo.
- Una petición del usuario tipo «revisa este diff» va a la **skill** (que decide lentes, puerta
  `scope-check`, fusión y traza), no al agente directamente; el agente solo es la lente.

## Qué NO hace
- No corrige, no propone refactors, no comenta estilo, no decide qué pasa a la 3.ª ronda con hallazgos (skill/orquestador).
- No duplica la tabla de racionalización del revisor: la aplica desde `skills/adversarial-review/references/lentes.md`, lo único de la skill que lee (no el `SKILL.md` entero).
- No audita seguridad completa (`nemesis`) ni da el verde de pruebas (`qa`).

## Dependencias
- Skill `adversarial-review` (método, graduación, tabla del revisor, prompts literales).
- Fragmentos `agent-kits/shared`: `personas/`, `docs-style.md`, `constitution-check.md`, `output-discipline.md`.

## Contexto técnico común

Aplica `agent-kits/shared/capability-check.md` con tu rol y el paquete/áreas de
la tarea. La selección comparte criterios y escenarios del ledger; consulta
solo mapas/referencias pertinentes. Stack-practices consolida PHP/CodeIgniter,
Python y React. Los métodos, artefactos y puertas del rol conservan su dueño.
Sin selector o guía disponible, avisa del límite y continúa con el contrato de
la tarea; no confundas selección con ejecución, tools o permisos.

## Contexto y lecturas

Aplica la [disciplina compartida](../../agent-kits/shared/read-discipline.md):
reutiliza navegación vigente, consulta fuentes pertinentes y conserva todos los
criterios y gates del rol. Los recibos no sustituyen análisis, aprobación o tests.
[Medición y ejemplos](../TOKEN-EFFICIENCY.md).
