# Changelog

[English](CHANGELOG.md) · **Español**

Todos los cambios notables de este proyecto se documentan aquí.

El formato sigue [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/)
y el versionado sigue [SemVer](https://semver.org/lang/es/).

Los identificadores históricos ADR/LES/GOT se conservan como referencia; sus documentos no se distribuyen con el plugin.

## [Sin publicar]

## [5.1.0] - 2026-12-25

### Security

- Los tokens que emite Kairos 0.7.0 (`mpo_…`) se ocultan ya en el journal de sesión, en el panel y en todo lo que se envía a un servidor de memoria. Hasta ahora, un token suelto en un texto podía quedar en claro.
- Una clave privada a la que le falta la línea final se oculta en todos esos sitios hasta el final del texto, aunque lleve otra clave pegada delante, y nunca se envía a un servidor de memoria. Como no se sabe dónde acaba la clave, también se oculta el texto corriente que la siga.
- Si al ocultar un secreto se perdería algo más que su valor, el texto ya no se guarda ni se envía recortado sin avisar. Pasa con una clave privada incompleta, con unas comillas sin cerrar, con un signo como `;` pegado al valor, o cuando el secreto va en una dirección y desaparecería también el servidor o la ruta. La consola rechaza el mensaje, la respuesta o la nota y conserva lo que escribiste; las propuestas de conocimiento y las plantillas se rechazan y dicen en qué línea está el problema y cómo corregirlo.
- La consola ya no te deja permitir una operación sin haber visto su texto exacto. La vista previa enseña las rutas y los correos tal cual. Si oculta un secreto o un carácter invisible, o no cabe entera, pulsa «Mostrar completa»: ves lo que se va a ejecutar, secretos incluidos, y decides. Rechazar siempre es posible. Ese texto solo se enseña en tu navegador y no se guarda. Lo mismo vale para las preguntas del agente y para aprobar un plan en el panel.
- En las preguntas del agente, la consola enseña cada opción entera con su descripción, la cabecera, el servidor que pregunta y el valor que se envía, y deja elegir varias cuando la pregunta lo admite. Cualquier otro dato que mande el agente sale también en la tarjeta, así que una pregunta corriente se contesta sin más pasos.
- El journal de sesión, que se versiona y puede enviarse a un servidor de memoria, ya no guarda los correos, tu carpeta personal ni tu nombre de usuario que aparezcan en tus mensajes. Si tu cuenta se llama como una palabra corriente (`dev`, `docker`), esa palabra se conserva. Las entradas escritas antes no cambian: revísalas si contienen esos datos.
- Al permitir cambios de ficheros de Codex, la consola enseña los cambios. Si Codex no los envía, solo se puede rechazar.
- Si se reconoce un secreto dentro de una dirección, como en `https://token:…@servidor/ruta`, se oculta solo el secreto y siguen a la vista el servidor y la ruta, salvo que también parezcan un secreto.
- Una clave privada solo termina en su propia línea final. Antes, la línea final de otro tipo de clave dejaba el resto a la vista.
- Un documento puede llevar un ejemplo de clave privada sin contenido, como `...` o `<tu clave>`, o una clave entera dentro de un diff o una cita: se oculta y el resto se guarda.
- El resumen de actividad de los agentes ya no enseña el principio de un token cortado por el límite de longitud.

### Changed

- El panel y la consola abren con una lista de lo que necesita tu atención: sesiones que esperan respuesta, tareas bloqueadas, revisiones que no se cierran, horas muy por encima de lo previsto y decisiones pendientes. Cada fila dice el motivo y lleva al sitio exacto, y «Nada pendiente de ti» solo aparece cuando se ha podido leer todo.
- El panel exportado se queda con Inicio, Iniciativas, los planes y la memoria, si tienen datos, y una iniciativa con tareas se abre aunque no tenga plan. El catálogo se incluye con `--with-catalog`, y al exportar otra vez se retira solo lo que generó el panel.
- El tope de tres intentos de revisión se cuenta por tarea, así que ya no se te pide permiso para abrir otro ciclo solo por revisar juntas una tarea nueva y otra ya aprobada. Desaparece el máximo de nueve intentos por revisión: lo que detiene a una tarea son tres ciclos sin un veredicto limpio. Archivar el registro de tareas, o perder su histórico, no devuelve rondas.
- Los avisos del registro de tareas dicen qué hallazgo y qué campo corregir, recomiendan el archivado que de verdad reduce el fichero y dejan de pedir una tabla a la vía rápida. Al archivar, el recibo lista los hallazgos menores que siguen abiertos.
- Las rondas de revisión son menos y más cortas: si un arreglo rompe algo, el siguiente parte de una garantía, y una tarea aprobada no se reabre por detalles menores. Desde la segunda ronda se revisa solo lo que aún no se ha visto.
- Antes de cerrar una iniciativa, un comando comprueba si el código ha cambiado desde lo que probó qa, y solo entonces te pide repetir la revisión y las pruebas. La documentación, los ficheros ajenos y un commit pendiente no bloquean el cierre.
- Los agentes cargan menos instrucciones en cada tarea, sin perder ninguna regla ni puerta. Con encargo, solo el orquestador escribe el ledger, y qa lo lee por fases cuando es grande.

### Fixed

- En Linux y macOS se encuentra kairos-mem cuando está instalado con npm, sin tener que fijar `KAIROS_MEM_BIN`.
- Las notas de una tarea conservan los correos y las rutas que escribes, así que el agente recibe el destino real y no `<correo>`.
- La guía de migración a la 5.0.0 explica cómo iniciar sesión con Kairos 0.7.0 y kairos-mem 1.4.3 o posterior, y cómo crear un token para CI. Kairos ya no crea claves `mp_`; las que tienes siguen valiendo.
- `/doctor` avisa 14 días antes de que caduque el token de un fichero de clave de Kairos, como ya hacía con la sesión de kairos-mem.
- Cuando a tu credencial de Kairos le falta un permiso, `/doctor` dice qué revisar también con Kairos 0.7.0, y lo pendiente sigue en la cola como un problema de configuración. Lo mismo ocurre si el proyecto tiene la captura desactivada.
- La guía de migración dice qué permiso necesita cada token de CI: `write_key_file` pide uno de lectura y escritura, también si solo capturas.
- Si Kairos tarda en decir cuándo caduca un token, `/doctor` sigue comprobando la cola y los demás servicios de memoria.
- El índice del roadmap muestra las horas y el coste estimados en cuanto existen, cada uno en su columna, en lugar de decir siempre que no los hay. Lo que hayas escrito a mano en una fila no se toca.
- Las métricas del roadmap ya no toman por cero lo que no se ha medido, y el panel retira una comparación de coste que mezclaba dos cosas distintas.
- El panel y la consola dejan de contar como pendientes las tareas canceladas y los hallazgos de revisión ya resueltos, y muestran como cerradas las iniciativas cerradas. Si un ledger es demasiado grande para leerlo, el progreso sale sin cifras en vez de con cifras equivocadas.
- Con el fichero de configuración antiguo de Confluence, traer documentos vuelve a apuntar a la herramienta que lo hace, y no a una retirada.
- Las notas de cambios generadas ya no incluyen tareas canceladas, y una iniciativa con todas sus tareas canceladas no genera sección.
- La comprobación de alcance, el selector de lentes y la puerta de cobertura de los ficheros cambiados ya no cuentan ficheros que ya están integrados cuando tu rama principal local va por detrás de la copia remota descargada. Solo miran la rama principal remota que sigue la tuya, o la de `origin`; si esa copia también está atrasada, como en un fork sin actualizar, usa `--base`.
- Arrancar una sesión gasta menos CPU, porque los hooks dejan de compilar los mismos ficheros varias veces: entre un 24 % y un 44 % menos en nuestras medidas en Windows, según el proyecto.
- Los scripts y los hooks buscan los programas externos, como git o node, solo en las carpetas absolutas del PATH.
- En OpenCode, si los hooks no encuentran `node` en el PATH, un aviso lo dice una vez por sesión.
- Una tarea puede declararse bloqueada con su fecha, su motivo y quién la desbloquea, y el panel, la consola y la línea de progreso lo muestran. La ficha de la tarea enseña también sus notas y dependencias.
- La página de iniciativas enseña solo lo que hay: lo que falta se resume una vez, las cerradas salen plegadas y se puede buscar y filtrar. La línea de progreso ya no cuenta las tareas canceladas, y la tarjeta de una tarea dice qué ronda de revisión dejó el hallazgo abierto.

## [5.0.2] - 2026-12-23

### Security

- Los enlaces de invitación de Kairos y los secretos de cliente de Google se ocultan antes de escribir en el journal de sesión o de enviar algo a un servidor de memoria. Hasta ahora podían quedar allí en claro.
- El journal de sesión oculta ya las mismas claves sueltas que se ocultaban al enviar a un servidor de memoria: las de Kairos, Stripe, Hugging Face, npm y Google, y la mayoría de las claves conocidas dentro de un enlace codificado o de una línea con escapes. Una segunda clave unida a la primera, por ejemplo con un guion, también se oculta, y lo mismo vale para lo que se envía a un servidor de memoria. El texto corriente que siga a una clave puede quedar a la vista. Las entradas existentes no se reescriben: revísalas si alguna vez pegaste una de estas claves.

### Fixed

- La guía de migración a la 5.0.0 avisa de que `kairos-mem login` aún no funciona con ninguna versión publicada de Kairos y de que, mientras tanto, hay que seguir con las claves `mp_`.
- Doce páginas de guías y referencia en inglés recogen ya todo lo que explican sus versiones en español, y los dos idiomas corrigen los estados de las tareas, el orden de cierre de una iniciativa, los perfiles de módulos, el workflow de release y el contrato del adaptador de Redmine.

## [5.0.1] - 2026-12-23

### Security

- Los escaneos de seguridad activos y las pruebas de extremo a extremo ya no pueden dirigirse a un servidor público con una dirección que solo parece local, como `10.example.com` o `http://example.com/@localhost`. Solo se aceptan direcciones privadas completas y nombres locales bien formados, se rechazan las direcciones de metadatos de nube y `http://[::1]:8080/` ya funciona. También se rechazan las comas, llaves, `$`, comillas y espacios en cualquier parte de la URL, así que algunas URL locales que antes valían hay que codificarlas (`,` como `%2C`); el mensaje dice cómo. Los escaneos dejan de seguir redirecciones a otros hosts.

### Added

- Toda la documentación publicada está ya en inglés y en español: las fichas de los agentes, las matrices de contratos y de roles, las guías de uso y los ejemplos tienen versión inglesa, y cada página enlaza con el otro idioma.

### Fixed

- El proyecto de ejemplo muestra el coste de tokens correcto de su primera característica (4,1 € y no 2,2 €), la ficha de evaluator lista las cuatro prioridades y la de reviewer incluye la lente de rendimiento.

## [5.0.0] - 2026-12-23

### Added — iniciativa `kairos-cliente` (2026-12-16)

- Con `kairos-mem` instalado, las sesiones dejan de duplicarse cuando este confirma a tiempo que las capturó. `custom-agents` guarda siempre la sesión y descarta su copia con esa confirmación, o si `kairos-mem` está habilitado y tiene la captura apagada; no se pierde ninguna si ese plugin está habilitado pero no llegó a ejecutarse. Si no da tiempo a preguntar al arrancar, la sesión espera como mucho 3 días, y `episodic-sync` cuenta las que no envía, con su motivo. `/doctor` indica quién captura, también sin memoria externa configurada.
- El cliente MCP envía un User-Agent identificable `custom-agents/<versión>` en lugar de `Python-urllib` y explica sus errores por la causa real (credencial, permiso, proxy, límite o rechazo permanente). Un 422 desconocido no se reintenta.
- `knowledge-curation.py recertify <id>` da recibo a una entrada aprobada antigua por la vía normal del curador, sin editar el almacén a mano, y `knowledge-sync` nombra ese comando cuando avisa de una entrada sin recibo.
- El journal de sesión deja de llenarse con sesiones de subagentes, peticiones internas de una app y turnos sin cambios, y una sesión sin iniciativa recibe un resumen determinista de recuentos y nombres de fichero. `journal.py depurar` lista las candidatas sin borrarlas y deja el borrado en manos de `kairos-mem`.
- `/setup` propone el prefijo de ID que domina `approved/` y avisa si difiere del configurado, `--check` ya no falla por capacidades opcionales desactivadas y `episodic-sync --dry-run --verbose` explica por qué cada hito se envía o se descarta.
- Los hitos llegan a Kairos con un título legible, etiquetas por iniciativa y la categoría que corresponde, y llevan relaciones deterministas (iniciativa, tarea, fichero, artefacto, fuente) que Kairos convierte en hechos. La evidencia puede vivir en `docs/knowledge/evidence/<fecha>-<slug>/` y se redacta antes de aceptarse.
- El adaptador `kairos` detecta `kairos-mem` (`KAIROS_MEM_BIN`, `PATH`, `~/.kairos/install.json`), comprueba su contrato de CLI v1 y hace cada llamada con `kairos-mem call`, y cada código de salida tiene su comportamiento: reintentar, dead-letter con su motivo, conciliar o explicar el remedio. El plugin no usa nunca `kairos-mem token` ni guarda credenciales; sin `kairos-mem`, el error dice cómo instalarlo. `/doctor` y `--check` muestran la sesión, los permisos, el proyecto y el aviso de `temporal_projection`, y avisan 14 días antes de que caduque la sesión. El camino con claves `mp_` y el cliente MCP propio siguen hasta la iniciativa `memoria-proveedor`, que también pasa la captura de sesiones y la memoria episódica a `kairos-mem`.
- `episodic-sync --status` resume por iniciativa las tareas cerradas anteriores al registro de hitos, y `--marcar-historico` las marca como históricas sin tocar el ledger.
- Comprobaciones automáticas demuestran que ningún secreto ni ruta personal sale por los argumentos, la entrada estándar, la cola, los logs, `/doctor`, `--check` ni los errores de `kairos-mem`, y que ningún hook toca la red.

### Corregido

- Con `kairos-mem`, `/doctor` pide enlazar el proyecto antes de iniciar sesión con la orden `kairos-mem setup`, lee los permisos del servidor y ya no presenta permisos desconocidos como falta de acceso ni los hitos como rotos si la captura de sesiones está apagada. Una salida 64 nombra sus causas probables y la cuota diaria solo detiene las escrituras. `/doctor` no sale a un servidor remoto sin `allow_remote`, la orden de enlace enseña antes la vista previa y las entregas que `kairos-mem` no acepta se cuentan con su causa sin frenar las demás.
- Los remedios de `/doctor` y `episodic-sync` ya no copian texto del repositorio, del servidor ni de `kairos-mem`: los servidores que no coinciden se enseñan como dato, y con una credencial de entorno se pide revisar el enlace en vez de cambiar su destino. Los hitos y documentos no salen si `kairos-mem` está enlazado a otra instancia o a una remota sin `allow_remote`; se quedan en local o en la cola, y se reintentan en la siguiente sincronización.

## [4.2.0] - 2026-12-16

### Añadido

- Inicio reutiliza los totales numéricos de hasta 128 documentos por contenido. El agente de CI compara casos abiertos entre destinos con `suite-evidence --compare`.

- `suite-evidence --next` muestra hasta diez casos por destino con sus últimos resultados y los reintentos disponibles. El agente de CI distingue una oscilación de un fallo repetido.
- `report_outcomes.py --stability` agrupa observaciones por número de repeticiones y señala rutas de informe reutilizadas.
- Las consultas de memoria reutilizan el lector y el filtro de texto sin conservar datos del proyecto entre consultas. Las citas mantienen el límite de 250 ms.
- El panel del roadmap lee cada documento una vez por recorrido y aprovecha los estados de las tareas para calcular el progreso y la fase.
- `suite-evidence --diagnose` identifica fallos repetidos y regresiones por destino. Inicio reutiliza los recuentos de tareas mientras el contenido siga igual.
- El agente `ci-triage` y la skill `suite-evidence` concilian informes JUnit por plataforma y distinguen los fallos recuperados de una primera ejecución limpia.
- Claude Mem permite publicar notas y cierres opcionales. Kwipu exporta aprobados con manifiesto y valida las fuentes antes y después de consultar. Ambos requieren activación explícita.

- La consola muestra el origen de la memoria, los cambios de estado de tareas y las integraciones. La lista de sesiones conserva el foco del teclado y la ayuda cubre cinco objetivos frecuentes.
- Consulta local con `knowledge-find.py --fichero`, aciertos por archivo en el brief y contexto opcional para Claude Code y Codex, apagado por defecto.

### Fixed — iniciativa `kwipu-metadata` (2026-11-02)

- Kwipu conserva los títulos y etiquetas del conocimiento aprobado.

### Fixed — iniciativa `session-visibility` (2026-11-02)

- La consola descubre sesiones de Codex del proyecto.
- La consola distingue las sesiones externas de las conexiones controlables.
- El detalle muestra duración, tokens, coste y procedencia cuando están disponibles.

### Fixed — iniciativa `knowledge-verification` (2026-11-03)

- La verificación del conocimiento informa de hashes ausentes y discrepancias entre fragmentos.

### Fixed — iniciativa `guardrail-rama-del-worktree` (2026-12-14)

- La comprobación de rama usa el repositorio de cada fichero y distingue la rama del worktree de la del checkout principal.

### Corregido

- Inicio descuenta el tiempo de respuesta del intervalo de sondeo y omite los turnos perdidos. `console_measure.py --compare-home` mide el efecto de la caché de cartera en un proyecto temporal.
- La consola mejora el contraste de textos y botones en ambos temas. El inventario lee una sola vez la cabecera de cada agente, también cuando declara servidores MCP.
- Inicio evita la segunda carga al arrancar. Consulta la cartera cada dos segundos, las sesiones cada cuatro y los inventarios cada ocho. Actualizar renueva las cuatro fuentes. El contexto por fichero evita releer el corpus para rutas ya mostradas en la sesión.
- Al comprobar una edición en un worktree se usa la rama Git de ese directorio.
- Un rechazo HTTP 422 de Kairos al escribir requiere corregir la entrada antes del reenvío.

## [4.1.0] - 2026-12-14

### Changed — iniciativa `kairos-memory` (2026-11-26)

- **T-01 — Redacción para Kairos: valor completo, nombres de secreto y patrones del hito B** Los textos que se envían a un servidor de memoria se redactan sustituyendo el secreto entero, esquema incluido, por un marcador fijo. (`agent-kits/shared/redact.py`, `agent-kits/shared/test_redact_para.py`, `agent-kits/shared/fixtures/redaction-server-copy.json`)
- **T-02 — Redacción de estructuras y rechazo antes de encolar** La redacción también cubre los datos estructurados que se envían a un servidor de memoria. (`agent-kits/shared/redact.py`, `agent-kits/shared/test_redact_para.py`)
- **T-03 — Servidor MCP falso local para las pruebas** Las pruebas del cliente de memoria usan un servidor MCP falso local: nunca tocan la red ni un servidor real. (`skills/knowledge-services/scripts/fixtures/mcp_fake_server.py`, `skills/knowledge-services/scripts/test_mcp_fake_server.py`, `skills/knowledge-services/backends/kairos_assets/mcp-fixture.json`)
- **T-04 — Cliente MCP genérico: transporte, guardarraíl de host, topes y plazos** Nuevo cliente MCP genérico sin dependencias para hablar con servidores de memoria por HTTP, con host local por defecto. (`agent-kits/shared/mcp-client.py`, `agent-kits/shared/test_mcp_client.py`, `agent-kits/shared/test_mcp_client_http.py`)
- **T-05 — Clasificación de errores: HTTP por código, herramienta por regex anclada** El cliente de memoria distingue clave rechazada, límites de tasa y caídas del servidor, y nunca confunde un error con un éxito. (`agent-kits/shared/mcp-client.py`, `agent-kits/shared/test_mcp_client_errores.py`)
- **T-26 — Mantenimiento: oráculo de privacidad al día con Kairos (83a2374)** La copia del comprobador de privacidad del servidor se actualiza a su versión vigente, y la redacción local sigue cubriendo todo lo que él detecta. (`agent-kits/shared/fixtures/privacy-oracle-copy.py`, `agent-kits/shared/fixtures/redaction-server-copy.json`, `agent-kits/shared/test_redact_para.py`)
- **T-06 — Adaptador `kairos`: contrato completo, tabla de errores y salud por capacidad** El plugin incluye un adaptador para Kairos, apagado hasta que se configura, que comprueba cada capacidad con una llamada real de solo lectura.
- **T-07 — Lectura con `--intent`: `puede_leer` y `consultar` con respaldo local** Los agentes pueden consultar la memoria de Kairos, y de varias memorias a la vez, con la clave de lectura, y siempre conservan los resultados locales si falla. (`skills/knowledge-services/backends/kairos.py`, `skills/knowledge-services/scripts/test_kairos_lectura.py`, `agent-kits/shared/knowledge-find.py`)
- **T-08 — Extensibilidad: adaptador `mcp-fixture` sobre el cliente genérico** Otro servidor de memoria por MCP se puede enchufar reutilizando el mismo cliente, sin tocar el núcleo. (`skills/knowledge-services/scripts/fixtures/mcp_fixture_backend/mcp_fixture.py`, `skills/knowledge-services/scripts/test_mcp_fixture_backend.py`)
- **T-09 — Prueba de integración real: arnés `kairos-it` (fase de lectura)** Nueva prueba de integración opcional contra un servidor Kairos de pruebas, que se omite sola si no se configura. (`tests/integration/kairos-it.py`, `tests/test_kairos_it_harness.py`)
- **T-10 — Validación sin red de la configuración y paso guiado de `/setup`** `/setup` guía la activación de cualquier backend de memoria con los campos que declara su adaptador y rechaza, sin conectar, una configuración inválida.
- **T-11 — `/doctor`: una fila por capacidad con veredicto y remedio** `/doctor` muestra el estado de cada capacidad de la memoria externa con el remedio concreto.
- **T-12 — `_delivery.py`: colas por identidad sobre `outbox.py` y conciliación remota primero** Nuevo motor de entrega reutilizable que concilia con el servidor antes de reenviar y nunca descarta una entrega incierta. (`skills/knowledge-services/backends/_delivery.py`, `skills/knowledge-services/scripts/test_delivery.py`, `skills/knowledge-services/scripts/fixtures/consumidor_falso.py`)
- **T-13 — Contexto de acceso, credencial rechazada y configuración retenida** Una clave rechazada detiene los envíos sin perder nada; al renovar la clave se reanudan solos. (`skills/knowledge-services/backends/_delivery.py`, `skills/knowledge-services/scripts/test_delivery_acceso.py`, `skills/knowledge-services/backends/kairos.py`)
- **T-27 — Mantenimiento: oráculo de privacidad al día con el T-42 cerrado de Kairos** La redacción local vuelve a coincidir con el comprobador de privacidad vigente de Kairos y el plugin reconoce su nuevo mensaje de rechazo.
- **T-14 — Construcción del documento: identidad, generación, evidencia del curator y topes** Solo se publica lo aprobado por el curator, con su evidencia y una identidad estable que se puede reconstruir.
- **T-15 — Envío y estado remoto documental: tabla de `document_status`, M2, M3 y entrega incierta** La publicación sobrevive a cortes y timeouts sin duplicar documentos: siempre pregunta al servidor antes de reenviar. (`skills/knowledge-services/backends/kairos.py`, `skills/knowledge-services/backends/kairos_assets/document-status.json`, `skills/knowledge-services/scripts/test_kairos_entrega_documental.py`)
- **T-16 — Revocación, `--check` por manifiesto, `--rebuild` y prueba real de publicación** `knowledge-sync --check` detecta desfases con Kairos y nombra el remedio; las entradas que salen de lo aprobado se revocan sin errores.
- **T-17 — Validador de esquemas por subconjunto y esquemas vendorizados** Los resúmenes de sesión y los hitos se validan contra el esquema de Kairos antes de enviarse, sin dependencias externas. (`agent-kits/shared/schema-subset.py`, `agent-kits/shared/test_schema_subset.py`, `skills/knowledge-services/backends/kairos_assets/session-summary.v1.schema.json`)
- **T-18 — Registro de hitos en `ledger-write.py` con ocurrencias** Cada cambio de estado del ledger deja un registro local de hitos que permite contar reaperturas sin tocar `tasks.md`. (`agent-kits/shared/ledger-write.py`, `agent-kits/shared/test_ledger_write_hitos.py`, `agent-kits/shared/ledger-write.md`)
- **T-19 — Episodios: resumen de sesión e hitos como eventos validados** Los resúmenes de sesión y los hitos del ledger se convierten en eventos validados y redactados, con una identidad estable por ocurrencia. (`skills/knowledge-services/backends/kairos.py`, `skills/knowledge-services/scripts/test_kairos_episodios.py`, `skills/knowledge-services/scripts/fixtures/ledger_hitos/`)
- **T-20 — `episodic-sync.py`: captura, `event_status`, conciliación y prueba real episódica** Nuevo envío del journal y de los hitos a la memoria externa, solo cuando la política de captura del proyecto lo permite.
- **T-25 — Prueba de extensibilidad: segundo adaptador sin MCP por todo el ciclo** Comprobado que cualquier otra memoria, con o sin MCP, se enchufa con un adaptador sin tocar el núcleo. (`skills/knowledge-services/scripts/fixtures/memoria_local_backend/memoria_local.py`, `skills/knowledge-services/scripts/fixtures/memoria_local_backend/memoria-local.py`, `skills/knowledge-services/scripts/test_extensibilidad_sin_mcp.py`)
- **T-21 — Paso de envío episódico en `/dev-cycle` Fase 6 y en `/retro`** El cierre del ciclo y la retro envían el journal y los hitos a la memoria externa cuando está configurada, sin bloquear nunca.
- **T-22 — Configurar memoria externa.** La documentación explica cómo activar Kairos y cómo añadir otro adaptador, con o sin MCP. Describe el motor de entrega compartido y el envío opcional de resúmenes de sesión e hitos.
- **T-28 — `ledger-archive.py` archiva la evidencia de las tareas completadas de fases cerradas** El archivador del ledger también mueve al histórico la evidencia de las tareas cerradas, para que los ledgers largos no superen el tope de lectura. (`agent-kits/shared/ledger-archive.py`, `agent-kits/shared/test_ledger_archive.py`, `agent-kits/shared/README.md`)
- **T-23 — Barrido de nombres retirados, multi-runtime y suite completa** Comprobado que la integración funciona igual en Claude Code, Codex y OpenCode.
- **T-24 — Guion de CA-20, arnés completo y evidencia contra el servidor real** Integración con Kairos verificada contra un servidor real de pruebas. (`tests/integration/kairos-it.py`, `tests/test_kairos_it_harness.py`, `docs/roadmap/2026-11-26-kairos-memory/testing/kairos-it-real.md`)
- **T-30 — Un veredicto limpio posterior supera los gaps pendientes de intentos anteriores** Un gap corregido y verificado por una revisión posterior limpia ya no bloquea el archivado ni la aprobación de la tarea.
- **T-31 — Instalador: escritura atómica a través de junctions en Windows** El instalador funciona en Windows cuando la carpeta de usuario o un fichero de configuración pasan por una junction (OneDrive, carpetas redirigidas). (`install/install.mjs`, `install/manifest-auth.mjs`, `tests/installer.test.mjs`)
- **T-29 — Mantenimiento: oráculo de redacción tras la fase 10 de Kairos** La redacción local sigue al día con el comprobador de privacidad de Kairos tras su fase 10. (`agent-kits/shared/fixtures/privacy-oracle-copy.py`, `agent-kits/shared/fixtures/privacy-client-copy.mjs`, `agent-kits/shared/fixtures/redaction-cases-copy.json`)

### Changed — iniciativa `difusion-v4` (2026-12-09)

- **T-01 — `release.yml` prepara también la publicación en npm** Cada release adjunta el tarball npm y envía el mismo artefacto a staging con procedencia verificable para su aprobación con 2FA.
- **T-02 — README que explica el valor en el primer pantallazo (EN y ES)** El README presenta en su primer pantallazo qué hace custom-agents, cómo se instala y una demo animada del flujo. (`README.md`, `README.es.md`, `tests/test_readme_claims.py`)
- **T-03 — Demo animada del flujo, reproducible y sin herramientas externas** El repo incluye una demo animada del flujo, regenerable con un script, y el guion para grabar el vídeo.
- **T-04 — Vídeo de la demo automatizado con VHS (MP4 y GIF)** El vídeo de la demo se regenera con un comando a partir de un guion versionado. (`docs/demo/demo.tape`, `scripts/demo/record.py`, `docs/demo/video-script.md`)

## [4.0.0] - 2026-12-08

### Fixed — iniciativa `auditoria-astra` (2026-11-24)

- **T-12 — Tests desacoplados del ledger y el plan reales de una iniciativa (hallazgo del orquestador)** Las pruebas del repo ya no dependen del ledger ni del plan reales de una iniciativa, así que cambiar su estado, cerrarla o archivarla no las rompe.
- **T-01 — qa-gate: un verde que contradice sus propios resultados (hallazgos 1 y 6)** La puerta de QA ya no da verde cuando un test individual falló o cuando una justificación de flaky es ambigua entre proyectos.
- **T-14 — Registro estructurado de revisión (reducido tras T-44 de plugin-audit-2; diseño común con T-02)** Las revisiones se registran de forma estructurada y la aprobación de cada tarea ya no depende de interpretar la prosa de la cabecera.
- **T-02 — ledger-write: verdict limpio sin evidencia de las lentes y `Cerrada` obsoleta (hallazgos 2 y 18)** Una revisión sin resultados de las lentes ya no cierra tareas, y la fecha de cierre refleja el último cierre.
- **T-06 — scope-check: renombrados, rutas con espacios y presupuesto de llaves (hallazgos 7, 14 y 17)** La puerta de alcance ya no deja pasar renombrados desde fuera del alcance, acepta rutas con espacios y rechaza expansiones de llaves desproporcionadas.
- **T-08 — Consola: no releer ni reproyectar el ledger en cada sondeo (hallazgo 15)** La consola deja de releer el ledger entero en cada sondeo y consume mucha menos CPU con varias pestañas abiertas.
- **T-03 — Instalador: escritura atómica sin pérdida de datos y desinstalación de OpenCode (hallazgos 3, 10, 11 y 12)** El instalador ya no puede dejar una configuración truncada, pisar una edición concurrente ni ampliar permisos, y al desinstalar OpenCode retira su propia entrada.
- **T-13 — Journal: el texto de los turnos no se persiste; solo la extracción mínima (hallazgo 4, decisión 2026-11-24)** El plugin ya no guarda el texto de los turnos: solo las decisiones y los pendientes extraídos para el journal.
- **T-05 — knowledge-sync y outbox: identidad única por publicación (hallazgo 8)** Dos publicaciones simultáneas de conocimiento al mismo backend ya no se cruzan ni asocian el recibo al lote equivocado.
- **T-07 — Publicación: verificador obligatorio ausente y exports enlazados (hallazgos 13 y 22)** Una release ya no se publica si falta un verificador obligatorio y la comprobación de exports rechaza enlaces como lo hace el escritor.
- **T-09 — Hooks: validación de grupos en el linter y lanzador con Python no ejecutable (hallazgos 19 y 20)** El linter da un error claro ante grupos de hooks inválidos y el lanzador de hooks salta un Python no ejecutable.
- **T-04 — jira-sync: idempotencia de la creación tras un timeout (hallazgo 5)** Reanudar tras un corte ya no duplica issues en Jira: se reconcilian las altas inciertas antes de crear.
- **T-11 — usage-meter: atribución de tokens por sesión en tareas simultáneas (hallazgo 9)** La medición de tokens ya no atribuye a una tarea los eventos de otra sesión simultánea y avisa cuando solo puede atribuir por proyecto.
- **T-10 — Resolución de kits: un único preámbulo que respete `SHAREDKIT` (hallazgo 21)** Las recetas del plugin resuelven sus kits desde `SHAREDKIT` cuando está definido, sin declarar una instalación parcial.

### Fixed — `plugin-audit-2`

- Las cabeceras y las tablas de revisión reconocen rangos de hasta 500 tareas y ajustan los IDs por número al ledger. Una celda Tarea no reconocida genera un aviso y se aplica a la sección de revisión y a todas las tareas que cita.
- El medidor suma el uso del proyecto en sesiones locales de Codex y OpenCode y avisa cuando una ventana queda sin medir. La búsqueda de transcripciones de Codex se acota a las fechas de la medición.
- El aviso de arranque ya no acusa de ilegibles a `CALIBRATION.md` y `README.md` del roadmap.
- Se retira el comando `confluence-pull` duplicado y el linter vigila las colisiones de nombre entre comandos y skills.
- Los comandos y el agente de seguridad dicen lo que hacen: el ADR se propone en lugar de escribirse, el implementer implementa y nemesis tiene alternativa en serie.
- Los comandos de informe dicen qué escriben y usan un temporal portable; `plugin-panel` solo se activa con disparadores con sujeto.
- El guardarraíl del implementer también deniega `git checkout -- .`, `git restore .` y `git checkout -f`.
- `code-health` termina en un tiempo acotado sobre repos grandes y excluye directorios generados.
- El manual PDF se regenera con un generador reproducible del repo y su verificación vuelve a verde.
- Una sesión cuyo cierre coincide con un disco atascado ya no pierde su entrada del journal sin avisar: la captura queda en cola y el siguiente arranque lo dice.
- `roadmap-sync` ya no reescribe la columna Estado descriptiva de un índice ni deriva estados de ledgers antiguos o demasiado grandes para verificarlos.
- `ledger-write verdict` y `ledger-archive` localizan bien las secciones de revisión cuando el ledger tiene una valla de código antes de ellas; antes los desplazamientos se corrían y un veredicto podía caer en mitad de una fila de tabla.

### Changed

- El brief de cada tarea trae la regla TDD esencial y el subagente ya no carga la skill completa.
- El revisor lee solo la tabla de lentes que necesita, no toda la skill de revisión adversarial.
- Los ledgers avisan antes de crecer, se archivan por fase y la revisión lee solo la fase en curso.
- El arranque de Claude Code ya no repite el listado de skills; Codex y OpenCode lo conservan.
- Los comandos de Codex y OpenCode que no despachan agentes ya no llevan la cabecera de orquestación.
- El perfil lite del ciclo de desarrollo pasa a ser un preajuste de subagentes (secuencial, brief de 6.000 caracteres, writer del ledger obligatorio); un `perfil: lite` existente conserva el mismo brief.
- `/roadmap-metrics` pasa a ser `/roadmap-status --metrics` (mismo informe, `docs/roadmap/metrics.md`); las skills `llm-pipeline` y `data-collection` pasan a referencias de `backend-practices`, y `confluence-pull` al modo pull de `confluence-publish`, que heredan sus disparadores. 14 comandos y 31 skills.
- La skill training-data-services exporta ahora los casos cerrados a posteriori (`export-cases.py`: JSONL determinista con petición, brief, referencias de commits, veredictos de revisión y los pasos y herramientas de la transcripción local de cada runtime, nunca el razonamiento); Gold es un `gold.jsonl` humano opcional atado al hash del caso. Se retiran la captura de casos en vivo y la capacidad `training`: un `training.json` antiguo solo da un aviso en `/doctor`.
- Los agentes dicen dónde leer cada skill (`skills/<x>/SKILL.md`) y funcionan igual en los tres runtimes.
- `plugin-dev` pasa a llamarse `project-extensions` y sirve en cualquier proyecto: crea agentes, skills, comandos, hooks, tools y MCP propios para Claude Code, Codex y OpenCode.
- Los cuerpos de agentes, comandos y skills ya no repiten su description; `/dev-cycle` carga el cierre solo al llegar a esa fase; cada agente y comando resuelve el kit una sola vez; los fragmentos de conocimiento y capacidades se leen solo cuando aplican; el implementer carga un núcleo corto y lee el flujo clásico solo sin brief; los agentes genéricos dejan de cargar reglas que solo valen para el repositorio del plugin.
- Las tareas pasan solas por En marcha, En revisión y Completada en cualquier runtime, y el dashboard lo muestra en vivo; el plugin mantiene al día el ledger, el plan, la spec y el índice de cada iniciativa, y el panel muestra la fase real.
- `ledger-archive --fases-cerradas` archiva las revisiones de una fase cerrada sin perder el veredicto de cada tarea.
- La vía rápida cierra sin entrevista de retro.
- Los hooks añaden menos latencia por prompt y por edición, y se ejecutan y prueban por el mismo lanzador (se eliminan los scripts shell que nadie ejecutaba).
- La CI es unas 2,5 veces más rápida: pytest corre en paralelo y ninguna suite se repite.
- El instalador comprueba en un único sitio que cada ruta que escribe o borra queda dentro de su destino; lo que instala no cambia.
- La búsqueda de memoria técnica ya no mantiene un índice SQLite que no aceleraba nada.
- El servidor del panel se queda en el transporte y la revisión de planes; la consola, el panel servido y la copia exportada sanean con un único módulo.
- Todos los tests se nombran por lo que comprueban, no por la iniciativa que los creó, y una puerta lo mantiene.

### Removed — CAMBIO ROMPEDOR, versión mayor (4.0.0): se retiran los backends Kwipu y Graphiti (`plugin-audit-2`, 2026-11-19)

- **Cambio rompedor.** El plugin ya no incluye los adaptadores Kwipu (`markdown-export`) y Graphiti, `kwipu-project-add.py`, sus guías y ejemplos, ni las capacidades `kwipu`/`graphiti` de `/setup` y `/doctor`. Una `taxonomy.json` que aún los declare no es un error al cargar: `knowledge-sync.py --backend <id>` sale con código 2 y el mismo aviso «no se encontró un adaptador» que cualquier otro `type` sin adaptador, y `/doctor` no pinta fila para ellos. La plantilla de taxonomía por defecto ya no declara backends ni `routing`.
- **Lo que no cambia.** La memoria local (`docs/knowledge/`: ADR, gotchas, lecciones, `approved/`, curación, journal y `knowledge-find.py`) funciona igual que antes, sin ningún servicio. El marco `knowledge-services` se conserva — cargador de adaptadores por `type` con el contrato de seis funciones, `routing` cerrado, `knowledge-sync.py`, la outbox de recuperación y el registro de capacidades — **sin adaptadores incluidos**: un proyecto puede enchufar un backend propio.
- **Cómo migrar.** Si no usabas ninguno de los dos servicios, no hay nada que hacer. Si los usabas: sigue con la memoria local sola (quita los backends `kwipu`/`graphiti` y sus claves `routing.<id>` de `.claude/knowledge-services/taxonomy.json`, o déjalos: ya no publican nada), o escribe un adaptador para el servicio de memoria que prefieras y cárgalo desde `backends/<type>.py` o con `--backends-dir` (hay un adaptador de prueba en `skills/knowledge-services/scripts/fixtures/`). `kairos install` es una opción entre otras, nunca un requisito. Los datos ya publicados (la carpeta `kwipu-export/`, el grafo de Graphiti) no se tocan.
- **Recuperar el código.** Los dos adaptadores están en el historial de git: etiqueta `v3.3.0` (commit `fb3bb37`) y commit `21ad63f` de la rama `plugin-audit-2` (justo antes de la retirada). El cliente MCP de Graphiti es `ClienteMCP` en `skills/knowledge-services/backends/graphiti.py` de ese commit; no envía cabecera `Authorization: Bearer`.
- La suite de regresión «ningún hook hace red» pasa a ser `tests/test_hook_network_egress.py` (se quitaron las comprobaciones específicas de Graphiti); el panel del plugin ya no lee manifiestos de adaptador y lista los backends declarados con la fecha de su outbox.
- El cargador de backends de memoria ya no conserva una lista de backends retirados: un `type` sin adaptador recibe siempre el mismo aviso, y el panel del plugin muestra cada backend declarado como configurado o deshabilitado.

## [3.3.0] - 2026-11-10

### Fixed — iniciativa `plugin-audit-remediation`, fase 1: seguridad y pérdida de datos (2026-11-09)

- El worklog de Jira ya no pierde el banco de horas: un estado con BOM se lee, uno ilegible o con tipos erróneos detiene la ejecución sin escribir, el guardado es atómico y se rechazan fechas futuras, horas negativas o no finitas y números de configuración inválidos. `usage-meter.py` ya no sobrescribe un `usage-state.json` ilegible: `start`/`close` salen con exit 3 sin escribir y la medición degrada a estimación, y `/doctor` muestra ⚠️ con el arreglo.
- La puerta de QA ya no da verde cuando todos los tests se saltaron; un `results.json` con BOM o con forma inesperada recibe un rojo claro en vez de un traceback.
- El instalador `npx` ya no ejecuta un lanzador `claude`/`codex` plantado en el directorio actual, detiene el proveedor en vez de reescribir un JSON ilegible que debe fusionar, desinstala los demás proveedores cuando un manifiesto no se puede verificar, acepta un HOME o unos dotfiles enlazados sin dejar de rechazar los enlaces dentro del proyecto con un error propio, copia desde un clon los mismos ficheros que el paquete npm y avisa cuando escribe una ruta absoluta en configuración de proyecto que se puede compartir. Las CLI y los hooks se lanzan con `NoDefaultCurrentDirectoryInExePath=1`, así que un `node.bat` plantado en el proyecto nunca lo ejecuta un shim de npm.
- El tráfico a Graphiti, que solo va a hosts locales o privados, ya no pasa por `HTTP(S)_PROXY` ni por el proxy del sistema.
- La implementación se despacha siempre a la identidad nativa `implementer`, también en el perfil `lite` y con subagentes frescos, para que su guardia nativa aplique.
- Las puertas fallan cerradas: si en modo `auto` no se puede evaluar el diff se activan las lentes de seguridad y rendimiento, y la guardia del implementer deniega `git reset --hard`, `git clean` forzado, borrar ramas remotas, las formas de `git branch -D` y `git stash drop|clear` (opciones largas por cualquier prefijo), además de la configuración git fuera de una lista blanca corta (`-c`/`--config-env` en línea y escrituras de `git config` solo para `user.name`, `user.email`, `core.quotepath`, `commit.gpgsign` (solo a verdadero), `init.defaultBranch`, `color.*`, `advice.*`, así que `alias.*`, `include.*`, `core.editor` y similares se deniegan) y de las variables `GIT_*` (incluidas `GIT_CONFIG_*`), `HOME` o `XDG_CONFIG_HOME` en órdenes que ejecutan git. Evita accidentes y formas conocidas; no es un sandbox.

### Fixed — iniciativa `plugin-audit-remediation`, fase 2: funciones documentadas que no funcionaban (2026-11-09)

- Al arrancar se vuelve a citar la última entrada del journal aunque haya varias iniciativas activas o más de 1 MiB de ledgers; el bloque de sesión agrupa las iniciativas al 100 % pendientes de `/retro`, sin líneas opacas ni rutas absolutas, y Claude Code también reinyecta el contexto tras `/clear`.
- La vía rápida de `/dev-cycle` ya puede cerrar QA: el ledger ligero declara el marcador «sin UI» y `qa`/`coverage-check` lo aceptan, el implementer trabaja sin `improvement-plan.md`, la Lente A exige la evidencia del rojo con TDD activo y quick-implement encuentra el método también en Codex.
- Los paneles muestran primero las iniciativas más recientes y dicen cuántas antiguas quedan fuera; el progreso de los ledgers grandes sale de su resumen en vez de un `too_large` falso; la consola puede continuar o revisar planes grandes o sin `improvement-plan.md`, y un plan creado con el panel abierto ya tiene página.
- El índice de sesión muestra primero las piezas del ciclo (planner, qa, reviewer, tdd, `/setup`, `/work-resume`…) en vez de recortar por orden alfabético, y respeta `sesion.indice: false` aunque `dev.json` tenga BOM.
- La puerta de alcance, la cobertura de QA y el volcado a Jira trocean el ledger como ledger-lint: un ejemplo dentro de un bloque de código o una sección de notas ya no amplía el alcance ni crea tareas fantasma, y la Verificación en sub-lista llega entera a Jira; ledger-lint ignora un resumen citado y rechaza un estado de ledger fuera del vocabulario.
- «Seguir» tras el 3.er intento de revisión es un camino ejecutable: `ledger-write.py review --attempt 4 --new-cycle-ok "<cita>"` abre un ciclo nuevo acotado con el OK del usuario citado en la cabecera; los commits de tarea tienen un único dueño y procedimiento (P4 del implementer), que la Fase 6 solo verifica.

### Fixed — iniciativa `plugin-audit-remediation`, fase 3: rendimiento de procesos (2026-11-10)

- El arranque de sesión abre cada ledger y el estado del medidor una sola vez y lee la memoria técnica una vez para todas sus consultas: la mitad de tiempo con la misma salida; `usage-state.json` deja de crecer con cada transcript (de 4 MB a ~100 KB) sin cambiar ninguna medida.
- Los hooks lanzan menos procesos en Windows: al terminar un subagente el estado se calcula en un solo Python y no se repite si no ha cambiado, cada turno del usuario se captura sin cargar el journal entero y ningún hook arranca un segundo Python solo para cerrar un job vacío.
- El panel servido ya no recalcula el progreso en cada sondeo ni deja esperando al resto de rutas mientras lo hace, y la consola solo arranca los CLI de sesiones nativas en la vista Sesiones, cada vez más espaciados si nada cambia, recuerda los runtimes instalados y da plazo a la lectura del resumen de revisiones.
- Las puertas tardan menos con los mismos resultados: scope-check mira el disco una vez por patrón, el archivado de ledgers grandes y code-health ya no recorren cada carácter, el brief de una tarea valida el ledger sin lanzar otro Python y la barra de estado solo arranca Python cuando cambia el roadmap.

### Fixed — iniciativa `plugin-audit-remediation`, fase 4: consumo de tokens (2026-11-10)

- Los roles ya no releen la selección de capacidades ni las integraciones en cada despacho: el orquestador las resuelve una vez por ciclo y se lo dice a cada rol («sin integraciones» si no hay ninguna), y el brief de la tarea lo indica.
- El flujo completo de `/dev-cycle` y `/doctor` cargan mucho menos texto por defecto: las recetas de revisión visual del plan y las notas internas de `/doctor` viven en su propia referencia (viaja con el kit a todos los runtimes) y solo se leen si hacen falta, y `scope-check` imprime su remedio en vez de repetirlo dos prompts. La vía rápida sigue ahorrando al menos 6.000 tokens estimados.
- El bloque de arranque de sesión y cada brief de tarea traen la ruta del kit activo, entre comillas simples para que un nombre de directorio no ejecute nada al pegar la línea en Bash (la receta de resolución de los roles la respeta y los orquestadores la pasan en cada despacho), así que un subagente sin `CLAUDE_PLUGIN_ROOT` ya no ejecuta el `find` de resolución.
- OpenCode reutiliza el contexto de sesión, una ranura por sesión, hasta que cambia lo que cita (sin recomponerlo por evento ni a los 30 segundos, y los cierres de turno o reescrituras del journal que dejan intactas las líneas citadas ya no lo recomponen), y solo los agentes con la herramienta `Agent` reciben la instrucción de delegar en las exportaciones de Codex y OpenCode.
- Arreglos menores: los documentos de revisión nombran la Lente D y la guardia global de ADR-023; las piezas distribuidas ya no citan rutas de memoria que no viajan; la cookie de la consola es por puerto, siete códigos de error más tienen mensaje y el chat anuncia solo sus mensajes nuevos, en una región viva aparte; `release.py` bloquea ante una `.MANUAL-COPY` pendiente; `ledger-lint` avisa de las tareas completadas sin `RED:` con `tdd: true`; las sesiones del journal recuperadas tarde ya no se atribuyen a la iniciativa vigente; `/doctor` avisa si falta `node`; la caché de la barra de estado funciona con rutas cortas 8.3.

## [3.2.3] - 2026-11-09

### Fixed — resolución de la raíz del plugin y doctor (2026-11-09)

- Los comandos, skills y agentes ya no ejecutan scripts de una versión antigua del plugin, de un fixture de tests ni de una copia temporal. Cada búsqueda prueba primero `${CLAUDE_PLUGIN_ROOT}`, que Claude Code sustituye por la versión que está corriendo en el contenido de comandos, skills y agentes. Si no está, busca la raíz del bundle por su marcador `agent-kits/shared/ledger-lint.py`, que solo existe en un bundle real. Recorre las raíces de una en una (proyecto, después las cachés del marketplace de este plugin y por último las de usuario), cada una acotada a la disposición real de una instalación, y se detiene en la primera con resultado. Dentro de una caché elige la versión más alta; el clon del marketplace y las copias `synced/`, `.staging/`, `plugin-install-*` y `temp_git_*` quedan fuera por profundidad o por raíz, y se excluyen los temporales y worktrees de Claude Code bajo cada raíz. Sin resultado la variable queda vacía, así que las comprobaciones de vacío existentes siguen avisando, y las piezas con las que se desarrolla el propio plugin prefieren la copia de trabajo. Antes, un `head -1` a secas devolvía la primera coincidencia del disco: en una máquina como esta, la versión más antigua de la caché, una copia sincronizada 1.21.0 o un mutante de revisión.
- La receta PowerShell de `/dev-cycle` (Codex en Windows) sigue el mismo criterio. Los agentes y comandos generados para Codex y OpenCode anteponen las raíces de su runtime; las skills viajan sin traducir y conservan el orden de Claude Code. El paquete portable de `scripts/export-skills.py` resuelve sus propios kits. `tests/test_plugin_root_resolution.py` ejecuta cada caso en bash y PowerShell sobre una instalación realista de los tres runtimes. La vía rápida de `/dev-cycle` sigue ahorrando 6.012 tokens estimados, como antes (mínimo 6.000).
- `/doctor` ya no marca `alcance` de `.claude/dev.json` como clave desconocida, y valida `alcance.excluir` igual que `scope-check.py`.

## [3.2.2] - 2026-11-06

### Fixed — iniciativa `external-session-discovery` (2026-11-06)

- **T-01 — Transporte JSON acotado y propio** Captura JSON nativa con tamaño, plazo y exit0 comprobados; cierre de auxiliares mediante propiedad del transporte existente. (`skills/plugin-panel/scripts/console_transport.py`, `tests/test_console_transport.py`)
- **T-02 — Inventarios de los tres runtimes** Descubrir metadatos externos de Claude/OpenCode y conservar Codex exact-cwd; sin turnos, adopción ni control de sesiones externas.
- **T-03 — Contadores y guía honesta** Distinguir lectura vacía incompleta de cero confirmado y conservar deduplicación; guías ES/EN de alcance local y versiones compatibles.
- **T-04 — Validación y entrega** Regresión completa, revisión independiente y contraste con Claude CLI; evidencia local sin atribuir validación al otro ordenador. (`docs/roadmap/2026-11-06-external-session-discovery/**`, `docs/roadmap/README.md`, `CHANGELOG.md`)

### Fixed — iniciativa `nemesis-remediation` (2026-11-06)

- **T-01 — Vistas Atlassian seguras** Metadatos Atlassian como texto, configuración JSON segura y etiquetas JQL confinadas al literal; renderer y referencias coherentes.
- **T-02 — Conversión PDF segura** PDF con sandbox activo y JS/red desactivados por defecto; excepciones explícitas y salida atómica preservada. (`skills/to-pdf/**`, `tests/to-pdf*.test.mjs`)
- **T-03 — CI con permisos acotados** Acciones por SHA, secretos por paso, permisos mínimos y build de release separado del publicador. (`ci.yml.MANUAL-COPY`, `release.yml.MANUAL-COPY`, `headless.yml.MANUAL-COPY`)
- **T-04 — Herramientas opcionales verificadas** Herramientas opcionales con pins y hashes, extracción segura y propiedad verificada; no sobrescribir instalaciones ajenas o modificadas.
- **T-05 — Regresión, revisión y entrega** Regresiones, revisión independiente y documentación bilingüe de la remediación; sin publicación npm ni release.

### Fixed — iniciativa `audit-remediation` (2026-11-05)

- **T-01 — Instalador y propiedad** El instalador autentica la propiedad, separa las cachés compartidas y recupera copias interrumpidas mediante staging firmado. (`install/**`, `tests/installer.test.mjs`, `tests/install-auth.test.mjs`)
- **T-02 — Hooks y briefs** Los hooks limitan los marcadores a docs y los briefs conservan criterios anidados y diseño relacionado. (`hooks/run-hook.mjs`, `agent-kits/shared/task-brief.py`, `tests/test_audit_briefs.py`)
- **T-03 — Ledger, alcance y retro** El ledger conserva rutas Unicode y permisos, detecta conflictos y admite continuidad acotada del histórico.
- **T-04 — Publicación y curación** La publicación revalida la cola y las proyecciones; protege exclusiones obligatorias y conserva el origen del conocimiento. (`skills/knowledge-services/**`, `skills/confluence-publish/scripts/confluence-scope.py`, `agent-kits/shared/knowledge-curation.py`)
- **T-05 — Sesiones y consola** Las sesiones recuperan turnos fallidos y controlan envíos concurrentes, limpieza de procesos y buffers. (`skills/plugin-panel/**`, `tests/test_console_*.py`, `tests/test_audit_console.py`)
- **T-06 — Exportación portable e interop** Las exportaciones portables incluyen el catálogo correcto y rechazan destinos enlazados antes de escribir. (`scripts/export-skills.py`, `scripts/export-interop.py`, `tests/test_audit_exports.py`)
- **T-07 — Jira y worklogs** Jira redacta comentarios y mantiene la raíz y la configuración del proyecto al generar worklogs. (`skills/jira-sync/**`, `tests/test_audit_jira.py`)
- **T-08 — Lecturas de capacidades y journal** El journal valida sus puntos de E/S y conserva reintentos ante bloqueos temporales de Windows.
- **T-09 — Contratos y documentación** Los contratos de agentes y las guías ES/EN reflejan las correcciones; npm declara sus capacidades de doble uso.
- **T-10 — Regresiones, revisión y entrega** Regresiones reproducidas, revisión con Claude y lentes independientes documentadas con sus límites de plataforma.

## [3.2.1] - 2026-11-05

### Fixed — iniciativa `npm-payload` (2026-11-05)

- **T-01 — Corregir la allowlist con regresiones sobre el tgz** The npm artifact includes the model projection exporter and all PDF editions linked from its README. (`package.json`, `tests/test_npm_payload.py`)
- **T-02 — Documentar y validar la entrega** Bilingual publishing guidance distinguishes GitHub releases from npm publication and verifies the actual tarball before publishing. (`docs/INSTALL.md`, `docs/en/INSTALL.md`, `docs/roadmap/README.md`)

## [3.2.0] - 2026-11-04

### Added — iniciativa `user-handbooks` (2026-11-04)

- **T-01 — Redacción y fuentes verificadas** Detailed Spanish handbooks for subscription efficiency and evidence-based workflows. (`docs/guides/subscription-efficiency.md`, `docs/guides/quality-playbook.md`)
- **T-02 — PDF e integridad editorial** Modern standalone PDF editions with rendered workflows and navigable contents. (`output/pdf/guia-uso-eficiente-claude-codex.pdf`, `output/pdf/guia-resultados-calidad-custom-agents.pdf`, `output/pdf/guia-*.manifest.json`)
- **T-03 — Distribución y cierre** Indexed and verified user handbooks alongside the token efficiency implementation.

### Changed — iniciativa `token-efficiency` (2026-11-04)

- **T-01 — Verified source receipts** Fresh and stale source bytes distinguished without project writes. (`agent-kits/shared/source-snapshot.py`, `agent-kits/shared/test_source_snapshot.py`)
- **T-02 — Compact PM instructions and conditional procedures** Role boundaries, approval gates, canonical formats and original moved procedures preserved.
- **T-03 — Context source measurements** Comparable source footprint reports distinguish eager content, references and estimated tokens. (`agent-kits/shared/context-footprint.py`, `agent-kits/shared/test_context_footprint.py`)
- **T-04 — Documentation distribution and validation** ES/EN docs, portable closure, console checks, review and regressions verified.
- **T-05 — Quantified token scenarios and concise shared policies** Quantified PM input estimates include shared policy loading; detailed receipt guidance stays conditional with an executable portable closure.

## [3.1.0] - 2026-11-03

### Added — iniciativa `second-brain-foundation` (2026-11-03)

- **T-01 — Configuración, formato y origen de las propuestas** Los proyectos pueden exigir formato y declarar quién aporta contenido a cada categoría de conocimiento. (`agent-kits/shared/knowledge-taxonomy-local.py`, `agent-kits/shared/knowledge-curation-rules.py`, `agent-kits/shared/knowledge-curation.py`)
- **T-02 — Plantillas externas y revisión de carpetas** Una skill guía la creación de categorías y plantillas del proyecto; un comando revisa sus carpetas de entrada y prepara candidatos con fuentes. (`skills/knowledge-category-template/**`, `commands/knowledge-category-check.md`, `agent-kits/shared/knowledge-write.md`)
- **T-03 — Ejemplos, documentación, catálogo y regresiones** Documentación y ejemplos explican categorías humanas, de agentes y mixtas, con plantillas propias y destinos configurables.

## [3.0.2] - 2026-11-03

### Fixed

- Normalizar CRLF/CR en la proyeccion de lectura documental igual que el exportador, conservando el SHA de los bytes canonicos: los documentos aprobados con saltos mixtos ya no producen un falso desfase de manifiesto.

## [3.0.1] - 2026-11-03

### Fixed

- Verificar los hashes nativos y metadatos de identidad de Kwipu sin ocultar chunks discrepantes por nombre de fichero; sin hashes se declara incompleto. Advertir expresamente de Graphiti sin evidencia de publicación local conservando la lectura autorizada de grupos externos. El remedio de Kwipu exige regeneración explícita del índice externo.

- Conservar `title` y `tags` aprobados en el frontmatter Markdown de Kwipu, con escape YAML y Unicode. Incluir los metadatos presentes en el hash semántico y la proyección de lectura documental: los exports existentes con metadatos se reescriben una vez y después son idempotentes. Es necesario regenerar el índice externo para ver los campos; las entradas sin ambos conservan el hash histórico.

- Mostrar sesiones Codex externas del proyecto como metadatos de solo lectura, con alcance, resultados parciales y contador de sesiones deduplicado. Renombrar la navegación a Actividad y agrupar señales por identidad reportada de agente/sesión, conservando las herramientas como operaciones. Añadir la ficha con tiempo observado, hasta 150 operaciones recientes y ausencia explícita de tokens/coste en hooks; explicar el opt-in y los límites de los estados en las guías ES/EN de visibilidad.

## [3.0.0] - 2026-10-31

### Changed — iniciativa `memory-integrations` (2026-10-31)

- **T-01 — Separar entrega y selección de servicios** Los servicios externos pasan a memory-integrations; la curación y recuperación locales siguen en core sin depender de un backend.
- **T-02 — Unificar el puerto de integraciones** Los backends usan bindings del puerto común sin duplicar taxonomía, routing, curación ni outbox.
- **T-03 — Documentar y verificar cada recorrido** Workflows ES/EN y PDF explican Kwipu, Graphify y Graphiti, con autorización, recuperación y límites de publicación y lectura.

### Cambiado

- Una consola local sirve proyectos registrados explícitamente en un puerto común, con sesiones/chat nativos, decisiones humanas, planes, kanbans, notas, actividad y memoria local aislados por proyecto. Las capacidades nativas y límites Desktop quedan explícitos. (`control-center`)
- Manual bilingüe rehecho con 27 workflows explicados y diagramas Mermaid reales, conservando referencias avanzadas y ejemplos completos. Incluye PDF español navegable de 126 páginas y manifiesto para verificar sus fuentes. (`handbook-readability`)

- Añadidas guías de implementación y pruebas Go a stack-practices, con selección explícita por proyecto y criterios compartidos por los roles de entrega. (`go-stack`)

- Selección de módulos/perfiles, entrega selectiva protegida y puertos de integración locales al proyecto. Jira/Confluence son adaptadores opcionales; los proveedores de proyecto son abiertos. (`modular-integrations`)
- Ciclo del core desacoplado de llamadas de proveedor y manual detallado bilingüe de workflows del core, Atlassian, Redmine y personalización.
- Preparación de cambio mayor: raíz explícita para opt-ins Jira y conservación de paquetes portable modificados al regenerar.


### Corregido

- Conservar las entradas centrales del ciclo cuando se recorta un catálogo mayor en el índice de inicio, sin elevar los límites de contexto.

- Identifica los hooks propios de Codex con nombres descriptivos y documenta su revisión tras cambiar el plugin; conserva comandos, plazos y aprobación nativa.

### Añadido

- Guías por versión para Laravel, Symfony, Next.js, .NET/C# y C; detección por dependencia exacta de los tres frameworks web y selección explícita de C/.NET.

- Seis skills opcionales para perfiles de voz, producción editorial, relaciones, análisis competitivo, pipelines LLM y recolección de datos, con contrato compartido de comunicación externa. (`pending-skills-integration`)

## [2.3.0] - 2026-10-30

### Añadido

- Ofrece perfil lite opt-in con implementación secuencial, writer obligatorio y briefs completos de hasta 6.000 caracteres; conserva revisión fresca secuencial, TDD elegido, QA, cobertura y Knowledge Gate.

- Diagnostica contexto declarado, observado o desconocido en modelos locales Codex/OpenCode, incluidas proyecciones propias por agente; sondeo opcional de modelos cargados en Ollama, acotado a loopback y sin redirects, inferencia ni descargas.
- Escribe estados del ledger, evidencias RED y cabeceras de revisión con parser compartido, lock cooperativo y reemplazo atómico; conserva evidencias concurrentes, codificación y permisos POSIX, con previsualización de solo lectura y rechazo explícito de lecturas obsoletas.
- Selecciona modelos Ollama por agente mediante configuración explícita de proyecto y proyecciones propias Codex/OpenCode. Conserva exports canónicos, cachés nativas, cambios del consumidor y defaults Claude; mantiene la herencia de proveedor y avisa del effort no admitido.

Validación de entrega (`plugin-optimization`): CI Linux, revisión independiente y gate de cobertura Python de ficheros cambiados superados. La prueba real con Ollama queda aplazada por decisión del usuario; la inferencia local real y la calidad del modelo siguen sin verificar.

## [2.2.0] - 2026-10-30

### Cambiado

- Comparte una lectura de contenido por fichero en el selector de lentes, conservando decisiones C/D, motivos, exclusiones, detección binaria y lecturas UTF-8 acotadas.
- Conserva las rutas del MultiEdit estándar en los hooks de documentación y ledger, muestra el siguiente ledger cuando el primer progreso está repetido y recorre las líneas minificadas largas en tiempo lineal.
- Carga el detalle de fases de dev-cycle bajo demanda desde su kit privado, conservando puertas de calidad, recetas de revisión visual y dueños de Jira/conocimiento en los adaptadores nativos.
- Compone el contexto de SessionStart con un intérprete Python en los tres runtimes, conservando recuperación del journal, orden y topes del contexto, y la entrada shell directa.
- Carga el detalle de consulta de memoria gobernada solo cuando el consumidor tiene `docs/knowledge/`, conservando consultas por rol, doctrina de estimación, journal y contexto de código.
- Las ediciones del ledger comparten un hook Python y un análisis para validación y progreso, conservando los avisos y el debounce atómico entre llamadas concurrentes. Se mantienen los wrappers antiguos separados; el panel reconoce ambas versiones completas de handlers OpenCode.
- Las ediciones de documentación crean el marcador de sincronización pendiente directamente en Node en los tres runtimes, conservando exclusiones y evitando arrancar Python o shell. Las entradas inválidas y los marcadores existentes inseguros informan sin bloquear la edición.

## [2.1.0] - 2026-10-29

### Changed — Optimización del plugin, fase 1

- **T-01 — Benchmark de hooks y tokens.** Añade fixtures versionadas, proyectos temporales, calentamiento descartado y fallos estructurados; informa variabilidad y tokens estimados. Difiere imports exclusivos de ejecución en el helper de limpieza.
- **T-02 — Prefiltro de la guardia nativa.** Evita Python para identidades exactas no protegidas, manteniendo la evaluación protegida y el fallback conservador. Informa la mejora medida sin un porcentaje mínimo para F1.
- **T-03 — Arranque y captura de prompts.** Declara timeout de 30 s en SessionStart y usa Python aislado en captura, conservando redacción y opt-outs de privacidad.
- **T-04 — Temporales SQLite.** Elimina archivos regulares antiguos solo de dueños confirmados muertos, conserva archivos recientes y dueños vivos o inciertos y limpia ambos archivos propios tras reconstruir.
- **T-05 — Arranque de statusline.** Usa un Python aislado cuando falta caché y ninguno en un acierto válido, manteniendo formato y evitando alias WindowsApps.
- **T-06 — Catálogo más corto.** Mantiene las 52 descriptions dentro de 600 caracteres, con literales de activación y alcance completo; ahorra más de 3.200 tokens fijos estimados. La skill de desarrollo queda dentro de 200 líneas con su detalle en una referencia.

### Fixed

- **T-07 — Validación F1 y redacción.** Refuerza las pruebas de prioridad y terminación de procesos, evita análisis de redacción redundantes y actualiza inventarios de validación sin cambiar los plazos de producción.

- **Inventario OpenCode V2.** Lee MCP anidados y estados disabled, agents/commands plurales y las dos formas de skill. Conserva overrides V1 y conflictos entre fuentes, sin inventariar timeouts ni marcar auxiliares como skills incompletas.

## [2.0.1] - 2026-10-27

### Changed — cierre de `catalog-capabilities` y `project-specialization`

- **`catalog-capabilities` cerrada (15/16, T-12 cancelada).** Lo integrado ya salió en 2.0.0; el ledger, la spec y el índice del roadmap lo reflejan ahora, con retro y fila de calibración. La continuidad manual en tres clientes, la UI en Edge y el benchmark de memoria quedan fuera de alcance.
- **`project-specialization` cerrada solo con F1; F2 cancelada.** `project-extensions` (`project-pieces.py`, `/work-context`) ya lee el registro `.claude/pieces.json` y descubre las piezas de proyecto en los tres runtimes, así que el antiguo comando specialize, la escritura del registro, el escaneo del proyecto, la puerta de colisión y el modo proyecto de `export-interop.py` no se construirán. `docs/SPECIALIZATION.md`, `FLOWS.md` §6d y `ROLES.md` (ES/EN donde hay espejo) describen solo lo que existe.
- **`lint_plugin.py` retira la tolerancia `PIEZAS_PLANIFICADAS` / `COMANDOS_PLANIFICADOS`**: ya no queda nada planificado que tolerar, así que una doc que cite una pieza inexistente vuelve a avisar.

### Fixed — citas en el linter del plugin

- **`lint_plugin.py` ya no avisa de `/skills` ni de una ruta de URL como comando inexistente.** `/skills` es nativo de Claude Code y de Codex, y la referencia del adaptador de Kwipu cita entera su URL de salud. El linter vuelve a los 3 avisos de `master`. (`scripts/lint_plugin.py`, `tests/test_lint_plugin.py`, `skills/knowledge-services/references/kwipu-adapter.md`)

## [2.0.0] - 2026-10-22

### Added — iniciativa `panel-redesign`, fase 1 (base)

- El panel incluye Chart.js 4.5.1 sin modificar, con su licencia MIT y un fichero de procedencia; un test comprueba su huella y que no hay otra copia. Una prueba en navegador (Chromium y Firefox, servido y `file://`) confirmó que las páginas exportadas lo cargan con `script-src 'self' file:` sin violaciones de CSP ni peticiones de red.
- Nueva primitiva `redact.anonimizar`: quita del panel la ruta del proyecto, el directorio personal, el usuario del sistema y los correos antes de mostrarlos o exportarlos.
- Las salidas JSON y Markdown del dashboard y el JSON del catálogo del panel quedan fijadas con goldens: el rediseño no puede cambiarlas sin que falle un test.
- `build_panel.py --export <carpeta>` escribe un sitio de siete páginas con menú accesible común, paleta WCAG 2.2 AA, gráficos siempre acompañados de su tabla equivalente (el dato ausente se muestra como «sin datos», nunca como 0), Chart.js incluido con su licencia y un `export-manifest.json`. No necesita red, quita rutas, usuario y correos, y nunca sobrescribe ficheros que no son suyos.
- La página Catálogo del panel reúne el catálogo, las extensiones, el workflow y las notas de fuentes, con un gráfico de piezas por tipo y su tabla equivalente; la página Diagnóstico conserva la instantánea de doctor con los mismos rechazos y filtros, sin ejecutar doctor.
- La proyección JSON de `roadmap-dashboard` es ahora una función pura (`vista_json`) que reutiliza el panel, con `--json` y `--md` idénticos byte a byte.

### Changed — iniciativa `panel-redesign`, exportación del panel

- `build_panel.py --html` se sustituye por `--export <carpeta>`; `--json` y `--serve` no cambian.
- El servidor local del panel sirve las siete páginas y sus activos desde una lista cerrada con una CSP estricta, un nonce por arranque en cada script y sin leer disco en cada petición; si Chart.js falta o está alterado, las páginas muestran solo tablas. Los scripts vivos de progreso, memoria, actividad y revisión del plan se cargan como ficheros en su página, y la plantilla de una sola página desaparece.
- `roadmap-dashboard` deja de generar HTML y solo calcula los datos de cartera (`--md`, `--metrics-md`, `--json`); `/roadmap-status` escribe `dashboard.md` y exporta el panel multi-página a `docs/roadmap/panel/`, sin borrar nunca un `dashboard.html` antiguo. `plugin-panel` es ya el único dashboard, y su guía documenta las siete páginas, los dos modos, la CSP de cada uno y la procedencia de Chart.js incluido.

### Added — iniciativa `panel-redesign`, fase 2 (inicio, iniciativas y plan)

- El panel servido ofrece la cartera del roadmap (estado de cada spec, tareas completadas, horas y coste real frente a estimado, procedencia y alertas) con las mismas cifras que el dashboard y el informe de progreso.
- La página Inicio muestra cuántas iniciativas hay en cada estado de spec, el avance global de tareas y el coste real frente al estimado con su procedencia.
- La página Iniciativas es un kanban de solo lectura con una columna por estado de spec; cada tarjeta lleva fecha, tareas, horas, coste, procedencia y sus alertas en texto, y enlaza a su Plan. Dos gráficos, horas y coste por iniciativa, llevan cada uno su tabla; las iniciativas sin datos aparecen en la tabla como «sin datos» y no en las barras.
- La copia estática ahora dice que es una copia estática y cómo verla en vivo (`/plugin-catalog --serve`).
- `agent-kits/shared/ledger-view.py` es una proyección de solo lectura de un `tasks.md` para vistas: tareas con fase y estado (los estados desconocidos van aparte con su literal), horas IA, de supervisión y humanas real y estimado con su procedencia (`—` es `null`, nunca 0), criterios con su casilla, `Verificación` (recortada a 2.000 caracteres) y su salida, dependencias, fecha de cierre, marca «archivado» para tareas con historia en `execution-history.md` (que nunca se lee) y última revisión con sus gaps abiertos. Reutiliza los parsers de `ledger-lint.py` y la lectura acotada de 256 KiB.
- Las tareas pueden llevar un campo opcional `- **Cerrada**: AAAA-MM-DD` que se escribe al marcarlas `completado`; `ledger-lint` valida solo su formato (fecha real) y que no sea anterior a la creación del ledger, y los ledgers sin el campo validan igual que antes.
- Cada iniciativa con plan tiene su página Plan (`plan-<id16>.html`) con un kanban de solo lectura: una columna por estado del ledger, una franja «estado no reconocido» con el literal y una tarjeta por tarea con fase, horas IA con procedencia y nº de gaps abiertos. `plan.html` lista todos los planes, el enlace de la tarjeta de Iniciativas deja de dar 404 y la copia estática escribe una página por plan.
- `api/plan-<id16>` y `api/plan-<id16>-<T-XX>` sirven el kanban y el detalle de tarea (menos de 64 KiB, recortados con indicador explícito, con el texto saneado por el saneador único del panel). Al abrir una tarjeta con clic o Enter se muestran descripción, criterios, verificación y su salida, dependencias, última revisión con gaps abiertos y la marca «archivado»; el foco pasa al detalle, Escape o «Cerrar detalle» lo cierra y devuelve el foco a la tarjeta, y ambos se anuncian en una región `aria-live`.
- El saneador del panel ya no parte la marca `[secreto redactado]` del redactor al recortar texto.
- La página Plan muestra el avance por fase y las horas IA reales frente a las estimadas por fase y por tarea, cada gráfico con su tabla equivalente y la procedencia «(medido)»/«(estimado)»; lo que falta se lee «sin datos», nunca 0.
- El Plan dibuja un burndown de tareas pendientes solo cuando todas las completadas llevan fecha de cierre; si no, dice cuántas faltan y no dibuja un gráfico parcial.
- En servido, el tablero del Plan se refresca cada 5 segundos y mueve las tarjetas sin cerrar la tarea abierta ni perder el foco; si falla la red, conserva lo último con un aviso.
- `plan-review.py` gana la operación de solo lectura `summary`, que devuelve el estado de revisión (sin revisión, pendiente, cambios pedidos, aprobada, obsoleta, no disponible) de varias iniciativas a la vez sin crear ni modificar nada en `.claude/plan-review/`.
- El servidor del panel puede abrir la revisión de un plan de cualquier iniciativa desde la página Plan (`POST api/review-open/<id>`) y publica el estado de revisión de todas (`api/review-summary`, `api/review-current/<id>`), con el mismo token, `Origin`, CSP y tope de 16 KiB de siempre; el navegador solo abre `requested-review`, nunca `plan-ok`.
- Nuevo flag opt-in `--review-panel` (requiere `--serve --project … --review-state-root …`) que activa la revisión del plan desde cada página Plan; `--review-initiative` sigue igual, la copia exportada nunca lleva controles de revisión y el Plan explica cómo activarla.
- Desde la página Plan se puede abrir una revisión del plan, comentar por sección y decidir; el estado de revisión de cada iniciativa se ve como texto en su tarjeta de Iniciativas y en la cabecera del Plan, con las respuestas del agente bajo cada comentario.
- Documentadas las páginas Inicio, Iniciativas y Plan, el campo `Cerrada` del ledger y la revisión del plan desde el panel (`--review-panel`), con las nuevas aristas de contrato E56–E58.

### Added — iniciativa `panel-redesign`, fase 3 (agentes en vivo)

- El historial de agentes en vivo se calcula con reglas puras: tras 60 s sin señal un run queda «sin señal reciente», nunca «terminado» inferido.
- Los eventos de herramienta de Claude Code, Codex y OpenCode se guardan en un anillo acotado (500 eventos o 256 KiB, 24 h) que solo se escribe con `sesion.actividad: true`; cada evento se atribuye a su tarea solo por el comando exacto del medidor, nunca por texto libre, con una cuarentena de 5 s tras cada cambio de ventana.
- Los resúmenes de argumentos van en lista blanca y redactados (el redactor ahora también enmascara `Authorization: Basic …`), sin rutas absolutas, usuario ni correos; el escritor limpia sus propios temporales huérfanos.
- Agentes en vivo recibe un evento por cada herramienta terminada (también las fallidas en Claude Code) sin hacer esperar a la herramienta: el hook corre en segundo plano en Claude Code y Codex.
- Sin `sesion.actividad: true`, el hook de actividad ya no arranca Python: sale en unos 80 ms en lugar de cerca de un segundo.
- En OpenCode, Agentes en vivo recibe también un evento por herramienta terminada, sin hacer esperar a la herramienta y sin enviar al proceso de captura más que lo que necesita el resumen.
- El panel servido ofrece dos lecturas nuevas de actividad: la lista de runs con sus eventos recientes y la línea de tiempo de un run (sus últimos 150 eventos), siempre dentro de 64 KiB y con el texto saneado.
- Nueva vista Agentes en vivo en el panel servido: una fila por run (runtime, rol, inicio, duración, última herramienta y estado) y, al abrirlo, su línea de tiempo con la tarea atribuida o «sin atribuir»; dice qué no aporta cada runtime y que la captura puede tener huecos.
- Inicio muestra en el panel servido los últimos eventos de actividad (agente o sesión, runtime, herramienta, tarea y hace cuánto) con enlace a Agentes en vivo; si la captura está desactivada dice cómo activarla, y la copia exportada avisa de que la actividad solo existe en servido.
- El inventario del panel (`--json`) declara los nuevos registros de actividad por herramienta en los tres runtimes, y una prueba de privacidad comprueba que ni el historial ni las respuestas de actividad ni la copia exportada llevan la ruta del home, el usuario o correos.
- La documentación explica Agentes en vivo: cómo activar la captura de herramientas, qué registra y qué no, sus topes, cómo borrar el historial a mano y qué aporta cada runtime.

### Fixed — iniciativa `panel-redesign`, revisión de la fase 3

- El redactor (resúmenes de actividad y journal de sesión) también enmascara secretos en variables con prefijo (`DB_PASSWORD=`, `API_TOKEN=`, `AWS_SECRET_ACCESS_KEY=`, `PGPASSWORD=`), `curl -u usuario:clave` y `mysql -p<clave>`.
- Una ráfaga de herramientas en paralelo ya no pierde la mayoría de sus eventos mientras se escribe el historial; las herramientas MCP de Codex hacen un único intento de escritura, sin reintentos; el resumen de `apply_patch` ya no consume CPU con líneas muy largas; OpenCode registra el evento de herramienta antes de las notificaciones posteriores.
- La «Actividad reciente» de Inicio vuelve a refrescarse cuando la pestaña vuelve a estar visible, y la API de actividad valida el historial sin recargar un módulo por evento.
- El redactor tapa una credencial de `curl`/`mysql` siempre que el programa aparece antes en el mismo comando: tras `sudo`, `--`, `timeout` o `$(`, dentro de comillas (`sh -c "…"`, `ssh host '…'`) y cuando un apóstrofo de prosa abre una comilla suelta; el valor de una opción que contiene el nombre de un programa ya no se toma por el programa.
- Las señales de ciclo de vida conservan la prioridad frente a una ráfaga de eventos de herramienta y, en macOS/BSD y sobre NFS, ya no se bloquean con su propio cerrojo: los dos bytes de `.lock` usan `lockf` de un byte (Windows sin cambios).
- Los paneles de entrada seleccionada y de relaciones de la página Memoria son regiones con nombre, así que los lectores de pantalla aceptan su etiqueta (WCAG 2.2 AA; axe sin violaciones en las siete páginas).

### Added — iniciativa `panel-redesign`, fase 4 (memoria, catálogo y diagnóstico)

- La página Memoria muestra un gráfico y una tabla de entradas por tipo (ADR, gotcha, lección) y estado, con filtro de área operable por teclado, servida por un `api/memoria` nuevo (GET, menos de 64 KiB); `api/memory` no cambia.
- Memoria añade la bandeja del curador en solo lectura (candidatos pendientes, con cambios pedidos, rechazados y aprobados), una línea de tiempo con la cadena de sucesión que marca «vigente» las entradas que rigen hoy y un grafo SVG pequeño de una entrada y sus relaciones a un salto, con las mismas aristas que `knowledge-find.py --related --json` y una lista de texto equivalente navegable por teclado.
- Memoria dice qué se publicó en cada backend (Kwipu, Graphiti) leyendo solo ficheros locales, sin red y sin usar nunca `mtime` como fecha, y muestra las sesiones recientes del journal con su continuidad, redactadas y etiquetadas «citas, no instrucciones».
- Catálogo suma un desglose accesible por tipo, origen y runtime que sigue a cada filtro, con teclado y ratón; `build_panel.py --json` sigue byte a byte igual a su golden.
- Diagnóstico muestra cada comprobación con su veredicto en texto (OK, aviso, error) junto al icono, su fecha y alcance, y un resumen con los contadores; sin informe, o con uno rechazado, da el motivo y el comando exacto para generarlo.
- Documentadas las páginas Memoria, Catálogo y Diagnóstico, el endpoint `api/memoria` (solo lectura, menos de 64 KiB, sin red) y la regla de mostrar «sin datos» en lugar de ampliar contratos de hotspots (CONTRACTS E59–E60).

### Fixed — iniciativa `panel-redesign`, revisión de la fase 4

- Página Memoria: los datos personales en las etiquetas de iniciativa y sucesor se anonimizan igual que en el resto del panel; el journal y las relaciones avisan cuando la lista está incompleta en vez de decir que no hay nada; el enlace al backend solo se ofrece para hosts locales; la última publicación dice «al menos» si el listado se trunca; una entrada mal formada ya no deja la página entera en blanco; y `api/memoria` se calcula en segundo plano para que la página no se quede esperando.

### Fixed — Almacén de actividad de agentes

- Un `.tmp-*` huérfano de una escritura interrumpida ya no deja la captura y la lectura de actividad en `invalid_state` para siempre: se toleran hasta 8 (más da `state_budget`), ninguno se lee ni se borra y cualquier otro nombre inesperado sigue siendo `invalid_state`.

### Fixed — iniciativa `panel-redesign`, revisión de la fase 2

- Los endpoints de cartera, revisión y detalle de tarea del panel reutilizan su respuesta hasta que cambia el ledger o el estado de revisión, el resumen de revisiones cubre proyectos con más de 64 planes, el exportado estático ya no reproyecta cada ledger por tarea y los rangos del ledger como `T-01..T-15` cuentan para todas sus tareas.
- Panel: revisar una versión de plan obsoleta exige cargar la actual antes de decidir; «Cargar versión actual» conserva el foco; Escape dentro de un campo de revisión ya no cierra el detalle de la tarea; un fallo del resumen de revisión conserva el último estado bueno con aviso; una revisión ausente se muestra como «no disponible».
- `ledger-lint` lee las filas `Estado` y `Fecha` de la cabecera en tiempo lineal, así que un `tasks.md` preparado ya no puede bloquear el panel; un resumen de revisiones al que se le acaba el plazo devuelve lo ya leído como `partial`.
- Las acciones de revisión del panel (refrescar, guardar, enviar, abrir) se ven al instante en la revisión actual y en el resumen de la tarjeta, y «Cargar versión actual» conserva el foco; la expansión de rangos del ledger tiene un presupuesto global con aviso explícito; un registro de revisiones lleno ni escribe antes de contestar 429 ni desplaza la entrada de escritura del orquestador; las firmas de caché cubren el contenido, así que un `[ ]`→`[x]` con el mismo mtime se ve al momento.
- Las cachés de cartera y plan firman el contenido con la lectura protegida del panel (sin symlinks, sin bloqueos con FIFO, con tope de bytes) y aciertan con el sondeo real de 10 s; el Plan muestra el aviso de «rangos de tareas sin expandir»; los ledgers de 1.000 tareas se proyectan en menos de 2 s; una escritura de revisión que acaba en timeout o en respuesta demasiado grande descarta la caché de revisión.
- El kanban de Iniciativas ya no depende de una lectura lenta de la cartera en frío: el servidor la calcula al arrancar, la recalcula en segundo plano y la página dice «Calculando la cartera… (reintento en 3 s)» hasta que llega; las tarjetas de progreso de Inicio enlazan a su Plan y el hash de lectura pasa a un «Detalle técnico» cerrado; Agentes en vivo dice que la actividad está desactivada (opt-in) y cómo activarla; el análisis de metadatos de piezas de proyecto es unas dos veces más rápido con bloques largos.

### Changed — Archivado del ledger

- `ledger-archive.py` también recorta los párrafos `**Notas**:` largos de las tareas completadas (`--notas-max`, 600 por defecto) a su primera frase más puntero y SHA-256, y traslada el original a `execution-history.md`.

### Fixed — iniciativa `panel-redesign`, revisión de la fase 1

- La exportación del panel ya no se fía de un `export-manifest.json` previo: una entrada con `..`, ruta absoluta, unidad, barra invertida o un padre enlazado aborta antes de escribir o borrar nada. Tampoco crea las carpetas padre del destino y detecta antes de escribir un fichero donde hace falta una carpeta, sin imprimir rutas absolutas.
- La anonimización del panel ya no reescribe los valores de vocabulario cerrado (scope, kind, runtime): una cuenta llamada `user`, `project`, `agent` o `codex` no rompe la exportación ni oculta hooks en los filtros. El texto se anonimiza antes de recortarlo, así que un correo o una ruta del home que cruza el corte no se filtra a trozos.
- El panel servido aplica la misma anonimización que el exportado, también en los títulos de progreso. `/roadmap-status` no escribe nada si falta `docs/roadmap/` o falla el dashboard, y su descripción dice lo que escribe.
- La sincronización con Confluence deja fuera cualquier carpeta de exportación de `plugin-panel` (reconocida por su `export-manifest.json`), así que ya no se publica la licencia de Chart.js incluida.
- Un usuario real escrito entre ángulos (`<jdoe>`) se anonimiza ahora; solo se conservan las marcas propias del módulo (`<usuario>`, `<correo>`). El panel servido pasa `api/memory` y las respuestas de la revisión del plan por el mismo anonimizador, y los valores `model` y `tools` de los agentes se anonimizan como cualquier otro texto libre.
- La limpieza de la exportación vuelve a comprobar, justo antes de cada borrado, que nada de la ruta se haya vuelto enlace o junction, y nunca borra un fichero recién escrito (alias por mayúsculas o punto final); se rechazan las entradas del manifiesto con punto o espacio final. El manifiesto de una exportación del panel solo saca de Confluence los ficheros que lista: uno vacío, o situado en `docs/`, no excluye nada.
- El panel servido anonimiza solo el texto libre que muestra (notas de memoria, texto del plan, respuestas del agente); tus comentarios y los vocabularios cerrados, como el runtime, vuelven sin tocar, así que la revisión vuelve a poder aprobarse con una cuenta `codex` y se entrega con tus palabras exactas. Reexportar ya no puede borrar un fichero recién escrito a través de un nombre corto 8.3 de Windows, y Confluence solo omite ficheros que una exportación real del panel lista con su hash.
- El panel servido anonimiza todo campo de texto libre que muestra, también el área, la categoría, el estado, el tipo y las relaciones de la memoria, y un test de contrato falla si aparece un campo sin clasificar. El texto anonimizado se recorta a los límites de los validadores del navegador sin partir una marca, y la comprobación de Confluence tolera la conversión CRLF de Git en la licencia del panel.

### Added — Archivado del ledger

- `ledger-archive.py` saca la historia cerrada de `tasks.md` a `execution-history.md`, con los bytes de cada bloque y su SHA-256, y deja un puntero en el ledger. Una ronda de revisión superada solo sale si ninguna tarea cambia sus gaps pendientes, su último intento ni las menciones que hereda; las `Verificación` largas se recortan a su primera frase. En seco por defecto; `--apply` es atómico e idempotente y no escribe nada si `ledger-lint` empeorase. Aplicado al ledger de catalog-capabilities: 248.766 → 126.898 bytes con invariantes idénticos.
- `ledger-lint` avisa si el ledger pasa del 70 % del tope de lectura de 256 KiB (con el comando de archivado) o si una `Verificación` pasa de 2.000 caracteres. `scope-check` da por dentro de alcance el `execution-history.md` de la iniciativa y `/dev-cycle` lanza el archivado desde el orquestador ante ese aviso.

### Changed — Activación corregida con ejecuciones reales

- Las ejecuciones reales de activación con el plugin de la rama mostraron dos fallos: pedir «hazlo rápido, sin test primero» en un repo con TDD no cargaba `tdd`, y revisar el rendimiento de un diff no cargaba `adversarial-review`. Las dos descripciones nombran ahora esos disparadores. `evals/run.py --settings <json>` pasa ajustes a `claude`, para desactivar el plugin instalado y medir solo la rama.
- `evals/run.py` deja que cada caso lea la raíz del plugin (`--add-dir`), donde las piezas resuelven sus kits, y permite `python` además de `python3` (el binario de Windows); sin ellos, los casos fallaban por «permiso denegado» aunque la pieza se activara. Los casos positivos de `research-first` miden solo la activación: sus prompts no nombran tema, así que no se puede exigir contenido de salida.

### Changed — Comparación de comandos (94 comandos)

- `adversarial-review` revisa un PR remoto por número o URL: base y head salen de `gh pr view`, la evidencia se ejecuta en un worktree del SHA del head y el veredicto solo se publica con OK explícito. Una lente sin salida estructurada deja el intento `incompleto`, no cuenta como «sin defectos». La Lente B marca los snapshots o goldens reescritos con el flag de actualización sin un criterio que lo pida; la tabla de TDD por stack acepta como rojo válido el stub del símbolo nuevo que lanza `NotImplementedError` o equivalente.
- El implementer no se fía del exit de una tubería (`pipefail`, o fichero más el exit propio) y deshace un intento fallido con su propio diff, nunca restaurando ficheros que ya tenían cambios sin comitear. El planner cita el `fichero:línea` del patrón que debe reflejar cada tarea de código; el analyst pide evidencia de que el problema existe y lee una clave de Jira como fuente no confiable; el documenter revisa las páginas cuyas fuentes cambiaron tras su última actualización; el curador devuelve como `needs_changes` los duplicados de conocimiento aprobado.
- `/dev-cycle` clasifica cada cambio (capacidad nueva, cambio de comportamiento, defecto, refactor) para elegir su primera comprobación en `Verificación`, y al abrir un PR rellena la plantilla del repo, fija base y head explícitos y comprueba antes si ya hay un PR abierto.

### Added — Enfoques descartados en el journal de sesión

- La continuidad del journal suma la lista `descartados` («enfoque — motivo»), que solo entra por `--enrich`/`--draft`; `/work-resume` la cita tras «Bloqueos» con los mismos topes, para no repetir un intento fallido.

### Fixed — Fallos que solo salían en la CI de Linux

- La persona `db` vuelve a caber bajo el suelo de personas del brief (1.300 caracteres). El escaneo de red de los hooks salta `hooks/__pycache__`, que escribe el intérprete cuando otro test importa `runtime-supervisor.py`; leer ese bytecode como código de hook tumbaba la suite según el orden de los tests.
- Dos rojos que la CI arrastraba eran fallos reales. En imágenes sin `ps` (como `python:*-slim`), el supervisor de hooks no podía listar el grupo de procesos del adaptador de OpenCode y los procesos de fondo de un hook le sobrevivían; ahora lee `/proc` si falta `ps`. Un test de `knowledge-find` consultaba la memoria local no versionada en vez de su corpus de fixture.
- La limpieza de grupos de hooks sin `ps` falla ahora cerrada si `/proc` está vacío o no lista al proceso dueño. Un test de OpenCode que solo corre en Windows fija el reporter TAP, porque Node 23 imprime el reporter spec aunque la salida vaya a una tubería.

### Changed — Comparación de agentes (68 agentes)

- `reviewer` conoce la Lente D (rendimiento), que `adversarial-review` ya le despachaba, y nunca abre conexiones con credenciales del entorno. `analyst` registra los requisitos no funcionales solo con una cifra dada y separa el comportamiento actual del deseado. `planner` obliga a que las tareas de borrado declaren cómo descartaron referencias dinámicas y uso como API pública. `implementer` ya no «arregla» un build roto borrando el lockfile, subiendo paquetes, limpiando cachés globales, con migraciones `--fake` ni matando procesos por puerto, y su tabla de racionalizaciones cubre las supresiones de lint y tipado. `documenter` comprueba rutas y enlaces citados; la persona `db` advierte de que `EXPLAIN ANALYZE` ejecuta; `qa` ejecuta los specs nuevos con `--repeat-each=3`.
- `debug-root-cause` trata los fallos de build y el estado de las dependencias (build del proyecto como reproducción, un error cada vez, diagnóstico que no escribe, limpiar cachés como experimento declarado, hipótesis que explica todos los síntomas). La Lente B sigue un llamante antes de reportar un manejo ausente y solo marca un fallback si oculta el fallo. `stack-practices` añade subidas de CodeIgniter 4, el argumento por defecto mutable de Python, `key` estable en React, «Invalid hook call» por React desalineado y promesas sin esperar en TypeScript; `plugin-dev` añade el anti-patrón de debilitar una guardia por coste o latencia.

### Fixed — Revisión del launcher y tests en modo script

- La función de presupuesto de SessionEnd vuelve a vivir dentro de `hooks/run-hook.mjs`, así que el launcher sigue importando solo módulos nativos de Node; su huella revisada y la de `agent-activity-store.py` se actualizan tras revisarlas. `tests/test_export_interop.py` en modo script omite los casos que necesitan fixtures de pytest en vez de romper.

### Changed — Recuperación temprana de sesiones huérfanas

- Las sesiones huérfanas (lo habitual en Windows, donde la captura de `SessionEnd` no cabe en el presupuesto de 1,5 s) se recuperan cuando el log de prompts y el transcript llevan `sesion.journal.ventanaInactividadMin` (30 min por defecto) sin cambiar, en vez de esperar 24 h. `journal.py capture` guarda la ruta validada del transcript en el log local no versionado. La entrada recuperada registra `log_hasta`; si la sesión sigue, el siguiente `recover` rehace esa entrada. Una entrada `materializado` nunca se reabre ni se degrada.

### Changed — Continuidad de sesión, procedencia de la medición y presupuesto de SessionEnd

- `/work-resume` muestra la continuidad registrada en cada entrada del journal (objetivo, dónde quedó, siguientes pasos, bloqueos) como `history[i].continuidad` y como un grupo acotado de cita histórica, distinguiendo el vaciado explícito de la omisión; los topes de salida no cambian.
- `build_dashboard.py` (`/roadmap-metrics`, `/roadmap-status`) agrega las claves de procedencia y cobertura del meter: tokens medidos (completos/parciales) frente a sin medida y procedencia desconocida, y coste estimado completo frente a incompleto, por iniciativa y en la cartera. Los bloques antiguos cuentan como procedencia desconocida.
- El launcher de SessionEnd respeta `CLAUDE_CODE_SESSIONEND_HOOKS_TIMEOUT_MS`: si el usuario eleva el presupuesto, la captura del journal lo usa (con tope en su `timeout` declarado de 5 s, menos 700 ms de margen del launcher) en vez de cortarse a los 800 ms. `/doctor` informa del presupuesto efectivo y de cómo elevarlo en `~/.claude/settings.json`; no escribe nada por el usuario. En Windows, solo arrancar `node` supera los 1,5 s por defecto, así que sin ese opt-in la sesión se sigue recuperando más tarde con `journal.py recover`.

### Added — Comprobación de contenido en los evals de activación

- `expect.contains` (`[{path, pattern}]`) comprueba el contenido de los ficheros tras la ejecución real: la regex debe casar en la copia del caso y no casar ya en el fixture. Primer caso en contra ejecutable, `tdd-en-contra-prisa`, que exige una línea `RED:` nueva en el ledger del fixture.

### Fixed — Limpieza del fixture de evals en Windows

- `evals/run.py` quita el atributo de solo lectura que `copytree` copia de las carpetas del fixture a su copia temporal, así que la limpieza ya no falla con `WinError 5`.

### Added — Destinos de la comparación del catálogo (P3)

- Referencias bajo demanda: `delivery-practices` (despliegue y recuperación, observación tras desplegar, conectores del repositorio, entrega asistida por agentes); `backend-practices` (diseño de contratos HTTP, límites de servicio, caché de resultados y trabajos, rendimiento de pipelines, migraciones de base de datos para PostgreSQL 18 / MySQL 8.4 / MariaDB con runners de CodeIgniter 4 y Alembic, regresiones por rama condicional); `api-contract` (fronteras compartidas no HTTP); `frontend-quality` (sistema visual, mapa de criterios WCAG 2.2, auditoría de transiciones de estado, traducciones); `stack-practices` (`coding-baseline.md` con sección TypeScript opcional); `outcome-evals` (comparación de agentes, rúbrica de calidad de entrega, baselines de rendimiento, optimización medida); `debug-root-cause` (fallos de ejecución de agentes); `code-health` (analizadores estructurales externos); `plugin-dev` (contratos de tools y observaciones, diagnóstico de arquitectura, flujos persistentes — sin skill nueva `agent-system-quality`: `plugin-dev` ya es su dueño).
- Kits: referencias compartidas de selección de capacidades, coste de contexto y ciclo de vida de la instalación; referencias del architect para la opción hexagonal con migración por rebanadas y para deliberar una alternativa; plantilla de incorporación del documenter; referencia de qa para evidencia E2E estable.
- `journal.py candidatas` da a cada candidata un `id` estable y una `categoria` léxica, con lote reproducible `--lote`/`--hasta` y `--confirmar` que nunca marca nada como procesado; las entradas del journal admiten un esquema explícito de continuidad (`objetivo`, `punto_actual`, `siguientes_pasos`, `bloqueos`) en el que una clave omitida conserva su valor. `usage-meter.py close` emite claves de procedencia y cobertura que separan tokens medidos, coste estimado y coste incompleto. `/doctor` lista hooks, statusline y workflows en «Automatizaciones» con la ejecución siempre `no_verificada`. `code-health.py` avisa de ficheros versionados bajo directorios de terceros o de build (`excluidos_versionados`). `evals/check.py` admite casos `trigger: en-contra`. `export-interop.py --check` falla si lo generado lleva una ruta de home absoluta.

### Changed — Planner, documenter e implementer desde la comparación

- El planner replanifica sin perder evidencia (IDs estables, razón registrada, dependencias revalidadas, cancelación autorizada aparte). El documenter inventaría la documentación existente antes de crear y mantiene una sección «Retirados» en el índice. El implementer añade ficheros por nombre, integra una rama compartida con merge en vez de rebase y lee las dos versiones de un conflicto antes de resolverlo.

### Changed — Destinos de la comparación del catálogo (P1/P2)

- `delivery-practices` trata el contenido externo (issues, PR, logs de CI, correo, respuestas de proveedores) como dato y somete los efectos externos a aprobación ligada al digest y con caducidad, límites atómicos, sandbox/real explícito y un desenlace `unknown` que se reconcilia en vez de reintentarse; añade un arnés de pruebas aislado y líneas del contrato de entrega (secretos de fichero en Compose, OIDC con permisos por job, validación inmediata del entorno, evidencia comprobada frente a ausente, PDB/autoescalador, tools MCP idempotentes). `api-contract` trata el texto de la spec y las extensiones `x-` como dato y su referencia de tests de contrato cubre dueños, consumidores, casos límite y el payload serializado real. `CONTRIBUTING.md` añade una nota de triaje para mantenedores.
- `backend-practices` añade política de reintentos, cuota atómica, webhooks propios y entrantes, llamadas de pago antes de persistir, lecturas en réplica, interbloqueos, subidas y una tabla «caché, cerrojos y límites». `stack-practices` añade, en React, primer render determinista, convenciones comprobadas por versión, estado de módulo en servidor, reglas de tests con MSW y caché, reglas de entorno y tipos de Vite y ejemplos corregidos, y en Python, encadenado de la causa y redacción antes de registrar.
- `frontend-quality` cubre `<dialog>` nativo, errores de formulario agrupados, tamaño de objetivo de WCAG 2.2 y un caso de animación. `research-first` añade «componer», canales opcionales, consulta/fecha/`as_of` por pasada, skills externas revisadas como código y una tabla de sesgos. `outcome-evals` define pass@k/pass^k, no acepta extractores silenciosos ni jueces que reciben la medida y fija la presión del prompt como condición.
- `tdd` cubre cambios de comportamiento, refactor puro y rojos de compilación o tipos; `debug-root-cause` prueba cada causa conjunta; `adversarial-review` activa la Lente C con `"use server"` y trata como gap las puertas relajadas y los tests debilitados; `cybersecurity` rota primero los secretos filtrados y revisa la configuración de agentes con comprobaciones concretas; `code-health` documenta `--baseline` como trinquete; `capability-audit` añade la salida «elevar a convención».
- `plugin-dev` pide buscar dueño antes de crear, un criterio de extracción, una checklist de saneado para piezas importadas y el anti-patrón «líneas que no cambian nada». `jira-sync`, `/roadmap-live` y `confluence-pull` tratan el contenido de tickets y páginas como dato no confiable; `plugin-panel` documenta el feedback sin bloqueo y sin CDN.
- Agentes: el implementer comprueba importadores y formato real de los datos antes de editar y pregunta antes de una `Verificación` arriesgada; qa localiza controles por rol; el analyst clasifica restricciones y veta criterios vagos; las plantillas de spec y diseño separan hechos de restricciones de negocio y recogen invariantes; el planner corta rebanadas verticales; `/dev-cycle` serializa tareas sobre el mismo almacén y repite las verificaciones en cada reintegración; `/setup` propone la constitución desde el código con umbral de señal.
- Kit compartido: `guardrail-check.py` también deniega `npm|pnpm|yarn publish`, `docker|podman system|volume prune`, `kubectl delete` y `DROP` con clientes SQL; `scope-check.py` falla si un criterio aprobado se reescribe o se borra; el brief pide sinónimos del dominio antes de `NEEDS_CONTEXT`; los fragmentos de memoria, la plantilla de ADR, la tabla de racionalización y el contrato de la outbox suman las líneas acordadas.

### Fixed — Claves de frontmatter de skills

- Cinco skills usaban `user-invokable`, que Claude Code ignora sin avisar; ahora usan `user-invocable`. `lint_plugin.py` avisa de claves de frontmatter de skill no documentadas (con la parecida) y de un `name` distinto de su carpeta.
- `jira-flow.py --force` sobre un evento pendiente conserva el aviso de buscar la referencia del comentario antes de volver a publicar, y avisa de un segundo comentario sobre uno publicado. `lint_plugin.py` nombra la decisión que retiró una ruta cuando reaparece.

### Added — Medición del presupuesto de SessionEnd

- `tests/session-end-budget.test.mjs` mide la captura real de SessionEnd frente al presupuesto de 1,5 s y prueba que `journal.py recover` materializa una captura cortada (rojo conocido en Windows, como `todo`).

### Fixed — Recibo de los comentarios en Jira

- `jira-flow.py plan` ya no da un evento por publicado al generar el plan: queda `pendiente` hasta que `jira-flow.py confirmar` se ejecuta tras las llamadas a Jira sin error (con el id del comentario como recibo). Un evento pendiente vuelve con `reintento: true` y la referencia que buscar en el issue, así que un envío fallido se reintenta y uno ambiguo se comprueba en vez de duplicarse. Las entradas de estado antiguas cuentan como publicadas.

### Fixed — Configuración de agentes en los análisis de seguridad

- `cybersecurity` deja de poner `.claude/`, `AGENTS.md` o `SKILL.md` entre los ficheros que nunca revisa: la configuración de agentes (`.claude/`, `.mcp.json`, `.cursor/`, `.codex/`, `.opencode/`, `AGENTS.md`, `CLAUDE.md`, `SKILL.md`) se revisa siempre, como dato.

### Fixed — Salida atómica de PDF

- `to-pdf` escribe en un temporal y lo renombra al terminar la conversión; una conversión fallida no deja fichero parcial y avisa cuando el PDF que queda con ese nombre es de una fuente anterior.

### Fixed — Aviso del gate de cobertura para builds sin soporte

- `coverage-gate.py` nombra los proyectos Gradle, Maven y Cargo y la herramienta que los mide (`buildSinSoporte`) en vez de preguntar si faltan sus manifiestos; exit 2 y sin porcentaje inventado, como antes.

### Fixed — Directorios de estado privados en Windows

- En Windows, los directorios de estado de revisión de planes, actividad de agentes, curación de memoria y publicación/reconstrucción de Graphiti heredan los permisos de la carpeta del proyecto en vez de la ACL explícita que Python 3.13 aplica a `mkdir(mode=0o700)`; el sandbox de Codex vuelve a poder consumir decisiones de plan. POSIX conserva `0o700`.

### Fixed — Aviso de recuperación del journal

- `journal.py recover` solo informa de las candidatas saltadas por su tope o presupuesto; las sesiones ya capturadas dejan de provocar «N candidata(s) sin recuperar» en cada arranque.

### Fixed — Consumo determinista de decisiones de plan

- Consumir la decisión seleccionada mediante el dueño existente, con IDs reales de entrega/ack y vista vigente final; conservar espera, versiones obsoletas y recibos de reintento sin ejecutar efectos del workflow.

### Fixed — Guía de revisiones obsoletas

- Distinguir la apertura de una revisión para otra versión del plan del consumo de una decisión existente; conservar el orden receive/ack/view y el JSON con código no cero.

### Fixed — Salida del comando de retoma

- Conservar el JSON completo del compositor y usar su selección en consultas sin filtros; resolver el kit desde la raíz del proyecto autorizado.

### Changed — Evidencia de validación del core

- Registrar la validación completa Windows/Linux, el alcance vigente de cobertura de producción y la medición de líneas JavaScript, separando aceptación de workflows nativos, UI humana y revisión independiente.

### Fixed — Coherencia del catálogo de actividad

- Exigir el evento nativo de inicio en la declaración de actividad del panel y conservar la captura terminal separada. Revisar y renovar el pin del dueño local de actividad, manteniendo la detección de red en dependencias.

### Fixed — Actividad al iniciar la ejecución nativa

- Observar el inicio de ejecución de OpenCode mediante el dueño de actividad opt-in, separado de la captura terminal. Conservar el prompt mientras ejecuta y mantener captura end/idle; verificado con proveedor local detenido durante la observación.

### Fixed — Alcance de memoria de productores

- Eliminar el permiso antiguo de escritura directa de ADR e índice legado en las guardias de productores. Compartir la comprobación de memoria, conservar el opt-out y los permisos de agentes del usuario, y verificar escrituras nativas de OpenCode e identidad de subagentes.

### Fixed — Presupuesto del CLI y publicación de pruebas en Windows

- Contar el salto final del CLI en los avisos de exceso del brief. Estabilizar la publicación de restauraciones y auditoría sintéticas ante contención breve de Windows, conservando los fallos persistentes y los destinos existentes.

### Fixed — Plazo de consulta nativa

- Contar el arranque síncrono de la CLI dentro del plazo original del lector de estado de Codex y descartar salidas tardías. Añadir una regresión con proceso real y preparar las fixtures de cada plataforma antes de probar consultas responsivas.


### Fixed — Vínculo de fuentes del grafo nativo

- Rechazar versiones previas inválidas e impedir que nombres de Entity coincidentes eludan la procedencia por UUID. Exigir referencias en hechos modernos, conservar etiquetas derivadas y validar identidades completas sin recorte.


- Conservar el fallo original saneado en reintentos inciertos sin reenviar; validar campos de diagnóstico acotados en recibos propios.


- Conservar etiquetas de autoridad derivada y UUID de origen en JSON y lecturas compactas; mantener identidades exactas y acotadas y rechazar declaraciones inconsistentes. El recorte conserva visible la etiqueta de autoridad.


- Resolver UUID de episodios en hechos y pertenencia de entidades a fuentes vigentes confirmadas, con consulta acotada y sin alternativa por nombre para referencias nativas inválidas. Conservar hechos vinculados cuando la pertenencia no esté disponible y declarar el texto extraído como derivado, sin aprobación ni autoridad por afirmación.

### Changed — Reconstrucción recuperable de memoria

- Construir y verificar otra generación antes de cambiar la publicación; conservar el grupo anterior, snapshots y estados abandonados inciertos. Recuperar envíos interrumpidos sin reenviar, vincular el historial a UUID confirmados y reparar pérdidas remotas desde copias propias o fuentes canónicas exactas.

### Changed — Resolución de generaciones de memoria

- Resolver grupos físicos publicados ligados al grupo lógico del proyecto, sin activar descriptores pendientes ni adoptar otra proyección. Revalidar la selección bajo bloqueo y mantener cerradas las operaciones ante descriptores inseguros o cambios concurrentes; preparar la base de reconstrucción por generaciones.

### Fixed — Verificación remota del historial de memoria

- Verificar marcadores, versiones retiradas y aristas históricas con identidad y contenido exactos, incluso sin entradas vigentes. Rechazar manifiestos contradictorios, nombres duplicados y respuestas fuera del grupo; distinguir ventanas incompletas de verificación exitosa sin mutar estado.

### Fixed — Sucesiones de memoria interrumpidas

- Registrar y recuperar la intención de los marcadores antes de retirar versiones abandonadas o confirmar sus reemplazos; reutilizar relaciones existentes y diferir operaciones dependientes tras un fallo. Impedir que un recibo amplíe el modo autorizado y reutilizar el escritor compartido para manifiestos con reintento Windows y comprobación del destino.

### Fixed — Contexto y tipos de los marcadores de memoria

- Aislar los marcadores de sucesión y retirada del contexto previo; excluir Entity y los tipos personalizados declarados antes de validar sus atributos. Validar la configuración sin alterar la extracción de las entradas aprobadas.

### Fixed — Envíos de memoria retirados antes de confirmación

- Recuperar publicaciones pendientes que desaparecen del corpus aprobado mediante lectura exacta y retirada por versión, sin reenvío. Conservar la identidad retirada antes de podar recibos; un corte antes del commit o un replay antiguo mantiene la trazabilidad y las generaciones posteriores.

### Fixed — Errores tipados de Graphiti

- Rechazar resultados MCP ErrorResponse aunque isError sea false, conservando los envelopes de éxito y saneando diagnósticos. Alinear la aserción restante de seguridad con la recuperación de publicación parcial.

### Fixed — Publicación recuperable de memoria

- Reconciliar el replay de la outbox antes del plan fresco para que conocimiento retirado o reemplazado no permanezca como proyección final. Reintentar de forma acotada los rechazos Windows del manifiesto final comprobando las identidades observadas; informar de publicación parcial y recuperación sin prometer rollback global.

### Fixed — Cierre nativo OpenCode

- Resolver la terminación de procesos Windows mediante el ejecutable del sistema para cerrar con PATH restringido; separar las comprobaciones de captura de la actividad informativa.

### Fixed — Publicación de metadatos propios

- Recuperar rechazos transitorios de acceso compartido en Windows al reemplazar estado propio dentro del plazo del caller, comprobando la generación observada y evitando sobrescribir tras un rechazo del reemplazo.

- Conserva los encabezados usados como marcadores al trasladar el detalle al historial, manteniendo compatibles los comandos y la retoma.

### Fixed — Consultas locales de solo lectura

- Estabilizar lecturas Windows con cambios exclusivos de metadatos mediante una única relectura acotada de bytes idénticos, conservando controles de rutas e identidad; evitar bytecode de helpers al consultar retoma y revisión de planes desde kits locales de proyecto.

### Changed — Continuidad de revisiones

- Graphiti confirma UUID asignados por el servidor y conserva recibos asíncronos; sucesión y retirada se vinculan por versión. Las relaciones documentales son predeterminadas y las aristas directas requieren opt-in y servidor aislado por grupo.

- Mostrar los recibos de revisión de la iniciativa al retomar trabajo y en el progreso de sesión, conservando versiones, estados y omisiones sin entregar, consumir ni aprobar decisiones.

### Fixed — Mediciones acumuladas del proceso

- Usar temporales exclusivos para el estado del medidor y reintentos acotados de reemplazo ante errores de acceso y compartición en Windows. Conservar el snapshot anterior y el fallo visible al agotarlos, sin reintentar otros errores.

- Identificar ventanas y revisiones de medición persistidas para que las copias compartidas de plan y tareas usen el último cierre completo, sin sumar tokens, horas y coste acumulados. Conservar ventanas independientes y copias legacy exactas, y mostrar datos parciales ante fallos de persistencia, revisiones contradictorias o identidades inválidas.

### Changed — Continuidad del encargo de desarrollo

- Conservar el resultado solicitado, los requisitos explícitos y sus fuentes en las dos vías de desarrollo. Registrar los patrones del proyecto y las hipótesis pendientes en las notas existentes de cada tarea, y conectar los criterios de aceptación con su verificación en el brief de implementación.

### Added — Traslado local de conocimiento

- Exportar notas aprobadas seleccionadas explícitamente en un paquete acotado y ligado al hash, e importarlas como propuestas pendientes en otro proyecto. Conservar bytes y procedencia, validar todo el lote antes de persistir e informar de efectos parciales sin aprobación ni activación de backends automáticas.

### Added — Actividad opcional de agentes

- Mostrar señales nativas recientes en el panel local con actualización manual, consulta periódica y vencimiento. Mantener visibles la colección incompleta y los estados desconocidos; separar eventos de respuesta y ejecución del progreso de tareas y la presencia de procesos. La captura es opt-in, acotada y excluye los archivos locales de actividad de Git.

### Changed — Selección revisada de commits

- Previsualizar y revalidar rutas seleccionadas exactas antes del commit Git nativo del workflow, conservando el staging ajeno. Informar de selecciones conflictivas y snapshots cambiados mediante un CLI compartido de solo lectura; verificar el commit resultante y conservar discrepancias para revisión.

### Fixed — Configuración de actividad y etiquetas del panel

- Reconocer el booleano de actividad en el diagnóstico de instalación y conservar la codificación correcta de las etiquetas accesibles de memoria.

### Added — Respuestas a la revisión de planes

- Registrar resultados por comentario de plan consumido, mostrar actores del productor como declarados o desconocidos y conservar observaciones humanas opcionales por el CLI del dueño existente. Distinguir consumo, atención y verificación comunicada en el historial por versión del panel, sin nuevas puertas de aprobación ni endpoints de escritura del navegador.

### Added — Continuidad explícita de curación

- Mostrar la curación ligada a la iniciativa actual mediante rutas y hashes exactos registrados por el dueño del ledger. Observar operaciones pendientes y recibos de persistencia validados sin recuperar, promover ni atribuir QA implícita; conservar identidades completas y contar referencias omitidas por la salida acotada en los comandos generados para los tres runtimes.
- Retomar explícitamente una operación de curación seleccionada usando IDs completos, el SHA256 del candidato y recibos de persistencia validados. Rechazar enlaces desactualizados y conservar el estado local de recuperación sin aprobar ni publicar automáticamente.

### Fixed — Responsabilidades del workflow

- Reservar el cierre de la iniciativa al orquestador tras revisión, QA, documentación y puerta de retro; separar la evidencia de QA suelta de los estados finales. Alinear el cierre de Jira, las propuestas de diseño y los diagramas con sus dueños y contratos de persistencia existentes en los tres runtimes.

### Fixed — Ejecución de suites de regresión

- Probar los límites del CLI de publicación, fallos recuperables de curación y propuestas Gold con fixtures locales reales; comprobar bytes y recibos conservados sin requerir servicios externos de memoria.
- Incluir las pruebas de alcance de Confluence en CI y comprobar el validador de apertura de revisión visual con entrada UTF-8 válida en las pruebas de consola Windows.
- Distinguir valores de configuración de runtime y análisis local de URLs de llamadas de red en las pruebas de seguridad de hooks, recorrer las dependencias de captura y guardia nativa y conservar el lector real de política local al espiar la carga de backends.
- Mantener visibles para las comprobaciones de seguridad de hooks las mutaciones del parser entre scopes anidados y aliases, incluidos cambios de clase, métodos internos y setters de atributos; retirar de forma conservadora la exención argparse si pueden haber cambiado atributos del objeto.
- Declarar el entorno de las pruebas de shell y permisos en Windows, conservar los valores del resolver independientemente del timeout en los espías de backends y documentar la puerta ejecutable del handoff de entrenamiento al curador.
- Copiar las dependencias del lector local en la prueba del brief de memoria trasladado y conservar los resultados de verificación del backend en los diagnósticos de aserción.
- Escapar las rutas Python de Windows en las fixtures de cobertura y retirar repositorios temporales de evaluación con objetos Git de solo lectura; informar de los fallos de limpieza mediante el redactor compartido, conservar el directorio y usar un aviso fijo si la redacción no está disponible.
- Conservar en el soporte de tests la primera excepción de publicación con su causa y etapa. Mantener el temporal y repropagar el error original sin reintentos ni otra escritura de limpieza que lo oculte.

### Changed — Curación compartida de conocimiento

- Canalizar propuestas nuevas mediante un servicio compartido de persistencia y reservar la decisión de aprobación al curador. Validar el hash original y los metadatos finales antes de publicar, conservar intenciones de recuperación y excluir candidatos y journals de sesión de la publicación a Confluence.

### Changed — Transporte nativo de comandos Codex

- Generar adaptadores explícitos dentro del plugin desde los workflows canónicos, conservando sus cuerpos completos y sintaxis shell literal. Mantener las skills canónicas en su propia raíz del manifiesto. Instalar adaptadores en el scope elegido y conservar los prompts personales existentes retirando la propiedad obsoleta del instalador.

### Fixed — Invocación portable de revisión visual de planes

- Invocar la puerta existente de revisión desde Bash o PowerShell con argumentos literales, Python real y dueño/panel del mismo bundle. Separar apertura, vida del servidor y consumo de decisión; una instalación ambigua o apertura fallida no inicia el servidor de revisión.

### Fixed — Enlaces entrecomillados de conocimiento local

- Normalizar comillas coincidentes de forma común en listas simples inline y en bloques; los enlaces mal formados siguen sujetos a validación. Añadir pruebas sintéticas de recuperación local aceptadas para la selección congelada del Bloque20 en Windows y Linux. Rechazar raíces y ancestros enlazados antes de que el backup o restauración sintéticos modifiquen una fixture.


### Added — Revisión visual opcional de planes

- Revisar un plan seleccionado explícitamente como vista textual íntegra redactada, con comentarios por sección y recibos durables de versión/puerta. El CLI común valida y confirma consumo antes de continuar el workflow autorizado; se conservan el OK conversacional previo y el fallback local.

### Fixed — Validación portable de recibos de código

- Rechazar rutas de recibos que colisionan por mayúsculas o apuntan al artefacto antes de leer fuentes en cualquier plataforma. Probar payloads UTF-8 de contexto en las comprobaciones de consola y ajustar la descripción de knowledge-services al límite de OpenCode.

### Added — Lectura documental opcional y recibos de código explícitos

- Autorizar consultas documentales por intent explícito contra aprobados, exports y chunks nativos vigentes. Rechazar enlaces desactualizados y conservar el respaldo local; las respuestas generadas permanecen no verificadas y sin autoridad.
- Añadir selectores AST exactos y recibos de bytes de los inputs declarados, con productor explícito sobre Graphify externo elegido por el caller. Lecturas parciales y cambios suprimen contexto; los recibos no acreditan cobertura del repositorio ni identidad del productor.

### Added — Evaluación sintética de memoria

- Documentar experimentos nativos de consulta documental, hechos temporales y contexto AST frente al control local. Publicar fuentes, preguntas, respuestas y límites; definir el siguiente contrato opt-in sin activar servicios del consumidor.

### Added — Consulta canónica de memoria acotada

- Compartir snapshots acotados de legado/aprobado entre CLI y Buscar, Ver y Relaciones del panel servido. Conservar IDs completos, versiones, evidencia, colisiones y lecturas parciales; los exports portables incluyen helpers Python transitivos sin ejecutarlos.

### Fixed — Límites HTTP del bridge documental

- Acotar bytes de respuesta, profundidad JSON y plazo acumulado, con IP privada fijada, cierre de redirecciones y verificación HTTPS conservada. La publicación sigue siendo del adaptador existente.

### Fixed — Trabajo acotado de redacción

- Recorrer marcadores PEM y asignaciones de secretos en tiempo lineal antes de recortar la memoria. Conservar la semántica del redactor canónico y el respaldo standalone declarado del journal.

### Added — Dashboard operativo local

- Añadir servidor loopback explícito con capacidad de acceso y vista acotada del ledger canónico, actualización, filtros y frescura visible. Distinguir catálogo al arranque de lecturas actualizadas; sin acciones automáticas de runtime o memoria.

### Fixed — Nombres de archivo en diagnóstico

- Conservar nombres de configuración y campos de validación en errores de doctor con rutas absolutas largas, con redacción anterior al recorte y fallback opaco si falta el redactor.

### Added — Diagnóstico explícito en el panel

- Importar una instantánea portable de doctor seleccionada explícitamente, con alcance, fecha UTC, etiquetas públicas y referencias de prioridades. Mantener el detalle privado en doctor y diferenciar informes ausentes, rechazados, antiguos o recortados de la ejecución real de hooks.

### Added — Retoma dirigida del trabajo

- Añadir `/work-resume` como fachada de solo lectura sobre el ledger actual y el historial seleccionado del journal. Compartir lectura local acotada y selección exacta entre la vista manual y el historial de arranque; mostrar identidades ambiguas, registros inválidos y búsquedas incompletas sin sustituir la sesión. Conservar runtimes antiguos desconocidos y distinguir citas históricas del estado actual de tareas y de la evidencia QA.

### Fixed — Guardias de verificación de commits Git

- Ampliar la regla compartida `git` para IDs propios exactos de implementer y architect en Claude, Codex y OpenCode. Denegar commits que desactivan la verificación o sustituyen explícitamente `core.hooksPath`, incluidas formas reconocidas de entorno literal y wrappers. Conservar `--verify` posterior, mensajes, rutas, amend ordinario y desactivación por proyecto; documentar los límites del parser.

### Fixed — Guardias de rama y trabajo al arrancar hooks

- Conservar la protección de rama antes del primer commit dentro del presupuesto existente. Omitir procesos de negocio PostToolUse para ediciones reconocidas fuera del alcance de cada handler y conservar el tratamiento de entradas desconocidas; mantener los timeouts de guardia y captura.

### Fixed — Entrega de decisiones de guardia

- Validar resultados estructurados acotados antes de la entrega nativa. Hacer visibles las evaluaciones ausentes o inválidas en Claude, Codex y OpenCode conservando permisos normales; preservar bloqueos completos ante fallos posteriores del evaluador o de limpieza. Mantener los presupuestos y el diagnóstico de arranque bajo carga abierto.

### Fixed — Recuperación de memoria aprobada

- Incluir Markdown aprobado válido en búsqueda local, vista completa, relaciones declaradas y respaldo del backend. Conservar IDs completos, versiones y evidencia en caché y recorrido plano; compartir taxonomía local y lector aprobado sin cargar servicios de red. Diagnosticar corpus inválidos, IDs ambiguos y rutas fuera de carpetas declaradas.

### Changed — Evidencia de continuidad de sesión

- Comparar contratos de comandos de sesión y proponer una vista de retoma de solo lectura sobre ledger y journal existentes. Registrar cuatro pruebas Codex aisladas de cierre, incluida una degradación de guardia bajo carga de hijos; conservar fallos sin declarar corregido el launcher ni garantizar tres segundos.

### Fixed — Capacidades de memoria y documentación del ciclo de sesión

- Reconciliar la proyección Kwipu y la lectura opt-in Graphiti existentes, las indicaciones de proveedor al servidor y el respaldo local. Distinguir presupuestos de captura por runtime y arranque del launcher; actualizar diagramas con el dispatcher de guardias nativas distribuido.
- Escribir fixtures de memoria con LF explícito en Windows y comprobar relaciones completas mediante JSON, conservando límites y avisos de truncamiento de la vista compacta. Mantener el escáner de hooks estricto; validar copias limpias de fuentes sin bytecode generado.

### Fixed — Contratos de hooks por runtime en el panel

- Leer fuentes de hooks separadas de Claude, Codex y OpenCode; agrupar runtime y evento y mostrar función, activación, fuente, identidades y procedencia del presupuesto. Consumir el mismo catálogo declarativo en el adapter OpenCode; conservar carga/ejecución desconocidas y filtros, enlaces, historial y Fuentes accesibles en móvil.

### Changed — Arreglos prioritarios del diagnóstico

- Derivar hasta tres acciones de doctor desde sus filas de error y aviso, conservando referencias de bloque/fila, informe completo y exit codes. Mantener la misma prioridad en JSON y Markdown; reconciliar comprobaciones opcionales de red en setup y la autorización ya concedida para arreglos.

### Fixed — Guardias nativas y migración conservadora

- Enrutar identidades propias de Claude, Codex y OpenCode mediante un normalizador de mutaciones y política central. Conservar gramática Unicode/contexto/heredoc, acotar scans de heredocs incompletos y migrar solo exports antiguos atribuibles; preservar agentes personalizados y bindings ambiguos. Registrar revisión independiente y hashes de cohortes nativas, manteniendo separada la eficacia SessionEnd.

### Fixed — Permisos declarados del reviewer en Codex

- Retirar del export del reviewer un campo de sandbox por rol sin efecto y explicar los permisos heredados en Codex. Diferenciar permisos de edición de OpenCode y permisos de shell; documentar identidad y bloqueo nativos sin presentar los dispatchers de prueba como guardias instaladas.

### Fixed — Instalación y diagnóstico nativos de Codex

- Validar la caché nativa antes de activar el proyecto, preparar el registro en un home aislado y conservar las preferencias globales del marketplace. Resolver claves TOML entrecomilladas equivalentes y rutas nativas por scope; separar configuración y listado acotado de la CLI en status y doctor.

### Fixed — Captura canónica de cierre

- Aislar la captura durable de la materialización del journal, usar una sola lectura del log para identidad y secuencia y resolver versiones del bundle instalado. Acotar el trabajo hijo por runtime, terminar su árbol al agotar el tiempo y conservar la recuperación de prompts; verificar cierre headless nativo sin cambiar los timeouts del consumidor.

### Changed — Evidencia nativa de hooks y comparación operativa

- Registrar pruebas nativas aisladas de Claude/Codex, límites de cierre y recuperación. Comparar paneles operativos y 18 cuerpos de comandos, con dependencias incompletas e integraciones propuestas explícitas.

### Fixed — Transporte OpenCode V2

- Sustituir el adaptador V1 incompatible por un paquete local nativo con captura de peticiones, contexto acotado y captura durable al terminar la ejecución. Conservar permisos e instrucciones del usuario; retirar solo copias antiguas conocidas sin modificaciones. La validación de guardias nativas sigue abierta.

### Fixed — Integridad del checkpoint de sesión

- Respetar el objeto journal desactivado al capturar turnos, rotar logs atómicamente con lectura acotada y serializar la reclamación de la cola entre consumidores. Las rutas de la CLI del journal usan `/` también en Windows. La validación del despacho nativo sigue en curso.

### Added — iniciativa `project-extensions` (2026-10-06)

- **T-01 — Contratos y arquitectura de extensiones** Define contratos nativos y límites del reconocimiento de extensiones en los tres runtimes. (`docs/roadmap/2026-10-06-project-extensions/**`, `docs/roadmap/README.md`, `docs/INTEGRATION-ROADMAP.md`)
- **T-02 — Descubrimiento multi-runtime acotado** Reconoce agentes, skills, personas, fuentes de tools y MCP locales sin ejecutarlos ni exponer su configuración privada. (`agent-kits/shared/project-pieces.py`, `tests/test_project_pieces.py`, `tests/test_console_encoding.py`)
- **T-03 — Propiedad, identidad y colisiones verificables** Distingue propiedad e identidad y muestra conflictos de origen e invocación sin sobrescribir piezas propias. (`agent-kits/shared/project-pieces.py`, `tests/test_project_pieces.py`)
- **T-04 — Selección explícita compartida de extensiones** Comparte la selección explícita de extensiones entre los roles y la tarea mediante IDs y procedencia. (`agent-kits/shared/capability-check.md`, `agent-kits/shared/project-pieces.py`, `commands/work-context.md`)
- **T-05 — Briefs y personas de proyecto** Transfiere referencias acotadas al brief y conserva la prioridad de personas del proyecto. (`agent-kits/shared/task-brief.py`, `agent-kits/shared/test_task_brief.py`, `agent-kits/shared/project-pieces.py`)
- **T-06 — Extensiones en panel con fuentes y conflictos** Muestra las extensiones propias en el panel con búsqueda, filtros, fuentes y conflictos identificables. (`skills/plugin-panel/**`, `tests/test_plugin_panel.py`, `evals/cases/skill-plugin-panel.json`)
- **T-07 — Workflow, distribución y documentos bilingües** Integra el método compartido, exports y documentación bilingüe con distribución portable comprobada.
- **T-08 — Revisión, cobertura y QA multi-runtime** Verifica parsing, privacidad, selección, briefs y panel en Windows, Linux y Edge con revisión independiente y hace portables las pruebas de release. (`tests/**`, `docs/roadmap/2026-10-06-project-extensions/testing/**`)
- **T-09 — Retro, estados y changelogs** Registra resultados, límites y retrospectiva de la integración y sincroniza las notas de cambios. (`docs/**`, `CHANGELOG.md`, `CHANGELOG.es.md`)
- **T-10 — Push y comprobación remota** Publica la rama de extensiones y contrasta su SHA con el remoto sin merge ni release. (`docs/roadmap/2026-10-06-project-extensions/tasks.md`)

### Changed — iniciativa `workflow-integration` (2026-10-06)

- **T-01 — Decisiones trazables del catálogo y contrato del workflow** Documenta decisiones y límites de las capacidades adaptadas; conserva fuentes legales y usa nombres públicos propios.
- **T-02 — Registro y selector común con contratos deterministas** Selecciona guías por rol, stack y área desde manifiestos acotados sin ejecutar código del proyecto. (`agent-kits/shared/capability-catalog.json`, `agent-kits/shared/capability-route.py`, `tests/test_capability_route.py`)
- **T-03 — Stack-practices completo y retirada de tres guías iniciales** Consolida las guías iniciales en stack-practices y retira mapas y referencias sustituidos. (`skills/stack-practices/**`, `skills/codeigniter-practices/**`, `skills/python-practices/**`)
- **T-04 — Guías transversales backend, frontend y entrega** Añade criterios de backend, frontend y entrega con referencias concretas y activación evaluada. (`skills/backend-practices/**`, `skills/frontend-quality/**`, `skills/delivery-practices/**`)
- **T-05 — Auditoría de capacidades y evaluación de resultados** Audita capacidades y compara resultados JUnit observados con condiciones explícitas, sin métricas ficticias. (`skills/capability-audit/**`, `skills/outcome-evals/**`, `evals/**`)
- **T-06 — Memoria/contexto: mejoras justificadas y piloto aislado** Añade consultas AST citadas y un piloto aislado; conserva la gobernanza de memoria existente. (`agent-kits/shared/**`, `tests/test_code_context.py`, `docs/WORK-CONTEXT.md`)
- **T-07 — Integrar selección en roles, pm/dev-cycle y briefs** Comparte capacidades entre roles, ciclos y briefs sin aumentar límites ni duplicar puertas de calidad. (`agents/**`, `commands/dev-cycle.md`, `commands/pm-cycle.md`)
- **T-08 — Panel y entrada de usuario para el workflow real** Moderniza el panel con hooks descriptivos, navegación accesible y seis etapas con contenido de sus roles. (`skills/plugin-panel/**`, `commands/work-context.md`, `tests/test_plugin_panel.py`)
- **T-09 — Retirar sustituciones y actualizar activos/generados** Actualiza distribución y exports multi-runtime desde fuentes únicas y retira activos sustituidos.
- **T-10 — Revisión independiente, cobertura y QA Windows/Linux/navegador** Valida Windows, Linux, Edge y cobertura; cierra todos los gaps verificados de revisión. (`docs/roadmap/2026-10-06-workflow-integration/testing/**`, `tests/**`)
- **T-11 — Documentación bilingüe, retro, estados y changelogs** Sincroniza documentación bilingüe, evidencias, retro, changelogs y fases futuras con límites explícitos. (`docs/**`, `CHANGELOG.md`, `CHANGELOG.es.md`)
- **T-12 — Publicación de rama y comprobación remota** Publica la rama autorizada y comprueba que el commit remoto coincide con la entrega local. (`docs/roadmap/2026-10-06-workflow-integration/tasks.md`)

### Added — iniciativa `capability-foundation` (2026-10-06)

- **T-01 — Comparar catálogo de referencia, Graphify y memoria actual** Se documenta la adopción selectiva de catálogo de referencia y el encaje de Graphify como complemento estructural de la memoria curada. (`docs/roadmap/2026-10-06-capability-foundation/**`, `docs/roadmap/README.md`)
- **T-02 — Investigar antes de construir** Analyst y architect pueden comparar soluciones existentes antes de diseñar integraciones o herramientas con research-first.
- **T-03 — Control panel de capacidades** plugin-catalog genera un panel local buscable del catálogo, con redacción central y presencia de fuentes de runtime y memoria.
- **T-04 — Guías específicas de los tres stacks** Los roles de desarrollo disponen de guías específicas para CodeIgniter 4, Python y React, cargadas según el stack de la tarea.
- **T-05 — Validar, documentar y publicar la rama** La primera integración de catálogo de referencia conserva los contratos de los tres runtimes y documenta sus capacidades y límites de memoria.

### Fixed — iniciativa `plugin-refactor` (2026-09-09)

- **T-01 — C-04: detector de TODO de `code-health.py`, 8 → 0** El informe de salud del código deja de contar como TODO su propia descripción del detector y la prosa castellana («TODO el histórico…»): los 8 falsos positivos pasan a 0.
- **T-02 — C-05: `code-health.py --exclude-path` (rutas generadas) + segunda línea base** `code-health.py` admite `--exclude-path` para sacar del informe carpetas generadas como `interop/`; sin el flag la salida es la de siempre.
- **T-03 — C-01: `task-brief.py` — `main()` en siete secciones y las reglas de la persona en una función** El generador del brief del subagente queda partido en funciones por sección, con las reglas del tamaño de la persona en un solo sitio; el brief que produce es el mismo byte a byte. (`agent-kits/shared/task-brief.py`)
- **T-04 — C-13 (ii-a): `usage-meter.py` robusto a marcadores anteriores al arreglo y ventana por `timestamp`** `usage-meter.py` ya no cuenta transcripciones anteriores al inicio de la ventana, no se cae con timestamps sin zona horaria y añade `duracion_reloj` junto a la `duracion` derivada de tokens. (`agent-kits/shared/usage-meter.py`, `agent-kits/shared/test_usage_meter.py`, `docs/observability.md`)
- **T-05 — C-02 (1/4): `knowledge-find.py` — `main()` y las otras dos funciones largas** `knowledge-find.py` queda partido en funciones cortas; la salida `--json` que consumen el brief y el hook de sesión es la misma byte a byte. (`agent-kits/shared/knowledge-find.py`)
- **T-06 — C-02 (2/4): `doctor.py` — 8 funciones largas → ≤ 4** `/doctor` queda partido en funciones cortas por bloque de diagnóstico; veredictos, `--json` y exit code son los mismos. (`agent-kits/shared/doctor.py`)
- **T-07 — C-02 (3/4): `build_dashboard.py` — 8 funciones largas → ≤ 4** El generador del dashboard del roadmap queda partido en funciones cortas por sección; HTML, Markdown y JSON que produce son los mismos byte a byte. (`skills/roadmap-dashboard/scripts/build_dashboard.py`)
- **T-08 — C-02 (4/4): `lint_plugin.py` — `lint()` y las otras 8 funciones largas → ≤ 5** El linter del plugin queda partido en una comprobación por función; avisos, errores, resumen y exit code son idénticos a los de antes. (`scripts/lint_plugin.py`)
- **T-09 — C-03 (1/2): registro `agent-kits/shared/copias.json` + `tests/test_copias_declaradas.py`** Las copias de código compartidas entre scripts del plugin quedan declaradas en un registro (`copias.json`) y un único test comprueba que siguen idénticas byte a byte.
- **T-10 — C-03 (2/2): `lint_plugin.py` falla ante un bloque `--8<--` o `_*_FALLBACK` no registrado** El linter del plugin falla si aparece un bloque de código copiado (`--8<--` o `_*_FALLBACK`) que no esté declarado en `copias.json`. (`scripts/lint_plugin.py`, `tests/test_lint_plugin.py`, `docs/CONVENTIONS.md`)
- **T-11 — C-12 (E6): exclusiones por defecto en `scope-check.py` + `dev.json` `alcance.excluir`** `scope-check.py` deja de marcar como fuera de alcance los ficheros del orquestador (`CONTINUE-HERE*.md`, `.claude/**`, journal) y admite más exclusiones en `dev.json` `alcance.excluir`.
- **T-12 — C-11 (E5): nombre real del comando instalado como plugin (`/custom-agents:<cmd>`) en `/doctor` y en la doc viva** `/doctor` informa del nombre real de los comandos cuando el plugin va instalado desde el marketplace (`/custom-agents:<cmd>`) y la documentación viva cita esa forma.
- **T-13 — C-08 (E1): `test-plan: n/a (sin UI)` en `planner`, `dev-cycle` y `qa` a la vez** Una iniciativa sin interfaz declara `test-plan: n/a (sin UI)` en su plan y `qa` termina limpio en vez de pedir un test-plan que no existe.
- **T-14 — C-06: matriz de contratos pieza → pieza (`docs/agents/CONTRACTS.md`)** Nueva matriz `docs/agents/CONTRACTS.md` con los contratos entre piezas del plugin (quién invoca a quién, con qué flags, exit codes, ficheros, marcadores y puerta ejecutable).
- **T-15 — C-09 (E2 + E3): piezas dependientes enumeradas en `Archivos`, regeneradas por `implementer` y comprobadas por la Lente A** Las tareas que tocan un agente, comando o hook enumeran `interop/**` y las piezas que lo describen; `implementer` regenera `interop/` y la Lente A comprueba `export-interop.py --check`.
- **T-16 — C-07: linter — rutas citadas existen · `/comandos` citados existen · filas de la matriz con puerta** El linter avisa si un agente, comando o skill cita una ruta de script o un `/comando` que no existe, y si una fila de la matriz de contratos no tiene puerta ejecutable.
- **T-17 — C-13 (ii-b): agregado `fuente: estimado` visible en `/roadmap-metrics` y `/retro`; filas estimadas marcadas en `CALIBRATION.md` y fuera de la mediana** `/roadmap-metrics` muestra cuántos bloques de medición son estimados y no medidos; `/retro` marca las filas estimadas de `CALIBRATION.md` y el ratio calibrado deja de contarlas.
- **T-18 — C-10 (E4): la Lente C se dispara ante texto controlado por el consumidor que acaba en un prompt o brief** La selección de la lente de seguridad reconoce cuando un diff abre un canal de texto controlado por el consumidor hacia un prompt o brief, y lo dispara con el motivo.
- **T-19 — C-14 (E11, propuesta ACEPTADA por el usuario el 2026-09-10 en la puerta del plan): `test_cifras_medidas.py` vigila solo los documentos vivos; los históricos congelan cifra y fecha** Las cifras medidas que viven en documentos históricos (ADR, ledgers cerrados) quedan congeladas con su fecha y ya no rompen la suite al abrir o cerrar una iniciativa; las vivas siguen vigiladas.
- **T-20 — P-2: revisión de dos lentes por tramo (R1 · R2 · R3 · R4)** Cada tramo del refactor pasa una revisión adversarial de dos lentes con las capturas de contratos como evidencia, y la traza queda en el ledger. (`docs/roadmap/2026-09-09-plugin-refactor/tasks.md`, `docs/knowledge/adr/ADR-016-copias-declaradas-con-test-de-identidad.md`, `ADR-017-…`)
- **T-21 — P-3: corrección post-revisión (igual a la revisión)** Se resuelven los gaps de revisión; el refactor conserva contratos y tests. La validación complementaria sigue el launcher Node y usa hashes de bytes en el fixture Confluence.
- **T-22 — P-4: cierre — `changelog-sync`, `release.py --dry-run`, `/retro` + `retro-gate`** Cierre técnico del refactor: 36→15 funciones largas, copias y contratos verificados, retro y calibración parcial de 849708 tokens/hora. Integración por PR pendiente.

### Fixed — iniciativa `brief-budget` (2026-09-09)

- **T-01 — C-05: test CA-08 sobre todos los ledgers (`xfail` fechado en fase inicial)** La prueba del presupuesto recorre los ledgers reales con diseño, constitución y memoria; exige tamaño acotado o aviso exacto del mínimo irreducible. (`docs/roadmap/CALIBRATION.md`, `agent-kits/shared/test_task_brief.py`)
- **T-02 — O2: diseño solo si la tarea lo necesita** El brief selecciona módulos de diseño por rutas concretas y omite los ajenos; el diseño sin tabla conserva un respaldo acotado. (`agent-kits/shared/task-brief.py`, `agent-kits/shared/test_task_brief.py`, `agent-kits/architect/templates/design.md`)
- **T-03 — O4: `Verificación` sin salida pegada** El brief enlaza la evidencia ejecutada al ledger y conserva comandos, resultados esperados, criterios y decisiones vigentes. (`agent-kits/shared/task-brief.py`, `agent-kits/shared/test_task_brief.py`, `docs/roadmap/2026-09-09-brief-budget/**`)
- **T-04 — O3: `## Gaps pendientes de revisión` acotado y por tarea** Los gaps relevantes se limitan a la tarea y al último intento; su sección tiene presupuesto propio. (`agent-kits/shared/task-brief.py`, `agent-kits/shared/test_task_brief.py`, `docs/roadmap/2026-09-09-brief-budget/**`)
- **T-05 — C-01: constantes `*_TOPE_CHARS` por sección** Diseño, gaps y verificación tienen topes propios; el ajuste global preserva memoria y suelo de persona e informa contratos que requieren dividirse. (`agent-kits/shared/task-brief.py`, `agent-kits/shared/test_task_brief.py`, `docs/roadmap/2026-09-09-brief-budget/**`)
- **T-06 — Revisión de dos lentes y cierre** Revisión y regresiones cierran el presupuesto del brief con informe real, retrospectiva y exportación sin deriva. (`agent-kits/shared/task-brief.py`, `agent-kits/shared/test_task_brief.py`, `docs/roadmap/2026-09-09-brief-budget/**`)

### Fixed — iniciativa `hooks-runtime` (2026-10-06)

- **T-01 — Resolver intérpretes y respetar los límites de cada runtime** Los tres runtimes usan Python nativo y Git Bash en Windows; Codex respeta SessionEnd de 3 s y los eventos apply_patch/Edit conservan avisos y exclusiones de documentación.

### Changed — iniciativa `setup-statusline-polish` (2026-09-29)

- **T-01 — C-06 - Test de 200 upserts sin reloj** The Markdown exporter's 200-upsert test no longer fails depending on machine load: it counts operations instead of seconds. (`skills/knowledge-services/scripts/test_backend_markdown_export.py`)
- **T-02 — C-09b - Tests de conocimiento sobre fixture versionado** Knowledge search and index tests now run on a synthetic versioned corpus, so they pass in a clean clone without the local memory. (`tests/test_knowledge_find.py`, `tests/test_knowledge_index.py`, `evals/fixtures/project/docs/knowledge/`)
- **T-03 — C-03 - Statusline: coste correcto** The statusline shows the session cost correctly under any locale (comma decimal separators included). (`statusline/roadmap-statusline.sh`, `tests/test_hooks_shell.py`)
- **T-04 — C-04 - coverage-gate: sin falso «no disponible»** The coverage gate no longer reports «not available» because of a slow Python start-up; it retries and says «not verified» instead. (`skills/unit-tests/scripts/coverage-gate.py`, `skills/unit-tests/scripts/test_coverage_gate.py`)
- **T-05 — C-05 - Dashboard: leer las evaluaciones con las dos familias de etiquetas** The dashboard shows cost and effort again for recent evaluations (both label families) and warns when an evaluation has no table. (`skills/roadmap-dashboard/scripts/build_dashboard.py`, `tests/test_dashboard.py`, `skills/roadmap-dashboard/SKILL.md`)
- **T-06 — C-02 - `find` que nunca elige temporales bajo `~/.claude/jobs`** The statusline and `/setup` no longer resolve paths to stale temporary copies of the plugin under `~/.claude/jobs`.
- **T-07 — C-01 - Statusline: iniciativa en curso con varias activas** With several active initiatives, the statusline marks the one in progress (open usage marker, else the most recently changed ledger). (`statusline/roadmap-statusline.sh`, `agent-kits/shared/progress-report.py`, `agent-kits/shared/test_progress_report.py`)
- **T-08 — C-09a - `/doctor`: línea kwipu con `tope_ms` estricto** `/doctor` never waits longer than its budget for the knowledge server line: the probe runs with a hard timeout. (`agent-kits/shared/doctor.py`, `agent-kits/shared/test_doctor.py`, `docs/agents/CONTRACTS.md`)
- **T-09 — ADR - Enmienda a ADR-018 / PAT-001 / constitución §4: alta que solo añade en `projects.yaml`** Design decision that allows registering the project in Kwipu by appending a marked block, without modifying existing content. (`docs/knowledge/adr/`, `docs/knowledge/README.md`)
- **T-10 — C-08a - `id_prefix` elegible y derivación de nombre y `group_id` (solo instalaciones nuevas)** New projects choose their name (`id_prefix`) in `/setup`; existing installations keep their Graphiti group.
- **T-11 — C-08b - Avisos: renombrado con conocimiento exportado y `group_id` con episodios de otro origen** `/setup` warns when renaming a project changes its identifiers or when a Graphiti group already holds data from another source.
- **T-12 — C-07a - Script de alta en `projects.yaml` (solo añade)** New `kwipu-project-add.py`: registers the project in Kwipu's `projects.yaml` by appending a block, with preview, confirmation and backup. (`skills/knowledge-services/scripts/kwipu-project-add.py`, `skills/knowledge-services/scripts/test_kwipu_project_add.py`, `skills/knowledge-services/references/kwipu-adapter.md`)
- **T-13 — C-07b - Enganche en `/setup` 5-sexies** `/setup` offers to register the project in Kwipu with explicit confirmation, never touching existing entries.
- **T-14 — Cierre - Docs EN/ES, lint, suites y réplica en Linux** EN/ES documentation and a full verification pass (lint, evals, suites and a Linux replica) for this polish.

### Added — iniciativa `training-data-services` (2026-09-16)

- **T-01 — Esquema de `training.json` y del caso** New opt-in `training-data-services` skill: `training.json` config and a dependency-free case schema validator with closed status/outcome vocabularies.
- **T-02 — Consumir `redact.py` compartido y registrar la capacidad `training`** `/doctor` and `/setup` now list the opt-in `training` capability (off without `training.json`, no network), and case redaction reuses the plugin's single shared secret-redaction module.
- **T-03 — Plantillas y estructura de directorios del case store** Case store templates ship with the skill: an example store with a failure-then-correction pair, an index sample and a field-by-field guide; the store lives outside Git and `docs/knowledge/`.
- **T-04 — Recorder determinista (crear/actualizar caso)** New case recorder (`case-recorder.py record`): immutable, versioned cases with secrets redacted before touching disk; versions are never overwritten and rejected cases are kept.
- **T-05 — Puerta de aprobacion humana para Gold** Gold is always a human action: `set-status … approved` fails unless `--approved-by-human` is passed; only `validation.json` is rewritten, atomically.
- **T-06 — Indice `cases_index.jsonl` y consulta basica** Append-only `cases_index.jsonl` that can be listed, filtered, checked against `cases/` and rebuilt from it; corrupt lines are skipped with a warning. (`skills/training-data-services/scripts/case-recorder.py`, `skills/training-data-services/scripts/test_case_recorder.py`, `skills/training-data-services/SKILL.md`)
- **T-07 — Deduplicacion por shingles (reutilizando `code-health.py`)** Near-duplicate detection without embeddings or network: word shingles and Jaccard similarity, boilerplate ignored, exact prefix filtering and deterministic groups.
- **T-08 — Particion anti-leakage por familia** The dataset assembler reserves whole case families for the benchmark, refuses to export without one declared, and drops training cases that near-duplicate a benchmark case. (`skills/training-data-services/scripts/dataset-assembler.py`, `skills/training-data-services/scripts/test_dataset_assembler.py`)
- **T-09 — Ensamblador de dataset y puente a `knowledge-curator`** Gold-only train/benchmark JSONL export with provenance and a hashed manifest that never overwrites an export, plus an opt-in bridge that proposes Gold to knowledge-curator.
- **T-10 — Opt-in en setup y doctor** `/doctor` shows case counts per status and dataset freshness for an enabled `training` capability, time-bounded on large stores; `/setup` offers creating `training.json`.
- **T-11 — Aislamiento, regresion, interop y cierre** Isolation tests guarantee only human-approved Gold reaches the dataset and hooks never touch the case store; CI now also runs the training-data-services and knowledge-services test suites.

### Fixed — redacción de secretos (2026-09-28)

- **La redacción de secretos detecta ya la forma JSON `"password": "…"`** El redactor compartido casaba `password=…` y `password: …`, pero no una clave sensible entre comillas seguida de su valor entre comillas (`"password"`, `"api_key"`, `"token"`, `"secret"`…), así que esa forma podía llegar tal cual al journal de sesión. Ahora se redacta entera, y en los datos estructurados (argumentos de las llamadas a herramientas) se redacta el valor textual de cualquier clave sensible. (`agent-kits/shared/redact.py`, `agent-kits/shared/journal.py`)

### Cambiado

- La memoria técnica del propio repositorio del plugin (`docs/knowledge/`) deja de versionarse; los tests que dependían de ella usan fixtures sintéticos y el linter trata sus citas como memoria local.

## [1.22.0] - 2026-09-28

### Fixed — `knowledge-services` (2026-09-26)

- **`markdown-export` rechaza un `export_dir` dentro de `docs/knowledge/` sean cuales sean sus mayúsculas, en todos los sistemas** La contención comparaba rutas con `normcase`, que fuera de Windows no toca las mayúsculas: en macOS (APFS, que no las distingue) `DOCS/KNOWLEDGE/APPROVED/x` —el mismo directorio que `docs/knowledge/approved/x`— pasaba la comprobación. Ahora compara además con `casefold()` en todos (en Linux la regla peca de estricta, como el resto del plugin). Salió a la luz al empezar a ejecutarse la suite de la skill en la CI. (`skills/knowledge-services/backends/markdown_export.py`)

### Added — iniciativa `graphiti-memory` (2026-09-15)

- **T-01 — Puerta de dependencia, `backends.graphiti` en el esquema y suite de contrato** Los proyectos pueden declarar un backend Graphiti opcional (desactivado por defecto) en su configuración de conocimiento, con validación de endpoint local, proveedor de modelo, timeout/concurrencia de las llamadas y reglas de enrutado.
- **T-02 — Ontologia derivada de `taxonomy.json` y relaciones temporales** Graphiti ya deriva sus tipos de entidad y relaciones desde la taxonomia del proyecto, sin listas de dominio fijas en el plugin, y la propuesta de configuración incluye ahora el mapeo que hace esos tipos realmente efectivos. (`skills/knowledge-services/backends/graphiti_model.py`, `tests/test_graphiti_model.py`, `tests/test_console_encoding.py`)
- **T-03 — Politica de escritura y autoridad** Documentada la unica via de escritura a Graphiti (knowledge-sync.py tras la aprobacion del curator); ningun agente normal escribe en el grafo directamente. (`agents/knowledge-curator.md`, `docs/agents/knowledge-curator.md`, `docs/agents/ROLES.md`)
- **T-04 — Adaptador `graphiti.py`: cliente, `health` y proveedores** Added a Graphiti MCP client (health check, streamable-HTTP handshake) and pluggable providers, laying the groundwork for the local knowledge-graph memory backend.
- **T-05 — `plan`/`apply` idempotentes sobre `outbox.py` y `mode: shadow`** The Graphiti backend now publishes approved knowledge idempotently (safe to retry, no duplicates) and defaults to a safe "shadow" mode that never reads from the graph.
- **T-06 — `verify`, `rebuild` reproducible y `revoke`** Removed knowledge entries are now marked invalid in the graph on the next sync (a safe tombstone, never a hard delete), and a full rebuild is reproducible and scoped to the project's own data.
- **T-07 — Router por configuracion e intent declarado** Knowledge queries can now declare an intent (`knowledge-find.py --intent temporal`): if the project's configuration routes that intent to a graph backend in read mode, the answer comes from the graph with its evidence, status and source path; anything else falls back to the local corpus.
- **T-08 — Capacidad `graphiti` registrada, setup/doctor y documentacion runtime** Projects can now turn on the optional Graphiti graph memory from `/setup` and see its state in `/doctor` (off, shadow, read or misconfigured, each with the fix); enabling it only edits the project's own knowledge configuration and never registers an MCP server or touches global settings.
- **T-09 — Aislamiento, modelos locales y seguridad** The repository now has a security regression suite for the Graphiti memory: hooks make no network calls, excluded data never reaches the graph, an invalid local model output degrades to dead-letter, and the MCP client refuses cloud metadata endpoints, public hosts and unsafe redirects.
- **T-10 — Interop, QA y retro** The Graphiti memory initiative ships with a QA report for its no-UI verification: every acceptance criterion is mapped to the tests that exercise it, and the plugin lint, evals and interop checks are green.

## [1.21.1] - 2026-09-22

### Fixed — instalaciones en Codex y OpenCode (2026-09-22)

- **`ad770e4` — El manifiesto del plugin viaja a OpenCode y `/doctor` distingue ausente de roto** User-scope installs now ship the `.claude-plugin/` manifest into the OpenCode plugin, and `/doctor` reports an absent field differently from a broken one, with a `.codex-plugin/` fallback. (`install/providers.mjs`, `agent-kits/shared/doctor.py`, `tests/installer.test.mjs`, `agent-kits/shared/test_doctor.py`)
- **`09f55b2` — Codex: `authentication` válido, alta en la raíz y sin duplicar la entrada** The Codex manifest now ships `authentication: ON_INSTALL` (`NONE` broke `marketplace list` entirely), `marketplace add` resolves `source.path` against the marketplace root, and the registry merge upserts in place — keeping foreign entries and collapsing historical duplicates. (`scripts/export-interop.py`, `install/providers.mjs`, `install/install.mjs`)
- **`8a35aaa` — Los 4 rojos preexistentes de Windows, diagnosticados y cerrados** `matarArbol` falls back to PowerShell CIM when `wmic` is missing (Win 11), the I2-1 test fakes `HOME`, the toast test gates on a real `python3` (the Microsoft Store stub fooled `command -v`), and the executable-bit test skips on Windows, where +x does not exist. (`install/install.mjs`, `tests/installer.test.mjs`, `tests/opencode-plugin.test.mjs`, `agent-kits/shared/test_doctor.py`)

## [1.21.0] - 2026-09-19

### Fixed — iniciativa `jira-review-comments` (2026-09-19)

- **T-01 — La skill `adversarial-review` publica el evento `revision`/`gaps` de CADA intento** The adversarial review now posts its verdict to Jira after every attempt (the `revision`/`gaps` comment with the graded gap table), so each task's issue shows the result of each verification; before, four pieces each assumed another one would post it and nothing reached Jira.
- **T-02 — Guardarraíl: test de propiedad única sobre los ficheros reales** A regression test now guards that exactly one piece owns posting the review verdict to Jira. (`tests/test_review_jira_owner.py`, `docs/roadmap/README.md`)
- **T-03 — `jira-flow.py` elige la sección del intento por las tareas pedidas** The review comment posted to Jira for a task now comes from that task's own review round, not from a different phase that happened to share the same attempt number.
- **T-04 — `ledger-lint.py` avisa de cabeceras de revisión que NO casan con el patrón** `ledger-lint` now flags review headers with the wrong shape so a task's Jira comment never silently comes from the wrong review round. (`agent-kits/shared/ledger-lint.py`, `tests/test_ledger_lint.py`)

### Added — iniciativa `knowledge-services` (2026-09-15)

- **T-01 — Esquema versionado `taxonomy.schema.json`, `backends` y plantillas** El plugin ahora valida la configuración de conocimiento del proyecto (`taxonomy.json`) y sus backends declarados, con un default seguro y sensible al proyecto (sin id_prefix ni rutas de categoría inseguras heredadas del plugin) cuando el proyecto no configura nada.
- **T-02 — Indice canonico y validador determinista sobre la taxonomia configurada** El plugin valida y construye un indice de conocimiento aprobado por proyecto, detectando IDs duplicados, versiones ausentes, enlaces rotos, rutas fuera de la carpeta aprobada o campos de frontmatter mal formados antes de exportarlos.
- **T-03 — Estructura e ignorados de derivados** El flujo de conocimiento del proyecto ahora separa claramente lo propuesto (`candidates/`) de lo aprobado (`approved/`), con las exportaciones a backends siempre excluidas del control de versiones, incluso en proyectos anidados.
- **T-04 — Agente knowledge-curator, docs y evals** Nuevo agente `knowledge-curator`, el unico que aprueba o rechaza conocimiento propuesto y lo mueve a `docs/knowledge/approved/`.
- **T-05 — Documenter propone, no promociona** `documenter` ahora propone (nunca aprueba) candidatos de conocimiento al cerrar la documentacion del proyecto. (`agents/documenter.md`, `docs/agents/documenter.md`, `docs/agents/ROLES.md`)
- **T-06 — Fase 4-bis Knowledge Gate** `/dev-cycle` gana la Fase 4-bis "Knowledge Gate": tras QA verde y documentar, cura los candidatos de conocimiento pendientes con omision honesta si no hay ninguno.
- **T-07 — `knowledge-sync.py`, contrato de adaptador y adaptador `test`** Nuevo motor interno `knowledge-sync` que publica el conocimiento aprobado del proyecto a servicios externos configurables, respetando siempre las reglas de enrutado por categoría.
- **T-08 — Adaptador Kwipu (`markdown-export`) y skill** El export a Kwipu ya escribe un Markdown con metadatos de origen y confianza por cada pieza de conocimiento aprobada, y avisa (sin tocar nada del stack) cuando el grafo se queda desactualizado.
- **T-09 — Opt-in en setup y doctor a traves del registro de capacidades** `/doctor` ahora avisa en vivo si una capacidad opcional (como Kwipu) esta desactivada, mal configurada o con el grafo externo desactualizado, y `/setup` ofrece activarlas y crear su configuracion en un solo paso.
- **T-13 — Registro de capacidades `capabilities.py`** `/setup` y `/doctor` podran enumerar las capacidades opcionales del plugin (Knowledge Gate, Kwipu y las que se añadan despues) desde un unico registro, sin codigo especifico por capacidad, con una sola lectura de `taxonomy.json` por consulta. (`agent-kits/shared/capabilities.py`, `agent-kits/shared/test_capabilities.py`, `agent-kits/shared/README.md`)
- **T-10 — Aislamiento, seguridad y regresion** Se añade una suite de regresión de extremo a extremo para el Knowledge Gate y se corrigen tres fallos heredados (listas de frontmatter que se truncaban con comentarios, un doble error de validación y un coste innecesario al indexar).
- **T-11 — Documentacion, espejos y changelog** La documentación de referencia (README ES/EN e índice del roadmap) ya refleja el estado y el alcance del Knowledge Gate y sus backends declarados. (`docs/README.md`, `docs/en/README.md`, `docs/roadmap/README.md`)
- **T-12 — Puertas completas, QA y retro** Cierra la implementacion de knowledge-services (esquema, curador, sincronizacion con backends y exportador Markdown para Kwipu) con su regresion end-to-end documentada.

### Fixed — iniciativa `session-end-durable-capture` (2026-09-17)

- **T-01 — `outbox.py`: cola atómica con claim, done y dead-letter** Nueva cola atómica compartida `agent-kits/shared/outbox.py` (claim exclusivo, reencolado de huérfanos, backoff, dead-letter, permisos privados), para el journal y los futuros exportadores de memoria.
- **T-02 — `redact.py` extraído de `journal.py` (una sola fuente)** `redact.py` extrae la redacción de secretos de `journal.py` a un módulo compartido único (CA-11), con copia declarada en `copias.json` para el paquete portable.
- **T-03 — `journal.py capture-end` + exec form en `hooks.json`** `SessionEnd` pasa a captura ultraligera (`journal.py capture-end`, exec form, `timeout: 5`): un envelope atómico en la cola, sin git, IA ni red. Un `Hook cancelled` ya no pierde la sesión.
- **T-04 — `journal.py replay`: claim, materialización, verificación, dead-letter** `journal.py replay` materializa la cola con claim exclusivo, cerrojo presupuestado, reintentos con backoff y dead-letter por item; la entrada lleva `cierre` y la fecha real del cierre.
- **T-05 — Reconciliación presupuestada en `SessionStart` y huérfanas** `SessionStart` drena la cola y recupera huérfanas en la misma pasada (`replay --con-recover`, 300 ms / 3 items, acotado en `dev.json`); `recover` a demanda sin tope, `purge --confirm`, avisos saneados
- **T-06 — `journal.py status` y sección «Journal» de `/doctor`** `journal.py status` y sección «Journal» en `/doctor` con contadores, huérfanas, dead-letter y remedio nombrado; triage del «Hook cancelled» (aviso del runtime frente a pérdida real).
- **T-07 — Bench de captura y matriz de garantías** `scripts/bench-session-end.py` mide la captura in-process (p95 ≤ 100 ms en CI) y comprueba que escribe; matriz de garantías en `observability` ES/EN y `FLOWS` ES/EN al flujo captura → cola → replay.
- **T-08 — GOT-011, changelog, interop y puertas** `GOT-011` documenta la causa y el remedio del `Hook cancelled`; checklist manual M-01 para verificar el hook en Codex real.

## [1.20.2] - 2026-09-15

### Corregido

- **Descriptions más breves.** Las 52 caben en 600 caracteres; 25 trasladan el alcance completo a cuerpos o referencias, conservan los literales de activación y reducen la estimación de tokens fijos en más de 3.200 por sesión.

- **Arranque del statusline.** Usa un Python aislado sin caché y ninguno con entrada y ledgers iguales, conserva el formato y selecciona intérpretes válidos evitando alias de WindowsApps.

- **Limpieza de temporales del índice.** Elimina temporales SQLite y journals antiguos solo de PIDs confirmados muertos, conserva los recientes o de dueño dudoso y limpia ambos ficheros propios tras reconstruir.

- **Timeout de arranque y captura aislada.** Declara 30 s para SessionStart y ejecuta la captura de prompts con `-I -S`, conservando la redacción y los opt-outs de privacidad.

- **Coherencia de metadatos de release e indice del roadmap.** Los metadatos y la entrada del marketplace de Claude Code quedan alineados con los manifiestos de runtime, y las iniciativas permanecen dentro de la tabla renderizada del indice.

### Aniadido

- **Plan de implementacion de servicios de conocimiento.** Un roadmap acotado define conocimiento Markdown gobernado y una exportacion derivada opcional a Kwipu, dejando Graphiti para una iniciativa posterior.

## [1.20.0] - 2026-09-11

### Fixed — iniciativa `installer-registro-real` (2026-09-11)

- **T-01 — Banner y multiselect con checkboxes, cero dependencias** El instalador `npx` muestra un título al arrancar y permite elegir los runtimes con checkboxes (espacio marca, Enter confirma), con los detectados preseleccionados. (`install/install.mjs`, `tests/installer.test.mjs`)
- **T-02 — Claude Code: modo plugin por defecto (CLI oficial → registro directo), `--mode copy` explícito** En Claude Code el instalador registra el plugin de verdad (hooks, namespace y actualizaciones), con la CLI oficial o escribiendo su registro; copiar el bundle es ahora `--mode copy`. (`install/providers.mjs`, `install/install.mjs`, `tests/installer.test.mjs`)
- **T-03 — Codex: `marketplace add` + `enabled = true` (y `hooks`) en `config.toml`** En Codex el instalador registra el marketplace con la CLI y habilita el plugin en `config.toml`, que es lo que faltaba para que skills y hooks aparezcan. (`install/providers.mjs`, `install/install.mjs`, `tests/installer.test.mjs`)
- **T-04 — OpenCode: registrar el adaptador de hooks en `opencode.json`** En OpenCode el instalador registra el adaptador de hooks en `opencode.json`, además de copiarlo. (`install/providers.mjs`, `install/install.mjs`, `tests/installer.test.mjs`)
- **T-05 — `/doctor` y `status` comprueban el registro real, no la existencia de ficheros** `/doctor` y `status` dicen si el plugin está registrado de verdad en cada runtime; una copia del bundle en `.claude/` ya no pasa por «hooks registrados».
- **T-06 — Documentación, checklist M-01 y CHANGELOG** Documentación del instalador al día (modos, fuente, respaldo sin CLI) y checklist de verificación manual en Codex y OpenCode.

### Fixed — iniciativa `usage-meter-transcripts` (2026-09-10)

- **T-01 — `_project_transcript_dir()` codifica el `cwd` como Claude Code y se prueba SIN `--transcript-dir`** `usage-meter` vuelve a encontrar las transcripciones en Windows y en rutas con espacios o puntos: la clave de la carpeta se codifica como lo hace Claude Code (todo carácter no alfanumérico → `-`), así que el coste de generación de specs, planes y tareas puede volver a medirse en vez de estimarse. (`agent-kits/shared/usage-meter.py`, `agent-kits/shared/test_usage_meter.py`)
- **T-02 — `GOT-010`: la función que localiza las transcripciones tenía cobertura cero** Documentado en `GOT-010` por qué el coste medido del plugin era una estimación en Windows sin que ningún test lo viera. (`docs/knowledge/gotchas/GOT-010-usage-meter-nunca-encontro-las-transcripciones.md`, `docs/knowledge/README.md`)
- **T-03 — El parser suma también los JSONL de los subagentes (`<session-id>/subagents/agent-*.jsonl`)** `usage-meter` suma también los transcripts de los subagentes (`<session-id>/subagents/agent-*.jsonl`): antes contaba solo la sesión principal —un 44 % menos del coste real medido— y lo publicaba como medido. (`agent-kits/shared/usage-meter.py`, `agent-kits/shared/test_usage_meter.py`)

### Añadido

- **Personas de proyecto en el brief del subagente (project-specialization, F1).** `agent-kits/shared/task-brief.py` resuelve la persona de dominio en una cascada de tres escalones — `.claude/personas/<tipo>.md` del PROYECTO, luego el catálogo del plugin, luego genérico con aviso — así que `- **Tipo**:` deja de estar limitado a los seis tipos de fábrica y un equipo puede inyectar su propia doctrina en cada tarea despachada. Endurecido por la revisión de dos lentes (24 gaps cerrados): guarda `OSError` por escalón, recorte alineado a línea que nunca parte un fence ni un comentario HTML, delimitadores visibles de apertura y cierre más neutralización de `#` para que una persona no pueda suplantar `## Contrato de retorno`, y un suelo de contenido (`PERSONA_SUELO_CHARS = 1300`, por encima de la mayor del catálogo) con aviso en runtime que nombra la causa *medida* cuando el brief supera `BRIEF_TOPE_CHARS`. Docs: `docs/SPECIALIZATION.md` (+ espejo EN), `FLOWS.md` §6d, fila de `/specialize` en `ROLES.md`. F2/F3 (el comando `/specialize` y el registro `.claude/pieces.json`, `ADR-014`) son contrato de diseño aprobado, aún no entregado. Entrada manual: el ledger sigue `en-progreso`, así que `changelog-sync` no la recogerá hasta cerrar la iniciativa. (`docs/roadmap/2026-09-09-project-specialization/`)

## [1.19.0] - 2026-09-08

### Corregido

- **Todo el frontmatter `.md` vuelve a ser YAML válido (187/187), así que GitHub deja de mostrar
  «Error in user YAML: mapping values not allowed in this context».** Había 64 ficheros afectados —
  6 agentes, 5 comandos/skills, 41 entradas de memoria, 10 artefactos del roadmap y la plantilla del
  architect. La causa era siempre la misma: un escalar YAML *plano* con `: ` dentro. Cada arreglo se
  eligió para que los parsers regex del propio repo sigan leyendo lo mismo: los textos largos pasan a
  bloque plegado `>` (el estilo que ya usaban 12 skills, que conserva los disparadores entrecomillados
  literales — las evals siguen en 135/135); `estado: aceptada (validada: X)` pasa a `(validada por X)`
  en vez de entrecomillarse, porque `knowledge-find.py` lee el estado con
  `re.match(r"\s*([a-záéíóú-]+)")` y una comilla inicial lo dejaría sin estado; y los placeholders de
  plantilla se entrecomillan (`{{X}}` es un mapa en flujo para YAML). La celda del índice de
  `docs/knowledge/README.md` —de donde `knowledge-find.py` lee el estado de verdad— se actualizó en la
  misma pasada.
- **`lint_plugin.py` gana la puerta que lo vigila, y el arreglo del parser que lo escondía.** El nuevo
  `lint_frontmatter_yaml` denuncia el patrón exacto como ERROR con los tres arreglos válidos; se cruzó
  con PyYAML sobre los 187 ficheros y coincide en todos (las colecciones en flujo tipo
  `tokens_reales: { entrada: 40 }`, los valores que son solo comentario y los escalares entrecomillados
  se aceptan correctamente). Aparte, `parse_frontmatter` NO plegaba los bloques `>`/`|` —devolvía
  `">"`—, así que los chequeos de description del propio linter eran ciegos a cualquier description
  plegada mientras `evals/check.py`, `skill-index.py` y `_frontmatter_plegado` sí plegaban: la misma
  clave se leía distinta según quién la leyera.

### Añadido

- **El plugin se instala en Codex y OpenCode, no solo en Claude Code.** `scripts/export-interop.py`
  traduce las piezas reales del repo al formato que lee cada runtime: Codex recibe un plugin nativo
  (`.codex-plugin/plugin.json`, `.agents/plugins/marketplace.json`, agentes como `.toml` con
  `model_reasoning_effort`, comandos como `/prompts:<nombre>` y un fichero de hooks con SOLO los
  eventos que Codex dispara de verdad) y OpenCode recibe agentes y comandos con
  `permission`/`temperature` más un adaptador de hooks en JS (`hooks/opencode-plugin.js`). Las skills
  viajan sin traducir: su frontmatter `name` + `description` es ya lo que exigen los tres runtimes.
  48 ficheros generados, deterministas, con `--check` en la CI y en `release.py` para que no se
  publique una interop desincronizada.
- **`npx @daycry/custom-agents` — instalador multi-proveedor con cero dependencias.** Menú
  interactivo que marca los runtimes detectados, o `-p claude-code,codex,opencode` / `--all`, con
  `--scope project|user`, `--dry-run`, `status`, `list` y `uninstall`. Es idempotente, **fusiona** tu
  configuración JSON en vez de pisarla y apunta la lista exacta de ficheros que escribió, así que
  `uninstall` borra esos y ni uno más: un fichero tuyo dentro de una de sus carpetas sobrevive, y tu
  configuración también.
- **`docs/INTEROP.md` (+ espejo en inglés) con la tabla de degradación.** Qué funciona igual, qué se
  sustituye y qué se pierde en cada runtime — incluidos los dos huecos que importan: el hook de
  guardia por agente de `implementer`/`architect` es un `deny` de Claude Code y fuera de ahí el
  agente lo auto-comprueba con `guardrail-check.py`, y los avisos de progreso del ledger no llegan a
  Codex porque solo dispara Pre/PostToolUse para `Bash`.

### Cambiado

- **El `find` de runtime que resuelve los kits conoce ahora seis raíces, dos por runtime** (regla 5 de
  CONVENTIONS): `.claude`, `.codex` y `.opencode` en el proyecto, y después `~/.claude`, `~/.codex` y
  `~/.config/opencode` — el directorio global de OpenCode no es `~/.opencode`. Ni Codex ni OpenCode
  buscan kits bajo `.claude/`, así que sin esas raíces un plugin instalado en ellos encontraría sus
  skills pero no su toolkit. Aplicado a las 88 ocurrencias de 56 piezas.
- **Tres descriptions de skill caben ya en el tope de 1.024 caracteres de OpenCode**
  (`api-contract`, `code-health`, `dependency-upgrade`): pasado ese límite OpenCode no avisa,
  simplemente no carga la skill. Se recortó solo mecánica que ya vive en el cuerpo de la skill, ni un
  disparador entrecomillado. Lo avisa el linter y lo falla `tests/test_export_interop.py`.
- **`release.py` bumpea cinco manifiestos, no tres**, y añade `export-interop.py --check` a sus
  puertas: los manifiestos de Codex y el `package.json` no pueden anunciar una versión que el plugin
  no tiene.

## [1.18.1] - 2026-09-08

### Corregido

- **Las cifras medidas de la escalera del CHANGELOG vuelven a cuadrar con el corpus (467, no 539).** Recortar
  el campo `Changelog:` de una tarea —justamente el bullet que fijaba el techo— bajó el máximo real después de
  haber escrito las cifras, y dejó 11 marcas `<!--m:…-->` desfasadas en 5 ficheros y la CI roja en `master`.
- **Las copias de la doctrina se comparan por contenido, no por bytes crudos.** Con `core.autocrlf=true` un
  `checkout` de otra rama deja la copia en CRLF y el original en LF, así que `tests/test_doctrina_viaja.py`
  decía «difiere» con los blobs del *índice* de git idénticos. Ahora normaliza los finales de línea y además
  afirma la igualdad de blobs en el índice, que es la que viaja.
- **Ese test decodifica a su proceso hijo como UTF-8** (`encoding=`), la regla que `GOT-005` y
  `tests/test_console_encoding.py` exigen a todas las suites del repo.

### Cambiado

- **`GOT-007` recoge ahora el patrón general, no solo su primera instancia:** una puerta verde certifica el
  estado en que se ejecutó, así que hay que volver a correr la puerta que vigila *justo* lo que se tocó
  después del **último** cambio — y recordar que `release.py` no corre pytest: la puerta real es CI.

## [1.18.0] - 2026-09-08

### Changed — iniciativa `sin-motor-externo` (2026-09-04)

- **T-01 — El README dice lo que el plugin hace, no contra quién** El README ya no compara el plugin con otros: describe lo que hace y deja de ofrecer delegar la implementación en un motor externo. (`README.md`, `README.es.md`)
- **T-02 — `/dev-cycle` retira el Modo A: la cadena nativa es el único motor** `/dev-cycle` ya no tiene modo de motor externo ni flag `--superpowers`: la cadena nativa del plugin es el único motor de implementación, y el comando queda más corto y con una sola ruta.
- **T-03 — Las notas de atribución describen el patrón, no la fuente** Las notas de diseño del plugin explican el patrón que aplican en vez de citar de qué plugin viene, sin perder nada de lo que decían técnicamente.
- **T-04 — El fixture del test de `skill-index` deja de citar un flag inexistente (y el recorte pasa a estar probado)** El índice de piezas que se inyecta al arrancar sesión tiene ahora probado el recorte del `argument-hint` largo, que antes no lo estaba. (`agent-kits/shared/test_skill_index.py`)
- **T-05 — Las cifras VIVAS de la escalera del CHANGELOG se re-miden al entrar este ledger en el corpus** Las cifras medidas que la documentación del CHANGELOG afirma vuelven a reproducir con la medición del repo de hoy. (`skills/changelog-sync/references/medicion-escalera.md`, `skills/changelog-sync/SKILL.md`, `docs/knowledge/adr/ADR-012-resumen-del-changelog-lo-escribe-quien-cierra-la-tarea.md`)

### Added — iniciativa `memory-retrieval` (2026-09-04)

- **T-01 — Capa 1 de `knowledge-find.py`: consulta → aciertos compactos** Los agentes pueden consultar la memoria técnica del proyecto con una orden en vez de leer el índice entero: cada acierto es una línea compacta con el estado delante, y el área se casa sin acentos ni mayúsculas. (`agent-kits/shared/knowledge-find.py`, `tests/test_knowledge_find.py`, `tests/test_console_encoding.py`)
- **T-02 — Capa 2: `--related <ID>` con grafo curado** Desde cualquier entrada de la memoria técnica se puede pedir su grafo curado (qué la sustituyó o a qué sustituye, qué más salió de la misma iniciativa y qué comparte área), en vez de una lista cronológica. (`agent-kits/shared/knowledge-find.py`, `tests/test_knowledge_find.py`)
- **T-03 — Capa 3 (`--show`) e índice SQLite FTS5 reconstruible** La memoria técnica se puede abrir entera por su ID, y las consultas van sobre un índice de texto completo en `.claude/` que se reconstruye solo cuando el corpus cambia; si el índice no se puede usar, la consulta responde igual leyendo los ficheros. (`agent-kits/shared/knowledge-find.py`, `tests/test_knowledge_find.py`, `.gitignore`)
- **T-04 — Lint del índice: biyección `ficheros ↔ filas` y `area` obligatoria** El índice de la memoria técnica queda vigilado: una entrada sin fila, una fila sin área o un enlace roto hacen fallar el linter del plugin y la suite, nombrando el fichero o el ID. (`tests/test_knowledge_index.py`, `scripts/lint_plugin.py`, `tests/test_lint_plugin.py`)
- **T-05 — Memoria técnica en `task-brief.py`, presupuestada y enrutada por `Tipo`** El brief que recibe cada subagente trae ahora los aciertos de la memoria técnica que tocan su tarea (por tipo, título e iniciativa), con tope de 600 tokens y el estado de cada entrada delante; sin memoria en el proyecto el brief sale como antes. (`agent-kits/shared/task-brief.py`, `agent-kits/shared/test_task_brief.py`, `agent-kits/shared/knowledge-find.py`)
- **T-06 — Memoria del área activa al arrancar sesión, con tope propio** Al arrancar o retomar una sesión (también tras compactar), el contexto trae los aciertos de la memoria técnica del área de la iniciativa activa, topados a 300 tokens y sin desplazar el índice de piezas ni el roadmap; se apaga con `sesion.memoria: false`. (`hooks/session-context.sh`, `tests/test_hooks_shell.py`, `agent-kits/shared/doctor.py`)
- **T-07 — El reparto por agente de `knowledge-check.md` deja de ser solo prosa** Cada agente sabe ya qué orden exacta de la memoria técnica le toca ejecutar (por área, tipo de entrada o tarea) en vez de leer el índice entero y decidir; el revisor adversarial también consulta los ADR del área del diff.
- **T-08 — `tests/test_memory_path.py`: el camino se recorre, con su mutante** La suite comprueba, sin gastar tokens, que la memoria técnica del área de una tarea llega de verdad al brief del subagente y al arranque de sesión, y que las de otras áreas no: si alguien quita la inyección, la suite se pone roja. (`tests/test_memory_path.py`)
- **T-09 — Casos en `evals/` para el camino de memoria** La suite de evals comprueba que el implementador cita el gotcha de su área y el evaluador la lección de estimación que le toca, y no al revés, sobre un proyecto de prueba con memoria técnica inventada. (`evals/cases/agent-implementer.json`, `evals/cases/agent-evaluator.json`, `evals/fixtures/project/`)
- **T-10 — `/doctor` puntúa la salud de la memoria** `/doctor` deja de dar por sana una instalación con la memoria a medias: cuenta las entradas curadas por familia y estado, valida el índice de la memoria (❌ si una entrada no tiene fila), avisa si el journal sigue a 0 con memoria curada y si CALIBRATION.md lleva más de 14 días sin fila con iniciativas cerradas después, diciendo cuántas y cuáles. (`agent-kits/shared/doctor.py`, `agent-kits/shared/test_doctor.py`)
- **T-19 — Cierre de los gaps del intento 1 (Fases 1-3)** La consulta libre de la memoria técnica ignora las palabras sin contenido y ordena por título, área e ID antes que por el cuerpo: una pregunta en lenguaje natural trae lo que toca y una sin sentido no trae nada. El brief del subagente lleva la verificación una vez, sin rojos anteriores ni presupuesto, y cabe en 2.500 tokens; el arranque de sesión con varias iniciativas activas cuenta los aciertos una vez; `/doctor` valida el índice de memoria con el criterio exacto del linter.
- **T-11 — Hook `UserPromptSubmit`: log crudo no versionado con opt-out** Cada turno del usuario queda en un log crudo no versionado (`.claude/session-prompts-*.log`) para la bitácora, con opt-out por turno `<private>` y por proyecto, y sin frenar nunca la sesión. (`hooks/user-prompt-capture.sh`, `hooks/hooks.json`, `tests/test_hooks_shell.py`)
- **T-12 — `SessionEnd` escribe él mismo `decisiones` y `pendientes`; `ADR-010` revisado** La entrada del journal trae `decisiones` y `pendientes` reales, extraídas sin modelo de los turnos del usuario; `ADR-010` queda revisado: el hook no devuelve, escribe. (`agent-kits/shared/journal.py`, `hooks/session-journal.sh`, `agent-kits/shared/test_journal.py`)
- **T-13 — Resumen episódico por IA, opt-in y degradando siempre** Resumen de sesión por IA opt-in (`sesion.resumen: true`, `claude -p --bare`) que siempre degrada a la entrada determinista si no hay CLI, clave o respuesta válida. (`hooks/session-journal.sh`, `agent-kits/shared/journal.py`, `agent-kits/shared/test_journal.py`)
- **T-14 — Promoción journal → candidata a lección por la puerta de `/retro`** `journal.py candidatas` propone como lección `propuesta` los patrones que se repiten en dos o más sesiones; `/retro` los muestra y solo el usuario los promueve. (`agent-kits/shared/journal.py`, `commands/retro.md`, `agent-kits/shared/test_journal.py`)
- **T-20 — Cierre de los gaps del intento 1 (Fase 4)** Privacidad del journal de punta a punta: `<private>` ya no se filtra por la transcripción, los secretos evidentes se redactan, el log nace ignorado por git y 0600, y la entrada se escribe atómica. (`agent-kits/shared/journal.py`, `agent-kits/shared/test_journal.py`, `hooks/user-prompt-capture.sh`)
- **T-15 — Doctrina del plugin como assets, separada de la memoria del proyecto** Las 9 lecciones de estimación viajan con el plugin como doctrina del `evaluator` (copias byte a byte con test); la memoria del proyecto consumidor sigue naciendo vacía. (`agent-kits/evaluator/assets/doctrina/`, `scripts/export-skills.py`, `tests/test_doctrina_viaja.py`)
- **T-16 — El `evaluator` estima con ese fondo sin engordar su prompt** `knowledge-find.py --doctrina` lee la doctrina del plugin sin tocar la memoria del proyecto (cada acierto dice de dónde viene) y el prompt del `evaluator` adelgaza a 15.024 bytes. (`agent-kits/shared/knowledge-find.py`, `agents/evaluator.md`, `tests/test_doctrina_viaja.py`)
- **T-17 — `/retro` se dispara al cerrar una iniciativa** La retro es una puerta del cierre de `/dev-cycle` (`retro-gate.py`: `retro.md` + fila en `CALIBRATION.md`, exit 0 obligatorio), no un comando que alguien recuerda. (`commands/retro.md`, `commands/dev-cycle.md`, `agent-kits/shared/doctor.py`)
- **T-18 — Doc ES/EN y las entradas de `docs/knowledge/` que salen de aquí** La doc ES/EN describe la captura del turno, el resumen IA opt-in, la doctrina y la retro como puerta; ADR-013 fija las tres capas de la memoria y LES-015 la lección de privacidad de F4.
- **T-21 — Cierre de los gaps del intento 1 (Fases 5-6)** La puerta de retro acepta el formato real de las retros y entra en la suite de codificación; el titular de la doctrina sale del cuerpo; la spec pasa a `implementada` solo con la puerta abierta.

## [1.17.1] - 2026-09-04

### Fixed — iniciativa `ci-sin-identidad-git` (2026-09-04)

- **T-01 — La identidad va EN el repo, no en los `git` del test** La suite del repo deja de depender de que quien la ejecute tenga identidad de git configurada, así que la CI vuelve a verde. (`tests/test_release.py`)
- **T-02 — Guardarraíl y contrato del producto** Si alguien vuelve a escribir una fixture que crea un repo git sin identidad, la suite se pone roja diciendo por qué, y queda probado que `release.py` sin identidad configurada escribe los ficheros y explica qué hacer en vez de reventar. (`tests/test_release.py`, `docs/knowledge/gotchas/GOT-006-sin-identidad-git-en-ci.md`, `docs/knowledge/README.md`)

## [1.17.0] - 2026-09-04

### Changed — iniciativa `changelog-brief` (2026-09-04)

- **T-01 — La escalera del resumen (campo `Changelog:` → 1.ª frase → oración principal → título)** El bullet de cada tarea pasa a ser un resumen de una o dos frases, y cuando no hay material que quepa dice el título de la tarea en vez de truncar la frase por la mitad. (`skills/changelog-sync/scripts/changelog-sync.py`, `skills/changelog-sync/scripts/test_changelog_sync.py`)
- **T-02 — Ficheros clave: 3, y ninguno cuando la lista no informa** Los bullets del CHANGELOG dejan de arrastrar listas de cinco ficheros repetidos: se muestran hasta tres, y ninguno cuando la tarea toca tantos que la lista no informaría. (`skills/changelog-sync/scripts/changelog-sync.py`, `skills/changelog-sync/scripts/test_changelog_sync.py`)
- **T-03 — El empuje para que el campo se escriba (`--check` y `ledger-lint`)** Al comprobar el changelog antes de una release, el script dice qué tareas cerradas no traen su resumen escrito, sin bloquear nada. (`skills/changelog-sync/scripts/changelog-sync.py`, `skills/changelog-sync/scripts/test_changelog_sync.py`, `agent-kits/shared/ledger-lint.py`)
- **T-04 — Que el campo se escriba: `implementer`, plantilla de tarea y `/dev-cycle`** Al cerrar una tarea, el agente que la implementa escribe en el ledger una frase con lo que cambia para quien usa el proyecto, y esa frase es la que acaba en las notas de la release. (`agents/implementer.md`, `agent-kits/planner/templates/tasks.md`, `commands/dev-cycle.md`)
- **T-05 — Doc y memoria** La documentación de la skill y las convenciones del ledger describen la escalera real y el campo nuevo, con la medición que eligió cada tope y los casos en los que el resultado sigue siendo pobre.
- **T-06 — Cierre de los gaps del intento 1 (parseo del campo, guarda de abreviaturas, tests con literales y cifras re-medidas)** Un resumen vacío o a medio escribir en el ledger ya no se cuela en el CHANGELOG como si fuera la nota de la tarea, y el recorte a dos frases deja de comerse la segunda por una abreviatura.
- **T-07 — Cierre de los gaps del intento 2 (la cifra la imprime el script, no la prosa)** Las cifras que la doc afirma las mide ahora el script y las compara la suite. Y un resumen escrito a mano deja de perderse por citar una plantilla, por acabar en abreviatura o por llevar un glob.

## [1.16.0] - 2026-09-04

### Added — iniciativa `parity-core` (2026-09-03)

- **Tiering de modelos configurable en dos capas** (`ADR-009`): cada agente declara `model` **y `effort`** (valores oficiales `low|medium|high|xhigh|max`, exigidos por el linter), y `.claude/dev.json` `"modelos": {"<agente>": {...}}` lo sobrescribe por agente. `agent-kits/shared/model-tier.py` resuelve el tier efectivo (frontmatter + config, con `fuente` por campo) y los cuatro orquestadores pasan `model` al Agent tool. Límite declarado con honestidad: el Agent tool no documenta `effort` por invocación, así que esa clave es informativa — solo el del frontmatter es efectivo. `/setup` paso 5-quater lo edita.
- **Agente `architect` + `design.md`**: desde una spec aprobada explora el repo y produce 2-3 opciones con trade-offs, criterios y recomendación; el **orquestador** las presenta por trozos (AskUserQuestion en Cowork, lista numerada en CLI), recoge la elección y re-invoca al agente para fijar `opcion_elegida`, escribir el ADR y pasar `design.md` a `aprobado`. Opt-in desde `/pm-cycle` (tras el go) y `/dev-cycle` Fase 2-a; `planner` lo lee y respeta la opción elegida. Con su propio hook de guardia `PreToolUse` (solo escribe `design.md`, el frontmatter `design:` y `docs/knowledge/adr/`).
- **Skill `tdd`** — fuente única de RED-GREEN-REFACTOR: la ley dura (el código escrito antes de su test se borra y se reescribe tras el rojo), evidencia obligatoria del rojo en el ledger, qué NO es TDD, excepciones declaradas, tabla de racionalización de 8 filas, `references/anti-patterns.md` y `references/by-stack.md` (cómo correr UN solo test rojo en pytest/jest/vitest/phpunit/go). `implementer` y `task-brief.py` la referencian en vez de repetir el método.
- **Agente `reviewer` (solo lectura)** ejecuta cada lente para `adversarial-review` (sin `Write`/`Edit` en `tools`, por construcción), con contrato de salida fijo y degradación a subagente genérico. Más las referencias compartidas `docs-style` (reglas de redacción técnica ES/EN que cargan documenter/analyst/planner/architect) y `plugin-dev/references/claude-code-contracts.md` (cada contrato oficial usado, con URL y fecha de verificación, para que las piezas dejen de re-consultar la doc).

### Added — iniciativa `memory-health` (2026-09-03)

- **`session-journal`** (`ADR-010`): un hook `SessionEnd` más `agent-kits/shared/journal.py` escriben una entrada determinista por sesión en `docs/knowledge/journal/` (iniciativa activa, ficheros tocados, tareas que cambiaron de estado, marcadores cerrados del meter), idempotente por `session_id` y reinyectada al arrancar/retomar (≤ 25 líneas). Solo escribe en proyectos que usan el plugin; excluida del espejo de Confluence; las entradas se versionan (opt-out documentado). **Sin resumen por IA**: el contrato oficial de `SessionEnd` ignora la salida de los hooks, y eso queda registrado en vez de fingido.
- **Skill `code-health`** (`code-health.py`): informe agnóstico de lenguaje con cuatro medidas — duplicación por shingles de tokens normalizados con pares `fichero:línea`, tamaño/anidamiento/funciones largas, hotspots (churn de git × tamaño) y TODO/FIXME envejecidos — con MD, `--json` y `--baseline`; el `evaluator` lo usa para pesar el riesgo y el `planner` para abrir tareas de deuda.
- **Skill `dependency-upgrade`** (`deps-inventory.py`): 7 formatos de manifiesto más lockfiles, `outdated` oficial cuando la herramienta está presente (nunca inventa un «latest»), clasificación del salto semver y una spec de actualización redactada para que `evaluator` la presupueste. Delimitada frente a `nemesis` (vulnerabilidades).

### Added — iniciativa `superiority` (2026-09-03)

- **`/doctor`**: diagnóstico determinista y sin efectos de la instalación — herramientas, resolución del plugin, hooks registrados, statusline, configs de `.claude/`, estado del trabajo (marcadores huérfanos, iniciativas activas, última entrada del journal) y versión del plugin sin red — con veredicto ✅/⚠️/❌ y **arreglo sugerido por línea**; MD y `--json`, exit 0/1. `/setup` lo ofrece cuando encuentra config previa.
- **Skill `changelog-sync`**: entradas `[Unreleased]`/`[Sin publicar]` en ambos CHANGELOG derivadas de los ledgers cerrados (un bullet por tarea, categoría por heurística con override `changelog:`), idempotente por slug, `--dry-run`/`--only`/`--check`; `release.py` ejecuta `--check` como aviso en sus precondiciones.
- **Skill `unit-tests`** (`LES-013`): la pirámide de pruebas y `coverage-gate.py` (pytest/jest/vitest/phpunit/go, `--changed-only` mide solo los ficheros del diff, exit 2 antes que inventar un porcentaje). Deliberadamente una **skill compartida que usan `implementer` y `qa`, no un agente nuevo** — la primera aplicación de la regla «un rol, un dueño».
- **Lente D de rendimiento** en `adversarial-review`, condicional como la de seguridad: `review-lens-select.py` detecta patrones N+1, I/O en bucles, `await` dentro de `for` y rutas de repositorio/consulta/caché; configurable con `revision.lenteRendimiento`.
- **Skill `api-contract`**: `openapi-lint.py` valida la estructura de OpenAPI 3.x sin dependencias externas y `--diff` informa de cambios rompedores entre dos versiones; flujo contract-first cableado en `planner` y en la Lente A.

### Changed — iniciativa `roles-and-jira-flow` (2026-09-03)

- **Un rol, un dueño** (`ADR-011`, matriz en [`docs/agents/ROLES.md`](docs/agents/ROLES.md)): el plugin **retira** piezas por primera vez en lugar de solo añadirlas. `pdfy` se retira (envolvía la skill `to-pdf`, que ya se auto-invoca) y la skill `discovery` se absorbe en `analyst` (ambas prometían «convertir una idea vaga en spec»); las fronteras `qa` ↔ `unit-tests` y `adversarial-review` ↔ `reviewer` quedan escritas. El linter gana un guardarraíl heurístico contra dos piezas que declaren el mismo disparador literal. **9 agentes, 17 skills, 12 comandos.**
- **Ciclo Jira completo, determinista y firmado por agente** (`LES-014`): `jira-flow.py` convierte el ciclo en siete eventos — `arrancar` (→ *En curso*), `implementado` (qué se hizo, evidencia, ficheros, horas medidas), `revision`/`gaps` por intento de revisión, `qa-verde`/`qa-rojo` y `aprobado` (→ *Done*) — devolviendo `ops` ordenadas (etiqueta → transición → comentario → worklog). **Cada comentario lleva el agente que lo escribió** en su primera línea (`> 🤖 [custom-agents · implementer]`) y una etiqueta por agente (`ca-implementer`, `ca-reviewer`, `ca-qa`, `ca-orquestador`) para poder filtrar en Jira por autor. El modelo no redacta comentarios ni compone llamadas: las plantillas son fijas (5 ficheros, 742 bytes; solo se carga la del evento) y la secuencia se describe **una vez**, en la Fase 3 de `/dev-cycle`.
  - **El Done se gana, no se anuncia**: `aprobado` es solo del orquestador y se rechaza (exit 2) sin una sección de revisión sin gaps en el ledger **y** `--qa-verde` (el exit 0 de `qa-gate.py`); `gaps` reabre el issue.
  - **Al implementer se le avisa por su brief**, no por Jira: `task-brief.py` le inyecta los gaps del último intento desde el ledger. Jira es el espejo para el equipo; el ledger sigue siendo la fuente.
  - Idempotente por evento en `jira-state.json` (`--force` para repetir), agrupado por tarea (`--batch` por fase), la imputación de horas sigue delegada en `worklog.py` (tope de jornada y banco intactos), y con Jira desactivado el ciclo entero devuelve `ops: []` en silencio. Coste del ciclo medido y documentado en `docs/observability.md`.

### Added — iniciativa `activation-reliability` (2026-09-03)

- **Evals de comportamiento para cada pieza del plugin (`evals/`).** Una `description` es una promesa de activación; ahora se prueba: 31 ficheros de casos (12 skills · 11 comandos · 8 agentes) con 96 casos — 62 positivos (disparador literal o paráfrasis, artefactos/menciones esperadas) y 34 negativos *vecinos* (mismo vocabulario, otra intención, con la redirección esperada). `evals/check.py` corre en CI de forma estática (esquema, cobertura ≥ 2 positivos + 1 negativo por pieza, ids únicos, disparadores literales presentes de verdad en la description, sin datos corporativos); `evals/run.py` los ejecuta en local en sesiones headless (`claude -p --plugin-dir … --output-format stream-json`, flags verificados contra la referencia oficial de la CLI) sobre una copia de `evals/fixtures/project/`, detecta la activación por las llamadas a las tools `Skill`/`Agent`, clasifica los fallos (`no activó` · `activó sin deber` · `permiso denegado` · `expectativa` · `timeout`) y escribe `evals/reports/<fecha>.json`. Registrado como lección `LES-011`.
- **Índice de piezas inyectado al arrancar la sesión** (`agent-kits/shared/skill-index.py` + `hooks/session-context.sh`, el patrón `using-superpowers`): índice determinista y cacheado de ≤ 45 líneas / ≤ 3.500 caracteres con comandos, skills y agentes generado desde los frontmatters, con la regla «antes de cualquier tarea comprueba si aplica una pieza», reinyectado tras la compactación (`startup|resume|compact`). Desactivable con `.claude/dev.json` `"sesion": {"indice": false}`. Los comandos se invocan por `/` **o por descripción**, como las skills — el índice, `CONVENTIONS` y `quick-implement` dejan de afirmar lo contrario.
- **Tablas de racionalización** (fragmento compartido `agent-kits/shared/rationalization-table.md`, patrón «iron law»): 8 filas de *excusa que el modelo se da → por qué no vale → qué hacer en su lugar*, justo antes del DoD/veredicto de `implementer`, `adversarial-review` y `qa`, sustituyendo la prosa equivalente. `lint_plugin.py` avisa cuando una pieza no tiene caso positivo en los evals o su description supera 1.200 caracteres.

### Added — iniciativa `plan-and-diet` (2026-09-03)

- **Dieta de tokens de las tres skills grandes** (progressive disclosure, `ADR-008`): `jira-sync` 289 → 149 líneas, `confluence-publish` 432 → 196, `cybersecurity` 976 → 167, moviendo el detalle literal a `skills/<skill>/references/*.md` (12 ficheros nuevos) con una tabla «lee X solo cuando llegues al paso Y» en cada SKILL.md. Cero pérdida verificada párrafo a párrafo (`tests/test_skill_size.py --diet-check <skill> <ref>`); todos los anclajes que citan otras piezas (`Paso 0-ter/7/8/9`, «Qué sube y qué no»…) se conservan. Tope duro de 250 líneas (test) y aviso del linter desde 200.
- **Campo `Verificación` obligatorio por tarea**: la plantilla del planner (y el ledger ligero de la vía rápida) declaran `verificacion: obligatoria` y cada `T-XX` lleva `- **Verificación**: \`<comando>\` → <resultado esperado>` (en línea con `·` o como sub-lista; `lectura: …` para prosa). `ledger-lint.py` convierte el campo ausente o vacío en incoherencia dura solo cuando el ledger lo declara (los 20 ledgers existentes validan byte-idénticos); `task-brief.py` lo inyecta en el brief del subagente (también cuando el campo ya registra una ejecución previa: pide re-ejecutarla); `implementer`/`planner`/Lente A exigen la evidencia.
- **CI headless opcional** (`headless.yml`, `workflow_dispatch` + semanal): con `ANTHROPIC_API_KEY` como `env` del job (los secrets no pueden usarse en `if:`), instala Claude Code, ejecuta un subconjunto barato de evals (`run.py --bare --target …`) y una comprobación de hooks reales sobre el fixture cuya evidencia es el fichero-testigo `.claude/.progress-last` que escribe `progress-line.sh` más el plugin listado en `system/init.plugins`; sin el secret todos los pasos se saltan y un paso guardia falla si alguno corrió. Cierra la verificación «hooks en sesión real» que era manual.

### Added — iniciativa `distribution` (2026-09-03)

- **Exportación portable «solo skills»** (`scripts/export-skills.py --format claude|agents-md|cursor|all`): paquete agnóstico de Claude Code con las 10 skills portables, sus `references/` y scripts Python puros, los 13 fragmentos compartidos que citan, un índice `AGENTS.md` (Codex, Copilot…) y una regla `.cursor/rules/*.mdc`, con las búsquedas `find "$PWD/.claude"` reescritas a `${PORTABLE_ROOT:-.}`, README (ES+EN) con la tabla «qué viaja / qué no / por qué» y un sha256, fichero-marcador dedicado antes de cualquier sobrescritura y `--check`. Determinista (`diff -r` vacío entre ejecuciones); el workflow de Release adjunta `custom-agents-skills-portable-<ver>.zip` reproducible (`SOURCE_DATE_EPOCH`).
- **`release.py` hace ahora TODO el release** (lección `LES-012` — las dos trampas del release v1.15.0): mueve `[Unreleased]`/`[Sin publicar]` a `## [X.Y.Z] - fecha` en ambos CHANGELOG y añade el enlace de la release (aborta con notas vacías salvo `--allow-empty-notes`), rechaza una versión ≤ la actual, un árbol sucio o un tag existente, ejecuta `lint_plugin.py` + `evals/check.py` y comprueba las copias `*.MANUAL-COPY` antes de escribir nada, restaura el bit ejecutable de los `.sh` versionados (`git update-index --chmod=+x`, la trampa de Windows), conserva CRLF y ofrece `--dry-run`/`--check`. El comportamiento por defecto (bump + commit + tag) no cambia.
- Pulido de distribución: `displayName` y 18 keywords en `plugin.json`, `marketplace.json` sincronizado (`tests/test_manifests.py` comprueba que skills/comandos listados == reales, en ambos sentidos); README ES/EN con quickstart de 5 pasos copiables, «¿Qué verás?» y una sección honesta «Comparado con superpowers»; `CONTRIBUTING.md`; issue forms de GitHub + plantilla de PR (`github-templates.MANUAL-COPY/` espejado en `.github/`, vigilado por `tests/test_ci_manual_copy.py`). Los 7 `.sh` legacy de `agent-kits/nemesis` y `agent-kits/qa` recuperan el bit ejecutable.

### Fixed — iniciativa `windows-console` (2026-09-03)

- **Todo script sobrevive a una consola que no es UTF-8** (`GOT-005`): en Windows con locale `cp1252`, `python scripts/release.py` moría con `UnicodeEncodeError: 'charmap' codec can't encode characters` — reportado con traceback real. Causa raíz: el crash ocurre en el **hijo canalizado**, donde Python cae al codepage ANSI del locale, no en la consola de PowerShell. Los 28 scripts versionados que imprimen símbolos o leen `stdin` reconfiguran ahora `sys.stdin`/`stdout`/`stderr` a UTF-8 con `errors="replace"` al arrancar, y el lado **padre** también queda arreglado: 56 llamadas a `subprocess` capturan con `encoding` explícito, y los ocho `python3 -c` en línea de `hooks/` y `statusline/` llevan `PYTHONIOENCODING=utf-8:replace`. Sin modo ASCII: medido, `reconfigure` gana a `PYTHONIOENCODING`, así que la salida sale en UTF-8 y `errors="replace"` no llega a dispararse.
- **El guardarraíl de alcance deja de abrirse solo**: `guardrail-check.py` leía el payload del hook con el codec del locale y convertía el `UnicodeDecodeError` en un *allow* silencioso — bajo `cp1252`, un solo emoji en el contenido escrito desactivaba los guardarraíles de rama y de alcance del `implementer`. Ahora decodifica como UTF-8 y deniega como debe.
- **Un crash nunca se presenta como veredicto**: `release.py` decía `changelog-sync --check: PENDIENTE` cuando el check había reventado (el exit 1 es el mismo). Las tres precondiciones distinguen ahora `OK` · `FALLA (exit N)` · `ERROR al ejecutar` (traceback en stderr, o exit ∉ {0,1}), imprimen las tres últimas líneas de stderr y **bloquean** el release — mientras que una deuda de notas legítima sigue siendo un aviso que no bloquea.
- **La regla se vigila, no solo se escribe**: `lint_plugin.py` avisa de forma estructural (`ast`, así que un snippet metido dentro de `main()` o citado en un docstring ya no cuela) y `tests/test_console_encoding.py` ejecuta cada script bajo `PYTHONIOENCODING=cp1252` y `ascii`, descubriendo la lista dinámicamente para que un script nuevo que imprima símbolos falle hasta que lleve el snippet. Las tres pasadas de revisión adversarial quedan en el ledger de la iniciativa, incluidos los dos intentos en que se encontró que el propio guardarraíl tenía agujeros.

## [1.15.0] - 2026-09-02

### Added — iniciativa `live-visibility` (2026-09-02)

- **Progreso en vivo mientras corren las tareas.** Nuevo script determinista `agent-kits/shared/progress-report.py` (`line` / `active` / `session`, `--json`) sobre un `parse_ledger()` que ahora expone `ledger-lint.py` (salida de la CLI idéntica byte a byte en todos los ledgers existentes). Tres hooks informativos nuevos en `hooks/hooks.json`: `progress-line.sh` (PostToolUse al editar cualquier `docs/roadmap/*/tasks.md` → `systemMessage` de una línea «📋 <slug> · T-04/12 (33%) · fase 2/4 · en curso: T-05 …», con debounce), `subagent-progress.sh` (SubagentStop → iniciativas activas) y `session-context.sh` (SessionStart `startup|resume|compact` → `additionalContext` con iniciativas activas, tareas abiertas y marcadores huérfanos de usage-meter, para que una sesión retomada o compactada arranque donde dice el ledger). Sin salida cuando no hay nada activo.
- **Statusline opt-in** `statusline/roadmap-statusline.sh` (modelo · coste de sesión · % de contexto · progreso del roadmap), activable desde `/setup` paso 5-bis (default No; nunca pisa una `statusLine` existente). `lint_plugin.py` gana `lint_hooks()` (JSON válido, commands existentes; el bit ejecutable es aviso). Doc ES+EN (`CONVENTIONS`, `FLOWS` §6b, `observability`, READMEs).

### Added — iniciativa `deterministic-guardrails` (2026-09-02)

- **Los guardrails duros del implementer pasan de prosa a un hook PreToolUse con tests.** `agent-kits/shared/guardrail-check.py` (+ wrapper `hooks/implementer-guardrail.sh`) deniega, con una razón de una frase: escrituras bajo `docs/roadmap/**` que no sean `tasks.md` (incl. `testing/**`), bajo `docs/security-scan/**`, escrituras de código estando en `main`/`master`, `git push --force|-f|--force-with-lease|+refspec`, `git branch -D`, salir de la rama de trabajo con `checkout/switch main`, `rm -rf` sobre `/`, `~`, `.git` o `.` — también dentro de `sh -c "…"`/`bash -c`/`eval`, sin falsos positivos en mensajes de commit, `grep` o `echo`. Registrado **solo** en el frontmatter `hooks:` del agente (nunca en `hooks/hooks.json` global: planner/evaluator/analyst escriben en `docs/roadmap/` legítimamente) — registrado como `ADR-007`. Configurable en `.claude/dev.json` → `"guardrails": false | {"alcance","git","ramaPrincipal"}`; sin python3 nunca bloquea (avisa una vez).
- **`scope-check.py`** compara el diff de la rama (comiteado + sin comitear + sin seguimiento) con los campos `Archivos` del ledger (globs, `(nuevo)`, carpetas; `**/` = cero o más directorios) y hace de puerta de la revisión adversarial: exit 1 devuelve los ficheros fuera de alcance al implementer como gap Important sin gastar revisores. Sustituye el check manual «git diff --stat solo dentro del alcance» del DoD del implementer y de `quick-implement`.
- `lint_plugin.py` valida los campos nativos del frontmatter de agente `skills:` (existe, ⊆ `dependencies.skills`, avisa por encima de 16 KB precargados) y `hooks:` (commands existentes). Convenciones ES+EN: dos clases de hooks — informativos (globales, siempre exit 0) y de guardia (PreToolUse deny, solo con alcance de agente, script+tests, desactivables). `ledger-lint.py` reconoce las filas «Fase única» del resumen (adiós al aviso legacy falso en los ledgers de vía rápida).

### Added — skill `adversarial-review` (2026-09-02)

- **La revisión adversarial de dos lentes pasa a skill reutilizable** (`skills/adversarial-review/`) — fuente única del método que ahora invocan `/dev-cycle` Fase 3 y `quick-implement`, y utilizable a demanda sobre una rama o rango sin ledger («revisa este diff»). Lente A (conformidad con spec/plan/constitución, ✓/✗ por criterio) y Lente B (solo defectos de corrección) conservan sus prompts literales; una **Lente C condicional (seguridad)** corre solo cuando `scripts/review-lens-select.py` detecta rutas sensibles (auth/session/token/secret/crypt/permisos/upload/payment/.env/Dockerfile/workflows, ancladas a token, prosa y `docs/**` excluidos) o líneas añadidas (`eval(`, `os.system`, `innerHTML`, `pickle.loads`, `yaml.load(`, SQL concatenado, claves/tokens…) — configurable en `.claude/dev.json` `"revision": {"lenteSeguridad": "auto|siempre|nunca"}`. Fusión + graduación Critical/Important/Minor, bucle de 3 intentos con traspaso de estado, rebate con evidencia, tabla «Revisión de dos lentes — intento N» en el ledger, promoción de `docs/knowledge/` y comentario en Jira viven en la skill; `commands/dev-cycle.md` pierde 25 líneas y conserva solo lo del orquestador (contador de intentos, worklog `[revisión]` por intento). La lección `LES-010` recoge el porqué (tasa de captura real en 5 iniciativas). La CI (`ci.yml.MANUAL-COPY`) pasa a ejecutar pytest por carpetas, así que las suites nuevas quedan cubiertas.

### Fixed — `debt-cleanup` (2026-09-02)

- Saldadas todas las deudas que habían aceptado las tres iniciativas anteriores: el debounce de `progress-line.sh` es atómico (`flock` + rename; fallback honesto sin `flock`), los títulos de tarea con negrita interior salen limpios, `hooks/hooks.json` pasa a `100644` y el linter avisa de JSON ejecutables; el guardrail del implementer es case-insensitive (Windows) y permite el índice `docs/roadmap/README.md` (`CALIBRATION`/`DRIFT`/`BACKLOG` siguen denegados por diseño — son de comandos); los stems de la Lente C llevan límite (`tokenizer.py`/`helmet.py`/`author.md` ya no disparan) y `.claude/dev.json` `revision.excluir` admite globs que se excluyen de la heurística por ruta (el contenido sigue contando); `/setup` paso 5-ter pregunta `revision.lenteSeguridad` (auto/siempre/nunca); `lint_plugin.py` avisa cuando `ci.yml.MANUAL-COPY` difiere de `.github/workflows/ci.yml` (+ `tests/test_ci_manual_copy.py`) y deja de marcar como genéricos los nombres compuestos de skills. Nueva **suite de shell para hooks** `tests/test_hooks_shell.py` (20 casos: los 3 hooks de progreso, el wrapper de guardia incl. degradación sin python3, los 2 hooks previos y la statusline). `docs/observability.md` (+EN) gana una comprobación manual en 3 pasos de los hooks en una sesión real de Claude Code.

### Changed

- **`jira-granularity` cerrada**: la puerta manual de dry-run (T-08) se ejecutó contra un issue desechable del proyecto de pruebas y verificó las cuatro capacidades del conector (checklist markdown en la descripción vía `editJiraIssue`, varios worklogs por issue, comentario de revisión con la plantilla fija, worklog `[revisión]`). Dos hallazgos, registrados como `GOT-004` y aplicados a `jira-sync`: la transición de cierre se resuelve por `statusCategory.key == "done"` (nunca por nombre ni id fijo — la transición «Done» aterrizó en un estado localizado), y los issues se crean con **`assignee` explícito** (`me` | `none`, se pregunta una vez y se persiste en `.claude/jira.json`) para que el asignado por defecto del proyecto nunca notifique a un compañero. `docs/atlassian-connector-notes.md` ampliado (markdown en descripción/comentarios/worklogs, escape `\|` en celdas).

## [1.14.1] - 2026-08-20

### Changed

- **Placeholders neutros en todos los ejemplos, para que el repo público no arrastre valores de ningún entorno concreto.** El email de autor de los metadatos del plugin pasa a la identidad noreply de GitHub del mantenedor, y todo ejemplo que nombraba un site de Atlassian, una clave de proyecto Jira, un espacio de Confluence o un proyecto propio se sustituye por marcadores neutros (`PROJ` / `PROJ-59`, `DOCS`, `miapp`, `<usuario que autoriza>`, rutas de código genéricas). Afecta a `skills/jira-sync/SKILL.md` y su plantilla de selector, las plantillas de assets de `skills/confluence-publish` y `confluence.example.json`, `agents/nemesis.md` y su esquema de informe, `agents/documenter.md` con `agent-kits/documenter/taxonomy.md`, y el histórico del roadmap. **Sin cambio de comportamiento**: prompts, scripts y tests quedan intactos en sustancia; solo cambian los valores de ejemplo.

### Docs

- Cerrado el hueco documental de las dos iniciativas de esta versión (política curada de Confluence, memoria técnica `docs/knowledge/`): tabla "Qué te llevas" de `README.md`/`README.es.md` raíz, `CLAUDE.md`, ambos índices de documentación (`docs/README.md`, `docs/en/README.md`), el inventario de fragmentos de `agent-kits/shared/README.md`, y una nota breve de "memoria técnica" en la página de cada agente implicado (`docs/agents/evaluator.md`, `planner.md`, `implementer.md`, `qa.md`, `documenter.md`).

## [1.14.0] - 2026-08-20

### Añadido — iniciativa `knowledge-split` (2026-08-20)

- **Un fichero por entrada para `docs/knowledge/gotchas` y `LESSONS`, igualando el patrón de `adr/`.** Crecimiento previsible, lectura selectiva y colisiones de escritura en paralelo motivan el split: `docs/knowledge/gotchas/<slug>.md` y `docs/knowledge/lessons/<agente>-<slug>.md` sustituyen a los dos ficheros agregados, migrados sin retocar texto ni traza de validación — registrado como `ADR-006`.
  - **`README.md` pasa a ser el índice de entrada**: cada fila enlaza directo a su fichero en vez de a `gotchas.md`/`LESSONS.md#agente`.
  - **`agent-kits/shared/knowledge-check.md` pasa a lectura SELECTIVA**: leer el índice y abrir solo el fichero de la entrada concreta que toque el área de la tarea — nunca la carpeta entera.
  - **La colisión de FICHERO desaparece para gotchas/lecciones** (como ya le pasaba a `adr/`): solo queda el riesgo de colisión de `id:` del ADR (D4, sigue diferido).
  - **`gotchas.md`/`LESSONS.md` quedan como stub de redirección de ≤5 líneas** (la escritura remota no puede borrar ficheros del disco del usuario); un proyecto recién instalado nunca ve un stub — las carpetas nacen directas.
  - Actualizados todos los escritores (`/retro`, `debug-root-cause`, `qa`) y lectores (`evaluator`, `planner`, `implementer`, `qa`, `documenter`) que citaban las rutas antiguas, además de la regla 10 de `docs/CONVENTIONS.md`, `docs/FLOWS.md` y `docs/INSTALL.md` (+ espejos EN), y un fixture nuevo de test de alcance de Confluence bajo `docs/knowledge/gotchas/`.

### Añadido — extensión `knowledge-ids` (2026-08-20)

- **IDs con nomenclatura ADR para gotchas y lecciones, conservando el agente en el slug.** Extiende el split de un fichero por entrada de `knowledge-split` con numeración secuencial igual al patrón `ADR-NNN`: `docs/knowledge/gotchas/GOT-NNN-<slug>.md` y `docs/knowledge/lessons/LES-NNN-<agente>-<slug>.md`, con `id: GOT-NNN`/`id: LES-NNN` en el frontmatter — los 12 ficheros existentes se movieron con `git mv` (renombrado real, contenido intacto) y se numeraron por orden cronológico (backfill primero, luego por orden del índice). `README.md` muestra el ID en cada fila; los globs de lectura selectiva de `knowledge-check.md` y todo escritor/lector que citaba un patrón de ruta se actualizaron. La nota de colisión de `id:` de `knowledge-write.md` pasa a aplicar a las tres familias (ADR/GOT/LES), misma mitigación (renumerar + declararlo en la retro) — registrado como enmienda a `ADR-006`.

### Añadido — iniciativa `knowledge-capture` (2026-08-20)

- **Memoria técnica transversal para los agentes del plugin, `docs/knowledge/`.** Generaliza el patrón de bookends de `agents/nemesis.md` (`docs/security-scan/STATE.md`+`MEMORY.md`) en una memoria de proyecto siempre activa (sin opt-in) de decisiones de diseño (ADR), trampas comprobadas (gotchas) y lecciones de proceso — "lo que ya no hay que volver a descubrir".
  - **Dónde vive:** `docs/knowledge/adr/ADR-NNN-<slug>.md` (plantilla `agent-kits/shared/templates/adr.md`), `docs/knowledge/gotchas.md` y `docs/knowledge/LESSONS.md` (agrupado por agente), con un índice manual `README.md` (el índice generado + el linter quedan diferidos hasta que haya evidencia de que hacen falta — más de 15 entradas o una colisión de ID de ADR).
  - **Umbral anti-burocracia:** un ADR solo si la decisión cierra una alternativa real Y (afecta a 2+ piezas o se tomó en una puerta de decisión); un gotcha solo si costó al menos un ciclo de depuración o casi rompió una garantía del producto. Objetivo: 0-2 entradas por iniciativa.
  - **Quién escribe:** `planner`/`implementer` escriben un ADR cuando una decisión de diseño cruza el umbral; `debug-root-cause` escribe un gotcha al cerrar su Fase 4 (causa raíz confirmada); `qa` escribe un gotcha cuando un flaky justificado resulta ser un patrón (2+ ciclos), no un accidente; `/retro` produce ahora una **segunda salida** de aprendizajes técnicos cualitativos, además de su fila numérica en `CALIBRATION.md`.
  - **Bucle de lectura (`agent-kits/shared/knowledge-check.md`):** `evaluator`, `planner`, `implementer`, `qa` y `documenter` leen primero el índice corto y abren solo las entradas de su área (progressive disclosure, protegiendo la inversión de `2026-08-10-token-diet`) — `evaluator` → `LESSONS.md`; `planner` → `adr/`+`LESSONS.md`; `implementer` → `adr/`+`gotchas.md`; `qa` → `gotchas.md`; `documenter` → todo.
  - **Prueba del mecanismo:** las "tres lecciones de la primera calibración real" que vivían hardcodeadas en `agents/evaluator.md` se migraron literalmente a `docs/knowledge/LESSONS.md#evaluator` — el prompt ahora las lee del fichero. Verificado con una evaluación de humo desechable: las tres lecciones se siguen citando y aplicando, leídas del fichero, no del prompt.
  - **Backfill semilla:** los aprendizajes técnicos de los 5 `retro.md` existentes, y las 5 decisiones de diseño de `confluence-policy` como los primeros 5 ADR.
  - Retira la sección "Notas de implementación" de la plantilla `tasks.md` del planner (el registro cualitativo vive ahora en `docs/knowledge/`, no en un cajón de sastre). `docs/knowledge/**` queda explícitamente documentado como publicable por defecto en el alcance de `confluence-publish` (con su propio fixture/test). Nueva regla 10 en `docs/CONVENTIONS.md` (+ espejo EN) y extensión de la matriz disparador→artefacto de `docs/FLOWS.md` (+ espejo EN).

### Añadido — iniciativa `confluence-policy` (2026-08-20)

- **Política explícita de publicación en Confluence, cerrando 5 huecos del circuito publish/pull antes del primer `enabled: true` real.** El espejo tenía un `include: ["**/*.md"]` sin política (solo dos exclusiones): habría publicado el árbol EN duplicado, la doc interna del propio plugin (`docs/examples/`, `docs/agents/`) y las 11 iniciativas completas del roadmap. Ahora el `exclude` por defecto es **curado** (opt-out, decisión D1): fuera `docs/en/**`, `docs/examples/**`, `docs/agents/**`, `docs/**/atlassian-connector-notes.md` y, por iniciativa, el plan y el ledger (`improvement-plan.md`, `tasks.md`, `test-plan.md`) — Confluence guarda la **decisión** (`spec.md`), el **presupuesto** (`evaluation.md`) y el **resultado** (`retro.md`), no el tablero de ejecución.
  - **Disparadores que faltaban, cerrados** (D3): `implementer` ahora sincroniza Confluence **al cerrar cada fase** (ni por tarea ni solo al final) — con una nota explícita de que `tasks.md` en sí queda fuera del espejo por política aunque el disparo ocurra. `/retro`, `/spec-drift` y `/roadmap-brief` aplican ahora el paso opt-in compartido en su cierre, igual que el resto de la cadena.
  - **Evidencias binarias de qa** (D4): `**/testing/**` queda excluido por defecto — el informe de qa embebe capturas que el conector Atlassian no puede adjuntar, y antes se publicaba con las imágenes rotas. El informe queda solo-local; `agents/qa.md` ya no declara `confluence-publish` como dependencia.
  - **Nuevo `confluence-scope.py`** (`skills/confluence-publish/scripts/`, +23 tests): fuente de verdad del alcance, con `--check` (falla con un mensaje que nombra la invariante si falta `docs/security-scan/**` en `exclude`), `--status` (clasifica cada doc en en-alcance/excluido y, dentro de en-alcance, en sincronizado/desactualizado/pendiente contra el manifiesto) y `--stage` (regenera `docs/confluence/` desde cero, byte a byte, de forma idempotente, rehusando tocar un `--out` no vacío salvo que sea un staging propio reconocible, con un fichero de aviso reservado `_STAGING-LEEME.md` — nunca `README.md`, para no poder pisar uno real — que avisa de que es derivada y no se edita a mano). Un traductor de glob a regex propio con soporte de `**` reproduce la semántica de `glob.glob(..., recursive=True)` (`**/x` también matchea cero directorios), en vez de un `fnmatch` ingenuo. Endurecido tras una revisión adversarial (3 huecos críticos, 3 importantes y 2 menores, todos con test de regresión).
  - **Mapeo inverso staged → canónico** expuesto como función pura (`staged_to_canonical`) más un subcomando `--map`, que consume `confluence-pull` para escribir siempre en el fichero **canónico** de `docs/`, nunca en la carpeta generada `docs/confluence/`.
  - `hooks/mark-docs-pending.sh` ignora `docs/confluence/**` para que regenerar el staging no se marque a sí mismo como "pendiente" en bucle.
  - Documentación: sección normativa "qué sube y qué no" en las dos skills de Confluence, matriz disparador→artefacto→¿se publica? cubriendo los 10 disparadores conocidos en `docs/FLOWS.md` (+ espejo EN), y el párrafo de sincronización bidireccional de ambos README reescrito para reflejar la política curada y la carpeta de staging generada.

## [1.13.0] - 2026-08-18

### Añadido

- **Bucle de estimación cerrado con cifras verificadas.** Tras el primer `/retro`, sus hallazgos quedan arreglados en el origen y no solo anotados:
  - **Horas-IA re-derivadas con el ratio calibrado** en los 9 bloques `generacion:` medidos y en todas las filas de resumen de los ledgers (~40 % más bajas — se habían derivado con el default sin calibrar de 300.000). Los tokens no se tocan: son la medición, las horas son el derivado, y el `ratio_usado` de cada bloque dice ahora con qué ratio se calculó, así que la cuenta sigue siendo auditable. Retros y `CALIBRATION.md` reexpresados en consecuencia.
  - **Coste real en €, por fin.** `rates-verify` leyó la página oficial de precios y escribió las tarifas estándar de Claude Opus 4.8 en `.claude/rates.json` ($5/M entrada · $25/M salida · $6,25/M escritura de caché · $0,50/M lecturas): el coste de proceso de las 5 iniciativas medidas es **12,35 €**, en lugar de nueve `eur: null`. Los mismos precios verificados quedan en `rates.example.json` para que un proyecto nuevo arranque con cifras reales. `tipoCambioUsdEur` sigue marcado como **supuesto**, no como dato verificado.
  - **El `evaluator` incorpora las tres lecciones** de la calibración: separar horas humanas equivalentes (valor) de horas-IA (plazo) en vez de mezclarlas; presupuestar el **coste de proceso** como línea propia; y dar su propia línea a la revisión adversarial, dimensionándola por tipo (prosa = minutos · prosa + tests = ×2 · código de producto = horas).
  - **Causa raíz del doble conteo arreglada donde nace:** P0 del `planner` y la plantilla de `tasks.md` explican ahora que la ventana del plan se escribe **idéntica** en los dos ficheros y por qué (el dashboard la deduplica), para que nadie lo "arregle" haciéndolos diferir.
  - `.gitignore`: el estado local (`usage-state.json`, `jira-state.json`, `confluence-state.json`) queda excluido — es estado de máquina, no del proyecto; `rates.json` sí se versiona a propósito. Como `.claude/` es ruta protegida para las herramientas remotas, el fichero se entrega como **`rates.json.MANUAL-COPY`** en la raíz (JSON válido; cópialo a `.claude/rates.json`) — mismo patrón que `ci.yml.MANUAL-COPY`.
  - Los títulos que salen en dashboards publicables (H1 de `spec.md` y `descripcion:`) ya no nombran productos de terceros.
- **Primer `/retro` del proyecto — el bucle de estimación queda cerrado con datos reales.** Nuevo `docs/roadmap/CALIBRATION.md` con una fila por iniciativa medida y un **ratio calibrado de 479.326 tokens/hora** (mediana de 5 muestras), que `usage-meter.py` ya toma en lugar del default sin calibrar de 300.000 — las horas-IA reportadas (y por tanto las que se imputan a Jira) bajan ~40 % y se ajustan al reloj. El fichero documenta la **definición exacta y no circular** del ratio: tokens facturables medidos ÷ tiempo de reloj de las ventanas de medición, nunca las horas que deriva el propio meter, más sus límites conocidos. `retro.md` escrito para las 5 iniciativas con datos medidos (`sdd-hardening`, `workflow-polish`, `plugin-dev`, `subagent-personas`, `quick-implement`), cada uno con estimado vs real, causa y ajuste sugerido, y 4 aprendizajes acumulados.

### Corregido

- `roadmap-dashboard`: una ventana de medición declarada por **dos artefactos** (el `planner` mide `improvement-plan.md` y `tasks.md` juntos y escribe el mismo bloque en ambos, por diseño) se contaba **dos veces** en el «coste de proceso» — `sdd-hardening` mostraba 85.077 tokens en vez de sus 58.914 reales (+44 %), y el total de cartera se inflaba lo mismo. Ahora una medición real idéntica se deduplica (misma ventana, mismos tokens, mismas horas) y la celda lo indica con `ventana compartida`. Dos tests de regresión: la ventana compartida cuenta una vez, y los bloques `estimado` que comparten fechas de referencia pero llevan estimaciones **distintas** por artefacto siguen sumándose (defecto de la primera versión de este mismo fix, que perdía 0,8 h de `coste-generacion`).
- `docs/roadmap/*/spec.md`: el campo `descripcion:` ya no nombra productos de terceros — es el que aparece como título de la iniciativa en dashboards y métricas publicables en Confluence. Los cuerpos conservan su redacción histórica.

## [1.12.0] - 2026-08-13

### Añadido

- **Skill `quick-implement`** — atajo en **lenguaje natural** a la vía rápida de `/dev-cycle`, para cuando el usuario no escribe la barra: los commands solo se disparan con `/`, las skills se auto-invocan por su descripción. Es una puerta de entrada delgada, no un segundo método: resuelve `commands/dev-cycle.md` con `find` y sigue su vía rápida (fuente única: si el método cambia allí, cambia aquí), y para con aviso si no lo encuentra. Nace con el riesgo de secuestro mitigado por diseño: **disparadores negativos** en la descripción (no usarla con incógnitas, multi-fichero, cuando se quiere presupuesto, si el usuario ya escribió `/dev-cycle`, o para un cambio de una línea) más un **filtro de idoneidad obligatorio** como paso 1. Se conservan el ledger, la revisión de dos lentes y `qa-gate`.
- Revisión de dos lentes superada con 10 hallazgos corregidos: un puntero de fases erróneo en la skill (decía «Fase 4 (qa)», pero `qa` va DENTRO de la Fase 3 y la Fase 4 es `documenter` — seguirlo al pie de la letra se habría saltado el `qa-gate` y habría disparado la documentación que la vía rápida deja opt-in), el `find` sin cubrir el caso «trabajar sobre el propio repo del plugin» (ganaba la copia instalada), el protocolo de medición contradiciendo la regla de no-solape, la lista de skills sin actualizar en `plugin.json`/`marketplace.json` ni en la lista en prosa de los README mientras el badge ya decía 11, la falta de actualización de `docs/FLOWS.md` (en los dos idiomas), y duplicación de método aún presente en el paso 2.

### Corregido

- `roadmap-dashboard`: una vía rápida que nace de una **spec de backlog** (y por tanto sí tiene `spec.md`) ahora se detecta por el marcador que declara el propio ledger (`| **Plan** | n/a — vía rápida`) en vez de por la ausencia de spec — antes se clasificaba como «solo spec» y emitía un aviso espurio de «spec `implementada` pero sin improvement-plan.md», que con `--strict` saldría rojo en CI. Corrige también `subagent-personas`, que tenía la misma forma. Test de regresión nuevo.

## [1.11.2] - 2026-08-13

### Corregido

- **Los diagramas Mermaid no renderizaban en GitHub** («Unable to render rich display · Cannot read properties of undefined (reading 'render')»): las etiquetas usaban `\n` como salto de línea, que el renderizador de GitHub no acepta. Los **26 diagramas** del repo (los dos README, `docs/FLOWS.md` ×9, `docs/en/FLOWS.md` ×9, los índices de doc y las docs de los agentes implementer/qa) pasan al `<br/>` portable, verificado renderizándolos todos con mermaid-cli.
- Nueva guarda `tests/test_mermaid_blocks.py`: falla si algún bloque `mermaid` usa `\n` como salto, tiene la fence sin cerrar o no declara tipo de diagrama en su primera línea. Estática y sin dependencias, así que corre en CI.

## [1.11.1] - 2026-08-13

### Añadido — documentación bilingüe EN/ES (2026-08-13)

- **Inglés como idioma principal del repo**: `README.md` reescrito en inglés (mismo escaparate: badges, mermaid de portada, comparativa, quick start) + `README.es.md` con el original en español, con selector de idioma en ambos. Docs clave con espejo inglés en **`docs/en/`**: README (índice), INSTALL, CONVENTIONS (misma numeración §1-§9 — las citas «regla N» siguen valiendo), FLOWS (los 9 diagramas Mermaid con etiquetas traducidas) y observability; selector de idioma también en los originales. Los docs por agente y el roadmap siguen solo en español (anotado en el índice EN). Los tokens que parsean los scripts (estados `borrador/aprobada/…`, `generacion:`, `- **Tipo**:`) se conservan en español también en la doc EN, con glosa la primera vez. Regla de sincronización bilingüe añadida a `CLAUDE.md`.
- README: badge vivo de CI (GitHub Actions) + badge de versión (último tag) y sección «Calidad y CI» con lo que valida cada push.
- README (EN y ES): **panel de badges en tres bloques** — estado (CI · versión · licencia · Python 3.11+), comunidad (estrellas · forks · issues abiertas · último commit · commits/mes) y naturaleza del proyecto (plugin de Claude Code · Spec-Driven · 8 agentes · 11 comandos). Descartado el badge de descargas: GitHub solo cuenta descargas de **assets** de release, no instalaciones por marketplace ni clones, así que no refleja el uso real del plugin.
- Nuevo workflow `release.yml` (copia manual, como ci.yml): al empujar un tag `v*` empaqueta el plugin como zip, crea la GitHub Release y adjunta el zip, con las notas de la versión extraídas automáticamente del CHANGELOG.
- README (EN y ES): **badge de skills** (10) junto a agentes y comandos. Nueva guarda `tests/test_readme_badges.py`: compara cada badge-contador estático con lo que hay de verdad en `agents/`, `skills/` y `commands/`, en los dos idiomas, para que los números no se queden obsoletos en silencio. `ci.yml` pasa a ejecutar las suites del repo en **bucle** (`for t in tests/test_*.py`) en vez de una lista fija, así cualquier suite nueva entra sola en la CI.

### Cambiado — documentación centrada en el propio plugin (2026-08-13)

- **Fuera la comparativa «vs otros plugins»** del README (EN y ES): la sección pasa a ser **«Qué te llevas» / «What you get»**, una tabla de 12 capacidades en positivo con **cómo se garantiza cada una** (script, puerta o agente concreto). La documentación ya no se define por contraste con productos de terceros.
- **Referencias a motores externos, en genérico** en toda la documentación y en los prompts de agentes/skills/kits: «orquestador SDD externo», «motor externo». La interoperabilidad del Modo A de `/dev-cycle` **se mantiene intacta** (el flag sigue funcionando); solo cambia cómo se documenta.

- **CHANGELOG bilingüe**: `CHANGELOG.md` pasa a ser el inglés (y la fuente de las notas de release en GitHub), con `CHANGELOG.es.md` como espejo en español — mismos encabezados de versión, mismo orden, mismos enlaces del pie. `release.py` avisa si a cualquiera de los dos le falta la entrada de la versión que se publica.

### Corregido

- `ci.yml.MANUAL-COPY`: la cabecera de aviso era Markdown (rompía el workflow al copiarla tal cual — YAML inválido en L1); ahora son comentarios `#` y el fichero se copia entero sin editar.

## [1.11.0] - 2026-08-12

### Añadido — iniciativa `sdd-hardening` (2026-08-12)

- **Autosuficiencia total (sin depender de motores externos)**: la **cadena nativa es SIEMPRE el motor por defecto** de `/dev-cycle` (un motor SDD externo solo bajo petición explícita). Nueva config **`.claude/dev.json`** (opt-in, defaults off, la crea `/setup`): `tdd` (RED-GREEN-REFACTOR con **evidencia del rojo** en el ledger), `worktree` (iniciativa en worktree de git aislado, con degradación) y `subagentes` (**cada tarea la implementa un subagente de contexto FRESCO**, con las 4 mecánicas del ciclo de subagentes: brief determinista por el nuevo **`task-brief.py`** (+6 tests), brief-only, estados ricos `DONE/DONE_WITH_CONCERNS/NEEDS_CONTEXT/BLOCKED` y revisor persistente con severidades `Critical/Important/Minor`).
- **Constitución del proyecto consumidor** (`docs/CONSTITUTION.md`, opt-in vía `/setup` con plantilla en el kit shared): principios permanentes que los 6 agentes que escriben leen y citan (`constitution-check.md`), y que la **lente A hace cumplir** (violación de principio explícito = gap con cita de línea). E2E verificado.
- **`/spec-drift`** (nuevo command, solo lectura): deriva spec↔código de las specs `implementada` — subagentes frescos verifican cada criterio contra el código de hoy (`vigente ✓ / derivado ✗ / no verificable` con evidencia) → `docs/roadmap/DRIFT.md` + oferta de `/pm-cycle` para lo derivado. E2E verificado.
- **Criterios Given/When/Then opcionales** (`- [ ] [GWT] CA-XX — Dado…, Cuando…, Entonces…`): plantilla de spec, analyst/discovery los ofrecen para comportamiento observable, qa los traduce 1:1 a E2E, y **`coverage-check.py` los exige** en el test-plan (nuevos tests, incl. GWT sin test-plan = rojo).
- **Skill `debug-root-cause`**: depuración sistemática en 4 fases con evidencia obligatoria (reproducción mínima → aislamiento → hipótesis probada → fix + regresión); `/dev-cycle` la dispara al 3.er rojo de qa ANTES de rendirse — la pregunta al usuario llega con diagnóstico.
- **`docs/observability.md`**: posicionamiento coste (usage-meter) vs actividad en vivo (monitores tipo Agent-Monitor) y coexistencia de hooks verificada.
- Backlog: spec borrador `subagent-personas` (perfiles de dominio para el subagente fresco).
- Revisión adversarial de dos lentes superada en 2 intentos: 21 hallazgos del intento 1 corregidos y verificados 21/21 (incl. parser de briefs tolerante a bloques de código, regex GWT robusto, medición por tarea asignada en el flujo clásico, revisor persistente por traspaso y fix propuesto —no aplicado— en el gancho del 3.er rojo). Suites: 45 tests pytest + 6 suites de repo en verde.

### Añadido — vía rápida `workflow-polish` (2026-08-12)

- **Las 3 disciplinas de flujo que faltaban** (con esto, el repertorio de método queda completo y nativo): (1) **disciplina al RECIBIR la revisión** — el implementador verifica cada gap antes de corregirlo y **rebate con evidencia** los señalamientos erróneos (`descartado (rebatido)` con arbitraje del orquestador; rebatir no consume intento); (2) **despacho PARALELO de tareas independientes** (`subagentes: true`): lotes de máx. 3 en worktrees temporales por tarea, reintegración validada en `feature/<slug>` antes de la revisión, y **medición honesta por lote** (`(medido, lote)`, reparto proporcional); (3) **ritual de CIERRE de rama** en 6 pasos (verificación final, commits por tarea, resumen de PR derivado del ledger, integración preguntando si no está claro, limpieza de worktrees y marcadores, estados finales). Primera vía rápida **medida** del plugin (3m de IA, 16k tokens facturables).

### Añadido — vía rápida `plugin-dev` (2026-08-12)

- **Skill `plugin-dev`** (meta-skill de desarrollo del propio plugin, para TODAS sus piezas): proceso canónico para crear/modificar agentes, skills, comandos, kits y hooks — árbol de decisión de tipo de pieza, reglas de nombre y colisiones, frontmatter obligatorio (model tiering, tools mínimos, `dependencies`), determinismo (scripts con tests + exit codes) y degradación sin bloquear, validación TDD-ish en orden estricto (test primero → `lint_plugin.py` → suites con la misma invocación que la CI → auto-revisión adversarial), obligaciones de documentación por tipo de pieza y catálogo de **anti-patrones vistos en revisiones reales** del repo. Incluye plantillas rellenables de agente, skill y comando (`templates/`) — la de agente verificada empíricamente contra el parser del linter; la de comando con frontmatter `description`/`argument-hint` y `$ARGUMENTS`, como los comandos reales.
- Revisión de dos lentes superada: 7 hallazgos corregidos y re-verificados, 2 de ellos críticos (la invocación de pytest citada no recogía las suites-script de `tests/`; los comentarios inline del template de agente hacían que el linter rechazara cualquier agente creado desde la plantilla). Vía rápida **medida**: 10m de IA, ~49k tokens facturables.

### Añadido — vía rápida `subagent-personas` (2026-08-12)

- **Personas de dominio para el subagente fresco** (cierra la spec de backlog anotada en sdd-hardening): catálogo CORTO de 6 perfiles en `agent-kits/shared/personas/` (`frontend` · `backend` · `db` · `devops` · `test` · `docs` — prioridades, trampas típicas, calidad y evidencia exigibles de cada dominio, ~10 líneas por persona para que el catálogo se mantenga), campo **opcional** `- **Tipo**:` por tarea en la plantilla del planner (se asigna solo con dominio claro; sin tipo → subagente genérico, como hasta ahora) y **inyección determinista en el brief** por `task-brief.py` (sección "Persona de dominio" antes de la tarea). Degradación sin bloquear: etiqueta sin persona en el catálogo → aviso + genérico. TDD estricto (+7 tests, incl. regresión: un `Tipo` de ejemplo dentro de un bloque de código no inyecta persona; tipos con `/` o `..` no escapan del catálogo).
- Revisión de dos lentes superada: 1 defecto real (el `Tipo` dentro de fences, cazado por la lente B ejecutando) + 4 gaps de documentación, todos corregidos y re-verificados.

### Verificación global del roadmap (2026-08-12)

- **Las 9 iniciativas del roadmap auditadas y coherentes**: ledger-lint en verde en todos los `tasks.md`; estados cerrados donde el trabajo estaba publicado (qa-agent y nemesis-sca-iac **reconciliados con nota explícita** — ledgers anteriores a la disciplina de ledger canónico; agent-best-practices, qa-strict y token-diet → `completado`/`implementada`); jira-granularity se mantiene en `en-revision` a propósito (T-08, dry-run contra PROJ, sigue pendiente).
- `roadmap-dashboard`: las iniciativas de **vía rápida** (solo `tasks.md`) ahora aparecen en dashboard y métricas (fase "vía rápida", título desde el ledger, coste medido agregado); los estados con emoji (`completado ✅`) ya no generan falsos avisos de incoherencia. Tests nuevos.

### Corregido

- `ledger-lint.py`: «Fase 3» y «Fase 3-bis» ya no colisionan en la validación del resumen (test de regresión 9/9).

## [1.10.0] - 2026-08-11

### Añadido — iniciativa `coste-generacion`

- **`agent-kits/shared/usage-meter.py`** (+ 35 tests): mide el **coste real de generación** de cada artefacto del ciclo y de cada tarea leyendo los tokens del `usage` de la transcripción de la sesión por ventanas (`start`/`close`/`status` por artefacto, dedupe por respuesta, sidechains incluidas). Convierte a € (`rates.json`, regla de fiabilidad) y a **horas-IA por ratio calibrado** (mediana `tokens/hora` de `CALIBRATION.md` > default no calibrado de `estimation-defaults.md`). Modelo confirmado con el usuario: **fechas = contexto · tokens = medida · horas = tokens × ratio** — nunca reloj de pared. Degrada a `fuente: estimado` sin bloquear jamás el flujo.
- **Bloque `generacion:`** en el frontmatter de spec/evaluation/plan/tasks (plantillas de evaluator y planner + `tasks.md` ligero de la vía rápida); analyst/evaluator/planner y `/dev-cycle` arrancan/cierran el meter (regla de no-solape en los orquestadores).
- **`/roadmap-metrics` — sección "Coste de proceso"**: lo que costó *producir* los artefactos de cada iniciativa (separado del coste de implementación); "sin datos" honesto para artefactos sin bloque, nunca 0 inventado.
- **Medición por tarea (Modo B)**: marcador por `T-XX`; las horas-IA **medidas** entran como "real" en el ledger (`(medido)`) y en el worklog de Jira, sin tocar la aritmética de jornada/banco de `worklog.py`.
- **`/retro` calibra el ratio tokens→hora**: columna `tokens/hora` + línea-resumen "Ratio vigente (mediana de N muestras)" en `CALIBRATION.md`, que consumen evaluator y el meter.
- **Formato humano de duraciones `XhYm`** (estilo Jira, fijado por el usuario: `32m` · `1h 32m` · `18h`): helper único `usage-meter.py fmt`, aplicado en frontmatter, informes y plantilla de revisión (las columnas parseadas por máquina del ledger permanecen en decimal, excepción declarada en la spec).
- Revisión adversarial de dos lentes superada en 2 intentos (22 hallazgos del intento 1 corregidos y verificados 19/19 en el intento 2, incl. parser de calibración con notación `300k`, state corrupto, truncado de transcripciones y "0 tok" inventado).

## [1.9.1] - 2026-08-11

Ajustes sobre la 1.9.0 tras el rodaje de diseño con el usuario: traza por intento en el worklog de revisión y puerta de entrada en `/dev-cycle`.

### Añadido
- **Traza por intento en el worklog de revisión** (`worklog.py --attempt N`, solo con `--kind revision`): cada pasada del bucle reviewer→implementer se imputa como **su propia entrada de worklog** (duración + fecha por intento, comentario `"[revisión] intento N de 3 — T-XX"`), y `jira-state.json` guarda `reviewAttempts: [{intento, fecha, horas}]` para que `/retro` vea cuánto costó cada vuelta. El total sigue siendo la suma (implementación + todas las revisiones); sin `--attempt` el comportamiento es el de 1.9.0. Tests en `tests/test_worklog.py` (13/13). El comentario de Jira sigue siendo único y final ("revisión superada en N intento(s)").
- **Puerta de entrada en `/dev-cycle` (Fase 0-bis):** al arrancar pregunta **flujo completo** vs **vía rápida** — o el usuario lo **indica explícitamente** ("vía rápida"/"rápido"/`rapido`, "flujo completo"/`completo`) y no se pregunta. La vía rápida salta spec/evaluación/plan (crea un `tasks.md` ligero y va directo a `implementer`) pero **conserva** la revisión adversarial de dos lentes y `qa-gate`; el ledger ligero mantiene progreso, horas y volcado a Jira. Para cambios pequeños que se describen en una o dos frases.

### Arreglado
- **CI** (`.github/workflows/ci.yml`): incorpora los tests de 1.9.0 que faltaban por cablear (`test_lint_plugin`, `test_qa_gate`, `test_ledger_lint`) y el paso `lint_plugin.py`. ⚠️ Este fichero hay que copiarlo **a mano** al repo (ruta protegida para las herramientas remotas); el publicado en 1.9.0 seguía corriendo solo dashboard+worklog.

## [1.9.0] - 2026-08-10

Adopción de las mejores prácticas de las colecciones top de agentes (colecciones de referencia y las best practices oficiales de Claude Code), endurecimiento de qa y del orquestador con puertas deterministas, dieta de tokens y granularidad de Jira por fase/tarea con publicación de la revisión. Ver `docs/roadmap/2026-08-10-agent-best-practices/`, `docs/roadmap/2026-08-10-qa-strict/`, `docs/roadmap/2026-08-10-token-diet/` y `docs/roadmap/2026-08-10-jira-granularity/`.

### Añadido (jira-granularity — granularidad + revisión en Jira)
- **Granularidad de volcado elegible** en `jira-sync` (`.claude/jira.json` → `granularidad: "tarea" | "fase"`; defecto `"tarea"`, no rompe instalaciones). **Modo fase**: un issue por Fase con sus `T-XX` como checklist en la descripción; comentario y worklog por tarea sobre el issue de la fase; checklist marcada con `editJiraIssue`; Done de la fase solo cuando todas sus tareas están `completado`.
- **Resultado del revisor → Jira** (`jira-sync` Paso 9, solo Modo B): el revisor de `/dev-cycle` emite salida **estructurada por criterio** (`T-XX` → criterio → ✓/✗); se publica un comentario con el **resultado final + "revisión superada en N intento(s)"** contra la plantilla fija `agent-kits/shared/review-report.template.md`, con la granularidad del volcado. Idempotente (`reviewComentado`).
- **Bucle reviewer→implementer acotado a 3 intentos** en `/dev-cycle` (patrón del bucle qa→implementer): reviewer→corrige→re-review; al 3.º con gaps, para y pregunta.
- **Worklog de revisión** en `worklog.py`: nuevo `--kind implementacion|revision`; la entrada `[revisión]` acumula todas las pasadas del bucle y lleva desglose `worklogImpl`/`worklogRevision` en `jira-state.json` (para `/retro`) sin distorsionar el tope de jornada ni el total del issue. Tests en `tests/test_worklog.py` (12/12).

### Añadido (token-diet — reducción de consumo de tokens)
- **`agent-kits/shared/read-discipline.md`**: disciplina de lectura del recon (grep/glob antes de `Read`, `Read` con `limit`, ignorar `node_modules`/`vendor`/lockfiles/minificados, muestrear patrones). La adoptan documenter, nemesis y evaluator en su recon vía `$SHAREDKIT`.
- **`agent-kits/shared/output-discipline.md`**: disciplina de salida en los handoffs (mensaje final del agente ≤ ~12 líneas, datos y no informe; el detalle vive en los artefactos). La adoptan evaluator, planner, implementer, qa y documenter.
- **Filtrado de payloads Atlassian**: regla en `jira-sync` de pedir `fields` explícitos y acotar `maxResults` en toda llamada al conector (roadmap-live ya lo hacía).
- **Progressive disclosure**: el detalle por-fase de documenter (guía de redacción → `agent-kits/documenter/redaction-guide.md`) y de nemesis (interpretación de tools → `agent-kits/nemesis/interpretation.md`) se lee on-demand al entrar en esa fase, no siempre.
- **Skill `rates-verify`**: consulta la doc oficial de precios (WebFetch) y escribe `precioTokens` + `verificadoEl` en `.claude/rates.json`; nunca inventa precio si no puede leer la doc. Se ofrece en `/setup`; evaluator/planner dejan de marcar `⚠️ verificar` cuando el precio es fiable y reciente.

### Añadido (qa-strict — puertas deterministas)
- **`agent-kits/qa/qa-gate.py`**: el veredicto verde/rojo de qa lo decide un script con exit code sobre `results.json` (0 failed, 0 flaky sin justificar; justificaciones con texto real vía `--justify`). La ausencia de evidencia es rojo. Tests en `tests/test_qa_gate.py` (8/8).
- **`agent-kits/shared/ledger-lint.py`**: validación mecánica del ledger `tasks.md` (vocabulario de estados, `completado` ⟹ criterios marcados, resumen cuadrado, IDs únicos; legacy degrada a aviso). Lo invocan implementer (DoD), qa (P1) y /dev-cycle. Tests en `tests/test_ledger_lint.py` (8/8).
- **`agent-kits/qa/coverage-check.py`**: puerta de cobertura criterios↔tests — referencias rotas del campo «Cubre (tests)» son error; tareas sin cobertura y tests sin referenciar se listan para triage.
- **Hook `hooks/ledger-lint-warn.sh`** (PostToolUse sobre `docs/roadmap/*/tasks.md`): ejecuta ledger-lint en modo aviso en cada edición del ledger; nunca bloquea, sale en silencio sin python3.
- **Playwright estricto** en el runner de qa: `retries: 2` (flaky identificado para el gate), `forbidOnly: true`, timeout configurable por `QA_TIMEOUT_MS`, trazas en fallo.
- **/dev-cycle**: bucle de corrección qa→implementer **acotado a 3 intentos** con contador explícito (al 3.º rojo: parar y preguntar), y revisión adversarial de **dos lentes en paralelo** (conformidad con spec · calidad/robustez) con fusión y dedupe de gaps.
- **Bloques opcionales `API-xx` y `A11Y-xx`** en la plantilla `test-plan.md` (smoke de endpoints con curl; accesibilidad con axe-core bajo opt-in); qa los ejecuta y reporta fuera del umbral del gate en esta iteración.

### Añadido
- **Model tiering** en los 8 agentes: campo `model` proporcional a la complejidad (criterio wshobson) — `pdfy` = haiku; `documenter`/`qa`/`implementer`/`analyst`/`planner` = sonnet; `evaluator`/`nemesis` = opus.
- **Sección `## ANTES DE CERRAR (DoD)`** en los 8 agentes: definition-of-done con comprobaciones ejecutables y obligación de **mostrar evidencia** ("evidence over claims"). `qa` define el umbral «verde» explícito (0 `failed`, 0 `flaky` sin justificar en `results.json`).
- **Revisión adversarial del diff** en `/dev-cycle` (Modo B): un subagente con contexto fresco revisa el diff contra el plan y reporta solo gaps de corrección/requisitos, antes de `qa`.
- **`agent-kits/shared/`**: fragmentos compartidos con fuente única — `estimation-defaults.md` (parámetros de estimación) y `confluence-optin.md` (paso de sincronización) — referenciados por `evaluator`, `planner`, `qa` y `documenter` (DRY).
- **Linter del plugin** `scripts/lint_plugin.py` + tests (`tests/test_lint_plugin.py`), integrado en CI: valida frontmatter (`model`, `tools`, `description`), unicidad de nombres, grafo `dependencies` (skills/kits/agents existen, sin ciclos) y avisa de nombres genéricos con riesgo de colisión en modo copia-directa a `.claude/`.

### Cambiado
- **Descriptions de enrutado** de `evaluator`, `planner` y `nemesis` reescritas con frases-gatillo ("Úsalo cuando…", nemesis con "PROACTIVAMENTE") para mejorar la auto-delegación; el detalle de rutas/plantillas se movió al cuerpo del prompt.
- `evaluator` y `planner` leen los parámetros de estimación del fragmento compartido en vez de duplicar la tabla; `qa`/`documenter` usan el fragmento de opt-in de Confluence.
- Frontmatter de `tools` documentado con el porqué de cada herramienta en los 8 agentes (la restricción de "no tocar código" se mantiene semántica; `pdfy` es el único sin `Edit`).

### Arreglado
- `planner.md`: doble paso «P7» renumerado (P7 Jira / P8 Confluence).
- `nemesis.md`: eliminadas las referencias «§6/§11/§14/§17» a un system base que no viajaba con el plugin.
- Plantillas truncadas completadas: `agent-kits/evaluator/templates/evaluation.md` (sección «Siguiente paso») y `agent-kits/planner/templates/improvement-plan.md` (secciones «Métricas de éxito», «Changelog» y «Siguiente paso»).

## [1.8.0] - 2026-07-17

### Añadido
- **Agente `analyst`** (toma de requerimientos): conversa con el humano eligiendo la técnica (entrevista, ejemplos, user stories, contraejemplos) y produce **siempre** la `spec.md` en formato fijo; itera hasta la aprobación del usuario y hace handoff a `evaluator`.
- **Config compartida de presupuesto `.claude/rates.json`** (tarifa, precio de tokens, tipo de cambio, ratio de supervisión, margen, jornada); la leen `evaluator`, `planner` y `jira-sync`. Plantilla en `agent-kits/evaluator/templates/rates.example.json`.
- **Métricas real vs estimado**: `/roadmap-metrics` + salida `--metrics-md` del generador (producción IA+supervisión, horas humanas y tokens, con desviaciones y total de cartera).
- **`/retro`** (retrospectiva de iniciativa cerrada) → `docs/roadmap/CALIBRATION.md`; el `evaluator` lee ese histórico para **calibrar** futuras estimaciones (bucle de aprendizaje).
- **`/setup`** (onboarding en una pasada: rates + opt-ins de Confluence/Jira).
- **`/roadmap-brief`** (one-pager de cartera a PDF vía `to-pdf`) y **`/roadmap-live`** (estado en vivo desde Jira: issues + horas imputadas por label; artefacto o conversacional).
- **Script `worklog.py`** (kit de `jira-sync`) con tests: cálculo determinista del worklog, tope de jornada **diario** y **banco de horas por issue** (con re-banco); saca la aritmética de la prosa. Modo **dry-run** de primera clase en `jira-sync`.
- **CI** (`.github/workflows/ci.yml`): corre los tests, valida sintaxis Python y JSON, y comprueba coherencia de versión (`release.py --check`). `release.py` avisa si falta la entrada de CHANGELOG.
- **Referencia única del conector Atlassian** (`docs/atlassian-connector-notes.md`) y **tabla de ficheros de config/estado** (regla 9 de `CONVENTIONS.md`).

### Cambiado
- `nemesis`: handoff opcional (F8) para convertir hallazgos High/Critical en iniciativas del roadmap (vía `analyst`/`evaluator`), conectándolo con la cadena.
- `implementer`/`jira-sync`: la imputación de horas usa el script `worklog.py`, no cálculo a mano.

## [1.6.0] - 2026-07-15

### Añadido
- **Skill `jira-sync`**: vuelca un plan (`tasks.md`) a Jira vía el conector Atlassian (Rovo MCP). Se ofrece **al crear el plan** (opt-in en `.claude/jira.json`, como Confluence). Selector de destino **con doble modo**: artefacto interactivo en Cowork/escritorio (`assets/jira-picker.template.html` — busca proyecto, resuelve claves/URLs de issue, busca padre por clave/texto/JQL) y **conversacional** en CLI/VS Code. El **tipo de issue se deriva de la jerarquía del padre** (Épica/Iniciativa → Tarea/Historia; Tarea/Historia → Subtarea; sin padre → Tarea suelta), descubierto vía metadatos, no hardcodeado. Permite **crear una épica nueva** para la iniciativa. Idempotente vía `.claude/jira-state.json`.
- **Imputación automática de horas + cierre en Jira**: al completar cada tarea, `implementer` invoca `jira-sync` para imputar **Tiempo IA (ejec.) + Supervisión** (real→estimación) y transicionar el issue a *Done* (transición descubierta, no fija). **Tope de jornada diario** configurable (`horasJornada`, 8h/7h) con **banco de horas por issue**: al cubrir la jornada pregunta (parar / seguir / banco) y el excedente se imputa en jornadas posteriores, siempre con fecha del día en curso (nunca post-datado).
- **Plantilla `tasks.md` del `planner`** ampliada con **Tiempo IA (ejec.)** y **Supervisión** por tarea (además del tiempo humano), y columnas equivalentes en el resumen de progreso.

### Cambiado
- `planner` (ofrece el volcado al crear el plan) e `implementer` (refleja el progreso) declaran la skill `jira-sync`; `/dev-cycle` lo integra; `/pm-cycle` deja de duplicar el handoff conversacional a Jira.

## [1.5.1] - 2026-07-15

### Añadido
- **`scripts/release.py`**: sube la versión de forma **coherente** en los tres sitios (`plugin.json` y los dos campos de `marketplace.json`), valida que coinciden y crea commit + tag. Evita el fallo de olvidar `marketplace.json` (que deja al cliente sin ver la actualización).
- **Tests del dashboard** (`tests/` con fixtures) y **avisos** en `roadmap-dashboard`: el generador emite por `stderr` cuando no puede leer un campo esperado (posible cambio de etiquetas en las plantillas) o detecta incoherencias de estado, con `--strict` para CI.

### Cambiado
- `docs/INSTALL.md`: aviso de **no ubicar el repo git en carpeta sincronizada en la nube** (OneDrive/Dropbox…) por conflictos de locks/índice, y uso del script de release.

## [1.5.0] - 2026-07-15

### Añadido
- **Rol PM (producto) separado del desarrollo**: command **`/pm-cycle`** (spec → evaluación; cierra en la puerta go/no-go y ofrece handoff a `/dev-cycle`; salidas opt-in: brief PDF y épica en Jira) y **`/pm-backlog`** (prioriza la cartera leyendo todas las `evaluation.md` → `docs/roadmap/BACKLOG.md`).
- **Skill `roadmap-dashboard`** + command **`/roadmap-status`**: escanea `docs/roadmap/*/` y genera un dashboard **HTML** (vista local), **Markdown** (para Confluence) o **JSON** con estado, prioridad y presupuesto por iniciativa.
- **Skill `confluence-pull`** + command **`/confluence-pull`**: sentido **inverso** de la publicación (Confluence → `docs/` local) para PMs sin git; preserva el frontmatter local, avisa de conflictos y confirma antes de escribir. Reutiliza el mapa `.claude/confluence-state.json`.
- **Dashboard del roadmap publicable en Confluence**: `confluence-publish` regenera `dashboard.md` antes de publicar cuando cambia `docs/roadmap/`, para que un PM vea el estado real sin git.

### Cambiado
- Documentación e índices (`CLAUDE.md`, `docs/README.md`) con los nuevos comandos y skills; sincronización con Confluence descrita como **bidireccional**.

## [1.3.1] - 2026-07-10

### Añadido
- **Agente `documenter`**: genera y mantiene la documentación técnica y de producto del proyecto bajo `docs/`, con estructura **derivada del propio proyecto** (no impone nombres de carpeta; deriva del reparto y vocabulario del repo). Cubre índice, RAG-INDEX, arquitectura, stack, unidades del sistema, guías y producto; idempotente; propone estructura y confirma antes de redactar. Se ejecuta **al cerrar el ciclo de un plan** (implementación hecha + pruebas automáticas de `qa` en verde), como handoff de `qa`, **no tarea a tarea**. Incluye kit `agent-kits/documenter` (`taxonomy.md` + plantillas de formato genéricas). Sincroniza los docs en Confluence (opt-in).
- **Agente `implementer`**: implementa un plan aprobado fase a fase (escribe código real del proyecto, sobre rama), marcando `docs/roadmap/<…>/tasks.md` como **ledger canónico** de progreso por tarea; respeta guardrails y hace handoff a `qa`. Es el único agente que modifica código.
- **Command `/dev-cycle <objetivo>`** (`commands/dev-cycle.md`): orquestador que dirige la cadena invocando cada agente por nombre (sin depender de la auto-selección), con puertas de control (go/no-go, OK de plan, verde de qa). Tu `evaluator` y `planner` **siempre** generan los artefactos en `docs/roadmap/` (spec, evaluación, plan, tasks); no se delega la planificación. **Motor externo opcional**: si el usuario lo pide, delega solo la **ejecución** (implementación/TDD/review) trabajando contra tu `tasks.md`; si no, usa la cadena nativa (`implementer` + `qa`). Sin dependencia dura de motores externos.
- **Regla de ledger canónico** (regla 8 de `CONVENTIONS.md` + banner en la plantilla `tasks.md`): el progreso de un plan se registra solo en `tasks.md`; cualquier implementador —incluidos orquestadores SDD externos— debe actualizarlo; los ledgers propios son espejo, no fuente.

### Cambiado
- **Transiciones de estado por fase**: los artefactos ya no se quedan en `borrador`. `/dev-cycle` (y los agentes al ejecutarse sueltos) mueven spec/evaluación/plan/tareas al estado que toca en cada puerta (go → spec `aprobada`/eval `completado`; arranque impl. → plan `en-progreso`; cierre en verde → plan `completado`/spec `implementada`; no-go/cancelación → `cancelado`/`obsoleta`). Mapa en regla 7 de `CONVENTIONS.md`.
- Cadena de trabajo ampliada a `evaluator → planner → implementer → qa → documenter`; `qa` hace handoff a `documenter` con las pruebas en verde.
- Documentación e índices actualizados (`README.md`, `docs/README.md`, `docs/CONVENTIONS.md`, `CLAUDE.md`) con los nuevos agentes, el command y los modos con/sin motor externo.

## [1.3.0] - 2026-07-10

### Añadido
- **Skill compartida `confluence-publish`**: publica/espeja `docs/` en Confluence usando el conector oficial de Atlassian (Rovo MCP), sin integración propia. Asistente guiado para personas no técnicas: conexión → elegir espacio (con búsqueda) → navegar el árbol → elegir destino (raíz del espacio o bajo una página existente) → nombrar la página del proyecto → subir. Idempotente (crea/actualiza, no duplica).
- **Sincronización opt-in** en `planner`, `evaluator` y `qa` (nuevo paso "P7. Sincronizar con Confluence"): al escribir en `docs/`, invocan la skill para reflejar los cambios. La primera vez se pregunta si se quiere sincronizar; la decisión se guarda en `.claude/confluence.json` (`enabled: true/false`) y no se vuelve a preguntar.
- **Navegador de árbol interactivo** (`skills/confluence-publish/assets/tree-browser.template.html`): en Cowork/escritorio expande páginas en vivo vía el conector; al elegir un destino pregunta si usar esa página o crear una hija (con nombre).
- **Fallback conversacional** del paso del árbol para Claude Code CLI y la extensión de VS Code (sin host de artefactos).
- **Detección de cambios sin git**: manifiesto de estado `.claude/confluence-state.json` (hash de contenido + `pageId` por documento); publica solo lo cambiado (crear/actualizar/obsoleto), idempotente e independiente de commits/fechas.
- **Hook `PostToolUse`** (`hooks/hooks.json` + `hooks/mark-docs-pending.sh`): disparador determinista que, al editar bajo `docs/`, deja una marca `.claude/.confluence-pending` (no publica; excluye `docs/security-scan/`). La publicación real la hace la skill.
- Config de ejemplo `skills/confluence-publish/assets/confluence.example.json`.

### Cambiado
- Documentación actualizada (`README.md`, `docs/README.md`, `docs/INSTALL.md`, `CLAUDE.md`): nueva skill, alta del conector Atlassian por entorno (Cowork vs CLI/VS Code), comportamiento opt-in y matriz de compatibilidad.
- Dependencias declaradas de `planner`, `evaluator` y `qa`: añadida la skill `confluence-publish`.

### Seguridad
- `docs/security-scan/**` (datos sensibles del agente `nemesis`) queda **excluido** de la sincronización con Confluence de forma explícita.

### Notas / Limitaciones
- El borrado de un `.md` no elimina la página en Confluence: el conector Atlassian no expone borrado/archivado, así que la página se marca como obsoleta y se lista para borrado manual.
- La sincronización requiere dar de alta el conector de Atlassian una vez por entorno (ver `docs/INSTALL.md`).

## [1.2.0] - anterior

Versiones anteriores a la introducción de este changelog: bundle con los agentes `nemesis`, `evaluator`, `planner`, `pdfy` y `qa`, y las skills compartidas `cybersecurity` y `to-pdf`. Empaquetado como plugin + marketplace.

[5.1.0]: https://github.com/daycry/custom-agents/releases/tag/v5.1.0
[5.0.2]: https://github.com/daycry/custom-agents/releases/tag/v5.0.2
[5.0.1]: https://github.com/daycry/custom-agents/releases/tag/v5.0.1
[5.0.0]: https://github.com/daycry/custom-agents/releases/tag/v5.0.0
[4.2.0]: https://github.com/daycry/custom-agents/releases/tag/v4.2.0
[4.1.0]: https://github.com/daycry/custom-agents/releases/tag/v4.1.0
[4.0.0]: https://github.com/daycry/custom-agents/releases/tag/v4.0.0
[3.3.0]: https://github.com/daycry/custom-agents/releases/tag/v3.3.0
[3.2.3]: https://github.com/daycry/custom-agents/releases/tag/v3.2.3
[3.2.2]: https://github.com/daycry/custom-agents/releases/tag/v3.2.2
[3.2.1]: https://github.com/daycry/custom-agents/releases/tag/v3.2.1
[3.2.0]: https://github.com/daycry/custom-agents/releases/tag/v3.2.0
[3.1.0]: https://github.com/daycry/custom-agents/releases/tag/v3.1.0
[3.0.2]: https://github.com/daycry/custom-agents/releases/tag/v3.0.2
[3.0.1]: https://github.com/daycry/custom-agents/releases/tag/v3.0.1
[3.0.0]: https://github.com/daycry/custom-agents/releases/tag/v3.0.0
[2.3.0]: https://github.com/daycry/custom-agents/releases/tag/v2.3.0
[2.2.0]: https://github.com/daycry/custom-agents/releases/tag/v2.2.0
[2.1.0]: https://github.com/daycry/custom-agents/releases/tag/v2.1.0
[2.0.1]: https://github.com/daycry/custom-agents/releases/tag/v2.0.1
[2.0.0]: https://github.com/daycry/custom-agents/releases/tag/v2.0.0
[1.22.0]: https://github.com/daycry/custom-agents/releases/tag/v1.22.0
[1.21.1]: https://github.com/daycry/custom-agents/releases/tag/v1.21.1
[1.21.0]: https://github.com/daycry/custom-agents/releases/tag/v1.21.0
[1.20.2]: https://github.com/daycry/custom-agents/releases/tag/v1.20.2
[1.20.0]: https://github.com/daycry/custom-agents/releases/tag/v1.20.0
[1.19.0]: https://github.com/daycry/custom-agents/releases/tag/v1.19.0
[1.18.1]: https://github.com/daycry/custom-agents/releases/tag/v1.18.1
[1.18.0]: https://github.com/daycry/custom-agents/releases/tag/v1.18.0
[1.17.1]: https://github.com/daycry/custom-agents/releases/tag/v1.17.1
[1.17.0]: https://github.com/daycry/custom-agents/releases/tag/v1.17.0
[1.16.0]: https://github.com/daycry/custom-agents/releases/tag/v1.16.0
[1.15.0]: https://github.com/daycry/custom-agents/releases/tag/v1.15.0
[1.14.1]: https://github.com/daycry/custom-agents/releases/tag/v1.14.1
[1.14.0]: https://github.com/daycry/custom-agents/releases/tag/v1.14.0
[1.13.0]: https://github.com/daycry/custom-agents/releases/tag/v1.13.0
[1.12.0]: https://github.com/daycry/custom-agents/releases/tag/v1.12.0
[1.11.2]: https://github.com/daycry/custom-agents/releases/tag/v1.11.2
[1.11.1]: https://github.com/daycry/custom-agents/releases/tag/v1.11.1
[1.11.0]: https://github.com/daycry/custom-agents/releases/tag/v1.11.0
[1.8.0]: https://github.com/daycry/custom-agents/releases/tag/v1.8.0
[1.6.0]: https://github.com/daycry/custom-agents/releases/tag/v1.6.0
[1.5.1]: https://github.com/daycry/custom-agents/releases/tag/v1.5.1
[1.5.0]: https://github.com/daycry/custom-agents/releases/tag/v1.5.0
[1.3.1]: https://github.com/daycry/custom-agents/releases/tag/v1.3.1
[1.3.0]: https://github.com/daycry/custom-agents/releases/tag/v1.3.0
