---
description: "Orquesta el ciclo completo de una iniciativa (spec → evaluación → plan → implementación → pruebas → documentación) con la cadena nativa del plugin como único motor (autosuficiente: TDD, worktrees, subagentes frescos y debugging sistemático opt-in). Invoca los agentes por nombre y con puertas de control."
---
<!-- GENERADO por scripts/export-interop.py desde commands/dev-cycle.md — no lo edites a mano.
     Regenera con `python3 scripts/export-interop.py`; el porqué está en `docs/INTEROP.md`. -->

> **Adaptación a OpenCode** (fichero generado; la fuente es `commands/dev-cycle.md`).
> Este comando ORQUESTA agentes. En OpenCode no hay herramienta Agent: usa `subagent` con el campo `agent` igual al ID nativo, definido en `.opencode/agents/`.
> En el cuerpo, los roles propios se resuelven con este mapa: analyst → `custom-agents-analyst`; architect → `custom-agents-architect`; ci-triage → `custom-agents-ci-triage`; documenter → `custom-agents-documenter`; evaluator → `custom-agents-evaluator`; implementer → `custom-agents-implementer`; knowledge-curator → `custom-agents-knowledge-curator`; nemesis → `custom-agents-nemesis`; planner → `custom-agents-planner`; qa → `custom-agents-qa`; reviewer → `custom-agents-reviewer`. Conserva nombres y rutas de agentes del consumidor.
> Las skills se invocan con la herramienta `skill` (`skill({ id: "nombre" })`). Todo lo demás (puertas, artefactos, ledger) no cambia.

Este comando contiene el núcleo y mapa de fases. Lee los detalles sólo
cuando lo indique; `agent-kits/dev-cycle/references/` pertenece al mismo
bundle canónico. Resuélvelo con la búsqueda del núcleo, sin precargar el kit.

# /dev-cycle — orquestador del ciclo de desarrollo

Ejecuta el ciclo de una iniciativa de forma explícita y fiable. Objetivo: **$ARGUMENTS**.

Mantén `docs/roadmap/<fecha>-<slug>/tasks.md` como **ledger canónico** de progreso en todo el
ciclo (ver regla 8 de `docs/CONVENTIONS.md`).

Al escribirlo, lee
`agent-kits/shared/ledger-write.md`: writer preferente y obligatorio si el perfil efectivo trae `writer_required: true`;
conserva el fallback ordinario y las puertas del ciclo.

## Detalle por fase: lectura bajo demanda

Lee este núcleo completo. Las referencias privadas conservan el método de cada
fase; ábrelas **solo cuando** se cumpla la condición de la tabla. No cargues el kit
entero ni las fases que esta ejecución omite. Una referencia necesaria ilegible
se informa; no se improvisan puertas ni se sustituye por otra instalación.

Resuelve `DEVKIT` (Bash) o `$DevCycleKit` (PowerShell) en el **mismo bundle que el
núcleo** (regla 5; el propio repo gana). Si ya conoces su origen, usa esa ruta.
Contrasta la procedencia con el núcleo antes de leer. Las variables no sobreviven
entre bloques de shell: reasigna la ruta observada en cada uno.

```bash
R="${CLAUDE_PLUGIN_ROOT}"; M=agent-kits/shared/ledger-lint.py; case "$SHAREDKIT" in /*|?:*) R="${R:-${SHAREDKIT%/*/*}}";; esac; [ -f "$PWD/$M" ] && R="$PWD"; [ -f "$R/$M" ] || R="$(for r in "$PWD"/.{opencode,claude,codex} ~/.config/opencode ~/.{claude,codex}/plugins/cache/daycry ~/.{claude,codex}; do find "$r" -maxdepth 5 -path "*/$M" ! -path "$r/jobs/*" ! -path "$r/worktrees/*" 2>/dev/null | sort -V | tail -1 | grep . && break; done)"; R="${R%/$M}"; DEVKIT="${R:+$R/agent-kits/dev-cycle}" SHAREDKIT="${R:+$R/agent-kits/shared}"
```

