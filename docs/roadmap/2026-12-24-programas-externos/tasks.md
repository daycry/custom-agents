---
tasks: programas-externos
descripcion: >
  Los scripts y los hooks del plugin lanzan programas externos (git, node, npm…) por su nombre. Pasan a buscarlos
  solo en las carpetas absolutas del PATH, con la misma regla en todas las piezas y una prueba de lista cerrada.
estado: completado      # borrador | en-progreso | completado | cancelado
creado: 2026-12-24
actualizado: 2026-12-24
flujo: rapido             # vía rápida de /dev-cycle: sin spec/evaluación/plan; conserva verificación + revisión de dos lentes
changelog: Fixed
verificacion: obligatoria # cada `### T-XX` lleva `- **Verificación**:`; ledger-lint lo exige
test-plan: n/a (sin UI)   # scripts y hooks, con pruebas de comportamiento
---

# Checklist de Tareas — programas-externos (vía rápida)

| | |
|---|---|
| **Estado** | completado |
| **Fecha** | 2026-12-24 |
| **Plan** | n/a — **vía rápida** (sin spec, evaluación ni plan; ledger ligero, verificación y revisión de dos lentes) |

> **⚠️ Ledger canónico de progreso.** Este fichero es la **fuente única de verdad** del avance del cambio.

- **Retro**: exenta (vía rápida)

**Garantía**: los scripts que consultan programas externos usan siempre el del PATH.

## Fase 1 — los programas externos se buscan solo en el PATH

**Estado**: completado · **Estimado**: 4h IA · **Real**: — · **Lentes**: A + B + **C**

### T-01 — Los scripts de Python buscan los programas solo en las carpetas absolutas del PATH

- **Descripción**: Cada script que lanza procesos fija al arrancar, en una sola instrucción, dónde se buscan los programas. `shutil.which` se usa a través de un envoltorio que devuelve una ruta absoluta o nada. Una prueba de lista cerrada recorre todos los `.py` y falla con un lanzamiento sin proteger o un fichero sin clasificar.
- **Changelog**: Los scripts y los hooks buscan los programas externos, como git o node, solo en las carpetas absolutas del PATH.
- **Estado**: completado
- **Cerrada**: 2026-12-25
- **Tipo**: fix
- **Tiempo IA (ejec.)**: est. 3h · real —
- **Dependencias**: —
- **Archivos**: `agent-kits/nemesis/tools/install-tools.py`, `agent-kits/shared/`, `hooks/runtime-supervisor.py`, `skills/`, `scripts/`, `evals/run.py`, `tests/test_external_programs_come_from_the_path.py`, `docs/roadmap/README.md` (fila de la iniciativa), `CHANGELOG.md`, `CHANGELOG.es.md`
- **Verificación**:
  - `python -m pytest -q tests/test_external_programs_come_from_the_path.py` → verde.
  - `python scripts/lint_plugin.py` → sin errores.

**Criterios de aceptación**

- [x] Todo `.py` del plugin que lanza procesos lleva la misma instrucción antes de cualquier lanzamiento, y ninguno depende de otro fichero para tenerla.
- [x] Un lanzamiento nuevo sin proteger, o un fichero nuevo que lanza procesos y no está en la lista, hace fallar una prueba.
- [x] `shutil.which` solo se usa a través de un envoltorio que descarta la carpeta actual, también en las versiones de Python que la miran siempre.
- [x] En Windows, `scope-check.py`, `review-lens-select.py`, `doctor.py`, `code-health.py` y `journal.py` usan el programa del PATH aunque el proyecto tenga un fichero con ese nombre.
- [x] Lo mismo con un PATH que tiene entradas relativas o vacías, en Windows y en POSIX.

RED: `tests/test_external_programs_come_from_the_path.py` falló con 59 failed, 35 passed: falta la instrucción en los 29 scripts, el envoltorio de `shutil.which` y la conducta de los ocho scripts probados · 2026-12-24.

**Evidencia** · 2026-12-24

