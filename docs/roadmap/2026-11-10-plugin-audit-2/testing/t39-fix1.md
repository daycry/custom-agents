# T-39 fix1 (plugin-audit-2): detalle de la corrección de la revisión intento 1

Fecha: 2026-12-07. Rama `feat/plugin-audit-2`. Decisión del usuario: «Cola + aviso»; el plazo de 5 s de `journal-io.py` NO cambia.

## Verificación de los gaps contra el código (antes de corregir)

| # | Veredicto | Comprobación |
|---|---|---|
| 1 Critical | correcto | `outbox.py:333` convierte cualquier `ValueError` del dueño de E/S (salvo `durability_degraded`) en `OSError('unsafe outbox publication')`; `journal-capture.py:362` comparaba la cadena con `journal_io_deadline`. Con la cola ya inicializada el atasco caía ahí y no quedaba pendiente. Reproducido por `test_atasco_con_la_cola_ya_inicializada_...` (rojo en el commit RED). |
| 2 Important | correcto | `hooks/run-hook.mjs:13-33`: hijo de SessionEnd 800 ms en Claude Code (hasta 4.300 ms con `CLAUDE_CODE_SESSIONEND_HOOKS_TIMEOUT_MS`), 2.200 ms en Codex, 8.000 ms en OpenCode. El `except` de `capture_end` no corre si el lanzador mata antes de 5 s. |
| 3 Important | correcto | `_guardar_pendiente` devolvía la ruta en `FileExistsError` sin mirar el contenido; `replay` saltaba en silencio los inválidos y `status` contaba por nombre. |
| 4 Minor | correcto | Con write-ahead pasa a ser el caso normal cuando el lanzador mata tras publicar. |
| 5 Minor | correcto | `_reencolar_capturas_pendientes` corría antes del bucle con `budget_ms`/`max_n`. |

## Diseño aplicado

- **Write-ahead** (`journal-capture.py`, `_capture_end`): con el envelope construido y ANTES de `_journal_queue_dir`/`_asegurar_gitignore_local`/`ob.escribir`, `_guardar_pendiente` crea `.claude/session-prompts-pendiente-<event_id>.json` (O_EXCL, O_NOFOLLOW, sin fsync). Tras `ob.escribir` con éxito, `borrar_pendiente` (`os.remove`: no sigue enlaces ni borra directorios). Si el write-ahead falla, la publicación sigue (sin red de seguridad). Si la publicación falla con CUALQUIER `OSError`/`ValueError`/`AttributeError`, o el proceso muere, el pendiente sobrevive: `capture_end` ya no compara cadenas, solo mira si el write-ahead quedó escrito.
- Un write-ahead a medias (fallo de `os.write`, p. ej. disco lleno) borra su propio fichero y relanza: no deja un pendiente truncado.
- **Pendiente existente** (`FileExistsError`): solo cuenta como guardado si `pendiente_propio` lo lee como fichero regular de un enlace sin redirección (`JIO.read`), objeto JSON con el mismo `event_id` y el mismo `session_id`. Si no, devuelve `None`.
- **Replay** (`journal.py`, `_reencolar_capturas_pendientes`): por pendiente, en orden de nombre, respetando `budget_ms` (desde el `inicio` de `replay`) y `max_n` (tope propio de la reposición; el drenaje conserva el suyo). Lo que no cabe: aviso «N cierre(s) pendiente(s) de SessionEnd no caben en el presupuesto: quedan para el próximo arranque».
  - inválido (no `pendiente_propio` o `_validar_envelope` falla) → cuarentena: `os.rename` a `<nombre>.invalido[-N]` sin pisar nombres existentes; aviso con la ruta relativa. Excepción: un fichero regular inválido con mtime < 5 s (`PENDIENTE_EN_CURSO_S`) se deja, porque puede ser el write-ahead de un SessionEnd vivo que aún escribe sus bytes.
  - envelope ya en la cola (`ob._localizar` en `outbox/`, `processing/` —incluido `.claiming`—, `done/` o `dead-letter/`) → se borra el pendiente sin aviso.
  - si no, `ob.escribir` + borrar + aviso «de vuelta en la cola»; si falla, se conserva y aviso con remedio.
- **Status**: `_clasificar_pendientes` → válidos (incluye inválidos recientes en curso; remedio `journal.py replay`), inválidos (remedio `journal.py replay`, que los pone en cuarentena) y en cuarentena (remedio: revisar y borrar a mano los `.invalido`; nunca se adoptan).
- `outbox.py` sin cambios: `_localizar` se usa a través del `GuardedOutbox` (delegación por `__getattr__`).

## Runtimes

- Claude Code: el lanzador mata al hijo a 0,8 s (hasta 4,3 s si el usuario sube `CLAUDE_CODE_SESSIONEND_HOOKS_TIMEOUT_MS`). El pendiente ya existe antes de la E/S lenta: sobrevive al kill y el SessionStart siguiente lo repone.
- Codex: igual, a 2,2 s.
- OpenCode: 8 s de presupuesto del hijo; antes de eso puede saltar el plazo de 5 s de la E/S (`except` → pendiente ya escrito, aviso en stderr) o el kill a 8 s (pendiente igualmente).