```powershell
$M = 'agent-kits/shared/ledger-lint.py'; $R = "${CLAUDE_PLUGIN_ROOT}"; if (Test-Path -LiteralPath "$PWD/$M") { $R = "$PWD" }
if (!$R -and $SHAREDKIT -match '^(/|\w:)') { $R = Split-Path (Split-Path $SHAREDKIT) }
if (!(Test-Path -LiteralPath "$R/$M")) { $R = $null }
foreach ($d in $(if (!$R) { "$PWD/.opencode", "$PWD/.claude", "$PWD/.codex", "$HOME/.config/opencode", "$HOME/.claude/plugins/cache/daycry", "$HOME/.codex/plugins/cache/daycry", "$HOME/.claude", "$HOME/.codex" })) {
  $o = Get-ChildItem -LiteralPath $d -Filter ledger-lint.py -File -Recurse -Depth 4 -ea 0 |
    Where-Object { ($_.FullName -replace '\\', '/') -like "*/$M" -and $_.FullName.Substring($d.Length) -notmatch '^[\\/](jobs|worktrees)[\\/]' } |
    Sort-Object { [regex]::Replace($_.FullName, '\d+', { $args[0].Value.PadLeft(9, '0') }) } | select -Last 1
  if ($o) { $R = $o.Directory.Parent.Parent.FullName; break }
}
$DevCycleKit = if ($R) { "$R/agent-kits/dev-cycle" }
```

| Referencia en `agent-kits/dev-cycle/references/` | Cuándo leerla |
|---|---|
| `phase1-evaluation.md` | Fase 1 del flujo completo |
| `phase2-planning.md` | Fase 2 o revisión solicitada del plan; nunca por defecto en vía rápida |
| `phase3-subagents.md` | Fase 3 con `subagentes: true` |
| `agent-kits/shared/project-integrations.md` | Operaciones externas opt-in de este proyecto |
| `phase4-knowledge-gate.md` | Gate tras QA/documentación, si hay candidatos o handoffs pendientes |
| `phase6-close.md` | Ritual de cierre: solo en la Fase 6. Tabla de transiciones: en cada puerta de artefacto |

En referencias exportadas, estas rutas pertenecen al bundle canónico; no son
relativas a la carpeta `references/` del adaptador de Codex/OpenCode.

## Contexto técnico compartido

Aplica `agent-kits/shared/read-discipline.md` y `output-discipline.md` del mismo
directorio. Cada rol recibe el objetivo, los criterios y restricciones completos,
las decisiones aprobadas y las rutas de artefactos vigentes; evita copiar el
historial o informes enteros. Reutiliza navegación verificada entre fases y deja
visibles las incógnitas. Cada rol conserva su análisis, permisos y gates propios.

Una vez por ciclo, antes de despachar, aplica `agent-kits/shared/capability-check.md`
sobre el paquete y áreas del objetivo y ejecuta `integration-route.py`. Pasa a cada
despacho la selección con su procedencia y el resultado («sin integraciones» si no hay
ninguna) para que no lo relean; planner registra los IDs y escenarios por tarea.
Repite solo ante hechos nuevos. Sin selector, avisa y sigue con guías disponibles;
conserva las puertas del ciclo. No inicia servicios ni genera piezas de proyecto.

Pasa en el prompt de cada despacho (analyst, evaluator, architect, planner, implementer sin brief, reviewer, qa, documenter, knowledge-curator, nemesis)
la línea `Kit activo: SHAREDKIT=…` del contexto de sesión, tal cual y si existe.

## Perfil efectivo antes de despachar

Ejecuta `execution-profile.py --project <raíz del proyecto> --json` desde el
`agent-kits/shared/` del mismo bundle. Consume sus flags efectivos (prevalecen sobre los toggles de dev.json), no los
recalcules: `blocked: true`/exit 2 impide despachar. Con despacho por brief, TDD y
cobertura (`tdd`, `tests.coberturaMinima`) llegan en el brief.

