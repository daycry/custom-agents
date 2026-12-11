---
generacion:                # ventana compartida con improvement-plan.md
  inicio: 2026-12-09T11:47:23Z
  fin: 2026-12-09T12:02:05Z
  fuente: medido
  fuente_id: src-d2ceb5c719af848b4c213bb2d521d0f003976923acb613d7512912ccbeb6a09e
  ventana_id: win-bd746b1fe4ed498a9287620b692fe446
  revision_medicion: 1
  medicion_persistida: true
  tokens_reales: { entrada: 48, salida: 82436, cache_creacion: 132405, cache_lectura: 3640233 }
  eur: 2.80
  horas_ia: 0.30
  duracion: 18m
  ratio_usado: 716989.5
verificacion: obligatoria   # cada T-XX lleva `- **Verificación**:`; lo exige ledger-lint (exit 1 si falta)
---

# Checklist de Tareas — Kairos como memoria opcional de los agentes

| | |
|---|---|
| **Estado** | en-progreso |
| **Fecha** | 2026-12-09 |
| **Plan** | [`improvement-plan.md`](./improvement-plan.md) |
| **Diseño** | [`design.md`](./design.md) — opción O2 (variante: motor de entrega reutilizable `backends/_delivery.py`) |

> **Autorización.** El orquestador dio el OK del plan el 2026-12-09, en virtud del objetivo del usuario («implementa todo el roadmap, toma las mejores decisiones para que sea un software de producción, robusto, con buen rendimiento y código limpio») y de su «continúa» del mismo día, con plugin-audit-2 ya fusionada y publicada (v4.0.0), que era la condición del go. Rama `feat/kairos-memory`, desde `1436aaa`. El usuario pide hacerlo consultando con la sesión kairos: la Fase 1 (redacción) no depende del servidor, y las fases de protocolo (2 en adelante) aplican antes la validación del plan que haga esa sesión.

> **⚠️ Ledger canónico de progreso.** Este fichero es la **fuente única de verdad** del avance del plan. **Cualquier** implementador —el agente `implementer`, el chat principal, o un orquestador SDD externo— **debe** marcar aquí cada tarea (checkbox + estado) al completarla y actualizar el resumen. Los ledgers propios de otras herramientas son **espejo**, no fuente.

> **Ejecución.** Implementa y revisa **Claude Opus** (agentes `implementer` y `reviewer`). TDD real: cada tarea de código deja su `RED:` (salida del test en rojo) antes del GREEN. Ningún test llama a la red real ni a Kairos: todo `[GWT]` corre contra el servidor MCP falso local (T-03). Las cifras de tiempo y tokens incluyen ya el margen del 20 % y la parte de revisión y corrección de cada fase; el desglose está en la cabecera de cada fase.

---

## Resumen de progreso

| Fase | Completadas | Total | Progreso | H. humanas (real/est) | H. IA ejec. (real/est) | Supervisión (real/est) | Tokens (real/est) |
|------|------------|-------|----------|-----------------------|------------------------|------------------------|-------------------|
| Fase 1 — Redacción por destino | 2 | 2 | 100.0% | 0 / 16,8h | 0 / 8,4h | 0 / 2,1h | 0 / 6,02M |
| Fase 2 — Cliente MCP genérico y servidor falso | 3 | 3 | 100.0% | 0 / 30,0h | 0 / 10,2h | 0 / 2,55h | 0 / 7,31M |
| Fase 3 — Adaptador kairos: salud y lectura | 5 | 5 | 100.0% | 0 / 22,8h | 0 / 8,78h | 0 / 2,07h | 0 / 5,94M |
| Fase 4 — /setup y /doctor | 2 | 2 | 100.0% | 0 / 15,0h | 0 / 6,24h | 0 / 1,56h | 0 / 4,47M |
| Fase 5 — Motor de entrega reutilizable | 2 | 2 | 100.0% | 0 / 9,0h | 0 / 5,04h | 0 / 1,26h | 0 / 3,61M |
| Fase 6 — Publicación documental | 4 | 4 | 100.0% | 0 / 27,6h | 0 / 12,72h | 0 / 3,03h | 0 / 8,69M |
| Fase 7 — Envío episódico (journal e hitos) | 4 | 4 | 100.0% | 0 / 26,4h | 0 / 11,4h | 0 / 2,85h | 0 / 8,17M |
| Fase 8 — Extensibilidad, ciclo, documentación e interop | 5 | 5 | 100.0% | 0 / 15,0h | 0 / 5,4h | 0 / 1,35h | 0 / 3,88M |
| Fase 9 — Integración real | 0 | 3 | 0% | 0 / 10,2h | 0 / 2,8h | 0 / 0,7h | 0 / 2,06M |
| **TOTAL** | **27** | **28** | **96.4%** | **0 / 166,8h** | **0 / 68,28h** | **0 / 17,07h** | **0 / 48,96M** |

> **Imputación externa opcional.** El adaptador elegido recibe las mediciones disponibles y aplica su contrato de jornada, supervisión e idempotencia. No inventes tiempo real ni recalcules horas fuera de su dueño; sin integración los datos permanecen locales.

> **Requisito de adaptadores (R-ADAPT, del usuario, 2026-12-09; la Lente A lo comprueba en cada fase).** Lo específico de Kairos (textos de error, mapeo de `document_status`/`event_status`, esquemas `*.v1`, scopes, campos de configuración y remedios) vive **solo** en `backends/kairos.py` y `backends/kairos_assets/`. `mcp-client.py`, `_delivery.py`, `knowledge-sync.py`, `episodic-sync.py`, `backend-config.py`, `/setup` y `/doctor` no nombran a Kairos ni sus herramientas: lo vigila `skills/knowledge-services/scripts/test_nucleo_sin_backend_concreto.py` (nace en T-04 y cada tarea que crea una pieza del núcleo la añade a su lista). El cliente MCP es una librería opcional: un adaptador no MCP (servicio local propio) o un MCP por stdio cumple el mismo contrato sin pasar por él. T-25 lo demuestra con un segundo adaptador sin MCP.

> **Revisión del plan con la validación kairos 2026-12-09** (contra Kairos `08fa8b6`, sobre el plan `2ab0ac8`): 3 bloqueantes (B1-B3) y 13 ajustes (A1-A13), más P-04 (spec aprobada de `docs/roadmap/2026-12-09-memoria-adaptadores/`). Cada uno está en el criterio de su tarea, citado como «validación kairos 2026-12-09, B1» (o el que sea). Los de T-01 y T-02 quedan pendientes para el fix1 de la revisión de la Fase 1.

> **Prueba de integración real por fase (opcional, la ejecuta la sesión kairos a demanda).** `tests/integration/kairos-it.py` (T-09) crece fase a fase (`--fase lectura|publicacion|episodica|todo`). Lee `KAIROS_IT_URL`, `KAIROS_IT_PROJECT`, `KAIROS_IT_READ_KEY` y `KAIROS_IT_WRITE_KEY`; sin ellas imprime `kairos-it: OMITIDO …` y sale 0, así que la CI nunca toca un Kairos. Con ellas imprime `kairos-it: OK <n> comprobaciones` (exit 0) o `kairos-it: FALLO <comprobación>: <motivo>` (exit 1). Su resultado se pega en `testing/kairos-it-fase<N>.md`, sin claves. No bloquea el cierre de ninguna fase. **Requisitos de la pila (validación kairos 2026-12-09, B3 y A10):** `KAIROS_IT_PROJECT` con `capture_mode` `summary` o `full` puesto por un admin y los permisos del dueño de la clave de escritura; un nonce por ejecución en los ID locales y en el slug del fixture (`KAIROS_IT_NONCE` o uno aleatorio impreso); limpieza por lápidas, nunca por borrado; `complete` solo se exige con `KAIROS_IT_WORKER=1` (worker declarado en marcha).

---

## Fase 1 — Redacción por destino

**Estado**: completado · **Estimado**: 8,4h IA (7,0h base: implementación 2,0 · revisión 3 intentos 1,5 · corrección 3,5, incluye el fix1 de B1/A11) · **Real**: — · **Coste est.**: 888 € · **Tokens est.**: 6,02M · **Lentes**: A + B + **C** (secretos)

### T-01 — Redacción para Kairos: valor completo, nombres de secreto y patrones del hito B

- **Descripción**: añadir a `redact.py` la función pública `redactar_para(texto, marcador)`, **fuera** del bloque replicado `--8<-- redact` (como `anonimizar`), que sustituye el valor completo, esquema incluido, por el marcador (`Authorization: [REDACTADO]`). Cubre los patrones actuales del servidor, los del hito B y los nombres de secreto de CA-29 (camelCase, `.` y `-` como `_`). Una asignación con comilla sin cerrar lanza una excepción propia. `redactar()`, `REDACTADO` y la copia de `journal.py` no cambian (ADR-016).
- **Changelog**: Los textos que se envían a un servidor de memoria se redactan sustituyendo el secreto entero, esquema incluido, por un marcador fijo.
- **Estado**: completado
- **Cerrada**: 2026-12-09
- **Tiempo humano**: est. 10,2h · real —
- **Tiempo IA (ejec.)**: est. 5,04h · real 0,62h (medido: 0,23h + fix1 0,39h, ventana compartida con el fix1 de T-02)
- **Supervisión**: est. 1,26h (≈25 % IA) · real —
- **Previsión IA**: 3,32M in / 289k out tok · 29 €
- **Dependencias**: ninguna
- **Tipo**: backend
- **Archivos**: `agent-kits/shared/redact.py`, `agent-kits/shared/test_redact_para.py`, `agent-kits/shared/fixtures/redaction-server-copy.json`, `agent-kits/shared/fixtures/privacy-oracle-copy.py`, `tests/integration/privacy-oracle-drift.py`
- **Cubre (tests)**: —
- **Verificación**:
  - `python -m pytest -q agent-kits/shared/test_redact_para.py` → todos en verde; incluye un caso por patrón de CA-19 y uno por nombre y variante de CA-29
  - `python -m pytest -q agent-kits/shared/test_redact.py tests/test_redact_corpus_de_no_regresion_y_coste_lineal.py tests/test_copias_declaradas.py agent-kits/shared/test_journal.py` → verde sin cambiar expectativas (el journal local sigue con `[secreto redactado]`)
  - (fix1, B1/A11) `python -m pytest -q agent-kits/shared/test_redact_para.py -k "oraculo or terminador or no_redactar or superconjunto or mp_"` → verde · `python tests/integration/privacy-oracle-drift.py` sin `KAIROS_REPO_DIR` → `privacy-oracle-drift: OMITIDO …`, exit 0

**Criterios de aceptación**
- [x] CA-29: cada nombre de secreto (`password` … `pgpassword`, camelCase, `.`/`-`, claves JSON dentro de cadenas) deja el valor completo como `[REDACTADO]` exacto; nunca `Bearer [REDACTADO]` ni `[secreto redactado]`.
- [x] CA-19: un ejemplo de cada patrón del servidor (`sk-`, `AKIA`, `Bearer`, `gh*_`, `github_pat_`, `xox*`, `AIza`, JWT, DSN, PEM, `<private>`) y del hito B (`mp_`, `sk_live_`, `sk_test_`, `rk_live_`, `glpat-`, `hf_`, `npm_`, `*_KEY`, `*_PASS`, `curl -u`, `curl --user`, `Authorization: Basic`, alta entropía) desaparece del resultado.
- [x] El texto resultante pasa por la copia vendorizada de `_SECRET_NAME`/`_SAFE_VALUE` del servidor (con origen y fecha) sin detectar nada sensible.
- [x] Una asignación con comilla sin cerrar lanza la excepción propia y nunca devuelve texto parcial.
- [x] El bloque replicado y `journal.py` quedan byte a byte iguales (`test_copias_declaradas.py` en verde).
- [x] (validación kairos 2026-12-09, B1; pendiente del fix1) El oráculo es el comprobador del servidor **vendorizado entero** (`privacy.py:15-59` y `:184-201`: `_NAMES`, `_assignments`, `has_sensitive`), fijado a un commit concreto del repo knowledge-graphs: el fixture guarda el commit y el sha256 del fichero de origen. Todo texto que sale de `redactar_para` pasa por `has_sensitive` del oráculo sin detectar nada.
- [x] (validación kairos 2026-12-09, B1; pendiente del fix1) Un valor sin comillas se consume hasta el mismo terminador del servidor (`\r`, `\n`, `&`, `}`, `]`, `"`, `'`; `privacy.py:55`), y `[REDACTADO]` queda seguido solo de fin de texto, un espacio o uno de `,;&}]"'` (`privacy.py:39`): `(token=…)` y `password=….` dan una salida que el oráculo acepta.
- [x] (validación kairos 2026-12-09, A11; pendiente del fix1) La redacción local es un **superconjunto** de la del servidor: todo lo que el oráculo marca en el corpus de pruebas, `redactar_para` lo tapa (prueba por propiedad). No redacta un hex de 64, un UUID, `curator:operation:<sha256>` ni `custom-agents:<p>/<id>#gN` (casos «no redactar»).
- [x] (validación kairos 2026-12-09, B1; pendiente del fix1) Comprobación de deriva opcional, fuera de CI y sin red: `tests/integration/privacy-oracle-drift.py` lee la ruta del repo de Kairos de `KAIROS_REPO_DIR`, compara el sha256 vendorizado con el del `privacy.py` actual y avisa si difiere (la fase 8 de Kairos añade patrones y un detector de entropía); sin la variable imprime `privacy-oracle-drift: OMITIDO …` y sale 0.
- [x] (validación kairos 2026-12-09, mp_; pendiente del fix1) Las claves `mp_` se casan por forma y longitud, no por tener un dígito: una clave de Kairos es `'mp_' + secrets.token_urlsafe(48)`, 64 caracteres de `[A-Za-z0-9_-]` (repo knowledge-graphs, `store_auth.py:261` y `store_access.py:319`), y sale sin dígito con probabilidad ≈ 2·10⁻⁵. Regla `mp_[A-Za-z0-9_-]{43,}` con frontera, que tapa la clave completa; sustituye a la decisión (3) para `mp_`. Test: una clave `mp_` de 64 caracteres sin dígitos se redacta y `mp_utils` no. `hf_` y `npm_` conservan lo que mida el corpus hasta que Kairos confirme en su fase 8 cómo los casa el servidor.

**Subtareas**
- [x] RED: test con la batería de CA-19 y CA-29 contra `redactar_para`
- [x] Vendorizar `_SECRET_NAME`/`_SAFE_VALUE` como fixture con origen (repo knowledge-graphs, `privacy.py:25-27`) y fecha
- [x] GREEN: `redactar_para` fuera del bloque replicado
- [x] Corpus de falsos positivos de alta entropía (UUIDs, SHA-256, rutas) que **no** deben redactarse, para no cambiar hashes

**Notas**: (validación kairos 2026-12-09, A11) sustituto previsto de la copia: cuando Kairos cierre su fase 8 publicará `docs/contracts/redaction-cases.json`, casos compartidos entre servidor y cliente; pasará a ser la prueba de superconjunto y la copia vendorizada quedará solo como oráculo de respaldo. Detalle archivado: [execution-history.md](execution-history.md) · SHA-256 `273215fc8bd3`.


RED: `agent-kits/shared/test_redact_para.py (batería CA-19/CA-29, commit 58ddb21)` falló con AssertionError: 234 failed, 90 passed (224 AssertionError + 10 DID NOT RAISE RedaccionInvalida; redactar_para era un stub que devolvía el texto) · 2026-12-09.

**Evidencia archivada**: [execution-history.md](execution-history.md).


RED: `agent-kits/shared/test_redact_para.py (fix1, commit aa23156)` falló con AssertionError: 85 failed, 434 passed (oraculo entero: I1, I2, I3/M1/mp_, M2, M3, M4/A11, M6, fuzz y deriva) · 2026-12-09.



RED: `agent-kits/shared/test_redact_para.py::test_entropia_redacta_tramos_que_no_son_referencias_propias y ::test_hf_npm_redacta_el_token_pegado_a_un_sufijo (fix2)` falló con AssertionError en I1 (5 tramos sin redactar) y M1 (4 tokens sin redactar). Salida del lote focalizado: 11 failed, 5 passed, 519 deselected in 1.27s (exit 1) · 2026-12-09.




RED: `agent-kits/shared/test_redact_para.py -k 'fix3 or entropia_redacta_tramos' (fix3, m1)` falló con 18 AssertionError al sustituir el ID de una referencia propia por [REDACTADO] junto a delimitadores y escapes JSON. El lote devolvió 18 failed, 27 passed, 530 deselected in 3.67s (exit 1). Pasaron los 21 controles de la Lente C, la asignación con dos puntos y los 5 controles previos de tramos y referencias inválidas · 2026-12-09.



RED: `agent-kits/shared/test_redact_para.py::test_coste_lineal_en_entradas_adversarias[jwt-prefijos-repetidos] (fix4)` falló con AssertionError: (0.09375, 1.625), assert 1.625 < (8 * 0.09375). Medianas de CPU por lote de 8.000 a 32.000 caracteres, x17,33. 1 failed in 11.18s (exit 1) · 2026-12-09.



### T-02 — Redacción de estructuras y rechazo antes de encolar

- **Descripción**: añadir `redactar_estructura_para(obj, marcador)` que recorre dicts y listas (también `payload.structured`, que el servidor no redacta) y redacta claves con nombre de secreto y valores de cadena; devuelve un objeto nuevo y deja intacto el de entrada. Fija el orden «redactar → serializar una vez → hashear → encolar» con una función auxiliar que usarán T-14 y T-19.
- **Changelog**: La redacción también cubre los datos estructurados que se envían a un servidor de memoria.
- **Estado**: completado
- **Cerrada**: 2026-12-09
- **Tiempo humano**: est. 6,6h · real —
- **Tiempo IA (ejec.)**: est. 3,36h · real 0,04h (medido; el fix1 va en la ventana de T-01, medida una sola vez: 0,40h)
- **Supervisión**: est. 0,84h (≈25 % IA) · real —
- **Previsión IA**: 2,22M in / 193k out tok · 19 €
- **Dependencias**: T-01
- **Tipo**: backend
- **Archivos**: `agent-kits/shared/redact.py`, `agent-kits/shared/test_redact_para.py`
- **Cubre (tests)**: —
- **Verificación**:
  - `python -m pytest -q agent-kits/shared/test_redact_para.py` → verde, con casos anidados (profundidad 8, listas de dicts, claves JSON con nombre de secreto)
  - `python -m pytest -q agent-kits/shared/test_redact.py tests/test_copias_declaradas.py tests/test_redact_corpus_de_no_regresion_y_coste_lineal.py` → verde
  - (fix1, B1/B2/A11) `python -m pytest -q agent-kits/shared/test_redact_para.py -k "estructura and (oraculo or no_redactar)"` → verde

**Criterios de aceptación**
- [x] Un secreto en cualquier nivel de `structured` (clave con nombre de secreto o valor con patrón) sale como `[REDACTADO]`.
- [x] La función no muta la entrada y es determinista: dos llamadas dan bytes idénticos tras serializar con `ensure_ascii=False`.
- [x] La función auxiliar «preparar envío» devuelve `(cuerpo_bytes, sha256)` calculado sobre el texto ya redactado; un test lo recalcula.
- [x] Coste lineal: una estructura de 1.000 nodos se redacta en un tiempo acotado (el test de coste lineal existente sigue en verde).
- [x] (validación kairos 2026-12-09, B1 y B2; pendiente del fix1) `redactar_estructura_para` aplica el mismo terminador que T-01, y el oráculo `has_sensitive` recorre la estructura resultante entera (valores, nombres de clave y listas, como hace el servidor en `privacy.py:184-201`) sin detectar nada.
- [x] (validación kairos 2026-12-09, A11; pendiente del fix1) No redacta, en ninguna posición de la estructura, un hex de 64 (`source.sha256`), un UUID, `curator:operation:<sha256>` ni `custom-agents:<p>/<id>#gN`: `preparar_envio` deja esos valores intactos y el hash no cambia.

**Subtareas**
- [x] RED: casos anidados y de no mutación
- [x] GREEN: recorrido con tope de profundidad y nodos
- [x] Función auxiliar «redactar, serializar una vez y hashear»

**Notas**: misma ubicación que T-01, fuera del bloque replicado. Cierre de Fase 1: revisión con Lente C obligatoria (secretos); si `review-lens-select.py` no la elige, se fuerza con `dev.json` `revision.lenteSeguridad`.

**Evidencia archivada**: [execution-history.md](execution-history.md).

---


RED: `agent-kits/shared/test_redact_para.py -k t02 (commit b51dcf4)` falló con AssertionError: 14 failed, 4 passed (10 AssertionError + 4 DID NOT RAISE; redactar_estructura_para y preparar_envio eran stubs) · 2026-12-09.


RED: `agent-kits/shared/test_redact_para.py -k estructura (fix1, commit aa23156)` falló con AssertionError: estructura con el oraculo entero (texto de las claves, null bajo nombre de secreto en JSON, fuzz de estructuras y preparar_envio) · 2026-12-09.



RED: `agent-kits/shared/test_redact_para.py::test_estructura_claves_colision_con_original_conserva_los_valores (fix2)` falló con AssertionError en M2: [2] != [1, 2] y [1, 3] != [1, 2, 3]; el orden original primero conserva ambos valores. Salida del lote focalizado: 11 failed, 5 passed, 519 deselected in 1.27s (exit 1) · 2026-12-09.

La verificación compartida de la pasada RED figura en la evidencia fix2 de T-01. El fuzz de estructuras con semilla 11 pasó con el oráculo actualizado.


## Fase 2 — Cliente MCP genérico y servidor falso

**Estado**: completado · **Estimado**: 10,2h IA (8,5h base: implementación 3,6 · revisión 3 intentos 1,5 · corrección 3,4) · **Real**: — · **Coste est.**: 1.558 € · **Tokens est.**: 7,31M · **Lentes**: A + B + **C** (red)

### T-03 — Servidor MCP falso local para las pruebas

- **Descripción**: servidor HTTP en proceso (stdlib, `127.0.0.1`, puerto efímero) que imita kairos-mcp 0.4.1 lo bastante para todas las `[GWT]`: `initialize`, `tools/list` configurable, `tools/call` con guion de respuestas, registro de peticiones (cabeceras y cuerpos), códigos HTTP sin JSON (413 en HTML, 502/503/504), `Retry-After`, `Deprecation: true`, respuestas grandes, retraso inyectable y la regla de versiones de `remember` y `publish_document`.
- **Changelog**: Las pruebas del cliente de memoria usan un servidor MCP falso local: nunca tocan la red ni un servidor real.
- **Estado**: completado
- **Cerrada**: 2026-12-10
- **Tiempo humano**: est. 7,8h · real —
- **Tiempo IA (ejec.)**: est. 2,58h · real 0,26h (0,19h en GREEN inicial y 0,07h en la ventana compartida del fix1 de T-03 a T-05)
- **Supervisión**: est. 0,65h (≈25 % IA) · real —
- **Previsión IA**: 1,70M in / 148k out tok · 15 €
- **Dependencias**: ninguna
- **Tipo**: test
- **Archivos**: `skills/knowledge-services/scripts/fixtures/mcp_fake_server.py`, `skills/knowledge-services/scripts/test_mcp_fake_server.py`, `skills/knowledge-services/backends/kairos_assets/mcp-fixture.json`
- **Cubre (tests)**: —
- **Verificación**:
  - `python -m pytest -q skills/knowledge-services/scripts/test_mcp_fake_server.py` → verde (arranca, responde, registra y se apaga sin dejar hilos ni puertos)
  - `python -m pytest -q tests/test_hook_network_egress.py tests/test_retired_backends_absent.py` → verde

**Criterios de aceptación**
- [x] Escucha solo en `127.0.0.1` y se apaga en el `teardown` (sin hilos vivos tras el test).
- [x] Reproduce: 400/406 sin cabeceras requeridas, 401 sin `Bearer` válido con cuerpo `{"error":{"code":"unauthorized",…}}`, 403 por `Origin`, 421 por `Host`, 413 en HTML, 502/503/504 sin cuerpo, `isError` con texto exacto, `structuredContent`, recorte de 262.144 bytes con marca.
- [x] Puede confirmar una escritura **después** de responder con error (para probar entrega incierta).
- [x] Ni el nombre del fichero ni su contenido nombran los backends retirados.
- [x] (validación kairos 2026-12-09, A1) Reproduce además: 202 sin cuerpo a `notifications/initialized`; 307 a `POST /mcp` sin barra (`Mount('/mcp')`); 404 HTTP para una base mal (`/mcpx` o ruta inexistente); 415 por `Content-Type` (marcado «probable, sin confirmar» en el falso).

**Subtareas**
- [x] RED: test del propio falso (arranque, guion, registro)
- [x] GREEN: servidor con guion por herramienta y almacén en memoria de documentos y eventos

**Notas**: patrón de fixture en proceso: `skills/knowledge-services/scripts/fixtures/adaptador_prueba.py`. El falso es infraestructura de todas las fases: su API (guion, registro, reloj) se fija aquí y no se rehace después.

El perfil `mcp-fixture.json` declara las herramientas y mensajes específicos del adaptador para que el servidor reutilizable mantenga un único flujo de transporte y persistencia de prueba.


RED: `skills/knowledge-services/scripts/test_mcp_fake_server.py::test_arranca_en_loopback_y_libera_puerto_e_hilo` falló con AssertionError: el servidor MCP falso debe arrancar en loopback (assert None is not None). Salida de pytest: 26 failed in 3.86s (exit 1) · 2026-12-09.

**Evidencia archivada**: [execution-history.md](execution-history.md).

RED: `skills/knowledge-services/scripts/test_mcp_fake_server.py (fix1, m2–m4)` falló con 11 AssertionError: arranque con dos perfiles (too many values to unpack), recibo/lectura/ausencia y marca de recorte ajenos al perfil, y precedencia HTTP (421/403 antes de 307/404/401 y 415/421 en vez de 400). Pytest: 11 failed, 31 passed in 4.06s (exit 1). El 400 para text/plain se verificó en el código del SDK mcp 1.27.1, transport_security.py:92-112; orden exterior en repo knowledge-graphs, mcp/kairos_mcp/app.py:65-66 y auth.py:63-66 · 2026-12-09.


### T-04 — Cliente MCP genérico: transporte, guardarraíl de host, topes y plazos

- **Descripción**: `agent-kits/shared/mcp-client.py` (stdlib) con `initialize`, `tools/list` y `tools/call` contra exactamente `<base>/mcp/`, con `Authorization: Bearer`, `Content-Type: application/json`, `Accept: application/json, text/event-stream`, sin `Origin` y sin sobrescribir `Host`. Guardarraíl: solo hosts locales/privados salvo `allow_remote` (`https`, sin IMDS ni enlace local), sin redirecciones y sin proxy del entorno. Tope de cuerpo de 262.144 bytes sobre el cuerpo HTTP completo serializado una vez; tope de respuesta de 1 MiB; plazos separados de lectura (5 s) y escritura (40 s, siempre < 45 s); reloj inyectable. No sabe nada de Kairos.
- **Changelog**: Nuevo cliente MCP genérico sin dependencias para hablar con servidores de memoria por HTTP, con host local por defecto.
- **Estado**: completado
- **Cerrada**: 2026-12-10
- **Tiempo humano**: est. 11,4h · real —
- **Tiempo IA (ejec.)**: est. 3,9h · real 0,10h (medición parcial de RED)
- **Supervisión**: est. 0,97h (≈25 % IA) · real —
- **Previsión IA**: 2,57M in / 224k out tok · 22 €
- **Dependencias**: T-03
- **Tipo**: backend
- **Archivos**: `agent-kits/shared/mcp-client.py`, `agent-kits/shared/test_mcp_client.py`, `agent-kits/shared/test_mcp_client_http.py`, `skills/knowledge-services/scripts/test_nucleo_sin_backend_concreto.py`
- **Cubre (tests)**: —
- **Verificación**:
  - `python -m pytest -q agent-kits/shared/test_mcp_client.py skills/knowledge-services/scripts/test_nucleo_sin_backend_concreto.py` → verde (cabeceras, host, redirecciones, topes y plazos; núcleo sin Kairos)
  - `python -m pytest -q tests/test_hook_network_egress.py` → verde
  - (P-04) `python -m pytest -q agent-kits/shared/test_mcp_client_http.py` → verde: un llamador no MCP pide JSON a un endpoint HTTP del falso con la capa pública, con el mismo guardarraíl, topes y plazos

**Criterios de aceptación**
- [x] CA-03: todas las peticiones van a `<base>/mcp/` con barra final y las tres cabeceras; ninguna lleva `Origin`; no exige `Mcp-Session-Id`; `MCP-Protocol-Version` es la negociada o no va; no sigue redirecciones; el valor de la clave no aparece en ninguna salida, excepción ni log (búsqueda literal en todo lo capturado).
- [x] Host público sin `allow_remote`, `http` remoto, IMDS (`169.254.169.254`), enlace local y redirección se rechazan **antes** de conectar; un `HTTP(S)_PROXY` del entorno no se usa.
- [x] CA-25: un cuerpo multibyte justo por encima de 262.144 bytes no se envía; justo por debajo sí; una respuesta de más de 1 MiB se corta y se descarta con motivo. Ajuste A6 validado el 2026-12-09: la respuesta se corta en 2 MiB para admitir `structuredContent` y la segunda representación JSON con sangría. El tope de la solicitud se conserva.
- [x] CA-28 (plazos): con reloj inyectado, una escritura que tarda 35 s no es timeout; el plazo de escritura es 40 s y nunca ≥ 45 s; un timeout **tras enviar** se devuelve como `incierto`, no como fallo.
- [x] Cada resultado viene marcado como dato no confiable.
- [x] R-ADAPT: `mcp-client.py` no nombra a Kairos ni ninguna de sus herramientas; `test_nucleo_sin_backend_concreto.py` nace aquí con este fichero en su lista.
- [x] (P-04, spec aprobada de `docs/roadmap/2026-12-09-memoria-adaptadores/`) La capa HTTP de `mcp-client.py` (guardarraíl de host, topes de cuerpo y respuesta, plazos, sin redirecciones ni proxy del entorno) es una **función pública reutilizable** por adaptadores sin MCP (p. ej. un worker HTTP local o un bridge HTTP), documentada en su docstring; la capa MCP se construye sobre ella. Un test la usa sin JSON-RPC y comprueba que rechaza host público, redirección y respuesta sobre el tope igual que la capa MCP.

**Subtareas**
- [x] RED: cabeceras y destino exacto contra el falso
- [x] RED: batería de evasiones del guardarraíl (IPv6 mapeada, decimal, `localhost.` con punto, mayúsculas, usuario en la URL)
- [x] GREEN: transporte con `urllib` sin `ProxyHandler` ni redirecciones
- [x] Topes y plazos con reloj inyectable

**Notas**: ubicación decidida en el diseño (junto a `outbox.py` y `redact.py`). La guarda de host se escribe como **lista blanca** desde el primer commit (lección de `plugin-audit-2` T-06: las listas negras se cerraron forma a forma en 20 intentos). Patrón de módulo compartido cargable por ruta: `agent-kits/shared/outbox.py:476`.

RED: `agent-kits/shared/test_mcp_client.py` falló con 25 `AssertionError`. El falso no registró `initialize`, `tools/list` ni `tools/call`, y el esqueleto devolvió `None` al rechazar destinos. La ejecución junto con el control R-ADAPT devolvió `25 failed, 1 passed in 0.96s` (exit 1) · 2026-12-09.

RED: `agent-kits/shared/test_mcp_client_http.py` (P-04) falló con 13 `AssertionError`. El endpoint HTTP plano no recibió peticiones y el esqueleto no devolvió los motivos de rechazo. Pytest devolvió `13 failed in 0.77s` (exit 1) · 2026-12-09.

En RED también pasaron las 91 pruebas de `tests/test_hook_network_egress.py`.

**Evidencia archivada**: [execution-history.md](execution-history.md).

RED: `agent-kits/shared/test_mcp_client.py y tests/test_retired_backends_absent.py (fix1, I1–I2)` falló con 5 AssertionError: I1 señala test_nucleo_sin_backend_concreto.py por sus literales retirados; I2 devuelve fallo para cierre y cuerpo truncado tras enviar (esperado incierto) y para timeout y rechazo al conectar (esperado transitorio). Lote con test_mcp_client_http.py y R-ADAPT: 5 failed, 44 passed in 7.34s (exit 1) · 2026-12-09.


### T-05 — Clasificación de errores: HTTP por código, herramienta por regex anclada

- **Descripción**: el cliente clasifica los errores HTTP por código de estado (nunca por el cuerpo) y los `isError` con una tabla de reglas que le pasa quien lo usa (`re.fullmatch` sobre el mensaje entero, sin `$`). Extrae `retry_after` del texto y `Retry-After` de un 429 de proxy, lo acota a 1 s..24 h y avisa de `Deprecation: true`. El 401 es **terminal** (credencial rechazada): nunca se reintenta.
- **Changelog**: El cliente de memoria distingue clave rechazada, límites de tasa y caídas del servidor, y nunca confunde un error con un éxito.
- **Estado**: completado
- **Cerrada**: 2026-12-10
- **Tiempo humano**: est. 10,8h · real —
- **Tiempo IA (ejec.)**: est. 3,72h · real 0,05h
- **Supervisión**: est. 0,93h (≈25 % IA) · real —
- **Previsión IA**: 2,45M in / 213k out tok · 21 €
- **Dependencias**: T-04
- **Tipo**: backend
- **Archivos**: `agent-kits/shared/mcp-client.py`, `agent-kits/shared/test_mcp_client_errores.py`
- **Cubre (tests)**: `agent-kits/shared/test_mcp_client_errores.py`, `agent-kits/shared/test_mcp_client.py`
- **Verificación**:
  - `python -m pytest -q agent-kits/shared/test_mcp_client_errores.py` → verde: un caso por código HTTP (400, 401, 403, 406, 413, 421, 429, 502, 503, 504), con cuerpo HTML y vacío, uno por regla con texto añadido antes, después y con `\n` final
  - `python -m pytest -q agent-kits/shared/test_mcp_client.py` → verde

**Criterios de aceptación**
- [x] CA-23 (parte del cliente): los HTTP se clasifican por código aunque el cuerpo sea HTML o esté vacío; ningún error se trata como éxito; un `isError` sin regla que case es `fallo`, nunca ausencia.
- [x] CA-15: con `Rate limit exceeded [code=rate_limited retry_after=2]` o un 429 con `Retry-After: 2`, el cliente no vuelve a llamar antes de 2 s (reloj inyectado); texto añadido tras el corchete no casa.
- [x] La espera de un 429 o de `retry_after` se acota a [1 s, 24 h] y **no consume intentos** (el resultado es `transitorio(retry_after)`, distinto de un fallo).
- [x] HTTP 401 → `credencial_rechazada` (terminal, sin reintento ni backoff) con el remedio único «clave caducada, revocada o rotada: crea o rota la clave y actualiza el fichero»; el cuerpo nunca se imprime entero.
- [x] `Deprecation: true` se devuelve como aviso en el resultado.
- [x] (validación kairos 2026-12-09, A1) 202 sin cuerpo a `notifications/initialized` es éxito; 307 (no se sigue) → `configuracion` «la base no termina en `/mcp/` o redirige»; 404 HTTP → `configuracion` «`base_url` incorrecta», distinto del `Resource not found` de una herramienta; 415 → defecto del cliente.
- [x] (validación kairos 2026-12-09, A3) Los 429 se reconocen solo por `re.fullmatch` sobre el texto completo con el sufijo ` [code=<code> retry_after=<N≥1>]` (`limits.py:5-6, 30-34`), nunca por prefijo; `quota_exceeded` y `too_many_streams` siguen la misma forma (textos deducidos, pendientes de confirmar por Kairos). Ajuste de spec pendiente: CA-15 decía «reconoce por prefijo».
- [x] (validación kairos 2026-12-09, A7) El clasificador admite reglas con la bandera `(?s)` para mensajes multilínea con prefijo `Error executing tool <x>: …`; el `fullmatch` sigue cubriendo el mensaje entero.

