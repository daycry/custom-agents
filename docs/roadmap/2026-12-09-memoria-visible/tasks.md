---
generacion:
  inicio: 2026-12-10T11:47:42Z
  fin: 2026-12-10T11:58:40Z
  fuente: medido
  fuente_id: src-d2ceb5c719af848b4c213bb2d521d0f003976923acb613d7512912ccbeb6a09e
  ventana_id: win-c3030ce7c0a147878b32862bba2df968
  revision_medicion: 1
  medicion_persistida: true
  tokens_reales: { entrada: 42, salida: 72912, cache_creacion: 99585, cache_lectura: 4143823 }
  eur: 2.56
  horas_ia: 0.24
  duracion: 14m
  ratio_usado: 716989.5
# ventana compartida con improvement-plan.md
verificacion: obligatoria   # cada `T-XX` lleva `- **Verificación**:`; lo exige ledger-lint (exit 1 si falta)
---

# Checklist de Tareas — Plan conjunto: memoria visible y UX de la consola

| | |
|---|---|
| **Estado** | en-progreso |
| **Fecha** | 2026-12-10 |
| **Plan** | [`improvement-plan.md`](./improvement-plan.md) |
| **Diseño** | n/a |
| **Iniciativas** | `2026-12-09-memoria-visible` (T-01, T-02, T-08..T-11, T-27, T-32..T-48) · `2026-12-09-consola-ux` (T-03..T-07, T-12..T-26, T-28..T-31, T-49) |

> **⚠️ Ledger canónico de progreso.** Este fichero es la **fuente única de verdad** del avance del plan. **Cualquier** implementador —el agente `implementer`, el chat principal, o un orquestador SDD externo— **debe** marcar aquí cada tarea (checkbox + estado) al completarla y actualizar el resumen. Los ledgers propios de otras herramientas son **espejo**, no fuente.

> **Plan conjunto.** Este ledger cubre `memoria-visible` y `consola-ux`; el de `consola-ux` no tiene `tasks.md` propio y enlaza aquí (regla 7 de `docs/CONVENTIONS.md`). Cada tarea dice a que iniciativa pertenece en `Notas` (`Origen`).

> **Orden respecto a kairos-memory (declarado).** Las Fases 1-7 NO dependen de `docs/roadmap/2026-11-26-kairos-memory/` y pueden empezar ya desde `master`. Las Fases 8-11 (T-32..T-48) tocan `knowledge-find.py`, `doctor.py`, `commands/setup.md`, `knowledge-services` o `docs/INTEROP.md`, que kairos-memory modifica: **no se abren hasta que kairos-memory este cerrada** (todas sus fases `completado` y fusionada en la rama base). T-32 y T-36 son las puertas.

---

## Resumen de progreso

| Fase | Completadas | Total | Progreso | H. humanas (real/est) | H. IA ejec. (real/est) | Supervisión (real/est) | Tokens (real/est) |
|------|------------|-------|----------|-----------------------|------------------------|------------------------|-------------------|
| Fase 1 — Línea base de la consola y P0 de Actividad | 4 | 4 | 100.0% | 0 / 23,2h | 0 / 7,1h | 0 / 1,77h | 0 / 5,08M |
| Fase 2 — Base común de la consola (contraste, foco, pie) | 2 | 3 | 66.7% | 0 / 16,0h | 0 / 5,2h | 0 / 1,3h | 0 / 3,73M |
| Fase 3 — Memoria en la consola (E1, E2) | 4 | 4 | 100.0% | 0 / 33,6h | 0 / 9,2h | 0 / 2,3h | 0 / 6,59M |
| Fase 4 — Actividad, errores y espera progresiva | 6 | 6 | 100.0% | 0 / 38,4h | 0 / 13,2h | 0 / 3,3h | 0 / 9,47M |
| Fase 5 — Sesiones | 3 | 3 | 100.0% | 0 / 17,6h | 0 / 5,2h | 0 / 1,3h | 0 / 3,73M |
| Fase 6 — Integraciones, Capacidades y ayuda | 5 | 5 | 100.0% | 0 / 34,8h | 0 / 9,8h | 0 / 2,45h | 0 / 7,03M |
| Fase 7 — Guía, pruebas y cierre de la consola | 5 | 6 | 83.3% | 0 / 32,0h | 0 / 9,5h | 0 / 3,38h | 0 / 6,80M |
| Fase 8 — Consulta por fichero sin hook (E4a, E4b, E5) | 4 | 4 | 100.0% | 0 / 30,8h | 0 / 10,15h | 0 / 2,54h | 0 / 7,23M |
| Fase 9 — Hook de contexto por fichero (E4c, opt-in apagado) | 6 | 6 | 100.0% | 0 / 36,8h | 0 / 13,65h | 0 / 3,41h | 0 / 9,82M |
| Fase 10 — Piloto en este repo y A/B | 4 | 5 | 80.0% | 0 / 19,2h | 0 / 11,4h | 0 / 2,85h | 0 / 8,17M |
| Fase 11 — Cierre conjunto | 3 | 3 | 100.0% | 0 / 10,4h | 0 / 3,2h | 0 / 0,8h | 0 / 2,30M |
| **TOTAL** | **46** | **49** | **93.9%** | **0 / 292,8h** | **0 / 97,6h** | **0 / 25,4h** | **0 / 69,96M** |

> **Imputación externa opcional.** El adaptador elegido recibe las mediciones disponibles y aplica su contrato de jornada, supervisión e idempotencia. No inventes tiempo real ni recalcules horas fuera de su dueño; sin integración los datos permanecen locales.

---

## Fase 1 — Línea base de la consola y P0 de Actividad

**Estado**: completado · **Estimado**: 7,1h IA · **Real**: — · **Coste est.**: 1.200 € · **Tokens est.**: 5,08M

> Sin dependencia de kairos-memory. Empieza ya desde `master`.

### T-01 — Herramienta de medición `console_measure.py` (E3a)

- **Descripción**: Script que levanta la consola en `127.0.0.1` sobre un workspace temporal, cambia ledger y journal de fixture y mide por vista (inicio, plan, actividad, memoria) mediana, p95 y máximo del retraso cambio-respuesta del servidor, más peticiones y bytes por minuto en reposo con un cliente que reproduce el sondeo de 2 s. Se niega (exit 2) con puerto ocupado o workspace no temporal.
- **Estado**: completado
- **Changelog**: El medidor local informa del retraso, las peticiones y los bytes de cada vista.
- **Cerrada**: 2026-12-11
- **Tiempo humano**: est. 11,4h · real —
- **Tiempo IA (ejec.)**: est. 3,6h · real 0,11h (ventana GREEN medida con `usage-meter`)
- **Supervisión**: est. 0,9h (≈25 % IA) · real —
- **Previsión IA**: 2,36M in / 206k out tok · 20 €
- **Dependencias**: ninguna
- **Tipo**: test
- **Archivos**: `skills/plugin-panel/scripts/console_measure.py`, `tests/test_console_measure.py`, `docs/PLUGIN-PANEL.md`, `docs/en/PLUGIN-PANEL.md` (espejo EN), `docs/roadmap/2026-12-09-memoria-visible/spec.md`, `docs/roadmap/2026-12-09-memoria-visible/evaluation.md`, `docs/roadmap/2026-12-09-memoria-visible/improvement-plan.md`, `docs/roadmap/2026-12-09-consola-ux/spec.md`, `docs/roadmap/2026-12-09-consola-ux/evaluation.md` (cinco artefactos de planificación ya incorporados a la rama; declarados por el diff contra `master`, sin cambios en GREEN).
- **Cubre (tests)**: —
- **Verificación**:
  - `python -m pytest -q tests/test_console_measure.py` → verde: JSON con `fuente: medido`, exit 0 en pasada completa, exit 2 con workspace no temporal o puerto ocupado
  - `python skills/plugin-panel/scripts/console_measure.py --runs 3 --json` → JSON por vista con mediana, p95, máximo, intervalo de sondeo declarado aparte y peticiones/bytes por minuto

**Criterios de aceptación**
- [x] El JSON trae, por vista, mediana, p95 y máximo del retraso cambio-respuesta y el intervalo de sondeo del cliente aparte (CA-09 de memoria-visible)
- [x] Mide Memoria con y sin la caché de 10 s para no atribuir a SSE lo que explica el TTL (P-01 reformulado)
- [x] Un test sustituye `socket` y afirma que no abre puertos fuera de `127.0.0.1` ni escribe fuera del temporal

**Subtareas**
- [x] Fixture temporal con ledger y journal cambiantes
- [x] Cliente simulado con sondeo de 2 s
- [x] Negativas: puerto ocupado, workspace no temporal (exit 2)

**Notas**: Origen: `memoria-visible` C03 (E3a medición de la consola); horas y coste heredados de su evaluación, repartidos entre las tareas de la característica. Patron de pasadas intercaladas y dispersión declarada: `docs/observability.md` (sección de benchmark de hooks). La consola ya sondea cada 2 s (`skills/plugin-panel/assets/control-center.js:331`) y cachea Memoria 10 s (`console_service.py:179-184`).

RED: `tests/test_console_measure.py` falló con 7 fallos por aserción, exit 1 en 0,58 s. Faltan JSON medido por vista, cambios de fixture y sondeo, modos de caché y bind local. El esqueleto devuelve 125 donde se esperan 2 y 1. · 2026-12-11.

**Evidencia**: GREEN · 2026-12-11.

- `python -m pytest -q tests/test_console_measure.py` → exit 0, 7 passed (60,96 s). Puerto ocupado y workspace fuera del temporal → exit 2, también comprobado con el CLI real en Windows. HTTP 503 simulado → exit 1. Los tests del RED conservan su contenido.
- `python skills/plugin-panel/scripts/console_measure.py --runs 3 --json` → exit 0, `fuente: medido`, sondeo de 2 s, servidor real en loopback con fixture temporal. Pasada final con salida ASCII. Mediana/p95/máximo en ms y peticiones/bytes de cuerpo por minuto:
  - Inicio: 8604,200 / 8645,686 / 8645,686 ms · 120 pet/min · 68810 B/min.
  - Plan: 420,322 / 461,793 / 461,793 ms · 30 pet/min · 14180 B/min.
  - Actividad: 168,787 / 183,042 / 183,042 ms · 60 pet/min · 22290 B/min.
  - Memoria con TTL de 10 s: 12115,614 / 12117,929 / 12117,929 ms · 30 pet/min · 22110 B/min.
  - Memoria con TTL cero: 2045,450 / 2059,597 / 2059,597 ms · 30 pet/min · 22200 B/min.
- `coverage-gate.py --changed-only --base master --min 90` con runner limitado a los siete tests de T-01 → exit 0, 91,87 % de cobertura de líneas en `console_measure.py`.
- Pruebas vecinas de servicio e instantáneas → 8 passed. Puertas de tamaño y conservación → 136 passed, 1 skipped y `--diet-check plugin-panel HEAD` con 0 párrafos perdidos. La documentación añadida queda fuera del contexto que se mide en arranque, brief y hook.
- `export-interop.py` y `--check` → exit 0, 84 ficheros al día. `scope-check.py` contra `master` → exit 0, sin ficheros fuera de alcance. `ledger-lint.py` → 0 incoherencias (aviso previo por tamaño). `lint_plugin.py` → 0 errores, 16 avisos previos.
- `usage-meter` · `2026-12-09-memoria-visible/T-01` en Codex → medición persistida, 8 min de reloj, 64.755 tokens de entrada, 14.848 de salida y 3.213.056 de lectura de caché.

RED: `tests/test_console_measure.py::test_informe_identifica_commit_y_fecha_de_la_medicion` falló porque el informe omitía `commit` y `fecha` · 2026-12-11.

RED: `tests/test_console_measure.py::test_rechaza_puerto_con_listener_comodin_en_windows` falló con exit 0 en vez de 2 con listener comodín simulado · 2026-12-11.

RED: `tests/test_console_measure.py::test_actualiza_el_ledger_tras_un_bloqueo_transitorio_de_windows` falló con exit 1 en vez de 0 ante un `WinError 5` transitorio al reemplazar el ledger temporal · 2026-12-11.

**Evidencia fix1** · `test_console_measure.py` pasó sus 11 casos, incluido el exit 2 con listener comodín simulado y el reintento acotado del reemplazo del fixture antes de cronometrar. `--runs 3 --json` salió con 0 bajo salida ASCII y emitió SHA, fecha y dispersión. Cobertura de `console_measure.py`: 91,6 %. El test de Git explicitó la decodificación UTF-8 y conservó sus aserciones. `usage-meter` registró 0,15 h IA del tramo medido, solapado con T-02, T-03 y T-04. Interop, alcance y linters en verde.

### T-02 — Pasada de línea base de la consola (antes de cualquier cambio de UX)

- **Descripción**: Ejecuta `console_measure.py` sobre el árbol sin cambios de UX y guarda la cifra como línea base para que las pasadas posteriores (T-17, T-27) no mezclen efectos.
- **Estado**: completado
- **Changelog**: La línea base permite comparar el retraso de la consola antes y después de los cambios.
- **Cerrada**: 2026-12-11
- **Tiempo humano**: est. 2,2h · real —
- **Tiempo IA (ejec.)**: est. 0,7h · real 0,11h (ventana medida con `usage-meter`)
- **Supervisión**: est. 0,17h (≈25 % IA) · real —
- **Previsión IA**: 0,46M in / 40k out tok · 4 €
- **Dependencias**: T-01
- **Tipo**: test
- **Archivos**: `docs/roadmap/2026-12-09-memoria-visible/testing/linea-base-consola.json`
- **Cubre (tests)**: —
- **Verificación**:
  - `python skills/plugin-panel/scripts/console_measure.py --runs 10 --json` → exit 0 y JSON guardado en `testing/linea-base-consola.json` con commit y fecha

**Criterios de aceptación**
- [x] Existe la línea base con commit y fecha, sin rutas absolutas
- [x] La dispersión entre pasadas intercaladas esta declarada

**Subtareas**
- [x] Pasadas intercaladas (>= 10 runs)
- [x] Registrar commit base

**Notas**: Origen: `memoria-visible` C03 (E3a medición de la consola); horas y coste heredados de su evaluación, repartidos entre las tareas de la característica. Condición de consola-ux P-07: la medición va antes de cualquier cambio de UX.

**Evidencia** (2026-12-11)

- `python skills/plugin-panel/scripts/console_measure.py --runs 10 --json` → exit 0. [Línea base](testing/linea-base-consola.json) sobre `70e4798e78083af652c0c004e3674c44304ce80a`, sin rutas absolutas. Diez rondas por vista, con orden de los modos de Memoria alternado y sondeo de 2 s.
- La pasada original, conservada en `2530ee6`, calculó p95 menos mediana dentro de cada vista. Con diez muestras y rango más próximo, el p95 coincidió con el máximo.
- `usage-meter` · `2026-12-09-memoria-visible/T-02` en Codex → medición persistida, 8 min de reloj.

TDD n/a: pasada de medición con una herramienta existente.

RED: `tests/test_console_measure.py::test_dispersion_usa_las_medianas_de_las_pasadas_intercaladas` falló porque el informe omitía la dispersión entre medianas de las pasadas · 2026-12-11.

**Evidencia fix1** · `--runs 10 --json` salió con 0 sobre `70e4798`, en un árbol de trabajo temporal fuera de OneDrive que solo incorporó el script de medición corregido. Windows, Python 3.13.0 y 8.565 MiB libres al comenzar. La rama activa siguió en `feat/memoria-visible`. El [JSON emitido](testing/linea-base-consola.json) registra dos muestras por vista en cada una de las diez pasadas intercaladas y el rango entre sus medianas. `usage-meter` registró 0,14 h IA del tramo medido, solapado con T-01.

### T-03 — U1a: resultado explícito en la línea de Actividad y leyenda

- **Descripción**: `timeline()` pinta etiqueta y símbolo por resultado («Iniciada», «Completada», «Falló», «Operación observada · resultado sin comunicar»). Lo desconocido nunca recibe la marca de completada. El nombre accesible incluye el texto y una Leyenda nativa con `aria-expanded` se abre con teclado.
- **Estado**: completado
- **Changelog**: Actividad distingue el resultado de cada operación y explica sus símbolos.
- **Cerrada**: 2026-12-11
- **Tiempo humano**: est. 4,1h · real —
- **Tiempo IA (ejec.)**: est. 1,2h · real GREEN no medido (`usage-meter` persistió una medición parcial de RED)
- **Supervisión**: est. 0,3h (≈25 % IA) · real —
- **Previsión IA**: 0,79M in / 69k out tok · 7 €
- **Dependencias**: T-02
- **Tipo**: frontend
- **Archivos**: `skills/plugin-panel/assets/console-context.js`, `skills/plugin-panel/assets/control-center.css`, `tests/console-live.test.mjs`, `docs/roadmap/2026-12-09-memoria-visible/testing/E2E-03.spec.mjs` (nuevo, escenario de resultados y teclado compartido con T-04)
- **Cubre (tests)**: E2E-03
- **Verificación**:
  - `node --test tests/console-live.test.mjs` → verde con los casos nuevos de los cuatro resultados y de la leyenda (CA-01..CA-03)

**Criterios de aceptación**
- [x] Evento sin `resultado`: texto «Operación observada · resultado sin comunicar» y símbolo neutro, nunca el de completada (CA-01)
- [x] Cuatro eventos (iniciado, ok, error, sin resultado) dan las cuatro etiquetas y el nombre accesible las incluye; el icono sigue `aria-hidden` (CA-02)
- [x] Tab llega a **Leyenda**, Enter despliega, `aria-expanded` pasa a `true`, Escape o segundo Enter pliega (CA-03)

**Subtareas**
- [x] Etiquetas y símbolo por resultado
- [x] Botón Leyenda nativo
- [x] Tests Node de los cuatro estados

**Notas**: Origen: `consola-ux` C01 (U1 resultado en Actividad); horas y coste heredados de su evaluación, repartidos entre las tareas de la característica. Patron: `timeline()` en `skills/plugin-panel/assets/console-context.js:84-93`. Iteración de UI tras la primera demo reservada (`session-visibility`).

RED: `tests/console-live.test.mjs` falló con 3 aserciones fallidas y 9 tests verdes (exit 1): símbolo de completada para el resultado desconocido, falta la etiqueta «Iniciada» y falta el botón Leyenda. Playwright E2E-03: 2 aserciones fallidas por el mismo símbolo y la ausencia del botón con aria-expanded · 2026-12-11.

**Evidencia**: GREEN · 2026-12-11.

- `node --test tests/console-live.test.mjs` → exit 0, 12 passed. Con `console-inventory.test.mjs` → 16 passed.
- E2E-03 en Chromium (Windows, 1 worker) → 2/2 de T-03 en verde. Verifica los cuatro nombres accesibles, iconos `aria-hidden`, símbolo neutro, Tab, Enter y Escape con el foco en Leyenda.
- `test_console_snapshots.py` pasó dentro de la tanda ampliada de 176 tests. `test_panel_contract_golden.py` → 6 passed. Las capturas temporales de Chromium reflejan las etiquetas nuevas; los snapshots versionados conservaron sus referencias.
- `export-interop.py` y `--check` → exit 0, 84 ficheros al día y sin diff de contenido.
- `usage-meter` · `2026-12-09-memoria-visible/T-03` → 17 min de reloj; los tokens persistidos corresponden a la sesión que abrió RED. El relevo excluyó GREEN. La ventana se solapa con T-04.

**Evidencia fix1** · E2E-03 comprueba que el segundo Enter oculta la leyenda, deja `aria-expanded=false` y conserva el foco. El caso nuevo pasó antes del cambio de código. Pasaron 4 E2E en Chromium y 12 casos en Node. `usage-meter` registró 0,07 h IA del tramo medido, solapado con T-04.

### T-04 — U1b: proyectar `resultado` en `recientes`

- **Descripción**: La proyección `recientes` de `panel_data.py` copia `resultado` (`ok|error|null`) del almacén, de modo que los hooks que si lo comunican no queden como «sin comunicar».
- **Estado**: completado
- **Changelog**: Las operaciones recientes muestran su resultado cuando la fuente lo aporta.
- **Cerrada**: 2026-12-11
- **Tiempo humano**: est. 5,5h · real —
- **Tiempo IA (ejec.)**: est. 1,6h · real GREEN no medido (`usage-meter` persistió una medición parcial de RED)
- **Supervisión**: est. 0,4h (≈25 % IA) · real —
- **Previsión IA**: 1,06M in / 92k out tok · 9 €
- **Dependencias**: T-03
- **Tipo**: backend
- **Archivos**: `skills/plugin-panel/scripts/panel_data.py`, `tests/test_panel_activity_server.py`, `tests/test_panel_saneado_servido_por_lista_blanca.py`, `docs/roadmap/2026-12-09-memoria-visible/testing/E2E-03.spec.mjs` (comprobación desde el almacén hasta la vista), `skills/plugin-panel/assets/page-inicio.js`, `tests/test_panel_inicio_ui.py` (fix1 del contrato de `recientes` en Inicio servido)
- **Cubre (tests)**: E2E-03
- **Verificación**:
  - `python -m pytest -q tests/test_panel_activity_server.py tests/test_panel_saneado_servido_por_lista_blanca.py` → verde: `ok` y `error` llegan; `null` sigue como sin comunicar (CA-04)

**Criterios de aceptación**
- [x] Evento con `resultado: ok` y otro con `error` salen en `recientes` con su `resultado` y la vista pinta «Completada» y «Falló»
- [x] La clave nueva pasa la lista blanca del saneado servido sin rutas ni datos personales

**Subtareas**
- [x] Copiar `resultado` en la proyección
- [x] Ajustar la lista blanca y su test

**Notas**: Origen: `consola-ux` C01 (U1 resultado en Actividad); horas y coste heredados de su evaluación, repartidos entre las tareas de la característica. Almacén: `agent-kits/shared/agent-activity-store.py:254,280`; proyección actual `skills/plugin-panel/scripts/panel_data.py:1086-1089`. Corrección al 100 % (cambia datos de un contrato servido).

RED: `tests/test_panel_activity_server.py + tests/test_panel_saneado_servido_por_lista_blanca.py` falló con 2 aserciones fallidas y 57 tests verdes (exit 1): falta resultado para ok, error y null en recientes, también tras el saneado. Playwright E2E-03: 1 aserción fallida, la fila Read del almacén se renderiza sin «Completada» · 2026-12-11.

**Evidencia**: GREEN · 2026-12-11.

- `python -m pytest -q tests/test_panel_activity_server.py tests/test_panel_saneado_servido_por_lista_blanca.py` → exit 0, 59 passed (34,85 s). La lista blanca ya validaba `ok|error|null`; la proyección ahora conserva el campo y el saneado sigue retirando rutas y correos.
- Tanda ampliada con `test_panel_activity_ui.py`, `test_panel_live_ui.py`, `test_console_service.py`, `test_control_center_http.py`, `test_console_snapshots.py` y `test_console_errors_and_live_region.py` → exit 0, 176 passed en total.
- E2E-03 en Chromium (Windows, 1 worker) → 1/1 de T-04 en verde, del almacén a la vista. Los tres casos de T-03 y T-04 pasaron en 34,7 s. Las pruebas del RED conservan su contenido.
- `usage-meter` · `2026-12-09-memoria-visible/T-04` → 17 min de reloj; los tokens persistidos corresponden a la sesión que abrió RED. El relevo excluyó GREEN. La ventana se solapa con T-03.

RED: `tests/test_panel_inicio_ui.py::test_servido_muestra_eventos_con_resultado_ok_error_o_nulo + test_servido_rechaza_resultado_invalido_o_fila_fuera_del_contrato` falló con 0 de 3 filas válidas visibles y 1 fila sin resultado aceptada · 2026-12-11.

**Evidencia fix1** · Inicio servido acepta `resultado` con `ok`, `error` o `null`. Los casos de campo ausente, valor inválido y clave adicional muestran error de lectura. Pasaron `test_panel_inicio_ui.py`, `test_panel_activity_server.py`, `test_panel_saneado_servido_por_lista_blanca.py` y E2E-03. `usage-meter` registró 0,07 h IA del tramo medido, solapado con T-03.

---

## Fase 2 — Base común de la consola (contraste, foco, pie)

**Estado**: en-revision · **Estimado**: 5,2h IA · **Real**: — · **Coste est.**: 830 € · **Tokens est.**: 3,73M

> Antes de E1/E2 (orden P-07 de consola-ux): las variables de color y el pie no se tocan después.

### T-05 — U6 base: contraste >= 4,5:1 y texto auxiliar >= 11 px (63 reglas)

- **Descripción**: `--muted` y `--subtle` llegan a >= 4,5:1 sobre `--surface`, `--raised` y `--bg` en los dos temas, con un test que calcula la luminancia desde el CSS. Las 63 reglas por debajo de 11 px (14 de 8 px, 20 de 9 px, 29 de 10 px) se revisan una a una contra una lista fija de selectores de texto auxiliar.
- **Estado**: en-revision
- **Changelog**: La consola mejora el contraste y el tamaño del texto auxiliar. Queda pendiente la inspección visual.
- **Tiempo humano**: est. 6,8h · real —
- **Tiempo IA (ejec.)**: est. 2,4h · real 0,13h (ventana GREEN común de T-05 a T-07, medida con `usage-meter`). RED medido también en ventanas solapadas.
- **Supervisión**: est. 0,6h (≈25 % IA) · real —
- **Previsión IA**: 1,58M in / 138k out tok · 14 €
- **Dependencias**: T-04
- **Tipo**: frontend
- **Archivos**: `skills/plugin-panel/assets/control-center.css`, `tests/test_console_contrast_and_text_size.py`
- **Cubre (tests)**: M-02
- **Verificación**:
  - `python -m pytest -q tests/test_console_contrast_and_text_size.py` → verde: todos los pares >= 4,5:1 en ambos temas y ninguna regla auxiliar < 11 px (CA-22)
  - `python -m pytest -q tests/test_console_snapshots.py tests/test_panel_privacy.py` → verde sin cambios de seguridad

**Criterios de aceptación**
- [x] El test calcula contraste por luminancia relativa sRGB para `--muted` y `--subtle` sobre los tres fondos y los dos temas: todos >= 4,5:1
- [x] El test fija la lista de selectores de texto auxiliar y ninguno baja de 11 px; las 63 reglas están revisadas
- [ ] Comprobación de maquetación a 1.000 y 760 px sin solapes (M-02); `--subtle` sigue distinguiéndose de `--muted`

**Subtareas**
- [x] Nuevos valores de color en ambos temas
- [x] Inventario de las 63 reglas y lista de selectores
- [x] Snapshots de otras vistas actualizados en la misma tarea — no hizo falta: `tests/test_console_snapshots.py` sigue en verde sin cambios (revisión de la Fase 2, intento 1)

**Notas**: Origen: `consola-ux` C06 (U6 accesibilidad); horas y coste heredados de su evaluación, repartidos entre las tareas de la característica. Cambia variables globales que heredan todas las vistas, Memoria incluida: por eso va antes de T-08. Patron de test estático sobre fuentes: `tests/test_console_errors_and_live_region.py`. Umbral confirmado (P-02): WCAG 2.2 AA 1.4.3.

RED: `tests/test_console_contrast_and_text_size.py` falló con 3 aserciones fallidas: 5 pares de --subtle por debajo de 4,5:1 (mínimo 3,943:1) y 63 declaraciones de 8–10 px. Snapshots y privacidad: 6 tests verdes · 2026-12-11.

