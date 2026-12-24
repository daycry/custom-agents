# Documentación del agente `qa`

[English](../en/agents/qa.md) · **Español**

Agente que **audita un plan** ejecutando sus tests E2E con **Playwright** contra la app local, captura evidencias y entrega un informe **md + pdf** con checklist manual. El veredicto verde/rojo **no es una impresión**: lo dan scripts con exit code.

```mermaid
flowchart LR
    IN["test-plan.md<br/>(E2E-xx · M-xx · API/A11Y opt-in)<br/>+ criterios [GWT] de la spec"] --> G1["puertas deterministas:<br/>ledger-lint · coverage-check"]
    G1 --> RUN["Playwright<br/>(solo hosts locales)"]
    RUN --> V{"qa-gate.py<br/>exit code"}
    V -->|verde| OK["informe md+pdf<br/>→ handoff a documenter"]
    V -.->|"rojo (máx. 3;<br/>al 3.º debug-root-cause)"| BACK["vuelve a implementer"]
    style OK fill:#e8f5e9,stroke:#81c784
    style BACK fill:#fdecea,stroke:#ef9a9a
```

---

## 1. Entrada y salida

- **Entrada:** una iniciativa en `docs/roadmap/<fecha>-<slug>/` con su `test-plan.md` (bloques `E2E-xx` automáticos y `M-xx` manuales, que genera `planner`), más la **URL local** de la app en ejecución.
- **Salida:** `docs/roadmap/<fecha>-<slug>/testing/` con `report.md` y PDF opcional, `screenshots/` y `raw/` (results.json + trazas).

---

## 2. Cómo funciona

`planner` define los tests en `test-plan.md`; `qa` los ejecuta. Del ledger lee el índice de todos los criterios y la vista de cada fase que prueba (`task-brief.py --fase N`; el ledger entero si no tiene `## Fase N`); las puertas leen siempre el fichero completo. Antes de nada corre dos **puertas deterministas**: `ledger-lint.py` (ledger coherente) y `coverage-check.py` (cobertura criterios↔tests — incluye los **criterios `[GWT]`** de la spec: cada `- [ ] [GWT] CA-XX — Dado…, Cuando…, Entonces…` debe tener su bloque E2E; un GWT sin cubrir es rojo). Luego traduce cada escenario `E2E-xx` a un test Playwright (los `[GWT]` se traducen 1:1: Dado→setup, Cuando→acciones, Entonces→aserciones), los corre contra la URL local, captura screenshots y recoge resultados en JSON. El **veredicto verde/rojo lo emite `qa-gate.py`** sobre ese JSON (verde ⟺ `stats` coherente, 0 fallos, 0 flaky sin justificar, 0 interrumpidos, ≥1 test ejecutado). Los recuentos salen de los resultados de cada test; el resumen `stats` solo se contrasta con la regla `computeTestCaseOutcome` de Playwright y, si falta, los contradice o no son enteros ≥ 0, el veredicto es NO-VERDE. Un flaky se justifica por su identidad `fichero::describes::título::proyecto` (la que lista `flaky_sin_justificar`); una justificación que casa con más de una ejecución, como `fichero::título` con móvil y escritorio, se rechaza como ambigua; las repeticiones de `--repeat-each` comparten identidad y una justificación las cubre. El informe incluye estado global, resultado por escenario con capturas, checklist manual `M-xx` y trazabilidad tarea→resultado; el PDF es opcional: se genera con `to-pdf` disponible y solicitado; sin el módulo/motor, entrega Markdown sin bloquear los gates.

QA entrega al orquestador el veredicto, los exits de las puertas y las rutas de evidencia, y hace handoff a `documenter` con verde. El orquestador controla las transiciones: plan/tasks a `completado` en Fase 6 y spec a `implementada` sólo después de documentación y `retro-gate.py` en exit 0. Una invocación suelta de QA informa de ese cierre pendiente. Con rojo, identifica las tareas afectadas para que el orquestador las devuelva a `en-progreso`.