**Subtareas**
- [x] RED: test parametrizado de códigos y de reglas
- [x] GREEN: clasificador por código y por tabla inyectada
- [x] Extracción y acotado de `retry_after`

**Notas**: la tabla de mensajes de Kairos **no** vive aquí: es dato del adaptador (`kairos_assets/errores.json`, T-06). El cliente solo aplica la tabla que recibe. Ver decisiones D-01 y D-03 del plan (401 terminal; 429 del hito B). Cierre de Fase 2: Lente C obligatoria.

RED: `agent-kits/shared/test_mcp_client_errores.py` falló con AssertionError: el HTTP 401 devuelve `fallo` en vez de `credencial_rechazada`, los `isError` quedan en `result` y se envía una segunda petición antes del plazo. Salida de `pytest -q --tb=line`: `56 failed, 2 passed in 3.33s` (exit 1) · 2026-12-09.

**Evidencia archivada**: [execution-history.md](execution-history.md).

RED: `agent-kits/shared/test_mcp_client_errores.py::test_fix1_acota_el_trabajo_de_la_regla_tolerante (fix1, m1)` falló con AssertionError: el espía de fullmatch de la regla tolerante de T-06 recibió longitudes de 16417, 65569, 131105, 16454 y 89 caracteres (tope de la prueba: 8192). El control corto devolvió transitorio y retry_after=17. Pytest del módulo: 1 failed, 58 passed in 3.52s (exit 1) · 2026-12-09.


---

## Fase 3 — Adaptador kairos: salud y lectura

**Estado**: completado · **Estimado**: 8,28h IA (6,9h base: implementación 3,1 · revisión 3 intentos 1,4 · corrección 2,4) · **Real**: — · **Coste est.**: 1.187 € · **Tokens est.**: 5,94M · **Lentes**: A + B + **C** (clave de lectura, red)

### T-26 — Mantenimiento: oráculo de privacidad al día con Kairos (83a2374)

- **Descripción**: la sesión kairos (m-040, 2026-12-09) indica que `ad7e33f`, el commit al que T-01 fijó el oráculo, está a mitad de la reapertura de su T-37. No trae la regla JWT lineal (d50baf8) ni las anclas de `_SAFE_VALUE`. El oráculo vigente es `server/memory_platform/privacy.py` en **83a2374** o posterior. Esta tarea vuelve a vendorizar esa versión en `agent-kits/shared/fixtures/privacy-oracle-copy.py`, con su commit y los dos sha256 (LF y bytes de origen) en la ficha, y repasa con ella el fuzz de superconjunto, la idempotencia y la deriva. Es lo primero de la Fase 3, porque la Fase 6 es la primera que publica.
- **Changelog**: La copia del comprobador de privacidad del servidor se actualiza a su versión vigente, y la redacción local sigue cubriendo todo lo que él detecta.
- **Estado**: completado
- **Cerrada**: 2026-12-10
- **Tipo**: backend
- **Tiempo IA (ejec.)**: est. 0,5h · real 0,10h (medición parcial de RED)
- **Dependencias**: T-01, T-02 (completadas)
- **Archivos**: `agent-kits/shared/fixtures/privacy-oracle-copy.py`, `agent-kits/shared/fixtures/redaction-server-copy.json`, `agent-kits/shared/test_redact_para.py`, `agent-kits/shared/redact.py` (solo si el oráculo nuevo detecta algo que hoy no se tapa)
- **Verificación**:
  - `python -m pytest -q -n 2 agent-kits/shared/test_redact_para.py agent-kits/shared/test_redact.py tests/test_copias_declaradas.py tests/test_redact_corpus_de_no_regresion_y_coste_lineal.py` → verde, con el oráculo de 83a2374
  - `KAIROS_REPO_DIR=<repo knowledge-graphs en 83a2374 o posterior> python tests/integration/privacy-oracle-drift.py` → `OK`

**Criterios de aceptación**
- [x] El oráculo vendorizado es byte a byte (normalizado a LF) el `privacy.py` de 83a2374, con su commit y los dos sha256 en la ficha.
- [x] El fuzz de superconjunto con semilla fija da 0 detecciones del oráculo nuevo sobre la salida de `redactar_para` / `redactar_estructura_para` / `preparar_envio`, y la redacción sigue siendo idempotente.
- [x] Si el oráculo nuevo detecta algo que hoy se escapa, se corrige en `redact.py` con RED → GREEN y coste lineal.


RED: `agent-kits/shared/test_redact_para.py::test_oraculo_presupuesto_de_reescaneo_del_json_anidado` falló con 3 failed in 0.85s (exit 1). AssertionError en redactar_para, redactar_estructura_para y preparar_envio. Las tres devuelven JSON anidado que el oráculo rechaza con invalid_capture_text al superar el presupuesto de reescaneo. · 2026-12-10.

**Evidencia archivada**: [execution-history.md](execution-history.md).


### T-06 — Adaptador `kairos`: contrato completo, tabla de errores y salud por capacidad

- **Descripción**: crear `skills/knowledge-services/backends/kairos.py` con las 6 funciones del contrato (las de escritura, de momento, devuelven «no implementado todavía» declarado, sin red) y `kairos_assets/errores.json` con la tabla de mensajes de la spec (regex, clase, extracción de `retry_after`). `health(cfg)` hace la salud por capacidad con llamadas reales de solo lectura (`capture_policy` con cada clave; `document_manifest(limit: 1)` con la de escritura) y devuelve el enum del contrato más una lista `capacidades` con nombre, estado, detalle y remedio. Nunca mira `serverInfo.version`.
- **Changelog**: El plugin incluye un adaptador para Kairos, apagado hasta que se configura, que comprueba cada capacidad con una llamada real de solo lectura.
- **Estado**: completado
- **Cerrada**: 2026-12-10
- **Tiempo humano**: est. 7,2h · real —
- **Tiempo IA (ejec.)**: est. 2,76h · real 0,05h RED y 0,13h GREEN inicial (medición parcial de GREEN inicial) + 0,08h GREEN del fix1 (ventana compartida con T-07)
- **Supervisión**: est. 0,69h (≈25 % IA) · real —
- **Previsión IA**: 1,82M in / 158k out tok · 16 €
- **Dependencias**: T-05
- **Tipo**: backend
- **Archivos**: `skills/knowledge-services/backends/kairos.py`, `skills/knowledge-services/backends/kairos_assets/errores.json`, `skills/knowledge-services/scripts/test_kairos_salud.py`, `agent-kits/shared/mcp-client.py` y `agent-kits/shared/test_mcp_client_errores.py` (deuda m5 de la revisión de la Fase 2, intento 2: un `gaierror` temporal, EAI_AGAIN, debe salir `transitorio`; y nota de la Lente C: `_without_bearer` también redacta las formas escapadas de la clave: JSON, URL y base64) · `skills/knowledge-services/scripts/test_backends_init.py` (el control T-10 «`backends/` solo trae `__init__.py`» pasa a aceptar exactamente los adaptadores incluidos por decisión de la spec, §342: hoy `kairos.py`, que se importa sin abrir red; el tipo de prueba sigue sin resolverse ahí)
- **Cubre (tests)**: —
- **Verificación**:
  - `python -m pytest -q skills/knowledge-services/scripts/test_kairos_salud.py` → verde (los cuatro escenarios de CA-21 y la tabla completa de errores)
  - `python -m pytest -q skills/knowledge-services/scripts/test_backends_init.py skills/knowledge-services/scripts/test_knowledge_sync.py` → verde

**Criterios de aceptación**
- [x] `cargar_adaptador("kairos")` carga el módulo y valida las 6 funciones sin tocar `backends/__init__.py`.
- [x] CA-21: sin `revoke_document` en `tools/list` solo la revocación sale degradada nombrando la herramienta; con `serverInfo.version: 0.0.0` nada cambia; con `tools/list` completo y `capture_policy` en error, la lectura sale degradada; herramientas y campos de más se ignoran.
- [x] CA-23 (parte del adaptador): cada mensaje de la tabla de la spec casa su clase con `re.fullmatch`; un mensaje con texto extra no casa.
- [x] CA-11 (salud): sin clave de escritura, las capacidades de escritura salen «sin clave de escritura» y no se hace ninguna llamada con otra clave.
- [x] Con configuración inválida, `health` devuelve `error` sin abrir red.
- [x] (validación kairos 2026-12-09, A7) `errores.json` incluye una regla `permanente` con `(?s)` para `Error executing tool <x>: <n> validation error for <x>Arguments\n…` (UUID mal formado, `tools.py:192-193`) y la forma con prefijo `Error executing tool <x>: Unknown tool: <x>` (`tools.py:183-184`); un test cubre ambas.
- [x] (validación kairos 2026-12-09, A3) Las reglas de 429 de `errores.json` exigen el sufijo `[code=… retry_after=N]`; `too_many_streams` se documenta como inalcanzable por MCP (ninguna herramienta abre flujos), con la regla presente por defensa.
- [x] (deuda m5 de la Fase 2) Un fallo de DNS temporal (`socket.gaierror` con EAI_AGAIN) se clasifica `transitorio` y uno definitivo (EAI_NONAME) sigue `fallo`. La clave Bearer no aparece en los errores ni en su forma literal ni escapada (JSON, URL o base64).

**Subtareas**
- [x] RED: carga por `type` y los cuatro escenarios de CA-21
- [x] `errores.json` con origen y fecha (contrato 0.4.1 y mensajes del hito B)
- [x] GREEN: `health` por capacidad dentro del tope de `/doctor`

**Notas**: contrato en `skills/knowledge-services/backends/README.md:61` (`health`) y `:84` (`puede_leer`). Patrón de adaptador: `skills/knowledge-services/scripts/fixtures/adaptador_prueba.py`. Los mensajes de cuota y de flujos del hito B se escriben con `fullmatch` y parte central tolerante hasta que Kairos publique el texto exacto (decisión D-03).


RED: `python -m pytest -q --tb=short skills/knowledge-services/scripts/test_kairos_salud.py agent-kits/shared/test_mcp_client_errores.py` falló con 60 AssertionError, 68 passed (exit 1, 6.69 s): faltan las funciones del contrato, el informe de salud y las reglas de errores, EAI_AGAIN devuelve fallo y la credencial de prueba aparece en JSON, URL y base64. usage-meter (Codex): 0,05 h IA y 6 min de reloj medidos en RED · 2026-12-10.

**Evidencia archivada**: [execution-history.md](execution-history.md).


RED: `skills/knowledge-services/scripts/test_kairos_salud.py::test_401_de_lectura_no_degrada_las_capacidades_de_escritura (fix1, I1)` falló con AssertionError: el 401 de lectura degrada publicación, revocación, reconciliación y captura con «Falta en tools/list». Pytest: 1 failed in 1.50s (exit 1). usage-meter (Codex): 0,01 h IA y 1 min de reloj · 2026-12-10.


### T-07 — Lectura con `--intent`: `puede_leer` y `consultar` con respaldo local

- **Descripción**: el router genérico de `knowledge-find.py` consulta **todos** los backends que declaran el intent (hoy devuelve el primero que responde, en orden alfabético de id) y combina sus aciertos. Además, implementar `puede_leer(cfg)` y `consultar(cfg, consulta)` en `kairos.py`: solo con la clave de lectura, `search`/`context` con `project_ids: [<project_id>]`, cada acierto con `id`, `estado`, `evidencia`, `ruta` y la marca de dato no confiable; ante cualquier fallo, cero aciertos y `motivo` no vacío para que el router degrade a local.
- **Changelog**: Los agentes pueden consultar la memoria de Kairos, y de varias memorias a la vez, con la clave de lectura, y siempre conservan los resultados locales si falla.
- **Estado**: completado
- **Cerrada**: 2026-12-10
- **Tiempo humano**: est. 9,0h · real —
- **Tiempo IA (ejec.)**: est. 3,24h · real 0,14h (GREEN, medido)
- **Supervisión**: est. 0,81h (≈25 % IA) · real —
- **Previsión IA**: 2,14M in / 186k out tok · 18 €
- **Dependencias**: T-06
- **Tipo**: backend
- **Archivos**: `skills/knowledge-services/backends/kairos.py`, `skills/knowledge-services/scripts/test_kairos_lectura.py`, `agent-kits/shared/knowledge-find.py`, `tests/test_knowledge_router_multi.py`, `skills/knowledge-services/scripts/test_nucleo_sin_backend_concreto.py`
- **Cubre (tests)**: —
- **Verificación**:
  - `python -m pytest -q skills/knowledge-services/scripts/test_kairos_lectura.py` → verde (respuesta envenenada, caída y cada mensaje transitorio)
  - `python -m pytest -q tests/test_knowledge_router_multi.py` → verde: dos adaptadores de prueba a la vez (combinación, deduplicación con las dos procedencias, uno caído, uno sin autorizar, uno lento dentro del plazo total, orden determinista y `--limit` tras combinar)
  - `python -m pytest -q tests/test_knowledge_router_read.py tests/test_knowledge_router.py tests/test_knowledge_find.py tests/test_knowledge_approved_retrieval.py skills/knowledge-services/scripts/test_nucleo_sin_backend_concreto.py` → verde (con un solo backend la salida no cambia)

**Criterios de aceptación**
- [x] CA-10: solo se usa la clave de lectura; un texto recuperado con forma de instrucción se presenta como dato y no cambia la salida del script.
- [x] CA-04 (lectura): con Kairos caído, con cada mensaje transitorio o con 502/503/504, `knowledge-find.py --intent` devuelve los aciertos locales con el motivo y exit 0 dentro del plazo.
- [x] Un 401 o un 404 de proyecto degradan a local con el remedio (D-01, D-02) y no se reintentan en la misma ejecución.
- [x] `knowledge-find.py` no cambia (el router ya exige `puede_leer`, `agent-kits/shared/knowledge-find.py:1482`). La petición del usuario del 2026-12-09 amplió el alcance: `knowledge-find.py` conserva la condición `puede_leer` al incorporar el router multibackend genérico descrito abajo.
- [x] (petición del usuario 2026-12-09, lectura con varios backends, 1) El router consulta **todos** los backends habilitados que declaran el intent y autorizan la lectura (`puede_leer`, `agent-kits/shared/knowledge-find.py:1482`), cada uno con su propio plazo y sin que uno lento bloquee a los demás; el total queda dentro del plazo de lectura de `/doctor` y de los agentes.
- [x] (petición del usuario 2026-12-09, lectura con varios backends, 2) Los aciertos se combinan con su procedencia (`backend`) y se deduplican por identidad: la misma entrada aprobada publicada en dos backends sale una vez, con las dos procedencias.
- [x] (petición del usuario 2026-12-09, lectura con varios backends, 3) El orden es determinista (mismo resultado en ejecuciones repetidas, sin depender de qué backend respondió antes) y `--limit` se aplica después de combinar.
- [x] (petición del usuario 2026-12-09, lectura con varios backends, 4) Un backend caído o sin autorización degrada con su motivo y los demás siguen; solo sin ninguno disponible se cae a local, como ahora.
- [x] R-ADAPT: el cambio en `knowledge-find.py` no nombra ningún backend ni tiene ramas por `type` (`knowledge-find.py` entra en `test_nucleo_sin_backend_concreto.py`); con un solo backend la salida es la de antes.
- [x] (validación kairos 2026-12-09, A5) `search` y `context` envían `semantic_budget_ms` ≈ 3000 para caber en el plazo de lectura de 5 s (el presupuesto semántico por defecto es 10 s, `retrieval.py:154-157`); una respuesta parcial («Degraded», `backends.semantic.status`) devuelve sus aciertos con el motivo, no cero aciertos. Test con el falso que degrada la parte semántica.

**Subtareas**
- [x] RED: CA-10 con respuesta envenenada del falso
- [x] RED: CA-04 lectura, un caso por mensaje y por código
- [x] GREEN: `puede_leer` y `consultar`
- [x] RED: dos adaptadores de prueba que responden a la vez en `tests/test_knowledge_router_multi.py`
- [x] GREEN: consulta de todos los backends, combinación, deduplicación y plazo total en el router (`backends_para_intent` y su bucle, `knowledge-find.py` ≈ 1453-1550)

**Notas**: `knowledge-find.py` es hotspot: el cambio se limita al bloque del router (`backends_para_intent` y el bucle que lo sigue). Origen: el usuario preguntó si funcionarían dos memorias activas a la vez (petición del usuario 2026-12-09, lectura con varios backends); la publicación y el envío episódico ya van por backend. La consulta en paralelo usa hilos de la stdlib con un plazo por backend acotado por el total.


RED: `skills/knowledge-services/scripts/test_kairos_lectura.py y tests/test_knowledge_router_multi.py` falló con 20 AssertionError. CA-10/A5: el CLI sirvió lo local en vez del acierto remoto. CA-04/D-01/D-02: no hubo consulta MCP y el motivo de servidor apagado indicó que el adaptador no expone consultar. Multi-backend: faltaron consultas, aciertos y motivos del segundo backend. Pytest: 14 failed in 6.72s y 6 failed in 1.63s (exit 1 en ambos) · 2026-12-10.

**Evidencia archivada**: [execution-history.md](execution-history.md).


RED: `tests/test_knowledge_router_multi.py::test_deduplica_por_id_y_version_con_procedencia_por_version y ::test_ocho_backends_bloqueados_no_impiden_responder_al_noveno (fix1, m1 y m2)` falló con 2 AssertionError: m1 devolvió solo v1 con a, b y c, en vez de v1 con a y v2 con b y c. m2 cayó a local sin el acierto del noveno backend. Pytest: 2 failed in 2.10s (exit 1). usage-meter (Codex): 0,01 h IA y 1 min de reloj · 2026-12-10.


### T-08 — Extensibilidad: adaptador `mcp-fixture` sobre el cliente genérico

- **Descripción**: adaptador de fixture `type: "mcp-fixture"` que reutiliza `mcp-client.py` con otro mapa de herramientas, cargado por `--backends-dir`; demuestra que otro MCP de memoria publica y lee sin tocar el núcleo ni el cliente.
- **Changelog**: Otro servidor de memoria por MCP se puede enchufar reutilizando el mismo cliente, sin tocar el núcleo.
- **Estado**: completado
- **Cerrada**: 2026-12-10
- **Tiempo humano**: est. 3,6h · real —
- **Tiempo IA (ejec.)**: est. 1,2h · real 0,02h RED, 0,07h GREEN y 0,02h de ajuste (medidos)
- **Supervisión**: est. 0,3h (≈25 % IA) · real —
- **Previsión IA**: 792k in / 69k out tok · 7 €
- **Dependencias**: T-07
- **Tipo**: test
- **Archivos**: `skills/knowledge-services/scripts/fixtures/mcp_fixture_backend/mcp_fixture.py`, `skills/knowledge-services/scripts/test_mcp_fixture_backend.py`
- **Cubre (tests)**: —
- **Verificación**:
  - `python -m pytest -q skills/knowledge-services/scripts/test_mcp_fixture_backend.py` → verde
  - `git diff --stat master -- skills/knowledge-services/scripts/knowledge-sync.py skills/knowledge-services/backends/__init__.py` → vacío

**Criterios de aceptación**
- [x] CA-16: el adaptador de fixture se carga por `--backends-dir`, publica y lee contra el falso sin tocar `knowledge-sync.py`, `backends/__init__.py` ni `mcp-client.py`.

**Subtareas**
- [x] RED: carga y publicación del `mcp-fixture`
- [x] GREEN: adaptador mínimo con su propio mapa de herramientas

**Notas**: este fixture prueba la reutilización del **cliente MCP** por otro servidor MCP. La extensibilidad sin MCP (setup, doctor, publicación y episódico) la prueba T-25.


RED: `skills/knowledge-services/scripts/test_mcp_fixture_backend.py` falló con 2 AssertionError, exit 1, 2.13 s. Publicación devuelve 2 al faltar el adaptador mcp-fixture y lectura recae en local por la misma causa. El falso genérico sí acepta el perfil explícito del fixture y guarda y recupera card_key vía shelf_put y shelf_get con el cliente MCP genérico. usage-meter (Codex) midió 0,02 h IA y 2 min de reloj · 2026-12-10.

**Evidencia archivada**: [execution-history.md](execution-history.md).

### T-09 — Prueba de integración real: arnés `kairos-it` (fase de lectura)

- **Descripción**: script `tests/integration/kairos-it.py` que la sesión kairos ejecuta a demanda contra una pila aislada y desechable. Lee `KAIROS_IT_URL`, `KAIROS_IT_PROJECT`, `KAIROS_IT_READ_KEY`, `KAIROS_IT_WRITE_KEY` (y opcional `KAIROS_IT_ALLOW_REMOTE=1`); escribe las claves en ficheros temporales privados fuera del proyecto, monta un proyecto temporal con su propio `.claude/knowledge-services/taxonomy.json` (nunca el `.claude/` del repo) y recorre, en esta fase, salud por capacidad y lectura. Sin variables: `kairos-it: OMITIDO (faltan KAIROS_IT_*)` y exit 0.
- **Changelog**: Nueva prueba de integración opcional contra un servidor Kairos de pruebas, que se omite sola si no se configura.
- **Estado**: completado
- **Cerrada**: 2026-12-10
- **Tiempo humano**: est. 3,0h · real —
- **Tiempo IA (ejec.)**: est. 1,08h · real 0,05h (GREEN)
- **Supervisión**: est. 0,27h (≈25 % IA) · real —
- **Previsión IA**: 710k in / 62k out tok · 6 €
- **Dependencias**: T-07
- **Tipo**: test
- **Archivos**: `tests/integration/kairos-it.py`, `tests/test_kairos_it_harness.py`
- **Cubre (tests)**: —
- **Verificación**:
  - `python tests/integration/kairos-it.py --fase lectura` (sin variables) → `kairos-it: OMITIDO …`, exit 0
  - `python -m pytest -q tests/test_kairos_it_harness.py` → verde: contra el servidor falso imprime `kairos-it: OK <n> comprobaciones` (exit 0); con una comprobación rota, `kairos-it: FALLO <comprobación>: <motivo>` (exit 1); ninguna clave en stdout, stderr ni en el proyecto temporal

**Criterios de aceptación**
- [x] La última línea es exactamente `kairos-it: OK <n> comprobaciones`, `kairos-it: FALLO <comprobación>: <motivo>` o `kairos-it: OMITIDO …`.
- [x] Los ficheros de clave se crean con permisos privados en un directorio temporal fuera del proyecto y se borran al salir, también tras un fallo.
- [x] El `.claude/` del repo no cambia (`git status --porcelain .claude` igual antes y después).
- [x] El nombre del fichero no empieza por `test_`: la CI no lo recoge como suite.
- [x] (validación kairos 2026-12-09, B3) Cada ejecución usa un nonce (de `KAIROS_IT_NONCE` o aleatorio, impreso al inicio) en los ID locales y en el slug del fixture, así que repetir el arnés nunca reutiliza un `event_id` ni un `document_id` con otro contenido.
- [x] (validación kairos 2026-12-09, B3 y A10) El arnés documenta en su `--help` los requisitos de la pila (proyecto con `capture_mode` `summary`/`full` puesto por un admin, permisos del dueño de la clave de escritura, `KAIROS_IT_WORKER=1` si el worker corre) y comprueba el `capture_mode` al empezar: si es `off`, las fases que escriben eventos dan `kairos-it: FALLO requisito: capture_mode …` en vez de un error opaco.

**Subtareas**
- [x] RED: test del arnés contra el falso (OK, FALLO, OMITIDO, fuga de clave)
- [x] GREEN: arnés con `--fase lectura`

**Notas**: decisión D-05 del plan. La sesión kairos confirmará en su pila la base MCP exacta (llega a kairos-mcp a través del proxy web); si `<base>/mcp/` difiere, avisa antes de dar resultados. Resultado opcional en `testing/kairos-it-fase3.md`.

RED: `tests/test_kairos_it_harness.py` falló con 13 failed (exit 1), todos por aserción: salidas OK/FALLO/OMITIDO ausentes, sin consulta MCP ni proyecto temporal observable, sin ficheros de clave, nonce, sonda capture_mode o ayuda de requisitos · 2026-12-10.

**Evidencia archivada**: [execution-history.md](execution-history.md).

---

## Fase 4 — /setup y /doctor

**Estado**: completado · **Estimado**: 6,24h IA (5,2h base: implementación 2,1 · revisión 3 intentos 1,2 · corrección 1,9) · **Real**: — · **Coste est.**: 785 € · **Tokens est.**: 4,47M · **Lentes**: A + B + **C** (rutas de clave, red)

### T-10 — Validación sin red de la configuración y paso guiado de `/setup`

- **Descripción**: dos funciones OPCIONALES nuevas del contrato de adaptador: `campos_config()` (campos que pide `/setup`, con tipo, ayuda y si es una ruta a un secreto) y `validar_config(cfg, raiz)` (sin red). Un script genérico nuevo, `skills/knowledge-services/scripts/backend-config.py --type <t> [--campos | --validar - --root <proyecto>]`, carga el adaptador por `type` con `cargar_adaptador` y las llama; sale 0, o 1 con los errores nombrando el campo. `kairos.py` implementa ambas (URL, `allow_remote`, `project_id`, rutas de las dos claves, journal, hitos). `/setup` recorre los campos del tipo elegido, valida con ese script y solo escribe `taxonomy.json` con exit 0; no nombra ningún backend. La comprobación en vivo (`capture_policy` con la clave de escritura) queda en `/doctor`.
- **Changelog**: `/setup` guía la activación de cualquier backend de memoria con los campos que declara su adaptador y rechaza, sin conectar, una configuración inválida.
- **Estado**: completado
- **Cerrada**: 2026-12-10
- **Tiempo humano**: est. 6,0h · real —
- **Tiempo IA (ejec.)**: est. 2,4h · real 0,14h
- **Supervisión**: est. 0,6h (≈25 % IA) · real —
- **Previsión IA**: 1,58M in / 138k out tok · 14 €
- **Dependencias**: T-06
- **Tipo**: backend
- **Archivos**: `skills/knowledge-services/backends/kairos.py`, `skills/knowledge-services/scripts/backend-config.py`, `skills/knowledge-services/scripts/test_backend_config.py`, `skills/knowledge-services/scripts/test_kairos_config.py`, `skills/knowledge-services/scripts/test_nucleo_sin_backend_concreto.py`, `skills/knowledge-services/scripts/test_backends_init.py`, `commands/setup.md`, `agent-kits/shared/templates/taxonomy.json`, `docs/agents/CONTRACTS.md`, `interop/**` (regenerado: `commands/` tocados). Fix1: `skills/knowledge-services/backends/README.md` (contrato opcional), `skills/knowledge-services/scripts/test_kairos_salud.py` y `skills/knowledge-services/scripts/test_kairos_lectura.py` (las claves ficticias deben cumplir la ACL privada de Windows).
- **Cubre (tests)**: —
- **Verificación**:
  - `python -m pytest -q skills/knowledge-services/scripts/test_backend_config.py skills/knowledge-services/scripts/test_kairos_config.py skills/knowledge-services/scripts/test_backends_init.py skills/knowledge-services/scripts/test_nucleo_sin_backend_concreto.py` → verde
  - `python scripts/export-interop.py --check` → exit 0 · `python -m pytest -q tests/test_export_interop.py tests/test_lint_plugin.py` → verde · `python scripts/lint_plugin.py` → sin errores

**Criterios de aceptación**
- [x] (revisión de la Fase 3, intento 1, nota de la Lente C) En Windows, un fichero de clave legible por otros usuarios (ACL con lectura para Everyone, Users o Authenticated Users) se rechaza o avisa igual que un modo POSIX abierto; hoy `kairos.py:46` solo lo comprueba en POSIX (CWE-732).
- [x] CA-02: `project_id` inválido, host público sin `allow_remote`, host remoto con `http` y ruta de clave dentro del proyecto se rechazan con un mensaje que nombra el campo, y `taxonomy.json` no se escribe.
- [x] Rutas de clave con `..`, enlaces simbólicos hacia dentro del proyecto o fichero inexistente también se rechazan; el contenido de la clave nunca se lee ni se imprime en la validación.
- [x] `/setup` describe el paso sin conectar, recorre los campos que declara el adaptador y remite a `/doctor` para la comprobación en vivo.
- [x] R-ADAPT: `backend-config.py`, `commands/setup.md`, `backends/__init__.py` y `knowledge-sync.py` no nombran a Kairos ni sus herramientas ni tienen ramas por `type` (`test_nucleo_sin_backend_concreto.py` y `test_backends_init.py` en verde); un adaptador sin `campos_config`/`validar_config` sigue cargando y `/setup` dice que no las declara.

**Subtareas**
- [x] RED: los cuatro casos de CA-02 y los de rutas de clave
- [x] GREEN: `backend-config.py` genérico y `campos_config`/`validar_config` en `kairos.py`
- [x] Paso de `commands/setup.md` (5-sexies) y regenerar `interop/`
- [x] Añadir `backend-config.py` a `test_nucleo_sin_backend_concreto.py`

**Notas**: decisión D-04 del plan (resuelve la pregunta abierta del diseño: script genérico por `type` con dos funciones opcionales del contrato; no `--propose-config`, que lee el `config` de un `taxonomy.json` ya escrito, ni un subcomando del adaptador, que obligaría a `/setup` a conocer el fichero del backend). Detalle archivado: [execution-history.md](execution-history.md) · SHA-256 `6b1430363cad`.


RED: `python -m pytest -q --tb=no -rs skills/knowledge-services/scripts/test_backend_config.py skills/knowledge-services/scripts/test_kairos_config.py skills/knowledge-services/scripts/test_backends_init.py skills/knowledge-services/scripts/test_nucleo_sin_backend_concreto.py` falló con 20 AssertionError por la ausencia de backend-config.py, las funciones opcionales y el paso guiado de /setup. Pytest: 20 failed, 12 passed, 1 skipped in 1.60s (exit 1). Los tres casos de ACL prepararon claves ficticias con icacls en directorios temporales. El caso de modo POSIX se omitió en Windows. usage-meter (Codex) devolvió fuente estimada sin contadores de uso · 2026-12-10.

**Evidencia archivada**: [execution-history.md](execution-history.md).

RED: `python -m pytest -q --tb=short skills/knowledge-services/scripts/test_kairos_config.py skills/knowledge-services/scripts/test_backend_config.py -k fix1` falló con 12 AssertionError (fix1). I1: 7 ACE simuladas y 1 ACL real con icacls conservaron acceso para SID ajenos a la lista blanca. I2: faltó el contrato opcional en ambos documentos. m1: la clave con más de un enlace obtuvo exit 0. m2: faltó --consultar-servidor junto a --avisos-grupo en /setup. Pytest: 12 failed, 3 passed, 20 deselected in 2.94s (exit 1). usage-meter (Codex) midió la pasada conjunta T-10/T-11 en 0,03 h IA y 3 min de reloj · 2026-12-10.



RED: `skills/knowledge-services/scripts/test_kairos_config.py y test_backend_config.py (-k fix2)` falló con AssertionError en I3 (mkdir y mkdtemp: read_key_file rechazado, 1 == 0), m7 (FILE_WRITE_DATA, FILE_APPEND_DATA, GENERIC_WRITE y DELETE para otro SID: True is False) y m8 (la CLI entrega . y hijo/.. sin resolver y ambos contratos omiten la garantía). Windows, Python 3.13: 10 failed, 35 deselected in 19.62s (exit 1) · 2026-12-10.


### T-11 — `/doctor`: una fila por capacidad con veredicto y remedio

- **Descripción**: el bloque genérico de capacidades de `doctor.py` pinta, si `health` trae la lista opcional `capacidades`, una fila por capacidad con su veredicto y remedio, sin nombrar ningún backend. `kairos.py` aporta los remedios: captura apagada, falta de `write`, «no verificable sin publicar», 401, 403/404 por permisos, 404 de proyecto no visible, 421/403 de origen, `Deprecation` y `pendiente` antiguo en la cola.
- **Changelog**: `/doctor` muestra el estado de cada capacidad de la memoria externa con el remedio concreto.
- **Estado**: completado
- **Cerrada**: 2026-12-10
- **Tiempo humano**: est. 9,0h · real —
- **Tiempo IA (ejec.)**: est. 3,84h · real —
- **Supervisión**: est. 0,96h (≈25 % IA) · real —
- **Previsión IA**: 2,53M in / 220k out tok · 22 €
- **Dependencias**: T-10
- **Tipo**: backend
- **Archivos**: `agent-kits/shared/doctor.py`, `agent-kits/shared/test_doctor.py`, `skills/knowledge-services/scripts/test_nucleo_sin_backend_concreto.py`, `skills/knowledge-services/backends/kairos.py`, `skills/knowledge-services/scripts/test_kairos_doctor.py`, `agent-kits/shared/capabilities.py`, `agent-kits/shared/doctor-reference.md`, `docs/reference/doctor.md` (puntero ES), `docs/en/reference/doctor.md`, `skills/knowledge-services/backends/README.md`, `docs/TOKEN-EFFICIENCY.md` y `docs/en/TOKEN-EFFICIENCY.md` (medición vigente de la referencia)
- **Cubre (tests)**: —
- **Verificación**:
  - `python -m pytest -q skills/knowledge-services/scripts/test_kairos_doctor.py agent-kits/shared/test_doctor.py agent-kits/shared/test_capabilities.py tests/test_doctor_notes_in_docs.py` → verde
  - `python -m pytest -q tests/test_hook_network_egress.py` → verde

**Criterios de aceptación**
- [x] CA-01: sin backend `kairos` declarado, `/doctor`, `knowledge-find.py` y los hooks no abren ninguna conexión (socket espía) y la capacidad sale «desactivada».
- [x] CA-12 (ramas de `/doctor`): `capture_mode: off` → «la captura del proyecto está apagada; un admin debe activarla en Kairos»; distinto de `off` con `capture_allowed: false` → «a la clave de escritura, o a su usuario en el proyecto, le falta `write`».
- [x] CA-27: 421, 403 por origen y `Deprecation: true` salen ⚠️ con el remedio de la spec (`MEMORY_ALLOWED_ORIGINS` → `KAIROS_ALLOWED_ORIGINS`, recrear el servicio MCP, proxy que conserve `Host`; o cambiar `base_url`).
- [x] 401 → remedio único «clave caducada, revocada o rotada: crea o rota la clave y actualiza el fichero», sin distinguir causas; 404 de proyecto → «el proyecto no existe o el propietario de la clave perdió el acceso» (las dos posibilidades); `Operation not permitted` → «el permiso efectivo es la intersección de los scopes de la clave con los permisos actuales de su propietario; falta `<scope>`». Ampliación A2 validada el 2026-12-09: la herramienta comunica el 404 de proyecto como `Resource not found`. También puede indicar que el proyecto no figura en los `project_ids` de la clave.
- [x] R-ADAPT: `doctor.py` y `commands/doctor.md` no nombran a Kairos ni sus herramientas y no tienen ramas por `type`; las filas y los remedios salen de lo que devuelve `health`; todo dentro del tope de tiempo de `/doctor` y sin red extra.
- [x] (validación kairos 2026-12-09, A2) La pérdida de permisos se diagnostica por el error de herramienta (`Operation not permitted` / `Resource not found`), no por HTTP 403/404; un HTTP 403 solo da el remedio de origen (sin `Origin` no hay 403 HTTP de permisos) y un HTTP 404 da «`base_url` incorrecta» (A1).

