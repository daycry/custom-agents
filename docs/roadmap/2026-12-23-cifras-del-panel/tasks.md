---
tasks: cifras-del-panel
descripcion: >
  El panel y la consola cuentan tareas canceladas como pendientes, revisiones ya resueltas como abiertas e iniciativas
  cerradas como por preparar, y comparan dos costes que no miden lo mismo. Se corrigen las cifras y se retira esa comparación.
estado: completado     # borrador | en-progreso | completado | cancelado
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
| **Estado** | completado |
| **Fecha** | 2026-12-23 |
| **Plan** | n/a — **vía rápida** (sin spec, evaluación ni plan; ledger ligero, verificación y revisión de dos lentes) |

> **⚠️ Ledger canónico de progreso.** Este fichero es la **fuente única de verdad** del avance del cambio.

- **Retro**: exenta (vía rápida)

## Fase 1 — cifras ciertas en el panel, la consola y el índice

**Estado**: completado · **Estimado**: 5h IA · **Real**: — · **Lentes**: A + B

### T-01 — Las tareas canceladas y las revisiones resueltas dejan de contar como trabajo pendiente

- **Descripción**: El panel exportado, el servido y la consola toman los recuentos y la fase de una sola fuente. Una tarea cancelada no cuenta como pendiente ni en el avance, un hallazgo cuenta como abierto solo si sigue abierto tras la última revisión de su tarea, y una iniciativa cerrada sale como cerrada aunque su ledger sea grande.
- **Changelog**: El panel y la consola dejan de contar como pendientes las tareas canceladas y los hallazgos de revisión ya resueltos, y muestran como cerradas las iniciativas cerradas.
- **Estado**: completado
- **Cerrada**: 2026-12-24
- **Tipo**: fix
- **Tiempo IA (ejec.)**: est. 2h · real —
- **Dependencias**: —
- **Archivos**: `skills/plugin-panel/scripts/panel_data.py`, `skills/plugin-panel/assets/console-context.js`, `skills/plugin-panel/assets/console-plans.js`, `skills/plugin-panel/scripts/`, `skills/plugin-panel/assets/`, `skills/roadmap-dashboard/scripts/`, `tests/`, `CHANGELOG.md`, `CHANGELOG.es.md`, `docs/PLUGIN-PANEL.md`, `docs/en/PLUGIN-PANEL.md`, `agent-kits/shared/`
- **Verificación**:
  - `python -m pytest -q skills/plugin-panel skills/roadmap-dashboard -k "panel or dashboard or console"` → verde.
  - `python scripts/lint_plugin.py` → sin errores.

**Criterios de aceptación**

- [x] Con un ledger de tareas completadas y canceladas, pendientes es 0, el avance es 100 % y la iniciativa sale como cerrada en las tres superficies.
- [x] Un hallazgo de un intento anterior que la última revisión da por resuelto no cuenta; uno que sigue abierto sí.
- [x] Una iniciativa cuyo ledger supera el límite de lectura no sale como «Por preparar»: muestra su fase o dice que no se pudo leer.
- [x] Las tres superficies usan el mismo cálculo; una prueba falla si vuelven a divergir.

RED: `tests/test_panel_cuenta_solo_el_trabajo_pendiente.py::test_las_canceladas_no_cuentan_como_pendientes_ni_en_el_avance` falló con AssertionError: {'total': 3, 'completadas': 2, 'pct': 67} != {'total': 2, 'completadas': 2, 'pct': 100} · 2026-12-23.

RED: `tests/test_panel_cuenta_solo_el_trabajo_pendiente.py::test_un_hallazgo_resuelto_por_la_ultima_revision_no_cuenta_y_uno_abierto_cuenta_una_vez` falló con AssertionError: 1 == 0 · 2026-12-23.

RED: `tests/test_panel_cuenta_solo_el_trabajo_pendiente.py::test_la_consola_coloca_cada_plan_segun_su_situacion` falló con AssertionError: el ledger grande cerrado sale en «Por preparar» y el de canceladas en «Trabajo pendiente» · 2026-12-23.

**Verificación ejecutada (2026-12-23)**: las rutas del comando declarado no contienen pruebas (viven en `tests/`), así que se ejecutaron las suites equivalentes.

