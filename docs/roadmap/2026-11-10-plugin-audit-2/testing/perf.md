# Rendimiento medido — plugin-audit-2

Medidas de las tareas de rendimiento. El implementer no puede escribir en `testing/` (guardarraíl del rol), así que las registró en el ledger ([tasks.md](../tasks.md)). Este fichero las recoge. La fuente de cada cifra es la evidencia de la tarea citada, salvo donde se indica otra.

## T-23 — CI en paralelo

Entorno: Linux `python:3.11-slim`, un contenedor con `-m 1g` y 4 CPU, árbol de `git archive` en LF. Las dos formas ejecutan los mismos 11.190 tests.

| Paso | CI anterior | CI nueva |
|---|---|---|
| Ficheros `tests/test_*.py` ejecutados como script | 163 s (160 de 163 repetían lo que ya recoge pytest) | 9 s (solo los 3 sin `def test`) |
| pytest | 1.340 s en serie | 615 s con `-n auto -m "not serie"` (734 s con el anfitrión cargado) |
| Paso serie (tests de tiempo de pared o de lock) | — | 55 s |
| **Total** | **1.503 s** | **679 s (45 %)** |

El tope del paso en paralelo lo marca `test_task_brief::test_ca08…`, que tarda entre 131 y 166 s.

Después del ciclo de corrección 1 desapareció el bucle de scripts. Las suites mixtas se ejecutan con envoltorios `test_suite_legada_*` y las suites que son solo script, con `test_la_suite_script_pasa`. Medido en el anfitrión con carga:

- pytest en paralelo: 11.299 passed en 969 s;
- paso serie: 14 passed;
- envoltorios: 57 s en total, dentro del paso en paralelo (45 s el de `test_lint_plugin`). Fuente: medida de la Lente D en el intento 2 de la revisión (Windows, `pytest` de los tres envoltorios → `3 passed in 57.38s`), no la evidencia de la tarea.

### Medida emparejada final (2026-12-03, orquestador)

Entorno: Docker en Windows, imagen `node:22-bookworm-slim` con `python3-pytest`, `python3-pytest-xdist` y `python3-yaml`, `docker run --init -m 1g --cpus 4`, usuario no root, árbol de `git archive` de `86f5741` en LF. Las dos formas ejecutan los mismos 14.337 tests.

| Paso | Serie | Paralelo |
|---|---|---|
| pytest `tests agent-kits/shared` | 1.314 s | 363 s con `-n 4 -m "not serie"` |
| Paso serie (`-m serie`, 58 tests) | — | 100 s |
| **Total** | **1.314 s** | **463 s (35 %)** |

Notas: `-n auto` dentro del contenedor ve 12 CPU (`--cpus 4` no cambia `nproc`) y con 1 GiB el proceso muere por memoria; la medida usa `-n 4`, como la primera. Los 10 rojos y 4 errores son los mismos en las dos formas y son del entorno, no del código: 9 tests diferenciales del guardarraíl fallan con el bash de `node:22-bookworm-slim` y pasan en `python:3.11-slim`; `test_hooks_shell::…ejecutables` falla porque el montaje desde Windows deja `hooks.json` con bit ejecutable; los 4 errores de `test_npm_payload` son el Python 3.11.2 de bookworm (o la falta de `npm` en `python:3.11-slim`). Salen igual en `ebf2ac2`.

## T-24 — hooks más ligeros (Windows, `scripts/bench-hooks.py`, 2026-12-03)

| Medida | Antes | Después |
|---|---|---|
| Lanzadores síncronos por prompt (`UserPromptSubmit`) | 1 | 0 (captura `async` en Claude; el exportador la quita en Codex hasta M-D) |
| `node` síncronos por edición (`PostToolUse`) | 2 (996 + 1.593 ms) | 1 (884 ms, handler único `post-edit`) |
| `SessionStart` sin proyecto | 621 ms | 421 ms (mediciones pareadas) |

## T-28 — sin índice FTS5 en `knowledge-find` (2026-12-03, muestras alternas)

| Corpus | Con índice | Sin índice |
|---|---|---|
| Sintético | 397 ms | 355 ms |
| Local (114 ficheros) | 777 ms | 705 ms |

El orden de las 8 consultas de caracterización es idéntico.

## T-07 — code-health sobre este repo

| Momento | Ficheros | Tiempo | Resultado |
|---|---|---|---|
| Antes | 7.644 (7.204 bajo `.pytest_cache`) | `leer()` 446,6 s; `lineas_codigo()` 64,3 s; `duplicados()` > 89 s sin terminar (perfil cortado a 600 s) | No termina |
| Exclusiones de carpetas ocultas, `worktrees/` y `site-packages/` | 439 | 37 s | `parcial: false` |
| Tope de 50 ocurrencias por ventana | 439 | 32 s | `parcial: true` (4 ventanas recortadas) |
| Ciclo de corrección 1 (`--max-pairs 0 --max-seconds 200`) | 439 | 76 s | 10.033 pares, por debajo del tope por defecto de 100.000 |

Memoria del emparejado con el fixture de 60 ficheros idénticos de 500 líneas: 75 MiB antes del tope total de pares; menos de 40 MiB después (`tracemalloc`).

Linux con 1 GiB: antes del tope por ventana, el test de rendimiento moría por falta de memoria (rc 137) con 120 ficheros idénticos.
