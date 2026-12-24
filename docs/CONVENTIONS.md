# Convención de organización — agentes custom

[English](en/CONVENTIONS.md) · **Español**

## Arquitectura modular e integraciones por proyecto

El núcleo funciona con `tasks.md` y `docs/` locales. Las integraciones se eligen por función en `.claude/integrations.json`; Jira y Confluence son adaptadores opcionales, y un proyecto puede añadir Redmine, una wiki u otro proveedor sin modificar el core. Declarar una integración no conecta cuentas ni autoriza efectos externos.

El catálogo `agent-kits/shared/modules.json` resuelve perfiles y dependencias. El export portable y la copia Claude con perfil filtran archivos; los plugins nativos siguen siendo bundles completos. No se personaliza una caché compartida para simular selección por proyecto.

El [manual completo](CUSTOMIZATION.md) detalla workflows, agentes, comandos, skills, herramientas, configuración, artefactos, gates, ejemplos Atlassian/Redmine y recuperación. Las secciones históricas de proveedor de este documento describen adaptadores opcionales, no requisitos del core. Esta actualización contiene cambios de contrato para la próxima versión mayor; [migración y límites](guides/operations.md).

Reglas para añadir agentes sin que se pisen entre sí, permitiendo que unos dependan de otros o de recursos compartidos. **Léela antes de crear o mover nada.**


Las descriptions de agentes, skills y comandos tienen un máximo recomendado de **600 caracteres** (`DESC_WARN_CHARS = 600`). Conservan propósito y disparadores literales; el detalle de alcance, método y exclusiones se mantiene en el cuerpo de la pieza o en sus referencias. `evals/check.py` valida que los literales sigan casando.


## 1. Principio

Tres tipos de artefacto, tres ubicaciones fijas. Lo **compartido** vive en carpetas comunes por nombre único; lo **privado** de un agente vive en su propio namespace. La documentación va **siempre** en `docs/`, nunca junto al código.

```
custom-agents/               (raíz; se despliega como .claude/ del proyecto)
├── agents/<agente>.md       # definición del agente (uno por fichero, plano)
├── skills/<skill>/          # skills COMPARTIDAS (reutilizables por varios agentes)
├── agent-kits/<agente>/     # toolkit PRIVADO de un agente (scripts, plantillas)
└── docs/                    # TODA la documentación
    ├── README.md            # índice maestro (actualízalo al añadir un agente)
    ├── CONVENTIONS.md       # este documento
    ├── INSTALL.md           # despliegue del bundle
    └── agents/<agente>*.md  # documentación por agente
```

## 2. Nomenclatura (evita colisiones)

- **Un agente = un nombre en kebab-case** (`nemesis`, `code-reviewer`, `db-migrator`). Ese nombre es la clave única en todo el repo.
- El fichero del agente es `agents/<nombre>.md` y su `name:` en el frontmatter **debe** coincidir con `<nombre>`.
- El toolkit privado de un agente va en `agent-kits/<nombre>/` — mismo nombre. Así nunca chocan dos toolkits.
- Las skills se nombran por **función**, no por agente (`cybersecurity`, no `nemesis-sast`), porque están pensadas para reutilizarse.
- La documentación de un agente vive en `docs/agents/<nombre>.md` (+ ficheros auxiliares con prefijo `<nombre>-`, p. ej. `nemesis-presentacion.md`).

## 3. Compartido vs. privado — cómo decidir

| ¿Lo usará más de un agente? | Dónde va |
|-----------------------------|----------|
| Sí (o está pensado para reutilizar) | `skills/<skill>/` — compartido |
| No, es específico de un agente | `agent-kits/<agente>/` — privado |

Regla práctica: si dudas, empieza en el kit privado. Promociónalo a `skills/` el día que un segundo agente lo necesite (y actualiza las dependencias de ambos).

**Excepción — `agent-kits/shared/` (fragmentos de prompt compartidos):** cuando un **trozo de texto del prompt** (no un script ni una skill invocable) debe ser idéntico en varios agentes —la tabla de parámetros de estimación, el paso de opt-in de Confluence—, vive en `agent-kits/shared/` con **una sola fuente de verdad**, y los agentes lo referencian con la misma resolución `find` que sus kits. No es el kit de un agente concreto; es la excepción documentada a "un kit por agente". Un agente que no lo encuentre (instalación parcial) usa el fallback de una línea de su propio prompt. Ver `agent-kits/shared/README.md`. La tabla de transiciones de estado **no** se duplica: su única fuente es la §7.

**Copias declaradas (código replicado entre piezas):** las piezas son standalone (una skill se puede instalar sola, sin `agent-kits/`), así que lo que comparten se **copia**; lo que no es opcional es declararlo. Todo bloque replicado va en `agent-kits/shared/copias.json` (canónico, copias y los centinelas `# --8<--` que lo delimitan), `tests/test_copias_declaradas.py` afirma que las copias son idénticas byte a byte tras normalizar `\r\n` -> `\n` y **`python scripts/lint_plugin.py` da error** si aparece un centinela `--8<--` o una constante `_*_FALLBACK` sin fila en el registro — misma clase de puerta mecánica que `python scripts/export-interop.py --check` para lo generado (`ADR-016`).

**Citas que envejecen (rutas, `/comandos` y la matriz de contratos):** una pieza que documenta a otra la cita por su ruta o por su nombre de comando, y esas citas se rompen solas cuando algo se renombra — es el hueco E3 de [`docs/agents/CONTRACTS.md`](agents/CONTRACTS.md). `scripts/lint_plugin.py` lo vigila con tres comprobaciones: (a) **toda ruta del repo citada entre acentos graves** en `agents/`, `commands/`, `skills/` y `docs/` existe —el **registro** queda fuera (`docs/roadmap/**`, el journal y `docs/examples/`: citan a propósito lo que había el día en que se escribieron)— y se resuelve tanto desde la raíz como **relativa al citante**; (b) **todo `/comando` citado** existe como `commands/<x>.md` (se acepta la forma con espacio de nombres `/custom-agents:<cmd>`); (c) **toda fila de arista de `docs/agents/CONTRACTS.md`** tiene la columna **Puerta** no vacía y, si nombra un script, ese script existe. Las tres **nacen como aviso, no como error**, y a propósito: corren en la CI y dentro de `python scripts/release.py`, donde un falso positivo bloquearía una publicación; **suben a error tras una release limpia**, y la release en la que suban se anota en el ledger de la iniciativa que lo haga. Sus tolerancias son listas explícitas y comentadas en el propio script (`RUTAS_DEL_CONSUMIDOR` para los artefactos que una pieza escribe en el proyecto que instala el plugin y por diseño no existen aquí —`docs/CONSTITUTION.md`, `docs/roadmap/dashboard.md`…—; `STEMS_PLACEHOLDER` para el comodín `x` de los ejemplos; `COMANDOS_TOLERADOS` para los nativos de Claude Code y los comodines de la doc; `RUTAS_RETIRADAS` para lo que un documento histórico cita **porque** ya no existe —el agente que retiró `ADR-011`, los ficheros que reemplazó `ADR-006`—), más dos reglas de lectura: el `/comando` se lee del PRINCIPIO del tramo, así que la forma canónica `/comando <argumento>` sí se comprueba (para las RUTAS, en cambio, un tramo entre acentos con `<…>`, `{{…}}` o `*` es una plantilla y no se comprueba, y una ruta que cuelga de una variable ya resuelta (`"$UTSKILL/scripts/coverage-gate.py"`) no es una ruta del repo).

**Model tiering (obligatorio, en dos capas):** todo agente declara `model` **y `effort`** en su frontmatter, proporcionales a la complejidad de su tarea. El linter (`scripts/lint_plugin.py`) exige ambos campos presentes y válidos (valores oficiales de sub-agents.md, verificados 2026-09-03: `model` ∈ `haiku|sonnet|opus|inherit`; `effort` ∈ `low|medium|high|xhigh|max`).

| Tier | `model` | `effort` | Agentes |
|---|---|---|---|
| Mecánico (convertir, formatear) | `haiku` | `medium` | *(ninguno hoy — `pdfy` se retiró, `ADR-011`)* |
| Desarrollo estándar (escribir, planificar, probar, documentar) | `sonnet` | `medium` | `analyst`, `planner`, `implementer`, `qa`, `documenter` |
| Razonamiento crítico (decidir, juzgar, auditar) | `opus` | `high` | `evaluator`, `architect`, `reviewer`, `nemesis` |

Capa 1 = frontmatter (lo que Claude Code aplica siempre, y lo ÚNICO que aplica en una invocación manual `@agente`). Capa 2 = override por proyecto en `.claude/dev.json` → `"modelos": {"<agente>": {"model": "…", "effort": "…"}}` (parcial, por agente; regla 9), que resuelve el script determinista `agent-kits/shared/model-tier.py <agente> [--json|--all]` (frontmatter + dev.json; valor inválido → aviso y se ignora; sin `dev.json` → frontmatter) y que los **orquestadores** (`/dev-cycle`, `/pm-cycle`, `adversarial-review`, `quick-implement`) consultan antes de despachar un agente por nombre para pasar `model` en el **parámetro por invocación del Agent tool** (prioridad 1 desde v2.1.251, por encima del frontmatter). **Honestidad:** el Agent tool no documenta un parámetro `effort`, así que el `effort` de `dev.json` es **informativo** (el orquestador lo anuncia; el efectivo es el del frontmatter). Decisión: `docs/knowledge/adr/ADR-009`.

**Skills cortas (progressive disclosure, obligatorio):** un `skills/<skill>/SKILL.md` se inyecta **completo** en el contexto cada vez que la skill se invoca, así que lleva solo el **mapa** — frontmatter, propósito, disparadores, el flujo de pasos (título + 1-3 líneas cada uno), guardrails/invariantes, «qué NO hace» y una **tabla de referencias** — y el detalle (plantillas largas, ejemplos, casuística, tablas de campos, catálogos, prompts de subagentes) vive en `skills/<skill>/references/<tema>.md`, enlazado desde el paso que lo usa con la instrucción explícita «lee X **solo** cuando llegues al paso Y». Umbrales: `SKILL.md` ≤ **200 líneas** (aviso del linter `SKILL_WARN_LINES`) y **250** como umbral duro (`tests/test_skill_size.py` falla). Al adelgazar una skill existente, **cero pérdida de contenido**: cada bloque movido reaparece literal en una referencia (`python3 tests/test_skill_size.py --diet-check <skill> <git-ref>` → `0 párrafos perdidos`) y los nombres de paso que citan otras piezas (`Paso 7`, `Paso 9`…) conservan su numeración. Decisión: `docs/knowledge/adr/ADR-008`.