- `pytest tests/test_panel_*.py tests/test_plugin_panel*.py tests/test_console_*.py tests/test_control_center*.py tests/test_dashboard*.py` → `4 failed, 2275 passed, 7 skipped`. Tres fallos eran contratos de claves exactas sin las nuevas `situacion` y `resumen`, ya puestos al día. El cuarto, el plazo de lectura del servidor, medía 2,75 s sobre un tope de 2,75 s con la máquina cargada.
- Repetición de los tres ficheros con fallos, la prueba nueva y `tests/test_panel_data.py` → `209 passed`.
- `node --test tests/console-live.test.mjs tests/console-inventory.test.mjs` → 98 pass, 0 fail.
- Cartera de este repositorio: tareas 468/517 → 468/474, hallazgos abiertos 147 → 15, iniciativas cerradas en «Por preparar» 5 → 0.

**Nota**: `Archivos` incluye además `docs/PLUGIN-PANEL.md` y su espejo, que describen estos recuentos.

RED: `tests/test_panel_misma_cifra_o_sin_cifra.py::test_cualquier_ledger_da_la_misma_cifra_en_las_tres_superficies_o_ninguna` falló con fix1 (H1): el progreso da las cifras de la tabla de cabecera, con canceladas, en 2 de 2 presupuestos de lectura · 2026-12-23.

RED: `tests/test_panel_misma_cifra_o_sin_cifra.py::test_cuenta_como_abierto_lo_que_dejo_la_ultima_ronda_registrada_de_cada_tarea` falló con fix1 (H2, H5): AssertionError: 2 hallazgos abiertos == 1 tras una ronda que no repite el primero, y 0 == 1 con una tarea inexistente · 2026-12-23.

RED: `tests/test_panel_misma_cifra_o_sin_cifra.py::test_la_situacion_no_depende_de_otro_artefacto_que_no_se_puede_leer` falló con fix1 (H9): AssertionError: ['sin_datos', 'cerrada'] == ['cerrada', 'cerrada'] · 2026-12-23.

RED: `tests/test_panel_misma_cifra_o_sin_cifra.py::test_todas_las_tareas_canceladas_es_una_iniciativa_cancelada` falló con fix1 (H10): AssertionError: 'activa' == 'cancelada' · 2026-12-23.

**fix1 ejecutado (2026-12-24)**, hallazgos 1, 2, 5, 9 y 10:

- El progreso lee los ledgers con el presupuesto de la cartera (8 MiB) y toma de ellos recuentos, fase y situación. Lo que no lee entero sale sin cifras (`fuente: sin_lectura`). Sobre este repositorio, 59 de 64 filas con cifra, las 59 iguales a la cartera, y 5 sin cifra por pasar de 256 KiB. Una lectura tarda entre 1,8 y 2,8 s (1,3 a 1,6 s con el presupuesto anterior), siempre en segundo plano.
- El recuento de hallazgos vive en `ledger-view.py` (`hallazgos_abiertos`). La puerta de cierre no cambia: `ledger-lint.py` no se toca y una prueba fija que sigue viendo los dos hallazgos.
- `pytest` de panel, consola, dashboard, roadmap, vista del ledger, progreso y documentación → `2918 passed, 15 skipped`.

**Nota**: `Archivos` incluye además `agent-kits/shared/`, donde vive la vista del ledger.


RED: `tests/test_panel_misma_cifra_o_sin_cifra.py::test_un_hallazgo_solo_se_oculta_si_una_ronda_completa_posterior_cubre_su_tarea` falló con fix2: AssertionError en el ledger 0 de 400: el número de intento manda sobre el orden y las tarjetas no coinciden con lo esperado · 2026-12-24.


RED: `agent-kits/shared/test_ledger_write_transitions.py::test_un_hallazgo_escrito_despues_se_muestra_aunque_su_intento_sea_menor` falló con fix2: AssertionError: 0 == 1 con la puerta en con-hallazgos · 2026-12-24.

**fix2 ejecutado (2026-12-24)**, hallazgos 1, 2, 3 y 4 del intento 2:

- Un hallazgo pendiente solo se oculta si una ronda registrada, con veredicto y sin lentes fallidas, viene después en el ledger y cubre su tarea. El número de intento ya no ordena.
- Propiedad con 400 ledgers al azar de semilla fija y lo esperado calculado sin el lector, más el caso hecho con `ledger-write.py`.
- Guía del panel en los dos idiomas, README de `shared` y docstring al día; retirado el alias sin uso de `ledger-view.py`.
- `pytest` de panel, consola, dashboard, roadmap, ledger, progreso, brief y documentación → `1 failed, 3512 passed, 19 skipped`. El rojo es un plazo de 120 s de `test_console_encoding.py` agotado con la máquina cargada; repetido solo, pasa.

### T-02 — Sin medir deja de valer cero y se retira la comparación de coste