## Coste del camino feliz

Microbenchmark (Windows, `%TEMP%`, 300 iteraciones de `_guardar_pendiente` + `borrar_pendiente`, envelope de ~400 B, máquina sin la suite):
mediana **7,1 ms**, p95 15,8 ms, máximo 35 ms. Desglose (medianas, 200 iteraciones): validación de la cadena de `.claude/`
(`JIO.directory`, CWE-59) 4,2 ms; create O_EXCL + write + close 1,8 ms; `os.remove` 0,75 ms. `borrar_pendiente` usa `os.remove`
directo (no sigue enlaces ni borra directorios): se ahorra el `lstat` de `JIO.IO.file` (0,43 ms). Frente al presupuesto del hijo
(800 ms en Claude Code) es < 1 %. Con carga (suite en paralelo) la mediana subió a 13,6 ms.

## Tests nuevos (agent-kits/shared/test_journal.py)

RED b87ed29 (13 fallan por AssertionError): cola ya inicializada + atasco dentro de `_escribir_atomico`; pendiente presente
ANTES de `ob.escribir` y superviviente a un `BaseException` (kill simulado); kill REAL con `os._exit(137)` en un subproceso;
camino feliz (cola virgen e inicializada) sin pendiente final; cualquier fallo de publicación sin comparar cadenas; inválidos
(vacío, truncado, directorio, `event_id` distinto) a cuarentena con aviso de ruta relativa, una sola vez, y `status` aparte;
`status` sin dar por válidos los inválidos; enlace simbólico (skip en Windows sin privilegio) a cuarentena sin tocar el destino;
`_guardar_pendiente` no da por guardado un existente inválido; envelope ya publicado → borrado sin aviso; reposición con
`max_n` y con `budget_ms`. Sustituido `test_una_captura_pendiente_ajena_o_corrupta_por_atasco_se_ignora_sin_borrarla` (su
comportamiento era el gap 3) por `..._con_nombre_ajeno_se_ignora_sin_tocarla`.
GREEN 93b4c54 añade: inválido reciente (< 5 s) no va a cuarentena; write-ahead a medias (ENOSPC) no deja truncado y la captura
publica igual; la cuarentena no pisa `.invalido` existentes (`-1`), y sin nombre libre o sin poder renombrar se queda.

## Verificación

- `pytest -q -n 2 agent-kits/shared/test_journal.py` (con `--cov`) → `230 passed, 11 skipped in 223.35s`.
- Suites del journal y hooks (17 ficheros: test_journal + tests/test_{audit_journal,bench_session_end,bench_hooks,hooks_config,
  hooks_shell,hook_processes,journal_initiative_at_capture,journal_single_current_initiative_rule,session_context,
  memory_local_recovery,memory_recovery_protocol,fix9_plazos_inyectados,red_line_replay_and_doc_notes,hook_network_egress,
  console_encoding,test_names_by_behaviour}) con `-n 2` → `1318 passed, 2 failed, 11 skipped in 1030.58s`:
  - `test_hook_processes.py::test_h29_con_un_descendiente_vivo_la_limpieza_sigue`: pasa en solitario (`1 passed`); fallo por carga.
  - `test_console_encoding.py::test_las_suites_tambien_decodifican_a_sus_hijos_como_utf8`: señalaba el `subprocess.run` del test
    nuevo sin `encoding=` (corregido); queda `skills/training-data-services/scripts/test_export_cases.py:[287, 1173]`, previo y ajeno.
- `ledger-lint` → `0 incoherencias · 2 avisos` (exit 0; avisos previos: T-02 y tamaño del ledger).
- `scope-check --base 35eac92` → exit 0, sin avisos en stderr.
- `export-interop.py --check` → `84 ficheros al día` (exit 0). `lint_plugin.py` → `0 errores · 16 avisos` (exit 0; ninguno del journal).
- Cobertura: líneas ejecutables del diff 95/95 (100 %: journal-capture 31/31, journal 64/64). `coverage-gate.py . --changed-only
  --base 35eac92 --min 90` (coverage.json de test_journal) → exit 1: journal-capture 81,68 %, journal 79,38 % por código anterior
  (fila 8, deuda aceptada) y `guardrail-check.py` 0 % (cambio staged de otra tarea en el índice compartido, no de T-39).
- Tiempo IA de fix1: 1,38 h medido (usage-meter, transcript, cobertura completa).

## Abierto

- El test del enlace simbólico se salta en Windows sin privilegio: verificar en Linux.
- La tabla de revisión (filas 1-5, columna Corrección) sigue «pendiente (fix1)»: la actualiza el orquestador con la revisión.
- Carrera aceptada: un `replay` concurrente puede adoptar el pendiente de un SessionEnd que aún publica; `escribir` es idempotente
  por `event_id` y la entrada por `session_id`.
