# Historial de ejecución — kairos-memory

## Archivado 2026-12-09 — Revisión de dos lentes — intento 1: Fase 1 (T-01, T-02) — redacción para Kairos (T-01, T-02) (bytes sin cambios)

SHA-256 del bloque: `f140f856699f698dd55fb397457d590ae218ba4796f5956220d6b3a852eebfbd`.

## Revisión de dos lentes — intento 1: Fase 1 (T-01, T-02) — redacción para Kairos (T-01, T-02)

Lentes: A+B y C (Opus, contexto fresco; C en un agente aparte, obligatoria en esta fase) sobre `1436aaa..b6f3297`, sin `docs/roadmap`. El oráculo es el `privacy.py` real del servidor (repo knowledge-graphs 9656ab6, sin cambios desde 66677ae). Se cargó tal cual en las sondas: fuzz de 45.976 textos y 39.953 estructuras. La sesión kairos aclaró el comportamiento del servidor (m-030).

Criterios: los de CA-19, CA-29, la comilla sin cerrar, el bloque replicado, la no mutación, el determinismo, `preparar_envio` y el coste lineal de T-02 dan ✓. Dan ✗ los criterios de la validación kairos pendientes del fix1 y los que dependen de los gaps:
- el oráculo vendorizado entero, con commit y sha256;
- los tests del terminador;
- el superconjunto con los casos de A11;
- el script de deriva;
- las claves `mp_` por forma.

Resultado: 0 Critical, 3 Important y 6 Minor. Las dos tareas vuelven a `en-progreso` para el fix1, que también corrige los Minor (redacción de secretos: deuda no aceptada).

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| I1 | Important | Un nombre de secreto escrito justo detrás de `\` se escapa (`HOST=db\nDB_PASSWORD=hunter2`, `\tPASSWORD=`, `\nAPI_KEY=` con escapes literales), y el servidor lo marca: lee `nDB_PASSWORD`, que lleva sufijo de secreto. En `structured` se guardaría sin redactar. El lookbehind de `_NOMBRES_RE` excluye `\` y su comentario dice, sin ser cierto, que casa lo mismo que el servidor. Origen: B-1 y C-1 | T-01, T-02 | corregido en fix1 (`aa23156`/`e737854`, `ee62ed6`/`537a32a`; verificado en el intento 2) | `agent-kits/shared/redact.py:443-446` |
| I2 | Important | Cuando el texto entero es JSON y cambia, sale compacto (`_texto_para`). La lente B ve dos formas que el oráculo sigue marcando: el marcador seguido de `\"` y una clave de secreto con `null`. La sesión kairos solo reproduce la segunda dentro de otro texto. Hay que verificarlo con el oráculo vendorizado entero; si no se reproduce, se rebate con esa evidencia | T-02, T-01 | corregido en fix1 (`aa23156`/`e737854`, `ee62ed6`/`537a32a`; verificado en el intento 2) | `agent-kits/shared/redact.py:614-616`, `:650-652` |
| I3 | Important | La regla `hf_` exige un dígito. Un token real de Hugging Face (`hf_` + 34 letras) no lo lleva, y `_parece_clave` tampoco lo caza: en la sonda pasaron 20.000 de 20.000. Origen: C-2 | T-01 | corregido en fix1 (`aa23156`/`e737854`, `ee62ed6`/`537a32a`; verificado en el intento 2) | `agent-kits/shared/redact.py:474`, `:604` |
| M1 | Minor | `npm_` sigue ligada al dígito: pasan ≈0,17 % de los tokens de 36 caracteres. `mp_` ya va en el criterio pendiente. Origen: C-3 | T-01 | corregido en fix1 (`aa23156`/`e737854`, `ee62ed6`/`537a32a`; verificado en el intento 2) | `agent-kits/shared/redact.py:474` |
| M2 | Minor | El patrón DSN tiene coste cuadrático (×16 de 16 a 64 KB) y la entrada no tiene tope en el cliente. Lo introduce este diff y el test de coste lineal no lo cubre. Origen: C-4 | T-01 | corregido en fix1 (`aa23156`/`e737854`, `ee62ed6`/`537a32a`; verificado en el intento 2) | `agent-kits/shared/redact.py:471` |
| M3 | Minor | `_visitar` no redacta el texto de las claves de un dict, de modo que `{"postgres://u:pw@h/db": 1}` y `{"Bearer …": 1}` salen intactos. Origen: C-5 | T-02 | corregido en fix1 (`aa23156`/`e737854`, `ee62ed6`/`537a32a`; verificado en el intento 2) | `agent-kits/shared/redact.py:694` |
| M4 | Minor | La regla de entropía tapa parte de `custom-agents:<p>/<id>#gN` si va cerca de una palabra de secreto, y A11 lo pide como «no redactar». Origen: B-4 | T-01 | corregido en fix1 (`aa23156`/`e737854`, `ee62ed6`/`537a32a`; verificado en el intento 2) | `agent-kits/shared/redact.py:584-593` |
| M5 | Minor | El oráculo de los tests no reproduce la recursión JSON de `_sanitize_text`, por eso los 352 tests pasan con I2. Se resuelve con el oráculo vendorizado entero (B1). Origen: B-3 | T-01, T-02 | corregido en fix1 (`aa23156`/`e737854`, `ee62ed6`/`537a32a`; verificado en el intento 2) | `agent-kits/shared/test_redact_para.py:51-90`, `:302-314` |
| M6 | Minor | Un valor sin comillas se come el cierre: `(token=abcd)` da `(token=[REDACTADO]` y `token: ${TOKEN}x` deja `}x`. El oráculo lo acepta, pero altera el texto más de lo necesario. Hay que consumir hasta el mismo terminador que el servidor (B1). Origen: C, fuera de su lente | T-01 | corregido en fix1 (`aa23156`/`e737854`, `ee62ed6`/`537a32a`; verificado en el intento 2) | `agent-kits/shared/redact.py` (valor sin comillas) |

**Veredicto del plugin**: gaps (T-01, T-02)



## Archivado 2026-12-09 — Revisión de dos lentes — intento 2: Fase 1 (T-01, T-02) — redacción para Kairos, fix1 (T-01, T-02) (bytes sin cambios)

SHA-256 del bloque: `016d604ffa245f66b0a612d1c933529c4d93aae5d5719726f91bfbef16a9d5c2`.

## Revisión de dos lentes — intento 2: Fase 1 (T-01, T-02) — redacción para Kairos, fix1 (T-01, T-02)

Lentes: A+B y C (Opus, contexto fresco, en dos agentes) sobre el fix1 (`03afc5d..0d0e3ec`, sin `docs/roadmap`), con la tabla del intento 1 traspasada. El oráculo es el `privacy.py` vivo del servidor. Los 9 gaps del intento 1 están corregidos y los criterios de la validación kairos tienen test y salen ✓. Fuzz contra el servidor vivo: 0 detecciones y 0 no idempotentes en 119.528 entradas (A2) y en 135.000 más (C). El DSN lineal coincide con la regex antigua y con `_dsn_spans` del servidor en 200.000 casos, y no hay ReDoS en los patrones nuevos (14 generadores, ≈×4).

Hecho nuevo, que no es un gap del fix1: Kairos cambió `privacy.py` en `ad7e33f` (su T-37, 2026-12-09). Trae `_NAMES` y un DSN lineales, `_BEARER` de 24 y `secret_name` con `(?<!\\)`. `privacy-oracle-drift.py` da `DERIVA` con exit 1, que es lo esperado. El oráculo se vuelve a vendorizar en el fix2.

Resultado: 0 Critical, 1 Important y 3 Minor, todos introducidos por el fix1. T-01 y T-02 vuelven a `en-progreso` para el fix2, que corrige también los Minor.

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| I1 | Important | `_es_referencia` (arreglo de M4) excluye de la regla de entropía cualquier candidata tras `/` dentro de una palabra con `:`, no solo `custom-agents:<p>/<id>#gN`. Por eso un tramo de ruta de URL con forma de clave deja de taparse: `api key en https://api.x.com/v1/Zq9xT4vB7nK2mP5wR8yL3aB6cD`, `clave s3:bucket/<clave>`, webhooks… En 03afc5d sí se tapaba. El servidor no tiene detector de entropía y no lo ve, así que saldría entero al almacén. Origen: C-1 (C), confirmado por A+B | T-01 | corregido en fix2 (`f7648bc`/`7c62e1b`; verificado en el intento 3) | `agent-kits/shared/redact.py:648-655`, `:667` |
| M1 | Minor | `_HF_NPM_RE` termina en `(?![A-Za-z0-9_-])`: un token `hf_`/`npm_` pegado a `_` o `-` ya no casa (`hf_<34>_old`, `…-x`). Con nombre de variable delante, la regla de asignaciones lo sigue tapando. Origen: C-2 | T-01 | corregido en fix2 (`f7648bc`/`7c62e1b`; verificado en el intento 3) | `agent-kits/shared/redact.py:488` |
| M2 | Minor | `_clave_libre` solo renombra las claves redactadas: una clave original sin cambios igual a una ya redactada pisa su valor sin aviso (`{"token=a":1,"token=[REDACTADO]":2}` da `{"token=[REDACTADO]":2}`). Es pérdida de datos, no fuga, y contradice el docstring y el test de M3. Origen: m-1 (A+B) y C | T-02 | corregido en fix2 (`f7648bc`/`7c62e1b`; verificado en el intento 3) | `agent-kits/shared/redact.py:829`, `:867-873` |
| M3 | Minor | El test de coste lineal es intermitente con la máquina cargada: mide n=2000 frente a 8000, unos 0,05 s, y falló en 3 de 4 ejecuciones con otro revisor en paralelo. No es un defecto del código; podría poner CI en rojo sin causa. Origen: m-2 | T-01 | corregido en fix2 (`f7648bc`/`7c62e1b`; verificado en el intento 3) | `agent-kits/shared/test_redact_para.py:302-317` |