**Evidencia** · GREEN · 2026-12-11. `test_console_contrast_and_text_size.py`: 3 passed. Los 12 pares cumplen 4,5:1, con mínimos de 4,888:1 en oscuro y 4,745:1 en claro. Se elevaron las 63 declaraciones a 11 px. `test_console_snapshots.py` y `test_panel_privacy.py`: 6 passed. Las referencias versionadas conservan su contenido. Sonda en Chromium con ocho vistas y datos de prueba en ambos temas a 1.000 y 760 px, sin aumento del desbordamiento horizontal ni de botones con texto recortado respecto al CSS anterior. **M-02 pendiente para el usuario**: inspección visual a 1.000 y 760 px y con zoom al 200 %, en ambos temas.

### T-06 — U6 base: ayudante de foco y foco del detalle de ejecución

- **Descripción**: Ayudante de foco por ID en `console-dom.js`. **Ver ejecución** lleva el foco al encabezado del detalle; al cerrar (normal o tras error con Reintentar) el foco vuelve al botón que lo abrió, o al encabezado de la sección si ya no existe.
- **Estado**: completado
- **Changelog**: El detalle de ejecución recibe el foco al abrirse y lo devuelve al cerrarse.
- **Tiempo humano**: est. 5,6h · real —
- **Tiempo IA (ejec.)**: est. 2,0h · real — (GREEN incluido en la ventana común de T-05). RED medido también en ventanas solapadas.
- **Supervisión**: est. 0,5h (≈25 % IA) · real —
- **Previsión IA**: 1,32M in / 115k out tok · 11 €
- **Dependencias**: T-05
- **Tipo**: frontend
- **Archivos**: `skills/plugin-panel/assets/console-dom.js`, `skills/plugin-panel/assets/console-context.js`, `tests/console-live.test.mjs`, `tests/test_console_errors_and_live_region.py`, `docs/roadmap/2026-12-09-memoria-visible/testing/E2E-09.spec.mjs` (casos de foco del detalle)
- **Cubre (tests)**: E2E-09
- **Verificación**:
  - `node --test tests/console-live.test.mjs` → verde con los casos de foco del detalle (CA-21)
  - `python -m pytest -q tests/test_console_errors_and_live_region.py` → verde

**Criterios de aceptación**
- [x] Al abrir Ver ejecución el foco va al encabezado del detalle
- [x] Al cerrar, también tras un error con Reintentar, vuelve al disparador (CA-21)
- [x] El ayudante es reutilizable por T-20 (foco por ID al refrescar) sin tocar Memoria

**Subtareas**
- [x] `focusById` en console-dom.js
- [x] Foco al abrir y al cerrar el detalle
- [x] Caso de cierre tras error

**Notas**: Origen: `consola-ux` C06 (U6 accesibilidad); horas y coste heredados de su evaluación, repartidos entre las tareas de la característica. Patron: detalle de ejecución en `skills/plugin-panel/assets/console-context.js:110-160`. El foco conservado entre sondeos se trata como estado (corrección al 100 %).

RED: `tests/console-live.test.mjs + tests/test_console_errors_and_live_region.py + E2E-09.spec.mjs` falló con 4 aserciones Node, 1 pytest y 3 Playwright: falta focusById y su uso, no se enfoca el encabezado, no se devuelve el foco tras error o sin disparador, y Escape no cierra. El cierre normal con botón pasa · 2026-12-11.

**Evidencia** · GREEN · 2026-12-11. `console-live.test.mjs`: 23 passed. `test_console_errors_and_live_region.py`: 4 passed. E2E-09: 3/3 en Chromium, incluidos Escape y retorno de foco tras Reintentar. Node verifica el cierre por botón, el encabezado de Actividad como respaldo y la búsqueda por ID tras reemplazar un nodo.

### T-07 — U10: pie con la hora de su propia fuente

- **Descripción**: `app.observed` lleva su fuente. Inicio y Planes dicen «Cartera leída a las {hora}»; el resto de vistas muestran la hora de su propia fuente o nada. Deja el mecanismo que E1 (T-08) usara para la hora de Memoria.
- **Estado**: completado
- **Changelog**: El pie muestra la hora de la fuente de datos correspondiente.
- **Tiempo humano**: est. 3,6h · real —
- **Tiempo IA (ejec.)**: est. 0,8h · real — (GREEN incluido en la ventana común de T-05). RED medido también en ventanas solapadas.
- **Supervisión**: est. 0,2h (≈25 % IA) · real —
- **Previsión IA**: 0,53M in / 46k out tok · 5 €
- **Dependencias**: T-05
- **Tipo**: frontend
- **Archivos**: `skills/plugin-panel/assets/control-center.js`, `skills/plugin-panel/assets/console-plans.js`, `tests/console-live.test.mjs`, `docs/roadmap/2026-12-09-memoria-visible/testing/E2E-08.spec.mjs` (casos del pie)
- **Cubre (tests)**: E2E-08
- **Verificación**:
  - `node --test tests/console-live.test.mjs` → verde: pie con hora de cartera solo en Inicio y Planes (CA-26)

**Criterios de aceptación**
- [x] De Planes a Actividad, Integraciones o Capacidades el pie no muestra hora de cartera
- [x] En Inicio y Planes dice «Cartera leída a las {hora}»
- [x] Hay un único camino para escribir el pie, listo para que E1 conecte su hora

**Subtareas**
- [x] Fuente en `app.observed`
- [x] Texto por vista
- [x] Test Node del pie

**Notas**: Origen: `consola-ux` C10 (U10 pie por fuente); horas y coste heredados de su evaluación, repartidos entre las tareas de la característica. Pie actual alimentado desde la cartera: `skills/plugin-panel/assets/control-center.js:94`, `console-plans.js:10`.

RED: `tests/console-live.test.mjs + E2E-08.spec.mjs` falló con 6 aserciones Node y 5 Playwright: Inicio y Planes muestran Última observación, Actividad, Integraciones y Capacidades retienen la hora de cartera, y el pie tiene dos puntos de acceso · 2026-12-11.

**Evidencia** · GREEN · 2026-12-11. `console-live.test.mjs`: 23 passed. E2E-08: 5/5 en Chromium. Inicio y Planes usan la fecha de cartera y el detalle usa la del plan, comprobada en Chromium con horas distintas. Actividad, Integraciones y Capacidades dejan vacío el campo. Una sonda en Chromium comprobó el campo vacío cuando las lecturas de cartera y detalle no estaban disponibles. La hora de Memoria se conectará en T-08.

La regresión de consola y panel abarcó 51 archivos en pytest (2.043 aprobadas y 7 omitidas, con un `SyntaxWarning` en la prueba de codificación). Incluyó los snapshots, referencias golden y las pruebas HTTP. Las dos suites Node aprobaron los 27 casos y Chromium aprobó los 12 de E2E-03, E2E-08 y E2E-09. Interop se regeneró y `--check` verificó los 84 archivos. Las comprobaciones de tamaño, conservación de fuentes e interop registraron 190 aprobadas y 2 omitidas. El control de alcance encontró 0 archivos fuera de alcance. `ledger-lint.py` dio 0 incoherencias y `lint_plugin.py` dio 0 errores y 16 avisos previos.

---

## Fase 3 — Memoria en la consola (E1, E2)

**Estado**: completado · **Estimado**: 9,2h IA · **Real**: — · **Coste est.**: 1.732 € · **Tokens est.**: 6,59M

> Sobre la base común de la Fase 2. No edita `knowledge-find.py` (eso es de la Fase 8).

### T-08 — E1: frescura y procedencia en la vista Memoria

- **Descripción**: `memory()` y `memory_query()` devuelven `observed_at`, `freshness`, `status`, `issues` y procedencia por fila (aprobada/heredada/propuesta/journal). `console-context.js` pinta la hora de lectura en hora local con su edad, los cinco estados (ok, parcial con código, calculando, refresco fallido, no disponible) y etiqueta y ruta relativa por fila. Crea el workspace de fixture que reutilizan los E2E de consola-ux.
- **Estado**: completado
- **Changelog**: Memoria indica el origen de la lectura y si los datos se están actualizando.
- **Cerrada**: 2026-12-11
- **Tiempo humano**: est. 12,0h · real —
- **Tiempo IA (ejec.)**: est. 3,0h · real 0,21h (GREEN conjunto de T-08 a T-11)
- **Supervisión**: est. 0,75h (≈25 % IA) · real —
- **Previsión IA**: 1,98M in / 172k out tok · 17 €
- **Dependencias**: T-05, T-06, T-07
- **Tipo**: frontend
- **Archivos**: `skills/plugin-panel/scripts/console_service.py`, `skills/plugin-panel/scripts/panel_data.py`, `skills/plugin-panel/assets/console-context.js`, `skills/plugin-panel/assets/control-center.js`, `tests/test_console_service.py`, `tests/console-live.test.mjs`, `docs/roadmap/2026-12-09-memoria-visible/testing/`, `docs/roadmap/2026-12-09-memoria-visible/testing/E2E-01.spec.mjs`, `docs/roadmap/2026-12-09-memoria-visible/testing/fixtures/memory-fixture.py`, `docs/roadmap/2026-12-09-memoria-visible/testing/fixtures/memory-fixture.mjs`
- **Cubre (tests)**: E2E-01
- **Verificación**:
  - `python -m pytest -q tests/test_console_service.py` → verde: `observed_at`, `freshness`, `status`, `issues` y procedencia sin rutas absolutas (CA-01..CA-04)
  - `node --test tests/console-live.test.mjs` → verde con los cinco estados de Memoria

**Criterios de aceptación**
- [x] Memoria muestra la hora de lectura en hora local y su edad; no muestra «último cambio» salvo que la fuente lo declare, nunca el `mtime` (CA-01)
- [x] Corpus que supera el presupuesto: aviso «parcial» con el código y la lista vacía no se rotula «no hay conocimiento» (CA-02)
- [x] Refresco fallido: se conserva la vista con su hora original y «no se acredita su vigencia» (CA-03)
- [x] Cada fila lleva etiqueta de procedencia y ruta relativa; ninguna ruta absoluta en HTML ni JSON (CA-04)
- [x] El pie no pinta la hora de cartera en Memoria: usa el mecanismo de T-07

**Subtareas**
- [x] Contrato del servicio (`observed_at`, `freshness`, `status`, `issues`)
- [x] Estados y etiquetas en el cliente
- [x] Fixture con Unicode y cambio de vista durante la lectura

**Notas**: Origen: `memoria-visible` C01 (E1 frescura y procedencia); horas y coste heredados de su evaluación, repartidos entre las tareas de la característica. Patron: `agent-kits/shared/knowledge-view.py:226-227,291` y `skills/plugin-panel/assets/page-memoria.js:466,545` (texto del aviso). Iteración de UI incluida (+0,5 h, `session-visibility`). El fixture de Memoria también se usa en E2E-02.


RED: `tests/test_console_service.py + tests/console-live.test.mjs + E2E-01.spec.mjs` falló con 3 aserciones pytest, 4 Node y 4 Playwright: faltan procedencia con ruta, frescura en consulta, hora local y avisos específicos. Calculando y cambio de vista pasan. · 2026-12-11.

**Evidencia**: `usage-meter` (Codex) persistió las cuatro ventanas solapadas de RED de T-08 a T-11. El medidor registró 12 min de reloj y 0,14 h IA para la pasada conjunta, sin repartir ese tiempo entre tareas.

**Evidencia** · GREEN · `test_console_service.py` 9 passed, `console-live.test.mjs` 32 passed y E2E-01 4/4 en Chromium. `panel_data.py` añade la procedencia en la proyección existente y `control-center.js` registra Memoria como fuente del pie.

**Evidencia** · Tras mover los fixtures, Chromium E2E-01 4/4 y E2E-02 3/3 (`--workers 1 --retries 0`). `node --test tests/console-live.test.mjs` 32/32.

`usage-meter` persistió las cuatro ventanas GREEN solapadas. La pasada conjunta llevó 16 min de reloj y 0,21 h IA, contabilizadas una vez en T-08.

### T-09 — E2: proyección de curador/fecha y operación de detalle con sucesión

- **Descripción**: `compact()` proyecta `curador`, `fecha_aprobacion` y `proposed_by` (o `null`). La operación de detalle por ID (decide el implementador: `detail` nueva o `show` ampliado) une texto, versión, sucesión y vigente usando `knowledge-find.py` `relaciones`. Primero verifica si esos campos salen de los registros de `approved/` que `knowledge-view.py` ya carga.
- **Estado**: completado
- **Changelog**: El detalle de una entrada muestra quién la aprobó, cuándo y qué entrada la sustituye.
- **Cerrada**: 2026-12-11
- **Tiempo humano**: est. 9,8h · real —
- **Tiempo IA (ejec.)**: est. 2,8h · real —
- **Supervisión**: est. 0,7h (≈25 % IA) · real —
- **Previsión IA**: 1,84M in / 160k out tok · 16 €
- **Dependencias**: T-08
- **Tipo**: backend
- **Archivos**: `agent-kits/shared/knowledge-view.py`, `agent-kits/shared/test_knowledge_view.py`
- **Cubre (tests)**: —
- **Verificación**:
  - `python -m pytest -q agent-kits/shared/test_knowledge_view.py` → verde: curador/fecha/versión, «sin datos» en legacy, sucesión desde `relaciones`, ambiguo sin detalle (CA-05, CA-06)

**Criterios de aceptación**
- [x] Entrada con `curador` y `fecha_aprobacion` los muestra; sin ellos dice «sin datos» y no inventa valores (CA-05)
- [x] A sustituida por B: lo primero es «Sustituida por B (vigente)» con enlace; un test afirma que la consola no calcula sucesión (CA-06)
- [x] Sucesor ausente del corpus: «Sustituida por <ID> (no encontrada)» sin marcar vigente; colisión de IDs: `ambiguous`
- [x] No se edita `knowledge-find.py`: la sucesión se consume por su interfaz actual

**Subtareas**
- [x] Verificar origen de `curador`/`fecha_aprobacion`
- [x] Proyección en `compact()`
- [x] Detalle con vigente y casos límite

**Notas**: Origen: `memoria-visible` C02 (E2 del índice al detalle); horas y coste heredados de su evaluación, repartidos entre las tareas de la característica. Patron: `agent-kits/shared/knowledge-view.py:285-325` (compact y relaciones) y su tope `MAX_OUTPUT_BYTES` en la línea 22. Si los registros de `approved/` no traen curador/fecha, esa proyección pasa a T-34 (Fase 8) y esta tarea se reduce a la sucesión.


RED: `agent-kits/shared/test_knowledge_view.py` falló con 4 aserciones pytest: faltan curador, fecha y autor de la propuesta, los nulos de legacy y la llamada a relaciones al abrir show con sucesor presente o ausente. · 2026-12-11.

**Evidencia** · GREEN · `test_knowledge_view.py` 161 passed, 1 skipped por privilegios de symlink. `show` usa `relaciones` y el frontmatter aprobado. El panel servido solicita el formato de detalle que ya consumía. Cinco pruebas HTTP dirigidas verificaron las operaciones existentes.

### T-10 — E2: sesiones del journal que citan el ID exacto (lectura acotada)

- **Descripción**: Búsqueda de las entradas del journal que citan el ID exacto, acotada en ficheros y bytes y con estado `incomplete` si no lee todo. No modifica `journal.py` (lleva un bloque replicado de `redact.py`, ADR-016): se lee desde `knowledge-view.py` o un lector nuevo.
- **Estado**: completado
- **Changelog**: Las citas de memoria se enlazan con sesiones por identificador exacto.
- **Cerrada**: 2026-12-11
- **Tiempo humano**: est. 6,3h · real —
- **Tiempo IA (ejec.)**: est. 1,8h · real —
- **Supervisión**: est. 0,45h (≈25 % IA) · real —
- **Previsión IA**: 1,18M in / 103k out tok · 10 €
- **Dependencias**: T-09
- **Tipo**: backend
- **Archivos**: `agent-kits/shared/knowledge-view.py`, `agent-kits/shared/test_knowledge_view.py`, `tests/test_copias_declaradas.py`
- **Cubre (tests)**: —
- **Verificación**:
  - `python -m pytest -q agent-kits/shared/test_knowledge_view.py tests/test_copias_declaradas.py` → verde: solo ID exacto cuenta; tope de ficheros y bytes; `incomplete` visible

**Criterios de aceptación**
- [x] De dos sesiones, la que cita el ID exacto aparece y la que solo comparte palabras del titular no (CA-07)
- [x] Sin citas: «sin sesiones que la citen»; fuera de tope: `incomplete` y «puede haber más sesiones»
- [x] `journal.py` no cambia y `test_copias_declaradas.py` sigue verde

**Subtareas**
- [x] Lector acotado del journal
- [x] Estado `incomplete`
- [x] Test de similitud frente a ID exacto

**Notas**: Origen: `memoria-visible` C02 (E2 del índice al detalle); horas y coste heredados de su evaluación, repartidos entre las tareas de la característica. `journal.py` es hotspot (2.850 líneas) y kairos-memory F1 toca su bloque replicado: no se edita aquí.


RED: `agent-kits/shared/test_knowledge_view.py + tests/test_copias_declaradas.py` falló con 4 aserciones pytest: faltan citas exactas, estado de lectura vacía y lectura con los topes de ficheros y bytes instrumentados. Las 26 pruebas de copias pasan. · 2026-12-11.

**Evidencia** · GREEN · `test_knowledge_view.py + test_copias_declaradas.py` 187 passed, 1 skipped por privilegios de symlink. Topes de 32 ficheros, 256 KiB y 250 ms, con hasta 256 nombres en el listado. Un sondeo con reloj simulado verificó el plazo antes del listado y tras la lectura, el rechazo de metadatos duplicados y la proyección exclusiva de fecha y sesión.

### T-11 — E2: vista de detalle en la consola y E2E de CA-05..CA-08

- **Descripción**: Ruta de detalle en `console_service.py` y vista en `console-context.js`: texto, versión, curador y fecha, sucesión primero, vigente enlazado y sesiones citantes, en <= 2 peticiones y <= 64 KiB (con aviso si se recorta).
- **Estado**: completado
- **Changelog**: La consola permite consultar el detalle y las referencias de cada entrada de memoria.
- **Cerrada**: 2026-12-11
- **Tiempo humano**: est. 5,5h · real —
- **Tiempo IA (ejec.)**: est. 1,6h · real —
- **Supervisión**: est. 0,4h (≈25 % IA) · real —
- **Previsión IA**: 1,05M in / 91k out tok · 9 €
- **Dependencias**: T-10
- **Tipo**: frontend
- **Archivos**: `skills/plugin-panel/scripts/console_service.py`, `skills/plugin-panel/assets/console-context.js`, `tests/test_console_service.py`, `tests/console-live.test.mjs`, `docs/roadmap/2026-12-09-memoria-visible/testing/E2E-02.spec.mjs`
- **Cubre (tests)**: E2E-02
- **Verificación**:
  - `python -m pytest -q tests/test_console_service.py` → verde: detalle <= 64 KiB y <= 2 peticiones (CA-08)
  - `node --test tests/console-live.test.mjs` → verde con el detalle de Memoria

**Criterios de aceptación**
- [x] Desde un acierto el detalle llega en <= 2 peticiones y <= 64 KiB; si se recorta, lo dice (CA-08)
- [x] Las filas sustituidas muestran primero la vigente (CA-06) y las sesiones citantes solo por ID exacto (CA-07)

**Subtareas**
- [x] Ruta de detalle
- [x] Vista y enlaces
- [x] Casos E2E del test-plan

**Notas**: Origen: `memoria-visible` C02 (E2 del índice al detalle); horas y coste heredados de su evaluación, repartidos entre las tareas de la característica. Patron: `Leer la entrada` en `skills/plugin-panel/assets/console-context.js:269-279`.

---


RED: `tests/test_console_service.py + tests/console-live.test.mjs + E2E-02.spec.mjs` falló con 1 aserción pytest, 3 Node y 3 Playwright: faltan citas en el detalle, enlace a la vigente, curación sin datos y aviso de recorte. El HTTP del detalle extenso ya respeta las 2 peticiones y 64 KiB. · 2026-12-11.

**Evidencia** · GREEN · `test_console_service.py` 9 passed, `console-live.test.mjs` 32 passed y E2E-02 3/3 en Chromium. Sondeo a 375 px con Enter, Tab y Escape, foco devuelto al disparador. Suites vecinas del panel 96 passed, Node 36 passed. Batería ampliada de consola 952 passed, 1 skipped y 6 fallos de codificación en `memory-fixture.py`, reproducidos sobre una extracción de `82beff6`.

## Fase 4 — Actividad, errores y espera progresiva

**Estado**: completado · **Estimado**: 13,2h IA · **Real**: — · **Coste est.**: 1.995 € · **Tokens est.**: 9,47M

> Toca el servidor y el estado compartido de transiciones: la fase con más corrección.

### T-12 — U3a: rótulos de Actividad y nota única de tokens/coste ausentes

- **Descripción**: Los rótulos de subagentes pasan a «Subagentes con señal en el último minuto» y «Sin señal reciente»; tokens y coste ausentes aparecen en una sola nota por ficha; una cifra no medible sigue mostrando «—» con su explicación.
- **Estado**: completado
- **Cerrada**: 2026-12-14
- **Tiempo humano**: est. 1,7h · real —
- **Tiempo IA (ejec.)**: est. 0,6h · real —
- **Supervisión**: est. 0,15h (≈25 % IA) · real —
- **Previsión IA**: 0,40M in / 34k out tok · 3 €
- **Dependencias**: T-11
- **Tipo**: frontend
- **Archivos**: `skills/plugin-panel/assets/console-context.js`, `tests/console-live.test.mjs`
- **Cubre (tests)**: E2E-03
- **Changelog**: La vista Actividad rotula los subagentes «con señal en el último minuto» y «sin señal reciente», y explica en una sola nota por ficha que tokens y coste no se miden.
- **Verificación**:
  - `node --test tests/console-live.test.mjs` → verde con los rótulos nuevos y la nota única (CA-08)

**Criterios de aceptación**
- [x] Rótulos exactos de CA-08
- [x] Una sola nota por ficha para tokens y coste ausentes; «—» con explicación si no se mide

**Subtareas**
- [x] Rótulos
- [x] Nota única por ficha

**Notas**: Origen: `consola-ux` C03 (U3 transiciones con plan); horas y coste heredados de su evaluación, repartidos entre las tareas de la característica. Patron: cifras y fichas en `skills/plugin-panel/assets/console-context.js:225-245`.


RED: `tests/console-live.test.mjs (rotulos de subagentes, una nota por ficha, guion con explicacion)` falló con 3 de 3 en rojo por aserción: faltaban «Subagentes con señal en el último minuto», la nota «Tokens y coste» y la explicación del guion; node --test salió con exit 1 · 2026-12-14.

**Evidencia**: GREEN · 2026-12-14.

- `node --test tests/console-live.test.mjs` → exit 0, 42 pass / 0 fail (rótulos «Subagentes con señal en el último minuto» y «Sin señal reciente», una sola nota «Tokens y coste» por ficha, «—» con «Sin medir: la captura no está disponible» en los contadores).
- Los títulos de las pruebas de Node de las Fases 1-2 (`CA-01`…`CA-26`) rompían `tests/test_test_names_by_behaviour.py`; se renombraron por conducta (sin cambiar sus aserciones): ahora 172 passed.
- Deuda de documentación para T-26/T-31: `docs/guides/session-visibility.md` (+ espejo EN) y `skills/plugin-panel/references/control-center.md` siguen llamando «Agentes en curso» y «Sin actualizar» a los contadores.

### T-13 — P-05: índice lateral hash->slug escrito por `ledger-write.py`

- **Descripción**: Índice aparte, junto a `task-transitions.json`, con la correspondencia `hash -> slug de la iniciativa`, escrito por el escritor canónico del ledger. NO añade campos a la fila v1 de transición ni reutiliza el nombre de la iniciativa dentro de ella: los escritores de versiones anteriores y la caché instalada no notan nada.
- **Estado**: completado
- **Cerrada**: 2026-12-14
- **Tiempo humano**: est. 6,8h · real —
- **Tiempo IA (ejec.)**: est. 2,4h · real —
- **Supervisión**: est. 0,6h (≈25 % IA) · real —
- **Previsión IA**: 1,58M in / 138k out tok · 14 €
- **Dependencias**: T-12
- **Tipo**: backend
- **Archivos**: `agent-kits/shared/ledger-write.py`, `agent-kits/shared/agent-activity-store.py`, `agent-kits/shared/agent-activity.py`, `tests/test_ledger_write.py`, `tests/test_ledger_state_and_archive_writes_are_guarded.py`, `tests/test_plugin_panel_transitions.py`
- **Cubre (tests)**: —
- **Changelog**: El registro de cambios de estado guarda aparte a qué iniciativa pertenece cada tarea, sin alterar el formato de las filas existentes.
- **Verificación**:
  - `python -m pytest -q tests/test_ledger_write.py agent-kits/shared/test_ledger_write_transitions.py tests/test_ledger_state_and_archive_writes_are_guarded.py` → verde: suites del ledger completas
  - `python -m pytest -q tests/test_plugin_panel_transitions.py` → verde: escribir v1 sobre un fichero con índice y al revés no pierde transiciones

**Criterios de aceptación**
- [x] La fila v1 sigue cumpliendo `set(row) == TASK_EVENT_FIELDS` y `schema_version == 1` (`valid_task_transition`): no se añade ningún campo
- [x] Un test escribe con el formato v1 sobre un fichero que ya tiene el índice y al revés, sin pérdida de filas (condición 1 de la evaluación)
- [x] Las suites del ledger completas pasan: `ledger-write.py` es el escritor canónico

**Subtareas**
- [x] Formato y ubicación del índice
- [x] Escritura atómica desde `ledger-write.py`
- [x] Test con versiones mezcladas

**Notas**: Origen: `consola-ux` C03 (U3 transiciones con plan); horas y coste heredados de su evaluación, repartidos entre las tareas de la característica. Validador estricto: `agent-kits/shared/agent-activity.py:221-232`; escritura: `agent-kits/shared/agent-activity-store.py:575-625`, `ledger-write.py` (~562). Alternativa descartada: campo en la fila (exige una release previa que solo lo acepte, +1,0 h IA no incluida). Corrección al 100 %.


RED: `tests/test_plugin_panel_transitions.py (indice lateral task-plans.json)` falló con 5 de 6 en rojo: FileNotFoundError, no existía .ledger-write/task-plans.json; la fila v1 ya cumplía TASK_EVENT_FIELDS · 2026-12-14.

**Evidencia**: GREEN · 2026-12-14.

- `python -m pytest -q tests/test_ledger_write.py agent-kits/shared/test_ledger_write_transitions.py tests/test_ledger_state_and_archive_writes_are_guarded.py` → exit 0, 252 passed, 3 skipped (132,97 s).
- `python -m pytest -q tests/test_plugin_panel_transitions.py` → exit 0, 12 passed: índice `task-plans.json` junto a `task-transitions.json`, escrito bajo el mismo bloqueo y acotado a los planes con transiciones vigentes; un escritor anterior (solo filas v1) y el escritor con índice no pierden filas; un índice ilegible no impide registrar y se reconstruye; el lector anterior (`task_transitions`) sigue listando las filas.
- La fila v1 sigue siendo `set(row) == TASK_EVENT_FIELDS` con `schema_version == 1` (sin campo nuevo).

**Evidencia fix1** · RED `d701c48` / GREEN `ec38dd7` · 2026-12-14.

