---
tasks: guardrail-rama-del-worktree
descripcion: >
  La guardia del implementer (`guardrail-check.py`, regla ramaPrincipal) decide la rama de un Write/Edit con la
  carpeta del proyecto, no con el repositorio que contiene el fichero. Con la disciplina `worktree`, un implementer
  que escribe en un worktree en rama de trabajo queda bloqueado si el checkout principal está en `master`, y uno que
  escribe en un repositorio ajeno en `main` pasa si el principal está en una rama. Lo destapó la Fase 4 de
  memoria-visible el 2026-12-14: el implementer tuvo que escribir con heredocs de Bash.
estado: completado      # borrador | en-progreso | completado | cancelado
creado: 2026-12-14
actualizado: 2026-12-14
flujo: rapido             # vía rápida de /dev-cycle: sin spec/evaluación/plan; conserva verificación + revisión de dos lentes
changelog: Fixed
verificacion: obligatoria # cada `### T-XX` lleva `- **Verificación**:`; ledger-lint lo exige
test-plan: n/a (sin UI)   # hook PreToolUse con tests unitarios y de CLI
---

# Checklist de Tareas — guardrail-rama-del-worktree (vía rápida)

| | |
|---|---|
| **Estado** | completado |
| **Fecha** | 2026-12-14 |
| **Plan** | n/a — **vía rápida** (sin spec, evaluación ni plan; ledger ligero, verificación y revisión de dos lentes) |

> **⚠️ Ledger canónico de progreso.** Este fichero es la **fuente única de verdad** del avance del cambio.

> **Autorización.** Objetivo permanente del usuario: «implementa todo el roadmap, toma las mejores decisiones para que sea un software de producción, robusto, con buen rendimiento y código limpio». Desde el 2026-12-14 implementa Claude (Codex suspendido para implementar), revisa Claude Opus 5.5. Rama `fix/guardrail-worktree-branch` desde `master` (`e308726`, v4.1.0).

- **Retro**: exenta (vía rápida)

## Fase 1 — rama del repositorio que contiene el fichero

**Estado**: completado · **Estimado**: 1,5h IA · **Real**: — · **Lentes**: A + B + **C** (guardia de seguridad)

### T-01 — La regla ramaPrincipal juzga la rama del repositorio de cada fichero escrito

- **Descripción**: en `decide`, para Write/Edit/MultiEdit/NotebookEdit con `ramaPrincipal`, cada ruta absoluta fuera del proyecto se juzga con la rama del repositorio git que la contiene (el directorio con `.git` más cercano, fichero o carpeta, sin exigir que el fichero exista). Una ruta dentro del proyecto, una relativa o una que no está en ningún repositorio siguen con la rama del proyecto, como hasta ahora. El ledger (`tasks.md`) sigue permitido en la rama principal de cualquier repositorio.
- **Changelog**: La guardia del implementer decide la rama por el repositorio del fichero escrito: un worktree en rama de trabajo ya no se bloquea porque el checkout principal esté en `master`, y un repositorio ajeno en `main` ya no pasa.
- **Estado**: completado
- **Cerrada**: 2026-12-15
- **Tipo**: fix
- **Tiempo IA (ejec.)**: est. 1,5h · real —
- **Dependencias**: —
- **Archivos**: `agent-kits/shared/guardrail-check.py`, `agent-kits/shared/native-guardrail.py` (la guardia nativa memoriza la rama por repositorio), `agent-kits/shared/test_guardrail_rama_del_repositorio_del_fichero.py`, `docs/roadmap/README.md` (fila de la iniciativa que añade `roadmap-sync`), `CHANGELOG.md`, `CHANGELOG.es.md`
- **Verificación**:
  - `python -m pytest -q -n 2 agent-kits/shared/test_guardrail_rama_del_repositorio_del_fichero.py agent-kits/shared/test_guardrail_check.py` → verde.
  - `python -m pytest -q -n 2 agent-kits/shared/ -k guardrail` → verde.

