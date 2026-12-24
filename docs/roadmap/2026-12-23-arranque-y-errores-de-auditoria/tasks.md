---
tasks: arranque-y-errores-de-auditoria
descripcion: >
  El arranque de sesión compila los mismos módulos decenas de veces, y tres scripts dan resultados equivocados: una pieza de
  Confluence que ya no existe, tareas canceladas en las notas de cambios y avisos falsos de alcance.
estado: completado     # borrador | en-progreso | completado | cancelado
creado: 2026-12-23
actualizado: 2026-12-23
flujo: rapido             # vía rápida de /dev-cycle: sin spec/evaluación/plan; conserva verificación + revisión de dos lentes
changelog: Fixed
verificacion: obligatoria # cada `### T-XX` lleva `- **Verificación**:`; ledger-lint lo exige
test-plan: n/a (sin UI nueva)   # correcciones con pruebas de comportamiento
---

# Checklist de Tareas — arranque-y-errores-de-auditoria (vía rápida)

| | |
|---|---|
| **Estado** | completado |
| **Fecha** | 2026-12-23 |
| **Plan** | n/a — **vía rápida** (sin spec, evaluación ni plan; ledger ligero, verificación y revisión de dos lentes) |

> **⚠️ Ledger canónico de progreso.** Este fichero es la **fuente única de verdad** del avance del cambio.

- **Retro**: exenta (vía rápida)

## Fase 1 — arranque más ligero y tres errores

**Estado**: completado · **Estimado**: 4h IA · **Real**: — · **Lentes**: A + B

### T-01 — El arranque de sesión compila cada módulo una sola vez

- **Descripción**: Los hooks cargan módulos por ruta y crean una instancia nueva cada vez, lo que recompila el mismo fichero en cada carga. Se memoriza el código compilado por ruta y contenido dentro del proceso, sin compartir instancias ni escribir ficheros `.pyc`.
- **Changelog**: El arranque de sesión gasta menos CPU, porque deja de compilar los mismos ficheros varias veces.
- **Estado**: completado
- **Cerrada**: 2026-12-24
- **Tipo**: fix
- **Tiempo IA (ejec.)**: est. 2h · real —
- **Dependencias**: —
- **Archivos**: `hooks/`, `agent-kits/shared/`, `interop/`, `tests/`, `CHANGELOG.md`, `CHANGELOG.es.md`, `docs/observability.md`, `docs/en/observability.md` (añadidos al implementar: explican cómo cargan los hooks sus servicios), `docs/roadmap/README.md` (fila de la iniciativa, del commit que creó este ledger)
- **Verificación**:
  - `python -m pytest -q tests/test_hook_processes.py` → verde.
  - `python scripts/lint_plugin.py` → sin errores.

**Criterios de aceptación**

- [x] En un arranque, ningún fichero se compila más de una vez por proceso; una prueba cuenta las compilaciones.
- [x] La salida del hook es la misma antes y después, en startup, resume y compact.
- [x] Cada carga conserva su propio estado y no se crea ningún `__pycache__` en el proyecto.
- [x] La medida de CPU antes y después queda en el ledger, en Windows y con el mismo método.
- [x] Funciona igual en Claude Code, Codex y OpenCode, y sin el supervisor de Windows.

RED: `tests/test_hooks_compile_each_module_once.py` falló con 16 failed, 4 errors: local-read.py se compila 17 veces o mas en startup y resume, y ledger-lint.py se repite en los hooks del ledger · 2026-12-23.

**Evidencia**

