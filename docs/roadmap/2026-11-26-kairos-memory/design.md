---
design: "kairos-memory"
titulo: "Kairos como memoria opcional de los agentes"
estado: aprobado              # borrador | aprobado | obsoleto
creado: "2026-11-26"
actualizado: "2026-12-09"
spec: spec.md                 # enlace hacia atrás (misma carpeta)
evaluacion: "evaluation.md"
plan: improvement-plan.md     # creado por planner el 2026-12-09
adr: "docs/knowledge/candidates/pending/2026-11-26-kairos-memory-motor-de-entrega.md"  # propuesta; sha256 1c811f6db71b5f5a053e867426d7dd75510f4638d7a7a6e0955e83af5828ac9f (handoff a knowledge-curator)
opcion_elegida: "O2"          # variante del usuario: O2 + motor de entrega reutilizable (2026-11-26)
generacion:                   # suma de tres ventanas (win-391a0d47…, win-70328992…, win-47652e66…)
  inicio: 2026-11-26T13:44:44Z
  fin: 2026-11-26T14:23:08Z
  fuente: medido
  fuente_id: src-d2ceb5c719af848b4c213bb2d521d0f003976923acb613d7512912ccbeb6a09e
  ventana_id: win-47652e664e7344aea02c1b44e13ba6b9
  revision_medicion: 1
  medicion_persistida: true
  tokens_reales: { entrada: 128, salida: 70185, cache_creacion: 185000, cache_lectura: 10795898 }
  eur: 4.14
  horas_ia: 0.48
  duracion: 29m
  ratio_usado: 531798.5
---

# Diseño — Kairos como memoria opcional de los agentes

> **Spec:** [`spec.md`](spec.md) (`aprobada`, 29 criterios) · **Evaluación:** [`evaluation.md`](evaluation.md) (`completado`, go del usuario 2026-11-26) · **Plan:** [`improvement-plan.md`](improvement-plan.md) · **ADR:** [propuesta en curación](../../knowledge/candidates/pending/2026-11-26-kairos-memory-motor-de-entrega.md)

| | |
|---|---|
| **Estado** | aprobado |
| **Opción elegida** | O2 (variante) — colas sobre `outbox.py` con conciliación remota, y motor de entrega reutilizable en `skills/knowledge-services/backends/_delivery.py` |
| **Validada por el usuario** | 2026-11-26 (vía orquestador: `variante: O2 + motor de entrega reutilizable`) |

## 1. Contexto y restricciones

La spec pide un cliente MCP genérico sin dependencias, el adaptador `kairos` incluido y apagado hasta
`/setup`, publicación idempotente de `approved/`, envío de journal e hitos con dos colas separadas,
redacción previa con marcador `[REDACTADO]` solo para Kairos y diagnóstico por capacidad. Los criterios
que más condicionan el diseño son CA-04 (reencolar sin dead-letter), CA-07 y CA-13 (entrega incierta:
conciliar antes de reenviar el cuerpo entero guardado), CA-14 (ocurrencias de hitos), CA-16 (otro MCP sin
tocar el núcleo) y CA-19/CA-29 (redacción).

Lo que hay hoy en el repo (recon del 2026-11-26):

- `agent-kits/shared/outbox.py` (982 líneas): cola por *envelope* con `outbox/ processing/ done/ dead-letter/`,
  `escribir` idempotente por clave, `reencolar_o_dead_letter` (dead-letter tras `MAX_INTENTOS = 3`, backoff
  `BACKOFF_S × intento`) y **`ceder_paso(item, cortesia_s)`**, que reencola **sin tocar `.intentos`** y con
  plazo explícito (acotado al leer por `BACKOFF_MAX_S = 3600`). Consumidores: `journal.py` (captura de
  `SessionEnd` y `replay`) y `knowledge-sync.py`.
- `skills/knowledge-services/scripts/knowledge-sync.py`: escribe **un envelope por corrida** con `ops`; al drenar
  **re-planifica** con las entradas actuales («la cola es señal de reintento, no consentimiento de
  publicación»); llama `apply(ops)` siempre en la corrida fresca; si `apply` lanza, usa
  `reencolar_o_dead_letter`. El contrato de `backends/README.md` exige que el **adaptador lleve su propio
  diario** para completar lo pendiente.
- `agent-kits/shared/redact.py`: `redactar()` conserva el prefijo (`Bearer `, `token=`) y usa
  `[secreto redactado]`. El bloque `--8<-- redact` está **replicado literal** en `journal.py` como copia
  declarada (`copias.json`, unidad `redact_redactar`, ADR-016 `aceptada`, test byte a byte): es el
  «duplicado de 239 líneas» que señala la evaluación. `anonimizar()` ya vive **fuera** del bloque.
- Aprobación del curator: `agent-kits/shared/knowledge-curation.py` deja un recibo por decisión en
  `docs/knowledge/candidates/.curation/receipts/<operation_id>.json` con `operation_id` (SHA-256),
  `source`, `target` (ruta en `approved/`) y `target_sha256`. Ese es el «ID de decisión» que pide la spec.