`perfil: lite` es un preajuste de `subagentes` (secuencial, techo de brief,
writer obligatorio): despacha con el preajuste descrito en `phase3-subagents.md`.

El perfil
normal conserva sus defaults y el fallback parcial de `ledger-write.md`, y implementa con el mismo `implementer` nativo (ID en `agent-kits/shared/native-roles.json`; con el bundle copiado, el agente `implementer` homónimo; nunca el hilo principal, que no tiene guardia; flujo clásico: una sola ejecución; con `subagentes: true`, uno fresco por tarea).

## Fase 0 — Preparación
1. Deriva un `<slug>` corto en kebab-case del objetivo y fija/crea la carpeta `docs/roadmap/<fecha>-<slug>/` (reutilízala si ya existe).
2. Ofrece añadir al `CLAUDE.md` del proyecto (si no está) la **regla de ledger canónico**: "El progreso de un plan se registra en `docs/roadmap/<…>/tasks.md`; cualquier implementador debe marcar ahí cada tarea; los ledgers propios son espejo, no fuente."
3. Conserva el encargo antes de despachar: resultado que busca el usuario, requisitos explícitos y su fuente (mensaje o sección concreta del documento), restricciones y cuestiones abiertas. Distingue los hechos de las hipótesis; no conviertas una recomendación o un patrón encontrado en requisito. Reutiliza lo ya aportado y pregunta sólo por información que impida decidir el siguiente paso.
4. Para cada cambio, identifica el comportamiento observable que probaría el resultado y los patrones pertinentes ya usados en el proyecto, con sus rutas. Si aún faltan, encarga su búsqueda al rol responsable y conserva ese pendiente. Clasifica cada cambio como capacidad nueva, cambio de un comportamiento que funciona, defecto o refactor, porque la clase fija su primer oráculo en la `Verificación` de la tarea: test nuevo en rojo, test existente modificado en rojo, reproducción mínima del fallo (fase 1 de `debug-root-cause`) o la misma suite en verde antes y después. Si el usuario describe un defecto como cambio (o al revés), pregúntalo antes de despachar. Este contexto acompaña al objetivo; no crea otro artefacto, aprobación ni etapa obligatoria de investigación.

## Fase 0-bis — PUERTA DE ENTRADA: flujo completo vs. vía rápida
Antes de arrancar, **pregunta al usuario** cómo quiere abordarlo (una sola pregunta, con recomendación según el tamaño aparente del cambio):

- **Flujo completo** (Fases 1→6): `evaluator` (spec + presupuesto) → `architect` (opcional: opciones de diseño) → `planner` → implementación → revisión → qa → documentación. Para trabajo no trivial, con incógnitas, multi-fichero, o cuando quieras el presupuesto en €/tokens y la traza PM completa.
- **Vía rápida** (salta el papeleo PM, conserva la red de calidad): **omite Fases 1 y 2** (sin spec, sin evaluación, sin plan detallado). El orquestador crea directamente un **`tasks.md` ligero** en `docs/roadmap/<fecha>-<slug>/` (solo ese fichero: banner de ledger canónico + frontmatter con `verificacion: obligatoria` y `flujo: rapido` (retro opcional) + una fase + las tareas mínimas con criterios de aceptación verificables y su campo `- **Verificación**: \`<comando>\` → <resultado esperado>` — `ledger-lint.py` exige el campo cuando el frontmatter lo declara —, más el campo `- **Changelog**: <una frase>` que se rellena al CERRAR cada tarea: qué cambia para quien USA el proyecto, sin jerga del ledger; es lo que `changelog-sync` copia tal cual a las notas de la Fase 6; sin interfaz, el frontmatter declara `test-plan: n/a (sin UI)`; con interfaz, flujo completo: el `test-plan.md` lo genera `planner`), va directo a **`implementer`**, y **mantiene las puertas de calidad**: la **revisión adversarial de dos lentes** (Fase 3) y **`qa`** con `qa-gate`. Cierra con `documenter` solo si el usuario lo pide. Para cambios pequeños/claros que se describen en una o dos frases. La vía rápida ahorra ceremonia, no seguridad. El `tasks.md` ligero es el **ledger canónico**: progreso, horas y proyecciones funcionan igual. Si el usuario pide algo **trivial de verdad** (un typo, una línea), puede pedir explícitamente saltarse también la revisión/qa — pero no es el defecto.

