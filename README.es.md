# custom-agents

**Presupuesta el cambio antes de implementarlo. Conserva la evidencia de revisión y pruebas junto al plan.**

Custom Agents lleva el mismo flujo de trabajo a Claude Code, Codex y OpenCode.

- Define criterios de aceptación y estima el presupuesto antes de programar.
- Da tu aprobación al plan antes de empezar a implementarlo.
- Guarda los hallazgos de revisión y las evidencias de pruebas en el registro del proyecto.

### Prueba el plugin

| Runtime | Comando |
|---|---|
| Claude Code | `/plugin marketplace add daycry/custom-agents` y luego `/plugin install custom-agents@daycry` |
| Codex | `npx @daycry/custom-agents install -p codex` |
| OpenCode | `npx @daycry/custom-agents install -p opencode` |

Usa `npx @daycry/custom-agents install` para elegir un runtime. Cada release llega a npm tras aprobarse en staging y puede ir por detrás; en ese caso, [instala desde la release de GitHub](docs/INSTALL.md#vía-0--instalador-npx-claude-code-codex-y-opencode). Consulta los requisitos y las demás opciones en la [guía de instalación](docs/INSTALL.md) y, si vas a actualizar, [Migrar a la 5.0.0](docs/guides/migration-5.0.md).

### El flujo en 60 segundos

![Demo animada en terminal de una exportación de pedidos a CSV, desde los requisitos hasta la revisión y el estado del roadmap](docs/demo/demo.svg)

La petición inicial es ilustrativa. La especificación, el presupuesto, el plan, la revisión, las comprobaciones y el roadmap se capturan del proyecto de ejemplo de pedidos. [Guion por escenas](docs/demo/video-script.md)

[Flujos](docs/FLOWS.md) · [Uso y coste](docs/observability.md) · [Notas de la release](CHANGELOG.es.md) · [English](README.md)

## Recursos del proyecto

**Manuales prácticos para usuarios:** [Uso eficiente de Claude y Codex](docs/guides/subscription-efficiency.md) / [PDF](output/pdf/guia-uso-eficiente-claude-codex.pdf) · [Resultados de calidad con custom-agents](docs/guides/quality-playbook.md) / [PDF](output/pdf/guia-resultados-calidad-custom-agents.pdf).

Eficiencia de contexto: [lecturas selectivas, recibos de fuentes vigentes y mediciones de tamaño](docs/TOKEN-EFFICIENCY.md).

La entrada de planificación pasó de 18.136 a 3.034 caracteres al mover la revisión visual del plan a una referencia bajo demanda. [Tamaño de las fuentes y método de medición](docs/TOKEN-EFFICIENCY.md)

Conocimiento del proyecto: [categorías propias, plantillas, aportaciones humanas/de agentes y revisión de carpetas](docs/guides/knowledge-categories.md).


**Manual de uso y personalización:** [workflows detallados del core, integraciones opcionales, Atlassian/Redmine y extensiones del proyecto](docs/CUSTOMIZATION.md). Los bundles nativos son completos; configurado no significa conectado ni autorizado.

[Manual PDF ilustrado para responsables (español)](output/pdf/custom-agents-manual-operativo.pdf).

[![CI](https://github.com/daycry/custom-agents/actions/workflows/ci.yml/badge.svg?branch=master)](https://github.com/daycry/custom-agents/actions/workflows/ci.yml)
[![Versión](https://img.shields.io/github/v/tag/daycry/custom-agents?label=versi%C3%B3n&color=informational)](CHANGELOG.es.md)
[![Licencia](https://img.shields.io/badge/licencia-Apache--2.0-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.11%2B-3776AB.svg?logo=python&logoColor=white)](docs/INSTALL.md)

[![Estrellas](https://img.shields.io/github/stars/daycry/custom-agents?style=flat&label=estrellas&color=yellow&logo=github)](https://github.com/daycry/custom-agents/stargazers)
[![Forks](https://img.shields.io/github/forks/daycry/custom-agents?style=flat&label=forks&color=blueviolet&logo=github)](https://github.com/daycry/custom-agents/forks)
[![Issues abiertas](https://img.shields.io/github/issues/daycry/custom-agents?label=issues%20abiertas)](https://github.com/daycry/custom-agents/issues)
[![Último commit](https://img.shields.io/github/last-commit/daycry/custom-agents/master?label=%C3%BAltimo%20commit)](https://github.com/daycry/custom-agents/commits/master)
[![Actividad](https://img.shields.io/github/commit-activity/m/daycry/custom-agents?label=commits%2Fmes)](https://github.com/daycry/custom-agents/pulse)

[![Claude Code](https://img.shields.io/badge/Claude%20Code-plugin-8A2BE2.svg)](docs/INSTALL.md)
[![Codex](https://img.shields.io/badge/Codex-plugin-412991.svg)](docs/INTEROP.md)
[![OpenCode](https://img.shields.io/badge/OpenCode-agentes%20%C2%B7%20comandos%20%C2%B7%20skills-f59e0b.svg)](docs/INTEROP.md)
[![npx](https://img.shields.io/badge/instalaci%C3%B3n-npx-cb3837.svg?logo=npm&logoColor=white)](docs/INTEROP.md)
[![SDD](https://img.shields.io/badge/metodolog%C3%ADa-Spec--Driven-2ea44f.svg)](docs/FLOWS.md)
[![Agentes](https://img.shields.io/badge/agentes-11-0ea5e9.svg)](docs/README.md)
[![Skills](https://img.shields.io/badge/skills-32-0ea5e9.svg)](docs/README.md)
[![Comandos](https://img.shields.io/badge/comandos-14-0ea5e9.svg)](docs/README.md)
[![Skills portables](https://img.shields.io/badge/skills%20portables-AGENTS.md%20%C2%B7%20Cursor-0ea5e9.svg)](docs/INSTALL.md#usar-las-skills-fuera-de-claude-code-paquete-portable)

De la idea al código probado y documentado: `requisitos → presupuesto → plan → implementación → revisión adversarial → E2E → docs`, con **puertas de control** en cada paso, **coste real medido en tokens** y aprendizaje que calibra las siguientes estimaciones. Once agentes, catorce comandos, autosuficiente (sin dependencias de otros plugins) — y funciona en **tres runtimes**: Claude Code, Codex y OpenCode.

> **Cómo se teclean los comandos.** En Claude Code instalado como plugin, el nombre real lleva el
> espacio de nombres del plugin: **`/custom-agents:dev-cycle`**, `/custom-agents:retro`,
> `/custom-agents:doctor`… En Codex usa el adaptador nativo generado
> **`$custom-agents:custom-agents-dev-cycle`**, seguido de sus argumentos, o selecciónalo en `/skills`.
> En OpenCode es `/dev-cycle`.
> `/custom-agents:doctor` te dice cuál aplica en una instalación de Claude Code.

```mermaid
flowchart LR
    idea(["💡 idea"]) --> A["🗣️ analyst<br/>requisitos"]
    A --> E["💶 evaluator<br/>¿cuánto? ¿conviene?"]
    E -->|go| P["🗺️ planner<br/>plan + tareas"]
    E -.->|no-go| stop(["✋"])
    P --> I["⚙️ implementer<br/>código<br/>(TDD · worktrees ·<br/>subagentes opt-in)"]
    I --> R["🔍 revisión<br/>2 lentes adversariales"]
    R -->|"✓"| Q["✅ qa<br/>E2E + qa-gate"]
    R -.->|gaps| I
    Q -->|verde| D["📚 documenter"]
    Q -.->|"rojo ×3 →<br/>🔬 debug-root-cause"| I
    D --> retro["🔁 /retro<br/>calibración"]
    retro -.->|ratio medido| E
    style stop fill:#fdecea,stroke:#ef9a9a
    style D fill:#e8f5e9,stroke:#81c784
```

## Qué te llevas

Casi todo el utillaje alrededor de los agentes de código responde a *cómo* escribir el código. Este plugin responde además a **cuánto cuesta, si merece la pena construirlo y cómo se demuestra que se hizo bien** — la capa de negocio alrededor del código, dentro del mismo ciclo.

| Capacidad | Cómo se garantiza |
|---|---|
| **Presupuesto por iniciativa** (horas · € · tokens) | El `evaluator` pone precio a la spec antes de construir nada, con el `rates.json` del proyecto |
| **Coste REAL medido** por artefacto y por tarea | `usage-meter.py` lee los tokens reales de la transcripción de la sesión — medición, no estimación a ojo |
| **Puerta económica go/no-go** | `/pm-cycle` cierra en la decisión: no se construye nada sin un *go* explícito |
| **Real vs estimado + calibración** | `/roadmap-status --metrics` los compara; `/retro` convierte cada cierre en un ratio tokens/hora medido en `CALIBRATION.md` que afina la siguiente estimación |
| **Jira sin fricción** (opt-in) | Un issue por tarea o por fase, tipo deducido de la jerarquía, worklog al completar con tope de jornada, resultado de la revisión publicado como comentario |
| **Confluence bidireccional** (opt-in) | `docs/` ⇄ Confluence, idempotente, con **alcance de publicación curado** (`exclude` opt-out sobre `include: ["**/*.md"]`, `confluence-scope.py`) para que un PM sin git vea siempre el estado actual — nunca el tablero de ejecución del roadmap |
| **Cadena spec → eval → plan → tasks** | Una carpeta por iniciativa, artefactos enlazados en ambos sentidos y `tasks.md` como **ledger canónico** validado por `ledger-lint.py` |
| **Memoria técnica que sobrevive al chat** | `docs/knowledge/` recoge decisiones de diseño, trampas comprobadas y lecciones de proceso. `knowledge-find.py` recupera ADR/gotchas/lecciones legados y entradas válidas de `approved/`, conservando ID, versión y evidencia en JSON; el respaldo local también funciona al fallar una lectura autorizada del backend. Consultar no aprueba entradas ni activa servicios |
| **Lectura externa opcional** | El módulo de memoria incluye Kairos y admite adaptadores propios. Un backend habilitado puede atender `knowledge-find.py --intent` si el adaptador lo implementa y el intent está autorizado. Si ninguno atiende la consulta, el router devuelve resultados locales con el motivo. La respuesta generada enlaza fuentes y queda no verificada y sin autoridad |
| **Contexto de código con vigencia explícita** | Selectores AST exactos y recibos de bytes sobre los archivos declarados; cambios o lecturas incompletas suprimen el contexto. El productor usa Graphify externo elegido explícitamente. No instala dependencias ni certifica cobertura del repositorio; [contrato y límites](docs/CODE_CONTEXT.md) |
| **Journal de sesión (memoria episódica, sin MCP)** | `SessionEnd` solo persiste un envelope local (sin git/IA/red durante la captura; el tiempo total del hook incluye también el arranque del launcher/shell y depende del contrato del runtime y del entorno); la entrada determinista en `docs/knowledge/journal/` (iniciativa activa, ficheros tocados, tareas que cambiaron de estado, marcadores del meter; idempotente por `session_id`) se materializa después en `SessionStart` o a demanda (`journal.py replay`/`recover`). Startup/resume selecciona historial mediante el resolver del ledger actual; `/work-resume` ofrece selección manual exacta con ambigüedad y límites visibles. `/doctor` muestra el estado de la cola (outbox/processing/done/dead-letter). Excluido de Confluence; sin resumen por IA salvo que lo actives |
| **Salud del código medida** | `code-health.py` (skill `code-health`): duplicados por shingles de tokens con pares `fichero:línea`, funciones largas/anidamiento, hotspots (`git log` × tamaño) y TODO/FIXME envejecidos — Markdown o JSON, `--baseline` para ver si mejora; `evaluator` lo usa para fundamentar el riesgo, `planner` para abrir deuda medida |
| **Actualizar dependencias como spec, no como apuesta** | `deps-inventory.py` (skill `dependency-upgrade`): 7 manifiestos + lockfiles, declarada/bloqueada/latest (solo del `outdated` oficial, nunca inventado), saltos patch/minor/major; la skill lee el changelog upstream de cada major y redacta la spec `upgrade-<paquete>` para `evaluator` → `planner`. Las vulnerabilidades siguen siendo de `nemesis` |
| **Constitución del proyecto con enforcement** | Principios permanentes que leen todos los agentes que escriben — y la revisión convierte una violación en un gap de corrección con cita de línea |
| **Deriva spec↔código** | `/spec-drift` reverifica las specs implementadas contra el código de hoy (`vigente` / `derivado` / no verificable, con evidencia) |
| **Disciplina de ingeniería, opt-in** | `.claude/dev.json`: TDD estricto (skill `tdd`, fuente única de RED-GREEN-REFACTOR con evidencia del rojo), worktrees aislados y subagentes de contexto fresco con personas de dominio |
| **Diseño antes de planificar** (opt-in) | El agente `architect` convierte una spec aprobada en `design.md`: 2-3 opciones comparadas por complejidad, riesgo, coste relativo y reversibilidad, presentadas en trozos digestibles y **validadas contigo** antes del plan; la decisión queda como ADR |
| **Revisores de solo lectura** | Las lentes de la revisión corren en el agente `reviewer` (`tools: Read, Grep, Glob, Bash` — sin Write/Edit por construcción), con fallback a subagente genérico; contexto fresco y veredicto estructurado por criterio |
| **Tiering de modelos configurable** | Cada agente declara `model` + `effort` (lo valida el linter); `.claude/dev.json` `modelos` los sobreescribe por agente y `model-tier.py` resuelve el tier efectivo que los orquestadores pasan al Agent tool — documentado con honestidad: el `effort` de dev.json es informativo y `@agente` a mano sigue el frontmatter |
| **Depuración a causa raíz** | Al tercer intento fallido de qa, `debug-root-cause` diagnostica con evidencia en 4 fases antes de preguntarte — nada de parches a ciegas |
| **Puertas deterministas** | Los veredictos salen de scripts con exit codes y tests propios (`qa-gate`, `ledger-lint`, `coverage-check`), nunca de la prosa del agente |
| **Guardrails deterministas del implementer** | Un dispatcher previo selecciona IDs propios exactos de cada rol en Claude, Codex y OpenCode. El evaluador compartido deniega escrituras fuera del alcance del rol, ediciones del implementer en `main`/`master` y Git destructivo. Su regla `git` también deniega commits que desactivan la verificación o sustituyen explícitamente `core.hooksPath`; `scope-check.py` condiciona la revisión a «ficheros cambiados ⊆ `Archivos` del ledger». Consulta [las reglas y límites del parser](docs/agents/implementer.md); desactivación por regla en `.claude/dev.json` |
| **Progreso en vivo mientras corren las tareas** | Hooks no bloqueantes leen el ledger canónico y muestran una línea de progreso por edición (`📋 slug · T-04/12 (33%) · en curso T-05`), el estado de las iniciativas activas al terminar un subagente y reinyectan el contexto de retoma al arrancar/retomar/compactar; una **statusline opt-in** añade modelo · coste de sesión · contexto · progreso del roadmap |
| **Activación fiable** | Un hook `SessionStart` inyecta un **índice compacto de todos los comandos, skills y agentes** (una línea por pieza, ≤ 3.500 caracteres, caché por hash) para que la pieza correcta se dispare aunque el usuario no la nombre; `evals/` guarda prompts positivos y negativos vecinos por pieza, validados en CI (`evals/check.py`) y ejecutables de verdad en local (`evals/run.py`) |

> **Skills portables:** las skills (no los agentes, comandos ni hooks) funcionan también **fuera de Claude Code** — Codex, Copilot, Cursor y cualquier lector de `AGENTS.md` — con `python3 scripts/export-skills.py` o el `custom-agents-skills-portable-<versión>.zip` que adjunta cada Release ([cómo](docs/INSTALL.md#usar-las-skills-fuera-de-claude-code-paquete-portable)).

> Autosuficiente: sin dependencias de otros plugins. `tasks.md` es el ledger canónico para quien implemente — el registro propio de cualquier otra herramienta es espejo, nunca la fuente; y [convive](docs/observability.md) con monitores de sesión en vivo.

## Lo que lo hace distinto

**💶 Cada iniciativa nace presupuestada y muere medida.** El `evaluator` presupuesta (horas, €, tokens) ANTES de construir y una puerta go/no-go decide. Durante el ciclo, `usage-meter` mide los **tokens reales** consumidos por cada artefacto y cada tarea (frontmatter `generacion:`, horas-IA imputables a Jira). `/roadmap-status --metrics` enseña estimado vs real, y `/retro` convierte cada cierre en **calibración** para estimar mejor la siguiente.

**🔍 La calidad no es opinión: son puertas.** Revisión adversarial (skill `adversarial-review`, reutilizable a demanda) de **dos lentes en paralelo** con contexto fresco (conformidad con la spec + robustez del código) más **lentes de seguridad y rendimiento condicionales** (Lente C/D) cuando el diff toca rutas/líneas sensibles o patrones de riesgo de rendimiento — consultas N+1, `await` o regex compilada dentro de un bucle, `sleep` bloqueante (`review-lens-select.py`), veredicto de qa por **script con exit code** (`qa-gate.py`), cobertura criterios↔tests verificada (`coverage-check.py`, con criterios `[GWT]` Given/When/Then traducibles 1:1 a E2E), ledger validado (`ledger-lint.py`) y bucles de corrección **acotados** (máx. 3 intentos — y al tercero, la skill `debug-root-cause` diagnostica la causa raíz con evidencia antes de preguntarte).

**⚖️ Disciplina de ingeniería opt-in (`.claude/dev.json`, defaults off).** Actívala por proyecto: **TDD** (skill `tdd`: RED-GREEN-REFACTOR con evidencia del rojo en el ledger), **worktrees** de git aislados por iniciativa, y **subagentes de contexto fresco** — cada tarea la implementa un subagente con un brief determinista (`task-brief.py`) que solo contiene su tarea, sus criterios y la constitución: sin arrastrar el ruido de las tareas anteriores.

**📜 Constitución del proyecto.** Principios permanentes en `docs/CONSTITUTION.md` (los ofrece `/setup`) que **todos los agentes leen y la revisión hace cumplir**: violar un principio explícito es gap de corrección con cita de línea. Y `/spec-drift` re-verifica cuando quieras que el código siga cumpliendo lo que las specs `implementada` prometieron.

**🎫 Jira y Confluence sin fricción (opt-in).** El plan se vuelca a Jira (un issue por tarea o por fase, tipo descubierto por jerarquía), las horas se imputan al completar (con tope de jornada y banco), el resultado de la revisión se publica como comentario, y `docs/` se espeja en Confluence en ambos sentidos — pensado para que un PM sin git vea todo al día.

## Dónde funciona

Un comando de instalación por runtime — elige los que uses:

```bash
npx @daycry/custom-agents            # menú interactivo; marca los runtimes que detecta
```

| Runtime | Instalación | Qué obtienes |
|---|---|---|
| **Claude Code** | `/plugin marketplace add daycry/custom-agents` (o el instalador) | Todo: 11 agentes, 14 comandos, 32 skills, hooks y statusline |
| **Codex** | `codex plugin marketplace add daycry/custom-agents` (o el instalador) | Skills, agentes como `.toml`, adaptadores de comandos generados (`$custom-agents:custom-agents-<nombre>`), hooks de sesión |
| **OpenCode** | `npx @daycry/custom-agents install -p opencode` | Skills, agentes, comandos y adaptador de hooks |

El instalador **da de alta el plugin en cada runtime**, no se limita a copiar ficheros: registro de
Claude Code (por su CLI o escribiéndolo), `enabled = true` en el `config.toml` de Codex y el
adaptador en el `opencode.json` de OpenCode. Comprueba el resultado con `npx @daycry/custom-agents
status` («registrado: sí/no» por runtime) o, dentro de Claude Code, con `/doctor`. Si prefieres la
instalación de siempre —el bundle copiado a `.claude/`— es `--mode copy`, y entonces no hay hooks,
ni statusline, ni namespace `/custom-agents:`.

Las piezas viven en un solo sitio — `agents/`, `commands/`, `skills/`, `hooks/` — y
[`scripts/export-interop.py`](scripts/export-interop.py) las traduce al formato de cada runtime
(`--check` es puerta de CI y de release, así que no se publica una traducción desincronizada).
**Qué degrada en cada runtime** —el hook de guardia por agente, los avisos de progreso del ledger,
la statusline— está dicho sin rodeos en la tabla de degradación de [INTEROP](docs/INTEROP.md). Léela
antes de dar por hecho que un guardrail está activo fuera de Claude Code.

## Empezar en 2 minutos

Cinco pasos copiables, de cero a tu primera iniciativa presupuestada:

**1. Añade el marketplace** (dentro de una sesión de Claude Code, `claude` en tu terminal):

```
/plugin marketplace add daycry/custom-agents
```

**2. Instala el plugin:**

```
/plugin install custom-agents@daycry
```

> Los comandos `/plugin` funcionan en la **CLI de Claude Code**; en VS Code o la app de escritorio, instala desde el menú *Customize → Plugins* o a nivel usuario (ver [INSTALL](docs/INSTALL.md)).

> **¿Usas Codex u OpenCode?** Un comando lo instala también ahí — elige los runtimes en un menú, o nómbralos:
>
> ```bash
> npx @daycry/custom-agents install -p codex,opencode
> ```
>
> Es idempotente, fusiona tu configuración en vez de pisarla y `uninstall` borra exactamente lo que escribió. Qué funciona igual y qué degrada en cada runtime está en [INTEROP](docs/INTEROP.md).

**3. Configúralo una vez por proyecto** (tarifa, opt-ins de Jira/Confluence, constitución, disciplina — toda pregunta tiene un valor por defecto):

```
/setup
```

**4. Define y presupuesta tu primera iniciativa** (cierra en la puerta go/no-go; aún no se construye nada):

```
/pm-cycle añadir login con 2FA
```

**5. Constrúyela con puertas** (plan → código → revisión adversarial → E2E → docs) y mira el resultado:

```
/dev-cycle
/roadmap-status
```

<details>
<summary><b>¿Qué verás?</b> (clic para desplegar)</summary>


Tras el paso 4 aparece una carpeta por iniciativa bajo `docs/roadmap/`:

```
docs/roadmap/2026-09-03-login-2fa/
├── spec.md          ← QUÉ (aprobada por ti; coste de generación medido en el frontmatter)
└── evaluation.md    ← CUÁNTO: horas · € · tokens · riesgos · veredicto → «go» o «no-go»
```

y el `evaluator` termina con una pregunta como *«Estimado 14 h · ≈730 € · 290k tokens. ¿Seguimos con /dev-cycle?»*. Tras el paso 5, la misma carpeta gana `improvement-plan.md` + `tasks.md` (el **ledger canónico**: cada `T-XX` con estado, horas medidas y su comando de `Verificación`) y `testing/`; mientras corren las tareas, un hook no bloqueante imprime una línea por edición del ledger:

```
📋 login-2fa · T-04/12 (33%) · fase 2/4 · en curso: T-05 …
```

`/roadmap-status` abre un dashboard HTML con todas las iniciativas, estado, prioridad y presupuesto; `/roadmap-status --metrics` muestra real vs estimado.

</details>

¿Cambio pequeño? `/dev-cycle arregla el typo del header, rápido` — la **vía rápida** salta el papeleo PM pero conserva la revisión y qa.

```mermaid
flowchart LR
    S["/setup<br/>(una vez)"] --> PM["/pm-cycle<br/>define y presupuesta"]
    PM -->|go| DEV["/dev-cycle<br/>construye con puertas"]
    DEV --> MET["/roadmap-status --metrics<br/>real vs estimado<br/>+ coste de proceso"]
    MET --> RET["/retro<br/>calibra"]
    RET -.-> PM
    BL["/pm-backlog<br/>prioriza cartera"] -.-> DEV
    ST["/roadmap-status · /roadmap-live<br/>/roadmap-brief · /spec-drift"] -.->|visibilidad y gobernanza| DEV
```

<details>
<summary><b>Los 11 agentes y los 14 comandos</b> (clic para desplegar)</summary>

| Agente | Qué hace |
|--------|----------|
| **analyst** | Toma de requerimientos: convierte una idea vaga en una `spec.md` aprobada (entrevista, ejemplos, user stories, contraejemplos). |
| **evaluator** | Presupuesta la spec: esfuerzo, coste €, tokens, riesgos, veredicto — calibrando con el histórico real. |
| **architect** | Diseño con opciones (opt-in): 2-3 alternativas con trade-offs → `design.md` validado contigo por trozos, más el ADR. No estima ni planifica. |
| **planner** | Plan ejecutable: fases y tareas `T-XX` con criterios de aceptación verificables y presupuesto por fase. |
| **implementer** | Escribe el código fase a fase sobre rama/worktree, con `tasks.md` como ledger canónico y coste medido por tarea; con brief, escribe y mide el orquestador. |
| **reviewer** | Una lente de revisión (A/B/C) en contexto fresco, revisa sin modificar el código; salida estructurada que `adversarial-review` fusiona. |
| **qa** | E2E con Playwright (solo hosts locales), veredicto por `qa-gate.py`, informe Markdown con evidencias; PDF opcional con el módulo documents y motor disponibles. |
| **ci-triage** | Compara resultados de CI entre entornos, distingue los reintentos y propone una reproducción mínima. |
| **documenter** | Documentación técnica y de producto derivada del propio proyecto, una vez al cierre del ciclo. |
| **knowledge-curator** | Revisa y aprueba/rechaza candidatos en `docs/knowledge/candidates/`; único escritor de `approved/` y `rejected/` (`curator-gate.py`). |
| **nemesis** | Auditoría de ciberseguridad: SAST 8 dimensiones + pentest activo **solo local** (guardrail no negociable). |

> Instalado como plugin, los comandos llevan el espacio de nombres del plugin: **`/custom-agents:dev-cycle`**, `/custom-agents:doctor`… La forma corta de abajo funciona con el bundle `--mode copy`; `/custom-agents:doctor` te dice cuál aplica.

| Comando | Qué hace |
|---------|----------|
| `/setup` | Onboarding en una pasada: `rates.json`, Jira, Confluence, constitución, `dev.json` (disciplina, statusline, lentes de seguridad/rendimiento de la revisión y cobertura mínima: `auto`/`siempre`/`nunca`). |
| `/pm-cycle` | Rol producto: spec → evaluación → puerta go/no-go. |
| `/dev-cycle` | Ciclo de desarrollo completo (o vía rápida), con todas las puertas. |
| `/pm-backlog` | Prioriza la cartera de iniciativas evaluadas. |
| `/roadmap-status` | Dashboard del roadmap (HTML + md para Confluence). |
| `/roadmap-status --metrics` | Real vs estimado + **coste de proceso** medido. |
| `/roadmap-live` | Estado en vivo leyendo Jira. |
| `/roadmap-brief` | Resumen ejecutivo en Markdown; PDF opcional. |
| `/spec-drift` | ¿El código sigue cumpliendo las specs implementadas? |
| `/retro` | Cierra el bucle: desviaciones + causas → `CALIBRATION.md`. |
| `/plugin-catalog` | Abre la consola común de proyectos con sesiones/chat nativos, planes y kanban, o exporta un inventario de capacidades. |
| `/work-context` | Guías pertinentes y extensiones seleccionadas explícitamente para la tarea. |
| `/work-resume` | Ledger actual e historial de sesión seleccionado en un dossier acotado de solo lectura. [Selección y límites](docs/WORK-RESUME.md). |
| `/doctor` | Diagnóstico determinista de la instalación: herramientas, plugin/hooks, statusline, configs de `.claude/`, estado del trabajo — veredicto ✅/⚠️/❌ con el arreglo por línea, solo lectura, sin red salvo la de las capacidades opcionales que actives. |

Tus agentes, skills, personas, fuentes de tools y MCP permanecen en las carpetas
nativas del proyecto/usuario. El descubrimiento conserva tus archivos y distingue
declaraciones de disponibilidad en sesión. [Guía de extensiones](docs/PROJECT-EXTENSIONS.md).

Skills compartidas: `jira-sync` · `confluence-publish` · `roadmap-dashboard` · `debug-root-cause` · `adversarial-review` · `cybersecurity` · `to-pdf` · `rates-verify` · `project-extensions` · `quick-implement` · `tdd` · `code-health` · `dependency-upgrade` · `changelog-sync` · `unit-tests` · `suite-evidence` · `api-contract` · `knowledge-services` · `knowledge-category-template` · `training-data-services` · `research-first` · `plugin-panel` · `stack-practices` · `backend-practices` · `frontend-quality` · `delivery-practices` · `capability-audit` · `outcome-evals` · `voice-profile` · `content-production` · `relationship-planning` · `competitive-analysis`. Scripts deterministas (todos con tests): `usage-meter` · `task-brief` · `model-tier` · `journal` · `code-health` · `deps-inventory` · `worklog` · `qa-gate` · `suite_evidence` · `ledger-lint` · `coverage-check` · `build_dashboard` · `lint_plugin`.

</details>

<details>
<summary><b>Cómo encaja todo</b> — la carpeta por iniciativa</summary>

```
docs/roadmap/<fecha>-<slug>/
├── spec.md              QUÉ se quiere (+ coste real de producirla, medido)
├── evaluation.md        CUÁNTO cuesta / si conviene
├── improvement-plan.md  CÓMO, paso a paso, presupuestado
├── tasks.md             ledger canónico (estados + horas medidas por tarea)
├── testing/             informe E2E de qa con evidencias
└── retro.md             real vs estimado + aprendizajes
```

Todos los artefactos se enlazan entre sí, llevan su coste de generación **medido** en el frontmatter (`generacion:`) y alimentan los dashboards y la calibración. Diagramas completos de cada flujo: [`docs/FLOWS.md`](docs/FLOWS.md).

</details>

<details>
<summary><b>Actualizar el plugin</b></summary>

Los plugins no se auto-actualizan; la actualización se detecta por versión.

1. **Publica**: `python scripts/release.py X.Y.Z` (deja coherentes `plugin.json` y `marketplace.json`, crea commit + tag) → `git push origin HEAD && git push origin vX.Y.Z`.
2. **Actualiza en tu cliente**: CLI → `/plugin marketplace update daycry` + `/plugin update custom-agents@daycry` + `/reload-plugins`. Desktop/Cowork → *Customize → Plugins → Actualizar* (si está deshabilitado: quita y re-añade el marketplace).
3. Si persiste la versión vieja: reinstala o borra `~/.claude/plugins/cache/`.

Detalle en [`docs/INSTALL.md`](docs/INSTALL.md).

</details>

## Documentación

| | |
|---|---|
| 📖 [Índice maestro](docs/README.md) | agentes, comandos y skills con sus dependencias |
| 🗺️ [FLOWS](docs/FLOWS.md) | **todos los flujos en diagramas Mermaid** |
| 📏 [CONVENTIONS](docs/CONVENTIONS.md) | dónde va cada cosa, estados, configs, ledger |
| 🔌 [INSTALL](docs/INSTALL.md) | instalación, conector Atlassian, actualización |
| 📡 [observability](docs/observability.md) | qué mide el plugin vs monitores de sesión |
| 📜 [CHANGELOG](CHANGELOG.es.md) | historia versión a versión |

## Calidad y CI

Cada push a `master` (y cada PR) pasa por [GitHub Actions](https://github.com/daycry/custom-agents/actions/workflows/ci.yml): linter del plugin (frontmatter, model tiering, grafo de dependencias sin ciclos, colisiones de nombres), las 6 suites deterministas del repo (dashboard, worklog, lint, qa-gate, ledger-lint, coverage-check), los 52 tests pytest de los scripts del kit shared (usage-meter, task-brief), la sintaxis de todos los scripts Python y la coherencia de versiones entre `plugin.json` y `marketplace.json`. El badge de arriba refleja el estado real de la última ejecución.

## Seguridad

`nemesis` hace pentest activo **solo contra hosts locales/privados** (`localhost`, `*.test`, redes privadas), impuesto por guardrail de script — nunca contra terceros. La explotación activa requiere opt-in explícito y los informes con hallazgos quedan gitignored.

## Licencia

[Apache-2.0](LICENSE) © 2026 daycry
