---
tasks: panel-para-decidir
descripcion: >
  La auditoría posterior a la 5.0.0 concluye que el panel enseña inventario y casi no ayuda a decidir: no dice qué está
  bloqueado ni por qué, la página Iniciativas mide más de 34.000 píxeles y tiene casi 400 avisos de dato ausente. Con las
  cifras ya corregidas, se añade el bloqueo como dato, se callan los vacíos, se recorta lo repetido y la portada
  pasa a decir qué necesita atención.
estado: completado     # borrador | en-progreso | completado | cancelado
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
| **Estado** | completado |
| **Fecha** | 2026-12-24 |
| **Plan** | n/a — **vía rápida** (sin spec, evaluación ni plan; ledger ligero, verificación y revisión de dos lentes) |

> **⚠️ Ledger canónico de progreso.** Este fichero es la **fuente única de verdad** del avance del cambio.

- **Retro**: exenta (vía rápida)

## Fase 1 — datos: bloqueo y vacíos

**Estado**: completado · **Estimado**: 5h IA · **Real**: — · **Lentes**: A + B

### T-01 — Una tarea bloqueada dice desde cuándo, por qué y quién la desbloquea

- **Descripción**: El registro de tareas no tiene un campo para el bloqueo, así que el motivo acaba en `Notas`, que el panel no enseña, y la tarea sale «En marcha». Se añade el campo opcional `- **Bloqueada**: <fecha> · <motivo> · <quién la desbloquea>`, que no es un estado nuevo. Lo leen el linter, la vista de tareas, el panel y la consola; la ficha de la tarea enseña además `Notas` y dependencias.
- **Changelog**: Una tarea puede declararse bloqueada con su fecha, su motivo y quién la desbloquea, y el panel, la consola y el progreso lo muestran.
- **Estado**: completado
- **Cerrada**: 2026-12-24
- **Tipo**: fix
- **Tiempo IA (ejec.)**: est. 2.5h · real —
- **Dependencias**: —
- **Archivos**: `agent-kits/shared/`, `agent-kits/planner/`, `agent-kits/dev-cycle/`, `agents/`, `commands/`, `skills/plugin-panel/`, `skills/roadmap-dashboard/`, `skills/adversarial-review/`, `skills/changelog-sync/`, `interop/`, `tests/`, `docs/`, `CHANGELOG.md`, `CHANGELOG.es.md`, `agent-kits/implementer/references/classic-flow.md` (al unir gastar-menos: el formato del campo Bloqueada pasa del núcleo del implementer a su flujo sin encargo)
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


RED: `tests/test_panel_dice_que_esta_bloqueado.py` falló con revisión 1: 4 failed, 16 passed: queda a la vista un trozo del secreto o del correo que cae en el corte, la línea enseña «password=S…», resume no dice «y 5 más» y leer unas notas copia 10.000 líneas · 2026-12-24.

**Corrección de la revisión 1 (2026-12-24)**:

- `tests/test_panel_dice_que_esta_bloqueado.py`, `tests/test_panel_iniciativas_calla_lo_ausente.py`, `tests/test_no_real_ledger_coupling.py` y las suites de `ledger-view`, `ledger-lint` y `roadmap-sync` → `289 passed, 8 skipped in 159.06s`.
- `python scripts/lint_plugin.py` → `11 agentes · 0 errores · 0 avisos`; `python scripts/export-interop.py --check` → `86 ficheros al día`.
- Las 82 suites que usan los ficheros tocados → `5 failed, 4197 passed, 22 skipped in 1943.77s`. Una era una prueba nueva de T-02 que leía ledgers reales: se cambió por una sintética y pasa. Las otras cuatro no las causa esta corrección: dos de `test_hook_network_egress.py` (fallan igual con el `progress-report.py` anterior; `roadmap-sync.py` cita `build_dashboard.py`) y, por el texto añadido al declarar el bloqueo, `test_dev_cycle_split.py` (huella de un párrafo) y `test_repo_rules_out_of_agents.py` (3.465 caracteres menos de los 3.500 pedidos).

El motivo, el responsable y las notas viajan enteros hasta el saneador del panel, que oculta y después recorta. La línea de progreso usa `journal.public_text`. El recuento sale de `bloqueadas_total`.

### T-02 — Los datos ausentes dejan de ocupar la pantalla

- **Descripción**: Cada tarjeta repite una línea por cada dato que no tiene, y la alerta «Sin estimación» sale en iniciativas cerradas, donde no hay nada que hacer. Se omite lo ausente, se resume una vez y las cerradas aparecen plegadas. Se cierran además dos deudas del panel (el desglose entre paréntesis y la ronda que nombra la tarjeta) y el recuento de canceladas en la línea de progreso.
- **Changelog**: La página de iniciativas enseña solo lo que hay: los datos ausentes se resumen una vez y las iniciativas cerradas salen plegadas.
- **Estado**: completado
- **Cerrada**: 2026-12-24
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


RED: `tests/test_panel_iniciativas_calla_lo_ausente.py` falló con revisión 1: 13 failed, 58 passed: TimeoutExpired a los 30 s con textos dentro del tope, «40 h (60 horas)» y otras 4 alternativas dan cifra, 4 desgloses que cuadran dan guion y hooks-runtime dice fase 1 en lugar de 2 · 2026-12-24.

**Corrección de la revisión 1 (2026-12-24)**:

- `python -m pytest -q tests -k "panel or dashboard"` (con `-n 4`) → `1533 passed, 6 skipped in 785.29s (0:13:05)`.
- Cifras de las evaluaciones, comparadas con `057f8d3`: 124 comparadas, 0 distintas. Línea de progreso: 81 ledgers, 6 con canceladas y solo esos 6 distintos.

Garantía del paréntesis: da cifra solo si sus cantidades suman el total (con su margen y el redondeo) o si es el valor anterior; ninguna redacción lo sustituye. Se retira la gramática de roles. En las pruebas, el ejemplo `120 h (97 h base +20 %; antes 104,4 h)`, que no cuadra, pasa a `116,4 h`, que es lo que dice la evaluación real.

## Fase 2 — portada y páginas

**Estado**: completado · **Estimado**: 6h IA · **Real**: — · **Lentes**: A + B

### T-03 — La portada dice qué necesita tu atención y por qué

- **Descripción**: La portada tiene un título fijo («Todo listo para avanzar») y contadores de los que no depende ninguna decisión. Pasa a ser una lista única y ordenada: sesión que espera respuesta, tarea bloqueada, revisión con tres rondas y un hallazgo importante abierto, horas reales más de un 50 % por encima de lo estimado, y spec o evaluación pendiente de decisión. Cada fila lleva su motivo y un enlace o botón.
- **Changelog**: La portada del panel y de la consola muestra una lista única de lo que necesita tu atención, con el motivo y el acceso directo.
- **Estado**: completado
- **Cerrada**: 2026-12-24
- **Tipo**: fix
- **Tiempo IA (ejec.)**: est. 3.5h · real —
- **Dependencias**: T-01, T-02
- **Archivos**: `skills/plugin-panel/`, `skills/roadmap-dashboard/`, `tests/`, `docs/`, `CHANGELOG.md`, `CHANGELOG.es.md`, `agent-kits/shared/`, `output/pdf/**` (manuales regenerados al unir gastar-menos, porque cambia la guía del panel), `agent-kits/shared/test_rondas_de_la_portada.py`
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

RED: `agent-kits/shared/test_rondas_de_la_portada.py` falló con 3 failed, 1 passed (revisión de la unión con gastar-menos): `3 == 2` con la tercera revisión en marcha, `1 == 0` con el OK ya dado y `4 == 1` con rondas archivadas ilegibles · 2026-12-24.

GREEN: las cuatro pruebas pasan con el arreglo; la revisión en marcha y las archivadas ilegibles no cuentan · 2026-12-24.

**Notas**: las reglas están en `skills/plugin-panel/scripts/panel_attention.py` y su orden, en `docs/PLUGIN-PANEL.md` y su espejo. Las rondas salen de un solo punto, `ledger-view.rondas_graves`: son las del tope que aplica `ledger-write.py` (desde la última limpia o el último OK citado, también las archivadas que conservan su cuenta), sin la revisión en marcha ni las que no se pueden leer. Sale una fila de desvío por iniciativa, no por tarea. La spec solo cuenta como pendiente mientras no haya empezado ninguna tarea. Con más de 64 iniciativas se listan 64, las abiertas primero, y se conoce la situación de todas; solo por encima de 128 carpetas quedan algunas sin mirar, y entonces la portada no dice «Nada pendiente de ti».


RED: `tests/test_panel_portada_dice_que_necesita_tu_atencion.py` falló con 24 failed: KeyError 'atencion' en la cartera, 0 filas donde se esperaban 5 y la consola no sabe abrir el documento pendiente · 2026-12-24.

**Garantías de la corrección de la revisión 1 (2026-12-24)**, escritas antes de tocar el código. El hallazgo 10 está rebatido.

- **Lo que no se sabe se dice** (1, 3, 6 y 8): «Nada pendiente de ti» exige haber leído la situación de todas las iniciativas del escaneo y la última lectura. Con cualquier fuente caída, recortada, no reconocida u omitida, o sale su fila o no sale esa frase. Lo decide siempre `panel_attention.py`.
- **Una iniciativa no tapa a las demás** (2): lo que falle al leer o presentar una cuenta como esa iniciativa sin leer, y el resto sale igual en la cartera, la copia exportada y la consola.
- **La situación no depende de la lista** (3): el tope de 64 decide qué se lista, con las abiertas primero, y no lo que se sabe. Una carpeta que no es una iniciativa no cuenta.
- **Ocultar, recortar y medir, en ese orden** (5 y 12): un solo punto publica la cartera y ningún texto se corta antes de pasar por él.
- **Lo pintado no engaña** (7 y 9): un sondeo fallido cambia la frase y conserva filas y foco; una fila solo abre lo suyo si la persona sigue en el sitio al que llevaba.


RED: `tests/test_panel_portada_no_calla_lo_que_no_sabe.py` falló con revisión 1: 60 failed, 81 passed: con horas desmesuradas no hay cartera (InvalidOperation), con 70 cerradas la portada no llega a decir que no hay nada, un recálculo fallido lo sigue diciendo y la consola borra las filas · 2026-12-24.

**Corrección de la revisión 1 (2026-12-24)**. Los once hallazgos vigentes son ciertos; ninguno se rebate. En la misma clase se corrigió además que el panel servido vigilaba las 128 carpetas más antiguas y no las que enseña.