- **Descripción**: La fila «0 / X» de la plantilla se trata como falta de dato y no como 0 horas reales. Se retiran el bloque «Coste real frente al estimado» y el gráfico de coste, porque enfrentan el coste de generar los documentos con el coste humano de hacer el trabajo. Las horas se conservan.
- **Changelog**: Las métricas del roadmap ya no toman por cero lo que no se ha medido, y el panel retira una comparación de coste que mezclaba dos cosas distintas.
- **Estado**: completado
- **Cerrada**: 2026-12-24
- **Tipo**: fix
- **Tiempo IA (ejec.)**: est. 1.5h · real —
- **Dependencias**: T-01
- **Archivos**: `skills/roadmap-dashboard/scripts/build_dashboard.py`, `skills/plugin-panel/scripts/`, `skills/plugin-panel/assets/`, `skills/plugin-panel/SKILL.md`, `skills/roadmap-dashboard/SKILL.md`, `commands/roadmap-status.md`, `interop/`, `docs/`, `tests/`, `CHANGELOG.md`, `CHANGELOG.es.md`
- **Verificación**:
  - `python -m pytest -q skills/roadmap-dashboard` → verde.
  - `python scripts/export-interop.py --check` → al día.

**Criterios de aceptación**

- [x] Una iniciativa con trabajo hecho y sin horas anotadas sale sin medida, y no entra en los totales ni en las desviaciones.
- [x] Un 0 real anotado por una persona se distingue de la plantilla sin rellenar, o se documenta por qué no se puede.
- [x] Ninguna pantalla compara coste de generación con coste humano; la documentación en los dos idiomas lo refleja.

RED: `tests/test_dashboard_sin_medir_no_es_cero.py::test_lo_que_no_se_midio_sale_sin_medida_y_fuera_de_totales_y_desviaciones` falló con AssertionError: ['0 / 12h', …] == ['— / 12h', …] · 2026-12-23.

RED: `tests/test_dashboard_sin_medir_no_es_cero.py::test_la_desviacion_solo_compara_las_categorias_medidas` falló con AssertionError: ['3 / 12h', '-75%'] == ['3 / 2h', '+50%'] · 2026-12-23.

RED: `tests/test_panel_iniciativas_ui.py::test_ninguna_pagina_enfrenta_el_coste_de_generar_documentos_con_el_del_trabajo` falló con AssertionError: inicio todavía trae el bloque de coste real frente al estimado · 2026-12-23.

RED: `tests/test_dashboard_sin_medir_no_es_cero.py::test_el_panel_y_el_informe_comparan_las_mismas_horas_si_falta_una_medida` falló con AssertionError: (3.0, 12.0) == (3.0, 2.0) · 2026-12-23.

**Verificación ejecutada (2026-12-23)**: `skills/roadmap-dashboard` no contiene pruebas, así que se ejecutaron las suites equivalentes de `tests/`.

- Suites del panel, la consola, el dashboard, las piezas fusionadas, el tamaño de las skills y la interop → `3 failed, 2437 passed, 8 skipped`. Un fallo era real: la nota nueva de `/roadmap-status` había sustituido una línea que debe conservarse, y ya está repuesta. Los otros dos son plazos de tiempo del servidor con la máquina cargada.
- Repetición de los tres fallos con las pruebas nuevas y `tests/test_panel_data.py` → `20 passed` y `24 passed`.
- `python scripts/export-interop.py --check` → 86 ficheros al día. `python scripts/lint_plugin.py` → 0 errores.
- Informe real vs estimado de este repositorio: total de producción 40,7/651,2 h (-94 %) → 39,7/103,1 h (-62 %), con 23 de 46 iniciativas sin medida fuera del total.

**Nota**: un cero real se distingue porque lleva su procedencia, `0 (medido) / 40h`. Los datos de coste siguen en la API JSON, pero ninguna pantalla los enfrenta. `Archivos` incluye además el CHANGELOG en los dos idiomas.

RED: `tests/test_dashboard_sin_medir_no_es_cero.py::test_un_cero_sin_procedencia_es_la_plantilla_y_uno_anotado_es_un_dato` falló con fix1 (H6): 7 formas no reconocidas, como «0 (sin medir)» o «3-5», se leen como cifra · 2026-12-23.

RED: `tests/test_dashboard_sin_medir_no_es_cero.py::test_la_desviacion_sale_de_las_horas_que_ensena_la_fila_o_no_sale` falló con fix1 (H7): AssertionError: la fila enseña 4 / 1h y una desviación de +0% · 2026-12-23.

