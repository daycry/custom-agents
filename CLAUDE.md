# CLAUDE.md


**Manual de uso y personalización:** [workflows detallados del core, integraciones opcionales, Atlassian/Redmine y extensiones del proyecto](docs/CUSTOMIZATION.md). Los bundles nativos son completos; configurado no significa conectado ni autorizado.

Contexto para Claude Code al trabajar en este repositorio.

> Si existe `CONTINUE-HERE.md` en la raíz, léelo ANTES de nada: recoge el
> estado de trabajo en curso (rama, qué está hecho, qué falta) para retomar
> sin perder contexto tras una compactación o un corte de sesión.

## Qué es esto

Repositorio de **agentes custom** para Claude Code (bundle reutilizable + **plugin** instalable vía marketplace: `.claude-plugin/plugin.json` + `marketplace.json`). Se despliega como `.claude/` de un proyecto (ver `docs/INSTALL.md`). No es una aplicación. Por ser plugin, los agentes **no** usan rutas fijas a sus kits: las resuelven en runtime con `find` sobre `$PWD/.claude` y `$HOME/.claude` (regla 5 de `docs/CONVENTIONS.md`).

> **Cómo se teclean los comandos.** Instalado como plugin, Claude Code antepone el espacio de nombres: `/custom-agents:dev-cycle`, `/custom-agents:pm-cycle`, `/custom-agents:doctor`… La forma corta (`/dev-cycle`), que este documento usa por brevedad, solo funciona con el bundle copiado en `.claude/commands/`.

```
custom-agents/               (se despliega como .claude/)
├── agents/<nombre>.md       # definición de cada agente (uno por fichero)
├── commands/<nombre>.md     # orquestadores (/pm-cycle, /dev-cycle, …)
├── skills/<skill>/          # skills COMPARTIDAS: SKILL.md corto (≤ 200 líneas, mapa) + references/<tema>.md bajo demanda
├── agent-kits/<agente>/     # toolkits PRIVADOS por agente (shared/ = fragmentos y scripts comunes)
├── hooks/                   # PostToolUse · SubagentStop · SessionStart · UserPromptSubmit (estado mínimo del turno, sin su texto; opt-out `<private>`) · SessionEnd (journal de sesión) — informan (systemMessage/additionalContext) o escriben la bitácora, no deciden; siempre exit 0
├── statusline/              # roadmap-statusline.sh (opt-in en /setup): modelo · coste sesión · ctx · progreso roadmap
├── scripts/                 # lint_plugin.py · release.py (release mecánico COMPLETO: changelog + checks + bump + chmod + commit/tag) · export-skills.py (paquete portable «solo skills» → dist/, ignorado) · export-interop.py (traduce las piezas a Codex/OpenCode; determinista, `--check`)
├── install/                 # instalador `npx` multi-proveedor (install.mjs + providers.mjs; cero dependencias, idempotente, `uninstall` por manifiesto)
├── interop/                 # GENERADO por export-interop.py: interop/codex/ (agentes .toml, prompts, hooks) · interop/opencode/ (agentes, comandos, opencode.json, adaptador JS)
├── tests/                   # suites del repo (corren en CI)
├── evals/                   # evals de ACTIVACIÓN: cases/<kind>-<nombre>.json por pieza · check.py (estático, CI) · run.py (local, claude -p)
├── *.yml.MANUAL-COPY        # ci.yml · release.yml · headless.yml (opcional: evals reales + hooks en sesión real, secret ANTHROPIC_API_KEY) → copia manual a .github/workflows/
├── github-templates.MANUAL-COPY/  # issue forms (bug · mejora · pieza-nueva) + PULL_REQUEST_TEMPLATE → copia manual a .github/ (test_ci_manual_copy vigila ambos árboles)
├── CONTRIBUTING.md          # cómo proponer una pieza (project-extensions), checklist pre-PR, commits T-XX:/feat:/chore:, copias .MANUAL-COPY
└── docs/                    # TODA la documentación (README índice, CONVENTIONS, FLOWS, INSTALL, agents/)
```

## Reglas al trabajar aquí