**Veredicto del plugin**: gaps (T-01, T-02)



## Archivado 2026-12-09 — Revisión de dos lentes — intento 3: Fase 1 (T-01, T-02) — redacción para Kairos, fix2 (T-01, T-02) (bytes sin cambios)

SHA-256 del bloque: `3b3cdc50b84ec30323692fec018c1ad3e3b8a1b0e66eaf2ba2ad82adadbb4590`.

## Revisión de dos lentes — intento 3: Fase 1 (T-01, T-02) — redacción para Kairos, fix2 (T-01, T-02)

**Veredicto del plugin**: limpio

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-01","T-02"],"hallazgos":[{"correccion":"78a30e0 y d96426c (fix3), verificacion dirigida sin defectos","estado":"corregido","evidencia":"agent-kits/shared/redact.py:645-648","gap":"referencia propia tapada de mas junto a delimitadores fuera de la lista cerrada","grado":"Minor","id":"H1","origen":["A","B"],"reclasificado_desde":null,"tareas":["T-01","T-02"]},{"correccion":"deuda aceptada (criterio de cierre del usuario, 2026-11-20)","estado":"deuda","evidencia":"agent-kits/shared/redact.py:677","gap":"referencia exacta tras escape JSON \\u0022 o \\/ se tapa de mas (sin fuga)","grado":"Minor","id":"H2","origen":["B"],"reclasificado_desde":null,"tareas":["T-01"]}],"id":"R3:T-01,T-02","intento":3,"lentes":{"A":"hallazgos","B":"hallazgos","C":"sin-hallazgos","D":"no-aplica"},"registro":"revision","resultado":{"T-01":"limpia","T-02":"limpia"},"seleccion":{"C":{"marcada":true,"motivo":"redaccion de secretos antes de enviar a un servidor externo (obligatoria en la Fase 1)"},"D":{"marcada":false,"motivo":"el coste lineal lo cubren los tests de coste y la Lente C"},"rango":"01445ba..7c62e1b"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Minor | referencia propia tapada de mas junto a delimitadores fuera de la lista cerrada (A, B) | T-01, T-02 | corregido: 78a30e0 y d96426c (fix3), verificacion dirigida sin defectos | agent-kits/shared/redact.py:645-648 |
| 2 | Minor | referencia exacta tras escape JSON \u0022 o \/ se tapa de mas (sin fuga) (B) | T-01 | deuda aceptada: deuda aceptada (criterio de cierre del usuario, 2026-11-20) | agent-kits/shared/redact.py:677 |

Selección (`review-lens-select`, `01445ba..7c62e1b`): C marcada · D no marcada.
Lentes: A con hallazgos · B con hallazgos · C sin hallazgos · D no aplica. Resultado: 0 Critical, 0 Important, 2 Minor. Por tarea: T-01 limpia, T-02 limpia.
<!-- fin del registro de revisión -->

Lentes: A+B y C (Opus, contexto fresco, en dos agentes) sobre el fix2 (`01445ba..7c62e1b`; RED `f7648bc` y GREEN `7c62e1b`, ambos de Codex), con la tabla del intento 2 traspasada.
- **Corregidos y verificados:** I1, M1, M2 y M3 del intento 2.
- **Oráculo:** la copia vendorizada coincide con Kairos `ad7e33f` (sha256 con LF `9bcee33e…`).
- **Prueba de coste:** pasa del mínimo a la mediana con el mismo umbral ×8, y además deja de tener el suelo de 0,1 s, así que es más estricta. Con el mismo arnés, una función cuadrática da ×15,0 y una lineal ×4,2.
- **La Lente C no encuentra defectos.**

Resultado: 0 Critical, 0 Important y 1 Minor de A+B (m1). **La fase cierra.**

Correcciones posteriores al intento 3, ambas con RED y GREEN de Codex y una **verificación dirigida independiente** (Opus, Lente C más corrección, sondas en `scratchpad/km/rev/v4/`) **sin defectos**:
- **fix3 (m1):** la referencia propia `custom-agents:<p>/<id>#gN` se reconoce por su forma exacta, con fronteras que no dependen de una lista de delimitadores (escapes JSON incluidos), y las URLs se consumen antes (RED `78a30e0`, GREEN `d96426c`).
  - Ninguna clave pasa salvo dentro de la forma exacta: 14.000 combinaciones.
  - Los 21 controles de la Lente C no cambian.
  - Las URLs se tapan mejor que antes: pasaban 4 casos y ahora ninguno.
  - Sin ReDoS.
- **fix4:** aviso de la sesión kairos del 2026-12-09: la regla JWT `\beyJ…`, copiada del servidor, era cuadrática (con `eyJ-` repetido, ×17 de n a 4n). Pasa a un escáner lineal por rachas (RED `a2f9c74`, GREEN `04d3af6`).
  - Coste de n a 4n: ×4,57 (antes ×15,75).
  - 0 diferencias de spans frente a la regex en 50.000 casos de Codex y en 270.000 más de la verificación, con otras semillas.
  - El oráculo no detecta nada, la redacción es idempotente y las copias declaradas siguen iguales.

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| m1 | Minor | `_REFERENCIA_PROPIA_RE` usa una lista cerrada de delimitadores: una referencia propia junto a `*`, `\|`, `#`, `...`, `/`, `ref:` o un escape JSON se tapa de más y pierde su `<id>`. No es una fuga, pero la referencia deja de servir. Origen: A+B | T-01, T-02 | corregido en fix3 (`78a30e0`/`d96426c`; verificación dirigida sin defectos) | `agent-kits/shared/redact.py:645-648` |
| m2 | Minor | La verificación dirigida ve que una referencia exacta escrita en JSON tras `\u0022` o `\/` todavía se tapa de más: la frontera solo admite `\b\f\n\r\t`. No es una fuga | T-01 | deuda aceptada (criterio de cierre del usuario, 2026-11-20) | `agent-kits/shared/redact.py:677` |

## Archivado 2026-12-09 — T-01 · Notas (bytes sin cambios)

SHA-256 del bloque: `273215fc8bd31f3e245e0c0944b731411e5e71c63699560c35aad4f30868b699`.

**Notas**: (validación kairos 2026-12-09, A11) sustituto previsto de la copia: cuando Kairos cierre su fase 8 publicará `docs/contracts/redaction-cases.json`, casos compartidos entre servidor y cliente; pasará a ser la prueba de superconjunto y la copia vendorizada quedará solo como oráculo de respaldo. Patrón a seguir: `agent-kits/shared/redact.py:383` (`anonimizar`, función pública fuera del bloque) y `redact.py:313` (`redactar`). Cuando Kairos publique `docs/contracts/redaction-cases.json` (su T-43), sustituye a la copia vendorizada. Lección `panel-redesign`: los redactores heurísticos necesitaron 4 rondas; aquí se presupuestan 3 con corpus previo.

## Archivado 2026-12-10 — Revisión de dos lentes — intento 1: Fase 2 (T-03, T-04, T-05) — cliente MCP genérico y servidor falso (T-03, T-04, T-05) (bytes sin cambios)

SHA-256 del bloque: `9acf1645a98a22ccfaab80884877df07547b1c211ff6cdb21fbdf605a0d83e8e`.

## Revisión de dos lentes — intento 1: Fase 2 (T-03, T-04, T-05) — cliente MCP genérico y servidor falso (T-03, T-04, T-05)

**Veredicto del plugin**: gaps (T-03, T-04, T-05)

Lentes: A+B y C (Opus, contexto fresco, en dos agentes) sobre `42c49a7..9abd4d9`. Implementó Codex.
- **Lente C:** el cliente sale correcto en SSRF y en el guardarraíl de host. Se probaron 20 URL (IPv6, IPv4 mapeada, NAT64, decimal, octal, IMDS, enlace local), además de DNS rebinding, redirecciones, proxies del entorno, TLS, el Bearer fuera de los errores, los topes de 2 MiB con chunked o sin Content-Length, los plazos y el fixture solo en 127.0.0.1.
- **Lentes A+B:** contrastado con el código real de kairos-mcp (knowledge-graphs 9558b28, solo lectura).

