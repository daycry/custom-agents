---
generacion:
  inicio: 2026-12-09T17:03:02Z
  fin: 2026-12-09T17:09:19Z
  fuente: medido
  fuente_id: src-d2ceb5c719af848b4c213bb2d521d0f003976923acb613d7512912ccbeb6a09e
  ventana_id: win-3eae39b20ddb4a0586812f3e3ce8764c
  revision_medicion: 1
  medicion_persistida: true
  tokens_reales: { entrada: 16, salida: 34475, cache_creacion: 43220, cache_lectura: 682347 }
  eur: 0.96
  horas_ia: 0.11
  duracion: 7m
  ratio_usado: 716989.5
---

# 2026-12-09-consola-ux

> Evaluación de la UX de la consola local (`/plugin-catalog --serve`) fuera de la vista Memoria: resultado explícito en Actividad, Sesiones, transiciones con plan, Integraciones, Capacidades, accesibilidad, errores, «Cómo empezar», densidad, pie, espera progresiva y guía bilingüe. Sirve para la puerta go/no-go del usuario y para fijar qué se cuenta aquí y qué ya cuenta `memoria-visible` en el plan conjunto.

| | |
|---|---|
| **Fecha** | 2026-12-09 |
| **Estado** | en-revision |
| **Prioridad global** | Media |
| **Solicitante** | Usuario (dueño del plugin) |
| **Spec** | [`spec.md`](spec.md) (`aprobada`, 32 criterios, P-01..P-09 resueltas en «Decisiones confirmadas»; hermana de [`memoria-visible`](../2026-12-09-memoria-visible/spec.md), cuya [evaluación](../2026-12-09-memoria-visible/evaluation.md) cubre E1, E2, E5 y C-03) |
| **Plan** | [`improvement-plan.md`](../2026-12-09-memoria-visible/improvement-plan.md) + [`tasks.md`](../2026-12-09-memoria-visible/tasks.md) (plan conjunto con `memoria-visible`, en su carpeta) |
| **Características evaluadas** | 13 |

---

## Cuadro de mando

| Métrica | Total estimado | Confianza |
|--------|----------------|-----------|
| Esfuerzo humano equivalente | **145,2 h** (121 h base +20 %) | Baja (ninguna iniciativa de este repo ha imputado horas humanas reales: aprendizaje 2 de `CALIBRATION.md`) |
| Tiempo IA (ejecución) | **44,7 h** (37,25 h base +20 %: 18,6 h implementar · 6,6 h revisión · 12,05 h corrección) (+ 11,2 h supervisión + 1,0 h de pasada manual con NVDA) | Media-Baja (histórico: el bucle de revisión desvía la IA entre +9 % y +761 %) |
| Coste de referencia (humano equivalente + tokens + proceso) | **≈ 7.516 €** | Media (dominado por tarifa × horas humanas, que es un supuesto) |
| Coste previsto del ciclo agéntico (tokens + proceso + supervisión) | **≈ 866 €** (tokens ≈ 254 €, de ellos ≈ 209 € de Codex a precio de referencia ⚠️ verificar) | Baja |
| Tokens IA | **≈ 32,0 M facturables** (in 29,5 M / out 2,6 M) + ≈ 385 M de lectura de caché | Baja |
| Multiplicador productividad | **×2,55** | — |
| Características | **13** (ninguna duplicada con `memoria-visible`) | — |

---

## Resumen ejecutivo

La spec aprobada pide que cada vista de la consola, salvo Memoria, diga qué significa cada dato, de dónde sale y qué hacer después. Son 15 mejoras (U1a..U12), agrupadas aquí en 12 características más una transversal. Se estima en **121 h humanas base (145,2 h con margen)** y **44,7 h de IA con margen**. El 32 % de la IA es corrección de revisión, concentrada en las transiciones con plan (C-03), que con la decisión P-05 pasan a cambiar el formato de un estado compartido. No se presupuesta nada de lo que ya cuenta `memoria-visible` (E1, E2, E5, la medición C-03 ni el cierre conjunto de suites). El plan conjunto suma 97,6 h de IA con margen (52,9 + 44,7). Veredicto: **go condicionado** a tres puntos: P-05 sin romper lectores y escritores de versiones anteriores, el orden de P-07 con la base común antes de E1/E2, y acotar qué cuenta como «texto auxiliar» en CA-22.

---

## Requerimientos recibidos

| ID | Característica | Requisito origen (ref.) | ¿Claro? |
|----|---------------|-------------------------|---------|
| C-01 | U1a + U1b: resultado explícito en la línea de Actividad (P0) | §Decisiones U1a/U1b, §Flujo «Comprobar una operación», §Manejo de errores; CA-01..CA-04; P-01 | Claro |
| C-02 | U2: Sesiones con títulos llanos, recuento con mínimo y vacío por filtro | §Decisiones U2; CA-05..CA-07 | Claro |
| C-03 | U3a + U3b: rótulos de Actividad y transiciones con plan, título y **Ver tarea** | §Decisiones U3a/U3b, «Resolución del plan», §Flujo «Saber si se entregó una tarea»; CA-08..CA-11; P-05 | **Ambiguo**: el cuerpo de la spec sigue diciendo «Basta el servidor» y «Fuera, salvo P-05», pero la decisión confirmada de P-05 guarda el nombre de la iniciativa en las transiciones nuevas (ver abajo) |
| C-04 | U4: Integraciones con estados separados, ruta relativa y ayuda «¿Qué se ha comprobado?» | §Decisiones U4, §Manejo de errores; CA-12..CA-14 | Claro |
| C-05 | U5: Capacidades en tres grupos, filtros, conflictos y vacío frente a ilegible | §Decisiones U5; CA-15..CA-18; P-08 | **Ambiguo**: CA-16 filtra por ámbito y entorno; la decisión confirmada de P-08 añade el **tipo** |
| C-06 | U6: accesibilidad (contraste, tamaño, `aria-current`, foco por ID, foco del detalle) | §Decisiones U6, «Contraste mínimo», «Tamaño mínimo»; CA-19..CA-22; P-02 | Claro en el umbral. **Incompleto** en el alcance del tamaño (ver abajo) |
| C-07 | U7a + U7b: mensaje de `turn_budget` y `session_budget` separado en dos códigos | §Decisiones U7, §Manejo de errores; CA-23; P-06 | Claro |
| C-08 | U8: «Cómo empezar» con cinco objetivos | §Decisiones U8, §Flujo «Empezar sin conocer la consola»; CA-24 | Claro |
| C-09 | U9: densidad de Sesiones (propias primero, ID plegados) | §Decisiones U9; CA-25 | Claro |
| C-10 | U10: pie con la hora de su propia fuente | §Decisiones U10; CA-26 | Claro. La hora de Memoria es de E1 (`memoria-visible` C-01) |
| C-11 | U11: espera progresiva sin las horas de observación | §Decisiones U11, §Configuración; CA-27 | Claro |
| C-12 | U12: guía de uso de la consola y glosario, ES + EN | §Decisiones «Ubicación de la guía», §Arquitectura; CA-28; P-03 | Claro |
| C-13 | Transversal incremental: E2E, recorrido de accesibilidad con pasada NVDA, CHANGELOG, seguridad y barridos | §Pruebas; CA-29..CA-32; P-04 | Claro. El cierre de suites lo cuenta `memoria-visible` C-08 |