**Subtareas**
- [x] RED: CA-01 con socket espía, CA-12 ramas, CA-27, 401 y 404
- [x] GREEN: lista opcional `capacidades` en el bloque genérico (`doctor.py:1977`)
- [x] Remedios en `kairos.py`
- [x] Documentar el campo opcional en `backends/README.md` y la referencia de `/doctor` (ES y EN)
- Aviso M8: traspasado a T-13 (criterio M8, con `kairos.py` y `test_kairos_doctor.py` en sus Archivos) en la revisión de la Fase 4, intento 1, gap m6.

**Notas**: `doctor.py` es el hotspot n.º 1: el cambio se limita a `_linea_capacidad_backend` y a una función nueva. `capabilities.py` solo se toca si el registro necesita la entrada; si no, se quita de `Archivos` con nota. Decisiones D-01 y D-02. Piezas que describen (E17): `agent-kits/shared/capabilities.py`, `docs/agents/knowledge-curator.md`, `skills/knowledge-services/backends/README.md`.

RED: `python -m pytest -q --tb=short skills/knowledge-services/scripts/test_kairos_doctor.py skills/knowledge-services/scripts/test_nucleo_sin_backend_concreto.py agent-kits/shared/test_doctor.py::test_ca01_sin_backend_doctor_y_knowledge_find_no_abren_red agent-kits/shared/test_doctor.py::test_doctor_pinta_una_fila_por_capacidad_de_health` → `14 failed, 11 passed in 2.01s` (exit 1). Los 14 fallos son `AssertionError` por la fila desactivada ausente, la agregación de capacidades o las diferencias de veredicto y remedio. HTTP 401, HTTP 404 y la neutralidad del núcleo ya pasan. El socket espía registró cero intentos en CA-01 y las respuestas MCP se simularon en memoria. `usage-meter` (Codex) registró 0,03 h IA y 3 min de reloj · 2026-12-10.

**Evidencia archivada**: [execution-history.md](execution-history.md).

RED: `python -m pytest -q --tb=short agent-kits/shared/test_doctor.py -k fix1` falló con 2 AssertionError (fix1). m3: falta la fila de aviso de cola con estado pendiente. m4: el detalle de la excepción de health conserva controles y texto más allá del recorte. Pytest: 2 failed, 246 deselected in 1.79s (exit 1). Medición conjunta con T-10 · 2026-12-10.


**Verificación tras el GREEN fix2 de T-10 (2026-12-10)**

- `test_kairos_doctor.py`, `test_doctor.py`, `test_capabilities.py` y `test_doctor_notes_in_docs.py` → `282 passed, 1 skipped in 315.51s`. La prueba del bit ejecutable omitida en Windows pasó en WSL junto a la verificación de configuración indicada en T-10.
- `test_hook_network_egress.py`, `test_kairos_salud.py`, `test_kairos_lectura.py` y `test_kairos_it_harness.py` → `184 passed in 153.67s`.

---

## Fase 5 — Motor de entrega reutilizable

**Estado**: completado · **Estimado**: 5,04h IA (4,2h base: implementación 1,6 · revisión 3 intentos 1,0 · corrección 1,6) · **Real**: — · **Coste est.**: 479 € · **Tokens est.**: 3,61M · **Lentes**: A + B + **C** (estado durable)

### T-12 — `_delivery.py`: colas por identidad sobre `outbox.py` y conciliación remota primero

- **Descripción**: motor genérico en `skills/knowledge-services/backends/_delivery.py`: `encolar(cola, clave, cuerpo)` idempotente con cuerpo inmutable y `drenar(cola, consumidor, cfg, reloj, max_registros, max_segundos)` que reclama solo la menor versión pendiente de cada grupo, llama primero `estado_remoto` y aplica las transiciones del diseño con el resultado tipado (`completo`, `pendiente`, `ausente`, `terminal`, `transitorio`, `permanente`, `configuracion`, `incierto`). Reglas M1, M2, M4 y M6; nunca llama `reencolar_o_dead_letter`. Un segundo consumidor falso **sin MCP** prueba la reutilización.
- **Changelog**: Nuevo motor de entrega reutilizable que concilia con el servidor antes de reenviar y nunca descarta una entrega incierta.
- **Estado**: completado
- **Cerrada**: 2026-12-10
- **Tiempo humano**: est. 6,0h · real —
- **Tiempo IA (ejec.)**: est. 3,36h · real 0,10h (GREEN)
- **Supervisión**: est. 0,84h (≈25 % IA) · real —
- **Previsión IA**: 2,22M in / 193k out tok · 19 €
- **Dependencias**: T-02
- **Tipo**: backend
- **Archivos**: `skills/knowledge-services/backends/_delivery.py`, `skills/knowledge-services/scripts/test_delivery.py`, `skills/knowledge-services/scripts/fixtures/consumidor_falso.py`, `skills/knowledge-services/scripts/test_nucleo_sin_backend_concreto.py`, `skills/knowledge-services/scripts/test_backends_init.py` (el control de adaptadores incluidos debe distinguir los módulos privados `_*.py`, que el cargador nunca toma, de los adaptadores)
- **Cubre (tests)**: —
- **Verificación**:
  - `python -m pytest -q skills/knowledge-services/scripts/test_delivery.py` → verde (transiciones, M1, M2, M4, M6, purga de `done/` con patrones cambiados)
  - `python -m pytest -q agent-kits/shared/test_outbox.py tests/test_outbox_red_line_and_published_figures.py skills/knowledge-services/scripts/test_knowledge_sync_replay.py` → verde · `git diff --stat master -- agent-kits/shared/outbox.py skills/knowledge-services/scripts/knowledge-sync.py` → vacío

**Criterios de aceptación**
- [x] El cargador nunca toma `_delivery.py` como adaptador (`_TIPO_VALIDO_RE` no admite `_`); test explícito.
- [x] M1: por grupo solo se reclama la menor versión; una edición local se encola como `v+1` sin tocar el cuerpo de `v`.
- [x] M2: un conflicto en respuesta a `enviar` vuelve a llamar `estado_remoto` antes de clasificar.
- [x] M4: tras `incierto`, ≥ 60 s antes de conciliar; un `ausente` en ese plazo cuenta como `incierto`; como mucho dos reenvíos por drenaje.
- [x] M6: un `transitorio` o `retry_after` al consultar el estado para **todo** el drenaje; `ceder_paso` con el plazo, sin tocar intentos ni ir a dead-letter. Ampliación A4 validada el 2026-12-09: un 429 o `retry_after` en la consulta o el envío detiene el drenaje de esa credencial. La tasa y la cuota son por clave.
- [x] Riesgo 1 del diseño: purgar `done/` y reencolar la misma identidad con otra redacción no reenvía (el remoto dice `completo`).
- [x] El motor no importa `mcp-client.py` ni lee un mensaje de error (test de importaciones).
- [x] R-ADAPT: `_delivery.py` no nombra a Kairos ni sus herramientas (añadido a `test_nucleo_sin_backend_concreto.py`); el consumidor falso de los tests no usa MCP.
- [x] (validación kairos 2026-12-09, A4) `quota_exceeded` bloquea solo las escrituras de esa credencial hasta su plazo; las lecturas (T-07) siguen. El tope del drenaje cuenta llamadas (`max_llamadas`, ≈ 3 por registro: estado, envío y conciliación), no solo registros, para no agotar el cubo de la clave de escritura.
- [x] (validación kairos 2026-12-09, A13) M4 se documenta (docstring y `design.md`) como espera de cortesía: la corrección de la entrega incierta descansa en que reenviar el mismo cuerpo es idempotente (documentos y eventos), no en los 60 s, porque `KAIROS_API_TIMEOUT` llega a 600 s. Un test con la espera a 0 comprueba que el reenvío idéntico no duplica ni da conflicto en el falso.

**Subtareas**
- [x] RED: tabla de transiciones con el consumidor falso y reloj inyectado
- [x] GREEN: `encolar` y `drenar` sobre `escribir`, `ceder_paso`, `completar` y `dead_letter`
- [x] Topes de drenaje por número y tiempo

**Notas**: primitivas en `agent-kits/shared/outbox.py:476` (`escribir`), `:683` (`ceder_paso`), `:636` (`dead_letter`), `:1016` (`completar`). `BACKOFF_MAX_S = 3600` (`outbox.py:219`): un plazo mayor se aplaza por tramos (diseño). Familia de defectos de LES-016: colas durables; presupuestada la corrección como la partida mayor de la fase.


RED: `skills/knowledge-services/scripts/test_delivery.py::test_tabla_de_transiciones[completo]` falló con AssertionError (ninguna llamada a estado_remoto en lugar de la conciliación esperada). Pytest: 27 failed, 12 passed in 1.64s · 2026-12-10.

**Evidencia archivada**: [execution-history.md](execution-history.md).

RED: `python -m pytest -q --tb=short skills/knowledge-services/scripts/test_delivery.py -k "fix1 or m6_para_toda or a4_cuota_detiene"` falló con 8 AssertionError (fix1, I2, m1 y m3). I2 reclamó 0 sobres en dos drenajes de 5 s con 2.000 sobres y reloj simulado (sonda real, 0 registros en 5,032 s). m1 guardó 50.027 caracteres con controles donde se esperaban 400 saneados. m3 dejó el aplazamiento en el sobre y la segunda credencial hizo 0 llamadas tras un 429 o una cuota. Pytest devolvió 8 failed, 2 passed, 27 deselected in 14.20s (exit 1). usage-meter (Codex) midió la pasada conjunta T-12/T-13 en 0,09 h IA y 8 min de reloj · 2026-12-10.


RED: `skills/knowledge-services/scripts/test_delivery.py::test_fix2_m7_drena_la_version_elegible_mas_antigua_con_entrada_sostenida` falló con AssertionError (fix2, m7). Tras 4 drenajes con 33 altas por drenaje, la v2 elegible seguía pendiente aunque se confirmaron 3 v1 más nuevas. La v2 bloqueada por una v1 pendiente no se reclamó (control M1). Lote RED conjunto: 4 failed, 74 deselected in 8.01s (exit 1). usage-meter (Codex) midió la pasada conjunta T-12/T-13 en 0,06 h IA y 4 min de reloj · 2026-12-10.


### T-13 — Contexto de acceso, credencial rechazada y configuración retenida

- **Descripción**: el motor guarda el contexto de acceso por (huella de la clave, `project_id`) con invalidación (M5) y retiene sin dead-letter los registros de `configuracion` (M7). Un 401 marca la huella como rechazada en el estado del motor: ninguna ejecución posterior con la misma huella hace peticiones de escritura y el informe da el remedio; al cambiar el fichero de clave (huella nueva) se reanuda. Avisos por antigüedad de `pendiente` (M8) para `--status` y `/doctor`.
- **Changelog**: Una clave rechazada detiene los envíos sin perder nada; al renovar la clave se reanudan solos.
- **Estado**: completado
- **Cerrada**: 2026-12-10
- **Tiempo humano**: est. 3,0h · real —
- **Tiempo IA (ejec.)**: est. 1,68h · real 0,15h (GREEN)
- **Supervisión**: est. 0,42h (≈25 % IA) · real —
- **Previsión IA**: 1,11M in / 96k out tok · 10 €
- **Dependencias**: T-12
- **Tipo**: backend
- **Archivos**: `skills/knowledge-services/backends/_delivery.py`, `skills/knowledge-services/scripts/test_delivery_acceso.py`, `skills/knowledge-services/backends/kairos.py` (fila M8 en `health.capacidades`), `skills/knowledge-services/scripts/test_kairos_doctor.py` (traspasados de T-11 en la revisión de la Fase 4)
- **Cubre (tests)**: —
- **Verificación**:
  - `python -m pytest -q skills/knowledge-services/scripts/test_delivery_acceso.py skills/knowledge-services/scripts/test_delivery.py` → verde

**Criterios de aceptación**
- [x] M5: el acceso probado es por (huella, `project_id`), nunca global; un 401, `Operation not permitted` o `Resource not found` de autorización lo invalida.
- [x] 401: cero peticiones de escritura en ejecuciones posteriores con la misma huella; los registros siguen en la cola (no dead-letter); con huella nueva se drenan.
- [x] M7: `configuracion` retiene el registro, nunca lo manda a dead-letter ni lo cuenta como ausencia.
- [x] La huella es un hash; el valor de la clave nunca se escribe en el estado ni en la cola.
- [x] M8: un `pendiente` con antigüedad sobre el umbral aparece en el estado que leen `--status` y `/doctor`. `/doctor` lo pinta como una fila ⚠️ de la capacidad de entrega, con la antigüedad y el remedio («el worker de Kairos puede estar parado»), y un test de `test_kairos_doctor.py` lo cubre.

**Subtareas**
- [x] RED: 401 con misma huella y con huella nueva; permisos retirados; M7
- [x] GREEN: contexto por (huella, proyecto) y marca de huella rechazada

**Notas**: decisiones D-01 y D-02 del plan (ampliación del resultado `configuracion` del diseño con la huella rechazada persistida). Cierre de Fase 5: Lente C obligatoria.

RED: `python -m pytest -q --tb=short skills/knowledge-services/scripts/test_delivery_acceso.py skills/knowledge-services/scripts/test_kairos_doctor.py::test_m8_doctor_avisa_de_la_entrega_pendiente_antigua` falló con 11 AssertionError (11 failed in 5.52s, exit 1). El 401 deja continuar y vuelve a usar la misma huella tras recargar, falta el contexto por huella y proyecto en los casos M5/M7 y faltan las huellas SHA-256, la antigüedad de M8 y la fila de entrega de /doctor. El test de persistencia busca ambas claves ficticias en los nombres y contenido de todos los archivos de estado y cola. usage-meter (Codex) midió 0,05 h IA y 3 min de reloj · 2026-12-10.

**Evidencia archivada**: [execution-history.md](execution-history.md).

RED: `python -m pytest -q --tb=short skills/knowledge-services/scripts/test_delivery_acceso.py skills/knowledge-services/scripts/test_kairos_doctor.py -k "fix1 or persiste_el_hash or marca-legible"` falló con 14 AssertionError (fix1, I1, I3, m2 y m4). I1 omitió la sonda de acceso y su clasificación 401/configuración. I3 leyó 2.000 marcas, falló ante marcas corruptas y health consumió 1,25 s simulados de un plazo de 1 s (la sonda real de estado tardó 82,435 s). m2 guardó literal el valor hexadecimal de 64 caracteres. m4 conservó el permiso de lectura de Everyone en la DACL real de .delivery. Pytest devolvió 14 failed, 1 passed, 22 deselected in 14.97s (exit 1). Medición conjunta con T-12 · 2026-12-10.


RED: `skills/knowledge-services/scripts/test_delivery_acceso.py::test_fix2_i4_estado_encuentra_el_pendiente_mas_antiguo_con_pocas_entradas y skills/knowledge-services/scripts/test_kairos_doctor.py::test_fix2_m6_health_informa_de_la_entrega_si_las_sondas_agotan_el_plazo` falló con 3 AssertionError (fix2, I4 y m6). I4 recorrió 43 entradas con un tope de prueba de 8 tanto al consultar tras recargar como tras simular una caída entre completar y limpiar la marca. m6 devolvió 0 filas de entrega al agotarse el plazo de 1 s (se esperaba 1). Lote RED conjunto: 4 failed, 74 deselected in 8.01s (exit 1). Medición conjunta con T-12 · 2026-12-10.


---

## Fase 6 — Publicación documental

**Estado**: completado · **Estimado**: 12,12h IA (10,1h base: implementación 3,4 · revisión 3 intentos 2,0 · corrección 4,7) · **Real**: — · **Coste est.**: 1.449 € · **Tokens est.**: 8,69M · **Lentes**: A + B + **C** (red, secretos, estado durable)

### T-27 — Mantenimiento: oráculo de privacidad al día con el T-42 cerrado de Kairos

- **Descripción**: la revisión de la Fase 3 (intento 1, m4) vio que Kairos cambió con T-42 fix2 (6506afd, ed603c6, d549dac) y después con fix3 su presupuesto de reescaneo: ahora es por cadena y cuenta las claves. Con el oráculo de 83a2374, el cliente acepta un JSON que el servidor nuevo rechaza con «Serialized privacy input exceeds its scan budget». Esta tarea, que va antes de la primera publicación (Fase 6) y se hace cuando Kairos cierre T-42, vendoriza el `privacy.py` de esa versión (commit y los dos sha256 en la ficha), adapta `_validar_reescaneo` al presupuesto nuevo y añade a `errores.json` la regla del mensaje nuevo. También contrasta el caso de un JSON demasiado profundo para `json.loads` (`RecursionError`).
- **Changelog**: La redacción local vuelve a coincidir con el comprobador de privacidad vigente de Kairos y el plugin reconoce su nuevo mensaje de rechazo.
- **Estado**: completado
- **Cerrada**: 2026-12-11
- **Tipo**: backend
- **Tiempo IA (ejec.)**: est. 0,6h · real 0,18h (medición parcial de la sesión que abrió la ventana)
- **Dependencias**: T-26 (completada); T-42 de Kairos cerrado (lo confirma la sesión kairos por el tablero)
- **Oráculo fijado (sesión kairos, 2026-12-10, fase 8 cerrada):** el commit **`4417ef8`** de la rama `feat/access-control`, ya en remoto. De él se vendorizan:
  - `server/memory_platform/privacy.py`;
  - `client/lib/privacy.mjs`;
  - `docs/contracts/redaction-cases.json` (`schema: kairos/redaction-cases/v2`, con `notes`, `token_boundaries` y `cases`; se lee con un parser JSON).

  Lo comprobó kairos en el cierre: 0 divergencias entre servidor y cliente en 120.000 entradas, idempotencia con `changed=False` y nuestros 4 identificadores marcados como «no redactar».

  Novedades que la redacción local debe cubrir como superconjunto:
  - una frontera de inicio de token única: escapes con barra invertida, `%XX`/`%25XX`/`%uXXXX`, `\uXXXX`/`\xXX`/`\UXXXXXXXX` y CSI, en crudo o escapado;
  - flags `--n=v`, `--n v`, `-n=v`, `-D…n=v` y `${X:-n=v}`;
  - el valor sin comillas acaba en un espacio o en `; , ) } ]`, y un booleano exacto no es secreto;
  - YAML: bloques, ancla, etiqueta y continuaciones de un escalar plano;
  - `curl` por su nombre base, también tras `sudo` o `env`, con argv en JSON o Python, `-U`/`--proxy-user` y las continuaciones con acento grave y `^`;
  - entropía en contexto que excluye hex, UUID, ULID canónico, rutas y valores hechos de palabras.

  Aviso: la fase 9 (T-50) de Kairos volverá a tocar `privacy.py`.
- **Nota de coordinación (sesión kairos, 2026-12-10, fase 9)**: T-50 cambia `privacy.py` (147bb44, en revisión con T-53; puede volver a cambiar y nos pasarán el commit de cierre). Frente a 4417ef8: `redact_log` redacta un secreto que aparezca como nombre de propiedad JSON (también en el repr de un dict); `has_sensitive` revisa las CLAVES de `structured` con las reglas de valor (prefijo de proveedor, JWT, `mp_`), no con las de nombre, y una clave con secreto da 422 `sensitive_source_requires_review`; `sanitize_payload` no renombra claves. Fuzz de kairos: 0 diferencias de saneamiento en 160.000 entradas. **Qué se vendoriza:** el commit de cierre de la fase 9 si llega antes de empezar esta tarea; si no, 4417ef8, y el criterio de claves queda pendiente hasta ese commit.
- **Nota de coordinación (sesión kairos, 2026-12-10)**:
  - **Qué se vendoriza:** solo el commit de cierre de su fase 8 (T-48), ya en remoto. Incluye `privacy.py`, `privacy.mjs` y `docs/contracts/redaction-cases.json`. `4cbf17c` no es estable y su SHA desaparecerá, porque reescriben commits locales.
  - **Cargador:** `redaction-cases.json` lleva escapados los prefijos de proveedor, así que se lee con un parser JSON, nunca buscando cadenas en crudo.
  - **Ya fijo en la fase 8:**
    - nuestros 4 identificadores constan como «no redactar»;
    - `mp_[A-Za-z0-9_-]{43,}`;
    - `hf_` con ≥ 30 alfanuméricos y `npm_` con ≥ 36;
    - `sk-` con 32 como mínimo a cada lado;
    - Bearer con 16;
    - entropía f = 0,84 × log2(min(n, 64)), solo en contexto de clave, excluyendo hex, UUID y ULID.
  - **Fase 9 (T-50):** volverá a tocar `privacy.py`. Si T-16 cae después, nos avisan de ese commit.
  - **Arnés de lectura:** kairos ejecutará `kairos-it --fase lectura` sobre ese mismo commit, en una pila aislada `kairos-acc-*`.
- **Confirmación del 2026-12-11**: se fija el cierre de T-53, `2a74c233e46ff78d8d925df783a0e03a2a75452e`, fusionado en `06dca6e`. Los tres blobs coinciden con `380fde5`. El oráculo de privacidad detecta claves secretas en `structured`. En el ingreso del servidor, una propiedad extra directa o anidada da 422 `invalid_observation` por el esquema. Una clave secreta en JSON serializado dentro de un campo permitido, como `narrative`, da 422 `sensitive_source_requires_review`.
- **Archivos**: `agent-kits/shared/fixtures/privacy-oracle-copy.py`, `agent-kits/shared/fixtures/redaction-server-copy.json`, `agent-kits/shared/fixtures/privacy-client-copy.mjs`, `agent-kits/shared/fixtures/redaction-cases-copy.json` (copias del cliente y del contrato, registradas en la ficha), `agent-kits/shared/redact.py`, `agent-kits/shared/test_redact_para.py`, `skills/knowledge-services/backends/kairos_assets/errores.json`, `skills/knowledge-services/scripts/test_kairos_salud.py`, `skills/knowledge-services/scripts/test_kairos_config.py` (nota de la revisión de la Fase 4, intento 3: los casos `interior` y `enlace` de `test_rechaza_rutas_de_clave` deben crear la clave con ACL privada para aislar la comprobación de rutas)
- **Verificación**:
  - `python -m pytest -q -n 2 agent-kits/shared/test_redact_para.py agent-kits/shared/test_redact.py tests/test_copias_declaradas.py tests/test_redact_corpus_de_no_regresion_y_coste_lineal.py skills/knowledge-services/scripts/test_kairos_salud.py` → verde
  - `KAIROS_REPO_DIR=<knowledge-graphs con T-42 cerrado> python tests/integration/privacy-oracle-drift.py` → `OK`

**Criterios de aceptación**
- [x] (fix3 de T-48 de Kairos, 2026-12-10) La redacción local cubre como superconjunto: escalares planos multilínea, bloque tras contexto de entropía (`sig: |`), flags de línea de órdenes con nombre de secreto (`--password=`, `--api-key v`, `-D…password=`, `${X:-password=…}`), el valor sin comillas que acaba en espacio o en `; , ) } ]`, y la idempotencia. El contrato se lee como `kairos/redaction-cases/v2`.
- [x] El oráculo vendorizado es el `privacy.py` del T-42 cerrado, con commit y los dos sha256 en la ficha.
- [x] La sonda `{"nota": <JSON en 5 capas>, "relleno": "x"*20000}` y los casos del fuzz de superconjunto dan la misma decisión en local que en el oráculo (acepta o `RedaccionInvalida`), sin perder redacciones y con coste lineal.
- [x] `errores.json` clasifica «Serialized privacy input exceeds its scan budget» con `re.fullmatch`, y un test lo cubre.
- [x] (deuda del intento 6 de la Fase 6, Minor de D) Los nombres encadenados por CR no disparan el coste de la redacción YAML: 1 MiB de `k` + CR repetido tarda lo mismo que en a6183bb (≈ 1 s, hoy 33 s), con un test de coste que lo cubra (`scratchpad/km/rev/f13/cost3.py`; `agent-kits/shared/redact.py:503-505,721`).
- [x] (fuera de lente en el intento 6 de la Fase 6) Las continuaciones de escalar plano `- password: abc` + línea sangrada, `password: abc` + línea en blanco + línea sangrada y `? password` + `: abc` + línea sangrada no dejan K a la vista (hoy el oráculo 4417ef8 acepta la salida, pero el superconjunto local debe redactarlas).
- [x] (fase 9 de Kairos, T-50, 2026-12-10) Una clave de objeto con forma de secreto (prefijo de proveedor, JWT o `mp_`) se redacta en local antes de enviar, en `structured` y en cualquier objeto anidado, y nunca se manda una clave así: el servidor la rechaza con 422 `sensitive_source_requires_review`. Una clave que solo es un NOMBRE sensible (`password`) no se trata como secreto. El fuzz de superconjunto incluye claves con forma de secreto.


RED: `test_redact_para.py, test_kairos_salud.py y test_kairos_config.py (selección T-27)` falló con 69 failed, 28 passed, 754 deselected in 10.97s (exit 1). Todos por AssertionError: límites de token, flags, terminadores, curl, YAML, sufijos #N y miembros duplicados con marcador, fuzz de claves, ancho completo, %3D, entropía sin nombre, presupuesto por cadena y claves, RecursionError y fullmatch del mensaje. Ya pasan procedencia/v2, YAML de entropía, ancla y etiqueta, llaves y corchetes de cierre, booleano, opciones proxy, duplicado público y último valor, los 9 casos de claves en structured, presupuesto previo y 4 casos de rutas/ACL. Serie: 1 failed, 1 passed, 742 deselected in 35.57s (exit 1). AssertionError de CR: 128 KiB en 3,50 s y 1 MiB en 30,57 s frente a 5 s. Ya pasa el coste lineal del reescaneo. Deriva OK. usage-meter iniciado en Codex y ventana abierta para GREEN · 2026-12-11.

RED: fix1, test_redact_para.py -k t27_fix1 → 19 failed, 4 passed, 743 deselected (32,90 s; exit 1), todos por aserción. H1–H5 reproducen las fugas y el marcador alterado. H6: 13,84 s CPU/MiB (tope 5 s). H7: la repetición aislada dio 9,64/10,09 s CPU/MiB (tope 6 s) y confirmó LF añadido en dos escalares sin terminador · 2026-12-11.

**Evidencia GREEN (2026-12-11)**

- Verificación declarada en Windows con los tests del RED intactos. Pytest con -n 2 y la selección not serie devolvió **1630 passed in 192.26s**. La selección serie sin xdist devolvió **36 passed, 1630 deselected in 132.36s**. El lote adicional de configuración devolvió **41 passed, 1 skipped** por permisos POSIX.
- privacy-oracle-drift.py con KAIROS_REPO_DIR apuntando a la extracción de 2a74c233e46f en el scratchpad devolvió **OK**, sha256 d4621a29036acc064b63e43054bf17a93321a092e8444f78c5223e9d1c36f7f2. Los tres archivos coinciden en los SHA-256 de origen y normalizados de la ficha.
- Fuzz de superconjunto, semilla 7 y 60.000 muestras. Hubo 45.973 salidas, 14.027 rechazos cerrados, **0 detecciones del oráculo y 0 salidas inestables**. También pasaron los fuzz del RED de claves y de decisiones de presupuesto, de 120 y 96 muestras.
- Contrato v2 completo, 619 casos. Las 618 salidas quedaron limpias para el oráculo, sin fragmentos sensibles esperados ni cambios en la segunda pasada. Se rechazó el caso inválido de etiquetas privadas repartidas entre dos cadenas JSON.
- Cadena k + CR en frío, 0,10 s para 128 KiB y **0,84 s para 1 MiB**. Pasaron el corpus de no regresión y los tests de coste lineal. El bloque compartido coincide byte a byte con HEAD.
- La API de texto independiente conserva por compatibilidad una etiqueta aislada hf_ con 34 repeticiones de una misma minúscula, que sí detecta el oráculo. La vía de envío redacta esa etiqueta como clave y como valor.
- Interop regenerado y comprobado, **84 ficheros al día**. Lint del plugin, **0 errores y 16 avisos previos**. Control de alcance con base 1436aaa, **0 fuera de alcance**. Ledger lint, **0 incoherencias y 2 avisos previos**.
- usage-meter (Codex) cerró la ventana con **0,18 h IA de cobertura parcial y 39 min de reloj**. El relevo entre sesiones atribuyó uso solo a la sesión que abrió la ventana.

**Evidencia fix1** (2026-12-11)

- Verificación declarada en Windows con 1650 pruebas aprobadas en paralelo (239,51 s) y 38 en serie (122,86 s). Configuración con 41 aprobadas y 1 omitida por permisos POSIX. Deriva OK contra la extracción de 2a74c23.
- Fuzz con 61.080 muestras (semillas 1 y 7, Unicode, CR/LF/CRLF y triple JSON), 97.706 salidas sin detecciones ni cambios en la segunda pasada y 785 rechazos cerrados. Sonda p7 con 6.000 mutaciones del contrato, sin fugas. El contrato v2 dio 618 salidas limpias y 1 rechazo esperado. La regla de sangría Unicode de fix1 redacta también el valor del caso de salto de página U+000C.
- A 1 MiB, 0,59 s CPU para la racha de escapes, 5,03 s para las secuencias y 5,11 s para los bloques, con topes de 5/6/6 s. Base 53d7bf6 en tamaños equivalentes, 22,23/2,50/5,88 s. Los casos sin LF final conservan ese cierre.
- usage-meter en Codex registró 0,69 h IA calibradas y 24 min de reloj, con cobertura completa de la sesión.


RED: `agent-kits/shared/test_redact_para.py::t27_fix2` falló con fix2, 38 failed, 78 passed, 766 deselected in 2.84s (exit 1). AssertionError: 18 marcadores con espacio en trazas escapadas, cuatro cierres escapados consumidos y 16 opciones ASCII + Unicode sin redaccion exacta o con comilla_sin_cerrar. · 2026-12-11.

**Evidencia fix2** (2026-12-11)

- RED intacto. Los 116 casos focalizados pasaron. La misma regla delimita el cierre escapado en JSON y fragmentos, sin añadir espacio al marcador. Las opciones con separador ASCII y relleno Unicode conservan el cierre y redactan el valor. H6/H7 siguen en serie con topes de 15/18 s y un máximo de 12× CPU al multiplicar por 8 el tamaño.
- Verificación declarada en Windows con 1766 aprobadas en paralelo (542,11 s) y 38 en serie (160,76 s), exit 0. Configuración con 41 aprobadas y 1 omitida por permisos POSIX. Deriva OK y los tres blobs de la extracción coinciden byte a byte con `2a74c23`.
- p9 con 75.000 muestras por semilla (3, 5 y 7) dio 0 detecciones del oráculo. p10_dif con 20.000 muestras por comparación contra `b0da73b` y `53d7bf6` dio 0 detecciones, 0 regresiones, 0 salidas inestables y 0 excepciones inesperadas.
- usage-meter en Codex midió 0,18 h IA calibradas y 24 min de reloj, con cobertura completa. Lint del plugin con 0 errores y 16 avisos previos. Control de alcance contra `1436aaa` con 0 ficheros fuera de alcance.

### T-14 — Construcción del documento: identidad, generación, evidencia del curator y topes

- **Descripción**: `plan`/`apply` de `kairos.py` construyen cada documento de `approved/` enrutado: `content` redactado (T-02) antes del hash, `source.sha256`, `document_id` = UUIDv5(`project_id`, ID local, generación), `source.uri` = `custom-agents:<project_id>/<id_local>#g<n>`, `title`, `tags` como lista, versión secuencial y `validation` con la evidencia del recibo del curator (`curator:operation:<operation_id>` + `fuentes` + nivel). Sin recibo válido, la entrada se queda en local con aviso y remedio. Tope de 262.144 bytes antes de encolar.
- **Changelog**: Solo se publica lo aprobado por el curator, con su evidencia y una identidad estable que se puede reconstruir.
- **Estado**: completado
- **Cerrada**: 2026-12-10
- **Tiempo humano**: est. 9,6h · real —
- **Tiempo IA (ejec.)**: est. 4,2h · real 0,21h
- **Supervisión**: est. 1,05h (≈25 % IA) · real —
- **Previsión IA**: 2,77M in / 241k out tok · 24 €
- **Dependencias**: T-02, T-12
- **Tipo**: backend
- **Archivos**: `skills/knowledge-services/backends/kairos.py`, `skills/knowledge-services/scripts/test_kairos_documento.py`, `agent-kits/shared/test_redact_para.py`, `agent-kits/shared/fixtures/oraculo_privacidad.py`, `agent-kits/shared/redact.py` y `agent-kits/shared/test_redact_para.py` (gap I4 de la revisión de la Fase 6: bloques YAML `\|`/`>`)
- **Cubre (tests)**: —
- **Verificación**:
  - `python -m pytest -q skills/knowledge-services/scripts/test_kairos_documento.py` → verde
  - `python -m pytest -q tests/test_sync_write_gate.py skills/knowledge-services/scripts/test_knowledge_sync.py` → verde

**Criterios de aceptación**
- [x] CA-05: con 3 entradas en `approved/` (una sin routing) y 2 candidatas, llegan exactamente 2 `publish_document` y ninguna candidata.
- [x] CA-06: `source.sha256` es el SHA-256 hex minúsculo de los bytes UTF-8 del `content` redactado; `tags` es lista con comas, comillas y acentos intactos; `document_id` es estable entre ejecuciones.
- [x] CA-28: entrada con recibo → `validation` con 1..20 evidencias de ≤ 4.000 caracteres; sin recibo, o editada tras aprobar (`target_sha256` distinto), o con 21 evidencias → no se envía y se informa con el remedio (re-aprobar con `knowledge-curator`).
- [x] CA-19 (documentos): un secreto de cada patrón en una entrada aprobada no aparece en la llamada; el hash enviado es el del texto redactado.
- [x] CA-25: un documento cuyo cuerpo HTTP completo supera 262.144 bytes es fallo permanente de esa entrada y no se encola.
- [x] El documento completo (título, categoría, tags, `source`, `validation`) queda inmutable en la cola documental.
- [x] (validación kairos 2026-12-09, B2) Antes de encolar se redacta el **documento entero** con `redactar_estructura_para` (`title`, `tags`, `category`, `source.uri`/`label`, `validation.evidence` y nombres de clave), porque `publish_document` rechaza sin redactar lo que `has_sensitive` encuentra en cualquiera de ellos (`store_documents.py:79-86`). El hash sigue siendo el del `content` redactado. Test: una evidencia con un token en una URL se publica redactada y el oráculo de T-01 no detecta nada en el documento serializado.

**Subtareas**
- [x] RED: CA-05, CA-06, CA-28 y CA-19 de documentos
- [x] GREEN: lectura de recibos de `docs/knowledge/candidates/.curation/receipts/`
- [x] GREEN: construcción, redacción, hash y encolado con el motor

**Notas**: recibos del curator descritos en el diseño (§1, `knowledge-curation.py`). Patrón de entradas enrutadas: arista E43 (`knowledge-taxonomy-local.py`). El helper `oraculo_privacidad.py` comparte los casos de CA-19 y una sola instancia del oráculo y de `OraculoRechaza` por proceso entre las pruebas de redacción y publicación documental.

RED: `skills/knowledge-services/scripts/test_kairos_documento.py` falló con 20 failed in 1.95s (exit 1, 20 AssertionError): 14 casos sin sobre documental y 6 sin diagnóstico de entrada; plan devuelve [] y apply devuelve no_implementado · 2026-12-10.

RED del ajuste de fixtures · 2026-12-10. Con ambos módulos de test, `-n 2 -k presupuesto_de_reescaneo_del_json_anidado` produjo `3 failed in 10.09s` (exit 1). El oráculo lanzó una clase `OraculoRechaza` distinta de la que esperaba `pytest.raises`.

**Evidencia GREEN (2026-12-10)**

