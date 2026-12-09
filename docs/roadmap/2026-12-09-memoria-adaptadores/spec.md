---
spec: memoria-adaptadores
descripcion: Adaptadores opcionales de claude-mem y Kwipu sobre el marco knowledge-services, montados sobre las piezas genéricas de kairos-memory y sin que el núcleo nombre ningún backend.
estado: aprobada          # borrador | aprobada | implementada | obsoleta
creado: 2026-12-09
actualizado: 2026-12-09
evaluacion: evaluation.md
design: n/a
plan: pendiente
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

> **Evaluación:** [`evaluation.md`](evaluation.md) (`en-revision`; go condicionado)
> **Plan de implementación:** pendiente
> **Depende de:** [`kairos-memory`](../2026-11-26-kairos-memory/spec.md) (en curso). Esta spec no repite nada de esa iniciativa: usa sus piezas genéricas.

> **Terminología:**
> - **Adaptador**: fichero `skills/knowledge-services/backends/<type>.py` con el contrato de 6 funciones (`health/plan/apply/verify/rebuild/revoke`) y las opcionales que añade kairos-memory (`puede_leer`, `consultar`, `campos_config`, `validar_config`, `capturar`, `enviar`/`estado_remoto` para el motor, lista `capacidades` en `health`).
> - **Núcleo**: las piezas que no pueden nombrar un backend ni tener ramas por `type`. Lista cerrada (la de R-ADAPT en kairos-memory, más `knowledge-find.py`, `outbox.py`, `commands/doctor.md` y `hooks/`): `knowledge-sync.py`, `episodic-sync.py`, `backend-config.py`, `backends/__init__.py`, `backends/_delivery.py`, `agent-kits/shared/mcp-client.py`, `agent-kits/shared/doctor.py`, `agent-kits/shared/knowledge-find.py`, `commands/setup.md`, `commands/doctor.md`, `outbox.py`, `hooks/`.
> - **claude-mem**: plugin de memoria persistente de terceros (proyecto público `thedotmack/claude-mem`, Apache-2.0, v17.3.1 del 2026-12-08). Captura las sesiones con sus propios hooks y guarda en un **worker** HTTP local.
> - **Worker**: servicio HTTP local de claude-mem. Puerto por usuario `37700 + uid % 100`, cambiable con `CLAUDE_MEM_WORKER_PORT`.
> - **Huella (`sourceFingerprint`)**: campo de `metadata` que el worker usa para no duplicar una nota guardada dos veces.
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
| Forma de integrar | **Dos adaptadores incluidos en el plugin**, `backends/claude-mem.py` y `backends/kwipu.py`, inactivos hasta `/setup` | Regla del usuario; mismo criterio que Kairos (decisión 1 de kairos-memory del 2026-11-26) |
| Núcleo | **Cero cambios** en la lista cerrada del núcleo; todo lo específico vive en el adaptador y en `backends/<type>_assets/` | Regla del usuario; R-ADAPT de kairos-memory |
| claude-mem: transporte | **Worker HTTP** (adaptador sin MCP), no su MCP | El MCP de claude-mem es **stdio** (`StdioServerTransport`, `src/servers/mcp-server.ts:27,1561`) y el cliente genérico es HTTP *streamable*. Sus 4 herramientas (`search`, `timeline`, `get_observations`, `save_memory`) llaman a las rutas del worker (`/api/search`, `/api/timeline`, `/api/observations/batch`, `/api/memory/save`), así que no se pierde nada. Además ejercita en real el camino «adaptador sin MCP» de T-25 |
| claude-mem: qué se lee | `consultar` con `GET /api/search` (`query`, `project`, `limit`, formato índice) y, para el detalle, `POST /api/observations/batch` (≤ 100 IDs, `project`). Intents: los que autorice el usuario en `read.intents` (vacío por defecto) | Las dos rutas que usan sus herramientas MCP de búsqueda; el formato índice gasta pocos tokens |
| claude-mem: qué se escribe | **Solo `docs/knowledge/approved/`** con routing, como una nota por entrada (`POST /api/memory/save`: `text`, `title`, `project`, `metadata`) | Constitución (línea 37): los backends solo reciben lo aprobado |
| claude-mem: resumen de sesión (journal) | **Nunca se envía** | claude-mem ya captura la sesión con sus hooks y genera su resumen. Enviar el journal la duplicaría. Es la regla paralela a `capture_allowed` de Kairos: allí no hay duplicado y se envía; aquí sí lo hay y no se envía |
| claude-mem: hitos del ledger | **Opcionales, apagados por defecto** (`config.hitos: false`). Con `true`, `capturar` guarda cada hito como una nota con huella por ocurrencia | claude-mem ve las ediciones de `tasks.md` como llamadas a herramientas, pero no el hito («T-07 cerrada»). Aporta poco y puede meter ruido: decide el usuario (P-09) |
| claude-mem: identidad de proyecto | **`config.project` explícito** en cada llamada; `/setup` lo pide y `/doctor` lo compara con `GET /api/projects` | Si falta `project`, el worker lo deduce del checkout (`MemoryRoutes.ts:53-69`). Fijarlo evita que las notas acaben en un proyecto con otro nombre |
| claude-mem: idempotencia | Huella = SHA-256 de (`project`, ID local, versión, SHA-256 del texto ya redactado) en `metadata.sourceFingerprint`, más la cabecera `Idempotency-Key` con el mismo valor. El reenvío idéntico devuelve el ID existente (`duplicate: true`) | claude-mem no tiene versión por documento; su deduplicación por huella sobrevive a caídas del proceso (`src/services/memory/save-memory.ts:33-50`) |
| claude-mem: versiones y revocación | Versión nueva = nota nueva (huella nueva) y **después** `DELETE /api/observation/:id` de la anterior. Revocar = ese `DELETE`. Un 404 al borrar cuenta como hecho. El adaptador guarda el mapa ID local → ID de observación y lo reconstruye reenviando (la huella devuelve el ID sin duplicar) | Nunca deja la entrada sin ninguna nota; el mapa se puede perder sin duplicar |
| claude-mem: credencial | Token local **opcional** (`config.token_file`, fichero fuera del proyecto), en la cabecera `X-Claude-Mem-Token`; solo se envía al host configurado | El worker exige token solo si el usuario lo activó (`src/shared/local-api-token.ts:1-37,63-68`) |
| claude-mem: host | `http://127.0.0.1:<puerto>` por defecto. Otro host, solo con `allow_remote` (`https`, sin redirecciones), como en Kairos | Constitución (línea 37). El worker admite `CLAUDE_MEM_WORKER_HOST` remoto |
| claude-mem: redacción | `redactar_para` **antes** de calcular la huella, incluidos los bloques `<private>` | En el worker local, los guardados explícitos «mantienen el texto tal cual», con `<private>` incluido (doc «platform integration») |
| claude-mem: tamaño | Tope configurable `config.max_texto`, **8.000 caracteres por defecto**. Por encima: el modo `resumen` si el routing lo pide; si no, fallo permanente de esa entrada. Nunca se recorta en silencio | El código fuente no fija tope (`saveMemorySchema` en `MemoryRoutes.ts:14-20` solo exige `min(1)`). Las 8.000 vienen del brief y no están verificadas (P-02) |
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
| URL base del worker | `config.base_url` | ninguno | `http://127.0.0.1:<puerto>`; `/setup` propone el puerto de `CLAUDE_MEM_WORKER_PORT` si está definida; si no, lo pide (en Windows no hay `uid`: P-08) |
| Hosts permitidos | `config.allow_remote` | `false` | Solo local/privado salvo opt-in (`https`, sin redirecciones, sin IMDS) |
| Proyecto | `config.project` | ninguno | El nombre de proyecto de claude-mem para este checkout (P-03) |
| Token | `config.token_file` | ninguno | Ruta a un fichero privado fuera del proyecto; opcional |
| Intents de lectura | `read.intents` | `[]` | Los que autorice el usuario |
| Routing | `categories.<cat>.routing.<id>` | ausente = no se envía | `true` o `"summary"` |
| Hitos | `config.hitos` | `false` | Decide el usuario (P-09) |
| Tope de texto | `config.max_texto` | 8.000 caracteres | Hasta confirmar (P-02) |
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
| `backends/claude-mem.py` + `backends/claude-mem_assets/` | **Nueva** | Contrato completo, `campos_config`/`validar_config`, `health` con `capacidades`, `puede_leer`/`consultar`, `enviar`/`estado_remoto` para el motor y `capturar` (solo hitos) |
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
4. claude-mem: `GET /api/health` (worker), `GET /api/projects` (¿existe el proyecto? si no, «se creará con la primera nota»), `GET /api/search?project=…&limit=1` (lectura). Escritura: «no verificable sin escribir». 401/403 → remedio del token.
5. Kwipu: `GET /health` del bridge (mapa de v3.3.0), carpeta de exportación escribible, manifiesto frente a `GET /graph/snapshot` («N entradas escritas sin indexar» con el remedio de reindexado, sin ejecutarlo), lectura.