- Hitos: `agent-kits/shared/ledger-write.py` es quien mueve los estados del ledger (también desde
  `usage-meter close`); su `_emit` solo alimenta `agent-activity-store.py`, que es opt-in y un anillo con
  poda (no sirve como fuente durable). Las revisiones antiguas se archivan fuera de `tasks.md`
  (`execution-history.md`).
- Esquemas de Kairos (`session-summary.v1`, `observation.v1`): solo usan `type`, `const`, `enum`,
  `required`, `properties`, `additionalProperties`, `minLength`, `maxLength`, `maxItems`, `items` y
  `uniqueItems`.

**Restricciones que fijan el espacio de soluciones**

- Constitución: solo stdlib (`docs/CONSTITUTION.md:21`), hooks sin red (`:20`), todo texto enviado pasa por
  `redact.py` (`:34`), red opt-in y local/privada por defecto, solo lo aprobado (`:37`). No se edita.
- Spec: el adaptador va en el plugin, el núcleo no nombra Kairos, `knowledge-sync.py` «sin cambios de
  núcleo», dos colas «sobre `outbox.py`», ningún nombre de los backends retirados (CA-17), multi-runtime
  sin lógica por runtime (CA-18).
- ADR-016 (`aceptada`): cualquier cambio dentro del bloque replicado de `redact.py` obliga a cambiar la
  copia de `journal.py`. ADR-018 (`aceptada`) punto 2 dice «no hay `project_id`» como frontera del plugin;
  el `project_id` de Kairos es configuración del backend, como el `group_id` que el mismo ADR permite. No se
  reabre.
- Evaluación: arrancar tras fusionar plugin-audit-2; `doctor.py` y `knowledge-find.py` son hotspots
  (cambios acotados a una función).

**Invariantes, propiedad de los datos y estados:** (1) El Markdown local y `tasks.md` son la autoridad;
Kairos es una proyección. (2) Cada cuerpo enviado se redacta y serializa **una vez**, antes de encolar, y
no cambia después (dueño: quien lo encola). (3) Kairos es el dueño del estado remoto: ante cualquier duda
local se pregunta (`document_status`/`event_status`) antes de reenviar. (4) Una identidad
(`document_id@versión#operación` o `event_id`) nunca se reenvía con otro cuerpo; una edición local de una
versión aún sin confirmar se encola como versión siguiente y nunca sustituye el cuerpo encolado. (5) Las
transiciones de un registro son `pendiente → enviado → {completo | pendiente de trabajos → completo |
terminal | incierto → conciliado}`, con `transitorio → pendiente (aplazado, sin tope)` y `permanente →
dead-letter con causa`; `terminal → pendiente` y `dead-letter → pendiente` solo por orden explícita del
usuario (`reintentar_dead_letter`). (6) Conciliar y escribir usan la **misma clave** (la de escritura, que
incluye `read`). La tabla completa está en el apartado 4, «Contrato de conciliación».

## 2. Opciones (2-3)

Las tres opciones comparten siete piezas que no admiten una alternativa razonable distinta (se explican
en el apartado 4): cliente en `agent-kits/shared/mcp-client.py` con la tabla de errores de Kairos fuera
del cliente, redacción por destino fuera del bloque replicado, validador de esquemas propio, evidencia
desde los recibos del curator y orden manual sin comando nuevo. Lo que cambia entre opciones es **dónde
vive la máquina de estados de entrega**, cuánto se toca el núcleo y de dónde salen los hitos.

### O1 — Máquina de entrega genérica en el núcleo

`outbox.py` gana estados de entrega persistidos (`enviado`, `incierto`, `aceptado`, `terminal`) con un
sidecar mutable por registro y una clase «transitorio sin tope». `knowledge-sync.py` pasa de un envelope
por corrida a **un registro por operación** y gana un modo `--episodic`. El contrato de adaptador añade
funciones opcionales `enviar(registro, cfg)` y `estado_remoto(registro, cfg)`; el núcleo conduce la
conciliación para cualquier backend. Hitos: `ledger-write.py` añade cada transición a un registro local
append-only. Orden manual: `knowledge-sync.py --episodic`.

| Criterio | Valoración |
|---|---|
| Complejidad | Alta: rediseña la cola compartida y el bucle de `knowledge-sync.py`, que hoy re-planifica a propósito en vez de reenviar cuerpos |
| Riesgo | Alto: cambia el contrato de `outbox.py` con dos consumidores vivos (`journal.py` en `SessionEnd`, `knowledge-sync.py`); es la familia de defectos de LES-016 (5 de 6 Critical en `session-end-durable-capture`); contradice «sin cambios de núcleo» de la spec |
| Coste relativo | L |
| Reversibilidad | Baja: deshacerla exige revertir el contrato de la cola y del núcleo de sync con sus suites |

### O2 — Colas propias del adaptador sobre `outbox.py`, conciliación remota primero