- `python -m pytest -q skills/knowledge-services/scripts/test_kairos_documento.py` → `20 passed in 10.80s` (exit 0). CA-05 y B2 se observan al encolar los cuerpos de `publish_document`. El envío y la conciliación remotos corresponden a T-15.
- `python -m pytest -q tests/test_sync_write_gate.py skills/knowledge-services/scripts/test_knowledge_sync.py` → `71 passed in 8.88s` (exit 0).
- `test_delivery.py`, `test_kairos_salud.py`, `test_nucleo_sin_backend_concreto.py`, `test_redact_para.py` y `test_hook_network_egress.py` → `786 passed in 157.15s (0:02:37)` (exit 0).
- `test_kairos_doctor.py`, conservación de párrafos y `test_context_footprint.py` → `75 passed in 10.71s` (exit 0).
- La prueba local de la CLI confirmó que `--dry-run` es de solo lectura y que la publicación encola solo el aprobado enrutado con recibo. La prueba local del estado confirmó concurrencia, recuperación tras un fallo al avanzar el cursor de versión, descarte de una instantánea editada y routing de resumen. La cola se aísla por URL y proyecto.
- `export-interop.py --check` → 84 ficheros al día. `lint_plugin.py` → 0 errores y los 16 avisos previos. `scope-check.py --base HEAD` → 0 ficheros fuera de alcance y 0 criterios modificados. La base histórica `1436aaa` registra 33 ficheros y cuatro criterios de cambios anteriores a T-14.
- `usage-meter close --runtime codex` persistió la medición con cobertura completa y dejó T-14 en `en-revision`. Registró 0,21 h IA, 16 min de reloj, 116.918 tokens de entrada, 34.495 de salida y 11.361.152 de lectura de caché.
- Ajuste de fixtures. `python -m pytest -q -n 2 skills/knowledge-services/scripts/ tests/test_sync_write_gate.py tests/test_hook_network_egress.py agent-kits/shared/test_redact_para.py` → `1050 passed, 1 skipped in 256.46s` (exit 0).
- `python -m pytest -q agent-kits/shared/test_redact_para.py` → `581 passed in 97.35s` (exit 0). La repetición de la verificación declarada de T-14 dio `20 passed in 6.71s` y `71 passed in 23.04s`, ambas con exit 0.
- `usage-meter` (Codex) registró 0,04 h IA y 8 min de reloj con cobertura completa y atribución por sesión para el ajuste (`win-4315c5adcc2547838b5bf4981af88fd3`).


RED: `agent-kits/shared/test_redact_para.py::test_fix1_fase6_redacta_todo_el_bloque_yaml + test_coste_lineal_en_entradas_adversarias[yaml-*]; skills/knowledge-services/scripts/test_kairos_documento.py::test_fix1_fase6_identifica_el_tope_del_contenido_redactado` falló con fix1, 10 AssertionError (exit 1, 10 failed in 8.86s): I4, se conservan los valores indentados en siete variantes YAML y dos casos con control de coste lineal. m2, el fallo permanente dice campos del documento fuera del contrato · 2026-12-10.


RED: `agent-kits/shared/test_redact_para.py::test_fix1_fase6_redacta_todo_el_bloque_yaml+test_fix1_fase6_redacta_el_valor_yaml_anclado` falló con AssertionError (fix1, I4 ampliado): se conserva el contenido de los bloques con ancla o etiqueta y el valor escalar anclado. Pytest: 13 failed, 583 deselected in 2.65s (exit 1) · 2026-12-10.

**Evidencia (GREEN fix1 · 2026-12-10)**

- I4. La redacción cubre los ocho indicadores solicitados, las variantes con ancla y etiqueta y el valor escalar anclado. Conserva los campos que siguen al bloque. `test_redact_para.py -k "fix1_fase6 or yaml"` → `15 passed, 581 deselected in 7.82s`. La sonda `c1b_yaml.py` tapó los ocho casos que detectan ambos oráculos y conservó el control con carácter de ancho cero que ambos oráculos dejan pasar.
- m2. Si el contenido crece por encima de 200.000 caracteres al redactarlo, el aviso permanente identifica el límite de `content`.
- Verificación declarada con `pytest -q -n 2` (exit 0). `test_kairos_documento.py` → `21 passed in 12.44s`. `test_sync_write_gate.py` y `test_knowledge_sync.py` → `71 passed in 6.23s`.
- `agent-kits/shared/test_redact*.py`, `tests/test_redact_corpus_de_no_regresion_y_coste_lineal.py` y `tests/test_copias_declaradas.py` (exit 0). Con `-n 2 -m "not serie"` → `1419 passed in 92.27s`. Con `-m serie` → `34 passed, 1419 deselected in 112.16s`.


RED: `agent-kits/shared/test_redact_para.py::test_fix2_fase6_redacta_bloques_yaml_con_prefijo_generico + test_coste_lineal_en_entradas_adversarias[yaml-prefijo-compuesto]` falló con fix2, G1: 7 AssertionError (exit 1, 7 failed in 2.87s); siguen visibles los valores de seis bloques YAML con prefijos compuestos y del caso de coste lineal · 2026-12-10.

**Evidencia GREEN del fix2 (2026-12-10)**

- G1 redacta el valor y las líneas subordinadas de bloques con listas anidadas, claves complejas y citas Markdown, conservando el texto público posterior.
- Sondas `yaml2.py` y `yaml3.py`, exit 0 en ambas y 0 detecciones del oráculo vendorizado o del servidor tras redactar. Los casos con valor aún visible bajan de 7 a 3 en `yaml2` y de 5 a 2 en `yaml3`. Quedan `comment-mid`, `nbsp-indent`, `indent-less-then-more`, `api key` y `contraseña`, todos reproducidos en HEAD antes del fix. Al multiplicar por cuatro la entrada, los costes relativos de `yaml2` fueron 3,4×, 3,3×, 3,9×, 3,9×, 4,2× y 3,5×.
- `python -m pytest -q skills/knowledge-services/scripts/test_kairos_documento.py` → `21 passed in 10.31s` (exit 0).
- `python -m pytest -q tests/test_sync_write_gate.py skills/knowledge-services/scripts/test_knowledge_sync.py` → `71 passed in 15.65s` (exit 0).


RED: `agent-kits/shared/test_redact_para.py (fix3_fase6 + yaml-fix3-prefijo-largo)` falló con fix3, G5: 23 AssertionError (exit 1). Pytest: 23 failed, 12 passed, 603 deselected in 3.42s. El secreto ficticio sigue visible en 21 de 33 variantes, en 120 de 120 bloques generados y en la prueba de coste con prefijo largo · 2026-12-10.

**Evidencia GREEN fix3 (2026-12-10)**

- G5. El bloque empieza tras un nombre sensible, los dos puntos y el indicador. La sangría del padre se mide por los espacios iniciales de la línea. La redacción conserva la cobertura de claves explícitas y de continuaciones citadas. El contraste con `privacy.py` del repo knowledge-graphs en `4417ef8` dio `729 casos detectados; 0 discrepancias` de cobertura.
- `python -m pytest -q skills/knowledge-services/scripts/test_kairos_documento.py` → `21 passed in 15.81s` (exit 0).
- `python -m pytest -q tests/test_sync_write_gate.py skills/knowledge-services/scripts/test_knowledge_sync.py` → `71 passed in 26.34s` (exit 0).
- La regresión y la medición conjunta de T-14 y T-16 constan en la evidencia de T-16.


RED: `agent-kits/shared/test_redact_para.py (fix4_fase6 y test_fix3_fase6_redacta_bloques_yaml_con_prefijos_generados)` falló con 8 AssertionError en el fix4, H1, contra el oráculo de 4417ef8. Pytest: 8 failed, 637 deselected in 1.28s (exit 1). Las 7 variantes dieron assert (True, False) == (False, False), con el valor ficticio visible y sin detección en la salida. La prueba generativa falló en los 120 de 240 bloques que mezclaban CR, LF y CRLF · 2026-12-10.

**Evidencia GREEN fix4 (2026-12-10)**

- H1. Una misma regla `\r?\n` delimita las cabeceras YAML y sus continuaciones, el cuerpo de los escalares de bloque y los valores en colección. Un CR suelto se conserva dentro de la línea que recorre el redactor. La sonda con `privacy.py` de `4417ef8` dio `960 bloques mixtos y 4 colecciones con CR suelto: 0 discrepancias` (exit 0).
- Los diez casos del RED de T-14 y T-16 contra `4417ef8` → `10 passed, 671 deselected in 9.96s` (exit 0). La regresión de coste lineal y su salida constan en T-16.
- `python -m pytest -q skills/knowledge-services/scripts/test_kairos_documento.py` → `21 passed in 8.56s` (exit 0).
- `python -m pytest -q tests/test_sync_write_gate.py skills/knowledge-services/scripts/test_knowledge_sync.py` → `71 passed in 45.65s` (exit 0).
- `usage-meter close --runtime codex` persistió 0,16 h IA y 24 min de reloj, con cobertura completa. La ventana se solapa con la de T-16.


RED: `agent-kits/shared/test_redact_para.py -k fix5_fase6` falló con 2 AssertionError en fix5 (J1, oráculo 4417ef8): 2 failed, 645 deselected in 5.70s (exit 1). Tres casos fijos con discrepancias y 3840 muestras en 3.37s, 1590 con K visible y 146 detectadas por el oráculo. Sin la copia externa: 2 failed, 645 deselected in 4.21s. Con el redactor temporal de d27df6f y el mismo oráculo: 2 passed, 645 deselected in 4.99s (exit 0), incluidos los tres casos fijos · 2026-12-10.

RED: `test_redact_para.py -k fix5_fase6_redacta_continuaciones` reprodujo el secreto visible bajo un valor plano con LF, CRLF y LF-CR. Pytest: `3 failed, 1 passed, 647 deselected in 0.96s` (exit 1). Una sonda de 30.000 muestras con un salto elegido por línea encontró además 428 detecciones en la salida y 1.080 valores que 4417ef8 tapaba y el cliente conservaba · 2026-12-10.

**Evidencia GREEN fix5 (2026-12-10)**

- J1 y H1. Se unen en orden los tramos calculados sobre el texto original con LF/CRLF y con CR como salto adicional. Se cubren cabeceras partidas por CR, límites codificados y continuaciones indentadas de valores planos. Cada lectura recorre el texto en tiempo lineal.
- `f12/fz1c.py` y `f11/fz1.py` (semillas 1, 2, 3 y 7) contra `4417ef8` → 30.000 muestras por ejecución, 0 discrepancias en las cinco ejecuciones. La sonda adicional de 30.000 muestras con mezcla por línea dio 0 discrepancias y 0 fugas. `f11/cr.py` y `f12/cr2.py` → 0 fugas en 8 y 24 casos.
- `PRIVACY_ORACLE_FIX4_PATH` con `privacy.py` de `4417ef8`, pruebas fix4 y fix5 de T-14 y T-16 → `21 passed, 672 deselected in 21.41s` (exit 0).
- Los casos fix5 con el oráculo vendorizado dieron `12 passed, 681 deselected in 5.04s`. Al cuadruplicar una entrada mixta de 500 a 2.000 bloques, el coste mediano de CPU pasó de 0,1562 s a 0,5469 s (3,50×).
- `python -m pytest -q skills/knowledge-services/scripts/test_kairos_documento.py` → `21 passed in 10.16s` (exit 0).
- `python -m pytest -q tests/test_sync_write_gate.py skills/knowledge-services/scripts/test_knowledge_sync.py` → `71 passed in 19.47s` (exit 0).

### T-15 — Envío y estado remoto documental: tabla de `document_status`, M2, M3 y entrega incierta

- **Descripción**: `enviar` y `estado_remoto` documentales de `kairos.py` para el motor, con la clave de escritura en ambos. `estado_remoto` aplica la tabla completa de `document_status` del diseño (versión igual, anterior, con hueco, mayor; mismo u otro `source_sha256`; jobs; `deleted`; `Resource not found` con y sin acceso probado). Tras una escritura, `Memory service temporarily unavailable`, 502/504, timeout y conexión cortada son `incierto` (M3); `busy` y `took too long` son transitorios puros.
- **Changelog**: La publicación sobrevive a cortes y timeouts sin duplicar documentos: siempre pregunta al servidor antes de reenviar.
- **Estado**: completado
- **Cerrada**: 2026-12-10
- **Tiempo humano**: est. 9,6h · real —
- **Tiempo IA (ejec.)**: est. 4,2h · real 0,25h
- **Supervisión**: est. 1,05h (≈25 % IA) · real —
- **Previsión IA**: 2,77M in / 241k out tok · 24 €
- **Dependencias**: T-14, T-13
- **Tipo**: backend
- **Archivos**: `skills/knowledge-services/backends/kairos.py`, `skills/knowledge-services/backends/kairos_assets/document-status.json`, `skills/knowledge-services/scripts/test_kairos_entrega_documental.py` (estabilidad CA-04: ejecución en serie por la aserción de 5 s de pared y rechazo de conexión simulado en el caso caído).
- **Cubre (tests)**: —
- **Verificación**:
  - `python -m pytest -q skills/knowledge-services/scripts/test_kairos_entrega_documental.py` → verde (una fila de la tabla por caso; entrega incierta con el falso que confirma después del error)
  - `python -m pytest -q skills/knowledge-services/scripts/test_delivery.py skills/knowledge-services/scripts/test_delivery_acceso.py` → verde

**Criterios de aceptación**
- [x] CA-07: tras un timeout de `publish_document` se consulta `document_status` antes de reenviar; el reenvío es el cuerpo guardado, byte a byte, con la misma clave; el falso registra un solo documento; con cambio de actor se resuelve por `version` y `source_sha256` sin reenviar.
- [x] CA-22: lápida que vuelve a `approved/` → generación siguiente y nuevo `document_id`, aviso en el informe, el ID revocado no se envía; `Conflicting event or version` con `deleted: false` → conflicto de contenido, sin subir la versión.
- [x] CA-26 (documental): un job `failed` es terminal, se reporta su `error_code` y la entrada sale de la cola sin reencolarse.
- [x] CA-04 (escritura): con Kairos caído o transitorio, el sync reencola con backoff propio sin dead-letter y sale dentro de su plazo; un 502/503/504 **después** de enviar se concilia y nunca se descarta.
- [x] La igualdad por `source_sha256` se declara parcial (solo `content`) en el informe de `--check`. Verificado por T-16, que implementa `--check`.

**Subtareas**
- [x] RED: una prueba por fila de la tabla de `document_status`
- [x] RED: M2 y M3 con el falso que confirma tras responder con error
- [x] GREEN: `enviar` y `estado_remoto`

**Notas**: tabla y reglas en `design.md` §4 «Contrato de conciliación». La rotación con `replaced_by` conserva el actor: el reenvío idéntico sigue siendo seguro durante la gracia. Esta tarea concentra el riesgo de revisión de la iniciativa: corrección presupuestada al doble de la implementación.


RED: `skills/knowledge-services/scripts/test_kairos_entrega_documental.py` falló con AssertionError: faltan enviar, estado_remoto y probar_acceso (tabla documental, M2, M3, espera y reenvío íntegro, lápida y sonda con el falso local). Pytest: 47 failed in 4.18s (exit 1), todos por assert · 2026-12-10.

RED: adicional CA-04 (escritura), `python -m pytest -q skills/knowledge-services/scripts/test_kairos_entrega_documental.py -k test_ca04_sync --tb=short` → `12 failed, 47 deselected in 13.29s` (exit 1). Once casos fallaron con `assert 0 == 1` al comprobar el backoff documental y el caso de servidor bloqueado recibió `[]` en la aserción de llamadas MCP · 2026-12-10.

**Evidencia GREEN (2026-12-10)**

- `python -m pytest -q skills/knowledge-services/scripts/test_kairos_entrega_documental.py` → `59 passed in 73.80s (0:01:13)` (exit 0).
- `python -m pytest -q skills/knowledge-services/scripts/test_delivery.py skills/knowledge-services/scripts/test_delivery_acceso.py` → `61 passed in 64.71s (0:01:04)` (exit 0).
- `python -m pytest -q skills/knowledge-services/scripts/test_knowledge_sync*.py` → `61 passed in 45.25s` (exit 0).
- `test_kairos_documento.py`, `test_kairos_salud.py` y `test_nucleo_sin_backend_concreto.py` → `96 passed in 20.53s` (exit 0).
- `agent-kits/shared/test_mcp_client*.py` y `tests/test_hook_network_egress.py` → `199 passed in 87.95s (0:01:27)` (exit 0).
- Conservación de párrafos, tamaño de skills y `test_context_footprint.py` → `93 passed in 13.97s` (exit 0). Interop → 84 archivos al día. `lint_plugin.py` → 0 errores y 16 avisos previos. `evals/check.py` → 228 casos y 0 errores.
- CA-04 (escritura): `knowledge-sync --backend fixture` verifica con el falso local cuatro aplazamientos de 60 s del mismo sobre, sin incrementar intentos ni enviar a dead-letter. Con HTTP 502/503/504 después de escribir, espera esos 60 s y confirma el único documento mediante `document_status`, incluso si el siguiente plan está vacío. El falso bloqueado comprueba la salida con código 0 al aplicarse el plazo configurado de 1 s. El drenaje tiene un tope de 40 s por defecto.
- La tabla tipada vive en `kairos_assets/document-status.json`. El recibo de conciliación registra que el hash solo compara `content`. Mostrarlo en `--check` queda pendiente de T-16.
- `scope-check.py --base HEAD` → 0 ficheros fuera de alcance y exit 1 por el criterio de `--check` que ya se había trasladado a T-16 antes de este cambio. La base histórica `1436aaa` también marca 33 ficheros y cuatro criterios de cambios anteriores.
- `usage-meter` (Codex) dejó T-15 en `en-revision` y persistió 0,16 h IA, 8 min de reloj, 96.459 tokens de entrada, 16.515 de salida y 4.240.128 de lectura de caché, con cobertura completa y atribución por sesión (`win-3017816084144da383ceda228f5b3fab`).
- `usage-meter` (Codex) persistió 0,09 h IA adicionales para CA-04, 7 min de reloj, 51.323 tokens de entrada, 10.289 de salida y 3.235.840 de lectura de caché, con cobertura completa y atribución por sesión (`win-c2fd3049c230420c8a2b4dc292a693fe`).


RED: `skills/knowledge-services/scripts/test_kairos_entrega_documental.py::test_fix1_fase6_no_envia_una_publicacion_obsoleta` falló con fix1, I2, 3 AssertionError (exit 1): tras el backoff se envió el cuerpo antiguo en los casos de retirada, edición y reaprobación · 2026-12-10.


RED: `skills/knowledge-services/scripts/test_kairos_entrega_documental.py::test_fix1_fase6_no_envia_una_publicacion_obsoleta[reaprobada]` falló con AssertionError (fix1, I2): se bloquea el sobre obsoleto y el reaprobado tampoco se publica al reintentar. Pytest: 1 failed, 61 deselected in 4.47s (exit 1) · 2026-12-10.

**Evidencia (GREEN fix1 · 2026-12-10)**

- I2. Justo antes de enviar se cotejan el recibo y la huella de los bytes aprobados con el sobre persistido. Si la conciliación confirma que la versión obsoleta no se publicó, se abre otro intento local para la misma versión. La regresión de reaprobación exige que el servidor reciba una vez el contenido nuevo.
- Verificación declarada con `pytest -q -n 2` (exit 0). `test_kairos_entrega_documental.py` → `62 passed in 22.00s`. `test_delivery.py` y `test_delivery_acceso.py` → `61 passed in 18.81s`.

RED: `test_kairos_entrega_documental.py::test_ca04_sync_reencola_transitorios_sin_agotar_intentos` con `pytest -q -n 2 --tb=short` y 12 procesos de CPU en 2 núcleos lógicos → `8 failed, 1 passed in 113.10s` en el lote con /doctor. Los ocho parámetros incumplieron `elapsed < 5` (6,82–19,03 s). El fixture simula el tiempo del backoff, pero `run_sync` mide tiempo de pared con `time.monotonic()` en `test_kairos_entrega_documental.py:351-356`. El plazo de drenaje de producción es de 40 s por defecto (`kairos.py:48,1389`) · 2026-12-10.

RED: `test_ca04_sync_reencola_transitorios_sin_agotar_intentos[caido]` aún falló en serie con 6 procesos de CPU en 12 núcleos lógicos (8,47 s). Una repetición instrumentada tardó 5,37 s, de los que 2,049 s fueron un único `socket.connect()` de Windows al puerto cerrado (`ConnectionRefusedError`, WSAECONNREFUSED 10061) · 2026-12-10.

**Evidencia GREEN de estabilidad (2026-12-10)**

- `python -m pytest -q --tb=short skills/knowledge-services/scripts/test_kairos_entrega_documental.py::test_ca04_sync_reencola_transitorios_sin_agotar_intentos agent-kits/shared/test_doctor.py::test_incompleto_dentro_de_la_ventana_de_doctor_sigue_siendo_aviso`, sin xdist, con seis procesos ocupando CPU en 12 núcleos lógicos: `9 passed` en cada una de cinco rondas (38,15 s; 49,77 s; 37,62 s; 23,60 s; 23,25 s), 45/45 casos y exit 0.
- CA-04 conserva el tope real de 5 s por sync y todas las aserciones de backoff, intentos, dead-letter y cuerpo. El caso caído simula `ConnectionRefusedError` solo en el socket del puerto de prueba. Los demás casos usan el servidor falso en loopback.

### T-16 — Revocación, `--check` por manifiesto, `--rebuild` y prueba real de publicación

- **Descripción**: `revoke` consulta primero `document_status` y aplica la regla de acceso de `Resource not found` (M5); `verify` pagina `document_manifest` (`limit` ≤ 50, `next_cursor` → `cursor`), compara con `source_sha256` (nunca `canonical_hash`), detecta lápidas y reconstruye la generación desde `source.uri` si se perdió el estado local; `rebuild` reconstruye la proyección entera. `kairos-it.py` gana `--fase publicacion`.
- **Changelog**: `knowledge-sync --check` detecta desfases con Kairos y nombra el remedio; las entradas que salen de lo aprobado se revocan sin errores.
- **Estado**: completado
- **Cerrada**: 2026-12-10
- **Tiempo humano**: est. 8,4h · real —
- **Tiempo IA (ejec.)**: est. 3,72h · real 0,42h
- **Supervisión**: est. 0,93h (≈25 % IA) · real —
- **Previsión IA**: 2,45M in / 213k out tok · 21 €
- **Dependencias**: T-15
- **Tipo**: backend
- **Archivos**: `skills/knowledge-services/backends/kairos.py`, `skills/knowledge-services/scripts/test_kairos_revocacion_check.py`, `skills/knowledge-services/scripts/test_kairos_salud.py` (retira las expectativas de los stubs de revocación y reconstrucción), `tests/integration/kairos-it.py`, `tests/test_kairos_it_harness.py`, `agent-kits/shared/doctor.py` y `agent-kits/shared/test_doctor.py` (deuda m5 de la Fase 4: llamar a `verify` también cuando el adaptador declara `capacidades`; estabilidad: sonda síncrona en la prueba de clasificación), `agent-kits/shared/knowledge-local.py` (plazo y una lectura por aprobado durante la verificación) y `agent-kits/shared/local-read.py` (fix2 G2, validación de ancestros por lote para reutilizar la lectura acotada).
- **Cubre (tests)**: —
- **Verificación**:
  - `python -m pytest -q skills/knowledge-services/scripts/test_kairos_revocacion_check.py tests/test_kairos_it_harness.py` → verde
  - `python -m pytest -q skills/knowledge-services/scripts` → verde (suite completa de la skill)

**Criterios de aceptación**
- [x] (traspasado de T-15) La igualdad por `source_sha256` se declara parcial (solo `content`) en el informe de `--check`.
- [x] (deuda m5 de la revisión de la Fase 4) Con `verify` implementado, `/doctor` sigue mostrando el aviso de desfase aunque el adaptador declare `capacidades` (hoy `doctor.py:2058-2060` no llama a `verify` en ese caso).
- [x] CA-08: `deleted: true` → no se llama `revoke_document`; `Resource not found` con acceso probado → nada que revocar; sin acceso probado → error de configuración; en otro caso, versión siguiente.
- [x] CA-09: manifiesto de varias páginas con lápidas y un `canonical_hash` distinto que no da desfase; `--check` sale ≠ 0 con un `desfase` que nombra identidad y remedio, y no publica nada.
- [x] CA-06 (reconstrucción): tras borrar el estado local, `--check` reconstruye la generación desde `document_manifest` y obtiene el mismo `document_id`.
- [x] `kairos-it.py --fase publicacion` contra el falso imprime `kairos-it: OK <n> comprobaciones` y cubre publicación idempotente (dos ejecuciones, un documento) y conciliación.
- [x] (validación kairos 2026-12-09, B3) `--fase publicacion` usa el nonce de T-09 y limpia con lápidas (`revoke_document`), nunca con borrado; no se exige `complete` de los jobs salvo con `KAIROS_IT_WORKER=1` (A10).

**Subtareas**
- [x] RED: CA-08 (cuatro estados), CA-09, reconstrucción
- [x] GREEN: `revoke`, `verify`, `rebuild`
- [x] Ampliar el arnés de integración

**Notas**: contrato de `verify` y `rebuild` en `skills/knowledge-services/backends/README.md:64-65`. Prueba real opcional: `testing/kairos-it-fase6.md`. Cierre de Fase 6: Lente C obligatoria.

RED: `skills/knowledge-services/scripts/test_kairos_revocacion_check.py, tests/test_kairos_it_harness.py::test_publicacion_concilia_y_deja_una_lapida_por_nonce, agent-kits/shared/test_doctor.py::test_doctor_muestra_desfase_aunque_el_backend_declare_capacidades` falló con 13 failed in 36.20s (exit 1, 13 AssertionError). CA-08: revoke no consulta document_status en los cuatro casos. CA-09: solo se hizo la sonda de salud del manifiesto y verify devuelve no_verificable en los cuatro desfases. CA-06: --check no recupera la generación y --rebuild devuelve no_implementado. /doctor omite el aviso de verify con capacidades. El arnés solo admite lectura y rechaza publicacion · 2026-12-10.

RED: `test_doctor.py::test_incompleto_dentro_de_la_ventana_de_doctor_sigue_siendo_aviso` → `1 failed in 26.28s` al simular contención con 3 s de CPU en el cargador del backend de prueba y 2 procesos de CPU de fondo. `assert "incompleta" in linea["detalle"]` recibió «no comprobado: el backend no respondió dentro del tope de 2.5s de /doctor». La espera real del hilo está en `agent-kits/shared/doctor.py:2022-2023` · 2026-12-10.

**Evidencia GREEN de estabilidad (2026-12-10)**

- La prueba de clasificación conserva ambas aserciones y ejecuta la sonda de forma síncrona. Pasó las cinco rondas bajo carga del lote de T-15. Repetir la inyección de 3 s de CPU en el cargador y ejecutar también `test_tope_ms_estricto_backend_lento_no_pasa_de_tope_mas_margen` dio `2 passed in 7.68s` (exit 0).

- Verificación de T-15/T-16: `python -m pytest -q -n 2 -m "not serie" --tb=short skills/knowledge-services/scripts tests/test_kairos_it_harness.py` → `477 passed, 1 skipped in 131.81s`. `python -m pytest -q -m serie --tb=short skills/knowledge-services/scripts/test_kairos_revocacion_check.py` → `1 passed, 38 deselected in 22.64s`. La parte serie de T-15 quedó cubierta por las cinco rondas de estrés. Ambos pasos devolvieron exit 0.
- `usage-meter` (Codex) persistió 0,10 h IA y 21 min de reloj, con 52.489 tokens de entrada, 21.306 de salida y 5.564.672 de lectura de caché. Las ventanas T-15 (`win-f2ced59a036242a7bc98b1561563aa87`) y T-16 (`win-a031d15c58c2428f8039d23232c4c837`) comparten la misma fuente de medición. El total corresponde al trabajo conjunto.
- Interop → 84 ficheros al día. Lint del plugin → 0 errores y 16 avisos previos. Alcance contra `HEAD` → 0 rutas fuera de alcance. La base histórica `1436aaa` mantiene las 36 rutas y los 5 criterios ya registrados en el fix5.

**Evidencia** (GREEN · 2026-12-10)

- `python -m pytest -q skills/knowledge-services/scripts/test_kairos_revocacion_check.py tests/test_kairos_it_harness.py` → `25 passed in 35.05s` (exit 0).
- `python -m pytest -q skills/knowledge-services/scripts` → `433 passed, 1 skipped in 102.56s (0:01:42)` (exit 0).
- `python -m pytest -q agent-kits/shared/test_doctor.py agent-kits/shared/test_redact_para.py tests/test_hook_network_egress.py` → `920 passed, 1 skipped in 289.46s (0:04:49)` (exit 0).
- El arnés pasó contra el falso con dos nonces, dos sincronizaciones por nonce, conciliación por manifiesto y lápida comprobada. El caso con worker espera los jobs y el caso sin worker admite trabajos pendientes.
- Se corrigió el hash esperado del RED para seguir los bytes de `content` que entrega el índice. La suite conserva el rechazo de revocaciones en `apply` y comprueba `revoke` y `rebuild` con sus pruebas de comportamiento. `/doctor` conserva las filas de salud y añade los avisos de verificación dentro del mismo plazo.
- `scope-check.py --base HEAD` → exit 0 y 0 archivos fuera de alcance. `--base 1436aaa` → exit 1 por 33 archivos y 5 criterios de cambios anteriores. `export-interop.py --check` → 84 archivos al día. `lint_plugin.py` → 0 errores y 16 avisos previos.
- `usage-meter` (Codex) dejó T-16 en `en-revision` y persistió 0,17 h IA, 22 min de reloj, 88.713 tokens de entrada, 32.071 de salida y 7.435.648 de lectura de caché, con cobertura completa y atribución por sesión (`win-16dce1ecd6fe4a1d910c1a080b194988`).

---


RED: `skills/knowledge-services/scripts/test_kairos_revocacion_check.py -k fix1_fase6` falló con fix1, 11 AssertionError (exit 1, 11 failed, 10 deselected in 82.93s): I1, plan vacío y retirada vigente. I3, g2 viva y sin sobre #revoke tras 504. I5, 6,4 s virtuales con tope de 2 s y relectura completa de recibos. I6, --check con 1.000 aprobados devuelve no_verificable sin consultar el manifiesto de verify. I7, republica el documento igual y deja el último sin publicar tras dos ejecuciones. I8, lápida de otro clon. m3, informa desfase y sugiere --rebuild · 2026-12-10.


RED: `skills/knowledge-services/scripts/test_kairos_revocacion_check.py::test_fix1_fase6_sync_retira_una_publicacion_confirmada_despues_de_un_504` falló con AssertionError (fix1, I1): la publicacion que el servidor aplico tras un 504 sigue vigente al retirar el aprobado. Pytest: 1 failed, 21 deselected in 6.10s (exit 1) · 2026-12-10.

**Evidencia (GREEN fix1 · 2026-12-10)**

- I1 e I3. Una retirada conocida genera una operación `revoke` en `--dry-run` y `sync`. Se consulta el estado y se encola la versión siguiente con clave `#revoke`. Una publicación incierta solo acredita autoría local cuando el servidor confirma la versión y el hash del intento. Tras un 504 de revocación se concilia desde la cola sin repetir la lápida. Sin cursor local de la entrada, `revoke` busca la última generación viva en el manifiesto.
- I5, I6 y m3. `verify` pide el manifiesto antes del índice, comprueba el plazo en el índice, los recibos y la comparación, y reutiliza recibos cuya identidad y metadatos de archivo siguen vigentes. Si vence el plazo devuelve `incompleto`. Una versión encolada aparece como pendiente de entrega.
- I7 e I8. `rebuild` compara `source_sha256` y publica las diferencias conforme lee sus recibos. Los reintentos saltan los documentos iguales. La revocación automática requiere atribución local de la publicación. Los cursores recuperados del manifiesto y los datos históricos sin esa atribución no acreditan autoría.
- Verificación declarada con `pytest -q -n 2` (exit 0). `test_kairos_revocacion_check.py` y `test_kairos_it_harness.py` → `36 passed in 48.16s`. Suite completa `skills/knowledge-services/scripts` → `448 passed, 1 skipped in 74.15s`.
- `agent-kits/shared/test_doctor.py` y `tests/test_hook_network_egress.py` → `339 passed, 1 skipped in 122.05s`. Pruebas del índice local (`test_knowledge_local.py`, `test_knowledge_index_canonico.py` y `test_knowledge_index.py`) → `66 passed, 1 skipped in 5.87s`. Ambos lotes devolvieron exit 0.
- Sonda `test_sonda_f6.py` → `3 passed in 3.82s` (exit 0). La sincronización procesó una retirada con tres llamadas MCP, revocó la generación 2 sin estado local y descartó un sobre obsoleto.
- Sonda `test_d1b_fases.py` → `5 passed in 66.77s` (exit 0). Con 200 y 1.000 entradas, `verify` consultó 4 y 20 páginas y devolvió `incompleto` en 5,01 y 5,00 s. Con plazo de `/doctor`, tardó 2,00 y 2,01 s. En el perfil de 200 entradas, los recibos pasaron de 1,58 s en frío a 0,02 s con caché. La reconstrucción de 200 documentos publicó 200 en 26,01 s y 0 en 1,87 s en la segunda pasada, con todas las versiones en 1.
- Sonda `test_d2b_plan.py` → `2 passed in 9.25s` (exit 0). Con 10 documentos de 184.900 bytes, `plan` produjo 10 operaciones en 1,79 s y `apply` las drenó en 3,17 s (21 llamadas). Con 10 documentos de 192.000 bytes que superaban el límite tras redactar, `plan` informó de la causa y produjo 0 operaciones en 2,46 s. `apply` tardó 0,00 s.
- Sonda `test_d3b_rebuild.py` → `1 passed in 88.85s` (exit 0). La primera reconstrucción publicó 472 de 600 documentos antes del plazo de 40,0 s. La segunda publicó los 128 restantes en 34,4 s y dejó 600 vigentes, todos en versión 1. La lectura de un recibo tardó 30,4 ms de media.
- `usage-meter` (Codex) dejó T-14, T-15 y T-16 en `en-revision`. La ventana conjunta `win-21c09d7391644f758e433359b8d977b9` registró 0,25 h IA, 27 min de reloj, 130.409 tokens de entrada, 48.151 de salida y 16.439.168 de lectura de caché. El total histórico de T-16 incorpora esta ventana una sola vez porque las tres mediciones se solapan.
- `git diff` verificó la integridad de `knowledge-sync.py`, `outbox.py` y `_delivery.py`. `scope-check --base HEAD` identificó 0 archivos fuera de alcance. La base histórica `1436aaa` conserva los 33 archivos y 5 criterios anteriores. `export-interop` verificó 84 archivos. `lint_plugin` dio 0 errores y los 16 avisos previos. `evals/check` verificó 228 casos con 0 errores.


RED: `skills/knowledge-services/scripts/test_kairos_revocacion_check.py + tests/test_kairos_it_harness.py -k fix2_fase6` falló con fix2, G2-G4: 9 AssertionError (exit 1, 9 failed, 4 passed, 36 deselected in 43.68s). G2: el segundo --check de 1000 entradas devuelve incompleto tras 5.15 s. G3: el remedio omite revocar_sin_atribucion y sync y --rebuild dejan viva la identidad adoptada. G4: no_vectors con cero aciertos da FALLO y se omiten los motivos validados timeout, provider_error y otro. Los cuatro controles de invalidación pasan. Medición RED conjunta de T-14 y T-16 con usage-meter (Codex): 0,06 h IA y 6 min de reloj · 2026-12-10.


RED: `tests/test_kairos_it_harness.py::test_fix2_fase6_lectura_informa_el_motivo_semantico_validado` falló con fix2 G4 ampliado con 7 AssertionError, 14 deselected in 9.74s (exit 1). embeddings_disabled y no_vectors con cero aciertos dan FALLO. timeout, provider_error, store_error, texto libre y tipo no textual no muestran el motivo esperado · 2026-12-10.

