# Escritura del ledger

Lee este fragmento al registrar un RED, una revisión o una corrección de estado.
Resuelve `SHAREDKIT` en el bundle del rol. El orquestador registra las evidencias
de los revisores. Los scripts de traspaso aplican los estados en todos los perfiles.

```bash
python3 "$SHAREDKIT/ledger-write.py" state docs/roadmap/<iniciativa>/tasks.md --task T-01 --state en-progreso --json
python3 "$SHAREDKIT/ledger-write.py" red docs/roadmap/<iniciativa>/tasks.md --task T-01 --test tests/test_x.py::test_x --error "resultado observado" --date AAAA-MM-DD --json
python3 "$SHAREDKIT/ledger-write.py" review docs/roadmap/<iniciativa>/tasks.md --tasks T-01,T-02 --attempt 1 --summary "Fase actual" --runtime codex --json
python3 "$SHAREDKIT/ledger-write.py" record docs/roadmap/<iniciativa>/tasks.md --tasks T-01,T-02 --attempt 1 --input registro.json --json
python3 "$SHAREDKIT/ledger-write.py" verdict docs/roadmap/<iniciativa>/tasks.md --tasks T-01,T-02 --attempt 1 --result gaps --gap-tasks T-02 --runtime codex --json
python3 "$SHAREDKIT/ledger-write.py" reconcile docs/roadmap/<iniciativa>/tasks.md --tasks T-01,T-02 --dry-run --json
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
  ciclo sin un `limpio` es el último (`review_cycle_limit`). También cuentan la revisión
  sin veredicto, la lente que no corrió, la sección escrita a mano con gaps y el
  Critical/Important llegado desde la revisión de otra tarea. Una tarea que sale limpia de
  un veredicto `gaps` ni suma ni reinicia. El OK solo perdona a las tareas que ya estaban
  en el tope: a las que las acompañan ni les borra rondas ni les gasta un ciclo. Agrupar,
  separar, reordenar, cancelar o archivar no cambia la cuenta. `ledger-archive.py` deja bajo
  cada puntero una línea `cuenta` con el orden y las rondas de la sección: no la edites. Con
  ella, perder `execution-history.md` no cambia nada. Un puntero sin esa línea, o que no
  encaja con el ledger, cuenta como ronda si su bloque no se puede leer, y nunca cierra el
  último ciclo: se pide el OK.
- `record` escribe el registro estructurado de la revisión abierta. La entrada JSON
  (`--input <fichero>` o `-`) trae `lentes` (`A`-`D`: `sin-hallazgos`, `hallazgos`,
  `no-aplica` solo en C/D, `no-ejecutada` o `fallida`) y `hallazgos` (`grado`,
  `tareas`, `origen`, `estado`, `gap`, `evidencia` y, opcionalmente, `correccion` y
  `reclasificado_desde`) y `seleccion`, la de `review-lens-select`: `{"rango":
  "<base>..<head>", "C": {"marcada": true|false, "motivo": "…"}, "D": {…}}`. Una lente
  marcada no admite `no-aplica`. `estado` es `pendiente`, `rebatido`, `corregido` o `deuda`, y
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
  La columna `Tarea` admite IDs sueltos, con comillas invertidas o sufijo
  `-fixN`, y listas separadas por `,`, `;`, `+`, `&`, `y`, `/`, `→` o
  `–`. Los rangos con `..`, ` a `, `–` o `-` incluyen hasta 500 tareas,
  incluidos los extremos. Un rango en la cabecera también menciona todas esas
  tareas. Cada ID se ajusta a la grafía del ledger si hay una sola tarea con ese
  número. Un alias ambiguo bloquea a todas las candidatas. El linter indica la línea de cada alias ambiguo o desconocido.
  Una nota de contexto admite un único ID precedido por `origen`,
  `mensaje de`, `ver` o `cf.` (p. ej., `T-21 (origen T-03)` afecta a T-21).
  `todas` y `Fase N` aplican el gap a toda la sección. Si la nota es ambigua,
  también cuentan sus IDs. Una celda no reconocida, incluidos los rangos
  encadenados o demasiado largos, afecta a la unión de sus IDs con los de
  la cabecera y las filas reconocidas. Los tramos inversos y encadenados incluyen sus tareas
  intermedias. Por encima del tope se consultan los IDs existentes en el catálogo.
  Las decisiones usan las filas legibles y conservan los requisitos explícitos
  de cada operación. Si el total de Critical e Important de la cabecera (en cifras
  o en palabras) supera las filas legibles de esos grados, `ledger-lint.py` emite un
  aviso con la línea. El aviso se omite si revisiones posteriores cubren todas
  las tareas afectadas con un veredicto legible o el marcador `**Veredicto del plugin**`.
  Un rechazo conserva el ledger byte a byte. Valida después con `ledger-lint.py`.
- Writer, `ledger-lint`, `task-brief.py` y `jira-flow.py` comparten un lector único
  (`decision_revision`, `ledger-lint.py --decisiones`). Una traza en prosa incompleta
  deja la tarea `indeterminada`. Son trazas incompletas un recuento mayor que las
  filas, una fila partida, un grado no reconocido, una sección sin veredicto legible
  y un `gaps` o un fix sin revisión posterior. Esa tarea conserva su estado y no
  admite aprobaciones nuevas. La despeja una revisión posterior completa o un
  puntero archivado verificable con un intento mayor. Un grado reclasificado
  (`X → Y`, `~~X~~ Y` o `Y (reclasificado desde X)`) cuenta como Y.
  `ledger-lint.py --migracion-revisiones <tasks.md…>` compara en seco la aprobación
  antigua con la nueva y sale con exit 1 si alguna tarea pasa a aprobada.
- `usage-meter.py start/close` y `task-brief.py --dispatch` usan el mismo writer.
  `handoff` acepta el ledger y `--task`, o `--artifact` del medidor en el proyecto actual.
  Los inicios y cierres conservan tareas terminales. El inicio desde `en-revision`
  requiere un veredicto `gaps` aplicable a esa tarea. Una revisión abierta devuelve
  `review_open` y deja el estado intacto. Los cambios efectivos generan
  eventos de actividad. Indica `--runtime claude|codex|opencode`. La variable
  `CUSTOM_AGENTS_RUNTIME` se usa cuando omites el flag y el marcador no indica
  el runtime. Un runtime sin identificar se registra como `unknown`.
  Un traspaso sin cambio consulta la tarea sin tomar el lock de escritura ni
  ejecutar el linter. Un cambio valida una vez la entrada bajo el lock.
  Si `usage-meter.py start` agota la espera del lock del medidor o falla al
  guardar, devuelve `marker_saved: false` con un aviso y el traspaso continúa.
- `reconcile` aplica revisiones ya registradas sin fabricar un intento.
  Solo cierra una tarea con la decisión `limpia` y la evidencia de las lentes: el
  registro de su última revisión o un puntero archivado verificable. Con traza solo
  en prosa no la cierra y avisa con `review_record_missing`; una tarea ya
  `completado` no cambia. Una tarea indeterminada o con un gap anterior conserva su
  estado. Si hay un cierre, el writer registra `Cerrada` del día.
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

Cada carpeta de iniciativa conserva `.ledger-write/.lock`, ignorado por el
`.gitignore` propio de ese directorio. Es un lock cooperativo del sistema: no se
borra ni se fuerza por antigüedad. Un `.gitignore` existente se respeta. La
publicación usa temporal hermano y reemplazo atómico, sin fallback de truncado.
No constituye un sandbox contra sustituciones concurrentes de directorios;
otros editores deben cooperar y los cambios observados antes de publicar se
rechazan. Un fallo de durabilidad posterior al reemplazo puede haber publicado:
reconcilia el hash del archivo antes de repetir, sin asumir rollback.

Si Python, el escritor o el ledger no están disponibles, avisa y sigue con el
traspaso autorizado. Conserva la evidencia y reintenta la transición cuando se
restaure el writer. La validación del perfil lite y las puertas de TDD, revisión
y QA permanecen activas.

## Registro local de hitos

Cada transición efectiva de una tarea en un ledger del roadmap, incluidas las
de `usage-meter.py start/close`, añade una línea UTF-8 a
`.ledger-write/hitos.jsonl` después de publicar `tasks.md`, bajo el mismo
cerrojo. Cada línea contiene `tarea`, `estado`, `ocurrencia` (desde 1 por
par tarea–estado), `fecha` (ISO 8601 en UTC) y `runtime`. Se añade con
`O_APPEND` y una llamada a `write` por línea. Las simulaciones, las
ediciones manuales y las operaciones sin cambio de estado no generan hitos.

`.ledger-write/hitos-index.json` guarda un recuento por par y la firma del
JSONL para que el coste habitual dependa de los pares registrados, aunque una
misma tarea se reabra muchas veces. Si el índice falta, es ilegible o su firma
difiere, el writer vuelve a contar las líneas del JSONL. Puede retirar un
fragmento final sin salto de línea tras una escritura interrumpida y conserva
todas las líneas completas. Ambos archivos quedan bajo el `.gitignore` del
cerrojo. Si falla el registro, la transición se mantiene y el writer avisa con
`ledger:` en el recibo JSON o por stderr.