- RED `b3e75ae`: `59 failed, 35 passed` en Windows (Python 3.13).
- GREEN: `101 passed in 275.36s` en Windows; `89 passed, 11 skipped` en Linux (antes de añadir el último caso del adaptador, que allí se comprobó aparte: `5 passed, 2 skipped`; Python 3.11.2, Node 24, contenedor sin red; lo omitido es solo de Windows).
- `python scripts/lint_plugin.py` → `11 agentes · 0 errores · 0 avisos`. La instrucción va detrás del bloque que reconfigura los streams, que tiene que ser lo primero.
- Suites de los scripts tocados, en Windows: `2405 passed, 13 skipped, 10 failed`. Los 10 son pruebas con plazo o de coste (la máquina estaba al 100 % de CPU; `ledger-write.py --help`, con límite de 2 s, tardaba 6,7 s) y pasan al repetirlas. Otras 13 suites (interop, release, panel, base del diff, linter): `382 passed, 5 skipped`.
- El envoltorio de `shutil.which`, contra el código real de `shutil` de Python 3.11 en Windows: devuelve la ruta absoluta del programa del PATH, o `None` si no está.
- La instrucción cuesta 0,23 ms por arranque (máquina al 100 % de CPU).

**Decisiones**

- Una instrucción escrita en cada script, y no un ayudante compartido: las skills viajan sin el kit.
- Todo fichero que importa `subprocess` la lleva, aunque solo lance `sys.executable`: así la lista no tiene excepciones que revisar.
- `tests/`, `docs/roadmap/**/testing/` y `conftest.py` quedan fuera: no se distribuyen o solo corren en este repositorio.
- Cuatro dobles de `test_doctor.py` devolvían `node` sin carpeta; ahora devuelven una ruta, como el `which` real.

**Correcciones del intento 1**

- La entrada del PATH se guarda tal como se ha comprobado: las comillas se quitan solo en Windows. `_which` devuelve una ruta absoluta o nada. El texto es idéntico en los 29 scripts y en los 7 envoltorios, y la prueba lo exige con las reglas de rutas de los dos sistemas.
- La instrucción guarda, la primera vez que se ejecuta en el proceso, el PATH y la variable que tenía el usuario. Las sesiones que abre la consola reciben esos valores, sea cual sea el primer módulo cargado, y la consola solo lanza rutas absolutas.
- La lista cerrada de Python trata como lanzador un alias, una importación completa o el uso como valor de `os`, `shutil` y `subprocess`.
- El índice del roadmap recupera su fila. El `timeout` de `roadmap-sync.py` era de carga: el segundo intento la escribió.
- Los dobles de `which` de tres suites devuelven ahora una ruta absoluta también en Windows.
- GREEN en Windows: `128 passed, 11 skipped` con Node 18.8, con 22.16 y con 23.8; en Linux, `127 passed, 12 skipped` (Python 3.11, Node 24, contenedor sin red). `test_doctor.py`: `253 passed, 1 skipped`. Suites de la consola y notas de doctor: `1036 passed, 1 skipped`. Cobertura, dependencias, exportación, salud, lentes y alcance: `360 passed, 1 skipped`.

**Corrección tras la CI de la PR 49** · 2026-12-25

- La CI falló en `skills/knowledge-services/scripts/test_backends_init.py`: el adaptador de Kairos leía y cambiaba el entorno al cargarse, y un adaptador no puede hacerlo. Esa suite no se había corrido en local.
- El adaptador ya no lleva la instrucción común: es la única excepción a «la lista no tiene excepciones» y a «idéntico en los 29 scripts». Filtra el PATH en una copia, en su único lanzador, y ese lanzador rechaza un programa sin ruta absoluta. `taskkill` se lanza por su ruta de System32 y hereda el entorno sin cambios.
- Los adaptadores tienen regla propia en la lista cerrada, con pruebas de conducta. RED `b34cbe5`: 17 failed. GREEN `d5e258e`: `166 passed, 11 skipped`; suites de Kairos y de sincronización: `978 passed, 10 skipped`.

**Límites declarados**

