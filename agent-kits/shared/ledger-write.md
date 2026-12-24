# Escritura del ledger

Lee este fragmento al registrar un RED, una revisión o una corrección de estado.
Lo escribe un solo rol: el orquestador, que registra también las evidencias de los
revisores y las que devuelve un implementer con brief, o el implementer cuando
trabaja sin brief. Los scripts de traspaso aplican los estados en todos los perfiles.
Resuelve `SHAREDKIT` en el bundle del rol.

```bash
python3 "$SHAREDKIT/ledger-write.py" state docs/roadmap/<iniciativa>/tasks.md --task T-01 --state en-progreso --json
python3 "$SHAREDKIT/ledger-write.py" red docs/roadmap/<iniciativa>/tasks.md --task T-01 --test tests/test_x.py::test_x --error "resultado observado" --date AAAA-MM-DD --json
python3 "$SHAREDKIT/ledger-write.py" review docs/roadmap/<iniciativa>/tasks.md --tasks T-01,T-02 --attempt 1 --summary "Fase actual" --runtime codex --json
python3 "$SHAREDKIT/ledger-write.py" record docs/roadmap/<iniciativa>/tasks.md --tasks T-01,T-02 --attempt 1 --input registro.json --json
python3 "$SHAREDKIT/ledger-write.py" verdict docs/roadmap/<iniciativa>/tasks.md --tasks T-01,T-02 --attempt 1 --result gaps --gap-tasks T-02 --runtime codex --json
```

- `state` permite correcciones explícitas (por ejemplo, un rojo de QA) y recalcula
  el estado declarado de la fase y los contadores de progreso. Antes de
  `completado`, el responsable comprueba y marca todos sus criterios. El
  escritor rechaza un cierre sin criterios explícitos o con casillas pendientes.
  `completado` por `state` es una corrección manual y lo avisa; el cierre de una
  revisión sigue la regla de `adversarial-review` §6, y con una revisión abierta
  de la tarea `state completado` da `review_open`: ciérrala antes. El veredicto
  de QA y el cierre de la iniciativa conservan sus propias puertas.
- `red` añade una evidencia de una sola línea en su tarea, sin duplicarla. Exige
  fecha `AAAA-MM-DD`; rechaza secretos y caracteres que creen líneas nuevas.
  Registra el fallo observado antes del código; el script no ejecuta el test.
- `review` abre la cabecera canónica, deja «sin veredicto» y mueve sus tareas a
  `en-revision` en la misma escritura. `--summary` admite solamente IDs ya declarados
  en `--tasks` para que `verdict` identifique la misma cabecera. El intento es el
  mayor del grupo más uno (`review_sequence` dice cuál). El tope no sale de ese número: cada tarea
  cuenta sus rondas con hallazgos desde su último `limpio` u OK citado. Con tres, el
  writer da `new_cycle_ok_required` y nombra la tarea; «seguir» abre un ciclo nuevo solo
  con el OK del usuario citado: `review --attempt N --new-cycle-ok "<cita>"`. El tercer
  ciclo sin un `limpio` es el último (`review_cycle_limit`). El OK solo perdona a las tareas
  que ya estaban en el tope. Agrupar, separar, reordenar, cancelar o archivar no cambia la cuenta.
  No edites la línea `cuenta` que `ledger-archive.py` deja bajo cada puntero, ni las cabeceras de revisión.
- `record` escribe el registro estructurado de la revisión abierta. La entrada JSON
  (`--input <fichero>` o `-`) trae `lentes` (`A`-`D`: `sin-hallazgos`, `hallazgos`,
  `no-aplica` solo en C/D, `no-ejecutada` o `fallida`) y `hallazgos` (`grado`,
  `tareas`, `origen`, `estado`, `gap`, `evidencia` y, opcionalmente, `correccion` y
  `reclasificado_desde`) y `seleccion`, la de `review-lens-select`: `{"rango":
  "<base>..<head>", "C": {"marcada": true|false, "motivo": "…"}, "D": {…}}`. Una lente
  marcada no admite `no-aplica`. Los dos extremos de `rango` son SHA (`git rev-parse HEAD`):
  `HEAD` o una rama se rechazan, porque el intento siguiente parte de ahí. Sin git, `sin-git..sin-git`. `estado` es `pendiente`, `rebatido`, `corregido` o `deuda`, y
  la tabla usa esas mismas palabras (las antiguas «descartado (rebatido)» y «deuda aceptada»
  se siguen leyendo). Un texto con forma de secreto da `unsafe_evidence` con el hallazgo y el
  campo: descríbelo sin copiar el valor. El alcance del registro es el de la cabecera; un
  registro dentro de otra valla no cuenta. Un Critical/Important solo admite `pendiente` o `rebatido`:
  su corrección la verifica el intento siguiente. El writer valida, calcula el
  resultado por tarea (`limpia`, `con-hallazgos` o `indeterminada` si una lente no
  corrió) y genera la tabla y los totales. Repetirlo antes del veredicto reemplaza la
  región. Después del veredicto da `record_after_verdict`.
