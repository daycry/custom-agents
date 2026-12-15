---
spec: memoria-adaptadores
descripcion: Adaptadores opcionales de claude-mem y Kwipu sobre el marco knowledge-services, montados sobre las piezas genéricas de kairos-memory y sin que el núcleo nombre ningún backend.
estado: aprobada          # borrador | aprobada | implementada | obsoleta
creado: 2026-12-09
actualizado: 2026-12-09
evaluacion: evaluation.md
design: n/a
plan: improvement-plan.md
depende_de: docs/roadmap/2026-11-26-kairos-memory/   # fases F2, F4, F5, F7 y T-25 (ver «Dependencia»)
generacion:
  inicio: 2026-12-09T12:17:35Z
  fin: 2026-12-09T12:23:07Z
  fuente: medido
  fuente_id: src-d2ceb5c719af848b4c213bb2d521d0f003976923acb613d7512912ccbeb6a09e
  ventana_id: win-a59654ecb4974b1b97fef9d4ffb89e31
  revision_medicion: 1
  medicion_persistida: true
  tokens_reales: { entrada: 14, salida: 26082, cache_creacion: 31996, cache_lectura: 1178124 }
  eur: 0.84
  horas_ia: 0.08
  duracion: 5m
  ratio_usado: 716989.5
---

# claude-mem y Kwipu como memorias externas opcionales

> **Evaluación:** [`evaluation.md`](evaluation.md) (`en-revision`; go condicionado; revisada el 2026-12-10 con la enmienda)
> **Plan de implementación:** pendiente
> **Enmendada el 2026-12-09** con la verificación del código de claude-mem: ver «Enmienda 2026-12-09» al final. La evaluación se revisó el 2026-12-10.
> **Depende de:** [`kairos-memory`](../2026-11-26-kairos-memory/spec.md) (en curso). Esta spec no repite nada de esa iniciativa: usa sus piezas genéricas.

> **Terminología:**
> - **Adaptador**: fichero `skills/knowledge-services/backends/<type>.py` con el contrato de 6 funciones (`health/plan/apply/verify/rebuild/revoke`) y las opcionales que añade kairos-memory (`puede_leer`, `consultar`, `campos_config`, `validar_config`, `capturar`, `enviar`/`estado_remoto` para el motor, lista `capacidades` en `health`).
> - **Núcleo**: las piezas que no pueden nombrar un backend ni tener ramas por `type`. Lista cerrada (la de R-ADAPT en kairos-memory, más `knowledge-find.py`, `outbox.py`, `commands/doctor.md` y `hooks/`): `knowledge-sync.py`, `episodic-sync.py`, `backend-config.py`, `backends/__init__.py`, `backends/_delivery.py`, `agent-kits/shared/mcp-client.py`, `agent-kits/shared/doctor.py`, `agent-kits/shared/knowledge-find.py`, `commands/setup.md`, `commands/doctor.md`, `outbox.py`, `hooks/`.
> - **claude-mem**: plugin de memoria persistente de terceros (proyecto público `thedotmack/claude-mem`, Apache-2.0, v17.3.1 del 2026-12-08). Captura las sesiones con sus propios hooks y guarda en un **worker** HTTP local.
> - **Worker**: servicio HTTP local de claude-mem. Puerto por defecto `37700 + uid % 100`; sin `uid` (Windows), `37700 + hash de la carpeta de datos % 100` (ver Supuestos, P-08). Un puerto configurado válido prevalece.
> - **Huella (`sourceFingerprint`)**: campo de `metadata` que el worker usa para no duplicar una nota guardada dos veces. **No es la única deduplicación**: el almacén también une notas de contenido idéntico (ver «Identidad de publicación»).
> - **Kwipu**: motor Graph RAG local sobre carpetas de Markdown (proyecto público `benmaster82/Kwipu`, MIT). Tiene un **bridge** HTTP (`/health`, `/graph/snapshot`, `/query`, `/expand`) y un servidor MCP de solo lectura. **No tiene API de ingesta**: indexa una carpeta.
> - **Carpeta de exportación (`export_dir`)**: carpeta del proyecto donde el adaptador escribe un Markdown por entrada aprobada para que Kwipu la indexe.

## Contexto y objetivo

El usuario quiere que custom-agents use **claude-mem** y **Kwipu** como memoria externa, igual que
Kairos: lectura con respaldo local y publicación de lo aprobado, siempre opcional.

**Regla del usuario (2026-12-09).** Toda memoria externa va como adaptador por `type`. El núcleo nunca
nombra un backend.

**Decisión del usuario sobre Kwipu (2026-12-09).** El usuario reabre Kwipu como adaptador opcional:
«interfaz antigua, pero revisando si hay actualizaciones, y la integración mejorada». Kairos sigue
siendo el backend recomendado.

Evidencia del problema:
- Hoy el plugin no tiene ningún adaptador. Los de Kwipu y Graphiti se retiraron en la 4.0.0
  (`docs/roadmap/2026-11-10-plugin-audit-2/testing/retirada.md`).
- kairos-memory construye el marco genérico, pero solo con un adaptador real (Kairos) y uno de prueba
  sin MCP (T-25). Nadie ha probado el marco con dos memorias reales distintas de Kairos.
- Supuesto: el usuario usa o usará claude-mem en sus sesiones. Lo confirmaría el usuario.

Objetivo:
- **claude-mem**: los agentes consultan la memoria de claude-mem con `--intent`, y lo aprobado en
  `docs/knowledge/approved/` llega a claude-mem como notas, sin duplicar lo que claude-mem ya captura.
- **Kwipu**: se recupera la interfaz del adaptador retirado (exportar Markdown, bridge HTTP), montada
  sobre el marco de kairos-memory, con las mejoras que enumera «Qué gana Kwipu».
- **Prueba de diseño**: añadir cada adaptador no cambia ni un byte del núcleo.

## Dependencia con kairos-memory

Esta iniciativa **no arranca la implementación** hasta que kairos-memory cierre estas tareas. No
duplica ninguna:

| Pieza que se usa | Tarea en kairos-memory | Para qué la usan estos adaptadores |
|---|---|---|
| Redacción por destino (`redactar_para`, `redactar_estructura_para`) | T-01, T-02 (F1) | Redactar todo lo que sale antes de hashear y encolar |
| Cliente MCP genérico y su capa HTTP (guardarraíl de host, sin redirecciones, sin proxy, topes, plazos) | T-04, T-05 (F2) | Solo la capa HTTP: ninguno de los dos adaptadores usa MCP (ver decisiones) |
| `campos_config`/`validar_config` y `backend-config.py --type` | T-10 (F4) | Paso guiado de `/setup` sin red |
| Filas de `/doctor` por capacidad desde `health` | T-11 (F4) | Diagnóstico de cada adaptador |
| Motor de entrega `_delivery.py` | T-12, T-13 (F5) | Colas por identidad, conciliación, aplazar sin dead-letter |
| `capturar` y `episodic-sync.py` | T-19, T-20 (F7) | Hitos opcionales hacia claude-mem |
| Prueba de extensibilidad sin MCP | T-25 (F8) | Patrón y test que repiten estos dos adaptadores |
| Test `test_nucleo_sin_backend_concreto.py` | T-04 en adelante | Vigila que el núcleo no nombre `claude-mem` ni `kwipu` |

**Petición a kairos-memory (pregunta P-04).** Los dos adaptadores hablan HTTP plano, no MCP. Si la
capa HTTP de `mcp-client.py` no queda expuesta como función pública, cada adaptador tendría que
reescribir el guardarraíl de host (el adaptador retirado de Kwipu tenía 1.804 líneas, buena parte de
red). Hay que pedirlo **dentro de T-04 de kairos-memory**: cambiarlo después tocaría el núcleo y
rompería CA-02 y CA-03 de esta spec.

## Decisiones de diseño

