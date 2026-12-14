---
spec: consola-ux
descripcion: La consola local (/plugin-catalog --serve) dice qué significa cada dato y qué hacer después — resultado explícito en Actividad, textos llanos en Sesiones, plan y tarea en las transiciones, estados separados en Integraciones, Capacidades agrupadas, accesibilidad, errores accionables, «Cómo empezar» por objetivo y una guía de uso bilingüe. Hermana de memoria-visible, que se queda con la vista Memoria.
estado: aprobada          # borrador | aprobada | implementada | obsoleta
creado: 2026-12-09
actualizado: 2026-12-09
evaluacion: docs/roadmap/2026-12-09-consola-ux/evaluation.md
design: n/a
plan: ../2026-12-09-memoria-visible/improvement-plan.md   # plan conjunto; el ledger es ../2026-12-09-memoria-visible/tasks.md
relacionada: docs/roadmap/2026-12-09-memoria-visible/   # E1, E2 y E5 (vista Memoria y bloque de arranque); no se duplican aquí
generacion:
  inicio: 2026-12-09T16:49:03Z
  fin: 2026-12-09T16:56:44Z
  fuente: medido
  fuente_id: src-d2ceb5c719af848b4c213bb2d521d0f003976923acb613d7512912ccbeb6a09e
  ventana_id: win-d9f540264a624a8f8e5a85e242f4ee35
  revision_medicion: 1
  medicion_persistida: true
  tokens_reales: { entrada: 22, salida: 25845, cache_creacion: 51845, cache_lectura: 1023895 }
  eur: 0.90
  horas_ia: 0.11
  duracion: 7m
  ratio_usado: 716989.5
---

# Consola UX: que cada vista diga qué significa y qué hacer después

> **Evaluación:** [`evaluation.md`](evaluation.md) (`en-revision`; go condicionado; 44,7 h IA con margen, ≈ 866 € de ciclo agéntico; sin solapes con `memoria-visible`)
> **Plan de implementación:** [`improvement-plan.md`](../2026-12-09-memoria-visible/improvement-plan.md) y su ledger [`tasks.md`](../2026-12-09-memoria-visible/tasks.md), **conjuntos** con [`memoria-visible`](../2026-12-09-memoria-visible/spec.md) (ver «Dependencias con memoria-visible»).
> **Iniciativa hermana:** [`memoria-visible`](../2026-12-09-memoria-visible/spec.md) recoge todo lo de la vista **Memoria** (E1 frescura y procedencia, E2 detalle curado) y la procedencia del bloque de arranque (E5). Esta spec recoge **el resto** de la consola. Ninguna mejora de aquí toca la función `memory()` de la consola ni `knowledge-view.py`.

> **Terminología:**
> - **Consola**: el servidor local de `/plugin-catalog --serve` (`skills/plugin-panel/scripts/control_center.py` + `console_service.py`) y su cliente (`skills/plugin-panel/assets/control-center.html`, `control-center.js`, `console-*.js`, `control-center.css`). No es el **panel servido** de `build_panel.py --serve` (`page-*.js`), que queda fuera.
> - **Operación**: una acción concreta observada, por ejemplo una llamada a una herramienta. **Resultado**: lo que el entorno comunicó de esa operación (`ok`, `error` o nada).
> - **Transición**: el cambio de estado de una tarea `T-XX` que registra `ledger-write.py` en `.ledger-write/task-transitions.json`.
> - **Cobertura parcial**: un recuento de sesiones al que le falta al menos un proveedor; es un mínimo, no un total.
> - **S / M**: tamaño de cada mejora. **S** = solo texto o presentación en el cliente, sin cambiar datos ni estados. **M** = cambia datos del servidor, códigos de error, estados o la lógica de una vista.
> - Los nombres de fichero `console-*.js`, `control-center.*` sin directorio están en `skills/plugin-panel/assets/`; los `console_*.py` y `panel_data.py`, en `skills/plugin-panel/scripts/`; `agent-activity-store.py` e `integration-route.py`, en `agent-kits/shared/`.

## Contexto y objetivo

**Petición (usuario, 2026-12-09):** la consola tiene partes que no se entienden. No queda claro qué hacen, cómo lo hacen ni cómo usar cierta información, y en muchos sitios no es amigable. El usuario aprobó el reparto: Memoria (E1, E2, E5) va en `memoria-visible`; el resto, aquí, con plan conjunto.

**Entrada.** Análisis de usabilidad de la consola hecho con Codex (2026-12-09, árbol en `946063c`): guía por sección, §6 «Problemas de usabilidad» y §7 «Mejoras propuestas». Fuera del repo; se conserva en el scratch de la sesión que lo generó. Las citas de esta spec se han comprobado contra el árbol actual (`c7f0c6c`).

**Problema (hechos del código).**