- Se respetan las carpetas absolutas del PATH. Los programas que lanza la aplicación anfitriona y las herramientas propias del proyecto que mide `coverage-gate.py` quedan fuera del alcance.
- El instalador y la consulta de Codex lanzan la CLI por su ruta, pero le pasan el PATH del usuario tal como está. Lo que esa CLI busque por su cuenta queda para la tarea de endurecimiento posterior.

RED: `tests/test_external_programs_come_from_the_path.py` falló con 38 de los 47 failed, 81 passed del intento 1: la instrucción nueva en los 29 scripts, el envoltorio en 7, el entorno de las sesiones de la consola (2) · 2026-12-24.

### T-02 — Los hooks y el instalador de Node lanzan los programas por su ruta

- **Descripción**: El adaptador de OpenCode usa el `node` del PATH que está fuera del proyecto. El lanzador de hooks, la consulta de Codex y el instalador lanzan cada programa por su ruta. La lista cerrada cubre los `.js` y `.mjs`.
- **Changelog**: En OpenCode, si los hooks no encuentran `node` en el PATH, un aviso lo dice una vez por sesión.
- **Estado**: completado
- **Cerrada**: 2026-12-24
- **Tipo**: fix
- **Tiempo IA (ejec.)**: est. 1h · real —
- **Dependencias**: T-01
- **Archivos**: `hooks/opencode-plugin.js`, `hooks/run-hook.mjs`, `install/`, `agent-kits/shared/codex-plugin-state.mjs`, `tests/codex-plugin-state.test.mjs`, `docs/observability.md`, `docs/en/observability.md`, `CHANGELOG.md`, `CHANGELOG.es.md`, `docs/roadmap/README.md`, `interop/` (generado), `tests/test_external_programs_come_from_the_path.py`, `tests/test_hook_network_egress.py` (huella del lanzador)
- **Verificación**:
  - `python -m pytest -q tests/test_external_programs_come_from_the_path.py tests/test_hook_network_egress.py` → verde.
  - `node --test tests/opencode-plugin.test.mjs tests/hook-runtime.test.mjs tests/installer.test.mjs` → verde.
  - `python scripts/export-interop.py --check` → al día.

**Criterios de aceptación**

- [x] El adaptador de OpenCode usa el `node` del PATH aunque el proyecto tenga un fichero con ese nombre, y no usa uno que esté dentro del proyecto.
- [x] Resolver `node` no añade un retraso apreciable a cada hook.
- [x] Los lanzamientos de los `.js` y `.mjs` distribuidos son una lista cerrada: uno nuevo o cambiado hace fallar una prueba.
- [x] El guardián de red de los hooks sigue en verde y las cargas de módulos del lanzador no cambian.

RED: `tests/test_external_programs_come_from_the_path.py` falló con 6 de los 59 failed: la conducta del adaptador de OpenCode (3) y del lanzador de hooks (2), y la lista cerrada de JavaScript (1) · 2026-12-24.

**Evidencia** · 2026-12-24

- GREEN: las mismas pruebas que T-01. La huella de `run-hook.mjs` en `tests/test_hook_network_egress.py` se renueva: las líneas `import` son idénticas, no hay procesos nuevos ni red.
- `python scripts/export-interop.py --check` → `86 ficheros al día`.
- Resolver `node` con 58 entradas en el PATH: 11,4 ms la primera vez y 0,9 ms después (máquina al 100 % de CPU), frente al arranque de un proceso por hook.
- `node --test`: 182 pruebas en verde del adaptador, el guard y los procesos, y 423 de hooks e instalador. La suite del instalador no llegó al final (más de 2,5 h con la máquina ocupada); las pruebas de sus lanzamientos se ejecutaron aparte y pasan.
- Doce pruebas de Node con límite de reloj fallaron en el lote. Todas han pasado al menos una vez al repetirlas, pero cuatro también volvieron a fallar: «malformed Windows job confirmation», «unavailable Windows supervision», «a hostile pyvenv.cfg does not delay» y «codex colgado con un descendiente». Las dos primeras, medidas de forma alterna con el lanzador de `master` y con el nuevo (6 veces cada uno), dan el mismo mensaje y tiempos equivalentes (2,5-4,9 s frente a 2,7-3,8 s). Falta verlas en una máquina libre.
- La prueba «ocho eventos de la misma sesión no vuelven a resolver la ruta real» falló con la primera versión del adaptador: comparaba las carpetas con `realpath`. Ahora las compara por identidad y pasa.