**Ambigüedades / información que falta:**

- **P-05 contradice el cuerpo de la spec y choca con un validador estricto.** La decisión confirmada dice que las transiciones nuevas guardan el nombre de la iniciativa y que el hash solo se resuelve para los registros antiguos. El cuerpo (§Decisiones «Resolución del plan», descartes, §Alcance «Fuera») sigue con la versión anterior. Además, `valid_task_transition` exige `set(row) == TASK_EVENT_FIELDS` y `schema_version == 1` (`agent-kits/shared/agent-activity.py:221-232`), y `record_task_transitions` valida las filas antiguas antes de escribir (`agent-kits/shared/agent-activity-store.py:579-587,618-621`). Una fila con un campo nuevo haría fallar, **en silencio** (`return False`), a cualquier escritor de una versión anterior del plugin. Este repo convive con la caché instalada (1.20.2) y con sesiones de Codex. **Supuesto:** P-05 se implementa sin tocar la fila v1, con un índice lateral `hash → slug` junto a `task-transitions.json`, escrito por `ledger-write.py`. Las filas nuevas y las antiguas se resuelven igual y los lectores antiguos no notan nada. Si el `planner` prefiere un campo en la fila, hace falta una release previa que solo acepte el campo antes de escribirlo (+1,0 h IA, no incluida).
- **CA-22 abarca más reglas de las que describe la spec.** La spec habla de «8-9 px», pero `control-center.css` tiene **63** reglas por debajo de 11 px: 14 de 8 px, 20 de 9 px y **29 de 10 px**. «Texto auxiliar» no está definido. **Supuesto:** el test fija una lista de selectores de texto auxiliar (horas, ayudas, etiquetas, metadatos) y las 63 reglas se revisan una a una. La cifra de C-06 incluye ese barrido y una comprobación de maquetación a 1.000 y 760 px.
- **P-08 añade un tercer filtro.** CA-16 debe leerse con ámbito, entorno **y tipo**, combinados con el buscador. Se presupuesta así.
- **P-04 necesita una persona.** La pasada con NVDA + Edge es manual y la hace una persona en Windows, no `qa` en solitario. Va como 1,0 h de supervisión, no como horas de IA.

---

## Datos necesarios para una evaluación completa

- [x] **Requerimientos** completos y sin ambigüedades (spec aprobada; las tres ambigüedades de arriba tienen supuesto y ninguna bloquea la estimación)
- [x] **Alcance** de cada característica acotado (spec §Alcance con lista «Fuera»; reparto con `memoria-visible` explícito)
- [x] **Criterios de aceptación / éxito** por característica (CA-01..CA-32, 27 `[GWT]`)
- [x] **Restricciones** (seguridad de la consola intacta, sin red hacia servicios, topes sin cambio, multi-runtime, bilingüe, sin rutas absolutas)
- [x] **Dependencias externas** identificadas: `memoria-visible` C-03 (línea base) antes de cualquier cambio de UX; E1/E2 después de la base común. Ninguna depende de kairos-memory
- [x] **Contexto técnico** del proyecto disponible (`console-*.js`, `control-center.*`, `console_service.py`, `console_sessions.py`, `panel_data.py`, `agent-activity-store.py`, `agent-activity.py`, `ledger-write.py`, 57 suites de consola y panel en `tests/`)
- [x] **Tarifa/hora y supuestos de coste** confirmados para Claude (`.claude/rates.json`, verificado el 2026-10-20). Sin precio para Codex gpt-6.2-sol: ⚠️ verificar

---

## Supuestos económicos (ajustables)

**Coste = (horas × tarifa) + coste de tokens de IA.** Importes en **EUR**.

| Parámetro | Valor | Nota |
|-----------|-------|------|
| Tarifa de desarrollo | 50 €/h | `.claude/rates.json` (`tarifaHora`) |
| Modelo IA asumido | Codex gpt-6.2-sol (esfuerzo high) implementa y corrige; claude-opus-5-5 revisa | Indicación del coordinador para esta iniciativa |
| Precio input | Opus: 4,60 € / 1M (escritura de caché, 5 USD) · lectura de caché 0,184 € (0,2 USD) | `rates.json`, verificado el 2026-10-20 (50 días; fiable < 90). **Codex: ⚠️ verificar.** Su parte se valora a precio de Opus solo como referencia |
| Precio output | Opus: 18,40 € / 1M (20 USD) | Ídem; Codex ⚠️ verificar |
| Tipo de cambio | 1 USD = 0,92 € | **Supuesto**, no dato verificado (`_nota_fx` de `rates.json`) |
| Margen de contingencia | 20 % | Sobre horas base (humanas e IA) |
| Supervisión | 25 % de las horas IA, más 1,0 h de pasada manual con NVDA (P-04) | `ratioSupervision`; la pasada la hace una persona |
| Ratio tokens → hora | **716.990 tok/h** | Mediana vigente de `CALIBRATION.md`. Solo hay muestras de Claude; para Codex es una aproximación |
| Reparto de facturables | 92 % entrada/escritura de caché · 8 % salida | Heredado de `memoria-visible` (misma familia) |
| Lectura de caché | ≈ 12 × los facturables | Ídem |
| Partida de corrección | **≈ 20 % del real** en UI y prosa (= 25 % de implementar + revisar) · **≈ 50 % del real** en cambios de datos, códigos o estados (= 100 % de implementar + revisar) | Indicación del coordinador; retros `auditoria-astra` y `plugin-audit-2`. El foco conservado entre sondeos (C-06) se trata como estado |
| Revisión | **3 intentos por fase**, Lentes A y B siempre; Lente C donde se toca el servidor HTTP o rutas (C-04, C-07, C-03); Lente D en C-11 | Retros `plugin-audit-remediation`, `project-specialization`, `modular-integrations` |