- RED: `tests/test_plugin_panel_transitions.py` falló con un índice de más de 64 KiB, un índice que es un directorio, un índice con `state_busy` simulado (todas las transiciones salían `unreadable` con 0 filas y el siguiente `record` no lo reparaba). GREEN: `_task_plans_read` lee cualquier fallo del índice como vacío y devuelve su firma para que el siguiente `record` lo reconstruya; un directorio no se toca (el `write` falla en silencio) y sus ficheros quedan intactos. 4 pytest nuevos (más el de basura, ya verde).
- `python -m pytest -q tests/test_plugin_panel_transitions.py` → 16 passed (el de 7 s incluido en la suite de la fase).

### T-14 — U3b servidor: resolución del plan y estado de lectura de transiciones

- **Descripción**: El servidor resuelve el plan de cada transición: con índice, por slug; para registros antiguos, por SHA-256[:16] del nombre de cada carpeta de `docs/roadmap/` del workspace activo, con coincidencia única o «Plan sin identificar». Devuelve el título de la tarea desde su `tasks.md`. `task_transitions` distingue «sin eventos» de «lectura fallida».
- **Estado**: completado
- **Cerrada**: 2026-12-14
- **Tiempo humano**: est. 7,3h · real —
- **Tiempo IA (ejec.)**: est. 2,6h · real —
- **Supervisión**: est. 0,65h (≈25 % IA) · real —
- **Previsión IA**: 1,72M in / 149k out tok · 15 €
- **Dependencias**: T-13
- **Tipo**: backend
- **Archivos**: `skills/plugin-panel/scripts/console_service.py`, `agent-kits/shared/agent-activity-store.py`, `tests/test_plugin_panel_transitions.py`, `tests/test_console_service.py`
- **Cubre (tests)**: —
- **Changelog**: La consola identifica la iniciativa y el título de cada cambio de estado de tarea, distingue «sin cambios» de «lectura fallida» y no adivina el plan cuando hay duda.
- **Verificación**:
  - `python -m pytest -q tests/test_plugin_panel_transitions.py tests/test_console_service.py` → verde: coincidencia única, cero o varias -> sin identificar, lectura ilegible distinta de vacía (CA-10, CA-11)

**Criterios de aceptación**
- [x] Hash sin coincidencia o con varias carpetas: «Plan sin identificar», sin aproximaciones (CA-10)
- [x] `task-transitions.json` ilegible da aviso; ausente o vacío no da aviso ni bloque (CA-11)
- [x] Dos carpetas con el mismo nombre en workspaces distintos: la resolución se acota al workspace activo

**Subtareas**
- [x] Resolución índice -> hash
- [x] Título desde `tasks.md`
- [x] Estado de lectura

**Notas**: Origen: `consola-ux` C03 (U3 transiciones con plan); horas y coste heredados de su evaluación, repartidos entre las tareas de la característica. Hoy `task_transitions` devuelve `[]` ante fallo: `agent-kits/shared/agent-activity-store.py:590-597`. Corrección al 100 % (estado compartido).


RED: `tests/test_console_service.py + tests/test_plugin_panel_transitions.py (resolución del plan y estado de lectura)` falló con 7 en rojo: KeyError iniciativa/plan_estado/task_transitions_status y AttributeError task_transitions_state inexistente · 2026-12-14.

**Evidencia**: GREEN · 2026-12-14.

- `python -m pytest -q tests/test_plugin_panel_transitions.py tests/test_console_service.py` → exit 0, 29 passed: iniciativa y título por transición, índice o hash único dentro del workspace, hash sin carpeta o índice que nombra una carpeta ajena = «sin_identificar» sin aproximar, `task_transitions_status: ok|unreadable` (fichero ilegible distinto de ausente/vacío).
- Coste observado en reposo (medición posterior): `actividad` pasa de 79.332 a 118.975 B/min por los campos añadidos a cada fila; pendiente de valorar si el servidor debe recortar a las 20 filas que muestra el cliente.

**Evidencia fix1** · RED `d701c48` / GREEN `ec38dd7` · 2026-12-14.

- Gap 1 (CWE-212): `titulo` e `iniciativa` pasan por `C.scrub(…, workspace.root)`; el test compara con el título de `service.plan()` y exige que ni el `ghp_…` ni el directorio personal salgan en `/actividad`. `_scrub_history` no necesita cubrir `task_transitions`: el resto de campos son vocabulario cerrado y los dos textos libres se depuran en `resolve_transitions`.
- Gap 3: caché de títulos por plan con la firma (mtime_ns, tamaño) de su `tasks.md` (64 entradas) y títulos solo para las 20 filas más recientes que pinta el cliente. Un segundo sondeo sin cambios hace 0 llamadas a `DATA.plan`; con 128 planes el primer sondeo hace ≤ 20; un ledger modificado se vuelve a leer.
- Gap 5: un `task-transitions.json` de 0 bytes o en blanco es `ok` sin filas ni aviso (también el siguiente `record` lo escribe).
RED: con los tests de `d701c48` sobre el código anterior, `python -m pytest -q -n 2 tests/test_plugin_panel_transitions.py tests/test_console_service.py` → `10 failed, 31 passed`. De T-14 fallan `test_a_task_title_in_a_transition_is_redacted_like_the_one_in_the_plan_view` (gap 1), `test_a_second_poll_without_changes_does_not_project_the_ledgers_again` y `test_many_plans_only_project_the_ledgers_of_the_rows_the_console_shows` (gap 3), `test_a_transitions_file_with_only_blanks_counts_as_empty_without_a_warning` y las tres variantes de `test_a_transitions_file_with_only_blanks_reads_as_empty_and_the_next_record_writes_it` (gap 5); los otros tres son del índice de T-13.
- Verificación tras el GREEN: `python -m pytest -q -n 2 tests/test_plugin_panel_transitions.py tests/test_console_service.py` → `41 passed in 32.80s` (orquestador, 2026-12-14, a petición de la revisión intento 2).

### T-15 — U3b cliente: «{iniciativa} · T-03 · {título}» y Ver tarea

- **Descripción**: `renderTransitions()` muestra iniciativa, tarea y título con **Ver tarea**, que abre el diálogo de tarea existente por navegación interna (sin URL nueva con datos). Aviso «No se pudieron leer los cambios de estado de tareas» si la lectura falla. Incluye los tests con versiones mezcladas de escritor y lector.
- **Estado**: completado
- **Cerrada**: 2026-12-14
- **Tiempo humano**: est. 8,2h · real —
- **Tiempo IA (ejec.)**: est. 2,9h · real —
- **Supervisión**: est. 0,72h (≈25 % IA) · real —
- **Previsión IA**: 1,91M in / 166k out tok · 16 €
- **Dependencias**: T-14
- **Tipo**: frontend
- **Archivos**: `skills/plugin-panel/assets/console-context.js`, `tests/console-live.test.mjs`, `tests/test_plugin_panel_transitions.py`
- **Cubre (tests)**: E2E-04
- **Changelog**: Cada cambio de estado en Actividad dice «iniciativa · tarea · título», ofrece «Ver tarea» y avisa si no se pudieron leer los cambios.
- **Verificación**:
  - `node --test tests/console-live.test.mjs` → verde con transiciones de dos iniciativas, plan sin identificar y aviso de lectura (CA-09..CA-11)
  - `python -m pytest -q tests/test_plugin_panel_transitions.py` → verde con versiones mezcladas

**Criterios de aceptación**
- [x] Dos transiciones `T-03` de iniciativas distintas muestran cada una la suya y Ver tarea abre la de su plan (CA-09)
- [x] Con plan sin identificar no se ofrece Ver tarea (CA-10)
- [x] Ver tarea no pone datos en la URL (CA-29)

**Subtareas**
- [x] Fila con iniciativa y título
- [x] Ver tarea por navegación interna
- [x] Aviso de lectura fallida

**Notas**: Origen: `consola-ux` C03 (U3 transiciones con plan); horas y coste heredados de su evaluación, repartidos entre las tareas de la característica. Patron: transiciones en `skills/plugin-panel/assets/console-context.js:163-181`; mensaje existente `plan_source_unavailable` en `control-center.js:26`.


RED: `tests/console-live.test.mjs (fila con iniciativa y título, Ver tarea, sin identificar, aviso de lectura)` falló con 4 de 7 en rojo por aserción: la fila mostraba solo T-03 y estados, sin Ver tarea ni aviso de lectura; node --test exit 1 · 2026-12-14.

**Evidencia**: GREEN · 2026-12-14.

- `node --test tests/console-live.test.mjs` → exit 0, 42 pass / 0 fail: dos transiciones de iniciativas distintas muestran «{iniciativa} · T-03 · {título}» y cada **Ver tarea** abre (`navigate('plan')` + `openTask`) la de su plan; «Plan sin identificar» sin botón; aviso «No se pudieron leer los cambios de estado de tareas» solo con lectura fallida; un servidor anterior (sin `plan_estado`) conserva la línea previa; **Ver tarea** no escribe en `history` ni lleva `href`.
- `python -m pytest -q tests/test_plugin_panel_transitions.py` → exit 0, 12 passed (incluye el lector anterior sobre un fichero con índice).
- Nota CA-29: `navigate('plan')` fija `plan=<id de 16 hex>` en el fragmento de la URL, igual que abrir un plan desde la cartera; la tarea y el título no llegan a la URL.

**Evidencia fix1** · RED `d701c48` / GREEN `ec38dd7` · 2026-12-14.

- Gap 4 (decisión del orquestador): el fragmento `#workspace=…&view=plan&plan=<id16>` es el estado de ruta que ya usaba la cartera y no cuenta como «datos». El test arranca el `control-center.js` real, pulsa **Ver tarea** y comprueba que lo escrito en la URL solo tiene las claves `workspace`, `view` y `plan` (16 hex) y no contiene título, iniciativa ni `T-`. Ya estaba en verde: la lógica era correcta y el test anterior no podía fallar.
- Gap 6: **Ver tarea** solo se ofrece si el título no es null; ante el 404 del detalle, el diálogo muestra «No se pudo leer la tarea» con el mensaje del error en vez de quedarse en «Leyendo la tarea…» (RED observado: título `Leyendo la tarea…`). El fixture de Node ganó `showModal`/`close`.
- `node --test tests/console-live.test.mjs` → exit 0, 45 pass / 0 fail.

### T-16 — U7: mensajes de `turn_budget` y `session_budget` separado en dos códigos

- **Descripción**: Mensaje propio para `turn_budget`. `session_budget` se separa en un código de conexiones ocupadas (8) y otro de registro lleno (128), con sus textos. Los topes no cambian.
- **Estado**: completado
- **Cerrada**: 2026-12-14
- **Tiempo humano**: est. 4,8h · real —
- **Tiempo IA (ejec.)**: est. 1,7h · real —
- **Supervisión**: est. 0,42h (≈25 % IA) · real —
- **Previsión IA**: 1,12M in / 98k out tok · 10 €
- **Dependencias**: T-11
- **Tipo**: backend
- **Archivos**: `skills/plugin-panel/scripts/console_sessions.py`, `skills/plugin-panel/assets/control-center.js`, `tests/test_console_sessions.py`, `tests/test_console_errors_and_live_region.py`
- **Cubre (tests)**: —
- **Changelog**: La consola distingue «ocho conexiones ocupadas», «límite de sesiones registradas» y «límite de envíos de la conversación» con mensajes propios.
- **Verificación**:
  - `python -m pytest -q tests/test_console_sessions.py tests/test_console_errors_and_live_region.py` → verde: tres textos exactos, dos códigos nuevos y topes sin cambio (CA-23)

**Criterios de aceptación**
- [x] Con 8 conexiones abiertas responde el código de conexiones y el texto «Hay ocho conexiones ocupadas...»; con 128 sesiones, el de registro lleno (CA-23)
- [x] `turn_budget` muestra su texto propio; los topes 8/128/256 no cambian
- [x] La línea que comprueba conexiones y sesiones a la vez se asigna al código correcto

**Subtareas**
- [x] Separar los tres sitios que lanzan `session_budget`
- [x] Textos en el cliente
- [x] Tests de los códigos

**Notas**: Origen: `consola-ux` C07 (U7 errores de sesiones); horas y coste heredados de su evaluación, repartidos entre las tareas de la característica. `session_budget` se lanza hoy en `skills/plugin-panel/scripts/console_sessions.py:72,122,131`; el mensaje genérico esta en `control-center.js:30,55`.


RED: `tests/test_console_sessions.py + tests/test_console_errors_and_live_region.py (códigos de presupuesto)` falló con 4 en rojo: DID NOT RAISE con session_connections/session_registry_full (el servidor lanzaba session_budget) y KeyError en los mensajes del cliente · 2026-12-14.

**Evidencia**: GREEN · 2026-12-14.

- `python -m pytest -q tests/test_console_sessions.py tests/test_console_errors_and_live_region.py` → exit 0, 28 passed: ocho conexiones → `session_connections`, 128 sesiones registradas → `session_registry_full` (tiene precedencia si coinciden), reanudar con ocho conexiones → `session_connections`, 256 envíos → `turn_budget`; los topes 8/128/256 no cambian; `session_budget` ya no existe ni en servidor ni en cliente; tres textos exactos de CA-23.
- `python -m pytest -q tests/test_control_center_http.py` (seguridad, CA-29) → verde junto a las anteriores (50 passed).

### T-17 — U11: espera progresiva del descubrimiento sin las horas de observación

- **Descripción**: La comparación del descubrimiento externo excluye las horas de observación. Con un proveedor de fixture que renueva su hora, la espera sube 15 -> 30 -> 60 -> 120 -> 120 s y un cambio real de hilos la devuelve a 15 s. Incluye una pasada de `console_measure.py` posterior, intercalada con la línea base.
- **Estado**: completado
- **Cerrada**: 2026-12-14
- **Tiempo humano**: est. 9,6h · real —
- **Tiempo IA (ejec.)**: est. 3,0h · real —
- **Supervisión**: est. 0,75h (≈25 % IA) · real —
- **Previsión IA**: 1,98M in / 172k out tok · 17 €
- **Dependencias**: T-02, T-16
- **Tipo**: backend
- **Archivos**: `skills/plugin-panel/scripts/console_service.py`, `tests/test_console_service.py`, `docs/roadmap/2026-12-09-memoria-visible/testing/`, `skills/plugin-panel/scripts/console_snapshots.py`, `skills/plugin-panel/scripts/console_measure.py`, `skills/plugin-panel/assets/console-context.js`, `tests/test_console_measure.py`, `tests/console-live.test.mjs` (deuda de las Fases 1 y 3 con destino T-17)
- **Cubre (tests)**: —
- **Changelog**: El descubrimiento de sesiones externas espacia sus lecturas (15 a 120 s) cuando nada cambia, y la medición de la consola rechaza un puerto ocupado por un listener comodín.
- **Verificación**:
  - `python -m pytest -q tests/test_console_service.py -k espera` → verde: 15 -> 30 -> 60 -> 120 -> 120 y vuelta a 15 s con cambio real (CA-27)
  - `python skills/plugin-panel/scripts/console_measure.py --runs 10 --json` → pasada posterior guardada junto a la línea base

**Criterios de aceptación**
- [x] Cinco lecturas con hora de observación nueva: la espera sube 15 -> 30 -> 60 -> 120 -> 120 s (CA-27)
- [x] Un cambio real de hilos devuelve la espera a 15 s
- [x] Si CA-27 ya pasa sin cambio (la deducción era falsa), U11 se reduce al test y se dice en Notas

**Subtareas**
- [x] Test que falla antes del cambio
- [x] Comparar sin horas
- [x] Pasada de medición posterior

**Notas**: Origen: `consola-ux` C11 (U11 espera progresiva); horas y coste heredados de su evaluación, repartidos entre las tareas de la característica. Comparación actual: `skills/plugin-panel/scripts/console_service.py:249-253`; constantes `NATIVE_MIN_AGE`/`NATIVE_MAX_AGE` en la línea 226. Revisión con Lente D (estado del servidor).

- (HECHO en T-17; deuda de la revisión de la Fase 3, intento 1) Tras un refresco fallido de Memoria, el sondeo de reintento devuelve `refreshing` con `status: partial` sin `refresh_failed`: la vista cambia el aviso a «Lectura parcial.» y lo reanuncia en cada reintento (`console_service.py:189`, `console-context.js:353-354`; sonda `scratchpad/mv/rev/f3/p3.py`). La espera progresiva debe conservar el aviso del fallo mientras dure.

- (HECHO en T-17; deuda de la revisión de la Fase 1, intento 2) Antes de medir: `console_measure.py` debe (a) rechazar con exit 2 un puerto con listener comodín en Winsock real (hoy `SO_EXCLUSIVEADDRUSE` en el socket propio no lo detecta; sonda `rev/f1-2/probe_wild.py`) y (b) declarar en el JSON si el árbol tenía cambios sin comitear al medir.

---


RED: `tests/test_console_service.py -k espera (+ listener comodín real, árbol con cambios, aviso de fallo de Memoria)` falló con espera: [15,15,15,15,15] != [15,30,60,120,120] (la hora de observación entraba en la comparación); comodín real: TimeoutExpired a 30 s en vez de exit 2; sin arbol_con_cambios; sin after_failure · 2026-12-14.

**Evidencia**: GREEN · 2026-12-14.

- `python -m pytest -q tests/test_console_service.py -k espera` → exit 0, 2 passed: con la hora de observación renovada la espera sube 15 → 30 → 60 → 120 → 120 s; un cambio real de hilos la devuelve a 15 s. La deducción de la evaluación era **cierta** (antes del cambio daba 15 s siempre), así que U11 no se reduce al test.
- Deuda de la Fase 3 (aviso de fallo de Memoria durante el reintento): `Snapshots.get` marca `freshness.after_failure` mientras el reintento corre tras un fallo; el servicio mantiene `refresh_failed` en `issues` y la vista conserva «El refresco falló…» sin pasar a «Lectura parcial». 1 pytest + 1 Node.
- Deuda de la Fase 1 (`console_measure.py`): (a) un connect de sondeo a `127.0.0.1:<puerto>` antes de enlazar rechaza con exit 2 un listener comodín real (test con subproceso y socket real: antes `TimeoutExpired`, ahora exit 2); (b) el informe declara `arbol_con_cambios` (true/false; null si git falla). `python -m pytest -q tests/test_console_measure.py` → 14 passed.
- `python skills/plugin-panel/scripts/console_measure.py --runs 10 --json` → exit 0, guardado en `testing/medicion-posterior-consola.json` junto a `linea-base-consola.json` (commit 2ca54bb, `arbol_con_cambios: true` solo por el propio ledger sin comitear). Mediana/p95/máx. (ms) y pet/min · B/min frente a la línea base: Inicio 8535/8905/8993 · 120 · 68.790 (8645/8912/8989 · 120 · 68.808); Plan 282/568/736 · 30 · 14.200 (431/851/863); Actividad 385/859/1019 · 60 · 118.976 (156/365/1078 · 60 · 79.332); Memoria con caché 12.122/12.198/12.255 · 30 · 25.493 (12.122/12.412/12.424 · 30 · 22.133); sin caché 2038/2093/2094 · 30 · 25.584 (2044/2302/2553 · 30 · 22.224). Medianas de Actividad y bytes suben por la resolución de plan por transición (T-14) y la medición no es comparable en carga (otra máquina ocupada).
- Archivos tocados fuera de la lista de T-17 y declarados aquí: `skills/plugin-panel/scripts/console_snapshots.py`, `skills/plugin-panel/scripts/console_measure.py`, `skills/plugin-panel/assets/console-context.js`, `tests/test_console_measure.py`, `tests/console-live.test.mjs`.

## Fase 5 — Sesiones

**Estado**: completado · **Estimado**: 5,2h IA · **Real**: — · **Coste est.**: 910 € · **Tokens est.**: 3,73M

> Todo en `console-sessions.js`: tareas serializadas en una sola rama.

### T-18 — U2: Sesiones con títulos llanos, recuento con mínimo y vacío por filtro

- **Descripción**: Títulos «Conversaciones que puedes continuar aquí» y «Encontradas en otras aplicaciones · solo consulta». El recuento usa `sessionCountLabel` (fuente única con Inicio). El vacío por filtro dice «No hay conversaciones con ese título» y ofrece **Quitar filtro**, que devuelve el foco al buscador.
- **Estado**: completado
- **Cerrada**: 2026-12-14
- **Tiempo humano**: est. 4,8h · real —
- **Tiempo IA (ejec.)**: est. 1,1h · real —
- **Supervisión**: est. 0,28h (≈25 % IA) · real —
- **Previsión IA**: 0,73M in / 63k out tok · 6 €
- **Dependencias**: T-17
- **Tipo**: frontend
- **Archivos**: `skills/plugin-panel/assets/console-sessions.js`, `skills/plugin-panel/assets/console-dom.js`, `tests/console-live.test.mjs`, `tests/e2e/control-center.mjs` (expectativa del recuento parcial, fix1)
- **Cubre (tests)**: E2E-05
- **Changelog**: Sesiones muestra el mismo recuento que Inicio (con «≥» si la lectura es parcial), títulos llanos para las conversaciones propias y las externas, y un vacío por filtro con «Quitar filtro».
- **Verificación**:
  - `node --test tests/console-live.test.mjs` → verde: recuento igual en Inicio y Sesiones, títulos y Quitar filtro con foco (CA-05..CA-07)

**Criterios de aceptación**
- [x] Cobertura parcial con 3 sesiones: mismo prefijo de mínimo en Inicio y Sesiones y un test afirma que Sesiones usa `sessionCountLabel` (CA-05)
- [x] Títulos exactos (CA-06)
- [x] Filtro sin aciertos: mensaje, **Quitar filtro**, foco al buscador y sin invitar a abrir sesión nueva (CA-07)

**Subtareas**
- [x] Títulos
- [x] Recuento único
- [x] Vacío por filtro

**Notas**: Origen: `consola-ux` C02 (U2 Sesiones); horas y coste heredados de su evaluación, repartidos entre las tareas de la característica. Patron: `skills/plugin-panel/assets/console-dom.js:58-62` (`sessionCountLabel`); texto antiguo en `console-sessions.js:66,224`.


RED: `tests/console-live.test.mjs (recuento compartido, títulos, vacío por filtro, Quitar filtro)` falló con 5 en rojo por aserción: Sesiones mostraba 3 en vez de «≥ 3», no usaba sessionCountLabel, títulos antiguos y el vacío por filtro no existía; node --test exit 1 · 2026-12-14.

**Evidencia**: GREEN · 2026-12-14. RED: `tests/console-live.test.mjs` falló con 5 pruebas en rojo (recuento 3 en vez de «≥ 3», Sesiones sin `sessionCountLabel`, títulos antiguos, sin vacío por filtro ni «Quitar filtro»); commit RED anterior al GREEN.

- `node --test tests/console-live.test.mjs` → exit 0, `ℹ tests 56 · pass 56 · fail 0` (con las pruebas de T-19 y T-20 ya incluidas). Recuento igual en Inicio y Sesiones con cobertura parcial; títulos «Conversaciones que puedes continuar aquí» y «Encontradas en otras aplicaciones · solo consulta»; el filtro sin aciertos dice «No hay conversaciones con ese título», no invita a abrir sesión y **Quitar filtro** vacía el campo, devuelve las tres conversaciones y enfoca el buscador.
- Deuda: `docs/guides/session-visibility.md` (+ espejo EN) sigue nombrando «Sesiones externas del proyecto»; va a T-26/T-31.

**Evidencia fix1** · 2026-12-14. RED: `tests/console-live.test.mjs` con 7 pruebas del fix1 en rojo (commit RED anterior al GREEN; la etiqueta `aria-label` y el texto «siguen debajo» entre ellas).

- Minor 4: `tests/e2e/control-center.mjs:81` espera ahora `'≥ 1'` con el fixture parcial (puppeteer no está instalado; `node --check` correcto) y se corrigió la afirmación contraria de la evidencia de T-19. Minor 5: la guía `session-visibility` (ES y EN) pasa al `Archivos` de T-26 con nota. Minor 6: `aria-label` del bloque externo = «Encontradas en otras aplicaciones · solo consulta».
- `node --test tests/console-live.test.mjs` → exit 0, `ℹ tests 63 · pass 63 · fail 0`.

### T-19 — U9: conversaciones propias primero e ID externos plegados

- **Descripción**: Las conversaciones propias van primero en el DOM y en el orden del tabulador; los ID externos se pliegan bajo «Datos técnicos» (`<details>`).
- **Estado**: completado
- **Cerrada**: 2026-12-14
- **Tiempo humano**: est. 6,0h · real —
- **Tiempo IA (ejec.)**: est. 1,7h · real —
- **Supervisión**: est. 0,42h (≈25 % IA) · real —
- **Previsión IA**: 1,12M in / 98k out tok · 10 €
- **Dependencias**: T-18
- **Tipo**: frontend
- **Archivos**: `skills/plugin-panel/assets/control-center.html`, `skills/plugin-panel/assets/console-sessions.js`, `skills/plugin-panel/assets/control-center.css`, `tests/test_console_snapshots.py`, `tests/fake-nodelist.mjs`, `tests/console-inventory.test.mjs` (arnés NodeList del fix2)
- **Cubre (tests)**: E2E-05
- **Changelog**: En Sesiones, las conversaciones que puedes continuar van primero y los identificadores de las sesiones externas quedan plegados bajo «Datos técnicos».
- **Verificación**:
  - `python -m pytest -q tests/test_console_snapshots.py` → verde con el nuevo orden del DOM
  - `node --test tests/console-live.test.mjs` → verde: con 30 sesiones externas el primer bloque es el propio (CA-25)

**Criterios de aceptación**
- [x] Con 30 sesiones externas el primer bloque del DOM y del tabulador es «Conversaciones que puedes continuar aquí» y los ID externos están en `<details>` (CA-25)
- [x] Los snapshots y E2E existentes que fijaban el orden antiguo se actualizan en la misma tarea

**Subtareas**
- [x] Orden de bloques
- [x] Plegado de ID
- [x] Snapshots

**Notas**: Origen: `consola-ux` C09 (U9 densidad de Sesiones); horas y coste heredados de su evaluación, repartidos entre las tareas de la característica. Mismo fichero que T-18 y T-20: serializadas. Patron: `skills/plugin-panel/assets/control-center.html:55-62`.


RED: `tests/console-live.test.mjs (orden propio primero, ID plegados)` falló con 2 en rojo por aserción: el inventario externo precedía a session-list en el HTML y los ID salían sin details «Datos técnicos»; node --test exit 1 · 2026-12-14.

**Evidencia**: GREEN · 2026-12-14. RED: `tests/console-live.test.mjs` falló con 2 pruebas en rojo (el inventario externo precedía a `session-list` en el HTML; los ID salían fuera de `<details>`); commit RED anterior al GREEN.

- `python -m pytest -q tests/test_console_snapshots.py` → exit 0, `3 passed in 0.26s` (no fijaba el orden del DOM: es de la clase `Snapshots`; sin cambios).
- `node --test tests/console-live.test.mjs` → exit 0, `ℹ tests 56 · pass 56 · fail 0`: el HTML pone `session-list` antes que `native-session-inventory`, sin `tabindex` positivo, y con 30 sesiones externas hay 30 `<details>` con «Datos técnicos» y ningún `<code>` con ID fuera de ellos. `tests/e2e/control-center.mjs` no fija el orden antiguo, pero su expectativa del recuento (`'1'`) cambiaba con T-18 (`'≥ 1'` con fixture parcial): corregida en el fix1.