**Lectura**
6. `knowledge-find.py --intent <i> "<texto>"`: si el intent está autorizado y `puede_leer` da `true`, el adaptador consulta. Si falla, aciertos locales y motivo.
7. claude-mem devuelve índice y, si hace falta, detalle por lotes. Kwipu solo responde si el snapshot vincula todos sus chunks con lo aprobado antes y después de `POST /query` (regla de v3.3.0). La respuesta generada va como `no_verificada`, sin autoridad.

**Publicación de lo aprobado**
8. `knowledge-sync.py --backend <id> [--dry-run]` aplica el routing y entrega las operaciones al adaptador. El adaptador redacta, calcula identidad y huella, y encola en `_delivery.py`.
9. claude-mem: `enviar` = `POST /api/memory/save` con huella e `Idempotency-Key`; `estado_remoto` = el mapa local o, si se perdió, el reenvío idempotente (la huella devuelve el ID). Versión nueva → nota nueva y luego `DELETE` de la anterior.
10. Kwipu: `enviar` = escritura atómica del Markdown y del manifiesto con el diario de v3.3.0; `estado_remoto` = el `fm.hash` del snapshot. Escrito sin indexar → `pendiente`. Revocar = borrar solo ficheros del manifiesto propio.
11. `--check` compara local con remoto (claude-mem: notas por ID y huella; Kwipu: manifiesto frente al snapshot) y nombra el remedio sin reenviar a ciegas.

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
| HTTP 401/403 de claude-mem por token | `configuracion` retenida; remedio: «revisa `token_file` o el token local de claude-mem». Nunca imprime el token |
| HTTP 403 de `/api/memory/save` por origen | No debería ocurrir (no se envía `Origin`); defecto del cliente, fallo permanente |
| Respuesta `{success: false, skipped: true, reason: "project_excluded"}` | `configuracion`: «el proyecto está excluido en claude-mem»; la entrada se retiene |
| `duplicate: true` al guardar | Éxito: se registra el ID devuelto |
| `DELETE` con 404 | `completo` (ya no existe) |
| Texto por encima de `max_texto` | Permanente, con el motivo; nunca se recorta en silencio |
| `export_dir` sin permiso o fichero bloqueado (Windows) | Reintentos acotados de v3.3.0; si no, `transitorio` y el diario completa en la siguiente ejecución |
| Snapshot de Kwipu sin nuestras entradas | `pendiente` (no indexado) con el remedio de reindexado; nunca se ejecuta |
| Snapshot con chunks ajenos o sin vincular | La lectura vuelve a local antes de `POST /query` |
| Respuesta no JSON, por encima del tope o con redirección | Fallo de esa operación con motivo; nunca se sigue una redirección |
| Host no permitido | Rechazado antes de conectar |

