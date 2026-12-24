---
tasks: programas-externos
descripcion: >
  Los scripts y los hooks del plugin lanzan programas externos (git, node, npm…) por su nombre. Pasan a buscarlos
  solo en las carpetas absolutas del PATH, con la misma regla en todas las piezas y una prueba de lista cerrada.
estado: en-progreso      # borrador | en-progreso | completado | cancelado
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
| **Estado** | en-progreso |
| **Fecha** | 2026-12-24 |
| **Plan** | n/a — **vía rápida** (sin spec, evaluación ni plan; ledger ligero, verificación y revisión de dos lentes) |

> **⚠️ Ledger canónico de progreso.** Este fichero es la **fuente única de verdad** del avance del cambio.

- **Retro**: exenta (vía rápida)

**Garantía**: ningún código que distribuye el plugin ejecuta un programa encontrado en la carpeta del proyecto por no haber dado su ruta.

## Fase 1 — los programas externos se buscan solo en el PATH

**Estado**: en-progreso · **Estimado**: 4h IA · **Real**: — · **Lentes**: A + B + **C**

### T-01 — Los scripts de Python buscan los programas solo en las carpetas absolutas del PATH

- **Descripción**: Cada script que lanza procesos fija al arrancar, en una sola instrucción, dónde se buscan los programas. Donde se usa `shutil.which`, se descarta un resultado de la carpeta actual. Una prueba de lista cerrada recorre todos los `.py` y falla con un lanzamiento sin proteger o un fichero sin clasificar.
- **Changelog**: Los scripts y los hooks buscan los programas externos, como git o node, solo en las carpetas absolutas del PATH.
- **Estado**: en-revision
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

RED: `tests/test_external_programs_come_from_the_path.py` falló con 59 failed, 35 passed: falta la instrucción en los 29 scripts, `shutil.which` sin envoltorio y los programas del proyecto ejecutados en los ocho scripts probados · 2026-12-24.

**Evidencia** · 2026-12-24

- RED `b3e75ae`: `59 failed, 35 passed` en Windows (Python 3.13).
- GREEN: `101 passed in 275.36s` en Windows; `89 passed, 11 skipped` en Linux (antes de añadir el último caso del adaptador, que allí se comprobó aparte: `5 passed, 2 skipped`; Python 3.11.2, Node 24, contenedor sin red; lo omitido es solo de Windows).
- `python scripts/lint_plugin.py` → `11 agentes · 0 errores · 0 avisos`. La instrucción va detrás del bloque que reconfigura los streams, que tiene que ser lo primero.
- Suites de los scripts tocados, en Windows: `2405 passed, 13 skipped, 10 failed`. Los 10 son pruebas con plazo o de coste (la máquina estaba al 100 % de CPU; `ledger-write.py --help`, con límite de 2 s, tardaba 6,7 s) y pasan al repetirlas. Otras 13 suites (interop, release, panel, base del diff, linter): `382 passed, 5 skipped`.
- El envoltorio de `shutil.which`, contra el código real de `shutil` de Python 3.11 en Windows: sin él devuelve `.\\git.EXE`; con él, la ruta absoluta del git del PATH, y `None` si no está en el PATH.
- La instrucción cuesta 0,23 ms por arranque (máquina al 100 % de CPU).

**Decisiones**

- Una instrucción escrita en cada script, y no un ayudante compartido: las skills viajan sin el kit, y en Windows basta con que la lleve el propio proceso. Comprobado: pasar la variable solo en `env=` no cambia dónde busca `subprocess`; fijarla en `os.environ`, sí. La misma instrucción quita del PATH del proceso las entradas relativas y vacías.
- Todo fichero que importa `subprocess` la lleva, aunque solo lance `sys.executable`: así la lista no tiene excepciones que revisar.
- `tests/`, `docs/roadmap/**/testing/` y `conftest.py` quedan fuera: no se distribuyen o solo corren en este repositorio.
- Cuatro dobles de `test_doctor.py` devolvían `node` sin carpeta; ahora devuelven una ruta, como el `which` real.

**Límites declarados**

- Una carpeta absoluta del PATH se respeta, también si está dentro del proyecto (por ejemplo, su `.venv`).
- `coverage-gate.py` ejecuta a propósito las herramientas de `node_modules/.bin` y `vendor/bin`, y los módulos de Python del proyecto que mide.
- Los `.sh` que no lanza un hook (nemesis, statusline) siguen las reglas de bash: no miran la carpeta actual, salvo que el PATH la incluya.
- El `node` de `hooks/hooks.json` y los comandos que escriben los agentes los busca el programa anfitrión.