**Correcciones del intento 1**

- Ningún lanzamiento de JavaScript recibe un nombre sin carpeta. `CUSTOM_AGENTS_PYTHON` admite una ruta o un nombre, que se busca en el PATH. La lista cerrada rechaza un literal sin carpeta, y `child_process` se importa solo con nombres y sin alias.
- Sin `node` en el PATH fuera del proyecto, el adaptador de OpenCode lo dice una vez por sesión y no bloquea los hooks informativos.
- GREEN: la misma prueba que T-01, con las tres versiones de Node. `tests/test_hook_network_egress.py` y `tests/test_outbox_red_line_and_published_figures.py`, en verde; la huella de `run-hook.mjs` se renueva con las mismas líneas `import` y los mismos lanzamientos. Otras diez suites de hooks: `213 passed, 1 skipped`.
- `node --test` de 20 ficheros de hooks, adaptador, consulta de Codex y procesos: 338 de 341 en verde, 2 omitidas y 1 fallo, «malformed Windows job confirmation», que pasa aislada. Medida ocho veces alternas con el lanzador de `origin/master`, los dos dan el mismo mensaje y tiempos equivalentes (1,6-2,5 s frente a 1,8-3,3 s).
- Del instalador se ejecutaron las 11 pruebas de lanzamientos y de configuración de modelos, en verde; no la suite completa.

**Decisiones**

- El adaptador corre dentro de OpenCode y no debe cambiar su entorno: resuelve `node` por su ruta.
- Si el proyecto contiene la carpeta personal del usuario, el adaptador admite cualquier carpeta absoluta del PATH.
- El instalador ya resolvía sus programas por ruta. Cambian el intérprete de comandos cuando falta `COMSPEC` (el de la carpeta del sistema) y el Python de la proyección de modelos.

RED: `tests/test_external_programs_come_from_the_path.py` falló con 9 de los 47 failed del intento 1: las listas cerradas de JavaScript (4), el lanzador de hooks (2), la consulta de Codex (1), el aviso del adaptador (1) y la ruta absoluta en la consola (1) · 2026-12-24.

## Revisión de dos lentes — intento 1: T-01 y T-02 (T-01, T-02)

