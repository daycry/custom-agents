---
spec: memoria-visible
descripcion: Memoria más visible y útil sin servicios nuevos — frescura y procedencia en la consola, paso del índice al detalle curado, medición de la consola y contexto por fichero desde lo aprobado (opt-in), inspirado en claude-mem pero sin depender de él.
estado: aprobada          # borrador | aprobada | implementada | obsoleta
creado: 2026-12-09
actualizado: 2026-12-09
evaluacion: evaluation.md
design: n/a
plan: improvement-plan.md   # plan conjunto con consola-ux (tasks.md es el ledger de las dos)
relacionada: docs/roadmap/2026-12-09-memoria-adaptadores/   # integración con claude-mem como backend; no se duplica aquí
generacion:
  inicio: 2026-12-09T15:54:22Z
  fin: 2026-12-09T16:03:38Z
  fuente: medido
  fuente_id: src-d2ceb5c719af848b4c213bb2d521d0f003976923acb613d7512912ccbeb6a09e
  ventana_id: win-02bbc781bb7e46158828ec4635fc7439
  revision_medicion: 2
  medicion_persistida: true
  tokens_reales: { entrada: 48, salida: 29130, cache_creacion: 73939, cache_lectura: 2260544 }
  eur: 1.29
  horas_ia: 0.14
  duracion: 8m
  ratio_usado: 716989.5
---

# Memoria visible: frescura, procedencia y contexto por fichero

> **Evaluación:** [`evaluation.md`](evaluation.md) (2026-12-09, `en-revision`: go condicionado, 52,9 h IA con margen, ≈ 964 € de ciclo agéntico)
> **Plan de implementación:** [`improvement-plan.md`](improvement-plan.md) + [`tasks.md`](tasks.md) (plan conjunto con [`consola-ux`](../2026-12-09-consola-ux/spec.md); ver `test-plan.md`)
> **Iniciativa hermana:** [`memoria-adaptadores`](../2026-12-09-memoria-adaptadores/spec.md) recoge claude-mem **como backend**. Esta spec recoge lo que custom-agents **adopta como producto propio**. Ninguna pieza de esta spec habla con claude-mem ni lo nombra.

> **Terminología:**
> - **Consola**: el servidor local de `/plugin-catalog --serve` (`skills/plugin-panel/scripts/control_center.py` + `console_service.py`, cliente `assets/control-center.js` y `assets/console-context.js`). No confundir con el **panel servido** (`build_panel.py --serve`, `assets/page-memoria.js`), que ya enseña frescura y relaciones.
> - **Hora de lectura**: cuándo leyó el servidor la fuente (`observed_at`, o el `built` de la instantánea). **Hora del último cambio**: cuándo cambió el dato en origen; solo se muestra si la fuente la declara (p. ej. `fecha_aprobacion`). Nunca se deriva del `mtime` de un fichero.
> - **Procedencia**: de qué fuente sale cada fila: `approved` (`docs/knowledge/approved/`), `legacy` (`docs/knowledge/adr|gotchas|lessons/`), candidato pendiente o journal.
> - **Referencia explícita**: el ID exacto de una entrada (p. ej. `custom-agents.GOT-020`) citado en otra fuente, o una ruta declarada en `fuentes:`. Nunca una similitud de texto.
> - **Contexto por fichero**: texto breve que el plugin añade al contexto del agente cuando va a leer o editar un fichero, con las entradas aprobadas cuyo `fuentes:` declara ese fichero.
> - **Medición de tamaño** vs **consumo observado**: lo primero son caracteres (tokens ≈ caracteres/4, sin tokenizer, `context-footprint.py`/`bench-hooks.py --tokens-only`); lo segundo, tokens reales de una sesión (`usage-meter.py`). No se mezclan (`docs/TOKEN-EFFICIENCY.md`, sección «Medir texto y medir consumo son operaciones distintas»).

## Contexto y objetivo

**Petición (usuario, 2026-12-09):** «crear un plan para ver qué se podría integrar en custom-agents» a partir del análisis de claude-mem (`thedotmack/claude-mem`, commit `f8e3fb9`, v17.3.1, Apache-2.0).

**Problema.** La memoria local ya existe y es buena (curación, sucesión, journal, bloque de memoria al arrancar, memoria en el brief), pero en la consola se ve poco y llega tarde al punto de trabajo:

1. **La consola no dice de cuándo es lo que enseña.** El servidor calcula la frescura (`console_snapshots.py:29,40,44` → `freshness.state` y `age_seconds`) y `knowledge-view.py:226-227` devuelve `observed_at`, pero la vista de memoria de la consola (`console-context.js:255-300`) solo usa la frescura para decidir si repinta y para un aviso de refresco fallido que habla de «su fecha original» sin enseñarla (`console-context.js:258,301`). No muestra la hora de lectura, ni qué fuente es parcial, ni de dónde sale cada fila. Un proyecto vacío y una lectura parcial se distinguen solo por un aviso genérico (`console-context.js:300`).
2. **Del acierto al detalle hay un paso, no un recorrido.** «Leer la entrada» (`console-context.js:269-279`) abre el texto, pero no dice si la entrada está sustituida ni cuál es la vigente, quién la curó y cuándo, ni qué sesiones del journal la citan. `knowledge-view.py` ya ofrece `related` con sucesión (`knowledge-view.py:301-325`) y el panel la pinta (`page-memoria.js:415-422`); la consola no. `curador` y `fecha_aprobacion` existen en el frontmatter de lo aprobado (p. ej. `docs/knowledge/approved/gotchas/2026-10-12-brief-final-newline.md`) pero `compact()` no los proyecta (`knowledge-view.py:285-295`).
3. **El conocimiento no llega donde se toca el código.** Al arrancar se inyecta memoria por área de la iniciativa (`hooks/session-context.py:123`, ≤ 1.200 caracteres) y el brief la enruta por tipo de tarea y título (`task-brief.py:52-59,132`, ≤ 2.400). Ninguno de los dos usa el fichero concreto: una entrada aprobada con `fuentes: [agent-kits/shared/task-brief.py]` no aparece cuando el agente edita `task-brief.py` si el área o el título no casan.
4. **La consola sondea y nadie ha medido si basta.** El cliente sondea cada 2 s (`control-center.js:331`), la memoria se cachea 10 s (`console_service.py:179-184`). No hay cifra de retraso cambio→pantalla ni de carga en reposo.

**Evidencia del problema.** Los puntos 1, 2 y 4 son hechos del código citados arriba. El valor de 3 (que el conocimiento por fichero evite errores repetidos) es un **supuesto**: se validaría con un eval A/B sobre los gotchas aprobados que tienen `fuentes` (ver CA-14 y P-04).

**Referencia en claude-mem.** El visor muestra recuerdos con su momento de entrada y procedencia (claude-mem `src/ui/viewer/hooks/useSSE.ts:141-142,181`); la búsqueda va de índice a detalle por ID (claude-mem `src/servers/mcp-server.ts:705-711,792-851`); el `PreToolUse` aporta contexto relacionado con el fichero (claude-mem `plugin/hooks/hooks.json:116-131`, `src/cli/handlers/file-context.ts:581-584`). El informe avisa del riesgo de ese último: «el texto histórico o un archivo identificado incorrectamente puede sesgar la acción siguiente» (informe §4, fila PreToolUse).

**Objetivo.** Que quien usa el plugin (persona en la consola o agente en sesión) vea **de cuándo y de dónde** es cada dato de memoria, pueda ir **del índice al detalle curado** en un clic o una llamada, y —si lo activa— reciba **solo lo aprobado y referido a ese fichero**, con presupuesto de tokens medido. Sin red, sin modelo, sin servicio nuevo y en los tres runtimes.

**Actores.**

| Actor | Qué hace con esto |
|---|---|
| Persona que opera la consola | Lee memoria, distingue vacío de parcial, abre detalle y versión vigente |
| Agentes `implementer` / subagentes | Reciben contexto por fichero (opt-in) y memoria por `Archivos` en el brief |
| `knowledge-curator` | Su nombre y fecha de curación pasan a ser visibles; no cambia su rol |
| Mantenedor del plugin | Decide con datos si hace falta SSE (medición de la consola) |

## Decisiones de diseño

Candidatos evaluados (informe §7.A y §4) y decisión de esta spec:

| # | Candidato | Decisión | Motivo y valor medible |
|---|---|---|---|
| E1 | Frescura y procedencia en la consola (§7.A, P1·S) | **Entra** | Coste bajo: el servidor ya calcula `freshness` y `observed_at`. Valor: la vista distingue 5 estados (ok, parcial, calculando, refresco fallido, no disponible) en vez de 2 (CA-01..CA-04) |
| E2 | Del índice al detalle (§7.A, P1·M) | **Entra** | Reutiliza `knowledge-view.py` `show`/`related` y la sucesión de `knowledge-find.py:975`. Valor: desde un acierto, detalle + vigente + curador + sesiones citantes en ≤ 2 peticiones (CA-05..CA-08) |
| E3a | Medición de latencia y carga de la consola (§7.A, P2·M) | **Entra** | Sin medición, cualquier decisión sobre SSE es opinión. Valor: una cifra reproducible de retraso, peticiones y bytes en reposo (CA-09, CA-10) |
| E3b | Piloto SSE | **Fuera de esta iteración, condicionado** | Solo si E3a supera el umbral que fije el usuario (P-01). Iría en spec propia con Bearer, sin token en URL, slots y aislamiento por workspace (ver «Restricciones si se activa E3b») |
| E4a | Consulta por fichero `knowledge-find.py --fichero <ruta>` | **Entra** | Determinista, sin red, reutilizable por hook, brief y consola. Coincidencia SOLO por `fuentes:` declarado (exacta o directorio que termina en `/`). Sin coincidencia por texto (riesgo de atribución, informe §7.A fila 2) |
| E4b | Memoria por `Archivos` en el brief (`task-brief.py`) | **Entra** (de «otros») | Mismo canal que ya existe y ya funciona en los tres runtimes; sin hook ni coste extra fuera del tope actual de 2.400 caracteres. Mayor valor por coste de toda la spec |
| E4c | Hook de contexto por fichero (`PreToolUse`) | **Entra, opt-in apagado por defecto** (`dev.json` `sesion.contextoFichero: false`) | Cubre el trabajo fuera de `/dev-cycle` con subagentes. Riesgo de sesgo y coste por llamada: mitigados con solo aprobado + vigente, solo `fuentes` explícitas, deduplicación por sesión, topes, encuadre «datos, no instrucciones» y fecha de aprobación visible (CA-11..CA-16) |
| E5 | Procedencia en el bloque de memoria de `SessionStart` (fecha de aprobación y origen en cada línea) | **Entra** (de «otros») | La misma regla de frescura que E1 aplicada al contexto que ya se inyecta; coste acotado dentro del tope de 1.200 caracteres (CA-17) |
| D1 | Observador LLM en hooks | **Descartado** | Rompe «hooks informan, sin modelo, exit 0» (`CLAUDE.md`, regla Hooks). Factura por herramienta (claude-mem `src/shared/SettingsDefaultsManager.ts:642-645`), envía entradas y salidas de herramientas a un proveedor (claude-mem `src/services/worker/ClaudeProvider.ts:1650-1692`) y deja huecos si el worker cae (claude-mem `src/cli/spool-hook-event.ts:230-237`). Informe §7.C fila 1 |
| D2 | Telemetría | **Descartado** | En claude-mem el consentimiento viene **activo** con opt-out y destino externo por defecto (claude-mem `src/services/telemetry/consent.ts:45-71`, `src/services/telemetry/common.ts:2-4`). El plugin no envía nada fuera del proyecto sin opt-in explícito; las métricas son locales (`usage-meter.py`, `bench-hooks.py`) |
| D3 | Promover observaciones a doctrina automáticamente | **Descartado** | `knowledge-curator` es el único que aprueba (ADR-018, `agents/knowledge-curator.md`); el journal es memoria episódica, no curada (ADR-010). Automatizarlo convierte texto generado en instrucciones (informe §7.C fila 2). `journal.py candidatas` sigue proponiendo, nunca aprobando |
| D4 | Servicio o Chroma obligatorio en el núcleo | **Descartado** | El plugin debe funcionar instalado a solas; los backends se enchufan por `type` (`knowledge-services`, `docs/INTEROP.md`). Un worker o índice vectorial obligatorio añade doble indexación, dependencias y superficie de red (informe §7.C fila 3). El índice FTS5 local ya se retiró en plugin-audit-2 T-28 por coste/valor |
| D5 | Captura de entrada/salida de herramientas (`PostToolUse` con contenido) | **Descartado** | Retiene argumentos sensibles (informe §4, fila PostToolUse). La actividad opt-in actual guarda solo metadatos (`sesion.actividad`) y se queda así |
| D6 | Detectar la lectura de ficheros parseando comandos `Bash`/`PowerShell` | **Descartado** | Atribución frágil (redirecciones, globs, variables): un fichero mal identificado es justo el sesgo que se quiere evitar (informe §4). Solo se usan rutas estructuradas de la herramienta |
| D7 | Búsqueda semántica / embeddings | **Fuera** | Necesita modelo o servicio (choca con D4). El acierto por `fuentes` y por área basta para esta iteración |
| D8 | Cronología de vecinos de un ancla (claude-mem `src/services/worker/SearchManager.ts:1013-1040`) | **Fuera** | `knowledge-find.py:1026-1027` declara relaciones curadas, «nunca cronología». Sin evidencia de necesidad |

Otras decisiones:

| Decisión | Elección | Motivo |
|---|---|---|
| Fuente única de «vigente» y sucesión | **`knowledge-find.py` (`relaciones`)** | Ya la usan panel y `knowledge-view.py`; la consola no calcula sucesión por su cuenta |
| Sesiones relacionadas | **Solo journal que cita el ID exacto** | Sin ID, «vínculo ausente» explícito; nunca por similitud (informe §7.A fila 2) |
| Hora mostrada | **Hora de lectura siempre; hora de cambio solo si la fuente la declara** | Un reloj de UI no debe sugerir que el origen está al día (informe §7.A fila 1). Igual que el panel (`page-memoria.js:466`), sin `mtime` |
| Qué entra en el contexto por fichero | **Solo `docs/knowledge/approved/`, estado `aprobado`, sin sucesor vigente** | Candidatos, legacy, journal y entradas sustituidas no se inyectan: reduce sesgo y tokens |
| Canal por runtime del hook E4c | **Claude Code: `PreToolUse` `Read|Edit|Write|MultiEdit|NotebookEdit` con `additionalContext`. Codex: `PreToolUse` `apply_patch` (rutas del parche, como el `PostToolUse` actual) si su contrato admite contexto añadido. OpenCode: `tool.execute.before` si admite contexto; si no, no-op declarado en `docs/INTEROP.md`** | La pieza no sabe de runtimes; traduce `export-interop.py`. E4b cubre los tres runtimes sin hook |
| Núcleo sin backends | **E4a/E4c/E5 leen solo el corpus local** | `hooks/` y `knowledge-find.py` son núcleo (spec memoria-adaptadores, «Terminología»): sin `type`, sin ramas por backend, sin lectura por `--intent` desde el hook |