- Llama a `verdict` sobre la misma cabecera. Con registro, `gaps` reabre exactamente
  las tareas que no quedan limpias y `limpio` exige que ninguna quede indeterminada
  (`review_indeterminate`, con la lente que no corrió). Sin registro, `gaps` lee la
  tabla o `--gap-tasks`, como antes, pero `limpio` se rechaza (`review_record_missing`):
  la evidencia de las lentes es el registro, no la prosa ni las casillas. `limpio`
  cierra con los criterios marcados y la fecha `Cerrada`, y no cierra una tarea con un
  gap bloqueante de otra sección (`blocking_gaps`). `Cerrada` es la del cierre vigente:
  un cierre la reescribe con la fecha del día y reabrir la tarea la retira.
  Repetir el veredicto que ya cerró sus tareas no cambia nada, también en una
  sección anterior al registro; sobre una tarea abierta aplica la regla anterior.
  La columna `Tarea` lleva IDs separados por comas (`T-01, T-02`).
  Un rechazo conserva el ledger byte a byte. Valida después con `ledger-lint.py`.
- `usage-meter.py start/close` y `task-brief.py --dispatch` usan el mismo writer.
  Indica `--runtime claude|codex|opencode`.
- `--dry-run` calcula la salida y sus hashes sin crear estado ni escribir.
  `--expected-sha256 <hash>` rechaza una lectura obsoleta con exit3; tras ese
  conflicto, relee y revisa el cambio antes de preparar otra escritura.

Exit0 correcto (incluido idempotente); exit1 ledger o transición inválidos;
exit2 entrada/E/S no disponible; exit3 conflicto; exit4 lock ocupado o timeout.
Un fallo no se transforma en progreso ni autoriza otro intento de revisión.
Los avisos existentes del linter siguen visibles, sin reparación incidental.

El archivo debe ser un `tasks.md` regular de hasta 256 KiB. Conserva contenido
ajeno, BOM UTF-8, LF/CRLF uniformes y permisos POSIX; rechaza enlaces, hardlinks,
rutas con traversal y UTF-8 inválido. Para ledgers mayores, archiva primero con
`ledger-archive.py <carpeta> --fases-cerradas --apply`; no aumentes el límite para saltar la validación.
Por encima del tope el escritor da `ledger_budget` y dice si archivar basta o qué lo impide.

Si Python, el escritor o el ledger no están disponibles, avisa y sigue con el
traspaso autorizado. Conserva la evidencia y reintenta la transición cuando se
restaure el writer. La validación del perfil lite y las puertas de TDD, revisión
y QA permanecen activas.

## Casos poco frecuentes: `agent-kits/shared/references/ledger-write-detail.md`

Abre solo la sección que corresponda, y solo si se da su caso:

| Caso | Sección |
|---|---|
| Un aviso nombra un alias ambiguo o desconocido, o la celda `Tarea` no es una lista simple de IDs | Alias de la columna `Tarea` |
| Una tarea sale `indeterminada`, el ledger tiene revisiones en prosa o anteriores al registro, o vas a usar `reconcile` | Revisiones sin registro, migración y `reconcile` |
| No entiendes por qué una tarea llega a `new_cycle_ok_required` | Qué cuenta como ronda |
| Un traspaso devuelve `review_open` o `marker_saved: false`, usas `handoff` o el runtime sale `unknown` | Traspasos |
| Exit4, un fallo tras publicar u otro editor escribe a la vez | Cerrojo y publicación |
| Consultas o reparas `.ledger-write/hitos.jsonl` | Registro local de hitos |