**Veredicto del plugin**: gaps (T-02)

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-01","T-02"],"hallazgos":[{"correccion":"ningún JavaScript distribuido lanza un nombre sin carpeta en Windows; la prueba corre también con la versión mínima","estado":"pendiente","evidencia":"hooks/run-hook.mjs:361; agent-kits/shared/codex-plugin-state.mjs:146: 2 failed, 4 passed con Node 18; 6 passed con Node 22 y 23","gap":"CWE-427: con la versión mínima de Node declarada, dos lanzamientos por nombre no cumplen la regla","grado":"Important","id":"H1","origen":["C"],"reclasificado_desde":null,"tareas":["T-02"]},{"correccion":"se guarda exactamente lo que se ha comprobado y _which solo devuelve rutas absolutas","estado":"pendiente","evidencia":"agent-kits/shared/scope-check.py:101; hooks/run-hook.mjs:192-193","gap":"CWE-426: el filtro del PATH comprueba un texto y guarda otro cuando la entrada lleva comillas o espacios fuera de Windows","grado":"Minor","id":"H2","origen":["C"],"reclasificado_desde":null,"tareas":["T-01","T-02"]},{"correccion":"sincronizar el índice; --check con exit 0","estado":"pendiente","evidencia":"docs/roadmap/README.md: roadmap-sync --check con exit 1","gap":"La integración de master perdió la fila de la iniciativa en el índice","grado":"Minor","id":"H3","origen":["A"],"reclasificado_desde":null,"tareas":["T-01"]},{"correccion":"la sesión interactiva recibe el entorno que tenía el usuario; el programa lanzado sigue siendo una ruta","estado":"pendiente","evidencia":"skills/plugin-panel/scripts/console_transport.py:14; console_codex.py:24 y 81; console_opencode.py:62","gap":"Las sesiones abiertas desde la consola heredan la variable y cambia cómo encuentran los programas del proyecto","grado":"Minor","id":"H4","origen":["B"],"reclasificado_desde":null,"tareas":["T-01"]},{"correccion":"aviso con el motivo, una vez por sesión","estado":"pendiente","evidencia":"hooks/opencode-plugin.js:127","gap":"El adaptador de OpenCode no dice el motivo si no encuentra node","grado":"Minor","id":"H5","origen":["B"],"reclasificado_desde":null,"tareas":["T-02"]},{"correccion":"importar child_process solo con nombres y sin alias; en Python, tratar como lanzador todo alias o importación completa de os y shutil","estado":"pendiente","evidencia":"tests/test_external_programs_come_from_the_path.py","gap":"La prueba de lista cerrada no ve algunas formas de importar un lanzador; hoy ninguna está en uso","grado":"Minor","id":"H6","origen":["B"],"reclasificado_desde":null,"tareas":["T-01","T-02"]}],"id":"R1:T-01,T-02","intento":1,"lentes":{"A":"hallazgos","B":"hallazgos","C":"hallazgos","D":"sin-hallazgos"},"registro":"revision","resultado":{"T-01":"limpia","T-02":"con-hallazgos"},"seleccion":{"C":{"marcada":true,"motivo":"ruta: scripts/bench-session-end.py (session)"},"D":{"marcada":true,"motivo":"ruta: progress-report.py (repo) y export-cases.py (export)"},"rango":"f8e314e..f1371e7"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Important | CWE-427: con la versión mínima de Node declarada, dos lanzamientos por nombre no cumplen la regla (C) | T-02 | pendiente: ningún JavaScript distribuido lanza un nombre sin carpeta en Windows; la prueba corre también con la versión mínima | hooks/run-hook.mjs:361; agent-kits/shared/codex-plugin-state.mjs:146: 2 failed, 4 passed con Node 18; 6 passed con Node 22 y 23 |
| 2 | Minor | CWE-426: el filtro del PATH comprueba un texto y guarda otro cuando la entrada lleva comillas o espacios fuera de Windows (C) | T-01, T-02 | pendiente: se guarda exactamente lo que se ha comprobado y _which solo devuelve rutas absolutas | agent-kits/shared/scope-check.py:101; hooks/run-hook.mjs:192-193 |
| 3 | Minor | La integración de master perdió la fila de la iniciativa en el índice (A) | T-01 | pendiente: sincronizar el índice; --check con exit 0 | docs/roadmap/README.md: roadmap-sync --check con exit 1 |
| 4 | Minor | Las sesiones abiertas desde la consola heredan la variable y cambia cómo encuentran los programas del proyecto (B) | T-01 | pendiente: la sesión interactiva recibe el entorno que tenía el usuario; el programa lanzado sigue siendo una ruta | skills/plugin-panel/scripts/console_transport.py:14; console_codex.py:24 y 81; console_opencode.py:62 |
| 5 | Minor | El adaptador de OpenCode no dice el motivo si no encuentra node (B) | T-02 | pendiente: aviso con el motivo, una vez por sesión | hooks/opencode-plugin.js:127 |
| 6 | Minor | La prueba de lista cerrada no ve algunas formas de importar un lanzador; hoy ninguna está en uso (B) | T-01, T-02 | pendiente: importar child_process solo con nombres y sin alias; en Python, tratar como lanzador todo alias o importación completa de os y shutil | tests/test_external_programs_come_from_the_path.py |

Selección (`review-lens-select`, `f8e314e..f1371e7`): C marcada · D marcada.
Lentes: A con hallazgos · B con hallazgos · C con hallazgos · D sin hallazgos. Resultado: 0 Critical, 1 Important, 5 Minor. Por tarea: T-01 limpia, T-02 con hallazgos.
<!-- fin del registro de revisión -->

## Revisión de dos lentes — intento 2: T-01 y T-02 (T-01, T-02)