**Evidencia fix1** · 2026-12-14. RED: `tests/console-live.test.mjs` con 7 pruebas del fix1 en rojo (firma con `observed_at` que rehacía el bloque y cerraba los `<details>`, foco perdido, padre nativo fuera de «Datos técnicos», texto «siguen debajo»); commit RED anterior al GREEN.

- Important 1: la firma del inventario ignora `observed_at` de los proveedores (como el servidor); con la misma firma solo se actualiza el texto «Leído: …»; si el bloque cambia de verdad se conservan los `<details>` abiertos y el foco por ID (`native-activity-link`, `native-technical-<id>`).
- Important 3: la tarjeta dice «Subagente de <título del padre>» o «Subagente de otra conversación»; el ID nativo del padre va dentro de «Datos técnicos». Minor 7: «Tus conversaciones siguen arriba.»
- `python -m pytest -q tests/test_console_snapshots.py` → exit 0 (3 passed, dentro de `183 passed` con errores, nombres y contraste).
- `node --test tests/console-live.test.mjs` → exit 0, `ℹ tests 63 · pass 63 · fail 0`.

**Evidencia fix2** · 2026-12-14. RED: `tests/console-live.test.mjs` con 15 pruebas en rojo tras endurecer el DOM falso (`TypeError: root.querySelectorAll(...).filter is not a function` en `activityOpen`, hora «Leído» congelada, `<summary>` sin `id` y foco perdido); commit RED anterior al GREEN.

- Critical: `activityOpen` usaba `.filter` sobre una `NodeList`; ahora `[...root.querySelectorAll('details')]`. Arnés: `tests/fake-nodelist.mjs` (`FakeNodeList`: iterable, `length`, `item`, `forEach`, sin `filter`/`map`) lo devuelven los dos DOM falsos (`console-live` y `console-inventory`), con una prueba que fija ese contrato. Barrido de `querySelectorAll(...).<método de array>` y `children.<método de array>` en todos los assets: solo había ese uso roto.
- Important: con la misma firma, «Leído: …» se reescribe con el proveedor del sondeo actual (por runtime). Important: el `id` estable va en el `<summary>` (`native-technical-<id>`; el `<details>` pasa a `native-details-<id>`) y el foco se restaura a ese `summary`.
- `python -m pytest -q tests/test_console_snapshots.py` → exit 0, 3 passed. `node --test tests/console-live.test.mjs` → exit 0, `ℹ tests 72 · pass 72 · fail 0`.

### T-20 — U6: `aria-current`, nombre accesible y foco por ID al refrescar

- **Descripción**: La conversación elegida lleva `aria-current="true"` y cada botón un nombre accesible con título, entorno, estado y antigüedad. El foco se conserva por ID cuando el sondeo renueva la lista sin desplazar la página (usa el ayudante de T-06).
- **Estado**: completado
- **Cerrada**: 2026-12-14
- **Tiempo humano**: est. 6,8h · real —
- **Tiempo IA (ejec.)**: est. 2,4h · real —
- **Supervisión**: est. 0,6h (≈25 % IA) · real —
- **Previsión IA**: 1,58M in / 138k out tok · 14 €
- **Dependencias**: T-19, T-06
- **Tipo**: frontend
- **Archivos**: `skills/plugin-panel/assets/console-sessions.js`, `skills/plugin-panel/assets/console-dom.js`, `tests/console-live.test.mjs`, `tests/test_console_errors_and_live_region.py`, `skills/plugin-panel/assets/console-context.js` (deuda de la Fase 2: respaldo de foco)
- **Cubre (tests)**: E2E-09
- **Changelog**: La lista de Sesiones marca la conversación elegida, da a cada botón un nombre completo y conserva el foco al renovarse; en Actividad el foco no se pierde si desaparece la ejecución enfocada.
- **Verificación**:
  - `node --test tests/console-live.test.mjs` → verde: `aria-current`, nombre accesible y foco estable tras sondeo (CA-19, CA-20)

**Criterios de aceptación**
- [x] La elegida lleva `aria-current="true"` y los botones tienen nombre con título, entorno, estado y antigüedad (CA-19)
- [x] Foco en la tercera conversación: un sondeo que no cambia IDs deja el foco ahí y la página no se desplaza (CA-20)
- [x] El foco no depende del orden antiguo de T-19

**Subtareas**
- [x] `aria-current` y nombre accesible
- [x] Foco por ID tras el sondeo
- [x] Caso del reordenado

**Notas**: Origen: `consola-ux` C06 (U6 accesibilidad); horas y coste heredados de su evaluación, repartidos entre las tareas de la característica. Patron actual: clase `selected` sin estado accesible en `skills/plugin-panel/assets/console-sessions.js:69-70`. Foco = estado (corrección al 100 %).

- (HECHO en T-20; deuda de la revisión de la Fase 2, intento 1) Si la ejecución enfocada desaparece tras el sondeo, el foco cae a `body` (`console-context.js:299`): darle un respaldo, como ya tiene `closeRun`.

---


RED: `tests/console-live.test.mjs (aria-current, nombre accesible, foco por ID, respaldo de foco de Actividad)` falló con 4 en rojo por aserción: las filas no tenían id ni aria-current, el foco caía a body tras el sondeo y al desaparecer la ejecución enfocada; node --test exit 1 · 2026-12-14.

**Evidencia**: GREEN · 2026-12-14. RED: `tests/console-live.test.mjs` falló con 4 pruebas en rojo (filas sin `id` ni `aria-current`, foco perdido tras el sondeo y al reordenar, foco a `body` si desaparece la ejecución enfocada); commit RED anterior al GREEN.

- `node --test tests/console-live.test.mjs` → exit 0, `ℹ tests 56 · pass 56 · fail 0`: la elegida lleva `aria-current="true"`, las demás ninguno, y cada fila el nombre «título · entorno · estado · antigüedad»; con el foco en la tercera, un sondeo que renueva la lista (y otro que la reordena) la deja enfocada por ID y con `preventScroll`.
- `python -m pytest -q tests/test_console_errors_and_live_region.py` → verde (200 passed junto a snapshots, nombres, contraste y rendimiento).
- Deuda de la Fase 2 saldada: `console-context.js` enfoca el encabezado «Sesiones y agentes observados» si la ejecución enfocada desaparece (archivo añadido a `Archivos`).

**Evidencia fix1** · 2026-12-14. RED: `tests/console-live.test.mjs` con 2 pruebas en rojo (foco perdido al quedar la lista vacía por sondeo y por filtro; el RED observado agotaba el temporizador sin foco en `session-search`); commit RED anterior al GREEN.

- Important 2: las salidas tempranas de `renderList` (vacío por filtro y sin sesiones) ejecutan el mismo respaldo: el foco vuelve a `session-search`.
- `node --test tests/console-live.test.mjs` → exit 0, `ℹ tests 63 · pass 63 · fail 0`; `python -m pytest -q tests/test_console_errors_and_live_region.py` → verde (183 passed en la suite conjunta).

## Fase 6 — Integraciones, Capacidades y ayuda

**Estado**: completado · **Estimado**: 9,8h IA · **Real**: — · **Coste est.**: 1.795 € · **Tokens est.**: 7,03M

> Serializada en `console-context.js`: T-21 -> T-25.

### T-21 — U4 servidor: estados de Integraciones con ruta relativa

- **Descripción**: `integrations()` distingue «sin servicios declarados», «servicios desactivados» y «configuración ilegible», con la ruta relativa y sin red fuera de `127.0.0.1`. No cambia la configuración que interpreta `integration-route.py`.
- **Estado**: completado
- **Cerrada**: 2026-12-15
- **Tiempo humano**: est. 6,5h · real —
- **Tiempo IA (ejec.)**: est. 2,0h · real —
- **Supervisión**: est. 0,5h (≈25 % IA) · real —
- **Previsión IA**: 1,32M in / 115k out tok · 11 €
- **Dependencias**: T-20
- **Tipo**: backend
- **Archivos**: `skills/plugin-panel/scripts/console_service.py`, `tests/test_console_service.py`, `tests/test_console_integrations_states.py`
- **Cubre (tests)**: —
- **Changelog**: Integraciones distingue «sin servicios declarados», «servicios desactivados» y «configuración ilegible», con el archivo relativo y sin comprobar ninguna conexión.
- **Verificación**:
  - `python -m pytest -q tests/test_console_service.py tests/test_console_integrations_states.py` → verde: tres workspaces de fixture, sin rutas absolutas y `socket` sustituido (CA-12, CA-14)

**Criterios de aceptación**
- [x] Tres fixtures (sin servicios; todos `enabled: false`; JSON inválido) dan los tres estados (CA-12)
- [x] Ninguna ruta absoluta en el mensaje de ilegible ni en el JSON
- [x] Un test sustituye `socket`: ninguna petición fuera de `127.0.0.1` (CA-14)

**Subtareas**
- [x] Tres estados
- [x] Ruta relativa
- [x] Test de red

**Notas**: Origen: `consola-ux` C04 (U4 Integraciones); horas y coste heredados de su evaluación, repartidos entre las tareas de la característica. Patron: `skills/plugin-panel/scripts/console_service.py:261-285` (`execution: not_run`). Lente C por rutas y servidor. Servidor al 100 %.


RED: `tests/test_console_integrations_states.py (estados de Integraciones)` falló con 6 en rojo por KeyError 'estado': la respuesta no distinguía sin servicios, desactivados e ilegible ni daba el archivo relativo · 2026-12-14.

**Evidencia**: GREEN · 2026-12-14. RED: `tests/test_console_integrations_states.py` falló con 6 pruebas por `KeyError: 'estado'` (la respuesta no distinguía los estados ni daba el archivo relativo); commit RED anterior al GREEN.

- `python -m pytest -q tests/test_console_service.py tests/test_console_integrations_states.py` → exit 0, `35 passed in 58.99s`: `estado` = `sin_servicios`, `desactivados`, `ilegible` (con `.claude/integrations.json` o `.claude/knowledge-services/taxonomy.json`) o `configurados`, `conexion: sin_comprobar`; sin rutas absolutas en ningún estado y `socket` sustituido (ninguna conexión fuera de `127.0.0.1`). `integration-route.py` no cambia.

**Evidencia fix1** · 2026-12-14. RED: `tests/test_console_integrations_states.py` con 5 pruebas en rojo (heredado jira/confluence con archivo equivocado o inexistente, varios archivos, integraciones desactivadas con taxonomía activa, bindings vacíos como «desactivados»); commit RED `579e11f`, GREEN `16afae3`.

- `estado.archivo`/`archivos` nombran los archivos leídos de verdad, en ruta relativa (`.claude/integrations.json`, `.claude/jira.json`, `.claude/confluence.json`, taxonomía; solo los fallidos si es ilegible); `{"version":1,"bindings":[]}` (rechazo en /setup) da «Sin servicios declarados».
- `python -m pytest -q tests/test_console_service.py tests/test_console_integrations_states.py` → exit 0, `42 passed in 203.46s`.

### T-22 — U4 cliente: tarjetas, operación en texto llano, Reintentar lectura y ayuda

- **Descripción**: El cliente pinta cada estado y **Reintentar lectura**, nombra la operación en texto llano («Permite solicitar lectura de tareas»), renombra el botón a **Preparar configuración en una conversación**, retira «puerto común» y «core» y añade la ayuda «¿Qué se ha comprobado?».
- **Estado**: completado
- **Cerrada**: 2026-12-15
- **Tiempo humano**: est. 7,9h · real —
- **Tiempo IA (ejec.)**: est. 2,4h · real —
- **Supervisión**: est. 0,6h (≈25 % IA) · real —
- **Previsión IA**: 1,58M in / 137k out tok · 14 €
- **Dependencias**: T-21
- **Tipo**: frontend
- **Archivos**: `skills/plugin-panel/assets/console-context.js`, `skills/plugin-panel/assets/control-center.html`, `tests/console-live.test.mjs`, `tests/test_console_errors_and_live_region.py`
- **Cubre (tests)**: E2E-06
- **Changelog**: Integraciones explica cada estado, ofrece «Reintentar lectura», describe las operaciones en texto llano y añade la ayuda «¿Qué se ha comprobado?».
- **Verificación**:
  - `node --test tests/console-live.test.mjs` → verde: estados, textos y botón (CA-12, CA-13)
  - `python -m pytest -q tests/test_console_errors_and_live_region.py` → verde: sin «puerto común» ni «core» en textos de UI

**Criterios de aceptación**
- [x] Título «Entornos y servicios configurados» y botón **Preparar configuración en una conversación** abre un borrador revisable sin enviarlo (CA-13)
- [x] Tarjeta de `task.read`: «Declarado en el proyecto · conexión sin comprobar» y «Permite solicitar lectura de tareas»
- [x] La ayuda nombra el archivo leído (ruta relativa), si es válido, el siguiente paso y que no se probó la conexión (CA-14)
- [x] En el caso ilegible no aparece la invitación a conectar

**Subtareas**
- [x] Estados y Reintentar
- [x] Operación en texto llano
- [x] Ayuda y borrador

**Notas**: Origen: `consola-ux` C04 (U4 Integraciones); horas y coste heredados de su evaluación, repartidos entre las tareas de la característica. Patron: `skills/plugin-panel/assets/console-context.js:312-347`.


RED: `tests/console-live.test.mjs + tests/test_console_errors_and_live_region.py (tarjetas, Reintentar lectura, ayuda, sin puerto común ni core)` falló con 6 Node en rojo por aserción (sin estados, sin Reintentar lectura ni ayuda, operación sin texto llano) y 1 pytest por «puerto común»/«core» en los textos · 2026-12-14.

**Evidencia**: GREEN · 2026-12-14. RED: `tests/console-live.test.mjs` con 6 pruebas en rojo y `tests/test_console_errors_and_live_region.py` con 1 (sin estados, Reintentar lectura ni ayuda; «puerto común» y «core» en los textos); commit RED anterior al GREEN.

- `node --test tests/console-live.test.mjs` → exit 0, `ℹ tests 76 · pass 76 · fail 0` (con T-25): títulos «Entornos y servicios configurados», «Sin servicios declarados», «Servicios desactivados», «Configuración ilegible · revisa .claude/integrations.json» con **Reintentar lectura** (sin invitación a conectar), «Declarado en el proyecto · conexión sin comprobar», «Permite solicitar lectura de tareas», botón **Preparar configuración en una conversación** y ayuda **¿Qué se ha comprobado?**.
- `python -m pytest -q tests/test_console_errors_and_live_region.py` → exit 0, `6 passed in 0.46s`: ni «puerto común» ni «core» en los textos de UI.

**Evidencia fix1** · 2026-12-14. RED: `tests/console-live.test.mjs` — el test de **Preparar configuración** no existía (Minor 5); el DOM falso no tenía `options`; commit RED `579e11f`, GREEN `16afae3`.

- Nueva prueba: pulsar **Preparar configuración en una conversación** abre el diálogo de sesión con el borrador «Preparar configuración» y no envía ninguna petición de escritura. La ayuda y el aviso ilegible usan `estado.archivo` corregido en T-21.
- `node --test tests/console-live.test.mjs` → exit 0, `ℹ tests 79 · pass 79 · fail 0`; `python -m pytest -q tests/test_console_errors_and_live_region.py` → exit 0, `6 passed in 1.06s`.

### T-23 — U5 datos: conflictos con las dos procedencias y tipo en la proyección

- **Descripción**: Comprueba y, si falta, añade como claves sin renombrar los datos de `runtime`, `kind`, `name` e `ids` y `extensions.conflicts` en la proyección del catálogo que recibe el cliente (conflictos de más de dos piezas: se listan todas).
- **Estado**: completado
- **Cerrada**: 2026-12-15
- **Tiempo humano**: est. 4,6h · real —
- **Tiempo IA (ejec.)**: est. 1,3h · real —
- **Supervisión**: est. 0,33h (≈25 % IA) · real —
- **Previsión IA**: 0,86M in / 75k out tok · 7 €
- **Dependencias**: T-22
- **Tipo**: backend
- **Archivos**: `skills/plugin-panel/scripts/console_service.py`, `agent-kits/shared/project-pieces.py`, `tests/test_panel_catalogo_ui.py`, `tests/test_console_service.py`
- **Cubre (tests)**: —
- **Changelog**: El catálogo de capacidades informa, de cada conflicto de nombres, el ámbito, el entorno y la fuente relativa de todas las piezas implicadas.
- **Verificación**:
  - `python -m pytest -q tests/test_panel_catalogo_ui.py tests/test_console_service.py` → verde: el cliente recibe conflictos con ambas procedencias y el tipo

**Criterios de aceptación**
- [x] El cliente recibe de cada conflicto ámbito, entorno y fuente relativa de todas las piezas implicadas (CA-17)
- [x] Ninguna clave existente se renombra

**Subtareas**
- [x] Verificar la proyección actual
- [x] Añadir claves si faltan

**Notas**: Origen: `consola-ux` C05 (U5 Capacidades); horas y coste heredados de su evaluación, repartidos entre las tareas de la característica. Patron: `agent-kits/shared/project-pieces.py:730-743`. `project-pieces.py` no cambia de contrato si las claves ya existen.


RED: `tests/test_console_service.py (procedencias de conflicto)` falló con KeyError 'procedencias': el cliente no recibía ámbito, entorno y fuente de cada pieza del conflicto · 2026-12-14.

**Evidencia**: GREEN · 2026-12-14. RED: `tests/test_console_service.py` falló con `KeyError: 'procedencias'` (el cliente no recibía las procedencias de cada conflicto); commit RED anterior al GREEN.

- `python -m pytest -q tests/test_panel_catalogo_ui.py tests/test_console_service.py` → exit 0, `29 passed in 39.72s`: cada conflicto trae `procedencias` (`ambito`, `entorno`, `fuente` relativa) de todas las piezas, incluida la del bundle; las claves existentes (`runtime`, `kind`, `name`, `ids`, `bundled_source`, `resolution`) no cambian y no hay rutas absolutas. `project-pieces.py` no cambia: la proyección se completa en el servicio de la consola.

### T-24 — U5 cliente: tres grupos, filtros de ámbito/entorno/tipo, conflictos y vacío

- **Descripción**: Título «Qué puedes usar en este proyecto»; grupos «Especialistas», «Procedimientos y comandos» y «Herramientas y automatizaciones»; filtros de ámbito, entorno y tipo (P-08) combinados con el buscador; conflictos con las dos procedencias; «No se pudo leer el catálogo» + **Volver a consultar** distinto de «Ninguna coincidencia · Quitar filtros»; la etiqueta de tipo deja de usar el estilo de «Sin conexión»; acción **Preparar mensaje para usar este procedimiento**.
- **Estado**: completado
- **Cerrada**: 2026-12-15
- **Tiempo humano**: est. 9,8h · real —
- **Tiempo IA (ejec.)**: est. 2,8h · real —
- **Supervisión**: est. 0,7h (≈25 % IA) · real —
- **Previsión IA**: 1,85M in / 160k out tok · 16 €
- **Dependencias**: T-23
- **Tipo**: frontend
- **Archivos**: `skills/plugin-panel/assets/console-context.js`, `skills/plugin-panel/assets/control-center.css`, `tests/console-inventory.test.mjs`, `tests/test_panel_catalogo_ui.py`, `skills/plugin-panel/scripts/console_snapshots.py`, `skills/plugin-panel/scripts/control_center.py`, `tests/test_console_service.py` (fix1)
- **Cubre (tests)**: E2E-07
- **Changelog**: Capacidades se organiza en tres grupos, con filtros de ámbito, entorno y tipo junto al buscador, conflictos con sus dos procedencias y un aviso propio si el catálogo no se pudo leer.
- **Verificación**:
  - `node --test tests/console-inventory.test.mjs` → verde: grupos, filtros combinados, conflictos, vacío frente a ilegible (CA-15..CA-18)
  - `python -m pytest -q tests/test_panel_catalogo_ui.py` → verde

**Criterios de aceptación**
- [x] Tres grupos con los títulos exactos y la etiqueta de tipo sin el estilo de conexión (CA-15)
- [x] Filtros de ámbito, entorno y tipo combinados con el buscador; sin coincidencias aparece «Ninguna coincidencia · Quitar filtros» (CA-16, P-08)
- [x] Conflicto: las dos procedencias junto al nombre (CA-17)
- [x] Catálogo `unavailable`: «No se pudo leer el catálogo» + **Volver a consultar** (CA-18)

**Subtareas**
- [x] Grupos y estilos
- [x] Tres filtros + buscador
- [x] Conflictos, vacío e ilegible

**Notas**: Origen: `consola-ux` C05 (U5 Capacidades); horas y coste heredados de su evaluación, repartidos entre las tareas de la característica. Patron: `skills/plugin-panel/assets/console-context.js:350-387`. Tres filtros más buscador multiplican los casos: usar tabla de casos en el test.


RED: `tests/console-inventory.test.mjs (grupos, filtros, conflictos, ilegible)` falló con 10 en rojo: addEventListener de null/aserciones; sin título, grupos, filtros, Quitar filtros ni Volver a consultar · 2026-12-14.

**Evidencia**: GREEN · 2026-12-14. RED: `tests/console-inventory.test.mjs` con 10 pruebas en rojo (sin título, grupos, filtros, «Quitar filtros» ni «Volver a consultar»); commit RED anterior al GREEN.

- `node --test tests/console-inventory.test.mjs` → exit 0, `ℹ tests 14 · pass 14 · fail 0`: título «Qué puedes usar en este proyecto» y grupos «Especialistas», «Procedimientos y comandos», «Herramientas y automatizaciones»; etiqueta de tipo sin el estilo de conexión; tabla de cinco combinaciones de ámbito, entorno, tipo y buscador; «Ninguna coincidencia» con **Quitar filtros**; conflicto con las dos procedencias; «No se pudo leer el catálogo» con **Volver a consultar**; acción **Preparar mensaje para usar este procedimiento**.
- `python -m pytest -q tests/test_panel_catalogo_ui.py` → exit 0, `5 passed in 6.86s`.

**Evidencia fix1** · 2026-12-14. RED: 2 pytest (`Volver a consultar` y el intervalo mínimo por la caché real) y 4 Node en `tests/console-inventory.test.mjs` (ruta `catalog/refresh`, todas las procedencias, filtro tras cambiar de workspace, foco de **Quitar filtros**) en rojo; commit RED `579e11f`, GREEN `16afae3`.

- `Snapshots.get(..., force=True)` salta la edad de 60 s con un intervalo mínimo de 2 s y conserva el tope de hilos; ruta `GET catalog/refresh`; el botón la usa. Conflictos: se unen las procedencias de todas las entradas de la pieza. `catalogFilters` se reinicia en `clear()` y si su valor ya no tiene opción; **Quitar filtros** enfoca el buscador. Archivos añadidos: `skills/plugin-panel/scripts/console_snapshots.py`, `skills/plugin-panel/scripts/control_center.py`, `tests/test_console_service.py`.
- `node --test tests/console-inventory.test.mjs` → exit 0, `ℹ tests 18 · pass 18 · fail 0`; `python -m pytest -q tests/test_panel_catalogo_ui.py` → exit 0, `5 passed in 5.10s`; snapshots, HTTP y nombres: `197 passed`.

### T-25 — U8: «Cómo empezar» con cinco objetivos

- **Descripción**: El diálogo de ayuda ofrece cinco objetivos, cada uno con un ejemplo e **Ir a la sección**, que navega y cierra. Escape cierra sin navegar y el foco vuelve al botón de ayuda. «Buscar una decisión» usa los textos de E1/E2 ya entregados.
- **Estado**: completado
- **Cerrada**: 2026-12-15
- **Tiempo humano**: est. 6,0h · real —
- **Tiempo IA (ejec.)**: est. 1,3h · real —
- **Supervisión**: est. 0,33h (≈25 % IA) · real —
- **Previsión IA**: 0,86M in / 75k out tok · 7 €
- **Dependencias**: T-24
- **Tipo**: frontend
- **Archivos**: `skills/plugin-panel/assets/control-center.html`, `skills/plugin-panel/assets/control-center.js`, `tests/console-live.test.mjs`
- **Cubre (tests)**: E2E-08
- **Changelog**: La ayuda pasa a ser «Cómo empezar»: cinco objetivos con un ejemplo y un botón «Ir a la sección» que navega y cierra.
- **Verificación**:
  - `node --test tests/console-live.test.mjs` → verde: cinco objetivos, navegar y cerrar, Escape sin navegar (CA-24)

**Criterios de aceptación**
- [x] Los cinco objetivos de CA-24, cada uno con ejemplo e Ir a la sección
- [x] Escape cierra sin navegar y el foco vuelve al botón de ayuda
- [x] Ir a la sección no pone datos en la URL (CA-29)

**Subtareas**
- [x] Contenido de los cinco objetivos
- [x] Navegación y foco

**Notas**: Origen: `consola-ux` C08 (U8 Cómo empezar); horas y coste heredados de su evaluación, repartidos entre las tareas de la característica. Patron: `skills/plugin-panel/assets/control-center.html:80`.

---


RED: `tests/console-live.test.mjs (Cómo empezar)` falló con 3 en rojo por aserción: sin help-goals, sin cinco objetivos ni título «Cómo empezar» · 2026-12-14.

**Evidencia**: GREEN · 2026-12-14. RED: `tests/console-live.test.mjs` con 3 pruebas en rojo (sin `help-goals`, sin los cinco objetivos, título antiguo); Escape con retorno de foco ya funcionaba; commit RED anterior al GREEN.

- `node --test tests/console-live.test.mjs` → exit 0, `ℹ tests 76 · pass 76 · fail 0`: cinco objetivos en orden con ejemplo e **Ir a la sección**, que navega y cierra; Escape cierra sin navegar y el foco vuelve al botón de ayuda; la URL solo lleva `workspace` y `view`.
- No había deuda de fases anteriores con destino T-21..T-25.

**Evidencia fix1** · 2026-12-14. RED: 2 pruebas en `tests/console-live.test.mjs` con el evento `close` del DOM falso ya asíncrono (tras **Ir a la sección** y tras elegir en la paleta, el foco volvía al botón de ayuda/paleta después de `main.focus()`); commit RED `579e11f`, GREEN `16afae3`.

- `app.closeDialog(id,{returnFocus:false})` marca el diálogo para que el `close` tardío no devuelva el foco; lo usan **Ir a la sección** y la paleta. Escape sigue devolviendo el foco al botón de ayuda.
- `node --test tests/console-live.test.mjs` → exit 0, `ℹ tests 79 · pass 79 · fail 0`.

## Fase 7 — Guía, pruebas y cierre de la consola

**Estado**: en-progreso · **Estimado**: 9,5h IA · **Real**: — · **Coste est.**: 1.655 € · **Tokens est.**: 6,80M

> Hito de consola-ux. No depende de kairos-memory.

### T-26 — U12: guía de uso de la consola y glosario (ES + EN)