## 4. Dependencias — se declaran en el frontmatter del agente

Cada agente declara de qué depende en su propio `agents/<nombre>.md`. Fuente de verdad única, junto al agente.

```yaml
---
name: nemesis
description: ...
tools: Read, Grep, Glob, Bash, Write, Edit, WebFetch, Agent
dependencies:
  skills:            # skills de skills/ que necesita
    - cybersecurity
  kits:              # toolkits privados de agent-kits/ que usa
    - agent-kits/nemesis
  agents: []         # otros agentes de los que depende (por nombre)
---
```

Notas:

- Las claves `name`, `description`, `tools` (y `model`) son las que interpreta Claude Code. `dependencies` es **informativo**: Claude Code ignora claves extra, y nos sirve a nosotros (y a scripts) para ver el grafo de un vistazo.
- **Campos nativos `skills:` y `hooks:`** (doc oficial de sub-agents, verificada 2026-09-02). `skills:` es la lista de skills que Claude Code **precarga** en el contexto del agente al arrancar (inyecta el contenido completo); `dependencies.skills` sigue siendo la fuente del grafo y debe ser **superconjunto** de `skills:` (el linter lo exige: una skill precargada que no esté declarada como dependencia es error). **Regla token-diet:** `skills:` solo para skills que el agente necesite en **TODAS** sus ejecuciones; las **opt-in** (Jira, Confluence…) se cargan bajo demanda con la herramienta Skill — precargar `jira-sync` + `confluence-publish` costaría ≈15k tokens por arranque para funciones que quizá estén apagadas. El linter avisa si la precarga declarada supera 16 KB. `hooks:` registra hooks **con alcance solo de una copia local Claude de ese agente** (misma forma que `settings.json`: evento → `[{matcher, hooks: [{type: command, command}]}]`). Claude ignora ese campo en agentes cargados desde plugins. Las guardias distribuidas usan el dispatcher global por IDs propios exactos del mapa generado (regla 8 y ADR-023); la declaración no acredita ejecución ni procedencia del prompt. Las copias locales resuelven su wrapper con el fallback `find` empaquetado.
- Un agente **puede** depender de otro (campo `agents`). Referéncialo por su nombre; el otro agente debe existir en `agents/`. Evita ciclos (A→B→A).
- Un kit privado (`agent-kits/<x>/`) es de su agente; si otro agente lo necesita, es señal de que ese código debería ser una skill compartida (ver §3).

## 5. Rutas dentro del código

- Los scripts de un kit se localizan entre sí con **rutas relativas** (`dirname "$BASH_SOURCE"`), nunca con rutas absolutas del repo. Así renombrar/mover el kit no rompe nada interno.
- **Cuando el agente (`.md`) invoca su toolkit o plantillas, NO uses rutas fijas** tipo `.claude/agent-kits/...`: solo funcionan a nivel proyecto y se rompen a nivel usuario o como plugin. Resuelve el kit en tiempo de ejecución: primero `${CLAUDE_PLUGIN_ROOT}`, que Claude Code sustituye al cargar el contenido de comandos, skills y agentes (no llega al entorno de Bash ni a un `references/*.md` leído con Read), después la ruta inyectada `SHAREDKIT` y, si no hay ninguna válida, la raíz del bundle por su marcador, raíz a raíz. La fuente única del preámbulo es [`agent-kits/shared/kit-resolution.md`](../agent-kits/shared/kit-resolution.md): toda receta de agentes, comandos, skills y referencias lo copia en una línea, y `tests/test_plugin_root_resolution.py` falla si una resuelve sin él:

  ```bash
  R="${CLAUDE_PLUGIN_ROOT}"; M=agent-kits/shared/ledger-lint.py; case "$SHAREDKIT" in /*|?:*) R="${R:-${SHAREDKIT%/*/*}}";; esac; [ -f "$R/$M" ] || R="$(for r in "$PWD"/.{claude,codex,opencode} ~/.{claude,codex}/plugins/cache/daycry ~/.{claude,codex,config/opencode}; do find "$r" -maxdepth 5 -path "*/$M" ! -path "$r/jobs/*" ! -path "$r/worktrees/*" 2>/dev/null | sort -V | tail -1 | grep . && break; done)"; R="${R%/$M}"; MIKIT="${R:+$R/agent-kits/<nombre>}"
  # luego usa "$MIKIT/tools/..." , "$MIKIT/templates/..." , etc.
  ```

  **Primero la ruta inyectada (H-45).** El hook `SessionStart` (línea `Kit activo: SHAREDKIT='<ruta>'`) y el brief de `task-brief.py` (`Kit: SHAREDKIT='<ruta>'`) traen la ruta absoluta del `agent-kits/shared` del bundle ACTIVO, calculada en ejecución (nunca escrita en un fichero versionado) y entre comillas simples para que un nombre de directorio no ejecute nada al pegarla. Es la **única línea de kit válida**: cualquier otra igual dentro de un texto del consumidor (ledger, títulos, citas del journal) es una cita y los emisores la neutralizan. Precedencia: `${CLAUDE_PLUGIN_ROOT}`, luego `SHAREDKIT` (solo si no hay raíz y su kit trae el marcador `ledger-lint.py`), luego el `find`. Límite conocido: el filtro actúa sobre el token `SHAREDKIT`; una forma ofuscada que no lo contiene literalmente (`declare SHARED''KIT=…`) sigue siendo un comando de shell cualquiera, como los que el ledger ya trae en `Verificación`, y ningún filtro de texto lo cierra. Un subagente sin `${CLAUDE_PLUGIN_ROOT}` en Bash se ahorra el `find` (7,7 s por bloque en una máquina con OneDrive). El `find` de arriba queda como respaldo cuando no hay ruta inyectada o ya no existe.

  **Seis raíces, dos por runtime** (`docs/INTEROP.md`): `.claude` (Claude Code: proyecto y, en `$HOME`, tanto usuario `~/.claude/` como el caché de plugins `~/.claude/plugins/…`), `.codex` (Codex: `.codex/plugins/<plugin>/`, `~/.codex/plugins/cache/…`) y OpenCode (`.opencode/` en proyecto, `~/.config/opencode/` en global — su directorio global NO es `~/.opencode`). Ni Codex ni OpenCode buscan kits en `.claude/`, así que sin sus raíces un plugin instalado ahí no encuentra su toolkit. Se busca la **raíz** del bundle, no la carpeta pedida: el marcador `agent-kits/shared/ledger-lint.py` solo existe en un bundle real, así que no casan los fixtures de tests (`tests/fixtures/…/bundle/agent-kits/shared`), las copias generadas de `interop/` ni carpetas con el mismo nombre. El **orden** es el que manda: el bucle recorre las raíces de una en una —las tres de proyecto, después las cachés del marketplace de este plugin (`~/.claude/plugins/cache/daycry`, `~/.codex/plugins/cache/daycry`) y por último las de usuario— y se detiene en la primera con resultado (`grep . && break`). Cada raíz se acota a la disposición real de una instalación: con `-maxdepth 5` el marcador está en `custom-agents/<versión>/…` dentro de una caché, en `plugins/<plugin>/…` en `.codex` y directamente en `.claude`, `.opencode` y `~/.config/opencode`. Quedan fuera, por profundidad o por no estar bajo la raíz, el clon del marketplace, las copias `synced/` y `.staging/`, `plugin-install-*`, `temp_git_*` y otros marketplaces; `! -path "$r/jobs/*"` y `! -path "$r/worktrees/*"` descartan los temporales y los worktrees de Claude Code **bajo** cada raíz (no el proyecto aunque viva bajo `jobs/`; limitación conocida: unos corchetes en la ruta del proyecto o del HOME se leen como clase de caracteres y esas dos exclusiones dejan de casar). Dentro de una caché solo varía la versión, así que `sort -V | tail -1` elige la más alta. Nunca `head -1` a secas: devuelve la primera coincidencia del disco (en Windows, la versión más antigua). Sin resultado, `R` queda vacío y `X="${R:+$R/<ruta>}"` también, para que las comprobaciones de «vacío» de cada pieza sigan avisando. Las piezas que se usan al desarrollar el propio plugin (`quick-implement`, `adversarial-review`, `tdd`, `unit-tests`, `api-contract`, `code-health`, `dependency-upgrade` y `/dev-cycle`) prueban antes `[ -f "$PWD/$M" ] && R="$PWD"`. Las llaves son de bash/zsh, la shell de las recetas (no de `sh`); la receta PowerShell de `/dev-cycle` aplica el mismo criterio. `tests/test_plugin_root_resolution.py` lo ejecuta en bash y PowerShell sobre una instalación realista de los tres runtimes y lo vigila en todas las piezas; la configuración del proyecto (`rates.json`, `confluence.json`) no lleva `${CLAUDE_PLUGIN_ROOT}`. `scripts/export-interop.py` reordena las raíces en los agentes y comandos generados para Codex y OpenCode, para que cada runtime pruebe primero las suyas (las skills viajan sin traducir y conservan el orden de Claude Code), y `scripts/export-skills.py` las cambia por `${PORTABLE_ROOT:-.}` en el paquete portable; si añades un runtime, la raíz se añade **en todas** las piezas y en esas dos tablas.
- Skills compartidas: invócalas con la herramienta Skill (por nombre). Si necesitas leer un fichero suyo, resuélvelo igual: la misma raíz `R` y `"$R/skills/<skill>/..."`.

## 6. Checklist para añadir un agente nuevo

1. Elige un nombre único en kebab-case.
2. Crea `agents/<nombre>.md` con frontmatter (incluido el bloque `dependencies`).
3. Si necesita scripts propios → `agent-kits/<nombre>/`. Si es reutilizable → `skills/<skill>/`.
4. Escribe la doc en `docs/agents/<nombre>.md`.
5. Añade la fila correspondiente en `docs/README.md` (agentes y, si aplica, skills).
6. **Actualiza los diagramas de `docs/FLOWS.md`** si el agente/comando/skill cambia algún flujo.
7. Verifica que no haya rutas absolutas rotas ni nombres duplicados.

## 7. Cadena de artefactos: spec → evaluación → plan (carpeta única por iniciativa)

Los agentes `evaluator` y `planner` producen sus artefactos en **una sola carpeta por iniciativa**: `docs/roadmap/<fecha>-<slug>/`. Todo lo de una iniciativa vive junto.