- `python -m pytest -q tests -k "panel or console"` (con `-n 4`) → `1 failed, 2609 passed, 7 skipped in 1248.96s`. El fallo es el plazo de `test_project_pieces.py`, ya visto en T-04 con la máquina cargada; repetido solo → `1 passed in 25.55s`. Las 141 pruebas nuevas van dentro.
- `node --test tests/console-live.test.mjs tests/console-inventory.test.mjs` → 98 de 98.
- Edge sin interfaz, dos proyectos de mentira de 72 y 70 iniciativas, a 1280 y 375 px: 32 vistas exportadas, servidas y de consola sin errores ni desplazamiento horizontal. Con el sondeo cortado, la consola conserva 6 filas y el foco y solo cambia la frase; al volver la red, la frase se recupera.
- Coste en este repositorio (82 iniciativas), con la máquina cargada: mirar las 18 que antes no se miraban añade 307 ms de mediana (de 1.971 a 2.218 ms), por encima de los 75–141 ms que estimó la revisión. Es abrir sus ficheros, a unos 14 ms cada uno en ese momento; la consola y el panel servido lo hacen en segundo plano.
- Pruebas adaptadas: cuatro comprobaban el tope anterior (las 64 más nuevas) y dos medían los 64 KiB antes de recortar.

**Garantías de la corrección de la revisión 2 (2026-12-24)**, escritas antes de tocar el código. Los cuatro hallazgos son ciertos.

- **Una sola partición** (1): cada nombre de `docs/roadmap` es un fichero, según el tipo que da el propio listado, o una carpeta; y cada carpeta se escanea o cuenta como sin mirar. El nombre no decide nada. Vale también dentro del escaneo: una carpeta que el listado da y luego no se puede abrir cuenta como sin leer, y el progreso servido deja de descartar nombres con punto.
- **Medir es lo último** (2): toda respuesta de la cartera, también la caducada y la de la consola con sus sesiones, sale del mismo ajuste de tamaño y después solo se codifica.
- **Un solo punto de limpieza** (3): toda fila de la portada se construye en una función, que quita los controles antes de ocultar y recortar.
- **Un fallo no es una lista vacía** (4): sin lectura nueva, el recuadro de planes conserva la última y dice que falló; sin ninguna, dice si se está leyendo o si no se pudo.


RED: `tests/test_panel_portada_no_calla_lo_que_no_sabe.py` falló con revisión 2: 21 failed, 21 passed: con más carpetas que el escaneo «Nada pendiente de ti» calla las que llevan un punto y, dentro de él, las que acaban en punto o espacio; 65.652 bytes en la respuesta caducada, U+202E en la portada y el recuadro de planes vacío tras un sondeo fallido · 2026-12-24.

**Corrección de la revisión 2 (2026-12-24)**. Por debajo de 128 carpetas también se callaba algo: Windows no abre un nombre acabado en punto o espacio, y el progreso servido descartaba los nombres con punto. Las dos cosas entran en la misma partición.

- Portada, exportado, `test_panel_data`, `test_console_service`, roadmaps grandes, servidor y `test_local_read` (con `-n 3`) → `535 passed, 8 skipped, 15 errors in 714.81s`. Los 15 errores son de `test_local_read` y los provocó una opción de limpieza de temporales puesta para ahorrar disco; repetido sin ella → `70 passed, 5 skipped in 6.72s`.
- Red de los hooks, cifras publicadas, documentación y las demás páginas del panel → `1261 passed, 1 skipped in 549.45s`.
- `node --test tests/console-live.test.mjs tests/console-inventory.test.mjs` → 98 de 98.
- `tests/e2e/control-center.mjs` en Edge, con la consola de mentira → 7 de 9 a la vez que las suites (un tiempo agotado y un nodo que se repintó); los dos, repetidos solos → 2 de 2.

### T-04 — El panel exportado lleva solo lo que se comparte

- **Descripción**: El exportado tiene siete entradas de menú. «Agentes en vivo» no puede tener datos en una copia estática, «Diagnóstico» sin informe solo da instrucciones, el índice de planes repite Iniciativas y el catálogo repite la consola. La biblioteca de gráficos se carga también donde no hay gráficos.
- **Changelog**: El panel exportado se queda con Inicio, Iniciativas, los planes y la memoria si la hay; el catálogo se incluye solo si se pide.
- **Estado**: completado
- **Cerrada**: 2026-12-24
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

**Garantías de la corrección de la revisión 1 (2026-12-24)**, escritas antes de tocar el código:

- **Toda iniciativa abierta con tareas tiene su página** (4), esté o no entre las 64 de la lista, y cada sitio que lista planes dice cuántas cerradas quedan fuera.
- **Lo que el panel generó y sigue en la carpeta sigue en su manifiesto** (11): se vuelve a intentar borrar en cada exportación y el aviso dice por qué no se pudo.

**Verificación ejecutada (2026-12-24)**:

- `python -m pytest -q tests -k "panel"`, dentro de una pasada con `-n 4` que añade consola, dashboard, interop, documentación, red de los hooks y cifras publicadas → `5 failed, 3553 passed, 9 skipped in 1283.98s`. Cuatro fallos pedían declarar `panel_attention.py` en la prueba de codificación de consola; el quinto era un tiempo agotado de `test_project_pieces.py` con la máquina cargada. Declarado el módulo y repetidas esas pruebas → `88 passed in 62.79s`.
- `python scripts/export-interop.py --check` → `86 ficheros al día`.
- `tests/e2e/control-center.mjs` en Edge, con la consola de mentira → 8 de 9 en la primera pasada; la novena esperaba un contador retirado y pasa tras adaptarla.
- Edge sin interfaz con el proyecto sintético, exportando sobre una carpeta de siete páginas hecha por la versión anterior: desaparecen Agentes, Diagnóstico y Catálogo, se conserva un fichero ajeno, el menú pasa de 7 a 4 entradas y las 9 páginas abren sin errores de consola ni desplazamiento horizontal, a 1280 y a 375 px. Chart.js se carga en 7 de las 9, las que tienen gráficos.
- Copia de este repositorio: 3 entradas de menú, 66 páginas, ningún enlace roto, y se abren 63 de las 64 iniciativas mostradas; antes, las 28 con plan. Ocupa 2,1 MB, porque hay 35 páginas más.