**Iniciativa sin UI (`test-plan: n/a (sin UI)`).** Cuando el `improvement-plan.md` (o, en la vía rápida, el `tasks.md` ligero) declara ese marcador en su frontmatter, no hay `test-plan.md` **por diseño**: `qa` corre solo sus dos puertas deterministas (`ledger-lint.py` y `coverage-check.py`, que reconoce el marcador y sale en exit 0 diciéndolo), deja UNA línea en el informe — «sin UI por diseño» — y termina; ni Playwright, ni URL, ni petición de regenerar nada. Los criterios `[GWT]` de una spec sin UI no se cubren con E2E: `coverage-check` los lista para que la revisión los vea, y su evidencia es el campo `Verificación` de la tarea que los cierra en `tasks.md`. Sin marcador **y** sin `test-plan.md`, el aviso es **uno** —con el comando que lo fija— y `qa` termina: no es un bucle. Dos avisos más del mismo JSON van al informe cuando aparecen: **`marcador_no_canonico`** (el marcador exime, pero escrito con mayúsculas, tabulador, doble espacio o comillas el `grep -F` del literal no lo encuentra y el resto de la cadena no lo ve) y **`rutas_ui_degradado`** (el diff no se ha mirado: sin `git`, fuera de un repo, con un `.git` presente cuyo `git rev-parse` falla —config rota, `safe.directory`, repo corrupto: el motivo cita el stderr de git—, sin base determinable, o con una base que no aporta diff —`HEAD` en la rama principal—; ahí solo se ha mirado el alcance declarado, y eso no es «no hay interfaz»). Las «rutas con pinta de interfaz» se leen del diff y de los campos `Archivos`: una carpeta declarada SIN barra final (`src/components`, `frontend`) cuenta si de verdad es un directorio —la misma pregunta al sistema de ficheros que hace `scope-check.casa()`—, y cuando la única pista es el nombre de la carpeta, la extensión tiene que ser de interfaz (`db/views/v.sql`, `templates/mail.json` o `assets/fuente.ttf` son datos, no vistas). Decisión: `ADR-017`; hueco E1 de [`CONTRACTS.md`](CONTRACTS.md). El detalle de este modo vive en [`sin-ui.md`](../../agent-kits/qa/references/sin-ui.md), que `agents/qa.md` lee solo cuando el plan declara el marcador (plugin-audit-2 T-22).

---

## 3. Requisitos y guardrail

- **Node** en la máquina. Playwright + Chromium se instalan **fuera del repo** en `~/.claude/tool-cache/qa/`, con **permiso previo** (descarga pesada) — mismo patrón opt-in que `nemesis`.
- **Guardrail:** los E2E solo contra hosts **locales/privados** (`localhost`, `127.0.0.1`, `*.test`, redes privadas). Una URL externa se rechaza, con las mismas reglas que en [`nemesis`](nemesis.md#qué-objetivos-se-aceptan), incluidos los caracteres que hay que codificar. Playwright recibe la URL reconstruida, así que `localhost:3000` sin esquema también vale. Se comprueba la URL de partida: durante la prueba, la app puede cargar recursos o redirigir a hosts externos, como en un navegador normal.

- **Skills sin la herramienta `Skill`:** el cuerpo del agente da la ruta `skills/unit-tests/SKILL.md` y `skills/to-pdf/SKILL.md` (vale en Claude Code, Codex y OpenCode); `tests/test_agent_tools_skill.py` lo vigila.

---

## 4. Relación con `planner`

`planner` genera el `test-plan.md` (y las etiquetas **Cubre (tests)** en las tareas de UI); `qa` lo consume. Con `test-plan: n/a (sin UI)`, aplica el modo sin UI descrito arriba. Sin ese marcador y sin `test-plan.md`, informa una vez de que `planner` debe generarlo y termina la auditoría.

---

## 5. Cómo se invoca

Dentro del proyecto, en Claude Code:

- `usa el agente qa contra https://miapp.test`
- `qa, audita el plan docs/roadmap/2026-07-09-mi-feature con la app en http://localhost:8080`
- `prueba la UI con Playwright y genera el informe`

La primera vez pide permiso para instalar Playwright/Chromium y confirma la URL local.

---

## 5-bis. Memoria técnica del proyecto

Consulta memoria pertinente con `agent-kits/shared/knowledge-check.md`: legado aceptado y
approved conservan estados/autoridad; propuestas no se aplican como doctrina. Un patrón de flaky/depuración confirmado se propone con resultado y evidencia; QA verde no aprueba conocimiento.
Usa `agent-kits/shared/knowledge-curation.py propose --root <proyecto> --filename <nombre.md>
--producer qa` con Markdown por stdin y salida JSON. El servicio redacta, crea sólo pending
sin `estado` y devuelve ruta/SHA. No escribe ni promueve nuevas entradas en legado. Sin servicio,
informa pendiente y no recurre a Write/Edit. Curator decide; `apply` persiste ligado al SHA original,
con motivo y metadatos válidos. Conflicto/alto impacto requieren resolución humana, no fecha.
[Contrato](../roadmap/2026-10-07-catalog-capabilities/comparisons/memory-curation-contract.md).

---

## 6. Kit (`agent-kits/qa/`)

- `runner/` — proyecto Playwright (config con reporter JSON + capturas + trazas; `tests/E2E-example.spec.mjs` como patrón).
- `lib-guardrail.sh` — gate local-only de la URL.
- `qa-gate.py` — **veredicto determinista** verde/rojo sobre `results.json` (exit code; con tests): recuentos desde `results[]`, `stats` solo contrastado, justificaciones de flaky por identidad única.
- `coverage-check.py` — cobertura criterios↔tests: `tasks.md` ↔ `test-plan.md` ↔ criterios `[GWT]` de la spec (con tests).
- `templates/report.md` — plantilla del informe.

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