- RED `46878cd`: `16 failed, 4 errors`. GREEN: `20 passed` en Windows, y también en verde en Linux con Python 3.14 (`352 passed, 4 skipped` con las pruebas de sesión, alcance, revisión y changelog; dos de `test_session_context.py` fallaron allí porque la copia no era un repositorio git y pasan en uno: `68 passed, 4 skipped`).
- `agent-kits/shared/code-memo.py` envuelve la compilación del cargador estándar de Python dentro del proceso. Cada cargador sigue leyendo el fichero y haciendo sus comprobaciones; el código se reutiliza solo si los bytes son iguales. No cambia ningún cargador.
- Lo activa el script del hook (`session-context.py`, `subagent-progress.py` y `ledger-post.py`), no el supervisor de Windows, así que vale igual en POSIX y en los tres runtimes. Sin el módulo, el hook funciona como antes, solo que más lento.
- Compilaciones de un `SessionStart` en el proyecto pequeño: 81 de 21 ficheros antes; 22 de 22 después (el nuevo es `code-memo.py`).
- La salida es idéntica con y sin la memoria en startup, resume y compact, y en los otros dos hooks (prueba de regresión). En la medida de CPU se comparó también con la versión anterior: idéntica en los seis casos.
- `test_hook_network_egress.py` fija el contenido revisado de los hooks: se actualizan los dos hashes y se declara la carga nueva, que no usa la red.
- La consulta de captura a kairos-mem no cambia.
- Suites afectadas por las cuatro tareas (89 ficheros), en Windows: `14 failed, 7987 passed, 23 skipped` con la máquina al 100 % y el disco lleno. Tres fallos eran de este cambio y se corrigieron: dos por declarar la carga nueva en `test_hook_network_egress.py` y uno por nombrar una skill retirada en una prueba de T-02. Los otros once eran plazos agotados o falta de disco, y pasan al repetirlos en serie: `131 passed, 1 skipped`, `459 passed` y `9 passed`. Marcadas `serie`: `24 passed`. Pruebas de Node de los hooks: `297 pass, 0 fail, 1 skipped`.

CPU del árbol de procesos por el lanzador real (Job Object de Windows), Python 3.13, mediana de 9 pasadas por versión, intercaladas en orden alterno y con la primera pareja descartada. Proyectos sintéticos, máquina compartida:

| Caso | Antes (mín-máx) | Después (mín-máx) | Cambio |
|---|---|---|---|
| SessionStart startup, proyecto pequeño | 2797 ms (2703-3047) | 1578 ms (1484-1750) | -44 % |
| SessionStart compact, proyecto pequeño | 1844 ms (1672-2031) | 1438 ms (1344-1641) | -22 % |
| SessionStart startup, proyecto grande | 3375 ms (3031-3578) | 2578 ms (2438-2797) | -24 % |
| SessionStart compact, proyecto grande | 2875 ms (2641-3156) | 2484 ms (2094-2906) | -14 % |
| SubagentStop | 1031 ms (906-1156) | 891 ms (844-1016) | -14 % |
| Hook del ledger tras editar `tasks.md` | 953 ms (938-1141) | 844 ms (703-984) | -11 % |

Proyectos de la medida, los dos sintéticos:

- **Pequeño**: `dev.json` con `subagentes: true`, una iniciativa en progreso con tres tareas (1,1 KB de `tasks.md`) y el corpus fijo de memoria de `tests/fixtures/knowledge-corpus`, con 29 fichas.
- **Grande**: una copia de este repositorio, con 77 ledgers (5,3 MB) y 92 fichas de memoria generadas de unos 2,5 KB.

El porcentaje depende del proyecto: la revisión midió −33 % en otro pequeño y −28 % en uno grande. Por eso la nota de cambios da el rango de estas medidas, entre un 24 % y un 44 %.

Salidas de la verificación, en fix1:

```text
$ python scripts/lint_plugin.py
lint_plugin: 11 agentes · 0 errores · 0 avisos
$ python -m pytest -q tests/test_hook_processes.py
20 passed in 43.16s
$ python scripts/export-interop.py --check
export-interop --check: 86 ficheros al día
```

### T-02 — La configuración antigua de Confluence apunta a la pieza que existe

- **Descripción**: Con `.claude/confluence.json` activo, el router declara la skill `confluence-pull`, retirada hace tiempo. La lectura es el modo pull de `confluence-publish`.
- **Changelog**: Con la configuración antigua de Confluence, traer documentos vuelve a encontrar la herramienta correcta.
- **Estado**: completado
- **Cerrada**: 2026-12-24
- **Tipo**: fix
- **Tiempo IA (ejec.)**: est. 0.5h · real —
- **Dependencias**: —
- **Archivos**: `agent-kits/shared/integration-route.py`, `agent-kits/shared/`, `tests/`, `CHANGELOG.md`, `CHANGELOG.es.md`
- **Verificación**:
  - `python -m pytest -q tests/test_integration_route.py` → verde.

**Criterios de aceptación**

- [x] `docs.pull` con la configuración antigua devuelve `confluence-publish`.
- [x] Una prueba comprueba que toda skill que declara el router existe en el paquete.

RED: `tests/test_integration_route.py::test_legacy_confluence_reads_with_the_pull_mode_of_the_shipped_skill` falló con At index 0 diff: name 'confluence-pull' != 'confluence-publish' · 2026-12-23.