| Decisión | Elección | Motivo |
|---|---|---|
| Forma de integrar | **Dos adaptadores incluidos en el plugin**, `backends/claude_mem.py` y `backends/kwipu.py` (el cargador cambia `-` por `_`), inactivos hasta `/setup` | Regla del usuario; mismo criterio que Kairos (decisión 1 de kairos-memory del 2026-11-26) |
| Núcleo | **Cero cambios** en la lista cerrada del núcleo; todo lo específico vive en el adaptador y en `backends/<type>_assets/` | Regla del usuario; R-ADAPT de kairos-memory |
| claude-mem: transporte | **Worker HTTP** (adaptador sin MCP), no su MCP | *(Enmendado 2026-12-09.)* El MCP de claude-mem es stdio y **también** Streamable HTTP solo loopback (`src/servers/mcp-http.ts:1-47`), y declara bastantes más de cuatro herramientas (`src/servers/mcp-server.ts:586-1065`). Las cuatro que importan aquí (`search`, `timeline`, `get_observations`, `save_memory`) llaman a las rutas del worker (`/api/search`, `/api/timeline`, `/api/observations/batch`, `/api/memory/save`). Se mantiene el worker por su contrato concreto y para no depender del transporte MCP. Además ejercita en real el camino «adaptador sin MCP» de T-25 |
| claude-mem: qué se lee | *(Enmendado.)* **Índice:** `GET /api/search` con `query`, `project`, `limit`, **`type=observations`** y **`format=json`**; de cada observación se proyectan solo los campos del índice (ID, título, proyecto, fecha). **Detalle:** `POST /api/observations/batch` con `ids` (**lotes de hasta 100**) y `project`. La respuesta es un array que puede omitir IDs y viene ordenado por fecha: se asocia **por ID**, nunca por posición, y se descarta (con motivo) toda fila cuyo `project` no sea `config.project` o que no sea una observación. Intents: los que autorice el usuario en `read.intents` (vacío por defecto) | Sin `type`, el índice mezcla observaciones, sesiones y prompts; sin `format=json`, devuelve texto formateado en `content[]` (`SearchManager.ts:825-841,976-981`). El lote admite ≤ 100 IDs y las claves de lectura incluyen proyectos fusionados (`DataRoutes.ts:81-90,328-342`). Ni la posición ni un 200 acreditan un acierto |
| claude-mem: qué se escribe | **Solo `docs/knowledge/approved/`** con routing, como una nota por entrada (`POST /api/memory/save`: `text`, `title`, `project`, `metadata` y, en loopback, `cwd`; ver «exclusión y `cwd`») | Constitución (línea 37): los backends solo reciben lo aprobado. El esquema es `.strict()`: una clave desconocida da 400 (`MemoryRoutes.ts:15-21`) |
| claude-mem: identidad de publicación | *(Nueva, P0.)* Título con identidad estable y diferenciadora: `<título> · <knowledge_id> v<n>` (los hitos, `<hito> · <T-XX> #<ocurrencia>`). Antes de revocar la nota anterior, el adaptador comprueba **`idNuevo ≠ idAnterior`**, que el ID anterior está en el mapa de **este destino** (`base_url` + `project`) y que ningún otro registro del mapa apunta al mismo ID. Si algo no cuadra, **no borra**: la revocación queda retenida para conciliación con el motivo | Tras la huella, el almacén deduplica también **por contenido** (hash de sesión, título y narrativa; la huella no entra). `skipTitleDedup` no lo evita. Dos versiones con la misma proyección redactada, o dos hitos repetidos, pueden devolver **el mismo ID**, y revocar «la anterior» borraría la vigente. Esa unión responde sin `duplicate: true` (mensaje «counted as a repeat») — `save-memory.ts:56-76`, `SessionStore.ts:4870-4874,4912-4929` |
| claude-mem: exclusión y `cwd` | *(Nueva, P0.)* Con host loopback, cada guardado envía `cwd` = raíz del checkout **además** de `project` explícito, para que el worker aplique `CLAUDE_MEM_EXCLUDED_PROJECTS`. Con host remoto (`allow_remote`) **no** se envía `cwd` (revelaría rutas del equipo) y `/doctor` avisa «exclusión por checkout no comprobable en remoto». Una respuesta HTTP 200 con `skipped: true` (o sin `success: true` y un `id` entero positivo) es **no guardado**. El adaptador nunca envía un guardado sin `project` | El worker solo comprueba la exclusión si recibe `cwd` o un `project` que sea ruta absoluta; con un nombre como `custom-agents` no la comprueba. Con `project` explícito, `cwd` no cambia el proyecto. Sin `project`, ni `metadata.project`, ni `cwd`, el destino es el proyecto por defecto **`claude-mem`**, no el checkout. La exclusión llega como `{success:false, skipped:true, reason:"project_excluded"}` con **HTTP 200** — `MemoryRoutes.ts:35-71`, `worker-service.ts:1036` |
| claude-mem: resumen de sesión (journal) | **Nunca se envía** | claude-mem ya captura la sesión con sus hooks y genera su resumen. Enviar el journal la duplicaría. Es la regla paralela a `capture_allowed` de Kairos: allí no hay duplicado y se envía; aquí sí lo hay y no se envía |
| claude-mem: hitos del ledger | **Opcionales, apagados por defecto** (`config.hitos: false`). Con `true`, `capturar` guarda cada hito como una nota con huella por ocurrencia | claude-mem ve las ediciones de `tasks.md` como llamadas a herramientas, pero no el hito («T-07 cerrada»). Aporta poco y puede meter ruido: decide el usuario (P-09) |
| claude-mem: identidad de proyecto | **`config.project` explícito** en cada llamada; `/setup` propone el nombre de la carpeta raíz de Git como **sugerencia** (en este checkout, `custom-agents`) y el operador lo confirma; `/doctor` lo compara con `GET /api/projects?includeCheckoutPaths=true` y propone otro nombre solo ante una coincidencia inequívoca de ruta; ante ambigüedad conserva la configuración explícita. `validar_config` rechaza un `project` que sea ruta absoluta | *(Enmendado.)* Un worktree puede dar `padre/hijo`, un submódulo su ruta, el modo remoto opt-in `org/repo`, y una variable de entorno manda (`project-name.ts:269-299,345-363,386-409`). Un `project` con ruta absoluta se reduce en el worker (`MemoryRoutes.ts:53-66`). `checkoutPathsByProject` es opcional (`DataRoutes.ts:648-662`, `SessionStore.ts:3416-3430,3460-3467`) |
| claude-mem: idempotencia | *(Enmendado.)* Huella = SHA-256 de (`project`, ID local, versión, SHA-256 del texto ya redactado) en `metadata.sourceFingerprint`. **No se envía `Idempotency-Key`**: la ruta de guardado no la consume; la garantía es la huella y su ámbito. No se envía `metadata.platformSource`, para que el ámbito de plataforma sea el mismo en Claude Code, Codex y OpenCode. El reenvío idéntico devuelve el ID existente (`duplicate: true`) | La búsqueda por huella va en transacción inmediata y se acota por proyecto y plataforma normalizada (`save-memory.ts:17-50`). La cabecera solo la añade el cliente MCP genérico en otras operaciones (`mcp-server.ts:179`) |
| claude-mem: versiones y revocación | *(Enmendado.)* Versión nueva = nota nueva (huella y título nuevos) y **después** `DELETE /api/observation/:id` de la anterior, solo si pasa la comprobación de «identidad de publicación». La revocación pendiente se registra en `_delivery.py` **en el mismo paso** que confirma el alta, para que sobreviva a una caída entre alta y borrado. Un 404 cierra la revocación **solo** si el ID estaba en el mapa de este destino; si no, conciliación. Un 200 cierra la operación local, pero no prueba la limpieza de réplicas ni de vectores. El mapa ID local → ID de observación se vincula a `base_url` + `project`; si cambia cualquiera de los dos, el mapa no se usa para borrar. `--rebuild` (explícito) lo reconstruye reenviando; `--check` **nunca reenvía** | Nunca deja la entrada sin ninguna nota. Reenviar recupera el ID si la huella existe, pero **crea una nota** si falta: no es una consulta de presencia (`save-memory.ts:34-65`). Semántica de `DELETE` en Supuestos (P-07) |
| claude-mem: credencial | Token local **opcional** (`config.token_file`, fichero fuera del proyecto), en la cabecera `X-Claude-Mem-Token`; solo se envía al host configurado | El worker exige token solo si el usuario lo activó (`src/shared/local-api-token.ts:1-37,63-68`). *(Enmendado.)* `GET /api/health` está exento del token: que responda **no** valida la credencial; con token activo lo exigen proyectos, búsqueda, guardado y `DELETE` (`local-api-token.ts:24,34-42,63-89,147-169`, `Server.ts:535`) |
| claude-mem: host | `http://127.0.0.1:<puerto>` por defecto. Otro host, solo con `allow_remote` (`https`, sin redirecciones), como en Kairos | Constitución (línea 37). El worker admite `CLAUDE_MEM_WORKER_HOST` remoto |
| claude-mem: redacción | `redactar_para` **antes** de calcular la huella, incluidos los bloques `<private>` | En el worker local, los guardados explícitos «mantienen el texto tal cual», con `<private>` incluido (doc «platform integration») |
| claude-mem: tamaño | *(Enmendado.)* Tope configurable `config.max_texto`, **8.000 caracteres por defecto, como política propia del adaptador**, medido **después de redactar**. Además, el cuerpo JSON serializado (título, texto, metadatos, escape JSON, bytes UTF-8) no puede pasar de **262.144 bytes** con el cliente común (el límite del worker es 5.242.880 bytes). Por encima de cualquiera de los dos: el modo `resumen` si el routing lo pide y el resumen cabe; si no, fallo permanente de esa entrada. Un 413 del worker es permanente: nunca se reenvían los mismos bytes. Nunca se recorta en silencio | El esquema no tiene máximo por campo (`MemoryRoutes.ts:15-21`); Express rechaza con 413 todo cuerpo > 5 MiB antes de la ruta (`worker-http-limits.ts:2-11`, `middleware.ts:46-48`). Las 8.000 no son un límite del worker: son nuestra política (P-02 resuelta) |
| Kwipu: base | **La interfaz del adaptador retirado** (`v3.3.0`: `backends/markdown_export.py`, `references/kwipu-adapter.md`): un Markdown por entrada con el frontmatter de entonces más `manifest.json` en `export_dir`; `health` con `GET /health` del bridge; verificación con `GET /graph/snapshot`; lectura con `POST /query` y comprobación de que todo lo indexado es nuestro | Decisión del usuario del 2026-12-09 |
| Kwipu: transporte | **Bridge HTTP + escritura de ficheros** (adaptador sin MCP) | El MCP de Kwipu es stdio y solo lee (`kwipu_mcp_server.py`: `query_graph`, `query_graph_detailed`, `mcp.run()`). Kwipu no tiene API de ingesta |
| Kwipu: `type` | **`kwipu`** (antes `markdown-export`) | El nombre dice qué memoria es. El cargador ya no guarda lista de retirados (`test_knowledge_sync.py:796-803`), así que el nombre está libre |
| Kwipu: reindexado | El adaptador **nombra** el reindexado y no lo ejecuta, como antes | El reindexado y los contenedores son del usuario (memoria del proyecto: reindexado del stack = usuario) |
| Kwipu: alta en `projects.yaml` | **Fuera de alcance**; `/doctor` imprime el bloque para pegarlo a mano | El script retirado (`kwipu-project-add.py`, 674 líneas) escribía en el stack del usuario. Recuperarlo se decide aparte |
| Kwipu: actualizaciones | Se toma como referencia el **upstream público** `benmaster82/Kwipu`. La versión anclada entonces es `01dd7d4`. El HEAD actual (`9fee13a`, 2026-10-22) va 22 commits por delante y no cambia `bridge/app.py`, `bridge/query.py` ni `kwipu_mcp_server.py`. Sí cambia `bridge/graph.py`, `bridge/models.py` y `geode_graph.py` («Fix CLI watcher: incremental inserts») | Comprobado en solo lectura con `gh api` (compare `01dd7d4...HEAD`). El despliegue local era otro: un clon borrado, con piezas propias (`kwipu-euipo-bridge`, `knowledge-services.json`) que no están en el upstream (P-01) |
| Ambos: escritura | Por el **motor `_delivery.py`**: un registro por identidad (`<id>@v<n>#<operación>`), conciliación antes de reenviar, transitorios aplazados sin dead-letter | Lo pide el usuario («integración mejorada»); es el contrato de kairos-memory |
| Ambos: lectura | `knowledge-find.py --intent` con respaldo local; cada acierto marcado como **dato no confiable** con procedencia (`claude-mem:obs#<id>`, `kwipu:<knowledge_id>`) | Igual que Kairos; un rol, un dueño (sin agente nuevo) |
| Ambos: pruebas | Servidores falsos locales en proceso; arneses de integración real opcionales `claude-mem-it.py` y `kwipu-it.py` con la salida de `kairos-it.py` (`OK`/`FALLO`/`OMITIDO`) | Tests sin red real; la CI nunca toca un servicio real |