**Evidencia GREEN del fix2 (2026-12-10)**

- G2 reutiliza una caché persistente de recibos por ruta y metadatos de archivo, y de hashes de la proyección por aprobación, modo, identidad y recibo. La lectura acotada usa lotes pequeños y el manifiesto se pagina en cada pasada. Con 1.000 entradas, primera pasada `incompleto` (exit 1, 5,027 s), segunda pasada `ok` (exit 0, 3,245 s). En caliente, índice 1,255 s, proyección 1,252 s, recibos 0,116 s y manifiesto 0,185 s. Se verifican las cuatro invalidaciones y la recuperación de versión para las generaciones 1 y 2.
- `python -m pytest -q skills/knowledge-services/scripts/test_kairos_revocacion_check.py tests/test_kairos_it_harness.py` → `52 passed in 126.71s` (exit 0).
- `python -m pytest -q skills/knowledge-services/scripts` → `457 passed, 1 skipped in 217.93s` (exit 0).
- G3. `test_hist.py` conserva el documento histórico y `--check` sale 1 con el UUID y la lista `config.revocar_sin_atribucion`. La aserción original que exigía revocarlo automáticamente falla. Al añadir el UUID en la variante de la sonda se registra la lápida y `--check` sale 0. Las regresiones del adaptador prueban la retirada tanto por `sync` como por `--rebuild` y conservan el documento del otro clon.
- G4. El arnés acepta cero aciertos con `embeddings_disabled` y `no_vectors`. Las degradaciones `timeout`, `provider_error` y `store_error` se informan como FALLO con su motivo. Los valores desconocidos y los tipos inválidos se informan como `otro`.
- Sonda `f8/test_d1b_fases.py::test_d1b`, 200 entradas. En frío, `ok` en 1,67 s (recibos 0,71 s, índice 0,58 s, proyección 0,21 s). Desde `/doctor`, `ok` en 0,73 s con plazo de 2 s (índice 0,58 s, manifiesto 0,03 s, recibos 0,02 s).
- El fichero completo `f8/test_d1b_fases.py`, incluidas sus sondas importadas, devolvió `5 passed in 66.71s`. D1b repitió `ok` en 1,35 s en frío y 0,76 s desde `/doctor`. D1 con 1.000 entradas en frío leyó las 20 páginas y devolvió `incompleto` en 4,80 s. D2 en `/doctor` con 20 documentos de 186.000 bytes devolvió `incompleto` en 2,14 s. D3 con 200 documentos publicó 200 en 33,48 s y repitió en 3,18 s con 0 publicaciones.
- `agent-kits/shared/test_redact*.py`, `tests/test_redact_corpus_de_no_regresion_y_coste_lineal.py`, `tests/test_copias_declaradas.py`, `agent-kits/shared/test_doctor.py` y `tests/test_hook_network_egress.py` → `1799 passed, 1 skipped in 501.34s` (exit 0).
- `agent-kits/shared/test_local_read.py`, `test_local_read_stability.py` y `test_knowledge_index_canonico.py` → `143 passed, 6 skipped in 7.71s` (exit 0).
- `export-interop --check` verificó 84 archivos. `lint_plugin` dio 0 errores y 16 avisos previos. `evals/check` dio 228 casos y 0 errores. `scope-check --base HEAD` dio 0 archivos fuera de alcance. La base histórica `1436aaa` sigue marcando 36 archivos y 5 criterios de cambios previos. `git diff` verificó los tres ficheros protegidos y las secciones de revisión se cotejaron con HEAD.
- `usage-meter` (Codex) dejó T-14 y T-16 en `en-revision`. Las dos ventanas se solapan y se contabilizan una sola vez. La medición conjunta fue de 0,40 h IA, 43 min de reloj, 198.919 tokens de entrada, 88.359 de salida y 51.524.224 de lectura de caché, con cobertura completa y atribución por sesión.


RED: `skills/knowledge-services/scripts/test_kairos_revocacion_check.py -k fix3_fase6` falló con fix3, G6/m1/m2: 3 AssertionError (exit 1). Pytest: 3 failed, 31 deselected in 30.67s. G6 leyó 1000 aprobados en caliente y 1000 tras editar uno, frente a los 0 y 1 esperados. m1 devolvió ok tras reescribir el recibo con tamaño y mtime idénticos. m2 abortó apply con aplicados vacío al cambiar el documento adoptado entre el manifiesto y document_status. `usage-meter` registró 0,10 h IA y 5 min de reloj en la ventana RED conjunta de T-14 y T-16 · 2026-12-10.

**Evidencia GREEN fix3 (2026-12-10)**

- G6. `--check` conserva instantáneas de aprobados por ruta, identidad, tamaño y mtime en la caché privada de verificación. La escritura usa cerrojo, sustitución atómica y modo 0600 en POSIX. El tope compartido es de 12 MiB. La prueba observó 1000 lecturas en frío, 0 en caliente y 1 tras editar un fichero.
- m1. La firma de un recibo incluye dispositivo, inodo y ctime en POSIX. Windows consulta FileId y ChangeTime por directorio y calcula SHA-256 cuando el volumen carece de ese sello. La reescritura con tamaño y mtime idénticos se detectó como desfase.
- m2. `apply` informa del fallo de adopción por identidad, tramita las retiradas ordinarias y drena la cola. La prueba observó solo la revocación ordinaria al cambiar el documento adoptado tras el manifiesto.
- `python -m pytest -q -m "not serie" skills/knowledge-services/scripts/test_kairos_revocacion_check.py tests/test_kairos_it_harness.py` → `54 passed, 1 deselected in 151.68s (0:02:31)` (exit 0).
- `python -m pytest -q -m "not serie" skills/knowledge-services/scripts/` → `459 passed, 1 skipped, 1 deselected in 260.32s (0:04:20)` (exit 0).
- `python -m pytest -q -m serie skills/knowledge-services/scripts/test_kairos_revocacion_check.py::test_fix2_fase6_check_completa_mil_aprobados_en_la_segunda_pasada` se ejecutó tres veces consecutivas sin xdist. Salidas `1 passed in 50.59s`, `1 passed in 42.84s` y `1 passed in 38.16s` (exit 0 en las tres). En cada ejecución, el segundo `--check` completó los 1000 aprobados dentro del plazo.
- `python -m pytest -n 2 -q -m "not serie" skills/knowledge-services/scripts/ agent-kits/shared/test_redact*.py agent-kits/shared/test_doctor.py tests/test_kairos_it_harness.py tests/test_redact_corpus_de_no_regresion_y_coste_lineal.py tests/test_copias_declaradas.py tests/test_hook_network_egress.py` → `2280 passed, 2 skipped in 395.05s (0:06:35)` (exit 0). Incluye los casos de G5 y la prueba de coste lineal de bloques YAML.
- `python -m pytest -q agent-kits/shared/test_local_read.py` → `70 passed, 5 skipped in 6.03s` (exit 0).
- `export-interop.py --check` → `84 ficheros al día` (exit 0). `lint_plugin.py` → `10 agentes · 0 errores · 16 avisos` (exit 0, avisos previos).
- `scope-check.py` desde el RED `96fcdd7` → `4 en alcance, 0 fuera de alcance` (exit 0). La base histórica `1436aaa` sigue señalando 36 rutas y 5 criterios previos al fix3 (exit 1).
- `usage-meter` registró 0,35 h IA y 46 min de reloj para la pasada conjunta T-14/T-16. Las dos ventanas se solapan y corresponden a una sola sesión.


RED: `skills/knowledge-services/scripts/test_kairos_revocacion_check.py -k fix4_fase6` falló con 2 AssertionError en el fix4. Pytest: 2 failed, 34 deselected in 5.46s (exit 1). H2: assert (14, False) == (1, True), con 14 relecturas en caliente y ningún aviso de caché. H3: assert (1 == 0), con estado desfase al cotejar el texto nuevo en Windows sin sello, con igual tamaño y mtime restaurado. usage-meter registró 0,08 h IA y 5 min de reloj para la pasada RED conjunta de T-14 y T-16 · 2026-12-10.

**Evidencia GREEN fix4 (2026-12-10)**

- H2. La caché conserva los recibos y hashes que caben y admite instantáneas de aprobados hasta el límite compartido de 12 MiB. `--check` avisa por stderr al excluir entradas. Con 14 aprobados, la prueba mostró 14 lecturas en frío y 1 en caliente, con aviso.
- H3. En Windows sin sello, la firma incluye el SHA-256 de los mismos bytes que se leen para obtener el texto. `--check` devolvió `ok` tras sustituir el contenido y mantener el tamaño y restaurar el mtime anterior.
- `python -m pytest -n 2 -q -m "not serie" skills/knowledge-services/scripts/ agent-kits/shared/test_redact*.py agent-kits/shared/test_doctor.py tests/test_kairos_it_harness.py tests/test_redact_corpus_de_no_regresion_y_coste_lineal.py tests/test_copias_declaradas.py tests/test_hook_network_egress.py` → `2289 passed, 2 skipped in 574.59s (0:09:34)` (exit 0).
- `python -m pytest -q -m serie skills/knowledge-services/scripts/test_kairos_revocacion_check.py::test_fix2_fase6_check_completa_mil_aprobados_en_la_segunda_pasada` → `1 passed in 32.91s` (exit 0).
- `python -m pytest -q skills/knowledge-services/scripts/test_kairos_revocacion_check.py tests/test_kairos_it_harness.py` → `57 passed in 184.62s (0:03:04)` (exit 0).
- `python -m pytest -q skills/knowledge-services/scripts` → `462 passed, 1 skipped in 446.59s (0:07:26)` (exit 0).
- `export-interop.py --check` → `84 ficheros al día` (exit 0). `lint_plugin.py` → `10 agentes · 0 errores · 16 avisos` (exit 0, avisos previos). `scope-check.py --base HEAD` → 0 rutas fuera de alcance (exit 0). La base histórica `1436aaa` registra 36 rutas fuera de alcance y 5 criterios anteriores al fix4 (exit 1).
- `usage-meter close --runtime codex` persistió 0,16 h IA y 25 min de reloj, con cobertura completa y atribución por sesión. La medición conjunta usa una sola ventana a efectos del total, porque las dos se solapan.


RED: `skills/knowledge-services/scripts/test_kairos_revocacion_check.py -k fix5_fase6` falló con 3 AssertionError en fix5 (J2): 3 failed, 36 deselected in 15.94s (exit 1). La siguiente pasada retuvo tres recibos borrados y expulsó un aprobado vivo. El tope de entradas retuvo los cinco recibos más viejos y expulsó los cinco más nuevos. El tope de bytes expulsó los dos aprobados más nuevos. `usage-meter` midió 0,06 h IA y 5 min de reloj para la pasada conjunta de T-14 y T-16, con cobertura completa · 2026-12-10.

**Evidencia GREEN fix5 (2026-12-10)**

- J2. El inventario poda aprobados y recibos ausentes, y la proyección descarta las huellas sin una entrada y un recibo vigentes. Al alcanzar el límite de bytes o de entradas, cada sección prioriza las entradas incorporadas o actualizadas más recientemente y conserva ese orden al recargar la caché.
- `python -m pytest -q skills/knowledge-services/scripts/test_kairos_revocacion_check.py tests/test_kairos_it_harness.py` → `60 passed in 211.65s` (exit 0).
- Regresión solicitada con `-n 2 -m "not serie"` y el oráculo externo → `2301 passed, 2 skipped in 622.64s` (exit 0).
- Primera pasada `-m serie` con el oráculo externo → `1 failed, 34 passed, 2303 deselected in 319.12s`. La segunda comprobación con 1.000 aprobados devolvió plazo agotado tras 6,06 s.
- `python -m pytest -q skills/knowledge-services/scripts` → `2 failed, 463 passed, 1 skipped in 633.10s`. Fallaron los plazos del caso de 1.000 aprobados (6,06 s) y de CA-04 con destino caído (6,97 s; límite de 5 s).
- El perfil de la prueba con 1.000 aprobados reprodujo el agotamiento del plazo tanto con el código del fix5 (5,35 s) como con los módulos de `HEAD` antes del GREEN (6,18 s). En ambos se agotó el presupuesto durante la lectura de recibos. La serialización de la caché tardó entre 0,012 s y 0,015 s.
- Al repetir los dos fallos por separado, CA-04 con destino caído dio `1 passed in 18.12s`. La prueba `serie` de 1.000 aprobados volvió a agotar el plazo tras 5,39 s en la segunda pasada.
- La repetición de ese mismo caso `-m serie` con un `--basetemp` nuevo y de ruta corta dio `1 passed in 76.93s` (exit 0). Los 35 casos de `serie` y los dos fallos de la suite completa tienen un resultado verde en la ejecución conjunta o en la repetición aislada.
- Conservación de párrafos y `test_context_footprint.py` → `58 passed in 30.52s`. Interop → 84 ficheros al día. Lint del plugin → 0 errores y 16 avisos previos. Alcance contra `HEAD` → 0 rutas fuera de alcance. La base histórica `1436aaa` registra las 36 rutas y los 5 criterios previos al fix5.
- `usage-meter close --runtime codex` persistió las dos mediciones con cobertura completa. La pasada conjunta registra 0,23 h IA y 43 min de reloj. Las ventanas se solapan y se cuenta una sola vez.

Corrección posterior (2026-12-10): el reloj simulado vence al guardar el testigo antes del POST. El test exige salida 0, stderr sin traza ni nombre de excepción, sobre diferido con los mismos bytes y envío en el siguiente sync. Los demás casos cubren la confirmación y limpieza del testigo, una aprobación obsoleta, lápidas, revocaciones adoptadas y `--rebuild`. En `episodic-sync` no se encontró un escape equivalente. La prueba existente de reenvío tras 504 pasó. `usage-meter` registró 0,11 h IA y 8 min de reloj con cobertura completa.

RED: `test_kairos_entrega_documental.py` y `test_kairos_revocacion_check.py`, seleccionados con `-k t16_plazo`, devolvieron `11 failed in 13.43s` (exit 1). Los 11 `AssertionError` observaron `(1, False, True)` para código de salida, presencia de `Traceback` y presencia de `_PlazoDocumental` en stderr, frente a `(0, False, False)`.

**GREEN de la corrección posterior**

El adaptador convierte `_PlazoDocumental` en `estado: incompleto`. El motor devuelve el sobre reclamado a la cola con los mismos bytes y sin incrementar sus intentos. El siguiente `sync` vuelve a planificar las revocaciones pendientes de preparar. `--rebuild` usa el testigo local y el manifiesto para confirmar la publicación sin repetir el POST. En la prueba del vencimiento tras el POST quedaron persistidos la atribución local y el cursor de versión 1.

`python -m pytest -q skills/knowledge-services/scripts/test_kairos_revocacion_check.py tests/test_kairos_it_harness.py` (exit 0)

```text
71 passed in 283.07s (0:04:43)
```

`python -m pytest -q skills/knowledge-services/scripts` (exit 0)

```text
597 passed, 1 skipped in 890.61s (0:14:50)
```

`python -m pytest -n 2 -q -m "not serie" skills/knowledge-services/scripts/` (exit 0)

```text
595 passed, 1 skipped in 923.19s (0:15:23)
```

- `export-interop.py --check` verificó 84 ficheros. `lint_plugin.py` dio 0 errores y 16 avisos previos. `scope-check.py --base HEAD` dio 2 rutas dentro del alcance y 0 fuera. La base histórica `1436aaa` sigue señalando las 36 rutas y los 5 criterios previos.
- `usage-meter close --runtime codex` registró 0,14 h IA y 42 min de reloj, con 65.378 tokens de entrada, 33.506 de salida y 15.163.520 de lectura de caché. Cobertura completa por sesión (`win-002fa06624134599a183541a1b56b4a8`). La medición usó una clave propia de la corrección posterior.

## Fase 7 — Envío episódico (journal e hitos)

**Estado**: completado · **Estimado**: 11,4h IA (9,5h base: implementación 3,3 · revisión 3 intentos 2,0 · corrección 4,2) · **Real**: — · **Coste est.**: 1.385 € · **Tokens est.**: 8,17M · **Lentes**: A + B + **C** (red, secretos, estado durable)

### T-17 — Validador de esquemas por subconjunto y esquemas vendorizados

- **Descripción**: `agent-kits/shared/schema-subset.py` implementa solo las 11 palabras clave que usan `session-summary.v1` y `observation.v1` y **falla cerrado** ante cualquier otra; límites de 1.000 nodos y profundidad 8. Los dos esquemas y sus ejemplos se copian a `kairos_assets/` con origen y fecha.
- **Changelog**: Los resúmenes de sesión y los hitos se validan contra el esquema de Kairos antes de enviarse, sin dependencias externas.
- **Estado**: completado
- **Cerrada**: 2026-12-11
- **Tiempo humano**: est. 4,8h · real —
- **Tiempo IA (ejec.)**: est. 2,4h · real 0,08h (medición parcial)
- **Supervisión**: est. 0,6h (≈25 % IA) · real —
- **Previsión IA**: 1,58M in / 138k out tok · 14 €
- **Dependencias**: ninguna
- **Tipo**: backend
- **Archivos**: `agent-kits/shared/schema-subset.py`, `agent-kits/shared/test_schema_subset.py`, `skills/knowledge-services/backends/kairos_assets/session-summary.v1.schema.json`, `skills/knowledge-services/backends/kairos_assets/observation.v1.schema.json`, `skills/knowledge-services/backends/kairos_assets/ejemplos/`, `skills/knowledge-services/backends/kairos_assets/schema-provenance.json`
- **Cubre (tests)**: —
- **Verificación**:
  - `python -m pytest -q agent-kits/shared/test_schema_subset.py` → verde (ejemplos válidos e inválidos de Kairos, palabra clave desconocida → error, 1.001 nodos y profundidad 9 → error)

**Criterios de aceptación**
- [x] Los ejemplos válidos de Kairos validan y los inválidos fallan con la ruta del error.
- [x] Una palabra clave fuera de las 11 hace fallar la carga del esquema (no se ignora).
- [x] `concepts` y `files_*` con repetidos fallan (`uniqueItems`).

**Subtareas**
- [x] RED: ejemplos y límites
- [x] GREEN: validador
- [x] Copiar esquemas y ejemplos con origen y fecha

**Notas**: se puede ejecutar en paralelo con las Fases 5 y 6 (no depende de ellas). Patrón de módulo compartido con esquemas: `agent-kits/shared/schemas/taxonomy.schema.json`. `schema-provenance.json` registra el commit, la fecha y la ruta relativa de cada copia. Para GREEN se reutilizó la ventana Codex de `usage-meter` abierta en RED.


RED: `python -m pytest -q agent-kits/shared/test_schema_subset.py` falló con AssertionError (55 failed in 4.01s, exit 1). El esqueleto devuelve NotImplemented y la carga no rechaza los esquemas adversos · 2026-12-10.

**Evidencia archivada**: [execution-history.md](execution-history.md).

### T-18 — Registro de hitos en `ledger-write.py` con ocurrencias

- **Descripción**: `ledger-write.py` añade una línea por transición de tarea a `docs/roadmap/<carpeta>/.ledger-write/hitos.jsonl` (carpeta ya ignorada por git), bajo el mismo cerrojo con el que escribe el ledger; cubre también `usage-meter close`. Si la escritura del registro falla, avisa con `ledger:` y nunca bloquea la transición.
- **Changelog**: Cada cambio de estado del ledger deja un registro local de hitos que permite contar reaperturas sin tocar `tasks.md`.
- **Estado**: completado
- **Cerrada**: 2026-12-11
- **Tiempo humano**: est. 4,8h · real —
- **Tiempo IA (ejec.)**: est. 1,8h · real 0,04h (medición parcial)
- **Supervisión**: est. 0,45h (≈25 % IA) · real —
- **Previsión IA**: 1,19M in / 103k out tok · 10 €
- **Dependencias**: ninguna
- **Tipo**: backend
- **Archivos**: `agent-kits/shared/ledger-write.py`, `agent-kits/shared/test_ledger_write_hitos.py`, `agent-kits/shared/ledger-write.md`, `agent-kits/shared/README.md`
- **Cubre (tests)**: —
- **Verificación**:
  - `python -m pytest -q agent-kits/shared/test_ledger_write_hitos.py tests/test_ledger_write.py agent-kits/shared/test_roadmap_sync.py` → verde
  - `python -m pytest -q tests/test_hook_network_egress.py` → verde

**Criterios de aceptación**
- [x] Una tarea cerrada, reabierta y cerrada de nuevo deja dos líneas `completado` para esa tarea (ocurrencias 1 y 2).
- [x] El registro se escribe bajo el cerrojo existente; dos procesos concurrentes no pierden líneas (test con dos procesos).
- [x] Un fallo de escritura del registro deja la transición del ledger hecha y un aviso `ledger:`.
- [x] `hitos.jsonl` no entra en git (`git check-ignore` lo confirma).

**Subtareas**
- [x] RED: ocurrencias, concurrencia y fallo de escritura
- [x] GREEN: escritura append-only junto a `_emit`

**Notas**: patrón en `agent-kits/shared/ledger-write.py:548` (`_emit`) y `:579` (carpeta `.ledger-write` con su `.gitignore`). Contrato compartido: arista E66 (piezas que describen: `agent-kits/dev-cycle/references/phase6-close.md`, `docs/CONVENTIONS.md` regla 7 y EN, `agent-kits/shared/README.md`); si el cambio no altera E66, basta con `agent-kits/shared/README.md`.


RED: `agent-kits/shared/test_ledger_write_hitos.py` falló con AssertionError: «no se creó .ledger-write/hitos.jsonl» (ocurrencias, concurrencia, usage-meter close y JSONL); stderr vacío al fallar la escritura. Pytest: 5 failed, 1 passed in 10.14s (exit 1). git check-ignore pasó · 2026-12-10.

**Evidencia archivada**: [execution-history.md](execution-history.md).

### T-19 — Episodios: resumen de sesión e hitos como eventos validados

- **Descripción**: construir los eventos episódicos en `kairos.py` (vía la función opcional nueva `capturar(episodios, cfg)`): un `remember` por sesión del journal (`event_type: summary`, `generate: false`, `validation_status: observed`, `session-summary.v1`) y uno por hito (tarea cerrada `note`+`change`; veredicto o decisión `note`+`decision`; retro `learning`+`discovery`) con `item_id` y `event_id` UUIDv5 que incluyen `project_id` y la ocurrencia, `version: 1`. Redacción (T-02) y validación local (T-17) antes de encolar.
- **Changelog**: Los resúmenes de sesión y los hitos del ledger se convierten en eventos validados y redactados, con una identidad estable por ocurrencia.
- **Estado**: completado
- **Cerrada**: 2026-12-11
- **Tiempo humano**: est. 8,4h · real —
- **Tiempo IA (ejec.)**: est. 3,48h · real 0,19h (GREEN)
- **Supervisión**: est. 0,87h (≈25 % IA) · real —
- **Previsión IA**: 2,30M in / 200k out tok · 20 €
- **Dependencias**: T-17, T-18, T-02
- **Tipo**: backend
- **Archivos**: `skills/knowledge-services/backends/kairos.py`, `skills/knowledge-services/scripts/test_kairos_episodios.py`, `skills/knowledge-services/scripts/fixtures/ledger_hitos/`
- **Cubre (tests)**: —
- **Verificación**:
  - `python -m pytest -q skills/knowledge-services/scripts/test_kairos_episodios.py agent-kits/shared/test_schema_subset.py` → verde

**Criterios de aceptación**
- [x] CA-24: cada evento valida contra su esquema; cada `evidence_quote` aparece literal en `narrative`; con `payload.facts`, cada cita aparece literal en `content + "\n" + problem + "\n" + correction` ya redactados; sin `category: agent-activity` ni etiquetas `capture:*`; un evento inválido no se encola y queda como fallo permanente con la ruta del error.
- [x] CA-19 (hitos): un secreto de cada patrón en un hito, incluido `payload.structured`, no aparece en el evento.
- [x] Hito «decisión»: la fila «Decisión» de `evaluation.md` y `estado: aprobado` de `design.md`, ocurrencia 1 por artefacto; retro: `retro.md`, ocurrencia 1.
- [x] Los límites de longitud (`title` ≤ 500, `content` ≤ 100.000, `session_id`/`agent_id` ≤ 200, sin aspecto de secreto) se validan en local.
- [x] (validación kairos 2026-12-09, A9) Una sesión reanudada (mismo `session_id`, otro resumen) no reutiliza `event_id` ni `item_id`: la identidad del resumen es por entrada `SessionEnd` del journal (UUIDv5 con `project_id`, `session_id` y el identificador de la entrada), siempre con `version: 1`. Test: dos entradas del mismo `session_id` dan dos eventos sin `Conflicting event or version` en el falso. Ajuste de spec pendiente: CA-12 dice «un único `remember` por sesión».

**Subtareas**
- [x] RED: ledger de fixture con reapertura, veredicto y retro
- [x] GREEN: construcción de eventos, identidad, redacción y validación

**Notas**: decisiones de identidad en el diseño («Identidad de eventos» y «Fuente de los hitos»). Detalle archivado: [execution-history.md](execution-history.md) · SHA-256 `98f17f82d972`.


RED: `skills/knowledge-services/scripts/test_kairos_episodios.py` falló con AssertionError en los 92 casos nuevos. La cola episódica está vacía y falta el fallo permanente para las entradas inválidas (por ejemplo, `/payload/structured/facts/0/evidence_quote`). Salida de la Verificación: `92 failed, 55 passed in 12.94s` (exit 1) · 2026-12-10.

- Los fixtures pasan episodios sintéticos a `capturar`. El journal identifica cada cierre de sesión con `id_entrada` y la comparación de UUIDv5 usa dos procesos. La recopilación de las fuentes queda en T-20.
- Medición RED omitida. `usage-meter` obtiene los tokens de las transcripciones reales, excluidas de esta pasada.

RED: `skills/knowledge-services/scripts/test_kairos_episodios.py::test_fix1_f7_f1_py310_valida_fecha_de_sesion_y_vigencia` falló con 6 AssertionError (F1). Con `fromisoformat` de Python 3.10 simulado, `Z` y las fracciones de 1, 2, 4 y 5 dígitos dieron fallos permanentes en `/occurred_at`, `/payload/facts/0/valid_from` o `/payload/facts/0/valid_until`. Pasaron las fracciones de 3 y 6 dígitos con `+02:00` y `-00:00` y los 9 rechazos de fechas inválidas con ruta. Selección `pytest -q --tb=line -k fix1_f7` en los tres ficheros de regresión → `10 failed, 11 passed, 163 deselected in 23.09s` (exit 1, todos los fallos por aserción). `usage-meter` en Codex midió 0,04 h de IA y 6 min de reloj para el RED conjunto de T-19 y T-20 · 2026-12-11.

**Evidencia archivada**: [execution-history.md](execution-history.md).

### T-20 — `episodic-sync.py`: captura, `event_status`, conciliación y prueba real episódica

- **Descripción**: script genérico `skills/knowledge-services/scripts/episodic-sync.py --backend <id> [--dry-run|--status]` que reúne episodios neutros (journal e hitos), consulta `capture_policy` con la clave de escritura y llama `capturar`. `kairos.py` aporta `enviar`/`estado_remoto` episódicos con la tabla de `event_status` del diseño sobre la cola episódica del motor. `kairos-it.py` gana `--fase episodica`.
- **Changelog**: Nuevo envío del journal y de los hitos a la memoria externa, solo cuando la política de captura del proyecto lo permite.
- **Estado**: completado
- **Cerrada**: 2026-12-11
- **Tiempo humano**: est. 8,4h · real —
- **Tiempo IA (ejec.)**: est. 3,72h · real 0,52h (medido, incluye 0,20h del fix1 conjunto)
- **Supervisión**: est. 0,93h (≈25 % IA) · real —
- **Previsión IA**: 2,45M in / 213k out tok · 21 €
- **Dependencias**: T-19, T-13
- **Tipo**: backend
- **Archivos**: `skills/knowledge-services/scripts/episodic-sync.py`, `skills/knowledge-services/backends/kairos.py`, `skills/knowledge-services/backends/_delivery.py`, `skills/knowledge-services/scripts/test_episodic_sync.py`, `skills/knowledge-services/scripts/test_delivery.py`, `skills/knowledge-services/scripts/test_delivery_acceso.py`, `skills/knowledge-services/scripts/test_nucleo_sin_backend_concreto.py`, `tests/integration/kairos-it.py`, `tests/test_kairos_it_harness.py`, `skills/knowledge-services/scripts/test_kairos_doctor.py`, `tests/test_console_encoding.py`
- **Cubre (tests)**: —
- **Verificación**:
  - `python -m pytest -q skills/knowledge-services/scripts/test_episodic_sync.py tests/test_kairos_it_harness.py` → verde
  - `python -m pytest -q skills/knowledge-services/scripts agent-kits/shared/test_journal.py tests/test_hook_network_egress.py` → verde

**Criterios de aceptación**
- [x] (deuda n1-n3 de la revisión de la Fase 5, intento 3) Con el primer productor real del motor:
  - las filas huérfanas del índice de pendientes se limpian al drenar;
  - un «database is locked» al registrar el `DELETE` tras completar no aborta el drenaje (se reintenta o se deja como huérfana limpiable);
  - el productor encola por lotes, con una sola conexión y transacción, con un coste medido por alta en el ledger.
- [x] (deuda m5 de la revisión de la Fase 5) La cola que escribe el productor y lee M8 en `/doctor` vive en un espacio de nombres propio, que no puede colisionar con la cola de `knowledge-sync` aunque `project_id` coincida con el id de un backend; un test lo cubre.
- [x] CA-12: con `config.journal: true` y `capture_allowed: true`, un único `remember` por sesión con los campos de la spec; con `capture_mode: off` no se llama a `remember` y el resumen queda en local; el test no lee `.kairos/`.
- [x] CA-13: un evento enviado con timeout se reenvía entero tal como quedó en la cola aunque `redact.py` cambie de patrones; solo se repite tras `{found: false}` fuera de la ventana de 60 s; `Resource not found` en `event_status` es configuración; ningún `isError` cuenta como ausencia.
- [x] CA-14: ledger con tarea cerrada, veredicto y retro → exactamente 3 eventos con el mapeo correcto, `version: 1`, `observed`; repetir no crea eventos; reabrir y cerrar da otro `item_id` (ocurrencia 2) sin `Conflicting event or version`.
- [x] CA-26 (episódico): job `failed` o recibo `superseded` → terminal con `error_code`, fuera de la cola.
- [x] CA-11: con solo clave de lectura, cero llamadas de escritura y «sin clave de escritura».
- [x] M7: `Capture is disabled for this project` en `remember` → configuración retenida, sin dead-letter.
- [x] `episodic-sync.py --status` lista tareas cerradas en el ledger sin hito registrado y `pendiente` antiguos (M8).
- [x] R-ADAPT: `episodic-sync.py` entrega episodios neutros (sin esquemas `*.v1` ni nombres de herramienta) y no nombra a Kairos (añadido a `test_nucleo_sin_backend_concreto.py`); un adaptador sin `capturar` se informa como «no captura», sin error.
- [x] `kairos-it.py --fase episodica` contra el falso imprime `kairos-it: OK <n> comprobaciones`.
- [x] (validación kairos 2026-12-09, A8) La existencia de un evento en `event_status` se decide por la presencia de `receipt` (la respuesta trae `{receipt, jobs, complete}`, sin `found: true`); solo `{found: false, …}` es ausencia (`app.py:559-567`).
- [x] (validación kairos 2026-12-09, B3 y A10) `--fase episodica` exige `capture_mode` `summary`/`full` (si no, `FALLO requisito`), usa el nonce y no exige `complete` salvo con `KAIROS_IT_WORKER=1`.

**Subtareas**
- [x] RED: CA-12 (tres ramas), CA-13, CA-14, CA-26 episódico, CA-11
- [x] GREEN: `episodic-sync.py` genérico
- [x] GREEN: `enviar`/`estado_remoto` episódicos en `kairos.py`
- [x] Ampliar el arnés de integración

**Notas**: orden manual sin comando nuevo (diseño). Patrón de CLI de la skill: `skills/knowledge-services/scripts/knowledge-sync.py:361` (`--outbox-status`). Prueba real opcional: `testing/kairos-it-fase7.md`. Cierre de Fase 7: Lente C obligatoria. Se añaden `_delivery.py`, `test_delivery.py` y `test_delivery_acceso.py` por las deudas n1–n3. RED cubre los casos del motor y del productor. La implementación del motor y la medición del coste por alta corresponden a GREEN.

---


RED: `python -m pytest -q --tb=no -k t20 skills/knowledge-services/scripts/test_episodic_sync.py skills/knowledge-services/scripts/test_delivery.py skills/knowledge-services/scripts/test_delivery_acceso.py tests/test_kairos_it_harness.py` falló con 33 failed, 82 deselected in 72.28s (0:01:12). exit=1 assertions=33/33 errors=0. CA-12/14: 0 envíos frente a 1/3, sin sondeo ni conciliación. CA-11: falta el aviso; CA-13/A8: sin reenvío ni estado episódico. CA-26: sin recibo terminal; M7: motivo None; M8/R-ADAPT: sin salida ni episodios neutros. n1: 256 filas huérfanas; n2: database is locked aborta; n3: (8, 8, 8) frente a (1, 1, 1); m5: M8 leyó la cola de knowledge-sync. B3/A10: invalid choice 'episodica'. La comprobación estática R-ADAPT dio 11 passed in 0.47s. · 2026-12-10.

RED: `skills/knowledge-services/scripts/test_episodic_sync.py::test_fix1_f7_f1_py310_envia_fecha_de_calendario_del_journal` falló con AssertionError (F1). La fecha del journal normalizada con `Z` dio exit 1 y un fallo de preparación. El test espera exit 0 y un evento con la fecha a medianoche UTC · 2026-12-11.

RED: `skills/knowledge-services/scripts/test_kairos_revocacion_check.py::test_fix1_f7_f2_rebuild_recupera_la_version_dos_confirmada_tras_el_plazo` falló con AssertionError (F2). El POST confirmó la versión 2 antes de vencer el plazo. El siguiente `--rebuild` no repitió la escritura y `--check` devolvió exit 1 con «Versión documental distinta». El test espera exit 0 · 2026-12-11.

RED: `skills/knowledge-services/scripts/test_episodic_sync.py::test_fix1_f7_f3_no_prepara_sesiones_encoladas_ni_enviadas` falló con 2 AssertionError (F3). Para 2 y 8 sesiones, la segunda ejecución hizo 14 y 56 llamadas de redacción, validó 2 y 8 sesiones e informó 2 y 8 episodios preparados. El test espera cero en los tres contadores. Selección `pytest -q --tb=line -k fix1_f7` en los tres ficheros de regresión → `10 failed, 11 passed, 163 deselected in 23.09s` (exit 1) · 2026-12-11.

**Evidencia archivada**: [execution-history.md](execution-history.md).

## Fase 8 — Extensibilidad, ciclo, documentación e interop

**Estado**: completado · **Estimado**: 4,8h IA (4,0h base: implementación 2,3 · revisión 3 intentos 0,7 · corrección 1,0) · **Real**: — · **Coste est.**: 657 € · **Tokens est.**: 3,44M · **Lentes**: A (con R-ADAPT) + B

### T-25 — Prueba de extensibilidad: segundo adaptador sin MCP por todo el ciclo

