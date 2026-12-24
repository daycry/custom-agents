---
tasks: kairos-mem-en-el-path
descripcion: >
  En Linux y macOS, `npm i -g` deja kairos-mem en el PATH como un enlace sin extensión a su `.mjs`, y el adaptador lo rechaza
  aunque la orden funcione.
estado: en-progreso     # borrador | en-progreso | completado | cancelado
creado: 2026-12-24
actualizado: 2026-12-24
flujo: rapido             # vía rápida de /dev-cycle: sin spec/evaluación/plan; conserva verificación + revisión de dos lentes
changelog: Fixed
verificacion: obligatoria # cada `### T-XX` lleva `- **Verificación**:`; ledger-lint lo exige
test-plan: n/a (sin UI)
---

# Checklist de Tareas — kairos-mem-en-el-path (vía rápida)

| | |
|---|---|
| **Estado** | en-progreso |
| **Fecha** | 2026-12-24 |
| **Plan** | n/a — **vía rápida** (sin spec, evaluación ni plan; ledger ligero, verificación y revisión de dos lentes) |

> **⚠️ Ledger canónico de progreso.** Este fichero es la **fuente única de verdad** del avance del cambio.

- **Retro**: exenta (vía rápida)

## Fase 1 — kairos-mem instalada con npm

**Estado**: en-progreso · **Estimado**: 1h IA · **Real**: — · **Lentes**: A + B

### T-01 — El adaptador encuentra kairos-mem instalada con npm en Linux y macOS

- **Descripción**: Un enlace llamado `kairos-mem` que apunta a un `.mjs` del paquete `@daycry/kairos-mem` se sustituye por ese `.mjs`, igual que ya se hace con el `.cmd` que npm crea en Windows. Los demás enlaces cuyo nombre no clasifica como su destino se siguen rechazando.
- **Changelog**: En Linux y macOS se encuentra kairos-mem cuando está instalado con npm, sin tener que fijar `KAIROS_MEM_BIN`.
- **Estado**: en-revision
- **Tipo**: fix
- **Tiempo IA (ejec.)**: est. 1h · real —
- **Dependencias**: —
- **Archivos**: `skills/knowledge-services/backends/kairos.py`, `skills/knowledge-services/scripts/test_kairos_mem_instalada_con_npm.py`, `CHANGELOG.md`, `CHANGELOG.es.md`, `docs/roadmap/README.md`
- **Verificación**:
  - `python -m pytest -q skills/knowledge-services/scripts/test_kairos_mem_instalada_con_npm.py skills/knowledge-services/scripts/test_kairos_mem_deteccion.py skills/knowledge-services/scripts/test_kairos_enlaces_diagnosticos_y_cita_fail_closed.py` → verde en Windows y en Linux.

**Criterios de aceptación**

- [x] Con la instalación de `npm i -g` en Linux, el adaptador usa kairos-mem desde el PATH y desde `KAIROS_MEM_BIN`.
- [x] Un enlace con otro nombre, o hacia otro paquete, se sigue rechazando con su motivo.
- [x] Un lanzador que mira el nombre con el que se le llama (Volta) se sigue lanzando por su ruta original.

RED: `skills/knowledge-services/scripts/test_kairos_mem_instalada_con_npm.py` falló en Linux con 2 failed, 2 passed: «KAIROS_MEM_BIN no se puede usar: … su nombre no se puede lanzar tal cual» y «kairos-mem no está disponible» · 2026-12-24.

GREEN: en Linux (Python 3.11, contenedor sin red), la prueba nueva y las cuatro suites de localización y lanzamiento: 181 passed, 16 skipped · 2026-12-24.