## Configuración / parámetros

Todo vive en `.claude/knowledge-services/taxonomy.json` (local, no versionado), bajo `backends.<id>`.
Ningún secreto en ese fichero.

**claude-mem (`type: "claude-mem"`)**

| Parámetro | Clave | Default | Valor objetivo |
|---|---|---|---|
| Activación | `enabled` | `false` | `true` tras `/setup` |
| URL base del worker | `config.base_url` | ninguno | `http://127.0.0.1:<puerto>`. `/setup` **propone sin red**: el de `CLAUDE_MEM_WORKER_PORT` si es válido; si no, el derivado (`37700 + uid % 100`, o en Windows el hash de la carpeta de datos por defecto, P-08). Lo presenta como **sugerencia, no detección**, menciona el puerto histórico 37777 de Windows y el operador lo confirma. No lee `~/.claude-mem/settings.json`. `/doctor` comprueba el puerto confirmado |
| Hosts permitidos | `config.allow_remote` | `false` | Solo local/privado salvo opt-in (`https`, sin redirecciones, sin IMDS) |
| Proyecto | `config.project` | ninguno | El nombre de proyecto de claude-mem para este checkout; sugerencia de `/setup`: nombre de la carpeta raíz de Git (aquí, `custom-agents`), confirmado por el operador (P-03 resuelta) |
| Token | `config.token_file` | ninguno | Ruta a un fichero privado fuera del proyecto; opcional |
| Intents de lectura | `read.intents` | `[]` | Los que autorice el usuario |
| Routing | `categories.<cat>.routing.<id>` | ausente = no se envía | `true` o `"summary"` |
| Hitos | `config.hitos` | `false` | Decide el usuario (P-09) |
| Tope de texto | `config.max_texto` | 8.000 caracteres | Política del adaptador, tras redactar; además, cuerpo serializado ≤ 262.144 bytes por el cliente común (P-02 resuelta) |
| Plazos | `config.timeout_ms` | 5.000 | Respeta el tope de `/doctor` |

**Kwipu (`type: "kwipu"`)**

| Parámetro | Clave | Default | Valor objetivo |
|---|---|---|---|
| Activación | `enabled` | `false` | `true` tras `/setup` |
| Carpeta de exportación | `config.export_dir` | ninguno | Dentro del proyecto. No puede ser la raíz, ni un ancestro de la raíz, ni estar dentro de `docs/knowledge/`, ni contenerla |
| URL del bridge | `config.base_url` | ninguno | p. ej. `http://127.0.0.1:8765`; el adaptador deriva `/health`, `/graph/snapshot` y `/query` |
| Hosts permitidos | `config.allow_remote` | `false` | Como claude-mem |
| Lectura | `read.intents` | `[]` | Los que autorice el usuario |
| Topes de lectura | `config.read.*` | los de v3.3.0 (`timeout_ms` 5.000; `max_answer_chars` 4.096; `max_snapshot_bytes` 2 MiB…) | Los mismos, revisables en el diseño |
| Routing | `categories.<cat>.routing.<id>` | ausente = no se exporta | `true` o `"summary"` |

## Arquitectura y componentes

| Pieza | Nueva / reutilizada | Papel |
|---|---|---|
| `backends/claude_mem.py` + `backends/claude_mem_assets/` | **Nueva** | Contrato completo, `campos_config`/`validar_config`, `health` con `capacidades`, `puede_leer`/`consultar`, `enviar`/`estado_remoto` para el motor y `capturar` (solo hitos) |
| `backends/kwipu.py` + `backends/kwipu_assets/` | **Nueva, a partir de `v3.3.0`** | Igual, con exportación a ficheros y bridge HTTP. Del código retirado se recupera **la interfaz** (frontmatter, hash, manifiesto, diario de publicación, comprobación del snapshot), no la red propia: esa la pone la capa HTTP de kairos-memory |
| Servidores falsos (`scripts/fixtures/claude_mem_worker/`, `scripts/fixtures/kwipu_bridge/`) | **Nuevos** | Reproducen rutas, códigos, deduplicación por huella, `DELETE`, snapshot e indexado diferido |
| `tests/integration/claude-mem-it.py`, `tests/integration/kwipu-it.py` | **Nuevos** | Pruebas reales opcionales, fuera de la CI |
| Capa HTTP, motor, `backend-config.py`, `episodic-sync.py`, `/setup`, `/doctor`, `knowledge-sync.py`, `knowledge-find.py` | **Reutilizadas sin cambios** (de kairos-memory) | Núcleo |
| `skills/knowledge-services/references/` y `backends/README.md` | Ampliadas | Cómo activar claude-mem y Kwipu; tabla de adaptadores incluidos |

