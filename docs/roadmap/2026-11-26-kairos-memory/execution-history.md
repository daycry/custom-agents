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

## Archivado 2026-12-11 — T-01 · Evidencia (bytes sin cambios)

SHA-256 del bloque: `e72c00223b438362b16845b62b62d8aa6e1d19a54f4d1e9c8f60638e57f7871a`.

**Evidencia (2026-12-09, GREEN `afb70c5`)**:
- `python -m pytest -q agent-kits/shared/test_redact_para.py` → `332 passed in 8.71s` (21 nombres × 8-11 variantes de CA-29, 31 patrones de CA-19, 13 falsos positivos, comillas/`<private>`/PEM incompletos, idempotencia y coste lineal en 6 entradas adversarias).
- `python -m pytest -q agent-kits/shared/test_redact.py tests/test_redact_corpus_de_no_regresion_y_coste_lineal.py tests/test_copias_declaradas.py` → `857 passed in 205.18s`; `python -m pytest -q agent-kits/shared/test_journal.py` → `254 passed, 11 skipped in 757.98s` (lanzadas por separado: juntas superan el plazo de la herramienta en esta máquina). Sin cambiar ninguna expectativa.
- `python scripts/lint_plugin.py` → `0 errores · 16 avisos` (los mismos de antes).
- Decisiones de implementación (defaults seguros): (1) `<private>` desparejado y PEM sin END lanzan `RedaccionInvalida` (`bloque_privado`, `pem_incompleto`), igual que el servidor los rechaza con 422; la comilla sin cerrar, `comilla_sin_cerrar`. (2) `*_key` excluye una lista cerrada de nombres que nunca guardan secretos (`idempotency_key`, `primary_key`, `cache_key`, `public_key`…); `clave` no es nombre de secreto (la prosa en castellano lo usa como «Clave:»). (3) `mp_`/`hf_`/`npm_` exigen un dígito en el cuerpo para no tapar identificadores. (4) El nombre delante de `:`/`=` no empieza tras `\`: casa lo mismo que el servidor y evita su coste cuadrático en rachas de barras. (5) Una lista u objeto tras un nombre de secreto se tapa hasta el fin de línea; la cadena que es JSON entero se redacta como estructura en T-02, como hace el servidor.

## Archivado 2026-12-11 — T-01 · Evidencia (bytes sin cambios)

SHA-256 del bloque: `a9dafe9b4da4785c46a6264228a70214f19e9f9f31e8ab474c861b5daf83f303`.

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

## Archivado 2026-12-11 — T-01 · Evidencia (bytes sin cambios)

SHA-256 del bloque: `1bb19f5b7a32b94d09fba66d146296d21d4cd727bb424ac5356b0218a56d4c9a`.

**Evidencia fix2 (2026-12-09, pasada RED)**

- Lote previo a la calibración final de M3 con `-n 2 -m "not serie"` sobre `test_redact_para.py`, `test_redact.py`, `test_copias_declaradas.py` y `test_redact_corpus_de_no_regresion_y_coste_lineal.py` → `11 failed, 1347 passed in 184.97s`. Los 11 fallos son las aserciones de I1, M1 y M2. La verificación en verde y los casos `serie` quedan para GREEN.
- M3: bajo carga, el reloj de pared dio un falso positivo en `dsn-a-` (×9,03) y el mínimo de CPU dio otro en `racha-y-nombre` (×8,5). La versión final mide CPU, que excluye las pausas de planificación, y calibra el número de llamadas hasta que tres muestras de la entrada corta alcancen al menos 50 ms de CPU. Esta calibración reduce el efecto de la granularidad del reloj en Windows. Cada par usa las mismas repeticiones con n=20.000 y 4n=80.000. Se toma la mediana de cinco muestras intercaladas por tamaño y se exige un crecimiento inferior a ×8 sin tolerancia fija. Al cuadruplicar la entrada, el coste lineal crece ×4 y el cuadrático ×16. Con la calibración final, los 17 casos pasaron en dos procesos concurrentes (`9 passed in 86.26s` y `8 passed in 73.59s`).
- Oráculo del repo knowledge-graphs, commit `ad7e33f8ee990a672cce4488ce5e7d1d5a0401da`, con los dos SHA-256 en `redaction-server-copy.json`. La selección de fuzz y ficha dio `4 passed, 531 deselected in 21.92s`. `privacy-oracle-drift.py` dio `OK` con el checkout en `KAIROS_REPO_DIR` y `OMITIDO` sin la variable, ambos con exit 0. En Codex, la selección `-k fuzz` dio `2 passed, 533 deselected in 27.77s` y las cuatro verificaciones de ficha y deriva pasaron con directorios temporales propios.
- `usage-meter start --runtime codex` guardó los marcadores `2026-11-26-kairos-memory/T-01-fix2` y `2026-11-26-kairos-memory/T-02-fix2`. `close` se reserva para GREEN porque mueve la tarea a `en-revision`. Las dos ventanas se solapan y se deben contabilizar una sola vez. En esta sesión el arranque informó `ficheros: 0` y caché privada no disponible, así que no hay una medición de tokens validada para RED.

## Archivado 2026-12-11 — T-01 · Evidencia (bytes sin cambios)

SHA-256 del bloque: `543068e9e6c08068c6114c1b233180798ac3f7b18177b5c35c475499f3ac0009`.

**Evidencia fix2 (2026-12-09, pasada GREEN)**

- I1 y M1 quedan cubiertos por el lote focalizado de `test_redact_para.py`. Antes del arreglo dio `11 failed, 5 passed, 519 deselected in 0.73s` y después, `16 passed, 519 deselected in 0.63s`. La entropía solo exime las candidatas dentro de referencias completas `custom-agents:<proyecto>/<id>#g<N>`. Las sondas de HTTPS, S3 y rutas con dos tramos vuelven a redactar como en `03afc5d`. Los tokens `hf_` y `npm_` se tapan conservando el sufijo `_` o `-` y la frontera izquierda mantiene `hf_hub_download` intacto.
- Verificación compartida de T-01 y T-02 sobre `test_redact_para.py`, `test_redact.py`, `test_copias_declaradas.py`, `test_redact_corpus_de_no_regresion_y_coste_lineal.py` y `test_journal.py`. Con `-n 2 -m "not serie"` dio `1612 passed, 11 skipped in 398.54s (0:06:38)`. Con `-m serie`, sin xdist, dio `34 passed, 1623 deselected in 238.10s (0:03:58)`. Ambos lotes salieron con código 0.
- `python -m pytest -q agent-kits/shared/test_redact_para.py` sobre el código final → `535 passed in 222.72s (0:03:42)`.
- Los 17 casos de M3 pasaron en el lote paralelo con la calibración del RED. La mediana de cinco muestras intercaladas y el reloj de CPU reducen el efecto de la carga. La comparación de n=20.000 con 4n=80.000 conserva el umbral ×8, a medio camino en escala multiplicativa entre ×4 lineal y ×16 cuadrático.
- `python -m pytest -q agent-kits/shared/test_redact_para.py -k "oraculo or terminador or no_redactar or superconjunto or mp_"` → `159 passed, 376 deselected in 38.09s`. Incluye los fuzz de texto y estructuras con semillas fijas.
- `python tests/integration/privacy-oracle-drift.py` → `privacy-oracle-drift: OK la copia vendorizada (commit ad7e33f8ee99) coincide: sha256 9bcee33e3af45ce8be6254f929cdb840037eea768d68efbad02c89de980e6a50` con `KAIROS_REPO_DIR` apuntando al repo knowledge-graphs. Sin la variable dio `privacy-oracle-drift: OMITIDO sin KAIROS_REPO_DIR (ruta local del repo del servidor); no se comprueba nada`. Ambas ejecuciones salieron con código 0. Se verificaron también los dos SHA-256 de la ficha contra el blob Git de origen y el checkout.
- `python scripts/lint_plugin.py` → `lint_plugin: 10 agentes · 0 errores · 16 avisos`. `scope-check --base 1436aaa` devuelve 1 por archivos ajenos al fix2 y cambios previos de criterios en T-04, T-07, T-11 y T-12. Los archivos de esta pasada están declarados en su alcance.
- `usage-meter close --runtime codex` para `2026-11-26-kairos-memory/T-01-fix2` y `2026-11-26-kairos-memory/T-02-fix2` salió con código 0 y persistió ambos cierres. Las ventanas se solapan y arrojaron los mismos recuentos en la sesión que las abrió (35.260 tokens de entrada, 11.640 de salida, 4.146.048 de lectura de caché, 39 respuestas, 0,07 h IA y 34 min de reloj). El medidor marcó cobertura parcial por el relevo entre sesiones. Estas cifras se cuentan una sola vez y dejan el consumo de GREEN sin medir.