- **Descripción**: `docs/guides/console.md` y su espejo `docs/en/guides/console.md`: las cinco secciones (que responde, que mirar primero, tres usos concretos, fuente y frescura), Memoria incluida con los textos entregados de E1/E2, y el glosario. Enlaces desde `docs/guides/dashboard.md`, `docs/PLUGIN-PANEL.md`, `skills/plugin-panel/references/control-center.md` y sus espejos.
- **Estado**: completado
- **Tiempo humano**: est. 14,4h · real —
- **Tiempo IA (ejec.)**: est. 3,9h · real —
- **Supervisión**: est. 0,97h (≈25 % IA) · real —
- **Previsión IA**: 2,57M in / 224k out tok · 22 €
- **Dependencias**: T-25
- **Tipo**: docs
- **Archivos**: `docs/guides/console.md`, `docs/en/guides/console.md`, `docs/guides/dashboard.md`, `docs/en/guides/dashboard.md`, `docs/PLUGIN-PANEL.md`, `docs/en/PLUGIN-PANEL.md`, `skills/plugin-panel/references/control-center.md`, `docs/README.md`, `docs/en/README.md`, `docs/guides/session-visibility.md`, `docs/en/guides/session-visibility.md` (guía de sesiones: pasa a llamar «Encontradas en otras aplicaciones · solo consulta» al bloque externo y a los contadores de Actividad «Subagentes con señal en el último minuto» / «Sin señal reciente»; deuda de T-12 y T-18)
- **Cubre (tests)**: —
- **Changelog**: Hay una guía de la consola, en español e inglés, que explica por sección qué responde cada vista, dónde mirar primero, tres usos y de dónde vienen los datos, con glosario.
- **Verificación**:
  - lectura: cada texto de UI citado en la guía coincide con el entregado (grep de las cadenas en `skills/plugin-panel/assets/`); cinco secciones y glosario presentes; espejo EN equivalente; estilo de `agent-kits/shared/docs-style.md` → coincide
  - `python scripts/lint_plugin.py` → sin avisos nuevos de rutas ni comandos citados

**Criterios de aceptación**
- [x] La guía cubre las cinco secciones y el glosario en ES y EN (CA-28)
- [x] Los textos de UI citados coinciden con los entregados
- [x] Enlazada desde `dashboard.md`, `PLUGIN-PANEL.md` y sus espejos; sin tokens ni fragmentos de enlace de arranque (CA-29)
- [x] Afirmaciones sobre Codex y OpenCode con cita (`user-handbooks`)

**Subtareas**
- [x] Guía ES
- [x] Espejo EN
- [x] Enlaces y espejos

**Notas**: Origen: `consola-ux` C12 (U12 guía ES+EN); horas y coste heredados de su evaluación, repartidos entre las tareas de la característica. Dueño único de la guía, incluida la sección Memoria: `memoria-visible` no la presupuesta.

**Evidencia**: GREEN · 2026-12-15. RED (prosa, sin TDD): `ls docs/guides/console.md docs/en/guides/console.md` → «No such file or directory» antes de escribirlas; la deuda de T-12 y T-18 seguía en `session-visibility.md` («Agentes en curso», «Sin actualizar», «Sesiones externas del proyecto»).

- Lectura de las cadenas de UI: cada texto entre «…» o en **negrita** de `docs/guides/console.md` se buscó en `skills/plugin-panel/assets/*.js|html`; solo quedan fuera las plantillas dinámicas («Lectura obtenida a las HH:MM · hace N s», «Configuración ilegible · revisa <archivo>», «≥ N») → coincide. Cinco secciones (Sesiones, Actividad, Memoria, Integraciones, Capacidades), «Cómo empezar» y glosario en ES y EN; espejo EN con redacción propia; estilo de `agent-kits/shared/docs-style.md` (frases cortas, voz activa, títulos que son preguntas, rutas reales).
- Enlaces desde `dashboard.md`, `PLUGIN-PANEL.md`, `skills/plugin-panel/references/control-center.md`, `docs/README.md` y sus espejos EN; sin tokens ni fragmentos de enlace de arranque. Las afirmaciones sobre Codex y OpenCode remiten a la guía de visibilidad de sesiones (`user-handbooks`).
- Deuda saldada: `session-visibility.md` y su espejo EN usan «Encontradas en otras aplicaciones · solo consulta», «Subagentes con señal en el último minuto» y «Sin señal reciente». La tabla de estados conserva «Sin actualizar» porque sigue siendo el estado de la tarjeta de un grupo.
- `python scripts/lint_plugin.py` → exit 0, `10 agentes · 0 errores · 16 avisos` (los 16 ya existían; ninguno cita rutas o comandos nuevos).

TDD n/a: revisión de guías y glosario.

**Seguimiento del 15 de diciembre**. Guías ES/EN contrastadas con las cinco vistas, la ayuda y los textos de la consola.

### T-27 — E3a: medición posterior, publicación en `observability` y decisión sobre E3b

- **Descripción**: Segunda medición intercalada con la línea base tras U11, E1 y E2; publica la cifra con commit y fecha en `docs/observability.md` y su espejo EN y escribe la decisión sobre E3b con el umbral confirmado (P-01 reformulado: 5 s no se aplica al retraso que explica la caché de 10 s de Memoria).
- **Estado**: completado
- **Tiempo humano**: est. 3,2h · real —
- **Tiempo IA (ejec.)**: est. 1,0h · real —
- **Supervisión**: est. 0,25h (≈25 % IA) · real —
- **Previsión IA**: 0,66M in / 57k out tok · 6 €
- **Dependencias**: T-26
- **Tipo**: docs
- **Archivos**: `docs/observability.md`, `docs/en/observability.md`, `docs/roadmap/2026-12-09-memoria-visible/testing/`, `skills/plugin-panel/scripts/panel_data.py`, `skills/plugin-panel/scripts/console_service.py`, `agent-kits/shared/agent-activity-store.py`, `tests/test_console_service.py`, `tests/test_plugin_panel_transitions.py` (deuda de las Fases 4 y 5)
- **Cubre (tests)**: —
- **Changelog**: La consola carga una vez el lector del ledger, reintenta una lectura ocupada de los cambios de estado y muestra en «Leído» la hora de la última lectura buena; la medición de coste queda publicada.
- **Verificación**:
  - `python skills/plugin-panel/scripts/console_measure.py --runs 10 --json` → exit 0; cifra posterior junto a la base
  - lectura: `docs/observability.md` y su espejo EN dan la cifra con commit y fecha y la decisión «no necesario» o «abrir spec» → presente

**Criterios de aceptación**
- [x] Cifra publicada con commit y fecha en los dos idiomas (CA-10)
- [x] Decisión sobre E3b escrita con el umbral confirmado
- [x] Las pasadas están intercaladas y la dispersión declarada

**Subtareas**
- [x] Pasada posterior
- [x] Publicar y decidir

**Deuda recibida (revisión intento 3 de la Fase 5, 2026-12-14)**: «Leído: hh:mm» del inventario externo avanza con cada intento fallido porque el backend pone `observed_at` aunque el proveedor esté `unavailable` (`console_claude.py:178-180`, `console_service.py:306-311`; cliente `console-sessions.js:29,43`). Al medir la frescura en E3a, decidir si «Leído» debe ser la hora de la última lectura buena.

**Deuda recibida (revisión intento 2 de la Fase 4, 2026-12-14)**: (1) el primer sondeo de Actividad cuesta ~0,35 s por plan distinto entre las 20 filas visibles porque cada `DATA.plan` reimporta `ledger-view.py` (`panel_data.py:53-66`; hasta ~7,5 s con 20 planes, ~1 s en el caso realista); el mismo pico vuelve cuando la caché de títulos llega a 64 y se vacía. (2) Con un escritor concurrente, ~4 % de las lecturas de `task-transitions.json` salen `unreadable` por `state_busy` y Actividad muestra un instante el aviso de lectura. Medir ambos en E3a y, si se confirman, cargar `ledger-view` una vez por proceso y reintentar la lectura con espera corta.

**Notas**: Origen: `memoria-visible` C03 (E3a medición de la consola); horas y coste heredados de su evaluación, repartidos entre las tareas de la característica. Se mide después de E1/E2 y U11 para no publicar una cifra que el cambio invalide.


RED: `tests/test_console_service.py + tests/test_plugin_panel_transitions.py (ledger-view una vez, state_busy, Leído)` falló con 5 en rojo: ledger-view se recargaba en cada llamada, state_busy daba unreadable al primer intento y Leído avanzaba con el proveedor caído · 2026-12-15.

**Evidencia**: GREEN · 2026-12-15. RED: `tests/test_console_service.py` (ledger-view cargado una vez; «Leído» con la última lectura buena, 3 pruebas) y `tests/test_plugin_panel_transitions.py` (reintento de `state_busy`) fallaron antes del cambio; commit RED anterior al GREEN.

- Medición confirmada antes del cambio: 10 cargas de `ledger-view.py` = 1,09 s (~0,11 s por plan distinto). Ahora `panel_data._load_ledger_view` se carga una vez por proceso. `task_transitions_state` reintenta hasta 3 veces con 50 ms si el fichero está ocupado y, si sigue ocupado, termina `unreadable`. «Leído» pasa a ser la hora de la última lectura buena de cada proveedor (sin hora si nunca la hubo): la decisión de la deuda de la Fase 5.
- `python skills/plugin-panel/scripts/console_measure.py --runs 10 --json` → exit 0, `fuente: medido`, commit `5e09fe1`, árbol limpio, 2026-12-15, guardado en `testing/medicion-final-consola.json` junto a `linea-base-consola.json`. Mediana/p95/máx. (ms) y pet/min: Inicio 8.563/8.863/18.870 · 120; Plan 138/239/356 · 30; Actividad 269/439/549 · 60 (118.956 B/min frente a 79.332 por la resolución del plan); Memoria con caché 12.121/12.258/12.258 · 30; sin caché 2.028/2.207/2.214 · 30. Dispersión entre medianas de pasada: Inicio 5.987 ms, Plan 145, Actividad 315, Memoria 144 y 104.
- Lectura: `docs/observability.md` y `docs/en/observability.md` publican la cifra con commit y fecha y la decisión sobre E3b: **abrir spec**, por peticiones y no por latencia (Inicio 120 pet/min > 60 del umbral de P-01; los p95 > 5 s de Inicio y Memoria los explican las cachés de 5 y 10 s). Umbral confirmado el 15 de diciembre. Primero se estudia la reducción de peticiones.
- Archivos tocados fuera de la lista de la tarea (deuda recibida de las Fases 4 y 5): `skills/plugin-panel/scripts/panel_data.py`, `skills/plugin-panel/scripts/console_service.py`, `agent-kits/shared/agent-activity-store.py`, `tests/test_console_service.py`, `tests/test_plugin_panel_transitions.py`.

TDD n/a: publicación de mediciones y decisión P-01.

**Seguimiento del 15 de diciembre**. P-01 confirmado el 15 de diciembre. Prioridad acordada de reducir las peticiones antes de valorar SSE. Véase [el estudio](testing/p01.md).

### T-28 — E2E Playwright de los `[GWT]` de UI de consola-ux y memoria-visible

- **Descripción**: Los escenarios E2E del `test-plan.md` sobre el workspace de fixture creado en T-08, con `qa` en local. Resultado por escenario en `testing/`.
- **Estado**: completado
- **Tiempo humano**: est. 5,5h · real —
- **Tiempo IA (ejec.)**: est. 1,9h · real —
- **Supervisión**: est. 0,47h (≈25 % IA) · real —
- **Previsión IA**: 1,25M in / 109k out tok · 11 €
- **Dependencias**: T-26
- **Tipo**: test
- **Archivos**: `docs/roadmap/2026-12-09-memoria-visible/test-plan.md`, `docs/roadmap/2026-12-09-memoria-visible/testing/`, `docs/roadmap/2026-12-09-consola-ux/testing/`, `skills/plugin-panel/scripts/console_snapshots.py`, `skills/plugin-panel/assets/console-context.js`, `agent-kits/shared/knowledge-view.py`, `agent-kits/shared/test_knowledge_view.py`, `tests/test_control_center_http.py`, `tests/console-inventory.test.mjs` (deuda de las Fases 3 y 6)
- **Cubre (tests)**: E2E-01, E2E-02, E2E-03, E2E-04, E2E-05, E2E-06, E2E-07, E2E-08, E2E-09
- **Changelog**: Los escenarios de interfaz de la consola se ejecutan con un navegador real; «Volver a consultar» muestra la espera en vez del error y la memoria recorta el texto antes que la sucesión.
- **Verificación**:
  - `python agent-kits/qa/coverage-check.py docs/roadmap/2026-12-09-memoria-visible` → cada tarea de UI cubierta por al menos un escenario
  - lectura: `testing/` contiene la ejecución de E2E-01..E2E-09 con captura y resultado → todos pasan o hay incidencia abierta

**Criterios de aceptación**
- [x] E2E-01..E2E-09 ejecutados con Playwright solo local y resultado en `testing/`
- [x] Si Chromium esta bloqueado, se declara y se abre incidencia, no se omite

**Subtareas**
- [x] Levantar consola con fixture
- [x] Ejecutar escenarios
- [x] Registrar capturas

**Deuda recibida (revisión intento 2 de la Fase 6, 2026-12-15)**: (1) durante el recálculo forzado tras un fallo, `catalog/refresh` responde `unavailable` con `freshness: refreshing, after_failure: true` y la consola vuelve a pintar «No se pudo leer el catálogo» hasta el siguiente sondeo (`console_snapshots.py:34`, `console-context.js:662`): debe mostrar la carga. (2) Ningún test HTTP cubre la ruta `catalog/refresh` de `control_center.py:122` (incluida su protección Host/Origin/cookie+Bearer); el E2E o una prueba de `test_control_center_http.py` debe fijarla. Sondas en el scratchpad `mv/rev/f6-2/` (`snap2.py`, `test_http_refresh.py`).

**Notas**: Origen: `consola-ux` C13 (Transversal consola); horas y coste heredados de su evaluación, repartidos entre las tareas de la característica. Defectos de UI que solo salen en navegador real (`session-visibility`). Ver `test-plan.md`.

- (deuda de la revisión de la Fase 3, intento 1) Al pasar de 64 KiB, `bound_output` de `knowledge-view.py:464-470` retira antes la sucesión y las citas que el texto; debe recortar primero el texto para que la sucesión siga siendo lo primero que se ve (CA-06/07; sonda `scratchpad/mv/rev/f3/p5.py`).


RED: `tests/test_control_center_http.py + tests/console-inventory.test.mjs + agent-kits/shared/test_knowledge_view.py` falló con knowledge-view descartaba la sucesión antes que el texto y la consola volvía a pintar el error durante el recálculo forzado del catálogo · 2026-12-15.

**Evidencia**: GREEN · 2026-12-15. RED: `tests/test_control_center_http.py` no cubría `catalog/refresh`; `tests/console-inventory.test.mjs` pintaba «No se pudo leer el catálogo» durante el recálculo forzado; `agent-kits/shared/test_knowledge_view.py` perdía la sucesión antes que el texto; commit RED anterior al GREEN.

- Playwright 1.62.1 y Chromium de la caché local de `npx` (sin descargar nada), solo `127.0.0.1` con datos de fixture: **37 pruebas, 37 pasan** (1,7 min) para E2E-01..E2E-09. Nuevas especificaciones en `docs/roadmap/2026-12-09-memoria-visible/testing/`: `E2E-04..E2E-07.spec.mjs`, las pruebas de Sesiones de `E2E-09.spec.mjs`, `fixtures/console-routes.mjs` y tres capturas de fixture en `capturas/`. Las especificaciones importan `@playwright/test`, que el repositorio no instala: se ejecutaron con un shim temporal fuera del repositorio que reexporta `playwright/test.mjs`.
- `python agent-kits/qa/coverage-check.py docs/roadmap/2026-12-09-memoria-visible/tasks.md docs/roadmap/2026-12-09-memoria-visible/test-plan.md docs/roadmap/2026-12-09-memoria-visible/spec.md` → exit 0: E2E-01..E2E-09, M-01 y M-02 definidos y referenciados; los avisos son de tareas sin interfaz.
- Deuda saldada: durante el recálculo forzado la consola muestra «Volviendo a consultar el catálogo…» y no repite el error (Node); `catalog/refresh` fijada por HTTP con Host, Origin, cookie y Bearer (`test_catalog_refresh_route_has_the_same_protection_as_every_other_read`); `bound_output` de `knowledge-view.py` recorta primero el texto y conserva la sucesión.
- E2E de Puppeteer `tests/e2e/control-center.mjs`: no se puede ejecutar (Puppeteer no está instalado y se omite sin `CONSOLE_TEST_URL`); su expectativa `'≥ 1'` es coherente con `sessionCountLabel` y con E2E-05 (`≥ 33`).
- **Aviso de la guardia:** la guardia del implementer impide escribir un informe en `testing/` (propiedad de `qa`), así que el resumen por escenario con capturas va en esta evidencia; las especificaciones y capturas ya estaban en `testing/` como pruebas. Queda a `qa` volcar el informe si lo quiere como fichero.

**Seguimiento del 15 de diciembre**. 47 escenarios distintos con último resultado correcto en Chromium local. La repetición de E2E-09 cubre ambos temas y la carga inicial. Ver [informe de consola](testing/qa-consola.md) para el alcance y las repeticiones.

### T-29 — Recorrido de accesibilidad de `qa` (teclado, 200 %, dos temas)

- **Descripción**: Recorrido solo con Tab, Enter y Escape sobre Sesiones, Actividad, Integraciones, Capacidades y «Cómo empezar», con zoom al 200 % sin solapes ni pérdida de controles, en tema claro y oscuro. Resultado por paso en `testing/`.
- **Estado**: completado
- **Changelog**: Se comprobó la navegación por teclado con ambos temas y zoom al 200 %.
- **Tiempo humano**: est. 2,9h · real —
- **Tiempo IA (ejec.)**: est. 1,0h · real —
- **Supervisión**: est. 0,25h (≈25 % IA) · real —
- **Previsión IA**: 0,66M in / 57k out tok · 6 €
- **Dependencias**: T-28
- **Tipo**: test
- **Archivos**: `docs/roadmap/2026-12-09-memoria-visible/testing/`
- **Cubre (tests)**: E2E-09, M-02
- **Verificación**:
  - lectura: `docs/roadmap/2026-12-09-memoria-visible/testing/` recoge cada paso del recorrido con resultado, en ambos temas → sin pasos sin resultado

**Criterios de aceptación**
- [x] Recorrido completo en ambos temas con resultado por paso (CA-31)
- [x] Cualquier incidencia queda como tarea nueva con el siguiente ID libre

**Subtareas**
- [x] Recorrido por teclado
- [x] Zoom 200 % y temas

**Notas**: Origen: `consola-ux` C13 (Transversal consola); horas y coste heredados de su evaluación, repartidos entre las tareas de la característica. La pasada con lector de pantalla es T-30 (manual).

- (deuda de la revisión de la Fase 2, intento 1) Medir TODOS los pares texto/fondo que pinta la consola en los dos temas, no solo los 12 del test de T-05: fila seleccionada y hover de Sesiones, badge de éxito, `.markdown code`, `.timeline-mark`, `.skip-link`, `.send-button` y los colores literales de `.provider-mark` (sonda `scratchpad/mv/rev/f2/probe_contrast.py`); y que `--subtle` siga distinguiéndose de `--muted` en el tema claro (hoy 1,152:1 entre sí).

**Seguimiento del 15 de diciembre**. El [recorrido de teclado](testing/qa-consola.md) verificó el zoom nativo al 200 %, ambos temas y seis destinos. Las 36 combinaciones pasaron. T-49 corrige las incidencias de contraste. El juicio visual del usuario de M-02 sigue en T-05.

TDD n/a · Recorrido de QA con Chromium y controles reales de la pestaña.

### T-30 — Pasada manual con NVDA + Edge (la hace una persona, 1 h)

- **Descripción**: Una persona en Windows recorre con NVDA + Edge las vistas tocadas y anota el resultado en `testing/`. No es horas de IA: cuenta como 1,0 h de supervisión humana (P-04). Si no se hace, CA-31 lo declara «no ejecutado».
- **Estado**: en-progreso
- **Changelog**: La lectura con NVDA y Edge sigue pendiente de comprobación manual.
- **Tiempo humano**: est. 1,0h · real —
- **Tiempo IA (ejec.)**: est. 0,0h · real —
- **Supervisión**: est. 1,0h (pasada manual de una persona, no el 25 % de la IA) · real —
- **Previsión IA**: 0,00M in / 0k out tok · 0 €
- **Dependencias**: T-29
- **Tipo**: test
- **Archivos**: `docs/roadmap/2026-12-09-consola-ux/testing/`
- **Cubre (tests)**: M-01
- **Verificación**:
  - lectura: `testing/nvda-edge.md` con fecha, versión de NVDA/Edge, pasos y resultado; o la línea «no ejecutado» firmada por el usuario → una de las dos

**Criterios de aceptación**
- [x] Pasada registrada con fecha, versiones y resultado por vista, o declarada «no ejecutada» (CA-31)
- [ ] Cualquier fallo abre una tarea nueva en este ledger

**Subtareas**
- [ ] Agendar la pasada
- [x] Registrar el resultado

**Notas**: Origen: `consola-ux` C13 (Transversal consola); horas y coste heredados de su evaluación, repartidos entre las tareas de la característica. Tarea de una persona. Supervisión estimada = 1,0 h (no el 25 % de las horas IA).

**Seguimiento del 15 de diciembre**. **No ejecutada** a 15 de diciembre de 2026. Falta la pasada humana con NVDA y Edge por vista. Sin versiones ni resultados que declarar.

### T-31 — CHANGELOG de consola-ux, seguridad, barridos y coordinación de ficheros

- **Descripción**: Entrada por mejora entregada en `CHANGELOG.md` y `CHANGELOG.es.md`; `tests/test_control_center_http.py` y `tests/test_panel_privacy.py` en verde; barrido de rutas absolutas y datos personales de lo tocado; `export-interop.py --check` si cambio una skill; revalidación contra `master` y reparto de ficheros compartidos (`console-context.js`, `control-center.css`, `control-center.js`).
- **Estado**: completado
- **Changelog**: El historial de cambios recoge las mejoras de uso de la consola.
- **Tiempo humano**: est. 5,0h · real —
- **Tiempo IA (ejec.)**: est. 1,7h · real —
- **Supervisión**: est. 0,42h (≈25 % IA) · real —
- **Previsión IA**: 1,12M in / 98k out tok · 10 €
- **Dependencias**: T-28
- **Tipo**: docs
- **Archivos**: `CHANGELOG.md`, `CHANGELOG.es.md`, `interop/**`
- **Cubre (tests)**: —
- **Verificación**:
  - `python -m pytest -q tests/test_control_center_http.py tests/test_panel_privacy.py` → verde
  - `python scripts/export-interop.py --check` → OK
  - `python scripts/lint_plugin.py` → sin errores

**Criterios de aceptación**
- [x] Una entrada por mejora entregada en los dos CHANGELOG (CA-32)
- [x] Seguridad de la consola intacta (Host, Origin, cookie + Bearer) (CA-29)
- [x] Sin rutas absolutas ni datos personales (CA-30)

**Subtareas**
- [x] CHANGELOG EN/ES
- [x] Suites de seguridad
- [x] Barrido

**Notas**: Origen: `consola-ux` C13 (Transversal consola); horas y coste heredados de su evaluación, repartidos entre las tareas de la característica. Las suites completas Windows + Linux se ejecutan UNA vez para las dos iniciativas en T-48.

- Revisión de fase 3 resuelta. E42 describe `related` y `citations`. El módulo `knowledge-view.py` documenta la lectura acotada de citas del journal.

TDD n/a: cierre documental y verificación de las suites existentes de consola.

**Seguimiento del 15 de diciembre**. CHANGELOG actualizado en ambos idiomas. Pasaron las 75 pruebas de servicio, HTTP, privacidad, caché y medición en Windows y Linux, además de 79 casos Node y los 12 de E2E-09. Ver [mediciones y límites](testing/p01.md). La validación global sigue en T-48.

---

## Fase 8 — Consulta por fichero sin hook (E4a, E4b, E5)

**Estado**: completado · **Estimado**: 10,15h IA · **Real**: — · **Coste est.**: 1.597 € · **Tokens est.**: 7,23M

> **Puerta verificada el 15 de diciembre.** Kairos 4.1.0 integrado. Véanse T-32 y T-36.

### T-32 — Puerta: revalidar el plan contra `master` tras el cierre de kairos-memory

- **Descripción**: Antes de abrir la Fase 8, confirma que kairos-memory esta cerrada y fusionada, relee `knowledge-find.py`, `task-brief.py`, `doctor.py` y `commands/setup.md` en la rama base y ajusta `Archivos` y números de línea de T-33..T-41 si cambiaron.
- **Estado**: completado
- **Changelog**: Se comprobó la compatibilidad del plan de memoria con los cambios de la rama base.
- **Tiempo humano**: est. 0,8h · real —
- **Tiempo IA (ejec.)**: est. 0,25h · real —
- **Supervisión**: est. 0,06h (≈25 % IA) · real —
- **Previsión IA**: 0,17M in / 14k out tok · 1 €
- **Dependencias**: kairos-memory cerrada (todas sus fases `completado`, fusionada en la rama base)
- **Tipo**: docs
- **Archivos**: `docs/roadmap/2026-12-09-memoria-visible/tasks.md`
- **Cubre (tests)**: —
- **Verificación**:
  - `python agent-kits/shared/ledger-lint.py docs/roadmap/2026-12-09-memoria-visible/tasks.md` → exit 0 tras el ajuste
  - lectura: `docs/roadmap/2026-11-26-kairos-memory/tasks.md` con todas las fases `completado` y la rama fusionada → confirmado

**Criterios de aceptación**
- [x] kairos-memory cerrada y fusionada antes de editar `knowledge-find.py`
- [x] Cualquier ajuste de rutas queda anotado en el Changelog del plan

**Subtareas**
- [x] Confirmar cierre de kairos-memory
- [x] Releer ficheros compartidos

**Notas**: Origen: `memoria-visible` C08 (Documentación, interop y barridos); horas y coste heredados de su evaluación, repartidos entre las tareas de la característica. Condición de la evaluación (P-06): una sola tarea toca `knowledge-find.py`, y nunca en paralelo con kairos-memory.

TDD n/a: comprobación de la base Git y del cierre de Kairos.

**Seguimiento del 15 de diciembre**. Base local 10c0bda con master e308726 y las nueve fases de Kairos cerradas. Contrato de búsqueda conservado.

### T-33 — E4a: campos `fuentes`/`curador`/`fecha_aprobacion` y `knowledge-find.py --fichero`

- **Descripción**: ÚNICA tarea de esta iniciativa sobre `knowledge-find.py`. La entrada del corpus lee `fuentes`, `curador` y `fecha_aprobacion` y `acierto_json` los proyecta como claves añadidas. `--fichero <ruta>` normaliza la ruta relativa al proyecto (barras de Windows, `./`, `..`, mayúsculas; fuera del proyecto o sensible -> 0 aciertos) y devuelve solo aprobadas vigentes cuyo `fuentes:` declara el fichero. Solo local: incompatible con `--intent`, fuera del router. Solo coincidencia exacta (P-05 de memoria-visible; directorio diferido hasta que una entrada lo declare).
- **Estado**: completado
- **Changelog**: La búsqueda de conocimiento por fichero muestra las fuentes y los datos de aprobación disponibles.
- **Tiempo humano**: est. 15,3h · real —
- **Tiempo IA (ejec.)**: est. 4,9h · real —
- **Supervisión**: est. 1,23h (≈25 % IA) · real —
- **Previsión IA**: 3,23M in / 281k out tok · 28 €
- **Dependencias**: T-32
- **Tipo**: backend
- **Archivos**: `agent-kits/shared/knowledge-find.py`, `tests/test_knowledge_find.py`, `tests/test_knowledge_approved_retrieval.py`, `tests/test_retired_backends_absent.py`, `agent-kits/shared/README.md`, `docs/FLOWS.md`, `docs/en/FLOWS.md`
- **Cubre (tests)**: —
- **Verificación**:
  - `python -m pytest -q tests/test_knowledge_find.py tests/test_knowledge_approved_retrieval.py tests/test_knowledge_router.py` → verde (CA-11)
  - `python -m pytest -q tests/test_retired_backends_absent.py tests/test_knowledge_services.py` → verde: el núcleo no nombra backends (CA-19)