RED: `tests/test_dashboard_sin_medir_no_es_cero.py::test_el_total_es_la_fila_total_del_resumen_y_no_otra_que_la_mencione` falló con fix1: KeyError: 'ia', una fila de revisión con «**total**» suplanta la fila TOTAL · 2026-12-23.

**fix1 ejecutado (2026-12-24)**, hallazgos 6 y 7:

- Una celda del TOTAL solo da cifra si es un número único con su unidad; el cero real solo cuenta como `0 (medido)`. La desviación usa las horas que enseña la fila y se omite si falta la estimación de una categoría medida.
- Hallado al medir este repositorio: una fila de una tabla de revisión que decía «total» suplantaba la fila TOTAL. El lector toma ahora la primera fila que empieza por TOTAL bajo la cabecera del resumen. Con las medidas recuperadas, el total comparable pasa de 39,7 / 103,1 h a 206,6 / 168,4 h.
- `pytest tests/test_dashboard_sin_medir_no_es_cero.py` → `34 passed`.

### T-03 — El índice del roadmap muestra las horas y el coste que existen

- **Descripción**: El generador del índice escribe siempre «No estimado» y «No medido» en las filas nuevas. Pasa a tomar los datos de la evaluación y del ledger, y deja un guion si no existen. Se corrige el texto dañado de una fila y los enlaces a una carpeta no publicada.
- **Changelog**: El índice del roadmap muestra las horas y el coste estimados cuando existen, en lugar de decir siempre que no los hay.
- **Estado**: completado
- **Cerrada**: 2026-12-24
- **Tipo**: fix
- **Tiempo IA (ejec.)**: est. 1.5h · real —
- **Dependencias**: —
- **Archivos**: `agent-kits/shared/roadmap-sync.py`, `agent-kits/shared/`, `docs/roadmap/README.md`, `tests/`, `CHANGELOG.md`, `CHANGELOG.es.md`, `docs/CONVENTIONS.md`, `docs/en/CONVENTIONS.md`
- **Verificación**:
  - `python -m pytest -q agent-kits/shared/test_roadmap_sync.py` → verde.

**Criterios de aceptación**

- [x] Una iniciativa con evaluación muestra su cifra; una sin ella, un guion.
- [x] Sincronizar dos veces no cambia el fichero, y las filas escritas a mano se conservan.
- [x] El índice de este repositorio no contiene texto dañado ni enlaces a rutas no publicadas.

RED: `agent-kits/shared/test_roadmap_sync.py::test_la_fila_nueva_muestra_las_cifras_de_la_evaluacion_y_repetir_no_la_cambia` falló con AssertionError: la fila nueva dice «No estimado | No medido» con una evaluación de 144 h y 7.646 € · 2026-12-23.

RED: `tests/test_roadmap_index.py::test_los_enlaces_del_indice_llevan_a_ficheros_publicados` falló con AssertionError: 4 enlaces del índice a docs/knowledge, que no está publicada · 2026-12-23.

RED: `tests/test_roadmap_index.py::test_el_indice_no_tiene_caracteres_perdidos_por_una_codificacion_equivocada` falló con AssertionError: línea 31, «session-visibility ? sesiones» y «correcci?n» · 2026-12-23.

**Verificación ejecutada (2026-12-23)**:

- `python -m pytest -q agent-kits/shared/test_roadmap_sync.py tests/test_roadmap_index.py` → `168 passed, 8 skipped`.
- `python agent-kits/shared/roadmap-sync.py docs/roadmap` dos veces → `0 desfase(s)` en ambas y el índice idéntico byte a byte.

**Nota**: las filas que el generador había escrito con «No estimado» y «No medido» toman ya sus cifras. Las redactadas a mano conservan su texto. Los enlaces a `docs/knowledge/`, que no se publica, quedan como texto. `Archivos` incluye además el CHANGELOG en los dos idiomas.

RED: `agent-kits/shared/test_roadmap_sync.py::test_la_fila_que_nacio_con_la_spec_recibe_las_cifras_cuando_llega_la_evaluacion` falló con fix1 (H3): AssertionError: ('—', '—') == ('144 h (estimado)', '7.646 € (estimado)') · 2026-12-23.

RED: `agent-kits/shared/test_roadmap_sync.py::test_cada_cifra_va_a_la_columna_que_la_nombra_y_lo_desconocido_lleva_guion` falló con fix1 (H4): AssertionError: Coste: '144 h (estimado)' == '7.646 € (estimado)' · 2026-12-23.

RED: `agent-kits/shared/test_roadmap_sync.py::test_un_calculo_un_rango_o_un_texto_no_dan_cifra` falló con fix1 (H8): AssertionError: ('16 h (estimado)', …) == ('—', '—') con «12-16 h» · 2026-12-23.