`outbox.py` y `knowledge-sync.py` **no cambian de semántica**. El adaptador `kairos` mantiene sus dos colas
con las primitivas existentes en `.claude/knowledge-services/_delivery/<backend>/{documental,episodica}/`:
una entrada por identidad (`document_id@versión`, `event_id`), con el cuerpo completo ya redactado e
inmutable. No hay fase local mutable: **cada vez que reclama un registro, consulta primero** el estado
remoto y decide (`ausente` → enviar; versión y hash iguales con trabajos pendientes → aplazar; `complete`
→ `completar` con recibo; `failed`/`superseded` → `completar` con recibo terminal). Transitorio y
`retry_after` → `ceder_paso` con el plazo (sin tocar intentos: nunca dead-letter); permanente →
`dead_letter` con causa. `apply(ops)` encola y drena, no lanza por fallos transitorios (el envelope de
`knowledge-sync.py` se completa); lanza solo por error de configuración, ya persistidos los registros.
Envío episódico: script genérico nuevo `skills/knowledge-services/scripts/episodic-sync.py` que reúne
episodios neutros (sesiones del journal y hitos) y llama a la función opcional nueva
`capturar(episodios, cfg)` del adaptador. Hitos: registro append-only que escribe `ledger-write.py` en su
carpeta de estado ya ignorada por git.

| Criterio | Valoración |
|---|---|
| Complejidad | Media: la lógica fina vive en el adaptador; las colas y el núcleo se reutilizan tal cual |
| Riesgo | Medio: un `document_status`/`event_status` extra por registro reclamado; `ceder_paso` se usa con un sentido más amplio que su docstring; `ledger-write.py` es compartido |
| Coste relativo | M |
| Reversibilidad | Alta: todo lo nuevo está aislado (adaptador, script, cliente, assets); quitarlo deja intactos cola y núcleo |

### O3 — Almacén de entregas nuevo con estado local explícito

Un módulo nuevo `agent-kits/shared/delivery-store.py`, sin `outbox.py`, guarda un registro JSON por
identidad con todos los campos que pide `docs/integration.md` de Kairos (operación, proyecto, identidad,
versión, hash, fase de entrega, recibo remoto), con escritura por CAS y los cierres de `local-state.py`. La
fase local decide si hay que conciliar. Hitos: se derivan **en el momento del envío** del `tasks.md`
actual, comparando con el último estado visto guardado en el almacén. Mismo script episódico y misma
función `capturar` que O2.

| Criterio | Valoración |
|---|---|
| Complejidad | Alta: reimplementa la durabilidad (atomicidad, fsync, reclamación, huérfanos) que `outbox.py` ya cerró en más de 50 gaps |
| Riesgo | Alto: reabre la decisión técnica «dos colas sobre `outbox.py`»; los hitos por instantánea pierden una reapertura y cierre ocurridos entre dos envíos y los veredictos ya archivados |
| Coste relativo | L |
| Reversibilidad | Media: el almacén es nuevo y aislado, pero su formato queda en disco de los proyectos consumidores |

### O2 (variante del usuario) — O2 con motor de entrega reutilizable

Igual que O2 (`outbox.py` y `knowledge-sync.py` sin cambios, dos colas del adaptador sobre `outbox.py`,
conciliación remota primero), pero la máquina de entrega **no vive dentro de `kairos.py`**: vive en un
módulo genérico de la skill, `skills/knowledge-services/backends/_delivery.py`, que cualquier adaptador
usa aportando `enviar(registro, cfg)`, `estado_remoto(registro, cfg)` y su clasificación de errores. Es el
contrato que proponía O1, pero como librería opcional fuera del núcleo. `kairos.py` es el primer
consumidor; un segundo consumidor falso en los tests demuestra la reutilización.

| Criterio | Valoración |
|---|---|
| Complejidad | Media: la misma lógica que O2 con una frontera explícita entre motor y adaptador |
| Riesgo | Medio: el motor pasa a ser un contrato de librería con varios consumidores futuros; se mitiga con su suite propia y el consumidor falso |
| Coste relativo | M (algo más que O2 por la frontera y el segundo consumidor de test) |
| Reversibilidad | Alta: nada del núcleo depende del motor; un adaptador puede no usarlo |

## 3. Criterios de decisión

1. **No romper contratos compartidos** (pesa más): `outbox.py` y `knowledge-sync.py` tienen consumidores
   vivos y un historial de Critical en colas durables (LES-016). La spec ya fija «sin cambios de núcleo».
2. **Corrección de la entrega incierta** (CA-07, CA-13, CA-26): el estado que decide un reenvío debe ser el
   del servidor, no una fase local que se puede perder o desincronizar.
3. **Reversibilidad**: Kairos está a mitad de tres hitos sin fecha; lo que se construya debe poder
   cambiarse sin tocar el núcleo.
4. **Coste** frente a la evaluación (C-03 y C-04 son la mitad del esfuerzo).
5. **Extensibilidad a otro MCP** (CA-16): necesaria. El usuario la sube de peso el 2026-11-26: un backend
   nuevo (p. ej. otro servidor de memoria por MCP) debe reutilizar también la entrega, no solo el cliente,
   sin que el núcleo la conduzca.

## 4. Recomendación · opción elegida y por qué

**Recomendación del arquitecto:** O2 — cumple «sin cambios de núcleo» y «dos colas sobre `outbox.py`» sin
ampliar el contrato de la cola, y conciliar con el servidor antes de cada envío resuelve la entrega
incierta con la fuente de verdad remota (criterios 1 y 2) con el menor coste y la mayor reversibilidad
(criterios 3 y 4).