**Calibración aplicada (P2-bis).** Doctrina LES-007 (separar lo que se mide de lo que se vende) y LES-008 (coste de proceso aparte). Ajustes del histórico:

- en UI, una iteración tras la primera demo y E2E de navegador desde el principio (`session-visibility`, 3 intentos de revisión) → +0,2/0,3 h de iteración en C-01, C-03..C-06;
- fixtures con Unicode y cambios de vista durante lecturas (`control-center`) → en C-13;
- revalidar el plan contra `master` y coordinar los ficheros compartidos con la hermana (+0,3 h, `project-specialization`) → en C-13.

**Medición de Codex.** Varias retros no pudieron medir sesiones de Codex con `usage-meter.py` (`capability-foundation`, `brief-budget`). Si el meter degrada, las horas reales se publican como «no medido» y no se infieren.

---

## Evaluación por característica

### C-01 — U1: resultado explícito en Actividad (P0)

- **Requisito origen**: spec §Decisiones U1a/U1b, §Flujo «Comprobar una operación», §Manejo de errores; CA-01..CA-04; P-01 confirmada (entra U1b).
- **Descripción**: `timeline()` de `console-context.js` pinta etiqueta y símbolo por resultado («Iniciada», «Completada», «Falló», «Operación observada · resultado sin comunicar»). Lo desconocido nunca recibe la marca de completada. El nombre accesible incluye el texto, y una **Leyenda** nativa con `aria-expanded` se abre con teclado. En `panel_data.py`, la proyección `recientes` copia `resultado` del almacén (≈ 1086-1089).
- **Complejidad**: Media-Baja (U1a, presentación; U1b, una clave añadida a una proyección con lista blanca de saneado).
- **Esfuerzo**: 8 h humanas base (9,6 h con margen) · IA 2,3 h base (1,1 implementar, con 0,2 de iteración · 0,45 revisión · 0,75 corrección: 0,28 de U1a al 25 % y 0,45 de U1b al 100 %) → **2,8 h** con margen (+ 0,7 h supervisión) · confianza Media
- **Previsión IA**: 1,85 M in / 161 k out tok (+ ≈ 24 M de caché) · 16 €
- **Coste**: (9,6 h × 50 €/h) + tokens = **496 €**
- **Impacto / áreas afectadas**: `skills/plugin-panel/assets/console-context.js`, `skills/plugin-panel/scripts/panel_data.py`, `tests/console-live.test.mjs`, `tests/test_panel_activity_server.py` y, si aplica, la lista blanca de `tests/test_panel_saneado_servido_por_lista_blanca.py`.
- **Dependencias y prerequisitos**: `memoria-visible` C-03 (línea base) antes, por P-07. No toca Memoria.
- **Riesgos**: que la clave nueva en `recientes` no pase la lista blanca del saneado servido; que el símbolo neutro se confunda con «Iniciada» en tema claro (lo cubre C-06).
- **Incógnitas / preguntas abiertas**: ninguna.

### C-02 — U2: Sesiones legibles

- **Requisito origen**: spec §Decisiones U2; CA-05..CA-07.
- **Descripción**: títulos «Conversaciones que puedes continuar aquí» y «Encontradas en otras aplicaciones · solo consulta». El recuento usa `sessionCountLabel` (fuente única con Inicio). El vacío por filtro dice «No hay conversaciones con ese título» y ofrece **Quitar filtro**, que devuelve el foco al buscador.
- **Complejidad**: Baja.
- **Esfuerzo**: 4 h humanas base (4,8 h) · IA 0,9 h base (0,5 · 0,2 · 0,2) → **1,1 h** (+ 0,3 h supervisión) · confianza Media-Alta
- **Previsión IA**: 726 k in / 63 k out tok (+ ≈ 9,5 M de caché) · 6 €
- **Coste**: (4,8 h × 50 €/h) + tokens = **246 €**
- **Impacto / áreas afectadas**: `skills/plugin-panel/assets/console-sessions.js` (≈ 60-70, 216-226), `console-dom.js` (`sessionCountLabel`), `tests/console-live.test.mjs`.
- **Dependencias y prerequisitos**: comparte `console-sessions.js` con C-06 (parte de sesiones) y C-09: van en la misma fase o serializadas.
- **Riesgos**: bajos. Snapshots de la vista que fijen el texto antiguo.
- **Incógnitas / preguntas abiertas**: ninguna.

### C-03 — U3: rótulos de Actividad y transiciones con plan