**fix1 ejecutado (2026-12-24)**, hallazgos 3, 4 y 8:

- Celda propia: contenido exactamente vacío, «—», «-», «No estimado» o «No medido», en una fila cuya identidad es, sin la marca, `<slug> — <título de un artefacto>` (o el slug en el formato con `Slug`). Todo lo demás se respeta.
- Las cifras van a la columna que las nombra, de una lista cerrada; cualquier otra lleva guion. Horas y euros solo se aceptan como cifra única.
- `pytest agent-kits/shared/test_roadmap_sync.py tests/test_roadmap_index.py` → `186 passed, 8 skipped`. `roadmap-sync.py docs/roadmap --check` → `0 desfase(s)`.

**Nota**: `Archivos` incluye además `docs/CONVENTIONS.md` y su espejo, que explican la regla.


RED: `agent-kits/shared/test_roadmap_sync.py::test_una_cifra_unica_con_su_desglose_entre_parentesis_llega_al_indice` falló con fix2: AssertionError: ('—', '—') == ('90 h (estimado)', '~ 4.540 € (estimado)') · 2026-12-24.

**fix2 ejecutado (2026-12-24)**, hallazgo 2 del intento 2:

- Una cifra única con su desglose entre paréntesis vale como cifra, también en el índice. Un rango, un cálculo o una alternativa siguen dando guion, dentro o fuera del paréntesis.
- `pytest` de las mismas suites → `1 failed, 3512 passed, 19 skipped`. `roadmap-sync.py docs/roadmap --check` → `0 desfase(s)`.

## Revisión de dos lentes — intento 1: T-01, T-02 y T-03 (T-01, T-02, T-03)