**Veredicto del plugin**: limpio

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-01","T-02"],"hallazgos":[{"correccion":"solo una sesión abierta por el usuario recibe su entorno original; toda consulta propia va con el filtrado","estado":"deuda","evidencia":"skills/plugin-panel/scripts/console_transport.py:25-35 y 110; console_claude.py:151; console_codex.py:23","gap":"CWE-426: las consultas de inventario de la consola reciben el entorno original, pensado solo para las sesiones que abre el usuario","grado":"Minor","id":"H1","origen":["C"],"reclasificado_desde":null,"tareas":["T-01"]},{"correccion":"el PATH que recibe la CLI contiene solo entradas absolutas","estado":"deuda","evidencia":"agent-kits/shared/codex-plugin-state.mjs:117-135; install/install.mjs:1472; con un PATH normal no se reproduce","gap":"CWE-426: el instalador y la consulta de Codex pasan el PATH sin filtrar a la CLI que lanzan; es previo","grado":"Minor","id":"H2","origen":["C"],"reclasificado_desde":null,"tareas":["T-02"]},{"correccion":"el respaldo recorre las entradas del PATH, acepta el nombre con o sin .exe, nunca elige un .cmd o .bat y tiene una prueba por caso","estado":"deuda","evidencia":"install/providers.mjs:193-199: python.exe, python3.exe y python.bat; afecta a --models-config","gap":"El respaldo del Python de la Microsoft Store no acepta todos los nombres y no mira si su carpeta está en el PATH","grado":"Minor","id":"H3","origen":["B","C"],"reclasificado_desde":null,"tareas":["T-02"]},{"correccion":"los puntos que lanzan rechazan en ejecución un programa sin ruta absoluta, como ya hace LineProcess","estado":"deuda","evidencia":"tests/test_external_programs_come_from_the_path.py: mutaciones en memoria que pasan en verde","gap":"La prueba de lista cerrada no ve los envoltorios propios ni el origen del valor; hoy ninguna de esas formas está en uso","grado":"Minor","id":"H4","origen":["B"],"reclasificado_desde":null,"tareas":["T-01","T-02"]},{"correccion":"corregir el hallazgo 2 y retirar el límite","estado":"deuda","evidencia":"sección «Límites declarados»: añadido al cerrar esta revisión","gap":"El límite del instalador y de la consulta de Codex no estaba declarado en el ledger","grado":"Minor","id":"H5","origen":["A"],"reclasificado_desde":null,"tareas":["T-02"]}],"id":"R2:T-01,T-02","intento":2,"lentes":{"A":"hallazgos","B":"hallazgos","C":"hallazgos","D":"sin-hallazgos"},"registro":"revision","resultado":{"T-01":"limpia","T-02":"limpia"},"seleccion":{"C":{"marcada":true,"motivo":"ruta: scripts/bench-session-end.py (session)"},"D":{"marcada":true,"motivo":"ruta: progress-report.py (repo) y export-cases.py (export)"},"rango":"f1371e7..dfe5414"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Minor | CWE-426: las consultas de inventario de la consola reciben el entorno original, pensado solo para las sesiones que abre el usuario (C) | T-01 | deuda: solo una sesión abierta por el usuario recibe su entorno original; toda consulta propia va con el filtrado | skills/plugin-panel/scripts/console_transport.py:25-35 y 110; console_claude.py:151; console_codex.py:23 |
| 2 | Minor | CWE-426: el instalador y la consulta de Codex pasan el PATH sin filtrar a la CLI que lanzan; es previo (C) | T-02 | deuda: el PATH que recibe la CLI contiene solo entradas absolutas | agent-kits/shared/codex-plugin-state.mjs:117-135; install/install.mjs:1472; con un PATH normal no se reproduce |
| 3 | Minor | El respaldo del Python de la Microsoft Store no acepta todos los nombres y no mira si su carpeta está en el PATH (B, C) | T-02 | deuda: el respaldo recorre las entradas del PATH, acepta el nombre con o sin .exe, nunca elige un .cmd o .bat y tiene una prueba por caso | install/providers.mjs:193-199: python.exe, python3.exe y python.bat; afecta a --models-config |
| 4 | Minor | La prueba de lista cerrada no ve los envoltorios propios ni el origen del valor; hoy ninguna de esas formas está en uso (B) | T-01, T-02 | deuda: los puntos que lanzan rechazan en ejecución un programa sin ruta absoluta, como ya hace LineProcess | tests/test_external_programs_come_from_the_path.py: mutaciones en memoria que pasan en verde |
| 5 | Minor | El límite del instalador y de la consulta de Codex no estaba declarado en el ledger (A) | T-02 | deuda: corregir el hallazgo 2 y retirar el límite | sección «Límites declarados»: añadido al cerrar esta revisión |