**Notas**: lo que generó el panel es lo que lista `export-manifest.json` con su SHA-256; un fichero de esa lista que haya cambiado se conserva, sin enlazar, con un aviso. El catálogo (`--with-catalog`) y el diagnóstico (`--diagnostics-report`) se enlazan desde Inicio, así que el menú no pasa de cuatro. `tiene_plan` del progreso servido pasa a llamarse `tiene_pagina`, que es lo que dice. Una exportación sin `--project` ni `--with-catalog` lleva solo Inicio y avisa.


RED: `tests/test_panel_portada_no_calla_lo_que_no_sabe.py` falló con revisión 1: la abierta que no cabe entre las 64 no tiene página, plan.html no dice cuántas quedan fuera y la página que no se pudo borrar sale del manifiesto · 2026-12-24.

**Corrección de la revisión 1 (2026-12-24)**: salidas y medidas, en T-03. Una abierta con tareas que no cabe entre las 64 tiene su página en la copia y en el servido, `plan.html` dice cuántas cerradas quedan fuera, y lo retirado que no se pudo borrar sigue en `export-manifest.json` con `retirado: true` hasta que desaparece.

## Revisión de dos lentes — intento 1: T-01 y T-02 (T-01, T-02)

**Veredicto del plugin**: gaps (T-02)

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-01","T-02"],"hallazgos":[{"correccion":"tiempo lineal para todo texto dentro del tope, con prueba de plazo","estado":"pendiente","evidencia":"skills/roadmap-dashboard/scripts/build_dashboard.py:294-302; doce sumandos superan los 35 segundos","gap":"Leer un desglose con muchas sumas tarda de forma exponencial y cuelga la sincronización del índice","grado":"Important","id":"H1","origen":["B","D"],"reclasificado_desde":null,"tareas":["T-02"]},{"correccion":"aceptar el desglose solo si sus cantidades cuadran con el total, no por su forma","estado":"pendiente","evidencia":"skills/roadmap-dashboard/scripts/build_dashboard.py:291,301","gap":"Una alternativa sola entre paréntesis sigue dando cifra, contra el criterio quinto","grado":"Important","id":"H2","origen":["A"],"reclasificado_desde":null,"tareas":["T-02"]},{"correccion":"ocultar siempre antes de recortar","estado":"pendiente","evidencia":"agent-kits/shared/progress-report.py:176,178; agent-kits/shared/ledger-view.py:169","gap":"El motivo y el responsable del bloqueo se recortan antes de ocultar datos sensibles y puede quedar un trozo a la vista","grado":"Minor","id":"H3","origen":["B"],"reclasificado_desde":null,"tareas":["T-01"]},{"correccion":"el número sale del total","estado":"pendiente","evidencia":"agent-kits/shared/progress-report.py:179,700","gap":"La retoma cuenta las bloqueadas sobre una lista ya recortada a cuatro","grado":"Minor","id":"H4","origen":["B"],"reclasificado_desde":null,"tareas":["T-01"]},{"correccion":"sin canceladas, la misma fase que antes","estado":"pendiente","evidencia":"agent-kits/shared/progress-report.py:129-131","gap":"La línea de progreso retrocede de fase en ledgers sin canceladas cuando la fase siguiente no tiene tareas","grado":"Minor","id":"H5","origen":["B"],"reclasificado_desde":null,"tareas":["T-02"]},{"correccion":"recorrer cada línea una sola vez","estado":"pendiente","evidencia":"agent-kits/shared/ledger-lint.py:1484","gap":"Leer las notas copia el resto del ledger por cada tarea y el coste es cuadrático","grado":"Minor","id":"H6","origen":["D"],"reclasificado_desde":null,"tareas":["T-01"]},{"correccion":"decir qué se oculta en cada sitio, o sanear también la línea","estado":"pendiente","evidencia":"docs/PLUGIN-PANEL.md:170-171 y su espejo inglés","gap":"La guía deja entender que la línea de progreso pasa por el saneador del panel","grado":"Minor","id":"H7","origen":["A"],"reclasificado_desde":null,"tareas":["T-01"]}],"id":"R1:T-01,T-02","intento":1,"lentes":{"A":"hallazgos","B":"hallazgos","C":"no-aplica","D":"hallazgos"},"registro":"revision","resultado":{"T-01":"limpia","T-02":"con-hallazgos"},"seleccion":{"C":{"marcada":false,"motivo":"sin rutas ni patrones sensibles"},"D":{"marcada":true,"motivo":"ruta progress-report.py"},"rango":"057f8d3..8f70265"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Important | Leer un desglose con muchas sumas tarda de forma exponencial y cuelga la sincronización del índice (B, D) | T-02 | pendiente: tiempo lineal para todo texto dentro del tope, con prueba de plazo | skills/roadmap-dashboard/scripts/build_dashboard.py:294-302; doce sumandos superan los 35 segundos |
| 2 | Important | Una alternativa sola entre paréntesis sigue dando cifra, contra el criterio quinto (A) | T-02 | pendiente: aceptar el desglose solo si sus cantidades cuadran con el total, no por su forma | skills/roadmap-dashboard/scripts/build_dashboard.py:291,301 |
| 3 | Minor | El motivo y el responsable del bloqueo se recortan antes de ocultar datos sensibles y puede quedar un trozo a la vista (B) | T-01 | pendiente: ocultar siempre antes de recortar | agent-kits/shared/progress-report.py:176,178; agent-kits/shared/ledger-view.py:169 |
| 4 | Minor | La retoma cuenta las bloqueadas sobre una lista ya recortada a cuatro (B) | T-01 | pendiente: el número sale del total | agent-kits/shared/progress-report.py:179,700 |
| 5 | Minor | La línea de progreso retrocede de fase en ledgers sin canceladas cuando la fase siguiente no tiene tareas (B) | T-02 | pendiente: sin canceladas, la misma fase que antes | agent-kits/shared/progress-report.py:129-131 |
| 6 | Minor | Leer las notas copia el resto del ledger por cada tarea y el coste es cuadrático (D) | T-01 | pendiente: recorrer cada línea una sola vez | agent-kits/shared/ledger-lint.py:1484 |
| 7 | Minor | La guía deja entender que la línea de progreso pasa por el saneador del panel (A) | T-01 | pendiente: decir qué se oculta en cada sitio, o sanear también la línea | docs/PLUGIN-PANEL.md:170-171 y su espejo inglés |

