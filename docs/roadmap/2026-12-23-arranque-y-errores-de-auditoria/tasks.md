---
tasks: arranque-y-errores-de-auditoria
descripcion: >
  El arranque de sesión compila los mismos módulos decenas de veces, y tres scripts dan resultados equivocados: una pieza de
  Confluence que ya no existe, tareas canceladas en las notas de cambios y avisos falsos de alcance.
estado: en-progreso     # borrador | en-progreso | completado | cancelado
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
| **Estado** | en-progreso |
| **Fecha** | 2026-12-23 |
| **Plan** | n/a — **vía rápida** (sin spec, evaluación ni plan; ledger ligero, verificación y revisión de dos lentes) |

> **⚠️ Ledger canónico de progreso.** Este fichero es la **fuente única de verdad** del avance del cambio.

- **Retro**: exenta (vía rápida)

## Fase 1 — arranque más ligero y tres errores

**Estado**: en-progreso · **Estimado**: 4h IA · **Real**: — · **Lentes**: A + B

### T-01 — El arranque de sesión compila cada módulo una sola vez

- **Descripción**: Los hooks cargan módulos por ruta y crean una instancia nueva cada vez, lo que recompila el mismo fichero en cada carga. Se memoriza el código compilado por ruta y contenido dentro del proceso, sin compartir instancias ni escribir ficheros `.pyc`.
- **Changelog**: El arranque de sesión gasta menos CPU, porque deja de compilar los mismos ficheros varias veces.
- **Estado**: en-progreso
- **Tipo**: fix
- **Tiempo IA (ejec.)**: est. 2h · real —
- **Dependencias**: —
- **Archivos**: `hooks/`, `agent-kits/shared/`, `interop/`, `tests/`, `CHANGELOG.md`, `CHANGELOG.es.md`
- **Verificación**:
  - `python -m pytest -q tests/test_hook_processes.py` → verde.
  - `python scripts/lint_plugin.py` → sin errores.

**Criterios de aceptación**

- [ ] En un arranque, ningún fichero se compila más de una vez por proceso; una prueba cuenta las compilaciones.
- [ ] La salida del hook es la misma antes y después, en startup, resume y compact.
- [ ] Cada carga conserva su propio estado y no se crea ningún `__pycache__` en el proyecto.
- [ ] La medida de CPU antes y después queda en el ledger, en Windows y con el mismo método.
- [ ] Funciona igual en Claude Code, Codex y OpenCode, y sin el supervisor de Windows.


RED: `tests/test_hooks_compile_each_module_once.py` falló con 16 failed, 4 errors: local-read.py se compila 17 veces o mas en startup y resume, y ledger-lint.py se repite en los hooks del ledger · 2026-12-23.

### T-02 — La configuración antigua de Confluence apunta a la pieza que existe

- **Descripción**: Con `.claude/confluence.json` activo, el router declara la skill `confluence-pull`, retirada hace tiempo. La lectura es el modo pull de `confluence-publish`.
- **Changelog**: Con la configuración antigua de Confluence, traer documentos vuelve a encontrar la herramienta correcta.
- **Estado**: en-revision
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
- **Estado**: en-revision
- **Tipo**: fix
- **Tiempo IA (ejec.)**: est. 0.5h · real —
- **Dependencias**: —
- **Archivos**: `skills/changelog-sync/`, `tests/`, `CHANGELOG.md`, `CHANGELOG.es.md`
- **Verificación**:
  - `python -m pytest -q skills/changelog-sync` → verde.

**Criterios de aceptación**

- [x] Una tarea cancelada no genera línea en ninguno de los dos idiomas.
- [x] Una iniciativa cerrada con todas sus tareas canceladas no genera sección.

RED: `skills/changelog-sync/scripts/test_changelog_sync.py` falló con 6 failed, 85 passed: la tarea cancelada sale en los dos idiomas, decide la categoria y cuenta como deuda, y la iniciativa con todo cancelado queda pendiente · 2026-12-23.

**Evidencia**

- RED `5cf78f1`: `6 failed, 85 passed`. GREEN con `python -m pytest -q skills/changelog-sync` → `91 passed`.
- Las canceladas tampoco deciden la categoría de la sección ni cuentan como deuda de resúmenes. Pedir con `--only` una iniciativa cerrada con todo cancelado sale con 0 y no escribe nada.
- `cancelado (motivo)` también se omite, aunque `ledger-lint.py` rechaza esa forma.
- En este repo hay 34 tareas canceladas en ledgers cerrados. Las entradas ya publicadas del CHANGELOG no se reescriben.

### T-04 — La comprobación de alcance usa el master más reciente

- **Descripción**: `scope-check.py` y `review-lens-select.py` toman como base el `master` local. Si está atrasado respecto al remoto ya descargado, señalan ficheros que no son del cambio.
- **Changelog**: La comprobación de alcance ya no señala ficheros ajenos cuando la copia local de la rama principal está atrasada.
- **Estado**: en-revision
- **Tipo**: fix
- **Tiempo IA (ejec.)**: est. 1h · real —
- **Dependencias**: —
- **Archivos**: `agent-kits/shared/scope-check.py`, `skills/adversarial-review/scripts/review-lens-select.py`, `agent-kits/shared/`, `skills/adversarial-review/`, `tests/`, `CHANGELOG.md`, `CHANGELOG.es.md`
- **Verificación**:
  - `python -m pytest -q agent-kits/shared/test_scope_check.py skills/adversarial-review` → verde.

**Criterios de aceptación**

- [x] Con `master` local atrasado y `origin/master` al día, un fichero ya integrado no sale como fuera de alcance.
- [x] Con commits locales en `master` sin subir, la base no retrocede y no se pierde ningún fichero cambiado.
- [x] Los dos scripts eligen la misma base y la muestran. Ninguno usa la red.

RED: `tests/test_diff_base_uses_the_newest_main_branch.py` falló con 6 failed, 5 passed: con la copia local atrasada, ausente o divergida, la base no es la del remoto descargado · 2026-12-23.

**Evidencia**

- RED `9a079fa`: `6 failed, 5 passed`. GREEN: `167 passed, 2 skipped, 27 subtests passed` con la prueba nueva, las de `scope-check`, `adversarial-review`, `coverage-check`, selección de commits y copias declaradas.
- Regla: se comparan el merge-base de `HEAD` con la rama principal local y con la remota a la que sigue (sin seguimiento, `origin/<rama>`). Gana el más reciente, y la base mostrada dice de qué copia sale.
- Divergencia: si la rama partió de una de las dos copias, la base es esa. Si contiene las dos, ninguna base es más reciente y manda la remota: los ficheros de los commits locales sin subir cuentan como cambiados, porque irían en la misma PR. La descripción lo avisa.
- Si falta una de las dos copias, vale la otra. Sin ninguna, todo sigue como antes: `scope-check` sale con 2 y `review-lens-select` avisa.
- Con la rama principal puesta, la base sigue siendo `HEAD`, como antes: solo cuentan los cambios sin comitear.
- Sin red: las pruebas borran la carpeta que hace de remoto antes de ejecutar los scripts, y estos solo usan `rev-parse`, `for-each-ref` y `merge-base`.
- La función está repetida en los dos scripts, porque la skill puede instalarse sin el kit. Está declarada en `copias.json` y `tests/test_copias_declaradas.py` exige que las dos copias sean iguales.