## Archivado 2026-12-11 — T-01 · Evidencia (bytes sin cambios)

SHA-256 del bloque: `31dfa6b80e00d31cd99101a322f2a7757ddba613acdbf46fa55df87347477836`.

**Evidencia (2026-12-09, GREEN fix3, m1)**

- `python -m pytest -q -n 2 agent-kits/shared/test_redact_para.py agent-kits/shared/test_redact.py tests/test_copias_declaradas.py` → `729 passed in 212.67s` (exit 0). Incluye los 18 casos de m1, la prueba de coste lineal y la comprobación de las copias declaradas.
- `p9.py` devolvió los mismos 21 resultados antes y después, con idempotencia y cero detecciones del oráculo. `ref.py` confirmó los 18 casos corregidos y mantuvo la redacción de las cuatro asignaciones. Una sonda adicional de 12 casos comprobó referencias junto a escapes y puntuación, además de referencias incrustadas en rutas de URL, con idempotencia y cero detecciones del oráculo vendorizado.
- `python -m pytest -q agent-kits/shared/test_redact_para.py -k fuzz` → `2 passed, 573 deselected in 25.04s` (exit 0). El fuzz de texto comprobó la idempotencia y ambos fuzz dieron cero detecciones del oráculo vendorizado.
- `ledger-lint.py` → 0 incoherencias y el aviso previo por tamaño (exit 0). `lint_plugin.py` → 0 errores y 16 avisos (exit 0). `scope-check --base 1436aaa` incluye los archivos del fix en el alcance y devuelve exit 1 por archivos y criterios previos ajenos a esta pasada.
- `usage-meter close --runtime codex` registró 0,03 h IA y 4 min de reloj, con cobertura parcial. El medidor dejó pendiente la transición porque la revisión está abierta.

## Archivado 2026-12-11 — T-01 · Evidencia (bytes sin cambios)

SHA-256 del bloque: `43aab4d34cf52d83dc64896b9eb0fb7153a4ebc1e7653a07ff4cf1c3791d8d87`.

**Evidencia fix4 (2026-12-09, pasada RED)**

- El lote de control dio `4 passed in 13.05s`. El fuzz diferencial, con semilla `20261209`, comparó los spans y la sustitución en 50.000 textos para `redactar_para` y `redactar`, con cero diferencias respecto a la regex anterior. También pasaron el control de prefijo único sin puntos y los dos fuzz del oráculo vendorizado, que incluyen idempotencia para los textos.
- `test_no_quedan_copias_dentro_de_agent_kits_shared` dio `1 passed in 0.25s`. `redactar` y `redactar_para` usan la misma regla JWT en `redact.py`, que el journal importa.
- `lint_plugin.py` dio 0 errores y 16 avisos. `scope-check --base 1436aaa` incluye los dos archivos de la pasada y devuelve 1 por archivos y criterios previos ajenos al fix4.
- `usage-meter` cerró `2026-11-26-kairos-memory/T-01-fix4` con 0,02 h IA y 2 min de reloj, con cobertura completa de la ventana registrada.

## Archivado 2026-12-11 — T-01 · Evidencia (bytes sin cambios)

SHA-256 del bloque: `73fa6d0054e5c3e2bec8cf406b9351704e6db164e230ac44b9f06b7ff7a77701`.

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

## Archivado 2026-12-11 — T-02 · Evidencia (bytes sin cambios)

SHA-256 del bloque: `5161b11e94de112c55aa7c102ec18da5dbec08e21c98b84e832fc4ea1b4577c6`.

**Evidencia (2026-12-09, GREEN `b67c8a4` + `b6f3297`)**:
- `python -m pytest -q agent-kits/shared/test_redact_para.py` → `352 passed in 5.23s` (profundidad 8 con dicts, listas de dicts, claves JSON en cadenas, `structured` con `dbPassword`/`aws.secret-access-key`/`token` numérico, no mutación, bytes idénticos, `preparar_envio` con el sha256 recalculado, topes de 10.000 nodos/profundidad 16/8 niveles de JSON, NaN rechazado, 1.000 nodos en < 2 s). Cobertura de las líneas nuevas de `redact.py`: todas cubiertas (`--cov`: las 68 sin cubrir son de `redactar()`, que cubre `test_redact.py`).
- `python -m pytest -q agent-kits/shared/test_redact.py tests/test_copias_declaradas.py tests/test_redact_corpus_de_no_regresion_y_coste_lineal.py` → `857 passed in 194.41s`.
- Decisiones: un texto que es JSON entero se redacta como estructura y, si cambia, se devuelve compacto (como el servidor); por eso el caso `{"Authorization": …}` de T-01 espera ahora la forma compacta. `preparar_envio` serializa con claves ordenadas, `ensure_ascii=False` y `allow_nan=False`; lo no serializable lanza `RedaccionInvalida` (`no_serializable`). Las tuplas salen como listas. La prueba de coste lineal compara n con 4n (umbral ×8, mejor de tres): con 2n y ×3 fallaba de forma intermitente con la máquina cargada.

## Archivado 2026-12-11 — T-02 · Evidencia (bytes sin cambios)

SHA-256 del bloque: `edf8e9bf251f8652bd91d201dd74e30ea4a4a86968ffba1249bed24d38ca270d`.

**Evidencia fix1 (2026-12-09, RED `aa23156` + `ee62ed6`, GREEN `e737854` + `537a32a`)**:
- `python -m pytest -q agent-kits/shared/test_redact_para.py` → `519 passed in 42.23s` (`-n 2`).
- `python -m pytest -q agent-kits/shared/test_redact.py tests/test_copias_declaradas.py tests/test_redact_corpus_de_no_regresion_y_coste_lineal.py` → `857 passed in 175.20s`.
- `python -m pytest -q agent-kits/shared/test_redact_para.py -k "estructura and (oraculo or no_redactar)"` → `9 passed, 510 deselected in 11.56s`.
- B1 y B2: `has_sensitive` del oráculo entero recorre la salida entera: valores, nombres de clave y listas. Lo hace sobre `redactar_estructura_para` y sobre el cuerpo de `preparar_envio` ya decodificado, con 2.500 estructuras al azar más su forma JSON (semilla 11). Resultado: 0 detecciones. El fuzz de los revisores (`fuzz2.py`, 39.914 estructuras) también da 0. El terminador es el mismo de T-01, porque las cadenas pasan por `_texto_para`.
- A11: `{"source": {"sha256": <hex64>, "id": <uuid>}, "ops": ["curator:operation:<sha256>", {"ref": "custom-agents:plugin/T-01#g2"}], "nota": <JSON en texto>, <hex64>: <uuid>, "token_ref": …}` sale idéntica. `preparar_envio` da los mismos bytes que `json.dumps(obj, sort_keys=True, …)` y el mismo sha256.
- M3: corregido. El texto de las claves pasa por `_texto_para`, así que `{"postgres://u:pw@h/db": 1, "Bearer …": 2}` → `{"[REDACTADO]": 1, "[REDACTADO] (2)": 2}`. Si dos claves se redactan igual, la segunda toma el primer `(n)` libre: no se pierde ningún valor. El resultado es idempotente. `{"Password": 0}`, `{"password": False}`, `{"password": []}` y `{"password": {}}` → marcador.
- I2 (parte estructural): dentro de un texto JSON, `None` bajo un nombre de secreto se tapa. En crudo, `"password":null` es un valor para `_assignments`. En una estructura directa, `None` sigue intacto, como pide `has_sensitive`.