Selección (`review-lens-select`, `057f8d3..8f70265`): C no marcada · D marcada.
Lentes: A con hallazgos · B con hallazgos · C no aplica · D con hallazgos. Resultado: 0 Critical, 2 Important, 5 Minor. Por tarea: T-01 limpia, T-02 con hallazgos.
<!-- fin del registro de revisión -->

## Revisión de dos lentes — intento 2: T-01 y T-02 (T-01, T-02)

**Veredicto del plugin**: limpio

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-01","T-02"],"hallazgos":[{"correccion":"el margen implícito solo vale si «base» es el papel de la cantidad, y la tolerancia se acota en proporción al total","estado":"deuda","evidencia":"skills/roadmap-dashboard/scripts/build_dashboard.py:315,318","gap":"El margen del 20 % y el redondeo dejan pasar alguna alternativa verosímil en totales pequeños; la cifra que sale es siempre el total escrito","grado":"Minor","id":"H1","origen":["A"],"reclasificado_desde":null,"tareas":["T-02"]}],"id":"R2:T-01,T-02","intento":2,"lentes":{"A":"hallazgos","B":"sin-hallazgos","C":"sin-hallazgos","D":"sin-hallazgos"},"registro":"revision","resultado":{"T-01":"limpia","T-02":"limpia"},"seleccion":{"C":{"marcada":true,"motivo":"texto ajeno en páginas, identificadores y línea de progreso"},"D":{"marcada":true,"motivo":"lectura de cartera y línea de progreso en cada sondeo"},"rango":"057f8d3..ceefbb8"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Minor | El margen del 20 % y el redondeo dejan pasar alguna alternativa verosímil en totales pequeños; la cifra que sale es siempre el total escrito (A) | T-02 | deuda aceptada: el margen implícito solo vale si «base» es el papel de la cantidad, y la tolerancia se acota en proporción al total | skills/roadmap-dashboard/scripts/build_dashboard.py:315,318 |

Selección (`review-lens-select`, `057f8d3..ceefbb8`): C marcada · D marcada.
Lentes: A con hallazgos · B sin hallazgos · C sin hallazgos · D sin hallazgos. Resultado: 0 Critical, 0 Important, 1 Minor. Por tarea: T-01 limpia, T-02 limpia.
<!-- fin del registro de revisión -->

## Revisión de dos lentes — intento 1: T-03 y T-04 (T-03, T-04)