- **Requisito origen**: spec §Decisiones U3a/U3b, «Resolución del plan», «Ver tarea»; CA-08..CA-11; P-05 confirmada.
- **Descripción**: U3a cambia los rótulos de los subagentes y deja una sola nota por ficha para tokens y coste ausentes. U3b muestra «{iniciativa} · T-03 · {título}» con **Ver tarea** (navegación interna al diálogo existente). Con P-05, las transiciones nuevas guardan la iniciativa y las antiguas se resuelven por hash contra las carpetas de `docs/roadmap/`: coincidencia única o «Plan sin identificar», sin aproximaciones. `task_transitions` deja de devolver `[]` ante una lectura fallida y distingue «sin eventos» de «ilegible».
- **Complejidad**: Alta (formato de un estado compartido entre versiones y runtimes; resolución sin adivinar; navegación sin datos en la URL).
- **Esfuerzo**: 20 h humanas base (24,0 h) · IA 7,1 h base (2,7 implementar: 0,3 U3a, 0,6 índice de P-05, 0,5 resolución del hash y título, 0,3 estado de lectura, 0,4 cliente, 0,4 tests con versiones mezcladas, 0,2 iteración · 1,0 revisión · 3,4 corrección: 0,1 de U3a al 25 % y 3,3 de U3b al 100 %) → **8,5 h** (+ 2,1 h supervisión) · confianza Media-Baja
- **Previsión IA**: 5,61 M in / 488 k out tok (+ ≈ 73 M de caché) · 48 €
- **Coste**: (24,0 h × 50 €/h) + tokens = **1.248 €**
- **Impacto / áreas afectadas**: `agent-kits/shared/agent-activity-store.py` (≈ 575-625), `agent-kits/shared/agent-activity.py` (`valid_task_transition`, ≈ 221-236), `agent-kits/shared/ledger-write.py` (≈ 562), `skills/plugin-panel/scripts/console_service.py`, `console-context.js` (≈ 163-181, 225-245), `tests/test_plugin_panel_transitions.py`, `tests/console-live.test.mjs`.
- **Dependencias y prerequisitos**: ninguna externa. `ledger-write.py` es el escritor canónico del ledger: cualquier cambio pasa las suites del ledger completas.
- **Riesgos**: **validador estricto** (ver «Ambigüedades»): un campo nuevo en la fila rompe en silencio a los escritores de versiones anteriores y pierde transiciones. Mitigación incluida: índice lateral `hash → slug` sin tocar la fila v1. Dos carpetas con el mismo nombre en workspaces distintos: la resolución se acota al workspace activo.
- **Incógnitas / preguntas abiertas**: índice lateral frente a campo en la fila (decisión del `planner`; el campo cuesta +1,0 h IA por la release de compatibilidad previa).

### C-04 — U4: Integraciones con estados separados

- **Requisito origen**: spec §Decisiones U4, §Manejo de errores; CA-12..CA-14.
- **Descripción**: `console_service.py` distingue «sin servicios declarados», «servicios desactivados» y «configuración ilegible», con la ruta **relativa** y sin red fuera de `127.0.0.1`. El cliente pinta cada estado y **Reintentar lectura**, nombra la operación en texto llano («Permite solicitar lectura de tareas»), renombra el botón (**Preparar configuración en una conversación**), retira «puerto común» y «core», y añade la ayuda «¿Qué se ha comprobado?».
- **Complejidad**: Media.
- **Esfuerzo**: 12 h humanas base (14,4 h) · IA 3,7 h base (1,7, con 0,2 de iteración · 0,7 · 1,3: 0,9 de la parte de servidor al 100 % y 0,4 de la de cliente al 25 %) → **4,4 h** (+ 1,1 h supervisión) · confianza Media
- **Previsión IA**: 2,90 M in / 252 k out tok (+ ≈ 38 M de caché) · 25 €
- **Coste**: (14,4 h × 50 €/h) + tokens = **745 €**
- **Impacto / áreas afectadas**: `console_service.py` (`integrations()`, ≈ 261-285), `console-context.js` (≈ 312-347), `control-center.html` (ayuda), `tests/test_console_service.py`, test estático de textos y test que sustituye `socket` (CA-14).
- **Dependencias y prerequisitos**: lee la configuración que interpreta `agent-kits/shared/integration-route.py`; no la cambia.
- **Riesgos**: filtrar una ruta absoluta en el mensaje de «ilegible» (CA-12 lo prohíbe; Lente C); que el borrador de configuración se envíe sin revisión.
- **Incógnitas / preguntas abiertas**: ninguna.

### C-05 — U5: Capacidades en tres grupos

- **Requisito origen**: spec §Decisiones U5; CA-15..CA-18; P-08 confirmada (también el tipo).
- **Descripción**: título «Qué puedes usar en este proyecto»; tres grupos («Especialistas», «Procedimientos y comandos», «Herramientas y automatizaciones»); filtros de ámbito, entorno **y tipo**, combinados con el buscador; conflictos con las dos procedencias tomadas de `extensions.conflicts`; «No se pudo leer el catálogo» con **Volver a consultar**, distinto de «Ninguna coincidencia · Quitar filtros»; la etiqueta de tipo deja de usar el estilo de «Sin conexión».
- **Complejidad**: Media.
- **Esfuerzo**: 12 h humanas base (14,4 h) · IA 3,4 h base (1,8, con 0,2 de iteración · 0,7 · 0,9: 0,4 de comprobar que el cliente recibe los conflictos al 100 % y 0,5 de cliente al 25 %) → **4,1 h** (+ 1,0 h supervisión) · confianza Media
- **Previsión IA**: 2,71 M in / 235 k out tok (+ ≈ 35 M de caché) · 23 €
- **Coste**: (14,4 h × 50 €/h) + tokens = **743 €**
- **Impacto / áreas afectadas**: `console-context.js` (≈ 350-387), `control-center.css` (grupos, etiqueta de tipo), `tests/console-inventory.test.mjs`, `tests/test_panel_catalogo_ui.py`.
- **Dependencias y prerequisitos**: el inventario de `agent-kits/shared/project-pieces.py` (≈ 730-743) ya trae `runtime`, `kind`, `name` e `ids`. Si la proyección del catálogo no los pasa al cliente, se añaden como claves sin renombrar.
- **Riesgos**: tres filtros más buscador multiplican los casos de prueba; conflictos entre más de dos piezas (la spec habla de «las dos»).
- **Incógnitas / preguntas abiertas**: cómo pintar un conflicto de tres piezas (se propone listarlas todas).

### C-06 — U6: accesibilidad