Resultado: 0 Critical, 2 Important y 4 Minor. T-03, T-04 y T-05 vuelven a `en-progreso` para el fix1.

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| I1 | Important | Regresión de CI: `tests/test_retired_backends_absent.py` falla (`1 failed`) porque la lista del control R-ADAPT nombra backends retirados (`"kwipu","claude-mem","claude_mem"`). La Verificación de T-03 no queda en verde. Origen: A | T-04 | corregido en fix1 (`55e4625` y `6dba04f`; verificado en el intento 2) | `skills/knowledge-services/scripts/test_nucleo_sin_backend_concreto.py:9` |
| I2 | Important | Una conexión cortada o un cuerpo truncado después de enviar una escritura sale como `fallo` y no como `incierto`, igual que una conexión rechazada antes de enviar. El diseño (M3, §278, §333) pide `incierto` cuando ya empezó el envío. Además, un timeout de conexión antes de enviar debe ser `transitorio`, no `fallo`. Si la escritura entró, el consumidor se saltaría la espera de 60 s y la conciliación. Origen: B (sonda `scratchpad/km/rev/probe_b.py`) | T-04 | corregido en fix1 (`55e4625` y `6dba04f`; verificado en el intento 2) | `agent-kits/shared/mcp-client.py:289-290,297` |
| m1 | Minor | El texto de un `isError` (no de fiar, hasta 2 MiB) pasa entero a `re.fullmatch` sin tope de longitud ni plazo. Con la regla tolerante prevista en T-06, `"Error executing tool x" + ": "*n` es cuadrático: 1,39 s con 40 KB, y del orden de 1 h con 2 MiB (CWE-1333/400). Origen: C | T-05 | corregido en fix1 (`55e4625` y `6dba04f`; verificado en el intento 2) | `agent-kits/shared/mcp-client.py:467-470` |
| m2 | Minor | `mcp_fake_server()` sin perfil explícito falla en cuanto exista un segundo `backends/*/mcp-fixture.json` (`ValueError: too many values to unpack`). Origen: B | T-03 | corregido en fix1 (`55e4625` y `6dba04f`; verificado en el intento 2) | `skills/knowledge-services/scripts/fixtures/mcp_fake_server.py:384` |
| m3 | Minor | R-ADAPT en el servidor falso: la forma de las respuestas propias de Kairos (literal de presupuesto, recibo `event_id/item_id/jobs`, `{found: false}`, `source_sha256/deleted`) está en el código genérico y no en `kairos_assets/`; un segundo backend la heredaría. Origen: A | T-03 | corregido en fix1 (`55e4625` y `6dba04f`; verificado en el intento 2) | `skills/knowledge-services/scripts/fixtures/mcp_fake_server.py:20,87-118` |
| m4 | Minor | El falso comprueba en otro orden que el servidor real (`app.py:65-66`, `auth.py:63-66`: 413 → 307/404 → 401 → SDK con Host 421 y Origin 403). Por ejemplo, sin Bearer y con Host ajeno el real da 401 y el falso 421. El 415 por Content-Type podría ser 400 con el SDK real (sin verificar). Al cliente no le afecta, porque los dos son `permanente`. Origen: B | T-03 | corregido en fix1 (`55e4625` y `6dba04f`; verificado en el intento 2) | `skills/knowledge-services/scripts/fixtures/mcp_fake_server.py:220-242` |

Nota para T-06: `_without_bearer` solo redacta el Bearer literal. Las formas escapadas (JSON, URL o base64) se tratan en la robustez del adaptador.


## Archivado 2026-12-10 — Revisión de dos lentes — intento 2: Fase 2 (T-03, T-04, T-05) — cliente MCP genérico y servidor falso, fix1 (T-03, T-04, T-05) (bytes sin cambios)

SHA-256 del bloque: `5e31c208c3049b2f6a4c140e950a0e8131e4564bf5e80ed94602b71d29a62d17`.

## Revisión de dos lentes — intento 2: Fase 2 (T-03, T-04, T-05) — cliente MCP genérico y servidor falso, fix1 (T-03, T-04, T-05)

**Veredicto del plugin**: limpio

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-03","T-04","T-05"],"hallazgos":[{"correccion":"deuda aceptada (criterio de cierre del usuario, 2026-11-20); se corrige en T-06","estado":"deuda","evidencia":"agent-kits/shared/mcp-client.py:276","gap":"un error de DNS temporal (EAI_AGAIN) sale fallo y no transitorio","grado":"Minor","id":"H1","origen":["B"],"reclasificado_desde":null,"tareas":["T-04"]}],"id":"R2:T-03,T-04,T-05","intento":2,"lentes":{"A":"sin-hallazgos","B":"hallazgos","C":"sin-hallazgos","D":"no-aplica"},"registro":"revision","resultado":{"T-03":"limpia","T-04":"limpia","T-05":"limpia"},"seleccion":{"C":{"marcada":true,"motivo":"cliente de red con credenciales: SSRF, Bearer, topes y parsing"},"D":{"marcada":false,"motivo":"el coste lo cubren los topes y la sonda de ReDoS de la Lente C"},"rango":"9620df7..6dba04f"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Minor | un error de DNS temporal (EAI_AGAIN) sale fallo y no transitorio (B) | T-04 | deuda aceptada: deuda aceptada (criterio de cierre del usuario, 2026-11-20); se corrige en T-06 | agent-kits/shared/mcp-client.py:276 |

Selección (`review-lens-select`, `9620df7..6dba04f`): C marcada · D no marcada.
Lentes: A sin hallazgos · B con hallazgos · C sin hallazgos · D no aplica. Resultado: 0 Critical, 0 Important, 1 Minor. Por tarea: T-03 limpia, T-04 limpia, T-05 limpia.
<!-- fin del registro de revisión -->

Lentes: A+B+C (Opus, contexto fresco, en un solo agente) sobre el fix1 (`9620df7..6dba04f`; RED `55e4625`, GREEN `6dba04f`, de Codex), con la tabla del intento 1 traspasada. Corregidos y verificados con las sondas originales:
- **I1:** `test_retired_backends_absent` en verde. El control R-ADAPT deriva los backends de `backends/*.py` y `*_assets/`, sin literales y con la misma fuerza; un test cubre el descubrimiento de un adaptador nuevo.
- **I2:** `probe_b.py` da `incierto` en el cierre tras enviar y en el cuerpo truncado, y `transitorio` en la conexión rechazada. `send_started` se marca entre `connect` y `send`.
- **m1:** el texto de más de 8.192 caracteres se salta antes de casar; con 20 reglas, el peor caso dentro del tope son 1,67 s.
- **m2:** el servidor falso arranca con varios perfiles.
- **m3:** la forma de las respuestas está en `kairos_assets/mcp-fixture.json`, y lo genérico no nombra ningún backend.
- **m4:** el orden 413 → 307/404 → 401 → 400 → 421 → 403 coincide con kairos-mcp.

No hay regresiones de SSRF: las 20 URL siguen rechazadas.

Resultado: 0 Critical, 0 Important y 1 Minor (fuera de las lentes, anterior al fix1). **La fase cierra.**

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| m5 | Minor | Un error de DNS temporal (`socket.gaierror` con EAI_AGAIN) sale como `destination_rejected/fallo` en vez de `transitorio`. Hay además dos divergencias del servidor falso sin verificar, porque el SDK `mcp==1.27.1` no está instalado aquí: el orden 415/406 y el 413 de kairos-mcp en JSON frente al HTML del falso. Para el cliente, ambos casos son `permanente` | T-04 | deuda aceptada (criterio de cierre del usuario, 2026-11-20); se corrige en T-06, que retoma la clasificación en el adaptador | `agent-kits/shared/mcp-client.py:276` |

## Archivado 2026-12-10 — Revisión de dos lentes — intento 1: Fase 3 (T-26, T-06, T-07, T-08, T-09) — adaptador kairos: salud y lectura (T-26, T-06, T-07, T-08, T-09) (bytes sin cambios)

SHA-256 del bloque: `de9171c44a67c3b88f7865c65263e393883710b39230cfb528ee356c989acf2c`.

## Revisión de dos lentes — intento 1: Fase 3 (T-26, T-06, T-07, T-08, T-09) — adaptador kairos: salud y lectura (T-26, T-06, T-07, T-08, T-09)

**Veredicto del plugin**: gaps (T-06, T-07)

Lentes A+B y C+D (Opus, contexto fresco, dos agentes) sobre `5aa6fa0..3f9bf34` (18 ficheros de código). Implementó Codex.

- **Lente A:** todos los criterios ✓ (oráculo 83a2374 idéntico byte a byte con sus dos sha256; `test_backends_init` sigue exacto y además bloquea red, entorno y DNS durante la carga; el núcleo no nombra backends; alcance, `RED:` y Verificación en orden).
- **Lente C** (forzada por el orquestador: claves, red y respuestas no confiables): sin hallazgos. Clave tapada en crudo, JSON, base64 y URL; la lectura nunca carga la clave de escritura; los aciertos remotos van como dato no confiable y saneado; el arnés solo admite hosts locales, con ficheros de clave privados que se borran siempre; ReDoS acotado por el tope de 8 KiB (peor regla: 36,7 ms).
- **Lente D:** el reescaneo es lineal; el plazo total del router se cumple con un backend colgado (1016 ms con plazo de 1000); la salud de kairos cabe en el tope de `/doctor`.

