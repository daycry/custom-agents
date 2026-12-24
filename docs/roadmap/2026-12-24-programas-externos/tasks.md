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
- **Estado**: en-progreso
- **Tipo**: fix
- **Tiempo IA (ejec.)**: est. 3h · real —
- **Dependencias**: —
- **Archivos**: `agent-kits/nemesis/tools/install-tools.py`, `agent-kits/shared/`, `hooks/runtime-supervisor.py`, `skills/`, `scripts/`, `evals/run.py`, `tests/test_external_programs_come_from_the_path.py`, `docs/roadmap/README.md` (fila de la iniciativa), `CHANGELOG.md`, `CHANGELOG.es.md`
- **Verificación**:
  - `python -m pytest -q tests/test_external_programs_come_from_the_path.py` → verde.
  - `python scripts/lint_plugin.py` → sin errores.

**Criterios de aceptación**

- [ ] Todo `.py` del plugin que lanza procesos lleva la misma instrucción antes de cualquier lanzamiento, y ninguno depende de otro fichero para tenerla.
- [ ] Un lanzamiento nuevo sin proteger, o un fichero nuevo que lanza procesos y no está en la lista, hace fallar una prueba.
- [ ] `shutil.which` solo se usa a través de un envoltorio que descarta la carpeta actual, también en las versiones de Python que la miran siempre.
- [ ] En Windows, `scope-check.py`, `review-lens-select.py`, `doctor.py`, `code-health.py` y `journal.py` usan el programa del PATH aunque el proyecto tenga un fichero con ese nombre.
- [ ] Lo mismo con un PATH que tiene entradas relativas o vacías, en Windows y en POSIX.

RED: `tests/test_external_programs_come_from_the_path.py` falló con 59 failed, 35 passed: falta la instrucción en los 29 scripts, `shutil.which` sin envoltorio y los programas del proyecto ejecutados en los ocho scripts probados · 2026-12-24.

### T-02 — Los hooks y el instalador de Node lanzan los programas por su ruta

- **Descripción**: El adaptador de OpenCode resuelve `node` a una ruta absoluta del PATH que no esté en el proyecto. El lanzador de hooks y el instalador aplican la misma regla a lo que todavía lanzaban por su nombre. La lista cerrada cubre los `.js` y `.mjs`.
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

- [ ] El adaptador de OpenCode usa el `node` del PATH aunque el proyecto tenga un fichero con ese nombre, y no usa uno que esté dentro del proyecto.
- [ ] Resolver `node` no añade un retraso apreciable a cada hook.
- [ ] Los lanzamientos de los `.js` y `.mjs` distribuidos son una lista cerrada: uno nuevo o cambiado hace fallar una prueba.
- [ ] El guardián de red de los hooks sigue en verde y las cargas de módulos del lanzador no cambian.

RED: `tests/test_external_programs_come_from_the_path.py` falló con 6 de los 59 failed: el adaptador de OpenCode (3) y el lanzador de hooks (2) ejecutan el programa del proyecto y la lista cerrada de JavaScript no casa (1) · 2026-12-24.