1. **Actividad pone un ✓ a operaciones cuyo resultado nadie comunicó.** La línea de actividad pinta `check` para todo lo que no sea `failed` ni `started` (`console-context.js:88`). Los eventos recientes de hooks llegan sin estado: la proyección `recientes` copia herramienta, rol, tarea y hora, pero **no** `resultado` (`panel_data.py:1086-1089`), aunque el almacén sí lo guarda (`agent-activity-store.py:254,280`: `resultado` ∈ `None|ok|error`). Además el texto de la fila no dice el resultado y el icono es decorativo. Una persona puede dar por buena una operación que falló o de la que no se sabe nada. Es el único hallazgo de impacto **alto** fuera de Memoria.
2. **Sesiones cambia el significado del número.** Inicio usa `sessionCountLabel`, que antepone «≥» si la cobertura es parcial (`console-dom.js:58-62`). La vista Sesiones pinta `observedSessionCount` sin ese matiz (`console-sessions.js:224`). Con un filtro sin aciertos, la lista dice «Un hilo para cada objetivo.» e invita a abrir otra sesión (`console-sessions.js:66`), aunque haya conversaciones.
3. **Una transición `T-01` no dice de qué plan es.** El registro guarda `plan` como el hash SHA-256 (16 hex) del nombre de la iniciativa (`agent-activity-store.py:607-608`); la fila solo muestra tarea, estados, rol, entorno y fuente (`console-context.js:177-178`), sin enlace. Si la lectura falla, `task_transitions` devuelve `[]` (`agent-activity-store.py:590-597`) y el bloque desaparece igual que sin eventos (`console-context.js:169-170`).
4. **Integraciones mezcla vacío, desactivado e ilegible.** La vista agrupa `declared|absent|no_match|disabled` sin aviso y el resto bajo un aviso genérico (`console-context.js:316-318`). Con la rejilla vacía siempre aparece «Elige las herramientas que os ayudan.» (`console-context.js:346`), también si la configuración es ilegible. El botón dice «Preparar integración» y el borrador habla del «puerto común» (`console-context.js:331`).
5. **Capacidades exige el vocabulario interno.** Las tarjetas mezclan agentes, skills, comandos, MCP, herramientas y hooks en una sola rejilla, con la etiqueta de tipo pintada con el estilo de «Sin conexión» (`console-context.js:356-366`). Ante un conflicto, el aviso es genérico (`console-context.js:385`) aunque el inventario trae `runtime`, `kind`, `name` e `ids` de cada conflicto (`agent-kits/shared/project-pieces.py:730`). «Sin piezas con ese filtro.» sale también con el inventario vacío (`console-context.js:370`).
6. **Accesibilidad con huecos puntuales.** La sesión elegida se marca solo con la clase `selected` y su nombre accesible omite estado y antigüedad (`console-sessions.js:69-70`). Abrir «Ver ejecución» desplaza sin mover el foco (`console-context.js:118`); el cierre normal devuelve el foco (`console-context.js:131`) y el cierre tras error no. El texto secundario (`--muted`, `--subtle`) sobre `--surface` da ≈ 4,21:1 en oscuro y ≈ 4,41:1 en claro según el análisis (`control-center.css:2-3`), y hay horas y ayudas de 8-9 px.
7. **Errores sin salida.** `turn_budget` (`console_sessions.py:265`) no tiene mensaje y cae en el genérico (`control-center.js:55`). El mismo `session_budget` cubre «8 conexiones» y «128 sesiones registradas» (`console_sessions.py:122`), y su consejo «Desconecta las que no necesites» (`control-center.js:30`) solo resuelve el primero.
8. **Fricción de aprendizaje y densidad.** «Cómo empezar» es un recorrido fijo para abrir un chat (`control-center.html:80`), sin ayuda para quien viene a consultar. El inventario externo va antes que las conversaciones propias (`control-center.html:59-60`). El pie «Última observación» se alimenta desde la cartera (`control-center.js:94`, `console-plans.js:10`) y puede verse en vistas que no la leen. La espera progresiva del descubrimiento compara la respuesta serializada entera (`console_service.py:249-253`), y el análisis deduce que, si un proveedor renueva su hora de observación, la espera vuelve siempre a 15 s (deducción estática, sin medir).

**Evidencia.** Los puntos 1-8 son hechos del código. Que estos cambios reduzcan errores de interpretación es un **supuesto**: se validaría con el recorrido de aceptación y la guía (CA-25, CA-26) y, si el usuario quiere, con una prueba con una persona que no conozca la consola (P-09).

**Objetivo.** Que cada vista de la consola (salvo Memoria, que cubre la hermana) diga **qué significa cada dato, de dónde sale y qué hacer después**, con texto llano, sin dar por buena una operación sin resultado, y que una guía de uso lo explique. Sin servicios nuevos, sin sondear servicios externos y sin relajar la seguridad de la consola.

**Actores.**

| Actor | Qué hace con esto |
|---|---|
| Persona que opera la consola | Continúa conversaciones, comprueba operaciones y tareas, revisa integraciones y capacidades |
| Persona nueva en la consola | Usa «Cómo empezar» por objetivo y la guía de uso |
| Mantenedor del plugin | Mantiene la guía y los tests de DOM; decide los umbrales de accesibilidad |
| `qa` | Ejecuta el recorrido de accesibilidad y los E2E locales |

## Decisiones de diseño

Mejoras de esta spec (U = UX). Prioridad del análisis: P0 corrige una lectura que lleva a una decisión equivocada; P1 facilita tareas habituales; P2 simplifica el aprendizaje.