Resultado: 0 Critical, 1 Important y 4 Minor. T-06 y T-07 vuelven a `en-progreso` para el fix1.

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| I1 | Important | Si falla la clave de lectura, `health` atribuye el fallo a las capacidades de escritura. Con 401 en la lectura y la escritura sana, `tools/list` queda vacío y publicación, revocación, reconciliación y captura salen «Falta en tools/list» con un remedio equivocado, aunque están sanas. Origen: B (sonda `scratchpad/km/rev/probe_health.py`) | T-06 | corregido en fix1 (`8f10c1f`; verificado en el intento 2) | `skills/knowledge-services/backends/kairos.py:147-148,160-162` |
| m1 | Minor | La deduplicación del router usa solo `id`, sin versión. Con la v1 en un backend y la v2 en otro sale solo la v1, con las dos procedencias. `design.md:127` define la identidad como `document_id@versión`. Origen: B (`probe_dedup.py`) | T-07 | corregido en fix1 (`8f10c1f`; verificado en el intento 2) | `agent-kits/shared/knowledge-find.py:1561` |
| m2 | Minor | Un backend en cola se queda sin hilo: con 9 backends, 8 adaptadores de terceros colgados ocupan el pool de 8 y el noveno, rápido, no llega a ejecutarse. Origen: D (`scratchpad/km/rev/f3/p_router.py`) | T-07 | corregido en fix1 (`8f10c1f`; verificado en el intento 2) | `agent-kits/shared/knowledge-find.py:1538-1539` |
| m3 | Minor | Los hilos daemon de un adaptador colgado siguen vivos tras vencer el plazo. Python no puede matar un hilo; hoy el router solo se usa desde la CLI, que termina. Origen: D | T-07 | deuda aceptada (criterio de cierre del usuario, 2026-11-20): se documenta como límite del contrato de adaptador en la tarea de documentación de la Fase 8 («el adaptador debe respetar el plazo») | `agent-kits/shared/knowledge-find.py:1539` |
| m4 | Minor | El oráculo va ya por detrás de Kairos: T-42 fix2 (6506afd, ed603c6, d549dac) cambia el presupuesto de reescaneo a uno por cadena y con claves, y el cliente acepta un JSON que el servidor nuevo rechaza («Serialized privacy input exceeds its scan budget», mensaje que `errores.json` todavía no clasifica). Kairos sigue iterando T-42 en su rama. Origen: A (`probe_budget.py`, `privacy-oracle-drift.py` → DERIVA) | T-26 | deuda aceptada con destino: tarea de mantenimiento T-27, al empezar la Fase 6 (la primera que publica), cuando Kairos cierre T-42 | `agent-kits/shared/redact.py:872` |

Notas sin grado:
- En Windows no se comprueban los permisos del fichero de clave (`kairos.py:46`, CWE-732). La spec pide «fichero privado» sin precisarlo para Windows, así que va a la validación de configuración de T-10.
- Un JSON de 200.000 niveles provoca `RecursionError` y se trata como texto plano. No es una fuga: el servidor lo rechazaría con 422 y T-27 lo contrasta.


## Archivado 2026-12-10 — Revisión de dos lentes — intento 2: Fase 3 (T-26, T-06, T-07, T-08, T-09) — adaptador kairos: salud y lectura, fix1 (T-26, T-06, T-07, T-08, T-09) (bytes sin cambios)

SHA-256 del bloque: `43b0346f9170bfeb4c8c56dc4bd5390f8e25816129e4f1a014b283441e56c96c`.

## Revisión de dos lentes — intento 2: Fase 3 (T-26, T-06, T-07, T-08, T-09) — adaptador kairos: salud y lectura, fix1 (T-26, T-06, T-07, T-08, T-09)

**Veredicto del plugin**: limpio

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-26","T-06","T-07","T-08","T-09"],"hallazgos":[{"correccion":"deuda aceptada (criterio de cierre del usuario, 2026-11-20); destino T-25","estado":"deuda","evidencia":"agent-kits/shared/knowledge-find.py:1530-1531","gap":"con mas de unos 1000 backends, arrancar un hilo por backend consume el plazo comun","grado":"Minor","id":"H1","origen":["D"],"reclasificado_desde":null,"tareas":["T-07"]}],"id":"R2:T-26,T-06,T-07,T-08,T-09","intento":2,"lentes":{"A":"sin-hallazgos","B":"sin-hallazgos","C":"sin-hallazgos","D":"hallazgos"},"registro":"revision","resultado":{"T-06":"limpia","T-07":"limpia","T-08":"limpia","T-09":"limpia","T-26":"limpia"},"seleccion":{"C":{"marcada":true,"motivo":"forzada por el orquestador: claves de lectura/escritura, red y respuestas no confiables"},"D":{"marcada":true,"motivo":"review-lens-select: concurrencia del router y reescaneo"},"rango":"e4576f2..8f10c1f"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Minor | con mas de unos 1000 backends, arrancar un hilo por backend consume el plazo comun (D) | T-07 | deuda aceptada: deuda aceptada (criterio de cierre del usuario, 2026-11-20); destino T-25 | agent-kits/shared/knowledge-find.py:1530-1531 |

Selección (`review-lens-select`, `e4576f2..8f10c1f`): C marcada · D marcada.
Lentes: A sin hallazgos · B sin hallazgos · C sin hallazgos · D con hallazgos. Resultado: 0 Critical, 0 Important, 1 Minor. Por tarea: T-26 limpia, T-06 limpia, T-07 limpia, T-08 limpia, T-09 limpia.
<!-- fin del registro de revisión -->

Lentes: A+B+C+D (Opus, contexto fresco, en un solo agente) sobre el fix1 (`e4576f2..8f10c1f`, de Codex), con la tabla del intento 1 traspasada.

Corregidos y verificados con las sondas originales:
- **I1:** cada clave usa su propio `tools/list`. Con un 401 en la lectura, solo la lectura sale degradada; publicación, revocación, reconciliación y captura siguen sanas.
- **m1:** se deduplica por `id`+versión; la v1 y la v2 salen como dos aciertos.
- **m2:** un hilo por backend con un plazo común. Con 8 colgados y 1 rápido, el rápido se sirve en 1098 ms.

Con un solo backend la salida es la de antes. La clave de escritura solo añade `tools/list` (metadatos) y ni lee ni se filtra. Alcance limpio.

Resultado: 0 Critical, 0 Important y 1 Minor. **La fase cierra.**

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| m5 | Minor | El número de hilos solo lo acota el tope de 256 KiB de la taxonomía, y arrancarlos uno tras otro consume el plazo común. Con 1550 colgados y 1 rápido tarda 2302 ms con un plazo de 1000, y el rápido no se sirve; con 900 se cumple. Solo pasa con más de unos 1000 backends locales. Origen: D (`scratchpad/km/rev/i2f/p_many.py`) | T-07 | deuda aceptada (criterio de cierre del usuario, 2026-11-20); destino T-25 (extensibilidad): tope explícito de backends de lectura y arranque que respete el plazo | `agent-kits/shared/knowledge-find.py:1530-1531` |

## Archivado 2026-12-10 — Revisión de dos lentes — intento 1: Fase 4 (T-10, T-11) — /setup y /doctor (T-10, T-11) (bytes sin cambios)

SHA-256 del bloque: `d0bea173caf92c4ec5b66a45c7de8941013ccb0296133905a7692615bec27a9a`.

## Revisión de dos lentes — intento 1: Fase 4 (T-10, T-11) — /setup y /doctor (T-10, T-11)

**Veredicto del plugin**: gaps (T-10, T-11)

Lentes A+B y C (Opus, contexto fresco, dos agentes) sobre `9579177..312e108` (18 ficheros de código). La Lente C la fuerza el orquestador por las rutas de clave, los enlaces, las ACL y el texto del servidor en la terminal. Implementó Codex.