- **Requisito origen**: spec §Decisiones U6, «Contraste mínimo», «Tamaño mínimo»; CA-19..CA-22; P-02 confirmada.
- **Descripción**: `--muted` y `--subtle` llegan a ≥ 4,5:1 sobre `--surface`, `--raised` y `--bg` en los dos temas, con un test que calcula la luminancia desde el CSS. Ningún texto auxiliar baja de 11 px: hay 63 reglas por debajo (ver «Ambigüedades»). La conversación elegida lleva `aria-current="true"` y un nombre accesible con título, entorno, estado y antigüedad. El foco se conserva por ID al refrescar sin desplazar la página. Abrir **Ver ejecución** lleva el foco al encabezado del detalle, y al cerrarlo, también tras un error, el foco vuelve al disparador.
- **Complejidad**: Media-Alta (variables globales que heredan todas las vistas, Memoria incluida; foco a través del sondeo de 2 s).
- **Esfuerzo**: 16 h humanas base (19,2 h) · IA 5,7 h base (2,8: 0,9 contraste y test, 0,5 tamaños y maquetación, 0,3 `aria-current`, 0,5 foco por ID, 0,3 foco del detalle, 0,3 iteración · 1,1 · 1,8: 1,1 del foco al 100 % y 0,7 del resto al 25 %) → **6,8 h** (+ 1,7 h supervisión) · confianza Media-Baja
- **Previsión IA**: 4,49 M in / 390 k out tok (+ ≈ 59 M de caché) · 39 €
- **Coste**: (19,2 h × 50 €/h) + tokens = **999 €**
- **Impacto / áreas afectadas**: `skills/plugin-panel/assets/control-center.css` (líneas 2-3 y reglas de 8-10 px), `console-dom.js` (ayudante de foco), `console-sessions.js` (≈ 69-70), `console-context.js` (≈ 110-160), test estático nuevo de contraste y tamaño, `tests/test_console_errors_and_live_region.py`.
- **Dependencias y prerequisitos**: es la **base común** de P-07. La parte de CSS y el ayudante de foco van **antes** de `memoria-visible` C-01/C-02, para que E1/E2 nazcan sobre el contraste definitivo.
- **Riesgos**: subir 63 reglas a 11 px cambia la densidad y puede romper la maquetación a 1.000 y 760 px, así como los snapshots de otras vistas. El color nuevo de `--subtle` puede dejar de distinguirse de `--muted`. El foco por ID puede saltar si el sondeo reordena la lista.
- **Incógnitas / preguntas abiertas**: la lista de selectores de «texto auxiliar» del test (supuesto arriba).

### C-07 — U7: errores de sesiones con salida

- **Requisito origen**: spec §Decisiones U7a/U7b, §Manejo de errores; CA-23; P-06 confirmada.
- **Descripción**: mensaje propio para `turn_budget`. `session_budget` se separa en un código de conexiones ocupadas (8) y otro de registro lleno (128), con sus textos. Los topes no cambian.
- **Complejidad**: Baja-Media (tres sitios lanzan hoy `session_budget`: `console_sessions.py:72,122,131`).
- **Esfuerzo**: 4 h humanas base (4,8 h) · IA 1,45 h base (0,6 · 0,25 · 0,6: 0,5 de los códigos al 100 % y 0,1 de textos al 25 %) → **1,7 h** (+ 0,4 h supervisión) · confianza Media-Alta
- **Previsión IA**: 1,12 M in / 98 k out tok (+ ≈ 15 M de caché) · 10 €
- **Coste**: (4,8 h × 50 €/h) + tokens = **250 €**
- **Impacto / áreas afectadas**: `skills/plugin-panel/scripts/console_sessions.py`, `control-center.js` (≈ 25-55), `tests/test_console_sessions.py` (≈ 60), `tests/test_console_errors_and_live_region.py`.
- **Dependencias y prerequisitos**: ninguna.
- **Riesgos**: asignar mal la línea 122 (comprueba conexiones y sesiones del workspace a la vez) a uno de los dos códigos.
- **Incógnitas / preguntas abiertas**: ninguna.

### C-08 — U8: «Cómo empezar» por objetivo

- **Requisito origen**: spec §Decisiones U8, §Flujo «Empezar sin conocer la consola»; CA-24.
- **Descripción**: el diálogo de ayuda ofrece cinco objetivos, cada uno con un ejemplo y **Ir a la sección**, que navega y cierra. Escape cierra sin navegar y el foco vuelve al botón de ayuda.
- **Complejidad**: Baja.
- **Esfuerzo**: 5 h humanas base (6,0 h) · IA 1,05 h base (0,6 · 0,25 · 0,2) → **1,3 h** (+ 0,3 h supervisión) · confianza Media-Alta
- **Previsión IA**: 858 k in / 75 k out tok (+ ≈ 11 M de caché) · 7 €
- **Coste**: (6,0 h × 50 €/h) + tokens = **307 €**
- **Impacto / áreas afectadas**: `control-center.html` (≈ 80), `control-center.js`, `tests/console-live.test.mjs`.
- **Dependencias y prerequisitos**: «Buscar una decisión» lleva a Memoria: el ejemplo usa los textos de E1/E2 si ya están entregados.
- **Riesgos**: bajos.
- **Incógnitas / preguntas abiertas**: ninguna.

### C-09 — U9: densidad de Sesiones

- **Requisito origen**: spec §Decisiones U9; CA-25.
- **Descripción**: las conversaciones propias van primero en el DOM y en el orden del tabulador; los ID externos se pliegan bajo «Datos técnicos» (`<details>`).
- **Complejidad**: Media-Baja (cambia el orden del DOM y del foco, y puede romper E2E y snapshots existentes).
- **Esfuerzo**: 5 h humanas base (6,0 h) · IA 1,4 h base (0,8, con 0,2 de ajuste de tests existentes · 0,3 · 0,3) → **1,7 h** (+ 0,4 h supervisión) · confianza Media
- **Previsión IA**: 1,12 M in / 98 k out tok (+ ≈ 15 M de caché) · 10 €
- **Coste**: (6,0 h × 50 €/h) + tokens = **310 €**
- **Impacto / áreas afectadas**: `control-center.html` (≈ 55-62), `console-sessions.js`, `control-center.css` (`#native-session-inventory`), `tests/test_console_snapshots.py`.
- **Dependencias y prerequisitos**: misma fase que C-02 (mismo fichero).
- **Riesgos**: que el foco por ID de C-06 dependa del orden antiguo.
- **Incógnitas / preguntas abiertas**: ninguna.

### C-10 — U10: pie con la hora de su fuente