RED: `tests/test_integration_route.py::test_every_bundled_skill_the_router_declares_ships_with_the_plugin` falló con AssertionError: assert ['confluence-pull'] == [] · 2026-12-23.

**Evidencia**

- RED `f9ab82c`: `2 failed, 28 passed, 1 skipped`. GREEN con `python -m pytest -q tests/test_integration_route.py` → `30 passed, 1 skipped`.
- Cambia solo el nombre del adaptador. Los identificadores (`legacy-confluence-publish`, `legacy-confluence-pull`), los eventos y las capacidades siguen igual.

### T-03 — Las notas de cambios dejan fuera las tareas canceladas

- **Descripción**: `changelog-sync` no lee el estado de cada tarea y publica como novedad las canceladas de una iniciativa cerrada.
- **Changelog**: Las notas de cambios ya no incluyen tareas canceladas.
- **Estado**: completado
- **Cerrada**: 2026-12-24
- **Tipo**: fix
- **Tiempo IA (ejec.)**: est. 0.5h · real —
- **Dependencias**: —
- **Archivos**: `skills/changelog-sync/`, `agent-kits/shared/ledger-lint.py` y `agent-kits/shared/copias.json` (añadidos en fix1: la normalización del estado es una copia declarada de la del linter), `tests/`, `CHANGELOG.md`, `CHANGELOG.es.md`
- **Verificación**:
  - `python -m pytest -q skills/changelog-sync` → verde.

**Criterios de aceptación**

- [x] Una tarea cancelada no genera línea en ninguno de los dos idiomas.
- [x] Una iniciativa cerrada con todas sus tareas canceladas no genera sección.

RED: `skills/changelog-sync/scripts/test_changelog_sync.py` falló con 6 failed, 85 passed: la tarea cancelada sale en los dos idiomas, decide la categoria y cuenta como deuda, y la iniciativa con todo cancelado queda pendiente · 2026-12-23.

**Evidencia**

- RED `5cf78f1`: `6 failed, 85 passed`. GREEN con `python -m pytest -q skills/changelog-sync` → `91 passed`.
- Las canceladas tampoco deciden la categoría de la sección ni cuentan como deuda de resúmenes. Pedir con `--only` una iniciativa cerrada con todo cancelado sale con 0 y no escribe nada.
- En este repo hay 34 tareas canceladas en ledgers cerrados. Las entradas ya publicadas del CHANGELOG no se reescriben.


RED: `test_cancelada_es_lo_que_el_linter_da_por_cancelado (fix1)` falló con _cancelado_ no se omite y ~~cancelado~~ completado sí (5 rojas) · 2026-12-24.

**Evidencia de fix1**

- El estado se lee con la función del linter, copiada y declarada en `copias.json`. Una prueba compara 19 formas de escribir el estado con lo que lee `ledger-lint.py`.
- `_cancelado_` se omite. `~~cancelado~~ completado`, `cancelado (la cubre T-01)` y `cancelada` no: el linter no los da por cancelados, y rechaza esos valores.
- GREEN: dentro de los `367 passed, 4 skipped` de T-04.

### T-04 — La comprobación de alcance usa el master más reciente

- **Descripción**: `scope-check.py` y `review-lens-select.py` toman como base el `master` local. Si está atrasado respecto al remoto ya descargado, señalan ficheros que no son del cambio.
- **Changelog**: La comprobación de alcance ya no señala ficheros ajenos cuando la copia local de la rama principal está atrasada.
- **Estado**: completado
- **Cerrada**: 2026-12-24
- **Tipo**: fix
- **Tiempo IA (ejec.)**: est. 1h · real —
- **Dependencias**: —
- **Archivos**: `agent-kits/shared/scope-check.py`, `skills/adversarial-review/scripts/review-lens-select.py`, `agent-kits/shared/`, `skills/adversarial-review/`, `skills/unit-tests/scripts/coverage-gate.py` y `skills/unit-tests/scripts/test_coverage_gate.py` (añadidos en fix1: la revisión pide que calcule la misma base), `tests/`, `CHANGELOG.md`, `CHANGELOG.es.md`
- **Verificación**:
  - `python -m pytest -q agent-kits/shared/test_scope_check.py skills/adversarial-review` → verde.

**Criterios de aceptación**

