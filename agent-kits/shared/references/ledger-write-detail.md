# Escritura del ledger: casos poco frecuentes

Complemento de `agent-kits/shared/ledger-write.md`, que basta para el uso normal. Abre solo la
sección a la que te mande su tabla.

## Alias de la columna `Tarea`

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

## Revisiones sin registro, migración y `reconcile`

Writer, `ledger-lint`, `task-brief.py` y `jira-flow.py` comparten un lector único
(`decision_revision`, `ledger-lint.py --decisiones`). Una traza en prosa incompleta
deja la tarea `indeterminada`. Son trazas incompletas un recuento mayor que las
filas, una fila partida, un grado no reconocido, una sección sin veredicto legible
y un `gaps` o un fix sin revisión posterior. Esa tarea conserva su estado y no
admite aprobaciones nuevas. La despeja una revisión posterior completa o un
puntero archivado verificable con un intento mayor. Un grado reclasificado
(`X → Y`, `~~X~~ Y` o `Y (reclasificado desde X)`) cuenta como Y.
`ledger-lint.py --migracion-revisiones <tasks.md…>` compara en seco la aprobación
antigua con la nueva y sale con exit 1 si alguna tarea pasa a aprobada.

```bash
python3 "$SHAREDKIT/ledger-write.py" reconcile docs/roadmap/<iniciativa>/tasks.md --tasks T-01,T-02 --dry-run --json
```

`reconcile` aplica revisiones ya registradas sin fabricar un intento.
Solo cierra una tarea con la decisión `limpia` y la evidencia de las lentes: el
registro de su última revisión o un puntero archivado verificable. Con traza solo
en prosa no la cierra y avisa con `review_record_missing`; una tarea ya
`completado` no cambia. Una tarea indeterminada o con un gap anterior conserva su
estado. Si hay un cierre, el writer registra `Cerrada` del día.

## Qué cuenta como ronda

Además de los veredictos con gaps, también cuentan la revisión
sin veredicto, la lente que no corrió, la sección escrita a mano con gaps y el
Critical/Important llegado desde la revisión de otra tarea. Una tarea que sale limpia de
un veredicto `gaps` ni suma ni reinicia.

El OK de ciclo no borra rondas ni gasta un ciclo a las tareas que acompañan a la que estaba
en el tope. `ledger-archive.py` deja bajo
cada puntero una línea `cuenta` con el orden y las rondas de la sección. Con ella, perder
`execution-history.md` no cambia nada. Un puntero sin esa línea, o que no encaja con el
ledger, cuenta como ronda si su bloque no se puede leer, y nunca cierra el último ciclo:
se pide el OK. Retocar a mano la cabecera de una revisión viva después de archivar rompe
ese encaje y puede devolver rondas ya limpias.

## Traspasos

`usage-meter.py start/close` y `task-brief.py --dispatch` usan el mismo writer.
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

## Cerrojo y publicación

Cada carpeta de iniciativa conserva `.ledger-write/.lock`, ignorado por el
`.gitignore` propio de ese directorio. Es un lock cooperativo del sistema: no se
borra ni se fuerza por antigüedad. Un `.gitignore` existente se respeta. La
publicación usa temporal hermano y reemplazo atómico, sin fallback de truncado.
No constituye un sandbox contra sustituciones concurrentes de directorios;
otros editores deben cooperar y los cambios observados antes de publicar se
rechazan. Un fallo de durabilidad posterior al reemplazo puede haber publicado:
reconcilia el hash del archivo antes de repetir, sin asumir rollback.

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