| # | Mejora | Prio · tamaño | Decisión |
|---|---|---|---|
| U1a | Actividad: etiqueta de resultado en cada fila («Iniciada», «Completada», «Falló», «Operación observada · resultado sin comunicar»), símbolo neutro para lo desconocido y leyenda junto al título, accesible por teclado | P0 · **S** | **Entra** |
| U1b | Proyectar `resultado` en `recientes` para que los hooks que sí lo comunican no queden como «sin comunicar» | P0 · **M** | **Entra, propuesta** (P-01): el dato ya existe en el almacén; sin él, casi todas las filas de hooks dirían «sin comunicar» |
| U2 | Sesiones: títulos llanos, «Al menos {n}» con cobertura parcial igual que Inicio, «No hay conversaciones con ese título» + **Quitar filtro** | P1 · **S** | **Entra** |
| U3a | Actividad: rótulos «Subagentes con señal en el último minuto» y «Sin señal reciente»; tokens y coste ausentes en una sola nota | P1 · **S** | **Entra** |
| U3b | Actividad: «{iniciativa} · T-03 · {título}» con **Ver tarea**; «Plan sin identificar» si no se resuelve; fallo de lectura distinto de «sin transiciones» | P1 · **M** | **Entra** |
| U4 | Integraciones: título «Entornos y servicios configurados», estados separados («Sin servicios declarados», «Servicios desactivados», «Configuración ilegible · revisa {ruta relativa}»), operación en texto llano, **Reintentar lectura**, botón **Preparar configuración en una conversación**, ayuda «¿Qué se ha comprobado?» | P1 · **M** | **Entra** |
| U5 | Capacidades: título «Qué puedes usar en este proyecto», tres grupos, filtros de ámbito y entorno, conflictos con las dos piezas, vacío distinto de ilegible, botón **Preparar mensaje para usar este procedimiento** | P1 · **M** | **Entra** |
| U6 | Accesibilidad: estado anunciado de la conversación elegida, foco conservado por ID al refrescar, foco al encabezado del detalle y vuelta al disparador (también tras error), contraste y tamaño del texto secundario en ambos temas | P1 · **M** | **Entra** |
| U7a | Mensaje para `turn_budget` | P1 · **S** | **Entra** |
| U7b | Separar `session_budget` en dos códigos: conexiones ocupadas y registro lleno | P1 · **M** | **Entra, propuesta** (P-06) |
| U8 | «Cómo empezar» con cinco objetivos seleccionables, un ejemplo y **Ir a la sección** | P2 · **S** | **Entra** |
| U9 | Densidad: conversaciones propias primero; ID externos plegados en «Datos técnicos» | P2 · **M** | **Entra** (cambia el orden del DOM y el foco) |
| U10 | Pie: «Cartera leída a las…» solo en las vistas que leen cartera; en las demás, la hora de su propia fuente o nada | P2 · **S** | **Entra**. La hora de Memoria es de E1 (hermana) |
| U11 | Espera progresiva del descubrimiento: comparar el contenido sin las horas de observación | P2 · **M** | **Entra**, con medición antes y después |
| U12 | Guía de uso de la consola y glosario, ES + espejo EN | — · docs | **Entra** |

Descartes y límites:

| Candidato | Decisión | Motivo |
|---|---|---|
| Mejoras de Memoria del análisis (§7 filas E1, E2, procedencia de arranque) | **Fuera** | Ya están en `memoria-visible` (CA-01..CA-08, CA-17). No se duplican |
| Visor «qué recibió mi agente al arrancar» en Sesiones | **Fuera** | El análisis lo marca como UX nueva aparte de E5; sin petición del usuario |
| Sondeo de salud de servicios externos en Integraciones | **Fuera** | La consola no hace red hacia servicios (`console_service.py:285`, `execution: not_run`). Una tarjeta sigue sin acreditar conexión |
| Cambiar el esquema de `task-transitions.json` para guardar el nombre de la iniciativa | **Fuera, salvo P-05** | El hash se puede resolver en el servidor contra las carpetas de `docs/roadmap/` que la consola ya lee |
| Panel servido (`build_panel.py --serve`, `page-*.js`) | **Fuera** | Es otra interfaz; el análisis no lo cubre |
| SSE o cambiar el sondeo de 2 s | **Fuera** | Depende de la medición E3a de la hermana |

Otras decisiones:

| Decisión | Elección | Motivo |
|---|---|---|
| Resolución del plan de una transición | **En el servidor**: SHA-256[:16] del nombre de cada carpeta de `docs/roadmap/` del workspace; coincidencia única → slug y título de la tarea desde su `tasks.md`; cero o varias → «Plan sin identificar» | Reutiliza la lectura de planes; nunca adivina |
| **Ver tarea** | Abre el diálogo de tarea existente (`plans/<id>/tasks/<T-XX>`) por navegación interna, sin URL nueva con datos | No añade rutas ni tokens |
| Leyenda de Actividad | Botón nativo con `aria-expanded` que muestra la leyenda en texto | Funciona con teclado y lector |
| Contraste mínimo del texto secundario | **4,5:1** (WCAG 2.2 AA, texto normal) sobre `--surface`, `--raised` y `--bg` en ambos temas — propuesta (P-02) | El análisis mide 4,21 y 4,41 |
| Tamaño mínimo de horas y ayudas | **≥ 11 px** — propuesta (P-02) | Hoy hay 8-9 px |
| Ubicación de la guía | **`docs/guides/console.md`** + espejo **`docs/en/guides/console.md`** — propuesta (P-03) | `docs/guides/` ya tiene espejo EN completo; enlazada desde `docs/guides/dashboard.md`, `docs/PLUGIN-PANEL.md` y sus espejos |

## Configuración / parámetros

| Parámetro | Clave / mecanismo | Actual | Valor objetivo |
|---|---|---|---|
| Transiciones visibles | `console-context.js` (`slice(-20)`) | 20 | **20 (sin cambio)** |
| Filas de la línea de actividad | `console-context.js` (`slice(0,50)`) | 50 | **50 (sin cambio)** |
| Espera del descubrimiento externo | `NATIVE_MIN_AGE` / `NATIVE_MAX_AGE` (`console_service.py:226`) | 15 → 120 s | **15 → 120 s (sin cambio)**; cambia solo qué se compara (U11) |
| Topes de sesiones | `console_sessions.py:122,265` | 8 conexiones, 128 sesiones, 256 envíos | **Sin cambio**; solo cambian los códigos y textos (U7) |
| Contraste del texto secundario | variables `--muted`, `--subtle` (`control-center.css:2-3`) | ≈ 4,21 / 4,41:1 | **≥ 4,5:1** — propuesta (P-02) |
| Tamaño mínimo de texto auxiliar | CSS de sesiones | 8-9 px | **≥ 11 px** — propuesta (P-02) |

## Arquitectura y componentes