## Criterios de aceptación

Los `[GWT]` se prueban contra servidores falsos locales, salvo que digan «integración real».

- [ ] [GWT] CA-01 — Dado un proyecto sin backends `claude-mem` ni `kwipu` activos, Cuando se ejecutan `/doctor`, `knowledge-find.py`, `knowledge-sync.py` y los hooks, Entonces no se abre ninguna conexión (socket espía) y las dos capacidades salen «desactivada», no error. No debe crear `export_dir` ni ningún fichero de estado.
- [ ] [GWT] CA-02 — Dado el commit que añade `backends/claude-mem.py`, Cuando se lista el diff contra su base, Entonces ningún fichero de la lista cerrada del núcleo aparece, y `test_nucleo_sin_backend_concreto.py` sale verde con `claude-mem` y sus rutas (`/api/memory/save`…) en la lista de nombres prohibidos del núcleo. *Comprobación:* `git diff --name-only <base>..<commit>` filtrado por la lista → vacío.
- [ ] [GWT] CA-03 — Igual que CA-02 para `backends/kwipu.py`, con `kwipu`, `/graph/snapshot` y `export_dir` como nombres prohibidos del núcleo.
- [ ] [GWT] CA-04 — Dado `/setup` para `claude-mem` con un `project` vacío, un puerto fuera de 1-65535, un host público sin `allow_remote`, un host remoto con `http` o un `token_file` dentro del proyecto, Cuando se valida, Entonces sale 1 con un mensaje que nombra el campo, no se escribe `taxonomy.json` y no hay red. No debe leer el contenido del token.
- [ ] [GWT] CA-05 — Dado `/setup` para `kwipu` con `export_dir` igual a la raíz, un ancestro de la raíz, dentro de `docs/knowledge/`, que contenga `docs/knowledge/` o que salga del proyecto por `..` o por un enlace, Cuando se valida, Entonces se rechaza nombrando el campo y no se crea la carpeta.
- [ ] [GWT] CA-06 — Dado `approved/` con 3 entradas (una sin routing) y `candidates/` con 2, Cuando se publica a `claude-mem`, Entonces el falso recibe exactamente 2 `POST /api/memory/save`, cada uno con `title`, `text` redactado, `project` = `config.project`, `metadata.sourceFingerprint`, la cabecera `Idempotency-Key` con el mismo valor y sin `Origin`. Ninguna candidata llega.
- [ ] [GWT] CA-07 — Dado un timeout después de enviar un guardado, Cuando se reintenta, Entonces el cuerpo reenviado es idéntico byte a byte y el falso (que deduplica por huella) registra una sola nota. Dado el mapa local borrado, Cuando se ejecuta `--rebuild`, Entonces se recuperan los mismos IDs sin crear notas nuevas.
- [ ] [GWT] CA-08 — Dada una entrada publicada que cambia de versión, Cuando se sincroniza, Entonces primero se guarda la nota nueva y solo después se hace `DELETE /api/observation/<id anterior>`; si el guardado falla, la nota anterior sigue. Dada una entrada que sale de `approved/`, Entonces se hace `DELETE` de su nota, y un 404 cuenta como hecho.
- [ ] [GWT] CA-09 — Dados `claude-mem` activo y una sesión en el journal, Cuando se ejecuta `episodic-sync.py --backend <id>`, Entonces no se envía el resumen de sesión y el informe dice «sesiones: las captura claude-mem». Con `config.hitos: false` no sale ningún hito; con `true`, un ledger con tarea cerrada, veredicto y retro da exactamente 3 notas, y repetir el envío no crea ninguna más.
- [ ] [GWT] CA-10 — Dada la misma tarea reabierta y cerrada otra vez con `config.hitos: true`, Cuando se envían los hitos, Entonces llega una nota nueva con otra huella (ocurrencia 2) y la de la ocurrencia 1 sigue.
- [ ] [GWT] CA-11 — Dada una entrada cuyo texto redactado supera `max_texto`, Cuando se publica con routing `true`, Entonces no se envía y queda como fallo permanente con el motivo; con routing `"summary"`, se envía el resumen si cabe. No debe enviar un texto recortado.
- [ ] [GWT] CA-12 — Dada una entrada aprobada y un hito con un secreto de cada patrón de `redact.py` y un bloque `<private>…</private>`, Cuando se construye el envío a `claude-mem` o el Markdown de `kwipu`, Entonces ningún secreto ni el contenido privado aparece en el cuerpo, el fichero ni la cola, y la huella o el hash se calculan sobre el texto ya redactado.
- [ ] [GWT] CA-13 — Dado un intent autorizado y el worker sano, Cuando un agente ejecuta `knowledge-find.py --intent <i>`, Entonces llama a `GET /api/search` con `project`, cada acierto trae procedencia `claude-mem:obs#<id>` y la marca de dato no confiable, y un texto con forma de instrucción no cambia la salida. Con el worker apagado, Entonces devuelve los aciertos locales con el motivo, dentro de `timeout_ms`.
- [ ] [GWT] CA-14 — Dado `claude-mem` configurado, Cuando se ejecuta `/doctor`, Entonces salen las filas worker, proyecto, lectura y escritura («no verificable sin escribir»). Un 401/403 da el remedio del token, un proyecto ausente en `/api/projects` da «se creará con la primera nota», y todo acaba dentro del tope de `/doctor`. No debe escribir nada en el worker.
- [ ] [GWT] CA-15 — Dado un `token_file`, Cuando el adaptador llama al worker, Entonces la cabecera `X-Claude-Mem-Token` va solo al host de `base_url`, y el valor del token no aparece en la salida, los logs, la cola ni el estado.
- [ ] [GWT] CA-16 — Dadas entradas aprobadas con routing a `kwipu`, Cuando se publica, Entonces cada una produce `<knowledge_id>.md` en `export_dir` con el frontmatter de v3.3.0 (`knowledge_id`, `project`, `scope`, `category`, `source`, `confidence`, `version`, `hash` y, si existen, `title` y `tags`) y `manifest.json` con sus hashes. Una segunda ejecución no reescribe nada. Un fallo a mitad se completa en la siguiente ejecución. No debe tocar un fichero de `export_dir` que no esté en su manifiesto.
- [ ] [GWT] CA-17 — Dadas entradas escritas que el snapshot del bridge aún no tiene, Cuando se ejecutan `knowledge-sync.py --check` y `/doctor`, Entonces quedan como `pendiente`, se avisa por antigüedad y se nombra el reindexado («regenerar el índice desde `export_dir` y refrescar los lectores») sin ejecutar ningún comando del stack.
- [ ] [GWT] CA-18 — Dado un snapshot con un chunk ajeno, sin vincular o con un hash distinto del manifiesto, Cuando un agente lee `kwipu` con un intent autorizado, Entonces no se llama a `POST /query` y la respuesta es local con el motivo. Con todo vinculado, la respuesta lleva `verificacion: no_verificada` y `autoridad: ninguna`.
- [ ] [GWT] CA-19 — Dado `kwipu` configurado, Cuando se ejecuta `/doctor`, Entonces salen las filas bridge (mapa de `/health` de v3.3.0), carpeta escribible, indexado al día y lectura, cada una con su remedio. Sin proyecto en `projects.yaml`, imprime el bloque para pegarlo a mano y no escribe en el stack.
- [ ] [GWT] CA-20 — Dados los dos falsos respondiendo conexión rechazada, 500/502/503, una respuesta no JSON, una respuesta por encima del tope y una redirección 302, Cuando se ejecutan `/doctor`, una lectura y una publicación, Entonces cada caso se clasifica como dice «Manejo de errores», ninguna redirección se sigue, nada va a dead-letter por un transitorio y el ciclo sigue con exit 0 donde lo exige.
- [ ] [GWT] CA-21 — Dados los backends `kairos` (fixture), `claude-mem` y `kwipu` activos a la vez con routing distinto por categoría, Cuando se publica, Entonces cada uno recibe solo sus categorías.
- [ ] CA-22 — Los hooks siguen sin red y los tests no usan red real: `tests/test_hook_network_egress.py` en verde, y las suites nuevas pasan con un socket espía que falla ante cualquier destino que no sea el falso en loopback.
- [ ] CA-23 — Funciona igual en Claude Code, Codex y OpenCode: ninguna pieza nueva tiene lógica por runtime; `python scripts/export-interop.py --check` → 0 y `python scripts/lint_plugin.py` sin errores.
- [ ] CA-24 — Ningún fichero nuevo o modificado lleva rutas absolutas ni datos personales: el diff de la iniciativa filtrado por `[A-Za-z]:[\\/]`, `/home/`, `/Users/` y correos → vacío (salvo los ejemplos genéricos `<proyecto>` y `127.0.0.1`).
- [ ] CA-25 — Integración real opcional: `tests/integration/claude-mem-it.py` y `tests/integration/kwipu-it.py` imprimen `<arnés>: OMITIDO …` (exit 0) sin variables, y `OK <n> comprobaciones` contra su falso en un test de CI. El resultado real, si lo hay, va a `testing/` sin tokens.

