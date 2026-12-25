# Panel de capacidades del plugin

La consola operativa v3 usa un único servidor para proyectos registrados: sesiones/chat nativos, planes y kanban, notas, actividad y memoria. Lee [el recorrido para equipos](guides/dashboard.md) y [el contrato de arranque](../skills/plugin-panel/references/control-center.md). Esta página conserva el generador estático y su servidor informativo `build_panel.py`; el `--serve` de `/plugin-catalog` abre ahora `control_center.py`.

La vista de un plan sondea cada dos segundos. La consola guarda la respuesta ya saneada de `plans/<id>` y `plans/<id>/tasks/<T-XX>` con la firma de su `tasks.md` (mtime, tamaño y hash del contenido): un sondeo sin cambios solo recalcula esa firma (lee el fichero para el hash) y no vuelve a proyectar el ledger; una respuesta solo se guarda si la firma sigue igual tras proyectar, y un error transitorio de lectura no se guarda. Un cambio, también una escritura atómica por renombrado con el mismo tamaño y mtime, invalida la entrada. Sin firma no se guarda nada. La caché está acotada a 128 respuestas y 4 MiB, y cada entrada caduca a los 60 s.


[English](en/PLUGIN-PANEL.md) · **Español**

El comando `/plugin-catalog` usa plugin-panel para mostrar agentes, skills,
comandos, tools declaradas y hooks globales. La búsqueda y los filtros funcionan
en el panel servido y, con `--with-catalog`, también en la copia exportada. El modo servido añade progreso, consulta local de memoria y señales recientes de actividad opt-in. La
cartera (evaluaciones y presupuestos) se presenta en la página Iniciativas; sus datos los calcula roadmap-dashboard.

Los hooks se agrupan por **runtime y evento**, con una tarjeta por grupo.
`PostToolUse` conserva tres handlers en cada runtime. El contador HTML mide
grupos; el JSON conserva una entrada por handler, `counts.hooks` cuenta acciones
y `hook_group_count` cuenta grupos. `--runtime` selecciona las fuentes de hooks
y extensiones; `all` compara los tres entornos. El filtro HTML de runtime afecta
solo a los hooks, sin ocultar otras capacidades del bundle.

Cada acción tiene ID estable, fuente y localizador, canal nativo, función pública,
activación y comportamiento. Claude lee `hooks/hooks.json`; Codex lee
`interop/codex/hooks.json`. OpenCode lee un JSON estricto acotado entre marcadores
en `hooks/opencode-plugin.js`: ese catálogo gobierna el adapter y no se importa
como código JavaScript. `hook_sources` describe cada fuente como declarada,
ausente o inválida; una fuente fallida no se sustituye por otro runtime.

El catálogo OpenCode conserva seis bindings y ocho acciones. `ActivityObserved`
identifica la captura informativa `agent-activity`, con supervisión declarada de
2500 ms; el lector exige sus eventos terminales y inputs de idle exactos. La fila
es una declaración del adapter, no prueba de opt-in, carga o ejecución efectiva.

El timeout de Claude/Codex tiene unidad segundos y procedencia de registro.
OpenCode muestra milisegundos de supervisión del adapter; su captura por stream
de idle/ejecución no es un hook de teardown nativo. Presupuesto declarado,
ausente e inválido son estados distintos; no se inventa un valor predeterminado.
La guardia identifica sus roles mediante el mapa central del bundle; configuración,
carga y ejecución son evidencias distintas. `load_status` y `execution_status`
permanecen `unknown` en este catálogo estático.

Los nombres y funciones informativas se extraen de las cabeceras públicas
`panel-title` y `panel-description` del handler reconocido. El panel excluye los
comandos completos y no ejecuta scripts, hooks ni diagnósticos. Los enlaces de
acción restauran filtros y foco; Fuentes permanece accesible en móvil.

En un checkout:

```powershell
python skills/plugin-panel/scripts/build_panel.py --project . --export panel
python skills/plugin-panel/scripts/build_panel.py --project . --export panel --with-catalog
python skills/plugin-panel/scripts/build_panel.py --json
```

`--export <carpeta>` escribe solo lo que se puede compartir, con un menú de cuatro entradas como mucho: Inicio
siempre; Iniciativas si las hay; Plan si alguna tiene tareas o plan, y Memoria si hay algo en ella. Una página sin
datos no se escribe ni se enlaza. «Agentes en vivo» no sale nunca, porque una copia no puede tenerlos. El catálogo
sale con `--with-catalog` y el diagnóstico con `--diagnostics-report <informe.json>`; los dos se abren desde Inicio,
sin ocupar el menú. La copia lleva los `assets/` que sus páginas usan, `vendor/chart.js/` (con su licencia
y su procedencia) si alguna tiene gráficos y un `export-manifest.json` con cada fichero propio y su SHA-256.

**Exportar otra vez sobre la misma carpeta.** Es del panel lo que lista el `export-manifest.json` anterior con el
SHA-256 que se escribió. Eso, y nada más, se borra cuando ya no forma parte de la copia: así se retiran las páginas de
una versión anterior o el catálogo si dejas de pedirlo. Si un fichero de esa lista ha cambiado desde entonces, o no se
puede borrar (por ejemplo, porque está abierto en otro programa), se conserva sin enlazar y sale un aviso con su nombre
y el motivo. Sigue en el manifiesto como retirado y la próxima exportación lo intenta de nuevo. Lo que no está en la
lista no se toca.

La carpeta se abre con `file://` y no hace peticiones de red. Solo se sobrescribe un
HTML con la marca del panel o un fichero del manifiesto con el hash que se escribió; un
fichero ajeno con el mismo nombre aborta la exportación con código 2 sin escribir nada.
Rutas del proyecto y del home, nombre de usuario y correos salen como `.`, `~`,
`<usuario>` y `<correo>`. Si Chart.js no coincide con su huella, las páginas muestran
solo las tablas. `--json` no cambia.

En una instalación, localiza la skill en las raíces del runtime. El script
identifica el bundle por su propia ubicación. `--root <bundle>` permite inspeccionar
otro catálogo; no importa código del catálogo inspeccionado. Python nativo funciona
en Windows; no necesita WSL, Tkinter o paquetes Python adicionales. La
exportación autónoma no necesita servidor.

## Panel multi-página: dos modos

Un solo comando (`/plugin-catalog`; `/roadmap-status` lo invoca para la cartera) produce
el panel en dos modos. El servido tiene las siete páginas; la copia exportada, solo las que se indican:

| Página | Archivo | Qué muestra |
|---|---|---|
| Inicio | `index.html` | Lo que necesita tu atención y, en modo servido, progreso del ledger y actividad reciente |
| Iniciativas | `iniciativas.html` | Cartera de `docs/roadmap/` (estado, presupuesto); es la página de aterrizaje de `/roadmap-status` |
| Plan | `plan.html` (índice) y `plan-<id16>.html` | Kanban de tareas por iniciativa, gráficos y burndown; en modo servido, la revisión del plan desde el panel |
| Agentes en vivo | `agentes.html` | Runs, línea de tiempo y señales recientes de actividad. Solo servido; opt-in |
| Memoria | `memoria.html` | En la copia, solo si hay memoria. Entradas, bandeja del curador, línea de tiempo, relaciones, backends y journal; consulta local (servido; bajo demanda) |
| Catálogo | `catalogo.html` | En la copia, solo con `--with-catalog`. Agentes, skills, comandos, tools y hooks |
| Diagnóstico | `diagnostico.html` | En la copia, solo con `--diagnostics-report`. Informe de doctor importado, con fecha y alcance |

- **Exportado** (`--export <carpeta>`): ficheros estáticos que se abren con `file://`; sin
  servidor ni peticiones de red.
  CSP por `<meta>`: `default-src 'none'`, `script-src 'self' file:`, `style-src 'self'
  'unsafe-inline'`, `img-src data:`. La revisión de planes nunca se abre desde aquí.