**Qué gana Kwipu respecto al adaptador retirado**

| Aspecto | Adaptador retirado (v3.3.0) | Esta iniciativa |
|---|---|---|
| Acoplamiento | El núcleo tenía ramas por `markdown-export`: router de lectura, `knowledge-schema.py`, `capabilities.py`, panel (`retirada.md`, «Lectura documental» y «Decisiones») | Ninguna: todo en `kwipu.py`; lo vigila un test |
| `/setup` | Capacidad cableada `kwipu` en `capabilities.py` | Campos y validación que declara el adaptador (`backend-config.py --type kwipu`) |
| `/doctor` | Un solo `health` (`off · sano · degradado · error`) | Una fila por capacidad: bridge, carpeta escribible, indexado al día, lectura; cada una con su remedio |
| Escritura | Diario propio de ficheros, sin cola ni estado consultable | Motor `_delivery.py`: registro por identidad, «escrito pero no indexado» como `pendiente` con aviso por antigüedad y `--status` |
| Red | Guardarraíl propio (DNS con caché, redirecciones seguidas hasta 5 con revalidación) | La capa HTTP común: sin redirecciones, sin proxy y con los mismos topes que Kairos |
| Redacción | La exportación no pasaba por `redact.py` (solo la lectura lo cargaba, `markdown_export.py:1685-1690`) | `redactar_para` antes del hash y de escribir: lo exige la constitución (línea 34) |
| Pruebas reales | Comprobación manual con comandos en la guía | Arnés `kwipu-it.py` con salida fija |
| Nombre | `type: "markdown-export"` | `type: "kwipu"` |

## Flujo (paso a paso)

**Configuración (`/setup`, sin red)**
1. El usuario elige un adaptador de la lista que da el cargador. `/setup` pide los campos que declara `campos_config`.
2. `backend-config.py --type <t> --validar` comprueba formato, host permitido, ficheros de token fuera del proyecto y contención de `export_dir`. Solo con exit 0 se escribe `taxonomy.json`.
3. `/setup` remite a `/doctor` para la comprobación en vivo.

**Diagnóstico (`/doctor`, solo lectura, dentro de su tope)**
4. claude-mem, **una fila por operación** *(enmendado)*: worker = `GET /api/health` (exento de token; un 503 es «degradado», no «apagado»); credencial y proyecto = `GET /api/projects?includeCheckoutPaths=true` (sonda autenticada; si el proyecto no está, «se creará con la primera nota»; si la ruta del checkout casa sin ambigüedad con otro nombre, lo propone); lectura = `GET /api/search?project=…&type=observations&format=json&limit=1`; exclusión = «comprobada por el worker en cada guardado» en loopback o «no comprobable en remoto»; escritura y borrado = «no verificable sin escribir». 401 → remedio del token; 403 → remedio de Host/Origin (no del token). Nunca imprime rutas del usuario ni el token.
5. Kwipu: `GET /health` del bridge (mapa de v3.3.0), carpeta de exportación escribible, manifiesto frente a `GET /graph/snapshot` («N entradas escritas sin indexar» con el remedio de reindexado, sin ejecutarlo), lectura.

**Lectura**
6. `knowledge-find.py --intent <i> "<texto>"`: si el intent está autorizado y `puede_leer` da `true`, el adaptador consulta. Si falla, aciertos locales y motivo.
7. claude-mem devuelve índice (`type=observations`, `format=json`) y, si hace falta, detalle por lotes de hasta 100 IDs, asociado por ID y filtrado por `project`. Kwipu solo responde si el snapshot vincula todos sus chunks con lo aprobado antes y después de `POST /query` (regla de v3.3.0). La respuesta generada va como `no_verificada`, sin autoridad.

**Publicación de lo aprobado**
8. `knowledge-sync.py --backend <id> [--dry-run]` aplica el routing y entrega las operaciones al adaptador. El adaptador redacta, calcula identidad y huella, y encola en `_delivery.py`.
9. claude-mem: `enviar` = `POST /api/memory/save` con huella, título con identidad y, en loopback, `cwd` (sin `Idempotency-Key`); éxito solo con `success: true` e `id`. `estado_remoto` = el mapa local del destino, cotejado con lectura por lote (`project`, ID, huella); el reenvío solo en entrega o en `--rebuild`. Versión nueva → nota nueva, comprobación `idNuevo ≠ idAnterior` y luego `DELETE` de la anterior.
10. Kwipu: `enviar` = escritura atómica del Markdown y del manifiesto con el diario de v3.3.0; `estado_remoto` = el `fm.hash` del snapshot. Escrito sin indexar → `pendiente`. Revocar = borrar solo ficheros del manifiesto propio.
11. `--check` compara local con remoto (claude-mem: lectura acotada `POST /api/observations/batch` con `project`, cotejando ID y huella; Kwipu: manifiesto frente al snapshot) y nombra el remedio. **No reenvía nunca**: un reenvío crearía la nota que falta.

**Hitos (solo claude-mem y solo con `config.hitos: true`)**
12. En la Fase 6 de `/dev-cycle`, en `/retro` o a mano, `episodic-sync.py --backend <id>` entrega episodios neutros. `capturar` descarta las sesiones («las captura claude-mem») y guarda cada hito con huella por ocurrencia.

## Alcance

- **Dentro (esta iteración):**
  - Adaptador `claude-mem` (worker HTTP): lectura, publicación de `approved/` con huella, versiones y revocación por `DELETE`, hitos opcionales, `/setup` y `/doctor`.
  - Adaptador `kwipu`: interfaz de v3.3.0 sobre el marco nuevo (exportación, manifiesto, diario, verificación por snapshot, lectura vinculada), `/setup` y `/doctor`.
  - Servidores falsos y arneses de integración real opcionales para los dos.
  - Test de núcleo intacto para cada adaptador.
  - Documentación: `references/`, `backends/README.md`, `SKILL.md`, CHANGELOG EN/ES, `interop/` regenerado.
- **Fuera (siguientes specs):**
  - Cualquier cambio en el núcleo. Si un adaptador lo necesita, se para y se pide a kairos-memory o a una spec nueva.
  - El MCP de claude-mem y el de Kwipu (los dos stdio).
  - Enviar a claude-mem el journal, transcripciones, prompts o candidatas.
  - Instalar, arrancar, configurar o reindexar claude-mem o Kwipu; tocar `~/.claude-mem/` o leer su `settings.json` (lleva el token); tocar contenedores; escribir en `projects.yaml` del stack de Kwipu.
  - Lectura automática en `SessionStart` y cualquier red desde hooks.
  - Cloud Sync de claude-mem y el modo servidor (`/v1`, Postgres).
  - Migrar datos entre Kairos, claude-mem y Kwipu.

## Manejo de errores

