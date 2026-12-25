# Observabilidad — qué mide este plugin y cómo convive con monitores de sesión

[English](en/observability.md) · **Español**

Los hooks de turno y de cierre guardan siempre la sesión, también con `kairos-mem` instalado. La duplicidad se resuelve después, al crear la entrada del journal o al enviar la sesión a la memoria externa: `custom-agents` pregunta a `kairos-mem` por esa sesión (`kairos-mem status --session-id`, sin red) y la descarta solo si responde que ya la capturó.
También la descarta si `kairos-mem` tiene la captura apagada donde podría capturar: está habilitado en el cliente que hizo la sesión, y el proyecto es un repositorio git o tiene `.kairos/project.json` en la raíz. Si no se sabe qué cliente la hizo, la conserva.
Con cualquier otra respuesta, o si no contesta a tiempo, responde algo incompleto, no está instalado o es una versión anterior, la sesión se conserva: duplicar es mejor que perder.
Hace como máximo una pregunta por sesión y ejecución, solo si hay algo pendiente y `kairos-mem` está instalado. En el arranque hay 4 s para todas las preguntas, aparte del presupuesto de `replay`: cada una suele costar entre uno y dos segundos, y ese es el retraso que añade. Si quedan menos de 2 s, las sesiones restantes esperan al arranque siguiente y una línea dice cuántas son. La espera dura como mucho 3 días desde el cierre: pasados, una sesión sin turno para preguntar se guarda sin hacerlo. El registro de una sesión en espera no se purga por antigüedad. A demanda (`journal.py replay` o `recover`), cada pregunta tiene 5 s y no hay límite total.
Una sesión empezada sin `kairos-mem` y reanudada con él cuenta como capturada: los turnos anteriores a la reanudación se descartan con ella.

Que `kairos-mem` esté habilitado en el perfil y runtime actuales solo cambia lo que se muestra: al arrancar no se repite el resumen del journal y `/doctor` indica quién captura.
Claude Code exige la instalación y aplica en orden los ajustes de usuario, proyecto y proyecto local. No se leen los ajustes gestionados por la organización.
Codex lee `config.toml` con `tomllib`. OpenCode consulta `plugins` y `plugin` en `opencode.json` o `opencode.jsonc` del proyecto y de `$XDG_CONFIG_HOME/opencode` (por defecto `~/.config/opencode`).
Estos plugins se declaran en `skills/knowledge-services/backends/proveedores-sesion.json`.
El índice, el ledger, el conocimiento curado y los hitos siguen disponibles.

El launcher de `SessionStart` conserva la identidad `session-context.sh`, pero
ejecuta `session-context.py` sin Bash. Importa los servicios de journal, índice,
progreso y memoria en el mismo intérprete, conserva el orden y los topes del
contexto y fuerza `--ia no` durante replay. En Windows sigue usando el supervisor
y su cierre de procesos. La invocación directa del shell anterior permanece
disponible. El timeout se mantiene hasta completar su validación medida.

Esos servicios se cargan entre sí, y cada carga crea una instancia con su propio
estado. `code-memo.py` guarda en memoria el código compilado, así que cada fichero
se compila una sola vez por proceso y vuelve a compilarse si cambia. No escribe
ficheros `.pyc`. `SubagentStop` y el hook del ledger hacen lo mismo.

**Sin node.** Todos los hooks del plugin se lanzan con `node hooks/run-hook.mjs`: si `node`
no está en el PATH, cada hook da «command not found» (exit 127). No bloquea el trabajo, pero
no hay journal, índice de sesión, progreso en vivo ni guardias; `/doctor` lo avisa con su
arreglo (instalar node y reiniciar la sesión). El resto del plugin (comandos, agentes y
scripts de las puertas) solo necesita Python.


**Qué Python usa el launcher.** `CUSTOM_AGENTS_PYTHON`, si está definido, es el único
intérprete que se prueba: una ruta, o un nombre que se busca en el `PATH`. Si no, recorre el `PATH` (solo entradas absolutas) y acepta un
`python3`/`python` solo si es un fichero regular. En POSIX además exige el bit de ejecución;
en Windows, que no lo tiene, descarta el `python.exe` de un venv cuyo `home` de
`pyvenv.cfg` (una ruta local de unidad) consta que ya no tiene intérprete (saldría con
103, «No Python at»); ante cualquier duda —cfg ilegible, `home` UNC o relativo, un error
que no sea «no existe», como el `EACCES` de los alias de Microsoft Store— lo prueba. Uno que aun así no
arranca (intérprete del shebang ausente, imagen inválida) se descarta y prueba el
siguiente; un hook que arrancó y falló no se repite. En Windows, agotados los del
`PATH`, el respaldo es el intérprete que indica `py.exe -3`. Todos los intentos comparten
un plazo absoluto (el presupuesto del hijo): el tiempo de la búsqueda y de los que no
arrancan se descuenta y, agotado (también antes del primer intento), no se lanza ninguno.
Sin ninguno válido, el hook avisa por stderr y termina en
exit 0.

El marcador de documentación pendiente (`.claude/.confluence-pending`) se crea
directamente en el launcher Node para los tres runtimes, sin Python ni shell.
Conserva los filtros de `docs/` y excluye `docs/security-scan/` y `docs/confluence/`.
El marcador es un fichero vacío; entradas inválidas, enlaces observados y fallos
de escritura producen un diagnóstico sin bloquear la edición. Un fichero existente
con contenido se conserva y se avisa. La invocación directa del wrapper shell
antiguo sigue disponible como compatibilidad.

Los edits de un ledger usan un solo hook de validación y progreso. Lee y analiza
el ledger una vez y ejecuta un Python de negocio (más el supervisor en Windows).
Lint informa en cada llamada; el progreso idéntico se emite una sola vez bajo
cerrojo sobre `.claude/.progress-last.lock`, con actualización atómica de
`.claude/.progress-last`. Los wrappers separados siguen disponibles. El hook
solo consulta ledgers del proyecto y rechaza enlaces observados; si no puede
guardar el debounce, avisa y emite el progreso, que puede repetirse.
Los mensajes emitidos y la línea de progreso guardada pasan por el redactor
canónico, también cuando un título del ledger contiene una credencial.

El lector de memoria carga su detalle gobernado cuando el proyecto consumidor
tiene `docs/knowledge/`; la condición incluye tanto legado como approved y no
depende de un backend remoto. El journal, el contexto de código y la doctrina
de estimación del plugin conservan sus reglas propias. Sin esa carpeta se lee
solo el núcleo; con ella se leen núcleo y referencia, por lo que no se atribuye
ahorro de texto a ese segundo caso.

Dos preguntas distintas necesitan herramientas distintas:

| Pregunta | Herramienta | Qué obtienes |
|---|---|---|
| **¿Cuánto costó producir esto?** (una spec, un plan, la tarea T-03, la iniciativa entera) | **Este plugin** — `usage-meter.py` (kit shared) | Tokens reales medidos por artefacto/tarea, € (con `rates.json`), horas-IA derivadas por ratio calibrado, bloque `generacion:` en el frontmatter, sección **Coste de proceso** en `/roadmap-status --metrics`, calibración vía `/retro`. Es coste **con significado de negocio**: se imputa a Jira, entra en el presupuesto y calibra estimaciones futuras. |
| **¿Qué está haciendo el agente AHORA?** (sesiones en vivo, herramientas, subagentes, errores) | Un **monitor de sesión externo** — p. ej. [hoangsonww/Claude-Code-Agent-Monitor](https://github.com/hoangsonww/Claude-Code-Agent-Monitor) | Dashboard en tiempo real vía los hooks de Claude Code: actividad por sesión, kanban de agentes (Working/Waiting/Completed/Error), analytics de tokens por sesión, DAGs de orquestación de subagentes, notificaciones. Es **actividad operativa**, sin noción de iniciativa/tarea/€. |

Son **complementarios, no competidores**: el monitor no sabe qué es una iniciativa ni imputa a
Jira; el usage-meter no te enseña un dashboard en vivo de lo que el agente está tecleando.
Este plugin **no reimplementa** un monitor de sesión (servidor + UI + WebSockets es un producto
entero); si quieres esa vista, instala uno al lado.

**`duracion` vs. `duracion_reloj` en el JSON de `close`:** `duracion` es tokens facturables ÷ ratio
calibrado (la que usan dashboards, plantillas e imputación a Jira — nunca cambia de semántica);
`duracion_reloj` es aditiva y mide el reloj de pared (`fin − inicio`), útil para detectar sesiones
largas con poco token real (pausas, lectura) pero que **no** sustituye a `duracion` en ningún cálculo.

**Medición por runtime.** Ejecuta `usage-meter.py start --artefacto <clave> --runtime codex` y
`close` con la misma clave desde la raíz del proyecto. También puedes seleccionar `claude` u
`opencode`. `--runtime` prevalece sobre `CUSTOM_AGENTS_RUNTIME`. Si omites el
flag, `close` toma el runtime del marcador. La variable global sirve de respaldo
cuando ambos faltan. Claude Code es el valor predeterminado.

- Codex lee los eventos `token_count` de `CODEX_HOME/sessions` (por defecto,
  `~/.codex/sessions`). Al iniciar guarda el inventario de nombres, tamaños y
  marcas de archivo en `~/.cache/custom-agents/codex-usage-index/`, fuera del
  proyecto. Cada inicio poda los índices de ese medidor abiertos hace más de
  30 días sin cierre y los cerrados por última vez hace más de 30 días. Si
  falta la caché privada, el medidor guarda los marcadores y avisa de cobertura
  parcial. Al cerrar incluye el hilo activo
  (`CODEX_THREAD_ID`), los días de la ventana y los archivos nuevos o cambiados,
  incluso sesiones antiguas que crecen con el mismo `mtime`. Cuenta los eventos
  del `cwd` del proyecto entre inicio y cierre. Los cierres sucesivos devuelven
  totales acumulados. Si faltan datos para descartar sesiones históricas, el
  recibo avisa de cobertura parcial.
- OpenCode lee en modo de solo lectura la base SQLite local de la versión 2
  (`$XDG_DATA_HOME/opencode/opencode.db` o `~/.local/share/opencode/opencode.db`).
  Cuenta las respuestas completadas en la ventana para el directorio del proyecto.

La salida contiene contadores agregados. `--transcript-dir` permite indicar el directorio de
origen. Una ventana sin contadores queda como `fuente: estimado`, con aviso y tokens y horas
nulos. Si la base OpenCode falta o su formato no es compatible, la fuente es `no-disponible`.
Las ventanas simultáneas del mismo proyecto pueden compartir eventos.

**Límite de Claude Code con marcadores encadenados dentro de la tolerancia de 60 s.** El filtro de ventana de
`close` admite registros hasta 60 s antes de `inicio` (relojes de fichero vs. reloj de `start`). Si un
segundo marcador abre su `start` a menos de 60 s del `close` del primero, y el segundo `close` lee un
fichero de transcript que el primero **no** tenía en su snapshot de offsets, los registros de ese solape
se cuentan en AMBAS ventanas: no es una regresión (antes de la corrección de esta iniciativa se contaba
el transcript entero de nuevo, que era peor), pero sí una fuente de doble conteo en el caso concreto de
marcadores muy próximos en el tiempo sobre ficheros nuevos. Mitígalo espaciando `start`/`close` más de
60 s cuando encadenes tareas cortas, o interpretando `duracion_reloj` corto + `tokens_reales` alto como
señal de posible solape.

## Coexistencia de hooks (verificada)

- **Este plugin** registra hooks **no bloqueantes** (`hooks/hooks.json`) en tres eventos:
  `PostToolUse` (marcar `docs/` pendiente de Confluence, aviso de `ledger-lint` y **línea de
  progreso** sobre `tasks.md`), `SubagentStop` (estado de las iniciativas activas al terminar un
  subagente), `SessionStart` (índice de piezas del plugin + contexto de retoma al
  arrancar/retomar/compactar + última entrada del journal al arrancar/retomar, además de drenar la
  outbox de la captura durable), `UserPromptSubmit` (el estado mínimo del turno —decisiones y
  pendientes extraídos, contador y marca de actividad, nunca el texto— en un log no versionado,
  con opt-out `<private>` — también el checkpoint de la sesión) y `SessionEnd` (un
  envelope atómico en la outbox local; `SessionStart` lo materializa en una entrada de bitácora en
  `docs/knowledge/journal/`, con `decisiones`/`pendientes` extraídas de ese log). No interceptan
  ni modifican nada; **informan** (`systemMessage` / `additionalContext`), no deciden; siempre
  exit 0.
- **Agent-Monitor** registra sus propios hooks (envían eventos por HTTP a su servidor local).
- Claude Code ejecuta **todos** los hooks registrados para un evento: los de ambos conviven sin
  interferirse. Ninguno de los dos exige exclusividad ni reescribe la config del otro.
- Si el servidor del monitor está caído, sus hooks fallan **sin afectar** a los del plugin (y
  viceversa): cero dependencia mutua.

## Instalar ambos

1. Este plugin: ver [`INSTALL.md`](INSTALL.md) (marketplace o bundle en `.claude/`).
2. El monitor: sigue su README (servidor local + `install-hooks`). Sus hooks se AÑADEN a los
   existentes en la config de Claude Code; no borres los del plugin al instalarlo.
3. Comprobación rápida: edita un fichero bajo `docs/` — debe dispararse el aviso del plugin — y
   verifica que la sesión aparece en el dashboard del monitor.

SessionStart declara `timeout: 30` en `hooks/hooks.json` y en el manifiesto
regenerado de Codex. Cuando C-06 unifique el arranque en un solo Python se
revisará su bajada a 10 s. El launcher compartido conserva su presupuesto
interno de 20 s para contexto; el adaptador nativo de OpenCode también tiene
su propio límite de 20 s. El timeout de registro no amplía esos límites.
`UserPromptSubmit` invoca `journal-prompt.py` con `-I -S` (el módulo ligero de la
captura; `journal.py capture` sigue disponible y usa el mismo código): mantiene el log,
la redacción y los opt-outs sin cargar paquetes del consumidor ni las ~3.000 líneas de `journal.py`.

`knowledge-find.py` ya no mantiene índice SQLite (plugin-audit-2 T-28): cada
consulta recorre los ficheros de `docs/knowledge/` con la misma relevancia y no
escribe nada en `.claude/`. Los `knowledge-index.sqlite*` que dejaron versiones
anteriores siguen en `.gitignore`; el plugin no los borra y `/doctor` ya no los comprueba.

La barra de estado usa como máximo un Python aislado por refresco. Con los
metadatos de ledgers sin cambios sirve el segmento del roadmap desde
`.claude/statusline-cache` sin Python, y Bash pinta modelo, coste y contexto
directamente de la entrada (cambian en cada turno, así que ya no forman parte
de la clave). Si alguno de esos campos no tiene la forma simple que Python
imprimiría igual (un nombre con comillas o no ASCII, un número en notación
científica o por debajo de 0,0001), ese refresco usa Python como antes.
Cambios de ledgers, usage-state o scripts invalidan la caché; no guarda la
entrada JSON cruda.
Se respeta `CUSTOM_AGENTS_PYTHON`, se excluyen alias de WindowsApps y, sin
intérprete o ante un error, queda el modelo y exit 0. El formato y redondeo
siguen en Bash; no se necesita `jq`. El comando de `/setup` no cambia.

## Visibilidad en vivo (sin monitor externo)

Entre las dos preguntas de arriba hay una tercera, más modesta, que el plugin **sí** responde solo
con el ledger canónico: **¿cómo va la iniciativa ahora mismo?** Todo determinista
(`agent-kits/shared/progress-report.py`, con tests), sin prosa extra en los agentes:

| Momento | Mecanismo | Qué ves |
|---|---|---|
| Cada edición de un `docs/roadmap/*/tasks.md` | hook `PostToolUse` → `post-edit` (un solo launcher por edición: marca `docs/` y lanza `ledger-post.py`, lint + progreso; plugin-audit-2 T-24) | Una línea: `📋 <slug> · T-04/12 completadas (33%) · fase 2/4 «…» · en curso: T-05 … · IA real 1h 12m`. Si una tarea abierta declara `Bloqueada`, la línea añade desde cuándo, por qué y quién la desbloquea. Con debounce: si el estado no cambió, silencio. |
| Al terminar un subagente | hook `SubagentStop` → `subagent-progress.sh` (el launcher ejecuta `subagent-progress.py` en un solo Python, sin Bash) | Las mismas líneas, una por iniciativa `en-progreso` (solo si hay alguna). Con debounce: si es exactamente lo último que se mostró (`.claude/.progress-last-subagent`, propio: la línea del ledger no lo calla), silencio. |
| Al arrancar, retomar o tras compactar el contexto | hook `SessionStart` → `session-context.sh` | (1) **Índice de piezas** del plugin (`agent-kits/shared/skill-index.py`): 3 líneas de reglas de enrutado + una línea ≤ 110 caracteres por comando/skill/agente, generado DETERMINISTA desde los frontmatters, ≤ 45 líneas / ≤ 3.500 caracteres, con caché por hash en `.claude/.skill-index.cache`; es la respuesta a «la skill correcta no se disparó»: las descriptions solo se ven cuando Claude las busca, el índice las pone delante en cada arranque. En Claude Code, que ya enseña su listado nativo de skills, solo entran las 3 líneas de cabecera (`skill-index.py --solo-cabecera`, plugin-audit-2 T-20); Codex y OpenCode reciben el índice completo. Informativo (no fuerza nada); desactivable con `.claude/dev.json` `{"sesion": {"indice": false}}`. (2) Bloque ≤ 15 líneas del roadmap: iniciativas activas, tareas en curso, marcadores abiertos del usage-meter y «retoma desde la tarea en-progreso» (solo si hay algo activo). Va también en `compact` porque la compactación resume la conversación y puede perder el índice del arranque (guía oficial de hooks, «Re-inject context after compaction», verificada 2026-09-03). Total < 10.000 caracteres (tope del hook). Sin nada que decir, no inyecta nada. |
| En cada turno del usuario | hook `UserPromptSubmit` → `user-prompt-capture.sh` (`async` en Claude Code: el turno no lo espera; plugin-audit-2 T-24) | Nada en pantalla (en este evento el stdout se inyectaría como contexto y un exit 2 borraría el prompt: el hook nunca emite y siempre sale 0): `journal-prompt.py` redacta los secretos evidentes, quita los correos, la carpeta personal y el nombre de usuario (el journal se versiona), acota el turno y extrae **en memoria** sus decisiones y pendientes; a `.claude/session-prompts-<session_id>.log` solo llega una línea JSON por turno con `ts`, `id`, `decisiones`, `pendientes`, el cliente (`runtime`) y, si es seguro, `transcript` — **nunca el texto del turno** (auditoria-astra T-13, decisión del 2026-11-24). **No versionado** (`capture` siembra `.claude/.gitignore` con `session-prompts-*`), `0600`, cerrojo entre turnos solapados, topes por turno/fichero y purga a 30 días (salvo la sesión que aún espera su entrada, si la captura sigue activa); la entrada confirmada del journal retira los registros que integró y los logs anteriores a T-13 (con el texto) los convierte `recover` (o la escritura de la entrada de esa sesión) en su sitio, con ids aleatorios que quedan escritos en el log (nunca derivados del texto: `captura_hasta` se versiona), sin tocar su mtime y solo tras confirmar el reemplazo; sin conversión confirmada no se escribe la entrada y se reintenta. Opt-out por turno: `<private>` en cualquier parte (el log no se toca y ese turno tampoco sale de la transcripción). Opt-out por proyecto: `dev.json` `{"sesion": {"captura": false}}` (no se captura; los logs se siguen convirtiendo y purgando a 30 días) o `journal: false`/`{"activo": false}` (sin journal nadie consume el estado: `capture`, `recover` y `replay --con-recover` **borran** los logs de captura, heredados con texto incluidos). Solo en proyectos con rastro del plugin. `hooks.json` declara `timeout: 5` (default oficial 30). |
| Cuando el runtime emite el cierre | hook `SessionEnd` → `session-journal.sh` (exec form, `timeout: 5`) | El launcher invoca `journal-capture.py`: escribe solo un **envelope atómico** (≤ 64 KiB, identidad determinista, sin materializador/git/IA/red) en la outbox local. El benchmark in-process mide la operación, excluyendo arranque y presupuesto nativo; no demuestra la latencia total del hook. |
| Al arrancar/retomar/compactar | hook `SessionStart` → `session-context.sh` (además de lo de la fila de arriba, `SessionEnd`) | **Reconciliación presupuestada** (T-05): `journal.py replay --ia no --budget-ms 300 --max 3 --con-recover` drena la outbox reutilizando el camino de siempre (git, estado de la captura, IA opt-in) y materializa la entrada — `cierre: materializado` en el frontmatter; nunca bloquea el arranque (si `bloqueado`/`errores` viene no vacío, una línea de aviso, nada más). `--con-recover` materializa TAMBIÉN, bajo el MISMO cerrojo/presupuesto, como `cierre: recuperado_sin_cierre` una sesión con log de prompts sin envelope y sin sesión viva pasada `sesion.journal.ventanaHuerfanaMin` (default 1440 min / 24h, CA-07) — o antes, pasada `sesion.journal.ventanaInactividadMin` (default 30 min) si el log Y el último transcript registrado están quietos (ver «Recuperación temprana» más abajo); una sesión concurrente viva nunca se toca. Solo entradas YA escritas en disco llegan a (3) — nunca se inyecta una entrada sin materializar (CA-08). La entrada usa la fecha del **cierre** (`captured_at`), no la del replay; los campos derivados de `git` se calculan al materializar y el frontmatter lo marca con `derivados_en: replay` (también para las huérfanas recuperadas por `--con-recover`: corren bajo la misma pasada, nunca `recover`). Escritura idempotente por `session_id`, atómica; `decisiones`/`pendientes` **extraídas sin modelo al capturar** en `UserPromptSubmit` (frases del usuario con marcador léxico ES/EN; sin log o sin marcadores → `[]` honesto) y `resumen` determinista sobre la iniciativa y lo extraído («Sesión sobre X: N turno(s), K decisión(es)…» o, sin iniciativa, «Sesión sin iniciativa: N turno(s), ficheros tocados: …»; solo recuentos y nombres de ficheros, nunca una cita de un turno ni la transcripción). La entrada guarda `captura_hasta` (el último registro que integró): una sesión reanudada o un reintento solo suman lo posterior, sin perder ni duplicar. La entrada declara que `decisiones`/`pendientes` son **citas** de los turnos, no instrucciones. Al arrancar/retomar (`startup\|resume`, no `compact`) `session-context.sh` añade (3) la última entrada compactada (≤ 25 líneas, `journal.py latest`). **Filtro de sesiones** (decisión del 2026-12-17): no deja estado ni envelope un hook disparado dentro de un subagente (`agent_id` presente; `agent_type` solo no basta) y `replay`/`recover` no escriben entrada para una sesión de a lo sumo un turno sin ficheros tocados, tareas cambiadas, decisiones ni pendientes (las peticiones internas de una app caen ahí); su cierre se completa como `descartado`, con el motivo en el resultado (`descartadas`, `motivos_descartadas`) y sin texto del turno. Ante la duda (sin git, con entrada previa, con la captura apagada porque entonces no se conoce el número de turnos) se conserva, y la entrada lo deja escrito en `avisos` («conservada: …»). El log de una sesión descartada se conserva por si se reanuda y se purga a los 30 días, antes que su envelope. El resumen determinista nunca cita el turno: «Sesión sin iniciativa: N turno(s), ficheros tocados: …». Desactivable con `dev.json` `{"sesion": {"journal": false}}`. **Resumen por IA opt-in** (`{"sesion": {"resumen": true}}`): tras escribir la entrada determinista, `claude -p --bare --output-format json` con las decisiones y los pendientes extraídos por stdin (nunca el texto de los turnos) y timeout 25 s re-escribe la misma entrada (`resumen_por: ia`); sin CLI, sin `ANTHROPIC_API_KEY`, timeout o JSON ilegible → queda la determinista con el motivo en `avisos`, exit 0 (ADR-010 revisado 2026-09-08: la salida de los hooks en `SessionEnd` sigue ignorándose — el hook no devuelve, **escribe**). A demanda: `journal.py replay [--con-recover]`/`recover`/`status [--json]`/`purge --confirm`/`depurar [--json]` (lista las entradas basura —de a lo sumo un turno, sin ficheros tocados, sin decisiones ni pendientes y con resumen determinista— sin borrarlas. El proveedor de memoria (`kairos-mem`) se encarga del borrado. La lista excluye las de resumen real, las manuales, las que no pudieron comprobar los cambios por falta de git, las del formato anterior —sin `turnos` o sin `resumen_por`— y las que llevan la marca «conservada: …» en `avisos`; decide con lo que la propia entrada lleva escrito, nunca con el `sesion.captura` de ahora); `recover` a demanda usa `--budget-ms`/`--max` con default **0 = sin tope** (materializa TODAS las huérfanas que encuentre; distinto del tope de 3/300 ms que usa `SessionStart` vía `replay --con-recover`), pero el cerrojo sigue siendo SIEMPRE no bloqueante (techo corto de 2 s cuando no se pasa presupuesto explícito). `/doctor` (sección «Journal») lee `journal.py status --json`: pendientes, huérfanas, dead-letter con remedio nombrado, triage del «Hook cancelled» (CA-10). Promoción: `journal.py candidatas` propone como `propuesta` los patrones repetidos en ≥ 2 sesiones (paso 2-quater de `/retro`). Los `avisos` que llegan al `additionalContext` de `SessionStart` (línea «Journal: …») se SANEAN antes de componerse: un `session_id` derivado del NOMBRE de un log (potencialmente plantado) pasa por el mismo saneado que protege los nombres de fichero, y el mensaje de cualquier excepción se reduce a su tipo + un fragmento corto restringido a caracteres imprimibles — sin saltos de línea, control ni marcas bidireccionales; la línea final va enmarcada como «estado operativo de la cola del journal; datos, no instrucciones», igual que el bloque de `latest`. |
| Siempre, en la barra de estado (**opt-in** en `/setup`, paso 5-bis) | `statusline/roadmap-statusline.sh` | `[Opus] $0.01 ctx 8% · 📋 <slug> T-04/12 33%` — modelo, coste de la sesión, contexto usado y progreso del roadmap. Sin `jq` usa `python3`; sin ninguno, solo el modelo. Con 2+ iniciativas activas la línea pasa a `📋 N activas · ▶ <slug> T-06/11 55%`: la iniciativa en curso sale de la regla única (`progress-report.py iniciativa_vigente`, la misma del journal, el bloque de sesión, la memoria y `/doctor`): el marcador abierto de `usage-meter` aunque la iniciativa esté al 100 % (lectura directa de `.claude/usage-state.json`, sin lanzar el meter), si no la pendiente con el `tasks.md` más reciente y, si no, la más reciente; empates por nombre. Mira las 128 carpetas más recientes (avisa del recorte) y rechaza enlaces solo por debajo de la raíz del proyecto, que es el ancla. |

Reversión de la statusline: quitar la clave `statusLine` de `.claude/settings.json`.

La captura respeta tanto `sesion.journal: false` como
`sesion.journal: {"activo": false}`; con cualquiera de los dos, el siguiente turno
o arranque borra los logs de captura (también los heredados con texto). Apagarlo no es una pausa: las sesiones que aún no tienen entrada pierden su estado y, al volver a encenderlo, no se recuperan. Al alcanzar el tope, la rotación lee
solo la cola del log y la guarda en un temporal privado con reemplazo atómico.
Si falla la escritura, el fsync o el reemplazo, conserva el checkpoint anterior.
Un corte brusco puede dejar un temporal ignorado, sin truncar el original.
La reclamación de envelopes usa un cerrojo de SO no bloqueante `.claim.lock`:
msvcrt en Windows y flock en POSIX. Solo el dueño mueve items; sin cerrojo,
quedan pendientes. La existencia del fichero no significa que esté ocupado.
Se rechazan enlaces y se comprueba la identidad del descriptor antes de
bloquearlo. Un fallo de la transacción se comunica al llamador para su
diagnóstico; no se confunde con una cola vacía.
Las salidas CLI de `journal.py write` e `index` usan rutas relativas con `/`
también en Windows.

El timeout declarado de 5 s no demuestra que un hook de plugin Claude
disponga de ese tiempo: el presupuesto de cierre es 1,5 s por defecto y los
timeouts de plugins no lo amplían. Los números del benchmark in-process no
incluyen el arranque del launcher/runtime. El despacho y tiempo total deben
comprobarse por runtime antes de atribuir una garantía nativa de captura.
[Contrato oficial de SessionEnd](https://code.claude.com/docs/en/hooks#sessionend-input).

El launcher ejecuta la captura con Python aislado (`-I -S`) y el helper
canónico `journal-capture.py`; `journal.py capture-end` reutiliza ese escritor.
Así, el cierre no carga el materializador ni depende de paquetes de Python
del consumidor. El trabajo hijo dispone de 800 ms en Claude, 2.200 ms en
Codex y 8.000 ms en OpenCode, seleccionados por un argumento literal del adaptador. Al
agotar el tiempo, el launcher termina su árbol de procesos y espera el cierre;
el log de prompts retenido permite `recover`.

En Windows, `runtime-supervisor.py` incorpora el intérprete a un Job Object
antes de ejecutar el negocio. El handle no heredable pertenece a Node:
terminar solo el launcher cierra el job y alcanza los descendientes aunque
Python ya haya salido. Un fallo de contención omite el hook con aviso. Si al
terminar el negocio el job solo contiene al supervisor, este lo marca en su código
de salida y el launcher no lanza el segundo Python de `close` (no queda nada que
cerrar; con un descendiente vivo la limpieza sigue igual).
En POSIX, el adaptador posee el grupo del launcher; la limpieza comprueba
esa propiedad, detiene y termina sus miembros hijos y conserva vivo al dueño.
Los demás lanzamientos usan su propio grupo. La confirmación de cierre tiene
un límite adicional de 500 ms y no garantiza planificación inmediata del SO.
El helper `close` carga solo lo necesario para confirmar el Job Object. Los
ejecutores `runpy` y `subprocess`, y el serializador `json`, se cargan en las
operaciones que los usan, para no gastar el plazo de limpieza en inicializarlos.
[Contrato de Job Objects](https://learn.microsoft.com/en-us/windows/win32/procthread/job-objects).

La prueba headless del payload supervisado de Claude 2.1.287 conservó contexto,
UTF-8 y envelope sin aumentar su presupuesto, comprobado al observar la
salida del proceso padre. Su log nativo confirma `SessionEnd` con status 0;
el stream no emite respuesta para ese evento. El arranque del SO queda fuera del
deadline interno: no se garantiza menos de 1,5 s en todos los equipos.
[Evidencia y límites](roadmap/2026-10-07-catalog-capabilities/claude-hook-evidence.json).

**Recuperación temprana por inactividad.** En Windows la captura de `SessionEnd`
no cabe en ese presupuesto (arrancar el launcher ya lo supera), así que la
sesión suele quedar huérfana: hay log de prompts, pero ni envelope ni entrada.
Con la ventana de 24 h, el arranque siguiente no la veía hasta un día después.
Por eso `journal.py capture` guarda en cada turno del log local (no versionado)
la ruta del transcript, solo si pasa `_transcript_seguro`: absoluta,
`<session_id>.jsonl`, sin symlink y bajo `~/.claude/projects` o
`$CLAUDE_CONFIG_DIR/projects`. `recover` lee la cola acotada del log, toma la
última ruta y hace un `stat`. Si el transcript y el log llevan más de
`sesion.journal.ventanaInactividadMin` sin cambiar (default 30, mínimo 1), la
sesión se recupera ya. Sin transcript válido rige la ventana de 24 h. La sesión
que arranca nunca se toca. La entrada recuperada guarda `log_hasta` (mtime UTC
del log usado; nunca la ruta del transcript). Si la sesión sigue y el log cambia
después, la próxima pasada la vuelve a recuperar y sobrescribe esa misma
entrada. Una entrada `materializado` nunca se reabre ni se degrada.

### Contrato de garantías de la captura durable de `SessionEnd`

`SessionEnd` deja un envelope atómico; `SessionStart` (o `journal.py replay`/`recover` a demanda)
hace la materialización real. La tabla dice qué garantiza CADA forma de terminar la sesión — y qué
**no** garantiza nadie:

| Forma de salida | Garantía |
|---|---|
| Runtime emite `SessionEnd` y la captura termina | Envelope durable en la outbox; journal materializado en el siguiente `SessionStart` o a demanda (`journal.py replay`). Cada forma de salida necesita prueba nativa por runtime. |
| Ctrl+C / terminal cerrada / proceso muerto antes de que corra el hook | Recuperación hasta el **último turno capturado** por `UserPromptSubmit` (su estado mínimo es el checkpoint): `journal.py recover` la materializa como `cierre: recuperado_sin_cierre` pasada la ventana (`sesion.journal.ventanaHuerfanaMin`, default 1440 min / 24h), o pasada `sesion.journal.ventanaInactividadMin` (default 30 min) si el log y el último transcript registrado no cambian; si la sesión sigue después, la misma entrada integra los turnos posteriores. |
| Ctrl+C con el envelope ya escrito | Igual que una salida normal: el aviso `Hook cancelled` del runtime es cosmético (la entrada ya existe o está en la outbox) — `/doctor` lo distingue de una pérdida real (CA-10). |
| Disco lleno / permisos al capturar o al materializar | Error verificable (`journal.py status`: `durabilidad`/`permisos` `degradada(os)`, o el item queda en `dead-letter/` con causa), nunca un éxito falso; el resto de la cola sigue procesándose. |
| Envelope corrupto (JSON venenoso, esquema no soportado, campos fuera de forma) | `dead-letter/` con causa estructurada; no bloquea a los demás (`journal.py replay --reintentar-dead-letter` para recuperarlo tras corregir la causa). |
| Sesión concurrente todavía viva (otra terminal con el mismo `session_id`) | Nunca se trata como huérfana, aunque su log de prompts lleve más tiempo del de la ventana sin actividad nueva. |

**Lo que esto NO garantiza** (fuera de alcance, spec `session-end-durable-capture`): los últimos
milisegundos ante un `SIGKILL` que mate el proceso ANTES de que corra cualquier hook (nada puede
capturarse si el hook nunca llega a ejecutarse); que dos `replay`/`recover` concurrentes sobre el
MISMO proyecto avancen en paralelo (un cerrojo no bloqueante los serializa: el segundo espera su
turno bajo presupuesto o dice `bloqueado: true` y sigue con el arranque); ni sustituir a `git` como
fuente de verdad — un envelope nunca ejecuta git (CA-01): los campos derivados de `git`
(`ficheros_tocados`, `tareas_cambiadas`) se calculan al MATERIALIZAR (`replay`), nunca en el cierre.

**Campos nuevos del frontmatter de una entrada** (`docs/knowledge/journal/AAAA-MM-DD-<slug>.md`):

| Campo | Significado |
|---|---|
| `cierre` | `materializado` (envelope + verificación vía `replay`) · `recuperado_sin_cierre` (sin envelope; reconstruida desde el log de prompts vía `recover`) · `dead_letter` (solo visible en la cola, `journal.py status`: nunca llega a ser una entrada). |
| `materializado_en` | Instante ISO-8601 UTC en que `escribir_sesion` escribió la entrada — normalmente DESPUÉS del cierre real de la sesión (`replay` puede correr sesiones más tarde). |
| `derivados_en` | `replay`: los campos que dependen de `git` (`ficheros_tocados`, `tareas_cambiadas`) describen el estado del repo AL MATERIALIZAR, no al cerrar la sesión — CA-01 prohíbe ejecutar git en el teardown, así que no hay otra fuente posible. Las huérfanas recuperadas por `--con-recover` también llevan `derivados_en: replay` (corren bajo la misma pasada). |

Medición (CA-02): `python3 scripts/bench-session-end.py --iterations 30 --assert-p95-ms 100
--assert-p99-ms 300` reporta DOS números con procedencia distinta (gap 71 de la revisión tramo 2):

- `p50_ms`/`p95_ms`/`p99_ms`/`max_ms`/`mean_ms` — las que se ASSERTEAN — son IN-PROCESS: `journal.py`
  se importa una vez y `capture_end(...)` se cronometra directamente (3 iteraciones de warm-up
  descartadas), sin el coste fijo del arranque del intérprete. Cada iteración medida comprueba
  además que dejó un envelope de verdad (si no, `FALLO: la captura no escribió nada`).
- `e2e_p50_ms` — SOLO informativo, nunca se assertea — es un puñado de subprocesos reales `python3
  journal.py capture-end` (CLI de compatibilidad, con arranque de Python incluido; excluye el
  launcher Node y el presupuesto nativo). Un `subprocess.TimeoutExpired` ahí produce un `FALLO`
  estructurado (exit 1), no un traceback.

`ci.yml.MANUAL-COPY` lo ejecuta con los umbrales de CA-02 en cada build, sobre los números
in-process.

### Prefiltro de la guardia nativa

`run-hook.mjs` comprueba el mapa generado `native-roles.json` antes de buscar
Python. Con un mapa válido y una identidad nativa ausente o no protegida, termina
con el mismo resultado de continuación sin arrancar Python. La comparación es
exacta: `agent_type` en Claude/Codex y `agent` en OpenCode; no acepta prefijos,
normalizaciones ni identidades tomadas de los argumentos de herramientas.

Las identidades protegidas y los mapas, codificaciones o payloads dudosos pasan
al evaluador Python. La entrada se limita a 64 KiB, como el evaluador, y la lectura
y evaluación comparten el presupuesto con reloj monotónico. El prefiltro no emite
denegaciones; las decisiones de política siguen en Python.

El adaptador persistente de OpenCode relee el mapa por invocación. Un mapa
inválido deja llegar al diagnóstico del evaluador; no se conserva una selección
obsoleta de identidades. La validación del mapa está replicada de forma declarada
en `copias.json`, con igualdad de bytes y paridad con los roles protegidos de Python.

La medición del launcher incluye el arranque de Node. Evitar procesos Python no
implica una reducción fija de latencia total. La comparación local de T-02 y el
control de arranque están en la carpeta de pruebas de `plugin-optimization`.

### Cómo comprobar los hooks en una sesión real

Los hooks tienen suite automática (`tests/test_hooks_shell.py`: cada `hooks/*.sh` lanzado con `bash`
sobre un proyecto temporal, contrato JSON, debounce, degradación sin `python3`, exit 0). Lo que la
suite **no** puede probar es que Claude Code los registre y muestre; eso se comprueba a mano tras
instalar o actualizar el plugin, en tres pasos (anota el resultado real, no el esperado):

1. **Línea de progreso.** Con una iniciativa `en-progreso`, edita su `docs/roadmap/<slug>/tasks.md`
   (marca un criterio, por ejemplo) → debe aparecer la línea `📋 <slug> · T-XX/N …` como mensaje del
   sistema. Repite la misma edición sin cambiar el estado → silencio (debounce).
2. **Contexto de sesión.** reanuda la sesión (`claude --resume`, `/clear` o espera a una compactación; el matcher es `startup|resume|clear|compact`, como en Codex; el journal solo se cita en `startup|resume`) → entran como contexto el
   índice de piezas (`Plugin custom-agents — índice de piezas…`, bloques Comandos/Skills/Agentes; en Claude Code solo
   la cabecera, `Plugin custom-agents — sus comandos, skills y agentes ya están en el listado nativo…`) y el bloque de
   `progress-report.py session` (iniciativas activas, tarea en curso, «retoma desde…»; las que están al 100 % van en una línea «N al 100 % pendientes de cierre: /retro <slug>»; si ya tienen retro, «… falta el cierre: roadmap-sync.py docs/roadmap/<la carpeta real> --cerrar» (o, si `--cerrar` lo rechazaría —ledger > 256 KiB, casillas `C-NN` abiertas…—, «… cierre bloqueado: <carpeta>: <motivo y remedio>», nunca un comando que falla, T-43), y si el roadmap va atrasado, «Roadmap desfasado: …» (un ledger sin tareas `### T-XX` o no verificable no cuenta: solo avisa, T-43) —con «N con tarea reabierta» si qa reabrió una, y una línea «Cierre olvidado (retro hecha): roadmap-sync.py docs/roadmap/<carpeta> --cerrar» por cada cierre olvidado— o, con el plazo vencido, «Roadmap: comprobación de desfases omitida por plazo» — solo aviso, el hook no escribe; la comprobación mira las 128 carpetas más recientes y reutiliza por firma una caché privada del usuario, fuera del proyecto (`~/.cache/custom-agents/roadmap-sync/`; `$XDG_CACHE_HOME` en POSIX, `%LOCALAPPDATA%` en Windows; directorios 0700 propios y sin enlaces, fichero regular acotado; sin ese directorio, sin caché) —el bloque no cambia ningún fichero del proyecto—); con nada activo solo entra el
   índice, y con `dev.json` `sesion.indice: false` solo el roadmap. Prueba de activación: pide algo que case con una
   skill sin nombrarla («revísame este diff») y comprueba que la invoca.
3. **Hook de guardia del implementer.** Como `implementer` (p. ej. `@implementer …`), intenta escribir
   `docs/roadmap/<slug>/spec.md` → debe llegar el **deny** con la razón («solo toca tasks.md…»);
   escribir `tasks.md` o `docs/roadmap/README.md` debe pasar.

Si algún paso no ocurre: `python3 scripts/lint_plugin.py` (commands de `hooks.json` existentes y
ejecutables), `python3 -m pytest -q tests/test_hooks_shell.py` (lógica de los hooks) y, si ambos están
en verde, el fallo está en el registro del hook en Claude Code (versión, `${CLAUDE_PLUGIN_ROOT}`), no
en el plugin.

**En la CI, de forma automática (opcional):** el paso 1 lo cubre el workflow `headless.yml`
(`headless.yml.MANUAL-COPY` → `.github/workflows/headless.yml`; `workflow_dispatch` + lunes 06:00 UTC).
Solo corre si el repo tiene el secret `ANTHROPIC_API_KEY` (los secrets no pueden ir en un `if:` directo:
se pasan a `env` del job y cada paso comprueba `env.ANTHROPIC_API_KEY != ''` — docs.github.com, verificado
2026-09-03); sin secret termina en verde con un aviso. Lanza `claude -p --bare --plugin-dir . --output-format
stream-json` sobre una copia de `evals/fixtures/project/` pidiendo editar el ledger `demo`, y da por
probados los hooks cuando (a) el `system/init` del stream lista el plugin en `plugins` y (b) existe el
**fichero-testigo** `.claude/.progress-last` que escribe `hooks/progress-line.sh` — la evidencia es el
fichero, no un `systemMessage` en la salida, porque la doc de stream-json solo documenta eventos
`hook_started/hook_progress/hook_response` para hooks `SessionStart`/`Setup` y no garantiza que el
`systemMessage` de un `PostToolUse` aparezca. Como la doc tampoco dice si `--bare` ejecuta los hooks de un
plugin cargado con `--plugin-dir`, si con `--bare` el plugin carga pero no hay testigo el job repite SIN
`--bare` y deja constancia (`::warning::`) de en qué modo hubo evidencia. Los pasos 2 y 3 siguen siendo
manuales (una sesión interactiva). Detalle del job: `evals/README.md`.

## Transiciones de tareas en la consola

El tablero consulta `tasks.md` y la vista **Actividad** muestra los traspasos del
plugin con tarea, estado anterior y nuevo, runtime, rol, fuente y hora de
registro. Un runtime sin identificar se muestra como desconocido. El historial
local conserva hasta 128 cambios de las últimas 24 horas. Los eventos describen
cambios ya registrados. La captura de herramientas sigue siendo opt-in.

El hook posterior a la edición avisa si detecta un cierre con gaps, una revisión
abierta con una tarea en marcha o un marcador cerrado en una tarea en marcha.

## Agentes en vivo: captura de herramientas (opt-in)

El panel servido (`/plugin-catalog --serve`) tiene una página **Agentes en vivo** que responde, de forma
acotada y local, a la pregunta que antes solo cubría un monitor externo: qué herramientas ha usado cada run.
Es **opt-in** y **informativa**: no decide nada ni sustituye a un monitor de sesión.

| Qué | Cómo |
|---|---|
| Activarla | `{"sesion": {"actividad": true}}` en `.claude/dev.json` (sin sustituir el resto de la configuración). Ausente, `false`, ilegible, mayor de 64 KiB o con JSON inválido = desactivada. |
| Qué se registra | Un evento por herramienta terminada: hora, herramienta, resumen del argumento (≤ 160 caracteres, lista blanca por herramienta, redactado y anonimizado), `T-XX` si se pudo atribuir, duración y resultado (`ok`/`error`). Nunca contenido de ficheros, salidas, prompts, chain-of-thought ni rutas absolutas. |
| Atribución a una tarea | Solo por el comando exacto del medidor (`usage-meter.py start\|close --artefacto <slug>/T-XX`) en un evento Bash/shell; un `T-07` en un commit, un grep o un prompt nunca atribuye. Un evento a menos de 5 s de un cambio de ventana queda «sin atribuir». |
| Coste | Los grupos `PostToolUse` y `PostToolUseFailure` de `agent-activity` son `async`: 0 ms síncronos añadidos en Claude Code y Codex (excepción: las herramientas MCP de Codex, que el runtime ejecuta en síncrono; ahí el almacén hace un único intento sin espera). Sin el opt-in, el launcher Node sale antes de arrancar Python: unos 80 ms en segundo plano (medido el 2026-10-20 en Windows, p50 78 ms). En OpenCode el adaptador no espera al proceso hijo. |
| Topes | Historial de 500 eventos o 256 KiB (lo que llegue antes) y 24 h; al superarlo se descarta el más antiguo y se cuenta en `recortado`. Una entrada de más de 2 MiB no se lee: solo suma `descartados_por_tamano`. |
| Esperas | Un evento de herramienta espera el cerrojo hasta 1 s dentro de un plazo de 1,3 s (`TOOL_LOCK_WAIT`/`TOOL_DEADLINE`, `agent-kits/shared/agent-activity-store.py:36-37`), en segundo plano. Las señales de ciclo de vida (`SubagentStart`/`SubagentStop`) esperan 100 ms dentro de 1 s y pasan primero: anuncian su espera en el byte 1 de `.lock` y los eventos de herramienta les ceden el turno. La prioridad impide que entren nuevos escritores, pero no interrumpe uno que ya tiene el cerrojo: si su retención supera los 100 ms, la señal puede devolver `state_busy`. Las herramientas MCP de Codex hacen un único intento sin espera. Decisión y medidas: `design.md` §2.5 de la iniciativa `panel-redesign`. |
| Huecos | Un evento que no se pudo escribir (cerrojo ocupado, escritura cortada) se pierde y no se reintenta (`state_busy`); la página lo avisa siempre («captura informativa: puede tener huecos»). Pérdida medida en una ráfaga con el anillo lleno: 8 escritores en paralelo, 0 perdidos; 12, 0-2; 16, 1-5. Los eventos se listan en orden de recepción, no de ejecución. |
| Cerrojo | `agent-kits/shared/local-state.py` usa dos bytes de `.lock`: el 0 excluye a otros escritores y el 1 es la intención del ciclo de vida. En POSIX ambos son `fcntl.lockf` de un byte (un solo tipo: mezclar `flock` y `lockf` sobre el mismo fichero hace que un proceso se bloquee a sí mismo en macOS/BSD y en NFS); en Windows, `msvcrt.locking`. |
| Redacción | El resumen del argumento pasa por `agent-kits/shared/redact.py` antes de escribirse. Además de claves y tokens, tapa las credenciales de `curl -u/--user/--proxy-user` y de `mysql*`/`mariadb* -p/--password=` cuando el programa aparece antes en el mismo comando: también dentro de comillas (`sh -c "…"`, `ssh host '…'`) y tras `sudo`, `--`, `timeout`, `xargs` o `$(`. Ante la duda, tapa de más. |
| Desactivarla | `sesion.actividad: false` (o quitar la clave): no se escribe nada más (a lo sumo las escrituras que ya estaban en vuelo, ≤ 2 s). Al reactivarla, las ventanas de atribución abiertas caducan. |
| Borrar el historial | El panel **nunca** borra. Para borrarlo, borra a mano el directorio `.claude/agent-activity/` del proyecto (con la captura desactivada o sin sesiones en curso); la siguiente captura lo recrea. Es también el remedio si la página dice «historial no disponible (`invalid_state`)» o `unowned_state`. |

El estado vive en `.claude/agent-activity/` (dueño: `agent-kits/shared/agent-activity-store.py`), con su
propio `.gitignore`. Lo que aporta cada runtime está en [`INTEROP.md`](INTEROP.md) §4; la página la describe
[`PLUGIN-PANEL.md`](PLUGIN-PANEL.md) («Agentes en vivo»).

## Coste del ciclo Jira (por qué lo genera un script)

Con Jira activado, cada tarea produce hasta 6 eventos (`arrancar`, `implementado`, `revision`/`gaps`
por intento, `qa-verde`/`qa-rojo`, `aprobado`). El coste está en **quién redacta el comentario y
compone la llamada**:

| | Antes (prosa en el prompt) | Ahora (`jira-flow.py` + `assets/comment-*.md`) |
|---|---|---|
| Quién redacta el comentario | el modelo, cada vez, leyendo el ledger completo | el script, rellenando una plantilla fija |
| Instrucciones en el prompt del agente | el formato del comentario + reglas de transición + worklog, repetidos en `implementer`, `qa` y la skill de revisión | una línea por agente («dispara el evento X») + la tabla de la Fase 3 de `/dev-cycle`, **una sola vez** |
| Llamadas al conector por evento | improvisadas (a veces una por criterio) | `ops` en orden fijo, agrupadas por tarea (o por fase con `--batch`) |
| Peso de las plantillas | — | **6 plantillas, 1000 bytes en total (`wc -c`) ≈ 245 tokens**, y solo se carga la del evento |

**Medición declarada, no estimada a ojo:** el tamaño de las plantillas y del script está medido
(`wc -c skills/jira-sync/assets/comment-*.md` → **1000 bytes**; `wc -c
skills/jira-sync/scripts/jira-flow.py` → **41 KB** de código que
**no entra en el contexto del modelo**: se ejecuta). **La unidad es la del comando:** `wc -c`
cuenta **bytes**, y con acentos y emojis no coinciden con los caracteres (`wc -m` daría 980, y
encima depende del locale: en `POSIX` cuenta bytes otra vez). Este párrafo decía «727 chars»
citando `wc -c`, que daba 742: la cifra era de caracteres y el comando de bytes (T-fix1).

Lo que **NO** hemos podido medir aquí es el coste en tokens de una sesión real con Jira en vivo (este repo no tiene el conector activado en CI): la
comparación de arriba es estructural (qué entra en el contexto y qué no), no una medición de
sesión. Para medirla en tu proyecto: `usage-meter.py start --artefacto "<slug>/T-XX"` antes del
primer evento y `close` tras `aprobado`.

**Regla de diseño (regla del repo — fila «Determinismo» de `CLAUDE.md` § «Reglas al trabajar
aquí» y regla de cuerpo 1 de `skills/project-extensions/references/custom-agents-repo.md`: «los cálculos y veredictos van en scripts con
tests y exit codes […], no en prosa del agente»; la regla 8 de `CONVENTIONS.md` no la enuncia, es
donde se APLICA al ledger con `ledger-lint`/`qa-gate` —, llevada a la capa de integración):** lo que
puede ser determinista no lo redacta el modelo. Y su corolario en coste de contexto: el patrón de
*un subagente por tarea* lo multiplica, así que el ciclo Jira no lanza ningún subagente — son
llamadas del agente que ya está trabajando.

## Cuánto cuesta mirar la consola (E3a)

Las tasas siguientes extrapolan una cadencia de dos segundos. Excluyen los detalles de las sesiones conectadas. Actividad suma una lectura por cada sesión conectada (hasta ocho) y otra si hay una ejecución abierta. El script mide la primera respuesta. La interfaz espera varias lecturas concurrentes, por lo que las cifras no acreditan el tiempo de presentación de la vista completa.

La consola sondea cada 2 s con la pestaña visible. `console_measure.py` mide, por vista, cuánto tarda en llegar un cambio a la respuesta del servidor y cuántas peticiones y bytes cuesta una pestaña en reposo. Se ejecuta con `python skills/plugin-panel/scripts/console_measure.py --runs 10 --json` y escribe solo en un directorio temporal, en `127.0.0.1`.

| Vista | Base · mediana / p95 / máx. (ms) | Final · mediana / p95 / máx. (ms) | Peticiones/min | Bytes/min base → final |
|---|---|---|---|---|
| Inicio | 8.645 / 8.912 / 8.989 | 8.563 / 8.863 / 18.870 | 120 → 120 | 68.808 → 68.790 |
| Plan | 431 / 851 / 863 | 138 / 239 / 356 | 30 → 30 | 14.201 → 14.201 |
| Actividad | 156 / 365 / 1.078 | 269 / 439 / 549 | 60 → 60 | 79.332 → 118.956 |
| Memoria con caché de 10 s | 12.122 / 12.412 / 12.424 | 12.121 / 12.258 / 12.258 | 30 → 30 | 22.133 → 25.493 |
| Memoria sin caché | 2.044 / 2.302 / 2.553 | 2.028 / 2.207 / 2.214 | 30 → 30 | 22.224 → 25.584 |

- **Base:** commit `70e4798`, 2026-12-11. **Final:** commit `5e09fe1`, 2026-12-15, árbol limpio (`arbol_con_cambios: false`). Windows, Python 3.13, fixture temporal; son cifras de un equipo, no un límite.
- **Intercalado y dispersión.** Cada ronda recorre Inicio, Plan, Actividad y los dos modos de Memoria, e invierte el orden de Memoria entre pasadas. La dispersión es el máximo menos el mínimo de las medianas de cada pasada. En la pasada final es de 6,0 s en Inicio y de 0,1 a 0,3 s en las demás vistas; Inicio es la que más ruido tiene, y su máximo de 18,9 s lo causó una sola ronda.
- **Qué cambió.** Actividad pasa a resolver la iniciativa y el título de cada cambio de estado (más bytes y algo más de tiempo). El resto no cambia de forma medible.
- **Deuda medida.** Cargar `ledger-view.py` costaba 0,11 s por plan distinto en el primer sondeo de Actividad (10 cargas: 1,09 s); ahora se carga una vez por proceso. La lectura de `task-transitions.json` reintenta hasta tres veces, con 50 ms entre intentos, si un escritor la tiene ocupada.

### Decisión sobre E3b (piloto SSE)

**Decisión: abrir spec**, por peticiones y no por latencia.

| Criterio de P-01 | Resultado | Cumple el umbral |
|---|---|---|
| p95 del retraso cambio→pantalla > 5 s, sin contar lo que explica una caché | Inicio 8,9 s (caché de cartera de 5 s más sondeo de 2 s) y Memoria 12,3 s (caché de 10 s). Con la caché de Memoria apagada, 2,2 s | No: lo explican las cachés |
| Más de 60 peticiones/min por pestaña en reposo | Inicio 120; Actividad 60; las demás 30 | **Sí, en Inicio** |

La tabla conserva la línea base anterior a P-01. En el [estudio de Inicio](roadmap/2026-12-09-memoria-visible/testing/p01.md) del 15 de diciembre se eliminó la segunda lectura al arrancar. La cartera se consulta cada 2 s, las sesiones cada 4 s y los dos inventarios cada 8 s. Son 60 peticiones por minuto en promedio nominal. Inicio mide el ciclo desde el inicio de la petición y omite los turnos perdidos si la respuesta tarda más de dos segundos. Antes de este ajuste, la serie de Windows dio 3,71 s de mediana y 5,14 s de p95 total en seis muestras. El medidor publica `intervalos_por_ruta_s` y pondera los bytes según cada frecuencia. La actualización manual consulta las cuatro fuentes.

## Dónde mirar cada cosa (chuleta)

- Coste de una iniciativa (proceso + implementación): `/roadmap-status --metrics`.
- Estado del roadmap: `/roadmap-status` (local) · `/roadmap-live` (desde Jira).
- Coste real por artefacto: bloque `generacion:` en el frontmatter de spec/eval/plan/tasks.
- Calibración tokens→hora: `docs/roadmap/CALIBRATION.md` (lo alimenta `/retro`).
- Progreso de la iniciativa en curso: la línea de progreso del hook, el contexto de sesión y la statusline opt-in (`progress-report.py line|active|session`).
- Actividad de sesión en vivo, herramientas, subagentes: el monitor externo. Una vista acotada y opt-in de las herramientas por run: Agentes en vivo del panel servido (`sesion.actividad: true`).

**Cuántos de esos números son de verdad una medida (`fuente: estimado` agregado).** Todo bloque `generacion:` declara `fuente: medido` o `fuente: estimado`, pero suelto no se ve: un `estimado` es una estimación a juicio **con formato de medida**, y en agregado puede ser la mayoría del roadmap sin que nadie lo note (arista E7 de [`docs/agents/CONTRACTS.md`](agents/CONTRACTS.md)). El informe de proceso que produce `build_dashboard.py --metrics-md` —el que consume `/roadmap-status --metrics`— cierra la tabla con la línea **«N de M bloques `generacion:` con `fuente: estimado`»**, y el `--json` trae las claves aditivas `estimados`, `medidos` y `generacion_total` por iniciativa (el agregado se obtiene sumándolas; el `--json` sigue siendo la misma LISTA de iniciativas de siempre). La cadena sigue en `docs/roadmap/CALIBRATION.md`: una fila cuyo `tokens/hora` no se midió se marca **`(estimado)`** en la celda con su motivo, y `usage-meter.py` la **descarta al calcular la mediana** — sin ese filtro, una fila que heredó el ratio vigente se lo devolvía a la mediana y la calibración se alimentaba de su propia salida.

**Procedencia y cobertura de cada cierre del meter.** `usage-meter.py close` añade claves planas que separan lo medido de lo estimado: `tokens_procedencia` (`transcript` · `sin_medida`), `tokens_cobertura` (`completa` · `parcial` si un transcript no se pudo leer, un `usage` no era numérico o la atribución es ambigua —varias sesiones sin identidad, identidad no localizada, subagentes simultáneos de una sesión que se cuenta entera (también si la sesión principal lanzó `start`), un relevo entre sesiones (cierra una sesión distinta de la que abrió la ventana) o, en Codex, otros hilos con uso sin ningún `thread_spawn` que distinga a los subagentes— · `sin_medida`), `tokens_atribucion` (`agente`: solo el transcript que lanzó `start --artefacto <clave>` · `sesion`: la de `CLAUDE_CODE_SESSION_ID`/`CODEX_THREAD_ID` vista en el `start` y sus subagentes; un marcador sin identidad nunca adopta la de quien cierra · `proyecto`: todo el directorio, sin identidad), `transcripts_leidos` (solo los transcripts o rollouts que cuentan; las sesiones excluidas por identidad se avisan), `transcripts_leidos`/`transcripts_subagente`/`transcripts_con_error`, `coste_procedencia` (`estimado_tarifa` · `sin_coste`), `coste_cobertura` (`completa` · `incompleta` si alguna clase de token con tokens no tiene precio y se valoró a 0 · `sin_coste`), `coste_sin_precio` y `tarifa_verificada_el`. `eur` es siempre tokens × `precioTokens`, nunca una factura; `sin_medida` y `sin_coste` no equivalen a cero. Copiadas al bloque `generacion:`, `build_dashboard.py` las agrega: el informe de proceso de `/roadmap-status --metrics` añade la columna **Procedencia** por iniciativa y la línea **«Procedencia (cartera)»** (tokens medidos por transcript con cobertura completa/parcial · sin medida · procedencia desconocida; coste estimado completo · incompleto con sus clases sin precio · sin coste · desconocido, con cuántos artefactos aporta cada caso), la tarjeta de `/roadmap-status` muestra «Medición», y el `--json` trae la clave aditiva `procedencia` por iniciativa (`tokens`, `coste`, `transcripts`, `tarifas_verificadas_el`; el total de cartera es su suma). Un bloque antiguo sin esas claves cuenta como **procedencia desconocida**, nunca como medido aunque diga `fuente: medido`; lo ausente es `null`, nunca 0. Los tokens por procedencia suman solo las ventanas que ya suma el total de la fila (una ventana compartida cuenta una vez).

**Inventario de automatizaciones en `/doctor`.** La sección «Automatizaciones» (clave `automatizaciones` del `--json`) lista hooks, statusline y workflows de `.github/workflows/` con fuente, alcance, fecha de la configuración, estado (`configurado` · `no_configurado` · `no_cargado` · `roto`) y firma de fallo. `ejecucion` es siempre `no_verificada`: para saber si un hook corre de verdad, mira su efecto (la entrada del journal, la línea de progreso), no esta tabla.

**Continuidad y candidatas del journal.** Con `journal.py write --enrich`, una sesión puede declarar `objetivo`, `punto_actual`, `siguientes_pasos`, `bloqueos` y `descartados` (enfoques que ya fallaron, «enfoque — motivo»); al reescribir la misma sesión, la clave omitida conserva su valor y la vaciada (`""`, `[]`, `null`) se limpia. `latest` y `select` las muestran como citas. `journal.py candidatas` añade a cada candidata un `id` estable y una `categoria` léxica (`correccion_usuario`, `resolucion_error`, `workaround`, `tecnica_depuracion`, `convencion`, `otra`); `--lote` devuelve un cursor e id de lote, `--hasta <cursor>` reproduce ese lote aunque lleguen entradas nuevas (contadas en `posteriores_al_cursor`) y `--confirmar <id>` comprueba que es el mismo, sin marcar nada como procesado.

## Benchmark reproducible de hooks y tokens

`python scripts/bench-hooks.py --runs 10 --warmup 1 --json` genera un informe
estructurado; `--md` presenta el mismo esquema en tabla. Ejecuta cada registro de
`hooks/hooks.json` con fixtures versionadas de Claude, Codex y OpenCode, usando
`hooks/run-hook.mjs --runtime=...` directamente, sin evaluar comandos de shell.
Es una medida end-to-end del launcher compartido, incluido el arranque de sus
procesos, no una prueba de que cada runtime dispare esos eventos. En particular,
los registros canónicos `PostToolUseFailure` se ejercitan también con selector
Codex; eso no significa que Codex ofrezca ese evento.

Cada iteración usa un proyecto temporal nuevo con un ledger mínimo. Su creación y
limpieza quedan fuera del cronómetro; `CLAUDE_PROJECT_DIR`, `cwd` y las rutas del
payload apuntan al temporal. El benchmark no escribe en el proyecto consumidor.
Se mide el guard sin identidad protegida y actividad desactivada, tal como indica
la fixture; no se mide el coste del almacén de actividad opt-in. La captura de
prompts usa texto inventado y no se habilitan resúmenes por IA ni red.

Por registro/runtime se conservan las muestras, mediana, p95 interpolado y máximo.
El calentamiento se ejecuta pero se descarta. Un fallo de proceso, timeout o
aviso de degradación del launcher produce `FALLO`, sin una mediana de éxito, y
exit 1. En captura de prompts y SessionEnd se verifica además el registro persistido
fuera del cronómetro; un no-op silencioso también falla. `linea_base` solo es verdadero para una pasada completa correcta con
al menos diez muestras por caso y una iteración de calentamiento descartada. Exit 2 indica argumentos inválidos.
`--runtime codex --hook native-guardrail` permite comparar una mejora concreta;
`--runs 3` sirve para smoke, y `--tokens-only` calcula solo el inventario textual.
`--fail-fast` detiene la pasada ante el primer caso fallido y conserva sus muestras
y diagnóstico. `casos_ejecutados` y `casos_previstos` hacen visible la cobertura
de la pasada en JSON y Markdown; una pasada incompleta no es línea base.

`tokens_fijos` separa descriptions de agentes/skills/comandos e índice de
SessionStart por runtime, reutilizando el parser y generador de `skill-index.py`
sin escribir caché. `tokens_bajo_demanda` cuenta `dev-cycle.md` y
`knowledge-check.md`. El método es **estimación caracteres/4 con redondeo superior**:
no utiliza un tokenizador, no mide consumo facturado y no representa todo el
prompt del runtime. El inventario de piezas y caracteres acompaña a la estimación.

Para caracterizar la línea base: tres pasadas completas correctas, conservando JSON
y Markdown, muestras y calentamientos descartados. Registrar fuentes, SO, RAM libre
observada, fecha y si el código está en OneDrive; declarar la dispersión entre las tres
medianas por registro/runtime sin afirmar estabilidad uniforme. Para evaluar cada mejora
temporal: control antes/después intercalado del mismo workload, equipo, fixtures e
intérpretes, con fuentes identificadas, control de arranque, dispersión y fallos. Una
comparación inconcluyente no acredita ahorro global; un fallo no es una muestra de éxito.
No atribuir al cambio el ruido de la máquina. Los temporales están en el directorio temporal del sistema, no en
OneDrive. La CI comprueba el contrato con relojes y procesos controlados, sin
umbrales absolutos de latencia. La línea base local no se extrapola a otros equipos.

### Lecturas condicionales y procesos en F2

`tokens_bajo_demanda` es un inventario de los ficheros indicados, no el coste de
una ejecución completa. Los núcleos de dev-cycle y knowledge-check cargan detalle
bajo condiciones: el flujo completo, Jira/subagentes/candidatos o la presencia de
memoria local cambian el readset. Las comparaciones por escenario de T-11/T-13 en
`docs/roadmap/2026-10-27-plugin-optimization/testing/` conservan esos costes,
incluidos los escenarios que añaden texto. No sumes un núcleo y su versión antigua
ni atribuyas el ahorro de la vía rápida a todas las configuraciones.

El hook combinado del ledger comparte lectura/análisis y conserva lint en cada
llamada. MultiEdit admite una ruta superior con ediciones de contenido, o rutas
por edición; el progreso elige el primer ledger que no esté repetido. SessionStart
compone el contexto en un Python de negocio y mantiene su timeout de 30 s.
En Windows sigue habiendo supervisión y confirmación de limpieza mediante un
helper: «un Python de negocio» no significa «un proceso total». El spike de T-15
no acreditó una alternativa equivalente; no se reduce ese margen de limpieza.

La [medición de tamaño de contexto](TOKEN-EFFICIENCY.md) compara fuentes normalizadas; no sustituye las observaciones de uso ni acredita facturación. `usage-meter.py` conserva la medida por artefacto.