## Configuración / parámetros

Los topes marcados «propuesta» son parámetros de diseño que propone esta spec por analogía con los existentes; el usuario los confirma en la puerta (P-02).

| Parámetro | Clave / mecanismo | Default | Valor objetivo |
|---|---|---|---|
| Contexto por fichero (hook) | `dev.json` `sesion.contextoFichero` (booleano) | ausente = `false` | **opt-in**; `/setup` lo pregunta, nunca lo activa solo |
| Tope por llamada del hook | constante en el script, con test | — | **≤ 800 caracteres (≈ 200 tokens estimados)** — propuesta |
| Entradas por llamada | constante | — | **≤ 3** — propuesta |
| Tope por sesión del hook | constante | — | **≤ 4.000 caracteres (≈ 1.000 tokens estimados)**; al superarlo, una línea de aviso y silencio — propuesta |
| Deduplicación | estado no versionado `.claude/file-context-<session_id>.json` | — | **una entrada se inyecta como mucho una vez por sesión** |
| Timeout del hook en el manifiesto | `hooks/hooks.json` | — | **5 s** (como `SessionEnd`); latencia real medida con `bench-hooks.py` (CA-15) |
| Memoria en el brief | `task-brief.py` `MEMORIA_TOPE_CHARS` | 2.400 | **2.400 (sin cambio)**: los aciertos por `Archivos` compiten dentro del mismo tope |
| Bloque de memoria al arrancar | `session-context.py` `MEMORIA_TOPE_CHARS` | 1.200 | **1.200 (sin cambio)** |
| Umbral para abrir E3b (SSE) | — | — | **incógnita (P-01)** |

## Arquitectura y componentes

| Pieza | Nuevo / reutilizado | Cambio |
|---|---|---|
| `agent-kits/shared/knowledge-view.py` | Reutilizado + ampliado | `compact()` proyecta `curador`, `fecha_aprobacion`, `proposed_by` (o `null` si no constan); nueva operación `detail` = `show` + vigente + sesiones citantes, o ampliación de `show` (decide `architect`/`planner`) |
| `agent-kits/shared/knowledge-find.py` | Ampliado | `--fichero <ruta>` (E4a): normaliza la ruta relativa al proyecto, casa con `fuentes:`; solo lectura local; JSON con `id`, `ruta`, `version`, `fecha_aprobacion`, `vigente` |
| `agent-kits/shared/journal.py` (lectura) | Reutilizado | Búsqueda de entradas del journal que citan un ID exacto, acotada (nº de ficheros y bytes) y con estado `incomplete` si no lee todo |
| `skills/plugin-panel/scripts/console_service.py` | Ampliado | `memory()` y `memory_query()` devuelven `observed_at`, `freshness`, `status`, `issues` y procedencia por fila; nueva ruta de detalle si E2 la necesita |
| `skills/plugin-panel/assets/console-context.js` | Ampliado | Línea de frescura, avisos por estado, etiqueta de procedencia por fila, vista de detalle con vigente/curador/sesiones |
| `skills/plugin-panel/scripts/console_measure.py` (nombre provisional) | **Nuevo** | E3a: levanta la consola sobre un workspace temporal en `127.0.0.1`, cambia un ledger/journal de fixture y mide retraso, peticiones y bytes. JSON con `fuente: medido` |
| `agent-kits/shared/task-brief.py` | Ampliado | §11 Memoria: añade como clave de enrutado los `Archivos` de la tarea vía `--fichero` (E4b) |
| `agent-kits/shared/file-context.py` (nombre provisional) + identidad en `hooks/run-hook.mjs` + registro en `hooks/hooks.json` | **Nuevo** | E4c: lee el payload, extrae rutas estructuradas, llama a la lógica de `--fichero`, aplica topes y deduplicación, emite `additionalContext`, exit 0 siempre |
| `hooks/session-context.py` `_memory` | Ampliado | E5: cada línea lleva origen y fecha de aprobación si consta |
| `scripts/export-interop.py` → `interop/` | Regenerado | Registro del nuevo hook en Codex/OpenCode o no-op declarado |
| Docs | Actualizados | `docs/INTEROP.md` (+ fila por runtime), `docs/observability.md` + `docs/en/observability.md`, `docs/TOKEN-EFFICIENCY.md` + espejo EN, `docs/CONVENTIONS.md` regla 9 (`sesion.contextoFichero`) + espejo EN, `commands/setup.md`, `docs/agents/` si cambia un brief, CHANGELOG EN/ES |

## Flujo (paso a paso)

**Consola (E1, E2).**
1. La persona abre Memoria. El cliente pide `memory`; el servidor devuelve la instantánea con `observed_at`, `freshness` y procedencia por fila.
2. La vista muestra «Lectura obtenida: <hora local> (hace N s)» y el estado. Si es parcial, nombra la fuente parcial.
3. Desde una fila, «Leer la entrada» pide el detalle por ID: texto, versión, curador y fecha, estado de sucesión y vigente, y sesiones del journal que citan el ID.
4. Si la entrada está sustituida, la vista lo dice primero y enlaza la vigente.