| Caso | Comportamiento |
|---|---|
| Worker o bridge apagado (conexión rechazada, timeout) | Lectura: aciertos locales con motivo. Escritura: `transitorio` → aplazado sin dead-letter. Tras enviar una escritura a claude-mem: `incierto` → se reenvía idéntico (la huella lo hace seguro) |
| HTTP 401 de claude-mem (cualquier ruta salvo health) | `configuracion` retenida; remedio: «revisa `token_file` o el token local de claude-mem». Nunca imprime el token |
| HTTP 403 de claude-mem | `configuracion` retenida; remedio de **Host/Origin o guardia de escritura**, distinto del token (no se envía `Origin`: si llega, se informa como defecto del cliente) |
| HTTP 400 de claude-mem (clave desconocida en el guardado, ID no canónico en `DELETE`) | Permanente: defecto del adaptador, con el motivo; no se reintenta |
| HTTP 413 al guardar | Permanente: el cuerpo pasa del tope; nunca se reenvían los mismos bytes. En el cliente manda el tope de `http_request` (256 KiB de cuerpo y 2 MiB de respuesta), menor que los 5 MiB del worker: un lote de 100 observaciones puede pasar del tope de respuesta y se pide en lotes menores |
| HTTP 200 con `{success: false, skipped: true, reason: "project_excluded"}`, o sin `success: true` e `id` | **No guardado**. `project_excluded` → `configuracion`: «el checkout está excluido en claude-mem»; la entrada se retiene y no se registra ningún ID |
| `duplicate: true` al guardar | Éxito: se registra el ID devuelto |
| Guardado que devuelve un ID ya asociado en el mapa a otra identidad, o `idNuevo = idAnterior` | **Conciliación**: el alta se registra, la revocación de la anterior **no** se ejecuta; aviso con las dos identidades |
| `DELETE` con 200 | `completo` en local; no prueba la limpieza de réplicas ni de vectores (no se afirma) |
| `DELETE` con 404 sobre un ID del mapa de este destino | `completo` (no existe aquí; puede ser ausencia o réplica) |
| `DELETE` sobre un ID de otro destino (`base_url` o `project` distintos) o sin mapa | No se envía; conciliación |
| `DELETE` con 503 (Sync sin identidad o no disponible) | `transitorio`: la revocación se conserva y se reintenta; nunca dead-letter |
| Caída entre el alta de la versión nueva y el `DELETE` de la anterior | La revocación quedó registrada al confirmar el alta: la siguiente ejecución la completa |
| `GET /api/health` con 503 | `/doctor`: «degradado» con el motivo; lectura y escritura se intentan según su propia sonda |
| Texto por encima de `max_texto` tras redactar | Permanente, con el motivo; nunca se recorta en silencio |
| `export_dir` sin permiso o fichero bloqueado (Windows) | Reintentos acotados de v3.3.0; si no, `transitorio` y el diario completa en la siguiente ejecución |
| Snapshot de Kwipu sin nuestras entradas | `pendiente` (no indexado) con el remedio de reindexado; nunca se ejecuta |
| Snapshot con chunks ajenos o sin vincular | La lectura vuelve a local antes de `POST /query` |
| Respuesta no JSON, por encima del tope o con redirección | Fallo de esa operación con motivo; nunca se sigue una redirección |
| Host no permitido | Rechazado antes de conectar |

## Criterios de aceptación

Los `[GWT]` se prueban contra servidores falsos locales, salvo que digan «integración real».