Lo que sale bien:
- **Lente A:** los demás criterios ✓ (CA-01 con socket espía, CA-02, CA-12, CA-27, 401, A2, R-ADAPT, interop con el paso 5-sexies en las dos copias). La medida de TOKEN-EFFICIENCY es coherente.
- **Lente B:** sin regresión en `doctor.py` (fila sin `capacidades`, tope por hilo, `--json`).
`\?`- **Lente C:** rutas con `..`, UNC, `\?\`, uniones, mayúsculas y nombres 8.3 rechazadas; TOCTOU cerrado al revalidar antes de abrir; la clave nunca se lee en la validación; SSRF coherente con el guard del cliente en 28 casos; ANSI, C1, bidi y U+2028 saneados en `/doctor`.

Resultado: 0 Critical, 2 Important y 6 Minor. T-10 y T-11 vuelven a `en-progreso` para el fix1.

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| I1 | Important | La ACL de Windows se comprueba con una lista negra de 3 SID (Everyone, Users y Authenticated Users): la clase queda abierta y no equivale al `modo & 0o077` de POSIX. Un fichero con lectura para Guests, INTERACTIVE, NETWORK, ANONYMOUS, Usuarios del dominio u otro usuario, o con `WRITE_DAC`/`WRITE_OWNER` para Everyone, sale `privada=True`. Corrección por lista blanca: solo el propietario, SYSTEM y Administrators; se rechaza cualquier otro SID con lectura, `WRITE_DAC` o `WRITE_OWNER` (CWE-732). Origen: C (`scratchpad/km/rev/f4/probe_acl.py`) | T-10 | corregido en fix1 (`20b809e` y `d1a1390`; verificado en el intento 2) | `skills/knowledge-services/backends/kairos.py:81,88` |
| I2 | Important | El contrato opcional nuevo (`campos_config()` y `validar_config(cfg, raiz)`: forma de cada campo, marca `secreto` y valor devuelto) no está documentado para quien escribe un adaptador. `docs/agents/CONTRACTS.md` está en Archivos y no se tocó, y `backends/README.md` solo describe `capacidades`. Un adaptador de terceros no sabría declararlas (R-ADAPT). Origen: A | T-10 | corregido en fix1 (`20b809e` y `d1a1390`; verificado en el intento 2) | `skills/knowledge-services/backends/README.md` |
| m1 | Minor | La regla «fuera del proyecto» compara rutas y no ve los enlaces duros: `fuera/hard.key`, enlazado a `proyecto/secreto.key`, pasa la validación con un contenido que se puede comitear. Se cierra rechazando `st_nlink > 1` (CWE-59). Origen: C | T-10 | corregido en fix1 (`20b809e` y `d1a1390`; verificado en el intento 2) | `skills/knowledge-services/backends/kairos.py:104-107` |
| m2 | Minor | El paso 5-sexies perdió sin pedirlo la consulta opt-in al servidor (`--avisos-grupo --consultar-servidor`, solo loopback) y la frase «nada de auto-discovery de red», aunque `knowledge-sync.py:371` sigue ofreciendo esa opción. Origen: A (fuera de lente) | T-10 | corregido en fix1 (`20b809e` y `d1a1390`; verificado en el intento 2) | `commands/setup.md:82-84` |
| m3 | Minor | Una capacidad con `estado` fuera de los cuatro valores se descarta sin aviso (en el agregado sale «estado desconocido»): `{nombre:"cola", estado:"pendiente"}` desaparece del informe. Origen: B | T-11 | corregido en fix1 (`20b809e` y `d1a1390`; verificado en el intento 2) | `agent-kits/shared/doctor.py:1988-1989` |
| m4 | Minor | La excepción de `health()` se interpola (`{e}`) sin `_sanear_detalle`. Es anterior al diff, pero se toca en la misma función. Origen: C (fuera de lente) | T-11 | corregido en fix1 (`20b809e` y `d1a1390`; verificado en el intento 2) | `agent-kits/shared/doctor.py:2056` |
| m5 | Minor | Si el adaptador declara `capacidades`, `/doctor` ya no llama a `verify()` y se pierde el aviso de desfase. Es latente: el `verify` de kairos aún es un stub (`kairos.py:461`) y llega en T-16. Origen: B | T-11 | deuda aceptada (criterio de cierre del usuario, 2026-11-20); destino T-16, con criterio nuevo | `agent-kits/shared/doctor.py:2058-2060` |
| m6 | Minor | El traspaso de M8 a T-13 está incompleto: T-13 solo pide que la antigüedad «aparezca en el estado», y sus Archivos no incluyen `kairos.py` ni `doctor.py`, así que la fila de `/doctor` se quedaba sin dueño. Origen: A | T-11 | corregido en el plan: la subtarea M8 pasa a T-13, con `kairos.py`, su test de `/doctor` en Archivos y la fila en el criterio | `docs/roadmap/2026-11-26-kairos-memory/tasks.md` (T-13) |


## Archivado 2026-12-10 — Revisión de dos lentes — intento 2: Fase 4 (T-10, T-11) — /setup y /doctor, fix1 (T-10, T-11) (bytes sin cambios)

SHA-256 del bloque: `1e10b532e891f3b998f4fea44370a08560371d949cab9ab555bb020e26fde446`.

## Revisión de dos lentes — intento 2: Fase 4 (T-10, T-11) — /setup y /doctor, fix1 (T-10, T-11)

**Veredicto del plugin**: gaps (T-10)

Lentes: A+B+C (Opus, contexto fresco, en un solo agente) sobre el fix1 (`0ee99fd..d1a1390`, de Codex), con la tabla del intento 1 traspasada. I1, I2 y m1-m4 quedan corregidos y verificados:
- **I1 y m1:** `probe_acl2.py` rechaza Guests, INTERACTIVE, NETWORK, ANONYMOUS, Users, Everyone RD/WDAC/WO y la lectura de otro usuario. Sin fallo abierto ante errores de la API. El enlace duro se rechaza.
- **I2:** el contrato está en `backends/README.md` y `CONTRACTS.md`, coherente con `backend-config.py`.
- **m2-m4:** corregidos y cubiertos por tests. `escribir_clave_privada` no relaja ningún caso.

Resultado: 0 Critical, 1 Important nuevo y 2 Minor nuevos. T-10 vuelve a `en-progreso` para el fix2.

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| I3 | Important | La lista blanca rechaza el ACE de `OWNER RIGHTS` (S-1-3-4), que equivale al propietario. En Python 3.13 sobre Windows, `os.mkdir(d, 0o700)` y `tempfile.mkdtemp()` (y el `tmp_path` de pytest) crean una ACL con solo SYSTEM, Administradores y `DERECHOS DE PROPIETARIO:(F)`, así que una clave privada escrita ahí sale `privada=False` y `/setup` la rechaza. Los tests lo esquivaban con `icacls`. Origen: B (`scratchpad/km/rev/f4b/probe_perfil.py`) | T-10 | corregido en fix2 (`aa9ea9a` y `9c464f1`; verificado en el intento 3) | `skills/knowledge-services/backends/kairos.py:93` |
| m7 | Minor | La lista blanca solo vigila la lectura, `WRITE_DAC` y `WRITE_OWNER`: un SID ajeno con escritura (W) o borrado (D) pasa, y otro usuario podría sustituir la clave sin leerla. No equivale aún al `0o077` de POSIX (CWE-732). Origen: C | T-10 | corregido en fix2 (`aa9ea9a` y `9c464f1`; verificado en el intento 3) | `skills/knowledge-services/backends/kairos.py:77` |
| m8 | Minor | El contrato no dice que `raiz` puede llegar relativa y sin resolver: `setup.md` pasa `--root .` y `backend-config.py:22` entrega `Path(".")`. Un adaptador de terceros que haga `is_relative_to(raiz)` sin resolver no detectaría una clave dentro del proyecto. Origen: A | T-10 | corregido en fix2 (`aa9ea9a` y `9c464f1`; verificado en el intento 3) | `skills/knowledge-services/scripts/backend-config.py:22` |


## Archivado 2026-12-10 — Revisión de dos lentes — intento 3: Fase 4 (T-10, T-11) — /setup y /doctor, fix2 (T-10, T-11) (bytes sin cambios)

SHA-256 del bloque: `887a61fc9ee81c75519d6720ff65c5d127163b5e0dcf3794c1da20e48c1388de`.

## Revisión de dos lentes — intento 3: Fase 4 (T-10, T-11) — /setup y /doctor, fix2 (T-10, T-11)

**Veredicto del plugin**: limpio

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-10","T-11"],"hallazgos":[],"id":"R3:T-10,T-11","intento":3,"lentes":{"A":"sin-hallazgos","B":"sin-hallazgos","C":"sin-hallazgos","D":"no-aplica"},"registro":"revision","resultado":{"T-10":"limpia","T-11":"limpia"},"seleccion":{"C":{"marcada":true,"motivo":"forzada por el orquestador: rutas de clave, enlaces, ACL de Windows y texto del servidor en la terminal"},"D":{"marcada":false,"motivo":"review-lens-select sin motivos de rendimiento"},"rango":"aa9ea9a..9c464f1"},"version":1}
```

Selección (`review-lens-select`, `aa9ea9a..9c464f1`): C marcada · D no marcada.
Lentes: A sin hallazgos · B sin hallazgos · C sin hallazgos · D no aplica. Resultado: 0 Critical, 0 Important, 0 Minor. Por tarea: T-10 limpia, T-11 limpia.
<!-- fin del registro de revisión -->

Lentes: A+B+C (Opus, contexto fresco, en un solo agente) sobre el fix2 (`aa9ea9a..9c464f1`, de Codex), con las tablas de los intentos 1 y 2 traspasadas.

