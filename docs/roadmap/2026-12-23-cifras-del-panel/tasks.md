---
tasks: cifras-del-panel
descripcion: >
  El panel y la consola cuentan tareas canceladas como pendientes, revisiones ya resueltas como abiertas e iniciativas
  cerradas como por preparar, y comparan dos costes que no miden lo mismo. Se corrigen las cifras y se retira esa comparación.
estado: en-progreso     # borrador | en-progreso | completado | cancelado
creado: 2026-12-23
actualizado: 2026-12-23
flujo: rapido             # vía rápida de /dev-cycle: sin spec/evaluación/plan; conserva verificación + revisión de dos lentes
changelog: Fixed
verificacion: obligatoria # cada `### T-XX` lleva `- **Verificación**:`; ledger-lint lo exige
test-plan: n/a (sin UI nueva)   # correcciones con pruebas de comportamiento
---

# Checklist de Tareas — cifras-del-panel (vía rápida)

| | |
|---|---|
| **Estado** | en-progreso |
| **Fecha** | 2026-12-23 |
| **Plan** | n/a — **vía rápida** (sin spec, evaluación ni plan; ledger ligero, verificación y revisión de dos lentes) |

> **⚠️ Ledger canónico de progreso.** Este fichero es la **fuente única de verdad** del avance del cambio.

- **Retro**: exenta (vía rápida)

## Fase 1 — cifras ciertas en el panel, la consola y el índice

**Estado**: en-progreso · **Estimado**: 5h IA · **Real**: — · **Lentes**: A + B

### T-01 — Las tareas canceladas y las revisiones resueltas dejan de contar como trabajo pendiente

- **Descripción**: El panel exportado, el servido y la consola toman los recuentos y la fase de una sola fuente. Una tarea cancelada no cuenta como pendiente ni en el avance, un hallazgo cuenta como abierto solo si sigue abierto tras la última revisión de su tarea, y una iniciativa cerrada sale como cerrada aunque su ledger sea grande.
- **Changelog**: El panel y la consola dejan de contar como pendientes las tareas canceladas y los hallazgos de revisión ya resueltos, y muestran como cerradas las iniciativas cerradas.
- **Estado**: en-progreso
- **Tipo**: fix
- **Tiempo IA (ejec.)**: est. 2h · real —
- **Dependencias**: —
- **Archivos**: `skills/plugin-panel/scripts/panel_data.py`, `skills/plugin-panel/assets/console-context.js`, `skills/plugin-panel/assets/console-plans.js`, `skills/plugin-panel/scripts/`, `skills/plugin-panel/assets/`, `skills/roadmap-dashboard/scripts/`, `tests/`, `CHANGELOG.md`, `CHANGELOG.es.md`
- **Verificación**:
  - `python -m pytest -q skills/plugin-panel skills/roadmap-dashboard -k "panel or dashboard or console"` → verde.
  - `python scripts/lint_plugin.py` → sin errores.

**Criterios de aceptación**

- [ ] Con un ledger de tareas completadas y canceladas, pendientes es 0, el avance es 100 % y la iniciativa sale como cerrada en las tres superficies.
- [ ] Un hallazgo de un intento anterior que la última revisión da por resuelto no cuenta; uno que sigue abierto sí.
- [ ] Una iniciativa cuyo ledger supera el límite de lectura no sale como «Por preparar»: muestra su fase o dice que no se pudo leer.
- [ ] Las tres superficies usan el mismo cálculo; una prueba falla si vuelven a divergir.


RED: `tests/test_panel_cuenta_solo_el_trabajo_pendiente.py::test_las_canceladas_no_cuentan_como_pendientes_ni_en_el_avance` falló con AssertionError: {'total': 3, 'completadas': 2, 'pct': 67} != {'total': 2, 'completadas': 2, 'pct': 100} · 2026-12-23.


RED: `tests/test_panel_cuenta_solo_el_trabajo_pendiente.py::test_un_hallazgo_resuelto_por_la_ultima_revision_no_cuenta_y_uno_abierto_cuenta_una_vez` falló con AssertionError: 1 == 0 · 2026-12-23.


