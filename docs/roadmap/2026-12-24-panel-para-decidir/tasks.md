---
tasks: panel-para-decidir
descripcion: >
  La auditoría posterior a la 5.0.0 concluye que el panel enseña inventario y casi no ayuda a decidir: no dice qué está
  bloqueado ni por qué, la página Iniciativas mide más de 34.000 píxeles y tiene casi 400 avisos de dato ausente. Con las
  cifras ya corregidas, se añade el bloqueo como dato, se callan los vacíos, se recorta lo repetido y la portada
  pasa a decir qué necesita atención.
estado: en-progreso     # borrador | en-progreso | completado | cancelado
creado: 2026-12-24
actualizado: 2026-12-24
flujo: rapido             # vía rápida de /dev-cycle: sin spec/evaluación/plan; conserva verificación + revisión de dos lentes
changelog: Changed
verificacion: obligatoria # cada `### T-XX` lleva `- **Verificación**:`; ledger-lint lo exige
test-plan: n/a (vía rápida)   # hay interfaz: las vistas tocadas se comprueban en un navegador local antes de cerrar
---

# Checklist de Tareas — panel-para-decidir (vía rápida)

| | |
|---|---|
| **Estado** | en-progreso |
| **Fecha** | 2026-12-24 |
| **Plan** | n/a — **vía rápida** (sin spec, evaluación ni plan; ledger ligero, verificación y revisión de dos lentes) |

> **⚠️ Ledger canónico de progreso.** Este fichero es la **fuente única de verdad** del avance del cambio.

- **Retro**: exenta (vía rápida)

## Fase 1 — datos: bloqueo y vacíos

**Estado**: en-revision · **Estimado**: 5h IA · **Real**: — · **Lentes**: A + B

### T-01 — Una tarea bloqueada dice desde cuándo, por qué y quién la desbloquea

- **Descripción**: El registro de tareas no tiene un campo para el bloqueo, así que el motivo acaba en `Notas`, que el panel no enseña, y la tarea sale «En marcha». Se añade el campo opcional `- **Bloqueada**: <fecha> · <motivo> · <quién la desbloquea>`, que no es un estado nuevo. Lo leen el linter, la vista de tareas, el panel y la consola; la ficha de la tarea enseña además `Notas` y dependencias.
- **Changelog**: Una tarea puede declararse bloqueada con su fecha, su motivo y quién la desbloquea, y el panel, la consola y el progreso lo muestran.
- **Estado**: en-revision
- **Tipo**: fix
- **Tiempo IA (ejec.)**: est. 2.5h · real —
- **Dependencias**: —
- **Archivos**: `agent-kits/shared/`, `agent-kits/planner/`, `agent-kits/dev-cycle/`, `agents/`, `commands/`, `skills/plugin-panel/`, `skills/roadmap-dashboard/`, `skills/adversarial-review/`, `skills/changelog-sync/`, `interop/`, `tests/`, `docs/`, `CHANGELOG.md`, `CHANGELOG.es.md`
- **Verificación**:
  - `python -m pytest -q agent-kits/shared/test_ledger_view.py agent-kits/shared/test_ledger_lint.py` → verde.
  - `python scripts/lint_plugin.py` → sin errores.

**Criterios de aceptación**

- [x] Un ledger sin el campo se lee, valida y muestra igual que antes.
- [x] Una tarea abierta con el campo sale como bloqueada, con fecha, motivo y quién la desbloquea, en el plan exportado, en la consola y en la línea de progreso.
- [x] Una tarea completada o cancelada que conserve el campo no sale como bloqueada.
- [x] Un campo mal formado da un aviso que dice cómo escribirlo y no bloquea ninguna puerta.
- [x] El motivo es texto ajeno: se escapa al pintarlo y pasa por la misma ocultación de datos sensibles que el resto de los textos del ledger.
- [x] La ficha de la tarea muestra `Notas` y dependencias cuando existen.


RED: `tests/test_panel_dice_que_esta_bloqueado.py` falló con 14 failed, 1 passed: la ficha y la tarjeta no dicen «Bloqueada desde», KeyError 'bloqueo' en el plan, la línea de progreso no nombra la tarea y el linter no avisa del campo mal escrito · 2026-12-24.