**Veredicto del plugin**: gaps (T-01, T-03)

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-01","T-02","T-03"],"hallazgos":[{"correccion":"fix1: el progreso toma los recuentos de la misma fuente que la cartera; prueba que agota el presupuesto de lectura y compara las tres superficies","estado":"pendiente","evidencia":"skills/plugin-panel/scripts/panel_data.py:1539-1540,1584","gap":"El panel servido cuenta las tareas canceladas cuando resume un ledger por su cabecera. En este repositorio tres iniciativas cerradas salen al 88 %, 94 % y 27 % en el progreso y al 100 % en la cartera","grado":"Important","id":"H1","origen":["A","B"],"reclasificado_desde":null,"tareas":["T-01"]},{"correccion":"fix1: el recuento que se muestra usa la última ronda registrada de cada tarea; la puerta de cierre no cambia","estado":"pendiente","evidencia":"skills/plugin-panel/scripts/panel_data.py:208; agent-kits/shared/ledger-lint.py:633-660","gap":"Un hallazgo cerrado sigue contando como abierto si la ronda siguiente trae hallazgos nuevos en lugar de un veredicto limpio","grado":"Important","id":"H2","origen":["A","B"],"reclasificado_desde":null,"tareas":["T-01"]},{"correccion":"fix1: la celda que escribió el generador se rellena cuando hay dato; el texto redactado a mano se conserva","estado":"pendiente","evidencia":"agent-kits/shared/roadmap-sync.py:707-708","gap":"La fila del índice nace con la spec y no recibe las cifras cuando después aparece la evaluación","grado":"Important","id":"H3","origen":["A"],"reclasificado_desde":null,"tareas":["T-03"]},{"correccion":"fix1: las celdas se colocan por el nombre de la columna; una columna desconocida lleva un guion","estado":"pendiente","evidencia":"agent-kits/shared/roadmap-sync.py:712","gap":"La fila nueva escribe tiempo y coste por posición: con las columnas en otro orden pone horas en Coste y euros en Tiempo","grado":"Important","id":"H4","origen":["B"],"reclasificado_desde":null,"tareas":["T-03"]},{"correccion":"fix1: cuenta como abierto","estado":"pendiente","evidencia":"skills/plugin-panel/scripts/panel_data.py:213","gap":"Un hallazgo pendiente cuya tarea no existe en el ledger desaparece del recuento","grado":"Minor","id":"H5","origen":["B"],"reclasificado_desde":null,"tareas":["T-01"]},{"correccion":"fix1: lista cerrada de formas que significan medido","estado":"pendiente","evidencia":"skills/roadmap-dashboard/scripts/build_dashboard.py:253","gap":"Cualquier texto tras el cero lo convierte en cero medido, también «0 (sin medir)»","grado":"Minor","id":"H6","origen":["B"],"reclasificado_desde":null,"tareas":["T-02"]},{"correccion":"fix1: la desviación usa las mismas horas que se muestran, o se omite","estado":"pendiente","evidencia":"skills/roadmap-dashboard/scripts/build_dashboard.py:662,694","gap":"La fila muestra un par de horas y calcula la desviación con otro","grado":"Minor","id":"H7","origen":["B"],"reclasificado_desde":null,"tareas":["T-02"]},{"correccion":"fix1: solo se acepta una cifra única reconocida; en otro caso, un guion","estado":"pendiente","evidencia":"agent-kits/shared/roadmap-sync.py:607-608","gap":"El importe de la fila nueva puede ser falso si la evaluación escribe un cálculo o un rango","grado":"Minor","id":"H8","origen":["B"],"reclasificado_desde":null,"tareas":["T-03"]},{"correccion":"fix1: la situación depende del ledger","estado":"pendiente","evidencia":"skills/plugin-panel/scripts/panel_data.py:437","gap":"Regresión: un plan completo sale como «No se pudo leer» si otro artefacto de la iniciativa no se puede abrir","grado":"Minor","id":"H9","origen":["B"],"reclasificado_desde":null,"tareas":["T-01"]},{"correccion":"fix1: sin tareas pendientes no sale como trabajo pendiente","estado":"pendiente","evidencia":"skills/roadmap-dashboard/scripts/build_dashboard.py:511","gap":"Una iniciativa con todas sus tareas canceladas y el ledger en progreso sale en «Trabajo pendiente»","grado":"Minor","id":"H10","origen":["B"],"reclasificado_desde":null,"tareas":["T-01"]}],"id":"R1:T-01,T-02,T-03","intento":1,"lentes":{"A":"hallazgos","B":"hallazgos","C":"no-aplica","D":"no-aplica"},"registro":"revision","resultado":{"T-01":"con-hallazgos","T-02":"limpia","T-03":"con-hallazgos"},"seleccion":{"C":{"marcada":false,"motivo":"sin rutas ni patrones sensibles"},"D":{"marcada":false,"motivo":"sin patrones de rendimiento"},"rango":"cffccd6..c962fac"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Important | El panel servido cuenta las tareas canceladas cuando resume un ledger por su cabecera. En este repositorio tres iniciativas cerradas salen al 88 %, 94 % y 27 % en el progreso y al 100 % en la cartera (A, B) | T-01 | pendiente: fix1: el progreso toma los recuentos de la misma fuente que la cartera; prueba que agota el presupuesto de lectura y compara las tres superficies | skills/plugin-panel/scripts/panel_data.py:1539-1540,1584 |
| 2 | Important | Un hallazgo cerrado sigue contando como abierto si la ronda siguiente trae hallazgos nuevos en lugar de un veredicto limpio (A, B) | T-01 | pendiente: fix1: el recuento que se muestra usa la última ronda registrada de cada tarea; la puerta de cierre no cambia | skills/plugin-panel/scripts/panel_data.py:208; agent-kits/shared/ledger-lint.py:633-660 |
| 3 | Important | La fila del índice nace con la spec y no recibe las cifras cuando después aparece la evaluación (A) | T-03 | pendiente: fix1: la celda que escribió el generador se rellena cuando hay dato; el texto redactado a mano se conserva | agent-kits/shared/roadmap-sync.py:707-708 |
| 4 | Important | La fila nueva escribe tiempo y coste por posición: con las columnas en otro orden pone horas en Coste y euros en Tiempo (B) | T-03 | pendiente: fix1: las celdas se colocan por el nombre de la columna; una columna desconocida lleva un guion | agent-kits/shared/roadmap-sync.py:712 |
| 5 | Minor | Un hallazgo pendiente cuya tarea no existe en el ledger desaparece del recuento (B) | T-01 | pendiente: fix1: cuenta como abierto | skills/plugin-panel/scripts/panel_data.py:213 |
| 6 | Minor | Cualquier texto tras el cero lo convierte en cero medido, también «0 (sin medir)» (B) | T-02 | pendiente: fix1: lista cerrada de formas que significan medido | skills/roadmap-dashboard/scripts/build_dashboard.py:253 |
| 7 | Minor | La fila muestra un par de horas y calcula la desviación con otro (B) | T-02 | pendiente: fix1: la desviación usa las mismas horas que se muestran, o se omite | skills/roadmap-dashboard/scripts/build_dashboard.py:662,694 |
| 8 | Minor | El importe de la fila nueva puede ser falso si la evaluación escribe un cálculo o un rango (B) | T-03 | pendiente: fix1: solo se acepta una cifra única reconocida; en otro caso, un guion | agent-kits/shared/roadmap-sync.py:607-608 |
| 9 | Minor | Regresión: un plan completo sale como «No se pudo leer» si otro artefacto de la iniciativa no se puede abrir (B) | T-01 | pendiente: fix1: la situación depende del ledger | skills/plugin-panel/scripts/panel_data.py:437 |
| 10 | Minor | Una iniciativa con todas sus tareas canceladas y el ledger en progreso sale en «Trabajo pendiente» (B) | T-01 | pendiente: fix1: sin tareas pendientes no sale como trabajo pendiente | skills/roadmap-dashboard/scripts/build_dashboard.py:511 |