## Archivado 2026-12-11 — T-02 · Evidencia (bytes sin cambios)

SHA-256 del bloque: `2f83efefa001a09386bca8a7a9d88f0d382e14e7bb53955a9e3af95d32c62b0f`.

**Evidencia fix2 (2026-12-09, pasada GREEN)**

- Para M2, las claves originales quedan reservadas antes de asignar el nombre de una clave redactada. Si el nombre o su sufijo ya están reservados u ocupados, se toma el siguiente sufijo libre. Las variantes de dos y tres claves conservan todos los valores en cualquier orden comprobado. Las sondas de JSON en texto y `preparar_envio` también conservan los valores y la redacción es idempotente.
- La verificación compartida de T-01 y T-02 figura en la evidencia GREEN de T-01. `python -m pytest -q agent-kits/shared/test_redact_para.py -k "estructura and (oraculo or no_redactar)"` → `9 passed, 526 deselected in 10.88s`, incluido el fuzz de estructuras y `preparar_envio` con semilla 11.
- El cierre de `usage-meter` de T-02 quedó persistido con cobertura parcial y el mismo recuento que T-01. La evidencia de T-01 recoge la ventana compartida.

## Archivado 2026-12-11 — T-03 · Evidencia (bytes sin cambios)

SHA-256 del bloque: `78a75f622b2c104816d7da5ecf328946d7c5b1ace4be5a238160a690bcda375e`.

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

## Archivado 2026-12-11 — T-03 · Evidencia (bytes sin cambios)

SHA-256 del bloque: `f24b63ee96d1adbeb73e4b7e9f41dec6ca210a3336fc28066dba1ce3c7a624e5`.

**Evidencia GREEN fix1 (2026-12-09)**

- m2–m4 ✓ El perfil declara los recibos, los resultados de consulta y la marca de recorte. Si hay varios perfiles, el falso usa el declarado por defecto o arranca sin almacenes cuando ninguno está marcado. Comprueba el tamaño, la ruta, la credencial y después las cabeceras del SDK.
- `python -m pytest -q skills/knowledge-services/scripts/test_mcp_fake_server.py` → `42 passed in 4.09s` (exit 0).
- `python -m pytest -q tests/test_retired_backends_absent.py` → `6 passed in 8.55s` (exit 0). `python -m pytest -q tests/test_hook_network_egress.py` → `91 passed in 69.27s` (exit 0).
- Ventana compartida de T-03 a T-05. Las 17 regresiones del fix1 pasaron y el lote de cinco módulos MCP devolvió `144 passed in 10.09s`. `usage-meter` persistió 0,07h IA y 5 min de reloj, con cobertura completa de la sesión Codex (`win-eb1af483545044a19827a9038090bb2f`).
- Interop al día (84 ficheros). `lint_plugin` → 0 errores y 16 avisos previos. Conservación de contenido y estimación de tokens → `58 passed in 28.45s`. El alcance contra el RED `55e4625` pasó. La base histórica `1436aaa` sigue señalando 33 ficheros y cuatro criterios anteriores al fix1.

## Archivado 2026-12-11 — T-04 · Evidencia (bytes sin cambios)

SHA-256 del bloque: `6c86d077b759e61a72a766105c961afc8b90e6dd7fb7b94422f34841d29f01a8`.

**Evidencia GREEN (2026-12-09)**

- `python -m pytest -q agent-kits/shared/test_mcp_client.py skills/knowledge-services/scripts/test_nucleo_sin_backend_concreto.py` → `26 passed in 1.47s` (exit 0).
- `python -m pytest -q tests/test_hook_network_egress.py` → `91 passed in 53.54s` (exit 0).
- `python -m pytest -q agent-kits/shared/test_mcp_client_http.py` → `13 passed in 0.98s` (exit 0).
- `python -m pytest -q skills/knowledge-services/scripts/test_mcp_fake_server.py` → `26 passed in 3.53s` (exit 0). Una sonda HTTPS local verificó el certificado por nombre, la cabecera `Host`, una única resolución DNS y el plazo de resolución.
- `python scripts/lint_plugin.py` → `lint_plugin: 10 agentes · 0 errores · 16 avisos` (los avisos previos).
- `scope-check.py` contra el RED `86dcaeb` confirmó el alcance de GREEN. Contra `1436aaa` señaló 33 archivos y cuatro criterios modificados antes de GREEN.
- `usage-meter` cerró y persistió la ventana `win-7b011ffc96964e19a69c09d5e9d4cd01`. Registró 16 min de reloj y 0,10 h IA atribuidas a la sesión que abrió el RED. El relevo dejó el uso de GREEN sin atribución.

## Archivado 2026-12-11 — T-04 · Evidencia (bytes sin cambios)

SHA-256 del bloque: `1864d865be6ba32395d650d5db5f8a97d199c9dbb655f316aab677adacd1e3ed`.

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

## Archivado 2026-12-11 — T-05 · Evidencia (bytes sin cambios)

SHA-256 del bloque: `133bf27feb48930115274b3d083691091c746d297f4d30478462921efc885ba6`.

**Evidencia GREEN (2026-12-09)**

- `python -m pytest -q agent-kits/shared/test_mcp_client_errores.py` → `58 passed in 4.39s` (exit 0).
- `python -m pytest -q agent-kits/shared/test_mcp_client.py` → `25 passed in 2.16s` (exit 0).
- Las reglas sintéticas verifican el mensaje completo, incluidas las líneas múltiples. El cliente aplaza las llamadas por instancia con el reloj monótono y devuelve el plazo restante. Un 429 con `Retry-After` ausente o inválido aplica 1 s. Las sondas adicionales comprobaron fechas HTTP, valores grandes, el aviso en una notificación 202 y la entrega incierta de escrituras ante 502/504.
- Las pruebas del cliente, transporte HTTP, neutralidad del núcleo y salida de red devolvieron `188 passed in 122.67s`. Las 96 pruebas del cliente y transporte midieron 87 % de cobertura de líneas del módulo completo.
- Las pruebas de conservación de contenido y estimación de tokens devolvieron `58 passed in 28.69s`. `lint_plugin` devolvió `0 errores · 16 avisos` previos.
- `scope-check.py` contra el RED `4c091ab` devolvió exit 0. La base `1436aaa` señaló 33 archivos y cuatro criterios modificados antes de GREEN.
- `usage-meter` persistió 0,05 h IA y 3 min de reloj, con cobertura completa de la ventana Codex `win-faadb11f84ce42f7b6460bd0ba9d12c1`.

## Archivado 2026-12-11 — T-05 · Evidencia (bytes sin cambios)

SHA-256 del bloque: `a046349381b6c61c79554db92cf13c9f97f4de65907245102e4f6bcc92c44322`.

**Evidencia GREEN fix1 (2026-12-09)**

- m1 ✓ `re.fullmatch` recibe el texto completo hasta 8.192 caracteres. Si el mensaje supera el límite, conserva la clasificación `fallo` sin ejecutar las reglas.
- `python -m pytest -q agent-kits/shared/test_mcp_client_errores.py` → `59 passed in 3.66s` (exit 0). `python -m pytest -q agent-kits/shared/test_mcp_client.py` → `29 passed in 1.65s` (exit 0).
- El tiempo IA del fix1 se contabilizó en la ventana compartida de T-03.