```
docs/roadmap/<fecha>-<slug>/
├── spec.md              # QUÉ se quiere (especificación)
├── evaluation.md        # CUÁNTO cuesta / si conviene
├── design.md            # (opcional) CON QUÉ ARQUITECTURA — 2-3 opciones, la elegida validada (agente architect)
├── improvement-plan.md  # CÓMO se ejecuta
├── tasks.md             # checklist de tareas del plan
└── testing/             # (opcional) salida del agente qa
```

Una evaluación **no-go** deja solo `spec.md` + `evaluation.md` (sin ficheros de plan). Índice único: `docs/roadmap/README.md`.

Estados por artefacto (vocabularios distintos, a propósito):

- **spec:** `borrador` · `aprobada` · `implementada` · `obsoleta`.
- **evaluación / plan:** `borrador` · `en-progreso` · `en-revision` · `completado` · `cancelado`.
- **design (opcional):** `borrador` (opciones abiertas) · `aprobado` (opción validada por el usuario) · `obsoleto` (re-diseño o cancelación).

**Transiciones a lo largo del ciclo (no dejar en `borrador`).** Todo artefacto nace en `borrador`,
pero cada fase que se supera **debe** moverlo al estado que toca (lo garantiza `/dev-cycle`, y los
agentes al ejecutarse sueltos):

- Tras **evaluar**: evaluación → `en-revision`. En la puerta **go**: spec → `aprobada`, evaluación → `completado`. En **no-go**: evaluación → `cancelado` (spec → `obsoleta` si se descarta). La puerta las aplica con `roadmap-sync.py gate <carpeta> --decision go|no-go [--descartar]`, que deja también la fila del índice al día.
- Al **crear el plan**: plan/tasks → `borrador`. Con el OK del plan, el orquestador mueve el plan a `en-progreso`.
- Por **tarea**, el despacho o `usage-meter.py start` registra `en-progreso`; `close` o la apertura de revisión registra `en-revision`. `ledger-write.py verdict` reabre las tareas con Critical/Important o las cierra como `completado` con todos sus criterios marcados. El writer recalcula la fase y el resumen al cambiar estados. La revisión se registra estructurada con `ledger-write.py record` (lentes A-D, hallazgos y la selección de `review-lens-select` en JSON; la tabla y los totales se generan de él). La decisión por tarea (`limpia`, `con-hallazgos` o `indeterminada`) sale de un lector único que comparten el writer, `ledger-lint`, `task-brief.py` y `jira-flow.py`, nunca de la prosa de la cabecera. Una traza histórica incompleta deja la tarea `indeterminada`: conserva su estado, no admite aprobaciones nuevas y la despeja una revisión posterior completa (auditoria-astra T-14).
- Las filas legibles de revisión determinan los gaps pendientes. Si la cabecera declara más Critical e Important en total que las filas legibles de esos grados, `ledger-lint.py` avisa con la línea. El aviso se omite cuando revisiones posteriores aportan veredicto o filas legibles para todas las tareas afectadas.
- **El estado de la iniciativa lo deriva y lo escribe el plugin** (`agent-kits/shared/roadmap-sync.py`, plugin-audit-2 T-42), no el orquestador en prosa: alguna tarea empezada → `tasks.md` `en-progreso`; tareas todas `completado`/`cancelado` → `tasks.md` `completado` con `roadmap-sync.py <carpeta> --cerrar` (paso 3 de la Fase 6, tras qa verde y antes del merge/PR; el veredicto de la Fase 3 no cierra el ledger: sin `--cerrar` sale el aviso `cierre-pendiente`) o, si se olvidó, con la retro ya hecha (`retro-gate.py --sync` lo cierra: la retro solo existe tras qa verde; `--check` lo cuenta como desfase `cierre-olvidado`, y un ledger sin campo `estado` como desfase `sin-estado`); con la puerta de retro abierta (`retro.md` + fila en `CALIBRATION.md`) → plan `completado` y spec `implementada`; la evaluación la mueve SOLO la puerta go/no-go (`gate`), nunca el estado de la spec; y la fila de la iniciativa en `docs/roadmap/README.md`, de la que la herramienta es **dueña única** (evaluator, planner y analyst no la editan): la fila que enlaza a su carpeta en la columna Artefactos (o, en el índice de versiones anteriores `| Fecha | Slug | Estado | … | Spec | Evaluación | Plan |`, en sus columnas de enlaces), con la marca `· estado: <etiqueta>` en la celda «Iniciativa» —o en la columna `Estado` si la tabla la tiene— y enlaces a los artefactos existentes. **La marca es la fuente** del estado en el índice: el texto del autor en esa celda es libre y la herramienta no lo reescribe (solo el valor de la marca). Solo sustituye el token de estado de cada artefacto (frontmatter y celda `| Estado |`; el resto de la celda se conserva). En un índice con la columna `Estado` descriptiva («spec `implementada` · plan `completado` (38/38 tareas…)») la celda que concuerda con lo derivado no es desfase; si discrepa, solo suben los tokens de los pares «artefacto `estado`» (o `artefacto: estado`) que van por detrás, dentro del vocabulario de ese artefacto, y la etiqueta o el token suelto inicial se sustituye por la etiqueta (o se antepone si no hay ninguno): nunca se borra texto, nunca se rebaja (salvo la iniciativa retomada con una tarea abierta en el ledger: entonces el `ledger` `completado` de la celda baja y un token terminal —`cancelado`, `obsoleta`— pasa a lo derivado), la prosa no se toca, las mayúsculas no son discrepancia y la alineación de la tabla se conserva. Un ledger sin tareas `### T-XX` (checklist heredada), o mixto con casillas `C-NN` abiertas, es el aviso `no-derivable`, y uno > 256 KiB sin cerrar o ilegible, `no-verificable`: de esa iniciativa no se escribe ni se propone nada, fila del índice incluida, aunque su retro hecha sigue contando (T-43). Nunca rebaja un estado —lo que va por delante sale como aviso `adelantado`; un ledger `completado` sin retro, como aviso `retro-pendiente` (no es un desfase)— salvo un ledger `completado` con una tarea **reabierta** (qa en rojo) o una **tarea nueva** en `borrador`, que vuelve a `en-progreso` con esa tarea como evidencia (hay trabajo abierto: es lo correcto). Lo disparan `ledger-write.py verdict` (fila del índice), `--cerrar` (Fase 6), `retro-gate.py <carpeta> --sync` (paso 8 de la Fase 6 y `/retro`) y la puerta go/no-go de `/pm-cycle` y de `/dev-cycle`; el bloque de `SessionStart` solo **avisa** del desfase (`Roadmap desfasado: …`), sin escribir. `roadmap-sync.py docs/roadmap --check` sale 1 con la lista de desfases. En la fila del índice, el tiempo y el coste van en la columna que los nombra y se rellenan cuando aparece la estimación, solo si la fila la escribió el plugin (su identidad es `<slug> — <título de un artefacto>`, o el slug en el formato con `Slug`) y la celda sigue vacía o con «—», «-», «No estimado» o «No medido»; cualquier otro texto se respeta, y un rango o un cálculo se queda en «—».
- En la **Fase 6 de `/dev-cycle`**, el ledger llega a `completado` con `--cerrar` tras revisión sin gaps y QA verde, y el plan con la puerta de retro. La spec pasa a `implementada` sólo con `retro-gate.py` en exit 0; mientras falte la retro, conserva `aprobada` y el cierre pendiente visible. QA entrega veredicto y evidencia, también cuando se invoca suelto; no declara el cierre de la iniciativa.
- **Cancelación** en cualquier punto: plan/evaluación → `cancelado` (spec → `obsoleta` si aplica).

Reglas de enlazado (**bidireccional**, y como todo está en la misma carpeta, los enlaces son **nombres simples**):

- La `spec` lleva en su frontmatter `evaluacion: evaluation.md` y `plan: improvement-plan.md` (o `pendiente`), más callouts al inicio. Si hubo diseño, también `design: design.md`; el `design.md` lleva `spec:`, `evaluacion:`, `plan:` (lo rellena `planner` al crear el plan) y `adr:`; el `improvement-plan.md` añade la fila **Diseño**.
- La `evaluation.md` lleva filas **Spec** (`spec.md`) y **Plan** (`improvement-plan.md`); el `improvement-plan.md` lleva filas **Spec** (`spec.md`) y **Evaluación** (`evaluation.md`).
- Al **crear la evaluación**: rellena su fila **Spec** y **actualiza la spec** (`evaluacion:` + callout) para que apunte a la evaluación.
- Al **crear el plan**: rellena sus filas **Spec/Evaluación** y **actualiza hacia atrás** el `plan:` de la spec y la fila **Plan** de la evaluación.

**Coste de generación (bloque `generacion:`).** Cada artefacto de la cadena lleva en su
frontmatter un bloque `generacion:` con lo que costó **producirlo**, medido por
`agent-kits/shared/usage-meter.py` (`start` al abrirlo, `close` al cerrarlo): fechas de
inicio/fin (solo **contexto**, nunca fuente de horas), `tokens_reales` (la **medida**, leída de la
transcripción de la sesión), `eur`, `horas_ia` (**derivadas**: tokens facturables ÷ ratio
calibrado — mediana de `CALIBRATION.md` > default de `estimation-defaults.md`) y `fuente:
medido|estimado`. Reglas: el meter **nunca bloquea** (si no puede leer la transcripción, degrada
a `estimado` con aviso); re-cerrar **sustituye** el bloque (no acumula); cada agente **cierra su
marcador antes del handoff** (ventanas solapadas reparten mal el coste); los artefactos legacy
sin bloque son válidos. Las duraciones presentadas a personas van en formato humano `XhYm`
(`usage-meter.py fmt`: `32m` · `1h 32m` · `18h`). `/roadmap-status --metrics` agrega estos bloques como
**coste de proceso** (separado del de implementación) y `/retro` calibra con ellos el ratio.

