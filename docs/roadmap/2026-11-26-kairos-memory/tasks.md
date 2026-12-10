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
| Fase 6 — Publicación documental | 3 | 4 | 75.0% | 0 / 27,6h | 0 / 12,72h | 0 / 3,03h | 0 / 8,69M |
| Fase 7 — Envío episódico (journal e hitos) | 0 | 4 | 0% | 0 / 26,4h | 0 / 11,4h | 0 / 2,85h | 0 / 8,17M |
| Fase 8 — Extensibilidad, ciclo, documentación e interop | 0 | 4 | 0% | 0 / 12,6h | 0 / 4,8h | 0 / 1,2h | 0 / 3,44M |
| Fase 9 — Integración real | 0 | 1 | 0% | 0 / 6,6h | 0 / 1,8h | 0 / 0,45h | 0 / 1,29M |
| **TOTAL** | **17** | **27** | **63.0%** | **0 / 166,8h** | **0 / 68,28h** | **0 / 17,07h** | **0 / 48,96M** |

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

**Evidencia (2026-12-09, GREEN `afb70c5`)**:
- `python -m pytest -q agent-kits/shared/test_redact_para.py` → `332 passed in 8.71s` (21 nombres × 8-11 variantes de CA-29, 31 patrones de CA-19, 13 falsos positivos, comillas/`<private>`/PEM incompletos, idempotencia y coste lineal en 6 entradas adversarias).
- `python -m pytest -q agent-kits/shared/test_redact.py tests/test_redact_corpus_de_no_regresion_y_coste_lineal.py tests/test_copias_declaradas.py` → `857 passed in 205.18s`; `python -m pytest -q agent-kits/shared/test_journal.py` → `254 passed, 11 skipped in 757.98s` (lanzadas por separado: juntas superan el plazo de la herramienta en esta máquina). Sin cambiar ninguna expectativa.
- `python scripts/lint_plugin.py` → `0 errores · 16 avisos` (los mismos de antes).
- Decisiones de implementación (defaults seguros): (1) `<private>` desparejado y PEM sin END lanzan `RedaccionInvalida` (`bloque_privado`, `pem_incompleto`), igual que el servidor los rechaza con 422; la comilla sin cerrar, `comilla_sin_cerrar`. (2) `*_key` excluye una lista cerrada de nombres que nunca guardan secretos (`idempotency_key`, `primary_key`, `cache_key`, `public_key`…); `clave` no es nombre de secreto (la prosa en castellano lo usa como «Clave:»). (3) `mp_`/`hf_`/`npm_` exigen un dígito en el cuerpo para no tapar identificadores. (4) El nombre delante de `:`/`=` no empieza tras `\`: casa lo mismo que el servidor y evita su coste cuadrático en rachas de barras. (5) Una lista u objeto tras un nombre de secreto se tapa hasta el fin de línea; la cadena que es JSON entero se redacta como estructura en T-02, como hace el servidor.


RED: `agent-kits/shared/test_redact_para.py (fix1, commit aa23156)` falló con AssertionError: 85 failed, 434 passed (oraculo entero: I1, I2, I3/M1/mp_, M2, M3, M4/A11, M6, fuzz y deriva) · 2026-12-09.

**Evidencia fix1 (2026-12-09, RED `aa23156` + `ee62ed6`, GREEN `e737854` + `537a32a`)**:
- Oráculo: `agent-kits/shared/fixtures/privacy-oracle-copy.py` es el `privacy.py` del servidor copiado entero (repo knowledge-graphs, commit `9656ab6e90b3`, sin cambios desde `66677ae`). La ficha `redaction-server-copy.json` guarda el commit y el sha256 con los finales de línea normalizados a LF: `79580d79…f911bd3a7`. En el origen el fichero va en CRLF, y el sha256 de esos bytes tal cual es `2b6f1be8…a06af058afa02`. Los tests lo cargan tal cual, sustituyendo solo `from .errors import MemoryError`. Un 422 cuenta como detección.
- `python -m pytest -q agent-kits/shared/test_redact_para.py` → `519 passed in 42.23s` (`-n 2`). Incluye las sondas de la revisión (A1, B y C), un fuzz de textos (semilla 7: 4.000 textos, cada uno también como `{"k": t, t: [t]}`, más de 5.000 probados) y un fuzz de estructuras (semilla 11, 2.500 estructuras más su forma JSON, con `preparar_envio`). En los dos fuzz, 0 salidas que el oráculo detecte. En el de textos, además, 0 salidas que cambien al redactarlas otra vez. Un fuzz extra en el scratch, con las semillas 99, 123 y 2026, probó 71.781 entradas: 0 detecciones y 0 no idempotentes.
- Fuzz de los revisores, que carga el oráculo vendorizado (`rev/A1/fuzz.py` y `fuzz2.py`): 45.975 textos y 39.914 estructuras probados, 0 fallos. Las 86 estructuras restantes lanzan `comilla_sin_cerrar`, igual que el servidor.
- `python -m pytest -q agent-kits/shared/test_redact.py tests/test_redact_corpus_de_no_regresion_y_coste_lineal.py tests/test_copias_declaradas.py` → `857 passed in 175.20s`. `python -m pytest -q agent-kits/shared/test_journal.py` → `254 passed, 11 skipped in 521.71s` (el bloque replicado y `redactar` no cambian). Ninguna expectativa cambia.
- `python -m pytest -q agent-kits/shared/test_redact_para.py -k "oraculo or terminador or no_redactar or superconjunto or mp_"` → `159 passed, 360 deselected in 84.88s`.
- `python tests/integration/privacy-oracle-drift.py` sin `KAIROS_REPO_DIR` → `privacy-oracle-drift: OMITIDO sin KAIROS_REPO_DIR (ruta local del repo del servidor); no se comprueba nada`, exit 0. Con `KAIROS_REPO_DIR=<checkout local>` → `privacy-oracle-drift: OK la copia vendorizada (commit 9656ab6e90b3) coincide: sha256 79580d79…`, exit 0. Si el fichero difiere, `DERIVA`, exit 1; si la ruta no lo tiene, `ERROR`, exit 2 (los tres casos tienen test).
- `python scripts/lint_plugin.py` → `0 errores · 16 avisos` (los mismos de antes). `scope-check.py --base 1436aaa`: los ficheros de este fix1 están en alcance. Lo que marca fuera de alcance es previo a este fix1: son ficheros del roadmap y criterios de T-04/T-07/T-11/T-12 que reescribió el plan.
- Gaps:
  - **I1**: corregido. `_NOMBRES_RE` tiene una segunda alternativa, `(?<=\\)`, con una comilla opcional sin barras y el primer carácter `[A-Za-z_]` o `\uXXXX` con una sola barra. Casa el mismo nombre y el mismo final que el servidor, y descarta cada barra de una racha en O(1). `HOST=db\nDB_PASSWORD=…`, `\tPASSWORD=`, `\nAPI_KEY=`, `\nPgPassword=` y `C:\token=…` quedan tapados (el oráculo detecta también `C:\token=`). El coste lineal se prueba con rachas de barras delante y detrás de un nombre.
  - **I2**: se reproduce con el oráculo entero y está corregido. Entrada `{"cmd": "export token=abc\"; echo ok"}` → salida anterior `{"cmd":"export token=[REDACTADO]\"; echo ok"}`, `has_sensitive` True. Entrada `{"password": null, "api_key": "Sup3rS3cr3t"}` → salida anterior `{"password":null,"api_key":"[REDACTADO]"}`, True. Causa: el servidor no ve cambios en la vista JSON y lee la forma cruda. Corrección: (a) el JSON compacto pasa también por las reglas del texto crudo; (b) dentro de un texto JSON, `null` bajo un nombre de secreto se tapa; (c) el marcador seguido de un carácter que `json.dumps` escapa lleva un espacio detrás, salvo que sea un valor entrecomillado entero. Salidas nuevas: `{"cmd":"export token=[REDACTADO] \"; echo ok"}` y `{"password":"[REDACTADO]","api_key":"[REDACTADO]"}`, las dos con `has_sensitive` False y JSON válido.
  - **I3, M1 y mp_**: corregidos. `mp_[A-Za-z0-9_-]{43,}` con frontera sustituye a la decisión (3). `hf_` y `npm_` exigen un cuerpo alfanumérico de 30 o más con un dígito, o con mayúsculas y minúsculas. Un token aleatorio sin ninguna de las dos sale con probabilidad ≈ 1e-11. Se probaron 300 claves por forma, entre ellas `mp_` de 64 sin dígitos, `hf_` de 34 letras y `npm_` de 36 letras; ninguna pasa. `mp_utils`, `hf_hub_download` y `npm_install_dependencies` quedan intactos.
  - **M2**: corregido. Lo detalla el apartado siguiente.
  - **M4/A11**: corregido. La regla de entropía no tapa una candidata que va tras `/` dentro de una palabra con `:` delante (`esquema:…/<id>`), mirando como mucho 200 caracteres atrás. Ninguno de los casos «no redactar» se toca: hex de 64, UUID, `curator:operation:<sha256>` y `custom-agents:<p>/<id>#gN`, en 8 plantillas cada uno, también junto a `token`, `secret` o `clave`.
  - **M6/B1**: corregido. El valor sin comillas acaba en el terminador del servidor; una comilla precedida de `\` no lo cierra, así que el marcador no deja una comilla desemparejada (m-030): `export token=abc\"; echo ok` → `export token=[REDACTADO]`. Con el terminador del servidor, `(token=abcd)` → `(token=[REDACTADO]` y `token: ${TOKEN}x` → `token: [REDACTADO]}x`, que es la reescritura del propio servidor. No se puede alterar menos: tras el marcador solo vale fin, espacio o `,;&}]"'` (privacy.py:39), y el `)` haría que el oráculo volviera a ver un valor. Cortar en el espacio sí lo aceptaría, pero dejaría a la vista el resto de una frase de paso (`password: correct horse…`).
  - **Idempotencia** (hallazgo del fuzz del fix1, fuera de los gaps; RED `ee62ed6`, 6 fallos con el código de `e737854`): corregido en `537a32a`. Había dos causas. (a) La pasada cruda podía dejar en un JSON el marcador pegado a un carácter escapado, y una segunda redacción lo separaba. Ahora, en el nivel exterior, un texto JSON se repasa hasta que no cambia: como mucho 4 pasadas lineales; si no se estabiliza, `RedaccionInvalida` con el código `redaccion_inestable`, que no saltó en ningún fuzz. (b) La ventana de contexto de la entropía miraba la entrada: al cambiar una candidata larga por el marcador, otra palabra de secreto entraba en la ventana de la candidata siguiente. Ahora mira la salida ya escrita.
- **M2: DSN lineal, para comparar con el servidor.** `privacy.py:24`, `\b[A-Za-z][A-Za-z0-9+.-]*://[^\s/@"'<>]*:[^\s/@"'<>]*@[^\s"'<>]+`, es cuadrático por dos motivos. En `a.a.a.…` reintenta el esquema desde cada `\b` hasta el final. En `x://::::…`, cada `:` es un punto de retroceso desde el que el segundo `[^…]*` vuelve a recorrer el resto. La forma nueva, `_dsn_para`, no usa esa expresión. Se ancla en cada `://` con `str.find` y mira una sola vez a cada lado:
  - Esquema: la racha de `[A-Za-z0-9+.-]` pegada a la izquierda; empieza en su primera letra ASCII con frontera de palabra. No contiene `:` ni `/`, así que no cruza el `://` anterior, y tampoco pasa de lo ya sustituido.
  - Credenciales: el tramo `[^\s/@"'<>]*` a la derecha, sin retroceso. Casa si acaba en `@` y contiene `:`. Tampoco cruza el `://` siguiente, porque no admite `/`.
  - Host: `[^\s"'<>]+` tras la `@`. Solo se recorre si casa, y lo sustituido no se vuelve a mirar.

  Los tramos de dos `://` distintos no se solapan, así que cada carácter se visita un número acotado de veces. Medidas (mejor de 3, en esta máquina), de n a 4n:

  | Entrada | Antes | Ahora |
  |---|---|---|
  | `a.` × n (4 → 16 KB) | 0,09 → 0,75 s (×8,3) | — |
  | `a-` × n | 0,071 → 1,11 s (×15,7) | — |
  | `x://` + `:` × 2n | 0,36 → 7,9 s (×21,9) | — |
  | `a.` (32 → 128 KB) | — | `_dsn_para` < 0,1 ms; `redactar_para` 14,6 → 61,9 ms (×4,2) |
  | `x://:` (32 → 128 KB) | — | `_dsn_para` 0,4 → 1,9 ms; `redactar_para` 20,9 → 99,4 ms (×4,8) |
  | `a://` (64 → 256 KB) | — | `_dsn_para` 40,6 → 191 ms (×4,7) |
  | `a://u:p` (112 → 448 KB) | — | `_dsn_para` 48,2 → 236 ms (×4,9) |

  El test de coste lineal tiene 6 entradas que disparan el DSN, entre ellas DSN válidos repetidos, y exige 4n < 8 × n.