- **Requisito origen**: spec §Decisiones U10; CA-26.
- **Descripción**: `app.observed` lleva su fuente. Inicio y Planes dicen «Cartera leída a las {hora}»; el resto de vistas muestran la hora de su propia fuente o nada.
- **Complejidad**: Baja.
- **Esfuerzo**: 3 h humanas base (3,6 h) · IA 0,7 h base (0,4 · 0,15 · 0,15) → **0,8 h** (+ 0,2 h supervisión) · confianza Media-Alta
- **Previsión IA**: 528 k in / 46 k out tok (+ ≈ 7 M de caché) · 5 €
- **Coste**: (3,6 h × 50 €/h) + tokens = **185 €**
- **Impacto / áreas afectadas**: `control-center.js` (≈ 94), `console-plans.js` (≈ 10), `tests/console-live.test.mjs`.
- **Dependencias y prerequisitos**: **base común** de P-07. E1 (`memoria-visible` C-01) conecta aquí su propia hora; esta tarea deja el mecanismo y E1 lo usa.
- **Riesgos**: que E1 y U10 escriban en el mismo pie por caminos distintos (por eso va antes).
- **Incógnitas / preguntas abiertas**: ninguna.

### C-11 — U11: espera progresiva sin las horas de observación

- **Requisito origen**: spec §Decisiones U11, §Configuración; CA-27.
- **Descripción**: la comparación del descubrimiento externo (`console_service.py:249-253`) excluye las horas de observación. Con un proveedor de fixture que renueva su hora, la espera sube 15 → 30 → 60 → 120 → 120 s, y un cambio real de hilos la devuelve a 15 s. Incluye una pasada de la medición de la consola después del cambio.
- **Complejidad**: Media (estado del servidor; la deducción del análisis no está medida).
- **Esfuerzo**: 8 h humanas base (9,6 h) · IA 2,5 h base (1,0: 0,7 cambio y test, 0,3 pasada de medición · 0,4 con Lente D · 1,1 al 100 %) → **3,0 h** (+ 0,75 h supervisión) · confianza Media
- **Previsión IA**: 1,98 M in / 172 k out tok (+ ≈ 26 M de caché) · 17 €
- **Coste**: (9,6 h × 50 €/h) + tokens = **497 €**
- **Impacto / áreas afectadas**: `console_service.py` (≈ 226-258), `tests/test_console_service.py`, `docs/observability.md` + EN (cifra posterior).
- **Dependencias y prerequisitos**: la herramienta y la línea base son de `memoria-visible` C-03; aquí solo la pasada posterior.
- **Riesgos**: que un campo que no sea hora cambie en cada lectura y el problema siga; que la medición posterior mezcle el efecto con E1/E2 si no se intercalan las pasadas.
- **Incógnitas / preguntas abiertas**: si la deducción sale falsa (CA-27 en verde sin cambio), U11 se reduce al test.

### C-12 — U12: guía de uso de la consola (ES + EN)

- **Requisito origen**: spec §Decisiones «Ubicación de la guía», §Arquitectura; CA-28; P-03 confirmada.
- **Descripción**: `docs/guides/console.md` y su espejo `docs/en/guides/console.md`. Cubren todas las secciones, Memoria incluida (con los textos entregados de E1/E2), y el glosario. Se enlazan desde `docs/guides/dashboard.md`, `docs/PLUGIN-PANEL.md`, `skills/plugin-panel/references/control-center.md` y sus espejos, con `docs-style.md`.
- **Complejidad**: Media-Baja.
- **Esfuerzo**: 12 h humanas base (14,4 h) · IA 3,25 h base (2,0: 1,0 ES, 0,6 EN, 0,4 enlaces y espejos · 0,6 · 0,65) → **3,9 h** (+ 1,0 h supervisión) · confianza Media
- **Previsión IA**: 2,57 M in / 224 k out tok (+ ≈ 34 M de caché) · 22 €
- **Coste**: (14,4 h × 50 €/h) + tokens = **742 €**
- **Impacto / áreas afectadas**: los ficheros citados y sus espejos EN.
- **Dependencias y prerequisitos**: al final, con los textos de las dos iniciativas ya entregados. La sección Memoria es de esta guía: `memoria-visible` C-08 no la presupuesta.
- **Riesgos**: textos de la guía que no coinciden con la UI entregada; afirmaciones sobre Codex y OpenCode sin cita (`user-handbooks`).
- **Incógnitas / preguntas abiertas**: ninguna.

### C-13 — Transversal incremental: E2E, accesibilidad, CHANGELOG y seguridad

- **Requisito origen**: spec §Pruebas; CA-29..CA-32; P-04 confirmada.
- **Descripción**: E2E con Playwright local para los `[GWT]` de UI, sobre el workspace de fixture que crea `memoria-visible` para E1/E2. Recorrido de accesibilidad de `qa` (Tab, Enter, Escape, zoom al 200 %, dos temas) con resultado en `testing/`. Pasada manual con NVDA + Edge hecha por una persona (en supervisión). Entradas propias en los dos CHANGELOG, `tests/test_control_center_http.py` y `tests/test_panel_privacy.py` en verde, barrido de rutas absolutas y `export-interop.py --check` si cambia la skill. Incluye 0,3 h de coordinación de ficheros compartidos y revalidación contra `master`.
- **Complejidad**: Media.
- **Esfuerzo**: 12 h humanas base (14,4 h) · IA 3,8 h base (2,6: 1,2 E2E, 0,6 recorrido, 0,3 CHANGELOG, 0,2 barridos, 0,3 coordinación · 0,5 · 0,7) → **4,6 h** (+ 1,15 h supervisión + 1,0 h pasada NVDA) · confianza Media
- **Previsión IA**: 3,03 M in / 264 k out tok (+ ≈ 40 M de caché) · 26 €
- **Coste**: (14,4 h × 50 €/h) + tokens = **746 €**
- **Impacto / áreas afectadas**: `docs/roadmap/2026-12-09-consola-ux/testing/`, `CHANGELOG.md`, `CHANGELOG.es.md`, `interop/**` si aplica.
- **Dependencias y prerequisitos**: C-01..C-12. Las suites completas en Windows y en `python:3.11-slim`, `test_source_snapshot.py`, `test_context_footprint.py` y el lint final se ejecutan **una vez** para las dos iniciativas, dentro de `memoria-visible` C-08.
- **Riesgos**: E2E que no corre si Chromium está bloqueado en el entorno (`qa-agent`); defectos de UI que solo aparecen en el navegador real (`session-visibility`).
- **Incógnitas / preguntas abiertas**: ninguna.

---

## Comparativa