Cuando `close` persiste una medición real, copia también `fuente_id`, `ventana_id` y
`revision_medicion` al bloque. La fuente es un hash de la ruta de transcripciones; la ventana
se crea en `start` y cada cierre medido incrementa la revisión. Son metadatos locales de
procedencia, sin autenticación ni garantía de transcripciones completas. El dashboard usa la
última revisión **completa** por fuente/ventana: no suma cierres acumulados ni mezcla máximos
de tokens, horas y euros. Ventanas o fuentes distintas se suman aunque sus cifras coincidan.
Dos copias contradictorias de la última revisión, o una identidad incompleta, producen datos
parciales visibles y esa ventana queda fuera del total. Los bloques legacy conservan la
deduplicación de copias exactas; no se les inventa una identidad. En `estimado` o si falla la
persistencia, no inventes estos campos ni una calibración. Las plantillas omiten los campos
opcionales: añádelos solo cuando el JSON del medidor los incluya.

Conserva también `medicion_persistida` cuando aparezca: es un booleano, no una cadena.
Un cierre medido cuya escritura falla devuelve `false` y sus avisos, sin identidades nuevas.
Sus tokens siguen describiendo la lectura, pero el dashboard excluye ese snapshot del total
y lo señala como parcial. Un `true` requiere los tres campos de identidad válidos. Los
bloques antiguos que no contienen este indicador mantienen su compatibilidad; el indicador
no autentica al productor ni explica por qué Windows u otro sistema rechazó la escritura.

El medidor escribe cada snapshot en un temporal exclusivo por proceso y operación. En
Windows reintenta solo el reemplazo para los códigos 5, 32 y 33: hasta cuatro intentos,
con esperas de 20, 40 y 80 ms (140 ms de espera programada total; no un límite de tiempo
de las llamadas al sistema). Otros errores y otras plataformas no se reintentan. Al
agotarse, conserva el aviso y `medicion_persistida: false`, y retira solo su temporal.
Esto evita colisiones entre temporales; no fusiona cambios concurrentes ni convierte el
archivo de marcadores en una transacción de varios escritores. El caller conserva la
coordinación de sus marcadores y la regla de ventanas sin solape.

## 8. Progreso de un plan: `tasks.md` es el ledger canónico

El avance de un plan se registra en **un único sitio**: `docs/roadmap/<fecha>-<slug>/tasks.md`
(checkbox + estado por tarea T-XX + tabla de resumen). Es la **fuente única de verdad**.

- **Cualquier implementador** debe actualizar `tasks.md` al completar cada tarea: el agente `implementer`, el chat principal, o un **orquestador externo** (cualquier motor SDD de terceros).
- Si una herramienta lleva su propio registro (todo-list interna, el fichero de progreso de un orquestador externo, etc.), ese registro es **espejo**, no fuente: `tasks.md` manda. Ante discrepancia, gana `tasks.md`.
- El orquestador `/dev-cycle` y el agente `implementer` aplican esta regla de serie. Para que la respeten orquestadores externos, `/dev-cycle` ofrece añadir esta regla al `CLAUDE.md` del proyecto consumidor.
- **El plugin registra las transiciones de estado.** El orquestador llama a los scripts de la regla 7 al despachar y revisar. El ledger tiene un solo escritor: con brief, el orquestador registra los criterios y la evidencia que devuelve el implementer; sin brief, los registra el implementer.
- El cierre del ciclo (documentación con `documenter`) se hace **una vez** tras implementar y con `qa` en verde, no tarea a tarea.
- **Validación mecánica:** `agent-kits/shared/ledger-lint.py` comprueba el ledger con exit code (vocabulario de estados, `completado` ⟹ criterios marcados, resumen cuadrado, IDs únicos). Lo corren `implementer` (DoD), `qa` (P1) y `/dev-cycle` en sus puertas; además un hook PostToolUse (`hooks/ledger-lint-warn.sh`) lo ejecuta en **modo aviso** en cada edición de un `tasks.md`. El «verde» de qa también es mecánico: `agent-kits/qa/qa-gate.py` sobre `results.json`. **Campo `- **Changelog**: <una o dos frases>` (OPCIONAL, por tarea):** el resumen del cambio «para quien USA el proyecto» que la skill `changelog-sync` copia **tal cual** al CHANGELOG; lo escribe quien CIERRA la tarea (`implementer` P3), porque un script no puede adivinarlo — medido sobre los 13 ledgers cerrados de este repo (63 tareas)<!--m:base_ledgers=13,base_tareas=63-->, la primera frase de la `Descripción` tenía mediana 447 y máximo 1.944 caracteres (la foto del 2026-09-04, medida con el script de `a7a11b0`, que un clon superficial de CI no tiene)<!--m@2026-09-04:a7a11b0_frase_mediana=447,a7a11b0_frase_max=1944-->, inusable como nota de release. Sin el campo, el bullet **degrada al título** de la tarea más un puntero al ledger; nunca se trunca una frase con `…`. `ledger-lint` lo trata SIEMPRE como aviso y solo en **adopción parcial** (una tarea del ledger lo trae y otra no), con el campo vacío, o con un placeholder `{{…}}` de plantilla sin sustituir: es opcional por diseño y los ledgers previos validan idéntico. El empuje para escribirlo lo da `changelog-sync.py --check`, que nombra las tareas sin campo de las iniciativas **realmente pendientes** más una línea con el total, sin cambiar su exit code; el detalle por camino, sobre todo ledger cerrado, en `--check --json` → `degradacion.caminos`, y el motivo por el que falta en `degradacion.sin_campo_por_motivo` (`ausente` · `vacio` · `placeholder`: los tres cuentan como deuda, porque el bullet degrada igual) (`ADR-012`). **El criterio del campo es UNO**: `CHANGELOG_FIELD_PATTERN` vive en `ledger-lint.py` y la skill guarda una copia LITERAL (su paquete portable viaja sin el kit), con test que compara las dos cadenas byte a byte — y lo mismo con los criterios de BLOQUE (`VALLA_PATTERN`, `CAMPO_LEDGER_PATTERN`, `CONTINUACION_PATTERN`) y con el de placeholder (`PLACEHOLDER_PATTERN`), porque el patrón del campo no basta: el desacuerdo real lo producía el RECORRIDO del bloque (un campo indentado bajo `- **Verificación**:` se lo comía la sub-lista del linter y el generador lo publicaba), así que el test enfrenta los dos PARSERS sobre bloques de ledger completos y no dos regex sobre una línea — antes cada uno reconocía campos distintos y un `-  **Changelog**: …` con dos espacios pasaba el linter y el generador lo descartaba en silencio. Y el patrón usa `[^\S\n]*`, no `\s*`: con `re.M`, `\s*` se come el salto de línea y un campo VACÍO captura la línea siguiente entera (se publicaba `- **Estado**: completado` como resumen de la tarea). **Campo `- **Cerrada**: AAAA-MM-DD` (OPCIONAL, por tarea):** la fecha en que se marcó `completado`, con el mismo patrón que `Changelog`; el writer la registra al completar por veredicto limpio o reconciliación y la lee el burndown de la página Plan del panel a través de `agent-kits/shared/ledger-view.py`. `ledger-lint` valida solo su formato (fecha real, no vacía) y que no sea anterior a `creado:` del frontmatter o a la fila `| **Fecha** |`, con `fichero:línea`; un ledger que no la usa valida idéntico y la plantilla del planner solo la documenta. **Campo `- **Bloqueada**: <fecha AAAA-MM-DD> · <motivo> · <quién la desbloquea>` (OPCIONAL, por tarea):** por qué no avanza una tarea abierta. No es un estado: el vocabulario y las puertas no cambian. La escribe quien se encuentra el bloqueo y la borra quien lo resuelve; la muestran la página Plan, la consola y la línea de progreso, y una tarea `completado` o `cancelado` que la conserve no sale bloqueada. Mal escrita da un aviso con la forma correcta. **Las cifras de la escalera no se escriben a mano**: las mide `changelog-sync.py --medicion` y `tests/test_cifras_medidas.py` compara con ella cada cifra marcada de la doc (aquí, en el espejo EN, en `SKILL.md`, en `ADR-012`, en el índice de knowledge y en el ledger), así que una cifra que deja de reproducir pone la suite en rojo en vez de sobrevivir en la prosa.
- **Historia cerrada fuera del ledger:** la historia cerrada (revisiones superadas, `Verificación` con narrativa de más de 2.000 caracteres) se archiva con `agent-kits/shared/ledger-archive.py <carpeta> --apply` en `<carpeta>/execution-history.md`, que conserva los bytes de cada bloque con su SHA-256; el ledger deja un puntero por bloque. Con `--fases-cerradas`, una fase con todas sus tareas `completado`/`cancelado` (con `Cerrada`), sin gaps pendientes y cuya última revisión por tarea no acabó en gaps (el criterio de `ledger-lint`) archiva también sus revisiones finales; el puntero de cada una lleva el veredicto final de sus tareas, sacado de esa última revisión y no del campo Estado (`· veredicto final: T-NN aprobado (intento N)`); solo cuenta si su SHA-256 está en el `execution-history.md` de la carpeta, y lo leen `jira-flow.py aprobado` y `ledger-write.py review` (la numeración sigue, y el tope de tres rondas con hallazgos por tarea cuenta también las revisiones archivadas); `ledger-lint`, `task-brief.py`, `reconcile` y `roadmap-sync.py` no rebajan ni avisan de esas tareas. Una revisión que quedó sin veredicto se archiva con las demás si cada una de sus tareas tiene después una con veredicto. Una fase con alguna tarea abierta no se toca. El recibo lista los hallazgos menores pendientes y la deuda aceptada que salen del ledger. Lo ejecuta el orquestador, con el OK del usuario al cerrar la fase, cuando `ledger-lint` avisa del tamaño (60.000 bytes por defecto, freno de tokens; `--umbral-bytes N`). Por encima del umbral, `task-brief.py <carpeta> --fase <N>` entrega a la Lente A la cabecera, la sección `## Fase N` y las secciones `## Revisión … intento K: Fase N` de esa fase, con el rango `tasks.md:A-B` de cada bloque. Si el ledger cabe en el umbral, la salida incluye el ledger entero y su rango.
- **Codificación en consolas que no son UTF-8 — las dos direcciones:** todo script del plugin que **escriba símbolos** (caracteres no ASCII en su fuente) **o lea de `sys.stdin`** **reconfigura `sys.stdin`/`sys.stdout`/`sys.stderr` a UTF-8 con `errors="replace"` al arrancar**, a nivel de módulo y antes de leer o imprimir nada. Los dos motivos son **independientes**: el que escribe se ve en el fuente, pero el que **lee** depende del **payload**, así que un `.py` 100 % ASCII entra igual — así se coló `pick_asset.py`, la 28.ª pieza, con su `json.load(sys.stdin)` invisible para linter y suite. Sin eso revienta en cuanto la codificación no es UTF-8: `UnicodeEncodeError` al imprimir un símbolo, `UnicodeDecodeError` al leer un payload con un emoji. Pasa sobre todo con un **pipe** en Windows, donde Python cae al ANSI codepage del locale (`cp1252`). Así lanza `release.py` los checks, y así reventó `lint_plugin.py` el 2026-09-03 (`GOT-005`). Y así le llega el JSON del hook al guardrail del implementer, que sin `stdin` reconfigurado dejaba de denegar en silencio. Y la mitad simétrica: **quien captura a un hijo lo decodifica con `encoding="utf-8", errors="replace"`**, porque los scripts del plugin escriben UTF-8 siempre; con `text=True` a secas el PADRE revienta donde antes daba su veredicto. El snippet de 4 líneas se **replica LITERAL** en cada script en vez de vivir en un módulo compartido. El motivo es el contrato **standalone**: el paquete portable de `export-skills.py` los copia sueltos y los agentes los invocan con `python3 <ruta>`, sin `PYTHONPATH`. Un `import` común sería justo la dependencia que ese paquete no puede satisfacer. `errors="replace"` es la red de seguridad, no el modo normal: al reconfigurar a UTF-8 los símbolos salen íntegros (medido), por eso **no** hay modo ASCII. Las dos mitades las vigila `scripts/lint_plugin.py` (aviso, con comprobación **estructural** por `ast`: la marca dentro de `main()` o citada en un docstring no cuenta, y una mención a `sys.stdin` en un comentario tampoco es una lectura) y las prueba `tests/test_console_encoding.py`, que ejecuta cada script bajo `PYTHONIOENCODING=cp1252` y `ascii`. Los dos comparten **el mismo texto** del criterio: `es_pieza` · `snippet_al_arrancar` · `lee_stdin` · `exige_snippet` · `subprocess_sin_encoding`, replicado literal y comparado byte a byte por la propia suite. Su única diferencia es de dónde sacan la lista de ficheros, y es deliberada. El **linter mira el disco**, porque tiene que funcionar sobre un plugin desempaquetado, sin git; el **test mira `git ls-files`** y solo juzga lo versionado — y por eso la comparación de sus veredictos se hace **solo sobre lo versionado**: un `.py` sin `git add` en el árbol de trabajo no es una divergencia de criterio. En los `.sh` (`hooks/`, `statusline/`) no hay fichero donde pegar el snippet, así que el `python3 -c` en línea que lea `stdin` o imprima símbolos lleva delante `PYTHONIOENCODING=utf-8:replace`; eso lo vigila **solo la suite**, no el linter, para no opinar sobre los hooks de un plugin consumidor. **La regla escrita aquí es exactamente la que vigila el guardarraíl**: si algún día se amplía a «todo script», hay que ampliar antes el criterio, no la frase. Quien no pueda ejecutar un check **no lo presenta como veredicto**: `release.py` distingue `FALLA` de `ERROR al ejecutar` (traceback en stderr, o exit ∉ {0,1}) y lo segundo bloquea.
- **Dos clases de hooks.** (a) **Informativos**: capturan o aportan contexto y siempre salen con exit 0. (b) **De guardia**: evaluación previa por identidad nativa propia de `implementer`/`architect`, con mapa generado y política central en `agent-kits/shared/guardrail-check.py`. El dispatcher registrado globalmente selecciona solo esos IDs; no infiere el rol desde el input ni restringe al chat principal o a otros agentes. Copias locales Claude pueden usar wrappers en frontmatter; agentes de plugin ignoran ese campo. Las guardias necesitan hooks cargados, metadata compatible, Node/Python y herramientas soportadas; input desconocido o error degrada con diagnóstico, y `dev.json` permite opt-out. No son un sandbox universal para shell/MCP. ADR-023 propone sustituir la ubicación exclusiva de ADR-007, con validación nativa final pendiente en el ledger. El alcance del diff completo lo comprueba `scope-check.py` antes de la revisión y en el DoD.
- **Visibilidad en vivo (hooks informativos):** el plugin registra hooks en `PostToolUse` (aviso de lint + **línea de progreso** `progress-report.py line` al editar un `tasks.md`), `SubagentStop` (estado de las iniciativas `en-progreso` al terminar un subagente) y `SessionStart` (`startup|resume|clear|compact`: **índice de piezas** con `agent-kits/shared/skill-index.py` —una línea por comando/skill/agente desde los frontmatters, ≤ 45 líneas / ≤ 3.500 caracteres, caché por hash en `.claude/.skill-index.cache`— más el contexto de retoma con `progress-report.py session` y, solo en `startup|resume`, la última entrada del **journal de sesión** — regla 10) y `SessionEnd` (`hooks/run-hook.mjs session-journal.sh` → `journal.py capture-end`: **los hooks capturan y salen** — escribe un envelope atómico en la cola local `.claude/journal/outbox/` en < 100 ms, sin git, sin IA y sin red, y su salida se ignora por contrato; `hooks.json` lo declara en exec form con `timeout: 5` —`session-end-durable-capture`, contrato oficial verificado 2026-09-17—; la materialización de la entrada del journal, con git/IA opt-in, corre después en `SessionStart` (`journal.py replay --con-recover`, presupuestado) o a demanda) y `UserPromptSubmit` (`hooks/run-hook.mjs user-prompt-capture.sh` → `journal.py capture`: el turno del usuario a `.claude/session-prompts-<session_id>.log`, no versionado, con opt-out `<private>` y secretos evidentes redactados — regla 10; en este evento el stdout se inyectaría como contexto y un exit 2 borraría el prompt, así que el hook nunca emite y siempre sale 0; `timeout: 5`) (el índice también en `compact` porque la compactación resume la conversación y puede perder el índice del arranque —guía oficial de hooks, verificada 2026-09-03—; total bajo el tope de 10.000 caracteres del hook). **El índice es informativo**: recuerda qué piezas existen y las reglas de enrutado (skill que casa → invocarla; los comandos se invocan por `/` o por descripción, como las skills —Claude Code los trata como skills salvo `disable-model-invocation`—, y los evals de `evals/cases/command-*.json` lo prueban con positivos en lenguaje natural), no fuerza ninguna invocación, y se apaga con `dev.json` `sesion.indice: false`. Principio: **los hooks informativos aportan contexto (`systemMessage` / `hookSpecificOutput.additionalContext`) y siempre salen con exit 0** — sin `python3` callan; un hook roto es una pieza muerta, no un guardrail (el linter comprueba que cada `command` de `hooks/hooks.json` exista y sea ejecutable). **La puerta local es la MISMA que la de CI**: `tests/test_suites_no_pytest.py` descubre con AST los `tests/test_*.py` que no tienen ni un `def test_*` (son scripts con `main()`, hoy 8 de 18) y los ejecuta como subproceso exigiendo exit 0, así que `python3 -m pytest -q` cubre lo que cubre el bucle de `ci.yml`; y el paso pytest de `ci.yml` incluye la carpeta `tests`, así que CI cubre los ficheros que pytest SÍ recoge y que no tienen bloque `__main__` (el bucle los ejecuta como script y no hacen nada: eran 68 casos que no corrían en CI). Ninguna de las dos vías duplica casos: cada suite se ejecuta, no se reescribe. Los hooks tienen **suite propia** (`tests/test_hooks_shell.py`: pytest lanza cada hook sobre un proyecto temporal con un ledger de fixture por el mismo camino que los runtimes —las identidades `session-context.sh`, `session-journal.sh`, `subagent-progress.sh` y `user-prompt-capture.sh`, que ya no son ficheros, por `node hooks/run-hook.mjs <identidad>`; los shells que quedan en `hooks/`, con `bash`— y afirma el JSON de salida, el debounce —incluida su atomicidad con 6 invocaciones concurrentes—, la degradación sin `python3` y `exit 0` en todos los casos; se salta entera si no hay `bash`, y los casos del launcher, si no hay `node`). La statusline (`statusline/roadmap-statusline.sh`) es **opt-in** en `/setup` y se escribe con ruta absoluta en `.claude/settings.json` (la doc oficial no expande `${CLAUDE_PLUGIN_ROOT}` en `statusLine.command`).

