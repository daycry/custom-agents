# Plan de pruebas — Plan conjunto: memoria visible y UX de la consola

| | |
|---|---|
| **Estado** | borrador |
| **Plan** | [`improvement-plan.md`](improvement-plan.md) |
| **URL local** | `http://127.0.0.1:<puerto>` (consola de `/plugin-catalog --serve` sobre un workspace de fixture; el token del enlace de arranque no se copia a capturas ni a este fichero) |

> Cubre las dos iniciativas. Los `CA-xx` se distinguen con prefijo: **MV** = [`memoria-visible`](spec.md), **CU** = [`consola-ux`](../2026-12-09-consola-ux/spec.md). Playwright solo local, sobre el workspace de fixture que crea T-08 (con Unicode y cambio de vista durante la lectura). Bloques opcionales no incluidos por defecto: API-xx (smoke con curl de `api/memory` y `api/activity`) y A11Y-xx (axe-core, instalación opt-in); se ofrecen al usuario en la puerta de la Fase 7.

## Automáticos (E2E — los ejecuta `qa` con Playwright)

### E2E-01 — Memoria: frescura y procedencia
- **Objetivo**: la vista Memoria dice de cuándo y de dónde es cada dato (MV CA-01, CA-02, CA-03, CA-04).
- **Precondiciones**: consola levantada sobre el fixture con una entrada en `approved/`, una en `adr/` y un candidato; segunda variante con corpus que supera el presupuesto de lectura.
- **Pasos**:
  1. Abrir Memoria.
  2. Forzar un refresco fallido de la instantánea y esperar al siguiente sondeo.
  3. Abrir Memoria con el corpus grande.
- **Aserciones**:
  - [ ] Se ve la hora de lectura en hora local y su edad; no aparece «último cambio» que la fuente no declare.
  - [ ] Con refresco fallido se conserva la hora original y «no se acredita su vigencia».
  - [ ] Con corpus grande aparece «parcial» con su código y la lista vacía no dice «no hay conocimiento».
  - [ ] Cada fila lleva etiqueta (`aprobada`, `heredada`, `propuesta`) y ruta relativa; ninguna ruta absoluta en el HTML.
- **Capturas esperadas**: Memoria completa, parcial y con refresco fallido.
- **Cubre tareas**: T-08

### E2E-02 — Memoria: del índice al detalle
- **Objetivo**: desde un acierto se llega al detalle curado con su vigente y sus sesiones (MV CA-05, CA-06, CA-07, CA-08).
- **Precondiciones**: fixture con A sustituida por B, una entrada sin curador, y un journal con una sesión que cita el ID exacto y otra que solo comparte palabras.
- **Pasos**:
  1. Pulsar «Leer la entrada» en A.
  2. Pulsar la vigente B.
  3. Abrir una entrada legacy.
- **Aserciones**:
  - [ ] Lo primero que se ve en A es «Sustituida por B (vigente)» con enlace.
  - [ ] Curador y fecha se muestran, o «sin datos» sin inventar valores.
  - [ ] Solo la sesión con ID exacto aparece como «sesión que la cita».
  - [ ] ≤ 2 peticiones y respuesta ≤ 64 KiB; si se recorta, lo dice.
- **Capturas esperadas**: detalle de A y de B.
- **Cubre tareas**: T-09, T-10, T-11

### E2E-03 — Actividad: resultado explícito y leyenda
- **Objetivo**: ninguna operación sin resultado se pinta como completada (CU CA-01, CA-02, CA-03, CA-04, CA-08).
- **Precondiciones**: eventos de fixture iniciado, `ok`, `error` y sin resultado.
- **Pasos**:
  1. Abrir Actividad.
  2. Llegar con Tab a **Leyenda** y pulsar Enter; luego Escape.
- **Aserciones**:
  - [ ] Las cuatro filas dicen «Iniciada», «Completada», «Falló» y «Operación observada · resultado sin comunicar»; la sin resultado lleva símbolo neutro.
  - [ ] `aria-expanded` pasa a `true` al abrir la leyenda y vuelve a `false` con Escape.
  - [ ] Rótulos «Subagentes con señal en el último minuto» y «Sin señal reciente».
- **Capturas esperadas**: línea con los cuatro estados; leyenda abierta.
- **Cubre tareas**: T-03, T-04, T-12

### E2E-04 — Actividad: transiciones con plan y Ver tarea
- **Objetivo**: cada transición dice de qué plan es (CU CA-09, CA-10, CA-11).
- **Precondiciones**: dos iniciativas con `T-03`, transiciones con índice y una antigua solo con hash; segunda variante con hash sin coincidencia y con `task-transitions.json` ilegible.
- **Pasos**:
  1. Abrir Actividad y pulsar **Ver tarea** en cada fila.
  2. Repetir con el hash sin coincidencia y con el fichero ilegible.