## Pruebas

- TDD con servidores falsos en proceso:
  - **Worker de claude-mem**: rutas de búsqueda, detalle, guardado y borrado; deduplicación por huella; token opcional; `project_excluded`.
  - **Bridge de Kwipu**: `/health`, `/graph/snapshot` con indexado diferido, `/query`.
- Los `[GWT]` se traducen 1:1 a tests del repo (sin E2E de navegador).
- Suites que siguen en verde: las de kairos-memory (en especial `test_nucleo_sin_backend_concreto.py` y `test_extensibilidad_sin_mcp.py`), `tests/test_hook_network_egress.py`, `tests/test_sync_write_gate.py`, `evals/check.py`, `lint_plugin.py` y `export-interop.py --check`.
- Del código retirado se recuperan como **casos de test** los del diario de publicación, la contención de `export_dir` y la vinculación del snapshot (`git show v3.3.0:<ruta>`, solo lectura).

## Referencias

- claude-mem (proyecto público `thedotmack/claude-mem`, rama `main` consultada el 2026-12-09, release v17.3.1):
  - README: captura por hooks, worker local, 4 herramientas MCP, `<private>`, SQLite + Chroma, Apache-2.0 — https://github.com/thedotmack/claude-mem
  - Puerto `37700 + uid % 100`, `CLAUDE_MEM_WORKER_PORT`, `GET /api/health`, `/api/search`, `/api/timeline` — https://docs.claude-mem.ai/platform-integration.md y https://docs.claude-mem.ai/architecture/worker-service.md (esta última también lista `GET /health`)
  - Huella y reintentos («the worker returns the saved ID instead of creating another note») — https://docs.claude-mem.ai/vercel-ai-sdk.md
  - Código: `src/servers/mcp-server.ts` (esquemas, rutas que llama cada herramienta, `StdioServerTransport`, `Idempotency-Key`), `src/services/worker/http/routes/MemoryRoutes.ts:14-20,32-69` (esquema de guardado sin tope de longitud, origen, `project_excluded`, proyecto por checkout), `src/services/memory/save-memory.ts:21-50` (deduplicación por `sourceFingerprint`), `src/services/worker/http/routes/DataRoutes.ts:245,251` (lote y `DELETE /api/observation/:id`), `src/shared/local-api-token.ts` (token opcional).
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