Corregidos y verificados con ACL reales:
- **I3:** `os.mkdir(0o700)` y `tempfile.mkdtemp()`, con SYSTEM, Administradores y DERECHOS DE PROPIETARIO, dan `privada=True`.
- **m7:** a un SID ajeno se le rechazan W, AD, WD, D, WDAC, WO, WEA, WA, M, GW, GA, GR, R y RD. Solo se aceptan RC, S, X y DC, que no dan acceso a los datos. No hay falsos rechazos con propietario + SYSTEM + Administrators ni con la ACL de `%USERPROFILE%` (SID AppContainer con `(S,X)`).
- **m8:** `resolve(strict=True)` + `is_dir()` antes de llamar al adaptador, garantizado en `backends/README.md` y `CONTRACTS.md`.

Regresiones:
- Aceptar S-1-3-4 no da acceso a nadie que el propietario no tuviera ya.
- `escribir_clave_privada` con `mkdir(0o700)` no relaja ningún caso negativo.

Resultado: 0 Critical, 0 Important y 0 Minor nuevos. **La fase cierra.** Deuda heredada con destino: m5 (`verify` con `capacidades`, en T-16).

Nota sin grado (fuera de lente, anterior al fix): en `test_rechaza_rutas_de_clave`, los casos `interior` y `enlace` crean la clave en `%TEMP%`, que hereda ACE ajenas. Esos casos también se rechazan por la ACL, así que no aíslan un fallo de la comprobación de rutas. Se aísla en T-27, que vuelve a tocar las pruebas del adaptador.

## Archivado 2026-12-10 — T-10 · Notas (bytes sin cambios)

SHA-256 del bloque: `6b1430363cadc24bac21f1d6555322dff8a6c86be9010aa70cf526da27535ff7`.

**Notas**: decisión D-04 del plan (resuelve la pregunta abierta del diseño: script genérico por `type` con dos funciones opcionales del contrato; no `--propose-config`, que lee el `config` de un `taxonomy.json` ya escrito, ni un subcomando del adaptador, que obligaría a `/setup` a conocer el fichero del backend). `test_backends_init.py` mantiene la prohibición de nombrar a Kairos en `/setup`, `/doctor` y el núcleo; T-22 la relaja solo para `SKILL.md`, `backends/README.md` y `add-backend.md`, donde Kairos es el ejemplo. Patrón de paso de `/setup`: `commands/setup.md:63`. Piezas que describen (E17): `agent-kits/shared/capabilities.py`, `skills/knowledge-services/backends/README.md`.

## Archivado 2026-12-10 — Revisión de dos lentes — intento 1: Fase 5 (T-12, T-13) — motor de entrega reutilizable (T-12, T-13) (bytes sin cambios)

SHA-256 del bloque: `820be45922eafa537761d463c02ffb81b10ff47f0654804b66867af2cf69847e`.

## Revisión de dos lentes — intento 1: Fase 5 (T-12, T-13) — motor de entrega reutilizable (T-12, T-13)

**Veredicto del plugin**: gaps (T-12, T-13)

Lentes A+B y C+D (Opus, contexto fresco, dos agentes) sobre `79701c0..3cf406e` (8 ficheros de código). Las Lentes C y D las fuerza el orquestador: huella de la clave en disco y colas que crecen. Implementó Codex.

- **Lente A:** todos los criterios ✓ (M1, M2, M4, M5, M6, M7, M8, A4, A13, riesgo 1 y R-ADAPT). El núcleo (`outbox.py`, `knowledge-sync.py`) queda intacto y `test_backends_init` sigue exacto.
- **Lente B:** las sondas de caída dentro de `enviar`, fallo de `completar`, 401 en la reconciliación, reentrada y tope a mitad de un conflicto salen correctas (8 passed).
- **Lente C:** sha256 completo de la huella; sin path traversal; estado escrito con `mkstemp` y `os.replace`.

Resultado: 0 Critical, 3 Important y 6 Minor. T-12 y T-13 vuelven a `en-progreso` para el fix1.

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| I1 | Important | Un proyecto nuevo nunca publica: el acceso solo se da por probado con una respuesta de un registro que ya existe en el remoto. Para un v1, `Resource not found` sin acceso probado da `configuracion` y para el drenaje (3 documentos v1 en 3 drenajes: 0 envíos). El consumidor no tiene ningún canal, contado en el tope, para probar el acceso. Corrección: una operación opcional del consumidor (`probar_acceso`, contada en `max_llamadas`) que el motor llama una vez por (huella, proyecto) sin acceso probado, y cuyo éxito lo registra. Origen: B (`scratchpad/km/rev/test_probe_f5.py`, sonda BOOT) | T-13 | corregido en fix1 (`7193d62` y `fbedfaf`; verificado en el intento 2) | `skills/knowledge-services/backends/_delivery.py:72,93-96` |
| I2 | Important | `_grupos_pendientes` abre y parsea todos los sobres antes de la primera reclamación, sin acotar por `max_registros`. Si ese recorrido agota `max_segundos`, el drenaje no entrega nada, y ningún drenaje posterior avanza: la cola se atasca. Con 2000 sobres: 0 registros en 30 s. Origen: D (`scratchpad/km/rev/f5/sonda_d.py`) | T-12 | corregido en fix1 (`7193d62` y `fbedfaf`; verificado en el intento 2) | `skills/knowledge-services/backends/_delivery.py:124-137` |
| I3 | Important | `estado()` recorre todas las marcas `.pendiente` sin tope y fuera del plazo de `/doctor`, y crecen justo en el caso M8 (worker parado): 2000 marcas tardan 152 s. Además, una sola marca corrupta lanza `ValueError` y deja la fila en «No se pudo leer». Origen: D, y B fuera de lente | T-13 | corregido en fix1 (`7193d62` y `fbedfaf`; verificado en el intento 2) | `skills/knowledge-services/backends/_delivery.py:150-169`, `skills/knowledge-services/backends/kairos.py:385` |
| m1 | Minor | La `causa` del consumidor se guarda cruda y sin tope en `.causa.json` al ir a dead-letter (ANSI, CRLF, 50 KB), contra el contrato de `knowledge-sync.py:167-176` (sanear y tope de 400). CWE-117 / CWE-400. Origen: C | T-12 | corregido en fix1 (`7193d62` y `fbedfaf`; verificado en el intento 2) | `skills/knowledge-services/backends/_delivery.py:262-264` |
| m2 | Minor | Una huella con forma hex64 se usa literal como nombre de fichero: si un llamante pasa una clave cruda hex de 64 caracteres, queda en claro en disco (CWE-312). Corrección: hashear siempre. Origen: C | T-13 | corregido en fix1 (`7193d62` y `fbedfaf`; verificado en el intento 2) | `skills/knowledge-services/backends/_delivery.py:313-314` |
| m3 | Minor | Un 429 o una cuota de una credencial frena también a las demás: `_aplazar` usa el `no_antes_de` del sobre, que no depende de la credencial, y la credencial B queda frenada hasta `min(retry_after, 3600)` s. Origen: B (sondas 429B y CUOTAB) | T-12 | corregido en fix1 (`7193d62` y `fbedfaf`; verificado en el intento 2) | `skills/knowledge-services/backends/_delivery.py:262` |
| m4 | Minor | `.delivery` se crea con `mkdir(mode=0o700, exist_ok=True)`, que no corrige los permisos si la carpeta ya existía. Origen: B (fuera de lente) | T-13 | corregido en fix1 (`7193d62` y `fbedfaf`; verificado en el intento 2) | `skills/knowledge-services/backends/_delivery.py:306` |
| m5 | Minor | La cola que lee M8 (`_sync-outbox/<project_id>`) aún no la escribe ningún productor, y si `project_id` coincidiera con el id de un backend se mezclaría con la cola de `knowledge-sync`. Origen: B (no verificable) | T-13 | deuda aceptada con destino T-20 (productor episódico): espacio de nombres de cola propio y test de no colisión | `skills/knowledge-services/backends/kairos.py:341-342` |


## Archivado 2026-12-10 — Revisión de dos lentes — intento 2: Fase 5 (T-12, T-13) — motor de entrega reutilizable, fix1 (T-12, T-13) (bytes sin cambios)

SHA-256 del bloque: `126fb7b507fcacf0c7881df82b8bbaba735480ba982e27518676c2757a64f70a`.

## Revisión de dos lentes — intento 2: Fase 5 (T-12, T-13) — motor de entrega reutilizable, fix1 (T-12, T-13)

**Veredicto del plugin**: gaps (T-12, T-13)

Lentes: A+B+C+D (Opus, contexto fresco, en un solo agente) sobre el fix1 (`79f1023..fbedfaf`, de Codex), con la tabla del intento 1 traspasada. Corregidos y verificados con las sondas:
- **I1:** con `probar_acceso`, un proyecto nuevo publica 3 registros en 7 llamadas.
- **I2:** con 2000 sobres, 30 s y 60 registros, cada drenaje entrega 30 registros con 60 llamadas en 11,2 s (antes, 0). M1 da 0 violaciones con el índice incompleto, y un índice corrupto se reconstruye sin perder sobres.
- **m1-m4:** causa de 400 caracteres saneada; huella siempre hasheada; plazo de 429 y de cuota por credencial; permisos de `.delivery` corregidos.