**Si el usuario ya indica el modo, NO preguntes.** Respeta lo que pidió y arranca directo en ese modo:
- **Vía rápida explícita:** el objetivo trae "vía rápida", "rápido", "directo", "sin papeleo", "solo impleméntalo", o el argumento `rapido`/`--rapido`/`--quick`. Si el cambio toca interfaz, avisa y usa el flujo completo: la vía rápida no tiene `test-plan.md`.
- **Flujo completo explícito:** "flujo completo", "con evaluación/presupuesto", "hazlo formal", o `--completo`/`--full`.

**Recomendación por defecto (solo si el usuario NO indicó modo):** si el objetivo se describe en una frase, toca pocos ficheros y no toca interfaz, propón **vía rápida**; si hay incógnitas, varias fases, interfaz o el usuario quiere presupuesto, propón **flujo completo**. El usuario decide; respeta su elección.

> **Medición del coste (vía rápida).** El `tasks.md` ligero también se mide: al crearlo, `usage-meter.py start --artefacto "docs/roadmap/<fecha>-<slug>/tasks.md"` y, al dejarlo escrito, `close` → vuelca el JSON a su bloque `generacion:` (script en `agent-kits/shared/`; si degrada a `fuente: estimado`, anótalo y sigue — nunca bloquea).
>
> **Regla de no-solape (todo el ciclo).** Cada agente/fase mide su propio artefacto o tarea; como orquestador, asegúrate de que cada marcador se **cierra antes de abrir el siguiente** (evaluator cierra la evaluación antes de que planner abra el plan; una tarea cierra antes de lanzar la revisión): ventanas solapadas cuentan los mismos tokens dos veces y reparten mal el coste.

Si es **vía rápida**, salta a la Fase 3 (implementación) usando el `tasks.md` ligero; si es **flujo completo**, sigue en la Fase 1.

**Continuidad del encargo en ambas vías.** Al crear el ledger ligero o despachar
`planner`, pasa el encargo de la Fase 0 y pide que cada tarea conserve la relación
entre requisito y fuente, cambio esperado y primera comprobación observable.
Usa los campos existentes: `Descripción` para el resultado y requisito,
`Notas` para procedencia, patrones con rutas e hipótesis pendientes, criterios
de aceptación para el comportamiento y `Verificación` para su comprobación.
`task-brief.py` transfiere esos campos al implementer; no dependas de que recuerde
la conversación. Conserva los requisitos aprobados al retomar una iniciativa;
una contradicción nueva se comunica y resuelve antes del trabajo afectado.

> **Modelo del agente (tiering configurable, capa 2).** Antes de despachar CUALQUIER agente por nombre (`evaluator`, `architect`, `planner`, `implementer`, `qa`, `documenter`, `nemesis`), resuelve su tier efectivo y pasa `model` en el parámetro `model` del Agent tool (contrato oficial sub-agents.md, verificado 2026-09-03: el parámetro por invocación tiene prioridad sobre el frontmatter):
>
> ```bash
> python3 "$SHAREDKIT/model-tier.py" <agente> --json     # {"model": "...", "effort": "...", "fuente": {"model": "frontmatter|dev.json", ...}}
> ```
>
> Si `fuente.model` es `dev.json`, pasa ese `model`; si es `frontmatter`, no pases nada (el agente ya lo declara). El `effort` de `dev.json` es **informativo**: el Agent tool no documenta ese parámetro, así que el efectivo es el del frontmatter — anúncialo («effort configurado high; efectivo: el del frontmatter») sin fingir que lo aplicas. Sin el script (instalación parcial) → frontmatter y sigue. Las lentes de la revisión resuelven su propio tier dentro de la skill `adversarial-review` (agente `reviewer`).