- **Descripción**: adaptador de prueba `type: "memoria-local"` (fixture sin MCP: guarda en un directorio temporal) que implementa el contrato completo, `campos_config`/`validar_config`, `health` con `capacidades`, `enviar`/`estado_remoto` sobre `_delivery.py` y `capturar`. Cargado por `--backends-dir`, pasa por la validación de `/setup` (`backend-config.py`), las filas de `/doctor`, la publicación (`knowledge-sync.py`) y el envío episódico (`episodic-sync.py`) **sin ningún cambio en el núcleo**. Si exige tocar el núcleo, el núcleo está acoplado y la tarea no se cierra.
- **Changelog**: Comprobado que cualquier otra memoria, con o sin MCP, se enchufa con un adaptador sin tocar el núcleo.
- **Estado**: completado
- **Cerrada**: 2026-12-11
- **Tiempo humano**: est. 3,0h · real —
- **Tiempo IA (ejec.)**: est. 1,2h · real 0,09h (medición parcial de RED)
- **Supervisión**: est. 0,3h (≈25 % IA) · real —
- **Previsión IA**: 792k in / 69k out tok · 7 €
- **Dependencias**: T-20, T-11
- **Tipo**: test
- **Archivos**: `skills/knowledge-services/scripts/fixtures/memoria_local_backend/memoria_local.py` (renombra el esqueleto `skills/knowledge-services/scripts/fixtures/memoria_local_backend/memoria-local.py`), `skills/knowledge-services/scripts/test_extensibilidad_sin_mcp.py`; `agent-kits/shared/knowledge-find.py` y `tests/test_knowledge_router_multi.py` (criterio m5: el GREEN del router va en su propio commit).
- **Cubre (tests)**: —
- **Verificación**:
  - `python -m pytest -q skills/knowledge-services/scripts/test_extensibilidad_sin_mcp.py skills/knowledge-services/scripts/test_nucleo_sin_backend_concreto.py` → verde
  - `git show --stat f2e71fb da997f4 -- skills/knowledge-services/scripts/knowledge-sync.py skills/knowledge-services/scripts/episodic-sync.py skills/knowledge-services/scripts/backend-config.py skills/knowledge-services/backends/__init__.py skills/knowledge-services/backends/_delivery.py agent-kits/shared/doctor.py agent-kits/shared/mcp-client.py commands/setup.md` (RED y GREEN del adaptador) → sin ficheros listados

**Criterios de aceptación**
- [x] (deuda m5 de la Fase 3) El router de lectura tiene un tope explícito de backends consultados por intent (con aviso si se supera) y no arranca hilos una vez vencido el plazo común: con 1.550 backends colgados y uno rápido se cumple el plazo (sonda `p_many.py` de la revisión).
- [x] El adaptador no importa `mcp-client.py` (test de importaciones) y no contiene nada de Kairos.
- [x] `backend-config.py --type memoria-local` lista sus campos y rechaza una configuración inválida nombrando el campo.
- [x] `/doctor` pinta sus filas por capacidad con los remedios que devuelve el adaptador.
- [x] `knowledge-sync.py --backend <id>` publica, revoca y verifica a través de `_delivery.py`; `episodic-sync.py` entrega journal e hitos a su `capturar`.
- [x] El commit de la tarea no toca ninguna pieza del núcleo.

**Subtareas**
- [x] RED: recorrido completo con el adaptador sin MCP
- [x] GREEN: adaptador de fixture
- [x] Si algo exige tocar el núcleo: parar, anotar el acoplamiento y devolver el arreglo a la tarea dueña de esa pieza — no se dio: `git show --stat f2e71fb da997f4 -- <núcleo>` vacío (revisión de la Fase 8, intentos 1 y 2)

**Notas**: requisito R-ADAPT, punto 4, del usuario (2026-12-09). El nombre del fixture no imita a ningún producto real ni a los backends retirados. La Lente A la revisa contra R-ADAPT. Se cuenta en la Fase 8 (va antes de T-21 y T-22).


RED: `test_extensibilidad_sin_mcp.py + test_knowledge_router_multi.py (m5), junto al control R-ADAPT` falló con 8 AssertionError, 19 passed (exit 1): faltan configuración, filas, proyección y captura; m5 arrancó 1.551 hilos, 1.550 tras el plazo. Ventana usage-meter abierta · 2026-12-11.

**Evidencia GREEN (2026-12-11)**

- Verificación declarada de extensibilidad y R-ADAPT → `17 passed in 4.02s`.
- `git show --stat f2e71fb da997f4 -- skills/knowledge-services/scripts/knowledge-sync.py skills/knowledge-services/scripts/episodic-sync.py skills/knowledge-services/scripts/backend-config.py skills/knowledge-services/backends/__init__.py skills/knowledge-services/backends/_delivery.py agent-kits/shared/doctor.py agent-kits/shared/mcp-client.py commands/setup.md` → exit 0, stdout vacío.
- Fix1 H5. El fixture devuelve identidades SHA-256 de los episodios preparados y una lista de fallos. Mantener este ajuste de T-25 en un commit separado del cambio de núcleo H6 de T-22.
- Suite solicitada con `-n 2 -m "not serie"` → `631 passed, 1 skipped in 523.23s`.
- `tests/test_knowledge_router_multi.py` → `10 passed in 5.19s`. El router reparte 32 plazas por toda la lista ordenada por ID, avisa de las omisiones y comprueba el plazo antes de arrancar cada hilo. `p_many.py` con 1.550 bloqueados y uno rápido → `1000 ms hits=['id-z'] threads=32`.
- Interop → 84 ficheros al día. Linter del plugin → 0 errores y 16 avisos previos. Linter del ledger → 0 incoherencias y 2 avisos previos. Alcance contra el RED → 0 ficheros fuera de alcance. La base histórica `1436aaa` sigue señalando 36 ficheros y 5 criterios previos.
- `usage-meter close --runtime codex` persistió 0,09 h IA de la sesión que abrió RED, con cobertura parcial por relevo. El consumo de GREEN quedó sin medir.

### T-21 — Paso de envío episódico en `/dev-cycle` Fase 6 y en `/retro`

- **Descripción**: añadir a la Fase 6 de `/dev-cycle` y a `/retro` (tras escribir `retro.md`) la llamada a `episodic-sync.py --backend <id>` cuando haya un backend con captura activa; degrada con aviso y nunca bloquea el cierre. Sin lógica por runtime; regenerar `interop/`.
- **Changelog**: El cierre del ciclo y la retro envían el journal y los hitos a la memoria externa cuando está configurada, sin bloquear nunca.
- **Estado**: completado
- **Cerrada**: 2026-12-11
- **Tiempo humano**: est. 2,4h · real —
- **Tiempo IA (ejec.)**: est. 0,96h · real 0,23h (medido)
- **Supervisión**: est. 0,24h (≈25 % IA) · real —
- **Previsión IA**: 633k in / 55k out tok · 5 €
- **Dependencias**: T-20, T-25
- **Tipo**: docs
- **Archivos**: `commands/dev-cycle.md`, `commands/retro.md`, `agent-kits/dev-cycle/references/phase6-close.md`, `docs/FLOWS.md`, `docs/en/FLOWS.md`, `docs/agents/CONTRACTS.md`, `docs/TOKEN-EFFICIENCY.md`, `docs/en/TOKEN-EFFICIENCY.md` (cifras al cambiar el tamaño de `/dev-cycle`), `interop/**` (regenerado: `commands/` tocados)
- **Cubre (tests)**: —
- **Verificación**:
  - `python scripts/export-interop.py --check` → exit 0 · `python scripts/lint_plugin.py` → sin errores · `python evals/check.py` → exit 0
  - `python -m pytest -q tests agent-kits/shared skills/knowledge-services/scripts -n auto -m "not serie"` → verde (texto de comandos repetido en interop y pruebas de conservación de párrafos)

**Criterios de aceptación**
- [x] El paso dice cuándo se ejecuta, que degrada con aviso y que nunca bloquea; sin red en hooks.
- [x] `interop/` regenerado y `--check` en 0; Codex y OpenCode reciben el mismo paso sin lógica por runtime (CA-18).
- [x] Arista nueva declarada en `docs/agents/CONTRACTS.md` (`/dev-cycle`/`/retro` → `episodic-sync.py`) con su puerta.

**Subtareas**
- [x] Editar `commands/dev-cycle.md` y `agent-kits/dev-cycle/references/phase6-close.md`
- [x] Editar `commands/retro.md`
- [x] `docs/FLOWS.md` y su espejo EN
- [x] Regenerar `interop/` y correr la suite

**Notas**: el texto de los comandos se copia a `interop/`: la verificación corre la suite completa por la lección de `auditoria-astra` T-10 (6 rojos de CI en pruebas de conservación de párrafos).

TDD n/a: el cambio original es de instrucciones de ciclo, documentación e interop generado.

**Evidencia**

- Interop → exit 0, 84 ficheros al día. Linter del plugin → 0 errores y 16 avisos previos. Evals → exit 0, 228 casos y 0 errores.
- Pytest completo en Linux con Python 3.11 y Node 22 → `25 failed, 16255 passed, 79 skipped in 1071.96s`. Los mismos 25 fallos se reprodujeron en `92889a2`.
- Pruebas dirigidas del contrato, interop, conservación de párrafos, hooks y envío → `295 passed, 2 skipped`. Alcance contra `HEAD` → 0 ficheros fuera de alcance. Comparación histórica con `1436aaa` → 36 ficheros y 5 criterios previos.
- `usage-meter` → 0,23 h IA medidas con cobertura completa y coste estimado de 6,25 €.

### T-22 — Documentación, contratos, evals y CHANGELOG

- **Descripción**: actualizar la documentación al hecho de que el plugin incluye un adaptador (Kairos) y un motor de entrega: `SKILL.md` (≤ 200 líneas, `description` ≤ 1.024 caracteres), `backends/README.md` (motor `_delivery.py`, función opcional `capturar`, lista opcional `capacidades` de `health`, episodios neutros), `references/` (activar Kairos; añadir otro MCP de memoria), `add-backend.md`, la doc que decía «el plugin no incluye adaptadores», las aristas nuevas de `CONTRACTS.md`, el caso de evals y los dos CHANGELOG.
- **Changelog**: La documentación explica cómo activar Kairos y cómo enchufar otra memoria, con o sin MCP.
- **Estado**: completado
- **Cerrada**: 2026-12-11
- **Tiempo humano**: est. 4,8h · real —
- **Tiempo IA (ejec.)**: est. 1,92h · real —
- **Supervisión**: est. 0,48h (≈25 % IA) · real —
- **Previsión IA**: 1,27M in / 110k out tok · 11 €
- **Dependencias**: T-21, T-25
- **Tipo**: docs
- **Archivos**: `skills/knowledge-services/SKILL.md`, `skills/knowledge-services/backends/README.md`, `skills/knowledge-services/references/add-backend.md`, `skills/knowledge-services/scripts/test_backends_init.py`, `skills/knowledge-services/references/project-integration.md`, `skills/knowledge-services/references/kairos.md`, `evals/cases/skill-knowledge-services.json`, `docs/agents/CONTRACTS.md`, `docs/agents/knowledge-curator.md`, `docs/agents/ROLES.md`, `agent-kits/shared/README.md`, `docs/README.md`, `docs/en/README.md`, `docs/INTEROP.md`, `docs/en/INTEROP.md`, `docs/CONVENTIONS.md`, `docs/en/CONVENTIONS.md`, `docs/guides/memory.md`, `docs/en/guides/memory.md`, `docs/reference/product.md`, `docs/guides/quality-playbook.md`, `README.md`, `README.es.md`, `CLAUDE.md`, `CHANGELOG.md`, `CHANGELOG.es.md`, `interop/**` (regenerado: la skill viaja sin traducir; se comprueba), `skills/knowledge-services/backends/__init__.py`, `agent-kits/shared/knowledge-schema.py`, `agent-kits/shared/test_knowledge_schema.py` (docstrings del barrido), `docs/en/reference/product.md` (espejo EN), `docs/roadmap/2026-11-26-kairos-memory/tasks.md` (estado y evidencia de T-22), `output/pdf/custom-agents-manual-operativo.pdf`, `output/pdf/custom-agents-manual-operativo.manifest.json`, `output/pdf/guia-resultados-calidad-custom-agents.pdf`, `output/pdf/guia-resultados-calidad-custom-agents.manifest.json` (ediciones derivadas de la guía de memoria, la ficha de producto y la guía de calidad); fix1: `skills/knowledge-services/scripts/fixtures/adaptador_prueba.py` (docstring) y `skills/knowledge-services/scripts/episodic-sync.py` (H6)
- **Cubre (tests)**: —
- **Verificación**:
  - `python scripts/lint_plugin.py` → sin errores ni avisos nuevos (rutas citadas existen; filas de `CONTRACTS.md` con Puerta) · `python evals/check.py` → exit 0 · `python scripts/export-interop.py --check` → exit 0
  - `python -m pytest -q tests agent-kits/shared skills/knowledge-services/scripts evals -n 2 -m "not serie"` → verde (incluye `test_skill_size.py`, `test_source_snapshot.py`, `test_context_footprint.py` y conservación de párrafos)

**Criterios de aceptación**
- [x] Ninguna pieza viva dice ya que el plugin no incluye adaptadores; el núcleo sigue sin nombrar a Kairos.
- [x] `backends/README.md` documenta el contrato del motor (resultado tipado), `capturar` y `capacidades`.
- [x] `references/kairos.md` explica cómo activar Kairos (claves fuera del proyecto, `allow_remote`, remedios de `/doctor`).
- [x] `add-backend.md` describe los dos patrones con el mismo contrato: adaptador MCP por HTTP sobre `mcp-client.py` (Kairos como ejemplo) y adaptador no MCP (servicio local propio o MCP por stdio; T-25 como ejemplo), las funciones opcionales `campos_config`, `validar_config`, `capturar`, la lista `capacidades` y el motor `_delivery.py`; sin lógica por runtime (Claude Code, Codex y OpenCode).
- [x] `test_backends_init.py` permite «kairos» solo en `SKILL.md`, `backends/README.md` y `add-backend.md`; `/setup`, `/doctor` y el núcleo siguen vigilados.
- [x] `CONTRACTS.md` declara las aristas nuevas: adaptador → `mcp-client.py`, adaptador → `_delivery.py`, `episodic-sync.py` → `capturar`, `ledger-write.py` → `hitos.jsonl`.
- [x] Entradas en `[Unreleased]` (EN) y `[Sin publicar]` (ES); espejos EN al día.

**Subtareas**
- [x] Barrido `grep` de «no incluye adaptadores» / «no adapters» en piezas vivas y corrección
- [x] `SKILL.md` y su caso de evals (si cambia la `description`)
- [x] `backends/README.md` y `references/`
- [x] `CONTRACTS.md` y `agent-kits/shared/README.md` (scripts nuevos `mcp-client.py`, `schema-subset.py`)
- [x] CHANGELOG EN/ES (vía `changelog-sync` al cerrar, o a mano con el mismo formato)

**Notas**: piezas que describen tomadas de `docs/agents/CONTRACTS.md`: E16 (`backends/README.md`, `docs/agents/knowledge-curator.md`), E17 (`capabilities.py`, `backends/README.md`), E18 (`agents/knowledge-curator.md` solo si cambia su texto, `docs/agents/ROLES.md`), E25 y E43 (`agent-kits/shared/README.md`, `SKILL.md`). Si `agents/knowledge-curator.md` cambia, añadir `interop/**` por `agents/`. Los registros fechados (roadmap, knowledge, CHANGELOG publicados) no se reescriben.

- T-19 añade `capturar(episodios, cfg)` como función opcional. Documentar en `backends/README.md` los episodios neutros de tipo `sesion` o `hito`, el resultado con `ok`, `encolados` y `fallos`, y el registro local de fallos permanentes con ruta.

- Sustituciones de prosa. Los párrafos y filas sobre la ausencia de adaptadores en el mapa de la skill, su contrato, las guías, los índices y las fichas de producto ahora describen el adaptador incluido y la activación por proyecto. Los docstrings del cargador y del esquema conservan el contrato genérico. E16–E18 y la ficha del Curator reflejan la carga, las sondas y los dueños actuales. El párrafo de caché SQLite y la fila E25 pasan a describir la lectura local vigente y sus diagnósticos; los índices reconstruibles de hitos y verificación documental se explican con sus fuentes.
- Sustituciones de prosa del fix1. El apartado «Captura episódica» y el párrafo de extensiones de «Cómo añadir un backend» precisan las fuentes del productor, las devoluciones y la conciliación que usa el CLI. El docstring del adaptador de prueba describe su carga explícita y la ubicación del adaptador distribuido.
- Contexto. Las instrucciones de configuración y transporte viven en referencias bajo demanda. El mapa queda dentro de los topes de esta tarea; el tamaño medido describe fuente y no consumo facturado.

- El encabezado temático del CHANGELOG deja disponible el marcador que `changelog-sync` reconoce al cerrar la iniciativa.

TDD n/a: la tarea original actualiza documentación, contratos y evals. El cambio ejecutable H6 del fix1 tiene su propia evidencia RED.

**Evidencia**

- Linter del plugin → 0 errores, 16 avisos previos. Evals → 229 casos, 0 errores. Ledger → 0 incoherencias y 2 avisos previos. Interop regenerado → 84 ficheros al día.
- Pytest completo con `-n 2` en Ubuntu (WSL), Python 3.11.18 y Node 22.20 → `28 failed, 16301 passed, 79 skipped, 5 warnings, 79 subtests passed in 920.02s`. Coinciden 25 fallos con la base `92889a2`. Windows se detuvo por un error interno de `xdist` en la prueba de actividad de Git.
- Repetición dirigida con `-n 2` tras corregir los tres fallos del cambio → `474 passed, 2 skipped in 16.23s`. `check-handbook.py` → exit 0.
- Contexto → 148 líneas, description de 540 caracteres, 11.328 caracteres de fuente. Alcance frente a `HEAD` → 0 ficheros fuera de alcance. Base histórica `1436aaa` → 36 ficheros y 5 criterios previos.
- `usage-meter` en Codex → medición parcial por proyecto de 0,32 h y 5,62 € estimados. Tiempo de la tarea sin atribución fiable.

**Evidencia (RED fix1 · 2026-12-11)**

RED: `skills/knowledge-services/scripts/test_episodic_sync.py::test_una_politica_de_captura_incompleta_avisa_y_deja_los_episodios_en_local` falló con 3 AssertionError (H6). Sin `permitida` o `detalle` devolvió exit 1 con KeyError en vez de exit 0 con aviso. Sin `conciliar` devolvió exit 0 pero no avisó de que la política estaba incompleta. Ejecución conjunta con T-28 → `13 failed, 77 passed in 54.49s` (exit 1).

**Evidencia fix1 (GREEN)**

- Pytest dirigido de archivado, ledger, envío episódico, extensibilidad sin MCP y carga de backends → 139 passed in 141.42s (exit 0). Las tres políticas incompletas avisan, conservan las fuentes locales y devuelven 0.
- Conservación de párrafos y presupuesto de contexto → 141 passed, 1 skipped. Diet-check → 0 párrafos perdidos. Linter del plugin → 0 errores y 16 avisos previos. Evals → 229 casos, 0 errores. Interop → 84 ficheros al día.
- Alcance contra HEAD y contra 1436aaa → exit 0, 0 ficheros fuera de alcance. La medición compartida de esta pasada figura en T-28.

### T-28 — `ledger-archive.py` archiva la evidencia de las tareas completadas de fases cerradas

- **Descripción**: el ledger de esta iniciativa está a 257 KB con el tope de lectura en 256 KiB y `--fases-cerradas` solo gana un 2 %: lo que pesa son los bloques `**Evidencia …**` (con o sin calificador: `fix1`, `pasada RED`, fecha) de tareas `completado` en fases cerradas, que el archivador no mueve. Con `--fases-cerradas`, esos bloques pasan a `execution-history.md` con los bytes intactos y su SHA-256, y en el ledger queda un puntero por tarea, como ya hace con Verificación y Notas.
- **Changelog**: El archivador del ledger también mueve al histórico la evidencia de las tareas cerradas, para que los ledgers largos no superen el tope de lectura.
- **Estado**: completado
- **Cerrada**: 2026-12-11
- **Tiempo humano**: est. 2,4h · real —
- **Tiempo IA (ejec.)**: est. 0,6h · real 0,05h (medido)
- **Supervisión**: est. 0,15h (≈25 % IA) · real —
- **Previsión IA**: 400k in / 35k out tok · 4 €
- **Dependencias**: ninguna
- **Tipo**: backend
- **Archivos**: `agent-kits/shared/ledger-archive.py`, `agent-kits/shared/test_ledger_archive.py`, `agent-kits/shared/README.md`, `docs/roadmap/2026-11-26-kairos-memory/execution-history.md`
- **Cubre (tests)**: `agent-kits/shared/test_ledger_archive.py`
- **Verificación**:
  - `python -m pytest -q agent-kits/shared/test_ledger_archive.py tests/test_ledger_lint.py` → verde
  - `python agent-kits/shared/ledger-archive.py --fases-cerradas --apply docs/roadmap/2026-11-26-kairos-memory` → el ledger baja de 200 KB y `ledger-lint.py` da 0 incoherencias

**Criterios de aceptación**
- [x] Con `--fases-cerradas`, cada bloque que empieza por una línea `**Evidencia` dentro de una tarea `completado` de una fase cerrada se mueve entero a `execution-history.md` (bytes intactos + SHA-256) y deja un puntero por tarea; sin la opción, nada cambia.
- [x] Nunca se mueve evidencia de tareas abiertas, de fases abiertas, ni los criterios, subtareas o campos de la tarea; el veredicto de `ledger-lint.py` y `scope-check.py` no cambia tras archivar.
- [x] Idempotente: una segunda pasada no escribe nada; un histórico ilegible o un ledger que no se puede leer entero deja todo como estaba.
- [x] Probado con un ledger sintético, nunca con uno real.

**Subtareas**
- [x] RED con ledger sintético
- [x] GREEN en `ledger-archive.py`
- [x] Aplicar sobre el ledger de kairos-memory y pegar los bytes antes y después

RED: `agent-kits/shared/test_ledger_archive.py` falló en 9 casos por aserción (exit 1) · 2026-12-11.

**Evidencia (RED)**

- `python -m pytest -q --tb=line agent-kits/shared/test_ledger_archive.py` → `9 failed, 39 passed in 25.30s`. Todos los fallos son por aserción, con ledgers sintéticos.
- Ocho casos detectaron que la evidencia elegible seguía en el ledger o que el archivador no aplicaba cambios. El histórico ilegible devolvió 0 en vez de 2 y ambos ficheros quedaron intactos. El caso del ledger ilegible pasó.
- `usage-meter` abrió la ventana en Codex. `ledger-write` rechazó el formato mixto (`mixed_newlines`), por lo que la edición conservó los saltos de línea del bloque.

**Evidencia (GREEN)**

- `python -m pytest -q agent-kits/shared/test_ledger_archive.py tests/test_ledger_lint.py` → `73 passed in 104.91s`. Se corrigió la ruta de `test_ledger_lint.py` en Verificación. Los casos de archivado usan ledgers sintéticos.
- `ledger-archive.py --fases-cerradas --apply` → exit 0. Se archivaron 39 bloques de 18 tareas. Se verificaron los 39 SHA-256, los bytes de cada bloque, los 18 enlaces y la integridad del histórico previo y de las revisiones. La segunda aplicación devolvió `aplicado=false`.
- Tamaño en disco tras aplicar → `tasks.md` de 260.487 a 191.109 bytes (−27 %) y `execution-history.md` de 75.734 a 152.475 bytes. El archivador informó 260.449 bytes iniciales tras normalizar los saltos de línea.
- `ledger-lint.py` → exit 0, 0 incoherencias y 2 avisos previos. `scope-check.py --base 1436aaa` → exit 1 antes y después, con los mismos 36 ficheros fuera de alcance y 5 criterios alterados. Con `--base HEAD` → exit 0 y 0 ficheros fuera de alcance.
- `python scripts/lint_plugin.py` → 0 errores y 16 avisos previos. Conservación de párrafos y carga bajo demanda → 43 tests verdes. Puertas de presupuesto de contexto y estimación de tokens → 15 tests verdes. La fila del README compartido se amplió para describir el nuevo comportamiento de `--fases-cerradas`.
- `usage-meter` en Codex → 0,05 h IA y 6 min de reloj, con cobertura completa y atribución por sesión para la ventana medida (`win-eb272ceda08743509bbee56d1f0f435b`).

**Evidencia (RED fix1 · 2026-12-11)**

RED: `agent-kits/shared/test_ledger_archive.py` falló con 10 AssertionError (H1–H3). La valla sin cerrar modificó ambos ficheros, se archivaron los seis límites protegidos y la evidencia ajena de H3 y H4, y el verificador aceptó un plan que perdía una subtarea. `python -m pytest -q --tb=short agent-kits/shared/test_ledger_archive.py skills/knowledge-services/scripts/test_episodic_sync.py` → `13 failed, 77 passed in 54.49s` (exit 1). `usage-meter` en Codex midió 0,06 h IA y 2 min de reloj para T-22 y T-28.

**Notas**: la abrió el orquestador el 2026-12-11 al ver que el ledger, a 300 bytes del tope de lectura, bloquearía las revisiones que faltan (Fase 8, Fase 6 tras T-27 y Fase 9).

**Evidencia fix1 (GREEN)**

- test_ledger_archive.py y test_ledger_lint.py sobre el código final → 83 passed in 90.02s (exit 0). El archivador conserva los bloques ajenos, aborta ante una valla sin cerrar y rechaza el plan si pierde contenido protegido.
- Dos pasadas de ledger-archive.py --fases-cerradas --apply → exit 0, 211019 → 211019 bytes en el informe y «nada que archivar». SHA-256 y mtime del ledger y del histórico idénticos. El ledger ya superaba los 200 KB al comenzar este fix.
- Ledger-lint → 0 incoherencias y 2 avisos previos. Scope-check contra HEAD y 1436aaa → exit 0, 0 ficheros fuera de alcance.
- Usage-meter en Codex → 0,10 h IA (7 min de reloj, 0,84 € estimados), medición compartida por T-28 y T-22, contada una vez.

**Evidencia fix2 (RED)**

RED: `agent-kits/shared/test_ledger_archive.py` → `6 failed, 11 passed, 58 deselected in 6.22s` (exit 1). Cuatro aserciones detectaron listas o prosa huérfana tras cabeceras con fecha o paréntesis. Dos aserciones detectaron que `verificar` aceptaba una frontera adulterada que dejaba cuerpo en el ledger o archivaba prosa ajena.

**Evidencia fix2 (GREEN)**

- `test_ledger_archive.py` y `tests/test_ledger_lint.py` → 100 passed. La sonda archiva los tres bloques completos y el verificador rechaza ambos planes adulterados.
- Auditoría del ledger real → 39 bloques completos con sus SHA-256 verificados, 18 punteros y 0 cuerpos huérfanos. `f974183` no cambió el histórico. Reaplicación con `--fases-cerradas --apply` → exit 0, 0 bloques nuevos, `tasks.md` 215807 → 215807 bytes y `execution-history.md` 152475 → 152475 bytes, con hashes idénticos. El ledger ya superaba los 200 KB al iniciar el fix.
- Archivado en seco con `--fases-cerradas` → 73/73 ledgers con exit 0. Once bloques con cuerpo y una cabecera sola en T-38 de plugin-audit-2, seguida por `RED:` y referencias de archivado previas.
- `ledger-lint.py` → 0 incoherencias y 2 avisos previos. `lint_plugin.py` → 0 errores y 16 avisos previos. `scope-check.py` contra `HEAD` y `1436aaa` → exit 0. Conservación de párrafos y carga bajo demanda → 43 passed. Presupuesto de contexto y estimación de tokens → 15 passed.
- `usage-meter` (Codex) → 0,07 h IA y 9 min de reloj, con cobertura completa y atribución por sesión (`win-0cd24f655bd54c99a79e11f4b83a43c4`).

RED: `python -m pytest -q --tb=line agent-kits/shared/test_ledger_archive.py` → `16 failed, 80 passed in 117.45s` (exit 1, todo por aserción). Cuatro listas pegadas quedaron partidas, nueve bloques ambiguos se propusieron para archivar, faltó el aviso legible y dos casos con valla abierta devolvieron 2. Los casos con prosa o lista separada hasta un delimitador explícito ya pasaban. · 2026-12-11.

**Evidencia fix3 (GREEN)**

- Archivado hasta delimitador explícito y verificación independiente del tramo retirado. Los bloques ambiguos se conservan íntegros con motivo en el informe. La sonda `probe3.py` pasa en LF y CRLF.
- Pruebas sintéticas de archivado válido y contenido protegido. La plantilla delimita el bloque con `---` antes de Subtareas para comprobar que la evidencia se mueve entera y las subtareas quedan intactas.
- Prueba de contenido protegido. Subtareas, campos y casillas dentro del tramo pasan a exigir la omisión íntegra. La prosa separada se protege tras `---` y se comprueba su inclusión cuando queda dentro del tramo.
- Prueba de valla abierta. Se comprueba que el bloque ambiguo queda intacto con aviso y que un bloque anterior con delimitador propio puede archivarse entero.
- Prueba del verificador. Los planes adulterados reproducen un cuerpo partido, un campo protegido retirado y un delimitador atravesado con bytes y SHA coherentes.
- `test_ledger_archive.py` y `tests/test_ledger_lint.py` (ruta de `git ls-files`) → 122 passed. Conservación de párrafos, carga bajo demanda y presupuesto de tokens → 58 passed.
- Reaplicación real con `--fases-cerradas --apply` → exit 0, 0 bloques nuevos, 39 bloques íntegros con SHA-256 cotejados con el origen, 18 punteros y 0 cuerpos huérfanos. `execution-history.md` conserva 152.475 bytes.
- En seco → 73/73 ledgers con exit 0 y ficheros intactos. `fix3-ledgers-seco.json` registra los motivos de las 106 revisiones y 156 fases omitidas. Ningún bloque de evidencia real quedó omitido. Los casos sintéticos comprueban sus avisos en JSON y texto.
- `ledger-lint.py` → 0 incoherencias y 2 avisos previos. `lint_plugin.py` → 0 errores y 16 avisos previos. `scope-check.py` contra `HEAD` y `1436aaa` → exit 0.
- `usage-meter` en Codex → 0,10 h IA y 11 min de reloj, con cobertura completa y atribución por sesión (`win-f91a977d359d41bab82a95324d1655fc`).

### T-23 — Barrido de nombres retirados, multi-runtime y suite completa

- **Descripción**: puerta final de la iniciativa: ningún fichero nuevo o modificado nombra los backends retirados (CA-17), `export-interop.py --check` y el linter en verde (CA-18), y la suite completa como en `ci.yml`, también en Linux (`python:3.11-slim`).
- **Changelog**: Comprobado que la integración funciona igual en Claude Code, Codex y OpenCode.
- **Estado**: completado
- **Cerrada**: 2026-12-11
- **Tiempo humano**: est. 2,4h · real —
- **Tiempo IA (ejec.)**: est. 0,72h · real 0,34h
- **Supervisión**: est. 0,18h (≈25 % IA) · real —
- **Previsión IA**: 475k in / 41k out tok · 4 €
- **Dependencias**: T-22
- **Tipo**: test
- **Archivos**: `docs/roadmap/2026-11-26-kairos-memory/tasks.md`. `.github/workflows/release.yml`, `docs/roadmap/2026-12-09-difusion-v4/tasks.md`, `release.yml.MANUAL-COPY`, `tests/test_release_npm_step.py` (difusion-v4 T-01, propietario en la rama compartida, ajuste de atestación coordinado con T-23). `agent-kits/shared/test_doctor.py`, `agent-kits/shared/test_journal.py`, `agent-kits/shared/test_mcp_client.py`, `agent-kits/shared/test_mcp_client_errores.py`, `agent-kits/shared/test_redact_para.py`, `skills/knowledge-services/backends/kairos.py`, `skills/knowledge-services/scripts/test_backend_config.py`, `skills/knowledge-services/scripts/test_delivery.py`, `skills/knowledge-services/scripts/test_delivery_acceso.py`, `skills/knowledge-services/scripts/test_episodic_sync.py`, `skills/knowledge-services/scripts/test_kairos_config.py`, `skills/knowledge-services/scripts/test_kairos_doctor.py`, `skills/knowledge-services/scripts/test_kairos_documento.py`, `skills/knowledge-services/scripts/test_kairos_entrega_documental.py`, `skills/knowledge-services/scripts/test_kairos_episodios.py`, `skills/knowledge-services/scripts/test_kairos_lectura.py`, `skills/knowledge-services/scripts/test_kairos_revocacion_check.py`, `skills/knowledge-services/scripts/test_mcp_fake_server.py`, `tests/integration/privacy-oracle-drift.py`, `tests/test_console_encoding.py`, `tests/test_kairos_it_harness.py` (arreglos y tests de T-23). `docs/INSTALL.md`, `docs/demo/demo.svg`, `docs/demo/demo.tape`, `docs/demo/video-script.md`, `docs/en/INSTALL.md`, `scripts/demo/capture.py`, `scripts/demo/demo-script.json`, `scripts/demo/fixture/check_csv.py`, `scripts/demo/fixture/docs/roadmap/2026-01-01-orders-csv/evaluation.md`, `scripts/demo/fixture/docs/roadmap/2026-01-01-orders-csv/improvement-plan.md`, `scripts/demo/fixture/docs/roadmap/2026-01-01-orders-csv/spec.md`, `scripts/demo/fixture/docs/roadmap/2026-01-01-orders-csv/tasks.md`, `scripts/demo/render_terminal_svg.py`, `scripts/release/npm-stage.sh`, `tests/test_demo_record.py`, `tests/test_readme_claims.py` (ficheros previos de difusion-v4 en la rama compartida). `docs/roadmap/2026-11-26-kairos-memory/design.md`, `docs/roadmap/2026-11-26-kairos-memory/evaluation.md`, `docs/roadmap/2026-11-26-kairos-memory/improvement-plan.md`, `docs/roadmap/2026-11-26-kairos-memory/spec.md` (artefactos previos de definición y planificación de kairos-memory). `docs/roadmap/2026-12-09-consola-ux/evaluation.md`, `docs/roadmap/2026-12-09-consola-ux/spec.md` (documentación previa de consola-ux en la rama compartida). `docs/roadmap/2026-12-09-memoria-adaptadores/evaluation.md`, `docs/roadmap/2026-12-09-memoria-adaptadores/spec.md` (documentación previa de memoria-adaptadores en la rama compartida). `docs/roadmap/2026-12-09-memoria-visible/evaluation.md`, `docs/roadmap/2026-12-09-memoria-visible/improvement-plan.md`, `docs/roadmap/2026-12-09-memoria-visible/spec.md`, `docs/roadmap/2026-12-09-memoria-visible/tasks.md`, `docs/roadmap/2026-12-09-memoria-visible/test-plan.md` (documentación previa de memoria-visible en la rama compartida). `docs/roadmap/README.md` (índice previo del plan conjunto de memoria-visible y consola-ux en la rama compartida). `scripts/demo/record.py`, `tests/test_demo_svg.py` (difusion-v4 T-03/T-04, propietarios en la rama compartida, correcciones de la demo para las puertas de T-23). `tests/fixtures/ledger-copies/demo/2026-01-01-orders-csv/evaluation.md`, `tests/fixtures/ledger-copies/demo/2026-01-01-orders-csv/improvement-plan.md`, `tests/fixtures/ledger-copies/demo/2026-01-01-orders-csv/spec.md`, `tests/fixtures/ledger-copies/demo/2026-01-01-orders-csv/tasks.md` (copias literales fijas para la prueba de la demo).
- **Cubre (tests)**: —
- **Verificación**:
  - `python -m pytest -q tests/test_retired_backends_absent.py` → verde · `git diff --name-only master... | xargs grep -il -E "<los dos nombres de testing/retirada.md>"` → vacío salvo los históricos permitidos
  - `python scripts/export-interop.py --check` → exit 0 · `python scripts/lint_plugin.py` → sin errores · `python evals/check.py` → exit 0
  - los pasos de `ci.yml.MANUAL-COPY` (pytest con `-n auto -m "not serie"`, los `serie`, suites de Node, sintaxis) → verde en Windows y en `python:3.11-slim`