| Regla | Resumen |
|---|---|
| Convenciones primero | Antes de crear/mover nada: `docs/CONVENTIONS.md`. Flujos visuales: `docs/FLOWS.md` (actualízalo si cambias un flujo). |
| Documentación en `docs/` | Nunca junto al código. Agente nuevo → `docs/agents/<nombre>.md` + fila en `docs/README.md`. |
| Bilingüe EN/ES | Inglés es el principal: `README.md` + `README.es.md`, `CHANGELOG.md` (EN, `[Unreleased]`) + `CHANGELOG.es.md` (ES, `[Sin publicar]`); **todo `docs/<ruta>.md` tiene su espejo `docs/en/<ruta>.md`** —también las fichas de agentes, las guías y los ejemplos—, salvo `docs/roadmap/` y `docs/knowledge/`, que son solo ES. **Al cambiar uno, actualiza su espejo** en el mismo cambio; lo comprueba `tests/test_docs_have_an_english_mirror.py`. Los tokens parseados por máquina (estados `borrador/aprobada/…`, `generacion:`, `- **Tipo**:`) quedan en español también en la doc EN. |
| Nombres | Un agente = un nombre kebab-case único, igual en `agents/`, `agent-kits/` y `docs/agents/`; el `name:` del frontmatter coincide. |
| Compartido vs privado | Lo usan 2+ agentes → `skills/`; de uno solo → `agent-kits/<agente>/`; fragmentos de prompt repetidos → `agent-kits/shared/` (fuente única). |
| Un rol, un dueño | Cada responsabilidad del ciclo tiene EXACTAMENTE una pieza que decide y escribe su artefacto; el resto, si la toca, solo la lee. Un solape real se resuelve por **fusión (absorción)** en la pieza con más forma de "rol" (agente) o se **documenta explícitamente** como relación método/ejecutor o E2E/unitarios — nunca se deja implícito. Matriz completa: `docs/agents/ROLES.md`; decisión y casos: `ADR-011`. Guardarraíl heurístico: `lint_plugin.py` avisa si dos piezas declaran el MISMO disparador literal entrecomillado en su `description`. |
| Model tiering (dos capas) | Todo agente declara `model` (`haiku`/`sonnet`/`opus`/`inherit`) **y `effort`** (`low|medium|high|xhigh|max`; `medium` por defecto, `high` en los `opus`). Lo valida el linter. Override por proyecto en `dev.json` `modelos.<agente>` → `agent-kits/shared/model-tier.py` lo resuelve y los orquestadores pasan `model` al Agent tool (`effort` de dev.json es informativo; `@agente` manual → frontmatter). ADR-009. |
| Skills cortas | `skills/<skill>/SKILL.md` es el **mapa** (≤ 200 líneas: propósito, disparadores, pasos en 1-3 líneas, guardrails, «qué NO hace», tabla de referencias); el detalle va a `skills/<skill>/references/<tema>.md` con «lee X solo al llegar al paso Y». Linter avisa > 200, `tests/test_skill_size.py` falla > 250; al adelgazar, `--diet-check` → 0 párrafos perdidos (ADR-008). |
| Linter + tests | `python scripts/lint_plugin.py` (frontmatter, grafo `dependencies` sin ciclos, colisiones, `hooks/hooks.json` con commands existentes y ejecutables; avisa si una pieza no tiene caso positivo en `evals/cases/` o su description pasa de 1.200 caracteres; y avisa —hoy **aviso**, error tras una release limpia— si una pieza de `agents/`, `commands/`, `skills/` o `docs/` (menos el registro: roadmap, journal y ejemplos) **cita** una ruta del repo o un `/comando` que no existe, o si una fila de `docs/agents/CONTRACTS.md` se queda sin Puerta) + `python evals/check.py` (toda pieza con ≥ 2 positivos + 1 negativo y el literal casando con la description REAL) + suites de `tests/` antes de publicar. Opcional con secret: `headless.yml` (evals reales + hooks en sesión real). **Publicar = `python3 scripts/release.py X.Y.Z`** (nunca a mano): mueve `[Unreleased]`/`[Sin publicar]` a la sección de la versión en los dos CHANGELOG, corre lint + evals, exige copias `.MANUAL-COPY` al día, corrige `.sh` en `100644`, bump en los 5 manifiestos (los 2 de Claude Code, los 2 de Codex y `package.json`), comprueba `export-interop.py --check`, commit + tag; `--dry-run` antes, `--check` después (LES-012). |
| Dependencias | Bloque `dependencies:` en el frontmatter del agente (skills/kits/agents) — fuente de verdad del grafo. |
| Rutas en scripts | Relativas entre sí (`dirname "$BASH_SOURCE"`); nunca absolutas del repo. |
| Interop (Codex · OpenCode) | Las piezas reales (`agents/`, `commands/`, `skills/`, `hooks/`) son la ÚNICA fuente; lo de `interop/`, `.codex-plugin/` y `.agents/plugins/` lo **genera** `scripts/export-interop.py` y no se edita a mano. **Al tocar un agente, comando o hook: regenera** (`--check` es puerta de CI y de `release.py`). Las skills viajan sin traducir, pero su `description` **no puede pasar de 1.024 caracteres** (por encima, OpenCode no carga la skill: lo avisa el linter y lo falla `tests/test_export_interop.py`). El `find` de la regla 5 lleva **seis raíces** (`.claude`/`.codex`/`.opencode`, proyecto y usuario). Degradación por runtime y qué se pierde: `docs/INTEROP.md`. |
| Determinismo | Los cálculos y veredictos van en **scripts con tests y exit codes** (patrón `worklog`/`qa-gate`/`ledger-lint`/`usage-meter`/`task-brief`/`progress-report`/`guardrail-check`/`scope-check`/`review-lens-select`/`skill-index`), no en prosa del agente. Cada `T-XX` del ledger lleva **`Verificación`** (`comando → resultado esperado`; `verificacion: obligatoria` en el frontmatter → `ledger-lint` falla si falta; `task-brief.py` la inyecta; el implementer la ejecuta y pega la salida). Las excusas típicas antes de saltarse una puerta se desarman con una **tabla de racionalización** (`agent-kits/shared/rationalization-table.md`) justo antes del DoD/veredicto de `implementer`, `adversarial-review` y `qa`. Hooks: los globales (`hooks/hooks.json`) informan, salvo la guardia global previa por identidad nativa del rol (`implementer`/`architect`, política única en `guardrail-check.py`, ADR-023); el `hooks:` del frontmatter de un agente no lo ejecutan los plugins, y ADR-007 conserva que un deny afecte solo al rol protegido. |
| Hooks | Informan, no deciden: `hooks/` emite `systemMessage`/`hookSpecificOutput.additionalContext` y SIEMPRE exit 0 (sin `python3` → silencio). Progreso en vivo = `agent-kits/shared/progress-report.py` sobre el ledger canónico; **índice de piezas** al arrancar/retomar/compactar = `agent-kits/shared/skill-index.py` (≤ 45 líneas, caché por hash, `dev.json` `sesion.indice`) — informativo, para que la skill/comando correcto se dispare (ver `docs/observability.md`). |
| Degradación, no bloqueo | Las piezas opcionales (medición, constitución, Jira, Confluence) degradan con aviso; NUNCA bloquean el ciclo. |
| Memoria técnica | `docs/knowledge/` (siempre activa, sin opt-in): `adr/ADR-NNN-<slug>.md`, `gotchas/GOT-NNN-<slug>.md`, `lessons/LES-NNN-<agente>-<slug>.md`, con `README.md` como única puerta de entrada (índice). Lectura selectiva por área (`agent-kits/shared/knowledge-check.md`: evaluator/planner/implementer/qa/documenter); escritura con umbral anti-burocracia (`agent-kits/shared/knowledge-write.md`: ADR solo si cierra alternativa y afecta 2+ piezas, gotcha solo si costó ≥1 ciclo de depuración). **Journal de sesión** (`docs/knowledge/journal/`, memoria EPISÓDICA no curada, ADR-010): el hook `SessionEnd` escribe una entrada determinista por sesión con `agent-kits/shared/journal.py` (idempotente por `session_id`; `dev.json` `sesion.journal: false` la apaga) y `SessionStart` (`startup\|resume`) reinyecta la última (≤ 25 líneas); excluido de Confluence; lo que merezca doctrina se promueve a ADR/gotcha/lección. Desde `memory-retrieval` (F4-F6, ADR-013): `UserPromptSubmit` extrae en memoria, **sin modelo**, `decisiones`/`pendientes` del turno (citas, no instrucciones; secretos evidentes redactados) y en `.claude/session-prompts-<session_id>.log` (no versionado, `<private>` por turno; `sesion.captura: false` lo apaga) deja solo ese estado mínimo, el contador y la marca de actividad — **nunca el texto del turno** (auditoria-astra T-13); la entrada confirmada retira lo que integró (`captura_hasta`) y el resumen es determinista; resumen por IA **opt-in** sobre lo extraído (`sesion.resumen: true`, `claude -p --bare`, degrada siempre) — ADR-010 revisado: la salida de los hooks en `SessionEnd` sigue ignorándose, pero el hook **escribe**. `journal.py candidatas` propone como `propuesta` los patrones repetidos en ≥ 2 sesiones (paso 2-quater de `/retro`). **Doctrina del plugin** (`agent-kits/evaluator/assets/doctrina/`, `knowledge-find.py --doctrina`): las 9 lecciones de estimación viajan con el plugin; la memoria del consumidor nace vacía. **La retro es puerta de cierre** (`agent-kits/shared/retro-gate.py`, `/dev-cycle` Fase 6 paso 8). |