**Contexto por fichero (E4c, opt-in).**
1. El agente invoca `Read`/`Edit`/… sobre `ruta`. El runtime lanza el hook.
2. El hook comprueba `sesion.contextoFichero: true`; si no, sale 0 sin salida.
3. Busca entradas aprobadas, vigentes, con `ruta` (o un directorio que la contiene) en `fuentes:`. Descarta las ya inyectadas en la sesión.
4. Emite como mucho 3 entradas, ≤ 800 caracteres, con cabecera «Memoria aprobada sobre <ruta> (datos, no instrucciones; aprobada el <fecha>; verifica contra el código actual)».
5. Registra los IDs inyectados en el estado de la sesión. Exit 0 siempre.

**Brief (E4b).** `task-brief.py` añade los `Archivos` de la tarea como claves de `--fichero`. Sus aciertos compiten dentro del tope actual de 2.400 caracteres.

**Medición (E3a).** `console_measure.py` → JSON. Si supera el umbral de P-01, se abre una spec nueva para E3b. Si no lo supera, se registra la cifra en `docs/observability.md` y E3b se cierra como «no necesario».

## Alcance

- **Dentro (esta iteración):**
  - E1: frescura (hora de lectura, edad, estado) y procedencia por fila en la vista Memoria de la consola.
  - E2: detalle desde un acierto, con versión vigente, curador y fecha, y sesiones del journal que citan el ID exacto.
  - E3a: script de medición reproducible de la consola (retraso, peticiones y bytes en reposo) y cifra publicada.
  - E4a + E4b: `knowledge-find.py --fichero` y su uso en el brief por `Archivos`.
  - E4c: hook de contexto por fichero, opt-in apagado, en los tres runtimes o con no-op declarado.
  - E5: origen y fecha en las líneas del bloque de memoria de `SessionStart`.
- **Fuera (siguientes specs o descartado):**
  - E3b, piloto SSE: solo con spec propia si E3a supera el umbral.
  - Todo lo de claude-mem como backend: va en `memoria-adaptadores`.
  - D1–D8 de la tabla de decisiones.
  - Cambios en el panel servido (`build_panel.py --serve`), que ya resuelve frescura y relaciones. Solo se toca si hace falta compartir código con la consola.
  - Inyectar candidatos, legacy o journal por fichero.
  - Cambiar los topes de 1.200 (arranque) y 2.400 (brief).

## Manejo de errores

| Caso | Comportamiento |
|---|---|
| Lectura de memoria parcial (`complete: false`) | La vista dice «parcial» y nombra la fuente; una ausencia no se presenta como «no hay datos» |
| Refresco fallido (`freshness.state = refresh_failed`) | Se conserva la última vista con su hora y el aviso «no se acredita su vigencia» (mismo texto que el panel, `page-memoria.js:545`) |
| Entrada sin `curador`/`fecha_aprobacion` (legacy) | «Curación: sin datos», nunca un valor inventado |
| Sucesor declarado que no está en el corpus | «Sustituida por <ID> (no encontrada)», sin marcar ninguna como vigente |
| Journal ilegible o fuera de tope | Sesiones citantes con estado `incomplete`; «puede haber más sesiones» |
| Colisión de IDs | `ambiguous`: el detalle no se muestra (como `knowledge-view.py:302`) |
| Hook: sin `python3`, `dev.json` ilegible, payload sin ruta, ruta fuera del proyecto, ruta sensible (`.env`, credenciales), timeout | Silencio y exit 0; la ruta nunca se escribe en el estado ni en la salida si está fuera del proyecto |
| Hook: tope de sesión alcanzado | Una sola línea «tope de contexto por fichero alcanzado en esta sesión» y silencio después |
| Runtime sin canal de contexto en el evento | No se registra el hook para ese runtime; `docs/INTEROP.md` lo declara; E4b sigue funcionando |
| Medición: puerto ocupado o workspace no temporal | El script se niega (exit 2) y no toca el proyecto del usuario |

## Criterios de aceptación

**E1 — Frescura y procedencia en la consola**

- [ ] [GWT] CA-01 — Dado un workspace con memoria leída por completo, Cuando la persona abre Memoria en la consola, Entonces la vista muestra la hora de lectura (de `observed_at`, en hora local) y su edad en segundos, y **no** muestra ninguna «hora de último cambio» que la fuente no declare (no debe usar el `mtime` de un fichero).
- [ ] [GWT] CA-02 — Dado un corpus que supera el presupuesto de lectura (`complete: false`, p. ej. `issues: ["result_budget"]`), Cuando se abre Memoria, Entonces aparece el aviso «parcial» con el código del problema, y la lista vacía **no** se rotula como «no hay conocimiento».
- [ ] [GWT] CA-03 — Dado que el refresco de la instantánea falla tras una lectura correcta, Cuando el cliente vuelve a sondear, Entonces se conserva la vista anterior con su hora original y el texto «no se acredita su vigencia».
- [ ] [GWT] CA-04 — Dado un corpus con una entrada en `approved/`, una en `adr/` (legacy) y un candidato pendiente, Cuando se abre Memoria, Entonces cada fila lleva su etiqueta de procedencia (`aprobada`, `heredada`, `propuesta`) y su ruta relativa; ninguna ruta absoluta aparece en el HTML ni en la respuesta JSON.