**Criterios de aceptación**
- [x] (deuda del intento 2 de la Fase 7, Minor de B) Las fechas escritas a mano (frontmatter del journal, ledger, `facts`) se validan con una expresión RFC 3339 estricta antes de `fromisoformat`, de modo que local y servidor (`AwareDatetime`) acepten y rechacen lo mismo en Python 3.9-3.13 (`T09Z`, zona con segundos, `z` minúscula, `+0200`; sondas `scratchpad/km/rev/f7b/`; `skills/knowledge-services/backends/kairos.py:1405-1417`).
- [x] (intermitencia previa vista en la Fase 7) `agent-kits/shared/test_journal.py::test_replay_con_recover_transcript_inactivo_recupera` no depende de la carga: el plazo de `replay(budget_ms=2000)` cuenta desde antes del cerrojo (`agent-kits/shared/journal.py`, ~520); se corrige la causa o el test se marca `serie` con motivo.
- [x] (nota del intento 6 de la Fase 6) `test_fix2_fase6_check_completa_mil_aprobados_en_la_segunda_pasada` (marca `serie`) pasa 5 de 5 en el contenedor Linux de la CI; si no, se amplía el margen del plazo de `--check` sin relajar el criterio de 1000 entradas. Selector vigente: `test_check_completa_mil_aprobados_en_la_segunda_pasada`.
- [x] CA-17 y CA-18 verificados con salida pegada.
- [x] Suite completa en verde en Linux; cualquier rojo se investiga, ninguno se acepta como «de siempre».
- [x] `python agent-kits/shared/scope-check.py docs/roadmap/2026-11-26-kairos-memory` → exit 0.

**Subtareas**
- [x] Barrido CA-17
- [x] Gates de interop, linter y evals
- [x] Suite completa en Windows y Linux — Linux (`python:3.11-slim`, como `ci.yml`) en verde. Windows: los rojos que quedan son de entorno (captura de git en `test_agent_activity_git.py`, un plazo de 15 s y el `EEXIST` del instalador al atravesar junctions de OneDrive); pasan en repetición dirigida salvo el del instalador, que va a deuda con destino BACKLOG de mantenimiento del instalador (corrección probada 3/3 en copia aislada, evidencia de T-23)
- [x] `scope-check.py`

RED: `tests/test_ci_security.py::test_release_build_has_no_write_token_and_publish_is_separate` en Windows → `1 failed` (exit 1, AssertionError). El vigilante exige exactamente `contents: read` en `build` y falla por `id-token: write` y `attestations: write`.

RED: `tests/test_release_npm_step.py` (los dos tests de aislamiento de la atestación) → `2 failed in 0.62s` (exit 1). `AssertionError: Attest the npm tarball in a separate job` y `AssertionError: assert {'contents': ...ons': 'write'} == {'contents': 'read'}` · 2026-12-11.

RED: `test_kairos_episodios.py -k fecha_episodica` → `9 failed, 9 passed` (exit 1). Ocho fechas fuera del contrato se aceptaban (`DID NOT RAISE _EpisodioInvalido`) y la variante válida con `z` minúscula se rechazaba.

**Evidencia**

- Parada en el paso 1. Difusión-v4 (T-01, M3, revisión 3) aprobó que `build` ateste el tarball npm. `tests/test_release_npm_step.py::test_attestation_write_permission_is_limited_to_the_build` exige ambos permisos de atestación en ese job. `INSTALL.md` documenta que la recuperación verifica la atestación antes del staging. Quedan pendientes los arreglos, los criterios y el pase a revisión. Sin medición de implementación.
- Decisión del orquestador (2026-12-11): el job `attest` descarga el artefacto de `build` y atesta el mismo `.tgz` con dos acciones fijadas por SHA, sin pasos `run` y con `contents: read`, `id-token: write` y `attestations: write`. Así, el código del repositorio que ejecuta `npm pack` en `build` queda sin token OIDC. En push, `stage-npm` espera a `publish` y `attest`. `publish` sigue dependiendo de `build`.

- release: `test_release_npm_step.py`, `test_ci_security.py` y `test_ci_manual_copy.py` → `49 passed` en Windows y `49 passed` en Linux. Las dos copias son idénticas. La atestación real de GitHub Actions queda reservada al flujo de un tag.
- Consola en Windows → `49 passed` en los casos dirigidos. Linux → `385 passed` en demo, acoplamiento al ledger, nombres de tests, gate de escritura, cifras publicadas y fechas episódicas. Las cuatro copias de la demo son literales. Conservación del recuento: 17.153 antes y 17.153 después de renombrar los 160 tests (17.171 con los 18 casos nuevos de fechas).
- Perfil RFC 3339 del servidor: las 45 sondas de `AwareDatetime` coinciden en Python 3.10, 3.11, 3.12 y 3.13. El caso del journal pasa al lote `serie` con su presupuesto de 2000 ms. La segunda pasada de mil aprobados dio 5/5 en `python:3.11-slim`.
- Alcance (exit 0): base original `1436aaa`, 188 rutas detectadas, 0 fuera de alcance y 0 criterios alterados tras restaurar los cinco de `2ab0ac8`. `Archivos` conserva la atribución de los artefactos de las iniciativas que comparten rama y explicita los cambios de T-23.
- CA-17 → `6 passed`, 0 coincidencias vivas y 8 históricas. CA-18 → interop, 84 ficheros al día; linter, 0 errores y 16 avisos previos; evals, 229 casos y 0 errores.

- Linux `python:3.11-slim`, Node 22: pytest paralelo → `16.995 passed, 80 skipped` (79 subtests correctos) y `serie` → `65 passed`. Benchmark SessionEnd → p95 24,78 ms y p99 28,65 ms. Sintaxis Python, JSON, manual y coherencia de release en verde.
- El primer Node en Linux dio 585 aprobados, 11 fallos y 38 omitidos. El PID 1 del contenedor era `sleep` y acumuló 1.080 zombis. `process-tree-identity-and-deadlines.test.mjs` pasó en aislamiento con un proceso supervisor que recoge a sus descendientes huérfanos (7 aprobados, 1 omitido). Repetición completa con el mismo supervisor, sin cambiar las pruebas → `596 passed, 38 skipped, 0 failed` (exit 0).
- Windows: sintaxis Python y JSON en verde. Lote dirigido de demo, nombres, acoplamiento al ledger y CA-17 → `261 passed`. Pytest con `-n 2 -m 'not serie'` → `17.011 passed, 87 skipped, 8 failed` (79 subtests correctos, 2 h 25 min). Siete fallos de captura en `test_agent_activity_git.py` y un timeout de 15 s en `test_usage_meter_task_states.py::test_estado_tarea_handoffs_and_events[codex-opencode]`. Lote `serie` → `60 passed, 4 failed, 1 error`. Fallaron el plazo de envío documental y tres ráfagas del almacén de actividad. La captura de la prueba de privacidad falló en el setup. El journal pasó. En repetición dirigida, privacidad pasó y el plazo documental osciló entre una ejecución verde y 3,85 s frente al límite de 3 s. Node 22 completo → `622 passed, 2 failed, 10 skipped`. Repetición de los 33 ficheros sin `installer.test.mjs` → `425 passed, 3 skipped`. Instalador, por separado → `198 passed, 7 skipped, 1 failed`; el único rojo reproducido fue la instalación con HOME y dotfile enlazados. La repetición de los casos Python afectados, en serie y tras terminar Node, dio `14 passed`. Los pases completos de Windows siguen en rojo y el gate queda abierto en el paso 4.

- RED dirigido del instalador en Windows → `EEXIST` con `openSync(..., "wx")` en la prueba de HOME y dotfile enlazados. La sonda mínima obtiene `EEXIST` para un temporal inexistente por la ruta con junctions y crea el temporal por la ruta física. La variante de escritura con temporal físicamente vecino pasó 3/3 en una copia aislada, incluido el rechazo de enlaces dentro del proyecto y la revalidación antes de renombrar. La corrección probada queda en la copia aislada como evidencia para la tarea dueña del instalador.
- `usage-meter` Codex → medición persistida, 0,34 h IA por el ratio del proyecto y 54 min de reloj hasta el cierre de la ventana.

**Notas**: tarea de verificación; no cambia código salvo que la puerta falle (entonces el arreglo vuelve a la tarea dueña del fichero).

- (nota de T-21, 2026-12-11) La suite completa en Linux sobre 14776fc dio 25 rojos, y ninguno es «de siempre»: todos vienen de ficheros que esta rama añade o cambia respecto de `master`. Por clases: `test_console_encoding` (5 scripts sin modo en `MODOS`: `scripts/demo/capture.py`, `backends/kairos.py`, `backend-config.py`, `tests/integration/kairos-it.py` y `privacy-oracle-drift.py`; y `test_redact_para.py:1072` sin `encoding=`); `test_test_names_by_behaviour` (160 tests con historia en el nombre, `fix2_fase6`…); `test_no_real_ledger_coupling` (`tests/test_demo_svg.py:21`); `test_ci_security` (permisos de `release.yml`); `test_demo_record` (ruta Windows en Linux). Los tres últimos también fallan en Windows.
- (nota de T-22) `scope-check.py` sale con exit 1 por dos motivos que ya estaban antes: 36 ficheros fuera de alcance (difusion-v4 comparte rama; artefactos de memoria-visible, memoria-adaptadores y consola-ux) y 5 criterios aprobados alterados respecto de `2ab0ac8` (T-11, T-12, T-15 entre ellos). Se resuelven declarando o restaurando, nunca relajando la puerta.

---

## Fase 9 — Integración real

**Estado**: en-revision · **Estimado**: 1,8h IA (1,5h base: implementación 0,9 · revisión 0,3 · corrección 0,3) · **Real**: — · **Coste est.**: 340 € · **Tokens est.**: 1,29M · **Lentes**: A + B

### T-24 — Guion de CA-20, arnés completo y evidencia contra el servidor real

- **Descripción**: `kairos-it.py --fase todo` encadena lectura, publicación idempotente, conciliación, revocación y `remember`; se prepara el guion de «Criterios de aceptación para el equipo consumidor» (repo knowledge-graphs, `docs/integration.md`) y se recoge la evidencia que ejecutan la sesión kairos o el usuario contra su pila, con versiones, IDs de prueba y resultados, sin claves. Lo no verificable en real (hito B aún sin publicar) se marca «solo servidor falso».
- **Changelog**: Integración con Kairos verificada contra un servidor real de pruebas.
- **Estado**: en-revision
- **Tiempo humano**: est. 6,6h · real —
- **Tiempo IA (ejec.)**: est. 1,8h · real —
- **Supervisión**: est. 0,45h (≈25 % IA) · real —
- **Previsión IA**: 1,19M in / 103k out tok · 10 €
- **Dependencias**: T-23; pila Kairos aislada disponible; claves de prueba de scopes mínimos creadas por la sesión kairos o el usuario
- **Tipo**: test
- **Archivos**: `tests/integration/kairos-it.py`, `tests/test_kairos_it_harness.py`, `docs/roadmap/2026-11-26-kairos-memory/testing/kairos-it-real.md`, `docs/roadmap/2026-11-26-kairos-memory/testing/ca-20-guion.md`, `agent-kits/shared/mcp-client.py` y `skills/knowledge-services/backends/kairos.py` (el cliente y el adaptador propagan la opción de endpoint exacto)
- **Cubre (tests)**: —
- **Verificación**:
  - `python -m pytest -q tests/test_kairos_it_harness.py` → verde (`--fase todo` contra el falso: `kairos-it: OK <n> comprobaciones`)
  - lectura: `testing/kairos-it-real.md` contiene la última línea `kairos-it: OK <n> comprobaciones` de la ejecución real, versiones de Kairos y del plugin, y ninguna clave (`grep -E "Bearer [A-Za-z0-9]|_KEY=" testing/*.md` → vacío)

**Criterios de aceptación**
- [x] CA-20: el guion cubre la lista del equipo consumidor y el informe distingue «verificado en real» de «solo servidor falso» (CA-15, CA-19 y CA-23 hasta que exista el hito B).
- [x] Si la base MCP de la pila aislada no es `<base>/mcp/`, queda anotado y el arnés lo admite por configuración, no por código especial.
- [x] (validación kairos 2026-12-09, B3 y A10) El guion de CA-20 lista los requisitos de la pila aislada (capture_mode por admin, permisos, worker, nonce, limpieza por lápidas) y el informe dice cuáles se cumplieron.
- [x] (validación kairos 2026-12-09, A12) El informe cita las líneas vigentes de `web/nginx.conf` (`/mcp` en `:73-79`, `/v1` en `:63-69`); la corrección de las citas de la spec queda como ajuste pendiente para `analyst`.

**Subtareas**
- [x] Ampliar el arnés a `--fase todo`
- [x] Guion CA-20
- [ ] Recoger la evidencia de la ejecución real

**Notas**: no bloquea el cierre técnico si la pila no está disponible: la tarea queda `en-revision` con el motivo y la iniciativa puede publicarse con CA-20 pendiente y declarado (recomendación de la evaluación).


RED: `tests/test_kairos_it_harness.py -k todo_encadena or todo_identifica or base_mcp_configurada` falló con 6 failed, 26 deselected in 3.99s (exit 1, seis AssertionError). Cuatro casos: --fase todo se rechaza, sin total ni diagnóstico de fase. Dos casos: se añade /mcp/ a la ruta exacta configurada por KAIROS_IT_URL. Medición RED con usage-meter (Codex): 0,02 h IA y 2 min de reloj · 2026-12-11.

**Evidencia** (GREEN · 2026-12-11)

- `python -m pytest -q tests/test_kairos_it_harness.py` → `32 passed in 112.46s` (exit 0). `--fase todo` contra el falso en una ruta MCP alternativa → `kairos-it: OK 12 comprobaciones`. Cliente MCP y configuración del adaptador → `60 passed, 1 skipped in 13.17s`. Conservación de párrafos y presupuesto de contexto → `58 passed in 54.95s`.
- [Guion de CA-20](testing/ca-20-guion.md) e [informe](testing/kairos-it-real.md) listos. CA-20 real sigue pendiente: pila aislada sin contenedores ni escucha local, y sin los ficheros privados del ensayo anterior ni las variables de claves. T-16 aporta la lectura real histórica. El `grep` de credenciales sobre `testing/*.md` quedó vacío (exit 1).
- `lint_plugin.py` → `10 agentes · 0 errores · 16 avisos` previos. `scope-check.py --base 1436aaa` → `fuera de alcance (0)` (exit 0).
- `usage-meter close --runtime codex` registró 0,10 h IA y 7 min de reloj para GREEN, con cobertura completa.

RED: `skills/knowledge-services/scripts/test_kairos_config.py::test_lectura_y_escritura_normalizan_un_sufijo_mcp` → `4 failed, 11 passed in 5.20s` (exit 1). Cuatro `AssertionError` al combinar `/mcp` y `/mcp/` con la opción ausente o en `false`. La lectura pidió `/gateway/mcp/mcp/` y la escritura `/gateway/mcp/`. Ya pasaban la validación y el valor por defecto, la ruta exacta en ambos clientes, la composición MCP y el rechazo remoto antes de conectar · 2026-12-11.

**Evidencia fix1** (GREEN · 2026-12-11)

- `test_kairos_config.py`, `test_mcp_client.py`, `test_backends_init.py` y `test_kairos_it_harness.py` → `114 passed, 1 skipped in 256.60s` (exit 0). Salud y lectura del adaptador → `78 passed`. Conservación de párrafos, tamaño de skills y presupuesto de contexto → `93 passed`.
- `lint_plugin.py` → `0 errores · 16 avisos` previos. `evals/check.py` → `229 casos · 0 errores`. `export-interop.py --check` → `84 ficheros al día`. `scope-check.py --base 1436aaa` → `fuera de alcance (0)`.
- Se reemplazaron el primer paso y el remedio de URL de `references/kairos.md` para reflejar los dos modos de configuración. Las guías EN y ES enlazan a esa referencia común.
- `usage-meter` midió 0,08 h IA y 8 min de reloj para RED y GREEN, con cobertura completa. La ejecución real completa de CA-20 sigue pendiente, según [el informe](testing/kairos-it-real.md). La búsqueda de credenciales en `testing/*.md` devolvió cero coincidencias.


RED: `tests/test_kairos_it_harness.py -k recibos_diferidos or recibo_no_aparece or nonce_con_recibo_previo` falló con 3 failed, 1 passed, 32 deselected in 53.64s (exit 1). Tres AssertionError: episodica y todo abortan al primer found: false, y la ausencia persistente omite el plazo del diagnóstico. El nonce con recibo previo ya se rechaza sin escribir. · 2026-12-11.

**Evidencia, espera del recibo episódico (GREEN · 2026-12-11)**

- `python -m pytest -q tests/test_kairos_it_harness.py` → `36 passed in 222.61s`. Captura y lápida con recibos diferidos en `episodica` y `todo`, diagnóstico al agotar el plazo y rechazo del nonce repetido antes de escribir.
- `lint_plugin.py` → `10 agentes · 0 errores · 16 avisos` previos. `scope-check.py --base 1436aaa` → `fuera de alcance (0)`. El grep de T-24 sobre `testing/*.md` devolvió cero coincidencias (exit 1). Conservación de párrafos y presupuesto de contexto → `93 passed in 121.13s`.
- Se actualizó la URL local del [guion](testing/ca-20-guion.md) y de la ayuda para evitar el coste de intentar `::1` en Windows. El [informe](testing/kairos-it-real.md) incorpora lectura y publicación reales (OK 5 cada una, Kairos `06dca6e`) y el fallo por recibo diferido. La fase episódica real queda pendiente de repetir.
- `usage-meter close --runtime codex` registró 0,06 h IA y 8 min de reloj, con cobertura completa.

### T-30 — Un veredicto limpio posterior supera los gaps pendientes de intentos anteriores

- **Descripción**: `ledger-write.py record` deja cada gap con su estado del momento (`pendiente: fix1`) y no admite reescribir un registro con veredicto («abre el intento siguiente»). Pero `ledger-lint.filas_pendientes_de_tarea` une las filas de TODOS los intentos, así que un gap ya corregido y verificado por un intento posterior con veredicto `limpio` sigue contando como pendiente: bloquea `ledger-archive.py --fases-cerradas` (el ledger de esta iniciativa está a 256 KB del tope de 262), el evento `aprobado` de `jira-flow` y los gaps del brief de `task-brief.py`. Regla: una fila pendiente de un intento N de la tarea X deja de contar si hay una sección posterior (intento > N) que menciona X con veredicto del plugin `limpio`; un pendiente sin ese cierre posterior, o con un intento posterior en `gaps`, sigue contando.
- **Changelog**: Un gap corregido y verificado por una revisión posterior limpia ya no bloquea el archivado ni la aprobación de la tarea.
- **Estado**: borrador
- **Tiempo humano**: est. 2,4h · real —
- **Tiempo IA (ejec.)**: est. 0,6h · real —
- **Supervisión**: est. 0,15h (≈25 % IA) · real —
- **Previsión IA**: 400k in / 35k out tok · 4 €
- **Dependencias**: ninguna
- **Tipo**: backend
- **Archivos**: `agent-kits/shared/ledger-lint.py`, `agent-kits/shared/test_ledger_lint.py`, `agent-kits/shared/test_ledger_archive.py`, `agent-kits/shared/README.md`, `docs/roadmap/2026-11-26-kairos-memory/execution-history.md`
- **Cubre (tests)**: `agent-kits/shared/test_ledger_lint.py`, `agent-kits/shared/test_ledger_archive.py`
- **Verificación**:
  - `python -m pytest -q -n 2 agent-kits/shared/test_ledger_lint.py agent-kits/shared/test_ledger_archive.py agent-kits/shared/test_task_brief.py` → verde (y los tests de `jira-flow` que usen `filas_pendientes_de_tarea`)
  - `python agent-kits/shared/ledger-archive.py --fases-cerradas --apply docs/roadmap/2026-11-26-kairos-memory` → archiva las Fases 6 y 8 y `ledger-lint.py` da 0 incoherencias

**Criterios de aceptación**
- [ ] Con ledgers sintéticos: pendiente en el intento 1 y veredicto `limpio` en el 2 sobre la misma tarea → no pendiente; pendiente en el 1 y `gaps` en el 2 → sigue pendiente; limpio en un intento posterior de OTRA tarea → no supera; las tablas manuales sin registro siguen como hoy.
- [ ] `ledger-archive.py`, `jira-flow` (evento `aprobado`) y `task-brief.py` usan la misma regla, porque leen la misma función; ningún consumidor reimplementa la regla.
- [ ] Ningún ledger real cambia de veredicto salvo los que tenían pendientes superados (prueba en seco sobre todos los `docs/roadmap/*/tasks.md`, con el antes y el después).

**Subtareas**
- [ ] RED con ledgers sintéticos
- [ ] GREEN en `ledger-lint.py`
- [ ] Archivar las Fases 6 y 8 de esta iniciativa

**Notas**: la abrió el orquestador el 2026-12-11 al ver que el archivado de las Fases 6 y 8 no podía avanzar.

### T-29 — Mantenimiento: oráculo de redacción tras la fase 10 de Kairos

- **Descripción**: la sesión kairos corregirá en servidor y cliente, con casos nuevos en `redaction-cases.json`, dos huecos de su oráculo que vio la revisión de T-27: `-D<nombre>=valor` sin punto en cualquier posición y el argv de `curl` en forma JSON (`["sudo","-E","curl","-u","a:S"]`). Cuando pase el commit de cierre, se vuelve a vendorizar el oráculo desde ese commit y se comprueba que la redacción local sigue siendo superconjunto.
- **Changelog**: La redacción local sigue al día con el comprobador de privacidad de Kairos tras su fase 10.
- **Estado**: borrador
- **Tiempo humano**: est. 1,2h · real —
- **Tiempo IA (ejec.)**: est. 0,4h · real —
- **Supervisión**: est. 0,1h (≈25 % IA) · real —
- **Previsión IA**: 300k in / 25k out tok · 3 €
- **Dependencias**: T-27 (completada); commit de cierre de la corrección de redacción de Kairos (lo pasa la sesión kairos)
- **Tipo**: backend
- **Archivos**: `agent-kits/shared/fixtures/privacy-oracle-copy.py`, `agent-kits/shared/fixtures/privacy-client-copy.mjs`, `agent-kits/shared/fixtures/redaction-cases-copy.json`, `agent-kits/shared/fixtures/redaction-server-copy.json`, `agent-kits/shared/redact.py`, `agent-kits/shared/test_redact_para.py`
- **Cubre (tests)**: `agent-kits/shared/test_redact_para.py`
- **Verificación**:
  - `python -m pytest -q -n 2 agent-kits/shared/test_redact_para.py tests/test_copias_declaradas.py tests/test_redact_corpus_de_no_regresion_y_coste_lineal.py` → verde
  - `KAIROS_REPO_DIR=<extracción del commit nuevo> python tests/integration/privacy-oracle-drift.py` → `OK`

**Criterios de aceptación**
- [ ] El oráculo vendorizado es el del commit de cierre que pase la sesión kairos, con commit y sha256 en la ficha.
- [ ] Los casos nuevos del contrato (`-D<nombre>=valor` sin punto y argv de `curl` en JSON) pasan en local como superconjunto, con fuzz sin detecciones del oráculo.
- [ ] (deuda de la revisión de T-27, intento 3) Un elemento de secuencia YAML cuyo valor es solo un espacio Unicode o de control (``, ``, ``, ``, U+2028) se redacta como en 53d7bf6 (`redact.py:1533`; sonda `scratchpad/km/rev/t27-3/p4_fs`).

**Subtareas**
- [ ] RED con los casos nuevos y la deuda
- [ ] Vendorizar el oráculo nuevo
- [ ] GREEN y fuzz

**Notas**: la abrió el orquestador el 2026-12-11 al cerrar T-27. No bloquea la publicación de la iniciativa si el commit de Kairos tarda: queda declarada como mantenimiento pendiente.

## Historial archivado

- 2026-12-09 · «Revisión de dos lentes — intento 1: Fase 1 (T-01, T-02) — redacción para Kairos (T-01, T-02)» → [execution-history.md](execution-history.md) · SHA-256 `f140f856699f698dd55fb397457d590ae218ba4796f5956220d6b3a852eebfbd`
- 2026-12-09 · «Revisión de dos lentes — intento 2: Fase 1 (T-01, T-02) — redacción para Kairos, fix1 (T-01, T-02)» → [execution-history.md](execution-history.md) · SHA-256 `016d604ffa245f66b0a612d1c933529c4d93aae5d5719726f91bfbef16a9d5c2`
- 2026-12-09 · «Revisión de dos lentes — intento 3: Fase 1 (T-01, T-02) — redacción para Kairos, fix2 (T-01, T-02)» → [execution-history.md](execution-history.md) · SHA-256 `3b3cdc50b84ec30323692fec018c1ad3e3b8a1b0e66eaf2ba2ad82adadbb4590` · veredicto final: T-01 aprobado (intento 3), T-02 aprobado (intento 3)
- 2026-12-10 · «Revisión de dos lentes — intento 1: Fase 2 (T-03, T-04, T-05) — cliente MCP genérico y servidor falso (T-03, T-04, T-05)» → [execution-history.md](execution-history.md) · SHA-256 `9acf1645a98a22ccfaab80884877df07547b1c211ff6cdb21fbdf605a0d83e8e`
- 2026-12-10 · «Revisión de dos lentes — intento 2: Fase 2 (T-03, T-04, T-05) — cliente MCP genérico y servidor falso, fix1 (T-03, T-04, T-05)» → [execution-history.md](execution-history.md) · SHA-256 `5e31c208c3049b2f6a4c140e950a0e8131e4564bf5e80ed94602b71d29a62d17` · veredicto final: T-03 aprobado (intento 2), T-04 aprobado (intento 2), T-05 aprobado (intento 2)
- 2026-12-10 · «Revisión de dos lentes — intento 1: Fase 3 (T-26, T-06, T-07, T-08, T-09) — adaptador kairos: salud y lectura (T-26, T-06, T-07, T-08, T-09)» → [execution-history.md](execution-history.md) · SHA-256 `de9171c44a67c3b88f7865c65263e393883710b39230cfb528ee356c989acf2c`
- 2026-12-10 · «Revisión de dos lentes — intento 2: Fase 3 (T-26, T-06, T-07, T-08, T-09) — adaptador kairos: salud y lectura, fix1 (T-26, T-06, T-07, T-08, T-09)» → [execution-history.md](execution-history.md) · SHA-256 `43b0346f9170bfeb4c8c56dc4bd5390f8e25816129e4f1a014b283441e56c96c` · veredicto final: T-06 aprobado (intento 2), T-07 aprobado (intento 2), T-08 aprobado (intento 2), T-09 aprobado (intento 2), T-26 aprobado (intento 2)
- 2026-12-10 · «Revisión de dos lentes — intento 1: Fase 4 (T-10, T-11) — /setup y /doctor (T-10, T-11)» → [execution-history.md](execution-history.md) · SHA-256 `d0bea173caf92c4ec5b66a45c7de8941013ccb0296133905a7692615bec27a9a`
- 2026-12-10 · «Revisión de dos lentes — intento 2: Fase 4 (T-10, T-11) — /setup y /doctor, fix1 (T-10, T-11)» → [execution-history.md](execution-history.md) · SHA-256 `1e10b532e891f3b998f4fea44370a08560371d949cab9ab555bb020e26fde446`
- 2026-12-10 · «Revisión de dos lentes — intento 3: Fase 4 (T-10, T-11) — /setup y /doctor, fix2 (T-10, T-11)» → [execution-history.md](execution-history.md) · SHA-256 `887a61fc9ee81c75519d6720ff65c5d127163b5e0dcf3794c1da20e48c1388de` · veredicto final: T-10 aprobado (intento 3), T-11 aprobado (intento 3)
- 2026-12-10 · «Revisión de dos lentes — intento 1: Fase 5 (T-12, T-13) — motor de entrega reutilizable (T-12, T-13)» → [execution-history.md](execution-history.md) · SHA-256 `820be45922eafa537761d463c02ffb81b10ff47f0654804b66867af2cf69847e`
- 2026-12-10 · «Revisión de dos lentes — intento 2: Fase 5 (T-12, T-13) — motor de entrega reutilizable, fix1 (T-12, T-13)» → [execution-history.md](execution-history.md) · SHA-256 `126fb7b507fcacf0c7881df82b8bbaba735480ba982e27518676c2757a64f70a`
- 2026-12-10 · «Revisión de dos lentes — intento 3: Fase 5 (T-12, T-13) — motor de entrega reutilizable, fix2 (T-12, T-13)» → [execution-history.md](execution-history.md) · SHA-256 `e8eaa9c6fef90b580f63254f23dc9fbe324450012b08bcf78f247f7b17583c8e` · veredicto final: T-12 aprobado (intento 3), T-13 aprobado (intento 3)
- 2026-12-11 · «Revisión de dos lentes — intento 1: Fase 6 (T-14, T-15, T-16) — publicación documental, sin la tarea de mantenimiento del oráculo (T-14, T-15, T-16)» → [execution-history.md](execution-history.md) · SHA-256 `b87e41e51f9ce93fa9576e0a0f0452c5b8d650514366771c322d1844c09441b3`
- 2026-12-11 · «Revisión de dos lentes — intento 2: Fase 6 (T-14, T-15, T-16) — publicación documental, fix1 (T-14, T-15, T-16)» → [execution-history.md](execution-history.md) · SHA-256 `e1f018446575e3da8af0dcf15803bf95fecfe2e084e52318a9a324cc1d6e3ed5`
- 2026-12-11 · «Revisión de dos lentes — intento 3: Fase 6 (T-14, T-15, T-16) — publicación documental, fix2 (T-14, T-15, T-16)» → [execution-history.md](execution-history.md) · SHA-256 `c0dd371fa8c25d604ba7483a4cfcd29648d67a6bae3cb947c6846edea53d7095`
- 2026-12-11 · «Revisión de dos lentes — intento 5: Fase 6 (T-14, T-15, T-16) — publicación documental, fix4 (T-14, T-15, T-16)» → [execution-history.md](execution-history.md) · SHA-256 `a743b510b9dd37f1803e41f4b1272c49746cd6fd0d7c0fd25d6543e7de24cb10`
- 2026-12-11 · «Revisión de dos lentes — intento 1: Fase 7 (T-17, T-18, T-19, T-20) — envío episódico, con la corrección posterior del plazo documental (T-17, T-18, T-19, T-20)» → [execution-history.md](execution-history.md) · SHA-256 `bf4f03025d51e1a897b14ddac125352089daccfcdca57f9a2ba13b023a6dd3ff`
- 2026-12-11 · «Revisión de dos lentes — intento 2: Fase 7 (T-17, T-18, T-19, T-20) — envío episódico, fix1 (T-17, T-18, T-19, T-20)» → [execution-history.md](execution-history.md) · SHA-256 `a3b12c96e111f5797514fc68d3cde8022ceb05cf8d3d55849ea7cb892d0a9d1c` · veredicto final: T-17 aprobado (intento 2), T-18 aprobado (intento 2), T-19 aprobado (intento 2), T-20 aprobado (intento 2)





## Revisión de dos lentes — intento 4: Fase 6 (T-14, T-15, T-16) — publicación documental, fix3 en ciclo nuevo — ciclo 2, abierto con OK del usuario: «Ciclo nuevo: fix3 — respuesta del usuario tras el intento 3, 2026-12-10» (T-14, T-15, T-16)

**Veredicto del plugin**: gaps (T-14)

Lentes: A+B+C+D (Opus, contexto fresco) sobre el fix3 (`c55cfe9..22f25ab`: RED 96fcdd7, GREEN 22f25ab). Corregidos y verificados: **G5** (ancla del oráculo; yaml4/yaml5 contra privacy.py@4417ef8 con 0 fugas en 33 de 33 y fuzz de 30.000 muestras sin salidas que el oráculo marque; coste lineal), **G6** (0 relecturas en caliente y 1 tras editar; invalidación en POSIX y NTFS; caché ignorada por git, 0600 y con cerrojo), **m1** (firma con FileId+ChangeTime o SHA-256) y **m2** (la adopción fallida se informa y `apply` sigue). `local-read.py`: lo nuevo es privado y opt-in. Fuera de lente y enrutado a T-27 (ya en su descripción): la continuación de escalar plano de 4417ef8 (`password: abc` + línea sangrada) aún deja K en local.

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-14","T-15","T-16"],"hallazgos":[{"correccion":"fix4 de T-14: el fin de linea del bloque es el del oraculo; fuzz con CR, LF y CRLF mezclados","estado":"pendiente","evidencia":"agent-kits/shared/redact.py:516,726-748","gap":"un CR suelto dentro del cuerpo de un bloque YAML lo corta en local y el oraculo no (fin de linea CR?LF): K queda a la vista y el servidor lo aceptaria (CWE-212; previo al fix3; sonda rev/f11/cr.py)","grado":"Important","id":"H1","origen":["C"],"reclasificado_desde":null,"tareas":["T-14"]},{"correccion":"fix4 de T-16: tope por seccion o expulsion parcial, con aviso","estado":"pendiente","evidencia":"skills/knowledge-services/backends/kairos.py:762-764","gap":"si la cache pasa de 12 MiB se descarta entera la seccion aprobados sin aviso y --check vuelve a releer los 1000","grado":"Minor","id":"H2","origen":["B"],"reclasificado_desde":null,"tareas":["T-16"]},{"correccion":"fix4 de T-16: caida a SHA-256 de los bytes sin sello","estado":"pendiente","evidencia":"skills/knowledge-services/backends/kairos.py:1736-1739","gap":"en Windows sin sello de cambio (FAT, exFAT, SMB) la firma del aprobado es solo tamano y mtime, sin caida a SHA-256 como el recibo","grado":"Minor","id":"H3","origen":["B"],"reclasificado_desde":null,"tareas":["T-16"]}],"id":"R4:T-14,T-15,T-16","intento":4,"lentes":{"A":"sin-hallazgos","B":"hallazgos","C":"hallazgos","D":"sin-hallazgos"},"registro":"revision","resultado":{"T-14":"con-hallazgos","T-15":"limpia","T-16":"limpia"},"seleccion":{"C":{"marcada":true,"motivo":"forzada por el orquestador: redaccion YAML como superconjunto del oraculo (G5)"},"D":{"marcada":true,"motivo":"forzada por el orquestador: indice de aprobados persistente (G6)"},"rango":"c55cfe9..22f25ab"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Important | un CR suelto dentro del cuerpo de un bloque YAML lo corta en local y el oraculo no (fin de linea CR?LF): K queda a la vista y el servidor lo aceptaria (CWE-212; previo al fix3; sonda rev/f11/cr.py) (C) | T-14 | corregido en fix4 dentro de LF/CRLF (verificado en el intento 5; la regresión solo-CR sigue en el intento 5): el fin de linea del bloque es el del oraculo; fuzz con CR, LF y CRLF mezclados | agent-kits/shared/redact.py:516,726-748 |
| 2 | Minor | si la cache pasa de 12 MiB se descarta entera la seccion aprobados sin aviso y --check vuelve a releer los 1000 (B) | T-16 | pendiente: fix4 de T-16: tope por seccion o expulsion parcial, con aviso | skills/knowledge-services/backends/kairos.py:762-764 |
| 3 | Minor | en Windows sin sello de cambio (FAT, exFAT, SMB) la firma del aprobado es solo tamano y mtime, sin caida a SHA-256 como el recibo (B) | T-16 | pendiente: fix4 de T-16: caida a SHA-256 de los bytes sin sello | skills/knowledge-services/backends/kairos.py:1736-1739 |