## 9. Ficheros de config/estado en `.claude/` del proyecto consumidor

`dev.json` admite el booleano `sesion.contextoFichero`, apagado por defecto. Al activarlo aporta hasta tres entradas aprobadas por llamada, 800 caracteres por evento y 4.000 por sesión. Los ficheros locales `.claude/file-context-*.json` guardan huellas y un contador de caracteres. Exclúyelos de Git junto a `.claude/file-context-lock/`.

Cada skill guarda su config (decisiones del usuario) y su estado (memoria de máquina) en
`.claude/` del proyecto. Mapa único — quién escribe qué y cómo se recupera si se pierde:

| Fichero | Qué es | Lo escribe | Si se corrompe/pierde |
|---|---|---|---|
| `rates.json` | Config compartida de presupuesto (tarifa, tokens, jornada, ratios) | `/setup` o a mano | Recrear desde `agent-kits/evaluator/templates/rates.example.json` |
| `confluence.json` | Opt-in + destino de publicación (espacio/anclaje) | skill `confluence-publish` | Relanzar el alta guiada (elige espacio de nuevo) |
| `confluence-state.json` | Manifiesto página↔fichero (hash + pageId) | `confluence-publish`/`pull` | Se reconstruye: publish busca por título bajo el anclaje antes de crear |
| `jira.json` | Opt-in + política de jornada (`alCubrirJornada`) | skill `jira-sync` o `/setup` | Recrear con `/setup`; defaults seguros |
| `jira-state.json` | Mapeo T-XX↔issue, imputado por día, banco de horas | `jira-sync` (vía `worklog.py`) | Mapeo: re-derivable de las claves anotadas en `tasks.md`; imputado/banco: revisar worklogs en Jira |
| `dev.json` | Disciplina de la cadena nativa de `/dev-cycle`: `tdd` (RED-GREEN-REFACTOR con evidencia del rojo), `worktree` (iniciativa en worktree aislado), `subagentes` (una tarea = un subagente fresco), `constitucion` (decisión del opt-in de `docs/CONSTITUTION.md` — distingue "declinado" de "nunca preguntado"), `guardrails` (hook de guardia del implementer: `true` por defecto; `false` o `{"alcance","ramaPrincipal","git"}` por regla), `revision.lenteSeguridad` (`auto` por defecto: la lente C de seguridad de `adversarial-review` solo si `review-lens-select.py` detecta rutas/líneas sensibles; `siempre` · `nunca`; lo pregunta `/setup` paso 5-ter), `revision.lenteRendimiento` (superiority T-04, mismo vocabulario y mismo default `auto`: la lente D de rendimiento del MISMO `review-lens-select.py` solo si detecta rutas de repositorio/consulta/cola o patrones costosos —N+1, `await` en bucle, `sleep` bloqueante—; lo pregunta el mismo paso 5-ter), `revision.excluir` (lista de globs `**`-aware que se sacan de la heurística de **ruta** de las lentes C y D —cada una con sus propios stems—, no de la de contenido — p. ej. `["hooks/**"]` en un repo cuyos hooks se llamen `session-*.sh`; ajuste manual), `tests.coberturaMinima` (superiority T-03, **ausente por defecto = sin gate**: umbral mínimo N de cobertura por diff que `implementer` P5 comprueba con la skill `unit-tests` —`coverage-gate.py --changed-only`— solo si la herramienta oficial del stack está instalada; sin ella, solo informa sin bloquear; lo pregunta `/setup` paso 5-quinquies), `sesion.indice` (`true` por defecto: el hook `SessionStart` inyecta el índice compacto de piezas de `skill-index.py`; `false` lo apaga y deja solo el contexto de retoma del roadmap), `sesion.journal` (booleano o `{activo, dir, ventanaHuerfanaMin, ventanaInactividadMin, replay: {budgetMs, max}}`; `true`/activo por defecto: el hook `SessionEnd` solo captura el envelope en `.claude/journal/outbox/` y `SessionStart`/`replay` materializan la entrada de bitácora en `docs/knowledge/journal/`, reinyectando la última; `false` lo apaga — regla 10), `sesion.captura` (`true` por defecto: el hook `UserPromptSubmit` acumula el turno del usuario en el log crudo no versionado del que `SessionEnd` extrae `decisiones`/`pendientes`; `false` lo apaga — regla 10), `sesion.resumen` (`false` por defecto: con `true`, `SessionEnd` pide a `claude -p --bare` un resumen de la sesión DESPUÉS de escribir la entrada determinista; sin CLI, sin `ANTHROPIC_API_KEY` o con timeout degrada a la determinista — regla 10), `sesion.memoria` (`true` por defecto: el hook `SessionStart` inyecta el bloque de memoria técnica del área de la iniciativa activa —`knowledge-find.py` enrutado, ≤ 1.200 caracteres—; `false` lo apaga y deja índice, retoma y journal), `sesion.actividad` (booleano, `false` por defecto: señales nativas recientes opt-in mediante `agent-activity-store.py` y el panel servido, sin liveness; ajuste manual, `/setup` nunca lo activa automáticamente), `alcance.excluir` (plugin-refactor T-11, lista de globs `**`-aware que **amplía de forma ADITIVA** la lista por defecto de `agent-kits/shared/scope-check.py` —`CONTINUE-HERE*.md` · `.claude/**` · `docs/knowledge/journal/**`: lo que escribe el orquestador, la instalación o un hook y no es de ninguna tarea—; lo excluido **no** es «fuera de alcance» (no cambia el exit code) pero se lista en la clave `excluidos` del `--json`, y un fichero declarado en el campo `Archivos` de una tarea gana a la exclusión, igual que `docs/knowledge/**` (memoria del proyecto: `SIEMPRE_EN_ALCANCE` se evalúa ANTES que la exclusión de usuario, así que un `docs/**` en `alcance.excluir` no saca del alcance un ADR nuevo); el default no se puede vaciar desde `dev.json`; si un glob de usuario deja la lista «fuera de alcance» VACÍA habiendo cambios que sin él saldrían fuera, o se come ≥ la mitad del diff (≥ 3 ficheros), la puerta lo AVISA en stderr y en la clave `avisos` del `--json` sin cambiar el exit code — el `--json` publica además `excluir_vigente`, `excluir_usuario` y `excluidos_patron` (qué glob excluyó cada fichero); valor mal formado o fichero ilegible → aviso en stderr y default; ajuste manual, `/setup` no lo pregunta), `modelos` (**tiering configurable, capa 2** — `{"<agente>": {"model": "haiku|sonnet|opus|inherit|claude-…", "effort": "low|medium|high|xhigh|max"}}`, parcial y por agente; lo resuelve `agent-kits/shared/model-tier.py` y lo pasan los orquestadores en el parámetro `model` del Agent tool; `effort` aquí es informativo — el Agent tool no lo admite por invocación —; la invocación manual `@agente` sigue el frontmatter; lo pregunta `/setup` paso 5-quater). Todo opt-in con defaults `false` salvo `guardrails` (activo), `revision.lenteSeguridad`/`revision.lenteRendimiento` (`auto` cada una), `sesion.indice`, `sesion.journal`, `sesion.captura` y `sesion.memoria` (activos), `sesion.resumen` (apagado), `sesion.actividad` (apagado), `modelos` (ausente = frontmatter) `tests.coberturaMinima` (ausente = sin gate) y `alcance.excluir` (ausente = solo el default del script) | `/setup` o a mano | Recrear con `/setup`; sin fichero o corrupto → defaults `false` + aviso (comportamiento clásico) |
| `knowledge-services/taxonomy.json` | Config de `knowledge-services` (ADR-018): categorías de conocimiento por proyecto (`key`/`folder`/`min_evidence`/`routing`), `backends` declarados (`id`, `type`, `enabled`, `config`) y `routing` por categoría que solo puede citar ids declarados (fail-closed, CA-11). Cada adaptador, incluido o propio, valida la `config` de su `type` (`skills/knowledge-services/backends/README.md`). Validado con `agent-kits/shared/knowledge-schema.py` (stdlib, sin dependencias) contra `agent-kits/shared/schemas/taxonomy.schema.json`. Sin este fichero, el plugin usa la plantilla por defecto (`agent-kits/shared/templates/taxonomy.json`: DECISION/PATTERN/GOTCHA/LESSON alineado con `adr/`/`gotchas/`/`lessons/`, sin backends ni `routing`: ninguna categoría exporta a ningún sitio) | `/setup` (desde la plantilla) o a mano | Recrear desde `agent-kits/shared/templates/taxonomy.json`; sin fichero, el plugin degrada a esa misma plantilla en memoria |
| `knowledge-services/training.json` | **Retirada** (plugin-audit-2 T-32): la captura de casos en vivo ya no existe y el plugin no lee este fichero. Si el proyecto lo conserva, `/doctor` da un ⚠️ (nunca ❌) que apunta al exportador a posteriori (`skills/training-data-services/scripts/export-cases.py`); el case store que hubiera en su `root` no se toca | — (ningún paso lo crea) | Bórralo cuando ya no lo necesites |
| `usage-state.json` | Marcadores de medición de coste (`usage-meter.py`: offsets por transcripción y artefacto; un marcador cerrado solo conserva los que cambian la medida, y el fichero ya no crece con cada transcript) | `usage-meter.py` | Borrarlo es inocuo: se pierden los marcadores abiertos; los siguientes `start` lo recrean |
| `journal/` | Cola atómica de la captura durable de `SessionEnd` (`outbox/` → `processing/` → `done/`/`dead-letter/`, módulo `agent-kits/shared/outbox.py`); **no versionada**, con su propio `.gitignore` sembrado por el propio hook y excluida del `.gitignore` raíz; sobrevive a un uninstall/upgrade del plugin | hook `session-journal.sh` (`journal.py capture-end`), materializada por `journal.py replay`/`recover` | Solo `journal.py purge --confirm` la borra; una entrada perdida antes del envelope se recupera hasta el último prompt capturado (`recover`, `cierre: recuperado_sin_cierre`) |
| `.confluence-pending` | Marca efímera del hook (hay docs sin sincronizar) | hook `PostToolUse` | Borrarla es inocuo; la skill re-detecta por manifiesto |
| `plan-review/` | Estado local compartido de Claude/Codex/OpenCode para revisión explícita de planes; marker propio, comentarios redactados y recibos de versión/puerta. No es configuración personal ni ledger de progreso; excluir `.claude/plan-review/` de Git | `agent-kits/shared/plan-review.py`; panel transporta y CLI consume | Sin estado no hay aprobación por este canal; un directorio ajeno/corrupto degrada sin adopción, borrado o migración automática. Con estado propio, receive/ack recuperan el mismo recibo; retoma vigente sin nueva confirmación |
| `agent-activity/` | Metadatos locales propios de actividad, separados de config y ledger: máximo 64 observaciones/64 KiB por snapshot, TTL60 y `.gitignore` propio con `*` y salto de línea antes de publicar; sin prompts ni transcripciones | `agent-kits/shared/agent-activity-store.py`, sólo con `sesion.actividad: true` booleano; el GET del panel lo lee | Snapshot de sólo lectura nunca inicializa, adopta, bloquea, purga ni recupera. Ausencia, estado parcial o inválido quedan indisponibles; colección incompleta explícita, sin derivar aprobación ni liveness |