| Pieza | Nuevo / reutilizado | Cambio | Mejoras |
|---|---|---|---|
| `console-context.js` | Ampliado | `timeline()` con etiqueta y símbolo por resultado y leyenda; `renderTransitions()` con plan, título y **Ver tarea**; rótulos de cifras; foco en el detalle de ejecución; `integrations()` por estados; `renderCatalog()` con grupos, filtros y conflictos | U1a, U3, U4, U5, U6 |
| `console-sessions.js` | Ampliado | Títulos, recuento con `sessionCountLabel`, vacío por filtro con **Quitar filtro**, `aria-current`/nombre accesible con estado y antigüedad, foco por ID al refrescar, orden propias → externas, ID plegados | U2, U6, U9 |
| `console-dom.js` | Reutilizado + ampliado | `sessionCountLabel` pasa a ser la única fuente del recuento; ayudante de foco por ID si hace falta | U2, U6 |
| `control-center.js` | Ampliado | Mensajes de `turn_budget` y de los dos códigos nuevos; `app.observed` con fuente («Cartera leída a las…»); «Cómo empezar» por objetivo | U7, U8, U10 |
| `control-center.html` | Ampliado | Diálogo de ayuda con cinco objetivos; orden de bloques de Sesiones; leyenda | U8, U9 |
| `control-center.css` | Ampliado | Variables de contraste en ambos temas, tamaños mínimos, estilo propio de etiqueta de tipo (no el de «Sin conexión»), grupos de Capacidades | U5, U6, U9 |
| `panel_data.py` | Ampliado | `recientes` añade `resultado` | U1b |
| `console_service.py` | Ampliado | Resolución del plan de las transiciones y estado de su lectura; estado de Integraciones con ruta relativa; comparación del descubrimiento sin horas | U3b, U4, U11 |
| `agent-activity-store.py` | Ampliado (mínimo) | `task_transitions` distingue «sin eventos» de «lectura fallida» (hoy ambos `[]`) | U3b |
| `console_sessions.py` | Ampliado | Dos códigos en lugar de `session_budget` en la creación | U7b |
| `docs/guides/console.md` + `docs/en/guides/console.md` | **Nuevo** | Guía de uso por sección y glosario | U12 |
| `docs/guides/dashboard.md`, `docs/PLUGIN-PANEL.md`, `skills/plugin-panel/references/control-center.md` + espejos EN | Actualizados | Enlace a la guía; textos que cambien | U12 |
| `CHANGELOG.md` + `CHANGELOG.es.md` | Actualizados | Una entrada por mejora entregada | todas |

**Multi-runtime.** La consola ya es neutral respecto al runtime: lee Claude Code, Codex y OpenCode 2 por sus adaptadores (`console_codex.py`, `console_claude.py`, `console_opencode.py`). Ninguna mejora añade ramas por runtime. Si cambia `skills/plugin-panel/SKILL.md` o un comando, se regenera `interop/` (`scripts/export-interop.py --check` en verde). La guía describe los tres entornos.

## Flujo (paso a paso)

**Comprobar una operación (U1).**
1. La persona abre Actividad. Cada fila de la línea dice su resultado en texto y con un símbolo distinto por resultado.
2. Si no sabe qué significa un símbolo, pulsa **Leyenda** (o la abre con Enter) y lee los cuatro estados.
3. Para una fila «resultado sin comunicar», abre **Ver ejecución**; el foco va al encabezado del detalle. Al cerrarlo, vuelve al botón que lo abrió.

**Saber si se entregó una tarea (U3b).**
1. En «Cambios de estado de tareas», la fila dice «{iniciativa} · T-03 · {título}».
2. **Ver tarea** abre el diálogo de esa tarea en su plan. El estado y las evidencias se leen allí.
3. Si el plan no se resuelve, la fila dice «Plan sin identificar» y no ofrece **Ver tarea**.

**Empezar sin conocer la consola (U8, U12).**
1. «Cómo empezar» ofrece cinco objetivos. La persona elige uno y ve un ejemplo.
2. **Ir a la sección** abre la vista y cierra el diálogo. Escape lo cierra sin navegar.
3. La guía `docs/guides/console.md` amplía cada sección con sus usos concretos.

## Alcance

- **Dentro (esta iteración):**
  - **P0** — U1a (S) y U1b (M, si P-01 se confirma): resultado explícito en la línea de Actividad, con leyenda accesible.
  - **P1** — U2 (S) Sesiones; U3a (S) y U3b (M) Actividad; U4 (M) Integraciones; U5 (M) Capacidades; U6 (M) accesibilidad; U7a (S) y U7b (M) errores de sesiones.
  - **P2** — U8 (S) «Cómo empezar»; U9 (M) densidad; U10 (S) hora del pie; U11 (M) espera progresiva.
  - **Docs** — U12: guía de uso de la consola con glosario, ES + espejo EN, enlazada desde las guías existentes.
- **Fuera (siguientes specs o descartado):**
  - Vista Memoria (E1, E2) y procedencia del arranque (E5): `memoria-visible`.
  - Medición de la consola (E3a) y SSE (E3b): `memoria-visible`.
  - Panel servido (`build_panel.py --serve`, `page-*.js`).
  - Visor de «qué recibió mi agente» en Sesiones.
  - Sondeo de salud de servicios externos; nuevas integraciones o capacidades.
  - Cambios en la seguridad de la consola, en sus topes o en el intervalo de sondeo del cliente.
  - Cambiar el esquema de `task-transitions.json` (salvo que P-05 lo decida).

## Manejo de errores

