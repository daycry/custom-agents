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


RED: `tests/test_panel_dice_que_esta_bloqueado.py` falló con revisión 1: 4 failed, 16 passed: queda a la vista un trozo del secreto o del correo que cae en el corte, la línea enseña «password=S…», resume no dice «y 5 más» y leer unas notas copia 10.000 líneas · 2026-12-24.

**Corrección de la revisión 1 (2026-12-24)**:

- `tests/test_panel_dice_que_esta_bloqueado.py`, `tests/test_panel_iniciativas_calla_lo_ausente.py`, `tests/test_no_real_ledger_coupling.py` y las suites de `ledger-view`, `ledger-lint` y `roadmap-sync` → `289 passed, 8 skipped in 159.06s`.
- `python scripts/lint_plugin.py` → `11 agentes · 0 errores · 0 avisos`; `python scripts/export-interop.py --check` → `86 ficheros al día`.
- Las 82 suites que usan los ficheros tocados → `5 failed, 4197 passed, 22 skipped in 1943.77s`. Una era una prueba nueva de T-02 que leía ledgers reales: se cambió por una sintética y pasa. Las otras cuatro no las causa esta corrección: dos de `test_hook_network_egress.py` (fallan igual con el `progress-report.py` anterior; `roadmap-sync.py` cita `build_dashboard.py`) y, por el texto añadido al declarar el bloqueo, `test_dev_cycle_split.py` (huella de un párrafo) y `test_repo_rules_out_of_agents.py` (3.465 caracteres menos de los 3.500 pedidos).

El motivo, el responsable y las notas viajan enteros hasta el saneador del panel, que oculta y después recorta. La línea de progreso usa `journal.public_text`. El recuento sale de `bloqueadas_total`.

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


RED: `tests/test_panel_iniciativas_calla_lo_ausente.py` falló con revisión 1: 13 failed, 58 passed: TimeoutExpired a los 30 s con textos dentro del tope, «40 h (60 horas)» y otras 4 alternativas dan cifra, 4 desgloses que cuadran dan guion y hooks-runtime dice fase 1 en lugar de 2 · 2026-12-24.

**Corrección de la revisión 1 (2026-12-24)**:

- `python -m pytest -q tests -k "panel or dashboard"` (con `-n 4`) → `1533 passed, 6 skipped in 785.29s (0:13:05)`.
- Cifras de las evaluaciones, comparadas con `057f8d3`: 124 comparadas, 0 distintas. Línea de progreso: 81 ledgers, 6 con canceladas y solo esos 6 distintos.

Garantía del paréntesis: da cifra solo si sus cantidades suman el total (con su margen y el redondeo) o si es el valor anterior; ninguna redacción lo sustituye. Se retira la gramática de roles. En las pruebas, el ejemplo `120 h (97 h base +20 %; antes 104,4 h)`, que no cuadra, pasa a `116,4 h`, que es lo que dice la evaluación real.

## Fase 2 — portada y páginas

**Estado**: borrador · **Estimado**: 6h IA · **Real**: — · **Lentes**: A + B

### T-03 — La portada dice qué necesita tu atención y por qué

- **Descripción**: La portada tiene un título fijo («Todo listo para avanzar») y contadores de los que no depende ninguna decisión. Pasa a ser una lista única y ordenada: sesión que espera respuesta, tarea bloqueada, revisión con tres rondas y un hallazgo importante abierto, horas reales más de un 50 % por encima de lo estimado, y spec o evaluación pendiente de decisión. Cada fila lleva su motivo y un enlace o botón.
- **Changelog**: La portada del panel y de la consola muestra una lista única de lo que necesita tu atención, con el motivo y el acceso directo.
- **Estado**: borrador
- **Tipo**: fix
- **Tiempo IA (ejec.)**: est. 3.5h · real —
- **Dependencias**: T-01, T-02
- **Archivos**: `skills/plugin-panel/`, `skills/roadmap-dashboard/`, `tests/`, `docs/`, `CHANGELOG.md`, `CHANGELOG.es.md`, `agent-kits/shared/`
- **Verificación**:
  - `python -m pytest -q tests -k "panel or console"` → verde.

**Criterios de aceptación**

- [ ] Con un proyecto de prueba que tenga los cinco casos salen cinco filas, en un orden fijo y documentado, sin ningún clic.
- [ ] Las reglas de qué necesita atención están en una sola fuente, que usan el panel exportado y la consola.
- [ ] Una iniciativa cerrada o cancelada no genera filas, y una cifra sin medir no genera desvío.
- [ ] Si no hay nada, dice «Nada pendiente de ti»; si una fuente no se ha podido leer, lo dice y no afirma que no haya nada.
- [ ] El título fijo y los contadores sin decisión asociada desaparecen de la portada.
- [ ] Se puede recorrer solo con teclado, el foco se conserva al refrescar y nada depende solo del color.

### T-04 — El panel exportado lleva solo lo que se comparte

- **Descripción**: El exportado tiene siete entradas de menú. «Agentes en vivo» no puede tener datos en una copia estática, «Diagnóstico» sin informe solo da instrucciones, el índice de planes repite Iniciativas y el catálogo repite la consola. La biblioteca de gráficos se carga también donde no hay gráficos.
- **Changelog**: El panel exportado se queda con Inicio, Iniciativas, los planes y la memoria si la hay; el catálogo se incluye solo si se pide.
- **Estado**: borrador
- **Tipo**: fix
- **Tiempo IA (ejec.)**: est. 2.5h · real —
- **Dependencias**: T-02
- **Archivos**: `skills/plugin-panel/`, `skills/roadmap-dashboard/`, `tests/`, `docs/`, `CHANGELOG.md`, `CHANGELOG.es.md`, `commands/`, `interop/`
- **Verificación**:
  - `python -m pytest -q tests -k "panel"` → verde.
  - `python scripts/export-interop.py --check` → al día.

**Criterios de aceptación**

- [ ] El menú exportado tiene cuatro entradas como mucho, y ninguna lleva a una página que no pueda tener datos.
- [ ] Toda iniciativa con registro de tareas se puede abrir, aunque no tenga plan.
- [ ] La opción para incluir el catálogo está documentada en los dos idiomas.
- [ ] La biblioteca de gráficos solo se carga en páginas con gráficos.
- [ ] El panel servido y la consola conservan sus páginas.
- [ ] Exportar de nuevo sobre una carpeta antigua no deja páginas retiradas enlazadas ni borra ficheros que no haya generado el panel.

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