## Piezas: dónde está cada una

El runtime ya lista agentes, comandos y skills con su descripción. Aquí no se repiten; abre lo que necesites:

| Necesitas | Documento |
|---|---|
| Qué hace cada agente, comando y skill, y quién la usa | `docs/README.md` (una fila por pieza) |
| Quién decide y quién escribe cada artefacto | `docs/agents/ROLES.md` |
| Cómo se hablan las piezas: flags, exit codes, marcadores y puertas | `docs/agents/CONTRACTS.md` |
| El detalle de un agente | `docs/agents/<nombre>.md` |
| Crear una pieza en ESTE repo (árbol de decisión, frontmatter, documentación obligatoria, anti-patrones) | `skills/project-extensions/references/custom-agents-repo.md` |
| Los flujos y las puertas, dibujados | `docs/FLOWS.md` |

**Límites entre piezas que no se cruzan al cambiarlas:**

- `implementer` es el único que toca código del proyecto. `reviewer` revisa sin modificarlo. `architect` escribe solo `design.md` y el campo `design:`; `analyst` es la única entrada al descubrimiento (`ADR-011`).
- `documenter` propone conocimiento y nunca lo aprueba; `knowledge-curator` es el único que decide y escribe en `docs/knowledge/approved/` (`ADR-018`). `documenter` no toca `docs/roadmap/` ni `docs/security-scan/`, y Confluence nunca publica `docs/security-scan/`.
- La cadena nativa es el único motor de `/dev-cycle`: no delega la implementación en orquestadores externos. Los bucles se acotan a 3; al tercer rojo de qa entra `debug-root-cause`. La vía rápida conserva la revisión de dos lentes y qa.
- Cada método tiene una fuente única: la revisión (lentes A y B siempre; C seguridad y D rendimiento según `review-lens-select.py`) en `adversarial-review`; RED-GREEN-REFACTOR en `tdd`; el veredicto de qa en `qa-gate.py`; el cierre de aprendizaje en `/retro` con `retro-gate.py`.
- Los tests unitarios son una skill compartida, no un agente (`LES-013`), y sin herramienta de cobertura no se inventa un porcentaje. `changelog-sync` no abre la sección de versión: eso es de `release.py`.
- `/doctor`, `/work-resume`, la cartera (`/pm-backlog`, `/roadmap-status`) y `/spec-drift` no cambian código ni ledgers.