| Caso | Comportamiento |
|---|---|
| Evento sin `resultado` | «Operación observada · resultado sin comunicar» y símbolo neutro; nunca la marca de completada |
| `resultado: error` | «Falló» y aspa |
| Lectura de transiciones fallida | Aviso «No se pudieron leer los cambios de estado de tareas»; el bloque no desaparece en silencio |
| Hash de plan sin coincidencia o con varias | «Plan sin identificar», sin **Ver tarea** |
| `tasks.md` del plan ilegible al pulsar **Ver tarea** | Mensaje existente `plan_source_unavailable` (`control-center.js:26`) |
| Configuración de integraciones inválida o ilegible | «Configuración ilegible · revisa {ruta relativa}» + **Reintentar lectura**; nunca la invitación a «conectar» |
| Catálogo `unavailable` | «No se pudo leer el catálogo» + **Volver a consultar**; distinto de «Ninguna coincidencia · Quitar filtros» |
| `turn_budget` | «Esta conversación ha alcanzado su límite de envíos. Abre otra sesión para el siguiente objetivo.» |
| Conexiones ocupadas (8) | «Hay ocho conexiones ocupadas. Cierra una conexión propia disponible.» |
| Registro de sesiones lleno (128) | «Este proyecto ha alcanzado el límite de sesiones registradas. Consulta al operador.» |
| `delivery_uncertain` | Se conserva «Comprueba la sesión antes de repetir» |
| Cierre del detalle de ejecución tras error | El foco vuelve al botón **Ver ejecución** que lo abrió, o al encabezado de la sección si ya no existe |

## Criterios de aceptación

**P0 — U1 Resultado en Actividad**

- [ ] [GWT] CA-01 — Dado un evento reciente de hook sin `resultado`, Cuando se pinta la línea de actividad, Entonces la fila muestra el texto «Operación observada · resultado sin comunicar» y un símbolo neutro. **No debe** mostrar el símbolo de completada. (S)
- [ ] [GWT] CA-02 — Dados cuatro eventos (iniciado, `ok`, `error`, sin resultado), Cuando se pinta la línea, Entonces cada fila lleva respectivamente «Iniciada», «Completada», «Falló» y «Operación observada · resultado sin comunicar», y el nombre accesible de la fila incluye ese texto (el icono sigue `aria-hidden`). (S)
- [ ] [GWT] CA-03 — Dada la vista Actividad, Cuando la persona llega con Tab al botón **Leyenda** y pulsa Enter, Entonces se despliega la leyenda de los cuatro estados en texto, `aria-expanded` pasa a `true` y Escape o un segundo Enter la pliega. (S)
- [ ] [GWT] CA-04 — Dado un evento del almacén con `resultado: ok` y otro con `resultado: error`, Cuando el servidor proyecta `recientes`, Entonces cada entrada lleva su `resultado` y la vista pinta «Completada» y «Falló». Un evento con `resultado: null` sigue como «sin comunicar». (M, condicionado a P-01)

**P1 — U2 Sesiones**

- [ ] [GWT] CA-05 — Dada una cobertura parcial con 3 sesiones observadas, Cuando la persona ve Inicio y luego Sesiones, Entonces ambas muestran el mismo recuento con el mismo prefijo de mínimo («≥ 3» o «Al menos 3 sesiones observadas»). Un test afirma que la navegación de Sesiones usa `sessionCountLabel`. (S)
- [ ] [GWT] CA-06 — Dada la vista Sesiones, Cuando se carga, Entonces los títulos son «Conversaciones que puedes continuar aquí» y «Encontradas en otras aplicaciones · solo consulta». (S)
- [ ] [GWT] CA-07 — Dadas dos conversaciones y un filtro que no casa con ninguna, Cuando se filtra, Entonces aparece «No hay conversaciones con ese título» y el botón **Quitar filtro**; al pulsarlo el campo queda vacío, vuelven las dos conversaciones y el foco va al campo de búsqueda. **No debe** invitar a abrir una sesión nueva mientras existan conversaciones. (S)

**P1 — U3 Actividad**

- [ ] [GWT] CA-08 — Dada la vista Actividad, Cuando se pinta el resumen, Entonces los rótulos de los subagentes dicen «Subagentes con señal en el último minuto» y «Sin señal reciente», y tokens y coste ausentes aparecen en una sola nota por ficha. Una cifra no medible sigue mostrando «—» con su explicación. (S)
- [ ] [GWT] CA-09 — Dadas dos transiciones `T-03` de dos iniciativas distintas del workspace, Cuando se pinta «Cambios de estado de tareas», Entonces cada fila muestra «{iniciativa} · T-03 · {título}» y **Ver tarea** abre el diálogo de la tarea de **su** plan. (M)
- [ ] [GWT] CA-10 — Dada una transición cuyo hash de plan no casa con ninguna carpeta de `docs/roadmap/` (o casa con varias), Cuando se pinta, Entonces la fila dice «Plan sin identificar» y no ofrece **Ver tarea**. **No debe** elegir una iniciativa por aproximación. (M)
- [ ] [GWT] CA-11 — Dado un `task-transitions.json` ilegible, Cuando se abre Actividad, Entonces aparece el aviso «No se pudieron leer los cambios de estado de tareas»; con el fichero ausente o vacío, el bloque no se muestra y no hay aviso. (M)

**P1 — U4 Integraciones**

- [ ] [GWT] CA-12 — Dados tres workspaces de fixture (sin `integrations.json` ni servicios; con todos los servicios `enabled: false`; con un `integrations.json` inválido), Cuando se abre Integraciones, Entonces se ven respectivamente «Sin servicios declarados», «Servicios desactivados» y «Configuración ilegible · revisa .claude/integrations.json» con **Reintentar lectura**. **No debe** aparecer la invitación a conectar en el caso ilegible, ni ninguna ruta absoluta en el HTML ni en el JSON. (M)
- [ ] [GWT] CA-13 — Dado un binding con la operación `task.read`, Cuando se pinta su tarjeta, Entonces dice «Declarado en el proyecto · conexión sin comprobar» y «Permite solicitar lectura de tareas»; el título de la sección es «Entornos y servicios configurados» y el botón es **Preparar configuración en una conversación**, que abre un borrador revisable sin enviarlo. **No debe** contener «puerto común» ni «core». (M)
- [ ] [GWT] CA-14 — Dada la ayuda «¿Qué se ha comprobado?», Cuando se abre, Entonces nombra el archivo leído (ruta relativa), si la declaración es válida y el siguiente paso; y dice que no se ha probado la conexión. Abrir Integraciones no genera ninguna petición de red fuera de `127.0.0.1` (test que sustituye `socket`). (M)