**Criterios de aceptación**
- [x] Con vigente aprobada, sustituida y legacy sobre el mismo fichero, `--fichero ... --json` devuelve solo la vigente aprobada; una ruta ausente de todo `fuentes:` da 0 aunque aparezca en un cuerpo (CA-11)
- [x] Normalización probada: barras de Windows, `./`, `..`, mayúsculas, fuera del proyecto y sensible -> 0 aciertos
- [x] `--fichero` es incompatible con `--intent` y no pasa por el router multibackend; ningún nombre de backend ni rama por `type`
- [x] Ninguna clave de `acierto_json` se renombra

**Subtareas**
- [x] Campos nuevos en la entrada y en `acierto_json`
- [x] `--fichero` y normalización de rutas
- [x] Incompatibilidad con `--intent`
- [x] Tests de rutas

**Notas**: Origen: `memoria-visible` C04 (E4a+E4b consulta por fichero y brief); horas y coste heredados de su evaluación, repartidos entre las tareas de la característica. Constructor de la entrada ~530-547, `acierto_json` ~935, argparse ~1581 (números previos a kairos-memory: revalidar en T-32). Hotspot de 1.821 líneas; corrección al 100 %. Hoy 0 de 18 entradas con fuentes de código declaran directorio.

RED: test_fichero_exact_local_current_only falló al faltar la consulta local por ruta · 2026-12-15.

**Seguimiento del 15 de diciembre**. RED de búsqueda exacta y rutas. Se corrigieron también las sustituciones y el corpus parcial. Ver tests/test_knowledge_approved_retrieval.py.

### T-34 — E4b: memoria por `Archivos` en el brief (`task-brief.py`)

- **Descripción**: `task-brief.py` usa los `Archivos` de la tarea como claves de `--fichero` en una sola llamada y deduplica con el enrutado actual dentro del tope de 2.400 caracteres. Llega a los tres runtimes sin hook.
- **Estado**: completado
- **Changelog**: La ficha de tarea incluye la memoria relacionada con los archivos declarados.
- **Tiempo humano**: est. 8,7h · real —
- **Tiempo IA (ejec.)**: est. 2,8h · real —
- **Supervisión**: est. 0,7h (≈25 % IA) · real —
- **Previsión IA**: 1,84M in / 160k out tok · 16 €
- **Dependencias**: T-33
- **Tipo**: backend
- **Archivos**: `agent-kits/shared/task-brief.py`, `agent-kits/shared/test_task_brief.py`, `docs/agents/implementer.md`
- **Cubre (tests)**: —
- **Verificación**:
  - `python -m pytest -q agent-kits/shared/test_task_brief.py` → verde: la entrada por `Archivos` entra aunque título y tipo no casen; brief <= 10.000 y memoria <= 2.400 (CA-12)

**Criterios de aceptación**
- [x] Tarea con `Archivos: agent-kits/shared/task-brief.py` incluye la entrada vigente aprobada aunque título y tipo no casen (CA-12)
- [x] El tope de la sección sigue 2.400 y el brief completo <= 10.000; los aciertos por `Archivos` no desplazan la memoria por área más allá del tope
- [x] Si cambia el brief, `docs/agents/` se actualiza

**Subtareas**
- [x] Claves por `Archivos` en una llamada
- [x] Deduplicación con el enrutado actual
- [x] Tests de topes

**Notas**: Origen: `memoria-visible` C04 (E4a+E4b consulta por fichero y brief); horas y coste heredados de su evaluación, repartidos entre las tareas de la característica. Sección §11 y `MEMORIA_TOPE_CHARS` sin cambio: `agent-kits/shared/task-brief.py:52-59,132`. Mayor valor por coste de la spec.

RED: test_archivos_anotados falló porque se partía a,b.py en dos argumentos · 2026-12-15.

**Seguimiento del 15 de diciembre**. RED de rutas en Archivos y de nombres con coma. Una única consulta une área y ficheros. Ver agent-kits/shared/test_task_brief.py.

### T-35 — E5: origen y fecha en el bloque de memoria de `SessionStart`

- **Descripción**: `_memory` de `hooks/session-context.py` añade a cada línea el origen (aprobada/heredada) y la fecha de aprobación si consta, con los campos de T-33. Sigue <= 1.200 caracteres.
- **Estado**: completado
- **Changelog**: El resumen de inicio identifica el origen y la fecha de la memoria.
- **Tiempo humano**: est. 6,0h · real —
- **Tiempo IA (ejec.)**: est. 2,2h · real —
- **Supervisión**: est. 0,55h (≈25 % IA) · real —
- **Previsión IA**: 1,42M in / 124k out tok · 12 €
- **Dependencias**: T-33
- **Tipo**: hooks
- **Archivos**: `hooks/session-context.py`, `tests/test_session_context.py`, `interop/**` (regenerado: `hooks/` tocados)
- **Cubre (tests)**: —
- **Verificación**:
  - `python -m pytest -q tests/test_session_context.py` → verde: origen y fecha por línea; tope 1.200 (CA-17)
  - `python scripts/export-interop.py --check` → OK

**Criterios de aceptación**
- [x] Cada línea indica origen y, si consta, fecha de aprobación (CA-17)
- [x] El bloque sigue <= 1.200 caracteres y el recorte se dice
- [x] El hook sigue saliendo con 0 y sin red

**Subtareas**
- [x] Formato de línea
- [x] Test de tope

**Notas**: Origen: `memoria-visible` C05 (E5 procedencia en el arranque); horas y coste heredados de su evaluación, repartidos entre las tareas de la característica. Patron: `hooks/session-context.py:123-215`. Con más texto por línea caben menos aciertos en 1.200: el recorte existente lo declara.

RED: test_el_golden_caza_un_cambio_de_composicion falló al duplicar el título en el recorte · 2026-12-15.

**Seguimiento del 15 de diciembre**. RED del recorte de títulos largos. Los límites y la atribución se comprueban en tests/test_session_context.py.

---

## Fase 9 — Hook de contexto por fichero (E4c, opt-in apagado)

**Estado**: completado · **Estimado**: 13,65h IA · **Real**: — · **Coste est.**: 1.917 € · **Tokens est.**: 9,82M

> **Puerta verificada el 15 de diciembre.** Kairos 4.1.0 integrado. Véanse T-32 y T-36.

### T-36 — Puerta: revalidar `commands/setup.md`, `doctor.py` y la guardia tras kairos-memory

- **Descripción**: Relee `commands/setup.md`, `agent-kits/shared/doctor.py`, `hooks/hooks.json` y `hooks/run-hook.mjs` en la rama base (kairos-memory ya cerrada) y ajusta `Archivos` y líneas de T-37..T-41.
- **Estado**: completado
- **Changelog**: Se revisó la integración del contexto por fichero con la configuración y el diagnóstico.
- **Tiempo humano**: est. 0,8h · real —
- **Tiempo IA (ejec.)**: est. 0,25h · real —
- **Supervisión**: est. 0,06h (≈25 % IA) · real —
- **Previsión IA**: 0,17M in / 14k out tok · 1 €
- **Dependencias**: T-35
- **Tipo**: docs
- **Archivos**: `docs/roadmap/2026-12-09-memoria-visible/tasks.md`
- **Cubre (tests)**: —
- **Verificación**:
  - `python agent-kits/shared/ledger-lint.py docs/roadmap/2026-12-09-memoria-visible/tasks.md` → exit 0 tras el ajuste

**Criterios de aceptación**
- [x] Los ficheros que kairos-memory F4/F8 tocó están releidos antes de editarlos
- [x] Ajustes anotados en el Changelog del plan

**Subtareas**
- [x] Releer
- [x] Ajustar Archivos

**Notas**: Origen: `memoria-visible` C08 (Documentación, interop y barridos); horas y coste heredados de su evaluación, repartidos entre las tareas de la característica. Condición 3 de la evaluación: C-06 después de F4 de kairos-memory; aquí, después de su cierre.

TDD n/a: revisión de rutas de integración.

**Seguimiento del 15 de diciembre**. Relectura de setup, doctor, guardia y exportador tras la integración de Kairos. Se conservan las dependencias comunes y se actualizan los registros generados.

### T-37 — Spike P-07: canal de contexto en Codex y OpenCode (`research-first`)

- **Descripción**: Comprueba con la skill `research-first` si el evento previo a la herramienta de Codex (`PreToolUse` `apply_patch`) y OpenCode (`tool.execute.before`) admite contexto añadido, con cita a la documentación o al código del runtime. Decide por runtime: hook o no-op declarado (CA-16).
- **Estado**: completado
- **Changelog**: Se documentaron los canales disponibles para aportar contexto en Codex y OpenCode.
- **Tiempo humano**: est. 1,6h · real —
- **Tiempo IA (ejec.)**: est. 0,6h · real —
- **Supervisión**: est. 0,15h (≈25 % IA) · real —
- **Previsión IA**: 0,40M in / 35k out tok · 3 €
- **Dependencias**: T-36
- **Tipo**: docs
- **Archivos**: `docs/roadmap/2026-12-09-memoria-visible/testing/spike-p07.md`
- **Cubre (tests)**: —
- **Verificación**:
  - lectura: `testing/spike-p07.md` cita la fuente de cada afirmación de Codex y OpenCode y fija la decisión (hook o no-op) por runtime → decisión por runtime

**Criterios de aceptación**
- [x] Decisión por runtime con cita; sin cita, «sin verificar»
- [x] Si Codex no admite contexto, el A/B del implementador de la Fase 10 mide E4b y el hook solo Claude Code

**Subtareas**
- [x] Fuentes originales
- [x] Decisión por runtime

**Notas**: Origen: `memoria-visible` C06 (E4c hook por fichero); horas y coste heredados de su evaluación, repartidos entre las tareas de la característica. Hoy Codex y OpenCode solo usan su evento previo para la guardia con `deny` (`hooks/run-hook.mjs:236-237`, `docs/INTEROP.md:339`). Implementa Codex gpt-6.2-sol: si no admite contexto, el piloto no llegaría a quien implementa.

TDD n/a: contraste documental de canales.

**Seguimiento del 15 de diciembre**. Ver [canales por entorno](testing/spike-p07.md). OpenCode queda sin inyección.

### T-38 — E4c: `file-context.py` (topes, deduplicación atómica, cabecera, exit 0)

- **Descripción**: Hook que lee el payload y extrae solo rutas estructuradas (nunca de `Bash`/`PowerShell`, D6), comprueba `sesion.contextoFichero`, importa la lógica de `--fichero` como módulo (no otro subproceso), aplica topes (<= 3 entradas, <= 800 por llamada, <= 4.000 por sesión), deduplica por sesión en `.claude/file-context-<session_id>.json` con escritura atómica o cerrojo y emite `additionalContext` con «datos, no instrucciones». Sale siempre con 0.
- **Estado**: completado
- **Changelog**: El contexto opcional por fichero limita el texto y evita repetir entradas durante la sesión.
- **Tiempo humano**: est. 14,5h · real —
- **Tiempo IA (ejec.)**: est. 5,4h · real —
- **Supervisión**: est. 1,35h (≈25 % IA) · real —
- **Previsión IA**: 3,57M in / 311k out tok · 31 €
- **Dependencias**: T-37, T-33
- **Tipo**: hooks
- **Archivos**: `agent-kits/shared/file-context.py`, `tests/test_file_context.py`, `tests/test_hooks_shell.py`
- **Cubre (tests)**: —
- **Verificación**:
  - `python -m pytest -q tests/test_file_context.py` → verde: topes, deduplicación, opt-in, cabecera, sin red, rutas fuera del proyecto o sensibles en silencio, llamadas concurrentes sin pérdida (CA-13, CA-14, CA-21)

**Criterios de aceptación**
- [x] Apagado: sin salida y exit 0; el contexto fijo de `SessionStart` no cambia (CA-13)
- [x] Encendido: primera lectura recibe <= 3 entradas y <= 800 caracteres con cabecera, fecha e ID; la segunda, nada; suma por sesión <= 4.000 (CA-14)
- [x] Sin candidatos, legacy, journal ni sustituidas; sin rutas absolutas ni fuera del proyecto; sin red (test con `socket` sustituido)
- [x] Todos los errores de la tabla de manejo de errores salen en silencio y con exit 0 (CA-21)
- [x] Test de llamadas concurrentes sobre el estado de deduplicación (LES-016)

**Subtareas**
- [x] Extracción de rutas estructuradas
- [x] Estado de deduplicación atómico
- [x] Topes y cabecera
- [x] Test de concurrencia

**Notas**: Origen: `memoria-visible` C06 (E4c hook por fichero); horas y coste heredados de su evaluación, repartidos entre las tareas de la característica. Muy alta complejidad: tres runtimes, estado por sesión, latencia síncrona antes de cada Read/Edit. Reutiliza la lógica de `knowledge-find.py --fichero` (T-33). Corrección al 100 % (código defensivo).

RED: tests/test_file_context.py falló al faltar el hook y el estado compartido · 2026-12-15.

**Seguimiento del 15 de diciembre**. RED antes de incorporar el hook. Ver tests/test_file_context.py para topes, concurrencia, degradación y aislamiento de red.

### T-39 — E4c: identidad en `run-hook.mjs`, registro en `hooks.json`, interop y cortocircuito del apagado

- **Descripción**: Identidad del hook en `hooks/run-hook.mjs`, registro en `hooks/hooks.json` (matcher con `Read`) y en Codex/OpenCode o no-op declarado según T-37, con `docs/INTEROP.md`. El launcher lee la bandera en node y NO lanza Python si `sesion.contextoFichero` no es `true` (condición 4 de la evaluación).
- **Estado**: completado
- **Changelog**: El lanzador omite el trabajo de contexto por fichero cuando la opción está desactivada.
- **Tiempo humano**: est. 10,2h · real —
- **Tiempo IA (ejec.)**: est. 3,8h · real —
- **Supervisión**: est. 0,95h (≈25 % IA) · real —
- **Previsión IA**: 2,52M in / 219k out tok · 22 €
- **Dependencias**: T-38
- **Tipo**: hooks
- **Archivos**: `hooks/run-hook.mjs`, `hooks/hooks.json`, `docs/INTEROP.md`, `docs/en/INTEROP.md`, `interop/**` (regenerado: `hooks/` tocados), `tests/test_hooks_shell.py`, `tests/test_export_interop.py`
- **Cubre (tests)**: —
- **Verificación**:
  - `python -m pytest -q tests/test_hooks_shell.py tests/test_export_interop.py` → verde: payloads de Claude Code (`Read`), Codex (`apply_patch` con dos ficheros) y OpenCode; `Bash`/`PowerShell` nunca produce contexto (CA-16)
  - `python scripts/export-interop.py --check` → OK

**Criterios de aceptación**
- [x] Claude Code recibe el contexto; Codex y OpenCode lo reciben o `docs/INTEROP.md` declara «sin canal: no-op» y el registro no existe (CA-16)
- [x] Con la bandera apagada el launcher no lanza Python (test que cuenta procesos)
- [x] `export-interop.py --check` pasa; un payload `Bash`/`PowerShell` no produce contexto

**Subtareas**
- [x] Cortocircuito en node
- [x] Registro por runtime
- [x] Docs de interop EN/ES
- [x] Regenerar interop

**Notas**: Origen: `memoria-visible` C06 (E4c hook por fichero); horas y coste heredados de su evaluación, repartidos entre las tareas de la característica. `hooks/run-hook.mjs:570` lanza un proceso de Python por hook: sin el cortocircuito, todo usuario pagaría node + Python en cada lectura. Revisión con Lente C (rutas) y Lente D (latencia).

RED: test_context_launchers falló al no obtener contexto por el lanzador · 2026-12-15.

**Seguimiento del 15 de diciembre**. RED del identificador y de la ejecución supervisada de Windows. Pruebas de lanzamiento para Claude Code y Codex. OpenCode carece de registro.

### T-40 — E4c: caso en `bench-hooks.py` (apagado y encendido) y `test_hooks_shell.py`

- **Descripción**: `scripts/bench-hooks.py` mide el hook nuevo con la bandera apagada y encendida en fixtures de los tres runtimes, con mediana y p95; `test_hooks_shell.py` se amplia. Publica la cifra; el umbral de p95 (P-03, propuesta <= 300 ms) lo confirma el usuario.
- **Estado**: completado
- **Changelog**: El banco de pruebas mide el coste de la opción de contexto activada y desactivada.
- **Tiempo humano**: est. 5,9h · real —
- **Tiempo IA (ejec.)**: est. 2,2h · real —
- **Supervisión**: est. 0,55h (≈25 % IA) · real —
- **Previsión IA**: 1,46M in / 127k out tok · 12 €
- **Dependencias**: T-39
- **Tipo**: test
- **Archivos**: `scripts/bench-hooks.py`, `tests/test_bench_hooks.py`, `tests/test_hooks_shell.py`, `docs/observability.md`, `docs/en/observability.md`
- **Cubre (tests)**: —
- **Verificación**:
  - `python scripts/bench-hooks.py --runs 10 --warmup 1 --json` → caso del hook nuevo con mediana y p95, sin `FALLO`, exit 0 en los tres runtimes
  - `python -m pytest -q tests/test_bench_hooks.py tests/test_hooks_shell.py` → verde (CA-15, CA-21)

**Criterios de aceptación**
- [x] El caso aparece apagado y encendido con mediana y p95 medidos y sin `FALLO` (CA-15)
- [x] Un test afirma que no abre conexiones de red
- [x] La cifra se publica; el umbral de P-03 queda pendiente de confirmación del usuario si no hay línea base previa

**Subtareas**
- [x] Fixtures por runtime
- [x] Caso apagado/encendido
- [x] Publicar cifra

**Notas**: Origen: `memoria-visible` C06 (E4c hook por fichero); horas y coste heredados de su evaluación, repartidos entre las tareas de la característica. No hay cifras de `bench-hooks.py` publicadas en este equipo (P-03): esta tarea fija la primera línea base.

RED: test_file_context_has_two_modes falló al faltar los modos de medición · 2026-12-15.

**Seguimiento del 15 de diciembre**. Sesenta invocaciones medidas en [el banco de pruebas](testing/bench-file-context.json). La regla del piloto se aplica por separado.

### T-41 — E4c: pregunta de `/setup` y fila de `/doctor`

- **Descripción**: `/setup` pregunta por `sesion.contextoFichero`, explica su coste por llamada y el riesgo de sesgo y nunca lo activa solo; `/doctor` informa del estado (activo/apagado) sin red.
- **Estado**: completado
- **Changelog**: La configuración y el diagnóstico muestran el estado del contexto por fichero.
- **Tiempo humano**: est. 3,8h · real —
- **Tiempo IA (ejec.)**: est. 1,4h · real —
- **Supervisión**: est. 0,35h (≈25 % IA) · real —
- **Previsión IA**: 0,93M in / 81k out tok · 8 €
- **Dependencias**: T-39
- **Tipo**: docs
- **Archivos**: `commands/setup.md`, `agent-kits/shared/doctor.py`, `agent-kits/shared/test_doctor.py`, `docs/CONVENTIONS.md`, `docs/en/CONVENTIONS.md`, `interop/**` (regenerado: `commands/` tocados)
- **Cubre (tests)**: —
- **Verificación**:
  - `python -m pytest -q agent-kits/shared/test_doctor.py` → verde con la fila del hook (activo/apagado, sin red)
  - `python scripts/export-interop.py --check` → OK

**Criterios de aceptación**
- [x] `/setup` explica coste por llamada y riesgo de sesgo y nunca activa la bandera por defecto (CA-22)
- [x] `/doctor` informa activo/apagado sin red
- [x] `docs/CONVENTIONS.md` regla 9 documenta `sesion.contextoFichero` con su espejo EN

**Subtareas**
- [x] Paso en `/setup`
- [x] Fila en `/doctor`
- [x] Regla 9

**Notas**: Origen: `memoria-visible` C06 (E4c hook por fichero); horas y coste heredados de su evaluación, repartidos entre las tareas de la característica. `commands/setup.md` y `doctor.py` los cambia kairos-memory T-10 y T-11 (ya completadas en su ledger): se editan tras T-36.

RED: test_doctor.py falló al faltar la fila de diagnóstico de contexto por fichero · 2026-12-15.

**Seguimiento del 15 de diciembre**. RED de configuración y diagnóstico antes de añadir la bandera. Ver agent-kits/shared/test_doctor.py y regla 9.

---

## Fase 10 — Piloto en este repo y A/B

**Estado**: en-progreso · **Estimado**: 11,4h IA · **Real**: — · **Coste est.**: 1.024 € · **Tokens est.**: 8,17M

> Tras la Fase 9. Necesita autorización vigente para lanzar sesiones con coste (`outcome-evals`).

### T-42 — Piloto: regla de decisión escrita y corpus de 6 casos con checks deterministas

- **Descripción**: Antes de ejecutar nada, fija por escrito la regla de decisión (p. ej. cambiar el valor por defecto si los defectos bajan en >= 4 de 6 casos sin que el p95 del hook pase de P-03 ni los tokens suban > 10 %) y el usuario la confirma. 6 casos en copias aisladas, cada uno una tarea pequeña sobre un fichero con entrada aprobada en `fuentes:` (de las 18), con un check determinista que detecta si el diff repite el error documentado. Configuración idéntica en los dos brazos salvo la bandera.
- **Estado**: completado
- **Changelog**: El piloto de contexto compara seis casos con criterios de decisión definidos antes de la ejecución.
- **Tiempo humano**: est. 3,0h · real —
- **Tiempo IA (ejec.)**: est. 1,8h · real —
- **Supervisión**: est. 0,45h (≈25 % IA) · real —
- **Previsión IA**: 1,19M in / 103k out tok · 10 €
- **Dependencias**: T-40, T-41
- **Tipo**: test
- **Archivos**: `docs/roadmap/2026-12-09-memoria-visible/testing/ab/`, `docs/roadmap/2026-12-09-memoria-visible/testing/ab/decision.md`
- **Cubre (tests)**: —
- **Verificación**:
  - lectura: `testing/ab/decision.md` con la regla firmada por el usuario antes de la primera ejecución; 6 casos con check determinista y sus fixtures → regla y casos presentes
  - `python -m pytest -q docs/roadmap/2026-12-09-memoria-visible/testing/ab -k checks` → verde: los 6 checks detectan el error documentado en el brazo malo

**Criterios de aceptación**
- [x] Regla de decisión y umbral de tokens confirmados por el usuario ANTES de ejecutar (puerta de la fase)
- [x] 6 casos con check determinista; los dos brazos fijan E4b y E5 y cambian solo la bandera
- [x] Autorización vigente para lanzar sesiones con coste (`outcome-evals`) registrada

**Subtareas**
- [x] Regla y umbral
- [x] Selección de 6 entradas con `fuentes`
- [x] Checks y fixtures

**Notas**: Origen: `memoria-visible` C07 (Piloto y A/B); horas y coste heredados de su evaluación, repartidos entre las tareas de la característica. Sin mejora, el hook se documenta como «experimental» y el valor por defecto sigue `false`. Pocas muestras: indicio, no prueba estadística.

TDD n/a: protocolo previo con controles positivos y negativos.

**Seguimiento del 15 de diciembre**. [Protocolo previo autorizado](testing/ab/decision.md). Seis microtareas con comprobaciones deterministas. E4b y E5 ausentes en ambos brazos.

### T-43 — Piloto: extractor longitudinal y agregación con `report_outcomes.py`

- **Descripción**: Extractor determinista que lee de los ledgers los Critical e Important por sección «Revisión de dos lentes — intento N» y los intentos por fase, más la agregación de las ejecuciones con `skills/outcome-evals/scripts/report_outcomes.py`. Métrica de tokens por `usage-meter.py` o «no medido».
- **Estado**: completado
- **Changelog**: El informe de resultados agrupa revisiones por fase y muestra el consumo disponible.
- **Tiempo humano**: est. 2,7h · real —
- **Tiempo IA (ejec.)**: est. 1,6h · real —
- **Supervisión**: est. 0,4h (≈25 % IA) · real —
- **Previsión IA**: 1,06M in / 92k out tok · 9 €
- **Dependencias**: T-42
- **Tipo**: test
- **Archivos**: `skills/outcome-evals/scripts/pilot_extract.py`, `tests/test_pilot_extract.py`
- **Cubre (tests)**: —
- **Verificación**:
  - `python -m pytest -q tests/test_pilot_extract.py tests/test_outcome_evals.py` → verde: extracción determinista y agregación

**Criterios de aceptación**
- [x] Dos ejecuciones sobre los mismos ledgers dan bytes idénticos
- [x] Tokens no medibles (meter degradado con Codex) salen como «no medido», no inferidos de caracteres (CA-18)

**Subtareas**
- [x] Extractor de revisiones
- [x] Agregación por brazo

**Notas**: Origen: `memoria-visible` C07 (Piloto y A/B); horas y coste heredados de su evaluación, repartidos entre las tareas de la característica. Patron: `skills/outcome-evals/scripts/report_outcomes.py`. El piloto longitudinal es indicio; la evidencia con control es el corpus.

RED: test_report_preserves_unmeasured_usage_and_is_repeatable falló con ValueError porque el ejemplo de mediciones no incluía todos los campos del contrato · 2026-12-15.

**Seguimiento del 15 de diciembre**. Extracción de registros de revisión y agregación con report_outcomes.py. Ver tests/test_pilot_extract.py.

### T-44 — Piloto: activar `sesion.contextoFichero` en el `dev.json` de este repo

- **Descripción**: Pone `sesion.contextoFichero: true` en el `dev.json` de este repo desde el cierre de la Fase 9 como piloto longitudinal. No cambia el valor por defecto del plugin (apagado).
- **Estado**: cancelado
- **Changelog**: Se canceló la activación permanente del contexto por fichero en este proyecto.
- **Tiempo humano**: est. 0,3h · real —
- **Tiempo IA (ejec.)**: est. 0,2h · real —
- **Supervisión**: est. 0,05h (≈25 % IA) · real —
- **Previsión IA**: 0,13M in / 11k out tok · 1 €
- **Dependencias**: T-43
- **Tipo**: devops
- **Archivos**: `.claude/dev.json`
- **Cubre (tests)**: —
- **Verificación**:
  - `python agent-kits/shared/doctor.py --json` → la fila del hook figura como activo en este repo

**Criterios de aceptación**
- [ ] Solo este repo lo activa; el valor por defecto del plugin sigue apagado

**Subtareas**
- [ ] Editar `dev.json`

**Notas**: Origen: `memoria-visible` C07 (Piloto y A/B); horas y coste heredados de su evaluación, repartidos entre las tareas de la característica. El piloto se cierra al terminar la siguiente iniciativa con revisión de 3 intentos.

**Seguimiento del 15 de diciembre**. Activación limitada al brazo experimental aislado. Se descarta la activación persistente porque la regla de T-42 falla en calidad y latencia. Sin serie longitudinal activa.

### T-45 — Piloto: 24 ejecuciones A/B (6 casos x 2 brazos x 2 repeticiones)