**O2 (variante del usuario) — O2 con motor de entrega reutilizable.** Se elige porque conserva intactos
`outbox.py` y `knowledge-sync.py` (criterio 1), decide cada reenvío con el estado del servidor
(criterio 2), queda aislada y reversible (criterio 3), cuesta como O2 (criterio 4) y cumple el criterio 5
reforzado: un backend nuevo solo escribe `enviar`, `estado_remoto` y su tabla de errores.

**Motor de entrega `skills/knowledge-services/backends/_delivery.py`:**

- **Ubicación.** Junto al contrato de adaptadores, porque solo lo usan adaptadores de esta skill (regla
  «compartido vs privado»): no va en `agent-kits/shared/`, que no debe conocer el contrato de adaptador,
  ni en `scripts/`, que guarda CLIs. El guion bajo inicial es deliberado: `_TIPO_VALIDO_RE`
  (`^[a-z][a-z0-9-]*$`) nunca produce un nombre que empiece por `_`, así que el cargador jamás lo
  confunde con un adaptador (un `delivery.py` sería cargable como `type: "delivery"`). `kairos.py` lo
  carga por ruta relativa; un adaptador de `--backends-dir` lo localiza con la regla 5 y lo carga por ruta.
- **Contrato del consumidor.** `enviar(registro, cfg)` y `estado_remoto(registro, cfg)` devuelven un
  resultado tipado: `completo(recibo)`, `pendiente(plazo)`, `ausente`, `terminal(recibo, error_code)`,
  `transitorio(retry_after)`, `permanente(causa)`, `configuracion(causa)` o `incierto`. La tabla de errores
  del backend (para Kairos, `kairos_assets/errores.json`) la aplica el consumidor, que distingue si el
  fallo llegó **antes o después** de que la escritura pudiera entrar; el motor nunca lee un mensaje de
  error. Cada registro declara su `grupo` (p. ej. `document_id`), su `orden` (versión) y su `operacion`
  (`publish`/`revoke`); la clave de cola es `<id>@v<versión>#<operación>`.
- **Qué hace el motor.** `encolar(cola, clave, cuerpo)` idempotente por identidad con cuerpo inmutable;
  `drenar(cola, consumidor, cfg, reloj, max_registros, max_segundos)` reclama **solo la menor versión
  pendiente de cada `grupo`**, llama primero `estado_remoto` y aplica las reglas M1-M8 del apartado
  «Contrato de conciliación»: `ausente` → `enviar`; `pendiente`, `incierto` y `transitorio` →
  `ceder_paso` con el plazo o con su backoff propio (sin dead-letter); `permanente` → `dead_letter` con
  causa; `completo` y `terminal` → `completar` con recibo; `configuracion` → `ceder_paso` (retenido) y fin
  del drenaje con informe. Mantiene el contexto de acceso por (huella de la clave, `project_id`) con
  invalidación (M5). Reloj inyectable para CA-15 y CA-28.
- **Qué no hace.** No redacta ni serializa: recibe el cuerpo ya preparado. No conoce MCP ni Kairos. No
  toca `knowledge-sync.py`, `backends/__init__.py` ni `outbox.py`.

**Contrato de conciliación (validación de la sesión kairos, 2026-11-26).** La sesión kairos validó
`design.md@d10d2d5` contra Kairos 0.4.1: el servidor confirma la escritura antes de responder y sus locks
por documento y por evento, junto con la idempotencia por hash, impiden que un reenvío idéntico
duplique. Con estas precisiones, la opción no cambia: son el contrato de `estado_remoto` y del motor.

*Clave.* `estado_remoto` usa **la misma clave que `enviar`**: la de escritura, con `read`.
`event_status` con proyecto exige `read`+`write` en esa misma clave, y las claves de lectura y escritura
pueden tener otros proyectos u otro actor. `/setup` y `/doctor` comprueban que `capture_policy`
responde con la clave de escritura.

*`document_status` → resultado tipado* (`L` = versión local del registro; siempre `source_sha256`,
**nunca** `canonical_hash`, que incluye al actor):

| Estado remoto | `#publish` | `#revoke` |
|---|---|---|
| Versión = `L`, mismo `source_sha256`, todos los `jobs[].state` `succeeded` o lista **vacía** | `completo` | — |
| Versión = `L`, mismo `source_sha256`, algún job `pending`/`running`/`unknown` y ninguno `failed` | `pendiente` | — |
| Versión = `L`, mismo `source_sha256`, algún job `failed` (`failed` gana a `pending`) | `terminal` con `error_code` | — |
| Versión = `L`, otro `source_sha256` | `permanente` (otra máquina u otro actor publicó esa versión) | — |
| Versión = `L` − 1; o `Resource not found` con acceso probado (M5) y `L` = 1 | `ausente` | `ausente` (revocar con la versión siguiente) |
| Versión < `L` − 1 (hueco de versión) | `pendiente` si la predecesora está en cola; `permanente` si está en dead-letter; **nunca** `ausente` | igual |
| Versión > `L` | `terminal` (superada; reenviar daría `Conflicting event or version`) | `terminal` |
| `deleted: true` | `terminal` (la entrada pasa a la generación siguiente, CA-22) | `completo` |
| `Resource not found` sin acceso probado | `configuracion` | `configuracion` |