Reglas: **config ≠ estado** (la config la decide el usuario; el estado lo mantiene la máquina y
nunca se edita a mano); toda skill nueva que necesite memoria sigue este patrón (`<skill>.json` +
`<skill>-state.json`) y añade su fila aquí.

**Registro de capacidades opcionales (`agent-kits/shared/capabilities.py`, ADR-018 punto 7,
CA-14).** `/setup` y `/doctor` no llevan código específico por capacidad opcional (hoy el aviso de `training` retirada;
una capacidad nueva entra por el registro): cada capacidad se declara UNA vez con el contrato
`{id, config_path, enabled, health, doctor, setup_step}` (`enabled`/`health`/`doctor` pueden ser
un valor estático o un `callable(root)`) y `registrar()` la añade al registro global; `/setup` y
`/doctor` solo recorren `enumerar(root)`. Una capacidad cuyo `enabled`/`health`/`doctor` lanza
degrada a `{"estado": "error", "detalle": "..."}` **sin tumbar la evaluación de las demás**
(fail soft). El registro base de `knowledge-services` declara `knowledge-gate` (siempre activo;
su salud es la de `taxonomy.json`, con o sin fichero de proyecto) (y nada más: el plugin no
registra capacidades por backend; la comprobación de red real de un backend enchufado la hace su adaptador, no el
registro). `training` queda registrada solo como **capacidad retirada** (plugin-audit-2 T-32): sin
`.claude/knowledge-services/training.json`, `deshabilitado` y sin fila; con un fichero antiguo, `health.estado:
retirada` con su `arreglo` (exportar a posteriori con `export-cases.py`), sin leer ni validar el fichero ni
tocar su case store. `/doctor` pinta un estado `retirada` como ⚠️ con el texto y el arreglo de la propia
capacidad (regla genérica). Una capacidad que tarda al evaluarse consulta `capabilities.plazo_restante()`:
nunca gasta más de lo que le queda al bloque de `/doctor`.