> **No mezclar sin el fix1.** La revisión del intento 1 halló una regresión de seguridad frente a `master` (alias de ruta 8.3, `\\?\` o junction con un `.git` anidado en rama). Diseño del fix1 (orquestador, 2026-12-14): clasificar cada ruta resolviéndola contra el proyecto (`..` incluido) y canonicalizándola con `os.path.realpath`; si la ruta real cae bajo la raíz real del proyecto, decide la rama del proyecto (nunca un `.git` intermedio); solo una ruta real fuera del proyecto busca su repositorio; una rama ilegible de un repositorio externo decide como la del proyecto; no recorrer rutas UNC. Declarar `native-guardrail.py` en `Archivos` y pegar RED, GREEN y Verificaciones.

**Criterios de aceptación**

- [x] Un Write a un fichero de un worktree en `feature/x` pasa aunque la carpeta del proyecto esté en `master`.
- [x] Un Write a un fichero de otro repositorio en `main` se deniega aunque la carpeta del proyecto esté en una rama de trabajo.
- [x] Un Write dentro del proyecto o con ruta relativa sigue decidiéndose con la rama del proyecto (sin regresión de los tests existentes).
- [x] Una ruta absoluta fuera de cualquier repositorio sigue la rama del proyecto.
- [x] El `tasks.md` de otro repositorio en `main` sigue permitido.

**Evidencia** · 2026-12-14/15 · Claude (Codex suspendido para implementar).

- RED `a83eaf7`: `python -m pytest -q agent-kits/shared/test_guardrail_rama_del_repositorio_del_fichero.py` → `3 failed, 3 passed` (worktree en rama con el principal en master, repositorio ajeno en main y git worktree real).
- GREEN `6492139` (decide): los 6 en verde y `test_guardrail_check.py` sin regresión → `650 passed`.
- RED `3f807a3` (guardia nativa): un parche al worktree en rama y al proyecto en master continuaba → `1 failed`. GREEN `f4dd592`: la rama se memoriza por repositorio → `878 passed` con `test_native_guardrail.py` y `test_guardrail_check.py`.
- **fix1** (revisión intento 1). RED `f2ec8bb` → `4 failed, 8 passed`: alias (junction/symlink) del proyecto en main con `.git` anidado en rama, repositorio ajeno en main alcanzado con `..`, `.git` roto fuera del proyecto y ruta UNC recorrida. GREEN `f41f110`: la ruta se resuelve contra el proyecto y se canonicaliza con `realpath` antes de clasificarla; la rama ilegible de un repositorio externo decide como la del proyecto; las rutas UNC no se recorren → `883 passed` con las tres suites.
- Verificación tras el fix1: `python -m pytest -q -n 2 agent-kits/shared/test_guardrail_rama_del_repositorio_del_fichero.py agent-kits/shared/test_guardrail_check.py` → `656 passed in 22.03s`. La segunda (`-k guardrail` sobre `agent-kits/shared/`) se ejecuta en la réplica Linux de la CI; resultado: `5098 passed, 6 skipped` (Linux, Python 3.11). La de hooks (`tests -k "guardrail or native or hooks"`) sacó 1 rojo real: faltaba la fila de esta iniciativa en `docs/roadmap/README.md`, añadida con `roadmap-sync.py`; ahora `tests/test_roadmap_index.py` → `77 passed`.
- **fix2** (revisión intento 2). RED `09f6468` → `1 failed, 13 passed`: un prefijo de ruta larga (`\\?\`) hacia un repositorio ajeno en main pasaba porque la salida de las rutas `//…` iba antes de `realpath`. GREEN: `_ruta_local` quita el prefijo de ruta larga o de dispositivo (también el `//C:` que deja `normpath`) y traduce el recurso administrativo de este equipo (`\\localhost\C$`, `127.0.0.1`, `::1` o el propio nombre) a su unidad; solo una UNC de red real no se recorre. `docs/roadmap/README.md` declarado en `Archivos`.
- Verificación tras el fix2: `python -m pytest -q -n 2 agent-kits/shared/test_guardrail_rama_del_repositorio_del_fichero.py agent-kits/shared/test_guardrail_check.py agent-kits/shared/test_native_guardrail.py` → `885 passed in 27.28s`.
- Rojo de la réplica Linux tras el fix2: `test_hook_network_egress` → `2 failed` por `import socket` en un script que alcanzan los hooks. `c0a8609`: el nombre del equipo sale de `COMPUTERNAME`/`uname` → `976 passed` con egress y las tres suites.
- **Ciclo 2** (intentos 4-6; el usuario eligió «Ciclo nuevo: lista blanca» el 2026-12-15 tras agotar el bucle con 2 Important de la clase de alias, sin regresión frente a `master`). RED `b84c3e1` → `5 failed, 12 passed, 1 skipped`: toda UNC (también `\\.\UNC\localhost`, `127.0.0.2`, `127.1`, `localhost.`) se deniega sin tocar la red, un volumen por GUID hacia un repositorio ajeno en main se deniega, una forma no clasificable (`GLOBALROOT` inexistente, `\\.\PhysicalDrive99`) se deniega, y en POSIX la doble barra es absoluta. Las dos pruebas UNC anteriores pasan a esperar el rechazo (cambio de conducta deliberado: antes la UNC decidía con la rama del proyecto). GREEN `4c4cf0e`: `_forma_local` por lista blanca sustituye a `_ruta_local` y a la lista de hosts locales.
- Verificación tras el ciclo 2: `python -m pytest -q -n 2 agent-kits/shared/test_guardrail_rama_del_repositorio_del_fichero.py agent-kits/shared/test_guardrail_check.py agent-kits/shared/test_native_guardrail.py tests/test_hook_network_egress.py` → `979 passed, 1 skipped in 63.43s`; `guardrail-check.py` compila sin avisos de escape.
- Rojo de la réplica Linux del ciclo 2: la prueba de UNC sin recorrer exigía no llamar a `realpath` también en POSIX, donde `//` es una ruta absoluta; `6534ed8` la limita a Windows → `5098 passed` en las guardias de Linux y `17 passed, 1 skipped` en Windows.
- **fix del intento 4**: con el proyecto abierto por una ruta de red toda escritura se denegaba. RED `7ddfad7` → `1 failed, 17 passed, 1 skipped`. GREEN: dentro del proyecto decide su rama antes de rechazar la red. Verificación: `python -m pytest -q -n 2 agent-kits/shared/test_guardrail_rama_del_repositorio_del_fichero.py agent-kits/shared/test_guardrail_check.py agent-kits/shared/test_native_guardrail.py tests/test_hook_network_egress.py` → `980 passed, 1 skipped in 61.09s`.

## Revisión de dos lentes — intento 1: T-01 - 4 Important (regresion de seguridad con alias de ruta y .git anidado, repositorio ajeno por .., alcance y evidencia) y 2 Minor al fix1 (T-01)

**Veredicto del plugin**: gaps (T-01)

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-01"],"hallazgos":[{"correccion":"fix1: canonicalizar con realpath antes del prefijo y no juzgar como externo nada que caiga bajo la raiz real del proyecto","estado":"pendiente","evidencia":"agent-kits/shared/guardrail-check.py:3129,3134 (sonda scratchpad grw/rev/probe.py)","gap":"regresion frente a master: con un .git anidado en rama dentro del proyecto en main, un Write por ruta 8.3, prefijo de ruta larga o junction pasa porque el prefijo no resuelve alias y el paseo se para en el .git intermedio (CWE-41, CWE-59)","grado":"Important","id":"H1","origen":["C"],"reclasificado_desde":null,"tareas":["T-01"]},{"correccion":"fix1: resolver la ruta contra el proyecto antes de clasificarla","estado":"pendiente","evidencia":"agent-kits/shared/guardrail-check.py:130,3126","gap":"un repositorio ajeno en main es alcanzable con .. : normalize_path deja la ruta relativa y _repositorio_externo devuelve None, asi que decide la rama del proyecto","grado":"Important","id":"H2","origen":["B"],"reclasificado_desde":null,"tareas":["T-01"]},{"correccion":"fix1: declararlo en Archivos","estado":"pendiente","evidencia":"docs/roadmap/2026-12-14-guardrail-rama-del-worktree/tasks.md Archivos de T-01","gap":"scope-check sale 1: native-guardrail.py no esta en Archivos","grado":"Important","id":"H3","origen":["A"],"reclasificado_desde":null,"tareas":["T-01"]},{"correccion":"fix1","estado":"pendiente","evidencia":"docs/roadmap/2026-12-14-guardrail-rama-del-worktree/tasks.md bloque de T-01","gap":"falta en el ledger la linea RED, la evidencia GREEN y la salida pegada de las Verificaciones; criterios sin marcar","grado":"Important","id":"H4","origen":["A"],"reclasificado_desde":null,"tareas":["T-01"]},{"correccion":"fix1: rama ilegible de un repositorio externo decide como la del proyecto o deniega","estado":"pendiente","evidencia":"agent-kits/shared/guardrail-check.py:3134,3174-3176","gap":"falla abierto con un .git roto fuera del proyecto: la rama None no esta en MAIN_BRANCHES y el Write pasa; en master se denegaba (CWE-636)","grado":"Minor","id":"H5","origen":["C"],"reclasificado_desde":null,"tareas":["T-01"]},{"correccion":"fix1: no recorrer rutas UNC o acotar el paseo","estado":"pendiente","evidencia":"agent-kits/shared/guardrail-check.py:3134; hooks/hooks.json:10","gap":"un Write a una ruta UNC inexistente bloquea 7,4 s en el paseo por os.path.exists frente a un timeout del hook de 10 s","grado":"Minor","id":"H6","origen":["B"],"reclasificado_desde":null,"tareas":["T-01"]}],"id":"R1:T-01","intento":1,"lentes":{"A":"hallazgos","B":"hallazgos","C":"hallazgos","D":"no-aplica"},"registro":"revision","resultado":{"T-01":"con-hallazgos"},"seleccion":{"C":{"marcada":true,"motivo":"guardia de seguridad del implementer (ADR-023)"},"D":{"marcada":false,"motivo":"sin motivos de rendimiento por ruta; la lente B midio el paseo UNC"},"rango":"master..f4dd592"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Important | regresion frente a master: con un .git anidado en rama dentro del proyecto en main, un Write por ruta 8.3, prefijo de ruta larga o junction pasa porque el prefijo no resuelve alias y el paseo se para en el .git intermedio (CWE-41, CWE-59) (C) | T-01 | pendiente: fix1: canonicalizar con realpath antes del prefijo y no juzgar como externo nada que caiga bajo la raiz real del proyecto | agent-kits/shared/guardrail-check.py:3129,3134 (sonda scratchpad grw/rev/probe.py) |
| 2 | Important | un repositorio ajeno en main es alcanzable con .. : normalize_path deja la ruta relativa y _repositorio_externo devuelve None, asi que decide la rama del proyecto (B) | T-01 | pendiente: fix1: resolver la ruta contra el proyecto antes de clasificarla | agent-kits/shared/guardrail-check.py:130,3126 |
| 3 | Important | scope-check sale 1: native-guardrail.py no esta en Archivos (A) | T-01 | pendiente: fix1: declararlo en Archivos | docs/roadmap/2026-12-14-guardrail-rama-del-worktree/tasks.md Archivos de T-01 |
| 4 | Important | falta en el ledger la linea RED, la evidencia GREEN y la salida pegada de las Verificaciones; criterios sin marcar (A) | T-01 | pendiente: fix1 | docs/roadmap/2026-12-14-guardrail-rama-del-worktree/tasks.md bloque de T-01 |
| 5 | Minor | falla abierto con un .git roto fuera del proyecto: la rama None no esta en MAIN_BRANCHES y el Write pasa; en master se denegaba (CWE-636) (C) | T-01 | pendiente: fix1: rama ilegible de un repositorio externo decide como la del proyecto o deniega | agent-kits/shared/guardrail-check.py:3134,3174-3176 |
| 6 | Minor | un Write a una ruta UNC inexistente bloquea 7,4 s en el paseo por os.path.exists frente a un timeout del hook de 10 s (B) | T-01 | pendiente: fix1: no recorrer rutas UNC o acotar el paseo | agent-kits/shared/guardrail-check.py:3134; hooks/hooks.json:10 |

Selección (`review-lens-select`, `master..f4dd592`): C marcada · D no marcada.
Lentes: A con hallazgos · B con hallazgos · C con hallazgos · D no aplica. Resultado: 0 Critical, 4 Important, 2 Minor. Por tarea: T-01 con hallazgos.
<!-- fin del registro de revisión -->

## Revisión de dos lentes — intento 2: T-01 - fix1 cierra los 6 hallazgos del intento 1; 2 Important nuevos (prefijo de dispositivo antes de realpath y alcance del indice) al fix2 (T-01)

**Veredicto del plugin**: gaps (T-01)

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-01"],"hallazgos":[{"correccion":"fix2: quitar el prefijo de dispositivo y traducir los recursos administrativos locales a su unidad antes de clasificar; solo una UNC de red real no se recorre","estado":"pendiente","evidencia":"agent-kits/shared/guardrail-check.py:3133-3134 (sonda scratchpad grw/rev2/probe.py)","gap":"regresion del fix1: la salida temprana de las rutas que empiezan por dos barras va antes de realpath, asi que un prefijo de ruta larga o de dispositivo hacia un repositorio ajeno en main no se recorre y decide la rama del proyecto (CWE-41)","grado":"Important","id":"H1","origen":["C"],"reclasificado_desde":null,"tareas":["T-01"]},{"correccion":"fix2: declararlo en Archivos","estado":"pendiente","evidencia":"docs/roadmap/2026-12-14-guardrail-rama-del-worktree/tasks.md Archivos de T-01","gap":"scope-check sale 1: docs/roadmap/README.md, la fila del indice que anadio roadmap-sync, no esta en Archivos","grado":"Important","id":"H2","origen":["A"],"reclasificado_desde":null,"tareas":["T-01"]}],"id":"R2:T-01","intento":2,"lentes":{"A":"hallazgos","B":"sin-hallazgos","C":"hallazgos","D":"no-aplica"},"registro":"revision","resultado":{"T-01":"con-hallazgos"},"seleccion":{"C":{"marcada":true,"motivo":"guardia de seguridad del implementer (ADR-023)"},"D":{"marcada":false,"motivo":"sin motivos de rendimiento por ruta; la lente B midio realpath"},"rango":"b15e34e..2984a22"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Important | regresion del fix1: la salida temprana de las rutas que empiezan por dos barras va antes de realpath, asi que un prefijo de ruta larga o de dispositivo hacia un repositorio ajeno en main no se recorre y decide la rama del proyecto (CWE-41) (C) | T-01 | pendiente: fix2: quitar el prefijo de dispositivo y traducir los recursos administrativos locales a su unidad antes de clasificar; solo una UNC de red real no se recorre | agent-kits/shared/guardrail-check.py:3133-3134 (sonda scratchpad grw/rev2/probe.py) |
| 2 | Important | scope-check sale 1: docs/roadmap/README.md, la fila del indice que anadio roadmap-sync, no esta en Archivos (A) | T-01 | pendiente: fix2: declararlo en Archivos | docs/roadmap/2026-12-14-guardrail-rama-del-worktree/tasks.md Archivos de T-01 |

Selección (`review-lens-select`, `b15e34e..2984a22`): C marcada · D no marcada.
Lentes: A con hallazgos · B sin hallazgos · C con hallazgos · D no aplica. Resultado: 0 Critical, 2 Important, 0 Minor. Por tarea: T-01 con hallazgos.
<!-- fin del registro de revisión -->

## Revisión de dos lentes — intento 3: T-01 - fix2 verificado y sin regresion frente a master; 2 Important de la clase de alias y 1 Minor; bucle de 3 agotado (T-01)

**Veredicto del plugin**: gaps (T-01)

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-01"],"hallazgos":[{"correccion":"ciclo 2: lista blanca de formas clasificables y fallo cerrado para el resto","estado":"pendiente","evidencia":"agent-kits/shared/guardrail-check.py:3134-3141 (sonda scratchpad grw/rev3/p3.py)","gap":"la clase de alias sigue abierta en Windows porque _ruta_local reconoce forma a forma: Volume GUID, GLOBALROOT y punto UNC localhost hacia un repositorio ajeno en main deciden la rama del proyecto (CWE-41; no es regresion frente a master)","grado":"Important","id":"H1","origen":["C"],"reclasificado_desde":null,"tareas":["T-01"]},{"correccion":"ciclo 2: la UNC solo existe en Windows; en POSIX la doble barra es una barra","estado":"pendiente","evidencia":"agent-kits/shared/guardrail-check.py:3140-3153","gap":"en Linux y macOS una ruta absoluta con doble barra inicial se toma por UNC y decide la rama del proyecto aunque el kernel la resuelva a un repositorio ajeno en main (CWE-41; no es regresion frente a master)","grado":"Important","id":"H2","origen":["B"],"reclasificado_desde":null,"tareas":["T-01"]},{"correccion":"ciclo 2: misma lista blanca","estado":"pendiente","evidencia":"agent-kits/shared/guardrail-check.py:3123","gap":"alias de loopback fuera de la lista de hosts locales (127.0.0.2, 127.1, localhost con punto, IPv6 literal)","grado":"Minor","id":"H3","origen":["C"],"reclasificado_desde":null,"tareas":["T-01"]}],"id":"R3:T-01","intento":3,"lentes":{"A":"sin-hallazgos","B":"hallazgos","C":"hallazgos","D":"no-aplica"},"registro":"revision","resultado":{"T-01":"con-hallazgos"},"seleccion":{"C":{"marcada":true,"motivo":"guardia de seguridad del implementer (ADR-023)"},"D":{"marcada":false,"motivo":"sin motivos de rendimiento; gethostname medido en 29 ms por mil llamadas"},"rango":"f3738d9..ad4b383"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Important | la clase de alias sigue abierta en Windows porque _ruta_local reconoce forma a forma: Volume GUID, GLOBALROOT y punto UNC localhost hacia un repositorio ajeno en main deciden la rama del proyecto (CWE-41; no es regresion frente a master) (C) | T-01 | pendiente: ciclo 2: lista blanca de formas clasificables y fallo cerrado para el resto | agent-kits/shared/guardrail-check.py:3134-3141 (sonda scratchpad grw/rev3/p3.py) |
| 2 | Important | en Linux y macOS una ruta absoluta con doble barra inicial se toma por UNC y decide la rama del proyecto aunque el kernel la resuelva a un repositorio ajeno en main (CWE-41; no es regresion frente a master) (B) | T-01 | pendiente: ciclo 2: la UNC solo existe en Windows; en POSIX la doble barra es una barra | agent-kits/shared/guardrail-check.py:3140-3153 |
| 3 | Minor | alias de loopback fuera de la lista de hosts locales (127.0.0.2, 127.1, localhost con punto, IPv6 literal) (C) | T-01 | pendiente: ciclo 2: misma lista blanca | agent-kits/shared/guardrail-check.py:3123 |

Selección (`review-lens-select`, `f3738d9..ad4b383`): C marcada · D no marcada.
Lentes: A sin hallazgos · B con hallazgos · C con hallazgos · D no aplica. Resultado: 0 Critical, 2 Important, 1 Minor. Por tarea: T-01 con hallazgos.
<!-- fin del registro de revisión -->

## Revisión de dos lentes — intento 4: T-01 - ciclo 2: la lista blanca cierra la clase de alias; 1 Important de un proyecto en ruta de red — ciclo 2, abierto con OK del usuario: «Ciclo nuevo: lista blanca» (T-01)

**Veredicto del plugin**: gaps (T-01)

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-01"],"hallazgos":[{"correccion":"fix: decidir dentro del proyecto antes de rechazar la UNC","estado":"pendiente","evidencia":"agent-kits/shared/guardrail-check.py:3175-3178,3215 (sonda scratchpad grw/rev4 W1 y W2)","gap":"con el proyecto en una ruta de red (wsl.localhost, recurso compartido) toda escritura del implementer se deniega, tambien las relativas con el proyecto en rama: la comprobacion de UNC va antes de la de dentro del proyecto; regresion frente a master","grado":"Important","id":"H1","origen":["B"],"reclasificado_desde":null,"tareas":["T-01"]}],"id":"R4:T-01","intento":4,"lentes":{"A":"sin-hallazgos","B":"hallazgos","C":"sin-hallazgos","D":"no-aplica"},"registro":"revision","resultado":{"T-01":"con-hallazgos"},"seleccion":{"C":{"marcada":true,"motivo":"guardia de seguridad del implementer (ADR-023)"},"D":{"marcada":false,"motivo":"sin motivos de rendimiento"},"rango":"420dbbe..0a936c9"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Important | con el proyecto en una ruta de red (wsl.localhost, recurso compartido) toda escritura del implementer se deniega, tambien las relativas con el proyecto en rama: la comprobacion de UNC va antes de la de dentro del proyecto; regresion frente a master (B) | T-01 | pendiente: fix: decidir dentro del proyecto antes de rechazar la UNC | agent-kits/shared/guardrail-check.py:3175-3178,3215 (sonda scratchpad grw/rev4 W1 y W2) |

Selección (`review-lens-select`, `420dbbe..0a936c9`): C marcada · D no marcada.
Lentes: A sin hallazgos · B con hallazgos · C sin hallazgos · D no aplica. Resultado: 0 Critical, 1 Important, 0 Minor. Por tarea: T-01 con hallazgos.
<!-- fin del registro de revisión -->

## Revisión de dos lentes — intento 5: T-01 - fix del intento 4 verificado; 0 Critical ni Important; 1 Minor que deniega de mas a deuda (T-01)

**Veredicto del plugin**: limpio

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-01"],"hallazgos":[{"correccion":"deuda con destino BACKLOG de mantenimiento de la guardia: comparar el prefijo del proyecto sin distinguir mayusculas en Windows","estado":"deuda","evidencia":"agent-kits/shared/guardrail-check.py:129-131,3166-3168 (sonda scratchpad grw/rev5/p5.py)","gap":"con el proyecto en una ruta de red, una ruta absoluta dentro del proyecto con otra capitalizacion del host o del recurso se deniega de mas: normalize_path compara con mayusculas y la UNC se rechaza; no deja pasar nada","grado":"Minor","id":"H1","origen":["B"],"reclasificado_desde":null,"tareas":["T-01"]}],"id":"R5:T-01","intento":5,"lentes":{"A":"sin-hallazgos","B":"hallazgos","C":"sin-hallazgos","D":"no-aplica"},"registro":"revision","resultado":{"T-01":"limpia"},"seleccion":{"C":{"marcada":true,"motivo":"guardia de seguridad del implementer (ADR-023)"},"D":{"marcada":false,"motivo":"coste medido por la lente B: 50-120 ms por Write en un proyecto de red"},"rango":"0a936c9..58c9920"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Minor | con el proyecto en una ruta de red, una ruta absoluta dentro del proyecto con otra capitalizacion del host o del recurso se deniega de mas: normalize_path compara con mayusculas y la UNC se rechaza; no deja pasar nada (B) | T-01 | deuda aceptada: deuda con destino BACKLOG de mantenimiento de la guardia: comparar el prefijo del proyecto sin distinguir mayusculas en Windows | agent-kits/shared/guardrail-check.py:129-131,3166-3168 (sonda scratchpad grw/rev5/p5.py) |

Selección (`review-lens-select`, `0a936c9..58c9920`): C marcada · D no marcada.
Lentes: A sin hallazgos · B con hallazgos · C sin hallazgos · D no aplica. Resultado: 0 Critical, 0 Important, 1 Minor. Por tarea: T-01 limpia.
<!-- fin del registro de revisión -->