La igualdad por `source_sha256` es **parcial**: cubre `content`, no título, tags ni categoría. Un cambio
solo de metadatos con el mismo contenido no se detecta por hash; el adaptador encola una versión nueva
cuando cambia cualquier campo del documento, y `--check` lo declara así.

*`event_status` → resultado tipado* (identidad con `project_id`):

| Estado remoto | Resultado |
|---|---|
| `{found: false}` | `ausente`; dentro de los 60 s posteriores a un `incierto`, cuenta como `incierto`. La existencia se decide por la presencia de `receipt` (la respuesta trae `{receipt, jobs, complete}`, nunca `found: true`; validación kairos 2026-12-09, A8) |
| Recibo `accepted` con algún job `failed` | `terminal` con `error_code` (mira `jobs[].state` antes que `complete`, que se queda en `false` para siempre) |
| Recibo `accepted` con jobs `pending`/`running`/`unknown` | `pendiente` (`unknown` es reclamable) |
| Recibo `accepted` con todos los jobs `succeeded` o sin jobs | `completo` |
| Recibo `superseded` o `duplicate` (inalcanzables en 0.4.1) | `terminal` (defensivo) |
| `status` desconocido | `permanente` |
| `Resource not found` | `configuracion` (proyecto no accesible) |

*Reglas del motor y del consumidor:*

- **M1 — Orden por documento.** Por `grupo` solo se reclama la menor versión pendiente. Una edición local
  con una versión sin confirmar se encola como `v+1`; nunca reemplaza el cuerpo de `v`.
- **M2 — Conflicto tras enviar.** Un `Conflicting event or version` en respuesta a `enviar` no se
  clasifica directamente: la primera petición pudo entrar. Se vuelve a llamar a `estado_remoto`; con la
  misma versión y el mismo `source_sha256` → `completo`/`pendiente`; si no → `permanente` con causa.
- **M3 — Incierto frente a transitorio.** Tras una escritura, `Memory service temporarily unavailable`
  (kairos-mcp corta a los 30 s), 502/504, timeout y conexión cortada son `incierto`: el handler de `/v1`
  no se cancela y puede confirmar después del error y del corte de nginx a 45 s. `The store is busy;
  retry shortly` y `The store took too long to answer; retry shortly` son `transitorio` puro (seguro que
  no hubo commit).
- **M4 — Espera tras incierto.** Se espera al menos 60 s (más que los 30 s de kairos-mcp y los 45 s de
  nginx) antes de conciliar; en ese plazo un `ausente` cuenta como `incierto`. Como mucho dos reenvíos
  del mismo registro por drenaje. El reenvío idéntico es seguro, salvo si cambió el actor (en documentos
  el hash incluye `validated_by`) o avanzó la versión remota: entonces lo decide la tabla, sin reenviar.
  *Precisión (validación kairos 2026-12-09, A13):* los 60 s son una espera de cortesía, no una garantía
  del servidor (`KAIROS_API_TIMEOUT` es configurable hasta 600 s y el handler de `/v1` no se cancela).
  Lo que hace correcta esta regla es que reenviar el mismo cuerpo es idempotente, en documentos
  (`store_documents.py:103-106`) y en eventos (`store_ingest.py:153-159`).
- **M5 — Contexto de acceso** por (huella de la clave, `project_id`), nunca global. Se invalida ante
  cualquier 401, `Operation not permitted` o `Resource not found` de autorización, porque los permisos
  pueden cambiar en caliente. Para dar por hecha una revocación con `Resource not found`, hay que
  confirmar después el acceso (`capture_policy` con la misma clave) o la ausencia en
  `document_manifest`. Si no, el registro no sale de la cola.
- **M6 — Parada del drenaje.** Un 429 o `retry_after`, al enviar **o** al consultar el estado, y un
  `transitorio` al consultar, detienen **todo** el drenaje de esa credencial, no solo ese registro: la
  tasa y la cuota son por clave y cada registro puede gastar 40 s. `quota_exceeded` bloquea solo las
  escrituras de la credencial hasta su plazo; las lecturas siguen. Conciliar primero cuesta unas 3
  llamadas por registro, así que el tope del drenaje cuenta llamadas, no solo registros (validación
  kairos 2026-12-09, A4). La espera se acota a [1 s, 24 h] y no consume intentos.
- **M7 — Configuración retenida.** `Capture is disabled for this project` en `remember` y cualquier
  `Resource not found` de `publish_document` o `remember` son `configuracion`: el registro se retiene,
  nunca va a dead-letter y nunca cuenta como ausencia.
- **M8 — Pendiente sin fin.** Si el worker de Kairos está parado, un `pendiente` puede no terminar nunca.
  `episodic-sync.py --status`, `knowledge-sync.py --outbox-status` (vía el adaptador) y `/doctor` avisan
  por antigüedad. El documento ya es buscable léxicamente mientras tanto.