- [x] [GWT] CA-01 — Dado un proyecto sin backends `claude-mem` ni `kwipu` activos, Cuando se ejecutan `/doctor`, `knowledge-find.py`, `knowledge-sync.py` y los hooks, Entonces no se abre ninguna conexión (socket espía) y las dos capacidades salen «desactivada», no error. No debe crear `export_dir` ni ningún fichero de estado.
- [x] [GWT] CA-02 — Dado el commit que añade `backends/claude_mem.py`, Cuando se lista el diff contra su base, Entonces ningún fichero de la lista cerrada del núcleo aparece, y `test_nucleo_sin_backend_concreto.py` sale verde con `claude-mem` y sus rutas (`/api/memory/save`…) en la lista de nombres prohibidos del núcleo. *Comprobación:* `git diff --name-only <base>..<commit>` filtrado por la lista → vacío.
- [x] [GWT] CA-03 — Igual que CA-02 para `backends/kwipu.py`, con `kwipu`, `/graph/snapshot` y `export_dir` como nombres prohibidos del núcleo.
- [x] [GWT] CA-04 — Dado `/setup` para `claude-mem` con un `project` vacío, un puerto fuera de 1-65535, un host público sin `allow_remote`, un host remoto con `http`, un `token_file` dentro del proyecto o un `project` que sea ruta absoluta, Cuando se valida, Entonces sale 1 con un mensaje que nombra el campo, no se escribe `taxonomy.json` y no hay red. Sin `base_url`, la propuesta de puerto sale de `CLAUDE_MEM_WORKER_PORT` o de la derivación (`37700 + uid % 100`; en Windows, hash de la carpeta de datos) etiquetada «sugerencia», y la del proyecto, del nombre de la raíz de Git; ninguna se escribe sin confirmación. No debe leer el contenido del token ni `~/.claude-mem/settings.json`. *(Enmendado 2026-12-09.)*
- [x] [GWT] CA-05 — Dado `/setup` para `kwipu` con `export_dir` igual a la raíz, un ancestro de la raíz, dentro de `docs/knowledge/`, que contenga `docs/knowledge/` o que salga del proyecto por `..` o por un enlace, Cuando se valida, Entonces se rechaza nombrando el campo y no se crea la carpeta.
- [x] [GWT] CA-06 — Dado `approved/` con 3 entradas (una sin routing) y `candidates/` con 2, Cuando se publica a `claude-mem`, Entonces el falso recibe exactamente 2 `POST /api/memory/save`, cada uno con `title` que contiene `<knowledge_id> v<n>`, `text` redactado, `project` = `config.project`, `cwd` = raíz del checkout (host loopback), `metadata.sourceFingerprint`, sin `metadata.platformSource`, sin `Idempotency-Key`, sin `Origin` y sin ninguna clave fuera de `text,title,project,metadata,cwd`. Ninguna candidata llega. *(Enmendado.)*
- [x] [GWT] CA-07 — Dado un timeout después de enviar un guardado, Cuando se reintenta, Entonces el cuerpo reenviado es idéntico byte a byte y el falso (que deduplica por huella) registra una sola nota. Dado el mapa local borrado, Cuando se ejecuta `--rebuild`, Entonces se recuperan los mismos IDs sin crear notas nuevas. Dado el falso reiniciado entre dos reintentos, o dos guardados concurrentes con la misma huella, Entonces sigue habiendo una sola nota. Dada una entrada cuya versión y texto no cambian pero sí sus metadatos, Cuando se sincroniza, Entonces no se crea nota nueva ni se hace `DELETE`. *(Enmendado: el falso ignora `Idempotency-Key` y deduplica por huella **y** por contenido.)*
- [x] [GWT] CA-08 — Dada una entrada publicada que cambia de versión, Cuando se sincroniza, Entonces primero se guarda la nota nueva, se comprueba `idNuevo ≠ idAnterior` y solo después se hace `DELETE /api/observation/<id anterior>`; si el guardado falla, la nota anterior sigue. Dadas dos versiones cuya proyección redactada coincide y un falso que devuelve el mismo ID por contenido, Entonces **no** se hace ningún `DELETE` y la revocación queda en conciliación. Dada una entrada que sale de `approved/`, Entonces se hace `DELETE` de su nota, y un 404 cuenta como hecho solo si el ID estaba en el mapa de este destino. No debe borrar nunca la nota vigente. *(Enmendado.)*
- [x] [GWT] CA-09 — Dados `claude-mem` activo y una sesión en el journal, Cuando se ejecuta `episodic-sync.py --backend <id>`, Entonces no se envía el resumen de sesión y el informe dice «sesiones: las captura claude-mem». Con `config.hitos: false` no sale ningún hito; con `true`, un ledger con tarea cerrada, veredicto y retro da exactamente 3 notas, y repetir el envío no crea ninguna más.
- [x] [GWT] CA-10 — Dada la misma tarea reabierta y cerrada otra vez con `config.hitos: true`, Cuando se envían los hitos, Entonces llega una nota nueva con otra huella y otro título (`#2`), el falso (que deduplica también por contenido) devuelve un ID distinto del de la ocurrencia 1, y la de la ocurrencia 1 sigue. Dados dos hitos con el mismo texto, Entonces producen dos IDs distintos. *(Enmendado.)*
- [x] [GWT] CA-11 — Dada una entrada cuyo texto redactado supera `max_texto`, Cuando se publica con routing `true`, Entonces no se envía y queda como fallo permanente con el motivo; con routing `"summary"`, se envía el resumen si cabe. Dado un cuerpo serializado de más de 262.144 bytes (tope de `http_request`, con `max_texto` configurado alto), Entonces no se envía; y dado un 413 del falso, Entonces queda permanente y los mismos bytes no se reenvían. No debe enviar un texto recortado. *(Enmendado.)*
- [x] [GWT] CA-12 — Dada una entrada aprobada y un hito con un secreto de cada patrón de `redact.py` y un bloque `<private>…</private>`, Cuando se construye el envío a `claude-mem` o el Markdown de `kwipu`, Entonces ningún secreto ni el contenido privado aparece en el cuerpo, el fichero ni la cola, y la huella o el hash se calculan sobre el texto ya redactado.
- [x] [GWT] CA-13 — Dado un intent autorizado y el worker sano, Cuando un agente ejecuta `knowledge-find.py --intent <i>`, Entonces llama a `GET /api/search` con `project`, `type=observations` y `format=json`, pide el detalle con `POST /api/observations/batch` en lotes de ≤ 100 IDs y asocia por ID (el falso devuelve el lote en orden inverso, omite un ID y mezcla una fila de otro proyecto y un prompt: solo quedan las observaciones del proyecto), cada acierto trae procedencia `claude-mem:obs#<id>` y la marca de dato no confiable, y un texto con forma de instrucción no cambia la salida. Con el worker apagado, Entonces devuelve los aciertos locales con el motivo, dentro de `timeout_ms`.
- [x] [GWT] CA-14 — Dado `claude-mem` configurado, Cuando se ejecuta `/doctor`, Entonces salen las filas worker, credencial y proyecto, lectura, exclusión y escritura/borrado («no verificable sin escribir»). Un health 200 con `/api/projects` en 401 da «worker sano, credencial inválida» y el remedio del token; un 403 da el remedio de Host/Origin; un health 503 da «degradado»; un proyecto ausente en `/api/projects` da «se creará con la primera nota»; una ruta de checkout que casa sin ambigüedad con otro nombre se propone, y con dos candidatos no se propone ninguno. Todo acaba dentro del tope de `/doctor`. No debe escribir ni borrar nada en el worker ni imprimir rutas del usuario. *(Enmendado.)*
- [x] [GWT] CA-15 — Dado un `token_file`, Cuando el adaptador llama al worker, Entonces la cabecera `X-Claude-Mem-Token` va solo al host de `base_url`, y el valor del token no aparece en la salida, los logs, la cola ni el estado.
- [x] [GWT] CA-16 — Dadas entradas aprobadas con routing a `kwipu`, Cuando se publica, Entonces cada una produce `<knowledge_id>.md` en `export_dir` con el frontmatter de v3.3.0 (`knowledge_id`, `project`, `scope`, `category`, `source`, `confidence`, `version`, `hash` y, si existen, `title` y `tags`) y `manifest.json` con sus hashes. Una segunda ejecución no reescribe nada. Un fallo a mitad se completa en la siguiente ejecución. No debe tocar un fichero de `export_dir` que no esté en su manifiesto.
- [x] [GWT] CA-17 — Dadas entradas escritas que el snapshot del bridge aún no tiene, Cuando se ejecutan `knowledge-sync.py --check` y `/doctor`, Entonces quedan como `pendiente`, se avisa por antigüedad y se nombra el reindexado («regenerar el índice desde `export_dir` y refrescar los lectores») sin ejecutar ningún comando del stack.
- [x] [GWT] CA-18 — Dado un snapshot con un chunk ajeno, sin vincular o con un hash distinto del manifiesto, Cuando un agente lee `kwipu` con un intent autorizado, Entonces no se llama a `POST /query` y la respuesta es local con el motivo. Con todo vinculado, la respuesta lleva `verificacion: no_verificada` y `autoridad: ninguna`.
- [x] [GWT] CA-19 — Dado `kwipu` configurado, Cuando se ejecuta `/doctor`, Entonces salen las filas bridge (mapa de `/health` de v3.3.0), carpeta escribible, indexado al día y lectura, cada una con su remedio. Sin proyecto en `projects.yaml`, imprime el bloque para pegarlo a mano y no escribe en el stack.
- [x] [GWT] CA-20 — Dados los dos falsos respondiendo conexión rechazada, 500/502/503, una respuesta no JSON, una respuesta por encima del tope y una redirección 302, Cuando se ejecutan `/doctor`, una lectura y una publicación, Entonces cada caso se clasifica como dice «Manejo de errores», ninguna redirección se sigue, nada va a dead-letter por un transitorio y el ciclo sigue con exit 0 donde lo exige.
- [x] [GWT] CA-21 — Dados los backends `kairos` (fixture), `claude-mem` y `kwipu` activos a la vez con routing distinto por categoría, Cuando se publica, Entonces cada uno recibe solo sus categorías.
- [x] [GWT] CA-26 — *(Nuevo, enmienda 2026-12-09.)* Dado `base_url` loopback y un falso con el checkout excluido, Cuando se publica, Entonces el guardado lleva `cwd`, el falso responde HTTP 200 `{success:false, skipped:true, reason:"project_excluded"}`, la entrada queda `configuracion` retenida y no se registra ningún ID. Dado `base_url` remoto con `allow_remote`, Entonces el cuerpo no lleva `cwd` y `/doctor` muestra «exclusión por checkout no comprobable en remoto». No debe enviar nunca un guardado sin `project` (el falso, que sin proyecto guarda en `claude-mem`, registra cero notas en ese proyecto). *Prueba:* worker falso con exclusión por `cwd` y proyecto por defecto `claude-mem`.
- [x] [GWT] CA-27 — *(Nuevo.)* Dada una revocación pendiente, Cuando el falso responde a `DELETE` con 400, 401, 403, 404 o 503, Entonces: 400 → permanente (defecto), 401 → `configuracion` con remedio de token, 403 → `configuracion` con remedio de Host/Origin, 404 sobre un ID del mapa → `completo`, 503 → `transitorio` conservado sin dead-letter y completado cuando el falso vuelve a 200. Dado un ID del mapa de otro `base_url` o `project`, Entonces no se envía ningún `DELETE`. Dado un 200, el informe no afirma limpieza de réplicas ni de vectores. *Prueba:* worker falso con códigos programables por ID.
- [x] [GWT] CA-28 — *(Nuevo.)* Dada una versión nueva guardada y el proceso terminado antes del `DELETE` de la anterior (falso que corta tras el commit del alta), Cuando se vuelve a ejecutar `knowledge-sync.py`, Entonces la revocación pendiente se completa sin volver a guardar la nota nueva y queda exactamente una nota vigente. *Prueba:* worker falso con corte y con timeout tras el commit.
- [x] [GWT] CA-29 — *(Nuevo.)* Dado el mapa local con una nota que el falso ya no tiene, Cuando se ejecuta `knowledge-sync.py --check`, Entonces solo se llama a `POST /api/observations/batch` (con `project`), se informa «falta en remoto» con su remedio y el falso registra **cero** `POST /api/memory/save`. *Prueba:* worker falso que cuenta guardados.
- [x] CA-22 — Los hooks siguen sin red y los tests no usan red real: `tests/test_hook_network_egress.py` en verde, y las suites nuevas pasan con un socket espía que falla ante cualquier destino que no sea el falso en loopback.
- [x] CA-23 — Funciona igual en Claude Code, Codex y OpenCode: ninguna pieza nueva tiene lógica por runtime; `python scripts/export-interop.py --check` → 0 y `python scripts/lint_plugin.py` sin errores.
- [x] CA-24 — Ningún fichero nuevo o modificado lleva rutas absolutas ni datos personales: el diff de la iniciativa filtrado por `[A-Za-z]:[\\/]`, `/home/`, `/Users/` y correos → vacío (salvo los ejemplos genéricos `<proyecto>` y `127.0.0.1`).
- [x] CA-25 — Integración real opcional: `tests/integration/claude-mem-it.py` y `tests/integration/kwipu-it.py` imprimen `<arnés>: OMITIDO …` (exit 0) sin variables, y `OK <n> comprobaciones` contra su falso en un test de CI. El resultado real, si lo hay, va a `testing/` sin tokens.

## Pruebas

- TDD con servidores falsos en proceso:
  - **Worker de claude-mem** *(ampliado en la enmienda)*: búsqueda con `type`/`format` (texto y JSON, categorías mezcladas), lote ≤ 100 IDs en orden por fecha y con IDs omitidos, guardado `.strict()` con `cwd`, deduplicación **por huella y por contenido** (con la forma de respuesta de cada una), `Idempotency-Key` ignorada, proyecto por defecto `claude-mem`, exclusión con HTTP 200 `skipped`, 413 por cuerpo > 5 MiB, `DELETE` con 400/401/403/404/503 programables, health exento de token y 503 degradado, reinicio, concurrencia y corte o timeout tras commit.
  - **Bridge de Kwipu**: `/health`, `/graph/snapshot` con indexado diferido, `/query`.
- Los `[GWT]` se traducen 1:1 a tests del repo (sin E2E de navegador).
- Suites que siguen en verde: las de kairos-memory (en especial `test_nucleo_sin_backend_concreto.py` y `test_extensibilidad_sin_mcp.py`), `tests/test_hook_network_egress.py`, `tests/test_sync_write_gate.py`, `evals/check.py`, `lint_plugin.py` y `export-interop.py --check`.
- Del código retirado se recuperan como **casos de test** los del diario de publicación, la contención de `export_dir` y la vinculación del snapshot (`git show v3.3.0:<ruta>`, solo lectura).

## Referencias