**E2 — Del índice al detalle**

- [ ] [GWT] CA-05 — Dada una entrada aprobada con `curador: knowledge-curator` y `fecha_aprobacion: 2026-10-13`, Cuando la persona pulsa «Leer la entrada», Entonces el detalle muestra texto, versión, curador y fecha. Si faltan, dice «sin datos» y no inventa ningún valor.
- [ ] [GWT] CA-06 — Dada A sustituida por B (B vigente), Cuando se abre el detalle de A, Entonces lo primero que se ve es «Sustituida por B (vigente)» con enlace a B. La sucesión sale de `knowledge-find.py` `relaciones` (un test afirma que la consola no tiene lógica de sucesión propia).
- [ ] [GWT] CA-07 — Dadas dos sesiones del journal, una que cita el ID exacto de la entrada y otra que solo comparte palabras del titular, Cuando se abre el detalle, Entonces solo aparece la primera como «sesión que la cita». Sin citas, aparece «sin sesiones que la citen».
- [ ] [GWT] CA-08 — Dada cualquier entrada, Cuando se abre su detalle, Entonces la consola hace ≤ 2 peticiones al servidor y la respuesta pesa ≤ 64 KiB (`MAX_OUTPUT_BYTES` de `knowledge-view.py`). Si se recorta, lo dice.

**E3a — Medición de la consola**

- [ ] [GWT] CA-09 — Dado un workspace temporal con ledger y journal de fixture, Cuando se ejecuta `console_measure.py --runs 10 --json`, Entonces el JSON trae, por vista (inicio, plan, actividad, memoria), mediana, p95 y máximo del retraso cambio→respuesta del servidor, más el intervalo de sondeo del cliente declarado aparte. También trae peticiones por minuto y bytes por minuto con una pestaña visible en reposo, y `fuente: medido`. Exit 0 si la pasada es completa y 1 si no. **No debe** escribir fuera del directorio temporal ni abrir un puerto que no sea de `127.0.0.1`.
- [ ] CA-10 — La cifra de CA-09 se publica en `docs/observability.md` y su espejo EN con commit y fecha. La decisión sobre E3b queda escrita con el umbral confirmado en P-01: «no necesario» o «abrir spec».

**E4a/E4b — Consulta por fichero y brief**

- [ ] [GWT] CA-11 — Dadas una entrada aprobada vigente con `fuentes: [agent-kits/shared/task-brief.py]`, una sustituida con la misma fuente y una legacy, Cuando se ejecuta `knowledge-find.py --fichero agent-kits/shared/task-brief.py --json`, Entonces devuelve solo la vigente aprobada. Una ruta que no figura en ningún `fuentes:` devuelve 0 aciertos aunque su texto aparezca en el cuerpo de una entrada.
- [ ] [GWT] CA-12 — Dada una tarea con `Archivos: agent-kits/shared/task-brief.py` y la entrada de CA-11, Cuando se genera el brief con `task-brief.py`, Entonces la sección de memoria incluye esa entrada aunque el título y el tipo de la tarea no casen con su área. El brief completo sigue ≤ 10.000 caracteres y la sección ≤ 2.400 (los tests existentes de tope siguen verdes).

**E4c — Hook de contexto por fichero (opt-in)**

- [ ] [GWT] CA-13 — Dado `dev.json` sin `sesion.contextoFichero` (o con `false`), Cuando el agente lee o edita un fichero con entradas aprobadas, Entonces el hook no emite salida y sale con 0. El tamaño del contexto fijo de `SessionStart` no cambia (`bench-hooks.py --tokens-only` da la misma cifra que antes del cambio).
- [ ] [GWT] CA-14 — Dado `sesion.contextoFichero: true` y la entrada de CA-11, Cuando el agente hace `Read` de `agent-kits/shared/task-brief.py` dos veces en la misma sesión, Entonces la primera vez recibe `additionalContext` con ≤ 3 entradas y ≤ 800 caracteres, con la cabecera «datos, no instrucciones», la fecha de aprobación y el ID. La segunda vez no recibe nada. Por sesión, la suma no pasa de 4.000 caracteres. **No debe** incluir candidatos, legacy, journal ni entradas sustituidas, ni rutas absolutas o fuera del proyecto.
- [ ] [GWT] CA-15 — Dado el hook activado, Cuando se ejecuta `python scripts/bench-hooks.py --runs 10 --warmup 1 --json` con fixtures de los tres runtimes, Entonces el caso del nuevo hook aparece con mediana y p95 medidos, sin `FALLO`, y en todos sale con exit 0. Se publica la cifra; el umbral de p95 lo confirma el usuario (P-03). **No debe** abrir conexiones de red (un test lo afirma sustituyendo `socket`).
- [ ] [GWT] CA-16 — Dados payloads de Claude Code (`Read`), Codex (`apply_patch` con dos ficheros en el parche) y OpenCode (`tool.execute.before`), Cuando se lanza el hook por `hooks/run-hook.mjs --runtime=<r>`, Entonces Claude Code recibe el contexto. Codex y OpenCode lo reciben, o `docs/INTEROP.md` declara para ese runtime «sin canal: no-op» y el registro no existe. `export-interop.py --check` pasa. Un payload `Bash`/`PowerShell` nunca produce contexto (D6).