- **Identidad de eventos.** `event_id` = UUIDv5 que **incluye `project_id`** (como `item_id`): un
  `event_id` usado en otro proyecto daría `NotFound` en `remember`.

**Ajustes de spec que hará el planner** (no se edita la spec desde el diseño):

| Criterio o apartado | Ajuste |
|---|---|
| §Manejo de errores, CA-04, CA-23 | `Memory service temporarily unavailable`, 502/504, timeout y conexión cortada **después de una escritura** son `incierto` (conciliar), no reintentables puros; solo `busy` y `took too long` son transitorios puros |
| CA-07, CA-22 | `Conflicting event or version` tras `publish_document` → conciliar primero (M2); tabla completa de `document_status` (hueco de versión, versión remota mayor, otro `source_sha256`) |
| CA-08 | Acceso probado por (huella de la clave, `project_id`), con invalidación (M5); confirmar después de un `Resource not found` antes de sacar la revocación de la cola; clave de cola con la operación |
| CA-26 | `jobs[].state` antes que `complete`; lista de jobs vacía = `completo`; `unknown` reclamable; `superseded`/`duplicate` terminales defensivos; `status` desconocido permanente |
| CA-12, §Manejo de errores | `Capture is disabled for this project` en `remember` → configuración retenida, sin dead-letter |
| §Flujo paso 2 (`/setup` «no conecta»), CA-02, CA-21 | `/setup` y `/doctor` comprueban `capture_policy` con la clave de escritura; decidir si `/setup` lo hace en vivo o lo delega a `/doctor` (encaja con la pregunta abierta de la sección 7) |
| CA-13, CA-14 | `event_id` derivado con `project_id`; espera ≥ 60 s tras `incierto` y como mucho dos reenvíos por drenaje |
| CA-15 | `retry_after` o transitorio al conciliar paran todo el drenaje (M6) |
| CA-09 | Igualdad por `source_sha256` declarada parcial (solo `content`) |

Descartadas: O1, porque cambia el contrato de `outbox.py` con dos consumidores vivos y contradice «sin
cambios de núcleo» (criterio 1). O2 original, porque obliga a reescribir la entrega en cada backend
(criterio 5). O3, porque reabre «dos colas sobre `outbox.py`», reimplementa la durabilidad y pierde
ocurrencias de hitos (criterios 1 y 2).

**Respuestas a los puntos que la evaluación pidió cerrar** (comunes salvo donde se indica):

| Punto | Decisión de diseño |
|---|---|
| Estados de las dos outbox frente a `outbox.py` | Sin ampliar el contrato; las transiciones las aplica el motor `_delivery.py`. Transitorio (`retry_after=N`, HTTP 429 `Retry-After`, cuota, `The store is busy`, `took too long`, y 502/503/504 o timeout **antes** de que la escritura pudiera entrar) → `ceder_paso(item, cortesia_s=plazo)` (no incrementa intentos, nunca dead-letter; un plazo mayor de 3.600 s se reintenta y se vuelve a aplazar). Permanente → `dead_letter` con causa. Terminal remoto → `completar` con recibo. Entrega incierta (tras una escritura: `Memory service temporarily unavailable`, 502/504, timeout o conexión cortada) → `incierto`, espera ≥ 60 s y conciliación remota al reclamar (M3, M4). El motor nunca llama `reencolar_o_dead_letter`. Un alias aditivo `aplazar` en `outbox.py` es opcional y solo de legibilidad |
| `redact.py` y el marcador por destino | Funciones públicas nuevas **fuera del bloque replicado** (como `anonimizar`): `redactar_para(texto, marcador)` y `redactar_estructura_para(obj, marcador)`, con los patrones del hito B, los nombres de secreto de CA-29 (camelCase, `.`/`-`), claves JSON y valor completo con esquema; una asignación con comilla sin cerrar lanza una excepción propia y el registro no se encola. `redactar()`, `REDACTADO` y la copia de `journal.py` no cambian: ADR-016 y las suites del journal siguen igual |
| Cliente MCP genérico | `agent-kits/shared/mcp-client.py` (junto a `outbox.py` y `redact.py`; el adaptador lo resuelve con la misma ruta relativa que `knowledge-sync.py` usa para `SHARED`). Solo sabe de HTTP y JSON-RPC: cabeceras, `Bearer`, guardarraíl de host, topes, plazos, clasificación por código HTTP, `Retry-After`, `Deprecation`. La tabla de mensajes de Kairos (regex con `re.fullmatch`, clase, extracción de `retry_after`) es **dato del adaptador** en `skills/knowledge-services/backends/kairos_assets/errores.json`, que el adaptador pasa al clasificador del cliente |
| Fuente de los hitos | O1/O2: `ledger-write.py` añade una línea por transición a `docs/roadmap/<carpeta>/.ledger-write/hitos.jsonl` (carpeta que ya crea con `.gitignore` `*`), bajo el mismo cierre con el que escribe el ledger; la ocurrencia es el número de líneas previas con la misma tarea y estado. Cubre `usage-meter close`. Hitos que se envían: tarea cerrada, veredicto de revisión, retro (`retro.md`, ocurrencia 1) y **decisión** = puerta go/no-go de `/pm-cycle` (fila «Decisión» de `evaluation.md`) y aprobación de `design.md` (`estado: aprobado`), leídas de esos artefactos en el envío, ocurrencia 1 por artefacto (decisión del usuario, 2026-11-26) |
| Validador de esquemas sin dependencias | `agent-kits/shared/schema-subset.py`: implementa solo las 11 palabras clave que usan los esquemas y **falla cerrado** ante cualquier otra (así una versión nueva del esquema con otra palabra clave se detecta, no se ignora); límites de 1.000 nodos y profundidad 8. Esquemas copiados en `backends/kairos_assets/` con origen y fecha; los ejemplos de Kairos entran como fixtures de test |
| «Orden manual» | Sin comando nuevo (ni evals, ni interop, ni espejo EN): O2/O3 → `python3 skills/knowledge-services/scripts/episodic-sync.py --backend <id> [--dry-run\|--status]`, el mismo que llaman la Fase 6 de `/dev-cycle` y `/retro`; O1 → `knowledge-sync.py --episodic` |
| Evidencia e ID de decisión del curator | El adaptador busca el recibo de `.curation/receipts/` cuyo `target` es la ruta de la entrada y cuyo `target_sha256` coincide con el fichero actual. `evidence` = `curator:operation:<operation_id>` + las `fuentes` del frontmatter + el nivel `evidencia` (1..20 elementos, ≤ 4.000 caracteres). Sin recibo, o con el fichero editado tras la aprobación, la entrada se queda en local, el sync avisa y nombra el remedio: re-aprobarla con `knowledge-curator` (decisión del usuario, 2026-11-26) |