### T-02 — Los hooks y el instalador de Node lanzan los programas por su ruta

- **Descripción**: El adaptador de OpenCode resuelve `node` a una ruta absoluta del PATH que no esté en el proyecto. El lanzador de hooks y el instalador aplican la misma regla a lo que todavía lanzaban por su nombre. La lista cerrada cubre los `.js` y `.mjs`.
- **Changelog**: En OpenCode, los hooks usan siempre el `node` del PATH.
- **Estado**: en-progreso
- **Tipo**: fix
- **Tiempo IA (ejec.)**: est. 1h · real —
- **Dependencias**: T-01
- **Archivos**: `hooks/opencode-plugin.js`, `hooks/run-hook.mjs`, `install/install.mjs`, `interop/` (generado), `tests/test_external_programs_come_from_the_path.py`, `tests/test_hook_network_egress.py` (huella del lanzador)
- **Verificación**:
  - `python -m pytest -q tests/test_external_programs_come_from_the_path.py tests/test_hook_network_egress.py` → verde.
  - `node --test tests/opencode-plugin.test.mjs tests/hook-runtime.test.mjs tests/installer.test.mjs` → verde.
  - `python scripts/export-interop.py --check` → al día.

**Criterios de aceptación**

- [x] El adaptador de OpenCode usa el `node` del PATH aunque el proyecto tenga un fichero con ese nombre, y no usa uno que esté dentro del proyecto.
- [x] Resolver `node` no añade un retraso apreciable a cada hook.
- [x] Los lanzamientos de los `.js` y `.mjs` distribuidos son una lista cerrada: uno nuevo o cambiado hace fallar una prueba.
- [x] El guardián de red de los hooks sigue en verde y las cargas de módulos del lanzador no cambian.

RED: `tests/test_external_programs_come_from_the_path.py` falló con 6 de los 59 failed: el adaptador de OpenCode (3) y el lanzador de hooks (2) ejecutan el programa del proyecto y la lista cerrada de JavaScript no casa (1) · 2026-12-24.

**Evidencia** · 2026-12-24

- GREEN: las mismas pruebas que T-01. La huella de `run-hook.mjs` en `tests/test_hook_network_egress.py` se renueva: las líneas `import` son idénticas, no hay procesos nuevos ni red.
- `python scripts/export-interop.py --check` → `86 ficheros al día`.
- Resolver `node` con 58 entradas en el PATH: 11,4 ms la primera vez y 0,9 ms después (máquina al 100 % de CPU), frente al arranque de un proceso por hook.
- `node --test`: 182 pruebas en verde del adaptador, el guard y los procesos, y 423 de hooks e instalador. La suite del instalador no llegó al final (más de 2,5 h con la máquina ocupada); las pruebas de sus lanzamientos se ejecutaron aparte y pasan.
- Doce pruebas de Node con límite de reloj fallaron en el lote. Todas han pasado al menos una vez al repetirlas, pero cuatro también volvieron a fallar: «malformed Windows job confirmation», «unavailable Windows supervision», «a hostile pyvenv.cfg does not delay» y «codex colgado con un descendiente». Las dos primeras, medidas de forma alterna con el lanzador de `master` y con el nuevo (6 veces cada uno), dan el mismo mensaje y tiempos equivalentes (2,5-4,9 s frente a 2,7-3,8 s). Falta verlas en una máquina libre.
- La prueba «ocho eventos de la misma sesión no vuelven a resolver la ruta real» falló con la primera versión del adaptador: comparaba las carpetas con `realpath`. Ahora las compara por identidad y pasa.

**Decisiones**

- En Node 23 y en Bun 1.4, pasar la variable en la opción `env` no cambia dónde se busca el programa; fijarla en `process.env`, sí. El adaptador corre dentro de OpenCode y no debe cambiar su entorno, así que resuelve `node` por su ruta. `run-hook.mjs` es un proceso propio y la fija en sí mismo.
- El adaptador salta las carpetas del PATH que están dentro del proyecto. Si el proyecto contiene la carpeta personal del usuario, no hay límite: su propio `node` puede estar ahí.
- El instalador ya resolvía sus programas por ruta. Solo cambia el intérprete de comandos cuando falta `COMSPEC`: pasa a ser el de la carpeta del sistema.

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
