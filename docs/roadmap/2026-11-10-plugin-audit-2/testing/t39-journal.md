# T-39 — captura de SessionEnd ante un atasco de E/S (cola + aviso)

Decisión del usuario (2026-12-07): «Cola + aviso». El plazo de producción de 5 s de `journal-io.py` no cambia.

## Mecanismo

1. `journal-capture.py::capture_end`: si la captura falla con `journal_io_deadline` y el envelope ya estaba
   construido, `_guardar_pendiente` lo deja en `.claude/session-prompts-pendiente-<event_id>.json`
   (creación exclusiva `O_EXCL|O_NOFOLLOW`, sin fsync, 0600). Si ya existe, es el mismo cierre (idempotente
   por `event_id`). Si ni eso se puede escribir, se omite con aviso en stderr, como antes. Exit 0 siempre.
   El nombre lo cubre la regla `session-prompts-*` del `.gitignore` local que siembra `journal-prompt.py`.
2. `journal.py::replay` (bajo su cerrojo, antes de drenar): `_reencolar_capturas_pendientes` devuelve cada
   pendiente válido a la outbox con `ob.escribir` (idempotente: si SessionEnd llegó a escribirlo, no se
   duplica), borra el pendiente y lo dice en `avisos`: «N cierre(s) sin capturar por atasco de E/S: de
   vuelta en la cola». Si la cola sigue sin escribirse, conserva el pendiente: «… pendiente(s) — remedio:
   `journal.py replay`». Un fichero ajeno o corrupto (nombre, JSON, `event_id` distinto del nombre o
   envelope que no valida) ni se adopta ni se borra.
3. SessionStart (`hooks/session-context.py`, sin cambios): ya pinta los `avisos` de `replay` en la línea
   `Journal (…)`. Solo el número, sin rutas ni `session_id`. En el arranque siguiente el pendiente ya no
   existe y el aviso desaparece.
4. `journal.py status` (lo lee `/doctor`) cuenta los pendientes con su remedio.

## Tests (`agent-kits/shared/test_journal.py`, `-k atasco`, 9)

- un atasco deja la captura pendiente y `replay` la materializa (entrada única, pendiente borrado)
- el arranque siguiente lo dice en la línea Journal (sin rutas ni sid) y el aviso desaparece después
- no se duplica si SessionEnd luego escribe el mismo cierre
- dos atascos del mismo cierre dejan un solo pendiente
- con la cola aún en atasco, el pendiente se conserva y `replay` y `status` avisan
- un pendiente ajeno o corrupto se ignora sin borrarlo
- si ni el pendiente cabe, se omite sin lanzar
- sin `.claude/` utilizable no hay pendientes
- el plazo de producción sigue en 5 s

El atasco se simula: `os.fsync` avanza 6 s un `time.monotonic` inyectado; no se espera de verdad.

## Evidencia

- RED 683376c: `pytest -q agent-kits/shared/test_journal.py -k atasco` → 4 failed, 2 passed.
- GREEN 0972baf (+ test de cobertura en el commit de cierre): `-k atasco` → 9 passed, 216 deselected.
- Windows, `pytest -n 2` de `test_journal*.py`, `test_session_context.py`, `test_hooks_shell.py` y
  `test_test_names_by_behaviour.py` → 506 passed, 10 skipped.
- Linux (`t23m:ci`, clon del bundle): las mismas suites → 515 passed, 1 skipped en 0972baf; 516 passed, 1 skipped en ac70ecb.
- Cobertura (clon Windows, `pytest-cov` con `test_journal.py` + `test_session_context.py`): líneas
  ejecutables añadidas 65/68 cubiertas (95,6 %; faltaban las dos salidas de `_capturas_pendientes`, que
  cubre el test añadido después). `coverage-gate.py --changed-only` mide el fichero entero: journal.py
  78,67 %, journal-capture.py 80,24 % con ese subconjunto (los ficheros son grandes y muchas suites los
  ejercitan en subproceso, que no se traza). En Linux el gate degrada (sin `pytest-cov` en la imagen).
- `lint_plugin.py` 0 errores · 16 avisos (los de siempre); `evals/check.py` 0 errores;
  `export-interop.py --check` 84 al día (no se tocó `hooks/`, `agents/` ni `commands/`);
  `ledger-lint` 0 incoherencias; `scope-check --base 7e42284` 0 fuera de alcance.

## Incidencia

El commit GREEN 0972baf se hizo con `git commit` sobre el índice compartido y se llevó los ficheros que
T-36 tenía preparados en paralelo (retros, CALIBRATION, README del roadmap). T-36 lo dejó constancia en
279fdd7 (commit vacío); no se reescribió la historia. El commit de cierre usa `--only` con rutas.