Selección (`review-lens-select`, `cffccd6..c962fac`): C no marcada · D no marcada.
Lentes: A con hallazgos · B con hallazgos · C no aplica · D no aplica. Resultado: 0 Critical, 4 Important, 6 Minor. Por tarea: T-01 con hallazgos, T-02 limpia, T-03 con hallazgos.
<!-- fin del registro de revisión -->

## Revisión de dos lentes — intento 2: T-01, T-02 y T-03 (T-01, T-02, T-03)

**Veredicto del plugin**: gaps (T-01)

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-01","T-02","T-03"],"hallazgos":[{"correccion":"fix2: un hallazgo solo se oculta si una ronda registrada, completa y posterior en el ledger cubre su tarea; propiedad con ledgers al azar","estado":"pendiente","evidencia":"agent-kits/shared/ledger-view.py:191-193,214-216","gap":"Introducido por el arreglo: un Important abierto deja de mostrarse si su tarea ya tenía una ronda anterior con número de intento mayor, porque el intento manda sobre el orden del ledger","grado":"Important","id":"H1","origen":["B"],"reclasificado_desde":null,"tareas":["T-01"]},{"correccion":"fix2: se admite una cifra única con desglose entre paréntesis","estado":"pendiente","evidencia":"skills/roadmap-dashboard/scripts/build_dashboard.py (estimacion_unica); skills/plugin-panel/scripts/panel_data.py:106","gap":"Introducido por el arreglo: un importe único seguido de su desglose entre paréntesis se descarta como si fuera un cálculo","grado":"Minor","id":"H2","origen":["A","B"],"reclasificado_desde":null,"tareas":["T-01","T-03"]},{"correccion":"fix2: texto al día","estado":"pendiente","evidencia":"docs/PLUGIN-PANEL.md:125,245; docs/en/PLUGIN-PANEL.md:124,246","gap":"La guía del panel describe en los dos idiomas una extracción de importes y una firma de carpetas que ya no son así","grado":"Minor","id":"H3","origen":["A"],"reclasificado_desde":null,"tareas":["T-01"]},{"correccion":"fix2: texto al día y alias sin uso retirado","estado":"pendiente","evidencia":"agent-kits/shared/README.md:31; agent-kits/shared/ledger-view.py:70","gap":"El README de shared atribuye a ledger-view la función de la puerta de cierre","grado":"Minor","id":"H4","origen":["A"],"reclasificado_desde":null,"tareas":["T-01"]},{"correccion":"regla documentada en CONVENTIONS: solo se rellena la fila que conserva su identidad; se rellena a mano","estado":"deuda","evidencia":"agent-kits/shared/roadmap-sync.py (_es_fila_propia)","gap":"Si el título de la spec cambia antes de la evaluación, la fila del índice conserva sus guiones","grado":"Minor","id":"H5","origen":["B"],"reclasificado_desde":null,"tareas":["T-03"]}],"id":"R2:T-01,T-02,T-03","intento":2,"lentes":{"A":"hallazgos","B":"hallazgos","C":"no-aplica","D":"sin-hallazgos"},"registro":"revision","resultado":{"T-01":"con-hallazgos","T-02":"limpia","T-03":"limpia"},"seleccion":{"C":{"marcada":false,"motivo":"sin rutas ni patrones sensibles"},"D":{"marcada":true,"motivo":"concatenación en bucle en roadmap-sync.py:744"},"rango":"2703777..f08bd40"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Important | Introducido por el arreglo: un Important abierto deja de mostrarse si su tarea ya tenía una ronda anterior con número de intento mayor, porque el intento manda sobre el orden del ledger (B) | T-01 | pendiente: fix2: un hallazgo solo se oculta si una ronda registrada, completa y posterior en el ledger cubre su tarea; propiedad con ledgers al azar | agent-kits/shared/ledger-view.py:191-193,214-216 |
| 2 | Minor | Introducido por el arreglo: un importe único seguido de su desglose entre paréntesis se descarta como si fuera un cálculo (A, B) | T-01, T-03 | pendiente: fix2: se admite una cifra única con desglose entre paréntesis | skills/roadmap-dashboard/scripts/build_dashboard.py (estimacion_unica); skills/plugin-panel/scripts/panel_data.py:106 |
| 3 | Minor | La guía del panel describe en los dos idiomas una extracción de importes y una firma de carpetas que ya no son así (A) | T-01 | pendiente: fix2: texto al día | docs/PLUGIN-PANEL.md:125,245; docs/en/PLUGIN-PANEL.md:124,246 |
| 4 | Minor | El README de shared atribuye a ledger-view la función de la puerta de cierre (A) | T-01 | pendiente: fix2: texto al día y alias sin uso retirado | agent-kits/shared/README.md:31; agent-kits/shared/ledger-view.py:70 |
| 5 | Minor | Si el título de la spec cambia antes de la evaluación, la fila del índice conserva sus guiones (B) | T-03 | deuda aceptada: regla documentada en CONVENTIONS: solo se rellena la fila que conserva su identidad; se rellena a mano | agent-kits/shared/roadmap-sync.py (_es_fila_propia) |