Selección (`review-lens-select`, `f1371e7..dfe5414`): C marcada · D marcada.
Lentes: A con hallazgos · B con hallazgos · C con hallazgos · D sin hallazgos. Resultado: 0 Critical, 0 Important, 5 Minor. Por tarea: T-01 limpia, T-02 limpia.
<!-- fin del registro de revisión -->

## Revisión de dos lentes — intento 3: T-01, el adaptador de Kairos (T-01)

**Veredicto del plugin**: limpio

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-01"],"hallazgos":[{"correccion":"deuda: la búsqueda usa el mismo PATH que recibe el proceso lanzado","estado":"deuda","evidencia":"skills/knowledge-services/backends/kairos.py:330 y 358, frente a 403","gap":"en Windows, una carpeta escrita entre comillas en el PATH no se mira al buscar kairos-mem o Node, salvo si otro módulo ya limpió el PATH; /doctor y la sincronización pueden discrepar. Igual que en la 5.0.2","grado":"Minor","id":"H1","origen":["A","B"],"reclasificado_desde":null,"tareas":["T-01"]},{"correccion":"deuda: comprobar la ruta en _matar_arbol, como hace el lanzador","estado":"deuda","evidencia":"tests/test_external_programs_come_from_the_path.py:344-348","gap":"la lista cerrada compara el nombre de la variable de taskkill y no de dónde sale su valor; la prueba que lo cubre solo corre en Windows","grado":"Minor","id":"H2","origen":["A","B"],"reclasificado_desde":null,"tareas":["T-01"]},{"correccion":"nota añadida sin reescribir el criterio aprobado","estado":"corregido","evidencia":"sección «Corrección tras la CI de la PR 49»","gap":"el ledger decía que la lista no tiene excepciones y ya hay una","grado":"Minor","id":"H3","origen":["A"],"reclasificado_desde":null,"tareas":["T-01"]}],"id":"R3:T-01","intento":3,"lentes":{"A":"hallazgos","B":"hallazgos","C":"no-aplica","D":"no-aplica"},"registro":"revision","resultado":{"T-01":"limpia"},"seleccion":{"C":{"marcada":false,"motivo":"sin motivos"},"D":{"marcada":false,"motivo":"sin motivos"},"rango":"d826422..d5e258e"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Minor | en Windows, una carpeta escrita entre comillas en el PATH no se mira al buscar kairos-mem o Node, salvo si otro módulo ya limpió el PATH; /doctor y la sincronización pueden discrepar. Igual que en la 5.0.2 (A, B) | T-01 | deuda: deuda: la búsqueda usa el mismo PATH que recibe el proceso lanzado | skills/knowledge-services/backends/kairos.py:330 y 358, frente a 403 |
| 2 | Minor | la lista cerrada compara el nombre de la variable de taskkill y no de dónde sale su valor; la prueba que lo cubre solo corre en Windows (A, B) | T-01 | deuda: deuda: comprobar la ruta en _matar_arbol, como hace el lanzador | tests/test_external_programs_come_from_the_path.py:344-348 |
| 3 | Minor | el ledger decía que la lista no tiene excepciones y ya hay una (A) | T-01 | corregido: nota añadida sin reescribir el criterio aprobado | sección «Corrección tras la CI de la PR 49» |

Selección (`review-lens-select`, `d826422..d5e258e`): C no marcada · D no marcada.
Lentes: A con hallazgos · B con hallazgos · C no aplica · D no aplica. Resultado: 0 Critical, 0 Important, 3 Minor. Por tarea: T-01 limpia.
<!-- fin del registro de revisión -->