**P1 — U5 Capacidades**

- [ ] [GWT] CA-15 — Dado un inventario con agentes, skills, comandos, MCP, herramientas y hooks, Cuando se abre Capacidades, Entonces el título es «Qué puedes usar en este proyecto» y las tarjetas aparecen en tres grupos: «Especialistas», «Procedimientos y comandos» y «Herramientas y automatizaciones». La etiqueta de tipo **no** usa el estilo de estado de conexión. (M)
- [ ] [GWT] CA-16 — Dados filtros de ámbito (Bundle / Proyecto) y de entorno, Cuando se combinan con el buscador, Entonces solo quedan las piezas que cumplen los tres; sin coincidencias aparece «Ninguna coincidencia · Quitar filtros», que restablece todo. (M)
- [ ] [GWT] CA-17 — Dado un conflicto de nombre entre una pieza del bundle y otra del proyecto, Cuando se pinta Capacidades, Entonces junto al nombre aparecen las dos procedencias (ámbito, entorno y fuente relativa) tomadas de `extensions.conflicts`. (M)
- [ ] [GWT] CA-18 — Dado un catálogo `unavailable`, Cuando se abre Capacidades, Entonces aparece «No se pudo leer el catálogo» con **Volver a consultar**, distinto del vacío por filtro. La acción de las skills se llama **Preparar mensaje para usar este procedimiento**. (M)

**P1 — U6 Accesibilidad**

- [ ] [GWT] CA-19 — Dada una lista de conversaciones con una elegida, Cuando un lector de pantalla recorre la lista, Entonces la elegida lleva `aria-current="true"` y cada botón tiene un nombre accesible con título, entorno, estado y antigüedad. (M)
- [ ] [GWT] CA-20 — Dado el foco en la tercera conversación, Cuando un sondeo renueva la lista sin cambiar sus IDs, Entonces el foco sigue en la misma conversación (por ID) y la página no se desplaza. (M)
- [ ] [GWT] CA-21 — Dado **Ver ejecución**, Cuando se abre, Entonces el foco va al encabezado del detalle; Cuando se cierra (normal o tras un error con **Reintentar**), Entonces el foco vuelve al botón que lo abrió. (M)
- [ ] [GWT] CA-22 — Dadas las variables de color de ambos temas, Cuando un test calcula el contraste de `--muted` y `--subtle` sobre `--surface`, `--raised` y `--bg` (luminancia relativa sRGB), Entonces todos los pares dan ≥ 4,5:1 (umbral P-02), y ninguna regla de texto auxiliar de la consola baja de 11 px. (M)

**P1 — U7 Errores de sesiones**

- [ ] [GWT] CA-23 — Dado el servidor con 8 conexiones abiertas, Cuando se pide otra sesión, Entonces responde un código propio de conexiones y la consola muestra «Hay ocho conexiones ocupadas. Cierra una conexión propia disponible.»; con 128 sesiones registradas responde otro código y muestra «Este proyecto ha alcanzado el límite de sesiones registradas. Consulta al operador.». `turn_budget` muestra «Esta conversación ha alcanzado su límite de envíos. Abre otra sesión para el siguiente objetivo.». Los topes no cambian y `tests/test_console_errors_and_live_region.py` sigue verde con los códigos nuevos. (S para el texto; M para separar los códigos, P-06)

**P2 — U8 a U11**

- [ ] [GWT] CA-24 — Dado «Cómo empezar», Cuando se abre con teclado, Entonces ofrece cinco objetivos («Continuar una conversación», «Comprobar una operación», «Buscar una decisión», «Ver servicios configurados», «Encontrar un procedimiento»), cada uno con un ejemplo y **Ir a la sección**, que navega y cierra el diálogo; Escape cierra sin navegar y el foco vuelve al botón de ayuda. (S)
- [ ] [GWT] CA-25 — Dado un proyecto con 30 sesiones externas, Cuando se abre Sesiones, Entonces el primer bloque en el orden del DOM y del tabulador es «Conversaciones que puedes continuar aquí», y los ID externos están plegados bajo «Datos técnicos» (`<details>`). (M)
- [ ] [GWT] CA-26 — Dado que la persona pasa de Planes a Actividad, Integraciones o Capacidades, Cuando mira el pie, Entonces no ve una hora de cartera; en Inicio y Planes el pie dice «Cartera leída a las {hora}». (S)
- [ ] [GWT] CA-27 — Dado un proveedor de fixture que devuelve los mismos hilos con una hora de observación nueva en cada lectura, Cuando se descubre cinco veces seguidas, Entonces la espera sube 15 → 30 → 60 → 120 → 120 s; un cambio real de hilos la devuelve a 15 s. (M)

**Docs y transversales**

- [ ] CA-28 — `docs/guides/console.md` y `docs/en/guides/console.md` existen, cubren las cinco secciones (qué responde, qué mirar primero, tres usos concretos, fuente y frescura) y el glosario. Están enlazados desde `docs/guides/dashboard.md`, `docs/PLUGIN-PANEL.md` y sus espejos EN. Cumplen `agent-kits/shared/docs-style.md`. Los textos citados de la UI coinciden con los entregados.
- [ ] CA-29 — Seguridad sin cambios: `tests/test_control_center_http.py` y las suites de la consola siguen verdes (Host exacto, Origin en escrituras, cookie + Bearer). Ningún enlace, ejemplo ni captura de la guía o de la ayuda lleva un token o el fragmento del enlace de arranque. **Ver tarea**, **Ir a la sección** y **Quitar filtro** navegan dentro de la página sin poner datos en la URL.
- [ ] CA-30 — Sin rutas absolutas ni datos personales en piezas, fixtures, docs ni respuestas (`lint_plugin.py` + revisión de la lente A).
- [ ] CA-31 — Recorrido de accesibilidad de `qa` sobre las vistas tocadas (Sesiones, Actividad, Integraciones, Capacidades, «Cómo empezar»): solo Tab, Enter y Escape; zoom al 200 % sin solapes ni pérdida de controles; tema claro y oscuro; resultado por paso en `testing/`. La pasada con lector de pantalla depende de P-04.
- [ ] CA-32 — `CHANGELOG.md` y `CHANGELOG.es.md` con una entrada por mejora entregada; `export-interop.py --check` en verde si se tocó una skill o un comando.