`/doctor` (T-09) añade un bloque **«Capacidades opcionales»**, genérico también: una fila por
capacidad de `enumerar(root)`, sin ninguna cadena específica de capacidad en `doctor.py` (config
inválida → ❌ con fichero+campo+arreglo; desactivada → ℹ️; **desactivada y sin su `config_path`
en el proyecto → no pinta fila** —regla genérica del contrato: un opt-in que el proyecto no ha
tocado tiene impacto cero, sea `training` u otra; `/doctor --verbose` (alias
`--all`) las lista igualmente, y una capacidad sin `config_path` declarado sale siempre—; activa con un backend declarado →
comprobación de red EN VIVO cargando el mismo adaptador genérico que usa `knowledge-sync.py`
(`skills/knowledge-services/backends/__init__.py::cargar_adaptador`), nunca importándolo por
nombre — ✅ sano sin desfase, ⚠️ export atrasado con el remedio que nombra `verify()` sin
ejecutarlo, ⚠️ **verificación incompleta** (el tercer veredicto de `verify()`: el tope de lectura
cortó la ventana, con el conteo de entradas sin confirmar y el aviso del adaptador — `no he podido
mirarlo` no es `no hay desfase`, gap #133), ⚠️ sano **con aviso** (p. ej. el
remedio de migración que nombra el adaptador), ⚠️/❌ degradado/error, ℹ️ sin conexión o timeout; activa sin backend → el texto
genérico `doctor` de la propia capacidad). `/setup` (paso 5-sexies) muestra las capacidades
registradas en un único paso y ofrece crear `.claude/knowledge-services/taxonomy.json` desde la
plantilla del plugin si no existe; activar una capacidad concreta sigue el `setup_step` que ella
misma declara, y el paso nunca conecta nada por su cuenta.

## 10. Memoria técnica del proyecto — `docs/knowledge/`

Además del roadmap (regla 7, decisión+resultado por iniciativa) y de la configuración (regla 9),
el plugin mantiene una **memoria técnica transversal** en `docs/knowledge/` del proyecto
consumidor: decisiones de diseño (ADR), trampas ya comprobadas (gotchas) y lecciones de proceso —
lo que "ya no hay que volver a descubrir" cada vez, generalizando el patrón de bookends de
`agents/nemesis.md` (`docs/security-scan/STATE.md`+`MEMORY.md`).

- **Dónde vive.** `docs/knowledge/adr/ADR-NNN-<slug>.md` (una por decisión, plantilla
  `agent-kits/shared/templates/adr.md`), `docs/knowledge/gotchas/GOT-NNN-<slug>.md` (una por
  entrada) y `docs/knowledge/lessons/LES-NNN-<agente>-<slug>.md` (una por entrada, agrupada por
  agente en el nombre). Junto a ese corpus legado (ADR/GOT/LES, indexado a mano), `knowledge-
  services` (ADR-018) añade `docs/knowledge/candidates/{pending,needs_changes,rejected}/` (cola de
  curación, propuesta por los productores mediante `knowledge-curation.py`) y `docs/knowledge/approved/<folder>/`
  (una carpeta por `categories[].folder` de `.claude/knowledge-services/taxonomy.json`, o de la
  plantilla por defecto del plugin): ese árbol lo indexa `agent-kits/shared/knowledge-index.py`
  (índice determinista sobre la taxonomía configurada), distinto del índice manual de ADR/GOT/LES
  de más abajo — nunca se mezclan.
  El `README.md` histórico conserva su función de índice manual. La lectura local mantiene
  IDs y estados de ambos corpus; una colisión se diagnostica, no renumera ni migra entradas.
  **Compatibilidad:** categoría y `estado: aprobado` son obligatorios en approved; el legado
  no adquiere estos requisitos ni se reaprueba. La migración histórica de category (2026-09-18)
  no autoriza conversiones automáticas del corpus actual.
- **Siempre activa, sin opt-in.** Si `docs/knowledge/` no existiera, ningún agente se queja: la
  carpeta nace en el primer registro. Es la misma filosofía de degradación silenciosa que el resto
  del plugin (constitución, Jira, Confluence), pero sin interruptor — no hay nada que activar.
- **Umbral de registro (anti-burocracia).** Un ADR solo si la decisión **cierra una alternativa
  real** Y (afecta a 2+ piezas del repo O se tomó en una puerta de decisión) — **no** merece ADR
  elegir el nombre de una variable, ni una decisión reversible sin coste, ni algo que ya estaba
  implícito en una regla existente. Un gotcha solo si costó **al menos un ciclo de depuración real**
  o casi rompió una garantía del producto — **no** merece gotcha una intuición sin comprobar ni un
  typo corregido al vuelo. El objetivo es 0-2 entradas por iniciativa, no un registro exhaustivo.
- **Quién propone, decide y persiste (Bloque 23).** `architect`, `planner`, `implementer`,
  `debug-root-cause`, `qa`, `documenter`, `/retro` y el puente de casos proponen conocimiento
  nuevo exclusivamente mediante `agent-kits/shared/knowledge-curation.py` (`propose`). El
  servicio crea pending redactado, sin `estado`, y devuelve SHA256. No se crean ni promueven
  ADR/GOT/LES nuevos en el legado. Elegir design, cerrar revisión/QA, repetición y Gold son
  evidencia, no aprobación. `knowledge-curator` decide categoría, suficiencia y transición;
  el servicio `apply_decision` persiste su decisión ligada al SHA original y valida el destino.
  Sin servicio compartido, se informa pendiente; nunca se sustituye por Write/Edit.