- [x] Con `master` local atrasado y `origin/master` al día, un fichero ya integrado no sale como fuera de alcance.
- [x] Con commits locales en `master` sin subir, la base no retrocede y no se pierde ningún fichero cambiado.
- [x] Los dos scripts eligen la misma base y la muestran. Ninguno usa la red.

RED: `tests/test_diff_base_uses_the_newest_main_branch.py` falló con 6 failed, 5 passed: con la copia local atrasada, ausente o divergida, la base no es la del remoto descargado · 2026-12-23.

**Evidencia**

- RED `9a079fa`: `6 failed, 5 passed`. GREEN: `167 passed, 2 skipped, 27 subtests passed` con la prueba nueva, las de `scope-check`, `adversarial-review`, `coverage-check`, selección de commits y copias declaradas.
- Regla: se comparan el merge-base de `HEAD` con la rama principal local y con la remota a la que sigue, si su rama en el remoto es exactamente `main` o `master` (sin seguimiento, `origin/<rama>`). Gana el más reciente, y la base mostrada dice de qué copia sale.
- Divergencia: si la rama partió de una de las dos copias, la base es esa. Si contiene las dos, ninguna base es más reciente y manda la remota: los ficheros de los commits locales sin subir cuentan como cambiados, porque irían en la misma PR. La descripción lo avisa.
- Si falta una de las dos copias, vale la otra. Sin ninguna, todo sigue como antes: `scope-check` sale con 2 y `review-lens-select` avisa.
- Con la rama principal puesta, la base sigue siendo `HEAD`, como antes: solo cuentan los cambios sin comitear.
- Sin red: las pruebas borran la carpeta que hace de remoto antes de ejecutar los scripts, y la función solo usa `config`, `for-each-ref` y `merge-base`.
- La función está repetida en los tres scripts (desde fix1, también en la puerta de cobertura), porque las skills pueden instalarse sin el kit. Está declarada en `copias.json` y `tests/test_copias_declaradas.py` exige que las copias sean iguales.


RED: `test_no_work_branch_can_be_the_base_whoever_follows_it (fix1)` falló con la base es la propia rama de trabajo y el diff sale vacío; coverage-gate elige otra base (43 rojas) · 2026-12-24.

**Evidencia de fix1**

- RED `5251e55`: `48 failed, 154 passed, 4 skipped`, 43 de esta tarea y 5 de T-03. GREEN con las suites de base del diff, `changelog-sync`, `unit-tests`, `adversarial-review`, `scope-check` y copias declaradas: `367 passed, 4 skipped`.
- Propiedad probada: 13 nombres de rama de trabajo (`wip/main`, `main-2`, `Main`, `origin/main`, `refs/heads/main`…), en `origin`, en otro remoto y en local (`.`), seguidas o no por la rama principal, con `main` y con `master`. En las tres puertas la base es siempre el commit de la rama principal, nunca el de la rama de trabajo.
- Un seguimiento que no es la rama principal de un remoto se descarta, vale la copia local y las tres puertas avisan. Si la rama principal seguida no está descargada, vale la local sin aviso.
- Además de lo señalado: en Windows, una rama de trabajo llamada `Main` se tomaba por `main` y dejaba el diff vacío. Ahora se compara el nombre exacto que lista git.
- Límite, dicho en la nota de cambios y en la ayuda de los tres scripts: no se miran otros remotos. Con un fork atrasado hay que pasar `--base`.


RED: `test_sin_historia_comun_sale_con_2_y_no_con_el_codigo_de_cobertura_baja (fix1)` falló con coverage-gate sale con 1 y una traza al no poder calcular la base · 2026-12-24.

- RED `b4bead5`: `1 failed`. GREEN con `skills/unit-tests/scripts/test_coverage_gate.py` → `32 passed`. Si la rama no comparte historia con la principal, la puerta de cobertura sale con 2 y pide `--base`; antes salía con 1, que significa «por debajo del mínimo».

## Revisión de dos lentes — intento 1: T-01, T-02, T-03 y T-04 (T-01, T-02, T-03, T-04)