**Verificación ejecutada (2026-12-24)**:

- `python -m pytest -q agent-kits/shared/test_ledger_view.py agent-kits/shared/test_ledger_lint.py` → `45 passed in 12.49s`.
- `python scripts/lint_plugin.py` → `11 agentes · 0 errores · 0 avisos`.
- `tests/test_panel_dice_que_esta_bloqueado.py` con las suites del plan, del writer y de las cifras publicadas → `366 passed in 121.08s`.

**Notas**: `agent-kits/dev-cycle/` entra en `Archivos` porque es quien dice al orquestador qué hacer con un `BLOCKED`, y `skills/changelog-sync/`, porque guarda una copia literal del patrón de campos del ledger, que una prueba compara byte a byte. `Bloqueada` tiene un solo analizador, `ledger-lint.bloqueo()`. Un campo mal escrito en una tarea abierta se enseña con su texto, sin fecha ni responsable, además del aviso: así el bloqueo no se pierde. La cifra publicada de `skills/adversarial-review/SKILL.md` en `TOKEN-EFFICIENCY` ya no coincidía antes de esta tarea; se corrige aquí.

### T-02 — Los datos ausentes dejan de ocupar la pantalla

- **Descripción**: Cada tarjeta repite una línea por cada dato que no tiene, y la alerta «Sin estimación» sale en iniciativas cerradas, donde no hay nada que hacer. Se omite lo ausente, se resume una vez y las cerradas aparecen plegadas. Se cierran además dos deudas del panel (el desglose entre paréntesis y la ronda que nombra la tarjeta) y el recuento de canceladas en la línea de progreso.
- **Changelog**: La página de iniciativas enseña solo lo que hay: los datos ausentes se resumen una vez y las iniciativas cerradas salen plegadas.
- **Estado**: en-revision
- **Tipo**: fix
- **Tiempo IA (ejec.)**: est. 2.5h · real —
- **Dependencias**: T-01
- **Archivos**: `skills/plugin-panel/`, `skills/roadmap-dashboard/`, `tests/`, `docs/`, `CHANGELOG.md`, `CHANGELOG.es.md`, `agent-kits/shared/ledger-view.py`, `agent-kits/shared/progress-report.py`, `agent-kits/shared/`
- **Verificación**:
  - `python -m pytest -q tests -k "panel or dashboard"` → verde.

**Criterios de aceptación**

- [x] Con los datos de este repositorio, Iniciativas mide menos de 3.000 píxeles a 1280 de ancho y tiene menos de 10 avisos de dato ausente.
- [x] Un único resumen dice cuántas iniciativas no tienen el dato: lo ausente no se confunde con cero ni desaparece sin decirlo.
- [x] «Sin estimación» solo sale en iniciativas abiertas.
- [x] Las cerradas se despliegan con teclado, y buscar o filtrar las encuentra aunque estén plegadas.
- [x] El desglose del coste entre paréntesis se acepta por una forma cerrada: un cálculo, un rango o una alternativa dan guion.
- [x] La tarjeta nombra la ronda que dejó abierto el hallazgo.
- [x] La línea de progreso no cuenta las tareas canceladas.


RED: `tests/test_panel_iniciativas_calla_lo_ausente.py` falló con 32 failed, 11 passed: las tarjetas dicen «sin datos», no hay resumen, desplegable ni búsqueda, KeyError 'ronda' en el plan, 20 paréntesis que no son un desglose dan cifra y la línea de progreso cuenta las canceladas · 2026-12-24.

**Verificación ejecutada (2026-12-24)**:

- `python -m pytest -q tests -k "panel or dashboard"` (con `-n 4`) → `1501 passed, 6 skipped in 516.10s (0:08:36)`.
- `agent-kits/shared/test_roadmap_sync.py` con las suites del dashboard y las nuevas → `212 passed, 8 skipped in 68.00s`.
- Medida con `build_panel.py --project . --export` y Edge sin interfaz, a 1280 px: de 36.290 a 2.281 px de alto y de 228 a 1 aviso visible de dato ausente (64 iniciativas). A 375 px: de 42.196 a 3.516 px. Sin errores de consola.
- En el mismo navegador, solo con teclado: el desplegable se abre con Intro y se cierra con Espacio; buscar «memoria» deja 6 de 64 y filtrar por canceladas despliega la única que hay; al limpiar vuelve a plegarse.
- `estimacion_unica` sobre todas las evaluaciones de este repositorio: mismas cifras antes y después.