## Pruebas

- **JS en Node** (`node --test`), como `tests/console-live.test.mjs` y `tests/console-inventory.test.mjs`: `timeline()` con los cuatro resultados y la leyenda (CA-01..CA-03), recuento y vacío por filtro (CA-05..CA-07), transiciones con plan (CA-09, CA-10), estados de Integraciones (CA-12, CA-13), grupos, filtros y conflictos (CA-15..CA-18), foco por ID y detalle (CA-20, CA-21), «Cómo empezar» (CA-24), orden del DOM (CA-25), pie (CA-26).
- **Python estático sobre fuentes**, como `tests/test_console_errors_and_live_region.py`: mensajes para cada código nuevo (CA-23), ausencia de «puerto común»/«core» en textos de UI (CA-13), contraste calculado desde `control-center.css` y tamaño mínimo (CA-22).
- **Servidor (pytest)**, como `tests/test_console_service.py`, `tests/test_panel_activity_server.py`, `tests/test_console_sessions.py`: `resultado` en `recientes` (CA-04), resolución de hash a iniciativa y lectura fallida (CA-09..CA-11), estados y ruta relativa de Integraciones (CA-12, CA-14), los dos códigos de presupuesto (CA-23), espera progresiva con horas cambiantes (CA-27).
- **Seguridad**: `tests/test_control_center_http.py` y `tests/test_panel_privacy.py` sin cambios en verde (CA-29).
- **E2E local y accesibilidad** (`qa`, Playwright solo local sobre un workspace de fixture): los `[GWT]` de UI más el recorrido de CA-31.

## Dependencias con memoria-visible

**Ficheros compartidos.**

| Fichero | memoria-visible (F1: C-01 E1, C-02 E2) | consola-ux | Riesgo |
|---|---|---|---|
| `console-context.js` | `memory()` y su detalle (≈ líneas 255-310) | `timeline`, `renderTransitions`, `activity`, `integrations`, `renderCatalog`, `catalog` | Medio: mismo módulo, funciones distintas. Choca si las dos tocan ayudantes comunes (`empty`, `panel`, `badge`, foco) |
| `console_service.py` | `memory()`, `memory_query()`, ruta de detalle | actividad/transiciones, `integrations()`, `native_sessions()` | Bajo-medio: métodos distintos |
| `control-center.css` | estilos de frescura, procedencia y detalle | variables de contraste, tamaños mínimos, grupos y leyenda | **Alto**: U6 cambia variables globales que también usará la vista Memoria |
| `control-center.js` | hora propia de Memoria (no debe pintar la de cartera) | `app.observed` con fuente (U10), errores, ayuda | Medio: U10 y la hora de E1 tocan el mismo pie |
| `console-dom.js` | posible reutilización de ayudantes | `sessionCountLabel`, foco por ID | Bajo |
| `docs/guides/console.md` | su sección Memoria debe describir E1/E2 | dueño de la guía | Bajo si la guía se cierra al final |

**Orden recomendado para el plan conjunto** (lo fija `planner`):

1. **memoria-visible C-03** (línea base de la medición de la consola) antes de cualquier cambio de UX, para que la cifra no mezcle efectos. U11 cambia el descubrimiento: C-03 vuelve a medir después.
2. **consola-ux U1** (P0, solo Actividad; no toca Memoria).
3. **Base común de consola-ux**: U6 en su parte de CSS (variables de contraste, tamaños) y el ayudante de foco en `console-dom.js`, más U10 (pie por fuente). Así E1/E2 nacen sobre el contraste y el pie definitivos y no se rehacen.
4. **memoria-visible C-01 → C-02** (E1, E2) sobre esa base.
5. **consola-ux U2-U5, U7-U9, U11** en cualquier orden; no tocan `memory()`.
6. **U12 guía** al final, con los textos ya entregados de las dos iniciativas.

Regla de convivencia: en cada fase, un solo dueño por fichero compartido; si dos tareas de fases paralelas tocan `control-center.css` o `console-context.js`, se serializan en la misma rama.

## Referencias

- Análisis de usabilidad de la consola (Codex, 2026-12-09): guía por sección, §6 (problemas por impacto), §7 (mejoras P0-P2, filas «UX nueva»), §8 (glosario). Fuera del repo.
- `skills/plugin-panel/assets/console-context.js:84-93` (línea de actividad), `:163-181` (transiciones), `:225-245` (cifras y fichas), `:110-160` (detalle de ejecución), `:312-347` (Integraciones), `:350-387` (Capacidades).
- `skills/plugin-panel/assets/console-sessions.js:60-70,216-226`; `console-dom.js:48-62`; `control-center.js:25-55,94,283`; `control-center.html:55-62,80`; `control-center.css:1-12`; `console-plans.js:10`.
- `skills/plugin-panel/scripts/panel_data.py:1078-1093`; `console_service.py:226-258,261-285,305`; `console_sessions.py:72,122,131,265`.
- `agent-kits/shared/agent-activity-store.py:254,280,590-610`; `agent-kits/shared/integration-route.py:50,101,179`; `agent-kits/shared/project-pieces.py:730-743`.
- Spec hermana `docs/roadmap/2026-12-09-memoria-visible/spec.md` y su `evaluation.md` («Recomendación», fases F1-F3).
- `docs/guides/dashboard.md`, `docs/PLUGIN-PANEL.md`, `docs/guides/session-visibility.md`, `skills/plugin-panel/references/control-center.md`.
- WCAG 2.2, criterio 1.4.3 (contraste mínimo 4,5:1 para texto normal).