## Fase 1 — Evaluar (siempre en flujo completo, agente `evaluator`)

Solo en flujo completo, lee `"$DEVKIT/references/phase1-evaluation.md"` al llegar
a esta fase, antes de invocar evaluator. Conserva su puerta go/no-go.

## Fase 2 — Planificar (solo en flujo completo: `architect` opcional → `planner`)

Solo cuando corresponda planificar o atender una revisión del plan, lee
`"$DEVKIT/references/phase2-planning.md"`. Contiene diseño, plan y los bindings de
integración del proyecto; la revisión visual del plan va aparte y ella indica cuándo cargarla.
Omítela en vía rápida o al retomar Fase 3 si no hay una revisión del plan que atender.
La autorización conversacional suficiente conserva su alcance y evita otro OK.

## Fase 3 — Implementar y probar

> **Disciplina de desarrollo (`.claude/dev.json`, opt-in, defaults off — la crea `/setup`).** Antes de implementar, lee la config: `tdd: true` → el implementer sigue la skill **`tdd`** (fuente única de RED-GREEN-REFACTOR) por tarea con evidencia del rojo en el ledger; `worktree: true` → la iniciativa se trabaja en un worktree de git aislado (degradación a rama normal con aviso si no hay soporte); `subagentes: true` → el despacho por subagentes de contexto fresco (ver más abajo). Sin fichero o corrupto: defaults `false` + aviso — comportamiento clásico. Las tres opciones son combinables.

1. **`implementer`** → implementa fase a fase sobre rama (o worktree, si `worktree: true`), marcando `tasks.md` por tarea (con RED-GREEN-REFACTOR si `tdd: true`).

   **Subagentes (opt-in).** Solo cuando `subagentes: true`, lee
   `"$DEVKIT/references/phase3-subagents.md"` antes de preparar el brief o despachar.
   Sin ese opt-in, despacha una sola ejecución del `implementer` sin brief (lee `classic-flow.md`). La revisión
   independiente conserva su propio método y no depende de este interruptor.

   **Medición por tarea (usage-meter).** `usage-meter.py start --artefacto "<slug>/T-XX"` mueve a `en-progreso`; `close` con la misma clave mueve a `en-revision` antes de lanzar la revisión. Fija `--runtime claude|codex|opencode` en ambos comandos según el runtime que implementa. Lo ejecuta `implementer` en clásico; con subagentes, lo coordinas por despacho. Registra `horas_ia` con `fuente: medido` como tiempo IA real `(medido)` para la imputación externa; el adaptador prioriza esos valores sin recalcular el ledger. Si degrada, anota `(estimado)` y sigue. Re-close de la MISMA ventana sustituye; una corrección usa `"<slug>/T-XX-fix<N>"` y **suma** sus horas. Los tokens de revisión llevan su propia imputación `[revisión]` por intento. Muestra duraciones `XhYm` (`usage-meter.py fmt`).