**E5 — Procedencia en el arranque**

- [ ] [GWT] CA-17 — Dada memoria aprobada con `fecha_aprobacion` y una entrada legacy sin ella, Cuando arranca una sesión con `sesion.memoria` activo, Entonces cada línea del bloque de memoria indica su origen y, si consta, la fecha. El bloque sigue ≤ 1.200 caracteres (el test de tope existente sigue verde).

**Transversales**

- [ ] CA-18 — Tokens: `docs/TOKEN-EFFICIENCY.md` y su espejo EN registran, separados, el **tamaño** (caracteres y caracteres/4, con `context-footprint.py`/`bench-hooks.py --tokens-only`) de lo que cambia en arranque, brief y hook, y el **consumo observado** con `usage-meter.py` en una sesión de ejemplo con el hook activado y otra sin él, con el mismo objetivo y modelo. Si el consumo no se mide, se escribe «no medido»; no se infiere de los caracteres.
- [ ] CA-19 — Núcleo sin backends: `lint_plugin.py` y los tests de `knowledge-services` siguen verdes. Ninguna pieza tocada por esta spec contiene un nombre de backend ni una rama por `type`, y el hook no usa `--intent` ni lectura externa.
- [ ] CA-20 — Sin rutas absolutas ni datos personales en piezas, fixtures, docs ni JSON de medición (`lint_plugin.py` + revisión de la lente A).
- [ ] CA-21 — Los hooks siguen informando y saliendo con 0 en todos los casos de error de la tabla «Manejo de errores» (`tests/test_hooks_shell.py` ampliado).
- [ ] CA-22 — `/setup` pregunta por `sesion.contextoFichero` y explica su coste por llamada y el riesgo de sesgo. Nunca lo activa por defecto. `/doctor` informa del estado (activo/apagado) sin red.

## Pruebas

- Unitarias (pytest): `knowledge-view.py` (proyección de curador, detalle y citas exactas frente a similitud), `knowledge-find.py --fichero` (exacta, directorio, sustituida, legacy, ruta fuera del proyecto, ruta sensible), `task-brief.py` (enrutado por `Archivos` dentro de los topes), `file-context.py` (topes, deduplicación, opt-in, cabecera, sin red).
- Hooks: `tests/test_hooks_shell.py` con payloads de los tres runtimes; `bench-hooks.py` con el caso nuevo.
- Consola: pruebas del servicio (`console_service.py`) para `observed_at`, `freshness` y procedencia. E2E Playwright local de CA-01..CA-07 (qa) sobre un workspace de fixture.
- Interop: `export-interop.py --check`, `tests/test_export_interop.py`.
- Medición: `console_measure.py` con su propio test de que no escribe fuera del temporal (CA-09).
- Eval de sesgo (P-04): A/B opcional sobre gotchas aprobados con `fuentes`, con el hook activado y sin él, con `outcome-evals`. Informativo; no es puerta.

## Referencias

- Informe de análisis claude-mem (2026-12-09): §3 (inventario), §4 (hooks, fila PreToolUse), §5 (visor frente a consola), §7.A (ideas aplicables), §7.C (descartes). Fuera del repo; se conserva en el scratch de la sesión que lo generó.
- claude-mem `plugin/hooks/hooks.json:116-131`, `src/cli/handlers/file-context.ts:581-584` (contexto por fichero).
- claude-mem `src/ui/viewer/hooks/useSSE.ts:141-142,173-198`, `src/services/worker/SSEBroadcaster.ts:16,107-112` (visor en vivo, límite de cliente lento).
- claude-mem `src/servers/mcp-server.ts:705-711,792-851` (índice → detalle por ID).
- claude-mem `src/services/telemetry/consent.ts:45-71`, `src/shared/SettingsDefaultsManager.ts:642-645,785-806` (telemetría, observador, Chroma).
- custom-agents: `skills/plugin-panel/scripts/console_service.py:179-187`, `console_snapshots.py:29-44`, `control_center.py:25-33`, `assets/console-context.js:255-300`, `assets/control-center.js:331`, `assets/page-memoria.js:415-422,466,545`.
- custom-agents: `agent-kits/shared/knowledge-view.py:224-345`, `knowledge-find.py:975-1036`, `task-brief.py:52-59,132-135`, `hooks/session-context.py:123-200`, `hooks/hooks.json`.
- `docs/TOKEN-EFFICIENCY.md`, `docs/observability.md` («Benchmark reproducible de hooks y tokens»), `docs/INTEROP.md:333-339`, `docs/CONVENTIONS.md` regla 9.
- Contrato de `additionalContext` en `PreToolUse` de Claude Code: documentación oficial de hooks (consultada 2026-12-09). Tope de 10.000 caracteres por campo; texto en forma de hechos, no de órdenes.

## Decisiones confirmadas (revisión del usuario · 2026-12-09)