- claude-mem (proyecto público `thedotmack/claude-mem`, rama `main` consultada el 2026-12-09, release v17.3.1):
  - README: captura por hooks, worker local, 4 herramientas MCP, `<private>`, SQLite + Chroma, Apache-2.0 — https://github.com/thedotmack/claude-mem
  - Puerto `37700 + uid % 100`, `CLAUDE_MEM_WORKER_PORT`, `GET /api/health`, `/api/search`, `/api/timeline` — https://docs.claude-mem.ai/platform-integration.md y https://docs.claude-mem.ai/architecture/worker-service.md (esta última también lista `GET /health`)
  - Huella y reintentos («the worker returns the saved ID instead of creating another note») — https://docs.claude-mem.ai/vercel-ai-sdk.md
  - Verificación del código (enmienda 2026-12-09): análisis estático de claude-mem en el commit `f8e3fb9` (v17.3.1), §6 y §7.B, con citas `fichero:línea` comprobadas en un clon de solo lectura. Las citas de las decisiones enmendadas remiten a ese commit.
  - Código: `src/servers/mcp-server.ts` (esquemas, rutas que llama cada herramienta, `StdioServerTransport`, `Idempotency-Key`), `src/servers/mcp-http.ts` (Streamable HTTP loopback), `src/services/worker/http/routes/MemoryRoutes.ts:14-20,32-69` (esquema de guardado sin tope de longitud, origen, `project_excluded`, proyecto por checkout), `src/services/memory/save-memory.ts:21-50` (deduplicación por `sourceFingerprint`), `src/services/worker/http/routes/DataRoutes.ts:245,251` (lote y `DELETE /api/observation/:id`), `src/shared/local-api-token.ts` (token opcional).
- Kwipu (proyecto público `benmaster82/Kwipu`, MIT; consultado con `gh api` el 2026-12-09): anclado entonces en `01dd7d4` (commit `21092c2` de este repo); HEAD `9fee13a` (2026-10-22); `bridge/app.py` (rutas), `kwipu_mcp_server.py` (stdio, solo lectura).
- Adaptador retirado: `git show v3.3.0:skills/knowledge-services/backends/markdown_export.py` (1.804 líneas), `…/references/kwipu-adapter.md` (479), `…/scripts/kwipu-project-add.py` (674).
- `docs/roadmap/2026-11-10-plugin-audit-2/testing/retirada.md` y `tasks.md` (T-08..T-10).
- `docs/roadmap/2026-11-26-kairos-memory/`: `spec.md`, `design.md` (§4, motor y contrato de conciliación), `improvement-plan.md` (D-04, D-06), `tasks.md` (T-04, T-10, T-11, T-12, T-19, T-20, T-25).
- `docs/CONSTITUTION.md`, líneas 20, 21, 34, 36 y 37.

## Decisiones confirmadas (revisión del usuario · 2026-12-09)

1. Toda memoria externa va como adaptador por `type`; el núcleo nunca nombra un backend. **Confirmado.**
2. Kwipu se reabre como adaptador opcional: interfaz antigua, revisando actualizaciones, con la integración mejorada. Kairos sigue siendo el backend recomendado. **Confirmado.**
3. Las dos integraciones son opcionales, apagadas hasta `/setup`, multi-runtime, con hooks sin red y tests sin red real. **Confirmado.**
4. Spec **aprobada** por el usuario (2026-12-09).
5. **P-01 resuelta (usuario, 2026-12-09):** el adaptador de Kwipu se integra con el upstream público `benmaster82/Kwipu` (HEAD `9fee13a`), no con el despliegue local borrado (`kwipu-euipo-bridge` y `knowledge-services.json` quedan fuera). La prueba real se hace levantando ese upstream cuando el usuario lo decida.
6. **P-11 resuelta (usuario, 2026-12-09: «sí»):** con el worker de claude-mem en loopback, cada guardado envía `cwd` (la raíz del checkout) para que claude-mem aplique sus exclusiones por carpeta. Nunca se envía a un claude-mem remoto. E-03 queda autorizada en esos términos.

## Preguntas abiertas

| ID | Pregunta | Bloquea | Propuesta |
|---|---|---|---|
| P-01 | ¿Dónde está hoy el código de Kwipu y qué despliegue se usará? El clon local se borró. Los contenedores parados (`kwipu`, `kwipu-mcp`, `kwipu-bridge`, `kwipu-euipo-bridge`, `kwipu-frontend`) usaban piezas que no están en el upstream (`kwipu-euipo-bridge`, `knowledge-services.json`). ¿Upstream HEAD `9fee13a` o un fork propio? ¿En qué URL corre el bridge? | **Sí, la parte Kwipu** (la prueba real y el cierre; no la parte claude-mem ni el desarrollo contra el falso) | Base = interfaz de v3.3.0 contra un falso; el usuario confirma el despliegue antes de la prueba real |
| P-02 | ~~¿Tiene claude-mem un tope de texto?~~ **Resuelta (enmienda 2026-12-09)** → Supuestos | — | — |
| P-03 | ~~¿Qué nombre de proyecto usa claude-mem para este checkout?~~ **Resuelta (enmienda 2026-12-09)** → Supuestos | — | — |
| P-04 | ¿Expone kairos-memory la capa HTTP de `mcp-client.py` como función pública? | **Sí, para el diseño** | Pedirlo dentro de T-04 de kairos-memory, antes de que cierre F2 |
| P-05 | ¿Hacía falta el MCP de Kwipu? El upstream es stdio; el contenedor `kwipu-mcp` local quizá lo servía por HTTP | No | Fuera de alcance; la lectura va por el bridge |
| P-06 | El upstream arregló el vigilante de la CLI con inserciones incrementales (2026-10-22). ¿Indexa Kwipu solo la carpeta de exportación y hace innecesario el reindexado manual? | No | Si se confirma, el remedio de CA-17 pasa a «espera al vigilante»; se decide en el diseño |
| P-07 | ~~¿Tiene `DELETE /api/observation/:id` restricciones?~~ **Resuelta (enmienda 2026-12-09)** → Supuestos | — | — |
| P-08 | ~~¿Qué puerto usa el worker en Windows?~~ **Resuelta (enmienda 2026-12-09)** → Supuestos | — | — |
| P-11 | *(Nueva.)* ¿Acepta el usuario que, con el worker en loopback, cada guardado envíe a claude-mem la **ruta absoluta del checkout** (`cwd`) para que se respeten sus exclusiones? | **Sí, para implementar la parte de escritura** | Resuelta: OK del usuario (2026-12-09), solo en loopback; en remoto no se envía y `/doctor` avisa |
| P-09 | ¿Quiere el usuario los hitos del ledger en claude-mem? | No | Apagados por defecto; el usuario lo activa |
| P-10 | CA-17 de kairos-memory prohíbe nombrar los backends retirados en su diff. Si esta iniciativa se integra antes de que cierre T-23, su barrido vería `kwipu` | No | Integrar esta iniciativa después de cerrar kairos-memory; CA-17 solo afecta al diff de kairos-memory |

## Supuestos