**Notas**: la ronda se elige por su posición en el ledger, no por el número de intento. El recuento sin canceladas vive ahora en `progress-report.py` y el panel ya no lo repite. Un ledger que solo se lee por su cabecera (muy grande) sigue dando en esa línea las cifras de su tabla, que puede incluir canceladas.

## Fase 2 — portada y páginas

**Estado**: en-revision · **Estimado**: 6h IA · **Real**: — · **Lentes**: A + B

### T-03 — La portada dice qué necesita tu atención y por qué

- **Descripción**: La portada tiene un título fijo («Todo listo para avanzar») y contadores de los que no depende ninguna decisión. Pasa a ser una lista única y ordenada: sesión que espera respuesta, tarea bloqueada, revisión con tres rondas y un hallazgo importante abierto, horas reales más de un 50 % por encima de lo estimado, y spec o evaluación pendiente de decisión. Cada fila lleva su motivo y un enlace o botón.
- **Changelog**: La portada del panel y de la consola muestra una lista única de lo que necesita tu atención, con el motivo y el acceso directo.
- **Estado**: en-revision
- **Tipo**: fix
- **Tiempo IA (ejec.)**: est. 3.5h · real —
- **Dependencias**: T-01, T-02
- **Archivos**: `skills/plugin-panel/`, `skills/roadmap-dashboard/`, `tests/`, `docs/`, `CHANGELOG.md`, `CHANGELOG.es.md`, `agent-kits/shared/`
- **Verificación**:
  - `python -m pytest -q tests -k "panel or console"` → verde.

**Criterios de aceptación**

- [x] Con un proyecto de prueba que tenga los cinco casos salen cinco filas, en un orden fijo y documentado, sin ningún clic.
- [x] Las reglas de qué necesita atención están en una sola fuente, que usan el panel exportado y la consola.
- [x] Una iniciativa cerrada o cancelada no genera filas, y una cifra sin medir no genera desvío.
- [x] Si no hay nada, dice «Nada pendiente de ti»; si una fuente no se ha podido leer, lo dice y no afirma que no haya nada.
- [x] El título fijo y los contadores sin decisión asociada desaparecen de la portada.
- [x] Se puede recorrer solo con teclado, el foco se conserva al refrescar y nada depende solo del color.

**Verificación ejecutada (2026-12-24)**:

- `python -m pytest -q tests -k "panel or console"` (con `-n 4`), primera pasada → `20 failed, 2408 passed, 7 skipped in 897.34s`: los 20 eran pruebas de lo retirado (gráfico, avance y contadores) o dobles sin el campo nuevo. Adaptadas, las suites afectadas → `393 passed, 2 skipped in 226.11s`. La pasada completa posterior está en T-04.
- `node --test tests/console-live.test.mjs tests/console-inventory.test.mjs` → `pass 98 · fail 0`.
- Edge sin interfaz, a 1280 y a 375 px, con un proyecto sintético: la copia exportada enseña 4 filas y la consola 5 (la quinta es la sesión que espera); cada enlace o botón llega a su iniciativa, tarea, plan, documento o sesión; un proyecto sin asuntos dice «Nada pendiente de ti.». Sin errores de consola ni desplazamiento horizontal.
- En el mismo navegador, solo con teclado: el tabulador llega a la primera fila, Intro abre su destino y el foco sigue en la misma fila después de varios refrescos.

**Notas**: las reglas están en `skills/plugin-panel/scripts/panel_attention.py` y su orden, en `docs/PLUGIN-PANEL.md` y su espejo. Las rondas salen de un solo punto, `ledger-view.rondas_graves`: cuenta los intentos con hallazgos desde la última revisión completa limpia que siguen en `tasks.md`; las archivadas en otro fichero no se cuentan. Sale una fila de desvío por iniciativa, no por tarea. La spec solo cuenta como pendiente mientras no haya empezado ninguna tarea. Con más de 64 iniciativas, las más antiguas no se miran y la portada no dice «Nada pendiente de ti».