## Archivado 2026-12-11 — T-26 · Evidencia (bytes sin cambios)

SHA-256 del bloque: `dfe9bee90d50525a8901f18fb184c2ef816c737570d559825764457c3b88aa7c`.

**Evidencia de la pasada RED (2026-12-10)**

- Los dos fuzz de superconjunto de `test_redact_para.py` (semillas 7 y 11) dieron `2 passed in 12.96s` (exit 0), con cero detecciones y salidas idempotentes, incluido el cuerpo y el hash de `preparar_envio`.
- La sonda dirigida de JSON serializado en cinco capas falla por aserción en las tres APIs. El oráculo responde `invalid_capture_text` con `Serialized privacy input exceeds its scan budget` para el texto que el cliente devuelve. El oráculo anterior acepta ese mismo caso.
- La ficha y las tres pruebas de deriva dieron `4 passed in 1.71s` (exit 0). Los dos SHA-256 se verificaron contra `git show 83a2374:server/memory_platform/privacy.py`. `privacy-oracle-drift.py` dio `OK` sobre una copia temporal de ese blob (exit 0).
- `usage-meter start --runtime codex` guardó el marcador de T-26 con `ficheros: 0`. La ventana sigue abierta y la pasada RED queda sin medición validada.

## Archivado 2026-12-11 — T-26 · Evidencia (bytes sin cambios)

SHA-256 del bloque: `c7d561248bea0f62c059806deb84cb05acb9eeb7ade57762126a03453fbccb79`.

**Evidencia de la pasada GREEN (2026-12-10)**

- Rechazo local (*fail-closed*). El servidor devuelve 422 por exceso de reescaneo incluso para JSON sin secretos. Las tres API comprueban el presupuesto sobre la salida redactada, porque las sustituciones pueden cambiar tanto el tamaño del texto como el coste de sus capas. Si se supera el tope, `RedaccionInvalida` con código `estructura_excede` aborta antes de serializar el cuerpo y calcular su hash. Se conserva el contenido de las salidas admitidas y se evita recortar texto válido para forzar su envío.
- El presupuesto es cuatro veces el total de caracteres de los valores de texto de la salida. Se comparte entre ellos y se descuentan únicamente las cadenas que aparecen al decodificar JSON. Los topes de nodos, profundidad y anidamiento mantienen lineal la validación. La sonda adicional confirmó el límite exacto compartido, el rechazo al faltar un carácter y la exclusión de las claves. También comprobó que la redacción puede liberar consumo o reducir el presupuesto disponible.
- La regresión de las tres API dio `3 passed, 578 deselected in 0.89s` (exit 0). Los fuzz con semillas 7 y 11 dieron 0 detecciones y conservaron la idempotencia de las salidas, el cuerpo y su hash.
- Verificación de T-26 y suite `agent-kits/shared/test_redact*.py` sobre `test_redact.py`, `test_redact_para.py`, `tests/test_copias_declaradas.py` y `tests/test_redact_corpus_de_no_regresion_y_coste_lineal.py`. `python -m pytest -q -n 2 -m "not serie"` dio `1404 passed in 105.36s (0:01:45)`. `python -m pytest -q -m serie` dio `34 passed, 1404 deselected in 114.30s (0:01:54)`. Ambos lotes salieron con código 0.
- `python tests/integration/privacy-oracle-drift.py` con `KAIROS_REPO_DIR` en el checkout local de knowledge-graphs, descendiente de 83a2374, dio `privacy-oracle-drift: OK la copia vendorizada (commit 83a2374eea47) coincide: sha256 502f0c3d79c204525b6d86f4dd49ff46042c28647db9d5d35d59184ce14c778b` (exit 0). Se verificaron ambos SHA-256 contra el blob de 83a2374 y la igualdad de la copia normalizada a LF.
- `usage-meter close --runtime codex` persistió el cierre (exit 0) y pasó T-26 a `en-revision`. Registró 0,10 h IA de la sesión que abrió RED y 17 min de reloj, con cobertura parcial por el relevo de sesión. GREEN queda sin medición de tokens.
- `ledger-lint.py` dio 0 incoherencias con el aviso de tamaño del ledger. `lint_plugin.py` dio 0 errores y los 16 avisos previos. `scope-check.py --base 1436aaa` clasificó ambos cambios de GREEN en alcance y salió con código 1 por 33 archivos ya presentes en el diff de la rama y cuatro criterios modificados en T-04, T-07, T-11 y T-12 antes de esta pasada.

## Archivado 2026-12-11 — T-06 · Evidencia (bytes sin cambios)

SHA-256 del bloque: `30471746453129c4efa2a3116d41abbd6a56a433d7e6dfc836b5c153473bdd4b`.

**Evidencia GREEN (2026-12-10)**

- `python -m pytest -q skills/knowledge-services/scripts/test_kairos_salud.py` devolvió `65 passed in 1.87s` (exit 0).
- `python -m pytest -q skills/knowledge-services/scripts/test_backends_init.py skills/knowledge-services/scripts/test_knowledge_sync.py` devolvió `64 passed in 13.37s` (exit 0). El control exige exactamente `__init__.py` y `kairos.py`, bloquea los accesos a red y configuración durante la carga y confirma que `adaptador-prueba` no se resuelve en `BACKENDS_DIR`.
- `test_nucleo_sin_backend_concreto.py`, `test_retired_backends_absent.py`, los tres `test_mcp_client*.py` y `test_mcp_fake_server.py` devolvieron `158 passed in 16.66s` (exit 0), incluida la comprobación de que un plazo vencido impide abrir red. `tests/test_hook_network_egress.py` devolvió `91 passed in 54.02s` (exit 0).
- `export-interop.py --check` confirmó 84 ficheros al día y `lint_plugin.py` dio 0 errores y los 16 avisos previos. `scope-check.py --base bd250f0` devolvió exit 0. La base `1436aaa` devolvió exit 1 por 33 ficheros fuera de alcance y cuatro criterios modificados antes de GREEN.
- `usage-meter` persistió la ventana GREEN `win-399fcb90bb254aee81fb2294a352b6c1` y dejó T-06 en `en-revision`. Registró 9 min de reloj y 0,13 h IA con cobertura parcial y atribución por proyecto.

## Archivado 2026-12-11 — T-06 · Evidencia (bytes sin cambios)

SHA-256 del bloque: `9bbd40a9d452359c4da1cb786f8df072582a5f2691399c7e5f9776ab6dc1bd3f`.

**Evidencia GREEN del fix1 (2026-12-10)**

- I1. Cada credencial consulta su propio `tools/list`. Un 401 de lectura degrada solo lectura si la clave de escritura está sana. Las tres regresiones del fix1 devolvieron `3 passed in 2.41s` (exit 0).
- `test_kairos_salud.py` devolvió `66 passed in 1.33s`. `test_backends_init.py` y `test_knowledge_sync.py` devolvieron `64 passed in 10.92s`. Ambos lotes salieron con código 0.
- `usage-meter` persistió `win-175512f9bd9647c8a251ab2d79812a02` con 0,08 h IA y 5 min de reloj, cobertura completa y atribución por sesión. La ventana se solapa con T-07 y se contabiliza una vez. T-06 quedó `en-revision`.

## Archivado 2026-12-11 — T-07 · Evidencia (bytes sin cambios)

SHA-256 del bloque: `d875c85f2d6d8efea3cebb078dfd9c580f52532822df481ec32890813de38799`.

**Evidencia GREEN (2026-12-10)**