| # | Característica | Complejidad | Horas (humanas · IA, con margen) | Coste € | Tokens (facturables) | Prioridad | Confianza |
|---|---------------|-------------|-------|---------|--------|-----------|-----------|
| C-01 | U1 resultado en Actividad (P0) | Media-Baja | 9,6 h · 2,8 h | 496 € | 2,01 M | Alta | Media |
| C-02 | U2 Sesiones | Baja | 4,8 h · 1,1 h | 246 € | 0,79 M | Media | Media-Alta |
| C-03 | U3 rótulos y transiciones con plan | Alta | 24,0 h · 8,5 h | 1.248 € | 6,09 M | Media | Media-Baja |
| C-04 | U4 Integraciones | Media | 14,4 h · 4,4 h | 745 € | 3,16 M | Media | Media |
| C-05 | U5 Capacidades | Media | 14,4 h · 4,1 h | 743 € | 2,94 M | Media | Media |
| C-06 | U6 accesibilidad (base común) | Media-Alta | 19,2 h · 6,8 h | 999 € | 4,88 M | Alta | Media-Baja |
| C-07 | U7 errores de sesiones | Baja-Media | 4,8 h · 1,7 h | 250 € | 1,22 M | Media | Media-Alta |
| C-08 | U8 «Cómo empezar» | Baja | 6,0 h · 1,3 h | 307 € | 0,93 M | Baja | Media-Alta |
| C-09 | U9 densidad | Media-Baja | 6,0 h · 1,7 h | 310 € | 1,22 M | Baja | Media |
| C-10 | U10 pie (base común) | Baja | 3,6 h · 0,8 h | 185 € | 0,57 M | Media | Media-Alta |
| C-11 | U11 espera progresiva | Media | 9,6 h · 3,0 h | 497 € | 2,15 M | Baja | Media |
| C-12 | U12 guía ES + EN | Media-Baja | 14,4 h · 3,9 h | 742 € | 2,80 M | Media | Media |
| C-13 | Transversal incremental | Media | 14,4 h · 4,6 h | 746 € | 3,30 M | Alta | Media |
| | **Total** | | **145,2 h · 44,7 h** | **7.514 €** (+ proceso ≈ 2 €) | **32,0 M** | | |

Por prioridad de la spec: **P0** (C-01) 2,8 h IA · 496 €. **P1** (C-02..C-07) 26,6 h IA · 4.231 €, el 60 % de la IA, con C-03 y C-06 como partidas mayores. **P2** (C-08..C-11) 6,8 h · 1.299 €. **Docs y cierre** (C-12, C-13) 8,5 h · 1.488 €.

**Lo compartido con `memoria-visible` (no se cuenta dos veces):**

| Elemento | Dónde se cuenta | Qué cuenta aquí |
|---|---|---|
| E1 frescura, E2 detalle, E5 arranque (`memoria-visible` C-01, C-02, C-05) | `memoria-visible` | Nada. Ninguna característica toca `memory()` ni `knowledge-view.py` |
| Medición de la consola, herramienta y línea base (`memoria-visible` C-03) | `memoria-visible` | Solo la pasada posterior a U11 (0,3 h, en C-11) |
| Base común: contraste, tamaños, ayudante de foco y pie por fuente | **aquí** (C-06, C-10) | Completa. E1/E2 la usan y no deben presupuestarla |
| Workspace de fixture y arnés E2E de la consola | `memoria-visible` (C-01, C-02) | Solo los casos propios (C-13) |
| Guía `docs/guides/console.md`, sección Memoria incluida | **aquí** (C-12) | Completa |
| Suites completas Windows + Linux, lint final, `test_source_snapshot.py`, `test_context_footprint.py`, revalidación | `memoria-visible` C-08 | Solo CHANGELOG propio, barridos de lo tocado y 0,3 h de coordinación (C-13) |

---

## Presupuesto total

| Concepto | Cálculo | Importe |
|----------|---------|---------|
| Desarrollo (humano equivalente, base) | 121 h × 50 €/h | 6.050 € |
| Margen de contingencia | +20 % sobre desarrollo base | 1.210 € |
| Tokens IA (input) | 29,49 M tok × 4,60 €/M | 136 € |
| Tokens IA (output) | 2,56 M tok × 18,40 €/M | 47 € |
| Tokens IA (lectura de caché) | ≈ 384,6 M tok × 0,184 €/M | 71 € |
| Coste de proceso (LES-008) | spec 0,90 € + esta evaluación 0,96 € (medidos, bloques `generacion:`) | ≈ 1,86 € |
| **Total estimado (con margen)** | | **≈ 7.516 €** |

**Lectura correcta (LES-007).** Los 7.260 € de desarrollo son la referencia de horas humanas equivalentes; la ejecución es íntegra por agentes. El desembolso previsto del ciclo agéntico es **≈ 866 €**:

- tokens: ≈ 254 €. De ellos, ≈ 45 € son la revisión con Opus a precio verificado (7,9 h con margen) y ≈ 209 € la parte de Codex, **valorada a precio de Opus solo como referencia** (⚠️ verificar la tarifa de gpt-6.2-sol);
- proceso: ≈ 2 €;
- supervisión: 12,2 h × 50 € = 610 € (11,2 h al 25 % y 1,0 h de pasada con NVDA).

**Método de tokens.** Horas IA con margen × 716.990 tok/h, repartidas 92/8 entre entrada y salida; la lectura de caché se estima en ×12 de los facturables, como en `memoria-visible`. Es una cota razonable, no una medida.

**Plan conjunto.** `memoria-visible` (52,9 h IA · ≈ 964 € agénticos) + `consola-ux` (44,7 h IA · ≈ 866 € agénticos) = **97,6 h IA con margen y ≈ 1.830 € de ciclo agéntico**, sin solapes según la tabla de arriba.

---

## Productividad IA (humano vs. IA)

| KPI | Valor |
|-----|-------|
| Horas humanas estimadas | 145,2 h (121 h base) |
| Horas IA (ejecución) | 44,7 h (37,25 h base) |
| Supervisión humana | 12,2 h (11,2 h + 1,0 h de pasada NVDA) |
| **Horas totales (IA + supervisión)** | **56,9 h** |
| Horas ahorradas | 88,3 h |
| **Ahorro** | **60,8 %** |
| **Multiplicador de productividad** | **×2,55** |
| FTE equivalentes *(opcional)* | 0,55 |