- **Servido** (`--serve`, solo 127.0.0.1): las siete páginas y los scripts vivos
  (`panel-live.js`, `panel-memory.js`, `panel-activity.js`, `panel-review.js`). CSP por cabecera
  con nonce y `connect-src 'self'`; sin CDN. Las rutas `api/*` mantienen su forma.

Las gráficas usan **Chart.js 4.5.1 (MIT) vendorizado** en `assets/vendor/chart.js/`, sin
modificar: extraído una sola vez del tarball oficial de npm con su integridad verificada;
`PROVENANCE.json` guarda versión, SHA-256 y licencia, y nada lo descarga al generar ni al
abrir. Si el fichero no coincide con su huella, las páginas muestran solo las tablas.
Solo lo cargan las páginas con gráficos: Iniciativas, la de cada plan, Memoria y Catálogo.
`roadmap-dashboard` ya no genera HTML: calcula los datos de cartera (`dashboard.md`, `--json`,
`--metrics-md`) y el panel los presenta (relación en `agents/ROLES.md`). La instalación copia
`skills/plugin-panel/assets/` entero, `vendor/` incluido.

## Inicio, Iniciativas y Plan (fase 2 del rediseño)

Las tres páginas leen el roadmap con proyecciones de **solo lectura** y no recalculan
cifras que ya tengan dueño: `roadmap-dashboard` (`scan` + `vista_json`) da la cartera,
con los recuentos de tareas y la situación de cada iniciativa; `progress-report.py` da la fase en
curso y `agent-kits/shared/ledger-view.py` lo que dice el ledger de cada tarea. `skills/plugin-panel/scripts/panel_data.py` solo las proyecta y es
también el dueño de la proyección pública: el saneador único (`_scrubbed`, `_scrub_memoria`,
`_scrub_history`), los cuerpos acotados a 64 KiB, el progreso y las rutas de datos del panel servido,
que usan igual el servidor, la copia exportada y la consola. `serve_panel.py` queda como transporte
HTTP y revisión de plan.
Un dato ausente es `null` y se dice («sin datos»); nunca se pinta como 0.

| Página | Qué muestra | API servida |
|---|---|---|
| Inicio | «Necesita tu atención»: una lista ordenada con el motivo y un enlace al sitio exacto (reglas más abajo) | `api/cartera` |
| Iniciativas | Kanban de solo lectura con las iniciativas abiertas, por estado de spec, y sus alertas en texto; las cerradas y canceladas van en un desplegable que se abre con teclado. Buscar o filtrar por situación mira en las dos partes y despliega las cerradas si alguna coincide. Gráfico de horas con su tabla plegada. El coste estimado del trabajo y el de generar los documentos van en líneas separadas. La tarjeta con registro de tareas o plan es un enlace a `plan-<id16>.html` | `api/cartera` |
| Plan (`plan-<id16>.html`) | Kanban de las tareas del ledger con las cinco columnas del vocabulario (`borrador`, `en-progreso`, `en-revision`, `completado`, `cancelado`) y una franja «Estado no reconocido» con el literal; detalle de tarea; gráficos de avance y horas por fase y burndown | `api/plan-<id16>`, `api/plan-<id16>-<T-XX>` |

- **Necesita tu atención**: las reglas están solo en `skills/plugin-panel/scripts/panel_attention.py`, que usan el
  panel exportado, el servido y la consola; el JavaScript solo pinta. El orden es fijo:
  1. Sesión de la consola que espera tu respuesta (antes la que más lleva esperando).
  2. Tarea abierta con el campo `Bloqueada` (antes la fecha más antigua; las que no tienen fecha, al final).
  3. Tarea abierta con tres rondas de revisión o más, contadas desde la última limpia o el último OK
     citado, y un hallazgo Critical o Important sin cerrar. La revisión en marcha no cuenta hasta su veredicto.
  4. Iniciativa con más de un 50 % de horas reales sobre las estimadas; sin las dos medidas no hay fila.
  5. Spec en borrador o evaluación en revisión, si aún no ha empezado ninguna tarea.

  A igualdad va antes la iniciativa más nueva. Las cerradas y canceladas no generan filas y salen 20 como mucho,
  con el total. «Nada pendiente de ti» solo aparece si se ha leído todo lo que aplica y la lectura es la última: si una
  iniciativa abierta no se pudo leer o tiene un estado que no se reconoce, si hay más de 128 carpetas (las demás
  cuentan como sin mirar, se llamen como se llamen) o si falló la última lectura, la página lo dice en su lugar. Las cerradas que no caben en la lista no
  cuentan como pendientes de leer. Si la consola no puede actualizar, conserva las filas y solo cambia la frase. Las sesiones solo existen en la consola, y las abiertas en otras aplicaciones no informan de si esperan.
- **Lo ausente se dice una vez**: una tarjeta solo lleva las líneas que tienen dato. Un resumen encima del
  kanban cuenta, de todas las iniciativas, cuántas no tienen tareas, plan, fecha, horas o coste, y dice que
  no son ceros. «Sin estimación» solo avisa en las abiertas. Un ledger ilegible o fuera de tope sí se dice en su tarjeta.
- **`api/cartera`**: iniciativas de `docs/roadmap/` (lee hasta 4.096 nombres, los ordena de la más nueva a la más antigua y recorre como mucho 128 carpetas;
  todas las demás se cuentan en `recorte.sin_mirar` sin abrirlas: el tipo lo da el listado, los ficheros sueltos no cuentan y el nombre no decide nada; el progreso recorre hasta 1.024 carpetas y para a las 64 filas; 64 filas, respuesta
  ≤ 64 KiB). La situación se conoce de todas las carpetas recorridas. En las 64 filas entran primero las abiertas, y toda
  abierta con tareas o plan tiene su página aunque no quepa. `recorte` cuenta lo que queda fuera (`cerradas`, `abiertas`,
  `sin_mirar`) y trae la frase que enseñan las pantallas que listan iniciativas. Los datos sensibles se ocultan antes de
  recortar los textos, y el tamaño se mide al final: si no cabe, salen filas de la lista y se dice cuántas. Una
  iniciativa con un contenido que no se puede leer sale como «sin datos» y no afecta a las demás. Cada iniciativa cae en UNA categoría de spec: los cuatro estados, `ilegible`,
  `sin_spec` (vía rápida) o `no_reconocido` (con su literal). El coste estimado se muestra
  como lo escribe `evaluation.md`; solo se suma si es una cifra única. Un paréntesis
  no se lo impide si sus cantidades suman esa cifra, con su margen y salvo el redondeo («X h base» sin porcentaje
  lleva el 20 %), o si es el valor anterior («antes 48 h»); con cualquier otro texto, rango, cálculo o alternativa no se suma.
- **Sin medir no es cero, y dos costes no se comparan**: un «0 / 40h» sin más es la plantilla del ledger
  y sale como «sin datos»; un cero real se anota con su procedencia («0 (medido) / 40h»). El coste estimado
  es el del trabajo humano y el medido es el de generar los documentos: no hay bloque ni gráfico que los
  enfrente.
- **Mismas cifras en el panel exportado, el servido y la consola**: las tareas canceladas no cuentan
  ni como pendientes ni en el avance. Cada iniciativa trae su `situacion` (`cerrada`, `activa`,
  `por_preparar`, `cancelada` o `sin_datos`), que sale de sus artefactos y de los estados de sus tareas:
  una iniciativa cerrada sale como cerrada aunque su ledger pase de 256 KiB y sus tareas no se cuenten.
  Si el progreso no puede leer entero un ledger, su fila sale sin cifras (`fuente: sin_lectura`): la
  tabla de resumen de la cabecera no las sustituye.
- **Hallazgos abiertos**: de cada tarea cuenta su última ronda de revisión registrada y completa (con
  veredicto y lentes corridas): lo que esa ronda no repite está cerrado. Siguen abiertos los pendientes de
  esa ronda y los anotados después; una tabla escrita a mano añade hallazgos, pero no cierra los
  anteriores. Un hallazgo cuya tarea no existe en el ledger cuenta, y el que afecta a varias tareas cuenta
  una vez mientras siga abierto en alguna. Es solo lo que se muestra: cerrar una tarea sigue exigiendo un
  veredicto limpio.