- `test_kairos_lectura.py` devolvió `14 passed in 13.83s`. `test_knowledge_router_multi.py` devolvió `6 passed in 3.56s`. Ambos salieron con código 0.
- `test_knowledge_router_read.py`, `test_knowledge_router.py`, `test_knowledge_find.py`, `test_knowledge_approved_retrieval.py` y `test_nucleo_sin_backend_concreto.py` devolvieron `204 passed, 1 skipped in 120.81s` (exit 0). Windows omitió el caso que requiere crear un enlace simbólico.
- `test_kairos_salud.py`, `test_backends_init.py`, los tres `test_mcp_client*.py` y `test_hook_network_egress.py` devolvieron `270 passed in 71.49s` (exit 0). La conservación de párrafos y la estimación de tokens devolvieron `56 passed in 116.51s` (exit 0).
- Ocho casos con un solo backend coincidieron con `a6823c2` byte a byte en stdout y stderr, con el mismo código de salida. El proceso de la sonda terminó en 0,75 s con ocho hilos bloqueados y un plazo de 350 ms. La sonda de `--contexto` llamó a `context` con la clave de lectura y conservó el acierto parcial marcado como dato no confiable.
- Interop verificó 84 ficheros al día y `lint_plugin.py` devolvió 0 errores y 16 avisos previos. `scope-check.py --base HEAD` pasó. La base histórica `1436aaa` sigue marcando 33 ficheros y cuatro criterios anteriores a GREEN.
- `usage-meter` persistió `win-66ba7ee324764964b9c3a3da118ada61` con atribución por sesión y cobertura completa. Midió 13 min de reloj y 0,14 h IA para GREEN. T-07 quedó `en-revision`.

## Archivado 2026-12-11 — T-07 · Evidencia (bytes sin cambios)

SHA-256 del bloque: `2f495149b6db675417a925774310633d5caf3f7fd1f8bc29a8ba475eb79c6b22`.

**Evidencia GREEN del fix1 (2026-12-10)**

- m1 y m2. El router conserva cada versión con su procedencia y lanza un hilo por backend bajo el plazo común. El noveno backend entrega su acierto con los otros ocho bloqueados.
- `test_kairos_lectura.py` devolvió `14 passed in 10.13s`. `test_knowledge_router_multi.py` devolvió `8 passed in 3.05s`. Ambos salieron con código 0.
- `test_knowledge_router_read.py`, `test_knowledge_router.py`, `test_knowledge_find.py`, `test_knowledge_approved_retrieval.py` y `test_nucleo_sin_backend_concreto.py` devolvieron `204 passed, 1 skipped in 89.52s` (exit 0). Windows omitió el caso que requiere crear un enlace simbólico.
- `test_kairos_it_harness.py`, `test_mcp_fixture_backend.py` y `test_hook_network_egress.py` devolvieron `106 passed in 81.86s` (exit 0). La conservación de párrafos y estimación de tokens devolvieron `56 passed in 21.09s` (exit 0).
- La salida con un solo backend coincidió byte a byte en stdout y stderr frente a `f01eb9c`, con el mismo código de salida, en 12 casos de CLI. La sonda cubrió aciertos de distintas versiones, respuesta parcial, fallo, respuesta vacía, falta de permiso y plazo agotado, en texto y JSON.
- Interop verificó 84 ficheros al día y `lint_plugin.py` devolvió 0 errores y 16 avisos previos. El alcance del fix1 pasó contra `HEAD`. La base histórica `1436aaa` sigue señalando 33 ficheros fuera de alcance y cuatro criterios modificados antes de GREEN.
- `usage-meter` persistió `win-4520f1ab91b64c7fadb9ae1dc0f0af3e` y dejó T-07 `en-revision`. La evidencia de T-06 recoge la medición compartida.

## Archivado 2026-12-11 — T-08 · Evidencia (bytes sin cambios)

SHA-256 del bloque: `cc24eddda80dd4f4e9ae19fc54493b0a84397aa7035e1296396ddbfce1c562e6`.

**Evidencia GREEN (2026-12-10)**

- `python -m pytest -q skills/knowledge-services/scripts/test_mcp_fixture_backend.py` devolvió `2 passed in 4.14s` (exit 0) tras consolidar el adaptador.
- Nombre del plan corregido a `mcp_fixture.py` según la convención de `backends/__init__.py`, que normaliza el guion de `type: "mcp-fixture"` a un guion bajo. El fichero contiene el adaptador completo.
- `git diff --stat master -- skills/knowledge-services/scripts/knowledge-sync.py skills/knowledge-services/backends/__init__.py` salió vacío (exit 0). También salió vacío contra la base `1436aaa`. Contra el commit RED `45aa9e9`, el diff de esos dos archivos y `agent-kits/shared/mcp-client.py` salió vacío (exit 0).
- `test_nucleo_sin_backend_concreto.py`, `test_backends_init.py` y `test_retired_backends_absent.py` devolvieron `15 passed in 33.10s` (exit 0).
- `export-interop.py --check` devolvió `84 ficheros al día` (exit 0). `lint_plugin.py` devolvió `0 errores · 16 avisos` previos (exit 0).
- `scope-check.py --base 45aa9e9` devolvió 0 archivos fuera de alcance (exit 0). Con `--base 1436aaa` volvió a señalar los 33 archivos y cuatro criterios anteriores a T-08 (exit 1).
- `usage-meter` persistió `win-3563274d883d4cae89c976251306c6f5` con cobertura completa y atribución por sesión. Midió 0,07 h IA y 5 min de reloj para GREEN.
- `usage-meter` midió 0,02 h IA y 3 min de reloj para el ajuste (`win-19d3c4c92bbc4288b0a36672595b55b2`).

## Archivado 2026-12-11 — T-09 · Evidencia (bytes sin cambios)

SHA-256 del bloque: `6b3a2891341416bbf36579262455392e34134e7433db23fcb1da88182621b8be`.

**Evidencia GREEN (2026-12-10)**

- `python tests/integration/kairos-it.py --fase lectura` sin variables devolvió `kairos-it: OMITIDO (faltan KAIROS_IT_*)` (exit 0).
- `python -m pytest -q tests/test_kairos_it_harness.py` devolvió `13 passed in 38.10s` (exit 0). Con el servidor falso se observó `kairos-it: OK 5 comprobaciones` (exit 0) y `kairos-it: FALLO lectura: La consulta MCP falló (tool_error, fallo)` (exit 1). La suite verificó la privacidad y la limpieza de claves, el nonce y el estado de `.claude/`.
- Se comprobó `capture_mode=off` en lectura con el servidor falso. El rechazo en fases que escriben eventos se verificará en T-20.
- `python -m pytest -q tests/test_hook_network_egress.py` devolvió `91 passed in 124.00s (0:02:03)` (exit 0). Con DNS y conexiones interceptados, un destino público solo llegó al intento de conexión por HTTPS con `KAIROS_IT_ALLOW_REMOTE=1`.
- `lint_plugin.py` devolvió `0 errores · 16 avisos` previos (exit 0). `scope-check.py` devolvió 0 archivos fuera de alcance con base `ad0347e` (exit 0). Con base `1436aaa` señaló 33 archivos ajenos a esta pasada (exit 1).
- `usage-meter` persistió `win-4ca1a9a8508e4d3c93b475362ef538b7` con cobertura completa y atribución por sesión. Midió 0,05 h IA y 5 min de reloj para GREEN.

## Archivado 2026-12-11 — T-10 · Evidencia (bytes sin cambios)

SHA-256 del bloque: `a3c87ea3816b022c780b4b3952ecfc5fc1fdf5256987ea7fa8218a11e87a2b67`.

**Evidencia GREEN (2026-12-10)**