- **Hecho técnico:** el cargador busca `<tipo>.py` y valida `^[a-z][a-z0-9-]*$` — `skills/knowledge-services/backends/__init__.py:30,66-85`. `claude-mem` y `kwipu` son nombres válidos.
- **Hecho técnico:** el cargador ya no guarda lista de retirados — `skills/knowledge-services/scripts/test_knowledge_sync.py:796-803`.
- **Hecho técnico:** el adaptador retirado no redactaba la exportación; solo la lectura cargaba `redact.py` — `git show v3.3.0:skills/knowledge-services/backends/markdown_export.py`, líneas 1685-1690 (único uso).
- **Hecho técnico** *(corregido en la enmienda)*: el MCP de Kwipu es stdio (`mcp.run()` sin transporte en `kwipu_mcp_server.py`). El de claude-mem es stdio y también Streamable HTTP solo loopback (`src/servers/mcp-http.ts:1-47`); no se usa ninguno.
- **Hecho técnico** *(ampliado)*: el worker deduplica un guardado repetido por (`project`, plataforma, `sourceFingerprint`) y devuelve `duplicate: true` con el ID — `src/services/memory/save-memory.ts:33-50`. Después deduplica **por contenido** (sesión manual por proyecto y plataforma, título y narrativa; la huella no entra) y devuelve el ID existente con otra forma de respuesta — `save-memory.ts:56-76`, `SessionStore.ts:4851-4858,4870-4874,4912-4929`.
- **Hecho técnico (P-02):** el esquema de guardado solo exige `text` no vacío, sin máximo por campo; Express rechaza con **413** todo cuerpo JSON de más de **5.242.880 bytes** antes de la ruta; el texto va a la narrativa y los 60 caracteres solo limitan el título autogenerado — `MemoryRoutes.ts:15-21`, `middleware.ts:46-48`, `worker-http-limits.ts:2-11`, `save-memory.ts:27-31,58-65`. **Consecuencia:** las 8.000 se conservan como política configurable del adaptador, medida tras redactar, más el presupuesto del cuerpo serializado.
- **Hecho técnico (P-03):** en modo de nombres por ruta, este checkout da **`custom-agents`** (raíz Git con `.git` como directorio y sin marcador `.claude-mem-project`). Un worktree puede dar `padre/hijo`, un submódulo su ruta, el modo remoto opt-in `org/repo`, y una variable de entorno tiene precedencia — `project-name.ts:269-299,345-363,386-409`. Sin `project`, ni `metadata.project`, ni `cwd`, el worker guarda en el proyecto por defecto **`claude-mem`** — `MemoryRoutes.ts:53-69`, `worker-service.ts:1036`. **Consecuencia:** `config.project` explícito, sugerido por `/setup` y contrastado por `/doctor` con `GET /api/projects?includeCheckoutPaths=true` (solo coincidencias inequívocas) — `DataRoutes.ts:648-662`.
- **Hecho técnico (P-07):** `DELETE /api/observation/:id` existe; no exige `requireLocalhost`, pero sí Host, token si está activo y la guardia global de origen. ID no canónico → **400**; solo borra filas originadas en esta instalación (`origin_device_id IS NULL`): ausencia o réplica → **404**; Sync configurado sin identidad, o fila ya reconocida por Sync con Sync no disponible → **503**. Con identidad encola un borrado replicable; si no, borra en SQLite. Tras el commit invalida contexto, emite SSE y limpia vectores en segundo plano — `Server.ts:437-443`, `middleware.ts:92-110`, `DataRoutes.ts:251-257,500-549,565-603`. **Consecuencia:** 503 transitorio que conserva la revocación; 404 solo cierra un ID del mapa de este destino; un 200 no prueba supresión global.
- **Hecho técnico (P-08):** puerto por defecto `37700 + uid % 100`; sin `uid` (Windows), `37700 + (primeros 4 bytes big-endian de SHA-256 de la ruta absoluta de la carpeta de datos, en minúsculas en Windows) % 100`; si Windows conserva el histórico 37777, se mantiene el desplazamiento 77; un puerto configurado válido prevalece — `install-port.ts:7-18,33-37,54-76,93-99`, `worker-utils.ts:409-425`. **Consecuencia:** `/setup` lo calcula como **sugerencia** sin red ni leer ajustes de claude-mem (no puede detectar el 37777 histórico ni un override del fichero de ajustes), el operador lo confirma y `/doctor` lo comprueba; los desplazamientos pueden colisionar.
- **Hecho técnico:** el código del brief no está en el upstream de Kwipu. Según la sesión kairos, la imagen local `knowledge-graphs-kwipu-bridge` (2026-11-03, `python geode_graph.py --fast`) se construyó desde un clon que ya no existe. `geode_graph.py` sí está en el upstream.
- **Supuesto:** el usuario usa claude-mem, o lo usará, en el mismo equipo que el plugin. Lo confirmaría el usuario.
- **Supuesto:** dos páginas de la doc de claude-mem difieren (`/api/health` en «platform integration», `/health` en la tabla de «worker service») según la versión; `/doctor` prueba `/api/health`. Lo confirmaría la prueba real. *(Enmienda: el código de `f8e3fb9` sirve `GET /api/health`, exento de token y con 503 por degradación — `Server.ts:535`.)*
- **Restricción de negocio:** Kairos sigue siendo el backend recomendado; estos adaptadores no cambian esa recomendación en `/setup` — decisión del usuario del 2026-12-09.
- **Incógnita:** presupuesto y plazo; los dará `evaluator`.

## Enmienda 2026-12-09 (verificación del código de claude-mem)

**Fuente.** Análisis estático de claude-mem en el commit `f8e3fb9` (v17.3.1), §6 completo y §7.B, con citas `fichero:línea`. Las citas clave (guardado, límite de cuerpo, deduplicación, `DELETE`, puerto, búsqueda y lote) se comprobaron en un clon de solo lectura sin ejecutar nada de él.

**Estado.** La spec sigue **`aprobada`**: son correcciones de contrato verificadas, no un cambio de alcance. La única excepción va marcada abajo.

**Cambios**

| # | Prioridad | Cambio | Dónde |
|---|---|---|---|
| E-01 | — | P-02, P-03, P-07 y P-08 resueltas con evidencia del código y movidas a Supuestos | Preguntas abiertas, Supuestos, Configuración |
| E-02 | P0 | Identidad única por publicación: título con `<knowledge_id> v<n>` (hitos: `#<ocurrencia>`) y comprobación `idNuevo ≠ idAnterior`, propiedad y destino antes de revocar; si no cuadra, conciliación | Decisiones (identidad, versiones), Manejo de errores, CA-07, CA-08, CA-10 |
| E-03 | P0 | Exclusiones y `cwd`: `cwd` solo en loopback; HTTP 200 con `skipped: true` = no guardado; nunca guardar sin `project` (destino por defecto `claude-mem`) | Decisiones (exclusión y `cwd`, qué se escribe), Manejo de errores, CA-06, **CA-26** |
| E-04 | P0 | Ciclo de borrado y diagnóstico real: 400/401/403/404/413/503, ID de otro destino, réplica, 200 sin prueba de limpieza global, revocación registrada al confirmar el alta | Decisiones (versiones), Manejo de errores, CA-11, **CA-27**, **CA-28** |
| E-05 | P1 | Lectura por índice y detalle: `type=observations`, `format=json`, lotes ≤ 100, asociación por ID, filtro de proyecto y de tipo | Decisiones (qué se lee), Flujo 7, CA-13 |
| E-06 | P1 | `/setup` propone puerto y proyecto sin red (sugerencia, confirmada por el operador); `/doctor` con una fila por operación (health exento de token, credencial por sonda autenticada, 401 frente a 403, 503 degradado) | Configuración, Flujo 4, CA-04, CA-14 |
| E-07 | — | No se envía `Idempotency-Key` al guardar (la garantía es la huella) ni `metadata.platformSource` | Decisiones (idempotencia), Flujo 9, CA-06, CA-07 |
| E-08 | — | `--check` no reenvía nunca: coteja con lectura por lote; el reenvío queda para entrega y `--rebuild` | Decisiones (versiones), Flujo 11, **CA-29** |
| E-09 | — | Corregida la descripción del MCP de claude-mem (también Streamable HTTP loopback, más de cuatro herramientas); no cambia la decisión de usar el worker | Decisiones (transporte), Supuestos |
| E-10 | — | Servidor falso ampliado: deduplicación por contenido, exclusión con 200, proyecto por defecto, códigos de `DELETE`, 413, reinicio, concurrencia y corte tras commit | Pruebas |

**OK del usuario recibido (2026-12-09, solo en loopback).** E-03 envía a claude-mem la **ruta absoluta del checkout** (`cwd`) en cada guardado en loopback. Es un dato nuevo que sale del plugin hacia un tercero, aunque sea local; sin él, el worker no aplica las exclusiones del usuario a nuestras notas. **P-11 resuelta** para loopback. La autorización no incluye destinos remotos.

**Revisión del esfuerzo incorporada el 10 de diciembre de 2026.** C-01 y C-02 de `evaluation.md` crecen: identidad y conciliación, matriz de `DELETE`, revocación persistente entre alta y borrado, lectura JSON por lotes con filtros, sugerencias de `/setup` y filas nuevas de `/doctor`, y un falso bastante más rico (CA-26 a CA-29 nuevos). La [evaluación revisada](evaluation.md) fundamenta el presupuesto del plan. Ya no hace falta la lectura de `deleteSyncedContent` presupuestada en C-02.

**Coste de la enmienda** (`usage-meter.py close`, medido; el bloque `generacion:` del frontmatter conserva el de la redacción original): inicio 2026-12-09T15:55:01Z, fin 2026-12-09T16:01:47Z, tokens `{ entrada: 28, salida: 29641, cache_creacion: 35925, cache_lectura: 1184463 }`, 0,93 €, 0,09 h IA.