**Veredicto del plugin**: gaps (T-03, T-04)

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-03","T-04"],"hallazgos":[{"correccion":"una respuesta que no viene de la última lectura nunca se da por completa, y lo decide el módulo de reglas","estado":"pendiente","evidencia":"skills/plugin-panel/scripts/panel_data.py:1892-1901; skills/plugin-panel/assets/page-inicio.js:70","gap":"El panel servido sigue diciendo «Nada pendiente de ti» cuando falla el recálculo de la cartera","grado":"Important","id":"H1","origen":["B"],"reclasificado_desde":null,"tareas":["T-03"]},{"correccion":"ningún contenido de una iniciativa impide mostrar las demás; la que falle cuenta como no leída entera","estado":"pendiente","evidencia":"skills/plugin-panel/scripts/panel_attention.py:52,76-77; skills/plugin-panel/scripts/panel_data.py:394","gap":"Una sola cifra de horas desmesurada deja sin panel a todo el proyecto","grado":"Important","id":"H2","origen":["B"],"reclasificado_desde":null,"tareas":["T-03"]},{"correccion":"la atención conoce la situación de todas las iniciativas del escaneo: una cerrada fuera de la lista no resta completitud y una abierta genera sus filas","estado":"pendiente","evidencia":"skills/plugin-panel/scripts/panel_data.py:441-446,398-403; skills/plugin-panel/scripts/panel_attention.py:144","gap":"Con más de 64 iniciativas la portada nunca dice «Nada pendiente de ti» y calla una tarea bloqueada antigua","grado":"Important","id":"H3","origen":["A"],"reclasificado_desde":null,"tareas":["T-03"]},{"correccion":"ninguna iniciativa abierta con tareas queda sin página, y donde se listan planes se dice cuántas quedan fuera","estado":"pendiente","evidencia":"skills/plugin-panel/scripts/panel_data.py:441-446; skills/plugin-panel/scripts/build_panel.py:887,922-931","gap":"Por encima de 64 iniciativas, una abierta con registro de tareas puede quedarse sin página y el recorte no se dice donde se listan los planes","grado":"Important","id":"H4","origen":["A"],"reclasificado_desde":null,"tareas":["T-04"]},{"correccion":"el tamaño se mide sobre lo que se publica, ya oculto y recortado","estado":"pendiente","evidencia":"skills/plugin-panel/scripts/panel_data.py:400-402,504-506; skills/plugin-panel/scripts/panel_attention.py:57","gap":"Los motivos largos se miden sin recortar y vacían la cartera, con un motivo falso","grado":"Minor","id":"H5","origen":["A","B"],"reclasificado_desde":null,"tareas":["T-03"]},{"correccion":"lo que no se reconoce o se omite cuenta como sin leer, y cancelar no es empezar","estado":"pendiente","evidencia":"skills/plugin-panel/scripts/panel_attention.py:98-101,108","gap":"Un estado de evaluación no reconocido, una tarea cancelada que cuenta como empezada y un id de cinco cifras callan algo y dicen «Nada pendiente de ti»","grado":"Minor","id":"H6","origen":["A","B"],"reclasificado_desde":null,"tareas":["T-03"]},{"correccion":"conservar las últimas filas y el foco, y cambiar solo la frase","estado":"pendiente","evidencia":"skills/plugin-panel/assets/console-context.js:93","gap":"En la consola, un sondeo que falla borra la lista de asuntos","grado":"Minor","id":"H7","origen":["B"],"reclasificado_desde":null,"tareas":["T-03"]},{"correccion":"distinguir calculando de falló","estado":"pendiente","evidencia":"skills/plugin-panel/scripts/panel_attention.py:165","gap":"Si la primera lectura de la consola falla, dice que se está leyendo todavía","grado":"Minor","id":"H8","origen":["B"],"reclasificado_desde":null,"tareas":["T-03"]},{"correccion":"abrir solo si proyecto, vista e iniciativa siguen siendo los pulsados","estado":"pendiente","evidencia":"skills/plugin-panel/assets/console-context.js:35","gap":"Pulsar una fila y cambiar de vista durante la carga abre la ficha de otra iniciativa","grado":"Minor","id":"H9","origen":["B"],"reclasificado_desde":null,"tareas":["T-03"]},{"correccion":"ninguna","estado":"rebatido","evidencia":"rebatido: el orden es fijo y está documentado en las dos guías, y la frase dice el total real; skills/plugin-panel/scripts/panel_attention.py con_sesiones","gap":"Las sesiones pueden ocupar las 20 filas","grado":"Minor","id":"H10","origen":["B"],"reclasificado_desde":null,"tareas":["T-03"]},{"correccion":"seguir listando lo generado que aún exista, reintentar y dar el motivo real","estado":"pendiente","evidencia":"skills/plugin-panel/scripts/panel_pages.py:403-408","gap":"Una página retirada que no se pudo borrar sale del manifiesto y queda para siempre en la copia, con un motivo falso","grado":"Minor","id":"H11","origen":["B"],"reclasificado_desde":null,"tareas":["T-04"]},{"correccion":"ocultar siempre antes de recortar","estado":"pendiente","evidencia":"skills/plugin-panel/scripts/panel_data.py _fila_base","gap":"El título de la iniciativa se corta antes de ocultar datos sensibles; es previo, pero ahora también sale en la portada","grado":"Minor","id":"H12","origen":["C"],"reclasificado_desde":null,"tareas":["T-03"]}],"id":"R1:T-03,T-04","intento":1,"lentes":{"A":"hallazgos","B":"hallazgos","C":"hallazgos","D":"sin-hallazgos"},"registro":"revision","resultado":{"T-03":"con-hallazgos","T-04":"con-hallazgos"},"seleccion":{"C":{"marcada":true,"motivo":"borrado de ficheros exportados y texto ajeno en la portada"},"D":{"marcada":true,"motivo":"exportación, cartera y sondeo de la consola"},"rango":"922beee..9f2ffdb"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Important | El panel servido sigue diciendo «Nada pendiente de ti» cuando falla el recálculo de la cartera (B) | T-03 | pendiente: una respuesta que no viene de la última lectura nunca se da por completa, y lo decide el módulo de reglas | skills/plugin-panel/scripts/panel_data.py:1892-1901; skills/plugin-panel/assets/page-inicio.js:70 |
| 2 | Important | Una sola cifra de horas desmesurada deja sin panel a todo el proyecto (B) | T-03 | pendiente: ningún contenido de una iniciativa impide mostrar las demás; la que falle cuenta como no leída entera | skills/plugin-panel/scripts/panel_attention.py:52,76-77; skills/plugin-panel/scripts/panel_data.py:394 |
| 3 | Important | Con más de 64 iniciativas la portada nunca dice «Nada pendiente de ti» y calla una tarea bloqueada antigua (A) | T-03 | pendiente: la atención conoce la situación de todas las iniciativas del escaneo: una cerrada fuera de la lista no resta completitud y una abierta genera sus filas | skills/plugin-panel/scripts/panel_data.py:441-446,398-403; skills/plugin-panel/scripts/panel_attention.py:144 |
| 4 | Important | Por encima de 64 iniciativas, una abierta con registro de tareas puede quedarse sin página y el recorte no se dice donde se listan los planes (A) | T-04 | pendiente: ninguna iniciativa abierta con tareas queda sin página, y donde se listan planes se dice cuántas quedan fuera | skills/plugin-panel/scripts/panel_data.py:441-446; skills/plugin-panel/scripts/build_panel.py:887,922-931 |
| 5 | Minor | Los motivos largos se miden sin recortar y vacían la cartera, con un motivo falso (A, B) | T-03 | pendiente: el tamaño se mide sobre lo que se publica, ya oculto y recortado | skills/plugin-panel/scripts/panel_data.py:400-402,504-506; skills/plugin-panel/scripts/panel_attention.py:57 |
| 6 | Minor | Un estado de evaluación no reconocido, una tarea cancelada que cuenta como empezada y un id de cinco cifras callan algo y dicen «Nada pendiente de ti» (A, B) | T-03 | pendiente: lo que no se reconoce o se omite cuenta como sin leer, y cancelar no es empezar | skills/plugin-panel/scripts/panel_attention.py:98-101,108 |
| 7 | Minor | En la consola, un sondeo que falla borra la lista de asuntos (B) | T-03 | pendiente: conservar las últimas filas y el foco, y cambiar solo la frase | skills/plugin-panel/assets/console-context.js:93 |
| 8 | Minor | Si la primera lectura de la consola falla, dice que se está leyendo todavía (B) | T-03 | pendiente: distinguir calculando de falló | skills/plugin-panel/scripts/panel_attention.py:165 |
| 9 | Minor | Pulsar una fila y cambiar de vista durante la carga abre la ficha de otra iniciativa (B) | T-03 | pendiente: abrir solo si proyecto, vista e iniciativa siguen siendo los pulsados | skills/plugin-panel/assets/console-context.js:35 |
| 10 | Minor | Las sesiones pueden ocupar las 20 filas (B) | T-03 | descartado (rebatido): ninguna | rebatido: el orden es fijo y está documentado en las dos guías, y la frase dice el total real; skills/plugin-panel/scripts/panel_attention.py con_sesiones |
| 11 | Minor | Una página retirada que no se pudo borrar sale del manifiesto y queda para siempre en la copia, con un motivo falso (B) | T-04 | pendiente: seguir listando lo generado que aún exista, reintentar y dar el motivo real | skills/plugin-panel/scripts/panel_pages.py:403-408 |
| 12 | Minor | El título de la iniciativa se corta antes de ocultar datos sensibles; es previo, pero ahora también sale en la portada (C) | T-03 | pendiente: ocultar siempre antes de recortar | skills/plugin-panel/scripts/panel_data.py _fila_base |