- Pytest de configuración, carga y neutralidad declarado en Verificación (Windows) → `32 passed, 1 skipped in 2.82s` (exit 0). Pasan los tres casos de ACL. `test_kairos_config.py` en Ubuntu (WSL) → `11 passed, 3 skipped in 9.39s` (exit 0). Pasa el caso POSIX y se omiten los tres de Windows.
- `python scripts/export-interop.py` → `84 ficheros escritos (codex + opencode)`. Con `--check` → `84 ficheros al día` (exit 0). El diff generado solo cambia las dos copias de `/setup`.
- `tests/test_export_interop.py`, `tests/test_lint_plugin.py`, conservación de párrafos, tamaño de skills, snapshot y contexto (Windows) → `247 passed, 2 skipped in 158.94s` (exit 0). Interop, linter y snapshot en Ubuntu (WSL) → `156 passed in 142.44s` (exit 0), incluidas las dos pruebas de enlaces omitidas en Windows por falta de privilegio.
- `python scripts/lint_plugin.py` → `10 agentes · 0 errores · 16 avisos` (exit 0). Los 16 avisos ya existían.
- `test_kairos_salud.py`, `test_kairos_lectura.py` y `tests/test_hook_network_egress.py` → `171 passed in 103.04s` (exit 0).
- `scope-check.py --base HEAD` → 6 ficheros en alcance, 0 fuera y 0 criterios alterados (exit 0). La comparación histórica `--base 1436aaa` sigue en exit 1 por 33 ficheros fuera de alcance y cuatro criterios modificados en commits previos.
- En el paso 5-sexies se reemplaza la afirmación de que el plugin no incluye adaptadores por la configuración por `type`. La plantilla y `id_prefix` se guardan tras validar cuando se activa un backend. El aviso de grupo usa el estado local y `/doctor` concentra la comprobación en vivo.
- `usage-meter` registró `win-7b9cbb4dab5f468493a8a570c5b73b0a` con cobertura completa y atribución por sesión. GREEN registró 0,14 h IA y 10 min de reloj.

## Archivado 2026-12-11 — T-10 · Evidencia (bytes sin cambios)

SHA-256 del bloque: `c06040c9886d558b2aec5932908ac2f06db4c3639b1ed09ea3c9d4a56048798c`.

**Evidencia GREEN fix1 (2026-12-10)**

- I1 y m1 ✓ La DACL permite lectura, `WRITE_DAC` y `WRITE_OWNER` solo al propietario, SYSTEM y Administrators. La validación también rechaza `st_nlink > 1`. Las pruebas de salud y lectura comparten la preparación de claves ficticias privadas con las pruebas de configuración. Antes del ajuste a las fixtures, 21 casos fallaron porque las claves heredaban permisos ajenos a la lista blanca.
- I2 ✓ `backends/README.md` y `docs/agents/CONTRACTS.md` documentan el esquema de `campos_config()` y la entrada, salida y efectos de `validar_config(cfg, raiz)`.
- m2 ✓ El párrafo del aviso de grupo y la instrucción para las demás capacidades de 5-sexies amplían el reemplazo registrado en el GREEN anterior. Recuperan `--consultar-servidor` con autorización explícita y destino loopback, y la indicación de evitar el descubrimiento de red. La consulta en vivo selecciona el backend autorizado con `--backend <id>`.
- Pytest de los seis puntos de fix1 → `17 passed, 266 deselected in 9.39s`. Verificación de configuración, carga y neutralidad junto con `test_kairos_doctor.py` tras ajustar las fixtures → `62 passed, 1 skipped in 13.31s`. En Ubuntu, `test_kairos_config.py` y el caso POSIX de `/doctor` → `23 passed, 4 skipped in 17.23s`. Windows ejecutó los cuatro casos de ACL real y Ubuntu ejecutó los dos casos POSIX omitidos en Windows.
- `python scripts/export-interop.py` → `84 ficheros escritos (codex + opencode)`. El diff de interop contiene las dos copias de `/setup`. `--check` → `84 ficheros al día` (exit 0). `test_export_interop.py`, `test_lint_plugin.py`, contexto, snapshot, conservación de párrafos, tamaño de skills y eficiencia → `262 passed, 2 skipped in 119.65s`. Se confirmaron los casos de enlaces omitidos en Windows en Ubuntu → `4 passed in 8.56s`.
- `python scripts/lint_plugin.py` → `10 agentes · 0 errores · 16 avisos` previos. `evals/check.py` → `228 casos · 0 errores`. `scope-check.py --base HEAD` → exit 0. La base histórica `1436aaa` devuelve exit 1 por los 33 ficheros y cuatro criterios de commits anteriores.
- `usage-meter` (Codex) registró 0,17 h IA y 11 min de reloj para la pasada conjunta, con cobertura parcial y atribución por proyecto. Ventana `win-bd79042dd58b488dbacc4f5faf2e0277`.

## Archivado 2026-12-11 — T-10 · Evidencia (bytes sin cambios)

SHA-256 del bloque: `e00781ae47c4bef576dd67830c4cc835755d7f502112beee973facca06548800`.

**Evidencia GREEN fix2 (2026-12-10)**

- I3 y m7 ✓ La DACL acepta `OWNER RIGHTS` (`S-1-3-4`) y rechaza escrituras de datos o atributos, anexado y borrado concedidos a un SID ajeno a la lista blanca. `escribir_clave_privada` usa `os.mkdir(0o700)` en Windows con Python 3.13 o posterior y conserva `icacls` en versiones anteriores. Las concesiones de lectura para terceros se prueban con ACL reales. La ruta con `..` sigue apuntando a una clave privada existente.
- m8 ✓ La CLI genérica resuelve `--root` y exige un directorio existente antes de invocar el adaptador. Los párrafos de `backends/README.md` y `docs/agents/CONTRACTS.md` precisan que se pasa un `Path` absoluto y resuelto para que los adaptadores puedan comparar rutas con la raíz canónica.
- Regresiones `-k fix2` → `10 passed, 35 deselected in 0.50s`. Verificación de configuración, carga y neutralidad en Windows → `59 passed, 1 skipped in 2.36s`. Ubuntu (WSL), configuración y caso POSIX de `/doctor` → `40 passed, 6 skipped in 15.24s`.
- `test_export_interop.py` y `test_lint_plugin.py` → `121 passed, 1 skipped in 52.49s`. Conservación de párrafos, tamaño, contexto y cifras publicadas → `155 passed in 82.29s`. Snapshot de fuentes y presupuesto de contexto → `48 passed, 1 skipped in 7.56s`. Los casos de enlaces omitidos en Windows pasaron en WSL (`3 passed in 6.49s` para interop y `1 passed in 5.79s` para snapshot).
- `export-interop.py --check` → `84 ficheros al día`. `lint_plugin.py` → `10 agentes · 0 errores · 16 avisos` previos. `evals/check.py` → `228 casos · 0 errores`. `scope-check.py --base HEAD` → exit 0. La base histórica `1436aaa` conserva 33 ficheros fuera de alcance y cuatro criterios modificados en commits previos (exit 1).
- `usage-meter` (Codex) registró 0,11 h IA y 12 min de reloj, con cobertura completa y atribución por sesión (`win-345c6d20094243efbf6a99e3984288a1`). Incluye la verificación de T-11 y deja T-10 `en-revision`.

## Archivado 2026-12-11 — T-11 · Evidencia (bytes sin cambios)

SHA-256 del bloque: `6d47857310a9d51f0a7456fe22de7a60e0fed20e91eed61026ab63b4ead0b40f`.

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

## Archivado 2026-12-11 — T-11 · Evidencia (bytes sin cambios)

SHA-256 del bloque: `65026376c364ed25c9837e31d1453dac145d02f57f63ad82de75c5347c0270d6`.

**Evidencia GREEN fix1 (2026-12-10)**