- **Aserciones**:
  - [ ] Cada fila muestra «{iniciativa} · T-03 · {título}» y Ver tarea abre la tarea de su plan.
  - [ ] Con hash sin coincidencia: «Plan sin identificar» y sin Ver tarea.
  - [ ] Con fichero ilegible: aviso «No se pudieron leer los cambios de estado de tareas»; con fichero ausente, sin bloque ni aviso.
  - [ ] La URL no contiene datos de la tarea.
- **Capturas esperadas**: filas resueltas, sin identificar y aviso.
- **Cubre tareas**: T-13, T-14, T-15

### E2E-05 — Sesiones: títulos, recuento, vacío por filtro y densidad
- **Objetivo**: Sesiones se entiende y prioriza lo propio (CU CA-05, CA-06, CA-07, CA-25).
- **Precondiciones**: cobertura parcial con 3 sesiones; dos conversaciones propias y 30 externas.
- **Pasos**:
  1. Comparar Inicio y Sesiones.
  2. Filtrar por un texto que no casa; pulsar **Quitar filtro**.
  3. Recorrer el orden del tabulador.
- **Aserciones**:
  - [ ] Mismo recuento con el mismo prefijo de mínimo en Inicio y en Sesiones.
  - [ ] Títulos «Conversaciones que puedes continuar aquí» y «Encontradas en otras aplicaciones · solo consulta».
  - [ ] «No hay conversaciones con ese título», sin invitar a abrir sesión; Quitar filtro devuelve las dos y el foco al buscador.
  - [ ] El primer bloque del DOM y del tabulador es el propio; los ID externos están plegados en «Datos técnicos».
- **Capturas esperadas**: vacío por filtro y lista con 30 externas.
- **Cubre tareas**: T-18, T-19

### E2E-06 — Integraciones: estados separados
- **Objetivo**: vacío, desactivado e ilegible se distinguen (CU CA-12, CA-13, CA-14).
- **Precondiciones**: tres workspaces de fixture (sin servicios; todos `enabled: false`; `integrations.json` inválido) y uno con un binding `task.read`.
- **Pasos**:
  1. Abrir Integraciones en cada workspace.
  2. Abrir «¿Qué se ha comprobado?» y **Preparar configuración en una conversación**.
- **Aserciones**:
  - [ ] Se ven «Sin servicios declarados», «Servicios desactivados» y «Configuración ilegible · revisa .claude/integrations.json» con **Reintentar lectura**; sin invitación a conectar en el ilegible.
  - [ ] La tarjeta dice «Declarado en el proyecto · conexión sin comprobar» y «Permite solicitar lectura de tareas»; no contiene «puerto común» ni «core».
  - [ ] La ayuda nombra el archivo leído (ruta relativa) y dice que no se probó la conexión; el borrador no se envía.
  - [ ] Ninguna ruta absoluta en HTML ni JSON.
- **Capturas esperadas**: los tres estados y la ayuda.
- **Cubre tareas**: T-21, T-22

### E2E-07 — Capacidades: grupos, filtros y conflictos
- **Objetivo**: el catálogo se entiende sin el vocabulario interno (CU CA-15, CA-16, CA-17, CA-18).
- **Precondiciones**: inventario con agentes, skills, comandos, MCP, herramientas y hooks, un conflicto de nombre bundle/proyecto y un caso `unavailable`.
- **Pasos**:
  1. Abrir Capacidades; combinar filtros de ámbito, entorno, tipo y buscador.
  2. Buscar algo inexistente; luego simular catálogo `unavailable`.
- **Aserciones**:
  - [ ] Título «Qué puedes usar en este proyecto» y tres grupos con sus títulos exactos; la etiqueta de tipo no usa el estilo de conexión.
  - [ ] Solo quedan las piezas que cumplen los filtros combinados; sin coincidencias, «Ninguna coincidencia · Quitar filtros» restablece todo.
  - [ ] El conflicto muestra las dos procedencias (ámbito, entorno, fuente relativa).
  - [ ] Catálogo `unavailable`: «No se pudo leer el catálogo» + **Volver a consultar**, distinto del vacío por filtro.
- **Capturas esperadas**: tres grupos, conflicto y vacío frente a ilegible.
- **Cubre tareas**: T-23, T-24

### E2E-08 — «Cómo empezar» y pie
- **Objetivo**: orientación por objetivo y pie honesto (CU CA-24, CA-26).
- **Precondiciones**: consola con cartera y ayuda disponible.
- **Pasos**:
  1. Abrir «Cómo empezar» con teclado, elegir un objetivo, pulsar **Ir a la sección**; repetir con Escape.
  2. Pasar de Planes a Actividad, Integraciones y Capacidades mirando el pie.
- **Aserciones**:
  - [ ] Cinco objetivos con ejemplo e Ir a la sección, que navega y cierra; Escape cierra sin navegar y el foco vuelve al botón de ayuda.
  - [ ] En Inicio y Planes el pie dice «Cartera leída a las {hora}»; en las otras vistas no muestra hora de cartera.
  - [ ] Nada de lo anterior pone datos en la URL.