> Horas mostradas **con el margen de contingencia (+20 %)** ya aplicado sobre las horas base (humanas e IA). El multiplicador es moderado porque C-03 (formato compartido) y el foco de C-06 pagan la corrección del 50 %, y porque cada fase reserva tres intentos de revisión. Las horas IA son una estimación aproximada; las humanas, un supuesto sin muestra real en este repo.

---

## Recomendación

- **Veredicto**: **go condicionado**. Condiciones:
  1. **P-05 sin romper versiones anteriores.** Las transiciones nuevas guardan la iniciativa en un índice lateral `hash → slug`, sin añadir campos a la fila v1 que valida `valid_task_transition` (`set(row) == TASK_EVENT_FIELDS`). Un test escribe con el formato v1 sobre un fichero que ya tiene el índice y al revés. Si se prefiere el campo en la fila, primero va una release que solo lo acepte (+1,0 h IA).
  2. **Orden de P-07**: `memoria-visible` C-03 → C-01 (U1) → base común C-06 (CSS y foco) + C-10 → `memoria-visible` C-01 → C-02 → resto → C-12 + cierre conjunto. Las variables de color y el pie no se tocan después de E1/E2.
  3. **CA-22 acotado**: el test fija la lista de selectores de texto auxiliar y el plan reconoce que son 63 reglas (incluidas las 29 de 10 px), con una comprobación de maquetación a 1.000 y 760 px.
  4. **CA-16 con tipo** (P-08) y CA-09/CA-10 leídos con P-05: la resolución por hash solo para registros sin índice.
- **Quick wins** (bajo coste, alto valor): C-01 (el único P0: 2,8 h IA), C-07 (errores con salida, 1,7 h), C-02 (1,1 h) y C-10 (0,8 h, desbloquea E1).
- **Costosas / a valorar**: C-03 (8,5 h, el 19 % de la IA, por el formato compartido) y C-06 (6,8 h, por las 63 reglas y el foco a través del sondeo).
- **Orden sugerido** (fases propuestas al `planner`, dentro del plan conjunto):
  1. **F-a, P0 de Actividad** (tras la línea base de `memoria-visible` C-03): C-01.
  2. **F-b, base común**: C-06 (CSS, tamaños y ayudante de foco; la parte de `console-sessions.js` puede ir aquí o en F-d) + C-10.
  3. *(`memoria-visible` C-01 → C-02.)*
  4. **F-c, Actividad y errores**: C-03 → C-07 → C-11. Toca el servidor y es la fase con más corrección.
  5. **F-d, Sesiones**: C-02 → C-09 (+ resto de C-06), todo en `console-sessions.js`.
  6. **F-e, Integraciones, Capacidades y ayuda**: C-04 → C-05 → C-08, serializadas en `console-context.js`.
  7. **F-f, cierre**: C-12 → C-13, junto con `memoria-visible` C-08.
- **Respecto a `memoria-visible`:** sus fases F2-F5 (por fichero, hook, piloto) no comparten ficheros con esta spec y pueden intercalarse con F-c..F-e. La única espera dura es la base común antes de E1/E2.
- **Fuera de alcance recomendado**: lo que ya lista la spec (panel servido, visor de arranque, sondeo de servicios, SSE). La prueba con una persona nueva (P-09) queda opcional y no se presupuesta.

---

## Riesgos transversales

| Riesgo | Probabilidad | Impacto | Mitigación |
|--------|-------------|---------|------------|
| Bucle de revisión mayor de lo presupuestado (histórico +9 % a +761 % en IA) | Alta | Alto | Corrección del 50 % en datos y estados y del 20 % en UI y prosa; 3 intentos por fase; 0 Critical/Important cierra la fase y los Minor van a deuda |
| P-05 rompe en silencio a los escritores de versiones anteriores (caché instalada, Codex) y se pierden transiciones | Alta si se añade el campo a la fila | Alto | Condición 1: índice lateral y test con versiones mezcladas |
| Las variables de color y los tamaños globales cambian otras vistas, Memoria incluida | Alta | Medio | Base común antes de E1/E2 (condición 2); snapshots revisados en la misma tarea; comprobación a 1.000 y 760 px |
| Conflictos en `console-context.js` y `control-center.css` entre las dos iniciativas | Media | Medio | Un dueño por fichero y fase; tareas serializadas en la misma rama (regla de convivencia de la spec) |
| E2E sin navegador en el entorno, o defectos que solo ve el navegador real | Media | Medio | Pasada real con Playwright antes del cierre (`qa-agent`, `session-visibility`) |
| La pasada con NVDA depende de una persona con Windows y lector de pantalla | Media | Bajo | Tarea manual con fecha en la fase de cierre; si no se hace, CA-31 lo declara «no ejecutado» |
| Medición de Codex degradada (`usage-meter`) | Media | Medio | «No medido» explícito en el ledger y en la retro |
| La spec dice cosas distintas en su cuerpo y en las decisiones confirmadas (P-05, P-08) | Alta | Bajo | El plan toma las decisiones confirmadas y lo dice en sus criterios (condición 4) |

---

## Siguiente paso

Para **ejecutar** lo aprobado, genera el plan detallado con el agente **`planner`**, conjunto con `memoria-visible` y en el orden de P-07. Se proponen para planificar **C-01..C-13** en las fases F-a..F-f, intercaladas con las de la hermana. Las condiciones 1, 3 y 4 pasan a criterios de aceptación de C-03, C-06 y C-05. El `planner` heredará las horas y costes de esta evaluación por característica, mantendrá la partida de corrección y los tres intentos por fase, no volverá a contar lo marcado como compartido y actualizará la fila **Plan** de esta evaluación y el campo `plan:` de la spec al crear el plan. El índice `docs/roadmap/README.md` no se ha tocado (encargo acotado a esta carpeta): hay que añadirle la fila de la iniciativa.

---

## Changelog

| Fecha | Cambio | Autor |
|-------|--------|-------|
| 2026-12-09 | Creación de la evaluación: 13 características (U1..U12 y transversal), sin lo que cubre `memoria-visible`. Go condicionado a P-05 sin romper versiones anteriores, orden de P-07 y CA-22 acotado | evaluator |