**Veredicto del plugin**: gaps (T-04)

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-01","T-02","T-03","T-04"],"hallazgos":[{"correccion":"fix1: exigir que la rama remota seguida sea exactamente la principal; prueba con un seguimiento a otra rama terminada en main","estado":"pendiente","evidencia":"agent-kits/shared/scope-check.py:306; skills/adversarial-review/scripts/review-lens-select.py:320","gap":"La copia remota de la rama principal se acepta mirando solo el último segmento del nombre: una rama de trabajo llamada wip/main pasa por ser la principal, el diff queda vacío y se apagan a la vez la puerta de alcance y la lente de seguridad (CWE-693)","grado":"Important","id":"H1","origen":["C"],"reclasificado_desde":null,"tareas":["T-04"]},{"correccion":"fix1: el mismo cálculo, declarado como copia","estado":"pendiente","evidencia":"skills/unit-tests/scripts/coverage-gate.py:337-350","gap":"La puerta de cobertura conserva el cálculo antiguo de la base y no coincide con las otras dos","grado":"Minor","id":"H2","origen":["B"],"reclasificado_desde":null,"tareas":["T-04"]},{"correccion":"fix1: la nota y la ayuda dicen el límite y remiten a --base","estado":"pendiente","evidencia":"agent-kits/shared/scope-check.py:303-309","gap":"La nota de cambios no dice que solo se mira la copia remota seguida o la de origin; con un fork atrasado siguen saliendo ficheros ajenos","grado":"Minor","id":"H3","origen":["B"],"reclasificado_desde":null,"tareas":["T-04"]},{"correccion":"fix1: leer el estado con la misma normalización que el linter","estado":"pendiente","evidencia":"skills/changelog-sync/scripts/changelog-sync.py:89","gap":"Una tarea con el estado en cursiva se publica como novedad aunque el linter la da por cancelada","grado":"Minor","id":"H4","origen":["B"],"reclasificado_desde":null,"tareas":["T-03"]},{"correccion":"fix1: dar un rango medido y describir los proyectos de la medida","estado":"pendiente","evidencia":"CHANGELOG.md:19; CHANGELOG.es.md:19","gap":"La cifra del 44 % depende de un proyecto sintético que no se describe; con otro proyecto pequeño se mide un 33 %","grado":"Minor","id":"H5","origen":["A"],"reclasificado_desde":null,"tareas":["T-01"]},{"correccion":"fix1: pegar las salidas","estado":"pendiente","evidencia":"tasks.md:33,41-42","gap":"Falta en la evidencia la salida del linter, de la prueba de procesos y del exportador","grado":"Minor","id":"H6","origen":["A"],"reclasificado_desde":null,"tareas":["T-01"]}],"id":"R1:T-01,T-02,T-03,T-04","intento":1,"lentes":{"A":"hallazgos","B":"hallazgos","C":"hallazgos","D":"no-aplica"},"registro":"revision","resultado":{"T-01":"limpia","T-02":"limpia","T-03":"limpia","T-04":"con-hallazgos"},"seleccion":{"C":{"marcada":true,"motivo":"ruta hooks/session-context.py"},"D":{"marcada":false,"motivo":"sin patrones de rendimiento"},"rango":"2703777..ba9ff36"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Important | La copia remota de la rama principal se acepta mirando solo el último segmento del nombre: una rama de trabajo llamada wip/main pasa por ser la principal, el diff queda vacío y se apagan a la vez la puerta de alcance y la lente de seguridad (CWE-693) (C) | T-04 | pendiente: fix1: exigir que la rama remota seguida sea exactamente la principal; prueba con un seguimiento a otra rama terminada en main | agent-kits/shared/scope-check.py:306; skills/adversarial-review/scripts/review-lens-select.py:320 |
| 2 | Minor | La puerta de cobertura conserva el cálculo antiguo de la base y no coincide con las otras dos (B) | T-04 | pendiente: fix1: el mismo cálculo, declarado como copia | skills/unit-tests/scripts/coverage-gate.py:337-350 |
| 3 | Minor | La nota de cambios no dice que solo se mira la copia remota seguida o la de origin; con un fork atrasado siguen saliendo ficheros ajenos (B) | T-04 | pendiente: fix1: la nota y la ayuda dicen el límite y remiten a --base | agent-kits/shared/scope-check.py:303-309 |
| 4 | Minor | Una tarea con el estado en cursiva se publica como novedad aunque el linter la da por cancelada (B) | T-03 | pendiente: fix1: leer el estado con la misma normalización que el linter | skills/changelog-sync/scripts/changelog-sync.py:89 |
| 5 | Minor | La cifra del 44 % depende de un proyecto sintético que no se describe; con otro proyecto pequeño se mide un 33 % (A) | T-01 | pendiente: fix1: dar un rango medido y describir los proyectos de la medida | CHANGELOG.md:19; CHANGELOG.es.md:19 |
| 6 | Minor | Falta en la evidencia la salida del linter, de la prueba de procesos y del exportador (A) | T-01 | pendiente: fix1: pegar las salidas | tasks.md:33,41-42 |