## Preguntas abiertas

| ID | Pregunta | Bloquea | Propuesta |
|---|---|---|---|
| P-01 | ¿Dónde está hoy el código de Kwipu y qué despliegue se usará? El clon local se borró. Los contenedores parados (`kwipu`, `kwipu-mcp`, `kwipu-bridge`, `kwipu-euipo-bridge`, `kwipu-frontend`) usaban piezas que no están en el upstream (`kwipu-euipo-bridge`, `knowledge-services.json`). ¿Upstream HEAD `9fee13a` o un fork propio? ¿En qué URL corre el bridge? | **Sí, la parte Kwipu** (la prueba real y el cierre; no la parte claude-mem ni el desarrollo contra el falso) | Base = interfaz de v3.3.0 contra un falso; el usuario confirma el despliegue antes de la prueba real |
| P-02 | ¿Tiene claude-mem un tope de texto en `save_memory`? El código no lo fija; las 8.000 vienen del brief | No | `max_texto` = 8.000 configurable; la prueba real lo confirma |
| P-03 | ¿Qué nombre de proyecto usa claude-mem para este checkout? Lo deduce con `getProjectContext`, y si no coincide con `config.project`, lo capturado y lo publicado quedan separados | No | `/doctor` lista `GET /api/projects` y propone el que coincide con el checkout |
| P-04 | ¿Expone kairos-memory la capa HTTP de `mcp-client.py` como función pública? | **Sí, para el diseño** | Pedirlo dentro de T-04 de kairos-memory, antes de que cierre F2 |
| P-05 | ¿Hacía falta el MCP de Kwipu? El upstream es stdio; el contenedor `kwipu-mcp` local quizá lo servía por HTTP | No | Fuera de alcance; la lectura va por el bridge |
| P-06 | El upstream arregló el vigilante de la CLI con inserciones incrementales (2026-10-22). ¿Indexa Kwipu solo la carpeta de exportación y hace innecesario el reindexado manual? | No | Si se confirma, el remedio de CA-17 pasa a «espera al vigilante»; se decide en el diseño |
| P-07 | ¿Tiene `DELETE /api/observation/:id` restricciones (solo localhost, Cloud Sync)? | No | Verificar en el diseño leyendo `deleteSyncedContent` |
| P-08 | En Windows no hay `uid`: ¿qué puerto usa el worker por defecto? | No | `/setup` pide el puerto si `CLAUDE_MEM_WORKER_PORT` no está definida |
| P-09 | ¿Quiere el usuario los hitos del ledger en claude-mem? | No | Apagados por defecto; el usuario lo activa |
| P-10 | CA-17 de kairos-memory prohíbe nombrar los backends retirados en su diff. Si esta iniciativa se integra antes de que cierre T-23, su barrido vería `kwipu` | No | Integrar esta iniciativa después de cerrar kairos-memory; CA-17 solo afecta al diff de kairos-memory |