- **Plan por id16**: `<id16>` son 16 hex del inventario de planes que el servidor publica;
  el navegador nunca envía una ruta. Una tarea trae horas IA reales y estimadas con su procedencia
  (`medido`/`estimado`), supervisión y humanas, criterios con su casilla, la `Verificación` y su
  salida, dependencias, la última revisión con sus gaps abiertos y la marca «archivado»
  (solo el enlace a `execution-history.md`; su contenido no se lee). El detalle se abre
  con clic o Enter, se anuncia en una región `aria-live` y Escape lo cierra devolviendo el foco.
- **Gráficos**: avance por fase = completadas/total sin las canceladas; horas por fase =
  suma de lo presente, «sin datos» si ninguna tarea trae el dato, con «(medido)», «(estimado)»
  o «(medido y estimado)». El **burndown** parte de las tareas no canceladas menos las cerradas
  hasta cada fecha, con solo las fechas de cierre reales; sin ninguna completada dice
  «Sin datos: ninguna tarea completada todavía».
- **Actualización viva** (servido): el Plan se relee cada cinco segundos con las reglas del
  sondeo de Progreso (una petición activa, pausa con la pestaña oculta, plazo de cuatro segundos);
  las tarjetas con la misma fila conservan su nodo y el foco. La fecha de lectura va en una
  región no viva para no anunciar cada ciclo. Un fallo conserva la vista con aviso.
- **Exportado**: lo mismo desde el JSON incrustado en `panel-data` (claves `plan` y `detalles`),
  sin peticiones; los datos vivos se declaran ausentes.

### Campo `Bloqueada` del ledger

`- **Bloqueada**: AAAA-MM-DD · <motivo> · <quién la desbloquea>` es un campo opcional de una tarea abierta;
no es un estado. Sale en la tarjeta y en la ficha del Plan (exportado, servido y consola) y en la línea de
progreso. En una tarea `completado` o `cancelado` se ignora. Lo analiza solo `ledger-lint.py`: un campo mal
escrito da un aviso, no cierra ninguna puerta y se enseña tal como está, para que el bloqueo no se pierda.
La ficha enseña también las `Notas` y las dependencias de la tarea. En el panel y en la consola, el motivo, el
responsable y las notas pasan por el saneador único (secretos, rutas, usuario y correos) y se pintan como texto,
nunca como HTML. La línea de progreso solo oculta los secretos: rutas y correos salen como estén en el ledger.
En todos los sitios se oculta antes de recortar.

### Campo `Cerrada` del ledger

`- **Cerrada**: AAAA-MM-DD` es un campo opcional con la fecha real de cierre. `ledger-write.py`
lo registra si `verdict limpio` o `reconcile` completan la tarea. `ledger-lint.py` exige fecha real (vacío, mal
formada o imposible → incoherencia) y no anterior a `creado:` ni a la fila `| **Fecha** |`.
`ledger-view.py` publica `cerrada` (válida) y `cerrada_invalida` (el texto), y el burndown
solo usa la primera. `task-brief.py` no lo pasa al subagente. Como `Changelog`, es
metadato del ledger, no criterio de aceptación.

### `ledger-view.py`

```powershell
python agent-kits/shared/ledger-view.py docs/roadmap/<fecha>-<slug> --json
```

Proyección pura de un `tasks.md` (carpeta o fichero): fases, tareas, estado (del vocabulario o
`literal` si no casa), horas, criterios, descripción, verificación, dependencias, `archivado`,
`cerrada`, `bloqueo`, `notas`, `revision` y `gaps`. `revision` nombra la ronda que dejó el último hallazgo
abierto y, sin ninguno, la última del ledger que cita la tarea: manda su posición, no el número de intento. No valida (es de `ledger-lint.py`), no resume (es de
`progress-report.py`) y reutiliza sus parsers. `status`: `ok`, `fuera_de_tope` (> 256 KiB, sin
cifras), `ilegible`, `sin_ledger`, `sin_tareas` o `sin_lectura`. Exit 0 con ruta utilizable, 2 por uso incorrecto.

## Memoria, Catálogo y Diagnóstico (fase 4 del rediseño)

Las tres páginas son de **solo lectura** y no recalculan lo que ya tiene dueño. Un dato que la
fuente no trae se muestra «sin datos»; nunca se pinta como 0 ni se infiere de `mtime`.

| Página | Qué muestra | API servida |
|---|---|---|
| Memoria | Entradas por tipo (ADR, gotcha, lección) y estado (`aceptada`, `propuesta`, `obsoleta`) con gráfico y tabla, filtrables por área con teclado; bandeja del curador; línea de tiempo con sucesores y «vigente»; relaciones de UNA entrada; publicado por backend; sesiones recientes del journal; y la consulta explícita de siempre | `api/memoria` (GET) y `api/memory` (POST, sin cambios) |
| Catálogo | Filtros combinables por tipo, **origen** y runtime, con conteos que cambian con ellos; operables con teclado | ninguna (solo cliente) |
| Diagnóstico | Una fila por comprobación con veredicto ✅/⚠️/❌ también en texto, fecha y alcance del informe, y un resumen con el número de cada veredicto | ninguna (informe explícito) |

- **`api/memoria`** (GET, ≤ 64 KiB, caché de 10 s): proyección de `knowledge-view.py` (`snapshot`) y
  `knowledge-find.py` (corpus, sucesión y relaciones), más la bandeja, los backends y el journal.
  Si no cabe, recorta `entradas` por el final, mantiene los conteos del corpus entero y lo declara
  (`recortado`, `status: partial`, `output_budget`). Todo texto se redacta antes de recortar y
  pasa por el saneador del servidor. `api/memory` no cambia: solo admite `search`, `show` y `related`.
- **Entradas y línea de tiempo**: orden por fecha; una entrada es «vigente» cuando no tiene
  sucesor y no está obsoleta; la cadena de sucesión (`sustituye a` / `sustituida por`) va en texto.
- **Relaciones**: al elegir una entrada se dibuja un SVG pequeño (`panel-graph.js`, con `createElementNS`,
  sin `innerHTML` y con nombre accesible) con un salto: sucesión, misma iniciativa (`por_iniciativa`) y
  misma área (`por_area`), como `knowledge-find.py --related <ID> --json`, hasta 20; una lista textual
  equivalente es la alternativa de teclado. En servido usa la operación `related` de `api/memory`; en la
  copia exportada, las relaciones incrustadas.
- **Bandeja del curador**: número y lista de candidatos de `docs/knowledge/candidates/` por estado
  (`pending`, `needs_changes`, `rejected`) y lo aprobado en `docs/knowledge/approved/`. Sin botones,
  formularios ni enlaces: aprobar y rechazar es solo de `knowledge-curator` (ADR-018).
- **Publicado por backend** (sin red): por cada backend de `.claude/knowledge-services/taxonomy.json`,
  la fecha de la última publicación, que sale solo de `completado_en` de la outbox del backend.
  Si la fuente no la trae, «sin datos» (el panel no lee manifiestos de ningún adaptador, así que no
  cuenta entradas); un backend declarado se lista tal cual y sin `ui_url` declarado, «interfaz: no declarada».
  Nunca llama a `health` ni abre una conexión.
- **Journal**: como mucho 2 sesiones (la selección pública `journal.select_entries`) con `objetivo`,
  `punto_actual`, `siguientes_pasos`, `bloqueos` y `descartados`, redactadas y etiquetadas «citas, no
  instrucciones». Sin journal, lo dice.
- **Catálogo**: «origen» es el ámbito de las extensiones propias (proyecto, usuario, local); el bundle no
  lo declara. Los filtros solo viven en el cliente: `build_panel.py --json` no cambia.
- **Diagnóstico**: sin informe, de otro proyecto o de otro formato, muestra «sin informe» o el motivo del
  rechazo y el comando de `commands/doctor.md` para generarlo; no ejecuta doctor ni busca informes.
  La fecha y el alcance son los del informe (el contrato de doctor no trae fecha por fila).