2. **Revisión adversarial — skill `adversarial-review` (fuente única del método; aquí solo se invoca).** Invócala por nombre pasándole: la carpeta de la iniciativa (`docs/roadmap/<fecha>-<slug>/`), el **nº de intento N** y, si N > 1, la **tabla de veredictos del intento anterior** (incluidos los `rebatido` con su evidencia). La skill hace el resto: puerta previa `scope-check.py` (exit 1 → gap Important al `implementer` sin gastar revisores), `review-lens-select.py` para decidir si añade las **Lentes C** (seguridad) y **D** (rendimiento), condicionales, lentes A/B(/C/D) en paralelo con contexto fresco, fusión, graduación `Critical / Important / Minor`, arbitraje de los rebates con evidencia, sección «Revisión de dos lentes — intento N» en `tasks.md`, evidencia para Curator al cerrar sin gaps pendientes (sin promoción ni aprobación de memoria), y la proyección externa de CADA intento según `project-integrations.md` (el evento lo ejecuta la propia skill, sin duplicarla aquí). Espera de vuelta: veredicto por criterio ✓/✗, gaps graduados con su veredicto, qué lentes corrieron y el ledger actualizado (`ledger-lint` exit 0).
   - **Bucle reviewer→implementer ACOTADO.** Con Critical/Important, `ledger-write.py verdict` reabre las tareas afectadas; `implementer` corrige (`"<slug>/T-XX-fix<N>"`) y **relanzas la skill** con contador explícito sobre el nuevo diff. **Máximo 3 rondas con hallazgos por tarea** desde su último veredicto limpio, sea cual sea el número del intento; a la 3.ª, PARA y pregunta (seguir / re-planificar con `planner` / aceptar como deuda). «Seguir» = ciclo nuevo de hasta 3 rondas con OK del usuario citado: `ledger-write.py review --runtime <runtime-revisor> --attempt <N> --new-cycle-ok "<cita>"`. Si ninguna tarea del grupo llega al tope, el writer no lo pide. Rebatir con evidencia **no consume intento**; lo Minor se anota sin bloquear.
   - **Tuyo (orquestador):** resuelve `review.worklog` por `project-integrations.md` con la medición propia de cada intento, si existe y el proyecto ha solicitado imputación. No dupliques el comentario que publica la skill de revisión ni inventes horas. Los tokens de revisión no se cargan a la tarea de implementación.
3. **`qa`** → pruebas E2E (solo local), informe y evidencias. El veredicto verde/rojo lo da `qa-gate.py` (exit code), no una impresión. **Antes de despacharlo, lee el frontmatter de `improvement-plan.md` (en vía rápida, el de `tasks.md`):** con `test-plan: n/a (sin UI)` la iniciativa no tiene interfaz por diseño, así que invoca `qa` en **modo sin UI** (corre `ledger-lint.py` y `coverage-check.py` —que reconoce el marcador—, sin Playwright ni URL) y anota en el ledger «qa: sin UI por diseño (`test-plan: n/a (sin UI)`)». Sin marcador **y** sin `test-plan.md`, `qa` avisa UNA vez con el comando que lo fija y termina: no lo relances por eso.

**Bucle de corrección de qa ACOTADO (regla dura).** Si qa sale rojo: la(s) tarea(s) afectadas vuelven a `implementer`, se corrigen y qa **re-ejecuta**. Contador explícito ("intento 2 de 3"). **Máximo 3 intentos**; si el 3.º sigue rojo, ANTES de parar ejecuta **UNA pasada de la skill `debug-root-cause`** (4 fases con evidencia: reproducción mínima → aislamiento → hipótesis probada → fix propuesto). Luego PARA y pregunta al usuario qué hacer — seguir con el fix propuesto, re-planificar con `planner`, o cancelar — presentando el **diagnóstico** (causa probada, o lo descartado + hipótesis vivas si no concluyó) junto a la salida de qa-gate de cada intento. El tiempo del diagnóstico se imputa como implementación de la tarea afectada. No cierres estados en rojo y no degrades el umbral para "pasar".

### Integraciones de la Fase 3 (opt-in)

Lee `agent-kits/shared/project-integrations.md` antes de proyectar un evento. Implementer emite `task.started` y `task.implemented`; la skill de revisión emite `review.completed` o `review.gaps`; QA emite `task.qa-passed` o `task.qa-failed`. Solo el orquestador emite `task.done`, con evidencia de revisión sin gaps y QA verde. El adaptador traduce eventos a estados, comentarios y mediciones del proveedor elegido. No inventes transiciones ni vuelvas a publicar el comentario de otro dueño. Configuración no concede permiso; sin integración se completa el mismo ciclo local.