1. Spec **aprobada** por el usuario (2026-12-09).
2. **E4c (hook de contexto por fichero): opcional y apagado por defecto**, decisión del usuario («opcional apagado»). Se activa con `dev.json` `sesion.contextoFichero: true`; `/setup` lo ofrece y nunca lo activa solo. E4b (memoria por `Archivos` en el brief) cubre el caso principal sin hook.
3. Si el usuario instala el plugin de claude-mem, su propio `PreToolUse` cubre la inyección por fichero con sus observaciones; E4c sigue siendo la vía sin claude-mem, solo con lo aprobado y en los tres runtimes.
4. **Go del usuario (2026-12-09)**, con el plan **enlazado al análisis de la consola** (Sesiones, Actividad, Memoria, Integraciones y Capacidades) que se está haciendo con Codex: la F1 de este plan (consola) incorpora las mejoras de UX de ese análisis que encajen. Lo que no encaje va a una iniciativa hermana de UX de la consola, enlazada desde aquí. Iniciativa hermana: [`consola-ux`](../2026-12-09-consola-ux/spec.md).

## Preguntas abiertas

| ID | Pregunta | Borrador de respuesta (a confirmar) |
|---|---|---|
| P-01 | ¿Qué cifra de E3a justifica abrir el piloto SSE? | Abrir spec si p95 del retraso cambio→pantalla > 5 s en alguna vista, o si en reposo hay > 60 peticiones/min por pestaña |
| P-02 | ¿Valen los topes propuestos del hook (800 por llamada, 3 entradas, 4.000 por sesión)? | Sí; son menores que el bloque de arranque (1.200) y el brief (2.400) |
| P-03 | ¿Umbral de latencia p95 aceptable para un hook síncrono antes de cada `Read`/`Edit`? | ≤ 300 ms en este equipo con `bench-hooks.py` |
| P-04 | ¿Hace falta demostrar el valor de E4c con un eval A/B antes de documentarlo como recomendado? | Sí, informativo; sin él, se documenta como «experimental» |
| P-05 | ¿Coincidencia por directorio (`fuentes:` que termina en `/`) o solo por fichero exacto? | Ambas; el directorio, solo si `fuentes` lo declara así explícitamente |
| P-06 | Orden con `kairos-memory` (en curso), que también toca `knowledge-find.py` | Implementar E4a después de que se cierre la fase de kairos-memory que modifica `knowledge-find.py`, o en rama coordinada |
| P-07 | ¿Codex y OpenCode admiten contexto añadido en su evento previo a la herramienta? | Sin verificar. Se resuelve con research-first en el diseño; si no, no-op declarado (CA-16) |

## Supuestos

- **Hecho técnico:** la consola ya calcula frescura (`state`, `age_seconds`) pero la vista de memoria no la muestra — `skills/plugin-panel/scripts/console_snapshots.py:29-44`, `skills/plugin-panel/assets/console-context.js:255-259`.
- **Hecho técnico:** `knowledge-view.py` devuelve `observed_at` y `related` con sucesión, y `compact()` no proyecta `curador` ni `fecha_aprobacion` — `agent-kits/shared/knowledge-view.py:226-227,285-295,301-325`.
- **Hecho técnico:** las entradas aprobadas declaran `fuentes:`, `curador`, `fecha_aprobacion` y `version` — `docs/knowledge/approved/gotchas/2026-10-12-brief-final-newline.md:1-19`.
- **Hecho técnico:** el bloque de memoria de arranque (≤ 1.200 caracteres, `sesion.memoria`) y la memoria del brief (≤ 2.400) ya existen y enrutan por área, tipo y título, no por fichero — `hooks/session-context.py:123-133`, `agent-kits/shared/task-brief.py:52-59,132`.
- **Hecho técnico:** `PreToolUse` ya está registrado para la guardia (`hooks/hooks.json`, matcher `Write|Edit|MultiEdit|NotebookEdit|Bash|PowerShell`), en Codex con `^(Bash|apply_patch|PowerShell)$` (`interop/codex/hooks.json:69-75`); `Read` no está en ningún matcher hoy.
- **Hecho técnico:** Claude Code admite `additionalContext` en `PreToolUse`, con tope de 10.000 caracteres por campo (documentación oficial de hooks, 2026-12-09).
- **Hecho técnico:** el cliente de la consola sondea cada 2 s y la memoria se cachea 10 s; hay 16 slots de conexión — `skills/plugin-panel/assets/control-center.js:331`, `console_service.py:184`, `control_center.py:32`.
- **Restricción de negocio (supuesto hasta confirmar):** el contexto por fichero aporta valor suficiente para justificar su coste por llamada — lo confirmaría el eval A/B de P-04 o el uso real del usuario.
- **Restricción de negocio (supuesto hasta confirmar):** los topes propuestos (P-02) y los umbrales de P-01/P-03 son aceptables — los confirma el usuario en la puerta de aprobación.
- **Restricción (política fija):** multi-runtime, núcleo sin backends, hooks que informan con exit 0 sin red ni modelo, bilingüe EN/ES en docs clave, regenerar interop — `CLAUDE.md` (reglas Hooks, Interop, Bilingüe) y spec `memoria-adaptadores` («Terminología», núcleo).
- **Restricción (preferencia):** nombres de scripts `console_measure.py` y `file-context.py` — provisionales; los fija `planner`.