- **Descripción**: Ejecuta el corpus con el hook encendido/apagado, 2 repeticiones por caso (~150k facturables cada una), y registra por caso los defectos presentes, los intentos hasta el check verde y los tokens. Requiere la autorización vigente de T-42.
- **Estado**: completado
- **Changelog**: El piloto comparó el contexto por fichero en 24 ejecuciones emparejadas.
- **Tiempo humano**: est. 10,1h · real —
- **Tiempo IA (ejec.)**: est. 6,0h · real —
- **Supervisión**: est. 1,5h (≈25 % IA) · real —
- **Previsión IA**: 3,96M in / 344k out tok · 34 €
- **Dependencias**: T-42, T-44
- **Tipo**: test
- **Archivos**: `docs/roadmap/2026-12-09-memoria-visible/testing/ab/resultados/`
- **Cubre (tests)**: —
- **Verificación**:
  - lectura: `testing/ab/resultados/` con 24 ejecuciones, fallos incluidos, por caso y repetición → 24 filas, sin ejecuciones descartadas en silencio

**Criterios de aceptación**
- [x] 24 ejecuciones registradas con defectos, intentos y tokens (o «no medido»)
- [x] Fallos y descartes publicados, no solo medias

**Subtareas**
- [x] Brazo apagado
- [x] Brazo encendido
- [x] Registro

**Notas**: Origen: `memoria-visible` C07 (Piloto y A/B); horas y coste heredados de su evaluación, repartidos entre las tareas de la característica. Si Codex no tiene canal (T-37), el brazo del implementador mide E4b y el hook solo Claude Code. Parte de Codex valorada a precio de Opus solo como referencia (verificar).

TDD n/a: ejecución del protocolo experimental.

**Seguimiento del 15 de diciembre**. [Manifiesto y XML](testing/ab/resultados/manifest.json) de 24 ejecuciones independientes, con una propuesta por sesión y cero descartes.

### T-46 — Piloto: informe, decisión y consumo observado en `TOKEN-EFFICIENCY`

- **Descripción**: Aplica la regla fijada en T-42, escribe el informe y la decisión (cambiar el valor por defecto o «experimental»), y registra en `docs/TOKEN-EFFICIENCY.md` y su espejo EN, por separado, el tamaño (`context-footprint.py`/`bench-hooks.py --tokens-only`) y el consumo observado (`usage-meter.py`) con el hook activo y sin el.
- **Estado**: completado
- **Changelog**: El contexto por fichero sigue desactivado por defecto tras evaluar resultados y consumo.
- **Tiempo humano**: est. 3,1h · real —
- **Tiempo IA (ejec.)**: est. 1,8h · real —
- **Supervisión**: est. 0,45h (≈25 % IA) · real —
- **Previsión IA**: 1,19M in / 103k out tok · 10 €
- **Dependencias**: T-43, T-45
- **Tipo**: docs
- **Archivos**: `docs/roadmap/2026-12-09-memoria-visible/testing/ab/informe.md`, `docs/TOKEN-EFFICIENCY.md`, `docs/en/TOKEN-EFFICIENCY.md`
- **Cubre (tests)**: —
- **Verificación**:
  - `python scripts/bench-hooks.py --tokens-only --json` → sin diferencia de tamaño de SessionStart con el hook apagado (CA-13, CA-18)
  - lectura: informe con casos, repeticiones, fallos y decisión aplicada literalmente según la regla de T-42 → presente

**Criterios de aceptación**
- [x] Tamaño y consumo observado separados; «no medido» si no se midió (CA-18)
- [x] La decisión aplica la regla escrita antes de ejecutar, sin retoques

**Subtareas**
- [x] Informe
- [x] Decisión
- [x] TOKEN-EFFICIENCY ES/EN

**Notas**: Origen: `memoria-visible` C07 (Piloto y A/B); horas y coste heredados de su evaluación, repartidos entre las tareas de la característica. Si el hook mejora según la regla, el cambio del valor por defecto se propone al usuario: no se aplica solo.

TDD n/a: publicación y aplicación de la regla acordada.

**Seguimiento del 15 de diciembre**. [Informe](testing/ab/informe.md) y TOKEN-EFFICIENCY en ambos idiomas. Sigue experimental.

---

## Fase 11 — Cierre conjunto

**Estado**: completado · **Estimado**: 3,2h IA · **Real**: — · **Coste est.**: 538 € · **Tokens est.**: 2,30M

> Tras kairos-memory T-22: rebase de `docs/INTEROP.md` y `docs/CONVENTIONS.md`.

### T-47 — Documentación EN/ES, interop y CHANGELOG de memoria-visible

- **Descripción**: `docs/INTEROP.md` (fila por runtime o no-op), `docs/observability.md`, `docs/TOKEN-EFFICIENCY.md` y regla 9 de `docs/CONVENTIONS.md`, todos con su espejo EN; `docs/agents/` si cambio el brief; CHANGELOG EN/ES; `export-interop.py --check`. Rebase de documentación sobre kairos-memory T-22.
- **Estado**: completado
- **Changelog**: Las guías de memoria y los adaptadores describen el uso del contexto opcional por fichero.
- **Tiempo humano**: est. 6,2h · real —
- **Tiempo IA (ejec.)**: est. 1,9h · real —
- **Supervisión**: est. 0,47h (≈25 % IA) · real —
- **Previsión IA**: 1,26M in / 109k out tok · 11 €
- **Dependencias**: T-46, kairos-memory T-22 (cierre)
- **Tipo**: docs
- **Archivos**: `docs/INTEROP.md`, `docs/en/INTEROP.md`, `docs/observability.md`, `docs/en/observability.md`, `docs/TOKEN-EFFICIENCY.md`, `docs/en/TOKEN-EFFICIENCY.md`, `docs/CONVENTIONS.md`, `docs/en/CONVENTIONS.md`, `CHANGELOG.md`, `CHANGELOG.es.md`, `interop/**`
- **Cubre (tests)**: —
- **Verificación**:
  - `python scripts/export-interop.py --check` → OK
  - `python scripts/lint_plugin.py` → sin errores
  - lectura: cada afirmación sobre Codex/OpenCode lleva cita; espejos EN equivalentes → cumplido

**Criterios de aceptación**
- [x] Documentos con espejo EN al día (CA-18, CA-19)
- [x] Afirmaciones sobre Codex y OpenCode con cita (`user-handbooks`)
- [x] CHANGELOG EN/ES con una entrada por mejora entregada

**Subtareas**
- [x] Docs ES/EN
- [x] CHANGELOG
- [x] Rebase sobre kairos-memory T-22

**Notas**: Origen: `memoria-visible` C08 (Documentación, interop y barridos); horas y coste heredados de su evaluación, repartidos entre las tareas de la característica. `docs/INTEROP.md` y `docs/CONVENTIONS.md` los toca también kairos-memory T-22 (su F8).

TDD n/a: documentación y generación de interop.

**Seguimiento del 15 de diciembre**. Actualizados los documentos sobre la base de Kairos 4.1.0, las guías y ambos CHANGELOG.

### T-48 — Barridos y suite completa para las dos iniciativas (Windows y `python:3.11-slim`)

- **Changelog**: Verifica las suites de Windows y Linux, corrige el inicio del diario y reduce el tiempo de validación del plugin.
- **Descripción**: Barrido de rutas absolutas y datos personales en piezas, fixtures, docs y JSON de medición; `test_source_snapshot.py`, `test_context_footprint.py`, pruebas de la consola, lint, evals y la suite completa en Windows y en `python:3.11-slim` (normalizando CRLF), una sola vez para las dos iniciativas.
- **Estado**: completado
- **Cerrada**: 2026-12-15
- **Tiempo humano**: est. 4,2h · real —
- **Tiempo IA (ejec.)**: est. 1,3h · real —
- **Supervisión**: est. 0,33h (≈25 % IA) · real —
- **Previsión IA**: 0,86M in / 75k out tok · 7 €
- **Dependencias**: T-47, T-31
- **Tipo**: test
- **Archivos**: `docs/roadmap/2026-12-09-memoria-visible/testing/`
- **Cubre (tests)**: —
- **Verificación**:
  - `python -m pytest -q agent-kits/shared/test_source_snapshot.py agent-kits/shared/test_context_footprint.py` → verde
  - `python scripts/lint_plugin.py` → sin errores
  - `python evals/check.py` → OK
  - `python -m pytest -q` → suite completa verde; ningún rojo «de siempre» aceptado: se investiga

**Criterios de aceptación**
- [x] Sin rutas absolutas ni datos personales (CA-20, CA-30)
- [x] Suite completa verde en Windows y en `python:3.11-slim` tras corregir y repetir los fallos. [Detalle por partición y límites](testing/suites.md).
- [x] `export-interop.py --check` y `test_ci_manual_copy.py` en verde

**Subtareas**
- [x] Barrido
- [x] Suite en Windows
- [x] Suite en Linux (contenedor)

**Notas**: Origen: `memoria-visible` C08 (Documentación, interop y barridos); horas y coste heredados de su evaluación, repartidos entre las tareas de la característica. Núcleo sin backends (CA-19): `lint_plugin.py` y `tests/test_knowledge_services.py` en verde.

RED: test_subprocess_una_pasada_y_alias_posteriores falló con AssertionError al contar dos recorridos del árbol de sintaxis en lugar de uno · 2026-12-15.

**Seguimiento del 15 de diciembre**. Se ejecutaron las dos suites por particiones. Cada fallo inicial pasó en una comprobación posterior. Hubo omisiones y cambios de entorno. No se repitió la suite completa en un único commit final. Ver [resultados y reintentos](testing/suites.md), [revisión conjunta](testing/revision.md) y [análisis del sistema](testing/revision-sistema.md).

### T-49 — Contraste de componentes y estados interactivos

- **Changelog**: Mejora el contraste de la consola en los dos temas, incluidos los estados de selección y los botones.
- **Descripción**: Extender CA-22 a las superficies interactivas y a los componentes identificados en el recorrido T-29.
- **Estado**: completado
- **Tiempo humano**: sin estimación adicional
- **Tiempo IA (ejec.)**: sin medición independiente
- **Supervisión**: sin medición independiente
- **Dependencias**: T-04
- **Tipo**: frontend
- **Archivos**: `skills/plugin-panel/assets/control-center.css`, `tests/test_console_contrast_and_text_size.py`
- **Cubre (tests)**: M-02, E2E-09
- **Verificación**:
  - `python -m pytest -q tests/test_console_contrast_and_text_size.py tests/test_console_snapshots.py tests/test_panel_privacy.py` → 12 correctas en Windows.

**Criterios de aceptación**
- [x] Los pares de texto y fondo comprobados en los dos temas alcanzan 4,5 a 1.
- [x] Se comprueban también los colores literales de proveedor y ambos extremos de los degradados de los controles.

**Subtareas**
- [x] Reproducir el fallo en los dos temas antes del cambio de paleta.
- [x] Corregir los colores y repetir la suite de contraste, instantáneas y privacidad.

**Notas**: Origen en T-29 de consola-ux. Las estimaciones del plan conservan el presupuesto inicial. La inspección visual de M-02 se registra por separado.

RED: 2 pruebas fallaron con la paleta anterior. El texto secundario de Sesiones sobre el fondo de selección claro dio 4,338 a 1. El enlace de salto en oscuro dio 4,221 a 1. El extremo más claro del botón principal al pasar el puntero dio 2,771 a 1.

GREEN: los mismos pares alcanzan 4,601, 5,07 y 4,682 a 1 respectivamente. La prueba cubre combinaciones de la paleta, insignias, código, cronología, salto, envío, marca y proveedores en ambos temas.

## Revisión de dos lentes — intento 1: Fase 1 (T-01, T-02, T-03, T-04) - 1 Important de T-04 en el panel servido y 4 Minor (T-01, T-02, T-03, T-04)

**Veredicto del plugin**: gaps (T-04)

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-01","T-02","T-03","T-04"],"hallazgos":[{"correccion":"fix1","estado":"pendiente","evidencia":"skills/plugin-panel/scripts/panel_data.py:1087 frente a page-inicio.js:146-164,219-222; tests/test_panel_inicio_ui.py:408","gap":"page-inicio.js valida filas de recientes con 8 claves exactas; con resultado ninguna fila es valida e Inicio del panel servido muestra siempre el error de lectura; su test usa la forma antigua","grado":"Important","id":"H1","origen":["B"],"reclasificado_desde":null,"tareas":["T-04"]},{"correccion":"fix1","estado":"pendiente","evidencia":"docs/roadmap/2026-12-09-memoria-visible/testing/linea-base-consola.json; console_measure.py:202","gap":"commit, fecha, entorno, intercalado y dispersion de la linea base se anadieron a mano y la dispersion es p95 menos mediana de una pasada, no entre medianas de pasadas","grado":"Minor","id":"H2","origen":["A"],"reclasificado_desde":null,"tareas":["T-02","T-01"]},{"correccion":"fix1","estado":"pendiente","evidencia":"tests/console-live.test.mjs:211-216","gap":"ningun test cubre que un segundo Enter pliegue la leyenda","grado":"Minor","id":"H3","origen":["A"],"reclasificado_desde":null,"tareas":["T-03"]},{"correccion":"fix1","estado":"pendiente","evidencia":"skills/plugin-panel/scripts/console_measure.py:246-249","gap":"en Windows un listener comodin en 0.0.0.0 no impide el bind en 127.0.0.1 y la medicion sigue en vez de exit 2","grado":"Minor","id":"H4","origen":["B"],"reclasificado_desde":null,"tareas":["T-01"]},{"correccion":"deuda aceptada sin accion: commit historico; no afecta a P-07","estado":"deuda","evidencia":"commit 2530ee6","gap":"el commit de T-02 incluye el E2E del RED de T-03 y T-04","grado":"Minor","id":"H5","origen":["A"],"reclasificado_desde":null,"tareas":["T-02"]}],"id":"R1:T-01,T-02,T-03,T-04","intento":1,"lentes":{"A":"hallazgos","B":"hallazgos","C":"no-aplica","D":"sin-hallazgos"},"registro":"revision","resultado":{"T-01":"limpia","T-02":"limpia","T-03":"limpia","T-04":"con-hallazgos"},"seleccion":{"C":{"marcada":false,"motivo":"review-lens-select sin motivos de seguridad"},"D":{"marcada":true,"motivo":"review-lens-select: herramienta de medicion y servidor de actividad"},"rango":"bf90acc..e855c57"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Important | page-inicio.js valida filas de recientes con 8 claves exactas; con resultado ninguna fila es valida e Inicio del panel servido muestra siempre el error de lectura; su test usa la forma antigua (B) | T-04 | pendiente: fix1 | skills/plugin-panel/scripts/panel_data.py:1087 frente a page-inicio.js:146-164,219-222; tests/test_panel_inicio_ui.py:408 |
| 2 | Minor | commit, fecha, entorno, intercalado y dispersion de la linea base se anadieron a mano y la dispersion es p95 menos mediana de una pasada, no entre medianas de pasadas (A) | T-02, T-01 | pendiente: fix1 | docs/roadmap/2026-12-09-memoria-visible/testing/linea-base-consola.json; console_measure.py:202 |
| 3 | Minor | ningun test cubre que un segundo Enter pliegue la leyenda (A) | T-03 | pendiente: fix1 | tests/console-live.test.mjs:211-216 |
| 4 | Minor | en Windows un listener comodin en 0.0.0.0 no impide el bind en 127.0.0.1 y la medicion sigue en vez de exit 2 (B) | T-01 | pendiente: fix1 | skills/plugin-panel/scripts/console_measure.py:246-249 |
| 5 | Minor | el commit de T-02 incluye el E2E del RED de T-03 y T-04 (A) | T-02 | deuda aceptada: deuda aceptada sin accion: commit historico; no afecta a P-07 | commit 2530ee6 |

Selección (`review-lens-select`, `bf90acc..e855c57`): C no marcada · D marcada.
Lentes: A con hallazgos · B con hallazgos · C no aplica · D sin hallazgos. Resultado: 0 Critical, 1 Important, 4 Minor. Por tarea: T-01 limpia, T-02 limpia, T-03 limpia, T-04 con hallazgos.
<!-- fin del registro de revisión -->

## Revisión de dos lentes — intento 2: Fase 1 (T-01, T-02, T-03, T-04) - fix1 verificado; 0 Critical ni Important; 2 Minor de T-01 a deuda (T-01, T-02, T-03, T-04)

**Veredicto del plugin**: limpio

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-01","T-02","T-03","T-04"],"hallazgos":[{"correccion":"deuda aceptada por el criterio de cierre; destino T-17 (nueva medicion con console_measure)","estado":"deuda","evidencia":"skills/plugin-panel/scripts/console_measure.py:279-291 (sonda rev/f1-2/probe_wild.py)","gap":"SO_EXCLUSIVEADDRUSE en el socket propio no impide el bind sobre un listener comodin ya existente en Winsock real; el test lo aprueba con un transporte falso","grado":"Minor","id":"H1","origen":["B"],"reclasificado_desde":null,"tareas":["T-01"]},{"correccion":"deuda aceptada por el criterio de cierre; destino T-17","estado":"deuda","evidencia":"skills/plugin-panel/scripts/console_measure.py:245-251","gap":"el informe registra HEAD sin indicar si el arbol tiene cambios sin comitear","grado":"Minor","id":"H2","origen":["B"],"reclasificado_desde":null,"tareas":["T-01"]}],"id":"R2:T-01,T-02,T-03,T-04","intento":2,"lentes":{"A":"sin-hallazgos","B":"hallazgos","C":"no-aplica","D":"sin-hallazgos"},"registro":"revision","resultado":{"T-01":"limpia","T-02":"limpia","T-03":"limpia","T-04":"limpia"},"seleccion":{"C":{"marcada":false,"motivo":"review-lens-select sin motivos de seguridad"},"D":{"marcada":true,"motivo":"herramienta de medicion"},"rango":"fda2c64..4fe0f7e"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Minor | SO_EXCLUSIVEADDRUSE en el socket propio no impide el bind sobre un listener comodin ya existente en Winsock real; el test lo aprueba con un transporte falso (B) | T-01 | deuda aceptada: deuda aceptada por el criterio de cierre; destino T-17 (nueva medicion con console_measure) | skills/plugin-panel/scripts/console_measure.py:279-291 (sonda rev/f1-2/probe_wild.py) |
| 2 | Minor | el informe registra HEAD sin indicar si el arbol tiene cambios sin comitear (B) | T-01 | deuda aceptada: deuda aceptada por el criterio de cierre; destino T-17 | skills/plugin-panel/scripts/console_measure.py:245-251 |

Selección (`review-lens-select`, `fda2c64..4fe0f7e`): C no marcada · D marcada.
Lentes: A sin hallazgos · B con hallazgos · C no aplica · D sin hallazgos. Resultado: 0 Critical, 0 Important, 2 Minor. Por tarea: T-01 limpia, T-02 limpia, T-03 limpia, T-04 limpia.
<!-- fin del registro de revisión -->

## Revisión de dos lentes — intento 1: Fase 2 (T-05, T-06, T-07) - 0 Critical ni Important; 3 Minor a deuda (T-05, T-06, T-07)

Pendiente de revisión; sin veredicto.

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-05","T-06","T-07"],"hallazgos":[{"correccion":"deuda aceptada por el criterio de cierre; destino T-29 (recorrido de accesibilidad en los dos temas)","estado":"deuda","evidencia":"skills/plugin-panel/assets/control-center.css:4,8,11 (sonda rev/f2/probe_contrast.py)","gap":"el test mide 12 pares fijos; pares reales siguen bajo 4,5:1 (fila seleccionada y hover, badge de exito, code, skip-link, colores literales de provider-mark); ninguno empeora","grado":"Minor","id":"H1","origen":["A"],"reclasificado_desde":null,"tareas":["T-05"]},{"correccion":"deuda aceptada por el criterio de cierre; destino T-29 y la revision manual M-02","estado":"deuda","evidencia":"skills/plugin-panel/assets/control-center.css:3","gap":"en el tema claro subtle y muted quedan a 1,152:1 entre si y peligra el criterio de M-02 de que se distingan","grado":"Minor","id":"H2","origen":["A"],"reclasificado_desde":null,"tareas":["T-05"]},{"correccion":"deuda aceptada por el criterio de cierre; destino T-20 (foco por ID al refrescar)","estado":"deuda","evidencia":"skills/plugin-panel/assets/console-context.js:299","gap":"si la ejecucion enfocada desaparece tras el sondeo el foco cae a body; no es regresion","grado":"Minor","id":"H3","origen":["B"],"reclasificado_desde":null,"tareas":["T-06"]}],"id":"R1:T-05,T-06,T-07","intento":1,"lentes":{"A":"hallazgos","B":"hallazgos","C":"no-aplica","D":"no-aplica"},"registro":"revision","resultado":{"T-05":"limpia","T-06":"limpia","T-07":"limpia"},"seleccion":{"C":{"marcada":false,"motivo":"review-lens-select sin motivos de seguridad"},"D":{"marcada":false,"motivo":"review-lens-select sin motivos de rendimiento; el revisor no vio coste"},"rango":"ce9728f..d7cb259"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Minor | el test mide 12 pares fijos; pares reales siguen bajo 4,5:1 (fila seleccionada y hover, badge de exito, code, skip-link, colores literales de provider-mark); ninguno empeora (A) | T-05 | deuda aceptada: deuda aceptada por el criterio de cierre; destino T-29 (recorrido de accesibilidad en los dos temas) | skills/plugin-panel/assets/control-center.css:4,8,11 (sonda rev/f2/probe_contrast.py) |
| 2 | Minor | en el tema claro subtle y muted quedan a 1,152:1 entre si y peligra el criterio de M-02 de que se distingan (A) | T-05 | deuda aceptada: deuda aceptada por el criterio de cierre; destino T-29 y la revision manual M-02 | skills/plugin-panel/assets/control-center.css:3 |
| 3 | Minor | si la ejecucion enfocada desaparece tras el sondeo el foco cae a body; no es regresion (B) | T-06 | deuda aceptada: deuda aceptada por el criterio de cierre; destino T-20 (foco por ID al refrescar) | skills/plugin-panel/assets/console-context.js:299 |

Selección (`review-lens-select`, `ce9728f..d7cb259`): C no marcada · D no marcada.
Lentes: A con hallazgos · B con hallazgos · C no aplica · D no aplica. Resultado: 0 Critical, 0 Important, 3 Minor. Por tarea: T-05 limpia, T-06 limpia, T-07 limpia.
<!-- fin del registro de revisión -->

## Revisión de dos lentes — intento 1: Fase 3 (T-08, T-09, T-10, T-11) - 0 Critical ni Important; 2 Minor a deuda (T-08, T-09, T-10, T-11)

**Veredicto del plugin**: limpio

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-08","T-09","T-10","T-11"],"hallazgos":[{"correccion":"deuda aceptada por el criterio de cierre; destino T-17 (espera progresiva)","estado":"deuda","evidencia":"skills/plugin-panel/scripts/console_service.py:189; assets/console-context.js:353-354 (sonda rev/f3/p3.py)","gap":"tras un refresco fallido, el sondeo de reintento devuelve refreshing con status partial sin refresh_failed y la vista cambia el aviso a Lectura parcial y lo vuelve a anunciar en cada reintento","grado":"Minor","id":"H1","origen":["B"],"reclasificado_desde":null,"tareas":["T-08"]},{"correccion":"deuda aceptada por el criterio de cierre; destino T-28 (E2E de UI)","estado":"deuda","evidencia":"agent-kits/shared/knowledge-view.py:464-470 (sonda rev/f3/p5.py)","gap":"al pasar de 64 KiB bound_output retira antes la sucesion y las citas que el texto, en contra de mostrar primero la sucesion; solo con contenido no ASCII muy extenso","grado":"Minor","id":"H2","origen":["B"],"reclasificado_desde":null,"tareas":["T-09","T-11"]}],"id":"R1:T-08,T-09,T-10,T-11","intento":1,"lentes":{"A":"sin-hallazgos","B":"hallazgos","C":"sin-hallazgos","D":"no-aplica"},"registro":"revision","resultado":{"T-08":"limpia","T-09":"limpia","T-10":"limpia","T-11":"limpia"},"seleccion":{"C":{"marcada":true,"motivo":"forzada por el orquestador: lectura del journal y de docs/knowledge"},"D":{"marcada":false,"motivo":"review-lens-select sin motivos de rendimiento"},"rango":"3a219d4..2133b18"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Minor | tras un refresco fallido, el sondeo de reintento devuelve refreshing con status partial sin refresh_failed y la vista cambia el aviso a Lectura parcial y lo vuelve a anunciar en cada reintento (B) | T-08 | deuda aceptada: deuda aceptada por el criterio de cierre; destino T-17 (espera progresiva) | skills/plugin-panel/scripts/console_service.py:189; assets/console-context.js:353-354 (sonda rev/f3/p3.py) |
| 2 | Minor | al pasar de 64 KiB bound_output retira antes la sucesion y las citas que el texto, en contra de mostrar primero la sucesion; solo con contenido no ASCII muy extenso (B) | T-09, T-11 | deuda aceptada: deuda aceptada por el criterio de cierre; destino T-28 (E2E de UI) | agent-kits/shared/knowledge-view.py:464-470 (sonda rev/f3/p5.py) |

Selección (`review-lens-select`, `3a219d4..2133b18`): C marcada · D no marcada.
Lentes: A sin hallazgos · B con hallazgos · C sin hallazgos · D no aplica. Resultado: 0 Critical, 0 Important, 2 Minor. Por tarea: T-08 limpia, T-09 limpia, T-10 limpia, T-11 limpia.
<!-- fin del registro de revisión -->

## Revisión de dos lentes — intento 1: Fase 4 (T-12 a T-17) - 4 Important y 2 Minor en T-13, T-14 y T-15; T-12, T-16 y T-17 sin defectos (T-12, T-13, T-14, T-15, T-16, T-17)