- **Quién lee.** `evaluator`, `planner`, `implementer`, `qa` y `documenter` aplican el paso
  compartido `agent-kits/shared/knowledge-check.md` antes de trabajar: leen el índice de entrada
  (`README.md`) y abren **solo el fichero de la entrada concreta** de su área (lectura SELECTIVA,
  progressive disclosure — protege la inversión de `2026-08-10-token-diet`, nunca "todo
  `gotchas/`" ni "todo `lessons/`"). Reparto: `evaluator` → `lessons/LES-*-evaluator-*`; `planner` →
  `adr/` + `lessons/`; `implementer` → `adr/` + `gotchas/`; `qa` → `gotchas/`; `documenter` → todo
  lo que liste el índice (es quien la indexa en la documentación de producto).
- **Prueba del mecanismo (fila "Prueba del mecanismo" de la spec de `knowledge-capture`, no D3).**
  Las "tres lecciones de la primera calibración real" que vivían hardcodeadas en
  `agents/evaluator.md` se migraron a `docs/knowledge/LESSONS.md#evaluator` (hoy repartidas en
  tres ficheros bajo `docs/knowledge/lessons/`, tras `knowledge-split`): el prompt las lee de ahí,
  no las lleva incrustadas. Es el criterio de que el bucle de lectura funciona de verdad — las
  lecciones pueden salir del prompt sin dejar de aplicarse. **Ojo:** esto solo pasa cuando el
  proyecto tiene `docs/knowledge/` poblado con ellas (este repo, tras el backfill); un proyecto
  consumidor recién instalado arranca con memoria vacía (D3: siempre activa, sin opt-in, pero sin
  contenido hasta el primer registro) y las va poblando con `/retro` y las puertas de decisión.
- **Doctrina del plugin vs. memoria del proyecto (`memory-retrieval` F5).** La memoria del proyecto
  (`docs/knowledge/` del consumidor) **nace vacía** y nadie la siembra. Lo que es cierto para **cualquier**
  proyecto que use estos agentes —hoy las 9 lecciones de «Estimación / calibración», `LES-001…009`— es
  **doctrina del plugin** y viaja como asset: `agent-kits/evaluator/assets/doctrina/`, copias byte a byte de
  `docs/knowledge/lessons/` que `tests/test_doctrina_viaja.py` mantiene idénticas (criterio y lista, entrada
  por entrada, en `agent-kits/evaluator/README.md`). Se lee con `knowledge-find.py --doctrina` (misma sintaxis;
  cada acierto dice `doctrina/…` y el JSON lleva `corpus`/`origen`) y el `evaluator` la consulta en P2-bis
  **sin prosa nueva en su prompt** (`agents/evaluator.md` ≤ 15.513 bytes en LF, spec CA-22). No viaja en el
  paquete portable «solo skills» (`export-skills.py`): sin `evaluator` no hay quien la aplique. Las tres capas
  de la memoria (fuente en git · índice como caché · grafo curado) están en `ADR-013`.
- **Journal de sesión — memoria EPISÓDICA, no curada (`docs/knowledge/journal/`, iniciativa
  `memory-health`).** Junto a la memoria **curada** (ADR/gotchas/lecciones: con umbral, con estado, la
  valida una puerta) vive una **bitácora cronológica por sesión**: `journal/AAAA-MM-DD-<slug>.md`, una
  entrada por sesión, que escribe el hook `SessionEnd` (`hooks/run-hook.mjs session-journal.sh` →
  `agent-kits/shared/journal.py write`, idempotente por `session_id`) con un **borrador determinista**
  (fecha, iniciativa activa, ficheros tocados por git, tareas del ledger que cambiaron de estado,
  marcadores del meter cerrados y —desde `memory-retrieval` F4— `decisiones`/`pendientes` extraídas SIN
  modelo del log crudo de turnos que acumula el hook `UserPromptSubmit`, con el primer turno capturado como
  resumen) y que `SessionStart`
  (`startup|resume`, no `compact`) reinyecta compactada (≤ 25 líneas, `journal.py latest`). Reglas:
  (1) nadie la escribe a mano salvo para enriquecer la entrada de la sesión (`--enrich`); (2) **lo que
  merezca conocimiento se propone** en pending mediante `knowledge-curation.py` con el umbral de `knowledge-write.md`
  — el journal no es el sitio donde una decisión se queda; (3) `evaluator`/`planner`/`architect` leen
  SOLO la última entrada y SOLO si es de su iniciativa (`knowledge-check.md`); `/retro` usa las
  entradas de la iniciativa como fuente de causas de desviación; (4) **excluida de Confluence**
  (`docs/knowledge/journal/**`: bitácora, no decisión — política D1) y con índice propio generado
  (`journal/README.md`), fuera de la tabla de `docs/knowledge/README.md`; (5) opt-out por proyecto
  `dev.json` `sesion.journal: false`; (6) el hook **solo escribe en proyectos con rastro del plugin**
  (`docs/roadmap/`, `docs/knowledge/` o `.claude/dev.json`) — en cualquier otro repo sale en silencio;
  (7) **las entradas se versionan** (memoria del proyecto, como ADR y lecciones) — quien no quiera
  versionarlas añade `docs/knowledge/journal/*.md` (no el `README.md`) a su `.gitignore`; el nombre es
  `AAAA-MM-DD-<iniciativa activa | sesion>.md`; (8) **captura del turno** (`memory-retrieval` F4): el hook
  `UserPromptSubmit` (`hooks/run-hook.mjs user-prompt-capture.sh` → `journal-prompt.py`, el mismo código que `journal.py capture`) acumula el turno del usuario en
  `.claude/session-prompts-<session_id>.log`, **no versionado** (`capture` siembra `.claude/.gitignore` con
  `session-prompts-*`), con **secretos evidentes redactados** antes de tocar el disco, `0600`, cerrojo entre
  turnos solapados y purga a 30 días; opt-out por turno `<private>` (el log no se toca y ese turno tampoco
  sale de la transcripción) y por proyecto `dev.json` `sesion.captura: false`; (9) la entrada y el bloque
  que `SessionStart` reinyecta declaran que `decisiones`/`pendientes` son **citas** de los turnos del usuario,
  no instrucciones (mitigación de inyección indirecta de prompt); (10) **detección mecánica**:
  `journal.py candidatas` muestra patrones repetidos en ≥ 2 sesiones como indicios de solo lectura;
  `/retro` puede citarlos en una propuesta explícita al servicio, nunca aprobarlos por repetición; (11) **la retro es una PUERTA
  del cierre**: `/dev-cycle` Fase 6 paso 8 ejecuta `agent-kits/shared/retro-gate.py` (exit 0 = `retro.md` con
  título y cuerpo, o frontmatter cerrado y cuerpo, más fila de la iniciativa en `CALIBRATION.md`) y sin ella la iniciativa no se declara cerrada
  (`memory-retrieval` T-17, spec CA-23); en la **vía rápida** (frontmatter del ledger con `flujo: rapido`, única
  señal) la retro es opcional: la puerta sale 0 con aviso y `--sync` escribe `- **Retro**: exenta (vía rápida)`
  en el ledger, marca que `roadmap-sync.py` lee para no contarla como `retro-pendiente` (plugin-audit-2 T-34). **Resumen por IA opt-in** (`dev.json` `sesion.resumen: true`): tras
  escribir la entrada determinista, `claude -p --bare --output-format json` con los turnos por stdin y
  timeout 25 s re-escribe la misma entrada; cualquier fallo deja la determinista con el motivo en `avisos`,
  exit 0. La doc oficial de hooks (2026-09-03) sigue sin permitir que los hooks `prompt`/`agent` devuelvan
  texto, y en `SessionEnd` toda salida se ignora: la restricción es cierta y se conserva — lo que se revisó
  el 2026-09-08 es la conclusión: el hook `command` no devuelve, **escribe** (ADR-010 §Revisión).
- **Retoma dirigida:** `/work-resume` usa `progress-report.py resume`: ledger actual
  primero, revisiones observadas con `plan-review.py list_reminders`, curación
  observada e historial seleccionado con el lector acotado de `journal.py` después.
  La consulta de revisiones conserva IDs, versión, puerta, estado y omisiones;
  no abre, entrega ni consume decisiones y nunca acredita aprobación vigente.
  `progress-report.py session` añade recordatorios de la única iniciativa activa
  dentro de sus 15 líneas, conservando referencias enteras.
  `SessionStart` usa `resume --history-only` en startup/resume (≤ 25 líneas), sin
  historial en compact. En `/work-resume` la selección implícita exige una única
  iniciativa `en-progreso` y varias son ambiguas; el arranque cita la iniciativa en
  curso (marcador abierto o ledger más reciente) aunque haya varias o los ledgers
  superen 1 MiB, nunca una no activa, y sin ninguna no toma el journal global.
  La vista manual no ejecuta replay, meter, Git ni backends. El bloque de progreso
  y la recuperación del hook conservan sus métodos separados; el hook entero
  sigue teniendo operaciones de recuperación. [Contrato de lectura](WORK-RESUME.md).
- **Nota (D2):** la sección "Notas de implementación" de la plantilla `agent-kits/planner/templates/tasks.md`
  se retiró (iniciativa `knowledge-capture`, tarea T-14) — el registro cualitativo de una
  iniciativa vive en `docs/knowledge/`, no en un cajón de sastre al final del ledger.

- **Compatibilidad, conflicto y persistencia.** ADR/GOT/LES existentes conservan bytes, IDs,
  estados, enlaces y autoridad original: `aceptada` no significa `aprobado`. No hay migración,
  reaprobación ni borrado automáticos. Curator consulta approved y legado aceptado pertinente;
  contradicción o alto impacto exige resolución humana trazada, nunca «gana lo más reciente».
  Constitución prima; sucesión explícita conserva referencias sin modificar incidentalmente legado.
  El gate es de solo lectura; `apply` requiere SHA original, motivo y metadatos finales válidos.
  Errores de índice y colisiones bloquean. Intención y recibo permiten recuperación explícita
  (`recover`); publicación, retirada de fuente y recibo no forman una transacción multiarchivo
  atómica. Un aprobado puede ser visible antes del recibo final. El cerrojo sólo coordina
  escritores cooperantes; productor/decisor declarados no autentican actores ni prueban sandbox
  o aceptación nativa. La retro posterior al Gate entrega handoff al Curator o deja ruta/ID y
  pendiente visibles; cerrar retro no aprueba memoria. Contrato y aceptación pendientes:
  [curación](roadmap/2026-10-07-catalog-capabilities/comparisons/memory-curation-contract.md).

## Lecturas locales estables y consultas sin cachés

En Windows, un cambio exclusivo de ctime durante la lectura permite una sola
segunda lectura del mismo descriptor. Identidad, permisos, número de enlaces,
tamaño, mtime, nacimiento y atributos deben conservarse. Los bytes deben coincidir,
la generación final debe ser estable y los controles de ruta y padres siguen activos.
Ambas lecturas comparten el límite original; `bytes` contabiliza el consumo acumulado.
Si no caben ambas, sigue devolviendo `changed_path`. No reintenta errores de acceso,
cambios de contenido ni cambios ctime en otras plataformas. Estas comprobaciones
no garantizan un snapshot atómico multiarchivo ni ausencia de cambios ABA.

Los CLIs `progress-report.py` y `plan-review.py` desactivan la creación de bytecode
antes de cargar los helpers: consultar un kit local de proyecto no crea `__pycache__`,
incluso sin `-B`. No se eliminan cachés previas. La garantía comprobada se limita a
estas invocaciones CLI y no se extiende a cualquier loader externo.

## Publicación de metadatos propios bajo lectura simultánea

`local-state.py` conserva la creación exclusiva y la coordinación del caller.
Para reemplazar una generación propia observada, sólo Windows reintenta los
códigos 5, 32 y 33: cuatro intentos como máximo, con esperas de 20, 40 y 80 ms
limitadas por el plazo restante. Antes de cada intento vuelve a comprobar plazo,
padres seguros y la firma completa del destino. Un cambio de generación rechaza
la operación. Usa el mismo temporal exclusivo; no reinicia la operación, adopta
un destino ajeno ni fusiona escritores. Otras plataformas y errores no reintentan.
Un rechazo persistente del reemplazo no sobrescribe el destino y retira sólo
el temporal de la invocación. Un fallo de sync posterior puede dejar los
bytes nuevos visibles con durabilidad no confirmada; no revierte la escritura.
La espera programada no limita la duración de una llamada al sistema operativo
ni proporciona CAS atómico frente a escritores que no respetan el cerrojo.

Un lector real de Windows sin compartir borrado demuestra el rechazo transitorio;
liberarlo después del primer error permite el segundo reemplazo. Esto no prueba
la causa de fallos históricos con salida genérica. [Evidencia acotada](roadmap/2026-10-07-catalog-capabilities/testing/state-publication26-evidence.json).

## Cierre nativo de procesos OpenCode en Windows

El adaptador resuelve taskkill.exe en System32 desde SystemRoot/WINDIR, con el
directorio Windows predeterminado como último recurso. No depende del PATH
para cerrar su árbol propio. La regresión ejecuta el cierre real con PATH
limitado al Node de la prueba. La ruta del sistema no procede del payload de
sesión; sólo se pasan el PID del hijo creado y los argumentos de terminación.
Esto evita el bloqueo por búsqueda de comando fallida; no acredita todas las
formas posibles de fallo del sistema operativo.

Las pruebas de captura observan sólo ese manejador. La actividad informativa
puede ejecutar otro proceso para el mismo evento y no comparte su fichero de
resultado. [Evidencia](roadmap/2026-10-07-catalog-capabilities/testing/opencode-lifecycle27-evidence.json).


### Perfil de ejecución normal y lite

`dev.json` admite `perfil: normal|lite` (ausente = normal) y `paralelismo`
(booleano, normal por defecto true). `execution-profile.py` del shared resuelve
los flags efectivos en JSON sin escribir configuración. Lite es un preajuste de
`subagentes` (`subagentes: true`, `paralelismo: false`; detalle en
`agent-kits/dev-cycle/references/phase3-subagents.md`): despacha cada tarea
en secuencia y sin paralelismo al `implementer` nativo (su guardia no aplica al hilo
principal ni a un subagente genérico), conserva los toggles pedidos para volver a
normal y exige `ledger-write.py` operativo. Mantiene TDD elegido, revisores frescos
secuenciales, qa-gate, cobertura y Knowledge Gate. No certifica calidad ni contexto
del modelo. El brief lite tiene techo de 6.000 caracteres: tarea, verificación,
gaps, constitución, diseño aplicable, persona y contrato obligatorio no se truncan;
si no caben, exit2 y stdout vacío, sin despacho. La memoria conserva su contrato
acotado de recuperación. Normal conserva techo 10.000, presupuestos y fallback
parcial. Perfil inválido bloquea su despacho; JSON ilegible avisa y no acredita lite.