RED: `tests/test_panel_portada_dice_que_necesita_tu_atencion.py` falló con 24 failed: KeyError 'atencion' en la cartera, 0 filas donde se esperaban 5 y la consola no sabe abrir el documento pendiente · 2026-12-24.

### T-04 — El panel exportado lleva solo lo que se comparte

- **Descripción**: El exportado tiene siete entradas de menú. «Agentes en vivo» no puede tener datos en una copia estática, «Diagnóstico» sin informe solo da instrucciones, el índice de planes repite Iniciativas y el catálogo repite la consola. La biblioteca de gráficos se carga también donde no hay gráficos.
- **Changelog**: El panel exportado se queda con Inicio, Iniciativas, los planes y la memoria si la hay; el catálogo se incluye solo si se pide.
- **Estado**: en-revision
- **Tipo**: fix
- **Tiempo IA (ejec.)**: est. 2.5h · real —
- **Dependencias**: T-02
- **Archivos**: `skills/plugin-panel/`, `skills/roadmap-dashboard/`, `tests/`, `docs/`, `CHANGELOG.md`, `CHANGELOG.es.md`, `commands/`, `interop/`
- **Verificación**:
  - `python -m pytest -q tests -k "panel"` → verde.
  - `python scripts/export-interop.py --check` → al día.

**Criterios de aceptación**

- [x] El menú exportado tiene cuatro entradas como mucho, y ninguna lleva a una página que no pueda tener datos.
- [x] Toda iniciativa con registro de tareas se puede abrir, aunque no tenga plan.
- [x] La opción para incluir el catálogo está documentada en los dos idiomas.
- [x] La biblioteca de gráficos solo se carga en páginas con gráficos.
- [x] El panel servido y la consola conservan sus páginas.
- [x] Exportar de nuevo sobre una carpeta antigua no deja páginas retiradas enlazadas ni borra ficheros que no haya generado el panel.

RED: `tests/test_panel_exporta_solo_lo_compartible.py` falló con 9 failed, 1 passed: el menú lleva siete entradas, un proyecto vacío exporta siete páginas, la iniciativa sin plan da KeyError en la copia y 404 en el servido, SystemExit 2 porque no hay opción para el catálogo y las páginas retiradas siguen en la carpeta · 2026-12-24.

**Verificación ejecutada (2026-12-24)**:

- `python -m pytest -q tests -k "panel"`, dentro de una pasada con `-n 4` que añade consola, dashboard, interop, documentación, red de los hooks y cifras publicadas → `5 failed, 3553 passed, 9 skipped in 1283.98s`. Cuatro fallos pedían declarar `panel_attention.py` en la prueba de codificación de consola; el quinto era un tiempo agotado de `test_project_pieces.py` con la máquina cargada. Declarado el módulo y repetidas esas pruebas → `88 passed in 62.79s`.
- `python scripts/export-interop.py --check` → `86 ficheros al día`.
- `tests/e2e/control-center.mjs` en Edge, con la consola de mentira → 8 de 9 en la primera pasada; la novena esperaba un contador retirado y pasa tras adaptarla.
- Edge sin interfaz con el proyecto sintético, exportando sobre una carpeta de siete páginas hecha por la versión anterior: desaparecen Agentes, Diagnóstico y Catálogo, se conserva un fichero ajeno, el menú pasa de 7 a 4 entradas y las 9 páginas abren sin errores de consola ni desplazamiento horizontal, a 1280 y a 375 px. Chart.js se carga en 7 de las 9, las que tienen gráficos.
- Copia de este repositorio: 3 entradas de menú, 66 páginas, ningún enlace roto, y se abren 63 de las 64 iniciativas mostradas; antes, las 28 con plan. Ocupa 2,1 MB, porque hay 35 páginas más.

**Notas**: lo que generó el panel es lo que lista `export-manifest.json` con su SHA-256; un fichero de esa lista que haya cambiado se conserva, sin enlazar, con un aviso. El catálogo (`--with-catalog`) y el diagnóstico (`--diagnostics-report`) se enlazan desde Inicio, así que el menú no pasa de cuatro. `tiene_plan` del progreso servido pasa a llamarse `tiene_pagina`, que es lo que dice. Una exportación sin `--project` ni `--with-catalog` lleva solo Inicio y avisa.