- m3 y m4 ✓ Una capacidad con nombre y estado desconocido aparece como aviso con su estado y un remedio. La excepción de `health()` conserva el tipo y pasa su mensaje por `_sanear_detalle`. La descripción de `health.capacidades` del GREEN anterior se amplía en el contrato y las referencias ES/EN para explicar el aviso. La referencia ES mide 10.792 caracteres, cifra recogida en los dos documentos de eficiencia.
- Verificación principal (`test_kairos_doctor.py`, `test_doctor.py`, `test_capabilities.py` y `test_doctor_notes_in_docs.py`) → `282 passed, 1 skipped in 186.95s`. El caso del bit ejecutable pasó en Ubuntu (véase T-10). `test_kairos_doctor.py` también pasó en la repetición con las claves ficticias privadas.
- `test_hook_network_egress.py`, `test_kairos_salud.py`, `test_kairos_lectura.py` y `test_kairos_it_harness.py` → `184 passed in 101.45s`. Las cifras publicadas (`test_outbox_red_line_and_published_figures.py`) → `7 passed in 9.21s`.
- `usage-meter` (Codex), ventana `win-5d59b7c35ca746a1b00a49add3c646d9`. Registra la misma pasada conjunta de 0,17 h IA y 11 min de reloj, con cobertura parcial y atribución por proyecto.

## Archivado 2026-12-11 — T-12 · Evidencia (bytes sin cambios)

SHA-256 del bloque: `b18850334817515e0715bc9c21d044c4d529325fc460aaf91e4801c52cf8ba61`.

**Evidencia GREEN (2026-12-10)**

- `test_delivery.py` devolvió `32 passed in 6.17s`. Los topes cuentan registros reclamados y llamadas, y comprueban el plazo antes de consultar, enviar o reconciliar. Si se agota el presupuesto después de un conflicto, se conserva la conciliación pendiente para el próximo drenaje.
- `test_outbox.py`, `test_outbox_red_line_and_published_figures.py` y `test_knowledge_sync_replay.py` devolvieron `75 passed, 2 skipped in 9.32s`. Windows omitió una prueba de enlaces simbólicos y otra de permisos POSIX. El `git diff --stat master` de `outbox.py` y `knowledge-sync.py` salió vacío.
- `test_backends_init.py`, `test_nucleo_sin_backend_concreto.py` y `test_retired_backends_absent.py` devolvieron `23 passed in 3.36s`. `test_hook_network_egress.py` devolvió `91 passed in 47.85s`. Las pruebas de conservación de prosa y tamaño devolvieron `78 passed in 9.12s`.
- `export-interop.py --check` confirmó 84 ficheros al día. `lint_plugin.py` devolvió 0 errores y los 16 avisos previos. `evals/check.py` devolvió 228 casos y 0 errores. `scope-check.py --base HEAD` devolvió 0 archivos fuera de alcance. Con base `1436aaa` siguen los 33 archivos y cuatro criterios de commits anteriores (exit 1).
- `usage-meter` registró 0,10 h de IA y 7 min de reloj para GREEN, con cobertura completa y atribución por sesión (`win-478d48f836b54226a57cb33037ae89d7`).

## Archivado 2026-12-11 — T-12 · Evidencia (bytes sin cambios)

SHA-256 del bloque: `b26996707bf1e7281445e05b169458a46a44f31fe89dede53c580fc057d1fb90`.

**Evidencia GREEN fix1 (2026-12-10)**

- I2. El tope de lectura de sobres nuevos va de 32 a 256 por drenaje según `max_registros`. El motor reserva parte del plazo para entregar y el índice local conserva el trabajo entre drenajes. Mientras quede algún sobre por clasificar solo permite reclamar la versión 1 de un grupo. Con 70 sobres y una v2 detrás de una v3 del mismo grupo, la sonda reclamó `[0, 0, 1]` y eligió v2. Con 63 sobres en backoff y uno elegible, el cursor dio `[0, 1]`.
- Sonda en Windows con 2.000 sobres, 2.000 grupos, 5 s, un registro y dos llamadas por drenaje. El primer drenaje entregó 1 registro en **1,825 s** y el segundo entregó 1 en **1,708 s**. Cada vuelta abrió 32 cuerpos para el índice, hizo 2 llamadas al consumidor y registró 2 `os.listdir` en la reclamación. En RED se entregaron 0 registros en 5,032 s.
- La inspección de nombres y metadatos se corta por tiempo. `outbox.reclamar(clave=…)` aún enumera `processing/` y `outbox/` al reclamar. Eliminar esas dos enumeraciones exigiría cambiar esa primitiva en `outbox.py`. El comando `git diff --stat master -- agent-kits/shared/outbox.py skills/knowledge-services/scripts/knowledge-sync.py` devolvió salida vacía (exit 0).
- m1 y m3. La causa persistida sustituye secuencias ANSI y controles Unicode por espacios y se corta a 400 caracteres. El plazo del 429 y el de cuota viven por credencial. La cuota permite conciliar y los sobres cedidos conservan el contador de intentos.
- `python -m pytest -q skills/knowledge-services/scripts/test_delivery.py` → `37 passed in 31.14s` (exit 0). `python -m pytest -q agent-kits/shared/test_outbox.py tests/test_outbox_red_line_and_published_figures.py skills/knowledge-services/scripts/test_knowledge_sync_replay.py` → `75 passed, 2 skipped in 19.77s` (exit 0).
- `usage-meter` midió el GREEN conjunto de T-12 y T-13 en **0,19 h IA y 14 min de reloj**, con cobertura completa y atribución por sesión (`win-0949a770958946af86800d9300b0f517`).

## Archivado 2026-12-11 — T-12 · Evidencia (bytes sin cambios)

SHA-256 del bloque: `8be887db72e9dd188c2c5512ef78e14132cce1030ddcf202a103cde41f700c97`.

**Evidencia GREEN fix2 (2026-12-10)**

- m7. El índice SQLite de `.delivery` registra el grupo y la versión al encolar. El drenaje combina esos metadatos con el recorrido acotado de los sobres anteriores. Si quedan sobres sin clasificar conserva el filtro de primera versión de M1.
- `sonda_hot.py` con 100 sobres iniciales, 40 altas por vuelta y hasta 8 registros por drenaje → v2 enviada en la vuelta `[0]`, tras **1 drenaje**, con **9 envíos** en total y **133 pendientes**. El RED comprueba además que la v2 con una v1 pendiente nunca se reclama.
- `python -m pytest -q skills/knowledge-services/scripts/test_delivery.py` → `38 passed in 37.71s` (exit 0).
- `python -m pytest -q agent-kits/shared/test_outbox.py tests/test_outbox_red_line_and_published_figures.py skills/knowledge-services/scripts/test_knowledge_sync_replay.py` → `75 passed, 2 skipped in 11.52s` (exit 0). `git diff --stat master -- agent-kits/shared/outbox.py skills/knowledge-services/scripts/knowledge-sync.py` → salida vacía (exit 0).
- `usage-meter` (Codex) → `0,11 h IA`, `11 min` de reloj, con cobertura completa y atribución por sesión (`win-7d7f4c3a023c4a0fb03e0b54fca11e74`). La ventana se solapa con la de T-13.

## Archivado 2026-12-11 — T-13 · Evidencia (bytes sin cambios)

SHA-256 del bloque: `9da8f28ae1d690b03fb711b3e7278d91a1425d5200b6f8a244bd3a3f6c5c8ab2`.

**Evidencia GREEN (2026-12-10)**

- `python -m pytest -q skills/knowledge-services/scripts/test_delivery_acceso.py skills/knowledge-services/scripts/test_delivery.py` → `42 passed in 10.55s` (exit 0).
- Regresión con `test_kairos_doctor`, `test_kairos_salud`, `test_kairos_config`, `agent-kits/shared/test_doctor.py`, `test_nucleo_sin_backend_concreto`, `test_backends_init` y `tests/test_hook_network_egress.py` → `466 passed, 2 skipped in 276.93s` (exit 0). Los dos casos omitidos requieren permisos POSIX o el bit ejecutable. La repetición de `test_kairos_doctor` dio `14 passed in 2.58s`.
- El motor expone `estado()` con un umbral de 24 h por defecto. `/doctor` consume ese estado local y conserva las mismas peticiones de la sonda. T-20 integra el estado en la CLI episódica.
- `lint_plugin.py` → 0 errores, 16 avisos previos. `export-interop.py --check` → 84 ficheros al día. `scope-check.py --base HEAD` → 0 ficheros fuera de alcance y 0 criterios alterados. Con la base histórica `1436aaa`, informa de 33 ficheros fuera de alcance y 4 criterios modificados en commits previos al GREEN.
- `usage-meter` (Codex) registró 0,15 h IA y 9 min de reloj, con cobertura completa y atribución por sesión (`win-661e532589a646acb31a42e868ef67c3`).