## Decisiones confirmadas (revisión del usuario · 2026-12-09)

1. Reparto aprobado: Memoria (E1, E2, E5) en `memoria-visible`; el resto de la consola en esta iniciativa hermana, enlazada. **Confirmado.**
2. Plan conjunto de las dos iniciativas. **Confirmado.**
3. Se mantienen la seguridad de la consola (Host, Origin, cookie + Bearer, sin tokens en URL ni capturas) y sus topes. **Confirmado** (restricción del encargo).

**Aprobación (usuario, 2026-12-09): spec aprobada con los valores por defecto de las nueve preguntas abiertas:**
- P-01: Actividad muestra el resultado real de cada operación, que ya guarda el almacén (M).
- P-02: contraste ≥ 4,5:1 y texto ≥ 11 px (WCAG AA).
- P-03: la guía va en `docs/guides/console.md`, con espejo EN.
- P-04: una pasada con lector de pantalla (NVDA + Edge) como comprobación manual de qa.
- P-05: las transiciones guardan el nombre de la iniciativa; el hash solo se resuelve para los registros antiguos.
- P-06: `session_budget` se separa en dos códigos (conexiones y sesiones registradas).
- P-07: orden del plan conjunto: medición → P0 de Actividad → base común (contraste, foco y pie) → Memoria (E1/E2 de memoria-visible) → resto → guía.
- P-08: Capacidades filtra por ámbito, entorno y tipo.
- P-09: la prueba con un usuario nuevo es opcional.

## Preguntas abiertas

| ID | Pregunta | Borrador de respuesta (a confirmar) |
|---|---|---|
| P-01 | ¿Entra U1b (proyectar `resultado` en `recientes`, M) o el P0 se queda solo en texto (S)? | Entra: el dato ya está en el almacén; sin él casi todas las filas de hooks dirían «sin comunicar» |
| P-02 | Umbrales de accesibilidad: ¿contraste ≥ 4,5:1 y texto auxiliar ≥ 11 px? | Sí: 4,5:1 es WCAG AA; 11 px mantiene la densidad |
| P-03 | ¿La guía va en `docs/guides/console.md` + `docs/en/guides/console.md`? | Sí: `docs/guides/` ya tiene espejo EN; se enlaza desde `dashboard.md` y `PLUGIN-PANEL.md` |
| P-04 | ¿Pasada con lector de pantalla real? ¿Cuál? | Una pasada manual con NVDA + Edge en Windows, registrada en `testing/`; los tests de DOM cubren el resto |
| P-05 | ¿Basta resolver el hash del plan en el servidor o se guarda el slug en nuevas transiciones? | Basta el servidor; cambiar el esquema queda fuera |
| P-06 | ¿Se separa `session_budget` en dos códigos de API? | Sí; solo lo consume el cliente de la consola |
| P-07 | Orden del plan conjunto (sección «Dependencias») | El propuesto: C-03 → U1 → base CSS/foco/pie → C-01/C-02 → resto → guía |
| P-08 | Filtros de Capacidades: ¿ámbito y entorno bastan, o también tipo? | Ámbito y entorno; el tipo ya lo dan los tres grupos |
| P-09 | ¿Prueba con una persona que no conozca la consola? | Opcional e informativa; no es puerta |

## Supuestos

- **Hecho técnico:** la línea de actividad pinta la marca de completada para todo lo que no sea `failed` ni `started` — `skills/plugin-panel/assets/console-context.js:88`.
- **Hecho técnico:** el almacén guarda `resultado` (`None|ok|error`) y la proyección `recientes` no lo copia — `agent-kits/shared/agent-activity-store.py:254,280`, `skills/plugin-panel/scripts/panel_data.py:1086-1089`.
- **Hecho técnico:** el `plan` de una transición es SHA-256[:16] del nombre de la iniciativa y la lectura fallida devuelve `[]` — `agent-kits/shared/agent-activity-store.py:590-597,607-608`.
- **Hecho técnico:** Inicio usa `sessionCountLabel` («≥» con cobertura parcial) y Sesiones pinta `observedSessionCount` sin prefijo — `console-dom.js:58-62`, `console-sessions.js:224`.
- **Hecho técnico:** `session_budget` cubre a la vez 8 conexiones y 128 sesiones; `turn_budget` no tiene mensaje en el cliente — `console_sessions.py:122,265`, `control-center.js:30,55`.
- **Hecho técnico:** los conflictos del inventario traen `runtime`, `kind`, `name` e `ids` — `agent-kits/shared/project-pieces.py:730`.
- **Hecho técnico:** la espera progresiva compara la respuesta serializada entera — `console_service.py:249-253`.
- **Hecho técnico (del análisis, sin re-medir):** el contraste del texto secundario sobre `--surface` es ≈ 4,21:1 (oscuro) y ≈ 4,41:1 (claro); CA-22 lo vuelve medición con test.
- **Deducción (sin medir):** con proveedores que renuevan su hora de observación, la espera vuelve siempre a 15 s — lo confirma o descarta CA-27.
- **Restricción de negocio (supuesto hasta confirmar):** las mejoras reducen errores de interpretación — lo confirmaría el recorrido de CA-31 y, si se hace, P-09.
- **Restricción (política fija):** seguridad de la consola, sin red hacia servicios, multi-runtime, bilingüe en docs con espejo, sin rutas absolutas ni datos personales — `CLAUDE.md` y el encargo del usuario.
- **Restricción (preferencia):** textos propuestos de la UI — se ajustan en la implementación si la revisión lo pide, manteniendo el significado.
- **Decisión abierta:** P-01..P-09.