Selección (`review-lens-select`, `c55cfe9..22f25ab`): C marcada · D marcada.
Lentes: A sin hallazgos · B con hallazgos · C con hallazgos · D sin hallazgos. Resultado: 0 Critical, 1 Important, 2 Minor. Por tarea: T-14 con hallazgos, T-15 limpia, T-16 limpia.
<!-- fin del registro de revisión -->

## Revisión de dos lentes — intento 6: Fase 6 (T-14, T-15, T-16) — publicación documental, fix5 y estabilidad de tests (T-14, T-15, T-16)

**Veredicto del plugin**: limpio

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-14","T-15","T-16"],"hallazgos":[{"correccion":"deuda aceptada por el criterio de cierre (0 Critical/Important); destino T-27, que vuelve a tocar redact.py","estado":"deuda","evidencia":"agent-kits/shared/redact.py:503-505,721","gap":"coste lineal pero unas 35 veces el de a6183bb con nombres encadenados por CR: 1 MiB de k+CR tarda 33 s y desde 128 KiB supera los 5 s de --check en frio (sonda rev/f13/cost3.py)","grado":"Minor","id":"H1","origen":["D"],"reclasificado_desde":null,"tareas":["T-14"]}],"id":"R6:T-14,T-15,T-16","intento":6,"lentes":{"A":"sin-hallazgos","B":"sin-hallazgos","C":"sin-hallazgos","D":"hallazgos"},"registro":"revision","resultado":{"T-14":"limpia","T-15":"limpia","T-16":"limpia"},"seleccion":{"C":{"marcada":true,"motivo":"forzada por el orquestador: redaccion YAML con fines de linea mezclados (J1)"},"D":{"marcada":true,"motivo":"forzada por el orquestador: poda y recencia de la cache (J2)"},"rango":"a6183bb..ac8f807"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Minor | coste lineal pero unas 35 veces el de a6183bb con nombres encadenados por CR: 1 MiB de k+CR tarda 33 s y desde 128 KiB supera los 5 s de --check en frio (sonda rev/f13/cost3.py) (D) | T-14 | deuda aceptada: deuda aceptada por el criterio de cierre (0 Critical/Important); destino T-27, que vuelve a tocar redact.py | agent-kits/shared/redact.py:503-505,721 |

Selección (`review-lens-select`, `a6183bb..ac8f807`): C marcada · D marcada.
Lentes: A sin hallazgos · B sin hallazgos · C sin hallazgos · D con hallazgos. Resultado: 0 Critical, 0 Important, 1 Minor. Por tarea: T-14 limpia, T-15 limpia, T-16 limpia.
<!-- fin del registro de revisión -->


## Revisión de dos lentes — intento 1: Fase 8 (T-25, T-21, T-22, T-28, T-23) - 2 Important de T-28 en el archivado de evidencia y 7 Minor (T-25, T-21, T-22, T-28, T-23)

**Veredicto del plugin**: gaps (T-28)

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-25","T-21","T-22","T-28","T-23"],"hallazgos":[{"correccion":"fix1","estado":"pendiente","evidencia":"agent-kits/shared/ledger-archive.py:380, 395-399 (sonda rev/f8b probe2 valla_sin_cerrar)","gap":"una valla sin cerrar dentro de una Evidencia hace que el bloque llegue al final del fichero y archive tareas de fases abiertas; verificar no lo detecta","grado":"Important","id":"H1","origen":["B"],"reclasificado_desde":null,"tareas":["T-28"]},{"correccion":"fix1","estado":"pendiente","evidencia":"agent-kits/shared/ledger-archive.py:100-103, 395-399 (sonda rev/f8b probe2)","gap":"lo que sigue a una Evidencia y no esta en la lista de corte (Subtareas con calificador, campos Commits o Deuda, prosa de decision) se archiva sin aviso","grado":"Important","id":"H2","origen":["B"],"reclasificado_desde":null,"tareas":["T-28"]},{"correccion":"fix1","estado":"pendiente","evidencia":"agent-kits/shared/ledger-archive.py:384-389","gap":"la tarea solo se reinicia con H2 o H3 de fase; una Evidencia bajo otro H3 o H4 se atribuye a la tarea anterior","grado":"Minor","id":"H3","origen":["B"],"reclasificado_desde":null,"tareas":["T-28"]},{"correccion":"fix1","estado":"pendiente","evidencia":"skills/knowledge-services/scripts/fixtures/adaptador_prueba.py:3","gap":"el docstring de adaptador_prueba.py sigue diciendo que el plugin no incluye adaptadores y add-backend.md manda leerlo","grado":"Minor","id":"H4","origen":["A"],"reclasificado_desde":null,"tareas":["T-22"]},{"correccion":"fix1","estado":"pendiente","evidencia":"backends/README.md:100,133-134 frente a memoria_local.py:233,243","gap":"el contrato de capturar en backends/README.md no coincide con el ejemplo memoria_local (fallos ausente, encolados con episodios) ni con lo que tolera el nucleo","grado":"Minor","id":"H5","origen":["A"],"reclasificado_desde":null,"tareas":["T-22","T-25"]},{"correccion":"fix1","estado":"pendiente","evidencia":"episodic-sync.py:141-146,207,210","gap":"faltan en la doc config.journal, config.hitos, las claves de politica_captura y drenar_episodios; sin permitida el nucleo sale con KeyError y exit 1","grado":"Minor","id":"H6","origen":["A"],"reclasificado_desde":null,"tareas":["T-22"]},{"correccion":"fix1","estado":"pendiente","evidencia":"docs/roadmap/2026-11-26-kairos-memory/tasks.md T-21 y T-22","gap":"falta la linea TDD n/a con motivo en dos tareas de documentacion con tdd activo","grado":"Minor","id":"H7","origen":["A"],"reclasificado_desde":null,"tareas":["T-21","T-22"]},{"correccion":"fix1","estado":"pendiente","evidencia":"docs/roadmap/2026-11-26-kairos-memory/tasks.md T-25","gap":"el criterio R-ADAPT sigue sin marcar y sin la salida del git show --stat pegada","grado":"Minor","id":"H8","origen":["A"],"reclasificado_desde":null,"tareas":["T-25"]},{"correccion":"deuda aceptada por el criterio de cierre; ya documentado en add-backend.md:140; destino memoria-adaptadores","estado":"deuda","evidencia":"agent-kits/shared/doctor.py:1676-1679,2049","gap":"/doctor no ve un adaptador cargado desde --backends-dir; el criterio se prueba parcheando el cargador privado","grado":"Minor","id":"H9","origen":["A"],"reclasificado_desde":null,"tareas":["T-25"]}],"id":"R1:T-25,T-21,T-22,T-28,T-23","intento":1,"lentes":{"A":"hallazgos","B":"hallazgos","C":"sin-hallazgos","D":"no-aplica"},"registro":"revision","resultado":{"T-21":"limpia","T-22":"limpia","T-23":"limpia","T-25":"limpia","T-28":"con-hallazgos"},"seleccion":{"C":{"marcada":true,"motivo":"review-lens-select: permisos de CI en .github/workflows/release.yml"},"D":{"marcada":false,"motivo":"review-lens-select sin motivos de rendimiento"},"rango":"3e21e0d..9842818"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Important | una valla sin cerrar dentro de una Evidencia hace que el bloque llegue al final del fichero y archive tareas de fases abiertas; verificar no lo detecta (B) | T-28 | pendiente: fix1 | agent-kits/shared/ledger-archive.py:380, 395-399 (sonda rev/f8b probe2 valla_sin_cerrar) |
| 2 | Important | lo que sigue a una Evidencia y no esta en la lista de corte (Subtareas con calificador, campos Commits o Deuda, prosa de decision) se archiva sin aviso (B) | T-28 | pendiente: fix1 | agent-kits/shared/ledger-archive.py:100-103, 395-399 (sonda rev/f8b probe2) |
| 3 | Minor | la tarea solo se reinicia con H2 o H3 de fase; una Evidencia bajo otro H3 o H4 se atribuye a la tarea anterior (B) | T-28 | pendiente: fix1 | agent-kits/shared/ledger-archive.py:384-389 |
| 4 | Minor | el docstring de adaptador_prueba.py sigue diciendo que el plugin no incluye adaptadores y add-backend.md manda leerlo (A) | T-22 | pendiente: fix1 | skills/knowledge-services/scripts/fixtures/adaptador_prueba.py:3 |
| 5 | Minor | el contrato de capturar en backends/README.md no coincide con el ejemplo memoria_local (fallos ausente, encolados con episodios) ni con lo que tolera el nucleo (A) | T-22, T-25 | pendiente: fix1 | backends/README.md:100,133-134 frente a memoria_local.py:233,243 |
| 6 | Minor | faltan en la doc config.journal, config.hitos, las claves de politica_captura y drenar_episodios; sin permitida el nucleo sale con KeyError y exit 1 (A) | T-22 | pendiente: fix1 | episodic-sync.py:141-146,207,210 |
| 7 | Minor | falta la linea TDD n/a con motivo en dos tareas de documentacion con tdd activo (A) | T-21, T-22 | pendiente: fix1 | docs/roadmap/2026-11-26-kairos-memory/tasks.md T-21 y T-22 |
| 8 | Minor | el criterio R-ADAPT sigue sin marcar y sin la salida del git show --stat pegada (A) | T-25 | pendiente: fix1 | docs/roadmap/2026-11-26-kairos-memory/tasks.md T-25 |
| 9 | Minor | /doctor no ve un adaptador cargado desde --backends-dir; el criterio se prueba parcheando el cargador privado (A) | T-25 | deuda aceptada: deuda aceptada por el criterio de cierre; ya documentado en add-backend.md:140; destino memoria-adaptadores | agent-kits/shared/doctor.py:1676-1679,2049 |

Selección (`review-lens-select`, `3e21e0d..9842818`): C marcada · D no marcada.
Lentes: A con hallazgos · B con hallazgos · C sin hallazgos · D no aplica. Resultado: 0 Critical, 2 Important, 7 Minor. Por tarea: T-25 limpia, T-21 limpia, T-22 limpia, T-28 con hallazgos, T-23 limpia.
<!-- fin del registro de revisión -->

## Revisión de dos lentes — intento 2: Fase 8 (T-25, T-21, T-22, T-28, T-23) - fix1 verificado; 1 Important nuevo de T-28 en la frontera de la evidencia (T-25, T-21, T-22, T-28, T-23)

**Veredicto del plugin**: gaps (T-28)

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-25","T-21","T-22","T-28","T-23"],"hallazgos":[{"correccion":"fix2","estado":"pendiente","evidencia":"agent-kits/shared/ledger-archive.py:407, 451 (sonda rev/f8-2/probe_cabecera.py)","gap":"con texto tras la cabecera de la Evidencia (fecha o parentesis) solo se archiva la cabecera; el cuerpo queda bajo el puntero y verificar lo acepta","grado":"Important","id":"H1","origen":["B"],"reclasificado_desde":null,"tareas":["T-28"]},{"correccion":"fix2","estado":"pendiente","evidencia":"agent-kits/shared/ledger-archive.py:703-710","gap":"la comprobacion de contenido ajeno de verificar recalcula con la misma funcion y no detecta errores de frontera","grado":"Minor","id":"H2","origen":["B"],"reclasificado_desde":null,"tareas":["T-28"]},{"correccion":"deuda aceptada sin accion: commit historico; el nucleo de la lista de T-25 no se toco y sus commits siguen limpios","estado":"deuda","evidencia":"git show --stat f974183","gap":"el commit f974183 cita T-25 y toca a la vez el fixture memoria_local.py y episodic-sync.py","grado":"Minor","id":"H3","origen":["A"],"reclasificado_desde":null,"tareas":["T-25"]}],"id":"R2:T-25,T-21,T-22,T-28,T-23","intento":2,"lentes":{"A":"hallazgos","B":"hallazgos","C":"no-aplica","D":"no-aplica"},"registro":"revision","resultado":{"T-21":"limpia","T-22":"limpia","T-23":"limpia","T-25":"limpia","T-28":"con-hallazgos"},"seleccion":{"C":{"marcada":false,"motivo":"el fix1 no toca CI, secretos ni redaccion"},"D":{"marcada":false,"motivo":"review-lens-select sin motivos de rendimiento"},"rango":"195d048..f974183"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Important | con texto tras la cabecera de la Evidencia (fecha o parentesis) solo se archiva la cabecera; el cuerpo queda bajo el puntero y verificar lo acepta (B) | T-28 | pendiente: fix2 | agent-kits/shared/ledger-archive.py:407, 451 (sonda rev/f8-2/probe_cabecera.py) |
| 2 | Minor | la comprobacion de contenido ajeno de verificar recalcula con la misma funcion y no detecta errores de frontera (B) | T-28 | pendiente: fix2 | agent-kits/shared/ledger-archive.py:703-710 |
| 3 | Minor | el commit f974183 cita T-25 y toca a la vez el fixture memoria_local.py y episodic-sync.py (A) | T-25 | deuda aceptada: deuda aceptada sin accion: commit historico; el nucleo de la lista de T-25 no se toco y sus commits siguen limpios | git show --stat f974183 |

Selección (`review-lens-select`, `195d048..f974183`): C no marcada · D no marcada.
Lentes: A con hallazgos · B con hallazgos · C no aplica · D no aplica. Resultado: 0 Critical, 1 Important, 2 Minor. Por tarea: T-25 limpia, T-21 limpia, T-22 limpia, T-28 con hallazgos, T-23 limpia.
<!-- fin del registro de revisión -->

## Revisión de dos lentes — intento 3: Fase 8 (T-25, T-21, T-22, T-28, T-23) - fix2 verificado; 2 Important nuevos de T-28 en la frontera; bucle agotado (T-25, T-21, T-22, T-28, T-23)

**Veredicto del plugin**: gaps (T-28)

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-25","T-21","T-22","T-28","T-23"],"hallazgos":[{"correccion":"decision del usuario al agotar el bucle","estado":"pendiente","evidencia":"agent-kits/shared/ledger-archive.py:410-411, 426, 483-484 (sonda rev/f8-3/probe3.py)","gap":"cabecera de evidencia con texto y la lista justo debajo sin linea en blanco: solo se archiva la cabecera y la lista queda huerfana; verificar lo acepta","grado":"Important","id":"H1","origen":["B"],"reclasificado_desde":null,"tareas":["T-28"]},{"correccion":"decision del usuario al agotar el bucle","estado":"pendiente","evidencia":"agent-kits/shared/ledger-archive.py:109, 410-411 (sonda rev/f8-3/probe3.py)","gap":"evidencia de una linea con texto, linea en blanco y prosa o lista ajena: el bloque se lleva lo ajeno al historico (sin perdida de bytes); reabre el hallazgo 2 del intento 1","grado":"Important","id":"H2","origen":["B"],"reclasificado_desde":null,"tareas":["T-28"]}],"id":"R3:T-25,T-21,T-22,T-28,T-23","intento":3,"lentes":{"A":"sin-hallazgos","B":"hallazgos","C":"no-aplica","D":"no-aplica"},"registro":"revision","resultado":{"T-21":"limpia","T-22":"limpia","T-23":"limpia","T-25":"limpia","T-28":"con-hallazgos"},"seleccion":{"C":{"marcada":false,"motivo":"el fix2 no toca CI, secretos ni redaccion"},"D":{"marcada":false,"motivo":"sin coste cuadratico medido: 0,21 s en 217 KB y 1,94 s en 493 KB"},"rango":"fce2a11..05c1ba2"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Important | cabecera de evidencia con texto y la lista justo debajo sin linea en blanco: solo se archiva la cabecera y la lista queda huerfana; verificar lo acepta (B) | T-28 | pendiente: decision del usuario al agotar el bucle | agent-kits/shared/ledger-archive.py:410-411, 426, 483-484 (sonda rev/f8-3/probe3.py) |
| 2 | Important | evidencia de una linea con texto, linea en blanco y prosa o lista ajena: el bloque se lleva lo ajeno al historico (sin perdida de bytes); reabre el hallazgo 2 del intento 1 (B) | T-28 | pendiente: decision del usuario al agotar el bucle | agent-kits/shared/ledger-archive.py:109, 410-411 (sonda rev/f8-3/probe3.py) |

Selección (`review-lens-select`, `fce2a11..05c1ba2`): C no marcada · D no marcada.
Lentes: A sin hallazgos · B con hallazgos · C no aplica · D no aplica. Resultado: 0 Critical, 2 Important, 0 Minor. Por tarea: T-25 limpia, T-21 limpia, T-22 limpia, T-28 con hallazgos, T-23 limpia.
<!-- fin del registro de revisión -->

## Revisión de dos lentes — intento 4: Fase 8 (T-25, T-21, T-22, T-28, T-23) - fix3 verificado; 0 Critical ni Important; 2 Minor de T-28 a deuda — ciclo 2, abierto con OK del usuario: «ciclo nuevo aprobado por el usuario el 2026-12-11 tras agotar el intento 3» (T-25, T-21, T-22, T-28, T-23)

**Veredicto del plugin**: limpio

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-25","T-21","T-22","T-28","T-23"],"hallazgos":[{"correccion":"deuda aceptada por el criterio de cierre; destino BACKLOG de mantenimiento de ledger-archive","estado":"deuda","evidencia":"agent-kits/shared/ledger-archive.py:740-741 (sonda rev/f8-4/probe_valla.py)","gap":"con una valla sin cerrar la fase se juzga sobre el tramo anterior y puede archivar evidencia de una fase con tareas abiertas posteriores (bytes y SHA conservados, con aviso)","grado":"Minor","id":"H1","origen":["B"],"reclasificado_desde":null,"tareas":["T-28"]},{"correccion":"deuda aceptada por el criterio de cierre; destino BACKLOG de mantenimiento de ledger-archive","estado":"deuda","evidencia":"agent-kits/shared/ledger-archive.py:105 (sonda rev/f8-4/probe4.py)","gap":"parrafos en negrita sin guion que no son evidencia tras una Evidencia sin delimitador se van al historico; 0 casos en los 73 ledgers","grado":"Minor","id":"H2","origen":["B"],"reclasificado_desde":null,"tareas":["T-28"]}],"id":"R4:T-25,T-21,T-22,T-28,T-23","intento":4,"lentes":{"A":"sin-hallazgos","B":"hallazgos","C":"no-aplica","D":"no-aplica"},"registro":"revision","resultado":{"T-21":"limpia","T-22":"limpia","T-23":"limpia","T-25":"limpia","T-28":"limpia"},"seleccion":{"C":{"marcada":false,"motivo":"el fix3 no toca CI, secretos ni redaccion"},"D":{"marcada":false,"motivo":"medido sin regresion: 3,28 s frente a 3,48 s en 493 KB"},"rango":"7f371a1..b11f331"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Minor | con una valla sin cerrar la fase se juzga sobre el tramo anterior y puede archivar evidencia de una fase con tareas abiertas posteriores (bytes y SHA conservados, con aviso) (B) | T-28 | deuda aceptada: deuda aceptada por el criterio de cierre; destino BACKLOG de mantenimiento de ledger-archive | agent-kits/shared/ledger-archive.py:740-741 (sonda rev/f8-4/probe_valla.py) |
| 2 | Minor | parrafos en negrita sin guion que no son evidencia tras una Evidencia sin delimitador se van al historico; 0 casos en los 73 ledgers (B) | T-28 | deuda aceptada: deuda aceptada por el criterio de cierre; destino BACKLOG de mantenimiento de ledger-archive | agent-kits/shared/ledger-archive.py:105 (sonda rev/f8-4/probe4.py) |

Selección (`review-lens-select`, `7f371a1..b11f331`): C no marcada · D no marcada.
Lentes: A sin hallazgos · B con hallazgos · C no aplica · D no aplica. Resultado: 0 Critical, 0 Important, 2 Minor. Por tarea: T-25 limpia, T-21 limpia, T-22 limpia, T-28 limpia, T-23 limpia.
<!-- fin del registro de revisión -->

## Revisión de dos lentes — intento 1: Fase 9 (T-24) - 1 Important de tests de la opcion de endpoint exacto y 2 Minor (T-24)

**Veredicto del plugin**: gaps (T-24)

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-24"],"hallazgos":[{"correccion":"fix1","estado":"pendiente","evidencia":"skills/knowledge-services/backends/kairos.py:298, 1784-1788; agent-kits/shared/mcp-client.py:388","gap":"la opcion base_url_is_endpoint no tiene test propio: ni la validacion ni la rama de escritura con endpoint exacto; quitar cualquiera de las dos deja la suite en verde","grado":"Important","id":"H1","origen":["A"],"reclasificado_desde":null,"tareas":["T-24"]},{"correccion":"fix1","estado":"pendiente","evidencia":"skills/knowledge-services/references/kairos.md:10,48; kairos.py:246","gap":"la guia de configuracion no documenta base_url_is_endpoint y la ayuda de base_url la contradice","grado":"Minor","id":"H2","origen":["A"],"reclasificado_desde":null,"tareas":["T-24"]},{"correccion":"fix1","estado":"pendiente","evidencia":"skills/knowledge-services/backends/kairos.py:361 frente a 1784-1788","gap":"anterior al diff: sin la opcion, base_url terminada en /mcp/ lee en /mcp/mcp/ y escribe en /mcp/ porque solo el cliente de escritura quita el sufijo","grado":"Minor","id":"H3","origen":["B"],"reclasificado_desde":null,"tareas":["T-24"]}],"id":"R1:T-24","intento":1,"lentes":{"A":"hallazgos","B":"hallazgos","C":"sin-hallazgos","D":"no-aplica"},"registro":"revision","resultado":{"T-24":"con-hallazgos"},"seleccion":{"C":{"marcada":true,"motivo":"forzada por el orquestador: guardarrail de host del cliente MCP"},"D":{"marcada":false,"motivo":"review-lens-select sin motivos de rendimiento"},"rango":"a419e2c..ddee015"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Important | la opcion base_url_is_endpoint no tiene test propio: ni la validacion ni la rama de escritura con endpoint exacto; quitar cualquiera de las dos deja la suite en verde (A) | T-24 | pendiente: fix1 | skills/knowledge-services/backends/kairos.py:298, 1784-1788; agent-kits/shared/mcp-client.py:388 |
| 2 | Minor | la guia de configuracion no documenta base_url_is_endpoint y la ayuda de base_url la contradice (A) | T-24 | pendiente: fix1 | skills/knowledge-services/references/kairos.md:10,48; kairos.py:246 |
| 3 | Minor | anterior al diff: sin la opcion, base_url terminada en /mcp/ lee en /mcp/mcp/ y escribe en /mcp/ porque solo el cliente de escritura quita el sufijo (B) | T-24 | pendiente: fix1 | skills/knowledge-services/backends/kairos.py:361 frente a 1784-1788 |

Selección (`review-lens-select`, `a419e2c..ddee015`): C marcada · D no marcada.
Lentes: A con hallazgos · B con hallazgos · C sin hallazgos · D no aplica. Resultado: 0 Critical, 1 Important, 2 Minor. Por tarea: T-24 con hallazgos.
<!-- fin del registro de revisión -->

## Revisión de dos lentes — intento 2: Fase 9 (T-24) - fix1 verificado con 5 mutaciones; sin hallazgos (T-24)

Pendiente de revisión; sin veredicto.

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-24"],"hallazgos":[],"id":"R2:T-24","intento":2,"lentes":{"A":"sin-hallazgos","B":"sin-hallazgos","C":"sin-hallazgos","D":"no-aplica"},"registro":"revision","resultado":{"T-24":"limpia"},"seleccion":{"C":{"marcada":true,"motivo":"forzada por el orquestador: guardarrail de host del cliente MCP"},"D":{"marcada":false,"motivo":"review-lens-select sin motivos de rendimiento"},"rango":"944b28a..8d3d60f"},"version":1}
```

Selección (`review-lens-select`, `944b28a..8d3d60f`): C marcada · D no marcada.
Lentes: A sin hallazgos · B sin hallazgos · C sin hallazgos · D no aplica. Resultado: 0 Critical, 0 Important, 0 Minor. Por tarea: T-24 limpia.
<!-- fin del registro de revisión -->

## Revisión de dos lentes — intento 1: T-27 - 4 Important de redaccion (dos regresiones) y 3 Minor (T-27)

**Veredicto del plugin**: gaps (T-27)

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-27"],"hallazgos":[{"correccion":"fix1","estado":"pendiente","evidencia":"agent-kits/shared/redact.py:1507-1517,1566 (sondas rev/t27/sondas p10 y p11)","gap":"regresion: con un espacio Unicode o tabulador antes de la secuencia YAML (token: NBSP - hunter2) el valor queda en claro tras el marcador y preparar_envio lo envia","grado":"Important","id":"H1","origen":["B"],"reclasificado_desde":null,"tareas":["T-27"]},{"correccion":"fix1","estado":"pendiente","evidencia":"agent-kits/shared/redact.py:1526-1576 (sondas p8 y p9)","gap":"espacios Unicode tras = o : (NBSP, U+2028, U+3000, U+2003, U+202F) dejan una salida que el oraculo marca y el servidor rechazaria con 422","grado":"Important","id":"H2","origen":["B"],"reclasificado_desde":null,"tareas":["T-27"]},{"correccion":"fix1","estado":"pendiente","evidencia":"agent-kits/shared/redact.py:1504-1505 (sonda p14)","gap":"-Dpassword= al inicio de la cadena no se redacta (argv de structured con el secreto en claro)","grado":"Important","id":"H3","origen":["B"],"reclasificado_desde":null,"tareas":["T-27"]},{"correccion":"fix1","estado":"pendiente","evidencia":"agent-kits/shared/redact.py:1960,2006 (sondas rev/t27c p9 y p11)","gap":"regresion: en JSON codificado tres veces el marcador queda con un espacio pegado y el oraculo lo vuelve a ver como secreto (CWE-184)","grado":"Important","id":"H4","origen":["C"],"reclasificado_desde":null,"tareas":["T-27"]},{"correccion":"fix1","estado":"pendiente","evidencia":"agent-kits/shared/redact.py:1828-1849 frente a kairos.py:2491","gap":"la API de texto deja sin redactar hf_ con 34 minusculas iguales: el hash de texto y el de estructura no coinciden y es una trampa para un llamante futuro","grado":"Minor","id":"H5","origen":["A","C"],"reclasificado_desde":null,"tareas":["T-27"]},{"correccion":"fix1","estado":"pendiente","evidencia":"agent-kits/shared/redact.py escapes de nombre y _limite_token","gap":"coste lineal pero con constante unas 50 veces la del oraculo en rachas de escapes de nombre (24 s por MiB)","grado":"Minor","id":"H6","origen":["C"],"reclasificado_desde":null,"tareas":["T-27"]},{"correccion":"fix1","estado":"pendiente","evidencia":"sondas rev/t27 y rev/t27c p5","gap":"secuencias YAML seis veces mas lentas que antes del cambio (- password: a de 1 MiB en 12,6 s) y redactar_para anade un salto final que no estaba","grado":"Minor","id":"H7","origen":["B"],"reclasificado_desde":null,"tareas":["T-27"]}],"id":"R1:T-27","intento":1,"lentes":{"A":"hallazgos","B":"hallazgos","C":"hallazgos","D":"no-aplica"},"registro":"revision","resultado":{"T-27":"con-hallazgos"},"seleccion":{"C":{"marcada":true,"motivo":"redaccion de secretos antes de enviar a un servidor externo"},"D":{"marcada":false,"motivo":"el coste lo cubren las lentes B y C con mediciones"},"rango":"53d7bf6..b0da73b"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Important | regresion: con un espacio Unicode o tabulador antes de la secuencia YAML (token: NBSP - hunter2) el valor queda en claro tras el marcador y preparar_envio lo envia (B) | T-27 | pendiente: fix1 | agent-kits/shared/redact.py:1507-1517,1566 (sondas rev/t27/sondas p10 y p11) |
| 2 | Important | espacios Unicode tras = o : (NBSP, U+2028, U+3000, U+2003, U+202F) dejan una salida que el oraculo marca y el servidor rechazaria con 422 (B) | T-27 | pendiente: fix1 | agent-kits/shared/redact.py:1526-1576 (sondas p8 y p9) |
| 3 | Important | -Dpassword= al inicio de la cadena no se redacta (argv de structured con el secreto en claro) (B) | T-27 | pendiente: fix1 | agent-kits/shared/redact.py:1504-1505 (sonda p14) |
| 4 | Important | regresion: en JSON codificado tres veces el marcador queda con un espacio pegado y el oraculo lo vuelve a ver como secreto (CWE-184) (C) | T-27 | pendiente: fix1 | agent-kits/shared/redact.py:1960,2006 (sondas rev/t27c p9 y p11) |
| 5 | Minor | la API de texto deja sin redactar hf_ con 34 minusculas iguales: el hash de texto y el de estructura no coinciden y es una trampa para un llamante futuro (A, C) | T-27 | pendiente: fix1 | agent-kits/shared/redact.py:1828-1849 frente a kairos.py:2491 |
| 6 | Minor | coste lineal pero con constante unas 50 veces la del oraculo en rachas de escapes de nombre (24 s por MiB) (C) | T-27 | pendiente: fix1 | agent-kits/shared/redact.py escapes de nombre y _limite_token |
| 7 | Minor | secuencias YAML seis veces mas lentas que antes del cambio (- password: a de 1 MiB en 12,6 s) y redactar_para anade un salto final que no estaba (B) | T-27 | pendiente: fix1 | sondas rev/t27 y rev/t27c p5 |

Selección (`review-lens-select`, `53d7bf6..b0da73b`): C marcada · D no marcada.
Lentes: A con hallazgos · B con hallazgos · C con hallazgos · D no aplica. Resultado: 0 Critical, 4 Important, 3 Minor. Por tarea: T-27 con hallazgos.
<!-- fin del registro de revisión -->

## Revisión de dos lentes — intento 2: T-27 - fix1 verificado 6 de 7; clase del contexto escapado abierta y 2 Minor (T-27)

**Veredicto del plugin**: gaps (T-27)

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-27"],"hallazgos":[{"correccion":"fix2: una sola regla de fin de valor en contexto escapado","estado":"pendiente","evidencia":"agent-kits/shared/redact.py:2006-2007 (sondas rev/t27-2 p4_fn, p5_h4clase y p7_env2)","gap":"clase del hallazgo 4 abierta: con comillas escapadas en un contenido que no es JSON completo el marcador sale con un espacio pegado y el servidor respondera 422 (CWE-184)","grado":"Important","id":"H1","origen":["C"],"reclasificado_desde":null,"tareas":["T-27"]},{"correccion":"fix2","estado":"pendiente","evidencia":"agent-kits/shared/redact.py:490-493 (sondas p11_red, p12_flag y p10_dif)","gap":"regresion del fix1: --opcion con espacio ASCII y luego espacio Unicode hasta fin de linea ya no se redacta; con comilla falla con comilla_sin_cerrar","grado":"Minor","id":"H2","origen":["B"],"reclasificado_desde":null,"tareas":["T-27"]},{"correccion":"fix2","estado":"pendiente","evidencia":"agent-kits/shared/test_redact_para.py tests h6 y h7","gap":"los topes de CPU de los tests de coste (5 y 6 s) quedan a menos de un segundo de lo medido en Windows y pueden fallar de forma intermitente en CI","grado":"Minor","id":"H3","origen":["B"],"reclasificado_desde":null,"tareas":["T-27"]}],"id":"R2:T-27","intento":2,"lentes":{"A":"sin-hallazgos","B":"hallazgos","C":"hallazgos","D":"no-aplica"},"registro":"revision","resultado":{"T-27":"con-hallazgos"},"seleccion":{"C":{"marcada":true,"motivo":"redaccion de secretos antes de enviar a un servidor externo"},"D":{"marcada":false,"motivo":"el coste lo miden las lentes B y C"},"rango":"c6d6c10..52a39d7"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Important | clase del hallazgo 4 abierta: con comillas escapadas en un contenido que no es JSON completo el marcador sale con un espacio pegado y el servidor respondera 422 (CWE-184) (C) | T-27 | pendiente: fix2: una sola regla de fin de valor en contexto escapado | agent-kits/shared/redact.py:2006-2007 (sondas rev/t27-2 p4_fn, p5_h4clase y p7_env2) |
| 2 | Minor | regresion del fix1: --opcion con espacio ASCII y luego espacio Unicode hasta fin de linea ya no se redacta; con comilla falla con comilla_sin_cerrar (B) | T-27 | pendiente: fix2 | agent-kits/shared/redact.py:490-493 (sondas p11_red, p12_flag y p10_dif) |
| 3 | Minor | los topes de CPU de los tests de coste (5 y 6 s) quedan a menos de un segundo de lo medido en Windows y pueden fallar de forma intermitente en CI (B) | T-27 | pendiente: fix2 | agent-kits/shared/test_redact_para.py tests h6 y h7 |

Selección (`review-lens-select`, `c6d6c10..52a39d7`): C marcada · D no marcada.
Lentes: A sin hallazgos · B con hallazgos · C con hallazgos · D no aplica. Resultado: 0 Critical, 1 Important, 2 Minor. Por tarea: T-27 con hallazgos.
<!-- fin del registro de revisión -->

## Revisión de dos lentes — intento 3: T-27 - fix2 verificado; 0 Critical ni Important; 1 Minor a deuda y 1 corregido (T-27)

**Veredicto del plugin**: limpio

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-27"],"hallazgos":[{"correccion":"deuda aceptada por el criterio de cierre; destino T-29 (siguiente actualizacion del oraculo)","estado":"deuda","evidencia":"agent-kits/shared/redact.py:1533 (sonda rev/t27-3 p4_fs)","gap":"regresion frente a 53d desde el fix1: un elemento de secuencia YAML cuyo valor es solo un espacio Unicode o de control no se redacta y el servidor rechazaria el cuerpo con 422; no sale ningun secreto","grado":"Minor","id":"H1","origen":["B"],"reclasificado_desde":null,"tareas":["T-27"]},{"correccion":"corregido por el orquestador: margen de un tick igual que la otra medida de coste; 6 de 6 en serie","estado":"corregido","evidencia":"agent-kits/shared/test_redact_para.py _comprobar_coste_t27","gap":"test de coste intermitente en Windows: la referencia de 128 KiB dura pocos ticks de process_time y el cociente oscila","grado":"Minor","id":"H2","origen":["B"],"reclasificado_desde":null,"tareas":["T-27"]}],"id":"R3:T-27","intento":3,"lentes":{"A":"sin-hallazgos","B":"hallazgos","C":"sin-hallazgos","D":"no-aplica"},"registro":"revision","resultado":{"T-27":"limpia"},"seleccion":{"C":{"marcada":true,"motivo":"redaccion de secretos antes de enviar a un servidor externo"},"D":{"marcada":false,"motivo":"el coste lo miden las lentes B y C"},"rango":"a8ec93d..962c98f"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Minor | regresion frente a 53d desde el fix1: un elemento de secuencia YAML cuyo valor es solo un espacio Unicode o de control no se redacta y el servidor rechazaria el cuerpo con 422; no sale ningun secreto (B) | T-27 | deuda aceptada: deuda aceptada por el criterio de cierre; destino T-29 (siguiente actualizacion del oraculo) | agent-kits/shared/redact.py:1533 (sonda rev/t27-3 p4_fs) |
| 2 | Minor | test de coste intermitente en Windows: la referencia de 128 KiB dura pocos ticks de process_time y el cociente oscila (B) | T-27 | corregido: corregido por el orquestador: margen de un tick igual que la otra medida de coste; 6 de 6 en serie | agent-kits/shared/test_redact_para.py _comprobar_coste_t27 |

Selección (`review-lens-select`, `a8ec93d..962c98f`): C marcada · D no marcada.
Lentes: A sin hallazgos · B con hallazgos · C sin hallazgos · D no aplica. Resultado: 0 Critical, 0 Important, 2 Minor. Por tarea: T-27 limpia.
<!-- fin del registro de revisión -->