## Archivado 2026-12-11 — T-13 · Evidencia (bytes sin cambios)

SHA-256 del bloque: `584e7bb39f621458e989ea8260da53333df1b0e805a1656536bcabba35687a34`.

**Evidencia GREEN fix1 (2026-12-10)**

- I1. El consumidor puede ofrecer `probar_acceso(cfg)`. Consume una llamada y su éxito confirma acceso para esa huella y ese proyecto durante el drenaje. Un 401 o un fallo de configuración retiene el sobre. Una sonda y seis llamadas de entrega bastaron para los tres registros de un proyecto nuevo.
- I3. El estado inspecciona hasta 256 entradas en 0,25 s de presupuesto y usa el tiempo que quede de `health()` si es menor. Cuenta las marcas ilegibles y señala la inspección parcial. La sonda con **2.000 marcas** leyó **3** y confirmó un pendiente de **90.008 s** en **0,269 s**, incluida la última lectura que ya estaba en curso. En RED recorrió las 2.000 en 82,435 s.
- m2 y m4. Toda marca de credencial nueva usa SHA-256, incluso si el valor recibido ya tiene forma hexadecimal de 64 caracteres. Al encontrar una marca histórica de la credencial actual, el motor la migra antes de decidir el bloqueo. `.delivery` corrige sus permisos también si ya existía. La prueba Windows verificó la retirada de Everyone en la DACL real.
- `python -m pytest -q skills/knowledge-services/scripts/test_delivery_acceso.py skills/knowledge-services/scripts/test_delivery.py` → `58 passed in 27.74s` (exit 0). `test_kairos_doctor.py` → `16 passed in 2.57s` (exit 0).
- La repetición conjunta de `test_delivery.py`, `test_delivery_acceso.py` y `test_kairos_doctor.py` sobre el código final dio `74 passed in 67.83s` (exit 0).
- `test_kairos_salud.py`, `agent-kits/shared/test_doctor.py`, `test_nucleo_sin_backend_concreto.py`, `test_backends_init.py` y `tests/test_hook_network_egress.py` → `421 passed, 1 skipped in 376.82s` (exit 0).
- Las pruebas de conservación de prosa y de tamaño dieron `93 passed in 52.87s`. `lint_plugin.py` dio 0 errores y los 16 avisos previos. `export-interop.py --check` confirmó 84 ficheros al día y `evals/check.py` dio 228 casos sin errores. `scope-check.py --base HEAD` salió con 0 archivos fuera de alcance. Con base `1436aaa` conserva los 33 ficheros y cuatro criterios modificados en commits previos.

## Archivado 2026-12-11 — T-13 · Evidencia (bytes sin cambios)

SHA-256 del bloque: `87e34574db8c970681074bdf261d98af8d390e7a264d861bf2f1e6a35b99bc3a`.

**Evidencia GREEN fix2 (2026-12-10)**

- I4. El motor indexa la fecha del primer resultado `pendiente`. La consulta busca por fecha y verifica que el sobre siga activo. El RED cubre la recarga y la caída tras completar el sobre, y obtiene la antigüedad esperada con un máximo de 8 entradas del directorio en ambos casos.
- `sonda_m8.py` con 2.000 marcas `.pendiente` escritas directamente en el formato anterior → tres consultas parciales con antigüedad `None`. Leen **11, 17 y 19** marcas en **0,260, 0,263 y 0,264 s**. La inspección del formato anterior sigue acotada y puede omitir la marca más antigua hasta que el drenaje vuelva a conciliarla e indexarla.
- Control de M8 con **42 pendientes registrados mediante el motor** → tras recargar, las tres consultas devuelven **200.000 s**, `parcial: False` y **0 lecturas de marcas** en **0,081, 0,007 y 0,007 s**.
- `sonda_fila.py` → **1 fila de entrega degradada** con un pendiente de al menos **55 h** con plazo disponible, y **1 fila de entrega degradada** con «Estado local de entrega sin comprobar: plazo agotado» al vencerse el plazo. El test m6 comprueba también el plazo total de 1 s.
- `python -m pytest -q skills/knowledge-services/scripts/test_delivery_acceso.py skills/knowledge-services/scripts/test_delivery.py` → `61 passed in 59.41s` (exit 0). Con `test_kairos_doctor.py` incluido → `78 passed in 70.77s` (exit 0).
- `python -m pytest -q skills/knowledge-services/scripts/test_kairos_salud.py agent-kits/shared/test_doctor.py skills/knowledge-services/scripts/test_nucleo_sin_backend_concreto.py tests/test_hook_network_egress.py` → `414 passed, 1 skipped in 392.86s` (exit 0).
- `lint_plugin.py` → `0 errores · 16 avisos` previos. `export-interop.py --check` → 84 ficheros al día. `scope-check.py --base HEAD` → 0 ficheros fuera de alcance. Con base `1436aaa`, siguen los 33 ficheros y cuatro criterios modificados en commits previos.
- `usage-meter` (Codex) → `0,10 h IA`, `11 min` de reloj, con cobertura completa y atribución por sesión (`win-56f99362ad1644e4b844ccd900e337c0`). La ventana se solapa con la de T-12.

## Archivado 2026-12-11 — T-17 · Evidencia (bytes sin cambios)

SHA-256 del bloque: `374b43e459d3e7e6b178d05e05b3f8716fd6789fa5e08d5f7f0ebd3c6f811de2`.

**Evidencia** (GREEN · 2026-12-10)

- `python -m pytest -q agent-kits/shared/test_schema_subset.py` (exit 0).

  ```text
  .......................................................                  [100%]
  55 passed in 1.13s
  ```

- R-ADAPT comprobó el validador con el control existente de neutralidad. Las comprobaciones adicionales cubrieron el escape de JSON Pointer y la igualdad JSON de objetos, listas, números y booleanos en `uniqueItems`.
- `usage-meter` cerró la ventana `win-d2127b27f8a941ad83984c62fb0203e9` con 0,08 h IA y 15 min de reloj. La atribución conserva solo la sesión que abrió la ventana, por lo que la medición excluye la sesión GREEN.

## Archivado 2026-12-11 — T-18 · Evidencia (bytes sin cambios)

SHA-256 del bloque: `5e64ab57d2b426ff03556547f3553e6ef73865b49d0db38ca4c385c7c0dfec05`.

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

## Archivado 2026-12-11 — T-19 · Evidencia (bytes sin cambios)

SHA-256 del bloque: `6dfc730910320ad70dd666b4b54813ecbb3236e8f8d32650de6b48e03ad3aa22`.

**Evidencia** (GREEN · 2026-12-10)

- Fix1 (2026-12-11) · `164 passed in 44.06s`.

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

## Archivado 2026-12-11 — T-20 · Evidencia (bytes sin cambios)

SHA-256 del bloque: `247d6022098f648e0a7f3cddcfbb6f9f594812657e6af0001f7a9fcfb9d2d7f4`.

**Evidencia** (GREEN · 2026-12-10)

- Fix1 (2026-12-11) · `55 passed in 116.15s (0:01:56)` · `1 failed, 962 passed, 12 skipped in 1795.37s (0:29:55)` · `1 passed in 8.74s` · `616 passed, 1 skipped in 554.79s (0:09:14)`.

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