- Ajustes de tests en el GREEN: (1) la sonda `x\\u0070assword=` no la detecta el servidor, porque lee el nombre `x\\u0070assword` → `xpassword`; se sustituye por `x \\u0070assword=`, que sí detecta. (2) A las sondas en estructura ya no se les pide pasar el oráculo en su forma `json.dumps`: el servidor recibe la estructura, no su texto. Esa forma se sigue exigiendo en los casos de M3 y de valores no texto. (3) La ficha del oráculo pasa al sha256 LF: el CRLF de origen no sobrevive a `core.autocrlf`. (4) Ahora el test de deriva normaliza a LF el fichero que escribe.
- Decisiones que sustituyen a las de T-01: la (3), para `mp_`, `hf_` y `npm_` (ahora por forma), y la (4) (ahora sí se empieza tras `\`, en tiempo lineal).


RED: `agent-kits/shared/test_redact_para.py::test_entropia_redacta_tramos_que_no_son_referencias_propias y ::test_hf_npm_redacta_el_token_pegado_a_un_sufijo (fix2)` falló con AssertionError en I1 (5 tramos sin redactar) y M1 (4 tokens sin redactar). Salida del lote focalizado: 11 failed, 5 passed, 519 deselected in 1.27s (exit 1) · 2026-12-09.

**Evidencia fix2 (2026-12-09, pasada RED)**

- Lote previo a la calibración final de M3 con `-n 2 -m "not serie"` sobre `test_redact_para.py`, `test_redact.py`, `test_copias_declaradas.py` y `test_redact_corpus_de_no_regresion_y_coste_lineal.py` → `11 failed, 1347 passed in 184.97s`. Los 11 fallos son las aserciones de I1, M1 y M2. La verificación en verde y los casos `serie` quedan para GREEN.
- M3: bajo carga, el reloj de pared dio un falso positivo en `dsn-a-` (×9,03) y el mínimo de CPU dio otro en `racha-y-nombre` (×8,5). La versión final mide CPU, que excluye las pausas de planificación, y calibra el número de llamadas hasta que tres muestras de la entrada corta alcancen al menos 50 ms de CPU. Esta calibración reduce el efecto de la granularidad del reloj en Windows. Cada par usa las mismas repeticiones con n=20.000 y 4n=80.000. Se toma la mediana de cinco muestras intercaladas por tamaño y se exige un crecimiento inferior a ×8 sin tolerancia fija. Al cuadruplicar la entrada, el coste lineal crece ×4 y el cuadrático ×16. Con la calibración final, los 17 casos pasaron en dos procesos concurrentes (`9 passed in 86.26s` y `8 passed in 73.59s`).
- Oráculo del repo knowledge-graphs, commit `ad7e33f8ee990a672cce4488ce5e7d1d5a0401da`, con los dos SHA-256 en `redaction-server-copy.json`. La selección de fuzz y ficha dio `4 passed, 531 deselected in 21.92s`. `privacy-oracle-drift.py` dio `OK` con el checkout en `KAIROS_REPO_DIR` y `OMITIDO` sin la variable, ambos con exit 0. En Codex, la selección `-k fuzz` dio `2 passed, 533 deselected in 27.77s` y las cuatro verificaciones de ficha y deriva pasaron con directorios temporales propios.
- `usage-meter start --runtime codex` guardó los marcadores `2026-11-26-kairos-memory/T-01-fix2` y `2026-11-26-kairos-memory/T-02-fix2`. `close` se reserva para GREEN porque mueve la tarea a `en-revision`. Las dos ventanas se solapan y se deben contabilizar una sola vez. En esta sesión el arranque informó `ficheros: 0` y caché privada no disponible, así que no hay una medición de tokens validada para RED.

**Evidencia fix2 (2026-12-09, pasada GREEN)**

- I1 y M1 quedan cubiertos por el lote focalizado de `test_redact_para.py`. Antes del arreglo dio `11 failed, 5 passed, 519 deselected in 0.73s` y después, `16 passed, 519 deselected in 0.63s`. La entropía solo exime las candidatas dentro de referencias completas `custom-agents:<proyecto>/<id>#g<N>`. Las sondas de HTTPS, S3 y rutas con dos tramos vuelven a redactar como en `03afc5d`. Los tokens `hf_` y `npm_` se tapan conservando el sufijo `_` o `-` y la frontera izquierda mantiene `hf_hub_download` intacto.
- Verificación compartida de T-01 y T-02 sobre `test_redact_para.py`, `test_redact.py`, `test_copias_declaradas.py`, `test_redact_corpus_de_no_regresion_y_coste_lineal.py` y `test_journal.py`. Con `-n 2 -m "not serie"` dio `1612 passed, 11 skipped in 398.54s (0:06:38)`. Con `-m serie`, sin xdist, dio `34 passed, 1623 deselected in 238.10s (0:03:58)`. Ambos lotes salieron con código 0.
- `python -m pytest -q agent-kits/shared/test_redact_para.py` sobre el código final → `535 passed in 222.72s (0:03:42)`.
- Los 17 casos de M3 pasaron en el lote paralelo con la calibración del RED. La mediana de cinco muestras intercaladas y el reloj de CPU reducen el efecto de la carga. La comparación de n=20.000 con 4n=80.000 conserva el umbral ×8, a medio camino en escala multiplicativa entre ×4 lineal y ×16 cuadrático.
- `python -m pytest -q agent-kits/shared/test_redact_para.py -k "oraculo or terminador or no_redactar or superconjunto or mp_"` → `159 passed, 376 deselected in 38.09s`. Incluye los fuzz de texto y estructuras con semillas fijas.
- `python tests/integration/privacy-oracle-drift.py` → `privacy-oracle-drift: OK la copia vendorizada (commit ad7e33f8ee99) coincide: sha256 9bcee33e3af45ce8be6254f929cdb840037eea768d68efbad02c89de980e6a50` con `KAIROS_REPO_DIR` apuntando al repo knowledge-graphs. Sin la variable dio `privacy-oracle-drift: OMITIDO sin KAIROS_REPO_DIR (ruta local del repo del servidor); no se comprueba nada`. Ambas ejecuciones salieron con código 0. Se verificaron también los dos SHA-256 de la ficha contra el blob Git de origen y el checkout.
- `python scripts/lint_plugin.py` → `lint_plugin: 10 agentes · 0 errores · 16 avisos`. `scope-check --base 1436aaa` devuelve 1 por archivos ajenos al fix2 y cambios previos de criterios en T-04, T-07, T-11 y T-12. Los archivos de esta pasada están declarados en su alcance.
- `usage-meter close --runtime codex` para `2026-11-26-kairos-memory/T-01-fix2` y `2026-11-26-kairos-memory/T-02-fix2` salió con código 0 y persistió ambos cierres. Las ventanas se solapan y arrojaron los mismos recuentos en la sesión que las abrió (35.260 tokens de entrada, 11.640 de salida, 4.146.048 de lectura de caché, 39 respuestas, 0,07 h IA y 34 min de reloj). El medidor marcó cobertura parcial por el relevo entre sesiones. Estas cifras se cuentan una sola vez y dejan el consumo de GREEN sin medir.


RED: `agent-kits/shared/test_redact_para.py -k 'fix3 or entropia_redacta_tramos' (fix3, m1)` falló con 18 AssertionError al sustituir el ID de una referencia propia por [REDACTADO] junto a delimitadores y escapes JSON. El lote devolvió 18 failed, 27 passed, 530 deselected in 3.67s (exit 1). Pasaron los 21 controles de la Lente C, la asignación con dos puntos y los 5 controles previos de tramos y referencias inválidas · 2026-12-09.

**Evidencia (2026-12-09, GREEN fix3, m1)**

- `python -m pytest -q -n 2 agent-kits/shared/test_redact_para.py agent-kits/shared/test_redact.py tests/test_copias_declaradas.py` → `729 passed in 212.67s` (exit 0). Incluye los 18 casos de m1, la prueba de coste lineal y la comprobación de las copias declaradas.
- `p9.py` devolvió los mismos 21 resultados antes y después, con idempotencia y cero detecciones del oráculo. `ref.py` confirmó los 18 casos corregidos y mantuvo la redacción de las cuatro asignaciones. Una sonda adicional de 12 casos comprobó referencias junto a escapes y puntuación, además de referencias incrustadas en rutas de URL, con idempotencia y cero detecciones del oráculo vendorizado.
- `python -m pytest -q agent-kits/shared/test_redact_para.py -k fuzz` → `2 passed, 573 deselected in 25.04s` (exit 0). El fuzz de texto comprobó la idempotencia y ambos fuzz dieron cero detecciones del oráculo vendorizado.
- `ledger-lint.py` → 0 incoherencias y el aviso previo por tamaño (exit 0). `lint_plugin.py` → 0 errores y 16 avisos (exit 0). `scope-check --base 1436aaa` incluye los archivos del fix en el alcance y devuelve exit 1 por archivos y criterios previos ajenos a esta pasada.
- `usage-meter close --runtime codex` registró 0,03 h IA y 4 min de reloj, con cobertura parcial. El medidor dejó pendiente la transición porque la revisión está abierta.


RED: `agent-kits/shared/test_redact_para.py::test_coste_lineal_en_entradas_adversarias[jwt-prefijos-repetidos] (fix4)` falló con AssertionError: (0.09375, 1.625), assert 1.625 < (8 * 0.09375). Medianas de CPU por lote de 8.000 a 32.000 caracteres, x17,33. 1 failed in 11.18s (exit 1) · 2026-12-09.

**Evidencia fix4 (2026-12-09, pasada RED)**

- El lote de control dio `4 passed in 13.05s`. El fuzz diferencial, con semilla `20261209`, comparó los spans y la sustitución en 50.000 textos para `redactar_para` y `redactar`, con cero diferencias respecto a la regex anterior. También pasaron el control de prefijo único sin puntos y los dos fuzz del oráculo vendorizado, que incluyen idempotencia para los textos.
- `test_no_quedan_copias_dentro_de_agent_kits_shared` dio `1 passed in 0.25s`. `redactar` y `redactar_para` usan la misma regla JWT en `redact.py`, que el journal importa.
- `lint_plugin.py` dio 0 errores y 16 avisos. `scope-check --base 1436aaa` incluye los dos archivos de la pasada y devuelve 1 por archivos y criterios previos ajenos al fix4.
- `usage-meter` cerró `2026-11-26-kairos-memory/T-01-fix4` con 0,02 h IA y 2 min de reloj, con cobertura completa de la ventana registrada.

**Evidencia fix4 (2026-12-09, pasada GREEN)**

- `redactar` y `redactar_para` comparten el escáner JWT. En cada racha ASCII se busca el primer `eyJ` con frontera de palabra que deje ocho caracteres antes del punto. La cola se comprueba una vez por racha y cada coincidencia consume sus tres segmentos. `journal.py` importa el redactor canónico.
- Coste de `redactar_para` en Windows, en ms de CPU por llamada. Se toma la mediana de cinco lotes intercalados por tamaño y se calibra cada par para que el lote corto dure al menos 50 ms de CPU. La referencia es `a2f9c74`.

| Entrada | Tamaño n → 4n (caracteres) | Antes (ms) | GREEN (ms) |
|---|---:|---:|---:|
| `eyJ-` × n | 8.000 → 32.000 | 31,25 → 492,19 (×15,75) | 3,42 → 15,63 (×4,57) |
| `eyJ` + `a` × n | 20.003 → 80.003 | 5,86 → 25,39 (×4,33) | 9,77 → 41,02 (×4,20) |

- Las cuatro suites (`test_redact_para.py`, `test_redact.py`, `test_copias_declaradas.py` y `test_redact_corpus_de_no_regresion_y_coste_lineal.py`) dieron `1401 passed in 197.33s` con `-n 2 -m "not serie"` y `34 passed, 1401 deselected in 132.34s` con `-m serie` sin xdist. Ambos lotes salieron con código 0. En 50.000 casos diferenciales hubo cero diferencias de spans o de sustitución. Los fuzz del oráculo confirmaron cero detecciones e idempotencia en textos.
- `privacy-oracle-drift.py` dio `OMITIDO` sin `KAIROS_REPO_DIR` (exit 0). `ledger-lint.py` dio 0 incoherencias con el aviso previo por tamaño y `lint_plugin.py` dio 0 errores y 16 avisos previos. `scope-check --base 1436aaa` sitúa ambos archivos del GREEN en alcance y devuelve 1 por archivos y criterios ajenos al fix.
- `usage-meter` registró 0,04 h IA y 7 min de reloj para la ventana GREEN de `2026-11-26-kairos-memory/T-01-fix4`, con cobertura parcial.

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

**Evidencia (2026-12-09, GREEN `b67c8a4` + `b6f3297`)**:
- `python -m pytest -q agent-kits/shared/test_redact_para.py` → `352 passed in 5.23s` (profundidad 8 con dicts, listas de dicts, claves JSON en cadenas, `structured` con `dbPassword`/`aws.secret-access-key`/`token` numérico, no mutación, bytes idénticos, `preparar_envio` con el sha256 recalculado, topes de 10.000 nodos/profundidad 16/8 niveles de JSON, NaN rechazado, 1.000 nodos en < 2 s). Cobertura de las líneas nuevas de `redact.py`: todas cubiertas (`--cov`: las 68 sin cubrir son de `redactar()`, que cubre `test_redact.py`).
- `python -m pytest -q agent-kits/shared/test_redact.py tests/test_copias_declaradas.py tests/test_redact_corpus_de_no_regresion_y_coste_lineal.py` → `857 passed in 194.41s`.
- Decisiones: un texto que es JSON entero se redacta como estructura y, si cambia, se devuelve compacto (como el servidor); por eso el caso `{"Authorization": …}` de T-01 espera ahora la forma compacta. `preparar_envio` serializa con claves ordenadas, `ensure_ascii=False` y `allow_nan=False`; lo no serializable lanza `RedaccionInvalida` (`no_serializable`). Las tuplas salen como listas. La prueba de coste lineal compara n con 4n (umbral ×8, mejor de tres): con 2n y ×3 fallaba de forma intermitente con la máquina cargada.

---


RED: `agent-kits/shared/test_redact_para.py -k t02 (commit b51dcf4)` falló con AssertionError: 14 failed, 4 passed (10 AssertionError + 4 DID NOT RAISE; redactar_estructura_para y preparar_envio eran stubs) · 2026-12-09.


RED: `agent-kits/shared/test_redact_para.py -k estructura (fix1, commit aa23156)` falló con AssertionError: estructura con el oraculo entero (texto de las claves, null bajo nombre de secreto en JSON, fuzz de estructuras y preparar_envio) · 2026-12-09.

**Evidencia fix1 (2026-12-09, RED `aa23156` + `ee62ed6`, GREEN `e737854` + `537a32a`)**:
- `python -m pytest -q agent-kits/shared/test_redact_para.py` → `519 passed in 42.23s` (`-n 2`).
- `python -m pytest -q agent-kits/shared/test_redact.py tests/test_copias_declaradas.py tests/test_redact_corpus_de_no_regresion_y_coste_lineal.py` → `857 passed in 175.20s`.
- `python -m pytest -q agent-kits/shared/test_redact_para.py -k "estructura and (oraculo or no_redactar)"` → `9 passed, 510 deselected in 11.56s`.
- B1 y B2: `has_sensitive` del oráculo entero recorre la salida entera: valores, nombres de clave y listas. Lo hace sobre `redactar_estructura_para` y sobre el cuerpo de `preparar_envio` ya decodificado, con 2.500 estructuras al azar más su forma JSON (semilla 11). Resultado: 0 detecciones. El fuzz de los revisores (`fuzz2.py`, 39.914 estructuras) también da 0. El terminador es el mismo de T-01, porque las cadenas pasan por `_texto_para`.
- A11: `{"source": {"sha256": <hex64>, "id": <uuid>}, "ops": ["curator:operation:<sha256>", {"ref": "custom-agents:plugin/T-01#g2"}], "nota": <JSON en texto>, <hex64>: <uuid>, "token_ref": …}` sale idéntica. `preparar_envio` da los mismos bytes que `json.dumps(obj, sort_keys=True, …)` y el mismo sha256.
- M3: corregido. El texto de las claves pasa por `_texto_para`, así que `{"postgres://u:pw@h/db": 1, "Bearer …": 2}` → `{"[REDACTADO]": 1, "[REDACTADO] (2)": 2}`. Si dos claves se redactan igual, la segunda toma el primer `(n)` libre: no se pierde ningún valor. El resultado es idempotente. `{"Password": 0}`, `{"password": False}`, `{"password": []}` y `{"password": {}}` → marcador.
- I2 (parte estructural): dentro de un texto JSON, `None` bajo un nombre de secreto se tapa. En crudo, `"password":null` es un valor para `_assignments`. En una estructura directa, `None` sigue intacto, como pide `has_sensitive`.


RED: `agent-kits/shared/test_redact_para.py::test_estructura_claves_colision_con_original_conserva_los_valores (fix2)` falló con AssertionError en M2: [2] != [1, 2] y [1, 3] != [1, 2, 3]; el orden original primero conserva ambos valores. Salida del lote focalizado: 11 failed, 5 passed, 519 deselected in 1.27s (exit 1) · 2026-12-09.

La verificación compartida de la pasada RED figura en la evidencia fix2 de T-01. El fuzz de estructuras con semilla 11 pasó con el oráculo actualizado.

**Evidencia fix2 (2026-12-09, pasada GREEN)**

- Para M2, las claves originales quedan reservadas antes de asignar el nombre de una clave redactada. Si el nombre o su sufijo ya están reservados u ocupados, se toma el siguiente sufijo libre. Las variantes de dos y tres claves conservan todos los valores en cualquier orden comprobado. Las sondas de JSON en texto y `preparar_envio` también conservan los valores y la redacción es idempotente.
- La verificación compartida de T-01 y T-02 figura en la evidencia GREEN de T-01. `python -m pytest -q agent-kits/shared/test_redact_para.py -k "estructura and (oraculo or no_redactar)"` → `9 passed, 526 deselected in 10.88s`, incluido el fuzz de estructuras y `preparar_envio` con semilla 11.
- El cierre de `usage-meter` de T-02 quedó persistido con cobertura parcial y el mismo recuento que T-01. La evidencia de T-01 recoge la ventana compartida.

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

**Evidencia GREEN (2026-12-09)**

- `python -m pytest -q skills/knowledge-services/scripts/test_mcp_fake_server.py` → `26 passed in 3.48s` (exit 0). La sonda de cierre espera hasta 3 s para recibir `ConnectionRefusedError` en Windows.
- `python -m pytest -q tests/test_hook_network_egress.py tests/test_retired_backends_absent.py` → `97 passed in 72.46s (0:01:12)` (exit 0).
- `usage-meter` registró y persistió 0,19 h IA y 5 min de reloj, con cobertura completa de la sesión Codex (ventana `win-a0eadebf99d843619bf3c2fe27e608fa`).
- El control de alcance contra `1436aaa` señaló 33 archivos y cuatro criterios modificados antes de GREEN. El control contra el commit RED `4feadc8` confirma que los cambios GREEN están en alcance.

- **fix (orquestador) · 2026-12-09**
  - RED: `python -m pytest -q skills/knowledge-services/scripts/test_mcp_fake_server.py::test_drena_cuerpo_antes_de_enviar_respuesta_anticipada` → `3 failed in 0.46s` (exit 1). Al enviar las cabeceras, el falso había leído 0 bytes de cuerpo en los tres casos (se esperaban 262.145, 1.048.576 y 16 bytes).
  - GREEN: el mismo comando → `3 passed in 0.21s` (exit 0). El falso drena hasta 1 MiB durante un máximo de 1 s cuando descarta el cuerpo y envía `Connection: close` en las respuestas anticipadas. Una sonda loopback con carga parcial en 10 fragmentos recibió el 413 completo en 1,033 s.
  - Verificación en Windows: `test_413_en_html_si_el_cuerpo_http_supera_el_tope` → 20 ejecuciones seguidas con exit 0. `python -m pytest -q -n 2 skills/knowledge-services/scripts/test_mcp_fake_server.py` → `29 passed in 3.96s`.
  - `python -m pytest -q -n 2 tests/test_hook_network_egress.py tests/test_retired_backends_absent.py` → `1 failed, 96 passed in 23.47s`. El único fallo señala una mención a un backend retirado en `test_nucleo_sin_backend_concreto.py:9`, presente en `HEAD` desde el RED de T-04 (`86dcaeb`).
  - `usage-meter` persistió 0,03 h IA y 4 min de reloj, con cobertura completa de la sesión Codex (ventana `win-8f89646bd74d4c6d9b993d886fb4dbaa`).
  - Interop al día. `lint_plugin` → 0 errores y 16 avisos existentes. Los tres archivos del fix están en alcance contra `HEAD`; la base histórica `1436aaa` sigue señalando 33 archivos y cuatro criterios ajenos al fix.

RED: `skills/knowledge-services/scripts/test_mcp_fake_server.py (fix1, m2–m4)` falló con 11 AssertionError: arranque con dos perfiles (too many values to unpack), recibo/lectura/ausencia y marca de recorte ajenos al perfil, y precedencia HTTP (421/403 antes de 307/404/401 y 415/421 en vez de 400). Pytest: 11 failed, 31 passed in 4.06s (exit 1). El 400 para text/plain se verificó en el código del SDK mcp 1.27.1, transport_security.py:92-112; orden exterior en repo knowledge-graphs, mcp/kairos_mcp/app.py:65-66 y auth.py:63-66 · 2026-12-09.

**Evidencia GREEN fix1 (2026-12-09)**

- m2–m4 ✓ El perfil declara los recibos, los resultados de consulta y la marca de recorte. Si hay varios perfiles, el falso usa el declarado por defecto o arranca sin almacenes cuando ninguno está marcado. Comprueba el tamaño, la ruta, la credencial y después las cabeceras del SDK.
- `python -m pytest -q skills/knowledge-services/scripts/test_mcp_fake_server.py` → `42 passed in 4.09s` (exit 0).
- `python -m pytest -q tests/test_retired_backends_absent.py` → `6 passed in 8.55s` (exit 0). `python -m pytest -q tests/test_hook_network_egress.py` → `91 passed in 69.27s` (exit 0).
- Ventana compartida de T-03 a T-05. Las 17 regresiones del fix1 pasaron y el lote de cinco módulos MCP devolvió `144 passed in 10.09s`. `usage-meter` persistió 0,07h IA y 5 min de reloj, con cobertura completa de la sesión Codex (`win-eb1af483545044a19827a9038090bb2f`).
- Interop al día (84 ficheros). `lint_plugin` → 0 errores y 16 avisos previos. Conservación de contenido y estimación de tokens → `58 passed in 28.45s`. El alcance contra el RED `55e4625` pasó. La base histórica `1436aaa` sigue señalando 33 ficheros y cuatro criterios anteriores al fix1.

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
- [x] CA-25: un cuerpo multibyte justo por encima de 262.144 bytes no se envía; justo por debajo sí; una respuesta de más de **2 MiB** se corta y se descarta con motivo (validación kairos 2026-12-09, A6: `structuredContent` más el texto JSON con sangría, hasta 262.144 bytes cada uno y escapados dentro de JSON-RPC, pueden rozar 1 MiB; ajuste de spec pendiente).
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

**Evidencia GREEN (2026-12-09)**

- `python -m pytest -q agent-kits/shared/test_mcp_client.py skills/knowledge-services/scripts/test_nucleo_sin_backend_concreto.py` → `26 passed in 1.47s` (exit 0).
- `python -m pytest -q tests/test_hook_network_egress.py` → `91 passed in 53.54s` (exit 0).
- `python -m pytest -q agent-kits/shared/test_mcp_client_http.py` → `13 passed in 0.98s` (exit 0).
- `python -m pytest -q skills/knowledge-services/scripts/test_mcp_fake_server.py` → `26 passed in 3.53s` (exit 0). Una sonda HTTPS local verificó el certificado por nombre, la cabecera `Host`, una única resolución DNS y el plazo de resolución.
- `python scripts/lint_plugin.py` → `lint_plugin: 10 agentes · 0 errores · 16 avisos` (los avisos previos).
- `scope-check.py` contra el RED `86dcaeb` confirmó el alcance de GREEN. Contra `1436aaa` señaló 33 archivos y cuatro criterios modificados antes de GREEN.
- `usage-meter` cerró y persistió la ventana `win-7b011ffc96964e19a69c09d5e9d4cd01`. Registró 16 min de reloj y 0,10 h IA atribuidas a la sesión que abrió el RED. El relevo dejó el uso de GREEN sin atribución.

RED: `agent-kits/shared/test_mcp_client.py y tests/test_retired_backends_absent.py (fix1, I1–I2)` falló con 5 AssertionError: I1 señala test_nucleo_sin_backend_concreto.py por sus literales retirados; I2 devuelve fallo para cierre y cuerpo truncado tras enviar (esperado incierto) y para timeout y rechazo al conectar (esperado transitorio). Lote con test_mcp_client_http.py y R-ADAPT: 5 failed, 44 passed in 7.34s (exit 1) · 2026-12-09.

**Evidencia GREEN fix1 (2026-12-09)**

- I1–I2 ✓ R-ADAPT vigila el backend activo y sus herramientas. El control de retirados pasó con 6 pruebas. El cierre y el cuerpo truncado devuelven `incierto` tras empezar una escritura. El rechazo y el timeout de conexión devuelven `transitorio` antes del envío.
- `python -m pytest -q agent-kits/shared/test_mcp_client.py skills/knowledge-services/scripts/test_nucleo_sin_backend_concreto.py` → `30 passed in 1.43s` (exit 0).
- `python -m pytest -q agent-kits/shared/test_mcp_client_http.py` → `13 passed in 0.82s` (exit 0). `python -m pytest -q tests/test_hook_network_egress.py` → `91 passed in 69.27s` (exit 0).
- El tiempo IA del fix1 se contabilizó en la ventana compartida de T-03.
- Ajuste de I1 (GREEN): R-ADAPT deriva los nombres prohibidos de los módulos de adaptador y de las carpetas `_assets` de `backends/`. Excluye los módulos privados y los de prueba e incluye las variantes del tipo con guion y guion bajo. Un árbol temporal cubre el descubrimiento de un adaptador nuevo y de recursos sin módulo, además de las exclusiones.
- `python -m pytest -q skills/knowledge-services/scripts/test_nucleo_sin_backend_concreto.py` → `2 passed in 1.46s`; `python -m pytest -q tests/test_retired_backends_absent.py` → `6 passed in 8.22s` (ambos exit 0).
- `python -m pytest -q agent-kits/shared/test_mcp_client.py agent-kits/shared/test_mcp_client_http.py agent-kits/shared/test_mcp_client_errores.py` → `101 passed in 7.77s`; `python -m pytest -q skills/knowledge-services/scripts/test_mcp_fake_server.py` → `42 passed in 4.65s` (ambos exit 0).
- `python -m pytest -q tests/test_hook_network_egress.py` → `91 passed in 53.13s` (exit 0). Interop al día y `lint_plugin` con 0 errores y 16 avisos previos. La comprobación de alcance con base `1436aaa` incluye los dos archivos del ajuste y sigue marcando archivos y criterios previos.
- `usage-meter` registró 0,02 h IA y 2 min de reloj para este ajuste, con cobertura completa de la sesión Codex (`win-4a999c19b132477ebd09740345c4ea78`).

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

**Evidencia GREEN (2026-12-09)**

- `python -m pytest -q agent-kits/shared/test_mcp_client_errores.py` → `58 passed in 4.39s` (exit 0).
- `python -m pytest -q agent-kits/shared/test_mcp_client.py` → `25 passed in 2.16s` (exit 0).
- Las reglas sintéticas verifican el mensaje completo, incluidas las líneas múltiples. El cliente aplaza las llamadas por instancia con el reloj monótono y devuelve el plazo restante. Un 429 con `Retry-After` ausente o inválido aplica 1 s. Las sondas adicionales comprobaron fechas HTTP, valores grandes, el aviso en una notificación 202 y la entrega incierta de escrituras ante 502/504.
- Las pruebas del cliente, transporte HTTP, neutralidad del núcleo y salida de red devolvieron `188 passed in 122.67s`. Las 96 pruebas del cliente y transporte midieron 87 % de cobertura de líneas del módulo completo.
- Las pruebas de conservación de contenido y estimación de tokens devolvieron `58 passed in 28.69s`. `lint_plugin` devolvió `0 errores · 16 avisos` previos.
- `scope-check.py` contra el RED `4c091ab` devolvió exit 0. La base `1436aaa` señaló 33 archivos y cuatro criterios modificados antes de GREEN.
- `usage-meter` persistió 0,05 h IA y 3 min de reloj, con cobertura completa de la ventana Codex `win-faadb11f84ce42f7b6460bd0ba9d12c1`.

RED: `agent-kits/shared/test_mcp_client_errores.py::test_fix1_acota_el_trabajo_de_la_regla_tolerante (fix1, m1)` falló con AssertionError: el espía de fullmatch de la regla tolerante de T-06 recibió longitudes de 16417, 65569, 131105, 16454 y 89 caracteres (tope de la prueba: 8192). El control corto devolvió transitorio y retry_after=17. Pytest del módulo: 1 failed, 58 passed in 3.52s (exit 1) · 2026-12-09.

**Evidencia GREEN fix1 (2026-12-09)**

- m1 ✓ `re.fullmatch` recibe el texto completo hasta 8.192 caracteres. Si el mensaje supera el límite, conserva la clasificación `fallo` sin ejecutar las reglas.
- `python -m pytest -q agent-kits/shared/test_mcp_client_errores.py` → `59 passed in 3.66s` (exit 0). `python -m pytest -q agent-kits/shared/test_mcp_client.py` → `29 passed in 1.65s` (exit 0).
- El tiempo IA del fix1 se contabilizó en la ventana compartida de T-03.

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

**Evidencia de la pasada RED (2026-12-10)**

- Los dos fuzz de superconjunto de `test_redact_para.py` (semillas 7 y 11) dieron `2 passed in 12.96s` (exit 0), con cero detecciones y salidas idempotentes, incluido el cuerpo y el hash de `preparar_envio`.
- La sonda dirigida de JSON serializado en cinco capas falla por aserción en las tres APIs. El oráculo responde `invalid_capture_text` con `Serialized privacy input exceeds its scan budget` para el texto que el cliente devuelve. El oráculo anterior acepta ese mismo caso.
- La ficha y las tres pruebas de deriva dieron `4 passed in 1.71s` (exit 0). Los dos SHA-256 se verificaron contra `git show 83a2374:server/memory_platform/privacy.py`. `privacy-oracle-drift.py` dio `OK` sobre una copia temporal de ese blob (exit 0).
- `usage-meter start --runtime codex` guardó el marcador de T-26 con `ficheros: 0`. La ventana sigue abierta y la pasada RED queda sin medición validada.

**Evidencia de la pasada GREEN (2026-12-10)**

- Rechazo local (*fail-closed*). El servidor devuelve 422 por exceso de reescaneo incluso para JSON sin secretos. Las tres API comprueban el presupuesto sobre la salida redactada, porque las sustituciones pueden cambiar tanto el tamaño del texto como el coste de sus capas. Si se supera el tope, `RedaccionInvalida` con código `estructura_excede` aborta antes de serializar el cuerpo y calcular su hash. Se conserva el contenido de las salidas admitidas y se evita recortar texto válido para forzar su envío.
- El presupuesto es cuatro veces el total de caracteres de los valores de texto de la salida. Se comparte entre ellos y se descuentan únicamente las cadenas que aparecen al decodificar JSON. Los topes de nodos, profundidad y anidamiento mantienen lineal la validación. La sonda adicional confirmó el límite exacto compartido, el rechazo al faltar un carácter y la exclusión de las claves. También comprobó que la redacción puede liberar consumo o reducir el presupuesto disponible.
- La regresión de las tres API dio `3 passed, 578 deselected in 0.89s` (exit 0). Los fuzz con semillas 7 y 11 dieron 0 detecciones y conservaron la idempotencia de las salidas, el cuerpo y su hash.
- Verificación de T-26 y suite `agent-kits/shared/test_redact*.py` sobre `test_redact.py`, `test_redact_para.py`, `tests/test_copias_declaradas.py` y `tests/test_redact_corpus_de_no_regresion_y_coste_lineal.py`. `python -m pytest -q -n 2 -m "not serie"` dio `1404 passed in 105.36s (0:01:45)`. `python -m pytest -q -m serie` dio `34 passed, 1404 deselected in 114.30s (0:01:54)`. Ambos lotes salieron con código 0.
- `python tests/integration/privacy-oracle-drift.py` con `KAIROS_REPO_DIR` en el checkout local de knowledge-graphs, descendiente de 83a2374, dio `privacy-oracle-drift: OK la copia vendorizada (commit 83a2374eea47) coincide: sha256 502f0c3d79c204525b6d86f4dd49ff46042c28647db9d5d35d59184ce14c778b` (exit 0). Se verificaron ambos SHA-256 contra el blob de 83a2374 y la igualdad de la copia normalizada a LF.
- `usage-meter close --runtime codex` persistió el cierre (exit 0) y pasó T-26 a `en-revision`. Registró 0,10 h IA de la sesión que abrió RED y 17 min de reloj, con cobertura parcial por el relevo de sesión. GREEN queda sin medición de tokens.
- `ledger-lint.py` dio 0 incoherencias con el aviso de tamaño del ledger. `lint_plugin.py` dio 0 errores y los 16 avisos previos. `scope-check.py --base 1436aaa` clasificó ambos cambios de GREEN en alcance y salió con código 1 por 33 archivos ya presentes en el diff de la rama y cuatro criterios modificados en T-04, T-07, T-11 y T-12 antes de esta pasada.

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

**Evidencia GREEN (2026-12-10)**

- `python -m pytest -q skills/knowledge-services/scripts/test_kairos_salud.py` devolvió `65 passed in 1.87s` (exit 0).
- `python -m pytest -q skills/knowledge-services/scripts/test_backends_init.py skills/knowledge-services/scripts/test_knowledge_sync.py` devolvió `64 passed in 13.37s` (exit 0). El control exige exactamente `__init__.py` y `kairos.py`, bloquea los accesos a red y configuración durante la carga y confirma que `adaptador-prueba` no se resuelve en `BACKENDS_DIR`.
- `test_nucleo_sin_backend_concreto.py`, `test_retired_backends_absent.py`, los tres `test_mcp_client*.py` y `test_mcp_fake_server.py` devolvieron `158 passed in 16.66s` (exit 0), incluida la comprobación de que un plazo vencido impide abrir red. `tests/test_hook_network_egress.py` devolvió `91 passed in 54.02s` (exit 0).
- `export-interop.py --check` confirmó 84 ficheros al día y `lint_plugin.py` dio 0 errores y los 16 avisos previos. `scope-check.py --base bd250f0` devolvió exit 0. La base `1436aaa` devolvió exit 1 por 33 ficheros fuera de alcance y cuatro criterios modificados antes de GREEN.
- `usage-meter` persistió la ventana GREEN `win-399fcb90bb254aee81fb2294a352b6c1` y dejó T-06 en `en-revision`. Registró 9 min de reloj y 0,13 h IA con cobertura parcial y atribución por proyecto.


RED: `skills/knowledge-services/scripts/test_kairos_salud.py::test_401_de_lectura_no_degrada_las_capacidades_de_escritura (fix1, I1)` falló con AssertionError: el 401 de lectura degrada publicación, revocación, reconciliación y captura con «Falta en tools/list». Pytest: 1 failed in 1.50s (exit 1). usage-meter (Codex): 0,01 h IA y 1 min de reloj · 2026-12-10.

**Evidencia GREEN del fix1 (2026-12-10)**

- I1. Cada credencial consulta su propio `tools/list`. Un 401 de lectura degrada solo lectura si la clave de escritura está sana. Las tres regresiones del fix1 devolvieron `3 passed in 2.41s` (exit 0).
- `test_kairos_salud.py` devolvió `66 passed in 1.33s`. `test_backends_init.py` y `test_knowledge_sync.py` devolvieron `64 passed in 10.92s`. Ambos lotes salieron con código 0.
- `usage-meter` persistió `win-175512f9bd9647c8a251ab2d79812a02` con 0,08 h IA y 5 min de reloj, cobertura completa y atribución por sesión. La ventana se solapa con T-07 y se contabiliza una vez. T-06 quedó `en-revision`.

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

**Evidencia GREEN (2026-12-10)**

- `test_kairos_lectura.py` devolvió `14 passed in 13.83s`. `test_knowledge_router_multi.py` devolvió `6 passed in 3.56s`. Ambos salieron con código 0.
- `test_knowledge_router_read.py`, `test_knowledge_router.py`, `test_knowledge_find.py`, `test_knowledge_approved_retrieval.py` y `test_nucleo_sin_backend_concreto.py` devolvieron `204 passed, 1 skipped in 120.81s` (exit 0). Windows omitió el caso que requiere crear un enlace simbólico.
- `test_kairos_salud.py`, `test_backends_init.py`, los tres `test_mcp_client*.py` y `test_hook_network_egress.py` devolvieron `270 passed in 71.49s` (exit 0). La conservación de párrafos y la estimación de tokens devolvieron `56 passed in 116.51s` (exit 0).
- Ocho casos con un solo backend coincidieron con `a6823c2` byte a byte en stdout y stderr, con el mismo código de salida. El proceso de la sonda terminó en 0,75 s con ocho hilos bloqueados y un plazo de 350 ms. La sonda de `--contexto` llamó a `context` con la clave de lectura y conservó el acierto parcial marcado como dato no confiable.
- Interop verificó 84 ficheros al día y `lint_plugin.py` devolvió 0 errores y 16 avisos previos. `scope-check.py --base HEAD` pasó. La base histórica `1436aaa` sigue marcando 33 ficheros y cuatro criterios anteriores a GREEN.
- `usage-meter` persistió `win-66ba7ee324764964b9c3a3da118ada61` con atribución por sesión y cobertura completa. Midió 13 min de reloj y 0,14 h IA para GREEN. T-07 quedó `en-revision`.


RED: `tests/test_knowledge_router_multi.py::test_deduplica_por_id_y_version_con_procedencia_por_version y ::test_ocho_backends_bloqueados_no_impiden_responder_al_noveno (fix1, m1 y m2)` falló con 2 AssertionError: m1 devolvió solo v1 con a, b y c, en vez de v1 con a y v2 con b y c. m2 cayó a local sin el acierto del noveno backend. Pytest: 2 failed in 2.10s (exit 1). usage-meter (Codex): 0,01 h IA y 1 min de reloj · 2026-12-10.

**Evidencia GREEN del fix1 (2026-12-10)**

- m1 y m2. El router conserva cada versión con su procedencia y lanza un hilo por backend bajo el plazo común. El noveno backend entrega su acierto con los otros ocho bloqueados.
- `test_kairos_lectura.py` devolvió `14 passed in 10.13s`. `test_knowledge_router_multi.py` devolvió `8 passed in 3.05s`. Ambos salieron con código 0.
- `test_knowledge_router_read.py`, `test_knowledge_router.py`, `test_knowledge_find.py`, `test_knowledge_approved_retrieval.py` y `test_nucleo_sin_backend_concreto.py` devolvieron `204 passed, 1 skipped in 89.52s` (exit 0). Windows omitió el caso que requiere crear un enlace simbólico.
- `test_kairos_it_harness.py`, `test_mcp_fixture_backend.py` y `test_hook_network_egress.py` devolvieron `106 passed in 81.86s` (exit 0). La conservación de párrafos y estimación de tokens devolvieron `56 passed in 21.09s` (exit 0).
- La salida con un solo backend coincidió byte a byte en stdout y stderr frente a `f01eb9c`, con el mismo código de salida, en 12 casos de CLI. La sonda cubrió aciertos de distintas versiones, respuesta parcial, fallo, respuesta vacía, falta de permiso y plazo agotado, en texto y JSON.
- Interop verificó 84 ficheros al día y `lint_plugin.py` devolvió 0 errores y 16 avisos previos. El alcance del fix1 pasó contra `HEAD`. La base histórica `1436aaa` sigue señalando 33 ficheros fuera de alcance y cuatro criterios modificados antes de GREEN.
- `usage-meter` persistió `win-4520f1ab91b64c7fadb9ae1dc0f0af3e` y dejó T-07 `en-revision`. La evidencia de T-06 recoge la medición compartida.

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

**Evidencia GREEN (2026-12-10)**

- `python -m pytest -q skills/knowledge-services/scripts/test_mcp_fixture_backend.py` devolvió `2 passed in 4.14s` (exit 0) tras consolidar el adaptador.
- Nombre del plan corregido a `mcp_fixture.py` según la convención de `backends/__init__.py`, que normaliza el guion de `type: "mcp-fixture"` a un guion bajo. El fichero contiene el adaptador completo.
- `git diff --stat master -- skills/knowledge-services/scripts/knowledge-sync.py skills/knowledge-services/backends/__init__.py` salió vacío (exit 0). También salió vacío contra la base `1436aaa`. Contra el commit RED `45aa9e9`, el diff de esos dos archivos y `agent-kits/shared/mcp-client.py` salió vacío (exit 0).
- `test_nucleo_sin_backend_concreto.py`, `test_backends_init.py` y `test_retired_backends_absent.py` devolvieron `15 passed in 33.10s` (exit 0).
- `export-interop.py --check` devolvió `84 ficheros al día` (exit 0). `lint_plugin.py` devolvió `0 errores · 16 avisos` previos (exit 0).
- `scope-check.py --base 45aa9e9` devolvió 0 archivos fuera de alcance (exit 0). Con `--base 1436aaa` volvió a señalar los 33 archivos y cuatro criterios anteriores a T-08 (exit 1).
- `usage-meter` persistió `win-3563274d883d4cae89c976251306c6f5` con cobertura completa y atribución por sesión. Midió 0,07 h IA y 5 min de reloj para GREEN.
- `usage-meter` midió 0,02 h IA y 3 min de reloj para el ajuste (`win-19d3c4c92bbc4288b0a36672595b55b2`).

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

**Evidencia GREEN (2026-12-10)**

- `python tests/integration/kairos-it.py --fase lectura` sin variables devolvió `kairos-it: OMITIDO (faltan KAIROS_IT_*)` (exit 0).
- `python -m pytest -q tests/test_kairos_it_harness.py` devolvió `13 passed in 38.10s` (exit 0). Con el servidor falso se observó `kairos-it: OK 5 comprobaciones` (exit 0) y `kairos-it: FALLO lectura: La consulta MCP falló (tool_error, fallo)` (exit 1). La suite verificó la privacidad y la limpieza de claves, el nonce y el estado de `.claude/`.
- Se comprobó `capture_mode=off` en lectura con el servidor falso. El rechazo en fases que escriben eventos se verificará en T-20.
- `python -m pytest -q tests/test_hook_network_egress.py` devolvió `91 passed in 124.00s (0:02:03)` (exit 0). Con DNS y conexiones interceptados, un destino público solo llegó al intento de conexión por HTTPS con `KAIROS_IT_ALLOW_REMOTE=1`.
- `lint_plugin.py` devolvió `0 errores · 16 avisos` previos (exit 0). `scope-check.py` devolvió 0 archivos fuera de alcance con base `ad0347e` (exit 0). Con base `1436aaa` señaló 33 archivos ajenos a esta pasada (exit 1).
- `usage-meter` persistió `win-4ca1a9a8508e4d3c93b475362ef538b7` con cobertura completa y atribución por sesión. Midió 0,05 h IA y 5 min de reloj para GREEN.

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

**Evidencia GREEN (2026-12-10)**

- Pytest de configuración, carga y neutralidad declarado en Verificación (Windows) → `32 passed, 1 skipped in 2.82s` (exit 0). Pasan los tres casos de ACL. `test_kairos_config.py` en Ubuntu (WSL) → `11 passed, 3 skipped in 9.39s` (exit 0). Pasa el caso POSIX y se omiten los tres de Windows.
- `python scripts/export-interop.py` → `84 ficheros escritos (codex + opencode)`. Con `--check` → `84 ficheros al día` (exit 0). El diff generado solo cambia las dos copias de `/setup`.
- `tests/test_export_interop.py`, `tests/test_lint_plugin.py`, conservación de párrafos, tamaño de skills, snapshot y contexto (Windows) → `247 passed, 2 skipped in 158.94s` (exit 0). Interop, linter y snapshot en Ubuntu (WSL) → `156 passed in 142.44s` (exit 0), incluidas las dos pruebas de enlaces omitidas en Windows por falta de privilegio.
- `python scripts/lint_plugin.py` → `10 agentes · 0 errores · 16 avisos` (exit 0). Los 16 avisos ya existían.
- `test_kairos_salud.py`, `test_kairos_lectura.py` y `tests/test_hook_network_egress.py` → `171 passed in 103.04s` (exit 0).
- `scope-check.py --base HEAD` → 6 ficheros en alcance, 0 fuera y 0 criterios alterados (exit 0). La comparación histórica `--base 1436aaa` sigue en exit 1 por 33 ficheros fuera de alcance y cuatro criterios modificados en commits previos.
- En el paso 5-sexies se reemplaza la afirmación de que el plugin no incluye adaptadores por la configuración por `type`. La plantilla y `id_prefix` se guardan tras validar cuando se activa un backend. El aviso de grupo usa el estado local y `/doctor` concentra la comprobación en vivo.
- `usage-meter` registró `win-7b9cbb4dab5f468493a8a570c5b73b0a` con cobertura completa y atribución por sesión. GREEN registró 0,14 h IA y 10 min de reloj.

RED: `python -m pytest -q --tb=short skills/knowledge-services/scripts/test_kairos_config.py skills/knowledge-services/scripts/test_backend_config.py -k fix1` falló con 12 AssertionError (fix1). I1: 7 ACE simuladas y 1 ACL real con icacls conservaron acceso para SID ajenos a la lista blanca. I2: faltó el contrato opcional en ambos documentos. m1: la clave con más de un enlace obtuvo exit 0. m2: faltó --consultar-servidor junto a --avisos-grupo en /setup. Pytest: 12 failed, 3 passed, 20 deselected in 2.94s (exit 1). usage-meter (Codex) midió la pasada conjunta T-10/T-11 en 0,03 h IA y 3 min de reloj · 2026-12-10.

**Evidencia GREEN fix1 (2026-12-10)**

- I1 y m1 ✓ La DACL permite lectura, `WRITE_DAC` y `WRITE_OWNER` solo al propietario, SYSTEM y Administrators. La validación también rechaza `st_nlink > 1`. Las pruebas de salud y lectura comparten la preparación de claves ficticias privadas con las pruebas de configuración. Antes del ajuste a las fixtures, 21 casos fallaron porque las claves heredaban permisos ajenos a la lista blanca.
- I2 ✓ `backends/README.md` y `docs/agents/CONTRACTS.md` documentan el esquema de `campos_config()` y la entrada, salida y efectos de `validar_config(cfg, raiz)`.
- m2 ✓ El párrafo del aviso de grupo y la instrucción para las demás capacidades de 5-sexies amplían el reemplazo registrado en el GREEN anterior. Recuperan `--consultar-servidor` con autorización explícita y destino loopback, y la indicación de evitar el descubrimiento de red. La consulta en vivo selecciona el backend autorizado con `--backend <id>`.
- Pytest de los seis puntos de fix1 → `17 passed, 266 deselected in 9.39s`. Verificación de configuración, carga y neutralidad junto con `test_kairos_doctor.py` tras ajustar las fixtures → `62 passed, 1 skipped in 13.31s`. En Ubuntu, `test_kairos_config.py` y el caso POSIX de `/doctor` → `23 passed, 4 skipped in 17.23s`. Windows ejecutó los cuatro casos de ACL real y Ubuntu ejecutó los dos casos POSIX omitidos en Windows.
- `python scripts/export-interop.py` → `84 ficheros escritos (codex + opencode)`. El diff de interop contiene las dos copias de `/setup`. `--check` → `84 ficheros al día` (exit 0). `test_export_interop.py`, `test_lint_plugin.py`, contexto, snapshot, conservación de párrafos, tamaño de skills y eficiencia → `262 passed, 2 skipped in 119.65s`. Se confirmaron los casos de enlaces omitidos en Windows en Ubuntu → `4 passed in 8.56s`.
- `python scripts/lint_plugin.py` → `10 agentes · 0 errores · 16 avisos` previos. `evals/check.py` → `228 casos · 0 errores`. `scope-check.py --base HEAD` → exit 0. La base histórica `1436aaa` devuelve exit 1 por los 33 ficheros y cuatro criterios de commits anteriores.
- `usage-meter` (Codex) registró 0,17 h IA y 11 min de reloj para la pasada conjunta, con cobertura parcial y atribución por proyecto. Ventana `win-bd79042dd58b488dbacc4f5faf2e0277`.


RED: `skills/knowledge-services/scripts/test_kairos_config.py y test_backend_config.py (-k fix2)` falló con AssertionError en I3 (mkdir y mkdtemp: read_key_file rechazado, 1 == 0), m7 (FILE_WRITE_DATA, FILE_APPEND_DATA, GENERIC_WRITE y DELETE para otro SID: True is False) y m8 (la CLI entrega . y hijo/.. sin resolver y ambos contratos omiten la garantía). Windows, Python 3.13: 10 failed, 35 deselected in 19.62s (exit 1) · 2026-12-10.

**Evidencia GREEN fix2 (2026-12-10)**

- I3 y m7 ✓ La DACL acepta `OWNER RIGHTS` (`S-1-3-4`) y rechaza escrituras de datos o atributos, anexado y borrado concedidos a un SID ajeno a la lista blanca. `escribir_clave_privada` usa `os.mkdir(0o700)` en Windows con Python 3.13 o posterior y conserva `icacls` en versiones anteriores. Las concesiones de lectura para terceros se prueban con ACL reales. La ruta con `..` sigue apuntando a una clave privada existente.
- m8 ✓ La CLI genérica resuelve `--root` y exige un directorio existente antes de invocar el adaptador. Los párrafos de `backends/README.md` y `docs/agents/CONTRACTS.md` precisan que se pasa un `Path` absoluto y resuelto para que los adaptadores puedan comparar rutas con la raíz canónica.
- Regresiones `-k fix2` → `10 passed, 35 deselected in 0.50s`. Verificación de configuración, carga y neutralidad en Windows → `59 passed, 1 skipped in 2.36s`. Ubuntu (WSL), configuración y caso POSIX de `/doctor` → `40 passed, 6 skipped in 15.24s`.
- `test_export_interop.py` y `test_lint_plugin.py` → `121 passed, 1 skipped in 52.49s`. Conservación de párrafos, tamaño, contexto y cifras publicadas → `155 passed in 82.29s`. Snapshot de fuentes y presupuesto de contexto → `48 passed, 1 skipped in 7.56s`. Los casos de enlaces omitidos en Windows pasaron en WSL (`3 passed in 6.49s` para interop y `1 passed in 5.79s` para snapshot).
- `export-interop.py --check` → `84 ficheros al día`. `lint_plugin.py` → `10 agentes · 0 errores · 16 avisos` previos. `evals/check.py` → `228 casos · 0 errores`. `scope-check.py --base HEAD` → exit 0. La base histórica `1436aaa` conserva 33 ficheros fuera de alcance y cuatro criterios modificados en commits previos (exit 1).
- `usage-meter` (Codex) registró 0,11 h IA y 12 min de reloj, con cobertura completa y atribución por sesión (`win-345c6d20094243efbf6a99e3984288a1`). Incluye la verificación de T-11 y deja T-10 `en-revision`.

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
- [x] 401 → remedio único «clave caducada, revocada o rotada: crea o rota la clave y actualiza el fichero», sin distinguir causas; `Resource not found` de proyecto → «el proyecto no es visible para esta clave: no existe, su propietario perdió el acceso o no está en los `project_ids` de la clave» (las tres causas; validación kairos 2026-12-09, A2, `store_auth.py:79-95`); `Operation not permitted` → «el permiso efectivo es la intersección de los scopes de la clave con los permisos actuales de su propietario; falta `<scope>`».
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

**Evidencia GREEN (2026-12-10)**

- Verificación principal (`test_kairos_doctor.py`, `test_doctor.py`, `test_capabilities.py` y `test_doctor_notes_in_docs.py`) → `280 passed, 1 skipped in 242.51s` (exit 0).
- `tests/test_hook_network_egress.py` junto a `test_kairos_salud.py`, `test_kairos_config.py`, `test_kairos_lectura.py` y `test_nucleo_sin_backend_concreto.py` → `193 passed, 1 skipped in 112.80s` (exit 0). Tras normalizar los literales del adaptador, la repetición de sus pruebas, neutralidad y notas dio `117 passed, 1 skipped in 32.10s` (exit 0). Se omite la prueba de permisos POSIX en Windows.
- Contexto, snapshot, linter, conservación de párrafos, tamaño de skills y cifras publicadas → `159 passed, 1 skipped in 78.82s` (exit 0). La prueba de enlaces simbólicos requiere privilegio en Windows.
- `python scripts/export-interop.py --check` → `84 ficheros al día`. `python scripts/lint_plugin.py` → `10 agentes · 0 errores · 16 avisos` previos. Ambos con exit 0.
- La lista se lee dentro de la sonda de `_linea_capacidad_backend`. El acumulador de `_linea_capacidad` requiere una línea adicional para aplanar las filas de varios backends. La prueba en memoria con dos backends generó cuatro filas y cero llamadas a `verify()`. El registro declara desactivada la memoria externa cuando faltan backends activos.
- La referencia ES/EN sustituye la descripción de una fila agregada fija por el contrato de `health.capacidades` y conserva la ruta de comprobación de adaptadores externos. Los espejos de eficiencia recogen los 10.734 caracteres de la referencia.
- M8 depende de T-13. El manifiesto de la sonda no trae la antigüedad de los registros de la cola y el motor de entrega aún no expone ese estado.
- `usage-meter` (Codex) registró `win-00207e40fa1c44ab9333c0d4c9559658` con cobertura completa y atribución por sesión. GREEN registró 0,15 h IA y 11 min de reloj.
- `scope-check.py --base HEAD` abarca los 10 archivos de la pasada. La base histórica `1436aaa` conserva los 33 archivos ajenos y los cuatro criterios modificados en commits anteriores. `ledger-lint.py` dio 0 incoherencias con el aviso de tamaño ya presente.

RED: `python -m pytest -q --tb=short agent-kits/shared/test_doctor.py -k fix1` falló con 2 AssertionError (fix1). m3: falta la fila de aviso de cola con estado pendiente. m4: el detalle de la excepción de health conserva controles y texto más allá del recorte. Pytest: 2 failed, 246 deselected in 1.79s (exit 1). Medición conjunta con T-10 · 2026-12-10.

**Evidencia GREEN fix1 (2026-12-10)**

- m3 y m4 ✓ Una capacidad con nombre y estado desconocido aparece como aviso con su estado y un remedio. La excepción de `health()` conserva el tipo y pasa su mensaje por `_sanear_detalle`. La descripción de `health.capacidades` del GREEN anterior se amplía en el contrato y las referencias ES/EN para explicar el aviso. La referencia ES mide 10.792 caracteres, cifra recogida en los dos documentos de eficiencia.
- Verificación principal (`test_kairos_doctor.py`, `test_doctor.py`, `test_capabilities.py` y `test_doctor_notes_in_docs.py`) → `282 passed, 1 skipped in 186.95s`. El caso del bit ejecutable pasó en Ubuntu (véase T-10). `test_kairos_doctor.py` también pasó en la repetición con las claves ficticias privadas.
- `test_hook_network_egress.py`, `test_kairos_salud.py`, `test_kairos_lectura.py` y `test_kairos_it_harness.py` → `184 passed in 101.45s`. Las cifras publicadas (`test_outbox_red_line_and_published_figures.py`) → `7 passed in 9.21s`.
- `usage-meter` (Codex), ventana `win-5d59b7c35ca746a1b00a49add3c646d9`. Registra la misma pasada conjunta de 0,17 h IA y 11 min de reloj, con cobertura parcial y atribución por proyecto.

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
- [x] M6 (ampliada por la validación kairos 2026-12-09, A4): un 429 o `retry_after`, al enviar **o** al consultar el estado, para **todo** el drenaje de esa credencial (tasa y cuota son por clave); un `transitorio` al consultar también; `ceder_paso` con el plazo, sin tocar intentos ni ir a dead-letter.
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

**Evidencia GREEN (2026-12-10)**

- `test_delivery.py` devolvió `32 passed in 6.17s`. Los topes cuentan registros reclamados y llamadas, y comprueban el plazo antes de consultar, enviar o reconciliar. Si se agota el presupuesto después de un conflicto, se conserva la conciliación pendiente para el próximo drenaje.
- `test_outbox.py`, `test_outbox_red_line_and_published_figures.py` y `test_knowledge_sync_replay.py` devolvieron `75 passed, 2 skipped in 9.32s`. Windows omitió una prueba de enlaces simbólicos y otra de permisos POSIX. El `git diff --stat master` de `outbox.py` y `knowledge-sync.py` salió vacío.
- `test_backends_init.py`, `test_nucleo_sin_backend_concreto.py` y `test_retired_backends_absent.py` devolvieron `23 passed in 3.36s`. `test_hook_network_egress.py` devolvió `91 passed in 47.85s`. Las pruebas de conservación de prosa y tamaño devolvieron `78 passed in 9.12s`.
- `export-interop.py --check` confirmó 84 ficheros al día. `lint_plugin.py` devolvió 0 errores y los 16 avisos previos. `evals/check.py` devolvió 228 casos y 0 errores. `scope-check.py --base HEAD` devolvió 0 archivos fuera de alcance. Con base `1436aaa` siguen los 33 archivos y cuatro criterios de commits anteriores (exit 1).
- `usage-meter` registró 0,10 h de IA y 7 min de reloj para GREEN, con cobertura completa y atribución por sesión (`win-478d48f836b54226a57cb33037ae89d7`).

RED: `python -m pytest -q --tb=short skills/knowledge-services/scripts/test_delivery.py -k "fix1 or m6_para_toda or a4_cuota_detiene"` falló con 8 AssertionError (fix1, I2, m1 y m3). I2 reclamó 0 sobres en dos drenajes de 5 s con 2.000 sobres y reloj simulado (sonda real, 0 registros en 5,032 s). m1 guardó 50.027 caracteres con controles donde se esperaban 400 saneados. m3 dejó el aplazamiento en el sobre y la segunda credencial hizo 0 llamadas tras un 429 o una cuota. Pytest devolvió 8 failed, 2 passed, 27 deselected in 14.20s (exit 1). usage-meter (Codex) midió la pasada conjunta T-12/T-13 en 0,09 h IA y 8 min de reloj · 2026-12-10.

**Evidencia GREEN fix1 (2026-12-10)**

- I2. El tope de lectura de sobres nuevos va de 32 a 256 por drenaje según `max_registros`. El motor reserva parte del plazo para entregar y el índice local conserva el trabajo entre drenajes. Mientras quede algún sobre por clasificar solo permite reclamar la versión 1 de un grupo. Con 70 sobres y una v2 detrás de una v3 del mismo grupo, la sonda reclamó `[0, 0, 1]` y eligió v2. Con 63 sobres en backoff y uno elegible, el cursor dio `[0, 1]`.
- Sonda en Windows con 2.000 sobres, 2.000 grupos, 5 s, un registro y dos llamadas por drenaje. El primer drenaje entregó 1 registro en **1,825 s** y el segundo entregó 1 en **1,708 s**. Cada vuelta abrió 32 cuerpos para el índice, hizo 2 llamadas al consumidor y registró 2 `os.listdir` en la reclamación. En RED se entregaron 0 registros en 5,032 s.
- La inspección de nombres y metadatos se corta por tiempo. `outbox.reclamar(clave=…)` aún enumera `processing/` y `outbox/` al reclamar. Eliminar esas dos enumeraciones exigiría cambiar esa primitiva en `outbox.py`. El comando `git diff --stat master -- agent-kits/shared/outbox.py skills/knowledge-services/scripts/knowledge-sync.py` devolvió salida vacía (exit 0).
- m1 y m3. La causa persistida sustituye secuencias ANSI y controles Unicode por espacios y se corta a 400 caracteres. El plazo del 429 y el de cuota viven por credencial. La cuota permite conciliar y los sobres cedidos conservan el contador de intentos.
- `python -m pytest -q skills/knowledge-services/scripts/test_delivery.py` → `37 passed in 31.14s` (exit 0). `python -m pytest -q agent-kits/shared/test_outbox.py tests/test_outbox_red_line_and_published_figures.py skills/knowledge-services/scripts/test_knowledge_sync_replay.py` → `75 passed, 2 skipped in 19.77s` (exit 0).
- `usage-meter` midió el GREEN conjunto de T-12 y T-13 en **0,19 h IA y 14 min de reloj**, con cobertura completa y atribución por sesión (`win-0949a770958946af86800d9300b0f517`).

RED: `skills/knowledge-services/scripts/test_delivery.py::test_fix2_m7_drena_la_version_elegible_mas_antigua_con_entrada_sostenida` falló con AssertionError (fix2, m7). Tras 4 drenajes con 33 altas por drenaje, la v2 elegible seguía pendiente aunque se confirmaron 3 v1 más nuevas. La v2 bloqueada por una v1 pendiente no se reclamó (control M1). Lote RED conjunto: 4 failed, 74 deselected in 8.01s (exit 1). usage-meter (Codex) midió la pasada conjunta T-12/T-13 en 0,06 h IA y 4 min de reloj · 2026-12-10.

**Evidencia GREEN fix2 (2026-12-10)**

- m7. El índice SQLite de `.delivery` registra el grupo y la versión al encolar. El drenaje combina esos metadatos con el recorrido acotado de los sobres anteriores. Si quedan sobres sin clasificar conserva el filtro de primera versión de M1.
- `sonda_hot.py` con 100 sobres iniciales, 40 altas por vuelta y hasta 8 registros por drenaje → v2 enviada en la vuelta `[0]`, tras **1 drenaje**, con **9 envíos** en total y **133 pendientes**. El RED comprueba además que la v2 con una v1 pendiente nunca se reclama.
- `python -m pytest -q skills/knowledge-services/scripts/test_delivery.py` → `38 passed in 37.71s` (exit 0).
- `python -m pytest -q agent-kits/shared/test_outbox.py tests/test_outbox_red_line_and_published_figures.py skills/knowledge-services/scripts/test_knowledge_sync_replay.py` → `75 passed, 2 skipped in 11.52s` (exit 0). `git diff --stat master -- agent-kits/shared/outbox.py skills/knowledge-services/scripts/knowledge-sync.py` → salida vacía (exit 0).
- `usage-meter` (Codex) → `0,11 h IA`, `11 min` de reloj, con cobertura completa y atribución por sesión (`win-7d7f4c3a023c4a0fb03e0b54fca11e74`). La ventana se solapa con la de T-13.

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

**Evidencia GREEN (2026-12-10)**

- `python -m pytest -q skills/knowledge-services/scripts/test_delivery_acceso.py skills/knowledge-services/scripts/test_delivery.py` → `42 passed in 10.55s` (exit 0).
- Regresión con `test_kairos_doctor`, `test_kairos_salud`, `test_kairos_config`, `agent-kits/shared/test_doctor.py`, `test_nucleo_sin_backend_concreto`, `test_backends_init` y `tests/test_hook_network_egress.py` → `466 passed, 2 skipped in 276.93s` (exit 0). Los dos casos omitidos requieren permisos POSIX o el bit ejecutable. La repetición de `test_kairos_doctor` dio `14 passed in 2.58s`.
- El motor expone `estado()` con un umbral de 24 h por defecto. `/doctor` consume ese estado local y conserva las mismas peticiones de la sonda. T-20 integra el estado en la CLI episódica.
- `lint_plugin.py` → 0 errores, 16 avisos previos. `export-interop.py --check` → 84 ficheros al día. `scope-check.py --base HEAD` → 0 ficheros fuera de alcance y 0 criterios alterados. Con la base histórica `1436aaa`, informa de 33 ficheros fuera de alcance y 4 criterios modificados en commits previos al GREEN.
- `usage-meter` (Codex) registró 0,15 h IA y 9 min de reloj, con cobertura completa y atribución por sesión (`win-661e532589a646acb31a42e868ef67c3`).

RED: `python -m pytest -q --tb=short skills/knowledge-services/scripts/test_delivery_acceso.py skills/knowledge-services/scripts/test_kairos_doctor.py -k "fix1 or persiste_el_hash or marca-legible"` falló con 14 AssertionError (fix1, I1, I3, m2 y m4). I1 omitió la sonda de acceso y su clasificación 401/configuración. I3 leyó 2.000 marcas, falló ante marcas corruptas y health consumió 1,25 s simulados de un plazo de 1 s (la sonda real de estado tardó 82,435 s). m2 guardó literal el valor hexadecimal de 64 caracteres. m4 conservó el permiso de lectura de Everyone en la DACL real de .delivery. Pytest devolvió 14 failed, 1 passed, 22 deselected in 14.97s (exit 1). Medición conjunta con T-12 · 2026-12-10.

**Evidencia GREEN fix1 (2026-12-10)**

- I1. El consumidor puede ofrecer `probar_acceso(cfg)`. Consume una llamada y su éxito confirma acceso para esa huella y ese proyecto durante el drenaje. Un 401 o un fallo de configuración retiene el sobre. Una sonda y seis llamadas de entrega bastaron para los tres registros de un proyecto nuevo.
- I3. El estado inspecciona hasta 256 entradas en 0,25 s de presupuesto y usa el tiempo que quede de `health()` si es menor. Cuenta las marcas ilegibles y señala la inspección parcial. La sonda con **2.000 marcas** leyó **3** y confirmó un pendiente de **90.008 s** en **0,269 s**, incluida la última lectura que ya estaba en curso. En RED recorrió las 2.000 en 82,435 s.
- m2 y m4. Toda marca de credencial nueva usa SHA-256, incluso si el valor recibido ya tiene forma hexadecimal de 64 caracteres. Al encontrar una marca histórica de la credencial actual, el motor la migra antes de decidir el bloqueo. `.delivery` corrige sus permisos también si ya existía. La prueba Windows verificó la retirada de Everyone en la DACL real.
- `python -m pytest -q skills/knowledge-services/scripts/test_delivery_acceso.py skills/knowledge-services/scripts/test_delivery.py` → `58 passed in 27.74s` (exit 0). `test_kairos_doctor.py` → `16 passed in 2.57s` (exit 0).
- La repetición conjunta de `test_delivery.py`, `test_delivery_acceso.py` y `test_kairos_doctor.py` sobre el código final dio `74 passed in 67.83s` (exit 0).
- `test_kairos_salud.py`, `agent-kits/shared/test_doctor.py`, `test_nucleo_sin_backend_concreto.py`, `test_backends_init.py` y `tests/test_hook_network_egress.py` → `421 passed, 1 skipped in 376.82s` (exit 0).
- Las pruebas de conservación de prosa y de tamaño dieron `93 passed in 52.87s`. `lint_plugin.py` dio 0 errores y los 16 avisos previos. `export-interop.py --check` confirmó 84 ficheros al día y `evals/check.py` dio 228 casos sin errores. `scope-check.py --base HEAD` salió con 0 archivos fuera de alcance. Con base `1436aaa` conserva los 33 ficheros y cuatro criterios modificados en commits previos.

RED: `skills/knowledge-services/scripts/test_delivery_acceso.py::test_fix2_i4_estado_encuentra_el_pendiente_mas_antiguo_con_pocas_entradas y skills/knowledge-services/scripts/test_kairos_doctor.py::test_fix2_m6_health_informa_de_la_entrega_si_las_sondas_agotan_el_plazo` falló con 3 AssertionError (fix2, I4 y m6). I4 recorrió 43 entradas con un tope de prueba de 8 tanto al consultar tras recargar como tras simular una caída entre completar y limpiar la marca. m6 devolvió 0 filas de entrega al agotarse el plazo de 1 s (se esperaba 1). Lote RED conjunto: 4 failed, 74 deselected in 8.01s (exit 1). Medición conjunta con T-12 · 2026-12-10.

**Evidencia GREEN fix2 (2026-12-10)**

- I4. El motor indexa la fecha del primer resultado `pendiente`. La consulta busca por fecha y verifica que el sobre siga activo. El RED cubre la recarga y la caída tras completar el sobre, y obtiene la antigüedad esperada con un máximo de 8 entradas del directorio en ambos casos.
- `sonda_m8.py` con 2.000 marcas `.pendiente` escritas directamente en el formato anterior → tres consultas parciales con antigüedad `None`. Leen **11, 17 y 19** marcas en **0,260, 0,263 y 0,264 s**. La inspección del formato anterior sigue acotada y puede omitir la marca más antigua hasta que el drenaje vuelva a conciliarla e indexarla.
- Control de M8 con **42 pendientes registrados mediante el motor** → tras recargar, las tres consultas devuelven **200.000 s**, `parcial: False` y **0 lecturas de marcas** en **0,081, 0,007 y 0,007 s**.
- `sonda_fila.py` → **1 fila de entrega degradada** con un pendiente de al menos **55 h** con plazo disponible, y **1 fila de entrega degradada** con «Estado local de entrega sin comprobar: plazo agotado» al vencerse el plazo. El test m6 comprueba también el plazo total de 1 s.
- `python -m pytest -q skills/knowledge-services/scripts/test_delivery_acceso.py skills/knowledge-services/scripts/test_delivery.py` → `61 passed in 59.41s` (exit 0). Con `test_kairos_doctor.py` incluido → `78 passed in 70.77s` (exit 0).
- `python -m pytest -q skills/knowledge-services/scripts/test_kairos_salud.py agent-kits/shared/test_doctor.py skills/knowledge-services/scripts/test_nucleo_sin_backend_concreto.py tests/test_hook_network_egress.py` → `414 passed, 1 skipped in 392.86s` (exit 0).
- `lint_plugin.py` → `0 errores · 16 avisos` previos. `export-interop.py --check` → 84 ficheros al día. `scope-check.py --base HEAD` → 0 ficheros fuera de alcance. Con base `1436aaa`, siguen los 33 ficheros y cuatro criterios modificados en commits previos.
- `usage-meter` (Codex) → `0,10 h IA`, `11 min` de reloj, con cobertura completa y atribución por sesión (`win-56f99362ad1644e4b844ccd900e337c0`). La ventana se solapa con la de T-12.

---

## Fase 6 — Publicación documental

**Estado**: en-progreso · **Estimado**: 12,12h IA (10,1h base: implementación 3,4 · revisión 3 intentos 2,0 · corrección 4,7) · **Real**: — · **Coste est.**: 1.449 € · **Tokens est.**: 8,69M · **Lentes**: A + B + **C** (red, secretos, estado durable)

### T-27 — Mantenimiento: oráculo de privacidad al día con el T-42 cerrado de Kairos

- **Descripción**: la revisión de la Fase 3 (intento 1, m4) vio que Kairos cambió con T-42 fix2 (6506afd, ed603c6, d549dac) y después con fix3 su presupuesto de reescaneo: ahora es por cadena y cuenta las claves. Con el oráculo de 83a2374, el cliente acepta un JSON que el servidor nuevo rechaza con «Serialized privacy input exceeds its scan budget». Esta tarea, que va antes de la primera publicación (Fase 6) y se hace cuando Kairos cierre T-42, vendoriza el `privacy.py` de esa versión (commit y los dos sha256 en la ficha), adapta `_validar_reescaneo` al presupuesto nuevo y añade a `errores.json` la regla del mensaje nuevo. También contrasta el caso de un JSON demasiado profundo para `json.loads` (`RecursionError`).
- **Changelog**: La redacción local vuelve a coincidir con el comprobador de privacidad vigente de Kairos y el plugin reconoce su nuevo mensaje de rechazo.
- **Estado**: borrador
- **Tipo**: backend
- **Tiempo IA (ejec.)**: est. 0,6h · real —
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
- **Archivos**: `agent-kits/shared/fixtures/privacy-oracle-copy.py`, `agent-kits/shared/fixtures/redaction-server-copy.json`, `agent-kits/shared/redact.py`, `agent-kits/shared/test_redact_para.py`, `skills/knowledge-services/backends/kairos_assets/errores.json`, `skills/knowledge-services/scripts/test_kairos_salud.py`, `skills/knowledge-services/scripts/test_kairos_config.py` (nota de la revisión de la Fase 4, intento 3: los casos `interior` y `enlace` de `test_rechaza_rutas_de_clave` deben crear la clave con ACL privada para aislar la comprobación de rutas)
- **Verificación**:
  - `python -m pytest -q -n 2 agent-kits/shared/test_redact_para.py agent-kits/shared/test_redact.py tests/test_copias_declaradas.py tests/test_redact_corpus_de_no_regresion_y_coste_lineal.py skills/knowledge-services/scripts/test_kairos_salud.py` → verde
  - `KAIROS_REPO_DIR=<knowledge-graphs con T-42 cerrado> python tests/integration/privacy-oracle-drift.py` → `OK`

**Criterios de aceptación**
- [ ] (fix3 de T-48 de Kairos, 2026-12-10) La redacción local cubre como superconjunto: escalares planos multilínea, bloque tras contexto de entropía (`sig: |`), flags de línea de órdenes con nombre de secreto (`--password=`, `--api-key v`, `-D…password=`, `${X:-password=…}`), el valor sin comillas que acaba en espacio o en `; , ) } ]`, y la idempotencia. El contrato se lee como `kairos/redaction-cases/v2`.
- [ ] El oráculo vendorizado es el `privacy.py` del T-42 cerrado, con commit y los dos sha256 en la ficha.
- [ ] La sonda `{"nota": <JSON en 5 capas>, "relleno": "x"*20000}` y los casos del fuzz de superconjunto dan la misma decisión en local que en el oráculo (acepta o `RedaccionInvalida`), sin perder redacciones y con coste lineal.
- [ ] `errores.json` clasifica «Serialized privacy input exceeds its scan budget» con `re.fullmatch`, y un test lo cubre.
- [ ] (deuda del intento 6 de la Fase 6, Minor de D) Los nombres encadenados por CR no disparan el coste de la redacción YAML: 1 MiB de `k` + CR repetido tarda lo mismo que en a6183bb (≈ 1 s, hoy 33 s), con un test de coste que lo cubra (`scratchpad/km/rev/f13/cost3.py`; `agent-kits/shared/redact.py:503-505,721`).
- [ ] (fuera de lente en el intento 6 de la Fase 6) Las continuaciones de escalar plano `- password: abc` + línea sangrada, `password: abc` + línea en blanco + línea sangrada y `? password` + `: abc` + línea sangrada no dejan K a la vista (hoy el oráculo 4417ef8 acepta la salida, pero el superconjunto local debe redactarlas).
- [ ] (fase 9 de Kairos, T-50, 2026-12-10) Una clave de objeto con forma de secreto (prefijo de proveedor, JWT o `mp_`) se redacta en local antes de enviar, en `structured` y en cualquier objeto anidado, y nunca se manda una clave así: el servidor la rechaza con 422 `sensitive_source_requires_review`. Una clave que solo es un NOMBRE sensible (`password`) no se trata como secreto. El fuzz de superconjunto incluye claves con forma de secreto.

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
- Traspasado a T-16, que implementa `--check`: «la igualdad por `source_sha256` se declara parcial (solo `content`)».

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

**Estado**: en-progreso · **Estimado**: 11,4h IA (9,5h base: implementación 3,3 · revisión 3 intentos 2,0 · corrección 4,2) · **Real**: — · **Coste est.**: 1.385 € · **Tokens est.**: 8,17M · **Lentes**: A + B + **C** (red, secretos, estado durable)

### T-17 — Validador de esquemas por subconjunto y esquemas vendorizados

- **Descripción**: `agent-kits/shared/schema-subset.py` implementa solo las 11 palabras clave que usan `session-summary.v1` y `observation.v1` y **falla cerrado** ante cualquier otra; límites de 1.000 nodos y profundidad 8. Los dos esquemas y sus ejemplos se copian a `kairos_assets/` con origen y fecha.
- **Changelog**: Los resúmenes de sesión y los hitos se validan contra el esquema de Kairos antes de enviarse, sin dependencias externas.
- **Estado**: en-revision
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

**Evidencia** (GREEN · 2026-12-10)

- `python -m pytest -q agent-kits/shared/test_schema_subset.py` (exit 0).

  ```text
  .......................................................                  [100%]
  55 passed in 1.13s
  ```

- R-ADAPT comprobó el validador con el control existente de neutralidad. Las comprobaciones adicionales cubrieron el escape de JSON Pointer y la igualdad JSON de objetos, listas, números y booleanos en `uniqueItems`.
- `usage-meter` cerró la ventana `win-d2127b27f8a941ad83984c62fb0203e9` con 0,08 h IA y 15 min de reloj. La atribución conserva solo la sesión que abrió la ventana, por lo que la medición excluye la sesión GREEN.

### T-18 — Registro de hitos en `ledger-write.py` con ocurrencias

- **Descripción**: `ledger-write.py` añade una línea por transición de tarea a `docs/roadmap/<carpeta>/.ledger-write/hitos.jsonl` (carpeta ya ignorada por git), bajo el mismo cerrojo con el que escribe el ledger; cubre también `usage-meter close`. Si la escritura del registro falla, avisa con `ledger:` y nunca bloquea la transición.
- **Changelog**: Cada cambio de estado del ledger deja un registro local de hitos que permite contar reaperturas sin tocar `tasks.md`.
- **Estado**: en-revision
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

**Evidencia** (GREEN · 2026-12-10)

- `python -m pytest -q agent-kits/shared/test_ledger_write_hitos.py tests/test_ledger_write.py agent-kits/shared/test_roadmap_sync.py` (exit 0)

  ```text
  118 passed, 10 skipped in 223.51s (0:03:43)
  ```

- `python -m pytest -q tests/test_hook_network_egress.py` (exit 0)

  ```text
  91 passed in 210.33s (0:03:30)
  ```

- El índice reconstruible cuenta por tarea y estado. Una sonda verificó el uso del índice sin escanear el JSONL, el recuento exacto al reconstruirlo, la recuperación de una cola incompleta y una sola llamada a `write` ante una escritura corta. `git check-ignore -v` confirmó la regla `*` de `.ledger-write/.gitignore` para el registro y el índice.
- La suite de sincronización cubrió E66. Conservación de párrafos y estimación de tokens dieron `56 passed in 60.02s (0:01:00)`. `lint_plugin` dio 0 errores y 16 avisos previos. `scope-check --base f1446e1` dio exit 0. La base histórica `1436aaa` sigue señalando 36 ficheros y 5 criterios anteriores a esta pasada.
- `usage-meter close --runtime codex` cerró `win-15ccfa9570be458d86195f254a962fb6` con 0,04 h IA y 14 min de reloj, movió T-18 a `en-revision` y dejó su hito de ocurrencia 1. La cobertura fue parcial por relevo entre sesiones y la atribución solo incluye la sesión que abrió la ventana.

### T-19 — Episodios: resumen de sesión e hitos como eventos validados

- **Descripción**: construir los eventos episódicos en `kairos.py` (vía la función opcional nueva `capturar(episodios, cfg)`): un `remember` por sesión del journal (`event_type: summary`, `generate: false`, `validation_status: observed`, `session-summary.v1`) y uno por hito (tarea cerrada `note`+`change`; veredicto o decisión `note`+`decision`; retro `learning`+`discovery`) con `item_id` y `event_id` UUIDv5 que incluyen `project_id` y la ocurrencia, `version: 1`. Redacción (T-02) y validación local (T-17) antes de encolar.
- **Changelog**: Los resúmenes de sesión y los hitos del ledger se convierten en eventos validados y redactados, con una identidad estable por ocurrencia.
- **Estado**: en-progreso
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

**Notas**: decisiones de identidad en el diseño («Identidad de eventos» y «Fuente de los hitos»). (sesión kairos, 2026-12-10, fase 9) Las claves de `payload.structured` con forma de secreto dan 422 `sensitive_source_requires_review` (ver T-27). Si algún envío usa `fields` de trabajos (`work-state`, `team-work`), ningún par puede llevar un secreto (`{"password": "<secreto>"}`, `{"key": "<alta entropía>"}`): el servidor lo rechaza con 422 `invalid_agent_input`; la validación local de T-17 debe rechazarlo antes de encolar. La tabla de rutas que guardan texto está en `docs/operations.md` del repo de kairos. `capturar` es función OPCIONAL nueva del contrato: se documenta en `backends/README.md` en T-22.


RED: `skills/knowledge-services/scripts/test_kairos_episodios.py` falló con AssertionError en los 92 casos nuevos. La cola episódica está vacía y falta el fallo permanente para las entradas inválidas (por ejemplo, `/payload/structured/facts/0/evidence_quote`). Salida de la Verificación: `92 failed, 55 passed in 12.94s` (exit 1) · 2026-12-10.

- Los fixtures pasan episodios sintéticos a `capturar`. El journal identifica cada cierre de sesión con `id_entrada` y la comparación de UUIDv5 usa dos procesos. La recopilación de las fuentes queda en T-20.
- Medición RED omitida. `usage-meter` obtiene los tokens de las transcripciones reales, excluidas de esta pasada.

RED: `skills/knowledge-services/scripts/test_kairos_episodios.py::test_fix1_f7_f1_py310_valida_fecha_de_sesion_y_vigencia` falló con 6 AssertionError (F1). Con `fromisoformat` de Python 3.10 simulado, `Z` y las fracciones de 1, 2, 4 y 5 dígitos dieron fallos permanentes en `/occurred_at`, `/payload/facts/0/valid_from` o `/payload/facts/0/valid_until`. Pasaron las fracciones de 3 y 6 dígitos con `+02:00` y `-00:00` y los 9 rechazos de fechas inválidas con ruta. Selección `pytest -q --tb=line -k fix1_f7` en los tres ficheros de regresión → `10 failed, 11 passed, 163 deselected in 23.09s` (exit 1, todos los fallos por aserción). `usage-meter` en Codex midió 0,04 h de IA y 6 min de reloj para el RED conjunto de T-19 y T-20 · 2026-12-11.

**Evidencia** (GREEN · 2026-12-10)

- `python -m pytest -q skills/knowledge-services/scripts/test_kairos_episodios.py agent-kits/shared/test_schema_subset.py` (exit 0).

  ```text
  147 passed in 53.39s
  ```

- `python -m pytest -n 2 -q -m "not serie" skills/knowledge-services/scripts/ agent-kits/shared/test_redact*.py agent-kits/shared/test_schema_subset.py` (exit 1).

  ```text
  FAILED skills/knowledge-services/scripts/test_kairos_revocacion_check.py::test_ca09_check_identifica_el_desfase_y_el_remedio[ausente]
  FAILED skills/knowledge-services/scripts/test_kairos_revocacion_check.py::test_ca06_check_recupera_generacion_y_document_id_sin_estado_local[1]
  FAILED skills/knowledge-services/scripts/test_kairos_revocacion_check.py::test_fix1_fase6_retirar_un_aprobado_programa_su_revocacion[plan]
  3 failed, 1374 passed, 1 skipped in 700.99s (0:11:40)
  ```

- Las tres sincronizaciones documentales devolvieron código 0 y excedieron el límite de 5 s con 6,74 s, 5,95 s y 5,59 s. La regresión ya estaba en curso cuando se aplicó el ajuste de recorte. La verificación de T-19 de arriba se ejecutó completa después del ajuste.
- Los tres casos documentales en serie con la ruta temporal por defecto dieron `3 failed in 31.19s` por tiempo. En una copia aislada de `1402e50` dieron `3 passed in 62.97s (0:01:02)`. Sobre el GREEN, con `--basetemp` en una ruta corta y los mismos límites, dieron `3 passed in 7.47s`.
- Regresión completa sobre el GREEN con los mismos argumentos y `--basetemp` en una ruta corta (exit 1).

  ```text
  FAILED skills/knowledge-services/scripts/test_kairos_entrega_documental.py::test_ca04_sync_limita_la_espera_de_un_servidor_bloqueado
  1 failed, 1376 passed, 1 skipped in 400.00s (0:06:40)
  ```

- CA-04 devolvió código 0 y superó el límite de 3 s por 0,30 s. La repetición aislada del mismo caso con ruta temporal corta y el límite original dio `1 passed in 2.30s` (exit 0).
- Una sonda con un secreto en el límite del recorte de `narrative` falló con el oráculo de privacidad antes del ajuste. Tras el ajuste, la misma sonda verificó que el oráculo acepta el evento y que repetir una ocurrencia con distinto texto local conserva el sobre original. `Sondas de recorte e idempotencia: OK`.
- Interop verificó 84 archivos al día. El linter del plugin devolvió 0 errores y 16 avisos previos. Conservación de párrafos y contexto devolvieron `58 passed in 30.88s`. El alcance contra `1402e50` dio exit 0. La base `1436aaa` conserva las 36 rutas y los 5 criterios previos.
- `usage-meter close --runtime codex` dio exit 0, cerró `win-2051c15e07d248018b40b01229e68e24` y pasó T-19 a `en-revision`. El medidor persistió el GREEN con cobertura completa, 0,19 h IA y 34 min de reloj.

### T-20 — `episodic-sync.py`: captura, `event_status`, conciliación y prueba real episódica

- **Descripción**: script genérico `skills/knowledge-services/scripts/episodic-sync.py --backend <id> [--dry-run|--status]` que reúne episodios neutros (journal e hitos), consulta `capture_policy` con la clave de escritura y llama `capturar`. `kairos.py` aporta `enviar`/`estado_remoto` episódicos con la tabla de `event_status` del diseño sobre la cola episódica del motor. `kairos-it.py` gana `--fase episodica`.
- **Changelog**: Nuevo envío del journal y de los hitos a la memoria externa, solo cuando la política de captura del proyecto lo permite.
- **Estado**: en-progreso
- **Tiempo humano**: est. 8,4h · real —
- **Tiempo IA (ejec.)**: est. 3,72h · real 0,32h (medido)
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

**Evidencia** (GREEN · 2026-12-10)

- `python -m pytest -q skills/knowledge-services/scripts/test_episodic_sync.py tests/test_kairos_it_harness.py` (exit 0).

  ```text
  52 passed in 203.34s (0:03:23)
  ```

- `python -m pytest -q skills/knowledge-services/scripts agent-kits/shared/test_journal.py tests/test_hook_network_egress.py` (exit 0).

  ```text
  931 passed, 12 skipped in 1753.97s (0:29:13)
  ```

- Un intento anterior dio `1 failed, 51 passed in 126.57s` por `WinError 10053` en la conexión del servidor falso de `test_las_claves_no_se_filtran_en_la_salida_ni_en_el_proyecto[ok]`. El intento completo de arriba pasó con el arnés definitivo.
- Coste por alta de `capturar` con 64 sesiones sintéticas, tres repeticiones en colas nuevas y sin E/S de red. La comparación individual usó el mismo motor con una transacción por entrada. El test n3 observa una conexión, un `BEGIN` y un `COMMIT` para el lote de ocho.

  ```text
  lote: 64 altas x 3; mediana 3641.8 ms, 56.90 ms/alta
  individual: 64 altas x 3; mediana 18146.9 ms, 283.55 ms/alta
  ```

- Para las sesiones que solo traen fecha de calendario se usa medianoche UTC. Los veredictos y artefactos sin fecha de ocurrencia en el ledger usan la mtime del fichero leído.
- `export-interop.py --check` → `84 ficheros al día`. `lint_plugin.py` → `10 agentes · 0 errores · 16 avisos` previos.

- `python -m pytest -q tests/test_console_encoding.py -k episodic-sync` (exit 0) → `8 passed, 745 deselected in 10.33s`. La suite suplementaria completa dio `25 failed, 728 passed, 1 warning in 372.64s (0:06:12)` antes de registrar el modo `--help` del CLI. Sus cuatro casos nuevos pasan en la selección. Los otros 21 se confirmaron en `9afe4d0`: 20 por cinco scripts sin `MODOS` y uno por `test_redact_para.py:1072` sin `encoding=`.

- `scope-check.py --base HEAD` → 7 ficheros en alcance, 0 fuera y 0 criterios alterados (exit 0). La base histórica `1436aaa` sigue señalando 36 ficheros y 5 criterios anteriores a GREEN. `ledger-lint.py` → 0 incoherencias (exit 0).
- `usage-meter close --runtime codex` persistió 0,32 h de IA (19 min por calibración), 45 min de reloj, 166.586 tokens de entrada y 64.092 de salida. Cobertura de transcripción parcial, atribución por sesión y coste estimado de 9,03 €.

## Fase 8 — Extensibilidad, ciclo, documentación e interop

**Estado**: borrador · **Estimado**: 4,8h IA (4,0h base: implementación 2,3 · revisión 3 intentos 0,7 · corrección 1,0) · **Real**: — · **Coste est.**: 657 € · **Tokens est.**: 3,44M · **Lentes**: A (con R-ADAPT) + B

### T-25 — Prueba de extensibilidad: segundo adaptador sin MCP por todo el ciclo

- **Descripción**: adaptador de prueba `type: "memoria-local"` (fixture sin MCP: guarda en un directorio temporal) que implementa el contrato completo, `campos_config`/`validar_config`, `health` con `capacidades`, `enviar`/`estado_remoto` sobre `_delivery.py` y `capturar`. Cargado por `--backends-dir`, pasa por la validación de `/setup` (`backend-config.py`), las filas de `/doctor`, la publicación (`knowledge-sync.py`) y el envío episódico (`episodic-sync.py`) **sin ningún cambio en el núcleo**. Si exige tocar el núcleo, el núcleo está acoplado y la tarea no se cierra.
- **Changelog**: Comprobado que cualquier otra memoria, con o sin MCP, se enchufa con un adaptador sin tocar el núcleo.
- **Estado**: borrador
- **Tiempo humano**: est. 3,0h · real —
- **Tiempo IA (ejec.)**: est. 1,2h · real —
- **Supervisión**: est. 0,3h (≈25 % IA) · real —
- **Previsión IA**: 792k in / 69k out tok · 7 €
- **Dependencias**: T-20, T-11
- **Tipo**: test
- **Archivos**: `skills/knowledge-services/scripts/fixtures/memoria_local_backend/memoria-local.py`, `skills/knowledge-services/scripts/test_extensibilidad_sin_mcp.py`
- **Cubre (tests)**: —
- **Verificación**:
  - `python -m pytest -q skills/knowledge-services/scripts/test_extensibilidad_sin_mcp.py skills/knowledge-services/scripts/test_nucleo_sin_backend_concreto.py` → verde
  - `git show --stat HEAD -- skills/knowledge-services/scripts/knowledge-sync.py skills/knowledge-services/scripts/episodic-sync.py skills/knowledge-services/scripts/backend-config.py skills/knowledge-services/backends/__init__.py skills/knowledge-services/backends/_delivery.py agent-kits/shared/doctor.py agent-kits/shared/mcp-client.py commands/setup.md` (sobre el commit de la tarea) → sin ficheros listados

**Criterios de aceptación**
- [ ] (deuda m5 de la Fase 3) El router de lectura tiene un tope explícito de backends consultados por intent (con aviso si se supera) y no arranca hilos una vez vencido el plazo común: con 1.550 backends colgados y uno rápido se cumple el plazo (sonda `p_many.py` de la revisión).
- [ ] El adaptador no importa `mcp-client.py` (test de importaciones) y no contiene nada de Kairos.
- [ ] `backend-config.py --type memoria-local` lista sus campos y rechaza una configuración inválida nombrando el campo.
- [ ] `/doctor` pinta sus filas por capacidad con los remedios que devuelve el adaptador.
- [ ] `knowledge-sync.py --backend <id>` publica, revoca y verifica a través de `_delivery.py`; `episodic-sync.py` entrega journal e hitos a su `capturar`.
- [ ] El commit de la tarea no toca ninguna pieza del núcleo.

**Subtareas**
- [ ] RED: recorrido completo con el adaptador sin MCP
- [ ] GREEN: adaptador de fixture
- [ ] Si algo exige tocar el núcleo: parar, anotar el acoplamiento y devolver el arreglo a la tarea dueña de esa pieza

**Notas**: requisito R-ADAPT, punto 4, del usuario (2026-12-09). El nombre del fixture no imita a ningún producto real ni a los backends retirados. La Lente A la revisa contra R-ADAPT. Se cuenta en la Fase 8 (va antes de T-21 y T-22).

### T-21 — Paso de envío episódico en `/dev-cycle` Fase 6 y en `/retro`

- **Descripción**: añadir a la Fase 6 de `/dev-cycle` y a `/retro` (tras escribir `retro.md`) la llamada a `episodic-sync.py --backend <id>` cuando haya un backend con captura activa; degrada con aviso y nunca bloquea el cierre. Sin lógica por runtime; regenerar `interop/`.
- **Changelog**: El cierre del ciclo y la retro envían el journal y los hitos a la memoria externa cuando está configurada, sin bloquear nunca.
- **Estado**: borrador
- **Tiempo humano**: est. 2,4h · real —
- **Tiempo IA (ejec.)**: est. 0,96h · real —
- **Supervisión**: est. 0,24h (≈25 % IA) · real —
- **Previsión IA**: 633k in / 55k out tok · 5 €
- **Dependencias**: T-20, T-25
- **Tipo**: docs
- **Archivos**: `commands/dev-cycle.md`, `commands/retro.md`, `agent-kits/dev-cycle/references/phase6-close.md`, `docs/FLOWS.md`, `docs/en/FLOWS.md`, `docs/agents/CONTRACTS.md`, `interop/**` (regenerado: `commands/` tocados)
- **Cubre (tests)**: —
- **Verificación**:
  - `python scripts/export-interop.py --check` → exit 0 · `python scripts/lint_plugin.py` → sin errores · `python evals/check.py` → exit 0
  - `python -m pytest -q tests agent-kits/shared skills/knowledge-services/scripts -n auto -m "not serie"` → verde (texto de comandos repetido en interop y pruebas de conservación de párrafos)

**Criterios de aceptación**
- [ ] El paso dice cuándo se ejecuta, que degrada con aviso y que nunca bloquea; sin red en hooks.
- [ ] `interop/` regenerado y `--check` en 0; Codex y OpenCode reciben el mismo paso sin lógica por runtime (CA-18).
- [ ] Arista nueva declarada en `docs/agents/CONTRACTS.md` (`/dev-cycle`/`/retro` → `episodic-sync.py`) con su puerta.

**Subtareas**
- [ ] Editar `commands/dev-cycle.md` y `agent-kits/dev-cycle/references/phase6-close.md`
- [ ] Editar `commands/retro.md`
- [ ] `docs/FLOWS.md` y su espejo EN
- [ ] Regenerar `interop/` y correr la suite

**Notas**: el texto de los comandos se copia a `interop/`: la verificación corre la suite completa por la lección de `auditoria-astra` T-10 (6 rojos de CI en pruebas de conservación de párrafos).

### T-22 — Documentación, contratos, evals y CHANGELOG

- **Descripción**: actualizar la documentación al hecho de que el plugin incluye un adaptador (Kairos) y un motor de entrega: `SKILL.md` (≤ 200 líneas, `description` ≤ 1.024 caracteres), `backends/README.md` (motor `_delivery.py`, función opcional `capturar`, lista opcional `capacidades` de `health`, episodios neutros), `references/` (activar Kairos; añadir otro MCP de memoria), `add-backend.md`, la doc que decía «el plugin no incluye adaptadores», las aristas nuevas de `CONTRACTS.md`, el caso de evals y los dos CHANGELOG.
- **Changelog**: La documentación explica cómo activar Kairos y cómo enchufar otra memoria, con o sin MCP.
- **Estado**: borrador
- **Tiempo humano**: est. 4,8h · real —
- **Tiempo IA (ejec.)**: est. 1,92h · real —
- **Supervisión**: est. 0,48h (≈25 % IA) · real —
- **Previsión IA**: 1,27M in / 110k out tok · 11 €
- **Dependencias**: T-21, T-25
- **Tipo**: docs
- **Archivos**: `skills/knowledge-services/SKILL.md`, `skills/knowledge-services/backends/README.md`, `skills/knowledge-services/references/add-backend.md`, `skills/knowledge-services/scripts/test_backends_init.py`, `skills/knowledge-services/references/project-integration.md`, `skills/knowledge-services/references/kairos.md`, `evals/cases/skill-knowledge-services.json`, `docs/agents/CONTRACTS.md`, `docs/agents/knowledge-curator.md`, `docs/agents/ROLES.md`, `agent-kits/shared/README.md`, `docs/README.md`, `docs/en/README.md`, `docs/INTEROP.md`, `docs/en/INTEROP.md`, `docs/CONVENTIONS.md`, `docs/en/CONVENTIONS.md`, `docs/guides/memory.md`, `docs/en/guides/memory.md`, `docs/reference/product.md`, `docs/guides/quality-playbook.md`, `README.md`, `README.es.md`, `CLAUDE.md`, `CHANGELOG.md`, `CHANGELOG.es.md`, `interop/**` (regenerado: la skill viaja sin traducir; se comprueba)
- **Cubre (tests)**: —
- **Verificación**:
  - `python scripts/lint_plugin.py` → sin errores ni avisos nuevos (rutas citadas existen; filas de `CONTRACTS.md` con Puerta) · `python evals/check.py` → exit 0 · `python scripts/export-interop.py --check` → exit 0
  - `python -m pytest -q tests agent-kits/shared skills/knowledge-services/scripts evals -n auto -m "not serie"` → verde (incluye `test_skill_size.py`, `test_source_snapshot.py`, `test_context_footprint.py` y conservación de párrafos)

**Criterios de aceptación**
- [ ] Ninguna pieza viva dice ya que el plugin no incluye adaptadores; el núcleo sigue sin nombrar a Kairos.
- [ ] `backends/README.md` documenta el contrato del motor (resultado tipado), `capturar` y `capacidades`.
- [ ] `references/kairos.md` explica cómo activar Kairos (claves fuera del proyecto, `allow_remote`, remedios de `/doctor`).
- [ ] `add-backend.md` describe los dos patrones con el mismo contrato: adaptador MCP por HTTP sobre `mcp-client.py` (Kairos como ejemplo) y adaptador no MCP (servicio local propio o MCP por stdio; T-25 como ejemplo), las funciones opcionales `campos_config`, `validar_config`, `capturar`, la lista `capacidades` y el motor `_delivery.py`; sin lógica por runtime (Claude Code, Codex y OpenCode).
- [ ] `test_backends_init.py` permite «kairos» solo en `SKILL.md`, `backends/README.md` y `add-backend.md`; `/setup`, `/doctor` y el núcleo siguen vigilados.
- [ ] `CONTRACTS.md` declara las aristas nuevas: adaptador → `mcp-client.py`, adaptador → `_delivery.py`, `episodic-sync.py` → `capturar`, `ledger-write.py` → `hitos.jsonl`.
- [ ] Entradas en `[Unreleased]` (EN) y `[Sin publicar]` (ES); espejos EN al día.

**Subtareas**
- [ ] Barrido `grep` de «no incluye adaptadores» / «no adapters» en piezas vivas y corrección
- [ ] `SKILL.md` y su caso de evals (si cambia la `description`)
- [ ] `backends/README.md` y `references/`
- [ ] `CONTRACTS.md` y `agent-kits/shared/README.md` (scripts nuevos `mcp-client.py`, `schema-subset.py`)
- [ ] CHANGELOG EN/ES (vía `changelog-sync` al cerrar, o a mano con el mismo formato)

**Notas**: piezas que describen tomadas de `docs/agents/CONTRACTS.md`: E16 (`backends/README.md`, `docs/agents/knowledge-curator.md`), E17 (`capabilities.py`, `backends/README.md`), E18 (`agents/knowledge-curator.md` solo si cambia su texto, `docs/agents/ROLES.md`), E25 y E43 (`agent-kits/shared/README.md`, `SKILL.md`). Si `agents/knowledge-curator.md` cambia, añadir `interop/**` por `agents/`. Los registros fechados (roadmap, knowledge, CHANGELOG publicados) no se reescriben.

- T-19 añade `capturar(episodios, cfg)` como función opcional. Documentar en `backends/README.md` los episodios neutros de tipo `sesion` o `hito`, el resultado con `ok`, `encolados` y `fallos`, y el registro local de fallos permanentes con ruta.

### T-23 — Barrido de nombres retirados, multi-runtime y suite completa

- **Descripción**: puerta final de la iniciativa: ningún fichero nuevo o modificado nombra los backends retirados (CA-17), `export-interop.py --check` y el linter en verde (CA-18), y la suite completa como en `ci.yml`, también en Linux (`python:3.11-slim`).
- **Changelog**: Comprobado que la integración funciona igual en Claude Code, Codex y OpenCode.
- **Estado**: borrador
- **Tiempo humano**: est. 2,4h · real —
- **Tiempo IA (ejec.)**: est. 0,72h · real —
- **Supervisión**: est. 0,18h (≈25 % IA) · real —
- **Previsión IA**: 475k in / 41k out tok · 4 €
- **Dependencias**: T-22
- **Tipo**: test
- **Archivos**: `docs/roadmap/2026-11-26-kairos-memory/tasks.md`
- **Cubre (tests)**: —
- **Verificación**:
  - `python -m pytest -q tests/test_retired_backends_absent.py` → verde · `git diff --name-only master... | xargs grep -il -E "<los dos nombres de testing/retirada.md>"` → vacío salvo los históricos permitidos
  - `python scripts/export-interop.py --check` → exit 0 · `python scripts/lint_plugin.py` → sin errores · `python evals/check.py` → exit 0
  - los pasos de `ci.yml.MANUAL-COPY` (pytest con `-n auto -m "not serie"`, los `serie`, suites de Node, sintaxis) → verde en Windows y en `python:3.11-slim`

**Criterios de aceptación**
- [ ] (nota del intento 6 de la Fase 6) `test_fix2_fase6_check_completa_mil_aprobados_en_la_segunda_pasada` (marca `serie`) pasa 5 de 5 en el contenedor Linux de la CI; si no, se amplía el margen del plazo de `--check` sin relajar el criterio de 1000 entradas.
- [ ] CA-17 y CA-18 verificados con salida pegada.
- [ ] Suite completa en verde en Linux; cualquier rojo se investiga, ninguno se acepta como «de siempre».
- [ ] `python agent-kits/shared/scope-check.py docs/roadmap/2026-11-26-kairos-memory` → exit 0.

**Subtareas**
- [ ] Barrido CA-17
- [ ] Gates de interop, linter y evals
- [ ] Suite completa en Windows y Linux
- [ ] `scope-check.py`

**Notas**: tarea de verificación; no cambia código salvo que la puerta falle (entonces el arreglo vuelve a la tarea dueña del fichero).

---

## Fase 9 — Integración real

**Estado**: borrador · **Estimado**: 1,8h IA (1,5h base: implementación 0,9 · revisión 0,3 · corrección 0,3) · **Real**: — · **Coste est.**: 340 € · **Tokens est.**: 1,29M · **Lentes**: A + B

### T-24 — Guion de CA-20, arnés completo y evidencia contra el servidor real

- **Descripción**: `kairos-it.py --fase todo` encadena lectura, publicación idempotente, conciliación, revocación y `remember`; se prepara el guion de «Criterios de aceptación para el equipo consumidor» (repo knowledge-graphs, `docs/integration.md`) y se recoge la evidencia que ejecutan la sesión kairos o el usuario contra su pila, con versiones, IDs de prueba y resultados, sin claves. Lo no verificable en real (hito B aún sin publicar) se marca «solo servidor falso».
- **Changelog**: Integración con Kairos verificada contra un servidor real de pruebas.
- **Estado**: borrador
- **Tiempo humano**: est. 6,6h · real —
- **Tiempo IA (ejec.)**: est. 1,8h · real —
- **Supervisión**: est. 0,45h (≈25 % IA) · real —
- **Previsión IA**: 1,19M in / 103k out tok · 10 €
- **Dependencias**: T-23; pila Kairos aislada disponible; claves de prueba de scopes mínimos creadas por la sesión kairos o el usuario
- **Tipo**: test
- **Archivos**: `tests/integration/kairos-it.py`, `tests/test_kairos_it_harness.py`, `docs/roadmap/2026-11-26-kairos-memory/testing/kairos-it-real.md`, `docs/roadmap/2026-11-26-kairos-memory/testing/ca-20-guion.md`
- **Cubre (tests)**: —
- **Verificación**:
  - `python -m pytest -q tests/test_kairos_it_harness.py` → verde (`--fase todo` contra el falso: `kairos-it: OK <n> comprobaciones`)
  - lectura: `testing/kairos-it-real.md` contiene la última línea `kairos-it: OK <n> comprobaciones` de la ejecución real, versiones de Kairos y del plugin, y ninguna clave (`grep -E "Bearer [A-Za-z0-9]|_KEY=" testing/*.md` → vacío)

**Criterios de aceptación**
- [ ] CA-20: el guion cubre la lista del equipo consumidor y el informe distingue «verificado en real» de «solo servidor falso» (CA-15, CA-19 y CA-23 hasta que exista el hito B).
- [ ] Si la base MCP de la pila aislada no es `<base>/mcp/`, queda anotado y el arnés lo admite por configuración, no por código especial.
- [ ] (validación kairos 2026-12-09, B3 y A10) El guion de CA-20 lista los requisitos de la pila aislada (capture_mode por admin, permisos, worker, nonce, limpieza por lápidas) y el informe dice cuáles se cumplieron.
- [ ] (validación kairos 2026-12-09, A12) El informe cita las líneas vigentes de `web/nginx.conf` (`/mcp` en `:73-79`, `/v1` en `:63-69`); la corrección de las citas de la spec queda como ajuste pendiente para `analyst`.

**Subtareas**
- [ ] Ampliar el arnés a `--fase todo`
- [ ] Guion CA-20
- [ ] Recoger la evidencia de la ejecución real

**Notas**: no bloquea el cierre técnico si la pila no está disponible: la tarea queda `en-revision` con el motivo y la iniciativa puede publicarse con CA-20 pendiente y declarado (recomendación de la evaluación).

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





## Revisión de dos lentes — intento 1: Fase 6 (T-14, T-15, T-16) — publicación documental, sin la tarea de mantenimiento del oráculo (T-14, T-15, T-16)

**Veredicto del plugin**: gaps (T-14, T-15, T-16)

Lentes A+B y C+D (Opus, contexto fresco, dos agentes) sobre `9d235a0..2e27ba6` (12 ficheros de código). La Lente C la fuerza el orquestador. Implementó Codex.

Lo que está bien:
- **Lente A:** T-14 (CA-05, CA-28, CA-25, B2 y hash sobre el `content` enviado, igual que `store_documents.py:93-97`), T-15 (`document_status` fila a fila, M2, M3, CA-04) y el resto de T-16 (CA-09, CA-06, deuda m5 de la Fase 4 y el arnés) ✓. Los tres tests cambiados en GREEN no se debilitan. `knowledge-sync.py`, `outbox.py` y `_delivery.py` no cambian.
- **Lente C:** la evidencia del curator se redacta; una entrada editada tras aprobar no se publica; el texto del servidor sale saneado; el arnés no muestra la clave; la revocación no alcanza otro origen ni otro proyecto.

Resultado: 0 Critical, 8 Important y 3 Minor. T-14, T-15 y T-16 vuelven a `en-progreso` para el fix1.

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| I1 | Important | Retirar una entrada de `approved/` no la revoca en Kairos: `plan` solo produce `publish`, `apply` rechaza lo demás y el test de CA-08 llama a `revoke()` directamente. Publicar, borrar el `.md` y volver a sincronizar da `sin_cambios`, y el documento sigue vivo. Origen: B (`scratchpad/km/rev/f6/test_sonda_f6.py`) | T-16 | corregido en fix1 (`31987c2` y `18333db`; verificado en el intento 2) | `skills/knowledge-services/backends/kairos.py:827-845` |
| I2 | Important | Un sobre ya en cola se entrega aunque la entrada se haya retirado entretanto: el drenaje no vuelve a comprobar que sigue aprobada. Origen: B | T-15 | corregido en fix1 (`31987c2` y `18333db`; verificado en el intento 2) | `skills/knowledge-services/backends/kairos.py:858,910-924` |
| I3 | Important | Sin estado local, `revoke` resuelve siempre la generación 1: con g1 en lápida y g2 vigente devuelve éxito sin revocar g2. Además revoca de forma directa, sin la cola `#revoke` del diseño, así que una respuesta incierta no se reintenta. Origen: B | T-16 | corregido en fix1 (`31987c2` y `18333db`; verificado en el intento 2) | `skills/knowledge-services/backends/kairos.py:1349-1384` |
| I4 | Important | La redacción tapa el indicador `\|`/`>` de un bloque YAML y deja la clave en la línea siguiente: `password: \|` con la clave indentada debajo queda `password: [REDACTADO]` y la clave a la vista. Los dos oráculos (83a2374 y el HEAD del servidor) rechazan el texto sin redactar y aceptan el redactado, así que se publicaría el secreto (CWE-212). Origen: C (`scratchpad/km/rev/f8/c1b_yaml.py`) | T-14 | parcial en fix1 (`18333db`); lo que falta sigue en el intento 2 (G1 y G2) | `agent-kits/shared/redact.py:652` |
| I5 | Important | El trabajo local de `verify` (índice, todos los recibos y redacción de la proyección) no mira el plazo, así que `/doctor` se pasa de su tope: 200 entradas tardan 10,9 s y 1000 tardan 58 s, frente a 5 s. Lo que más cuesta es leer los recibos, unos 32 ms por recibo. Origen: D | T-16 | corregido en fix1 (`31987c2` y `18333db`; verificado en el intento 2) | `skills/knowledge-services/backends/kairos.py:574,1261` |
| I6 | Important | `--check` deja de servir con unas 200 entradas: el plazo de lectura de 5 s se agota en el trabajo local antes de pedir el manifiesto (`no_verificable` en 6,2 s). Origen: D | T-16 | parcial en fix1 (`18333db`); lo que falta sigue en el intento 2 (G1 y G2) | `skills/knowledge-services/backends/kairos.py:1254` |
| I7 | Important | `rebuild` vuelve a publicar todo de forma incondicional (versión remota + 1) dentro de un único tope de 40 s: con 600 documentos se corta a los 331, el reintento vuelve a publicar los mismos (v2) y los demás y las revocaciones finales no llegan nunca. Origen: D | T-16 | corregido en fix1 (`31987c2` y `18333db`; verificado en el intento 2) | `skills/knowledge-services/backends/kairos.py:43,1324` |
| I8 | Important | `rebuild` revoca cualquier documento `custom-agents:{proyecto}/…` que no esté en el clon local: si dos clones comparten `project_id`, uno deja en lápida, de forma irreversible, lo que el otro aprobó y aún no ha traído. Origen: C, fuera de lente; el orquestador lo sube a Important porque una lápida no se puede deshacer | T-16 | corregido en fix1 (`31987c2` y `18333db`; verificado en el intento 2) | `skills/knowledge-services/backends/kairos.py:1324-1340` |
| m1 | Minor | La subtarea «RED: CA-05, CA-06, CA-28 y CA-19» de T-14 sigue sin marcar, aunque la línea `RED:` existe. Origen: A | T-14 | corregido en fix1 (`31987c2` y `18333db`; verificado en el intento 2) | `docs/roadmap/2026-11-26-kairos-memory/tasks.md` (T-14) |
| m2 | Minor | Si la redacción alarga el contenido por encima de 200.000 caracteres, la entrada falla de forma permanente con «campos del documento fuera del contrato», sin nombrar la causa (192 KB con `token=abc` en cada línea). Origen: C, fuera de lente | T-14 | corregido en fix1 (`31987c2` y `18333db`; verificado en el intento 2) | `skills/knowledge-services/backends/kairos.py:637-643` |
| m3 | Minor | `verify` informa «Versión documental distinta» y recomienda `--rebuild` cuando la versión siguiente solo está en la cola. Origen: B, fuera de lente | T-16 | corregido en fix1 (`31987c2` y `18333db`; verificado en el intento 2) | `skills/knowledge-services/backends/kairos.py` (`verify`) |

## Revisión de dos lentes — intento 2: Fase 6 (T-14, T-15, T-16) — publicación documental, fix1 (T-14, T-15, T-16)

**Veredicto del plugin**: gaps (T-14, T-16)

Lentes: A+B+C+D (Opus, contexto fresco, en un solo agente) sobre el fix1 (`f2c21f2..18333db`, de Codex), con la tabla del intento 1 traspasada.

Corregidos y verificados con las sondas:
- **I1-I3:** se revoca por la cola, una entrada retirada no se publica aunque su sobre siga en cola, y se da con la generación vigente.
- **I5:** el plazo de `/doctor` se cumple (2,04 s, `incompleto` declarado).
- **I7:** `rebuild` incremental, con 600 documentos en dos pasadas y la versión 1.
- **I8:** sin lápidas ajenas.
- **m1-m3.**

La revocación automática no retira nada ajeno: la marca `.publication` solo la escriben `enviar` y `rebuild` con su propio envío. El `checkpoint` de `knowledge-local.py` es compatible hacia atrás. No se ha relajado ninguna puerta.

Resultado: 0 Critical, 3 Important y 0 Minor. T-14 y T-16 vuelven a `en-progreso` para el fix2.

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| G1 | Important | El prefijo de línea del bloque YAML admite una sola forma (`[ ]*(?:-[ \t]+)?`). Con `- - password: \|`, con clave compleja (`? password` y después `: \|`) o en una cita markdown (`> password: \|`, `> - password: \|`), los dos oráculos detectan el texto crudo y aceptan el redactado con la clave a la vista. Es la misma clase que I4 (CWE-212). Origen: C (`scratchpad/km/rev/f9/yaml2.py`, `yaml3.py`) | T-14 | parcial en fix2, sigue como G5 del intento 3 (fix2 de T-14: prefijo genérico de cualquier combinación de indentación, `- `, `? ` y `> `, o `: ` tras una clave compleja) | `agent-kits/shared/redact.py:493` |
| G2 | Important | `--check` sigue sin servir con 200 entradas: ahora es honesto (`incompleto`), pero la caché de recibos (`lru_cache`) solo vive en el proceso, así que cada ejecución arranca en frío y nunca avanza (índice 2,34 s y proyección 2,64 s de 5 s). Origen: D | T-16 | invalidación corregida en fix2; el plazo sigue como G6 del intento 3 (fix2 de T-16: caché persistente de recibos y de proyección por ruta, mtime y tamaño, o un índice por identidad, para que `--check` termine con 1000 entradas en su plazo tras la primera pasada) | `skills/knowledge-services/backends/kairos.py:583,1446-1450` |
| G3 | Important | Un documento vigente sin marca `.publication` (publicado antes del fix1 o con la cola local perdida) no se revoca nunca. `--check` remite a `--rebuild`, pero `rebuild` ya no revoca sin atribución (I8) y no hay otra vía: el bucle no termina y el documento retirado se sigue sirviendo. Origen: B (`f9/test_hist.py`) | T-16 | corregido en fix2 (verificado en el intento 3: adopción explícita por identidad, con una lista en la configuración que nombra `--check` en su remedio, y sin revocar nada sin ese gesto) | `skills/knowledge-services/backends/kairos.py:766-777,1510,1572` |

| G4 | Important | Primera ejecución real (kairos, m-047, pila aislada `kairos-acc-a` sobre 4417ef8): `kairos-it --fase lectura` termina en «FALLO lectura: Lectura parcial: capa semántica degradada». En un proyecto vacío, la capa semántica de Kairos responde `off` con `reason: no_vectors` y `degraded`. El adaptador lo traduce en un motivo de lectura parcial y el arnés lo da por fallo con cero aciertos, aunque su propio comentario admite cero resultados en un proyecto nuevo. Además, el arnés no muestra `degraded.reason`, que distingue lo temporal (`no_vectors`) de un fallo del proveedor. Origen: integración real | T-16 | corregido en fix2 (verificado en el intento 3 y en la integración real m-048: el adaptador expone `degraded.reason` contra la lista cerrada de Kairos 4417ef8 (kairos, 2026-12-10): con la capa `off` no hay fallo (`embeddings_disabled`, `no_vectors`); con la capa `unavailable` sí lo hay (`timeout`, `provider_error`, `store_error`); cualquier otro valor se trata como `otro`, sin copiar texto libre del servidor. El arnés lo imprime y acepta `off` con cero aciertos) | `tests/integration/kairos-it.py:113-116`, `skills/knowledge-services/backends/kairos.py:539-542` |
Nota sin grado (fuera de lente): `rebuild` ya no restablece metadatos cuando `content` coincide. Encaja con «solo lo que difiere», y se documenta en la tarea de documentación de la Fase 8.

## Revisión de dos lentes — intento 3: Fase 6 (T-14, T-15, T-16) — publicación documental, fix2 (T-14, T-15, T-16)

**Veredicto del plugin**: gaps (T-14, T-16)

Lentes: A+B+C+D (Opus, contexto fresco, en un solo agente) sobre el fix2 (`5c357e1..fcc6255`: RED c0bc5fa, extensión 7402944 y GREEN fcc6255, de Codex), con la tabla del intento 2 traspasada. Último intento permitido.

Corregidos y verificados:
- **G3:** nada se revoca sin el UUID en `revocar_sin_atribucion`; `validar_config` exige UUID canónicos y el remedio de `--check` nombra la lista (`kairos.py:1069-1083`).
- **G4:** lista cerrada de `degraded.reason` (`kairos.py:555`). Integración real: kairos ejecutó `kairos-it --fase lectura` con el HEAD 7d20963 en la pila aislada `kairos-acc-a` sobre 4417ef8 → «kairos-it: OK 5 comprobaciones», con «capa semántica desactivada (no_vectors)» (tablero, m-048).
- **G2, invalidación y caché:** ruta, mtime, tamaño y aprobado invalidan; escritura atómica 0600 con cerrojo y tope de 12 MiB; solo la lee `--check`. `/doctor` con 20 documentos grandes da `incompleto` en 2,14 s: aceptable, misma clase que el I5 aceptado.
- `local-read.py`: las opciones nuevas son opt-in; los demás llamantes no cambian. El flake de `test_ca04_sync_reencola_transitorios_sin_agotar_intentos` no lo introduce el fix2 (plazos con `monotonic` real desde antes).

Resultado: 0 Critical, 2 Important y 2 Minor. Tercer intento agotado: la decisión (seguir con un ciclo nuevo, replanificar o aceptar como deuda) es del usuario.

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| G5 | Important | El prefijo del bloque YAML sigue siendo una lista blanca (`[ \t]*(?:[-?>][ \t]+)*`). Con `>> password: \|` (cita anidada de CommonMark), `>password: \|`, `* `, `+ `, `1. `, `- &a password: \|`, `!!str password: \|`, `? password : \|`, la clave compleja con línea en blanco y la continuación perezosa de cita, K queda a la vista y los dos oráculos aceptan el redactado (CWE-212). Origen: C (`scratchpad/km/rev/f10/yaml4.py`, 33 variantes, y `yaml5.py`) | T-14 | corregido en fix3 (verificado en el intento 4): usar el mismo ancla que `privacy.py` (`_yaml_secret_block`: `nombre:` seguido de indicador de bloque, sangría por los espacios iniciales), no ampliar la lista caso a caso | `agent-kits/shared/redact.py:492-497` |
| G6 | Important | La segunda pasada de `--check` con 1000 aprobados no termina de forma fiable en 5 s: en serie falla a 5,28 s y 5,48 s y pasa una vez (el ledger declaraba 3,245 s). El índice relee los 1000 aprobados en cada pasada. Origen: D | T-16 | corregido en fix3 (verificado en el intento 4): índice de aprobados persistente por ruta, mtime y tamaño, como la caché de recibos, para dejar margen amplio | `skills/knowledge-services/backends/kairos.py:1767-1780` |
| m1 | Minor | En Windows la firma del recibo en caché no lleva identidad y `st_ctime` es la creación: un recibo reescrito con el mismo tamaño y el mtime restaurado devuelve el par viejo en `--check` (solo informe; la publicación relee sin caché). Origen: B | T-16 | corregido en fix3 (verificado en el intento 4) | `skills/knowledge-services/backends/kairos.py:617-623` |
| m2 | Minor | Un `ValueError` en la adopción (índice con error, o documento cambiado entre el manifiesto y `document_status`) corta `apply` antes de las retiradas ordinarias y del drenaje. Origen: B | T-16 | corregido en fix3 (verificado en el intento 4) | `skills/knowledge-services/backends/kairos.py:1206-1213` |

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

## Revisión de dos lentes — intento 5: Fase 6 (T-14, T-15, T-16) — publicación documental, fix4 (T-14, T-15, T-16)

**Veredicto del plugin**: gaps (T-14)

Lentes: A+B+C+D (Opus) sobre el fix4 (`d27df6f..18d1b39`). Corregidos: **H1** dentro de LF/CRLF (`f11/cr.py` 8/8 sin fuga; U+2028/U+0085/VT no son fin de línea para el oráculo), **H2** (aviso al tope) y **H3** (SHA-256 sin sello). Pero el fix4 introduce una regresión en documentos solo-CR y LF-CR (fuzz `f11/fz1.py`: 0 gaps en d27df6f, 845 de 30.000 en HEAD): los tests fijos no la cazaban. Fuera de lente, ya en T-27: `password: |` seguido de U+000C.

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| J1 | Important | Regresión del fix4: `_LINEA_YAML_RE` solo corta en LF (con CR opcional delante), así que un documento con fin de línea solo CR, o LF-CR, se lee como una sola línea; la cabecera de bloque deja de serlo y K queda a la vista. Fuzz `scratchpad/km/rev/f11/fz1.py`: 845 gaps de 30.000 en HEAD y 0 en d27df6f (CWE-212). Origen: C | T-14 | pendiente (fix5 de T-14: fuzz diferencial contra el oráculo 4417ef8 dentro de la suite, con fines de línea CR, LF, CRLF y LF-CR, más casos fijos) | `agent-kits/shared/redact.py:516,686,727` |
| J2 | Minor | La expulsión de la caché conserva lo más viejo y nadie poda las entradas de aprobados o recibos ya borrados: las nuevas se expulsan en cada ejecución. Origen: B (`f12/h2.py`) | T-16 | pendiente (fix5 de T-16: podar lo que ya no existe y conservar lo más reciente) | `skills/knowledge-services/backends/kairos.py:737-747` |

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

## Revisión de dos lentes — intento 1: Fase 7 (T-17, T-18, T-19, T-20) — envío episódico, con la corrección posterior del plazo documental (T-17, T-18, T-19, T-20)

**Veredicto del plugin**: gaps (T-19, T-20)

Lentes: A+B+C+D (Opus, contexto fresco; C obligatoria) sobre `119026f..0ae0273`: T-17 a T-20 más la corrección posterior del plazo documental de T-16 (dd865ff, 0ae0273) y la estabilización de tests 70fc9db. A sin hallazgos (alcance 0, criterios, RED y Verificación); C sin hallazgos introducidos (oráculo 4417ef8: 8 formas de secreto × 3 vías sin 422 ni fuga; los 32 ficheros vendorizados idénticos a 4417ef8). La captura única de `_PlazoDocumental` no traga otras excepciones y no repite el POST; la reorganización de `kairos.py` no rompe la Fase 6 (268 + 11 + 1 serie en verde, ningún test borrado). M3 en la variante de corte: el falso cierra al instante y la guarda de pared sigue en la variante `timeout` (`serie`). Fuera de lente, a T-27: ancho completo, `%3D` y alta entropía sin nombre de secreto pasan la redacción local (el servidor también los acepta).

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| F1 | Important | `_fecha_episodica` usa `datetime.fromisoformat`, que antes de Python 3.11 rechaza el sufijo `Z` que `episodic-sync` añade a toda fecha del journal: con 3.9 o 3.10 (admitidos por `/doctor`) cada sesión acaba como fallo permanente; afecta también a `valid_from` y `valid_until`. Origen: B (`scratchpad/km/rev/f7/probe_py310.py`) | T-19, T-20 | pendiente (fix1: análisis ISO 8601 con zona compatible con 3.9 y un test que fuerce la ruta antigua) | `skills/knowledge-services/backends/kairos.py:1391,1519`, `skills/knowledge-services/scripts/episodic-sync.py:35-38` |
| F2 | Minor | La recuperación de `--rebuild` tras vencer el plazo después del POST solo cubre la primera publicación: con la versión 2 o posterior la marca existente impide reescribir el cursor y `--check` remite a un `--rebuild` que no lo arregla (no es regresión). Origen: B (`rev/f7/test_probe_rebuild_v2.py`) | T-20 (corrección posterior de T-16) | pendiente (fix1: marca de publicación por versión confirmada) | `skills/knowledge-services/backends/kairos.py:1130,2438-2444` |
| F3 | Minor | `capturar` redacta, valida y serializa todo el histórico antes de que `encolar_lote` descarte duplicados, y cuenta lo ya encolado como «preparado»: con 200 sesiones ya encoladas, 5,6-10,3 s por vuelta. Origen: D (`rev/f7/probe_coste.py`) | T-20 | pendiente (fix1: descartar por identidad ya encolada o enviada antes de redactar) | `skills/knowledge-services/backends/kairos.py:1597-1628`, `skills/knowledge-services/scripts/episodic-sync.py` |