## 5. Impacto en módulos y ficheros

Tabla de la opción elegida (O2, variante con motor de entrega reutilizable).

| Módulo / fichero (ruta real) | Cambio | Nuevo / modificado |
|---|---|---|
| `agent-kits/shared/mcp-client.py` | Cliente MCP genérico *streamable HTTP* (C-01) | Nuevo |
| `agent-kits/shared/schema-subset.py` | Validador de esquemas por subconjunto, falla cerrado | Nuevo |
| `agent-kits/shared/redact.py` | `redactar_para` y `redactar_estructura_para` fuera del bloque replicado (C-05) | Modificado |
| `agent-kits/shared/outbox.py` | Sin cambio de semántica; alias aditivo `aplazar` opcional | Sin cambios / modificado |
| `agent-kits/shared/ledger-write.py` | Registro append-only de transiciones en `.ledger-write/hitos.jsonl` | Modificado |
| `skills/knowledge-services/backends/_delivery.py` | Motor de entrega genérico: colas por identidad sobre `outbox.py`, conciliación remota primero, transiciones, contexto por corrida, reloj inyectable | Nuevo |
| `skills/knowledge-services/backends/kairos.py` | Adaptador: 6 funciones, `puede_leer`, `consultar`, `capturar`, salud por capacidad; `enviar`/`estado_remoto` y tabla de errores para el motor (primer consumidor) | Nuevo |
| `skills/knowledge-services/backends/kairos_assets/` | `errores.json`, esquemas `*.v1` copiados con origen | Nuevo |
| `skills/knowledge-services/scripts/episodic-sync.py` | Reúne episodios neutros (journal e hitos) y llama `capturar`; orden manual | Nuevo |
| `skills/knowledge-services/scripts/fixtures/` | Servidor MCP falso en proceso, adaptador `mcp-fixture` (CA-16) y segundo consumidor falso del motor de entrega | Nuevo |
| `skills/knowledge-services/scripts/knowledge-sync.py` | Sin cambios | Sin cambios |
| `skills/knowledge-services/backends/README.md` | Función opcional `capturar`, forma de los episodios neutros, contrato del motor `_delivery.py`, «el plugin incluye un adaptador» | Modificado |
| `skills/knowledge-services/SKILL.md` | Adaptador incluido y orden manual | Modificado |
| `skills/knowledge-services/references/` | Activar Kairos; añadir otro MCP de memoria | Modificado / nuevo |
| `agent-kits/shared/doctor.py` | Una función: fila por capacidad con remedio; `capture_policy` con la clave de escritura; aviso de `pendiente` por antigüedad | Modificado |
| `agent-kits/shared/capabilities.py` | Capacidad de memoria Kairos | Modificado |
| `commands/setup.md` | Paso guiado; validación sin red en el adaptador | Modificado |
| `commands/dev-cycle.md` | Fase 6: llamada a `episodic-sync.py` si hay backend con captura | Modificado |
| `commands/retro.md` | Llamada a `episodic-sync.py` tras escribir `retro.md` | Modificado |
| `interop/` | Regenerado con `scripts/export-interop.py` | Modificado (generado) |
| `CHANGELOG.md` | Entrada `[Unreleased]` | Modificado |
| `CHANGELOG.es.md` | Entrada `[Sin publicar]` | Modificado |

## 6. Riesgos y mitigaciones

