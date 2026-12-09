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