Selección (`review-lens-select`, `922beee..9f2ffdb`): C marcada · D marcada.
Lentes: A con hallazgos · B con hallazgos · C con hallazgos · D sin hallazgos. Resultado: 0 Critical, 4 Important, 8 Minor. Por tarea: T-03 con hallazgos, T-04 con hallazgos.
<!-- fin del registro de revisión -->

## Revisión de dos lentes — intento 2: T-03 y T-04 (T-03, T-04)

**Veredicto del plugin**: gaps (T-03)

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-03","T-04"],"hallazgos":[{"correccion":"todo nombre fuera del escaneo cuenta como sin mirar salvo que el propio listado diga que es un fichero","estado":"pendiente","evidencia":"skills/plugin-panel/scripts/panel_data.py:549-550; 2025-01-01-kairos-5.0.0 con una tarea bloqueada","gap":"Con más de 128 carpetas, una con un punto en el nombre no se mira ni se cuenta, y la portada dice «Nada pendiente de ti»","grado":"Important","id":"H1","origen":["A","B"],"reclasificado_desde":null,"tareas":["T-03"]},{"correccion":"medir siempre lo último que se envía, o reservar ese margen al publicar","estado":"pendiente","evidencia":"skills/plugin-panel/scripts/panel_data.py:1974,1993; 65.607 bytes con tope 65.536","gap":"La respuesta caducada no se vuelve a medir y puede pasar de 64 KiB","grado":"Minor","id":"H2","origen":["B"],"reclasificado_desde":null,"tareas":["T-03"]},{"correccion":"los textos de la portada pasan por el mismo limpiador que los del plan, en un solo punto","estado":"pendiente","evidencia":"skills/plugin-panel/scripts/panel_attention.py:59-65,72","gap":"Los caracteres de control y de inversión de texto del ledger llegan a la portada; es previo","grado":"Minor","id":"H3","origen":["C"],"reclasificado_desde":null,"tareas":["T-03"]},{"correccion":"conservar lo último leído y decir que falló la lectura","estado":"pendiente","evidencia":"skills/plugin-panel/assets/console-context.js, overview; leído, sin ejecutar","gap":"En la consola, un sondeo que falla vacía el recuadro de planes y lo presenta como si no hubiera ninguno; es previo","grado":"Minor","id":"H4","origen":["B"],"reclasificado_desde":null,"tareas":["T-03"]}],"id":"R2:T-03,T-04","intento":2,"lentes":{"A":"hallazgos","B":"hallazgos","C":"hallazgos","D":"sin-hallazgos"},"registro":"revision","resultado":{"T-03":"con-hallazgos","T-04":"limpia"},"seleccion":{"C":{"marcada":true,"motivo":"borrado de ficheros exportados y texto ajeno en la portada"},"D":{"marcada":true,"motivo":"más carpetas leídas en cada cartera"},"rango":"6bda118..a511861"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Important | Con más de 128 carpetas, una con un punto en el nombre no se mira ni se cuenta, y la portada dice «Nada pendiente de ti» (A, B) | T-03 | pendiente: todo nombre fuera del escaneo cuenta como sin mirar salvo que el propio listado diga que es un fichero | skills/plugin-panel/scripts/panel_data.py:549-550; 2025-01-01-kairos-5.0.0 con una tarea bloqueada |
| 2 | Minor | La respuesta caducada no se vuelve a medir y puede pasar de 64 KiB (B) | T-03 | pendiente: medir siempre lo último que se envía, o reservar ese margen al publicar | skills/plugin-panel/scripts/panel_data.py:1974,1993; 65.607 bytes con tope 65.536 |
| 3 | Minor | Los caracteres de control y de inversión de texto del ledger llegan a la portada; es previo (C) | T-03 | pendiente: los textos de la portada pasan por el mismo limpiador que los del plan, en un solo punto | skills/plugin-panel/scripts/panel_attention.py:59-65,72 |
| 4 | Minor | En la consola, un sondeo que falla vacía el recuadro de planes y lo presenta como si no hubiera ninguno; es previo (B) | T-03 | pendiente: conservar lo último leído y decir que falló la lectura | skills/plugin-panel/assets/console-context.js, overview; leído, sin ejecutar |