Lentes C y D: nada nuevo. El coste restante (0,37 s por registro) es de `outbox.reclamar`, que queda fuera de esta fase.

Resultado: 0 Critical, 1 Important (I3 sigue abierto en su parte de M8) y 2 Minor. T-12 y T-13 vuelven a `en-progreso` para el fix2.

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| I4 | Important | La inspección parcial de M8 lee siempre las primeras marcas en el orden de `scandir` (alfabético por hash en NTFS), sin relación con la antigüedad: en 0,25 s lee entre 17 y 41 marcas y la de 55 h no se avisa nunca (`pendiente_mas_antiguo_s: None, parcial: True` en tres llamadas). El criterio M8 sigue sin cumplirse. Origen: B (`scratchpad/km/rev/f6/sonda_m8.py`) | T-13 | corregido en fix2 (`6a0e638` y `4e91783`; verificado en el intento 3) | `skills/knowledge-services/backends/_delivery.py:299-312` |
| m6 | Minor | Si las sondas de `health()` agotan el plazo, la fila de entrega desaparece sin aviso, sin marcarse siquiera como parcial. Las sondas comparten vencimiento, así que pasa con Kairos lento. Origen: B (`f6/sonda_fila.py`) | T-13 | corregido en fix2 (`6a0e638` y `4e91783`; verificado en el intento 3) | `skills/knowledge-services/backends/kairos.py:340-342` |
| m7 | Minor | Con el índice incompleto, la regla `orden <= 1` retrasa la v2 más antigua de un grupo cuya v1 ya se completó. Con una entrada sostenida mayor que las lecturas por drenaje, la v2 no sale en 60 drenajes mientras se entregan 480 v1 más nuevas. Origen: B (`f6/sonda_hot.py`) | T-12 | corregido en fix2 (`6a0e638` y `4e91783`; verificado en el intento 3) | `skills/knowledge-services/backends/_delivery.py:220,259` |


## Archivado 2026-12-10 — Revisión de dos lentes — intento 3: Fase 5 (T-12, T-13) — motor de entrega reutilizable, fix2 (T-12, T-13) (bytes sin cambios)

SHA-256 del bloque: `e8eaa9c6fef90b580f63254f23dc9fbe324450012b08bcf78f247f7b17583c8e`.

## Revisión de dos lentes — intento 3: Fase 5 (T-12, T-13) — motor de entrega reutilizable, fix2 (T-12, T-13)

**Veredicto del plugin**: limpio

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-12","T-13"],"hallazgos":[{"correccion":"deuda aceptada (criterio de cierre del usuario, 2026-11-20); destino T-20","estado":"deuda","evidencia":"skills/knowledge-services/backends/_delivery.py:364-374,585","gap":"filas huerfanas del indice de pendientes sin limpieza","grado":"Minor","id":"H1","origen":["B"],"reclasificado_desde":null,"tareas":["T-13"]},{"correccion":"deuda aceptada; destino T-20","estado":"deuda","evidencia":"skills/knowledge-services/backends/_delivery.py:84,222,585,662-664","gap":"database is locked en encolar y en el DELETE tras completar aborta el drenaje","grado":"Minor","id":"H2","origen":["B"],"reclasificado_desde":null,"tareas":["T-12"]},{"correccion":"deuda aceptada; destino T-20 (altas por lote)","estado":"deuda","evidencia":"skills/knowledge-services/backends/_delivery.py:77-98","gap":"encolar pasa de 10,5 a 70 ms por alta","grado":"Minor","id":"H3","origen":["D"],"reclasificado_desde":null,"tareas":["T-12"]}],"id":"R3:T-12,T-13","intento":3,"lentes":{"A":"sin-hallazgos","B":"hallazgos","C":"sin-hallazgos","D":"hallazgos"},"registro":"revision","resultado":{"T-12":"limpia","T-13":"limpia"},"seleccion":{"C":{"marcada":true,"motivo":"forzada por el orquestador: huella de la clave en disco y estado de acceso"},"D":{"marcada":true,"motivo":"forzada por el orquestador: colas que crecen y topes de drenaje"},"rango":"7a8eb44..4e91783"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Minor | filas huerfanas del indice de pendientes sin limpieza (B) | T-13 | deuda aceptada: deuda aceptada (criterio de cierre del usuario, 2026-11-20); destino T-20 | skills/knowledge-services/backends/_delivery.py:364-374,585 |
| 2 | Minor | database is locked en encolar y en el DELETE tras completar aborta el drenaje (B) | T-12 | deuda aceptada: deuda aceptada; destino T-20 | skills/knowledge-services/backends/_delivery.py:84,222,585,662-664 |
| 3 | Minor | encolar pasa de 10,5 a 70 ms por alta (D) | T-12 | deuda aceptada: deuda aceptada; destino T-20 (altas por lote) | skills/knowledge-services/backends/_delivery.py:77-98 |

Selección (`review-lens-select`, `7a8eb44..4e91783`): C marcada · D marcada.
Lentes: A sin hallazgos · B con hallazgos · C sin hallazgos · D con hallazgos. Resultado: 0 Critical, 0 Important, 3 Minor. Por tarea: T-12 limpia, T-13 limpia.
<!-- fin del registro de revisión -->

Lentes: A+B+C+D (Opus, contexto fresco, en un solo agente) sobre el fix2 (`7a8eb44..4e91783`, de Codex), con las tablas de los intentos 1 y 2 traspasadas. Corregidos y verificados:
- **I4:** el índice de pendientes encuentra la marca de 55 h entre 120 en orden aleatorio, con `parcial: False`, en 0,015-0,048 s, y su coste está acotado (`LIMIT 257`).
- **m6:** fila degradada «sin comprobar: plazo agotado».
- **m7:** con la v1 completada, la v2, la v3 y la v4 salen en orden en el primer drenaje. El control M1 se mantiene: con la v1 en `transitorio` no salen nunca.

No hay regresiones en M2, M4, M6, los topes ni el 401 (61 + 12 passed). Lente C: nada nuevo.

Resultado: 0 Critical, 0 Important y 3 Minor. **La fase cierra.** Los Minor van a T-20, el primer productor real que llama a `encolar`.

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| n1 | Minor | Las filas huérfanas del índice (una caída entre `outbox.completar` y el `DELETE`) no se limpian nunca. Con 256 o más más antiguas que el pendiente real, M8 deja de verlo, aunque lo avisa como parcial. Origen: B (`scratchpad/km/rev/f7/sonda_i4.py`) | T-13 | deuda aceptada (criterio de cierre del usuario, 2026-11-20); destino T-20 | `skills/knowledge-services/backends/_delivery.py:364-374,585` |
| n2 | Minor | Nuevo modo de fallo «database is locked» (espera de 1 s) en `encolar` y en el `DELETE` posterior a `completar`: `drenar` aborta tras un éxito remoto y deja una huérfana. Solo pasa si otro proceso retiene el cerrojo más de 1 s. Origen: B (`f7/sonda_lock.py`) | T-12 | deuda aceptada; destino T-20 | `skills/knowledge-services/backends/_delivery.py:84,222,585,662-664` |
| n3 | Minor | `encolar` pasa de 10,5 a 70 ms por alta en Windows (abre la conexión, crea el esquema y confirma en SQLite por cada alta): con 2000 altas, unos 2 minutos más. Hoy no hay llamante de producción. Origen: D (`f7/sonda_lock.py`) | T-12 | deuda aceptada; destino T-20 (altas por lote) | `skills/knowledge-services/backends/_delivery.py:77-98` |

## Archivado 2026-12-11 — Revisión de dos lentes — intento 1: Fase 6 (T-14, T-15, T-16) — publicación documental, sin la tarea de mantenimiento del oráculo (T-14, T-15, T-16) (bytes sin cambios)

SHA-256 del bloque: `b87e41e51f9ce93fa9576e0a0f0452c5b8d650514366771c322d1844c09441b3`.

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


## Archivado 2026-12-11 — Revisión de dos lentes — intento 2: Fase 6 (T-14, T-15, T-16) — publicación documental, fix1 (T-14, T-15, T-16) (bytes sin cambios)

SHA-256 del bloque: `e1f018446575e3da8af0dcf15803bf95fecfe2e084e52318a9a324cc1d6e3ed5`.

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


## Archivado 2026-12-11 — Revisión de dos lentes — intento 3: Fase 6 (T-14, T-15, T-16) — publicación documental, fix2 (T-14, T-15, T-16) (bytes sin cambios)

SHA-256 del bloque: `c0dd371fa8c25d604ba7483a4cfcd29648d67a6bae3cb947c6846edea53d7095`.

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


## Archivado 2026-12-11 — Revisión de dos lentes — intento 5: Fase 6 (T-14, T-15, T-16) — publicación documental, fix4 (T-14, T-15, T-16) (bytes sin cambios)

SHA-256 del bloque: `a743b510b9dd37f1803e41f4b1272c49746cd6fd0d7c0fd25d6543e7de24cb10`.