Selección (`review-lens-select`, `2703777..f08bd40`): C no marcada · D marcada.
Lentes: A con hallazgos · B con hallazgos · C no aplica · D sin hallazgos. Resultado: 0 Critical, 1 Important, 4 Minor. Por tarea: T-01 con hallazgos, T-02 limpia, T-03 limpia.
<!-- fin del registro de revisión -->

## Revisión de dos lentes — intento 3: T-01, T-02 y T-03 (T-01, T-02, T-03)

**Veredicto del plugin**: limpio

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-01","T-02","T-03"],"hallazgos":[{"correccion":"deuda: lista cerrada de la forma del desglose, no más exclusiones; destino, la entrega del panel para decidir","estado":"deuda","evidencia":"skills/roadmap-dashboard/scripts/build_dashboard.py:284","gap":"Un paréntesis con un cálculo, un rango o una alternativa se acepta como desglose y da una cifra dudosa; ninguna evaluación del repositorio lo sufre","grado":"Minor","id":"H1","origen":["A","B"],"reclasificado_desde":null,"tareas":["T-01","T-03"]},{"correccion":"deuda: elegir la ronda por posición; destino, la entrega del panel para decidir","estado":"deuda","evidencia":"agent-kits/shared/ledger-view.py:188,220,256; skills/plugin-panel/assets/page-plan.js:214-215","gap":"La tarjeta atribuye un hallazgo abierto a la ronda limpia, porque la última revisión se elige por número de intento; el recuento y la lista son correctos","grado":"Minor","id":"H2","origen":["B"],"reclasificado_desde":null,"tareas":["T-01"]}],"id":"R3:T-01,T-02,T-03","intento":3,"lentes":{"A":"hallazgos","B":"hallazgos","C":"no-aplica","D":"sin-hallazgos"},"registro":"revision","resultado":{"T-01":"limpia","T-02":"limpia","T-03":"limpia"},"seleccion":{"C":{"marcada":false,"motivo":"sin rutas ni patrones sensibles"},"D":{"marcada":true,"motivo":"concatenación en bucle en roadmap-sync.py"},"rango":"2703777..815557d"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Minor | Un paréntesis con un cálculo, un rango o una alternativa se acepta como desglose y da una cifra dudosa; ninguna evaluación del repositorio lo sufre (A, B) | T-01, T-03 | deuda aceptada: deuda: lista cerrada de la forma del desglose, no más exclusiones; destino, la entrega del panel para decidir | skills/roadmap-dashboard/scripts/build_dashboard.py:284 |
| 2 | Minor | La tarjeta atribuye un hallazgo abierto a la ronda limpia, porque la última revisión se elige por número de intento; el recuento y la lista son correctos (B) | T-01 | deuda aceptada: deuda: elegir la ronda por posición; destino, la entrega del panel para decidir | agent-kits/shared/ledger-view.py:188,220,256; skills/plugin-panel/assets/page-plan.js:214-215 |

Selección (`review-lens-select`, `2703777..815557d`): C no marcada · D marcada.
Lentes: A con hallazgos · B con hallazgos · C no aplica · D sin hallazgos. Resultado: 0 Critical, 0 Important, 2 Minor. Por tarea: T-01 limpia, T-02 limpia, T-03 limpia.
<!-- fin del registro de revisión -->