**Cadena de artefactos (carpeta única por iniciativa):** `docs/roadmap/<fecha>-<slug>/` con `spec.md → evaluation.md → [design.md] → improvement-plan.md + tasks.md (+ testing/ + retro.md)`, enlazados bidireccionalmente (regla 7 de CONVENTIONS). `tasks.md` es el **ledger canónico** (regla 8): quien lo escribe (el orquestador con brief, el implementer sin él) registra criterios y evidencia, y los scripts del plugin mueven los estados. Los otros registros son espejos. Cada artefacto lleva su **coste de generación medido** en el frontmatter (`generacion:`, script `usage-meter.py`; fechas = contexto, tokens = medida, horas = tokens × ratio calibrado).

> **Nombre real del comando.** Instalado como plugin, Claude Code antepone el espacio de nombres: `/custom-agents:dev-cycle` (la forma corta `/dev-cycle` solo funciona con el bundle copiado en `.claude/commands/`). Este documento usa la forma corta por brevedad; `/custom-agents:doctor` informa de cuál aplica. Los registros fechados (`docs/roadmap/`, `docs/knowledge/`, CHANGELOG) **no** se reescriben: quedan como se escribieron.

**Configs en `.claude/` del proyecto consumidor** (mapa completo: regla 9 de CONVENTIONS): `rates.json` (presupuesto), `jira.json`/`jira-state.json`, `confluence.json`/`confluence-state.json`, `dev.json` (tdd/worktree/subagentes/constitución/`revision.lenteSeguridad`/`revision.lenteRendimiento`/`tests.coberturaMinima`/`sesion.indice`/`sesion.journal`/`sesion.captura`/`sesion.resumen`/`sesion.memoria`/`modelos`), `usage-state.json` (marcadores del meter).

## Invariante de seguridad (no negociable)

`nemesis` hace pentest **activo** solo contra hosts **locales/privados** (`localhost`, `127.0.0.1`, `*.test`, redes privadas), impuesto por `agent-kits/nemesis/tools/lib-guardrail.sh`. Nunca puentees el guardrail ni apuntes a sistemas de terceros. La explotación activa (`sqlmap`) requiere opt-in explícito del usuario.

## Añadir un agente nuevo (resumen)

1. Nombre único kebab-case → `agents/<nombre>.md` con frontmatter (incl. `model` y `dependencies`).
2. Scripts propios → `agent-kits/<nombre>/`; reutilizables → `skills/`.
3. Doc en `docs/agents/<nombre>.md` + fila en `docs/README.md` (+ FLOWS si cambia un flujo).
4. `python scripts/lint_plugin.py` y suites en verde.

Detalle completo en `docs/CONVENTIONS.md`.
Al cambiar la disciplina de contexto o procedimientos PM, conserva criterios y
gates completos, actualiza `docs/TOKEN-EFFICIENCY.md` y su espejo EN, regenera
interop y ejecuta `test_source_snapshot.py`, `test_context_footprint.py` y las
pruebas de consola. Separa mediciones de tamaño y consumo observado.