| Riesgo | Probabilidad | Impacto | Mitigación |
|---|---|---|---|
| Purgar `done/` y volver a encolar la misma identidad con otra redacción produce `Conflicting event or version` | Media | Alto | La conciliación remota previa al envío lo evita (el servidor dice `complete`); test que purga `done/`, cambia patrones y reintenta (extiende CA-13) |
| Una corrida larga: cada registro puede sumar consulta, envío y consulta con plazo de 40 s | Media | Medio | Drenaje acotado por número de registros y por tiempo total (como `_MAX_DRENAJE`); parada total ante `retry_after` o transitorio al conciliar (M6); lo que no cabe queda en cola |
| Un error tras escritura tratado como transitorio produce un reenvío que choca con lo que sí entró | Media | Alto | `incierto` tras escritura (M3), espera ≥ 60 s (M4) y conciliación tras `Conflicting event or version` (M2); tests con el servidor falso que confirma después del error |
| Una revocación sale de la cola con el documento aún publicado | Baja | Alto | Confirmar acceso o ausencia tras `Resource not found` (M5); clave de cola con la operación |
| Un `pendiente` eterno con el worker de Kairos parado | Media | Bajo | Aviso por antigüedad en `--status` y `/doctor` (M8) |
| Un cambio de actor (otra clave de otro usuario) hace chocar los reenvíos de documentos | Baja | Medio | Sin reenvío: lo decide la tabla de `document_status` (versión y `source_sha256`); el informe nombra el cambio de actor |
| `ceder_paso` se usa para plazos del servidor, no solo para envelopes ajenos | Media | Bajo | Documentarlo en su docstring o añadir el alias `aplazar` con test; sin cambio de comportamiento |
| El registro de hitos no ve ediciones manuales de `tasks.md` | Baja | Medio | Regla 8: los estados los mueven los scripts; `episodic-sync.py --status` lista tareas cerradas en el ledger sin hito registrado |
| `ledger-write.py` falla al escribir `hitos.jsonl` | Baja | Bajo | Degrada con aviso `ledger:` como hoy con la actividad; nunca bloquea la transición |
| Entradas de `approved/` sin recibo (aprobadas antes del servicio de curación o editadas a mano) no se publican | Media | Medio | Se quedan en local, el sync avisa y nombra la re-aprobación con `knowledge-curator` |
| El motor de entrega se acopla sin querer a Kairos (nombres, mensajes, MCP) | Media | Medio | El motor no recibe textos de error ni conoce MCP; el segundo consumidor falso de los tests no usa MCP; lente A sobre la frontera |
| Un cambio del motor rompe a un adaptador futuro | Baja | Medio | Suite propia del motor con el consumidor falso; el resultado tipado es el contrato, documentado en `backends/README.md` |
| Deriva entre las copias de esquemas y errores y el repo de Kairos | Media | Medio | Origen y fecha en `kairos_assets/`; el validador falla cerrado; CA-20 en real; `redaction-cases.json` cuando exista |
| El envelope de `knowledge-sync.py` acaba en dead-letter tras tres errores de configuración seguidos | Media | Bajo | Es solo una señal de reintento; los registros siguen en la cola del adaptador; `/doctor` nombra el remedio de configuración |
| La frontera del motor añade esfuerzo a C-03/C-04 frente a la evaluación | Media | Bajo | Coste M como O2; el ahorro llega con el segundo backend. Si el plan desborda C-03 + C-04, `/dev-cycle` decide si re-evaluar |

## 7. Preguntas abiertas

- Validación sin red de `/setup` (CA-02): la decide `planner` al ver el contrato actual de
  `knowledge-sync.py --propose-config` (función opcional `proponer_config`) frente a un subcomando del
  adaptador.

Resueltas por el usuario el 2026-11-26: las entradas de `approved/` sin recibo válido se re-aprueban con
`knowledge-curator` y hasta entonces quedan locales con aviso; el hito «decisión» es la puerta go/no-go de
`/pm-cycle` y la aprobación de `design.md`.

---

## Changelog

| Fecha | Cambio |
|---|---|
| 2026-11-26 | Diseño creado (`borrador`); tres opciones presentadas al usuario, recomendada O2 |
| 2026-11-26 | Pasada 2: el usuario elige la variante «O2 + motor de entrega reutilizable»; `aprobado`; ADR propuesto en curación; preguntas 1 y 2 resueltas, la 3 queda para `planner` |
| 2026-11-26 | Validación de la sesión kairos (2026-11-26) sobre `design.md@d10d2d5`: aprobable con cambios (4 bloqueantes + 6 no bloqueantes), todos incorporados como «Contrato de conciliación» (clave, tablas de `document_status`/`event_status`, M1-M8) y «Ajustes de spec que hará el planner»; sigue `aprobado`, misma opción |
| 2026-12-09 | Validación kairos del plan (`2ab0ac8`, contra Kairos `08fa8b6`): M4 se justifica por el reenvío idempotente, no por los 60 s (A13); M6 pasa a ser por credencial, incluye los 429 al enviar, separa la cuota de escritura y cuenta llamadas (A4); en `event_status`, la existencia se decide por `receipt` (A8). Sigue `aprobado`, misma opción; el resto de ajustes va al plan |