RED: `tests/test_panel_cuenta_solo_el_trabajo_pendiente.py::test_la_consola_coloca_cada_plan_segun_su_situacion` falló con AssertionError: el ledger grande cerrado sale en «Por preparar» y el de canceladas en «Trabajo pendiente» · 2026-12-23.

### T-02 — Sin medir deja de valer cero y se retira la comparación de coste

- **Descripción**: La fila «0 / X» de la plantilla se trata como falta de dato y no como 0 horas reales. Se retiran el bloque «Coste real frente al estimado» y el gráfico de coste, porque enfrentan el coste de generar los documentos con el coste humano de hacer el trabajo. Las horas se conservan.
- **Changelog**: Las métricas del roadmap ya no toman por cero lo que no se ha medido, y el panel retira una comparación de coste que mezclaba dos cosas distintas.
- **Estado**: borrador
- **Tipo**: fix
- **Tiempo IA (ejec.)**: est. 1.5h · real —
- **Dependencias**: T-01
- **Archivos**: `skills/roadmap-dashboard/scripts/build_dashboard.py`, `skills/plugin-panel/scripts/`, `skills/plugin-panel/assets/`, `skills/plugin-panel/SKILL.md`, `skills/roadmap-dashboard/SKILL.md`, `commands/roadmap-status.md`, `interop/`, `docs/`, `tests/`
- **Verificación**:
  - `python -m pytest -q skills/roadmap-dashboard` → verde.
  - `python scripts/export-interop.py --check` → al día.

**Criterios de aceptación**

- [ ] Una iniciativa con trabajo hecho y sin horas anotadas sale sin medida, y no entra en los totales ni en las desviaciones.
- [ ] Un 0 real anotado por una persona se distingue de la plantilla sin rellenar, o se documenta por qué no se puede.
- [ ] Ninguna pantalla compara coste de generación con coste humano; la documentación en los dos idiomas lo refleja.

### T-03 — El índice del roadmap muestra las horas y el coste que existen

- **Descripción**: El generador del índice escribe siempre «No estimado» y «No medido» en las filas nuevas. Pasa a tomar los datos de la evaluación y del ledger, y deja un guion si no existen. Se corrige el texto dañado de una fila y los enlaces a una carpeta no publicada.
- **Changelog**: El índice del roadmap muestra las horas y el coste estimados cuando existen, en lugar de decir siempre que no los hay.
- **Estado**: en-progreso
- **Tipo**: fix
- **Tiempo IA (ejec.)**: est. 1.5h · real —
- **Dependencias**: —
- **Archivos**: `agent-kits/shared/roadmap-sync.py`, `agent-kits/shared/`, `docs/roadmap/README.md`, `tests/`
- **Verificación**:
  - `python -m pytest -q agent-kits/shared/test_roadmap_sync.py` → verde.

**Criterios de aceptación**

- [ ] Una iniciativa con evaluación muestra su cifra; una sin ella, un guion.
- [ ] Sincronizar dos veces no cambia el fichero, y las filas escritas a mano se conservan.
- [ ] El índice de este repositorio no contiene texto dañado ni enlaces a rutas no publicadas.

RED: `agent-kits/shared/test_roadmap_sync.py::test_la_fila_nueva_muestra_las_cifras_de_la_evaluacion_y_repetir_no_la_cambia` falló con AssertionError: la fila nueva dice «No estimado | No medido» con una evaluación de 144 h y 7.646 € · 2026-12-23.


RED: `tests/test_roadmap_index.py::test_los_enlaces_del_indice_llevan_a_ficheros_publicados` falló con AssertionError: 4 enlaces del índice a docs/knowledge, que no está publicada · 2026-12-23.


RED: `tests/test_roadmap_index.py::test_el_indice_no_tiene_caracteres_perdidos_por_una_codificacion_equivocada` falló con AssertionError: línea 31, «session-visibility ? sesiones» y «correcci?n» · 2026-12-23.