## Revisión de dos lentes — intento 5: Fase 6 (T-14, T-15, T-16) — publicación documental, fix4 (T-14, T-15, T-16)

**Veredicto del plugin**: gaps (T-14)

Lentes: A+B+C+D (Opus) sobre el fix4 (`d27df6f..18d1b39`). Corregidos: **H1** dentro de LF/CRLF (`f11/cr.py` 8/8 sin fuga; U+2028/U+0085/VT no son fin de línea para el oráculo), **H2** (aviso al tope) y **H3** (SHA-256 sin sello). Pero el fix4 introduce una regresión en documentos solo-CR y LF-CR (fuzz `f11/fz1.py`: 0 gaps en d27df6f, 845 de 30.000 en HEAD): los tests fijos no la cazaban. Fuera de lente, ya en T-27: `password: |` seguido de U+000C.

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| J1 | Important | Regresión del fix4: `_LINEA_YAML_RE` solo corta en LF (con CR opcional delante), así que un documento con fin de línea solo CR, o LF-CR, se lee como una sola línea; la cabecera de bloque deja de serlo y K queda a la vista. Fuzz `scratchpad/km/rev/f11/fz1.py`: 845 gaps de 30.000 en HEAD y 0 en d27df6f (CWE-212). Origen: C | T-14 | pendiente (fix5 de T-14: fuzz diferencial contra el oráculo 4417ef8 dentro de la suite, con fines de línea CR, LF, CRLF y LF-CR, más casos fijos) | `agent-kits/shared/redact.py:516,686,727` |
| J2 | Minor | La expulsión de la caché conserva lo más viejo y nadie poda las entradas de aprobados o recibos ya borrados: las nuevas se expulsan en cada ejecución. Origen: B (`f12/h2.py`) | T-16 | pendiente (fix5 de T-16: podar lo que ya no existe y conservar lo más reciente) | `skills/knowledge-services/backends/kairos.py:737-747` |


## Archivado 2026-12-11 — Revisión de dos lentes — intento 1: Fase 7 (T-17, T-18, T-19, T-20) — envío episódico, con la corrección posterior del plazo documental (T-17, T-18, T-19, T-20) (bytes sin cambios)

SHA-256 del bloque: `bf4f03025d51e1a897b14ddac125352089daccfcdca57f9a2ba13b023a6dd3ff`.

## Revisión de dos lentes — intento 1: Fase 7 (T-17, T-18, T-19, T-20) — envío episódico, con la corrección posterior del plazo documental (T-17, T-18, T-19, T-20)

**Veredicto del plugin**: gaps (T-19, T-20)

Lentes: A+B+C+D (Opus, contexto fresco; C obligatoria) sobre `119026f..0ae0273`: T-17 a T-20 más la corrección posterior del plazo documental de T-16 (dd865ff, 0ae0273) y la estabilización de tests 70fc9db. A sin hallazgos (alcance 0, criterios, RED y Verificación); C sin hallazgos introducidos (oráculo 4417ef8: 8 formas de secreto × 3 vías sin 422 ni fuga; los 32 ficheros vendorizados idénticos a 4417ef8). La captura única de `_PlazoDocumental` no traga otras excepciones y no repite el POST; la reorganización de `kairos.py` no rompe la Fase 6 (268 + 11 + 1 serie en verde, ningún test borrado). M3 en la variante de corte: el falso cierra al instante y la guarda de pared sigue en la variante `timeout` (`serie`). Fuera de lente, a T-27: ancho completo, `%3D` y alta entropía sin nombre de secreto pasan la redacción local (el servidor también los acepta).

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| F1 | Important | `_fecha_episodica` usa `datetime.fromisoformat`, que antes de Python 3.11 rechaza el sufijo `Z` que `episodic-sync` añade a toda fecha del journal: con 3.9 o 3.10 (admitidos por `/doctor`) cada sesión acaba como fallo permanente; afecta también a `valid_from` y `valid_until`. Origen: B (`scratchpad/km/rev/f7/probe_py310.py`) | T-19, T-20 | pendiente (fix1: análisis ISO 8601 con zona compatible con 3.9 y un test que fuerce la ruta antigua) | `skills/knowledge-services/backends/kairos.py:1391,1519`, `skills/knowledge-services/scripts/episodic-sync.py:35-38` |
| F2 | Minor | La recuperación de `--rebuild` tras vencer el plazo después del POST solo cubre la primera publicación: con la versión 2 o posterior la marca existente impide reescribir el cursor y `--check` remite a un `--rebuild` que no lo arregla (no es regresión). Origen: B (`rev/f7/test_probe_rebuild_v2.py`) | T-20 (corrección posterior de T-16) | pendiente (fix1: marca de publicación por versión confirmada) | `skills/knowledge-services/backends/kairos.py:1130,2438-2444` |
| F3 | Minor | `capturar` redacta, valida y serializa todo el histórico antes de que `encolar_lote` descarte duplicados, y cuenta lo ya encolado como «preparado»: con 200 sesiones ya encoladas, 5,6-10,3 s por vuelta. Origen: D (`rev/f7/probe_coste.py`) | T-20 | pendiente (fix1: descartar por identidad ya encolada o enviada antes de redactar) | `skills/knowledge-services/backends/kairos.py:1597-1628`, `skills/knowledge-services/scripts/episodic-sync.py` |


## Archivado 2026-12-11 — Revisión de dos lentes — intento 2: Fase 7 (T-17, T-18, T-19, T-20) — envío episódico, fix1 (T-17, T-18, T-19, T-20) (bytes sin cambios)

SHA-256 del bloque: `a3b12c96e111f5797514fc68d3cde8022ceb05cf8d3d55849ea7cb892d0a9d1c`.

## Revisión de dos lentes — intento 2: Fase 7 (T-17, T-18, T-19, T-20) — envío episódico, fix1 (T-17, T-18, T-19, T-20)

**Veredicto del plugin**: limpio

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-17","T-18","T-19","T-20"],"hallazgos":[{"correccion":"deuda aceptada por el criterio de cierre; destino T-23: expresion RFC 3339 estricta antes de fromisoformat","estado":"deuda","evidencia":"skills/knowledge-services/backends/kairos.py:1405-1417","gap":"el analisis de fechas sigue apoyado en fromisoformat, cuya laxitud cambia con la version y no coincide con AwareDatetime del servidor (T09Z, zona con segundos, z minuscula, +0200 en 3.10); solo afecta a fechas escritas a mano (sondas rev/f7b)","grado":"Minor","id":"H1","origen":["B"],"reclasificado_desde":null,"tareas":["T-19","T-20"]}],"id":"R2:T-17,T-18,T-19,T-20","intento":2,"lentes":{"A":"sin-hallazgos","B":"hallazgos","C":"sin-hallazgos","D":"sin-hallazgos"},"registro":"revision","resultado":{"T-17":"limpia","T-18":"limpia","T-19":"limpia","T-20":"limpia"},"seleccion":{"C":{"marcada":true,"motivo":"obligatoria en la Fase 7: red, secretos y estado durable"},"D":{"marcada":true,"motivo":"forzada por el orquestador: coste de capturar con el historico (F3)"},"rango":"5d72c53..3a2ab06"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Minor | el analisis de fechas sigue apoyado en fromisoformat, cuya laxitud cambia con la version y no coincide con AwareDatetime del servidor (T09Z, zona con segundos, z minuscula, +0200 en 3.10); solo afecta a fechas escritas a mano (sondas rev/f7b) (B) | T-19, T-20 | deuda aceptada: deuda aceptada por el criterio de cierre; destino T-23: expresion RFC 3339 estricta antes de fromisoformat | skills/knowledge-services/backends/kairos.py:1405-1417 |

Selección (`review-lens-select`, `5d72c53..3a2ab06`): C marcada · D marcada.
Lentes: A sin hallazgos · B con hallazgos · C sin hallazgos · D sin hallazgos. Resultado: 0 Critical, 0 Important, 1 Minor. Por tarea: T-17 limpia, T-18 limpia, T-19 limpia, T-20 limpia.
<!-- fin del registro de revisión -->

## Archivado 2026-12-11 — T-19 · Notas (bytes sin cambios)

SHA-256 del bloque: `98f17f82d9721ecfe7729c1c57f836779b60f9e8ffcb0c1ff2b094a9cf1dd58f`.

**Notas**: decisiones de identidad en el diseño («Identidad de eventos» y «Fuente de los hitos»). (sesión kairos, 2026-12-10, fase 9) Las claves de `payload.structured` con forma de secreto dan 422 `sensitive_source_requires_review` (ver T-27). Si algún envío usa `fields` de trabajos (`work-state`, `team-work`), ningún par puede llevar un secreto (`{"password": "<secreto>"}`, `{"key": "<alta entropía>"}`): el servidor lo rechaza con 422 `invalid_agent_input`; la validación local de T-17 debe rechazarlo antes de encolar. La tabla de rutas que guardan texto está en `docs/operations.md` del repo de kairos. `capturar` es función OPCIONAL nueva del contrato: se documenta en `backends/README.md` en T-22.