- **Capturas esperadas**: diálogo y pie en dos vistas.
- **Cubre tareas**: T-07, T-25

### E2E-09 — Foco y teclado
- **Objetivo**: el foco es predecible a través del sondeo (CU CA-19, CA-20, CA-21).
- **Precondiciones**: lista de conversaciones con una elegida; una ejecución con detalle y un caso de error con Reintentar.
- **Pasos**:
  1. Poner el foco en la tercera conversación y esperar un sondeo que renueve la lista sin cambiar IDs.
  2. Abrir **Ver ejecución**, cerrar con Escape; repetir cerrando tras un error con Reintentar.
- **Aserciones**:
  - [ ] La elegida lleva `aria-current="true"` y su nombre accesible incluye título, entorno, estado y antigüedad.
  - [ ] El foco sigue en la misma conversación y la página no se desplaza.
  - [ ] Al abrir el detalle el foco va a su encabezado; al cerrarlo (normal o tras error) vuelve al botón que lo abrió.
- **Capturas esperadas**: foco visible en cada paso.
- **Cubre tareas**: T-06, T-20, T-29

## Manuales (M — los realiza una persona)

### M-01 — Lector de pantalla: NVDA + Edge
- **Qué revisar**: Sesiones, Actividad, Integraciones, Capacidades y «Cómo empezar» recorridos con NVDA en Edge sobre Windows (CU CA-31, P-04).
- **Por qué no se automatiza**: la salida de un lector de pantalla real exige juicio humano; los tests de DOM cubren el resto.
- **Criterio de aceptación**:
  - [ ] Cada vista se anuncia con su título y los estados (elegida, resultado, parcial) se entienden sin ver la pantalla.
  - [ ] Resultado por vista anotado en `testing/` con fecha y versiones, o declarado «no ejecutado».
- **Cubre tareas**: T-30

### M-02 — Contraste y maquetación a 1.000 px, 760 px y zoom 200 %
- **Qué revisar**: juicio visual en tema claro y oscuro de los pares `--muted`/`--subtle` y de las 63 reglas subidas a 11 px (CU CA-22, CA-31).
- **Por qué no se automatiza**: el test calcula la luminancia, pero solapes y densidad son juicio visual.
- **Criterio de aceptación**:
  - [ ] Sin solapes ni pérdida de controles a 1.000 px, 760 px y zoom 200 % en ambos temas, Memoria incluida.
  - [ ] `--subtle` se distingue de `--muted`.
- **Cubre tareas**: T-05, T-29

## Criterios sin UI (verificación automática por pytest, sin E2E)

Cada `[GWT]` no cubierto por un E2E tiene su comando en la `Verificación` de la tarea indicada.

| Criterio | Verificación en | Tarea |
|---|---|---|
| MV CA-09, MV CA-10 | `tests/test_console_measure.py`, publicación en `docs/observability.md` | T-01, T-02, T-27 |
| MV CA-11 | `tests/test_knowledge_find.py` | T-33 |
| MV CA-12 | `agent-kits/shared/test_task_brief.py` | T-34 |
| MV CA-13, MV CA-14 | `tests/test_file_context.py` | T-38 |
| MV CA-15 | `scripts/bench-hooks.py` y `tests/test_bench_hooks.py` | T-40 |
| MV CA-16 | `tests/test_hooks_shell.py`, `tests/test_export_interop.py` | T-39 |
| MV CA-17 | `tests/test_session_context.py` | T-35 |
| CU CA-23 | `tests/test_console_sessions.py`, `tests/test_console_errors_and_live_region.py` | T-16 |
| CU CA-27 | `tests/test_console_service.py -k espera` | T-17 |
| CU CA-22 | `tests/test_console_contrast_and_text_size.py` | T-05 |
| CU CA-28 | lectura de `docs/guides/console.md` y su espejo | T-26 |
| CU CA-29, CA-30, CA-31, CA-32 | seguridad, barrido y CHANGELOG | T-31, T-48 |
| MV CA-18, CA-19, CA-20, CA-21, CA-22 | docs, barridos, `tests/test_hooks_shell.py`, `/setup` y `/doctor` | T-41, T-46, T-47, T-48 |

## Cobertura (tarea → escenarios)

| Tarea | Cubierta por |
|-------|--------------|
| T-03, T-04, T-12 | E2E-03 |
| T-05 | M-02 |
| T-06 | E2E-09 |
| T-07 | E2E-08 |
| T-08 | E2E-01 |
| T-09, T-10, T-11 | E2E-02 |
| T-13, T-14, T-15 | E2E-04 |
| T-18, T-19 | E2E-05 |
| T-20 | E2E-09 |
| T-21, T-22 | E2E-06 |
| T-23, T-24 | E2E-07 |
| T-25 | E2E-08 |
| T-28 | E2E-01..E2E-09 |
| T-29 | E2E-09, M-02 |
| T-30 | M-01 |