**Veredicto del plugin**: gaps (T-13, T-14, T-15)

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-12","T-13","T-14","T-15","T-16","T-17"],"hallazgos":[{"correccion":"fix1","estado":"pendiente","evidencia":"skills/plugin-panel/scripts/console_service.py:237-247 (sonda rev/test_probe_c.py)","gap":"los titulos de tarea de las transiciones llegan al navegador sin el depurador: secretos y ruta del home sin redactar; la vista de plan si los tapa (CWE-212)","grado":"Important","id":"H1","origen":["C"],"reclasificado_desde":null,"tareas":["T-14"]},{"correccion":"fix1","estado":"pendiente","evidencia":"agent-activity-store.py:591,629,658 (sondas rev/probe_index.py, probe_race2.py, probe_repair.py)","gap":"un indice lateral ilegible (carrera state_busy, mas de 64 KiB o directorio) deja todas las transiciones en unreadable y el siguiente record no lo repara","grado":"Important","id":"H2","origen":["B"],"reclasificado_desde":null,"tareas":["T-13"]},{"correccion":"fix1","estado":"pendiente","evidencia":"skills/plugin-panel/scripts/console_service.py:237 (medido por la lente B)","gap":"resolve_transitions relee y proyecta cada ledger en cada sondeo de Actividad sin cache: 2,2 s con 10 planes y 21-28 s con 128, frente a sondeo de 2 s y timeout de 30 s","grado":"Important","id":"H3","origen":["B"],"reclasificado_desde":null,"tareas":["T-14"]},{"correccion":"fix1","estado":"pendiente","evidencia":"tests/console-live.test.mjs:156,188-200; control-center.js:116-120","gap":"la prueba de que Ver tarea no pone datos en la URL no puede fallar: el fixture sustituye navigate y nunca se ejecuta replaceState","grado":"Important","id":"H4","origen":["A"],"reclasificado_desde":null,"tareas":["T-15"]},{"correccion":"fix1","estado":"pendiente","evidencia":"agent-activity-store.py:605; test_plugin_panel_transitions.py:161 (sonda rev/f4a/zero.py)","gap":"un task-transitions.json de 0 bytes o solo salto de linea da aviso de lectura cuando CA-11 lo trata como vacio","grado":"Minor","id":"H5","origen":["A"],"reclasificado_desde":null,"tareas":["T-14"]},{"correccion":"fix1","estado":"pendiente","evidencia":"console-context.js:231; console-plans.js:148","gap":"Ver tarea sale aunque la tarea ya no exista en el ledger; con el 404 el dialogo se queda en Leyendo la tarea","grado":"Minor","id":"H6","origen":["B"],"reclasificado_desde":null,"tareas":["T-15"]}],"id":"R1:T-12,T-13,T-14,T-15,T-16,T-17","intento":1,"lentes":{"A":"hallazgos","B":"hallazgos","C":"hallazgos","D":"no-aplica"},"registro":"revision","resultado":{"T-12":"limpia","T-13":"con-hallazgos","T-14":"con-hallazgos","T-15":"con-hallazgos","T-16":"limpia","T-17":"limpia"},"seleccion":{"C":{"marcada":true,"motivo":"rutas de sesiones: console_sessions.py"},"D":{"marcada":false,"motivo":"sin motivos de rendimiento por ruta ni contenido; la lente B midio el coste de Actividad"},"rango":"ccc7bdc..7226b99"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Important | los titulos de tarea de las transiciones llegan al navegador sin el depurador: secretos y ruta del home sin redactar; la vista de plan si los tapa (CWE-212) (C) | T-14 | pendiente: fix1 | skills/plugin-panel/scripts/console_service.py:237-247 (sonda rev/test_probe_c.py) |
| 2 | Important | un indice lateral ilegible (carrera state_busy, mas de 64 KiB o directorio) deja todas las transiciones en unreadable y el siguiente record no lo repara (B) | T-13 | pendiente: fix1 | agent-activity-store.py:591,629,658 (sondas rev/probe_index.py, probe_race2.py, probe_repair.py) |
| 3 | Important | resolve_transitions relee y proyecta cada ledger en cada sondeo de Actividad sin cache: 2,2 s con 10 planes y 21-28 s con 128, frente a sondeo de 2 s y timeout de 30 s (B) | T-14 | pendiente: fix1 | skills/plugin-panel/scripts/console_service.py:237 (medido por la lente B) |
| 4 | Important | la prueba de que Ver tarea no pone datos en la URL no puede fallar: el fixture sustituye navigate y nunca se ejecuta replaceState (A) | T-15 | pendiente: fix1 | tests/console-live.test.mjs:156,188-200; control-center.js:116-120 |
| 5 | Minor | un task-transitions.json de 0 bytes o solo salto de linea da aviso de lectura cuando CA-11 lo trata como vacio (A) | T-14 | pendiente: fix1 | agent-activity-store.py:605; test_plugin_panel_transitions.py:161 (sonda rev/f4a/zero.py) |
| 6 | Minor | Ver tarea sale aunque la tarea ya no exista en el ledger; con el 404 el dialogo se queda en Leyendo la tarea (B) | T-15 | pendiente: fix1 | console-context.js:231; console-plans.js:148 |

Selección (`review-lens-select`, `ccc7bdc..7226b99`): C marcada · D no marcada.
Lentes: A con hallazgos · B con hallazgos · C con hallazgos · D no aplica. Resultado: 0 Critical, 4 Important, 2 Minor. Por tarea: T-12 limpia, T-13 con hallazgos, T-14 con hallazgos, T-15 con hallazgos, T-16 limpia, T-17 limpia.
<!-- fin del registro de revisión -->

## Revisión de dos lentes — intento 2: Fase 4 (T-12 a T-17) - fix1 verificado; 0 Critical ni Important; 1 Minor de evidencia corregido y 1 Minor de rendimiento a deuda (T-12, T-13, T-14, T-15, T-16, T-17)

**Veredicto del plugin**: limpio

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-12","T-13","T-14","T-15","T-16","T-17"],"hallazgos":[{"correccion":"orquestador: RED reproducido sobre d701c48 (10 failed) y salida real 41 passed","estado":"corregido","evidencia":"docs/roadmap/2026-12-09-memoria-visible/tasks.md bloque Evidencia fix1 de T-14","gap":"la evidencia del fix1 de T-14 no traia linea RED ni la salida de su propia Verificacion","grado":"Minor","id":"H1","origen":["A"],"reclasificado_desde":null,"tareas":["T-14"]},{"correccion":"deuda con destino T-27 (medicion E3a)","estado":"deuda","evidencia":"skills/plugin-panel/scripts/panel_data.py:53-66; console_service.py:257,260 (sondas rev/f4-2b/perf.py y prof.py)","gap":"el primer sondeo de Actividad reimporta ledger-view por cada plan distinto de las 20 filas visibles: hasta 7,5 s con 20 planes; viene de antes y el fix1 lo acota","grado":"Minor","id":"H2","origen":["B"],"reclasificado_desde":null,"tareas":["T-14"]}],"id":"R2:T-12,T-13,T-14,T-15,T-16,T-17","intento":2,"lentes":{"A":"hallazgos","B":"hallazgos","C":"sin-hallazgos","D":"no-aplica"},"registro":"revision","resultado":{"T-12":"limpia","T-13":"limpia","T-14":"limpia","T-15":"limpia","T-16":"limpia","T-17":"limpia"},"seleccion":{"C":{"marcada":true,"motivo":"rutas de sesiones: console_sessions.py"},"D":{"marcada":false,"motivo":"sin motivos de rendimiento por ruta ni contenido; la lente B midio el coste de Actividad"},"rango":"ef8d39c..acf9bf8"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Minor | la evidencia del fix1 de T-14 no traia linea RED ni la salida de su propia Verificacion (A) | T-14 | corregido: orquestador: RED reproducido sobre d701c48 (10 failed) y salida real 41 passed | docs/roadmap/2026-12-09-memoria-visible/tasks.md bloque Evidencia fix1 de T-14 |
| 2 | Minor | el primer sondeo de Actividad reimporta ledger-view por cada plan distinto de las 20 filas visibles: hasta 7,5 s con 20 planes; viene de antes y el fix1 lo acota (B) | T-14 | deuda aceptada: deuda con destino T-27 (medicion E3a) | skills/plugin-panel/scripts/panel_data.py:53-66; console_service.py:257,260 (sondas rev/f4-2b/perf.py y prof.py) |

Selección (`review-lens-select`, `ef8d39c..acf9bf8`): C marcada · D no marcada.
Lentes: A con hallazgos · B con hallazgos · C sin hallazgos · D no aplica. Resultado: 0 Critical, 0 Important, 2 Minor. Por tarea: T-12 limpia, T-13 limpia, T-14 limpia, T-15 limpia, T-16 limpia, T-17 limpia.
<!-- fin del registro de revisión -->

## Revisión de dos lentes — intento 1: Fase 5 (T-18, T-19, T-20) - 3 Important en T-19 y T-20 y 4 Minor al fix1 (T-18, T-19, T-20)

**Veredicto del plugin**: gaps (T-19, T-20)

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-18","T-19","T-20"],"hallazgos":[{"correccion":"fix1","estado":"pendiente","evidencia":"skills/plugin-panel/assets/console-sessions.js:25,49,60 (sonda rev/f5b/probe.test.mjs PROBE1)","gap":"la firma del inventario incluye observed_at de cada proveedor: cada nueva consulta rehace el bloque, cierra Datos tecnicos y deja el foco fuera del documento","grado":"Important","id":"H1","origen":["B"],"reclasificado_desde":null,"tareas":["T-19"]},{"correccion":"fix1","estado":"pendiente","evidencia":"skills/plugin-panel/assets/console-sessions.js:69-74,85 (sondas PROBE2 y PROBE3)","gap":"si la fila enfocada desaparece y la lista queda vacia (por filtro o sin sesiones) las salidas tempranas saltan el respaldo y el foco se pierde","grado":"Important","id":"H2","origen":["B"],"reclasificado_desde":null,"tareas":["T-20"]},{"correccion":"fix1","estado":"pendiente","evidencia":"skills/plugin-panel/assets/console-sessions.js:48; console_codex.py:50","gap":"un hilo de Codex con parentThreadId muestra Subagente de id nativo en la tarjeta, fuera de Datos tecnicos; el fixture del test no trae parent_id","grado":"Important","id":"H3","origen":["A"],"reclasificado_desde":null,"tareas":["T-19"]},{"correccion":"fix1","estado":"pendiente","evidencia":"tests/e2e/control-center.mjs:64-67,81","gap":"el E2E existente sigue esperando el recuento 1 con un fixture parcial; tras T-18 la consola pinta el limite inferior","grado":"Minor","id":"H4","origen":["A"],"reclasificado_desde":null,"tareas":["T-18"]},{"correccion":"fix1","estado":"pendiente","evidencia":"docs/roadmap/2026-12-09-memoria-visible/tasks.md bloque de T-18","gap":"la deuda de la guia session-visibility remite a T-26 y T-31 pero ninguna declara ese fichero ni su espejo EN en Archivos","grado":"Minor","id":"H5","origen":["A"],"reclasificado_desde":null,"tareas":["T-18"]},{"correccion":"fix1","estado":"pendiente","evidencia":"skills/plugin-panel/assets/control-center.html:65","gap":"el aria-label del contenedor conserva Sesiones externas del proyecto y contradice el titulo nuevo de CA-06","grado":"Minor","id":"H6","origen":["A"],"reclasificado_desde":null,"tareas":["T-18"]},{"correccion":"fix1","estado":"pendiente","evidencia":"skills/plugin-panel/assets/console-sessions.js:56","gap":"el aviso dice que las conexiones conocidas siguen debajo cuando tras el reordenado las conversaciones propias quedan arriba","grado":"Minor","id":"H7","origen":["A"],"reclasificado_desde":null,"tareas":["T-19"]}],"id":"R1:T-18,T-19,T-20","intento":1,"lentes":{"A":"hallazgos","B":"hallazgos","C":"sin-hallazgos","D":"no-aplica"},"registro":"revision","resultado":{"T-18":"limpia","T-19":"con-hallazgos","T-20":"con-hallazgos"},"seleccion":{"C":{"marcada":true,"motivo":"rutas de sesiones: console-sessions.js"},"D":{"marcada":false,"motivo":"sin motivos de rendimiento por ruta ni contenido"},"rango":"f4886b4..0013b2d"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Important | la firma del inventario incluye observed_at de cada proveedor: cada nueva consulta rehace el bloque, cierra Datos tecnicos y deja el foco fuera del documento (B) | T-19 | pendiente: fix1 | skills/plugin-panel/assets/console-sessions.js:25,49,60 (sonda rev/f5b/probe.test.mjs PROBE1) |
| 2 | Important | si la fila enfocada desaparece y la lista queda vacia (por filtro o sin sesiones) las salidas tempranas saltan el respaldo y el foco se pierde (B) | T-20 | pendiente: fix1 | skills/plugin-panel/assets/console-sessions.js:69-74,85 (sondas PROBE2 y PROBE3) |
| 3 | Important | un hilo de Codex con parentThreadId muestra Subagente de id nativo en la tarjeta, fuera de Datos tecnicos; el fixture del test no trae parent_id (A) | T-19 | pendiente: fix1 | skills/plugin-panel/assets/console-sessions.js:48; console_codex.py:50 |
| 4 | Minor | el E2E existente sigue esperando el recuento 1 con un fixture parcial; tras T-18 la consola pinta el limite inferior (A) | T-18 | pendiente: fix1 | tests/e2e/control-center.mjs:64-67,81 |
| 5 | Minor | la deuda de la guia session-visibility remite a T-26 y T-31 pero ninguna declara ese fichero ni su espejo EN en Archivos (A) | T-18 | pendiente: fix1 | docs/roadmap/2026-12-09-memoria-visible/tasks.md bloque de T-18 |
| 6 | Minor | el aria-label del contenedor conserva Sesiones externas del proyecto y contradice el titulo nuevo de CA-06 (A) | T-18 | pendiente: fix1 | skills/plugin-panel/assets/control-center.html:65 |
| 7 | Minor | el aviso dice que las conexiones conocidas siguen debajo cuando tras el reordenado las conversaciones propias quedan arriba (A) | T-19 | pendiente: fix1 | skills/plugin-panel/assets/console-sessions.js:56 |

Selección (`review-lens-select`, `f4886b4..0013b2d`): C marcada · D no marcada.
Lentes: A con hallazgos · B con hallazgos · C sin hallazgos · D no aplica. Resultado: 0 Critical, 3 Important, 4 Minor. Por tarea: T-18 limpia, T-19 con hallazgos, T-20 con hallazgos.
<!-- fin del registro de revisión -->

## Revisión de dos lentes — intento 2: Fase 5 (T-18, T-19, T-20) - fix1 verificado salvo T-19; 1 Critical de NodeList en navegador real y 2 Important en T-19 al fix2 (T-18, T-19, T-20)

**Veredicto del plugin**: gaps (T-19)

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-18","T-19","T-20"],"hallazgos":[{"correccion":"fix2","estado":"pendiente","evidencia":"skills/plugin-panel/assets/console-sessions.js:22 (Chromium headless, rev/f5-2/nodelist.html)","gap":"activityOpen llama a filter sobre el resultado de querySelectorAll: en un navegador real es una NodeList sin filter, el primer render lanza TypeError y la vista de Sesiones no pinta recuento ni lista; el DOM falso devuelve un Array","grado":"Critical","id":"H1","origen":["B"],"reclasificado_desde":null,"tareas":["T-19"]},{"correccion":"fix2","estado":"pendiente","evidencia":"skills/plugin-panel/assets/console-sessions.js:29,43 (sonda rev/f5-2 PROBE6)","gap":"con la misma firma el texto Leido se reescribe con el source guardado al reconstruir y no con el proveedor nuevo: la hora se congela y miente sobre la frescura","grado":"Important","id":"H2","origen":["B"],"reclasificado_desde":null,"tareas":["T-19"]},{"correccion":"fix2","estado":"pendiente","evidencia":"skills/plugin-panel/assets/console-sessions.js:31,54-55,69 (sonda rev/f5-2 PROBE7)","gap":"el foco de Datos tecnicos no se conserva: el enfocable es el summary sin id y el id lo lleva el details, asi que ante un cambio real el foco queda en un nodo desconectado","grado":"Important","id":"H3","origen":["B"],"reclasificado_desde":null,"tareas":["T-19"]}],"id":"R2:T-18,T-19,T-20","intento":2,"lentes":{"A":"sin-hallazgos","B":"hallazgos","C":"sin-hallazgos","D":"no-aplica"},"registro":"revision","resultado":{"T-18":"limpia","T-19":"con-hallazgos","T-20":"limpia"},"seleccion":{"C":{"marcada":true,"motivo":"rutas de sesiones: console-sessions.js"},"D":{"marcada":false,"motivo":"sin motivos de rendimiento por ruta ni contenido"},"rango":"f08ca03..4ade126"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Critical | activityOpen llama a filter sobre el resultado de querySelectorAll: en un navegador real es una NodeList sin filter, el primer render lanza TypeError y la vista de Sesiones no pinta recuento ni lista; el DOM falso devuelve un Array (B) | T-19 | pendiente: fix2 | skills/plugin-panel/assets/console-sessions.js:22 (Chromium headless, rev/f5-2/nodelist.html) |
| 2 | Important | con la misma firma el texto Leido se reescribe con el source guardado al reconstruir y no con el proveedor nuevo: la hora se congela y miente sobre la frescura (B) | T-19 | pendiente: fix2 | skills/plugin-panel/assets/console-sessions.js:29,43 (sonda rev/f5-2 PROBE6) |
| 3 | Important | el foco de Datos tecnicos no se conserva: el enfocable es el summary sin id y el id lo lleva el details, asi que ante un cambio real el foco queda en un nodo desconectado (B) | T-19 | pendiente: fix2 | skills/plugin-panel/assets/console-sessions.js:31,54-55,69 (sonda rev/f5-2 PROBE7) |

Selección (`review-lens-select`, `f08ca03..4ade126`): C marcada · D no marcada.
Lentes: A sin hallazgos · B con hallazgos · C sin hallazgos · D no aplica. Resultado: 1 Critical, 2 Important, 0 Minor. Por tarea: T-18 limpia, T-19 con hallazgos, T-20 limpia.
<!-- fin del registro de revisión -->

## Revisión de dos lentes — intento 1: Fase 6 (T-21 a T-25) - 3 Important en T-21 y T-24 y 4 Minor al fix1; T-23 sin defectos (T-21, T-22, T-23, T-24, T-25)

**Veredicto del plugin**: gaps (T-21, T-24)

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-21","T-22","T-23","T-24","T-25"],"hallazgos":[{"correccion":"fix1","estado":"pendiente","evidencia":"skills/plugin-panel/scripts/console_service.py:358,365 (sonda rev/f6a/probe.py)","gap":"con jira.json o confluence.json heredados la ayuda dice archivo leido ninguno mientras pinta la tarjeta heredada, y un json heredado invalido nombra integrations.json, que no existe","grado":"Important","id":"H1","origen":["A"],"reclasificado_desde":null,"tareas":["T-21"]},{"correccion":"fix1","estado":"pendiente","evidencia":"skills/plugin-panel/scripts/console_service.py:363; commands/setup.md:22 (sonda rev/f6b/integ_probe.py)","gap":"un proyecto que rechazo integraciones en setup (bindings vacios) sale como servicios desactivados en vez de sin servicios declarados","grado":"Important","id":"H2","origen":["B"],"reclasificado_desde":null,"tareas":["T-21"]},{"correccion":"fix1","estado":"pendiente","evidencia":"skills/plugin-panel/scripts/console_snapshots.py:21-22; console_service.py:396; console-context.js:615 (sonda rev/f6b/snap_probe.py)","gap":"Volver a consultar no hace nada durante 60 s tras un fallo: la cache marca el intento y devuelve el mismo unavailable sin recalcular","grado":"Important","id":"H3","origen":["B"],"reclasificado_desde":null,"tareas":["T-24"]},{"correccion":"fix1","estado":"pendiente","evidencia":"skills/plugin-panel/assets/console-context.js:604-606","gap":"la nota de conflicto usa solo la primera fila y casa por nombre: con dos piezas del proyecto y una del bundle calla la procedencia del bundle","grado":"Minor","id":"H4","origen":["A"],"reclasificado_desde":null,"tareas":["T-24"]},{"correccion":"fix1","estado":"pendiente","evidencia":"tests/console-live.test.mjs test a task.read binding","gap":"el test de CA-13 no pulsa Preparar configuracion ni comprueba que no se envia nada","grado":"Minor","id":"H5","origen":["A"],"reclasificado_desde":null,"tareas":["T-22"]},{"correccion":"fix1","estado":"pendiente","evidencia":"skills/plugin-panel/assets/console-context.js:17-22,550,630 (sonda rev/f6b/catalog_probe.test.mjs)","gap":"el filtro de entorno sobrevive al cambio de workspace sin opcion que lo muestre y todo sale vacio; Quitar filtros pierde el foco","grado":"Minor","id":"H6","origen":["B"],"reclasificado_desde":null,"tareas":["T-24"]},{"correccion":"fix1","estado":"pendiente","evidencia":"skills/plugin-panel/assets/control-center.js:288-290,308","gap":"tras Ir a la seccion el evento close asincrono del dialogo devuelve el foco al boton de ayuda despues de enfocar main","grado":"Minor","id":"H7","origen":["B"],"reclasificado_desde":null,"tareas":["T-25"]}],"id":"R1:T-21,T-22,T-23,T-24,T-25","intento":1,"lentes":{"A":"hallazgos","B":"hallazgos","C":"sin-hallazgos","D":"sin-hallazgos"},"registro":"revision","resultado":{"T-21":"con-hallazgos","T-22":"limpia","T-23":"limpia","T-24":"con-hallazgos","T-25":"limpia"},"seleccion":{"C":{"marcada":true,"motivo":"rutas de sesiones: console-sessions.js"},"D":{"marcada":true,"motivo":"await en bucle en control-center.js:306 (falso positivo: el await esta en el cierre de cada boton)"},"rango":"4ade126..e1bdad2"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Important | con jira.json o confluence.json heredados la ayuda dice archivo leido ninguno mientras pinta la tarjeta heredada, y un json heredado invalido nombra integrations.json, que no existe (A) | T-21 | pendiente: fix1 | skills/plugin-panel/scripts/console_service.py:358,365 (sonda rev/f6a/probe.py) |
| 2 | Important | un proyecto que rechazo integraciones en setup (bindings vacios) sale como servicios desactivados en vez de sin servicios declarados (B) | T-21 | pendiente: fix1 | skills/plugin-panel/scripts/console_service.py:363; commands/setup.md:22 (sonda rev/f6b/integ_probe.py) |
| 3 | Important | Volver a consultar no hace nada durante 60 s tras un fallo: la cache marca el intento y devuelve el mismo unavailable sin recalcular (B) | T-24 | pendiente: fix1 | skills/plugin-panel/scripts/console_snapshots.py:21-22; console_service.py:396; console-context.js:615 (sonda rev/f6b/snap_probe.py) |
| 4 | Minor | la nota de conflicto usa solo la primera fila y casa por nombre: con dos piezas del proyecto y una del bundle calla la procedencia del bundle (A) | T-24 | pendiente: fix1 | skills/plugin-panel/assets/console-context.js:604-606 |
| 5 | Minor | el test de CA-13 no pulsa Preparar configuracion ni comprueba que no se envia nada (A) | T-22 | pendiente: fix1 | tests/console-live.test.mjs test a task.read binding |
| 6 | Minor | el filtro de entorno sobrevive al cambio de workspace sin opcion que lo muestre y todo sale vacio; Quitar filtros pierde el foco (B) | T-24 | pendiente: fix1 | skills/plugin-panel/assets/console-context.js:17-22,550,630 (sonda rev/f6b/catalog_probe.test.mjs) |
| 7 | Minor | tras Ir a la seccion el evento close asincrono del dialogo devuelve el foco al boton de ayuda despues de enfocar main (B) | T-25 | pendiente: fix1 | skills/plugin-panel/assets/control-center.js:288-290,308 |

Selección (`review-lens-select`, `4ade126..e1bdad2`): C marcada · D marcada.
Lentes: A con hallazgos · B con hallazgos · C sin hallazgos · D sin hallazgos. Resultado: 0 Critical, 3 Important, 4 Minor. Por tarea: T-21 con hallazgos, T-22 limpia, T-23 limpia, T-24 con hallazgos, T-25 limpia.
<!-- fin del registro de revisión -->

## Revisión de dos lentes — intento 3: Fase 5 (T-18, T-19, T-20) - fix2 verificado con Chromium real; 0 Critical ni Important; 1 Minor de frescura a deuda (T-18, T-19, T-20)

**Veredicto del plugin**: limpio

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-18","T-19","T-20"],"hallazgos":[{"correccion":"deuda con destino T-27 (frescura en la medicion E3a)","estado":"deuda","evidencia":"skills/plugin-panel/assets/console-sessions.js:29,43; console_claude.py:178-180 (sonda rev/f5-3 PROBE11)","gap":"Leido del inventario avanza con cada intento fallido porque el backend pone observed_at aunque el proveedor este unavailable","grado":"Minor","id":"H1","origen":["B"],"reclasificado_desde":null,"tareas":["T-19"]}],"id":"R3:T-18,T-19,T-20","intento":3,"lentes":{"A":"sin-hallazgos","B":"hallazgos","C":"sin-hallazgos","D":"no-aplica"},"registro":"revision","resultado":{"T-18":"limpia","T-19":"limpia","T-20":"limpia"},"seleccion":{"C":{"marcada":true,"motivo":"rutas de sesiones: console-sessions.js"},"D":{"marcada":false,"motivo":"sin motivos de rendimiento por ruta ni contenido"},"rango":"377184c..3456e43"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Minor | Leido del inventario avanza con cada intento fallido porque el backend pone observed_at aunque el proveedor este unavailable (B) | T-19 | deuda aceptada: deuda con destino T-27 (frescura en la medicion E3a) | skills/plugin-panel/assets/console-sessions.js:29,43; console_claude.py:178-180 (sonda rev/f5-3 PROBE11) |

Selección (`review-lens-select`, `377184c..3456e43`): C marcada · D no marcada.
Lentes: A sin hallazgos · B con hallazgos · C sin hallazgos · D no aplica. Resultado: 0 Critical, 0 Important, 1 Minor. Por tarea: T-18 limpia, T-19 limpia, T-20 limpia.
<!-- fin del registro de revisión -->

## Revisión de dos lentes — intento 2: Fase 6 (T-21 a T-25) - fix1 verificado; 0 Critical ni Important; 2 Minor de T-24 a deuda (T-21, T-22, T-23, T-24, T-25)

**Veredicto del plugin**: limpio

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-21","T-22","T-23","T-24","T-25"],"hallazgos":[{"correccion":"deuda con destino T-28","estado":"deuda","evidencia":"skills/plugin-panel/scripts/console_snapshots.py:34; console-context.js:662 (sonda mv/rev/f6-2/snap2.py)","gap":"durante el recalculo forzado tras un fallo la consola vuelve a pintar No se pudo leer el catalogo hasta el siguiente sondeo","grado":"Minor","id":"H1","origen":["B"],"reclasificado_desde":null,"tareas":["T-24"]},{"correccion":"deuda con destino T-28","estado":"deuda","evidencia":"skills/plugin-panel/scripts/control_center.py:122 (sonda mv/rev/f6-2/test_http_refresh.py)","gap":"ningun test HTTP cubre la ruta catalog/refresh: borrar su linea deja los tests en verde","grado":"Minor","id":"H2","origen":["A"],"reclasificado_desde":null,"tareas":["T-24"]}],"id":"R2:T-21,T-22,T-23,T-24,T-25","intento":2,"lentes":{"A":"hallazgos","B":"hallazgos","C":"sin-hallazgos","D":"no-aplica"},"registro":"revision","resultado":{"T-21":"limpia","T-22":"limpia","T-23":"limpia","T-24":"limpia","T-25":"limpia"},"seleccion":{"C":{"marcada":true,"motivo":"ruta HTTP nueva catalog/refresh y nombres de archivo en la respuesta"},"D":{"marcada":false,"motivo":"la lente D del intento 1 no hallo nada; el recalculo forzado lo midio la lente B"},"rango":"9d8e126..22cc660"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Minor | durante el recalculo forzado tras un fallo la consola vuelve a pintar No se pudo leer el catalogo hasta el siguiente sondeo (B) | T-24 | deuda aceptada: deuda con destino T-28 | skills/plugin-panel/scripts/console_snapshots.py:34; console-context.js:662 (sonda mv/rev/f6-2/snap2.py) |
| 2 | Minor | ningun test HTTP cubre la ruta catalog/refresh: borrar su linea deja los tests en verde (A) | T-24 | deuda aceptada: deuda con destino T-28 | skills/plugin-panel/scripts/control_center.py:122 (sonda mv/rev/f6-2/test_http_refresh.py) |

Selección (`review-lens-select`, `9d8e126..22cc660`): C marcada · D no marcada.
Lentes: A con hallazgos · B con hallazgos · C sin hallazgos · D no aplica. Resultado: 0 Critical, 0 Important, 2 Minor. Por tarea: T-21 limpia, T-22 limpia, T-23 limpia, T-24 limpia, T-25 limpia.
<!-- fin del registro de revisión -->