Al salir debes tener: código implementado, revisión pasada, `qa-gate` en verde y `tasks.md` al día (validado con `ledger-lint.py`).

**Ledger grande (al cerrar cada fase).** Si `ledger-lint.py` avisa del tamaño (60.000 bytes, `--umbral-bytes N`) o de una `Verificación` larga, OFRECE archivar: plan en seco de `python3 "$SHAREDKIT/ledger-archive.py" docs/roadmap/<fecha>-<slug> --fases-cerradas` y, con OK del usuario, TÚ con `--fases-cerradas --apply` (sin esa opción las revisiones finales se quedan y el fichero apenas baja). El recibo lista los hallazgos menores pendientes y la deuda que salen del ledger: enséñaselos al usuario. Traslada la historia cerrada a `execution-history.md` con su SHA sin cambiar lo que deciden los adaptadores ni `task-brief`. El `implementer` no puede (su guardia).

## Fase 4 — Documentar (siempre, agente `documenter`)
Con las pruebas en verde, invoca **`documenter`** para generar/actualizar la documentación del proyecto (una vez al final, no por tarea).

## Fase 4-bis — Knowledge Gate (siempre, agente `knowledge-curator`)

Después de QA verde y documenter (o de QA si la vía rápida no requiere documenter),
comprueba sus candidatos en `docs/knowledge/candidates/{pending,needs_changes}/`.
Si hay candidatos, handoffs que atender o propuestas que no pudieron persistirse,
lee `"$DEVKIT/references/phase4-knowledge-gate.md"` antes de entregarlos a Curator.
Curator juzga y el servicio persiste; el orquestador sólo conserva el handoff en
su ledger. Revisión/QA no aprueban memoria. Sin candidatos, informa una línea y
continúa; una propuesta fallida se declara pendiente, no ausencia de propuestas.

## Fase 5 — Seguridad (opcional, agente `nemesis`)
Si el usuario lo pide o la iniciativa lo amerita, invoca **`nemesis`** para auditar la seguridad de lo construido (solo entornos locales/privados).

## Fase 6 — Sincronizar y cerrar

El ritual de cierre de rama está en `"$DEVKIT/references/phase6-close.md"`:
léelo solo al llegar a la Fase 6. Sus pasos van en orden: de la verificación final, los commits y
el resumen del PR a `changelog-sync`, la puerta `retro-gate.py` y el cierre declarado. Sin
`retro-gate.py` exit 0 no hay cierre ni spec `implementada`. Su tabla de transiciones se consulta
antes, en cada puerta de artefacto.

El ritual termina con el envío episódico opcional.

## Transiciones de estado

Los artefactos nacen en `borrador` y cada puerta actualiza su estado en el mismo paso. **El plugin
aplica las transiciones de tarea**: `usage-meter.py start` → `en-progreso`, `close`/`ledger-write.py
review` → `en-revision`, `verdict` limpio → `completado` (con gaps, `en-progreso`). Fase y resumen
los deriva el writer. Tú reabres el rojo de QA con `ledger-write.py state`. Las puertas de
artefactos las aplica `roadmap-sync.py`: go/no-go con `roadmap-sync.py gate <carpeta> --decision go|no-go`
(Fase 1, como `/pm-cycle`) y el cierre del ledger con `roadmap-sync.py <carpeta> --cerrar` (Fase 6, tras
qa verde); el OK del plan es tuyo. La tabla completa está en `phase6-close.md`: la consultas en cada
puerta de artefacto.

## Reglas del orquestador
- **Invoca a los agentes por nombre**; no dependas de la auto-delegación.
- **Autosuficiente:** el ciclo completo lo hacen los agentes del plugin; no hay motor de implementación externo ni dependencia de otros plugins.
- **`tasks.md` es la fuente única de progreso.**
- **Respeta las puertas** (go/no-go, OK de plan, verde de pruebas).
- Si el usuario pide solo una parte (p. ej. "solo planifica"), ejecuta hasta esa fase y detente.