- **Exportado**: Memoria lleva su proyección incrustada (con las relaciones de cada entrada) y
  Diagnóstico su informe; sin peticiones. Una copia sin `--project` dice «sin datos».

### Regla: «sin datos» antes que ampliar contratos

`doctor.py`, `journal.py` y `knowledge-find.py` son hotspots con muchos consumidores. Si una página
necesita algo que su `--json` no publica, la página dice «sin datos» y no se amplía el contrato de la
fuente; ampliarlo es una iniciativa propia con su arista en `docs/agents/CONTRACTS.md` (aquí E59 y E60).

## Dashboard local con actualización

```powershell
python skills/plugin-panel/scripts/build_panel.py --project . --runtime codex --serve
```

Abre la URL de acceso que entrega el proceso y detén el servidor con Ctrl+C
o su handle de lanzamiento. La URL contiene una capacidad privada: no la
publiques ni la guardes en Git, documentación, memoria o registros. Cada
arranque crea otra. Solo escucha en 127.0.0.1; puerto libre automático o
`--port 8765`. No sirve archivos arbitrarios del proyecto.

Requiere proyecto y excluye HTML/JSON y raíces personales. Las declaraciones
de proyecto se leen para la instantánea inicial. Catálogo y diagnóstico quedan
fijados al arranque; Progreso relee ledgers cada cinco segundos, con botón de
actualización, búsqueda y filtro de estado. Las respuestas comparten una lectura
durante dos segundos; pasado ese tiempo solo se comprueba la firma de los ledgers (un `lstat` de
`tasks.md`, `spec.md` y `evaluation.md` por carpeta) y, si cambió, el recálculo va en segundo plano mientras se sirve la versión anterior: un
progreso lento no retiene esa ni ninguna otra petición. La pestaña oculta suspende peticiones; cada consulta vence
a los cuatro segundos. Un fallo conserva la vista y su fecha anterior con aviso.

El parser canónico calcula conteos y fase desde `tasks.md`. Fecha de lectura y
SHA-256 identifican texto UTF-8 sin BOM, incluyendo saltos de línea; no autentican
al autor ni demuestran ejecución de agentes. La actualización de Progreso no consulta journal, usage-meter, memoria o
backends, ni escribe estados. Memoria se consulta solo por una acción explícita.

La lectura rechaza redirecciones y cambios durante el acceso. Límites: hasta 4.096
nombres ordenados de la más nueva a la más antigua (por encima, se ordena el prefijo que
devuelve el sistema de ficheros y la lectura queda incompleta), 128 carpetas recorridas,
256 KiB por ledger y 8 MiB acumulados (de lo que no cabe solo se lee el estado, en una cabecera de 16 KiB, y la
fila sale sin cifras), 64 iniciativas, ocho tareas visibles
por iniciativa y 64 KiB JSON. Lectura incompleta, ledger ilegible, estado
desconocido o recorte se indican como parciales. Texto redactado y acotado;
sin cuerpos, verificaciones libres o rutas absolutas.

Página/API requieren capacidad y Host exacto; Origin, si aparece, debe ser el
propio. Rechaza cross-site, query y rutas libres; admite POST solo para la
consulta local de memoria y la revisión de planes (la fija de `--review-initiative` o la de
`--review-panel`). Es la única excepción a la solo lectura: la revisión sólo escribe sus
propios recibos y comentarios locales; el navegador nunca abre la puerta `plan-ok`. Sin cookies
ni logs de acceso; CSP con nonce, conexión al mismo origen, no-store, no-referrer
y marcos prohibidos. La capacidad no aísla frente a procesos del mismo usuario.
Consumir una decisión de plan requiere el CLI común y el workflow autorizado.
Publicar/reconstruir memoria conserva sus consumidores y pruebas.

### Medir la consola operativa

Desde la raíz del repositorio, ejecuta con Python 3.11 o posterior:

```bash
python skills/plugin-panel/scripts/console_measure.py --runs 3 --json
```

La herramienta arranca `control_center.py` en `127.0.0.1`, con un puerto libre
automático y un fixture que se elimina al terminar. `--port` fija el puerto.
`--workspace` acepta un directorio existente dentro del temporal del sistema y
crea el fixture en una carpeta nueva. La pasada completa sale con código `0`.
Si una vista falla o el cambio no aparece, sale con `1`. Si el puerto está
ocupado o el directorio no es temporal, sale con `2`.

Cada repetición comprueba que la respuesta muestra el cambio del ledger en
Inicio y Plan, la transición registrada en Actividad y un nuevo resumen del
journal en Memoria. Para Memoria intercala pasadas con el TTL habitual de 10 s
y con TTL cero, con el mismo lector asíncrono. El JSON declara el sondeo de 2 s
por separado y da mediana, p95 por rango más próximo y máximo del tiempo desde
el cambio hasta la primera respuesta que lo contiene. El intervalo condiciona
cuándo se observa el cambio. La herramienta extrapola a un minuto las peticiones
y los bytes del cuerpo HTTP de un sondeo en reposo por repetición y por vista.

## Agentes en vivo (fase 3 del rediseño)

Solo en servido y solo con `sesion.actividad: true` (ver [`observability.md`](observability.md),
«Agentes en vivo»). La página `agentes.html` conserva arriba las señales recientes del snapshot vivo
(sección siguiente) y añade, con `assets/page-agentes.js`:

- **Runs de agentes**: una fila por run de las últimas 24 h, la más reciente primero: runtime, rol (o
  «sesión»; en Codex «sesión (Codex agrupa por sesión)»), inicio, duración, última herramienta y estado. Los
  estados son `en curso` (señal de hace menos de 60 s), `sin señal reciente` (más de 60 s; la duración se
  congela en la última señal) y `respuesta terminada` (solo si se observó el fin del subagente). Nunca
  «terminado» ni «muerto» inferidos.
- **Línea de tiempo** de un run al abrirlo: por evento, hora, herramienta, resumen redactado del argumento,
  `tarea: <slug>/T-XX` o `tarea: sin atribuir`, duración (o «sin datos») y resultado (`ok`/`error`/«sin datos»).
  Son los últimos 150 eventos del run; si hay más, «Historial recortado a los últimos N eventos».
- **Declaraciones permanentes**: qué aporta y qué no cada runtime (Codex no identifica el subagente en eventos
  de herramienta; OpenCode sin duración; un adaptador sin el binding de herramientas no emite eventos), «captura
  informativa: puede tener huecos» y «orden de recepción, no de ejecución».
- **Captura desactivada**: «Actividad desactivada» y cómo activarla; sin historial, «Aún no hay actividad
  registrada»; un historial dañado, «Historial no disponible (`<motivo>`)», sin nada parcial.

Inicio añade **Actividad reciente** (los 10 últimos eventos: quién, runtime, herramienta, tarea y hace cuánto)
con enlace a Agentes en vivo; en la copia exportada dice que la actividad solo existe en el panel servido.

APIs (GET, misma capacidad y guardias Host/Origin que el resto, sin `?` en la ruta, ≤ 64 KiB, refresco de 5 s
desde la página):

| Ruta | Devuelve |
|---|---|
| `api/actividad-runs` | `runs` (con `key16`, nunca la clave completa), `recientes`, `eventos`, `recortado`, `descartados_por_tamano`; con la captura desactivada, `status: unavailable`, `reason` y `activar` |
| `api/actividad-run-<key16>` | la línea de tiempo de un run (`eventos`, `recortado`, `recortado_historial`); `key16` desconocido o que casa con dos runs → 404 |

Las dos leen `agent-activity-store.history` (sin cerrojo, sin inicializar ni reparar) y proyectan con
`panel_data.actividad_runs`/`actividad_run`; el texto mostrado pasa por el saneador único del panel. Si el
contenido no cabe en 64 KiB se sueltan los eventos más antiguos y se cuentan en `recortado`. `api/activity` no
cambia. El panel nunca borra el historial: para borrarlo, borra a mano `.claude/agent-activity/`.