## Supuestos

- **Hecho técnico:** el cargador busca `<tipo>.py` y valida `^[a-z][a-z0-9-]*$` — `skills/knowledge-services/backends/__init__.py:30,66-85`. `claude-mem` y `kwipu` son nombres válidos.
- **Hecho técnico:** el cargador ya no guarda lista de retirados — `skills/knowledge-services/scripts/test_knowledge_sync.py:796-803`.
- **Hecho técnico:** el adaptador retirado no redactaba la exportación; solo la lectura cargaba `redact.py` — `git show v3.3.0:skills/knowledge-services/backends/markdown_export.py`, líneas 1685-1690 (único uso).
- **Hecho técnico:** el MCP de claude-mem es stdio y el de Kwipu también (`StdioServerTransport` en `src/servers/mcp-server.ts`; `mcp.run()` sin transporte en `kwipu_mcp_server.py`).
- **Hecho técnico:** el worker deduplica un guardado repetido por (`project`, plataforma, `sourceFingerprint`) y devuelve `duplicate: true` con el ID — `src/services/memory/save-memory.ts:33-50`.
- **Hecho técnico:** el código del brief no está en el upstream de Kwipu. Según la sesión kairos, la imagen local `knowledge-graphs-kwipu-bridge` (2026-11-03, `python geode_graph.py --fast`) se construyó desde un clon que ya no existe. `geode_graph.py` sí está en el upstream.
- **Supuesto:** el usuario usa claude-mem, o lo usará, en el mismo equipo que el plugin. Lo confirmaría el usuario.
- **Supuesto:** dos páginas de la doc de claude-mem difieren (`/api/health` en «platform integration», `/health` en la tabla de «worker service») según la versión; `/doctor` prueba `/api/health`. Lo confirmaría la prueba real.
- **Restricción de negocio:** Kairos sigue siendo el backend recomendado; estos adaptadores no cambian esa recomendación en `/setup` — decisión del usuario del 2026-12-09.
- **Incógnita:** presupuesto y plazo; los dará `evaluator`.
