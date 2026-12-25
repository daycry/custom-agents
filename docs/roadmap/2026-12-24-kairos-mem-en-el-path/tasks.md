---
tasks: kairos-mem-en-el-path
descripcion: >
  En Linux y macOS, `npm i -g` deja kairos-mem en el PATH como un enlace sin extensión a su `.mjs`, y el adaptador lo rechaza
  aunque la orden funcione.
estado: completado     # borrador | en-progreso | completado | cancelado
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
| **Estado** | completado |
| **Fecha** | 2026-12-24 |
| **Plan** | n/a — **vía rápida** (sin spec, evaluación ni plan; ledger ligero, verificación y revisión de dos lentes) |

> **⚠️ Ledger canónico de progreso.** Este fichero es la **fuente única de verdad** del avance del cambio.

- **Retro**: exenta (vía rápida)

## Fase 1 — kairos-mem instalada con npm

**Estado**: completado · **Estimado**: 1h IA · **Real**: — · **Lentes**: A + B

### T-01 — El adaptador encuentra kairos-mem instalada con npm en Linux y macOS

- **Descripción**: Un enlace llamado `kairos-mem` que apunta a un `.mjs` del paquete `@daycry/kairos-mem` se sustituye por ese `.mjs`, igual que ya se hace con el `.cmd` que npm crea en Windows. Los demás enlaces cuyo nombre no clasifica como su destino se siguen rechazando.
- **Changelog**: En Linux y macOS se encuentra kairos-mem cuando está instalado con npm, sin tener que fijar `KAIROS_MEM_BIN`.
- **Estado**: completado
- **Cerrada**: 2026-12-24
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

GREEN: en Windows (Python 3.13), las tres suites de la verificación: 86 passed, 8 skipped · 2026-12-24.

## Revisión de dos lentes — intento 1: T-01 (T-01)

**Veredicto del plugin**: limpio

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-01"],"hallazgos":[{"correccion":"el destino es el bin que declara el paquete que lo contiene, con la misma regla que en Windows","estado":"deuda","evidencia":"skills/knowledge-services/backends/kairos.py, _mjs_del_enlace: con el .mjs en la raíz o en dist/cli se rechaza","gap":"El destino del enlace solo se reconoce en la carpeta bin del paquete; no se lee el bin que declara, como sí se hace en Windows","grado":"Minor","id":"H1","origen":["B"],"reclasificado_desde":null,"tareas":["T-01"]},{"correccion":"anotar la ejecución de los dos sistemas; hecho","estado":"deuda","evidencia":"ejecutada en Windows al cerrar: 86 passed, 8 skipped; línea GREEN añadida","gap":"La evidencia solo recogía Linux y la verificación pide también Windows","grado":"Minor","id":"H2","origen":["A"],"reclasificado_desde":null,"tareas":["T-01"]}],"id":"R1:T-01","intento":1,"lentes":{"A":"hallazgos","B":"hallazgos","C":"no-aplica","D":"no-aplica"},"registro":"revision","resultado":{"T-01":"limpia"},"seleccion":{"C":{"marcada":false,"motivo":"review-lens-select: sin rutas ni patrones"},"D":{"marcada":false,"motivo":"review-lens-select: sin rutas ni patrones"},"rango":"f8e314e..6648261"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Minor | El destino del enlace solo se reconoce en la carpeta bin del paquete; no se lee el bin que declara, como sí se hace en Windows (B) | T-01 | deuda: el destino es el bin que declara el paquete que lo contiene, con la misma regla que en Windows | skills/knowledge-services/backends/kairos.py, _mjs_del_enlace: con el .mjs en la raíz o en dist/cli se rechaza |
| 2 | Minor | La evidencia solo recogía Linux y la verificación pide también Windows (A) | T-01 | deuda: anotar la ejecución de los dos sistemas; hecho | ejecutada en Windows al cerrar: 86 passed, 8 skipped; línea GREEN añadida |

Selección (`review-lens-select`, `f8e314e..6648261`): C no marcada · D no marcada.
Lentes: A con hallazgos · B con hallazgos · C no aplica · D no aplica. Resultado: 0 Critical, 0 Important, 2 Minor. Por tarea: T-01 limpia.
<!-- fin del registro de revisión -->