## Señales recientes de actividad

En el modo `--serve`, Actividad está separada de Progreso. Su lectura no inicia
agentes ni convierte estados del ledger en presencia real. El productor común
`agent-kits/shared/agent-activity-store.py` sólo persiste metadatos cerrados; el
lector usa su `snapshot(project)` y la proyección pura `agent-activity.py`.

La captura requiere el opt-in booleano `sesion.actividad: true` en el
`.claude/dev.json` del proyecto. Ausencia o `false` la desactiva. Para activarla
manualmente, combina esta clave con la configuración existente, sin sustituirla:

```json
{"sesion": {"actividad": true}}
```

Abrir el panel o ejecutar setup no crea ni activa esa configuración. El productor
es dueño de `.claude/agent-activity/` y crea primero su `.gitignore` con `*` y salto
de línea para excluir los archivos nuevos de ese estado local de Git. El lector
no crea, bloquea, purga, migra ni recupera estado; un directorio ajeno, parcial o
inválido queda indisponible, sin adoptarlo. La regla de ignore no retira archivos
ya rastreados de Git.

Hay hasta 64 observaciones. El snapshot JSON y la respuesta HTTP tienen cada
uno un límite de 64 KiB. `complete` describe la validación de ese snapshot;
`collection_complete: false` permanece visible: no representa todas las sesiones
o agentes. Las tarjetas muestran runtime/rol declarados, fuente, estado y fecha;
las claves seudónimas quedan internas. No se conservan prompts, transcripciones,
argumentos de herramientas ni rutas crudas del consumidor en este estado.

| Estado | Qué describe |
|---|---|
| `recent_start` | Señal reciente de inicio |
| `recent_response_end` | Fin reciente de una respuesta |
| `recent_execution_end` | Fin reciente de una ejecución |
| `recent_idle` | Señal reciente de inactividad de sesión |
| `unknown` | Señal caducada, reloj futuro o frescura desconocida |

Una señal no demuestra un proceso vivo, destrucción de agente, identidad
autenticada ni cobertura completa. La frescura caduca a los 60 segundos. La UI
acumula edad monotónica desde la recepción y la compara con la edad anunciada;
refrescar el mismo evento/revisión no la rejuvenece. Un fallo HTTP conserva vista
y fecha, pero las señales siguen caducando. Una fecha futura queda desconocida.

`GET api/activity` usa la misma capacidad y guardias Host/Origin del servidor;
es sólo lectura, con respuesta acotada y sin ruta libre. POST conserva el rechazo
405 existente. Hay una petición activa, timeout de cuatro segundos y polling
cada cinco segundos después de resolverla. Ocultar la pestaña aborta y pausa;
al volver, la vista aplica caducidad antes de consultar. El HTML estático explica
que no hay servicio de señales. Si falta el JS de actividad, sólo esa sección
queda indisponible; las otras vistas conservan su comportamiento.

El export «solo skills» necesita referencias explícitas a
`agent-kits/shared/agent-activity-store.py`, `agent-kits/shared/agent-activity.py`,
`agent-kits/shared/local-state.py` y `agent-kits/shared/local-read.py` en la skill.
El productor `capture` también lee el mapa central
`agent-kits/shared/native-roles.json`: se declara explícitamente para que el
paquete incluya el JSON, aunque la lectura `snapshot` no lo usa.
Ese paquete no registra hooks nativos; incluir helpers y mapa no demuestra captura.
La proyección/HTTP/DOM tienen pruebas focales; interacción real de navegador,
carga de hooks y aceptación nativa requieren su propia evidencia.

Referencias oficiales consultadas el **2026-10-10**:

- [Claude Code: SubagentStart/SubagentStop](https://code.claude.com/docs/en/hooks): señales de subagente; el fin de respuesta no acredita destrucción.
- [Codex: hooks](https://developers.openai.com/codex/hooks/): eventos y payload nativo de subagentes; la documentación no acredita su carga en esta sesión.
- [OpenCode V2.0.12: cierre de ejecución](https://github.com/anomalyco/opencode/blob/2670273ff17da96f85c5826ced57aa1b368754fa/packages/core/src/session/execution.ts#L118-L150): emite un terminal `session.execution.succeeded/failed/interrupted`; su [proyector](https://github.com/anomalyco/opencode/blob/2670273ff17da96f85c5826ced57aa1b368754fa/packages/core/src/session/projector.ts#L403-L434) deriva idle/outcome desde ese evento.
  La captura conserva `execution_finished`, sin convertirlo en una observación independiente `session_idle` ni en teardown. `session.idle`/`session.status` siguen como inputs de compatibilidad, sin afirmar emisión por esta versión.
  La aceptación nativa requiere su propia evidencia y correlación exacta; la lectura del contrato no acredita captura completa.

## Revisar planes desde el panel (`--review-panel`)

Además de la revisión de una iniciativa fija (sección siguiente), el panel servido puede abrir
la revisión del plan de **cualquier** iniciativa desde su página Plan:

```powershell
python skills/plugin-panel/scripts/build_panel.py --serve --project . --review-panel --review-state-root ./.claude/plan-review
```

`--review-panel` exige `--serve`, `--project` explícito y `--review-state-root`; se combina con
`--review-initiative` (que conserva su pantalla heredada). Sin `--review-panel`, la página Plan
no muestra botón y explica en una frase cómo activarlo; el HTML exportado nunca lleva controles
de revisión ni `fetch` de escritura.

| Ruta | Método | Qué hace |
|---|---|---|
| `api/review-summary` | GET | Estado de revisión de todas las iniciativas (operación `plan-review.py summary`), por `initiative_id` id16, sin rutas ni `review_id`; caché de 5 s |
| `api/review/<id64>/original` | POST | Texto exacto de un plan pendiente y el recibo que exige aprobarlo; solo a petición, sin sanear y sin guardarse |
| `api/review-current/<id16>` | GET | Registra para el navegador la revisión principal de UNA iniciativa; responde `review_id`, `estado`, `version_ordinal`, `gate_key` y `escritura` |
| `api/review-open/<id16>` | POST | Abre la revisión con la puerta `requested-review`; responde compacto (`review_id`, `escritura`); la vista llega por `api/review/<id64>/view` |

Los id16 salen de listar `docs/roadmap` (carpeta válida con `improvement-plan.md`; una colisión
deja la iniciativa fuera). Un id16 desconocido da 404 antes de leer el cuerpo; el navegador nunca
envía una ruta ni un nombre de fichero. Un proceso registra como máximo 128 revisiones: el
exceso responde 429 con «demasiadas revisiones abiertas en este proceso». Una revisión con otra
puerta (p. ej. `plan-ok` abierta por `/dev-cycle`) se muestra con `escritura: false`.

**`plan-review.py summary`** (solo lectura: sin cerrojo, sin fsync, sin escrituras). Recibe por stdin
una lista de iniciativas y devuelve, por cada una, `estado` (`sin_revision`, `pendiente`,
`cambios_pedidos`, `aprobada`, `obsoleta` o `no_disponible`), `version_ordinal`, `gate_key` y los
contadores de comentarios, con respuesta, que piden aclaración y respuestas sin verificar. Una
revisión cuya versión ya no coincide con el plan es `obsoleta`; la decisión anterior no cuenta
como vigente. Doble inventario con rechazo de cambios observados (no es una instantánea atómica
ni permiso para continuar una puerta); `approval_granted` es siempre `false`. Sin carpeta de
estado todas salen `sin_revision`. Exit 0 con `ok`/`partial`, 3 si no está disponible; un plazo
agotado a mitad deja el resto en `no_disponible`.

La UI de la página Plan muestra el botón «Revisar este plan» y el estado en texto («sin revisión ·
pendiente · cambios pedidos · aprobada vN · obsoleta por cambio de versión») en la tarjeta de
Iniciativas y en la cabecera del Plan, con el mismo texto; permite comentar por sección y decidir
(aprobar o pedir cambios); y muestra bajo cada comentario la respuesta del agente y su disposición,
o «sin respuesta del agente».

**Excepción de escritura.** El panel es de solo lectura, con una excepción acotada: `api/review-open`
(y los POST de comentarios/decisión ya existentes) escriben solo los recibos y comentarios de
`.claude/plan-review/`, con las mismas protecciones (capacidad, Host/Origin, sin cookies, CSP con
nonce). **El navegador nunca abre `plan-ok`**: esa puerta la abre `/dev-cycle`; aprobar aquí
con `requested-review` no autoriza ese gate. Tampoco hay receive/ack/consume/result por HTTP, y
el panel no modifica `improvement-plan.md` ni `tasks.md`.

## Revisar un plan en la puerta existente

La revisión visual es opcional. Sustituye el «OK del plan» pendiente de `/dev-cycle`
cuando se pide expresamente. Un OK conversacional suficiente permite continuar sin
abrir este canal ni confirmar otra vez.

El caller de [`/dev-cycle`](../commands/dev-cycle.md) incluye recetas Bash y
PowerShell. Usa un Python real y dueño/validador/builder del mismo bundle; varias copias
completas sin procedencia activa son ambiguas. Valida `open` antes de iniciar
el servidor con handle separado, y valida ack antes de releer la vista vigente.
Estas recetas no acreditan por sí solas carga del comando por un cliente nativo
ni interacción real del navegador.

```powershell
python skills/plugin-panel/scripts/build_panel.py --serve --project . --review-initiative docs/roadmap/<fecha>-<slug> --review-state-root ./.claude/plan-review --review-gate-key plan-ok
```

Selecciona la ruta exacta de la iniciativa; sólo se revisa `improvement-plan.md`.
`--review-initiative` y `--review-state-root` van juntos. El builder usa
`requested-review` por defecto; `/dev-cycle` debe seleccionar `plan-ok`.
Una decisión de revisión general no autoriza esa puerta. El modo servido excluye
`--export`, `--json`, `--home` y `--user-root`. El HTML autónomo no abre revisión ni escribe estado.

El workflow ejecuta primero `plan-review.py open` para obtener el ID y la versión,
con `gate-key: plan-ok` y su runtime actual. Después abre el servidor, que recupera
el mismo recibo. Conserva el handle y la URL privada; el usuario puede decidir
mientras el consumidor espera sin confundir `waiting` con aprobación.

La vista presenta todo el Markdown como texto, dividido por secciones e identificado
por SHA de bytes originales y SHA de vista. Los títulos repetidos tienen IDs distintos.
Secretos redactados y controles saneados se indican en pantalla. Texto, enlaces, imágenes y
HTML no ejecutan instrucciones ni cargan recursos externos. Un plan ilegible, vacío, parcial o
fuera de límites deshabilita la decisión; nunca se aprueba un prefijo recortado.

**Aprobar exige haber tenido delante el texto exacto.** Si la vista es idéntica al plan, se
aprueba directamente. Los correos, las rutas personales y los nombres de usuario del plan se ven
tal cual, porque ese texto solo llega a esta página; las respuestas del agente y el panel
exportado siguen saliendo sin ellos. Si la vista oculta un secreto o un carácter invisible,
«Aprobar» queda desactivado y aparece **Mostrar completo**: enseña el plan
exacto, con un aviso de que puede contener secretos y con los caracteres invisibles escritos como
`⟨U+202E⟩`. Entonces ya puedes aprobar. Pedir cambios nunca lo necesita. Lo impone el servidor:
sin el recibo que acompaña a ese texto y a esa versión responde `original_not_shown`. El texto
viaja con `Cache-Control: no-store`, no se guarda y se quita de la página al decidir, al cerrar o
si cambia la versión. Un plan cuyo texto exacto pasa de 512 KiB al enviarse solo admite pedir
cambios. Por la línea de órdenes no se puede aprobar un plan con algo oculto: usa el panel.

Las solicitudes de la consola siguen la misma regla: «Permitir» solo aparece si ves el texto
exacto, con sus rutas y direcciones, y si no, tras pulsar **Mostrar completa**. «Rechazar» está
siempre disponible. En una pregunta ves la cabecera, el servidor que pregunta y cada opción entera
con su descripción; si el agente envía algo que la tarjeta no enseña, también hay que pulsar
**Mostrar completa** antes de responder. El detalle está en la
[referencia de la consola](../skills/plugin-panel/references/control-center.md).

Un comentario, un mensaje, una respuesta o una nota no se guarda ni se envía si al ocultar un
dato sensible se perdería algo más que su valor, por ejemplo el servidor de una dirección: la
interfaz explica por qué y lo escrito sigue en su sitio para que lo corrijas.

| Acción | Resultado |
|---|---|
| Guardar comentarios | Guarda el borrador redactado por sección antes de decidir |
| Mostrar completo | Enseña el texto exacto del plan, solo si la vista oculta algo; no guarda nada |
| Aprobar la vista | Fija `approve` para esa versión; admite cero comentarios. Exige la vista exacta o el texto exacto mostrado |
| Pedir cambios | Fija `request_changes`; exige al menos un comentario no vacío |
| Cargar versión actual | Abre explícitamente la versión actual; no transfiere comentarios |
| Cerrar sin decidir | Cierra la interfaz y conserva borrador/recibo; no crea decisión |
| Volver a la revisión | Recupera la interfaz sin registrar otra decisión |

El workflow usa `plan-review.py consume` con proyecto, state-root, iniciativa,
review_id, puerta y la tupla raw/view. El dueño valida selección/vista antes de
entregar, confirma los IDs reales y relee la versión antes de devolver `consumida`.
No lanza roles ni acredita efectos. `waiting` conserva la ausencia de decisión;
una versión obsoleta no se consume. Un ack fallido conserva la entrega para retry;
un cambio posterior al ack devuelve `version_changed` con el consumo histórico.
El plazo común de tres segundos cubre toda la operación. La vista final no es una
transacción con trabajo posterior ni garantiza detectar ABA.

Una revisión obsoleta conserva la decisión histórica, pero no aprueba el plan
actual. `receive` devuelve `version_changed` y código 2 sin consumirla. Una nueva
revisión se abre con `open` para la versión actual y requiere su propia decisión;
no se actualizan los hashes del recibo antiguo. El consumo válido sigue
`receive → validación → ack → validación → view`, antes de actuar. La autorización
conversacional suficiente sigue su vía existente.

La decisión pasa por `pendiente` → `entregada` → `consumida` bajo el dueño común
`agent-kits/shared/plan-review.py`. Enviar una decisión la mantiene pendiente;
`receive` la entrega y `ack` confirma consumo durable. El panel no inicia agentes,
modifica plan/tasks ni hace receive/ack por HTTP. La inscripción de un consumidor
es histórica: muestra «sin consumidor registrado» o «actividad desconocida».

GET de vista/estado y POST de comentarios/submit/refresh sólo aceptan IDs registrados
por esta instancia. No aceptan raíces, paths, artefactos o comandos libres.
El estado `.claude/plan-review/` pertenece al proyecto y es compartido por los tres
runtimes; no es configuración exclusiva de Claude. Exclúyelo de Git; el dueño no
adopta un directorio ajeno ni elimina decisiones para liberar espacio.

Límites: plan 256 KiB, 128 secciones, 64 recibos, solicitudes 16 KiB y respuesta
JSON 512 KiB. Hasta 20 comentarios, 2.000 caracteres cada uno y 10 KiB UTF-8
acumulados; el exceso se rechaza sin truncar. El plazo acumulado es tres segundos;
lock presupuestado hasta 100 ms. El polling de estado cada cinco segundos admite
una petición activa y se detiene al ocultar/cerrar; aborta la petición a los cuatro segundos.
Los límites propios de Memoria y Progreso permanecen separados.

Cambiar bytes o transformador produce `version_changed`; el recibo anterior se
conserva y los botones quedan deshabilitados hasta la selección explícita vigente.
El workflow valida puerta, versión y decisión, hace ack y relee antes de trabajar.
Un recibo consumido vigente permite retoma sin nueva confirmación. La entrega puede
repetirse; el consumo del recibo es idempotente, los efectos externos no lo son por contrato.
En la retoma, el workflow consulta ledger/plan vigentes: ack no prueba trabajo terminado
tras un crash. Retoma lo pendiente y evita relanzar planner si ya atendió los cambios.
Un recibo obsoleto conserva evidencia histórica, sin repetir su decisión sobre otro plan.
Los hashes/capacidad no autentican a una persona. Relecturas y locks no ofrecen
atomicidad con el workflow, detección ABA ni garantías universales ante pérdida de energía.
El fallback usa la autorización conversacional existente, sin inventar aprobación.

El bundle común necesita `plan-review.py`, `local-state.py`, `local-read.py` y `redact.py`.
La revisión en «solo skills» requiere que el export incluya esas cuatro dependencias
declaradas desde plugin-panel. La comprobación del paquete pertenece a QA;
sin cualquiera de ellas, el canal queda indisponible.
El [comando](../commands/dev-cycle.md) describe receive/ack y la vuelta autorizada al planner.

### Ver qué ocurrió con los comentarios

«Consumo confirmado» significa ack; no significa que se atendió el comentario.
Resultados muestra la respuesta declarada: `addressed` (atención declarada),
`not_applied` (no aplicado con motivo) o `needs_clarification` (aclaración necesaria).
La verificación `confirmed`/`not_confirmed` muestra una observación humana ya
comunicada. No autentica a esa persona ni concede aprobación, QA o permiso nuevo.
Sin respuesta o verificación, el panel indica su ausencia. No abre un chat ni
solicita otra confirmación para continuar trabajo autorizado.

El consumidor registra la respuesta por CLI tras ack de esa decisión; el navegador
lee resultados/historial y no envía result/verify-result/receive/ack por HTTP.
También puede responder comentarios de approve; sin comentarios no crea filas.
La nota se muestra como texto inerte. Al editar el plan, la respuesta sigue ligada
a la revisión consumida antigua; la nueva vista no hereda atención ni aprobación.
Historial de respuestas distingue versiones y mantiene resultados reemplazados.
Polling conserva borradores/foco; un fallo conserva la fecha anterior con aviso.

### Registrar una respuesta desde el workflow

Reutiliza las variables del caller de `/dev-cycle` y el dueño del mismo bundle.
Conserva review_id, version, gate_key, decision_id y delivery_id de la decisión
consumida; CommentId procede de decision.comments. ReviewRevision es el entero
`review.revision` leído de ese registro antes de una operación nueva. Una vista
histórica version_changed/unavailable puede aportar ese registro; nunca autoriza
trabajo sobre el plan nuevo. Genera ResultId una sola vez (64 hex minúsculas) y
conserva ID y payload si pierdes la respuesta. ReviewRuntime es el runtime actual.

```powershell
$OutputEncoding = [Text.UTF8Encoding]::new($false)
$ResultRequest = @{
  version = @{raw_sha256=$RawSha256; view_sha256=$ViewSha256; view_version='plan-text-v1'}
  gate_key = 'plan-ok'; decision_id = $DecisionId; delivery_id = $DeliveryId
  comment_id = $CommentId; result_id = $ResultId; expected_revision = $ReviewRevision
  disposition = 'addressed'; response_text = 'Separé consumo y atención del comentario.'
  supersedes_result_id = $null
  producer = @{caller_id='dev-cycle'; runtime=$ReviewRuntime; actor_id=$null}
}
$ResultRequest | ConvertTo-Json -Depth 4 -Compress | & $ReviewPython @ReviewPythonArgs $PlanReview result @ReviewScope --review-id $ReviewId --json
```

En Bash, selecciona un JSON UTF-8 con esas mismas once claves; RESULT_REQUEST
representa su ruta elegida. La nota se pasa como dato, nunca se evalúa como shell.

```bash
"$REVIEW_PYTHON" "${REVIEW_PYTHON_ARGS[@]}" "$PLANREVIEW" result "${REVIEW_SCOPE[@]}" --review-id "$REVIEW_ID" --json < "$RESULT_REQUEST"
```

`producer` contiene exactamente caller_id (1–128 letras ASCII/dígitos/_/-),
runtime (`claude-code|codex|opencode`) y actor_id (null o 64 hex minúsculas opacos).
No envíes identity_basis, nombres humanos, fechas, flags, section_id u observaciones
de artefacto: los calcula el dueño. No se exige coincidir con el primer consumidor.

Para una observación humana explícita ya recibida, conserva sus vínculos y añade
un VerificationId nuevo elegido una vez. Relee ReviewRevision para esa operación.
No generes una verificación automáticamente desde los cambios o pruebas.

```powershell
$VerifyRequest = @{
  version=$ResultRequest.version; gate_key=$ResultRequest.gate_key
  decision_id=$DecisionId; delivery_id=$DeliveryId; comment_id=$CommentId
  result_id=$ResultId; verification_id=$VerificationId; expected_revision=$ReviewRevision
  assessment='confirmed'; note='Observación humana ya comunicada sobre esta respuesta.'
  producer=@{caller_id='dev-cycle'; runtime=$ReviewRuntime; actor_id=$null}
}
$VerifyRequest | ConvertTo-Json -Depth 4 -Compress | & $ReviewPython @ReviewPythonArgs $PlanReview verify-result @ReviewScope --review-id $ReviewId --json
```

Las once claves de verify-result sustituyen disposition/response_text/supersedes_result_id
por verification_id/assessment/note. Assessment también admite not_confirmed; note
puede estar vacía. En Bash usa el mismo CLI verify-result y su JSON por stdin.
La anotación es opcional; no constituye otra puerta ni requisito de entrega.

Exit 0/status ok confirma persistencia de feedback: review null, approval_granted
false y feedback_receipt con operación/IDs/versión vinculados. No lo pases al
validador de open ni lo uses como autorización. Exit 2 indica conflicto y exit3
indisponibilidad. Retry con los mismos IDs y contenido conserva fecha/observación,
aunque la revisión actual del registro haya avanzado. revision_conflict exige
releer/reconciliar; operation_conflict no permite sobrescribir. Una corrección
usa otro result_id y supersedes_result_id del último resultado (máximo dos por
comentario). Cada resultado admite una verificación; una sustituida sigue histórica.

El campo `feedback_receipt.revision` refleja la revisión actual del registro al
responder. Un reintento posterior a otra operación puede devolver un número
mayor que el primer recibo; los IDs, `recorded_at` y la fila persistida se conservan.


Solicitud 16 KiB; respuesta no vacía hasta 1000 caracteres/2048 bytes UTF-8; nota
hasta 500/1024. Exceso y presupuestos de filas/registro se rechazan sin recorte.
Historial contiene hasta 8 revisiones/64 KiB, sólo filas completas del mismo scope,
iniciativa y puerta. Incompleto no significa vacío. Un bundle antiguo sin extensión
muestra resultados no disponibles; una extensión inválida no se trata como ausencia.
El dueño nuevo lee record schemas 1/2 sin migrar por consultar; la primera mutación
válida de feedback puede actualizar legacy a 2. Usa dueño/server/UI del mismo bundle;
no se promete escritura simultánea de binarios antiguos y nuevos. El envelope sigue 1.
Estas instrucciones no acreditan interacción V01–V08 ni aceptación nativa.

## Consulta local de memoria

Consultar conserva la autoridad de cada entrada: una propuesta o una entrada
heredada no equivale a un aprobado. El [contrato de recuperación local](roadmap/2026-10-07-catalog-capabilities/comparisons/memory-local-recovery-contract.md)
separa la conservación de sesiones y la restauración de las pruebas de consulta.

En modo servido, Memoria permite Buscar, Ver entrada y Relaciones. Cada acción
usa `knowledge-view.py`; abrir el panel o actualizar Progreso no dispara búsquedas.
Las tarjetas conservan ID completo, tipo, estado, versión, evidencia y ruta.
Propuestas y entradas obsoletas conservan su estado. El cuerpo solo se entrega
al pedir Ver; una colisión no selecciona una entrada automáticamente.

La lectura comparte parsers, ranking, relaciones y validación de aprobados con
`knowledge-find.py`. Límites acumulados: 256 entradas de directorio, 128 archivos,
256 KiB por archivo, 2 MiB de lectura y profundidad ocho. Consulta de hasta
1.000 caracteres, ID de hasta 256, 20 resultados/relaciones, cuerpo hasta 12.000
caracteres y respuesta JSON de 64 KiB. Recorte, corpus inválido o lectura
incompleta son parciales; ausencia, ambigüedad y fallo tienen estados explícitos.
El redactor se aplica antes del recorte; ruta/hash no prueban aprobación.

Las versiones mayores que el entero seguro de JavaScript se muestran como
decimal exacto, hasta 4.300 dígitos. Versiones inválidas se declaran desconocidas
con parcialidad. Además de entradas, se acotan 256 llamadas de listado; `scans`
contabiliza ese trabajo incluso si las carpetas están vacías. El byte de sonda
del lector se reserva dentro del acumulado de lectura.

El servidor admite solo JSON UTF-8 en la ruta fija privada `api/memory`, con
solicitud máxima de 4 KiB y plazo acumulado de cuerpo de tres segundos. Rechaza
claves duplicadas, selectores desconocidos y otros métodos. La UI omite cookies,
limita cada consulta a seis segundos y no solapa solicitudes. Ante fallo conserva
la vista/fecha previa con aviso; los resultados, cuerpos y relaciones tienen
frescura propia. No carga adaptadores, candidatos, journal ni cachés o índices.
El HTML autónomo conserva inventario y no incorpora estas consultas.

Desde CLI: `knowledge-find.py --root <proyecto> --view <consulta>`,
`--view --show <ID>` o `--view --related <ID>`. La salida usa versión 1 y fuente
`canonical_knowledge`. La consulta CLI ordinaria también lee el snapshot acotado
y declara `corpus_read`; un corpus parcial no se guarda como índice completo.

## Extensiones en exportación autónoma

Para incluir piezas propias, usa `--project <raíz>` y el runtime real en
`--runtime claude-code|codex|opencode`. `--cwd <paquete>` inspecciona skills de
su cadena de directorios. Las fuentes personales se incluyen por defecto;
`--project-only` las excluye y `--user-root <runtime>=<ruta>` permite otra raíz.
`all` compara declaraciones entre entornos, sin afirmar que una sesión cargue todas.

«Tus extensiones» tiene búsqueda y filtros propios por tipo, origen y runtime.
Sus declaraciones no alteran los conteos del bundle. Cada tarjeta conserva ID,
fuente, estado de propiedad y conflictos. MCP deshabilitados se indican como
configuración declarada; conexión y permisos permanecen sin verificar. Tools
OpenCode son fuentes de definición, sin inferir exports. Personas siguen su
contrato de `Tipo` en los briefs, sin convertirse en agentes.

El generador carga `project-pieces.py` de su propio bundle, nunca del `--root`
inspeccionado. Un fallo del lector conserva el catálogo del bundle e indica
inventario parcial. El JSON añade `extensions` solo cuando se pide proyecto,
manteniendo `schema_version: 1` y los conteos anteriores. Para seleccionar
extensiones en tareas sigue [el método común](PROJECT-EXTENSIONS.md).

El inventario extrae frontmatters públicos, registros de hooks por runtime y los metadatos
de las ocho primeras líneas de scripts reconocidos del launcher empaquetado.
Excluye de la salida cuerpos ejecutables, comandos completos, valores del entorno
y memoria privada. Aplica el redactor
central antes de exportar. Los nombres/modelos/tools se describen tal como se
declaran, sin afirmar disponibilidad de herramientas en la sesión.

Claude/Codex/OpenCode y memoria muestran **presencia de fuentes en el bundle
inspeccionado**, no salud, acceso, configuración del proyecto consumidor ni
ejecución de hooks. La sección de extensiones inventaría aparte las declaraciones
locales del proyecto/usuario; no mide salud ni invoca servidores.

Archivos malformados o no legibles dejan avisos. Sin redactor empaquetado o raíz
válida, exit 2 y diagnóstico, sin emitir metadatos. El flujo del usuario continúa.
Se rechazan symlinks y hay límites de lectura/inventario. El HTML se escribe
atómicamente; solo puede reemplazarse si lleva el marcador de este generador.
Para actualizar la vista, vuelve a generar el archivo.

Las páginas del panel presentan navegación por menú, tarjetas de
inventario, filtros y detalles desplegables de funciones y roles. Se adapta a
móvil, permite operar los controles con teclado y respeta movimiento reducido.
No necesita servidor ni assets de terceros (Chart.js va vendorizado). Si falta
Chart.js o su procedencia, las páginas avisan y muestran tablas; el inventario JSON sigue disponible.

La comparación y decisiones están en
[decisiones de arquitectura y memoria](roadmap/2026-10-06-capability-foundation/comparison.md).
El panel es una implementación propia con stdlib.

## Diagnóstico importado

El panel puede consumir un informe **seleccionado explícitamente**. Primero
solicita a doctor `--panel-json` con la raíz del proyecto y conserva su salida
en un fichero elegido. Después pasa `--diagnostics-report <informe.json>` y
`--project <misma-raíz>` a build_panel. El panel no ejecuta doctor, busca informes
ni comprueba servicios. Doctor conserva las comprobaciones de capacidades
opt-in activas y puede consultar sus backends cuando se solicita el diagnóstico.
Su exit 1 indica errores encontrados y puede acompañar una proyección válida;
exit 2 indica fallo de uso/proyección. No uses el JSON general de doctor: incluye
detalles privados y se rechaza en esta entrada.

Doctor pasa la proyección por el redactor común antes de exportarla. Si falta
el contrato o el redactor empaquetado, devuelve un aviso opaco y exit 2.

La proyección tiene versión 1, productor declarado doctor, fecha UTC, clave SHA-256
de la ruta absoluta normalizada y filas por bloque. Esa clave liga la misma
escritura de ruta según el sistema operativo; no certifica identidad física,
anonimato ni procedencia del proceso. Cambiar de ruta exige otra comprobación.
La fuente visible es SHA-256 del texto UTF-8 decodificado (sin BOM), no de sus
bytes originales. Identifica el contenido importado, sin autenticar el productor.

El formato admite ocho bloques públicos, hasta **512 filas** y **64 KiB** de
entrada. Solo exporta severidad, etiquetas públicas exactas y hasta tres
referencias de acciones prioritarias. Nombres privados/desconocidos usan el
ordinal de fila; detalles, rutas y arreglos libres permanecen en doctor. Las
prioridades enlazan la comprobación y remiten al bloque/fila de doctor para su
detalle y remedio. Ningún enlace ejecuta comandos ni modifica instalaciones.

La fecha pertenece a una instantánea histórica, incluso cuando es reciente.
Más de 24 horas se etiqueta como antigua; una fecha futura se rechaza. Ausencia,
formato incompatible, scope sin ligar/diferente, fallo de lectura y recorte son
estados distintos. Un informe parcial muestra recuentos parciales y omite
prioridades. Sin informe no se inventan ceros, readiness, tasas o salud.

Diagnóstico tiene filtro de severidad, búsqueda, fragmentos y foco de teclado.
El inventario y sus filtros siguen independientes. Una comprobación correcta
no cambia `load_status` o `execution_status` de los hooks. Regenera el panel para
actualizarlo; el exportado no es un servicio vivo.

La sección «Guides by role» lee el registro de capacidades del bundle
inspeccionado y relaciona guías con roles. No suma esas filas a las tarjetas ni
afirma que las guías se hayan aplicado. Un registro ausente/inválido deja el
catálogo utilizable y muestra el límite. `/work-context` consulta ese registro
por rol/fase/stack/área desde el paquete de la tarea.

Guía de uso de la consola, por sección y con glosario: [guía de la consola](guides/console.md).