Selección (`review-lens-select`, `2703777..ba9ff36`): C marcada · D no marcada.
Lentes: A con hallazgos · B con hallazgos · C con hallazgos · D no aplica. Resultado: 0 Critical, 1 Important, 5 Minor. Por tarea: T-01 limpia, T-02 limpia, T-03 limpia, T-04 con hallazgos.
<!-- fin del registro de revisión -->

## Revisión de dos lentes — intento 2: T-01, T-02, T-03 y T-04 (T-01, T-02, T-03, T-04)

**Veredicto del plugin**: limpio

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-01","T-02","T-03","T-04"],"hallazgos":[{"correccion":"deuda: meter la lista de ficheros en el mismo control de errores","estado":"deuda","evidencia":"skills/unit-tests/scripts/coverage-gate.py:496-502","gap":"Con una base escrita a mano que no existe, la puerta de cobertura sigue saliendo con 1 y una traza","grado":"Minor","id":"H1","origen":["B"],"reclasificado_desde":null,"tareas":["T-04"]},{"correccion":"deuda: avisar","estado":"deuda","evidencia":"agent-kits/shared/scope-check.py:315-324","gap":"Si la rama principal sigue a una URL en lugar de un remoto con nombre, se ignora sin aviso la copia de origin ya descargada; sobran ficheros, no faltan","grado":"Minor","id":"H2","origen":["B"],"reclasificado_desde":null,"tareas":["T-04"]},{"correccion":"deuda: quitar repetidos","estado":"deuda","evidencia":"agent-kits/shared/scope-check.py:315-323","gap":"Con el seguimiento repetido con el mismo valor se descarta uno correcto y el aviso confunde; sobran ficheros, no faltan","grado":"Minor","id":"H3","origen":["B"],"reclasificado_desde":null,"tareas":["T-04"]},{"correccion":"deuda: avisar si el estado no es del vocabulario","estado":"deuda","evidencia":"skills/changelog-sync/scripts/changelog-sync.py:506","gap":"Una tarea con el motivo pegado al estado cancelado se publica como novedad sin aviso; el linter ya rechaza ese estado","grado":"Minor","id":"H4","origen":["A"],"reclasificado_desde":null,"tareas":["T-03"]}],"id":"R2:T-01,T-02,T-03,T-04","intento":2,"lentes":{"A":"hallazgos","B":"hallazgos","C":"sin-hallazgos","D":"no-aplica"},"registro":"revision","resultado":{"T-01":"limpia","T-02":"limpia","T-03":"limpia","T-04":"limpia"},"seleccion":{"C":{"marcada":true,"motivo":"ruta hooks/session-context.py"},"D":{"marcada":false,"motivo":"sin patrones de rendimiento"},"rango":"2703777..7740da5"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Minor | Con una base escrita a mano que no existe, la puerta de cobertura sigue saliendo con 1 y una traza (B) | T-04 | deuda aceptada: deuda: meter la lista de ficheros en el mismo control de errores | skills/unit-tests/scripts/coverage-gate.py:496-502 |
| 2 | Minor | Si la rama principal sigue a una URL en lugar de un remoto con nombre, se ignora sin aviso la copia de origin ya descargada; sobran ficheros, no faltan (B) | T-04 | deuda aceptada: deuda: avisar | agent-kits/shared/scope-check.py:315-324 |
| 3 | Minor | Con el seguimiento repetido con el mismo valor se descarta uno correcto y el aviso confunde; sobran ficheros, no faltan (B) | T-04 | deuda aceptada: deuda: quitar repetidos | agent-kits/shared/scope-check.py:315-323 |
| 4 | Minor | Una tarea con el motivo pegado al estado cancelado se publica como novedad sin aviso; el linter ya rechaza ese estado (A) | T-03 | deuda aceptada: deuda: avisar si el estado no es del vocabulario | skills/changelog-sync/scripts/changelog-sync.py:506 |

Selección (`review-lens-select`, `2703777..7740da5`): C marcada · D no marcada.
Lentes: A con hallazgos · B con hallazgos · C sin hallazgos · D no aplica. Resultado: 0 Critical, 0 Important, 4 Minor. Por tarea: T-01 limpia, T-02 limpia, T-03 limpia, T-04 limpia.
<!-- fin del registro de revisión -->