Selección (`review-lens-select`, `6bda118..a511861`): C marcada · D marcada.
Lentes: A con hallazgos · B con hallazgos · C con hallazgos · D sin hallazgos. Resultado: 0 Critical, 1 Important, 3 Minor. Por tarea: T-03 con hallazgos, T-04 limpia.
<!-- fin del registro de revisión -->

## Revisión de dos lentes — intento 3: T-03 y T-04 (T-03, T-04)

**Veredicto del plugin**: limpio

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-03","T-04"],"hallazgos":[{"correccion":"el progreso usa el limpiador único y ningún nombre de carpeta impide mostrar las demás","estado":"deuda","evidencia":"skills/plugin-panel/scripts/panel_data.py:1654-1658,1718","gap":"Una carpeta con un nombre mal codificado deja la página de progreso sin ninguna iniciativa","grado":"Minor","id":"H1","origen":["B"],"reclasificado_desde":null,"tareas":["T-03"]},{"correccion":"una carpeta solo cuenta como leída si lo abierto es la misma entrada del listado","estado":"deuda","evidencia":"skills/plugin-panel/scripts/panel_data.py:472","gap":"En Windows, dos carpetas gemelas que solo difieren en un punto o espacio final se leen como una","grado":"Minor","id":"H2","origen":["A","B"],"reclasificado_desde":null,"tareas":["T-03"]},{"correccion":"limpiar, ocultar y recortar, en ese orden","estado":"deuda","evidencia":"skills/plugin-panel/scripts/panel_data.py:1654-1655","gap":"El progreso servido oculta secretos antes de quitar los controles, y un secreto partido se recompone; es previo","grado":"Minor","id":"H3","origen":["C"],"reclasificado_desde":null,"tareas":["T-03"]},{"correccion":"quitar los controles antes de ocultar","estado":"deuda","evidencia":"skills/plugin-panel/scripts/console_common.py:76-80","gap":"El título de una sesión pasa por el mismo orden invertido y llega así a la portada de la consola; es previo","grado":"Minor","id":"H4","origen":["A","C"],"reclasificado_desde":null,"tareas":["T-03"]}],"id":"R3:T-03,T-04","intento":3,"lentes":{"A":"hallazgos","B":"hallazgos","C":"hallazgos","D":"sin-hallazgos"},"registro":"revision","resultado":{"T-03":"limpia","T-04":"limpia"},"seleccion":{"C":{"marcada":true,"motivo":"texto ajeno en la portada y listado de carpetas"},"D":{"marcada":true,"motivo":"listado de carpetas en cada cartera"},"rango":"4274714..1ddeb4e"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Minor | Una carpeta con un nombre mal codificado deja la página de progreso sin ninguna iniciativa (B) | T-03 | deuda aceptada: el progreso usa el limpiador único y ningún nombre de carpeta impide mostrar las demás | skills/plugin-panel/scripts/panel_data.py:1654-1658,1718 |
| 2 | Minor | En Windows, dos carpetas gemelas que solo difieren en un punto o espacio final se leen como una (A, B) | T-03 | deuda aceptada: una carpeta solo cuenta como leída si lo abierto es la misma entrada del listado | skills/plugin-panel/scripts/panel_data.py:472 |
| 3 | Minor | El progreso servido oculta secretos antes de quitar los controles, y un secreto partido se recompone; es previo (C) | T-03 | deuda aceptada: limpiar, ocultar y recortar, en ese orden | skills/plugin-panel/scripts/panel_data.py:1654-1655 |
| 4 | Minor | El título de una sesión pasa por el mismo orden invertido y llega así a la portada de la consola; es previo (A, C) | T-03 | deuda aceptada: quitar los controles antes de ocultar | skills/plugin-panel/scripts/console_common.py:76-80 |

Selección (`review-lens-select`, `4274714..1ddeb4e`): C marcada · D marcada.
Lentes: A con hallazgos · B con hallazgos · C con hallazgos · D sin hallazgos. Resultado: 0 Critical, 0 Important, 4 Minor. Por tarea: T-03 limpia, T-04 limpia.
<!-- fin del registro de revisión -->
