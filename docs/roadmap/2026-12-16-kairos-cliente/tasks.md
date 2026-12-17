---
generacion:                # ventana compartida con improvement-plan.md
  inicio: 2026-12-16T17:56:16Z
  fin: 2026-12-16T18:03:09Z
  fuente: estimado
  tokens_reales: null
  eur: null
  horas_ia: 0.1   # estimado a juicio: reloj de la ventana, sin tokens medidos (el meter degradó: sin transcripciones)
  duracion: 7m
  ratio_usado: 716989.5
estado: en-progreso
changelog: Added
verificacion: obligatoria   # cada T-XX lleva `- **Verificación**:`; lo exige ledger-lint (exit 1 si falta)
---

# Checklist de Tareas — Kairos desde el plugin: cliente robusto, journal útil y credenciales vía kairos-mem

| | |
|---|---|
| **Estado** | en-progreso |
| **Fecha** | 2026-12-16 |
| **Plan** | [`improvement-plan.md`](./improvement-plan.md) |
| **Diseño** | n/a |

> **Autorización.** El plan se aprueba el 2026-12-16 en virtud del objetivo del usuario («implementa todo incluyendo el análisis de oauth») y de su go sobre la evaluación del mismo día. Por eso el ledger nace `en-progreso`. No autoriza ninguna escritura fuera de la rama `feat/kairos-cliente`, ni crear claves o tokens, ni cambios en el servidor Kairos.

> **⚠️ Ledger canónico de progreso.** Este fichero es la **fuente única de verdad** del avance del plan. **Cualquier** implementador —el agente `implementer`, el chat principal, o un orquestador SDD externo— **debe** marcar aquí cada tarea (checkbox + estado) al completarla y actualizar el resumen. Los ledgers propios de otras herramientas son **espejo**, no fuente.

> **Reglas de ejecución (todas las tareas).** (1) **TDD con commits separados**: primero el commit RED (el test nuevo en rojo, con su salida anotada como `RED:` en el ledger) y después el commit GREEN; nunca juntos. (2) **Nombres de test que describen la conducta** (`test_un_422_desconocido_no_se_reencola`), no el artefacto ni la tarea. (3) **Sin red en los hooks** y sin red real en la suite: todo contra servidores falsos locales y fixtures. (4) **Fixtures de Kairos versionadas** con el commit de origen `6d8590b` (ya en el remoto de Kairos); no se vendoriza un commit no publicado. (5) **Comprobación de privacidad antes de cada commit**: `git grep --cached -lniE '<patrones de datos personales del usuario y la empresa, los de la regla de privacidad del repo>' -- . ':!.claude'` debe salir vacío (sin usuario, correos, empresa ni rutas locales en nada versionado; los informes de origen se citan por título). (6) Todo lo de Kairos entra por `backends/kairos.py` o el cliente MCP genérico; `test_nucleo_sin_backend_concreto.py` en verde. (7) Si una tarea toca `commands/`, `agents/` o `hooks/`: `python scripts/export-interop.py` y `--check`. (8) Al cerrar cada fase: revisión de dos lentes (A + B, y C donde se indica), 0 Critical/Important, Minor a deuda, y réplica de `ci.yml` en Linux (método en T-31). Implementa Claude (`implementer`) y revisa `reviewer` con opus; Codex está suspendido para implementar.

> **Cambio de reparto y versión mayor (usuario, 2026-12-16).** «Sí, cread kairos-mem», y después: «la separación de custom-agents y kairos-mem no hace falta que sea compatible con versiones anteriores, vamos a hacerlo limpio y bien con una versión v5.0.0 y v1.0.0 para kairos-mem». El plugin aparte `kairos-mem` v1.0.0 lleva el login con Google, el registro del MCP en los tres clientes, las skills, el transporte, la autenticación y la captura de sesiones. **No hay modo heredado ni clave `mp_`.** Se cancelan T-05, T-18, T-19, T-20, T-22, T-23, T-24, T-25, T-27 y T-28 (motivos en cada tarea) y entran T-35 (detección y contrato), T-36 (llamadas y errores tipados), T-37 (captura de sesiones solo de `kairos-mem`), T-38 (retirada de lo duplicado), T-39 (migración a la v5.0.0) y T-40 (marketplace, oferta de instalación en `/setup` y guarda contra dependencias duras de un backend en `plugin.json`; bloqueada externamente en el tag o SHA); T-04, T-26, T-29, T-30 y T-33 se reajustan. T-01 y T-02 no cambian. El adaptador `kairos` detecta `kairos-mem` (`KAIROS_MEM_BIN`, PATH, `~/.kairos/install.json`), negocia con `kairos-mem version --json` y llama con `kairos-mem call <tool> --json`; sin él, error claro «instala kairos-mem». **`agent-kits/shared/mcp-client.py` se queda** (genérico, lo usan otros backends): antes de retirar algo, grep de usuarios. Los contratos pasarán a vendorizarse desde `kairos-mem` v1.0.0 al publicarse.

> **Replanificación tras el reparto de la memoria (usuario, 2026-12-17; spec de Kairos `7edf6a6`, «Reparto de la memoria», CA-74 y CA-78 a CA-81).** El journal de sesión, la captura de turnos, la memoria de la reinyección, la búsqueda episódica, las candidatas del journal y el transporte de la memoria pasan a `kairos-mem` (plugin aparte, local primero), con el contrato de proveedor de memoria v1 (`daycry/kairos-mem@0e3496a`, `contracts/memory/v1/README.md`). Esa migración es otra iniciativa, **`memoria-proveedor`**, que se planifica aparte. Aquí se cancelan T-37 (captura), T-38 (retirada de lo duplicado), T-39 (migración a la v5.0.0) y T-40 (marketplace), que se absorben allí con la v5.0.0; T-35 negocia además `contracts.memory`; T-29 y T-30 pierden sus dependencias de lo cancelado. Se quedan en custom-agents canon, curator, categorías, doctrina, ledger e hitos, training, `redact.py` y `outbox.py`.

> **Pendientes externos declarados.** La delegación se construye y se prueba contra un doble local de la CLI que cumple el contrato fijado por el usuario. Hasta que `kairos-mem` v1.0.0 esté publicado y la imagen del servidor de Kairos fijada por digest quedan sin confirmar los valores reales de `contract` y `expires_at` y la fecha de publicación. Se cierran en T-33 (bloqueada, no bloquea el cierre de las fases 1-8). F6 (sincronizar el ledger con `team_work_write`) queda fuera: depende de K0.

> **Reglas de ejecución (recordatorio).** TDD con commits RED y GREEN separados; nombres de test que describen la conducta; sin red en los hooks; fixtures de Kairos versionadas con `6d8590b`; comprobación de privacidad antes de cada commit; Lente C donde se indica; réplica Linux al cerrar cada fase.
---

## Resumen de progreso

| Fase | Completadas | Total | Progreso | H. humanas (real/est) | H. IA ejec. (real/est) | Supervisión (real/est) | Tokens (real/est) |
| Fase 2 — Cliente MCP: User-Agent y errores (C-01, F1) | 2 | 3 | 66.7% | 0 / 8,9h | 0 / 4,8h | 0 / 1,2h | 0 / 3,44M |
| Fase 3 — `recertify` (C-03, F1) | 2 | 2 | 100.0% | 0 / 9,6h | 0 / 4,8h | 0 / 1,2h | 0 / 3,44M |
| Fase 4 — Journal útil (C-02, F1) | 0 | 5 | 0% | 0 / 16,8h | 0 / 8,4h | 0 / 2,1h | 0 / 6,02M |
| Fase 5 — Ergonomía del adaptador y relaciones de hitos (C-04, F2) | 6 | 6 | 100.0% | 0 / 26,9h | 0 / 14,4h | 0 / 3,6h | 0 / 10,32M |
| Fase 6 — Delegación en `kairos-mem` y `--status` (C-05, F3) | 2 | 5 | 40.0% | 0 / 9,8h | 0 / 6,3h | 0 / 1,6h | 0 / 4,51M |
| Fase 7 — Llamadas y errores tipados vía `kairos-mem` (C-06, F4) | 2 | 11 | 18.2% | 0 / 15,6h | 0 / 7,8h | 0 / 1,95h | 0 / 5,59M |
| Fase 8 — Cierre transversal (C-07, parte final) | 0 | 5 | 0% | 0 / 9,8h | 0 / 6,3h | 0 / 1,58h | 0 / 4,52M |
| Fase 9 — Validación contra `kairos-mem` v1.0.0 publicado (C-08, externa) | 0 | 1 | 0% | 0 / 4,8h | 0 / 3h | 0 / 0,75h | 0 / 2,15M |
| **TOTAL** | **16** | **40** | **40.0%** | **0 / 109,2h** | **0 / 60,3h** | **0 / 15,1h** | **0 / 43,22M** |
|------|------------|-------|----------|-----------------------|------------------------|------------------------|-------------------|
| Fase 1 — Cimientos transversales (C-07) | 2 | 2 | 100.0% | 0 / 7h | 0 / 4,5h | 0 / 1,12h | 0 / 3,23M |

> **Imputación externa opcional.** El adaptador elegido recibe las mediciones disponibles y aplica su contrato de jornada, supervisión e idempotencia. No inventes tiempo real ni recalcules horas fuera de su dueño; sin integración los datos permanecen locales.

> Las cifras llevan ya el margen del 20 % y la revisión/corrección de cada característica (ver `improvement-plan.md`). Las horas humanas son equivalentes de referencia (la evaluación avisa de que nunca se han validado en este repo).

---

## Fase 1 — Cimientos transversales (C-07)

**Estado**: completado · **Estimado**: 4,5h IA · **Real**: — · **Coste est.**: 26 € · **Tokens est.**: 3,23M · **Lentes**: A + B

> Contratos congelados y tests de seguridad antes de tocar código: todo lo demás se apoya en ellos.

### T-01 — Fixtures de contrato de Kairos `6d8590b` y contratos en `kairos-it.py`

- **Descripción**: Congelar en el repo, con el commit de origen `6d8590b` (ya en el remoto de Kairos), las respuestas que el cliente consume: `/v1/auth/me` (`Identity`, `KeyIdentity` con `expires_at?`), el sobre de error `{"error":{"code","message"}}` (401, 403, 422, 429, 5xx), un 403 de Cloudflare con `error_code` 1010 y `event_type`. Una variante con `capabilities.features` que incluye `event_category` y otra sin ella. `kairos-it.py` gana la comprobación de esos contratos contra la pila aislada (opt-in; sin pila, omite con motivo).
- **Changelog**: Las pruebas del plugin usan respuestas de Kairos congeladas con su commit de origen, sin red y sin deriva silenciosa.
- **Estado**: completado
- **Cerrada**: 2026-12-16
- **Tiempo humano**: est. 2,8h · real —
- **Tiempo IA (ejec.)**: est. 1,8h · real —
- **Supervisión**: est. 0,45h (≈25 % IA) · real —
- **Previsión IA**: 1,19M in / 103k out tok · 10,2 €
- **Dependencias**: ninguna
- **Tipo**: test
- **Archivos**: `skills/knowledge-services/scripts/fixtures/kairos_contract/`, `skills/knowledge-services/scripts/test_kairos_contrato_fixtures.py`, `tests/integration/kairos-it.py`
- **Cubre (tests)**: `skills/knowledge-services/scripts/test_kairos_contrato_fixtures.py`
- **Verificación**:
  - `python -m pytest -q skills/knowledge-services/scripts/test_kairos_contrato_fixtures.py` → todos en verde; cada fixture declara el commit `6d8590b` y el test falla si falta
  - `python tests/integration/kairos-it.py --fase contratos` → sin variables `KAIROS_IT_*`: exit 0 con omisión y motivo; nunca abre red

**Criterios de aceptación**
- [x] Cada fixture lleva su commit de origen en un campo `origen`; no se vendoriza ningún commit que no esté en el remoto de Kairos.
- [x] Hay fixtures con y sin `capabilities.features` (`event_category`) y un `KeyIdentity` con y sin `expires_at`.
- [x] [GWT] Transversal — Dado que `kairos-it.py` no tiene pila aislada, Cuando se ejecuta, Entonces omite con motivo y no usa la red.

**Subtareas**
- [x] Redactar las fixtures a partir del contrato publicado (sin secretos reales)
- [x] Test que valida forma y commit de origen de cada fixture
- [x] Fase `contratos` en `kairos-it.py` (el humo con `mp_` en F1 lo ejecuta quien tenga la pila aislada)

**Evidencia (2026-12-16)**:
- `python -m pytest -q skills/knowledge-services/scripts/test_kairos_contrato_fixtures.py` → `55 passed in 4.57s`; commits RED `ce925e6` y GREEN `d233cd7`.
- `python tests/integration/kairos-it.py --fase contratos` (sin `KAIROS_IT_*`) → `kairos-it: OMITIDO (faltan KAIROS_IT_*)`, exit 0; el test con guardia de sockets comprueba que no resuelve nombres ni conecta.
- Regresión: `tests/test_kairos_it_harness.py` + `test_nucleo_sin_backend_concreto.py` → `59 passed in 377.79s`.
- Origen de las fixtures: «contrato acordado con la sesión kairos el 2026-12-16 sobre `6d8590b`» (no había código de Kairos a mano). Dudas: el tipo de `actor`, el cuerpo del 403 de Cloudflare (hay variante JSON `{"error_code":1010}` y de texto `error code: 1010`) y el código del 5xx (`internal_error`) son ilustrativos; el 422 usa un código ficticio porque el conjunto es abierto. La fase `contratos` no entra en `--fase todo`.

**Evidencia fix1 (2026-12-16)** — commits RED `b44adf9` y GREEN `588283f`: el validador acepta `null` como ausencia en `expires_at`, `key`, `capabilities` y `features`; tipa `project_ids`, `scopes` (listas de texto) y `actor` (texto u objeto); exige la cabecera `Retry-After` en un 429; las constantes se comparan con `contrato_cerrado.json`; `internal_error`, los cuerpos de Cloudflare, el código 422 y el tipo de `actor` figuran como `ilustrativo` en sus fixtures. `python -m pytest -q skills/knowledge-services/scripts/test_kairos_contrato_fixtures.py` → `75 passed in 12.92s`; con `test_nucleo_sin_backend_concreto.py` → `86 passed in 6.68s`.

**Notas**: El humo con `mp_` contra Kairos real es a demanda (`KAIROS_IT_URL` y claves) y no bloquea el cierre. Evolución (decisión del 2026-12-16): cuando `kairos-mem` publique su primera versión, los contratos pasarán a vendorizarse desde él (T-33); no se rehace esta tarea.


RED: `skills/knowledge-services/scripts/test_kairos_contrato_fixtures.py` falló con ImportError: cannot import name 'contrato' from 'fixtures.kairos_contract' · 2026-12-16.


RED: `skills/knowledge-services/scripts/test_kairos_contrato_fixtures.py (fix1)` falló con 18 failed, 57 passed: null en opcionales, tipos de project_ids/scopes/actor, 429 sin Retry-After, constantes, fixtures ilustrativas · 2026-12-16.

### T-02 — Tests de seguridad transversales: sin secretos, hooks sin red y host fijo

- **Descripción**: Test reutilizable que, tras cada flujo (cliente MCP, `knowledge-sync`, `episodic-sync`, doctor y, cuando exista, OAuth), busca un valor canario (clave, token, `code_verifier`, código de dispositivo) en el repo, el journal, los logs y los mensajes de error. Test estático de que ningún fichero de `hooks/` importa ni abre conexiones de red ni importa el módulo OAuth. Test de que el cliente no envía el token a otro host ni sigue redirecciones. Los flujos OAuth se enchufan cuando existen (T-22 a T-29).
- **Changelog**: Se comprueban automáticamente tres garantías: ningún secreto aparece en ficheros ni mensajes, los hooks no usan red y el token no sale a otro host.
- **Estado**: completado
- **Cerrada**: 2026-12-16
- **Tiempo humano**: est. 4,2h · real —
- **Tiempo IA (ejec.)**: est. 2,7h · real —
- **Supervisión**: est. 0,67h (≈25 % IA) · real —
- **Previsión IA**: 1,78M in / 155k out tok · 15,3 €
- **Dependencias**: T-01
- **Tipo**: test
- **Archivos**: `agent-kits/shared/test_seguridad_transversal_kairos_cliente.py`, `skills/knowledge-services/scripts/fixtures/secretos_canario.py`, `skills/knowledge-services/scripts/fixtures/servidor_kairos_cooperante.py`, `tests/test_kairos_it_clave_privada.py`, `hooks/hooks.json`, `interop/**` (regenerado: `commands/` o `hooks/` tocados)
- **Cubre (tests)**: `agent-kits/shared/test_seguridad_transversal_kairos_cliente.py`
- **Verificación**:
  - `python -m pytest -q agent-kits/shared/test_seguridad_transversal_kairos_cliente.py` → todos en verde; el canario no aparece tras ningún flujo existente
  - `python -m pytest -q skills/knowledge-services/scripts/test_nucleo_sin_backend_concreto.py` → en verde: el núcleo no nombra Kairos

**Criterios de aceptación**
- [x] [GWT] Seguridad — Dado un valor canario como credencial, Cuando corre cada flujo, Entonces el valor no aparece en el repo, el journal, los logs ni los mensajes de error.
- [x] [GWT] Seguridad — Dado `hooks/`, Cuando se analiza su código, Entonces ningún hook abre red ni importa el módulo OAuth.
- [x] [GWT] Seguridad — Dado un servidor que redirige a otro host, Cuando el cliente envía el token, Entonces rechaza la redirección antes de enviarlo.

**Subtareas**
- [x] Canario y helper de búsqueda en repo, journal y logs
- [x] Análisis estático de `hooks/` (imports y sockets)
- [x] Prueba de redirección y de host distinto del `resource`
- [x] Gancho para los flujos OAuth posteriores

**Evidencia (2026-12-16)**:
- `python -m pytest -q agent-kits/shared/test_seguridad_transversal_kairos_cliente.py` → `29 passed in 15.37s` (canario sin rastro en cliente MCP, `knowledge-sync` --check y publicación, `episodic-sync` y doctor; hooks sin red ni OAuth; redirección rechazada antes de enviar el token); commits RED `be73ac2` y GREEN `2369784`.
- `python -m pytest -q skills/knowledge-services/scripts/test_nucleo_sin_backend_concreto.py` → `11 passed in 0.35s`.
- Los flujos ya cumplían las tres garantías (GREEN sin cambio de producto). El host distinto del `resource` sin redirección lo cubre T-04. Sin ficheros `hooks/` ni `interop/` tocados.

**Evidencia fix1 (2026-12-16)** — commits RED `b44adf9` y GREEN `588283f`:
- Important del canario: el servidor cooperante (`fixtures/servidor_kairos_cooperante.py`) responde con éxito a política de captura, lectura, `publish_document`, `remember` y estado, y el fallo se inyecta en la operación concreta (error de herramienta y HTTP 500 que repiten la credencial). Cada caso exige que el servidor haya recibido la operación (`publish_document`, `remember`…), que la credencial se haya usado (también en doctor) y que no haya rastro en stdout, stderr, journal, `outbox/*.intentos`, `dead-letter/*.causa.json` ni la base de entrega. `episodic-sync` procesa 1 sesión sembrada (antes 0).
- Los hooks se analizan con su cierre transitivo (recorrido de `tests/test_hook_network_egress.py`: journal, knowledge-find, progress-report…), sin red, sin OAuth ni cliente MCP.
- `python -m pytest -q agent-kits/shared/test_seguridad_transversal_kairos_cliente.py` → `76 passed in 70.54s`.

**Evidencia fix2 (2026-12-16)** — commits RED `1ea8cb4` y GREEN `b2e15c3`:
- Important: el flujo `cliente-mcp` pedía `/mcp/mcp/` (el cliente ya añade `/mcp/`) y el servidor respondía 404, así que nunca llegaba a `search` ni `remember`. Ahora usa la URL base y el servidor cooperante cuenta solo las herramientas despachadas (`llamadas`) y anota en `rechazadas` toda petición que el transporte rechaza (ruta, credencial o cabeceras); cada caso exige `rechazadas == []`. Hay un test de que la URL antigua queda como `("/mcp/mcp/", 404)` y no cuenta.
- Casos nuevos: fuga solo en lectura (`search`) y la mutación del oráculo (sin `_without_bearer` el caso de fuga en lectura encuentra el canario en la salida de `search`).
- Minor (timeout de `/doctor`): la causa es que `/doctor` consulta el estado nativo de Codex con un helper de Node (~2 s en reposo, hasta 10 s de tope y más con la máquina cargada) cuando existe `~/.codex`. El flujo del canario corre ahora con `HOME`, `USERPROFILE` y `CODEX_HOME` en un directorio temporal, sin ese helper; `/doctor` pasa a 2-4 s con el proyecto incluido. No se sube el timeout de 60 s. Sin RED propio: el aislamiento vive en el propio test.
- `python -m pytest -q agent-kits/shared/test_seguridad_transversal_kairos_cliente.py` → `81 passed in 53.10s`.

**Evidencia deuda de la Fase 1 (2026-12-17)** — RED `85dbb19`, GREEN `da4be2c`:
- Causa del timeout del arnés: el arranque de PowerShell (~0,8-1,4 s en reposo, más de 10 s con la máquina cargada). `private_key_dir` usa ahora `whoami /user` e `icacls` (~0,06 s) con la misma ACL (solo el usuario actual, herencia cortada) y un tope de 30 s; no se subió el tope de PowerShell. Fichero nuevo declarado: `tests/test_kairos_it_clave_privada.py` (sin PowerShell, un único principal en la ACL del directorio y de sus ficheros, error propagado). `tests/test_kairos_it_harness.py` (incluida la comprobación de ACL por PowerShell de sus fixtures) sigue en verde.



**Evidencia deuda (2026-12-17)** — RED `7cffd1d`, GREEN `477ee40`: `whoami` escribe en la página OEM; `private_key_dir` lo decodifica con `errors="replace"` porque solo usa el SID (ASCII). `python -m pytest -q tests/test_kairos_it_clave_privada.py` → `4 passed` (incluye un nombre con el byte 0x81 de cp850).



**Notas**: Es el oráculo de los criterios de seguridad de la spec; T-29 engancha en él los flujos OAuth.

---


RED: `agent-kits/shared/test_seguridad_transversal_kairos_cliente.py` falló con ModuleNotFoundError: No module named 'fixtures.secretos_canario' · 2026-12-16.


RED: `agent-kits/shared/test_seguridad_transversal_kairos_cliente.py (fix1)` falló con ModuleNotFoundError: No module named 'fixtures.servidor_kairos_cooperante' · 2026-12-16.


RED: `agent-kits/shared/test_seguridad_transversal_kairos_cliente.py (fix2)` falló con AttributeError: '_FixtureServer' object has no attribute 'rechazadas' (5 failed: cliente-mcp con la URL base correcta y servidor que cuenta solo llamadas validas) · 2026-12-16.


RED: `tests/test_kairos_it_clave_privada.py (deuda de la Fase 1)` falló con AssertionError: private_key_dir lanza powershell.exe (~1 s en reposo, mas de 10 s con carga) · 2026-12-17.


RED: `tests/test_kairos_it_clave_privada.py (whoami OEM)` falló con UnicodeDecodeError: 'charmap' codec can't decode byte 0x81 (whoami en cp850 decodificado como cp1252) · 2026-12-17.

## Fase 2 — Cliente MCP: User-Agent y errores (C-01, F1)

**Estado**: completado · **Estimado**: 4,8h IA · **Real**: — · **Coste est.**: 27 € · **Tokens est.**: 3,44M · **Lentes**: A + B + **C** (host fijo, secretos en errores)

> Quick win: desbloquea a los proyectos detrás de Cloudflare.

### T-03 — User-Agent propio `custom-agents/<versión>` en el cliente MCP

- **Descripción**: El cliente MCP envía `User-Agent: custom-agents/<versión>` en toda petición. La versión sale de una constante resuelta al importar desde el manifiesto del bundle (sin abrir ficheros en caliente desde un hook); sin manifiesto, `custom-agents/desconocida`. El servidor falso gana un modo que responde 403 a `Python-urllib` y 200 a otro agente.
- **Changelog**: Las peticiones a Kairos ya no salen como `Python-urllib` y dejan de bloquearse tras Cloudflare.
- **Estado**: completado
- **Cerrada**: 2026-12-16
- **Tiempo humano**: est. 3,32h · real —
- **Tiempo IA (ejec.)**: est. 1,8h · real —
- **Supervisión**: est. 0,45h (≈25 % IA) · real —
- **Previsión IA**: 1,19M in / 103k out tok · 10,2 €
- **Dependencias**: T-01
- **Tipo**: backend
- **Archivos**: `agent-kits/shared/mcp-client.py`, `agent-kits/shared/test_mcp_client_user_agent.py`, `skills/knowledge-services/scripts/fixtures/mcp_fake_server.py`, `package.json`
- **Cubre (tests)**: `agent-kits/shared/test_mcp_client_user_agent.py`
- **Verificación**:
  - `python -m pytest -q agent-kits/shared/test_mcp_client_user_agent.py` → todos en verde, incl. 403 con `Python-urllib` y 200 con el agente propio
  - `python -m pytest -q agent-kits/shared/test_mcp_client.py` → sin regresiones

**Criterios de aceptación**
- [x] [GWT] CA-01 — Dado un servidor que responde 403 a `Python-urllib` y 200 a otro User-Agent, Cuando el cliente MCP hace cualquier petición, Entonces envía `User-Agent: custom-agents/<versión>` y obtiene 200.
- [x] La versión coincide con `package.json` y no se lee ningún fichero por petición.

**Subtareas**
- [x] RED: test contra el servidor falso en modo Cloudflare
- [x] Constante de versión y cabecera
- [x] Variante sin manifiesto

**Evidencia (2026-12-16)** — RED `ace1b5a` (compartido con T-04), GREEN `1ed307c`:
- `python -m pytest -q agent-kits/shared/test_mcp_client_user_agent.py` → `10 passed` (toda petición lleva `User-Agent: custom-agents/<versión de package.json>` una sola vez; el servidor falso que responde 403 de proxy a `Python-urllib` deja pasar al cliente; sin manifiesto, `desconocida`; tras la primera petición no se abre ningún fichero; importar el cliente no abre ficheros).
- `python -m pytest -q agent-kits/shared/test_mcp_client.py agent-kits/shared/test_mcp_client_errores.py agent-kits/shared/test_mcp_client_http.py` → sin regresiones (148 passed junto a T-04).
- Desviación: la versión se resuelve **una vez en la primera petición del proceso** (`functools.cache`), no al importar: `test_backends_init` prohíbe que importar un adaptador abra ficheros y `claude_mem`/`kairos` importan este cliente. Ningún hook hace red, así que no hay lectura en un hook. `package.json` (declarado en `Archivos`) no se ha tocado.

**Evidencia fix1 (2026-12-17)** — RED `85dbb19`, GREEN `da4be2c`:
- La versión del User-Agent sale solo de los manifiestos del propio bundle, reconocidos por su `name` (`package.json` `@daycry/custom-agents`, `.claude-plugin/plugin.json` y `.codex-plugin/plugin.json` `custom-agents`): una instalación npx de Codex ya no cae en `desconocida` y el `package.json` del proyecto del usuario no aporta su versión (CWE-200).
- `python -m pytest -q agent-kits/shared/test_mcp_client_user_agent.py` → 15 passed; con `test_mcp_client*.py` y `test_mcp_client_clasificacion_errores.py` → sin regresiones.

**Notas**: Patrón existente: creación de la petición en `agent-kits/shared/mcp-client.py` (`http_request`).


RED: `agent-kits/shared/test_mcp_client_user_agent.py` falló con 22 failed con T-04: TypeError bloquea_user_agent desconocido y sin _plugin_version/_user_agent (User-Agent Python-urllib) · 2026-12-16.


RED: `agent-kits/shared/test_mcp_client_user_agent.py (fix1)` falló con AssertionError: desconocida con solo .codex-plugin; package.json ajeno aporta 0.0.1-interno (4 failed) · 2026-12-17.

### T-04 — Clasificación genérica de errores del cliente MCP: 401, 403, Cloudflare, 429, 5xx y 422, con host fijo

- **Descripción**: Ampliar la tabla de clases del cliente MCP **genérico** (`agent-kits/shared/mcp-client.py`, que se queda porque lo usan otros backends como `mcp-fixture`) para distinguir 401, 403 `forbidden`, 403 de Cloudflare con `error_code` 1xxx, 429 reintentable con `Retry-After`, 5xx con entrega incierta tras escribir y 422 de código desconocido como rechazo permanente. Redirecciones y host distinto del `resource` se rechazan antes de enviar. Ningún mensaje imprime el token. El adaptador `kairos` ya no usa este cliente (v5.0.0): sus errores son los tipados de `kairos-mem` (T-36).
- **Changelog**: El cliente MCP genérico explica los errores por su causa real (credencial, permiso, proxy, límite o rechazo permanente) y un 422 desconocido no se reintenta.
- **Estado**: completado
- **Cerrada**: 2026-12-16
- **Tiempo humano**: est. 5,54h · real —
- **Tiempo IA (ejec.)**: est. 3h · real —
- **Supervisión**: est. 0,75h (≈25 % IA) · real —
- **Previsión IA**: 1,98M in / 172k out tok · 17 €
- **Dependencias**: T-03
- **Tipo**: backend
- **Archivos**: `agent-kits/shared/mcp-client.py`, `agent-kits/shared/test_mcp_client_clasificacion_errores.py`, `skills/knowledge-services/scripts/fixtures/mcp_fake_server.py`
- **Cubre (tests)**: `agent-kits/shared/test_mcp_client_clasificacion_errores.py`
- **Revisión**: Lente C (seguridad) obligatoria
- **Verificación**:
  - `python -m pytest -q agent-kits/shared/test_mcp_client_clasificacion_errores.py` → todos en verde, una prueba por clase de la tabla de errores
  - `python -m pytest -q agent-kits/shared/test_seguridad_transversal_kairos_cliente.py` → en verde: el canario no aparece en ningún error

**Criterios de aceptación**
- [x] [GWT] CA-04 — Dado un 422 con un código no listado, Cuando se envía un evento, Entonces se marca rechazo permanente y no se reencola.
- [x] Un 403 `forbidden` y un 401 `unauthorized` producen clases distintas; el 403 de Cloudflare no sugiere `MEMORY_ALLOWED_ORIGINS`.
- [x] 429 respeta `Retry-After` y, si supera el plazo, reencola; 5xx tras una escritura queda como entrega incierta.
- [x] El cliente no sigue redirecciones ni envía el token a un host distinto del `resource`.

**Subtareas**
- [x] RED: un test por fila de la tabla de errores
- [x] Clases y remedios genéricos en el cliente
- [x] Rechazo de redirección y de host distinto
- [x] Comprobar con grep quién usa el cliente antes de tocar su interfaz

**Evidencia (2026-12-16)** — RED `ace1b5a`, GREEN `1ed307c`:
- `python -m pytest -q agent-kits/shared/test_mcp_client_clasificacion_errores.py` → `26 passed` (una prueba por fila de la tabla, alimentada con las fixtures de contrato `6d8590b`: 401 `credencial_rechazada`, 403 `forbidden` con `cause: sin_permiso`, 403 de Cloudflare con `cause: bloqueado_por_proxy`, `proxy_code` y remedio sin `MEMORY_ALLOWED_ORIGINS`, 429 transitorio con `Retry-After` y `error_code`, 5xx transitorio al leer e incierto al escribir, 422 permanente con `cause: rechazo_permanente`).
- `python -m pytest -q agent-kits/shared/test_seguridad_transversal_kairos_cliente.py tests/test_hook_network_egress.py tests/test_kairos_it_harness.py` → `215 passed in 497.26s`; `python -m pytest -q skills/knowledge-services/scripts agent-kits/shared/test_mcp_client*.py` → `936 passed` (+1 fallo de `test_nucleo_sin_backend_concreto` por la palabra del backend en un docstring, corregido y vuelto a pasar: 11 passed).
- Sin cambiar la interfaz: los consumidores (`kairos.py`, `_delivery.py`, `mcp_fixture`) siguen usando `status`; se añaden `cause`, `error_code` y `proxy_code`, y `status` de un 403 sigue siendo `configuracion`. Un 5xx tras escribir pasa a `incierto` (antes solo 502 y 504). El código de error solo se copia si es un token corto en minúsculas y no contiene la credencial; nunca el texto del servidor.
- Dudas: «si supera el plazo, reencola» lo hace el motor de entrega con el `retry_after` que ya devuelve el cliente (que además difiere las llamadas siguientes); `too_many_streams` se trata como el resto de 429. El host distinto del `resource` solo es posible por redirección (el cliente no admite otra URL por llamada): la redirección se rechaza y un test comprueba que no llega nada al otro servidor.
- RED de T-03 y T-04 en un único commit por compartir fixture y cliente; los GREEN, también.

**Evidencia fix1 (2026-12-17)** — RED `85dbb19`, GREEN `da4be2c`:
- Important: un 403 `forbidden` del propio servicio con `Server: cloudflare` y `CF-RAY` es `sin_permiso`. El bloqueo del proxy solo se declara con un `error_code` 1xxx de Cloudflare (JSON) o su página de error («error code: 1xxx») y sin el JSON de error del servicio; la cabecera `Server` no prueba nada. Tests directos sobre `_http_failure` (el servidor falso ya añade su propio `Server`, por eso el test por HTTP solo no lo cubría).
- Minor: el 422 permanente (`cause: rechazo_permanente`) solo aplica al enviar un evento (`write=True`); al leer conserva su clase anterior. El `error_code` se copia solo si es `[a-z_]{1,40}` y no repite un fragmento de 6 caracteres de la credencial.
- `python -m pytest -q agent-kits/shared/test_mcp_client_clasificacion_errores.py` → `48 passed`; la suite `knowledge-services/scripts` + `test_mcp_client*.py` + `test_seguridad_transversal_kairos_cliente.py` + `tests/test_hook_network_egress.py` + `tests/test_kairos_it_harness.py` + `tests/test_kairos_it_clave_privada.py` → `1192 passed, 1 skipped in 730 s`.

**Notas**: Lente C obligatoria (host fijo y secretos en errores). Genérico: lo usan otros backends. El conjunto de códigos 422 es abierto: todo código desconocido es permanente. Estimación anterior: 3,0 h IA base (con los textos de Kairos).


RED: `agent-kits/shared/test_mcp_client_clasificacion_errores.py` falló con KeyError cause/error_code/proxy_code: 403 sin causa, 422 fallo en vez de permanente, 5xx sin incierto tras escribir (22 failed, 13 passed) · 2026-12-16.


RED: `agent-kits/shared/test_mcp_client_clasificacion_errores.py (fix1)` falló con KeyError cause: 403 forbidden con Server cloudflare clasificado como bloqueado_por_proxy; 422 al leer permanente; error_code de hasta 64 caracteres (11 failed) · 2026-12-17.

### T-05 — Diagnóstico de red y permisos en `/doctor`, `--check` y `references/kairos.md`

- **Descripción**: `/doctor` y `knowledge-sync --check` usan la clasificación de T-04: «bloqueado por el proxy (Cloudflare <código>)», «sin permiso en el proyecto» y «credencial rechazada o caducada», cada uno con su remedio y su fila propia en `references/kairos.md`. Los textos específicos de Kairos viven solo en `backends/kairos.py`.
- **Changelog**: `/doctor` distingue credencial rechazada, falta de permiso y bloqueo del proxy, con el remedio de cada uno.
- **Estado**: cancelado
- **Tiempo humano**: est. 0h · real —
- **Tiempo IA (ejec.)**: est. 0h · real —
- **Supervisión**: est. 0h (≈25 % IA) · real —
- **Previsión IA**: 0k in / 0k out tok · 0 €
- **Dependencias**: T-04
- **Tipo**: backend
- **Archivos**: `agent-kits/shared/doctor.py`, `agent-kits/shared/test_doctor_kairos_diagnostico_red.py`, `skills/knowledge-services/backends/kairos.py`, `skills/knowledge-services/references/kairos.md`, `skills/knowledge-services/scripts/knowledge-sync.py`
- **Cubre (tests)**: `agent-kits/shared/test_doctor_kairos_diagnostico_red.py`
- **Verificación**:
  - `python -m pytest -q agent-kits/shared/test_doctor_kairos_diagnostico_red.py` → todos en verde
  - `python -m pytest -q skills/knowledge-services/scripts/test_nucleo_sin_backend_concreto.py` → en verde: el núcleo no nombra Kairos

**Criterios de aceptación**
- [ ] [GWT] CA-02 — Dado un 403 con cuerpo de Cloudflare y `error_code` 1010, Cuando corre `knowledge-sync --check` o `/doctor`, Entonces dice «bloqueado por el proxy (Cloudflare 1010)» y no sugiere `MEMORY_ALLOWED_ORIGINS`.
- [ ] [GWT] CA-03 — Dado un 403 `forbidden` y un 401 `unauthorized` de Kairos, Cuando `/doctor` los diagnostica, Entonces muestra remedios distintos («sin permiso en el proyecto» frente a «credencial rechazada») y hay fila propia de cada uno en `references/kairos.md`.

**Subtareas**
- [ ] RED: doctor con fixtures de Cloudflare 1010, 403 y 401
- [ ] Remedios en `kairos.py` y filas en `references/kairos.md`
- [ ] `--check` con el mismo diagnóstico

**Notas**: Cancelada: los diagnósticos de 401, 403 y Cloudflare del adaptador `kairos` pasan a ser errores tipados de `kairos-mem` traducidos por el adaptador (T-36), por decisión del usuario del 2026-12-16 (v5.0.0 sin modo heredado); los diagnósticos genéricos del cliente MCP siguen en T-04. Estimación anterior: 2,0 h IA base de C-01.

---

## Fase 3 — `recertify` (C-03, F1)

**Estado**: completado · **Estimado**: 4,8h IA · **Real**: — · **Coste est.**: 27 € · **Tokens est.**: 3,44M · **Lentes**: A + B + **C** (el curador es el único que decide y escribe en `approved/`)

> Acotada y sin dependencias externas; toca el canon del curador (ADR-018).

### T-06 — `knowledge-curation.py recertify <id>`: candidato y recibo conservando ID, ruta y cuerpo

- **Descripción**: Nueva operación `recertify` que, para un ID ya presente en `approved/` sin recibo, genera un candidato con recibo que conserva ID, ruta y cuerpo. El curador lo aprueba por la vía normal (ADR-018) y `curator-gate.py` lo admite sin `id_collision`. No se edita `approved/` a mano ni hay otra vía de reescritura.
- **Changelog**: Una entrada aprobada antigua sin recibo se puede recertificar por la vía normal del curador, sin editar el almacén a mano.
- **Estado**: completado
- **Cerrada**: 2026-12-16
- **Tiempo humano**: est. 7,2h · real —
- **Tiempo IA (ejec.)**: est. 3,6h · real —
- **Supervisión**: est. 0,9h (≈25 % IA) · real —
- **Previsión IA**: 2,37M in / 206k out tok · 20,4 €
- **Dependencias**: ninguna
- **Tipo**: backend
- **Archivos**: `agent-kits/shared/knowledge-curation.py`, `agent-kits/shared/knowledge-curation-rules.py`, `agent-kits/knowledge-curator/curator-gate.py`, `agent-kits/shared/test_knowledge_curation_recertify.py`, `agent-kits/shared/test_knowledge_curation_recertify_integridad.py`, `docs/agents/knowledge-curator.md`
- **Cubre (tests)**: `agent-kits/shared/test_knowledge_curation_recertify.py`
- **Verificación**:
  - `python -m pytest -q agent-kits/shared/test_knowledge_curation_recertify.py` → todos en verde; incluye que el cuerpo es idéntico byte a byte
  - `python -m pytest -q agent-kits/shared -k "curation or curator"` → sin regresiones en el curador

**Criterios de aceptación**
- [x] [GWT] CA-08 — Dado un ID ya presente en `approved/` sin recibo, Cuando se ejecuta `knowledge-curation.py recertify <id>`, Entonces se genera candidato y recibo conservando ID, ruta y cuerpo, el curador lo aprueba por la vía normal y `curator-gate.py` lo admite; no se edita `approved/` a mano ni hay `id_collision`.
- [x] Un ID inexistente, ya con recibo o con cuerpo modificado se rechaza con un error claro.

**Subtareas**
- [x] RED: recertify de un ID sin recibo y de casos inválidos
- [x] Operación y recibo en el servicio compartido
- [x] Ajuste de `curator-gate.py` para admitir la ruta del recertificado
- [x] Documentar en `docs/agents/knowledge-curator.md`

**Evidencia (2026-12-16)** — RED `680b365`, GREEN `25d9fb9`:
- `python -m pytest -q agent-kits/shared/test_knowledge_curation_recertify.py` → `13 passed in 22.99s` (candidato con el mismo id, ruta y cuerpo idéntico byte a byte; el gate lo admite sin colisión de id ni de nombre; `apply approve` deja el recibo sin reescribir `approved/`; inexistente, ya con recibo, editada tras su recibo, cuerpo que la redacción cambiaría, candidato falsificado o con el cuerpo cambiado, metadatos o reemplazo: todo se rechaza sin tocar nada).
- `python -m pytest -q agent-kits/shared agent-kits/knowledge-curator -k "curation or curator or recertify"` → `199 passed, 2 skipped`.
- Diseño: `recertify` solo propone (`pending/`, con `recertifica_sha256`); la aprobación por `apply_decision` no publica nada: comprueba que la entrada de esa ruta sigue con esos bytes, mismo id y cuerpo, y que pasa las reglas de aprobación, retira el candidato y escribe el recibo. `propose` gana un parámetro interno `owned` para permitir el nombre ya presente en `approved/`. Un candidato normal que copia un id existente sigue dando `id_collision` (test). Reglas comunes en `knowledge-curation-rules.py` (`validar_recertificacion`); documentado en `docs/agents/knowledge-curator.md`.
- Duda: un candidato forjado a mano con `recertifica_sha256` solo puede dar recibo a una entrada de su misma ruta cuyos bytes, id y cuerpo coinciden, pero sigue pasando por el juicio del curador (ADR-018); no hay una vía que escriba en `approved/`.

**Evidencia fix1 (2026-12-17)** — RED `98a2e32`, GREEN `5f83867`:
- C1: las comprobaciones de recibo viven ahora en el gate y en `apply` (reglas comunes `estado_de_recibos` y `errores_de_recibo`), no solo en `recertify`. `already_certified` y `changed_after_certification` bloquean en los tres. **Decisión de seguridad:** una entrada editada a mano tras su recibo no se recertifica (ni siquiera con aviso al curador): aprobar su recibo la blanquearía; la vía es revertir o proponer el contenido como entrada nueva. Documentada en `docs/agents/knowledge-curator.md`.
- C2: el frontmatter del candidato (sin `recertifica_sha256`) debe coincidir con el de la entrada (sin `estado`): `fuentes`, `tags`, `category`, evidencia, origen y claves nuevas se rechazan en el gate y en `apply`. `propose(..., recertification=True)` no atribuye `content_origin` ni `proposed_by`: conserva los de la entrada o no pone ninguno.
- B1: la comparación de cuerpos y el hash normalizan CRLF y BOM en los tres sitios; el candidato conserva un único final de línea. El gate sigue leyendo en modo texto (volver a binario rompía la lista negra con CRLF).
- B2 (Minor): `hash_lf` (sin BOM, CRLF→LF) en `recertifica_sha256` y en el `target_sha256` del recibo de una recertificación (operación marcada `recertifies`); los recibos anteriores con hash crudo se aceptan (compatibilidad probada). El adaptador de Kairos compara con la misma huella (`kairos.py`: `_aprobado` y la lectura verificable), de modo que un aprobado CRLF con recibo válido se publica sin el aviso. Sin migración de recibos.
- `python -m pytest -q agent-kits/shared/test_knowledge_curation_recertify_integridad.py agent-kits/shared/test_knowledge_curation_recertify.py` → `31 passed`; `agent-kits/shared agent-kits/knowledge-curator -k "curation or curator or recertify or knowledge_view or progress"` → `433 passed, 3 skipped` + `76 passed` tras restaurar la lectura en modo texto del gate; `skills/knowledge-services/scripts` → `795 passed, 1 skipped in 737 s`.

**Notas**: Riesgo: abrir una vía para reescribir `approved/` sin el curador; lo cubren el test del cuerpo idéntico y el del gate. Patrón existente: `apply_decision` y `recover` de `knowledge-curation.py`.


RED: `agent-kits/shared/test_knowledge_curation_recertify.py` falló con AttributeError: module has no attribute 'recertify'; argparse invalid choice: 'recertify' (12 failed, 1 passed) · 2026-12-16.


RED: `agent-kits/shared/test_knowledge_curation_recertify_integridad.py (fix1)` falló con AssertionError: un candidato escrito a mano pasa el gate y apply para una entrada editada tras su recibo o con recibo (13 failed: recibo, frontmatter, CRLF/BOM, hash) · 2026-12-17.

### T-07 — `knowledge-sync` nombra `recertify` al avisar de una entrada sin recibo

- **Descripción**: El aviso de `knowledge-sync` por una entrada aprobada sin recibo indica el comando exacto `knowledge-curation.py recertify <id>`.
- **Changelog**: Al avisar de una entrada sin recibo, la sincronización dice qué comando la arregla.
- **Estado**: completado
- **Cerrada**: 2026-12-16
- **Tiempo humano**: est. 2,4h · real —
- **Tiempo IA (ejec.)**: est. 1,2h · real —
- **Supervisión**: est. 0,3h (≈25 % IA) · real —
- **Previsión IA**: 792k in / 69k out tok · 6,8 €
- **Dependencias**: T-06
- **Tipo**: backend
- **Archivos**: `skills/knowledge-services/scripts/knowledge-sync.py`, `skills/knowledge-services/scripts/test_knowledge_sync_aviso_recertify.py`, `skills/knowledge-services/references/kairos.md`, `skills/knowledge-services/backends/kairos.py`
- **Cubre (tests)**: `skills/knowledge-services/scripts/test_knowledge_sync_aviso_recertify.py`
- **Verificación**:
  - `python -m pytest -q skills/knowledge-services/scripts/test_knowledge_sync_aviso_recertify.py` → todos en verde

**Criterios de aceptación**
- [x] El aviso por entrada sin recibo contiene `recertify` y el ID afectado.
- [x] No cambia el código de salida ni envía la entrada sin recibo.

**Subtareas**
- [x] RED: aviso con una entrada sin recibo
- [x] Texto del aviso

**Evidencia (2026-12-16)** — RED `22eb0e7`, GREEN `d503183`:
- `python -m pytest -q skills/knowledge-services/scripts/test_knowledge_sync_aviso_recertify.py` → `5 passed in 4.14s`: el aviso dice «recertifícala con `knowledge-curation.py recertify <id>`» (id redactado como el nombre de la entrada) y conserva la vía de volver a aprobar si el recibo existe pero no vale; no se encola la entrada ni cambia el resultado.
- `python -m pytest -q skills/knowledge-services/scripts -k "kairos or sync or delivery"` → `639 passed, 1 skipped, 2 failed` en una máquina saturada; los 2 (`test_kairos_lectura.py::test_proxy_sin_json_recurre_a_local[502]`, `::test_servidor_apagado_recurre_a_local`) agotan el plazo de 9 s del subproceso por carga y pasan al repetirlos (4 passed en 5 s).
- Fichero fuera del `Archivos` original, ya declarado arriba: `backends/kairos.py`, porque el texto del aviso vive en el adaptador (el núcleo `knowledge-sync.py` no nombra backend y no ha cambiado). Se añade una fila a `references/kairos.md`.

**Evidencia fix1 (2026-12-17)** — RED `98a2e32`, GREEN `5f83867`: la huella del aprobado que el adaptador compara con su recibo ignora CRLF y BOM (B2 de T-06): `test_una_entrada_con_recibo_se_publica_con_cualquier_final_de_linea_sin_avisar[crlf|lf]` → `2 passed`; el aviso de «sin recibo válido» ya no manda a `recertify` por una simple diferencia de final de línea.

**Notas**: sin notas.

---


RED: `skills/knowledge-services/scripts/test_knowledge_sync_aviso_recertify.py` falló con AssertionError: 'knowledge-curation.py recertify antigua' not in stderr (1 failed, 4 passed) · 2026-12-16.


RED: `skills/knowledge-services/scripts/test_knowledge_sync_aviso_recertify.py (fix1)` falló con AssertionError: 'sin recibo válido' con un aprobado CRLF y recibo valido (1 failed) · 2026-12-17.

## Fase 4 — Journal útil (C-02, F1)

**Estado**: en-progreso · **Estimado**: 8,4h IA · **Real**: — · **Coste est.**: 48 € · **Tokens est.**: 6,02M · **Lentes**: A + B

> Empieza por la investigación con evidencia; si no hay marca fiable, se decide con el usuario antes de filtrar.

### T-08 — Investigación: qué marca del payload distingue subagente, petición interna y turno sin cambios

- **Descripción**: Averiguar con evidencia qué campo del payload de `SessionEnd`/`UserPromptSubmit` (y `SessionStart`) distingue a un subagente, una petición interna de la app y una sesión de un turno sin cambios, en Claude Code y, si hay muestra, Codex y OpenCode. Fuentes: la documentación oficial de hooks de cada runtime (Context7) y muestras reales redactadas de las sesiones locales. Resultado: informe con la marca, la muestra redactada y la fuente. Si no hay marca fiable para algún caso, se detiene aquí y se decide con el usuario antes de T-09.
- **Estado**: en-revision
- **Tiempo humano**: est. 2,4h · real —
- **Tiempo IA (ejec.)**: est. 1,2h · real —
- **Supervisión**: est. 0,3h (≈25 % IA) · real —
- **Previsión IA**: 792k in / 69k out tok · 6,8 €
- **Dependencias**: ninguna
- **Tipo**: investigación
- **Archivos**: `docs/roadmap/2026-12-16-kairos-cliente/testing/journal-payload-investigacion.md`, `agent-kits/shared/fixtures/journal_payloads/`, `agent-kits/shared/test_journal_payloads_redactados.py`
- **Cubre (tests)**: `agent-kits/shared/test_journal_payloads_redactados.py`
- **Verificación**:
  - lectura: el informe cita la marca (o su ausencia) por cada caso, con muestra redactada y fuente → sin secretos ni rutas ni datos personales
  - `python -m pytest -q agent-kits/shared/test_journal_payloads_redactados.py` → las muestras guardadas están redactadas y las leen los parsers actuales

**Criterios de aceptación**
- [x] Informe de investigación con la marca del payload que distingue subagente, petición interna y sesión de un turno sin cambios, con muestras redactadas y la fuente. *(El informe vive en la evidencia de esta tarea porque `testing/` es de qa; las muestras se construyen desde la documentación oficial, no son sesiones reales.)*
- [x] Decisión explícita por caso: marca fiable → filtra; sin marca → se conserva (la spec: no perder memoria) y se pregunta al usuario.

**Subtareas**
- [x] Leer la doc oficial de hooks de Claude Code, Codex y OpenCode
- [ ] Extraer muestras de payload reales y redactarlas
- [x] Redactar el informe y la tabla caso → marca → fuente
- [x] Si falta una marca, avisar al orquestador y pedir decisión al usuario

**Evidencia (2026-12-17)** — RED `7e09c98`. **Investigación parcial: T-09 queda parada a la espera de decisión del usuario.**
- Fuentes: documentación oficial de hooks de Claude Code (`hooks`, `env-vars`, `agent-sdk/hooks`, `sessions`) y de Codex (developers.openai.com/codex/hooks), consultadas el 2026-12-17. La de plugins de OpenCode que se pudo obtener no describe el payload de sus eventos de sesión. **No se leyó ninguna transcripción real ni el journal.** Las muestras de `agent-kits/shared/fixtures/journal_payloads/` (8) se construyen desde los ejemplos y tablas de campos de la documentación (`origen.real: false`, con fuente, fecha y rutas sustituidas por marcadores).
- Fichero fuera de lo declarado: el informe `testing/journal-payload-investigacion.md` no se ha podido escribir (la guardia reserva `docs/roadmap/**/testing/` a qa); su contenido va en esta evidencia y el test lo comprueba aquí.

| Caso | Marca en el payload | Fuente | Fiabilidad | Decisión propuesta |
|---|---|---|---|---|
| Subagente (Claude Code) | `agent_id` (y `agent_type`) en la entrada base de cualquier hook que se dispare dentro del subagente, `UserPromptSubmit` incluido | hooks `#common-input-fields`; `agent-sdk/hooks` («populated when the hook fires inside a subagent… available to all hook types») | Fiable. `agent_type` solo no sirve: también va en `SessionStart` si la sesión se lanzó con `--agent` | Filtrar por `agent_id` presente |
| Subagente (Codex) | `agent_id`/`agent_type` en `SubagentStart`/`SubagentStop`; los hooks de subagente usan el `session_id` del padre; `SessionEnd` no se ejecuta para subagentes | developers.openai.com/codex/hooks | Fiable | Ignorar los eventos con `agent_id`; nada que filtrar en `SessionEnd` |
| Subagente (OpenCode) | sin marca documentada en lo obtenido | docs de plugins de OpenCode | — | Se conserva |
| Sesión anidada (`claude -p`, SDK) | sin marca documentada: tiene su `session_id` y su `SessionEnd` y el payload no distingue interactivo de `-p`/SDK; `cc_entrypoint` solo viaja en la petición a la API y en la telemetría | `env-vars`, `sessions`, `llm-gateway-protocol` | No fiable por payload | Se conserva |
| Petición interna de la app | sin marca documentada: Claude Code ejecuta agentes internos (sugerencias, `/btw`) y dispara `SubagentStop` con `agent_type` vacío o el de la sesión, pero no documenta `UserPromptSubmit` ni `SessionEnd` propios | hooks `#subagentstop-input` | No hay marca | Se conserva y se pregunta al usuario |
| Turno sin cambios | sin marca documentada en el payload: `SessionEnd` solo trae los campos comunes y `reason`; «sin cambios» es un dato del repositorio, no del payload | hooks `#sessionend-input` | Se decide con datos locales | Derivarlo de los ficheros tocados que `journal.py` ya calcula al materializar (sin red) |

**Opciones para el usuario (antes de T-09):**
1. **Filtro parcial (recomendada).** Filtrar por `agent_id` y por «sin ficheros tocados» (dato local) y conservar con el motivo registrado lo que no se distingue (petición interna, sesión anidada). Cumple CA-05 para los casos con marca y la regla de la spec «ante la duda se conserva».
2. **Medir una marca no documentada.** Registrar en local y sin texto qué campos y variables de entorno (p. ej. `CLAUDE_CODE_ENTRYPOINT`, que no figura en la documentación oficial de variables) distinguen las peticiones internas y filtrar solo si se confirma en las versiones soportadas. Más lento y frágil ante cambios del runtime.
3. **No filtrar por origen.** Dejar solo «sin cambios», el resumen determinista de T-10 y la depuración de T-11 para las entradas basura.
- `python -m pytest -q agent-kits/shared/test_journal_payloads_redactados.py` → `35 passed`.

**Decisión del usuario (2026-12-17):** «Filtro parcial (Recommended)»: descartar las sesiones de subagentes (`agent_id`) y las de un turno sin cambios en el repo; lo que no se puede distinguir se conserva, con el motivo registrado, y el resumen deja de copiar el texto del turno. Las peticiones internas de la app quedan como sesiones cortas sin cambios, así que en la práctica también caen. T-09 a T-12 la implementan.

**Notas**: Paso previo de F1: T-09 no empieza sin este informe. No se inventa la marca.


RED: `agent-kits/shared/test_journal_payloads_redactados.py` falló con AssertionError: faltan las muestras (fixtures/journal_payloads vacío): 6 eventos esperados, 0 encontrados · 2026-12-17.

### T-09 — Filtro del journal: sin entrada para subagentes, peticiones internas ni turnos sin cambios

- **Descripción**: `journal.py` no crea entrada para una sesión de subagente, una petición interna de la app o un turno sin cambios en el repo, con las marcas halladas en T-08. Ante la duda la sesión se conserva y se registra el motivo. El filtro no abre red ni git en el camino caliente y cabe en el presupuesto de `SessionEnd`.
- **Changelog**: El journal deja de llenarse de sesiones de subagentes, peticiones internas y turnos sin cambios.
- **Estado**: en-revision
- **Tiempo humano**: est. 6h · real —
- **Tiempo IA (ejec.)**: est. 3h · real —
- **Supervisión**: est. 0,75h (≈25 % IA) · real —
- **Previsión IA**: 1,98M in / 172k out tok · 17 €
- **Dependencias**: T-08
- **Tipo**: hooks
- **Archivos**: `agent-kits/shared/journal.py`, `agent-kits/shared/journal-capture.py`, `agent-kits/shared/journal-prompt.py`, `agent-kits/shared/test_journal.py`, `hooks/session-context.py`, `agent-kits/shared/test_journal_filtro_de_sesiones.py`, `docs/observability.md`, `docs/en/observability.md`, `interop/**` (regenerado: `commands/` o `hooks/` tocados)
- **Cubre (tests)**: `agent-kits/shared/test_journal_filtro_de_sesiones.py`
- **Verificación**:
  - `python -m pytest -q agent-kits/shared/test_journal_filtro_de_sesiones.py` → todos en verde, con payloads redactados de T-08
  - `python -m pytest -q agent-kits/shared/test_journal.py agent-kits/shared/test_journal_io_deadline.py` → sin regresiones ni pérdida de presupuesto
  - `python scripts/export-interop.py --check` → exit 0

**Criterios de aceptación**
- [ ] [GWT] CA-05 — Dado un payload de subagente, de petición interna de la app o de una sesión de un turno sin cambios en el repo, Cuando termina la sesión, Entonces `journal.py` no crea entrada.
- [ ] [GWT] Sesión no distinguible — Dado un payload sin marca fiable, Cuando termina la sesión, Entonces se conserva y se registra el motivo.
- [ ] El filtro no añade llamadas de red y los tests de plazo de `SessionEnd` siguen en verde.

**Subtareas**
- [ ] RED: un test por caso con payload redactado de T-08
- [ ] Predicado de filtro en `journal.py`
- [ ] Registro del motivo de conservar
- [ ] Regenerar interop

**Evidencia (2026-12-17)** — RED `b5deb96`, GREEN `85a481e`:
- Filtro por `agent_id` no vacío (nunca por `agent_type` solo, que `SessionStart` trae con `--agent`): `journal-prompt.capture` no registra el turno y `journal-capture._capture_end` no deja envelope. Sin git ni red en la captura (test que prohíbe `subprocess`).
- Al materializar (`replay` y `recover`): una sesión de a lo sumo un turno sin ficheros tocados (sin contar el estado del propio plugin en `.claude/`), tareas cambiadas, marcadores, decisiones ni pendientes no crea entrada; su cierre se completa como `descartado` con el motivo `sin_cambios_y_a_lo_sumo_un_turno` (`descartadas` y `motivos_descartadas` en el resultado, solo cuando hay descartes, sin texto del turno) y se retira su estado. Se conserva sin git (el aviso «git no disponible» queda en la entrada), con entrada previa, con resumen manual y en la escritura manual.
- `python -m pytest -q agent-kits/shared/test_journal_filtro_de_sesiones.py` → `18 passed`; `agent-kits/shared -k journal` → `468 passed, 11 skipped`; `tests/test_hooks_shell.py tests/test_hook_network_egress.py tests/test_session_context.py tests/test_export_interop.py` → `354 passed, 1 skipped` tras actualizar el golden; `python scripts/export-interop.py --check` → 86 ficheros al día.
- Plazo de `SessionEnd` (Windows): `scripts/bench-session-end.py --iterations 40` con el código anterior y el nuevo, alternados cinco veces en la misma máquina saturada: p50 mediana ≈139 ms antes y ≈108 ms después (ruido de ±50 %, sin diferencia atribuible); el filtro añade una comprobación de un campo del payload. En esta máquina cargada ambos superan los 100 ms del umbral de CI (CA-02); no se ha comparado en el runner de referencia.
- Dudas: una sesión de un turno cuyo trabajo ya se comiteó antes del cierre aparece sin cambios y se descarta; el criterio de «turno sin cambios» es el que eligió el usuario. Cambios fuera del `Archivos` original: `journal-prompt.py` (captura de turnos) y `agent-kits/shared/test_journal.py` (una prueba que cerraba una sesión sin cambios ahora crea un cambio), declarados aquí.

**Evidencia fix1 (2026-12-17)** — RED `091aee9`, GREEN `f78de9e`:
- Important: con `sesion.captura: false` nadie registra los turnos y «0 turnos» no es un dato: la sesión se conserva y la entrada dice «conservada: captura apagada, no se conoce el número de turnos».
- Minor: una sesión reanudada cuenta los turnos de todos sus tramos (el estado de una sesión descartada se conserva hasta que la retención o `recover` lo limpian, así un segundo tramo suma al primero) y el descarte reutiliza el `previa` que ya calculó `draft` (una sola lectura del journal, con test).
- `python -m pytest -q agent-kits/shared/test_journal_filtro_de_sesiones.py` → `21 passed`; `agent-kits/shared -k journal` → `476 passed, 11 skipped`.

**Evidencia fix2 (2026-12-17)** — RED `2a6e34f`, GREEN `6dddfab`:
- H2: `replay` purga los logs vencidos (`_purgar_logs`, más de 30 días) **antes** de `purgar_antiguos` de `done/`, así un log de sesión descartada nunca sobrevive a su envelope ni lo toma `recover` por huérfano; un log reciente se conserva para poder reanudar la sesión.
- H4: `entradas()` memoriza el parseo por firma del fichero (inodo, `mtime_ns`, tamaño; solo ficheros regulares), de modo que `draft` y `write` ya no reparsean el journal dos veces y una entrada reescrita se ve en la lectura siguiente. Con 6 entradas previas, antes 19 parseos para 7 ficheros distintos, ahora ninguno repetido. Medida con 200 entradas (equipo cargado): dos búsquedas de `_entrada_de_sesion` 0,57 s en total y `draft`+`write` 2,19 s tras el cambio; el valor de antes no se pudo medir con limpieza porque la construcción de las 200 entradas, que rescanea el journal en cada escritura, no terminó en 15 minutos con el código anterior (se cortó por tiempo).
- H3: ver T-11.
- `python -m pytest -q agent-kits/shared/test_journal_filtro_de_sesiones.py` → verde (`46 passed` con `test_journal_depuracion.py`).

**Notas**: `journal.py` tiene ~2.850 líneas y en Windows la captura ya roza su presupuesto: medir el coste del filtro.


RED: `agent-kits/shared/test_journal_filtro_de_sesiones.py` falló con AssertionError: un turno y un cierre con agent_id dejan estado y envelope; una sesion corta sin cambios deja entrada (7 failed) · 2026-12-17.


RED: `agent-kits/shared/test_journal_filtro_de_sesiones.py (fix1)` falló con AssertionError: con la captura apagada se descarta una sesion de 5 turnos; una sesion reanudada se queda en 0 entradas; el descarte repite el escaneo (4 failed) · 2026-12-17.


RED: `agent-kits/shared/test_journal_filtro_de_sesiones.py` falló con 3 failed (el log de una sesión descartada sobrevive a su envelope y recover lo resucita; 19 parseos para 7 ficheros) · 2026-12-17.

### T-10 — Resumen determinista de sesiones sin iniciativa que no cita el turno

- **Descripción**: Para una sesión sin iniciativa y con cambios, el resumen es «Sesión sin iniciativa: N turnos, ficheros tocados…» y nunca contiene texto literal del turno (ADR-010).
- **Changelog**: Las sesiones sin iniciativa se resumen con datos objetivos (turnos y ficheros) y nunca con texto del turno.
- **Estado**: en-revision
- **Tiempo humano**: est. 3,6h · real —
- **Tiempo IA (ejec.)**: est. 1,8h · real —
- **Supervisión**: est. 0,45h (≈25 % IA) · real —
- **Previsión IA**: 1,19M in / 103k out tok · 10,2 €
- **Dependencias**: T-09
- **Tipo**: hooks
- **Archivos**: `agent-kits/shared/journal.py`, `agent-kits/shared/test_journal_resumen_sin_cita.py`
- **Cubre (tests)**: `agent-kits/shared/test_journal_resumen_sin_cita.py`
- **Verificación**:
  - `python -m pytest -q agent-kits/shared/test_journal_resumen_sin_cita.py` → todos en verde, incl. la búsqueda del texto del turno en el resumen: no aparece

**Criterios de aceptación**
- [ ] [GWT] CA-06 — Dado una sesión sin iniciativa y con cambios, Cuando se escribe la entrada con resumen determinista, Entonces el resumen es «Sesión sin iniciativa: N turnos, ficheros tocados…» y no contiene texto literal del turno.

**Subtareas**
- [ ] RED: resumen con un turno de texto distintivo
- [ ] Plantilla del resumen
- [ ] Comprobar que `<private>` sigue excluyendo el turno

**Evidencia (2026-12-17)** — RED `533ea2c`, GREEN `f000560`:
- Sin iniciativa: «Sesión sin iniciativa: N turno(s), ficheros tocados: a, b, c (+k más)»; con iniciativa: «Sesión sobre X: N turno(s), K decisión(es), M pendiente(s)». Las decisiones y pendientes extraídos son citas del turno: se cuentan y nunca se copian (decisión del usuario: el resumen determinista nunca es una cita). Un turno `<private>` no aporta nada.
- `python -m pytest -q agent-kits/shared/test_journal_resumen_sin_cita.py` → `12 passed` (busca el texto distintivo del turno en el resumen: no aparece, con y sin iniciativa). Se actualizaron dos pruebas de `test_journal.py` y el golden `tests/fixtures/session-context-golden.json`, que esperaban la cita.

**Evidencia fix1 (2026-12-17)** — `docs/observability.md` y `docs/en/observability.md` ya no dicen que el resumen lleva «la primera decisión»: describen el resumen actual (recuentos y ficheros, nunca una cita del turno). Commit `f78de9e`.

**Notas**: sin notas.


RED: `agent-kits/shared/test_journal_resumen_sin_cita.py` falló con AssertionError: el resumen cita la decision del turno y dice Sesion sobre n/a (10 failed) · 2026-12-17.

### T-11 — Comando de depuración del journal con `--apply`

- **Descripción**: Subcomando de `journal.py` que lista las entradas candidatas a basura (sin resumen real) y solo las borra con `--apply`, conservando las de resumen real.
- **Changelog**: Hay un comando para listar y, solo si se confirma con `--apply`, depurar las entradas basura del journal.
- **Estado**: en-progreso
- **Tiempo humano**: est. 3h · real —
- **Tiempo IA (ejec.)**: est. 1,5h · real —
- **Supervisión**: est. 0,38h (≈25 % IA) · real —
- **Previsión IA**: 989k in / 86k out tok · 8,5 €
- **Dependencias**: T-09
- **Tipo**: hooks
- **Archivos**: `agent-kits/shared/journal.py`, `agent-kits/shared/test_journal_depuracion.py`, `docs/observability.md`, `docs/en/observability.md`
- **Cubre (tests)**: `agent-kits/shared/test_journal_depuracion.py`
- **Verificación**:
  - `python -m pytest -q agent-kits/shared/test_journal_depuracion.py` → todos en verde: sin `--apply` no borra nada

**Criterios de aceptación**
- [ ] [GWT] CA-07 — Dado un journal con entradas basura previas, Cuando se ejecuta el comando de depuración, Entonces lista las candidatas, no borra nada sin confirmación o `--apply`, y conserva las entradas con resumen real.

**Subtareas**
- [ ] RED: depuración en seco y con `--apply`
- [ ] Subcomando y salida
- [ ] Documentar en `observability.md` (EN y ES)

**Evidencia (2026-12-17)** — RED `570dfa1`, GREEN `5da1048`:
- `journal.py depurar [--apply] [--json]`: lista las entradas basura (hechas por el hook o `recover`, de resumen determinista, de a lo sumo un turno, sin ficheros tocados, tareas, marcadores, decisiones, pendientes ni continuidad, y sin el aviso de falta de git) y solo con `--apply` las borra y regenera el índice; conserva las de resumen real, por IA, manuales y las ajenas al formato. Documentado en `docs/observability.md` y `docs/en/observability.md`.
- `python -m pytest -q agent-kits/shared/test_journal_depuracion.py` → `9 passed` (sin `--apply` no borra nada).

**Evidencia fix1 (2026-12-17)** — RED `091aee9`, GREEN `f78de9e`:
- Important: un campo ausente no es 0. `depurar` solo considera candidata una entrada con `turnos` y `resumen_por: determinista` presentes (las del formato anterior, v1.16.0 a v1.17.1, no los tienen y no se tocan aunque tengan un resumen real); con `sesion.captura: false` ningún recuento de turnos es fiable y no hay candidatas; un resumen manual, por IA o enriquecido no se borra nunca.
- `python -m pytest -q agent-kits/shared/test_journal_depuracion.py` → `14 passed`.

**Evidencia fix2 (2026-12-17)** — RED `18a2889`, GREEN `6dddfab`:
- H1 (Important): `depurar` ya no lee `sesion.captura`; `_es_basura` decide con lo que lleva escrito la entrada y descarta cualquier entrada con una viñeta «conservada: …» en `## Avisos` (`MARCA_CONSERVADA`, la misma constante con la que `_motivo_de_descarte` la escribe). Se sustituye la prueba que conservaba todo con la captura apagada por cinco que fijan la conducta nueva (entrada conservada + captura reactivada, resultado igual con `false`/`true`/ausente, marca en cualquier posición y con cualquier motivo, entrada sin marca sí se depura).
- H3: `docs/observability.md` y `docs/en/observability.md` recogen que `depurar` no toca el formato anterior ni lo conservado por duda y que decide con la propia entrada.
- `python -m pytest -q agent-kits/shared/test_journal_depuracion.py` → verde (con `test_journal_filtro_de_sesiones.py`: `46 passed`).

**Notas**: sin notas.


RED: `agent-kits/shared/test_journal_depuracion.py` falló con journal.py: error: argument cmd: invalid choice: 'depurar' · 2026-12-17.


RED: `agent-kits/shared/test_journal_depuracion.py (fix1)` falló con AssertionError: depurar --apply borra una entrada del formato anterior sin turnos ni resumen_por (4 failed) · 2026-12-17.


RED: `agent-kits/shared/test_journal_depuracion.py` falló con 7 failed (depurar borra una entrada conservada con la captura apagada al reactivarla y decide con la configuración de ahora) · 2026-12-17.

### T-12 — `/setup` explica `sesion.resumen: true`

- **Descripción**: `/setup` explica qué hace `sesion.resumen: true`, que requiere `ANTHROPIC_API_KEY` y `claude` en el PATH, y que por defecto está apagado.
- **Changelog**: `/setup` explica la opción de resumen por IA del journal y lo que necesita.
- **Estado**: en-revision
- **Tiempo humano**: est. 1,8h · real —
- **Tiempo IA (ejec.)**: est. 0,9h · real —
- **Supervisión**: est. 0,22h (≈25 % IA) · real —
- **Previsión IA**: 594k in / 52k out tok · 5,1 €
- **Dependencias**: T-10
- **Tipo**: docs
- **Archivos**: `commands/setup.md`, `docs/agents/CONTRACTS.md`, `interop/**` (regenerado: `commands/` o `hooks/` tocados)
- **Cubre (tests)**: —
- **Verificación**:
  - `grep -n "sesion.resumen" commands/setup.md` → aparece el texto con `ANTHROPIC_API_KEY` y `claude`
  - `python scripts/export-interop.py --check` → exit 0

**Criterios de aceptación**
- [ ] `/setup` explica `sesion.resumen: true` (qué hace, `ANTHROPIC_API_KEY`, `claude` en el PATH).

**Subtareas**
- [ ] Redactar el párrafo en `/setup`
- [ ] Regenerar interop

**Evidencia (2026-12-17)** — GREEN `04b2a2b` (TDD n/a: prosa):
- `grep -n "sesion.resumen" commands/setup.md` → línea 37: explica `sesion.resumen: true`, que requiere `ANTHROPIC_API_KEY` y `claude` en el PATH, que por defecto está apagado y que el resumen determinista nunca cita el turno. `python scripts/export-interop.py --check` → 86 ficheros al día. `docs/agents/CONTRACTS.md` no ha necesitado cambios.

**Notas**: Cierre de fase: réplica Linux y revisión antes de la Fase 5.

---

## Fase 5 — Ergonomía del adaptador y relaciones de hitos (C-04, F2)

**Estado**: completado · **Estimado**: 14,4h IA · **Real**: — · **Coste est.**: 82 € · **Tokens est.**: 10,32M · **Lentes**: A + B

> Cinco mejoras pequeñas sobre `kairos.py` más las relaciones deterministas de los hitos; `event_id` inmutable.

### T-13 — `id_prefix` dominante en `approved/` con aviso de discrepancia

- **Descripción**: `/setup` calcula el prefijo de ID dominante en `approved/` y lo propone en lugar del de `taxonomy.json`, avisando de la discrepancia.
- **Changelog**: `/setup` propone el prefijo de ID que ya usa la memoria aprobada y avisa si difiere del configurado.
- **Estado**: completado
- **Cerrada**: 2026-12-17
- **Tiempo humano**: est. 2,8h · real —
- **Tiempo IA (ejec.)**: est. 1,5h · real —
- **Supervisión**: est. 0,38h (≈25 % IA) · real —
- **Previsión IA**: 989k in / 86k out tok · 8,5 €
- **Dependencias**: T-04
- **Tipo**: backend
- **Archivos**: `commands/setup.md`, `agent-kits/shared/knowledge-schema.py`, `skills/knowledge-services/scripts/test_id_prefix_dominante.py`, `interop/**` (regenerado: `commands/` o `hooks/` tocados)
- **Cubre (tests)**: `skills/knowledge-services/scripts/test_id_prefix_dominante.py`
- **Verificación**:
  - `python -m pytest -q skills/knowledge-services/scripts/test_id_prefix_dominante.py` → todos en verde
  - `python scripts/export-interop.py --check` → exit 0

**Criterios de aceptación**
- [x] [GWT] CA-09 — Dado `approved/` con prefijo dominante distinto del de `taxonomy.json`, Cuando se ejecuta `/setup`, Entonces propone el dominante y avisa de la discrepancia. — verificado: ver «Evidencia» (commits 500412b)

**Subtareas**
- [x] RED: `approved/` con prefijo dominante distinto
- [x] Cálculo del dominante
- [x] Texto en `/setup`

**Evidencia (2026-12-17)** — RED `8659a62`, GREEN `500412b`:
- `agent-kits/shared/knowledge-schema.py` calcula el prefijo dominante de `approved/` (ya no existe `backend-config.py` en esa ruta: el `Archivos` se corrige) y `commands/setup.md` lo propone y avisa de la discrepancia; `interop/**` regenerado.
- `python -m pytest -q skills/knowledge-services/scripts/test_id_prefix_dominante.py` → `12 passed`.
- `python scripts/export-interop.py --check` → `export-interop --check: 86 ficheros al día`.

**Notas**: sin notas.


RED: `skills/knowledge-services/scripts/test_id_prefix_dominante.py` falló con 6 failed, 6 passed (el dominante de approved/ no se propone ni se avisa de la discrepancia; instantánea del código anterior a 8659a62) · 2026-12-17.

### T-14 — `--check` con capacidades opcionales «no aplica»

- **Descripción**: Con una capacidad opcional desactivada y el resto sano, `--check` la cuenta como «no aplica», sale con 0 y nombra la que falla si la hay.
- **Changelog**: `--check` ya no falla por capacidades opcionales desactivadas y nombra la que realmente falla.
- **Estado**: completado
- **Cerrada**: 2026-12-17
- **Tiempo humano**: est. 2,8h · real —
- **Tiempo IA (ejec.)**: est. 1,5h · real —
- **Supervisión**: est. 0,38h (≈25 % IA) · real —
- **Previsión IA**: 989k in / 86k out tok · 8,5 €
- **Dependencias**: T-04
- **Tipo**: backend
- **Archivos**: `skills/knowledge-services/scripts/knowledge-sync.py`, `skills/knowledge-services/backends/kairos.py`, `agent-kits/shared/doctor.py`, `skills/knowledge-services/scripts/test_check_no_aplica.py`
- **Cubre (tests)**: `skills/knowledge-services/scripts/test_check_no_aplica.py`
- **Verificación**:
  - `python -m pytest -q skills/knowledge-services/scripts/test_check_no_aplica.py` → todos en verde

**Criterios de aceptación**
- [x] [GWT] CA-10 — Dado una capacidad opcional desactivada y el resto sano, Cuando se ejecuta `--check`, Entonces la cuenta como «no aplica», sale con 0 y nombra la capacidad que falla si la hay. — verificado: ver «Evidencia» (commits cc26d28)

**Subtareas**
- [x] RED: capacidad desactivada y capacidad rota
- [x] Estado «no aplica» y salida

**Evidencia (2026-12-17)** — RED `5623808`, GREEN `cc26d28`:
- `kairos.py` marca `no_aplica` la capacidad desactivada, `knowledge-sync.py --check` no la cuenta como fallo y nombra la que falla; `agent-kits/shared/doctor.py` (añadido al `Archivos`) entiende el estado.
- `python -m pytest -q skills/knowledge-services/scripts/test_check_no_aplica.py` → `5 passed`.

**Notas**: sin notas.


RED: `skills/knowledge-services/scripts/test_check_no_aplica.py` falló con 1 failed, 4 errors (--check cuenta la capacidad desactivada como fallo; instantánea anterior a 5623808) · 2026-12-17.

### T-15 — `episodic-sync --dry-run --verbose` con título, extracto y motivo

- **Descripción**: `episodic-sync --dry-run --verbose` muestra por cada hito título, extracto saneado (sin secretos) y motivo del descarte o del envío.
- **Changelog**: El modo de ensayo del envío episódico explica por qué cada hito se envía o se descarta.
- **Estado**: completado
- **Cerrada**: 2026-12-17
- **Tiempo humano**: est. 3,36h · real —
- **Tiempo IA (ejec.)**: est. 1,8h · real —
- **Supervisión**: est. 0,45h (≈25 % IA) · real —
- **Previsión IA**: 1,19M in / 103k out tok · 10,2 €
- **Dependencias**: T-01
- **Tipo**: backend
- **Archivos**: `skills/knowledge-services/scripts/episodic-sync.py`, `skills/knowledge-services/scripts/test_episodic_dry_run_verbose.py`, `skills/knowledge-services/references/kairos.md`
- **Cubre (tests)**: `skills/knowledge-services/scripts/test_episodic_dry_run_verbose.py`
- **Verificación**:
  - `python -m pytest -q skills/knowledge-services/scripts/test_episodic_dry_run_verbose.py` → todos en verde, incl. extracto saneado

**Criterios de aceptación**
- [x] [GWT] CA-11 — Dado hitos descartados, Cuando se ejecuta `episodic-sync --dry-run --verbose`, Entonces cada hito sale con título, extracto saneado y motivo del descarte o del envío. — verificado: ver «Evidencia» (commits 072c0bb)
- [x] El ensayo no hace red ni escribe en la cola. — verificado: ver «Evidencia» (commits 072c0bb)

**Subtareas**
- [x] RED: hitos descartados y enviados
- [x] Salida verbosa
- [x] Saneado del extracto con `redact.py`

**Evidencia (2026-12-17)** — RED `60b9ef2`, GREEN `072c0bb`:
- `episodic-sync.py --dry-run --verbose` imprime por episodio título, extracto saneado con `redact.py` y motivo (`motivo_episodio` del adaptador, sin red ni escritura en la cola).
- `python -m pytest -q skills/knowledge-services/scripts/test_episodic_dry_run_verbose.py` → `8 passed` (incl. el extracto saneado y que el ensayo no escribe en la cola).

**Notas**: sin notas.


RED: `skills/knowledge-services/scripts/test_episodic_dry_run_verbose.py` falló con 6 failed, 2 passed (--verbose no existe: sin título, extracto ni motivo; instantánea anterior a 60b9ef2) · 2026-12-17.

### T-16 — Hitos con título «<iniciativa> · Diseño: <título>», etiquetas y `category` condicional

- **Descripción**: El evento de un hito de diseño lleva el título «<iniciativa> · Diseño: <título>» y etiquetas `iniciativa:`, `artefacto:`, `categoria:`. Lección → `learning`, decisión → `note`. `category` solo se envía si `capabilities.features` incluye `event_category`. El `event_id` de un hito no cambia entre ejecuciones.
- **Changelog**: Los hitos llegan a Kairos con un título legible, etiquetas por iniciativa y la categoría que corresponde.
- **Estado**: completado
- **Cerrada**: 2026-12-17
- **Tiempo humano**: est. 4,48h · real —
- **Tiempo IA (ejec.)**: est. 2,4h · real —
- **Supervisión**: est. 0,6h (≈25 % IA) · real —
- **Previsión IA**: 1,58M in / 138k out tok · 13,6 €
- **Dependencias**: T-01
- **Tipo**: backend
- **Archivos**: `skills/knowledge-services/backends/kairos.py`, `skills/knowledge-services/scripts/test_kairos_hitos_titulo_etiquetas.py`, `skills/knowledge-services/references/kairos.md`
- **Cubre (tests)**: `skills/knowledge-services/scripts/test_kairos_hitos_titulo_etiquetas.py`
- **Verificación**:
  - `python -m pytest -q skills/knowledge-services/scripts/test_kairos_hitos_titulo_etiquetas.py` → todos en verde, con fixtures con y sin `event_category`
  - `python -m pytest -q skills/knowledge-services/scripts/test_kairos_episodios.py` → sin regresiones

**Criterios de aceptación**
- [x] [GWT] CA-12 — Dado un hito de diseño, Cuando se prepara el evento, Entonces el título es «<iniciativa> · Diseño: <título>», lleva etiquetas `iniciativa:`, `artefacto:`, `categoria:`; lección → `learning`, decisión → `note`; `category` solo si `capabilities.features` incluye `event_category`. — verificado: ver «Evidencia» (commits 8808d03)
- [x] Idempotencia: el `event_id` de un hito no cambia entre ejecuciones (test). — verificado: ver «Evidencia» (commits 8808d03)

**Subtareas**
- [x] RED: evento de hito con y sin `features`
- [x] Título y etiquetas
- [x] Mapeo lección/decisión
- [x] Test de `event_id` estable

**Evidencia (2026-12-17)** — RED `c4eb526`, GREEN `8808d03`:
- Título «<iniciativa> · Diseño|Evaluación|Retro: <título>», etiquetas `iniciativa:`/`artefacto:`/`categoria:` en `payload.tags`, `learning` para la lección y `note` para la decisión; `event_id` independiente de título y etiquetas.
- **Ubicación de `category` (duda):** `kairos.py` la escribe en `payload.category`, junto a `payload.tags`, y solo si `features` incluye `event_category`. Las fixtures del contrato (`6d8590b`) fijan el `event_type` cerrado y la capacidad `event_category`, pero **no** dónde va `category` en el evento; no hay otra fuente local para confirmarlo. Hoy ningún servidor anuncia `event_category`, así que en la práctica solo viajan las etiquetas. Queda anotado en `references/kairos.md` y **pendiente de confirmar con Kairos** antes de que un servidor la anuncie.
- `python -m pytest -q skills/knowledge-services/scripts/test_kairos_hitos_titulo_etiquetas.py` → `10 passed` (con y sin `event_category`).
- `python -m pytest -q skills/knowledge-services/scripts/test_kairos_episodios.py` → `127 passed` (sin regresiones).

**Evidencia fix1 (2026-12-17)** — RED `73e0b42`, GREEN `7df4efb`:
- Kairos confirmó (Payload de su `origin/main`): `category` va en `payload.category`, cadena opcional de hasta 200 caracteres, aceptada por el servidor 0.4.x; **no existe `features.event_category`**. `kairos.py` la envía siempre, sin condición, y ya no lee `features` (se retira `features` de `_payload_episodico`, `_sobre_episodico` y `capturar`). Queda sin efecto la duda de ubicación de la evidencia anterior.
- `python -m pytest -q skills/knowledge-services/scripts/test_kairos_hitos_titulo_etiquetas.py` → verde (la categoría viaja con y sin `features`, también con un texto en `features`; la lección es `learning` con `leccion`).

**Notas**: Riesgo: cambiar el `event_id` de hitos ya enviados rompería la idempotencia en Kairos.


RED: `skills/knowledge-services/scripts/test_kairos_hitos_titulo_etiquetas.py` falló con 6 failed, 4 passed (sin título por iniciativa, etiquetas ni category condicional; instantánea anterior a c4eb526) · 2026-12-17.


RED: `skills/knowledge-services/scripts/test_kairos_hitos_titulo_etiquetas.py` falló con 2 failed (category no viaja sin features.event_category, que no existe) · 2026-12-17.

### T-17 — Carpeta `docs/knowledge/evidence/<fecha>-<slug>/` con redacción

- **Descripción**: El curador acepta como fuente un fichero de `docs/knowledge/evidence/<fecha>-<slug>/`, lo redacta antes de aceptarlo y nunca copia el original sin redactar.
- **Changelog**: Las evidencias de la memoria pueden vivir en una carpeta propia y se redactan antes de aceptarse.
- **Estado**: completado
- **Cerrada**: 2026-12-17
- **Tiempo humano**: est. 3,36h · real —
- **Tiempo IA (ejec.)**: est. 1,8h · real —
- **Supervisión**: est. 0,45h (≈25 % IA) · real —
- **Previsión IA**: 1,19M in / 103k out tok · 10,2 €
- **Dependencias**: T-06
- **Tipo**: backend
- **Archivos**: `agent-kits/shared/knowledge-curation.py`, `agent-kits/shared/knowledge-curation-rules.py`, `agent-kits/shared/redact.py`, `agent-kits/shared/test_evidencia_carpeta_redaccion.py`, `agent-kits/knowledge-curator/curator-gate.py`, `skills/confluence-publish/scripts/confluence-scope.py`, `skills/confluence-publish/scripts/test_memory_curation_scope.py`, `skills/confluence-publish/assets/confluence.example.json`
- **Cubre (tests)**: `agent-kits/shared/test_evidencia_carpeta_redaccion.py`
- **Verificación**:
  - `python -m pytest -q agent-kits/shared/test_evidencia_carpeta_redaccion.py` → todos en verde

**Criterios de aceptación**
- [x] [GWT] CA-13 — Dado un fichero en `docs/knowledge/evidence/<fecha>-<slug>/` con un secreto, Cuando el curador lo usa como fuente, Entonces la evidencia se acepta con el secreto redactado y el original no se copia sin redactar. — verificado: ver «Evidencia» (commits 5253de4)

**Subtareas**
- [x] RED: evidencia con un secreto canario
- [x] Ruta aceptada y redacción
- [x] `curator-gate.py` admite la fuente

**Evidencia (2026-12-17)** — RED `c91560d`, GREEN `5253de4`:
- `knowledge-curation-rules.py` fija la forma de la fuente (`docs/knowledge/evidence/<AAAA-MM-DD>-<slug>/<fichero>`, un nivel, sin `..`) y la valida en `validar_aprobacion` (gate y servicio); el gate comprueba que exista y avisa de que se redactará; `knowledge-curation.py` lee cada evidencia al aprobar (acotada a `MAX_BYTES`, UTF-8), la redacta con `redact.py` y guarda en el registro de la operación solo la ruta, el hash del original, el texto redactado y si cambió algo. El original no se copia ni se toca. Un fallo de lectura, tamaño o codificación da `invalid_evidence_source`.
- `python -m pytest -q agent-kits/shared/test_evidencia_carpeta_redaccion.py` → `15 passed` (canario: no queda rastro fuera del original).

**Evidencia fix1 (2026-12-17)** — RED `73e0b42`, GREEN `7df4efb`:
- `docs/knowledge/evidence/**` entra en `ALWAYS_EXCLUDE` de `confluence-scope.py` (como `docs/security-scan/**`, también con mayúsculas) y en el `exclude` y el comentario de `confluence.example.json`: con `include: **/*.md` el original sin redactar ya no se publica (CWE-200/538). Otros exportadores revisados: `knowledge-portability.py` solo codifica `approved/`; `training-data-services` (`export-cases.py`) solo lee `docs/roadmap/` y el journal; el panel y la consola solo leen `approved/`, `candidates/` y `journal/`. Ninguno recoge la carpeta.
- `python -m pytest -q skills/confluence-publish tests/test_confluence_scope.py` → verde, con `evidence/2026-12-10-demo` en la prueba de exclusión y en la del staging.

**Notas**: Cierre de fase: réplica Linux y revisión antes de la Fase 6.


RED: `agent-kits/shared/test_evidencia_carpeta_redaccion.py` falló con 13 failed, 2 passed (el gate y el curador no aceptan la carpeta de evidencia ni la redactan) · 2026-12-17.


RED: `skills/confluence-publish/scripts/test_memory_curation_scope.py` falló con 3 failed (docs/knowledge/evidence/** se publica con include **/*.md) · 2026-12-17.

### T-34 — Relaciones deterministas en la proyección episódica y traducción a `facts` en el adaptador `kairos`

- **Descripción**: El núcleo genera, sin LLM, la lista `relaciones: [{sujeto, predicado, objeto, evidencia}]` leída del ledger y de los frontmatter: iniciativa `tiene_tarea` T-XX; T-XX `toca` fichero (campo `Archivos`); hito `pertenece_a` iniciativa; iniciativa `tiene_artefacto` spec, design, plan o retro; lección o decisión aprobada `se_apoya_en` fuente (campo `fuentes`); ADR `afecta_a` pieza, solo si el ADR lo declara de forma estructurada. La lista de predicados es cerrada y versionada, y coincide con la del CA-70 de la spec `identity-oauth` de Kairos (commit `6148188`, rama `feat/oauth-identity`). `evidencia` es una línea literal que el plugin incluye en el `content` del episodio. El adaptador `kairos` la traduce a `facts` (`subject`, `predicate`, `object`, `evidence_quote`) con los límites de `_LIMITES_HECHO`, tope de 30 con prioridad de las relaciones de la iniciativa sobre las de fichero y redacción de secretos; los demás adaptadores la ignoran. `/doctor` avisa, de forma aditiva y opcional, si `capabilities.features` indica que el proyecto no proyecta hechos (`temporal_projection`, CA-71 de Kairos). El núcleo no nombra ningún backend.
- **Changelog**: Los hitos enviados a la memoria incluyen relaciones deterministas (iniciativa, tarea, fichero, artefacto, fuente) que Kairos convierte en hechos, y `/doctor` avisa si el proyecto no los proyecta.
- **Estado**: completado
- **Cerrada**: 2026-12-17
- **Tiempo humano**: est. 10,08h · real —
- **Tiempo IA (ejec.)**: est. 5,4h · real —
- **Supervisión**: est. 1,35h (≈25 % IA) · real —
- **Previsión IA**: 3,56M in / 310k out tok · 30,6 €
- **Dependencias**: T-16
- **Tipo**: backend
- **Archivos**: `skills/knowledge-services/scripts/episodic_relations.py`, `skills/knowledge-services/scripts/episodic-sync.py`, `skills/knowledge-services/scripts/knowledge-sync.py`, `skills/knowledge-services/backends/kairos.py`, `skills/knowledge-services/scripts/test_episodic_relaciones.py`, `skills/knowledge-services/scripts/test_kairos_hechos_desde_relaciones.py`, `skills/knowledge-services/scripts/test_nucleo_sin_backend_concreto.py`, `skills/knowledge-services/scripts/test_kairos_hitos_titulo_etiquetas.py`, `agent-kits/shared/capabilities.py`, `agent-kits/shared/doctor.py`, `tests/integration/kairos-it.py`, `skills/knowledge-services/references/kairos.md`
- **Cubre (tests)**: `skills/knowledge-services/scripts/test_episodic_relaciones.py`, `skills/knowledge-services/scripts/test_kairos_hechos_desde_relaciones.py`
- **Verificación**:
  - `python -m pytest -q skills/knowledge-services/scripts/test_episodic_relaciones.py` → todos en verde: un caso por predicado, lista de predicados cerrada y versionada, sin LLM y misma salida en dos ejecuciones
  - `python -m pytest -q skills/knowledge-services/scripts/test_kairos_hechos_desde_relaciones.py` → todos en verde: límites de `_LIMITES_HECHO`, tope de 30 con prioridad de iniciativa, secreto canario redactado y adaptadores distintos de kairos la ignoran
  - `python -m pytest -q skills/knowledge-services/scripts/test_nucleo_sin_backend_concreto.py` → en verde: el núcleo no nombra Kairos
  - `python tests/integration/kairos-it.py --fase hechos` → sin pila aislada: exit 0 con omisión y motivo; con pila, los hechos aparecen en la proyección

**Criterios de aceptación**
- [x] [GWT] Relaciones — Dado un ledger y los frontmatter de una iniciativa, Cuando se prepara la proyección episódica, Entonces `relaciones` contiene `tiene_tarea`, `toca`, `pertenece_a`, `tiene_artefacto`, `se_apoya_en` y, solo con declaración estructurada, `afecta_a`, sin usar un modelo. — verificado: ver «Evidencia» (commits 090d7fb y 7df4efb)
- [x] La lista de predicados es cerrada, versionada y coincide con la del CA-70 de Kairos (`6148188`); un predicado fuera de la lista se rechaza. — verificado: ver «Evidencia» (commits 090d7fb y 7df4efb)
- [x] `evidencia` es una línea literal que figura en el `content` del episodio. — verificado: ver «Evidencia» (commits 090d7fb y 7df4efb)
- [x] [GWT] Hechos — Dado un episodio con más de 30 relaciones, Cuando el adaptador `kairos` lo traduce, Entonces envía como máximo 30 `facts`, con prioridad para las de iniciativa sobre las de fichero, dentro de `_LIMITES_HECHO` y con los secretos redactados. — verificado: ver «Evidencia» (commits 090d7fb y 7df4efb)
- [x] [GWT] Capacidad — Dado `capabilities.features` sin `temporal_projection`, Cuando corre `/doctor`, Entonces avisa de que el proyecto no proyecta hechos; con la capacidad o sin `features`, no avisa y no es un error (CA-71 de Kairos). — movido a T-36 por la replanificación: el aviso sale de `features.temporal_projection` de `kairos-mem status --json`, no de una clave local
- [x] Casos nuevos en `tests/integration/kairos-it.py` (fase `hechos`) para el contrato de los hechos. — verificado: ver «Evidencia» (commits 090d7fb y 7df4efb)

**Subtareas**
- [x] RED: un test por predicado y por regla de priorización
- [x] Generador neutro en el núcleo (lista de predicados versionada)
- [x] Traducción a `facts` en `kairos.py`
- [x] Aviso aditivo en `/doctor` con fixture con y sin `temporal_projection` — movido a T-36 por la replanificación (el aviso sale de `kairos-mem status --json`)
- [x] Casos en `kairos-it.py` y fila en `references/kairos.md`

**Evidencia (2026-12-17)** — RED `4bed373` y `9383953`, GREEN `090d7fb`:
- `skills/knowledge-services/scripts/episodic_relations.py` (núcleo, sin backend, red ni procesos): `PREDICADOS` cerrados y versionados (`VERSION_PREDICADOS = 1`), `relacion()` rechaza un predicado fuera de la lista y una evidencia vacía o de varias líneas; `relaciones_del_hito` lee el ledger y los frontmatter (`tiene_tarea`, `toca`, `pertenece_a`, `tiene_artefacto`, `se_apoya_en`, `afecta_a` solo con `afecta_a:` estructurado en un ADR). `episodic-sync.py` las adjunta al hito (`relaciones`); `evidencia` es una línea de la fuente (o un fragmento literal de ella de hasta 300 caracteres, centrado en el fichero cuando la lista `Archivos` es larga).
- `kairos.py` traduce a `payload.facts` (hasta 30; primero las de la iniciativa, al final las de fichero; límites de `_LIMITES_HECHO`; secretos redactados) y añade al `content` una sección «Relaciones:» con las citas, de modo que cada `evidence_quote` figura literal; ignora predicados fuera de la lista (`_PREDICADOS_HECHO`, comprobado contra el núcleo). Los demás adaptadores las ignoran (`claude_mem` produce lo mismo con y sin ellas).
- `/doctor`: con `features` declarado sin `temporal_projection`, `health()` añade la fila `hechos` con estado `aviso` (aditivo: no cuenta como fallo ni como «no aplica»; sin `features` o con la capacidad, no hay fila). `doctor.py` y `knowledge-sync.py --check` conocen el estado `aviso` (el segundo, añadido al `Archivos`).
- Fase `hechos` en `tests/integration/kairos-it.py`: sin pila aislada, exit 0 con «OMITIDO»; con pila comprueba la entrega y el recibo del evento con relaciones. **No** lee la proyección temporal (el cliente no tiene esa lectura y exige un servidor con `temporal_projection`): queda para la validación contra el servidor real (T-33). Fila en `references/kairos.md`.
- **Pendiente externo:** los predicados son los de CA-70 según el encargo, sin vendorizar el contrato de Kairos (`6148188` no está en su remoto).
- `python -m pytest -q skills/knowledge-services/scripts/test_episodic_relaciones.py` → `18 passed`.
- `python -m pytest -q skills/knowledge-services/scripts/test_kairos_hechos_desde_relaciones.py` → `18 passed`.
- `python -m pytest -q skills/knowledge-services/scripts/test_nucleo_sin_backend_concreto.py` → `11 passed`.
- `python tests/integration/kairos-it.py --fase hechos` → `kairos-it: OMITIDO (faltan KAIROS_IT_*)`, exit 0.

**Evidencia fix1 (2026-12-17)** — RED `73e0b42`, GREEN `7df4efb`:
- H1: se **retira** la lectura de la clave local `features` (`kairos.py`) y con ella la fila `hechos` de `health()`; el aviso de `temporal_projection` queda como **dependencia de T-35/T-37** (vendrá de `features.temporal_projection` en `kairos-mem status --json`). El estado `aviso` que entienden `doctor.py` y `knowledge-sync.py --check` se conserva para ese uso. Prueba nueva: una clave `features` local, del tipo que sea, no produce aviso ni cambia la salud.
- Tope: el adaptador calcula el espacio que deja el `content` (100.000) y solo añade las relaciones que caben, hasta ninguna; el hito ya no falla.
- Rutas: el núcleo envía `toca` relativo al repo (una absoluta dentro del repo se relativiza, la absoluta ajena o del home se descarta) y sintetiza la evidencia sin la ruta absoluta; el adaptador descarta además cualquier relación cuyo sujeto u objeto sea absoluto, de red o del home.
- Routing: `memorias_aprobadas` solo recoge entradas cuya `category` tenga `routing` activo hacia el backend (`true` o `summary`, tomado de `taxonomy.json` en `episodic-sync.py`); sin categorías indicadas no sale ninguna (fail-closed).
- `episodic_relations.py` añadido a `NUCLEO` de `test_nucleo_sin_backend_concreto.py`.
- `python -m pytest -q skills/knowledge-services/scripts/test_episodic_relaciones.py skills/knowledge-services/scripts/test_kairos_hechos_desde_relaciones.py skills/knowledge-services/scripts/test_nucleo_sin_backend_concreto.py` → verde.

**Notas**: Acordada con Kairos y dentro del objetivo del usuario; entra en F2 (hitos). Estimación del coordinador: 1 a 1,5 días con TDD y revisión (aquí 4,5 h IA base ≈ 8,4 h humanas base). Dependencia externa de contrato: predicados de CA-70 y `temporal_projection` de CA-71 en la rama `feat/oauth-identity` de Kairos (commit `6148188`); si aún no está en su remoto, la fixture se marca provisional y no se vendoriza un commit no publicado.

---


RED: `skills/knowledge-services/scripts/test_episodic_relaciones.py` falló con 1 failed, 17 errors (falta episodic_relations.py) y test_kairos_hechos_desde_relaciones.py: 9 failed, 5 passed (el adaptador no traduce relaciones a facts) · 2026-12-17.


RED: `skills/knowledge-services/scripts/test_kairos_hechos_desde_relaciones.py::test_con_features_sin_temporal_projection_avisa_sin_degradar_la_salud` falló con 2 failed (health no añade la fila hechos con estado aviso y doctor no conoce ese estado) · 2026-12-17.


RED: `skills/knowledge-services/scripts/test_episodic_relaciones.py` falló con 7 failed (toca con ruta absoluta, routing por categoria) y test_kairos_hechos_desde_relaciones.py: 8 failed (tope del contenido, rutas absolutas, features local) · 2026-12-17.

## Fase 6 — Delegación en `kairos-mem` y `--status` (C-05, F3)

**Estado**: completado · **Estimado**: 6,3h IA · **Real**: — · **Coste est.**: 36 € · **Tokens est.**: 4,51M · **Lentes**: A + B + **C** (el adaptador nunca lee credenciales)

> v5.0.0 sin modo heredado: todo lo que va hacia Kairos lo hace `kairos-mem` v1.0.0 (transporte, autenticación y registro del MCP). Aquí el adaptador solo lo detecta y negocia el contrato.

### T-18 — Reverificar los formatos de MCP remoto de Claude Code, Codex y OpenCode

- **Descripción**: Con `research-first` y la documentación oficial vigente (Context7 o web), fijar el formato de registro de un MCP HTTP remoto con cabecera de clave y con OAuth en los tres clientes, su ámbito (usuario o proyecto) y cómo evitar escribir la clave en ficheros versionados. Resultado: informe con fuentes y fecha.
- **Estado**: cancelado
- **Tiempo humano**: est. 0h · real —
- **Tiempo IA (ejec.)**: est. 0h · real —
- **Supervisión**: est. 0h (≈25 % IA) · real —
- **Previsión IA**: 0k in / 0k out tok · 0 €
- **Dependencias**: T-04
- **Tipo**: investigación
- **Archivos**: `docs/roadmap/2026-12-16-kairos-cliente/testing/mcp-formatos-clientes.md`
- **Cubre (tests)**: —
- **Verificación**:
  - lectura: el informe cita la fuente oficial y la fecha por cliente, el ámbito elegido y cómo se evita guardar la clave en el repo → sin campos inventados

**Criterios de aceptación**
- [ ] Informe con el formato exacto (clave y OAuth) de cada cliente, ámbito y fuente.
- [ ] Se declara qué cliente no admite OAuth remoto sin cabecera y cómo degrada.

**Subtareas**
- [ ] Consultar la doc oficial de cada cliente
- [ ] Redactar el informe
- [ ] Decidir ámbito (supuesto: de usuario)

**Notas**: Cancelada: trasladado a kairos-mem por decisión del usuario del 2026-12-16. Estimación anterior: 1,0 h IA base de C-05. Incógnita declarada en la spec: se reverifica antes de comprometer el formato.

### T-19 — `/setup` registra Kairos como MCP en los tres clientes con la clave de solo lectura

- **Descripción**: Generación del registro del MCP de Kairos para Claude Code, Codex y OpenCode con la clave de solo lectura, referenciada por entorno o fichero privado y nunca escrita en ficheros del repo. `/setup` lo ofrece y no aplica nada sin aceptación. Un test de generación por cliente.
- **Changelog**: `/setup` puede registrar Kairos como MCP en Claude Code, Codex y OpenCode sin guardar la clave en el repo.
- **Estado**: cancelado
- **Tiempo humano**: est. 0h · real —
- **Tiempo IA (ejec.)**: est. 0h · real —
- **Supervisión**: est. 0h (≈25 % IA) · real —
- **Previsión IA**: 0k in / 0k out tok · 0 €
- **Dependencias**: T-18
- **Tipo**: backend
- **Archivos**: `commands/setup.md`, `agent-kits/shared/mcp-register.py`, `agent-kits/shared/test_mcp_register_tres_clientes.py`, `skills/knowledge-services/backends/kairos.py`, `docs/CUSTOMIZATION.md`, `interop/**` (regenerado: `commands/` o `hooks/` tocados)
- **Cubre (tests)**: `agent-kits/shared/test_mcp_register_tres_clientes.py`
- **Verificación**:
  - `python -m pytest -q agent-kits/shared/test_mcp_register_tres_clientes.py` → todos en verde: un test de generación por cliente y uno de que la clave no aparece en ningún fichero del repo
  - `python scripts/export-interop.py --check` → exit 0

**Criterios de aceptación**
- [ ] [GWT] CA-14 — Dado `/setup` con Kairos activo, Cuando el usuario acepta, Entonces Kairos queda registrado como MCP en Claude Code, Codex y OpenCode con la clave de solo lectura, sin escribir la clave en ficheros del repo; los tres formatos tienen test de generación.
- [ ] Un cliente que no admita el formato degrada con aviso, sin bloquear.

**Subtareas**
- [ ] RED: generación por cliente con clave canario
- [ ] Módulo de registro `mcp-register.py` (genérico, recibe el backend por configuración)
- [ ] Integrar en `/setup`
- [ ] Regenerar interop

**Notas**: Cancelada: trasladado a kairos-mem por decisión del usuario del 2026-12-16. Estimación anterior: 4,0 h IA base de C-05. Lente C obligatoria: la clave no puede acabar en `.mcp.json`, `opencode.json` ni `config.toml` versionados. El núcleo no nombra Kairos.

### T-20 — `read_key_file` opcional si la clave de escritura lee (comprobado con una lectura real)

- **Descripción**: `config.read_key_file` deja de ser obligatoria cuando la clave de escritura lee; `/doctor` lo comprueba con una lectura real (`GET /v1/auth/me` y una lectura de prueba) y avisa si falla.
- **Changelog**: Basta una sola clave si permite leer y escribir; `/doctor` lo comprueba con una lectura real.
- **Estado**: cancelado
- **Tiempo humano**: est. 0h · real —
- **Tiempo IA (ejec.)**: est. 0h · real —
- **Supervisión**: est. 0h (≈25 % IA) · real —
- **Previsión IA**: 0k in / 0k out tok · 0 €
- **Dependencias**: T-04
- **Tipo**: backend
- **Archivos**: `skills/knowledge-services/backends/kairos.py`, `agent-kits/shared/capabilities.py`, `agent-kits/shared/doctor.py`, `skills/knowledge-services/scripts/test_kairos_lectura_sin_read_key.py`
- **Cubre (tests)**: `skills/knowledge-services/scripts/test_kairos_lectura_sin_read_key.py`
- **Verificación**:
  - `python -m pytest -q skills/knowledge-services/scripts/test_kairos_lectura_sin_read_key.py` → todos en verde
  - `python -m pytest -q agent-kits/shared/test_capabilities.py agent-kits/shared/test_doctor.py` → sin regresiones

**Criterios de aceptación**
- [ ] [GWT] CA-15 — Dado solo `write_key_file` y una lectura real correcta con ella, Cuando corre `/doctor`, Entonces la capacidad de lectura está sana sin `read_key_file`; si la lectura falla, avisa.

**Subtareas**
- [ ] RED: solo `write_key_file` con lectura correcta y fallida
- [ ] Validación opcional
- [ ] Fila de `/doctor`

**Notas**: Cancelada: la clave de lectura opcional ya no tiene sentido: con `kairos-mem` v1.0.0 el adaptador no lee ficheros de credenciales, por decisión del usuario del 2026-12-16 (v5.0.0 sin modo heredado). Estimación anterior: 2,0 h IA base de C-05.

### T-21 — `--status` resumido por iniciativa con opción de marcar lo histórico

- **Descripción**: `--status` resume por iniciativa las tareas cerradas anteriores al registro de hitos y ofrece marcarlas como históricas, sin listar cada tarea.
- **Changelog**: `--status` resume por iniciativa y permite marcar lo antiguo como histórico sin listar tarea a tarea.
- **Estado**: completado
- **Cerrada**: 2026-12-17
- **Tiempo humano**: est. 3,73h · real —
- **Tiempo IA (ejec.)**: est. 2,4h · real —
- **Supervisión**: est. 0,6h (≈25 % IA) · real —
- **Previsión IA**: 1,58M in / 138k out tok · 13,6 €
- **Dependencias**: T-35
- **Tipo**: backend
- **Archivos**: `skills/knowledge-services/scripts/knowledge-sync.py`, `skills/knowledge-services/scripts/episodic-sync.py`, `skills/knowledge-services/scripts/test_status_por_iniciativa.py`
- **Cubre (tests)**: `skills/knowledge-services/scripts/test_status_por_iniciativa.py`
- **Verificación**:
  - `python -m pytest -q skills/knowledge-services/scripts/test_status_por_iniciativa.py` → todos en verde

**Criterios de aceptación**
- [x] [GWT] CA-16 — Dado un ledger con tareas cerradas anteriores al registro de hitos, Cuando se ejecuta `--status`, Entonces resume por iniciativa y ofrece marcarlas como históricas, sin listar cada tarea.

**Subtareas**
- [x] RED: ledger con tareas anteriores
- [x] Resumen por iniciativa
- [x] Marca de histórico (no destructiva)

**Evidencia (2026-12-17)** — RED `b8e29c1`, GREEN `6cbf5f1`:
- `episodic-sync.py --status` resume por iniciativa las tareas cerradas sin registro de hitos («N tareas cerradas anteriores al registro de hitos») sin listarlas y ofrece `--marcar-historico [--iniciativa <slug>]`; esa marca escribe solo `.ledger-write/historico.json` (idempotente, ids), sin tocar `tasks.md` ni `hitos.jsonl`; una tarea cerrada después vuelve al resumen. Con registro de hitos se siguen listando las tareas sin hito una a una (comportamiento previo).
- `knowledge-sync.py` de `Archivos` no hizo falta: el `--status` vive en `episodic-sync.py`.
- `python -m pytest -q skills/knowledge-services/scripts/test_status_por_iniciativa.py` → `5 passed`; con `test_episodic_sync.py`, `test_episodic_dry_run_verbose.py`, `test_episodic_relaciones.py` y `test_nucleo_sin_backend_concreto.py`: `82 passed`.

**Evidencia fix1 (2026-12-17)** — RED `5a4ee63`, GREEN `92786e6`:
- Importante 4: `_sin_hito` aparta lo marcado en `historico.json` aunque la iniciativa tenga otros hitos y también tras cerrar tareas nuevas; `--marcar-historico` marca las tareas sin hito de iniciativas con registro. Con registro se siguen listando las no marcadas una a una.
- Minor 5: `historico.json` se escribe con `local-state.py` (`StateIO.locked` y `write`: temporal único, enlace exclusivo o sustitución atómica comprobada), sin `.tmp` de nombre fijo.
- Minor 6: `--iniciativa` inexistente o con ruta no válida es un error de uso (exit 2).
- `python -m pytest -q skills/knowledge-services/scripts/test_status_por_iniciativa.py` → `8 passed`; con la suite completa, `1007 passed, 1 skipped`.

**Notas**: Revisada el 2026-12-17: sin dependencia de la captura, el journal ni OAuth (solo ledger e hitos). Cierre de fase: réplica Linux y revisión (Lente C incluida) antes de la Fase 7.


RED: `skills/knowledge-services/scripts/test_status_por_iniciativa.py` falló con 4 failed, 1 passed: --status no resume por iniciativa y --marcar-historico no existe · 2026-12-17.


RED: `skills/knowledge-services/scripts/test_status_por_iniciativa.py` falló con fix1 de la Fase 6: 3 failed (historico parcial con hitos previos, iniciativa inexistente con exit 0, temporal de nombre fijo) · 2026-12-17.

### T-35 — Detección de `kairos-mem` y negociación del contrato; sin modo heredado

- **Descripción**: En la v5.0.0 todo lo que va hacia Kairos lo hace `kairos-mem` v1.0.0. El adaptador `kairos` lo detecta en este orden: `KAIROS_MEM_BIN`, el PATH y `~/.kairos/install.json` (solo para localizar el binario). Negocia con `kairos-mem version --json`, que devuelve `contracts: {"cli": "1", "memory": "1"}` (versiones como cadenas) y expone ambas versiones; si `cli` no es `"1"`, error claro. Sin `memory` (o con otra versión) la memoria de sesión se considera **no disponible**: degradación con aviso, nunca bloqueo (la iniciativa `memoria-proveedor` la consumirá). El ejecutable puede ser `.mjs`, `.cjs` o `.js` y entonces se lanza con Node; contrato de descubrimiento de `kairos-mem` (`79a1738`): `KAIROS_MEM_BIN` → PATH → `~/.kairos/install.json`. Si no lo encuentra, o el contrato no es compatible, da un error claro con el remedio «instala kairos-mem» y **no existe modo heredado** (ni claves `mp_`). Un doble local de la CLI que sigue el contrato CLI v1 de `kairos-mem` (códigos de salida y JSON por stdout) sirve para todas las pruebas, sin red. `/doctor` lo muestra igual. Más adelante los esquemas se vendorizarán desde `kairos-mem/contracts/cli/v1/` (evolución, sin rehacer esta tarea).
- **Changelog**: El adaptador de Kairos exige `kairos-mem`: lo detecta, comprueba su contrato y, si falta, dice cómo instalarlo.
- **Estado**: completado
- **Cerrada**: 2026-12-17
- **Tiempo humano**: est. 6,1h · real —
- **Tiempo IA (ejec.)**: est. 3,9h · real —
- **Supervisión**: est. 1h (≈25 % IA) · real —
- **Previsión IA**: 2,57M in / 223k out tok · 22,1 €
- **Dependencias**: T-01
- **Tipo**: backend
- **Archivos**: `skills/knowledge-services/backends/kairos.py`, `skills/knowledge-services/scripts/fixtures/kairos_mem_doble.py`, `skills/knowledge-services/scripts/test_kairos_mem_deteccion.py`, `skills/knowledge-services/references/kairos.md`
- **Cubre (tests)**: `skills/knowledge-services/scripts/test_kairos_mem_deteccion.py`
- **Verificación**:
  - `python -m pytest -q skills/knowledge-services/scripts/test_kairos_mem_deteccion.py` → todos en verde: orden de detección, ejecutable `.mjs/.cjs/.js` con Node, contrato compatible, incompatible y ausente → error claro, y `contracts` sin `memory` → degradación con aviso sin bloqueo
  - `python -m pytest -q skills/knowledge-services/scripts/test_nucleo_sin_backend_concreto.py` → en verde: el núcleo no nombra Kairos

**Criterios de aceptación**
- [x] [GWT] Detección — Dado `KAIROS_MEM_BIN`, un binario en el PATH y `~/.kairos/install.json`, Cuando el adaptador busca `kairos-mem`, Entonces usa ese orden y el primero que existe.
- [x] [GWT] Contrato — Dado `kairos-mem version --json` con un `contracts.cli` distinto de `"1"`, Cuando el adaptador negocia, Entonces falla con un error claro y el remedio de actualizar `kairos-mem`.
- [x] [GWT] Ausencia — Dado que `kairos-mem` no está, Cuando el adaptador arranca, Entonces da el error «instala kairos-mem» con el comando de instalación y no hay modo heredado. — acotado: vale para el modo kairos-mem; el camino con claves y cliente MCP lo retira `memoria-proveedor` (T-38).
- [x] [GWT] Negociación de contratos — Dado `version --json` con `contracts: {"cli": "1", "memory": "1"}`, Cuando el adaptador negocia, Entonces expone las dos versiones; y sin `memory`, Entonces la memoria de sesión queda no disponible con un aviso y el resto del adaptador sigue funcionando.
- [x] [GWT] Ejecutable de Node — Dado un `KAIROS_MEM_BIN` con extensión `.mjs`, `.cjs` o `.js`, Cuando el adaptador lo lanza, Entonces lo ejecuta con Node y sin shell.
- [x] El adaptador no lee ningún fichero de credenciales; del `install.json` solo toma la ruta del binario (y, si es absoluta y existe, la de `node`). — acotado: modo kairos-mem; el camino con claves lo retira `memoria-proveedor` (T-38).

**Subtareas**
- [x] RED: orden de detección y ausencia con el doble de la CLI
- [x] Negociación de `version --json` con `contracts` (`cli` y `memory`) y degradación sin `memory`
- [x] Lanzamiento con Node de `.mjs/.cjs/.js`
- [x] Error claro sin modo heredado
- [x] Doble local de la CLI en las fixtures

**Evidencia (2026-12-17)** — RED `f3e2c4a`, GREEN `19a9d96`:
- `kairos.py`: `localizar_kairos_mem` (`KAIROS_MEM_BIN` → PATH → `bin` de `install.json`, solo la ruta; un `KAIROS_MEM_BIN` inexistente no cae al resto, como en `kairos-mem`), `_lanzador_kairos_mem` (`.mjs/.cjs/.js` con Node, sin shell) y `negociar_kairos_mem` (`version --json`: exige `contracts.cli == "1"`, expone `cli` y `memory`; sin `memory` compatible, `memoria_sesion: false` con aviso; ausente o incompatible → `KairosMemError` con «instala kairos-mem» y los comandos, o «actualiza kairos-mem»). Sin modo heredado ni lectura de credenciales.
- Doble de la CLI en Node: `scripts/fixtures/kairos_mem_doble.py` (probado con `.mjs`, `.cjs` y `.js`). Referencia en `references/kairos.md`.
- Decisión: la fila de `/doctor` no se añade aquí porque `health()` sigue sondeando por MCP hasta T-36 (que lo sustituye y ya trae `agent-kits/shared/doctor.py` en su `Archivos`); queda para T-36.
- `python -m pytest -q skills/knowledge-services/scripts/test_kairos_mem_deteccion.py` → `13 passed`.
- `python -m pytest -q skills/knowledge-services/scripts/test_nucleo_sin_backend_concreto.py` → `11 passed` (ambos juntos: `24 passed`).

**Evidencia fix1 (2026-12-17)** — RED `5a4ee63`, GREEN `92786e6`:
- Importante 1: la detección queda conectada. `_cliente_kairos_mem` negocia una vez por binario (`_negociado_en_arranque`) y todo cliente (`_cliente_escritura`, `_clientes`, `consultar`) falla con «instala kairos-mem…» o «actualiza kairos-mem…»; `health()`/`--check` añaden la fila `kairos-mem` con el estado y los contratos (`cli 1 · memory 1`), y degradada con el remedio si falta o es incompatible. `doctor.py` no cambia: pinta las filas de `health()`.
- Importante 2: `_ejecutar` usa `Popen` con grupo propio (`CREATE_NEW_PROCESS_GROUP` o `start_new_session`), y al vencer el plazo `taskkill /T /F` o `killpg` mata el árbol y no espera sin límite a las tuberías heredadas. Prueba con un shim `.cmd` (o `sh`) que lanza un `node` colgado: vuelve con `transitorio` y el hijo muere.
- Importante 3: `_resolver_node` recorre solo directorios absolutos del PATH (nunca el actual ni entradas vacías o relativas), y `localizar_kairos_mem` salta las entradas relativas. **Corrección (fix2):** el motivo de que la prueba del `node.bat` plantado no diera rojo no era Python 3.13, sino que la variable `NoDefaultCurrentDirectoryInExePath` estaba definida en el entorno; la prueba ya la quita con `monkeypatch.delenv` y vuelve a ser una guarda real.
- `python -m pytest -q skills/knowledge-services/scripts/test_kairos_mem_deteccion.py` → `17 passed`; suite completa de `skills/knowledge-services/scripts` y `agent-kits/shared/test_seguridad_transversal_kairos_cliente.py` → `1007 passed, 1 skipped`.

**Evidencia fix2 (2026-12-17)** — RED `66a8808`, GREEN `710ca0f`:
- Un único lanzador `_lanzar_con_plazo` (sin shell, grupo propio, plazo duro, muerte del árbol) sirve a la negociación y a `_ejecutar`; la negociación respeta `_MEM_PLAZO_S` y el `_deadline_at` de la lectura, y un cliente con el plazo vencido no lanza nada.
- `taskkill` se lanza por `%SystemRoot%\System32\taskkill.exe` (si no existe, solo `kill`). Un `.cmd` o `.bat` nunca se lanza: se sustituye por el `.mjs` de `node_modules/@daycry/kairos-mem` junto al shim (`bin` en cadena u objeto, dentro del paquete); sin resolver, un candidato del PATH o de `install.json` se descarta y `KAIROS_MEM_BIN` da «configura KAIROS_MEM_BIN con la ruta absoluta del .mjs de kairos-mem». Prueba con `--root` que contiene `&`.
- `install.json` puede traer `node` (ruta absoluta existente); sin él, Node se resuelve sin el cwd. `KAIROS_MEM_BIN` relativo se rechaza.
- Criterios de ausencia y de `install.json` acotados al modo kairos-mem, con la retirada del camino con claves anotada hacia `memoria-proveedor` (T-38).
Suite: `skills/knowledge-services/scripts`, `agent-kits/shared/test_doctor*.py` y `test_seguridad_transversal_kairos_cliente.py` → `1318 passed, 2 skipped, 8 subtests passed`.

**Notas**: Ampliada el 2026-12-17 por el reparto de la memoria: la negociación lee `contracts` (`cli` y `memory`); sin `memory` solo se degrada la memoria de sesión. Contrato de proveedor de memoria v1 de `kairos-mem`: `contracts/memory/v1/README.md`. Lo específico de `kairos-mem` vive solo en `backends/kairos.py`. El doble cumple el contrato fijado por el usuario; los esquemas se vendorizarán desde `kairos-mem/contracts/cli/v1/` y se validarán contra v1.0.0 publicado (T-33).

---


RED: `skills/knowledge-services/scripts/test_kairos_mem_deteccion.py` falló con 12 failed: AttributeError, el adaptador no tiene localizar_kairos_mem ni negociar_kairos_mem · 2026-12-17.


RED: `skills/knowledge-services/scripts/test_kairos_mem_deteccion.py` falló con fix1 de la Fase 6: 4 failed (error de arranque sin kairos-mem, fila con versiones, contrato incompatible y plazo con shim cmd y nieto colgado); la prueba del node.bat plantado pasa en este Python y queda como guarda · 2026-12-17.


RED: `skills/knowledge-services/scripts/test_kairos_mem_deteccion.py` falló con fix2 de la Fase 6: 11 failed (negociacion sin plazo total, cliente con plazo vencido, taskkill por ruta absoluta, shim cmd/bat nunca se lanza, KAIROS_MEM_BIN absoluto, install.json con node, y el node.bat plantado con NoDefaultCurrentDirectoryInExePath sin definir) · 2026-12-17.

## Fase 7 — Llamadas y errores tipados vía `kairos-mem` (C-06, F4)

**Estado**: en-revision · **Estimado**: 7,8h IA · **Real**: — · **Coste est.**: 44 € · **Tokens est.**: 5,59M · **Lentes**: A + B + **C** (obligatoria: tokens y credenciales)

> El adaptador `kairos` llama solo con `kairos-mem call` y traduce sus errores tipados. La retirada de lo duplicado (T-38) y la captura de sesiones (T-37) pasan a `memoria-proveedor` (reparto de la memoria, 2026-12-17); `mcp-client.py` se queda porque lo usan otros backends.

### T-22 — Módulo OAuth: descubrimiento RFC 9728/8414 y `resource` validado (RFC 8707)

- **Descripción**: Módulo nuevo `oauth-client.py` (solo stdlib) con descubrimiento del recurso protegido (RFC 9728) y del servidor de autorización (RFC 8414), y validación de que el `resource` coincide con el host configurado. Servidor de autorización falso para tests basado solo en lo que piden los RFC. Los hooks no lo importan.
- **Changelog**: El cliente descubre el servidor de autorización de Kairos y comprueba que el recurso es el host configurado.
- **Estado**: cancelado
- **Tiempo humano**: est. 0h · real —
- **Tiempo IA (ejec.)**: est. 0h · real —
- **Supervisión**: est. 0h (≈25 % IA) · real —
- **Previsión IA**: 0k in / 0k out tok · 0 €
- **Dependencias**: T-04
- **Tipo**: seguridad
- **Archivos**: `agent-kits/shared/oauth-client.py`, `skills/knowledge-services/scripts/fixtures/oauth_fake_server.py`, `agent-kits/shared/test_oauth_descubrimiento.py`
- **Cubre (tests)**: `agent-kits/shared/test_oauth_descubrimiento.py`
- **Verificación**:
  - `python -m pytest -q agent-kits/shared/test_oauth_descubrimiento.py` → todos en verde, incl. `resource` que no coincide → rechazo
  - `python -m pytest -q agent-kits/shared/test_seguridad_transversal_kairos_cliente.py` → en verde: hooks sin red ni import del módulo

**Criterios de aceptación**
- [ ] [GWT] CA-17 — Dado un servidor falso con metadatos RFC 9728 y RFC 8414, Cuando `/setup` descubre el servidor de autorización, Entonces obtiene los endpoints y valida que el `resource` coincide con el host configurado.
- [ ] El módulo no sigue redirecciones y el nombre del backend no aparece en el núcleo.

**Subtareas**
- [ ] RED: descubrimiento correcto y `resource` distinto
- [ ] Descubrimiento y validación
- [ ] Servidor falso base (metadatos)

**Notas**: Cancelada: trasladado a kairos-mem por decisión del usuario del 2026-12-16. Estimación anterior: 3,5 h IA base de C-06. Lente C obligatoria en toda la fase. Los endpoints exactos de K4 son incógnita: se prueba contra los RFC y se revalida en T-33.

### T-23 — PKCE con redirección a loopback (`S256`, `state`, puerto efímero)

- **Descripción**: Flujo de autorización con PKCE `S256`, `state` verificado, puerto local efímero en `127.0.0.1`, canje del código y guardado del token `mpo_` en el fichero privado. Ni el `code_verifier` ni el código ni el token aparecen en logs o errores; el listener solo acepta una petición y se cierra.
- **Changelog**: `/setup` puede obtener un token de Kairos desde el navegador sin copiar claves a mano.
- **Estado**: cancelado
- **Tiempo humano**: est. 0h · real —
- **Tiempo IA (ejec.)**: est. 0h · real —
- **Supervisión**: est. 0h (≈25 % IA) · real —
- **Previsión IA**: 0k in / 0k out tok · 0 €
- **Dependencias**: T-22
- **Tipo**: seguridad
- **Archivos**: `agent-kits/shared/oauth-client.py`, `skills/knowledge-services/scripts/fixtures/oauth_fake_server.py`, `agent-kits/shared/test_oauth_pkce_loopback.py`
- **Cubre (tests)**: `agent-kits/shared/test_oauth_pkce_loopback.py`
- **Verificación**:
  - `python -m pytest -q agent-kits/shared/test_oauth_pkce_loopback.py` → todos en verde, incl. `state` incorrecto → rechazo y listener que se cierra
  - `python -m pytest -q agent-kits/shared/test_seguridad_transversal_kairos_cliente.py` → en verde: el canario no aparece

**Criterios de aceptación**
- [ ] [GWT] CA-18 — Dado un servidor falso, Cuando `/setup` ejecuta PKCE con redirección a loopback, Entonces usa `S256`, `state` verificado y puerto local efímero, canjea el código y guarda el token `mpo_` en el fichero privado.
- [ ] Ningún secreto (`code_verifier`, código, token) se escribe en repo, journal, logs ni errores.

**Subtareas**
- [ ] RED: flujo completo contra el servidor falso
- [ ] PKCE, `state` y listener efímero
- [ ] Guardado con la validación de permisos actual (POSIX y ACL de Windows)
- [ ] Mensaje claro si el cortafuegos de Windows impide el loopback

**Notas**: Cancelada: trasladado a kairos-mem por decisión del usuario del 2026-12-16. Estimación anterior: 4,0 h IA base de C-06. Riesgos: secuestro del puerto de loopback y cortafuegos de Windows.

### T-24 — Flujo de dispositivo (RFC 8628) con `interval` y `slow_down`

- **Descripción**: Flujo de dispositivo para SSH, devcontainers y WSL: muestra URL y código de usuario, sondea respetando `interval` y `slow_down`, y termina con token, denegación o expiración, sin bucle infinito. El `device_code` nunca se imprime ni se registra.
- **Changelog**: Sin navegador, `/setup` puede obtener un token mostrando una URL y un código.
- **Estado**: cancelado
- **Tiempo humano**: est. 0h · real —
- **Tiempo IA (ejec.)**: est. 0h · real —
- **Supervisión**: est. 0h (≈25 % IA) · real —
- **Previsión IA**: 0k in / 0k out tok · 0 €
- **Dependencias**: T-22
- **Tipo**: seguridad
- **Archivos**: `agent-kits/shared/oauth-client.py`, `skills/knowledge-services/scripts/fixtures/oauth_fake_server.py`, `agent-kits/shared/test_oauth_dispositivo.py`
- **Cubre (tests)**: `agent-kits/shared/test_oauth_dispositivo.py`
- **Verificación**:
  - `python -m pytest -q agent-kits/shared/test_oauth_dispositivo.py` → todos en verde: token, `authorization_pending`, `slow_down`, denegación y expiración

**Criterios de aceptación**
- [ ] [GWT] CA-19 — Dado un entorno sin navegador, Cuando `/setup` usa el flujo de dispositivo (RFC 8628), Entonces muestra URL y código, respeta `interval`/`slow_down`, y termina con token, denegación o expiración.
- [ ] El `device_code` no aparece en ninguna salida.

**Subtareas**
- [ ] RED: guion del servidor falso con pending, slow_down, denegado y expirado
- [ ] Bucle de sondeo acotado
- [ ] Reloj inyectable para tests rápidos

**Notas**: Cancelada: trasladado a kairos-mem por decisión del usuario del 2026-12-16. Estimación anterior: 3,5 h IA base de C-06. Reloj y espera inyectables: los tests no duermen de verdad.

### T-25 — Token guardado como la clave, convivencia `mp_`/`mpo_` y tipo de credencial en `/doctor`

- **Descripción**: El token `mpo_` se guarda en el mismo fichero privado que la clave, fuera del repo y con la misma validación de permisos (rechazo con remedio si está abierto o dentro del repo). `knowledge-sync` y `episodic-sync` funcionan igual con `mp_` o `mpo_`; `/doctor` indica el tipo de credencial por su prefijo sin mostrarla.
- **Changelog**: Una clave `mp_` y un token `mpo_` funcionan igual en la sincronización, y `/doctor` indica cuál se usa sin mostrarla.
- **Estado**: cancelado
- **Tiempo humano**: est. 0h · real —
- **Tiempo IA (ejec.)**: est. 0h · real —
- **Supervisión**: est. 0h (≈25 % IA) · real —
- **Previsión IA**: 0k in / 0k out tok · 0 €
- **Dependencias**: T-23
- **Tipo**: seguridad
- **Archivos**: `agent-kits/shared/oauth-client.py`, `agent-kits/shared/mcp-client.py`, `skills/knowledge-services/backends/kairos.py`, `agent-kits/shared/doctor.py`, `agent-kits/shared/test_oauth_convivencia_credenciales.py`
- **Cubre (tests)**: `agent-kits/shared/test_oauth_convivencia_credenciales.py`
- **Verificación**:
  - `python -m pytest -q agent-kits/shared/test_oauth_convivencia_credenciales.py` → todos en verde, incl. fichero con permisos abiertos → rechazo
  - `python -m pytest -q skills/knowledge-services/scripts/test_knowledge_sync.py skills/knowledge-services/scripts/test_episodic_sync.py` → sin regresiones

**Criterios de aceptación**
- [ ] [GWT] CA-21 — Dado que coexisten una clave `mp_` y un token `mpo_`, Cuando se ejecutan `knowledge-sync` y `episodic-sync`, Entonces ambos funcionan igual y `/doctor` indica el tipo de credencial sin mostrarla.
- [ ] El fichero de token se crea con permisos privados y fuera del repo; con permisos abiertos o dentro del repo se rechaza con el remedio.

**Subtareas**
- [ ] RED: ambas credenciales contra el servidor falso
- [ ] Reutilizar la validación de permisos actual
- [ ] Fila de `/doctor` con el tipo

**Notas**: Cancelada: trasladado a kairos-mem por decisión del usuario del 2026-12-16. Estimación anterior: 3,0 h IA base de C-06.

### T-26 — Aviso de caducidad a 14 días con el `expires_at` de `kairos-mem status`

- **Descripción**: `/doctor` avisa ⚠ a 14 días o menos de la caducidad y, al caducar, la sesión sale degradada (⚠, con `kairos-mem login`; nunca como error, para que un backend externo no haga salir `/doctor` con exit 1; texto corregido en el fix1 de la Fase 7), con el `expires_at` de `kairos-mem status --json --root <dir>` (`{logged_in, resource, project_id, scopes, expires_at, capture}`). No usa `token`: el token nunca entra en el plugin. Sin `expires_at` no avisa; con `logged_in: false` o exit 2/3 el remedio es `kairos-mem login`.
- **Changelog**: `/doctor` avisa 14 días antes de que caduque la credencial de Kairos y dice cómo reconectar.
- **Estado**: completado
- **Cerrada**: 2026-12-17
- **Tiempo humano**: est. 2,4h · real —
- **Tiempo IA (ejec.)**: est. 1,2h · real —
- **Supervisión**: est. 0,3h (≈25 % IA) · real —
- **Previsión IA**: 792k in / 69k out tok · 6,8 €
- **Dependencias**: T-36
- **Tipo**: seguridad
- **Archivos**: `agent-kits/shared/doctor.py`, `agent-kits/shared/capabilities.py`, `skills/knowledge-services/backends/kairos.py`, `skills/knowledge-services/scripts/test_caducidad_credencial_aviso.py`, `skills/knowledge-services/references/kairos.md`
- **Cubre (tests)**: `skills/knowledge-services/scripts/test_caducidad_credencial_aviso.py`
- **Revisión**: Lente C (seguridad) obligatoria
- **Verificación**:
  - `python -m pytest -q skills/knowledge-services/scripts/test_caducidad_credencial_aviso.py` → todos en verde, incl. `expired`, `logged_in: false` y `expires_at` ausente → sin aviso de caducidad

**Criterios de aceptación**
- [x] [GWT] CA-20 — Dado un `expires_at` a 14 días o menos devuelto por `kairos-mem status`, Cuando corre `/doctor`, Entonces avisa de la caducidad y el remedio es `kairos-mem login`.
- [x] Un `status` sin `expires_at` no es un error ni genera aviso, y el adaptador nunca llama a `kairos-mem token`.

**Subtareas**
- [x] RED: expires_at a 14 días, ya caducado, no logueado y ausente (doble del contrato v1)
- [x] Aviso y estado en `/doctor`
- [x] Remedio con `kairos-mem login`

**Evidencia (2026-12-17)** — RED `51efe9d`, GREEN `a171e8e`:
- `kairos.py` lee el `expires_at` de `kairos-mem status --json --root` en `health()`: fila `credencial` en aviso con 14 días o menos (con los días y el remedio `kairos-mem login`), en `error` si ya caducó, y nada si falta o es ilegible; con `logged_in: false` o exit 2/3 el remedio es `kairos-mem login` y no hay aviso de caducidad. Solo se usa `status`, nunca `token`.
- `agent-kits/shared/doctor.py`: el estado `error` de una fila de capacidad se pinta ❌ (antes salía ⚠️).
- `python -m pytest -q skills/knowledge-services/scripts/test_caducidad_credencial_aviso.py` → `8 passed`; con `test_kairos_doctor.py`, `test_check_no_aplica.py` y `test_kairos_mem_delegacion.py`: `51 passed`; `agent-kits/shared/test_doctor*.py` → `287 passed, 1 skipped`.

**Evidencia fix1 de la Fase 7 (2026-12-17)** — RED `66a8808`, GREEN `710ca0f`:
- Según el contrato, una sesión caducada llega como `logged_in: false` y `expires_at: null`: fila `sesión` degradada con `kairos-mem login`. Un `expires_at` vencido con sesión activa sale degradado (⚠️), nunca como error; se revierte el cambio de `doctor.py` (`error` vuelve a pintarse ⚠️) para que un backend externo no haga salir `/doctor` con exit 1.
Suite: `skills/knowledge-services/scripts`, `agent-kits/shared/test_doctor*.py` y `test_seguridad_transversal_kairos_cliente.py` → `1318 passed, 2 skipped, 8 subtests passed`.

**Notas**: Revisada el 2026-12-17: depende solo de `status` (no de la captura ni del journal). Estimación anterior: 1,5 h IA base (con la vía `/v1/auth/me` de las claves `mp_`, retirada).


RED: `skills/knowledge-services/scripts/test_caducidad_credencial_aviso.py` falló con 8 failed: AttributeError, el adaptador no tiene _ahora ni fila credencial y doctor pinta el estado error como aviso · 2026-12-17.


RED: `skills/knowledge-services/scripts/test_caducidad_credencial_aviso.py` falló con fix1 de la Fase 7: 1 failed (un expires_at vencido sale como error y no como aviso degradado) · 2026-12-17.

### T-27 — Diagnóstico del 401 con `WWW-Authenticate` distinto del 401 de clave

- **Descripción**: Un 401 con `WWW-Authenticate` se diagnostica como «este endpoint usa OAuth; para procesos sin cabeza usa `/setup` o una clave», distinto del 401 de clave rechazada.
- **Changelog**: `/doctor` distingue un endpoint que exige OAuth de una clave rechazada.
- **Estado**: cancelado
- **Tiempo humano**: est. 0h · real —
- **Tiempo IA (ejec.)**: est. 0h · real —
- **Supervisión**: est. 0h (≈25 % IA) · real —
- **Previsión IA**: 0k in / 0k out tok · 0 €
- **Dependencias**: T-04
- **Tipo**: seguridad
- **Archivos**: `agent-kits/shared/mcp-client.py`, `agent-kits/shared/doctor.py`, `skills/knowledge-services/backends/kairos.py`, `skills/knowledge-services/references/kairos.md`, `agent-kits/shared/test_oauth_401_www_authenticate.py`
- **Cubre (tests)**: `agent-kits/shared/test_oauth_401_www_authenticate.py`
- **Verificación**:
  - `python -m pytest -q agent-kits/shared/test_oauth_401_www_authenticate.py` → todos en verde

**Criterios de aceptación**
- [ ] [GWT] CA-22 — Dado un 401 con `WWW-Authenticate`, Cuando `/doctor` lo diagnostica, Entonces dice que el endpoint usa OAuth y qué hacer, distinto del 401 de clave.

**Subtareas**
- [ ] RED: 401 con y sin `WWW-Authenticate`
- [ ] Clase y remedio
- [ ] Fila en `references/kairos.md`

**Notas**: Cancelada: trasladado a kairos-mem por decisión del usuario del 2026-12-16. Estimación anterior: 1,0 h IA base de C-06.

### T-28 — `/setup`: dos tokens por usuario, `mcp login` por cliente y token del portal para la CI

- **Descripción**: `/setup` crea un token por uso (MCP de agentes y `/setup`), pide solo lectura, o escritura solo si hay publicación o captura, indica el `mcp login` de Claude Code, Codex y OpenCode sin cabecera y documenta el token emitido desde el portal para la CI.
- **Changelog**: `/setup` guía la obtención de dos tokens de mínimo privilegio, el `mcp login` de cada cliente y el uso en CI.
- **Estado**: cancelado
- **Tiempo humano**: est. 0h · real —
- **Tiempo IA (ejec.)**: est. 0h · real —
- **Supervisión**: est. 0h (≈25 % IA) · real —
- **Previsión IA**: 0k in / 0k out tok · 0 €
- **Dependencias**: T-19, T-26
- **Tipo**: docs
- **Archivos**: `commands/setup.md`, `skills/knowledge-services/references/kairos.md`, `docs/CUSTOMIZATION.md`, `docs/en/INSTALL.md`, `interop/**` (regenerado: `commands/` o `hooks/` tocados)
- **Cubre (tests)**: —
- **Verificación**:
  - `grep -n "mcp login" commands/setup.md` → aparece para los tres clientes
  - `python scripts/export-interop.py --check` → exit 0

**Criterios de aceptación**
- [ ] `/setup` crea dos tokens por usuario (MCP de agentes y `/setup`) y pide solo lectura, o escritura solo si hay publicación o captura.
- [ ] `/setup` indica el `mcp login` de Claude Code, Codex y OpenCode sin cabecera; documenta el token del portal para la CI.

**Subtareas**
- [ ] Texto de consentimiento mínimo
- [ ] `mcp login` por cliente (según T-18)
- [ ] CI con token del portal

**Notas**: Cancelada: trasladado a kairos-mem por decisión del usuario del 2026-12-16. Estimación anterior: 1,5 h IA base de C-06.

### T-29 — Lente C final de la delegación en `kairos-mem` y prueba de no-fuga

- **Descripción**: Ronda final de revisión de seguridad (Lente C, contexto fresco) de la detección, la negociación, `status` y la llamada delegada (`call`); no cubre la captura de sesiones, que ya no es de este adaptador, y enganche de esos flujos al test canario de T-02 (el doble de la CLI emite un secreto canario en sus errores y en `status`). Cierra con 0 Critical/Important; el Minor va a deuda.
- **Changelog**: La delegación en `kairos-mem` queda revisada por seguridad y cubierta por la prueba de que ningún secreto se filtra.
- **Estado**: en-revision
- **Tiempo humano**: est. 3,6h · real —
- **Tiempo IA (ejec.)**: est. 1,8h · real —
- **Supervisión**: est. 0,45h (≈25 % IA) · real —
- **Previsión IA**: 1,19M in / 103k out tok · 10,2 €
- **Dependencias**: T-26, T-35, T-36
- **Tipo**: seguridad
- **Archivos**: `agent-kits/shared/test_seguridad_transversal_kairos_cliente.py`, `skills/knowledge-services/backends/kairos.py`, `skills/knowledge-services/scripts/fixtures/kairos_mem_doble.py`
- **Cubre (tests)**: `agent-kits/shared/test_seguridad_transversal_kairos_cliente.py`
- **Revisión**: Lente C (seguridad) obligatoria
- **Verificación**:
  - `python -m pytest -q agent-kits/shared/test_seguridad_transversal_kairos_cliente.py` → todos en verde con los flujos de `kairos-mem` incluidos
  - `python skills/adversarial-review/scripts/review-lens-select.py --help` → exit 0; la Lente C se activa por las rutas de credenciales y tokens (selección anotada en el ledger)

**Criterios de aceptación**
- [x] Seguridad — Ningún secreto (clave, secreto canario del doble, stdin de `call`) aparece en repo, journal, logs ni errores tras detección, `status` y llamada.
- [x] El adaptador no abre ningún fichero de credenciales de `kairos-mem` (solo `~/.kairos/install.json` para localizar el binario).
- [ ] Lente C sin Critical/Important abiertos.

**Subtareas**
- [x] Enganchar los flujos de `kairos-mem` al canario
- [ ] Lente C de contexto fresco
- [ ] Corregir Critical/Important

**Evidencia (2026-12-17)** — RED `d1082dc`, GREEN `7188ddd`:
- `agent-kits/shared/test_seguridad_transversal_kairos_cliente.py` engancha los flujos de `kairos-mem` al canario, con el doble de la CLI en Node: detección y negociación, `status` y salud, `call` con cada código de salida (2, 3, 4, 5, 6, 7, 8 y 64), `/doctor`, `--check` y la captura episódica real por `episodic-sync` (rechazo 422, transitorio 429, incierto y sin sesión). El doble emite canarios en `message`, en el stderr, en `server_code`, en `status` (`token`, `access_token`, `project_id`) y en el `version`, y el hogar del usuario trae un almacén de credenciales con canarios.
- Comprueba que ningún secreto ni ruta del usuario sale por los argumentos de `kairos-mem`, el stdin de `call`, la cola, el dead-letter, los logs, la salida de `/doctor` y de `--check` ni los mensajes de error; que el adaptador solo abre el `install.json` del almacén (nunca `tokens/`), que ningún flujo usa `token`, y que ningún hook ni script que ejecutan conocen `kairos-mem`. Un caso de control demuestra que el canario detecta una fuga si el adaptador copia el `message`.
- Fallos reales que encontró y se corrigieron: `server_code` con un secreto salía en la respuesta y en la causa (ahora lista blanca `[a-z_]` y redacción); la fila de salud repetía el `project_id` de `status` (ya no lo repite); y la captura episódica en modo `kairos-mem` no estaba cableada (`plan`, `apply` y `politica_captura` pedían `write_key_file`, así que `episodic-sync` quedaba «sin clave de escritura» y la cola no recibía nada). Ahora `_puede_escribir` cubre el modo `kairos-mem`.
- Hallazgo sin corregir: con el `/doctor` por defecto la fila del backend sale «no comprobado» en esta máquina porque dos arranques de Node (`version` y `status`) no caben en el tope de 2,5 s; es del `/doctor`, no una fuga. Queda como observación para la revisión.
- Suite `skills/knowledge-services/scripts` → `1008 passed, 1 skipped`; subconjunto nuevo de seguridad → `63 passed`.
- Pendiente: la ronda de Lente C de contexto fresco y su corrección (la lanza el coordinador).

**Evidencia fix1 (2026-12-17)** — RED `a599329`, GREEN `abb660a`:
- `version` y `contracts.cli`/`contracts.memory` de `version --json` se validan con un patrón estricto (versión numérica con sufijo corto; contratos de 1 a 3 dígitos) antes de mostrarse. Si no casan: error «contrato de CLI no válido» sin repetir el valor, y la salud, `/doctor` y `--check` dicen «versión no válida». El canario va dentro de `version` y de `contracts` (flujo `mem-version-con-canario`, y en `/doctor` y `--check`).
- El canario compara contra cada elemento de `argv` y contra el stdin en crudo (`_comprobar_llamadas`), no contra `json.dumps`. Con la mutación «meter `--home str(Path.home())` en argv» y con un secreto en el stdin, la comprobación se pone en rojo (test propio).
- El espía de ficheros cubre `open`, `io.open`, `os.open` y los métodos de `Path`; con la mutación de leer `tokens/` por cada una de esas vías se pone en rojo (test parametrizado).
- Verificación corregida: `python skills/adversarial-review/scripts/review-lens-select.py --help` → exit 0; salida: `usage: review-lens-select.py [-h] [--base BASE] [--files [FILES ...]] [--json] [--root ROOT]` con `--base`, `--files`, `--json` y `--root`.
- `scope-check --base 4db7149` → exit 0 (`sin fuera de alcance`).

- Suites: Windows, `test_t32_fix*.py`, `test_deuda_t32.py`, `test_kairos_mem_*.py`, `test_caducidad_credencial_aviso.py`, `test_episodic_relaciones.py` y `test_kairos_hechos_desde_relaciones.py` → `268 passed, 4 skipped`; seguridad (canario, mutaciones, espía, flujos de `kairos-mem`) → `70 passed`. En `python:3.11-slim` (Linux) la pasada completa de `skills/knowledge-services/scripts`, curación, seguridad y `/doctor` da 65 fallos de entorno del contenedor, y el CONJUNTO de fallos es idéntico en el árbol anterior (`4db7149`) y en este: ninguno es nuevo. Curación y curador en Linux → `211 passed`.

**Notas**: Replanificada el 2026-12-17: sin dependencia de T-37 ni de T-38 (canceladas, pasan a `memoria-proveedor`). Reconvertida de «Lente C final de F4 y no-fuga de los flujos OAuth». Cierre de fase: réplica Linux y revisión antes de la Fase 8.


RED: `agent-kits/shared/test_seguridad_transversal_kairos_cliente.py` falló con 5 failed: server_code con canario en la respuesta y la causa, project_id de status con canario en la fila de salud, y la captura episodica en modo kairos-mem sin cableado (politica, plan y apply piden write_key_file), con lo que la cola no recibe nada · 2026-12-17.


RED: `agent-kits/shared/test_seguridad_transversal_kairos_cliente.py` falló con fix1: 1 failed (la version y contracts.cli con un canario dentro se repiten en la negociacion, la salud, doctor y check); el espia de ficheros y las mutaciones de argv y stdin se anaden y se verifican en rojo · 2026-12-17.

### T-36 — Llamadas con `kairos-mem call` y traducción de sus códigos de salida a la cola

- **Descripción**: El adaptador `kairos` hace todas sus llamadas con `kairos-mem call <tool> --json` con el cuerpo por stdin y con `--root`, `--project` (si no coincide, exit 4 sin enviar nada) y `--timeout-ms` (5 s en lectura, 40 s en escritura). El token nunca entra en el proceso del plugin: `kairos-mem token` es un comando avanzado que custom-agents **no usa**. No hay `mcp-client.py` propio ni lectura de ficheros de credenciales. Contrato CLI v1 de `kairos-mem` (acordado con su sesión): salidas 0 ok · 2 `not_logged_in` · 3 `expired` · 4 `resource_mismatch` · 5 transitorio (con `retry_after`) · 6 `insufficient_scope` · 7 rechazo permanente (con `server_code` y `http_status`) · 8 incierto · 64 uso; el error va como JSON por stdout. Traducción a la cola de entrega: **5** se reintenta respetando `retry_after`; **7** va a dead-letter con su motivo (`server_code`, `http_status`); **8** queda incierto y se concilia con `event_status`, sin descartarse nunca; **2**, **3** y **6** dan un error con el remedio (`kairos-mem login` o `kairos-mem login --scope write`); **4** y **64** son errores de configuración o de uso. `/doctor` los muestra (sustituye a los diagnósticos de 401, 403 y Cloudflare del adaptador, T-05).
- **Changelog**: Las llamadas a Kairos pasan solo por `kairos-mem` y cada código de salida tiene su comportamiento: reintentar, descartar con motivo, conciliar o explicar el remedio.
- **Estado**: completado
- **Cerrada**: 2026-12-17
- **Tiempo humano**: est. 9,6h · real —
- **Tiempo IA (ejec.)**: est. 4,8h · real —
- **Supervisión**: est. 1,2h (≈25 % IA) · real —
- **Previsión IA**: 3,17M in / 275k out tok · 27,2 €
- **Dependencias**: T-35, T-04
- **Tipo**: seguridad
- **Archivos**: `skills/knowledge-services/backends/kairos.py`, `skills/knowledge-services/backends/_delivery.py`, `agent-kits/shared/doctor.py`, `skills/knowledge-services/scripts/fixtures/kairos_mem_doble.py`, `skills/knowledge-services/scripts/test_kairos_mem_delegacion.py`, `skills/knowledge-services/references/kairos.md`
- **Cubre (tests)**: `skills/knowledge-services/scripts/test_kairos_mem_delegacion.py`
- **Revisión**: Lente C (seguridad) obligatoria
- **Verificación**:
  - `python -m pytest -q skills/knowledge-services/scripts/test_kairos_mem_delegacion.py` → todos en verde: un test por código de salida (0, 2, 3, 4, 5, 6, 7, 8, 64), `--root`/`--project`/`--timeout-ms` en el comando y secreto canario ausente de logs y errores
  - `python -m pytest -q skills/knowledge-services/scripts/test_delivery.py agent-kits/shared/test_seguridad_transversal_kairos_cliente.py` → sin regresiones en la cola; el canario no aparece

**Criterios de aceptación**
- [x] [GWT] Llamada — Dado el doble de `kairos-mem`, Cuando el adaptador llama a una herramienta, Entonces ejecuta `kairos-mem call <tool> --json` con el cuerpo por stdin, `--root`, `--project` y `--timeout-ms` (5 s lectura, 40 s escritura) y no recibe ni escribe ningún token.
- [x] [GWT] Cola — Dado un exit 5 con `retry_after`, 7 con `server_code` y `http_status`, u 8, Cuando el adaptador lo traduce, Entonces 5 se reintenta, 7 va a dead-letter con su motivo y 8 queda incierto y se concilia con `event_status`, sin descartarse nunca.
- [x] [GWT] Errores con remedio — Dado exit 2, 3 o 6, Cuando el adaptador lo traduce, Entonces el mensaje y `/doctor` muestran `kairos-mem login` o `kairos-mem login --scope write` y no se reintenta.
- [x] [GWT] Proyecto distinto — Dado un `--project` que no coincide, Cuando el doble responde exit 4, Entonces no se ha enviado nada y se explica el error.
- [x] [GWT] Capacidad (movido desde T-34) — Dado `kairos-mem status --json` con `features` sin `temporal_projection`, Cuando corre `/doctor`, Entonces avisa de que el proyecto no proyecta hechos; con la capacidad, o sin `features`, no avisa y no es un error (CA-71 de Kairos).
- [x] Ningún secreto se escribe en repo, journal, logs ni errores, el adaptador no abre ficheros de credenciales, no llama a `kairos-mem token` y no importa `mcp-client.py`.

**Subtareas**
- [x] RED: un test por código de salida contra el doble del contrato v1
- [x] Construcción del comando con `--root`, `--project` y `--timeout-ms`
- [x] Traducción a la cola (5 reintento, 7 dead-letter, 8 incierto y conciliación)
- [x] Remedios y fila de `/doctor` por error
- [x] Criterio de seguridad en `references/kairos.md`

**Evidencia (2026-12-17)** — RED `331f432`, GREEN `ac824dc`:
- `kairos.py`: `ClienteKairosMem.call_tool` ejecuta `kairos-mem call <tool> --json --root --project --timeout-ms` (5 s lectura, 40 s escritura) con el cuerpo por stdin y sin shell; no usa `token`, no lee credenciales y no importa `mcp-client.py` (`_recursos_mcp` ya no se usa en esa ruta: los tres límites de cuerpo son `_LIMITE_CUERPO`). Traducción: 0 → resultado (un `isError` conserva las reglas de `errores.json`); 2, 3, 6 y 4 → `configuracion` (se queda en la cola, aplazada con backoff, remedio `kairos-mem login` o `login --scope write`); 5 → `transitorio` con `retry_after`; 7 → `permanente` con `http_status` y `server_code`; 8 → `incierto`; 64 → `KairosMemError`; plazo agotado → `incierto` en escritura y `transitorio` en lectura.
- Salud desde `kairos-mem status --json --root`: permisos por capacidad, sesión con remedio de login y fila `hechos` (aviso) solo si `features` declara y no trae `temporal_projection` (criterio movido de T-34).
- **Decisión:** el modo de `kairos-mem` se elige cuando la configuración no trae `read_key_file` ni `write_key_file` (`validar_config` y `campos_config` ya no piden URL ni claves en ese caso). El camino con claves y cliente MCP sigue en el fichero porque los tests heredados lo cubren; su retirada (T-38) pasó a `memoria-proveedor`.
- `python -m pytest -q skills/knowledge-services/scripts/test_kairos_mem_delegacion.py` → `21 passed`; `test_delivery.py` y `agent-kits/shared/test_seguridad_transversal_kairos_cliente.py` en la suite completa: `1007 passed, 1 skipped`.

**Evidencia fix1 de la Fase 7 (2026-12-17)** — RED `66a8808`, GREEN `710ca0f`:
- La salud compara el `project_id` de `status` con el configurado (también `null`): fila `proyecto` degradada con `kairos-mem link <id>`, y `--check` no sale sano. (Se usa `degradado` y no `aviso` porque `aviso` no cuenta en el estado global; `doctor.py` lo pinta ⚠️.)
- Exit 7 con 409 y `server_code: conflict` devuelve `incierto` con `error_code: conflict` (la conciliación del motor, como en la vía MCP); `retry_after` de un día o más se acota a 86 400 s; `temporal_projection: null` es «no informado» y no avisa.
Suite: `skills/knowledge-services/scripts`, `agent-kits/shared/test_doctor*.py` y `test_seguridad_transversal_kairos_cliente.py` → `1318 passed, 2 skipped, 8 subtests passed`.

**Notas**: Revisada el 2026-12-17: sin dependencia de T-37 (cancelada). Lente C obligatoria. Reemplaza al cliente OAuth propio (T-22..T-25, T-27, T-28) y a los diagnósticos de red del adaptador (T-05), cancelados. Sin respaldo: la v5.0.0 elimina el modo con clave `mp_`. El doble de la CLI sigue el contrato v1 acordado con la sesión de `kairos-mem`.


RED: `skills/knowledge-services/scripts/test_kairos_mem_delegacion.py` falló con 20 failed: AttributeError, el adaptador no tiene _cliente_kairos_mem y health no usa kairos-mem status · 2026-12-17.


RED: `skills/knowledge-services/scripts/test_kairos_mem_delegacion.py` falló con fix1 de la Fase 7: 4 failed (409 conflict sin conciliacion, retry_after de un dia descartado, project_id de status sin comparar, temporal_projection null avisa) · 2026-12-17.

### T-37 — Captura de sesiones según `kairos-mem status` (`capture`) en el proyecto, y `/doctor` lo explica

- **Descripción**: Con el adaptador `kairos` activo, el envío de **sesiones** de custom-agents hacia Kairos se apaga cuando `kairos-mem status --json --root <dir>` da `capture: true` **en ese proyecto**: la captura de sesiones es solo de `kairos-mem`. Con `capture: false` **nadie** envía sesiones. En ambos casos custom-agents sigue enviando lo suyo: lo curado, los hitos y las relaciones del ledger (T-34), y el journal local sigue escribiéndose (ADR-010). `/doctor` explica los dos casos: quién captura las sesiones o que nadie las captura en ese proyecto y cómo activarlo en `kairos-mem`.
- **Changelog**: Las sesiones no se envían dos veces a Kairos: si `kairos-mem` las captura en ese proyecto, custom-agents solo envía lo curado, los hitos y las relaciones, y `/doctor` lo explica.
- **Estado**: cancelado
- **Tiempo humano**: est. 0h · real —
- **Tiempo IA (ejec.)**: est. 0h · real —
- **Supervisión**: est. 0h (≈25 % IA) · real —
- **Previsión IA**: 0k in / 0k out tok · 0 €
- **Dependencias**: T-35
- **Tipo**: backend
- **Archivos**: `skills/knowledge-services/scripts/episodic-sync.py`, `skills/knowledge-services/backends/kairos.py`, `agent-kits/shared/doctor.py`, `agent-kits/shared/capabilities.py`, `skills/knowledge-services/scripts/test_sin_captura_duplicada.py`, `skills/knowledge-services/references/kairos.md`
- **Cubre (tests)**: `skills/knowledge-services/scripts/test_sin_captura_duplicada.py`
- **Verificación**:
  - `python -m pytest -q skills/knowledge-services/scripts/test_sin_captura_duplicada.py` → todos en verde: `capture: true`, `capture: false` y `status` fallido; en todos se envían lo curado, los hitos y las relaciones y nunca las sesiones
  - `python -m pytest -q skills/knowledge-services/scripts/test_episodic_sync.py` → sin regresiones

**Criterios de aceptación**
- [ ] [GWT] Captura única — Dado `status` con `capture: true` en el proyecto, Cuando corre `episodic-sync`, Entonces no envía sesiones del journal a Kairos y sí lo curado, los hitos y las relaciones.
- [ ] [GWT] Sin captura — Dado `status` con `capture: false`, Cuando corre `episodic-sync`, Entonces nadie envía sesiones y `/doctor` lo explica con cómo activarlo en `kairos-mem`.
- [ ] `/doctor` muestra en los dos casos qué vía de sesiones hay en ese proyecto.

**Subtareas**
- [ ] RED: `capture: true`, `capture: false` y `status` fallido con el doble
- [ ] Apagado del envío de sesiones, no de hitos ni curado
- [ ] Textos de `/doctor` para los dos casos

**Notas**: Cancelada: la captura de sesiones pasa a kairos-mem por el reparto de la memoria del 2026-12-17; la cubre la iniciativa `memoria-proveedor`. Estimación anterior: 2,4 h IA con margen (13,6 €).

### T-38 — Retirada de lo que duplica a `kairos-mem` en el adaptador `kairos`

- **Descripción**: Con `kairos-mem` v1.0.0 como único camino, se retira del adaptador `kairos` lo que lo duplica: el uso del cliente MCP propio, la lectura de `read_key_file` y `write_key_file` con sus campos de configuración, validaciones y tests, y las partes de las referencias que piden claves. **`agent-kits/shared/mcp-client.py` se queda**: es genérico y lo usan otros backends (el adaptador `mcp-fixture`, `_projection.py` y sus tests). Antes de borrar cada símbolo se comprueba con grep quién lo usa, y el resultado se pega en el ledger.
- **Estado**: cancelado
- **Tiempo humano**: est. 0h · real —
- **Tiempo IA (ejec.)**: est. 0h · real —
- **Supervisión**: est. 0h (≈25 % IA) · real —
- **Previsión IA**: 0k in / 0k out tok · 0 €
- **Dependencias**: T-36, T-37
- **Tipo**: backend
- **Archivos**: `skills/knowledge-services/backends/kairos.py`, `skills/knowledge-services/references/kairos.md`, `skills/knowledge-services/scripts/test_kairos_config.py`, `skills/knowledge-services/scripts/test_kairos_documento.py`, `skills/knowledge-services/scripts/test_kairos_entrega_documental.py`, `skills/knowledge-services/scripts/test_kairos_lectura.py`, `skills/knowledge-services/scripts/test_kairos_salud.py`, `skills/knowledge-services/scripts/test_episodic_sync.py`, `evals/cases/skill-knowledge-services.json`
- **Cubre (tests)**: `skills/knowledge-services/scripts/test_kairos_config.py`, `skills/knowledge-services/scripts/test_kairos_documento.py`, `skills/knowledge-services/scripts/test_kairos_entrega_documental.py`, `skills/knowledge-services/scripts/test_kairos_lectura.py`, `skills/knowledge-services/scripts/test_kairos_salud.py`, `skills/knowledge-services/scripts/test_episodic_sync.py`
- **Verificación**:
  - `grep -rn "read_key_file\|write_key_file" skills agent-kits commands evals --include=*.py --include=*.md --include=*.json` → sin coincidencias salvo la detección de configuración antigua de T-39
  - `grep -n "mcp-client\|McpClient" skills/knowledge-services/backends/kairos.py` → sin coincidencias
  - `python -m pytest -q skills/knowledge-services/scripts agent-kits/shared/test_mcp_client.py agent-kits/shared/test_mcp_client_errores.py agent-kits/shared/test_mcp_client_http.py` → en verde: los backends genéricos y el cliente genérico siguen intactos
  - `python -m pytest -q skills/knowledge-services/scripts/test_nucleo_sin_backend_concreto.py` → en verde

**Criterios de aceptación**
- [ ] El adaptador `kairos` no usa el cliente MCP propio ni lee `read_key_file` ni `write_key_file`; sus campos de configuración, validaciones y tests asociados desaparecen.
- [ ] `mcp-client.py` y los backends que lo usan (`mcp-fixture`, `claude_mem`, `kwipu`) siguen sin cambios de comportamiento y con sus tests en verde.
- [ ] Las referencias y `/setup` (vía `backend-config.py --campos`) ya no piden claves para Kairos.
- [ ] El ledger incluye la salida del grep de usuarios de cada símbolo retirado.

**Subtareas**
- [ ] Grep de usuarios de `read_key_file`, `write_key_file` y `McpClient` y pegar la salida
- [ ] Retirar el cliente MCP propio y las claves de `kairos.py`
- [ ] Retirar los tests y campos asociados
- [ ] Ajustar `references/kairos.md` y el caso de evals
- [ ] Comprobar que los backends genéricos no cambian

**Notas**: Cancelada: se absorbe en la iniciativa `memoria-proveedor` (la retirada del transporte y la sincronía delegada); pasa por la decisión del reparto de la memoria del 2026-12-17. Estimación anterior: 3,6 h IA con margen (20,4 €).

---

## Fase 8 — Cierre transversal (C-07, parte final)

**Estado**: en-progreso · **Estimado**: 6,3h IA · **Real**: — · **Coste est.**: 36 € · **Tokens est.**: 4,52M · **Lentes**: A + B

> Documentación, CHANGELOG, interop, réplica Linux y mantenimiento del ciclo: la parte de C-07 que la evaluación reparte al cierre. La migración a la v5.0.0 y el marketplace pasan a `memoria-proveedor`.

### T-30 — Documentación, CHANGELOG EN/ES e interop de la iniciativa

- **Descripción**: Documentar lo que entrega esta iniciativa (diagnóstico del cliente MCP, filtro y depuración del journal, `recertify`, hitos con relaciones, detección y llamadas por `kairos-mem` y `--status`) con su espejo EN, entradas de `[Unreleased]`/`[Sin publicar]` desde el ledger (skill `changelog-sync`) y regenerar interop. Se mide la huella de contexto por si `/setup` creció. El CHANGELOG describe solo lo ya hecho aquí. La v5.0.0, la guía de migración y la retirada del transporte son de la iniciativa `memoria-proveedor` (absorbió T-38, T-39 y T-40); aquí solo se cita el reparto de la memoria del 2026-12-17 y la dependencia de `kairos-mem` (contrato CLI v1 y de memoria v1).
- **Changelog**: Documentación y CHANGELOG al día con el cliente Kairos, y los tres runtimes regenerados.
- **Estado**: borrador
- **Tiempo humano**: est. 3,27h · real —
- **Tiempo IA (ejec.)**: est. 2,1h · real —
- **Supervisión**: est. 0,53h (≈25 % IA) · real —
- **Previsión IA**: 1,39M in / 120k out tok · 11,9 €
- **Dependencias**: T-29
- **Tipo**: docs
- **Archivos**: `CHANGELOG.md`, `CHANGELOG.es.md`, `docs/CUSTOMIZATION.md`, `docs/FLOWS.md`, `docs/en/FLOWS.md`, `docs/TOKEN-EFFICIENCY.md`, `docs/en/TOKEN-EFFICIENCY.md`, `docs/agents/CONTRACTS.md`, `interop/**` (regenerado: `commands/` o `hooks/` tocados)
- **Cubre (tests)**: —
- **Verificación**:
  - `python scripts/export-interop.py --check` → exit 0
  - `python scripts/lint_plugin.py` → 0 errores
  - `python -m pytest -q tests/test_context_footprint.py tests/test_source_snapshot.py tests/test_skill_size.py` → en verde

**Criterios de aceptación**
- [ ] Las piezas nuevas sirven a Claude Code, Codex y OpenCode; `export-interop.py --check` en verde.
- [ ] `test_nucleo_sin_backend_concreto.py` sigue en verde: el núcleo no nombra Kairos.
- [ ] CHANGELOG EN y ES con sus entradas y la doc bilingüe actualizada.

**Subtareas**
- [ ] Docs y espejos EN
- [ ] `changelog-sync`
- [ ] Regenerar interop
- [ ] Tests de huella y tamaño

**Notas**: Replanificada el 2026-12-17: absorbe la parte de T-39 que solo concierne a `kairos-cliente` (el CHANGELOG de lo ya hecho); sin cambio de presupuesto.

### T-31 — Réplica de `ci.yml` en Linux y puerta final de suites

- **Descripción**: Replicar `ci.yml` en `python:3.11-slim` (normalizando CRLF con `git -c core.autocrlf=false archive`) y correr linter, evals y suites. Ningún rojo «de siempre» se acepta: se investiga y se arregla. El mismo método se aplica al cierre de cada fase.
- **Changelog**: La iniciativa pasa la integración continua en Linux antes de publicarse.
- **Estado**: borrador
- **Tiempo humano**: est. 1,87h · real —
- **Tiempo IA (ejec.)**: est. 1,2h · real —
- **Supervisión**: est. 0,3h (≈25 % IA) · real —
- **Previsión IA**: 792k in / 69k out tok · 6,8 €
- **Dependencias**: T-30
- **Tipo**: test
- **Archivos**: `tests/`, `evals/`, `scripts/`
- **Cubre (tests)**: —
- **Verificación**:
  - `python scripts/lint_plugin.py && python evals/check.py` → 0 errores y evals en verde
  - `python -m pytest -q tests agent-kits skills` → mismo conjunto de fallos previos de Windows o menos; cero rojos en Linux

**Criterios de aceptación**
- [ ] Réplica de `ci.yml` en Linux en verde.
- [ ] Copias `.MANUAL-COPY` al día.

**Subtareas**
- [ ] Réplica en contenedor
- [ ] Investigar cualquier rojo
- [ ] Comparar conjuntos, no cuentas, con los fallos conocidos de Windows

**Notas**: sin notas.

### T-32 — Mantenimiento del ciclo: ledger, instalador y archivo de evidencia

- **Descripción**: Vigilar el tamaño del ledger (aviso de `ledger-lint.py` cerca de 256 KiB → `ledger-archive.py --apply`), probar el instalador multi-proveedor con las piezas nuevas (junctions en Windows) y archivar la evidencia de las fases cerradas.
- **Estado**: en-progreso
- **Tiempo humano**: est. 4,67h · real —
- **Tiempo IA (ejec.)**: est. 3h · real —
- **Supervisión**: est. 0,75h (≈25 % IA) · real —
- **Previsión IA**: 1,98M in / 172k out tok · 17 €
- **Dependencias**: T-30
- **Tipo**: devops
- **Archivos**: `docs/roadmap/2026-12-16-kairos-cliente/tasks.md`, `install/`, `tests/`, `skills/knowledge-services/scripts/episodic_relations.py`, `skills/knowledge-services/backends/kairos.py`, `skills/knowledge-services/scripts/test_deuda_t32.py`, `skills/knowledge-services/scripts/test_nucleo_sin_backend_concreto.py`, `skills/knowledge-services/scripts/test_deuda_t32_recibos.py`, `agent-kits/shared/knowledge-curation.py`, `agent-kits/shared/knowledge-curation-rules.py`, `agent-kits/knowledge-curator/curator-gate.py`, `agent-kits/shared/test_knowledge_curation_recertify_t32.py`, `skills/knowledge-services/scripts/test_kairos_entrega_documental.py`, `skills/knowledge-services/scripts/test_t32_fix1.py`, `skills/knowledge-services/scripts/episodic_relations.py`, `skills/knowledge-services/scripts/test_t32_fix2.py`
- **Cubre (tests)**: —
- **Verificación**:
  - `python agent-kits/shared/ledger-lint.py docs/roadmap/2026-12-16-kairos-cliente/tasks.md` → exit 0 y sin aviso de tamaño
  - `python -m pytest -q tests -k install` → en verde

**Criterios de aceptación**
- [ ] El ledger queda por debajo del aviso de tamaño. — se cumple al archivar en el cierre de la iniciativa (paso de T-31 o del cierre).
- [x] El instalador despliega las piezas nuevas en los tres runtimes. — la iniciativa no añade piezas (solo modifica `commands/setup.md`, ya traducido); ver «Evidencia final».

**Subtareas**
- [x] `ledger-archive.py` si procede — no procede hasta cerrar la iniciativa
- [x] Prueba del instalador
- [ ] Revisión final de la iniciativa

**Deuda recibida (revisión intento 2 de la Fase 3, 2026-12-17)**: (1) un CR suelto en el cuerpo hace divergir el gate (modo texto) y `apply` (solo CRLF) en una recertificación; unificar la normalización. (2) El adaptador `kairos` solo acepta la huella normalizada y el curador también la cruda: alinear la aceptación (hoy latente). (3) El frontmatter del candidato de recertificación se compara ya parseado: rechazar claves duplicadas y comentarios, o comparar el texto canónico del frontmatter (CWE-436). Sondas en el scratchpad `kc/f3rev2/probes/`.

**Deuda recibida (revisión intento 2 de la Fase 5, 2026-12-17; 4 Minor de T-34)**: (1) **prioridad alta, regresión**: una `category` en forma de lista tumba la sincronización con TypeError y además se ignora la clave `categoria` (`episodic_relations.py:132`; `curator-gate.py:308`); (2) `_relativa` no normaliza `..` y las rutas con `$HOME` o `%USERPROFILE%` se envían tal cual (`episodic_relations.py:75-80`); (3) el filtro del adaptador comprueba el texto antes de `strip()` (`kairos.py:1659` frente a `:1668`); (4) una ruta absoluta fuera de las comillas invertidas viaja en `evidence_quote` (`episodic_relations.py:104`).

**Evidencia parcial (2026-12-17)** — RED `de75e50`, GREEN `ac9e07a`:
- Regresión de `category`: una `category` que no es texto ya no tumba la sincronización (`episodic_relations.py`) y la clave `categoria` cuenta como `category`, igual que en `curator-gate.py`.
- CWE-78 (kairos-mem): lista blanca `_clase_ejecutable` (`.mjs/.cjs/.js` → Node; `.exe` o sin extensión → directo; `.cmd/.bat` → shim; el resto, rechazado), con los espacios y puntos finales quitados antes de mirar la extensión (Windows los ignora). El `node` de `install.json` solo vale si es absoluto, existe y es un ejecutable directo.
- Otras: `retry_after` no finito (`Infinity`, `NaN`, `1e999`) se descarta sin lanzar; `toca` descarta `..` que escapan y variables de entorno (`$HOME`, `%USERPROFILE%`) y normaliza los `..` internos; una ruta absoluta fuera de las comillas ya no viaja en la `evidence_quote`; el filtro del adaptador quita BOM, marcas de dirección y controles antes de mirar si la ruta es absoluta. La Descripción de T-26 ya no dice «❌ al caducar».
- `python -m pytest -q skills/knowledge-services/scripts/test_deuda_t32.py` → `55 passed`. Suite completa (`skills/knowledge-services/scripts`, `agent-kits/shared/test_doctor*.py`, `test_seguridad_transversal_kairos_cliente.py`) → `1372 passed, 2 skipped`; una pasada dio rojo intermitente en `test_kairos_entrega_documental.py::test_sync_limita_la_espera_de_un_servidor_bloqueado` (timing bajo carga, 17 min de suite) y pasó 4 veces seguidas después, también el fichero entero (`68 passed`).
- **Pendiente en T-32** (sigue `en-progreso`): la deuda de la Fase 3 (CR suelto en el cuerpo, huella cruda del curador frente a la normalizada del adaptador, frontmatter de la recertificación comparado ya parseado), que es un cambio en `knowledge-curation.py` y su gate; la prueba del instalador; y archivar el ledger (`ledger-archive.py` dice «nada que archivar» mientras haya tareas sin cerrar, así que solo procede al cerrar la iniciativa).


**Evidencia final (2026-12-17)** — RED `9c9e63e`, GREEN `229e2be`:
- **Deuda de la Fase 3:** (1) el gate lee el candidato con los mismos bytes y la misma decodificación que `apply` (sin traducir finales de línea), así que un CR suelto da el mismo veredicto en los dos; (2) el adaptador `kairos` acepta, como el curador, el recibo con la huella normalizada o con la de los bytes exactos del aprobado (`_recibo_canonico` y la comprobación en `_recibos_documentales`): una entrada CRLF o con BOM aprobada con recibo normal ya se publica; (3) `validar_recertificacion` compara además el frontmatter como texto canónico (`frontmatter_canonico`): claves duplicadas, comentarios y comillas, que parseaban igual, se rechazan en gate y apply. `test_knowledge_curation_recertify*.py` sin tocar ni debilitar: verdes.
- **Rojo intermitente de `test_sync_limita_la_espera_de_un_servidor_bloqueado`:** la causa estaba en el test, no en producción. Estaba marcado `serie` y medía con el reloj real un plazo de 1 s: bajo carga el preludio (`capture_policy` y `document_status`) consumía el plazo y `publish_document` no llegaba a llamarse. Ahora usa el reloj inyectado (`reloj_documental`), que solo avanza cuando el servidor bloquea el envío, y conserva una cota real de 6 s (sin plazo esperaría los 8 s del servidor). 20 de 20 pasadas seguidas con otra suite en paralelo.
- **Piezas nuevas en los tres runtimes:** `git diff --name-only master...HEAD` filtrado por `agents/`, `commands/`, `skills/*/SKILL.md` y `hooks/` solo da `commands/setup.md` (modificado, no añadido: ninguna pieza nueva). Su traducción está en `interop/codex/command-skills/custom-agents-setup/` y `interop/opencode/commands/setup.md`; `python scripts/export-interop.py --check` → `86 ficheros al día`; `python -m pytest -q tests -k install` → `53 passed`.
- **Archivado del ledger:** `ledger-archive.py` dice «nada que archivar» con tareas sin cerrar; se hace al cerrar la iniciativa (paso de T-31 o del cierre), por decisión del coordinador. El criterio de tamaño queda diferido hasta entonces.
- Suites: `skills/knowledge-services/scripts` → `1008 passed, 1 skipped`; `agent-kits/shared/test_doctor*.py` y `test_seguridad_transversal_kairos_cliente.py` → `368 passed, 1 skipped`; `test_knowledge_curation*.py` y `agent-kits/knowledge-curator` → `203 passed, 2 skipped`.


**Evidencia fix1 (2026-12-17)** — RED `d6ff279`, GREEN `c8b42e7`:
- CWE-78, tercera forma: `_ejecutable_real` resuelve la ruta de forma estricta y clasifica el nombre FINAL resuelto (sin espacios ni puntos finales), y `_lanzador_kairos_mem` lanza esa ruta resuelta y no la original; así `kairos-mem.cmd\.` y sus variantes se tratan como shim. Lo mismo para `node` (`_nodo_resuelto`), y `_resolver_node` ya no acepta `node.com`. `_ejecutar` reutiliza el binario y el `node` resueltos en la negociación (`binario`) y no vuelve a localizar.
- Regresión de `recertify`: `knowledge-curation-rules.lineas_frontmatter` corta solo por `\n` y se usa en `recertify` y en la comparación canónica, así que una recertificación legítima con U+2028, U+0085, `\x0c` u otros separadores en un valor se aprueba sin alterar el valor.
- CWE-200: `toca` solo acepta, por lista blanca, rutas relativas al repo con caracteres `[A-Za-z0-9_@+.*-]` separados por `/` (las absolutas del propio repo se relativizan antes); la cita pasa por `sin_rutas`, que sustituye por `[RUTA]` cualquier ruta absoluta, UNC, URI de fichero, del home, sin unidad o con variable de entorno, y el adaptador descarta además cualquier cita con esa forma.
- Test intermitente: se mantiene el reloj inyectado, y como `@pytest.mark.serie` hace que el fixture devuelva el reloj real (sin `advance`), no se le puede devolver. La cota real era de 6 s frente a 8 s del servidor, margen escaso bajo carga: ahora el servidor bloquea 30 s y la cota es de 15 s, que discrimina un cliente sin plazo y tolera una máquina cargada.

**Evidencia fix2 (2026-12-17)** — RED `a599329`, GREEN `abb660a`:
- **Important:** `_inspeccionar` resuelve de forma estricta, clasifica el nombre FINAL resuelto y lanza la ruta ORIGINAL normalizada solo si su propio nombre, sin quitarle nada, clasifica igual y no acaba en `.`, espacio o separador. `x.cmd\.` sigue rechazado y un enlace `kairos-mem` hacia un lanzador que mira `argv[0]` (Volta, snap) funciona. Igual para `node` (`_resolver_node`, `_nodo_resuelto`). Prueba en Linux con un enlace simbólico hacia un lanzador de `sh` que falla si se le llama por su nombre real; la sonda `linux_symlink.py` en `python:3.11-slim` da `OK /opt/bin/kairos-mem 1`, y los ficheros `test_t32_fix2.py`, `test_t32_fix1.py` y `test_deuda_t32.py` dan `150 passed, 11 skipped` en ese contenedor.
- **Minor 2:** el RED del rechazo comprueba el mensaje («no se puede lanzar tal cual»), no solo que falle. **Minor 3:** las pruebas de «mata el árbol» exigen el centinela del nieto (si no arrancó, fallan) y usan plazos de 8 s para que arranque antes del corte. **Minor 4:** una ruta no resoluble da su propio mensaje («ruta no resoluble»), distinto del de shim, y un candidato del PATH o de `install.json` descartado queda en el error («se descartó …»).
- **Minor 5:** `toca` admite letras Unicode, espacios, `[]`, `()`, `$` dentro de un segmento, `+`, `,`, `@` y `-` (`app/[slug]/page.tsx`, `app/(auth)/x.tsx`, `routes/$id.tsx`, `docs/guía.md`, `mi fichero.md`) y rechaza raíz, unidad (también `C:`), `~` y `$` al inicio, `${`, `%VAR%`, `..` que escape, `:` y `\`.
- **Minor 6:** la cita es fail-closed (`evidencia_segura` en el núcleo y `_cita_segura` en el adaptador): cualquier secuencia con forma de ruta (`/`, `\`, `~x`, `X:`, `file:`, `//`) que no sea exactamente una ruta del repo admitida descarta la relación entera; se acabó la redacción a medias (`C:\Users\Juan persona\datos`). Para `toca`, si la línea citada no es segura, la evidencia se construye desde la ruta ya admitida (`- **Archivos**: `ruta``), porque la propia ruta ya pasó la lista blanca.
- Además: se quita el cierre manual de las tuberías tras matar el árbol (en Windows `close()` espera al hilo lector y podía colgarse), que apareció al hacer que las pruebas lancen de verdad al nieto.
- Pruebas y `scope-check --base 4db7149` → exit 0 (`sin fuera de alcance`).

**Notas**: 2,5 h reservadas por la evaluación (retro de kairos-memory: ledger, instalador por junctions).


RED: `skills/knowledge-services/scripts/test_deuda_t32.py` falló con 41 failed, 14 passed: category en lista, rutas con .. y variables, evidencia con ruta absoluta, strip antes del filtro, shim cmd con espacio o punto, lista blanca de extensiones, node de install.json y retry_after no finito · 2026-12-17.


RED: `agent-kits/shared/test_knowledge_curation_recertify_t32.py` falló con fase 3: 7 failed en total (CR suelto con veredicto distinto en gate y apply, frontmatter con comentario, duplicado o comillas aceptado, recibo con huella cruda de entrada CRLF o con BOM sin reconocer en el adaptador) · 2026-12-17.


RED: `skills/knowledge-services/scripts/test_t32_fix1.py` falló con fix1: 33 failed (forma normalizable cmd con barra y punto, node resuelto, binario negociado reutilizado, toca por lista blanca, cita con rutas UNC, file y sin unidad, y recertify con separadores unicode en un valor) · 2026-12-17.


RED: `skills/knowledge-services/scripts/test_t32_fix2.py` falló con fix2: 33 failed (rechazo por el nombre de la ruta original, diagnosticos de candidatos descartados, toca con letras Unicode, espacios, corchetes, parentesis y signo dolar, y cita fail-closed con rutas fuera del repo) · 2026-12-17.

### T-39 — Migración a la v5.0.0: CHANGELOG de cambios incompatibles, guía ES y EN y detección de la configuración antigua en `/doctor`

- **Descripción**: Es un cambio incompatible (custom-agents v5.0.0 con `kairos-mem` v1.0.0). Se escribe la nota en la sección de cambios incompatibles del CHANGELOG (EN y ES), una guía de migración en ES y EN (instalar `kairos-mem`, `kairos-mem login`, quitar `read_key_file` y `write_key_file`, qué pasa con las sesiones) y `/doctor` detecta una configuración antigua con `read_key_file` o `write_key_file` y dice qué hacer. El bump de versión lo hace `python3 scripts/release.py 5.0.0`, no esta tarea.
- **Changelog**: La versión 5.0.0 separa Kairos en el plugin `kairos-mem`: la guía de migración explica los pasos y `/doctor` detecta la configuración antigua.
- **Estado**: cancelado
- **Tiempo humano**: est. 0h · real —
- **Tiempo IA (ejec.)**: est. 0h · real —
- **Supervisión**: est. 0h (≈25 % IA) · real —
- **Previsión IA**: 0k in / 0k out tok · 0 €
- **Dependencias**: T-38
- **Tipo**: docs
- **Archivos**: `CHANGELOG.md`, `CHANGELOG.es.md`, `docs/MIGRATION-5.0.md`, `docs/en/MIGRATION-5.0.md`, `docs/README.md`, `docs/en/README.md`, `agent-kits/shared/doctor.py`, `skills/knowledge-services/backends/kairos.py`, `agent-kits/shared/test_doctor_config_antigua_kairos.py`
- **Cubre (tests)**: `agent-kits/shared/test_doctor_config_antigua_kairos.py`
- **Verificación**:
  - `python -m pytest -q agent-kits/shared/test_doctor_config_antigua_kairos.py` → todos en verde: configuración con `read_key_file` → aviso con el remedio; sin ella → sin aviso
  - `grep -n "5.0.0" CHANGELOG.md CHANGELOG.es.md docs/MIGRATION-5.0.md docs/en/MIGRATION-5.0.md` → aparece en los cuatro
  - `python scripts/lint_plugin.py` → 0 errores

**Criterios de aceptación**
- [ ] [GWT] Migración — Dado un `taxonomy.json` con `read_key_file` o `write_key_file` de Kairos, Cuando corre `/doctor`, Entonces avisa de que es una configuración antigua y dice que debe instalar `kairos-mem` y ejecutar `kairos-mem login`.
- [ ] La nota de cambios incompatibles figura en `CHANGELOG.md` y `CHANGELOG.es.md`.
- [ ] La guía de migración existe en ES y EN y está enlazada desde los índices de `docs/`.

**Subtareas**
- [ ] RED: `/doctor` con configuración antigua
- [ ] Detección y remedio
- [ ] CHANGELOG (cambios incompatibles) EN y ES
- [ ] Guía de migración ES y EN

**Notas**: Cancelada: la v5.0.0 saldrá con la iniciativa `memoria-proveedor`, que es donde van la guía de migración, el CHANGELOG de cambios incompatibles y la detección de configuración antigua en `/doctor`. Lo que ya hace `kairos-cliente` queda en el CHANGELOG de T-30. Estimación anterior: 3 h IA con margen (17 €).

### T-40 — `kairos-mem` en el marketplace de daycry, instalación ofrecida por `/setup` y guarda contra dependencias duras de un backend — BLOQUEADA externamente en el tag o SHA

- **Descripción**: Distribución de `kairos-mem` **sin dependencia dura**: `.claude-plugin/marketplace.json` y `.agents/plugins/marketplace.json` añaden, por comodidad, una segunda entrada `kairos-mem` con `source` de tipo github `daycry/kairos-mem` y `ref`/`sha` fijados al release v1.0.0 (`kairos-mem` tiene además su propio marketplace en su repo y funciona sin custom-agents). **`.claude-plugin/plugin.json` NO declara `dependencies` de `kairos-mem`**: obligaría a instalarlo a todos los usuarios de custom-agents aunque no usen Kairos y rompería la independencia del backend. custom-agents necesita `kairos-mem` ^1.0 solo si el proyecto activa el adaptador `kairos`: cuando falta, T-35 da un error claro con el comando de instalación, `/doctor` lo muestra y `/setup` ofrece instalarlo al activar Kairos (sin instalar nada sin aceptación). Un test impide declarar en `plugin.json` una dependencia dura de un backend. Antes de editar los marketplaces se verifica en la documentación oficial de Claude Code la sintaxis de `source` github con `ref`/`sha` y los tags `kairos-mem--v1.0.0`, y se pega la cita en la evidencia. `scripts/release.py`, `scripts/lint_plugin.py` y los tests de manifiestos suponen hoy un solo plugin: se adaptan (TDD, sin esperar al tag) para que el release de custom-agents solo cambie la versión de su propia entrada y nunca la de `kairos-mem`. La parte que fija el `ref`/`sha` queda bloqueada externamente hasta que exista el tag o el SHA de `kairos-mem` v1.0.0.
- **Changelog**: `kairos-mem` se puede instalar desde el mismo marketplace y `/setup` lo ofrece al activar Kairos, sin obligar a instalarlo a quien no use Kairos.
- **Estado**: cancelado
- **Tiempo humano**: est. 0h · real —
- **Tiempo IA (ejec.)**: est. 0h · real —
- **Supervisión**: est. 0h (≈25 % IA) · real —
- **Previsión IA**: 0k in / 0k out tok · 0 €
- **Dependencias**: T-39, T-35
- **Tipo**: devops
- **Archivos**: `.claude-plugin/marketplace.json`, `.agents/plugins/marketplace.json`, `commands/setup.md`, `scripts/release.py`, `scripts/lint_plugin.py`, `tests/test_release.py`, `tests/test_manifests.py`, `tests/test_plugin_sin_dependencias_de_backend.py`, `docs/INSTALL.md`, `docs/en/INSTALL.md`, `interop/**` (regenerado: `commands/` o `hooks/` tocados)
- **Cubre (tests)**: `tests/test_release.py`, `tests/test_manifests.py`, `tests/test_plugin_sin_dependencias_de_backend.py`
- **Verificación**:
  - lectura: la evidencia cita la documentación oficial de Claude Code sobre `source` github con `ref`/`sha` y los tags `kairos-mem--v1.0.0` → cita literal con fecha, antes de tocar los marketplaces
  - `python -m pytest -q tests/test_plugin_sin_dependencias_de_backend.py` → en verde: falla si `plugin.json` declara una dependencia dura de un backend (p. ej. `kairos-mem`)
  - `python -m pytest -q tests/test_release.py tests/test_manifests.py` → todos en verde: el release de custom-agents cambia solo la versión de su entrada y nunca la de `kairos-mem`; los dos marketplaces siguen coherentes
  - `python scripts/lint_plugin.py` → 0 errores con dos plugins en los marketplaces
  - `python scripts/export-interop.py --check` → exit 0 tras ajustar `/setup`

**Criterios de aceptación**
- [ ] [GWT] Sin dependencia dura — Dado `.claude-plugin/plugin.json`, Cuando se ejecuta el test de manifiestos, Entonces falla si declara una dependencia dura de un backend y pasa si no declara ninguna.
- [ ] Los dos marketplaces tienen la entrada `kairos-mem` con `source` github `daycry/kairos-mem` y `ref`/`sha` de v1.0.0 (parte bloqueada hasta que exista el tag o el SHA).
- [ ] `release.py` solo cambia la versión de la entrada de custom-agents; `lint_plugin.py` y los tests de manifiestos admiten varios plugins.
- [ ] [GWT] Instalación opcional — Dado un proyecto que activa el adaptador `kairos` sin `kairos-mem`, Cuando corre `/setup`, Entonces ofrece instalarlo y no instala nada sin aceptación; T-35 da el error con el comando de instalación y `/doctor` lo muestra.
- [ ] Los docs `INSTALL` ES y EN explican la instalación opcional y conjunta.

**Subtareas**
- [ ] Verificar y citar la documentación oficial de Claude Code (`source` github, `ref`/`sha`, tags)
- [ ] RED: test que impide dependencias duras de un backend y tests de `release.py` y manifiestos con dos entradas
- [ ] Adaptar `release.py`, `lint_plugin.py` y los tests
- [ ] Oferta de instalación en `/setup` y regenerar interop
- [ ] Añadir las entradas cuando exista el tag o el SHA (externo)
- [ ] Docs INSTALL ES y EN

**Notas**: Cancelada: el marketplace, la oferta de instalación en `/setup` y la guarda de dependencias duras pasan a la iniciativa `memoria-proveedor`, junto con la v5.0.0 y el tag o SHA de `kairos-mem`. El bloqueo externo del `ref`/`sha` se traslada con ella. Estimación anterior: 4,2 h IA con margen (23,8 €).

---

## Fase 9 — Validación contra `kairos-mem` v1.0.0 publicado (C-08, externa)

**Estado**: borrador · **Estimado**: 3h IA · **Real**: — · **Coste est.**: 17 € · **Tokens est.**: 2,15M · **Lentes**: A + B + **C** · **BLOQUEADA por K4 (externa)**

> Pendiente externo: bloqueada hasta que `kairos-mem` v1.0.0 esté publicado y la imagen del servidor de Kairos fijada por digest; NO bloquea el cierre de las fases 1-8.

### T-33 — Validar contra `kairos-mem` v1.0.0 publicado y la imagen del servidor fijada por digest — BLOQUEADA, pendiente externo

- **Descripción**: Cuando `kairos-mem` publique su primera versión y la imagen del servidor de Kairos esté fijada por digest, repetir contra ambos reales el contrato de delegación: `version --json`, `status`, `call`, los códigos de salida, caducidad y diagnósticos de 401/403/Cloudflare. Los contratos pasan entonces a vendorizarse desde `kairos-mem` (evolución de T-01, sin rehacerla). Pendientes externos declarados: `kairos-mem` v1.0.0 publicado, digest de la imagen del servidor, valores reales de `contract` y de `expires_at`, y fecha de publicación (la confirma la sesión de `kairos-mem`). Una desviación grande se presupuesta aparte.
- **Estado**: borrador
- **Tiempo humano**: est. 4,8h · real —
- **Tiempo IA (ejec.)**: est. 3h · real —
- **Supervisión**: est. 0,75h (≈25 % IA) · real —
- **Previsión IA**: 1,98M in / 172k out tok · 17 €
- **Dependencias**: `kairos-mem` v1.0.0 publicado e imagen del servidor de Kairos fijada por digest (externo)
- **Tipo**: validación
- **Archivos**: `tests/integration/kairos-it.py`, `skills/knowledge-services/backends/kairos.py`, `docs/roadmap/2026-12-16-kairos-cliente/testing/kairos-mem-validacion.md`
- **Cubre (tests)**: —
- **Revisión**: Lente C (seguridad) obligatoria
- **Verificación**:
  - `python tests/integration/kairos-it.py --fase delegacion` → con `kairos-mem` publicado y variables `KAIROS_IT_*`: la delegación, `status`, la caducidad y los diagnósticos pasan contra los reales

**Criterios de aceptación**
- [ ] Pendiente externo: validación contra `kairos-mem` publicado y la imagen del servidor fijada por digest (no bloquea el cierre de las demás fases).
- [ ] Los contratos se vendorizan desde `kairos-mem` con su commit de origen y las diferencias con el doble local quedan corregidas y anotadas en `testing/kairos-mem-validacion.md`.

**Subtareas**
- [ ] Esperar a la primera versión de `kairos-mem` y al digest (externo)
- [ ] Repetir el contrato de delegación contra los reales
- [ ] Vendorizar los contratos desde `kairos-mem`
- [ ] Corregir diferencias con el doble

**Notas**: Alcance tras el reparto de la memoria (2026-12-17): solo detección, `version --json` y `call`; la validación del contrato de memoria es de `memoria-proveedor`. BLOQUEADA externamente: no se implementa en este ciclo. Antes «Validación con Kairos real de F4 (K4)». `roadmap-sync.py --cerrar` exige todas las tareas cerradas, así que al cerrar F1-F8 el orquestador la traslada a una iniciativa propia con una cancelación autorizada y motivo explícito (decisión del usuario). Lente C obligatoria al corregir la delegación.

## Revisión de dos lentes — intento 1: Fase 1 (T-01, T-02) - 1 Important del canario de T-02 y 6 Minor al fix1; Lente C sin hallazgos (T-01, T-02)

**Veredicto del plugin**: gaps (T-02)

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-01","T-02"],"hallazgos":[{"correccion":"fix1","estado":"pendiente","evidencia":"test_seguridad_transversal_kairos_cliente.py:178-184,216-229 (sondas scratchpad kc/rev1)","gap":"el canario solo prueba el primer fallo: el servidor falso hace fallar todas las herramientas y los flujos cortan en capture_policy, asi que publish_document y remember nunca se llaman ni se escribe journal","grado":"Important","id":"H1","origen":["B"],"reclasificado_desde":null,"tareas":["T-02"]},{"correccion":"fix1","estado":"pendiente","evidencia":"contrato.py:50-58","gap":"el validador rechaza null en los opcionales expires_at, key, capabilities y features","grado":"Minor","id":"H2","origen":["B"],"reclasificado_desde":null,"tareas":["T-01"]},{"correccion":"fix1","estado":"pendiente","evidencia":"contrato.py:16,48,95-96","gap":"project_ids y scopes sin comprobacion de tipo; actor falso o lista pasa; un 429 sin cabecera Retry-After pasa","grado":"Minor","id":"H3","origen":["B"],"reclasificado_desde":null,"tareas":["T-01"]},{"correccion":"fix1","estado":"pendiente","evidencia":"test_kairos_contrato_fixtures.py:116-120","gap":"el test de codigos no compara codigos_error ni campos_opcionales_aditivos del JSON congelado con las constantes del validador","grado":"Minor","id":"H4","origen":["B"],"reclasificado_desde":null,"tareas":["T-01"]},{"correccion":"fix1","estado":"pendiente","evidencia":"test_seguridad_transversal_kairos_cliente.py:254","gap":"el flujo doctor esta exento de comprobar que usa la credencial","grado":"Minor","id":"H5","origen":["B"],"reclasificado_desde":null,"tareas":["T-02"]},{"correccion":"fix1","estado":"pendiente","evidencia":"test_seguridad_transversal_kairos_cliente.py:75-92","gap":"el analisis de hooks no sigue los scripts que ejecutan (journal, knowledge-find, progress-report)","grado":"Minor","id":"H6","origen":["B"],"reclasificado_desde":null,"tareas":["T-02"]},{"correccion":"fix1","estado":"pendiente","evidencia":"error_500_interno.json:18; error_403_cloudflare_1010_json.json:21","gap":"internal_error y los cuerpos del 403 de Cloudflare no estan marcados como ilustrativos en las fixtures","grado":"Minor","id":"H7","origen":["A"],"reclasificado_desde":null,"tareas":["T-01"]},{"correccion":"la base correcta de la puerta es 84ad167, tras los commits de PM; con ella sale 0","estado":"rebatido","evidencia":"scope-check --base 84ad167 exit 0","gap":"scope-check con base af5bfb6 sale 1 por los artefactos de PM de la propia iniciativa","grado":"Minor","id":"H8","origen":["A"],"reclasificado_desde":null,"tareas":["T-01"]}],"id":"R1:T-01,T-02","intento":1,"lentes":{"A":"hallazgos","B":"hallazgos","C":"sin-hallazgos","D":"no-aplica"},"registro":"revision","resultado":{"T-01":"limpia","T-02":"con-hallazgos"},"seleccion":{"C":{"marcada":true,"motivo":"canario de secretos y fixtures de contrato con forma de credencial"},"D":{"marcada":false,"motivo":"sin motivos de rendimiento"},"rango":"af5bfb6..3a3622b"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Important | el canario solo prueba el primer fallo: el servidor falso hace fallar todas las herramientas y los flujos cortan en capture_policy, asi que publish_document y remember nunca se llaman ni se escribe journal (B) | T-02 | pendiente: fix1 | test_seguridad_transversal_kairos_cliente.py:178-184,216-229 (sondas scratchpad kc/rev1) |
| 2 | Minor | el validador rechaza null en los opcionales expires_at, key, capabilities y features (B) | T-01 | pendiente: fix1 | contrato.py:50-58 |
| 3 | Minor | project_ids y scopes sin comprobacion de tipo; actor falso o lista pasa; un 429 sin cabecera Retry-After pasa (B) | T-01 | pendiente: fix1 | contrato.py:16,48,95-96 |
| 4 | Minor | el test de codigos no compara codigos_error ni campos_opcionales_aditivos del JSON congelado con las constantes del validador (B) | T-01 | pendiente: fix1 | test_kairos_contrato_fixtures.py:116-120 |
| 5 | Minor | el flujo doctor esta exento de comprobar que usa la credencial (B) | T-02 | pendiente: fix1 | test_seguridad_transversal_kairos_cliente.py:254 |
| 6 | Minor | el analisis de hooks no sigue los scripts que ejecutan (journal, knowledge-find, progress-report) (B) | T-02 | pendiente: fix1 | test_seguridad_transversal_kairos_cliente.py:75-92 |
| 7 | Minor | internal_error y los cuerpos del 403 de Cloudflare no estan marcados como ilustrativos en las fixtures (A) | T-01 | pendiente: fix1 | error_500_interno.json:18; error_403_cloudflare_1010_json.json:21 |
| 8 | Minor | scope-check con base af5bfb6 sale 1 por los artefactos de PM de la propia iniciativa (A) | T-01 | descartado (rebatido): la base correcta de la puerta es 84ad167, tras los commits de PM; con ella sale 0 | scope-check --base 84ad167 exit 0 |

Selección (`review-lens-select`, `af5bfb6..3a3622b`): C marcada · D no marcada.
Lentes: A con hallazgos · B con hallazgos · C sin hallazgos · D no aplica. Resultado: 0 Critical, 1 Important, 7 Minor. Por tarea: T-01 limpia, T-02 con hallazgos.
<!-- fin del registro de revisión -->

## Revisión de dos lentes — intento 2: Fase 1 (T-01, T-02) - Minor de T-01 corregidos; 1 Important del canario del cliente MCP en T-02 y 1 Minor al fix2 (T-01, T-02)

**Veredicto del plugin**: gaps (T-02)

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-01","T-02"],"hallazgos":[{"correccion":"fix2","estado":"pendiente","evidencia":"test_seguridad_transversal_kairos_cliente.py:243; servidor_kairos_cooperante.py:45-54 (sondas scratchpad kc/rev2/sondas)","gap":"los dos casos cliente-mcp no ejercitan ninguna herramienta: McpClient anade otro /mcp/ y pide /mcp/mcp/, el servidor responde 404 y herramientas_llamadas cuenta cualquier cuerpo sin mirar ruta ni estado; una fuga solo en lecturas no la detectaria ningun caso","grado":"Important","id":"H1","origen":["A"],"reclasificado_desde":null,"tareas":["T-02"]},{"correccion":"fix2","estado":"pendiente","evidencia":"test_seguridad_transversal_kairos_cliente.py:230","gap":"doctor-falla-la-politica fallo 1 de 7 con la maquina cargada: la prueba tarda entre 8 y 75 s frente a un timeout de 60","grado":"Minor","id":"H2","origen":["B"],"reclasificado_desde":null,"tareas":["T-02"]}],"id":"R2:T-01,T-02","intento":2,"lentes":{"A":"hallazgos","B":"hallazgos","C":"sin-hallazgos","D":"no-aplica"},"registro":"revision","resultado":{"T-01":"limpia","T-02":"con-hallazgos"},"seleccion":{"C":{"marcada":true,"motivo":"canario de secretos y servidor cooperante"},"D":{"marcada":false,"motivo":"sin motivos de rendimiento"},"rango":"b44adf9~1..c31b33c"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Important | los dos casos cliente-mcp no ejercitan ninguna herramienta: McpClient anade otro /mcp/ y pide /mcp/mcp/, el servidor responde 404 y herramientas_llamadas cuenta cualquier cuerpo sin mirar ruta ni estado; una fuga solo en lecturas no la detectaria ningun caso (A) | T-02 | pendiente: fix2 | test_seguridad_transversal_kairos_cliente.py:243; servidor_kairos_cooperante.py:45-54 (sondas scratchpad kc/rev2/sondas) |
| 2 | Minor | doctor-falla-la-politica fallo 1 de 7 con la maquina cargada: la prueba tarda entre 8 y 75 s frente a un timeout de 60 (B) | T-02 | pendiente: fix2 | test_seguridad_transversal_kairos_cliente.py:230 |

Selección (`review-lens-select`, `b44adf9~1..c31b33c`): C marcada · D no marcada.
Lentes: A con hallazgos · B con hallazgos · C sin hallazgos · D no aplica. Resultado: 0 Critical, 1 Important, 1 Minor. Por tarea: T-01 limpia, T-02 con hallazgos.
<!-- fin del registro de revisión -->

## Revisión de dos lentes — intento 1: Fase 2 (T-03, T-04) - 1 Important de T-04 y 4 Minor al fix1 (T-03, T-04)

**Veredicto del plugin**: gaps (T-04)

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-03","T-04"],"hallazgos":[{"correccion":"fix1","estado":"pendiente","evidencia":"agent-kits/shared/mcp-client.py:437-446 (sonda scratchpad kc/f2rev1/probe.py)","gap":"un 403 forbidden del propio servidor detras de Cloudflare se clasifica como bloqueo del proxy: Server cloudflare va en todas las respuestas y behind_proxy se mira antes que code forbidden","grado":"Important","id":"H1","origen":["B"],"reclasificado_desde":null,"tareas":["T-04"]},{"correccion":"fix1","estado":"pendiente","evidencia":"mcp-client.py:424-425; kairos.py:1986; _delivery.py:620-623","gap":"un 422 en una lectura de conciliacion pasa ahora a permanente y manda el item a dead-letter; CA-04 solo lo pide al enviar un evento","grado":"Minor","id":"H2","origen":["B"],"reclasificado_desde":null,"tareas":["T-04"]},{"correccion":"fix1","estado":"pendiente","evidencia":"mcp-client.py:64; install/providers.mjs:386-387","gap":"en la instalacion npx para Codex el User-Agent sale desconocida porque no se busca .codex-plugin/plugin.json","grado":"Minor","id":"H3","origen":["B"],"reclasificado_desde":null,"tareas":["T-03"]},{"correccion":"fix1","estado":"pendiente","evidencia":"mcp-client.py:64","gap":"el User-Agent puede llevar la version del package.json del proyecto del usuario en OpenCode con alcance de proyecto (CWE-200)","grado":"Minor","id":"H4","origen":["C"],"reclasificado_desde":null,"tareas":["T-03"]},{"correccion":"fix1","estado":"pendiente","evidencia":"mcp-client.py:83,413","gap":"el filtro de error_code admite 64 caracteres y solo excluye la credencial completa: pasan un hex de 64 o un fragmento de la credencial; hoy no se guarda en ningun sitio (CWE-532)","grado":"Minor","id":"H5","origen":["C"],"reclasificado_desde":null,"tareas":["T-04"]}],"id":"R1:T-03,T-04","intento":1,"lentes":{"A":"sin-hallazgos","B":"hallazgos","C":"hallazgos","D":"no-aplica"},"registro":"revision","resultado":{"T-03":"limpia","T-04":"con-hallazgos"},"seleccion":{"C":{"marcada":true,"motivo":"clasificacion de errores que copia codigos del servidor y User-Agent"},"D":{"marcada":false,"motivo":"sin motivos de rendimiento"},"rango":"c31b33c..43eea2b"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Important | un 403 forbidden del propio servidor detras de Cloudflare se clasifica como bloqueo del proxy: Server cloudflare va en todas las respuestas y behind_proxy se mira antes que code forbidden (B) | T-04 | pendiente: fix1 | agent-kits/shared/mcp-client.py:437-446 (sonda scratchpad kc/f2rev1/probe.py) |
| 2 | Minor | un 422 en una lectura de conciliacion pasa ahora a permanente y manda el item a dead-letter; CA-04 solo lo pide al enviar un evento (B) | T-04 | pendiente: fix1 | mcp-client.py:424-425; kairos.py:1986; _delivery.py:620-623 |
| 3 | Minor | en la instalacion npx para Codex el User-Agent sale desconocida porque no se busca .codex-plugin/plugin.json (B) | T-03 | pendiente: fix1 | mcp-client.py:64; install/providers.mjs:386-387 |
| 4 | Minor | el User-Agent puede llevar la version del package.json del proyecto del usuario en OpenCode con alcance de proyecto (CWE-200) (C) | T-03 | pendiente: fix1 | mcp-client.py:64 |
| 5 | Minor | el filtro de error_code admite 64 caracteres y solo excluye la credencial completa: pasan un hex de 64 o un fragmento de la credencial; hoy no se guarda en ningun sitio (CWE-532) (C) | T-04 | pendiente: fix1 | mcp-client.py:83,413 |

Selección (`review-lens-select`, `c31b33c..43eea2b`): C marcada · D no marcada.
Lentes: A sin hallazgos · B con hallazgos · C con hallazgos · D no aplica. Resultado: 0 Critical, 1 Important, 4 Minor. Por tarea: T-03 limpia, T-04 con hallazgos.
<!-- fin del registro de revisión -->

## Revisión de dos lentes — intento 3: Fase 1 (T-01, T-02) - fix2 verificado; 0 Critical ni Important; 1 Minor de estabilidad del arnes a deuda (T-01, T-02)

**Veredicto del plugin**: limpio

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-01","T-02"],"hallazgos":[{"correccion":"deuda con destino el fix1 de la Fase 2 (T-04)","estado":"deuda","evidencia":"tests/integration/kairos-it.py:52 (instantaneas scratchpad kc/rev3, run3 y run4)","gap":"con la maquina cargada, el arnes que prepara el directorio de claves agota el timeout de 10 s de PowerShell para la ACL y el caso del canario falla en preparacion","grado":"Minor","id":"H1","origen":["B"],"reclasificado_desde":null,"tareas":["T-02"]}],"id":"R3:T-01,T-02","intento":3,"lentes":{"A":"sin-hallazgos","B":"hallazgos","C":"sin-hallazgos","D":"no-aplica"},"registro":"revision","resultado":{"T-01":"limpia","T-02":"limpia"},"seleccion":{"C":{"marcada":true,"motivo":"canario de secretos y servidor cooperante"},"D":{"marcada":false,"motivo":"sin motivos de rendimiento"},"rango":"1ea8cb4~1..b2e15c3"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Minor | con la maquina cargada, el arnes que prepara el directorio de claves agota el timeout de 10 s de PowerShell para la ACL y el caso del canario falla en preparacion (B) | T-02 | deuda aceptada: deuda con destino el fix1 de la Fase 2 (T-04) | tests/integration/kairos-it.py:52 (instantaneas scratchpad kc/rev3, run3 y run4) |

Selección (`review-lens-select`, `1ea8cb4~1..b2e15c3`): C marcada · D no marcada.
Lentes: A sin hallazgos · B con hallazgos · C sin hallazgos · D no aplica. Resultado: 0 Critical, 0 Important, 1 Minor. Por tarea: T-01 limpia, T-02 limpia.
<!-- fin del registro de revisión -->

## Revisión de dos lentes — intento 1: Fase 3 (T-06, T-07) - 3 Important de recertify en T-06 y 1 Minor al fix1 (T-06, T-07)

**Veredicto del plugin**: gaps (T-06)

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-06","T-07"],"hallazgos":[{"correccion":"fix1","estado":"pendiente","evidencia":"knowledge-curation.py:432-455,758; curator-gate.py:175-194 (sonda kc/f3rev1 P1)","gap":"los rechazos de ya tiene recibo y editada tras su recibo solo existen en recertify; un candidato escrito a mano en pending con el sha nuevo pasa el gate y apply y deja dos recibos, asi una edicion manual sale recertificada sin senal al curador (CWE-863)","grado":"Important","id":"H1","origen":["C"],"reclasificado_desde":null,"tareas":["T-06"]},{"correccion":"fix1","estado":"pendiente","evidencia":"knowledge-curation-rules.py:254-271; knowledge-curation.py:446-450 (sonda P2)","gap":"el frontmatter del candidato no esta atado al de la entrada aprobada: el curador juzga unas fuentes y tags y el recibo certifica las originales; propose anade content_origin agent y proposed_by recertify aunque la entrada la escribiera una persona (CWE-345)","grado":"Important","id":"H2","origen":["C"],"reclasificado_desde":null,"tareas":["T-06"]},{"correccion":"fix1","estado":"pendiente","evidencia":"curator-gate.py:139,181-183; knowledge-curation.py:620-622 (sonda P3)","gap":"con CRLF el gate lee el candidato en texto y la entrada en binario: el gate rechaza lo que apply acepta, asi que recertify no se puede usar en Windows con autocrlf; el candidato mezcla LF y CRLF","grado":"Important","id":"H3","origen":["B"],"reclasificado_desde":null,"tareas":["T-06"]},{"correccion":"fix1","estado":"pendiente","evidencia":"knowledge-curation.py:589-593; kairos.py:52","gap":"el recibo se ata a los bytes del arbol de trabajo: la misma entrada con otro final de linea da changed_after_certification y el aviso remite a recertify, sin salida","grado":"Minor","id":"H4","origen":["B"],"reclasificado_desde":null,"tareas":["T-06","T-07"]}],"id":"R1:T-06,T-07","intento":1,"lentes":{"A":"sin-hallazgos","B":"hallazgos","C":"hallazgos","D":"no-aplica"},"registro":"revision","resultado":{"T-06":"con-hallazgos","T-07":"limpia"},"seleccion":{"C":{"marcada":true,"motivo":"recertify toca la curacion y los recibos (ADR-018); la cabecera de la fase declaraba A + B"},"D":{"marcada":false,"motivo":"sin motivos de rendimiento"},"rango":"43eea2b..d503183"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Important | los rechazos de ya tiene recibo y editada tras su recibo solo existen en recertify; un candidato escrito a mano en pending con el sha nuevo pasa el gate y apply y deja dos recibos, asi una edicion manual sale recertificada sin senal al curador (CWE-863) (C) | T-06 | pendiente: fix1 | knowledge-curation.py:432-455,758; curator-gate.py:175-194 (sonda kc/f3rev1 P1) |
| 2 | Important | el frontmatter del candidato no esta atado al de la entrada aprobada: el curador juzga unas fuentes y tags y el recibo certifica las originales; propose anade content_origin agent y proposed_by recertify aunque la entrada la escribiera una persona (CWE-345) (C) | T-06 | pendiente: fix1 | knowledge-curation-rules.py:254-271; knowledge-curation.py:446-450 (sonda P2) |
| 3 | Important | con CRLF el gate lee el candidato en texto y la entrada en binario: el gate rechaza lo que apply acepta, asi que recertify no se puede usar en Windows con autocrlf; el candidato mezcla LF y CRLF (B) | T-06 | pendiente: fix1 | curator-gate.py:139,181-183; knowledge-curation.py:620-622 (sonda P3) |
| 4 | Minor | el recibo se ata a los bytes del arbol de trabajo: la misma entrada con otro final de linea da changed_after_certification y el aviso remite a recertify, sin salida (B) | T-06, T-07 | pendiente: fix1 | knowledge-curation.py:589-593; kairos.py:52 |

Selección (`review-lens-select`, `43eea2b..d503183`): C marcada · D no marcada.
Lentes: A sin hallazgos · B con hallazgos · C con hallazgos · D no aplica. Resultado: 0 Critical, 3 Important, 1 Minor. Por tarea: T-06 con hallazgos, T-07 limpia.
<!-- fin del registro de revisión -->

## Revisión de dos lentes — intento 2: Fase 2 (T-03, T-04) - fix1 verificado; 0 Critical ni Important; 1 Minor del arnes a deuda (T-03, T-04)

**Veredicto del plugin**: limpio

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-03","T-04"],"hallazgos":[{"correccion":"deuda con destino el fix1 de la Fase 3 (decodificar con errors replace; solo se usa el SID ASCII)","estado":"deuda","evidencia":"tests/integration/kairos-it.py:43","gap":"la salida de whoami se decodifica con la codificacion del sistema y whoami escribe en la pagina OEM: un usuario o dominio con caracteres como la u con dieresis lanza UnicodeDecodeError en vez del error claro","grado":"Minor","id":"H1","origen":["B"],"reclasificado_desde":null,"tareas":["T-02"]}],"id":"R2:T-03,T-04","intento":2,"lentes":{"A":"sin-hallazgos","B":"hallazgos","C":"sin-hallazgos","D":"no-aplica"},"registro":"revision","resultado":{"T-03":"limpia","T-04":"limpia"},"seleccion":{"C":{"marcada":true,"motivo":"clasificacion de errores, filtro de error_code y ACL de claves"},"D":{"marcada":false,"motivo":"sin motivos de rendimiento"},"rango":"933279f..a17c377"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Minor | la salida de whoami se decodifica con la codificacion del sistema y whoami escribe en la pagina OEM: un usuario o dominio con caracteres como la u con dieresis lanza UnicodeDecodeError en vez del error claro (B) | T-02 | deuda aceptada: deuda con destino el fix1 de la Fase 3 (decodificar con errors replace; solo se usa el SID ASCII) | tests/integration/kairos-it.py:43 |

Selección (`review-lens-select`, `933279f..a17c377`): C marcada · D no marcada.
Lentes: A sin hallazgos · B con hallazgos · C sin hallazgos · D no aplica. Resultado: 0 Critical, 0 Important, 1 Minor. Por tarea: T-03 limpia, T-04 limpia.
<!-- fin del registro de revisión -->

## Revisión de dos lentes — intento 2: Fase 3 (T-06, T-07) - fix1 verificado; 0 Critical ni Important; 3 Minor a deuda en el cierre transversal (T-06, T-07)

**Veredicto del plugin**: limpio

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-06","T-07"],"hallazgos":[{"correccion":"deuda con destino T-32","estado":"deuda","evidencia":"curator-gate.py:140; knowledge-curation-rules.py:303 (sonda kc/f3rev2 P6)","gap":"con un CR suelto en el cuerpo el gate (modo texto) y apply (solo CRLF) vuelven a divergir: falla del lado seguro pero la entrada no puede recertificarse por el gate","grado":"Minor","id":"H1","origen":["B"],"reclasificado_desde":null,"tareas":["T-06"]},{"correccion":"deuda con destino T-32","estado":"deuda","evidencia":"kairos.py:652-655,1337,2313 (sonda K1)","gap":"el adaptador kairos solo acepta la huella normalizada mientras el curador acepta tambien la cruda: un recibo crudo de una entrada CRLF o con BOM da aviso sin recibo valido; hoy latente","grado":"Minor","id":"H2","origen":["B"],"reclasificado_desde":null,"tareas":["T-06"]},{"correccion":"deuda con destino T-32","estado":"deuda","evidencia":"knowledge-curation-rules.py:305; knowledge-local.py:103 (sonda P8)","gap":"el frontmatter se compara ya parseado: una clave duplicada o un comentario en un candidato escrito a mano pasan el gate y apply y el curador ve metadatos que no son los de la entrada, sin cambiar la entrada ni su recibo (CWE-436)","grado":"Minor","id":"H3","origen":["C"],"reclasificado_desde":null,"tareas":["T-06"]}],"id":"R2:T-06,T-07","intento":2,"lentes":{"A":"sin-hallazgos","B":"hallazgos","C":"hallazgos","D":"no-aplica"},"registro":"revision","resultado":{"T-06":"limpia","T-07":"limpia"},"seleccion":{"C":{"marcada":true,"motivo":"recertify toca la curacion y los recibos (ADR-018)"},"D":{"marcada":false,"motivo":"sin motivos de rendimiento"},"rango":"427b4e8..ec4ac43"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Minor | con un CR suelto en el cuerpo el gate (modo texto) y apply (solo CRLF) vuelven a divergir: falla del lado seguro pero la entrada no puede recertificarse por el gate (B) | T-06 | deuda aceptada: deuda con destino T-32 | curator-gate.py:140; knowledge-curation-rules.py:303 (sonda kc/f3rev2 P6) |
| 2 | Minor | el adaptador kairos solo acepta la huella normalizada mientras el curador acepta tambien la cruda: un recibo crudo de una entrada CRLF o con BOM da aviso sin recibo valido; hoy latente (B) | T-06 | deuda aceptada: deuda con destino T-32 | kairos.py:652-655,1337,2313 (sonda K1) |
| 3 | Minor | el frontmatter se compara ya parseado: una clave duplicada o un comentario en un candidato escrito a mano pasan el gate y apply y el curador ve metadatos que no son los de la entrada, sin cambiar la entrada ni su recibo (CWE-436) (C) | T-06 | deuda aceptada: deuda con destino T-32 | knowledge-curation-rules.py:305; knowledge-local.py:103 (sonda P8) |

Selección (`review-lens-select`, `427b4e8..ec4ac43`): C marcada · D no marcada.
Lentes: A sin hallazgos · B con hallazgos · C con hallazgos · D no aplica. Resultado: 0 Critical, 0 Important, 3 Minor. Por tarea: T-06 limpia, T-07 limpia.
<!-- fin del registro de revisión -->

## Revisión de dos lentes — intento 1: Fase 4 (T-08 a T-12) - 2 Important en T-09 y T-11 y 4 Minor al fix1; Lente C sin hallazgos (T-08, T-09, T-10, T-11, T-12)

**Veredicto del plugin**: gaps (T-09, T-11)

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-08","T-09","T-10","T-11","T-12"],"hallazgos":[{"correccion":"fix1","estado":"pendiente","evidencia":"agent-kits/shared/journal.py:2473,1719 (sonda scratchpad kc/f4rev1/probe)","gap":"sin turnos capturados (sesion.captura false) una sesion de varios turnos con el trabajo ya comiteado se toma como a lo sumo un turno y se descarta; contradice ante la duda se conserva","grado":"Important","id":"H1","origen":["B"],"reclasificado_desde":null,"tareas":["T-09"]},{"correccion":"fix1","estado":"pendiente","evidencia":"agent-kits/shared/journal.py:2489,2491 (sonda probe2)","gap":"depurar --apply borra entradas del formato anterior (v1.16.0-v1.17.1, sin turnos ni resumen_por) que tienen resumen real, porque trata los campos ausentes como 0; incumple CA-07","grado":"Important","id":"H2","origen":["B"],"reclasificado_desde":null,"tareas":["T-11"]},{"correccion":"fix1","estado":"pendiente","evidencia":"agent-kits/shared/journal.py:2444-2448","gap":"la regla de mas de un turno se evalua por tramo de la sesion: una sesion reanudada de 2 turnos con un cierre entre medias queda con 0 entradas","grado":"Minor","id":"H3","origen":["B"],"reclasificado_desde":null,"tareas":["T-09"]},{"correccion":"fix1","estado":"pendiente","evidencia":"agent-kits/shared/journal.py:2483 frente a 1702","gap":"el descarte repite un escaneo completo del journal que ya hizo draft (unos 4 s con 100 entradas en maquina cargada), solo en replay y recover","grado":"Minor","id":"H4","origen":["B"],"reclasificado_desde":null,"tareas":["T-09"]},{"correccion":"fix1","estado":"pendiente","evidencia":"docs/observability.md:181; docs/en/observability.md:182","gap":"observability ES y EN siguen diciendo que el resumen lleva la primera decision, contradiciendo la misma fila","grado":"Minor","id":"H5","origen":["A"],"reclasificado_desde":null,"tareas":["T-10"]},{"correccion":"fix1: marcar con nota o reformular el criterio","estado":"pendiente","evidencia":"tasks.md bloque T-08","gap":"el criterio 1 de T-08 sigue sin marcar: el informe en testing no existe (lo reserva la guardia a qa) y las muestras no son reales; la evidencia del ledger lo cubre","grado":"Minor","id":"H6","origen":["A"],"reclasificado_desde":null,"tareas":["T-08"]}],"id":"R1:T-08,T-09,T-10,T-11,T-12","intento":1,"lentes":{"A":"hallazgos","B":"hallazgos","C":"sin-hallazgos","D":"no-aplica"},"registro":"revision","resultado":{"T-08":"limpia","T-09":"con-hallazgos","T-10":"limpia","T-11":"con-hallazgos","T-12":"limpia"},"seleccion":{"C":{"marcada":true,"motivo":"hooks del journal: privacidad y egress"},"D":{"marcada":false,"motivo":"sin motivos por ruta; la lente B midio el escaneo de descartes"},"rango":"ec4ac43..e0f042c"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Important | sin turnos capturados (sesion.captura false) una sesion de varios turnos con el trabajo ya comiteado se toma como a lo sumo un turno y se descarta; contradice ante la duda se conserva (B) | T-09 | pendiente: fix1 | agent-kits/shared/journal.py:2473,1719 (sonda scratchpad kc/f4rev1/probe) |
| 2 | Important | depurar --apply borra entradas del formato anterior (v1.16.0-v1.17.1, sin turnos ni resumen_por) que tienen resumen real, porque trata los campos ausentes como 0; incumple CA-07 (B) | T-11 | pendiente: fix1 | agent-kits/shared/journal.py:2489,2491 (sonda probe2) |
| 3 | Minor | la regla de mas de un turno se evalua por tramo de la sesion: una sesion reanudada de 2 turnos con un cierre entre medias queda con 0 entradas (B) | T-09 | pendiente: fix1 | agent-kits/shared/journal.py:2444-2448 |
| 4 | Minor | el descarte repite un escaneo completo del journal que ya hizo draft (unos 4 s con 100 entradas en maquina cargada), solo en replay y recover (B) | T-09 | pendiente: fix1 | agent-kits/shared/journal.py:2483 frente a 1702 |
| 5 | Minor | observability ES y EN siguen diciendo que el resumen lleva la primera decision, contradiciendo la misma fila (A) | T-10 | pendiente: fix1 | docs/observability.md:181; docs/en/observability.md:182 |
| 6 | Minor | el criterio 1 de T-08 sigue sin marcar: el informe en testing no existe (lo reserva la guardia a qa) y las muestras no son reales; la evidencia del ledger lo cubre (A) | T-08 | pendiente: fix1: marcar con nota o reformular el criterio | tasks.md bloque T-08 |

Selección (`review-lens-select`, `ec4ac43..e0f042c`): C marcada · D no marcada.
Lentes: A con hallazgos · B con hallazgos · C sin hallazgos · D no aplica. Resultado: 0 Critical, 2 Important, 4 Minor. Por tarea: T-08 limpia, T-09 con hallazgos, T-10 limpia, T-11 con hallazgos, T-12 limpia.
<!-- fin del registro de revisión -->

## Revisión de dos lentes — intento 2: Fase 4 (T-08 a T-12) - fix1 verificado; 1 Important de depurar en T-11 y 3 Minor al fix2 (T-08, T-09, T-10, T-11, T-12)

**Veredicto del plugin**: gaps (T-11)

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-08","T-09","T-10","T-11","T-12"],"hallazgos":[{"correccion":"fix2","estado":"pendiente","evidencia":"agent-kits/shared/journal.py:2508,2516 (sonda scratchpad kc/f4rev2/probe/probe3.py Q1)","gap":"depurar decide con sesion.captura de ahora y no con la del momento de la entrada: una entrada conservada con la captura apagada (con su aviso escrito) se borra en cuanto se reactiva la captura; misma clase que B2","grado":"Important","id":"H1","origen":["B"],"reclasificado_desde":null,"tareas":["T-11"]},{"correccion":"fix2","estado":"pendiente","evidencia":"agent-kits/shared/journal.py:2432,657 (sonda Q3)","gap":"el log de una sesion descartada se conserva; si el envelope de done se purga antes que el log, recover la toma por huerfana y la materializa con el arbol de otra sesion","grado":"Minor","id":"H2","origen":["B"],"reclasificado_desde":null,"tareas":["T-09"]},{"correccion":"fix2","estado":"pendiente","evidencia":"docs/observability.md:89; docs/en/observability.md:89","gap":"la documentacion no recoge las excepciones nuevas: con la captura apagada se conserva y depurar no toca el formato anterior ni lo conservado con la captura apagada","grado":"Minor","id":"H3","origen":["B"],"reclasificado_desde":null,"tareas":["T-09","T-11"]},{"correccion":"fix2","estado":"pendiente","evidencia":"agent-kits/shared/journal.py _entrada_de_sesion (sonda P8)","gap":"_entrada_de_sesion tarda 42 s con 800 entradas (28 s antes del fix) y draft y write la llaman cada uno al materializar: la busqueda se hace dos veces","grado":"Minor","id":"H4","origen":["B"],"reclasificado_desde":null,"tareas":["T-09"]}],"id":"R2:T-08,T-09,T-10,T-11,T-12","intento":2,"lentes":{"A":"sin-hallazgos","B":"hallazgos","C":"sin-hallazgos","D":"no-aplica"},"registro":"revision","resultado":{"T-08":"limpia","T-09":"limpia","T-10":"limpia","T-11":"con-hallazgos","T-12":"limpia"},"seleccion":{"C":{"marcada":true,"motivo":"hooks del journal: privacidad y egress"},"D":{"marcada":false,"motivo":"sin motivos por ruta; la lente B midio la busqueda de la entrada de sesion"},"rango":"091aee9~1..f78de9e"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Important | depurar decide con sesion.captura de ahora y no con la del momento de la entrada: una entrada conservada con la captura apagada (con su aviso escrito) se borra en cuanto se reactiva la captura; misma clase que B2 (B) | T-11 | pendiente: fix2 | agent-kits/shared/journal.py:2508,2516 (sonda scratchpad kc/f4rev2/probe/probe3.py Q1) |
| 2 | Minor | el log de una sesion descartada se conserva; si el envelope de done se purga antes que el log, recover la toma por huerfana y la materializa con el arbol de otra sesion (B) | T-09 | pendiente: fix2 | agent-kits/shared/journal.py:2432,657 (sonda Q3) |
| 3 | Minor | la documentacion no recoge las excepciones nuevas: con la captura apagada se conserva y depurar no toca el formato anterior ni lo conservado con la captura apagada (B) | T-09, T-11 | pendiente: fix2 | docs/observability.md:89; docs/en/observability.md:89 |
| 4 | Minor | _entrada_de_sesion tarda 42 s con 800 entradas (28 s antes del fix) y draft y write la llaman cada uno al materializar: la busqueda se hace dos veces (B) | T-09 | pendiente: fix2 | agent-kits/shared/journal.py _entrada_de_sesion (sonda P8) |

Selección (`review-lens-select`, `091aee9~1..f78de9e`): C marcada · D no marcada.
Lentes: A sin hallazgos · B con hallazgos · C sin hallazgos · D no aplica. Resultado: 0 Critical, 1 Important, 3 Minor. Por tarea: T-08 limpia, T-09 limpia, T-10 limpia, T-11 con hallazgos, T-12 limpia.
<!-- fin del registro de revisión -->

## Revisión de dos lentes — intento 1: Fase 5 (T-13 a T-17 y T-34) - 2 Important en T-16, T-34 y T-17 y 5 Minor al fix1 (T-13, T-14, T-15, T-16, T-17, T-34)

**Veredicto del plugin**: gaps (T-16, T-17, T-34)

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-13","T-14","T-15","T-16","T-17","T-34"],"hallazgos":[{"correccion":"fix1: category incondicional; temporal_projection desde el status de kairos-mem o anotado como dependencia de T-35","estado":"pendiente","evidencia":"skills/knowledge-services/backends/kairos.py:550,1719,1794","gap":"features sale de una clave local no declarada ni validada que nada produce; ademas Kairos confirma que no existe features.event_category: category va siempre en payload.category (Payload de origin/main), y temporal_projection debe venir de kairos-mem status (T-35)","grado":"Important","id":"H1","origen":["A"],"reclasificado_desde":null,"tareas":["T-16","T-34"]},{"correccion":"fix1","estado":"pendiente","evidencia":"agent-kits/shared/knowledge-curation-rules.py:19; confluence-scope.py:84","gap":"docs/knowledge/evidence/ guarda originales sin redactar y no esta en la exclusion fija de Confluence ni en el exclude de ejemplo: con include **/*.md el original se publica sin pasar por el curador (CWE-200, CWE-538)","grado":"Important","id":"H2","origen":["C"],"reclasificado_desde":null,"tareas":["T-17"]},{"correccion":"fix1 (desaparece con category incondicional)","estado":"pendiente","evidencia":"kairos.py:1719","gap":"se comprueba event_category in features sin mirar que sea una lista: un texto que lo contiene activa category","grado":"Minor","id":"H3","origen":["B"],"reclasificado_desde":null,"tareas":["T-16"]},{"correccion":"fix1","estado":"pendiente","evidencia":"kairos.py:1697 (sonda f5rev1 test_zz_sonda_f5.py)","gap":"al anadir la seccion Relaciones un hito valido cerca del tope de content pasa a fallar del todo en vez de quedarse sin relaciones","grado":"Minor","id":"H4","origen":["B"],"reclasificado_desde":null,"tareas":["T-34"]},{"correccion":"fix1","estado":"pendiente","evidencia":"scripts/episodic_relations.py:83; kairos.py:1667","gap":"toca envia la ruta tal cual: la redaccion quita secretos pero no anonimiza rutas absolutas ni el home (CWE-200)","grado":"Minor","id":"H5","origen":["C"],"reclasificado_desde":null,"tareas":["T-34"]},{"correccion":"fix1","estado":"pendiente","evidencia":"scripts/episodic_relations.py:96,120,126","gap":"memorias_aprobadas ignora el routing por categoria y envia ids y fuentes de categorias no enrutadas a este backend (CWE-200)","grado":"Minor","id":"H6","origen":["C"],"reclasificado_desde":null,"tareas":["T-34"]},{"correccion":"fix1","estado":"pendiente","evidencia":"test_nucleo_sin_backend_concreto.py:8-19","gap":"episodic_relations.py no esta en la lista NUCLEO del test que protege el nucleo","grado":"Minor","id":"H7","origen":["A"],"reclasificado_desde":null,"tareas":["T-34"]}],"id":"R1:T-13,T-14,T-15,T-16,T-17,T-34","intento":1,"lentes":{"A":"hallazgos","B":"hallazgos","C":"hallazgos","D":"no-aplica"},"registro":"revision","resultado":{"T-13":"limpia","T-14":"limpia","T-15":"limpia","T-16":"con-hallazgos","T-17":"con-hallazgos","T-34":"con-hallazgos"},"seleccion":{"C":{"marcada":true,"motivo":"evidencias con originales, relaciones enviadas al servidor y dry-run con extractos"},"D":{"marcada":false,"motivo":"sin motivos de rendimiento"},"rango":"e0f042c..be1b577"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Important | features sale de una clave local no declarada ni validada que nada produce; ademas Kairos confirma que no existe features.event_category: category va siempre en payload.category (Payload de origin/main), y temporal_projection debe venir de kairos-mem status (T-35) (A) | T-16, T-34 | pendiente: fix1: category incondicional; temporal_projection desde el status de kairos-mem o anotado como dependencia de T-35 | skills/knowledge-services/backends/kairos.py:550,1719,1794 |
| 2 | Important | docs/knowledge/evidence/ guarda originales sin redactar y no esta en la exclusion fija de Confluence ni en el exclude de ejemplo: con include **/*.md el original se publica sin pasar por el curador (CWE-200, CWE-538) (C) | T-17 | pendiente: fix1 | agent-kits/shared/knowledge-curation-rules.py:19; confluence-scope.py:84 |
| 3 | Minor | se comprueba event_category in features sin mirar que sea una lista: un texto que lo contiene activa category (B) | T-16 | pendiente: fix1 (desaparece con category incondicional) | kairos.py:1719 |
| 4 | Minor | al anadir la seccion Relaciones un hito valido cerca del tope de content pasa a fallar del todo en vez de quedarse sin relaciones (B) | T-34 | pendiente: fix1 | kairos.py:1697 (sonda f5rev1 test_zz_sonda_f5.py) |
| 5 | Minor | toca envia la ruta tal cual: la redaccion quita secretos pero no anonimiza rutas absolutas ni el home (CWE-200) (C) | T-34 | pendiente: fix1 | scripts/episodic_relations.py:83; kairos.py:1667 |
| 6 | Minor | memorias_aprobadas ignora el routing por categoria y envia ids y fuentes de categorias no enrutadas a este backend (CWE-200) (C) | T-34 | pendiente: fix1 | scripts/episodic_relations.py:96,120,126 |
| 7 | Minor | episodic_relations.py no esta en la lista NUCLEO del test que protege el nucleo (A) | T-34 | pendiente: fix1 | test_nucleo_sin_backend_concreto.py:8-19 |

Selección (`review-lens-select`, `e0f042c..be1b577`): C marcada · D no marcada.
Lentes: A con hallazgos · B con hallazgos · C con hallazgos · D no aplica. Resultado: 0 Critical, 2 Important, 5 Minor. Por tarea: T-13 limpia, T-14 limpia, T-15 limpia, T-16 con hallazgos, T-17 con hallazgos, T-34 con hallazgos.
<!-- fin del registro de revisión -->

## Revisión de dos lentes — intento 3: Fase 4 (T-08 a T-12) - fix2 verificado; 1 Important de depurar en T-11 aceptado como deuda porque el journal pasa a kairos-mem (T-08, T-09, T-10, T-11, T-12)

**Veredicto del plugin**: gaps (T-11)

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-08","T-09","T-10","T-11","T-12"],"hallazgos":[{"correccion":"a cerrar como deuda: el journal entero, depurar incluido, pasa a kairos-mem segun el reparto de la memoria del 2026-12-17 (respuesta literal: pasa a kairos-mem como bien te ha dicho kairos); custom-agents lo retira en la v5.0.0 y el filtrado del journal viejo lo hace el importador de kairos-mem","estado":"pendiente","evidencia":"agent-kits/shared/journal.py:2537-2540,2462,2879 (sonda scratchpad kc/f4rev3/probe/legacy.py)","gap":"al quitar sesion.captura de depurar se relaja la puerta para las entradas sin marca: las escritas con la captura apagada por v4.2.0 o antes, y las de write --draft, pasan a candidatas y --apply las borra; tercera aparicion de la misma clase","grado":"Important","id":"H1","origen":["B"],"reclasificado_desde":null,"tareas":["T-11"]}],"id":"R3:T-08,T-09,T-10,T-11,T-12","intento":3,"lentes":{"A":"sin-hallazgos","B":"hallazgos","C":"sin-hallazgos","D":"no-aplica"},"registro":"revision","resultado":{"T-08":"limpia","T-09":"limpia","T-10":"limpia","T-11":"con-hallazgos","T-12":"limpia"},"seleccion":{"C":{"marcada":true,"motivo":"hooks del journal: privacidad y egress"},"D":{"marcada":false,"motivo":"la cache por firma la midio la lente B"},"rango":"18a2889~1..6dddfab"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Important | al quitar sesion.captura de depurar se relaja la puerta para las entradas sin marca: las escritas con la captura apagada por v4.2.0 o antes, y las de write --draft, pasan a candidatas y --apply las borra; tercera aparicion de la misma clase (B) | T-11 | pendiente: a cerrar como deuda: el journal entero, depurar incluido, pasa a kairos-mem segun el reparto de la memoria del 2026-12-17 (respuesta literal: pasa a kairos-mem como bien te ha dicho kairos); custom-agents lo retira en la v5.0.0 y el filtrado del journal viejo lo hace el importador de kairos-mem | agent-kits/shared/journal.py:2537-2540,2462,2879 (sonda scratchpad kc/f4rev3/probe/legacy.py) |

Selección (`review-lens-select`, `18a2889~1..6dddfab`): C marcada · D no marcada.
Lentes: A sin hallazgos · B con hallazgos · C sin hallazgos · D no aplica. Resultado: 0 Critical, 1 Important, 0 Minor. Por tarea: T-08 limpia, T-09 limpia, T-10 limpia, T-11 con hallazgos, T-12 limpia.
<!-- fin del registro de revisión -->

## Revisión de dos lentes — intento 2: Fase 5 (T-13 a T-17 y T-34) - fix1 verificado; 0 Critical ni Important; 4 Minor a deuda del cierre transversal (T-13, T-14, T-15, T-16, T-17, T-34)

**Veredicto del plugin**: limpio

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-13","T-14","T-15","T-16","T-17","T-34"],"hallazgos":[{"correccion":"deuda con destino T-32: normalizar y descartar lo que salga del repo o use variables","estado":"deuda","evidencia":"scripts/episodic_relations.py:75-80 (sonda r2 del revisor)","gap":"_relativa no normaliza .. y las rutas relativas o con variable de entorno se envian tal cual: ../fuera, ../../Users/x y $HOME o %USERPROFILE% salen en toca (CWE-200)","grado":"Minor","id":"H1","origen":["C"],"reclasificado_desde":null,"tareas":["T-34"]},{"correccion":"deuda con destino T-32: filtrar sobre el texto ya recortado","estado":"deuda","evidencia":"skills/knowledge-services/backends/kairos.py:1659 frente a 1668","gap":"el filtro de rutas absolutas del adaptador mira el objeto antes de strip y envia el recortado: un espacio duro delante salta la defensa en profundidad; el nucleo si lo descarta","grado":"Minor","id":"H2","origen":["C"],"reclasificado_desde":null,"tareas":["T-34"]},{"correccion":"deuda con destino T-32: redactar rutas absolutas en la cita o descartar la relacion","estado":"deuda","evidencia":"scripts/episodic_relations.py:104","gap":"una ruta absoluta fuera de las comillas invertidas de Archivos viaja literal en evidence_quote","grado":"Minor","id":"H3","origen":["C"],"reclasificado_desde":null,"tareas":["T-34"]},{"correccion":"deuda con destino T-32: tolerar listas y la clave categoria sin caer","estado":"deuda","evidencia":"scripts/episodic_relations.py:132; agent-kits/knowledge-curator/curator-gate.py:308","gap":"una category en forma de lista en approved tumba toda la sincronizacion con TypeError unhashable list; antes del fix no fallaba; ademas se ignora la clave categoria que admite curator-gate","grado":"Minor","id":"H4","origen":["B"],"reclasificado_desde":null,"tareas":["T-34"]}],"id":"R2:T-13,T-14,T-15,T-16,T-17,T-34","intento":2,"lentes":{"A":"sin-hallazgos","B":"hallazgos","C":"hallazgos","D":"no-aplica"},"registro":"revision","resultado":{"T-13":"limpia","T-14":"limpia","T-15":"limpia","T-16":"limpia","T-17":"limpia","T-34":"limpia"},"seleccion":{"C":{"marcada":true,"motivo":"rutas y evidencias que viajan al servidor"},"D":{"marcada":false,"motivo":"sin motivos de rendimiento"},"rango":"2bc2579..539a0c4"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Minor | _relativa no normaliza .. y las rutas relativas o con variable de entorno se envian tal cual: ../fuera, ../../Users/x y $HOME o %USERPROFILE% salen en toca (CWE-200) (C) | T-34 | deuda aceptada: deuda con destino T-32: normalizar y descartar lo que salga del repo o use variables | scripts/episodic_relations.py:75-80 (sonda r2 del revisor) |
| 2 | Minor | el filtro de rutas absolutas del adaptador mira el objeto antes de strip y envia el recortado: un espacio duro delante salta la defensa en profundidad; el nucleo si lo descarta (C) | T-34 | deuda aceptada: deuda con destino T-32: filtrar sobre el texto ya recortado | skills/knowledge-services/backends/kairos.py:1659 frente a 1668 |
| 3 | Minor | una ruta absoluta fuera de las comillas invertidas de Archivos viaja literal en evidence_quote (C) | T-34 | deuda aceptada: deuda con destino T-32: redactar rutas absolutas en la cita o descartar la relacion | scripts/episodic_relations.py:104 |
| 4 | Minor | una category en forma de lista en approved tumba toda la sincronizacion con TypeError unhashable list; antes del fix no fallaba; ademas se ignora la clave categoria que admite curator-gate (B) | T-34 | deuda aceptada: deuda con destino T-32: tolerar listas y la clave categoria sin caer | scripts/episodic_relations.py:132; agent-kits/knowledge-curator/curator-gate.py:308 |

Selección (`review-lens-select`, `2bc2579..539a0c4`): C marcada · D no marcada.
Lentes: A sin hallazgos · B con hallazgos · C con hallazgos · D no aplica. Resultado: 0 Critical, 0 Important, 4 Minor. Por tarea: T-13 limpia, T-14 limpia, T-15 limpia, T-16 limpia, T-17 limpia, T-34 limpia.
<!-- fin del registro de revisión -->

## Revisión de dos lentes — intento 1: Fase 6 (T-35 y T-21) - 4 Important y 3 Minor al fix1 (T-35, T-21)

**Veredicto del plugin**: gaps (T-21, T-35)

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-35","T-21"],"hallazgos":[{"correccion":"fix1","estado":"pendiente","evidencia":"skills/knowledge-services/backends/kairos.py:159","gap":"nadie llama a negociar_kairos_mem al arrancar el adaptador: con kairos activo y sin kairos-mem no hay error de instalacion ni fila en /doctor, aunque el criterio esta marcado; el pase a T-36 no tiene criterio que lo recoja","grado":"Important","id":"H1","origen":["A"],"reclasificado_desde":null,"tareas":["T-35"]},{"correccion":"fix1: matar el arbol de procesos y no esperar tuberias heredadas","estado":"pendiente","evidencia":"skills/knowledge-services/backends/kairos.py:168 (sonda probe_cmd.py del revisor)","gap":"con un shim .cmd en Windows el plazo no se cumple: se mata cmd.exe pero el nieto node mantiene las tuberias y communicate se bloquea; queda un node huerfano","grado":"Important","id":"H2","origen":["B"],"reclasificado_desde":null,"tareas":["T-35"]},{"correccion":"fix1: resolver node sin el directorio actual","estado":"pendiente","evidencia":"skills/knowledge-services/backends/kairos.py:151 (sonda probe_cwd.py)","gap":"en Windows shutil.which busca node primero en el directorio actual: un node.bat en la raiz del repo se ejecuta al lanzar un .mjs legitimo (CWE-427)","grado":"Important","id":"H3","origen":["C"],"reclasificado_desde":null,"tareas":["T-35"]},{"correccion":"fix1","estado":"pendiente","evidencia":"ledger T-35","gap":"el criterio de ausencia esta marcado sin estar conectado; se resuelve con el primer Important","grado":"Minor","id":"H4","origen":["A"],"reclasificado_desde":null,"tareas":["T-35"]},{"correccion":"fix1","estado":"pendiente","evidencia":"skills/knowledge-services/scripts/episodic-sync.py:160,107-110 (sonda test_zz_sonda_f6.py)","gap":"la marca de historico solo cubre iniciativas sin ningun hito y _hitos no consulta historico.json: una iniciativa con un hito sigue listando sus tareas sin hito y las ya marcadas vuelven a salir al cerrar otra con hito","grado":"Important","id":"H5","origen":["B"],"reclasificado_desde":null,"tareas":["T-21"]},{"correccion":"fix1: usar la escritura atomica de ledger-write","estado":"pendiente","evidencia":"skills/knowledge-services/scripts/episodic-sync.py:176-179","gap":"historico.json.tmp con nombre fijo, write_text sin O_NOFOLLOW ni bloqueo: un symlink en el repo trunca el destino y dos ejecuciones a la vez lanzan FileNotFoundError (CWE-59)","grado":"Minor","id":"H6","origen":["C"],"reclasificado_desde":null,"tareas":["T-21"]},{"correccion":"fix1: avisar y salir con error de uso","estado":"pendiente","evidencia":"skills/knowledge-services/scripts/episodic-sync.py:157,183","gap":"--iniciativa con un nombre inexistente responde nada que marcar con exit 0","grado":"Minor","id":"H7","origen":["B"],"reclasificado_desde":null,"tareas":["T-21"]}],"id":"R1:T-35,T-21","intento":1,"lentes":{"A":"hallazgos","B":"hallazgos","C":"hallazgos","D":"no-aplica"},"registro":"revision","resultado":{"T-21":"con-hallazgos","T-35":"con-hallazgos"},"seleccion":{"C":{"marcada":true,"motivo":"lanzamiento de un ejecutable externo descubierto por PATH e install.json"},"D":{"marcada":false,"motivo":"sin motivos de rendimiento"},"rango":"77f5c6c..9f2fbb4"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Important | nadie llama a negociar_kairos_mem al arrancar el adaptador: con kairos activo y sin kairos-mem no hay error de instalacion ni fila en /doctor, aunque el criterio esta marcado; el pase a T-36 no tiene criterio que lo recoja (A) | T-35 | pendiente: fix1 | skills/knowledge-services/backends/kairos.py:159 |
| 2 | Important | con un shim .cmd en Windows el plazo no se cumple: se mata cmd.exe pero el nieto node mantiene las tuberias y communicate se bloquea; queda un node huerfano (B) | T-35 | pendiente: fix1: matar el arbol de procesos y no esperar tuberias heredadas | skills/knowledge-services/backends/kairos.py:168 (sonda probe_cmd.py del revisor) |
| 3 | Important | en Windows shutil.which busca node primero en el directorio actual: un node.bat en la raiz del repo se ejecuta al lanzar un .mjs legitimo (CWE-427) (C) | T-35 | pendiente: fix1: resolver node sin el directorio actual | skills/knowledge-services/backends/kairos.py:151 (sonda probe_cwd.py) |
| 4 | Minor | el criterio de ausencia esta marcado sin estar conectado; se resuelve con el primer Important (A) | T-35 | pendiente: fix1 | ledger T-35 |
| 5 | Important | la marca de historico solo cubre iniciativas sin ningun hito y _hitos no consulta historico.json: una iniciativa con un hito sigue listando sus tareas sin hito y las ya marcadas vuelven a salir al cerrar otra con hito (B) | T-21 | pendiente: fix1 | skills/knowledge-services/scripts/episodic-sync.py:160,107-110 (sonda test_zz_sonda_f6.py) |
| 6 | Minor | historico.json.tmp con nombre fijo, write_text sin O_NOFOLLOW ni bloqueo: un symlink en el repo trunca el destino y dos ejecuciones a la vez lanzan FileNotFoundError (CWE-59) (C) | T-21 | pendiente: fix1: usar la escritura atomica de ledger-write | skills/knowledge-services/scripts/episodic-sync.py:176-179 |
| 7 | Minor | --iniciativa con un nombre inexistente responde nada que marcar con exit 0 (B) | T-21 | pendiente: fix1: avisar y salir con error de uso | skills/knowledge-services/scripts/episodic-sync.py:157,183 |

Selección (`review-lens-select`, `77f5c6c..9f2fbb4`): C marcada · D no marcada.
Lentes: A con hallazgos · B con hallazgos · C con hallazgos · D no aplica. Resultado: 0 Critical, 4 Important, 3 Minor. Por tarea: T-35 con hallazgos, T-21 con hallazgos.
<!-- fin del registro de revisión -->

## Revisión de dos lentes — intento 2: Fase 6 (T-35 y T-21) - fix1 verificado en T-21; 3 Important nuevos en T-35 (negociacion sin plazo, taskkill desde el cwd, inyeccion con shim cmd) y 3 Minor al fix2 (T-35, T-21)

**Veredicto del plugin**: gaps (T-35)

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-35","T-21"],"hallazgos":[{"correccion":"fix2: un unico lanzador con plazo y muerte del arbol para negociar y para ejecutar","estado":"pendiente","evidencia":"skills/knowledge-services/backends/kairos.py:200 (llamada desde 406 y 849; sonda probe_cmd.py hang)","gap":"la negociacion usa subprocess.run sin matar el arbol: con un shim cmd y un node colgado se queda en communicate para siempre; afecta a consultar, drenaje y doctor y no respeta el deadline de la lectura","grado":"Important","id":"H1","origen":["B"],"reclasificado_desde":null,"tareas":["T-35"]},{"correccion":"fix2: ruta absoluta bajo SystemRoot System32","estado":"pendiente","evidencia":"skills/knowledge-services/backends/kairos.py:167","gap":"taskkill se resuelve desde el directorio actual: un taskkill.exe plantado en la raiz del repo se ejecuta al vencer el plazo (CWE-427)","grado":"Important","id":"H2","origen":["C"],"reclasificado_desde":null,"tareas":["T-35"]},{"correccion":"fix2: no lanzar .cmd o .bat; resolver el script de node que envuelve el shim o exigir un ejecutable o .mjs","estado":"pendiente","evidencia":"skills/knowledge-services/backends/kairos.py:188,340","gap":"un shim .cmd se lanza a traves de cmd.exe sin escapar metacaracteres: un --root con & ejecuto whoami (CWE-78); el docstring dice nunca con shell","grado":"Important","id":"H3","origen":["C"],"reclasificado_desde":null,"tareas":["T-35","T-36"]},{"correccion":"fix2: monkeypatch.delenv de esa variable y corregir el motivo en el ledger","estado":"pendiente","evidencia":"skills/knowledge-services/scripts/test_kairos_mem_deteccion.py:195","gap":"el RED de la guarda de node en el cwd pasaba por la variable NoDefaultCurrentDirectoryInExePath del entorno, no por Python 3.13; el test no prueba nada","grado":"Minor","id":"H4","origen":["A"],"reclasificado_desde":null,"tareas":["T-35"]},{"correccion":"fix2: exigir ruta absoluta","estado":"pendiente","evidencia":"skills/knowledge-services/backends/kairos.py:125-126","gap":"KAIROS_MEM_BIN relativo se resuelve contra el directorio actual y se ejecuta, mientras install.json exige ruta absoluta (CWE-427)","grado":"Minor","id":"H5","origen":["C"],"reclasificado_desde":null,"tareas":["T-35"]},{"correccion":"fix2: acotar los criterios al modo kairos-mem y anotar la retirada como deuda de memoria-proveedor","estado":"pendiente","evidencia":"skills/knowledge-services/backends/kairos.py:242-244; ledger T-35","gap":"con read_key_file o write_key_file sigue el modo heredado de claves mp_ y dos criterios de T-35 marcados son falsos en ese caso; la retirada se movio a memoria-proveedor","grado":"Minor","id":"H6","origen":["A"],"reclasificado_desde":null,"tareas":["T-35"]}],"id":"R2:T-35,T-21","intento":2,"lentes":{"A":"hallazgos","B":"hallazgos","C":"hallazgos","D":"no-aplica"},"registro":"revision","resultado":{"T-21":"limpia","T-35":"con-hallazgos"},"seleccion":{"C":{"marcada":true,"motivo":"lanzamiento de binarios externos y muerte del arbol de procesos"},"D":{"marcada":false,"motivo":"sin motivos de rendimiento"},"rango":"5a4ee63~1..92786e6"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Important | la negociacion usa subprocess.run sin matar el arbol: con un shim cmd y un node colgado se queda en communicate para siempre; afecta a consultar, drenaje y doctor y no respeta el deadline de la lectura (B) | T-35 | pendiente: fix2: un unico lanzador con plazo y muerte del arbol para negociar y para ejecutar | skills/knowledge-services/backends/kairos.py:200 (llamada desde 406 y 849; sonda probe_cmd.py hang) |
| 2 | Important | taskkill se resuelve desde el directorio actual: un taskkill.exe plantado en la raiz del repo se ejecuta al vencer el plazo (CWE-427) (C) | T-35 | pendiente: fix2: ruta absoluta bajo SystemRoot System32 | skills/knowledge-services/backends/kairos.py:167 |
| 3 | Important | un shim .cmd se lanza a traves de cmd.exe sin escapar metacaracteres: un --root con & ejecuto whoami (CWE-78); el docstring dice nunca con shell (C) | T-35, T-36 | pendiente: fix2: no lanzar .cmd o .bat; resolver el script de node que envuelve el shim o exigir un ejecutable o .mjs | skills/knowledge-services/backends/kairos.py:188,340 |
| 4 | Minor | el RED de la guarda de node en el cwd pasaba por la variable NoDefaultCurrentDirectoryInExePath del entorno, no por Python 3.13; el test no prueba nada (A) | T-35 | pendiente: fix2: monkeypatch.delenv de esa variable y corregir el motivo en el ledger | skills/knowledge-services/scripts/test_kairos_mem_deteccion.py:195 |
| 5 | Minor | KAIROS_MEM_BIN relativo se resuelve contra el directorio actual y se ejecuta, mientras install.json exige ruta absoluta (CWE-427) (C) | T-35 | pendiente: fix2: exigir ruta absoluta | skills/knowledge-services/backends/kairos.py:125-126 |
| 6 | Minor | con read_key_file o write_key_file sigue el modo heredado de claves mp_ y dos criterios de T-35 marcados son falsos en ese caso; la retirada se movio a memoria-proveedor (A) | T-35 | pendiente: fix2: acotar los criterios al modo kairos-mem y anotar la retirada como deuda de memoria-proveedor | skills/knowledge-services/backends/kairos.py:242-244; ledger T-35 |

Selección (`review-lens-select`, `5a4ee63~1..92786e6`): C marcada · D no marcada.
Lentes: A con hallazgos · B con hallazgos · C con hallazgos · D no aplica. Resultado: 0 Critical, 3 Important, 3 Minor. Por tarea: T-35 con hallazgos, T-21 limpia.
<!-- fin del registro de revisión -->

## Revisión de dos lentes — intento 3: Fase 7 (T-36 y T-26) - primera revision de la fase, numerada 3 porque T-36 ya figuraba en el intento 2 de la Fase 6; 1 Important de T-36 (project_id sin comparar en la salud) y 4 Minor al fix1 (T-36, T-26)

**Veredicto del plugin**: gaps (T-36)

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-36","T-26"],"hallazgos":[{"correccion":"fix1","estado":"pendiente","evidencia":"skills/knowledge-services/backends/kairos.py:862-866 (sonda MISMATCH de f7rev1-probe)","gap":"la salud no compara el project_id de status con el de la configuracion: con el enlace a otro proyecto doctor dice sano mientras toda llamada sale con exit 4 y la cola queda en configuracion sin diagnostico","grado":"Important","id":"H1","origen":["B"],"reclasificado_desde":null,"tareas":["T-36"]},{"correccion":"fix1: doble conforme al contrato y aviso, no error","estado":"pendiente","evidencia":"skills/knowledge-services/backends/kairos.py:911-913; agent-kits/shared/doctor.py:1971-1982","gap":"con el contrato real una sesion caducada da logged_in false y expires_at null, asi que el error al caducar no llega nunca; el test usa un doble que viola el contrato y el error contradice la politica de doctor de no salir con exit 1 por un backend externo","grado":"Minor","id":"H2","origen":["A"],"reclasificado_desde":null,"tareas":["T-26"]},{"correccion":"fix1","estado":"pendiente","evidencia":"skills/knowledge-services/backends/kairos.py:879 (sonda TPNULL)","gap":"temporal_projection null, que segun el esquema significa no informado, se trata como no proyecta hechos y avisa","grado":"Minor","id":"H3","origen":["B"],"reclasificado_desde":null,"tareas":["T-36"]},{"correccion":"fix1: acotar al maximo admitido","estado":"pendiente","evidencia":"skills/knowledge-services/backends/kairos.py:275 (sonda RA)","gap":"un retry_after de 86400 s o mas se descarta en vez de acotarse y se reintenta cada 60 s","grado":"Minor","id":"H4","origen":["B"],"reclasificado_desde":null,"tareas":["T-36"]},{"correccion":"fix1: 409 conflict pasa por la conciliacion como en la via MCP","estado":"pendiente","evidencia":"skills/knowledge-services/backends/kairos.py:279-287; skills/knowledge-services/backends/_delivery.py:588-593","gap":"un exit 7 con 409 conflict va a dead-letter sin la conciliacion de conflicto: un remember cortado con exit 8 y reenviado acaba en dead-letter aunque llego","grado":"Minor","id":"H5","origen":["B"],"reclasificado_desde":null,"tareas":["T-36"]}],"id":"R3:T-36,T-26","intento":3,"lentes":{"A":"hallazgos","B":"hallazgos","C":"sin-hallazgos","D":"no-aplica"},"registro":"revision","resultado":{"T-26":"limpia","T-36":"con-hallazgos"},"seleccion":{"C":{"marcada":true,"motivo":"salida de un binario externo hacia cola, logs y doctor"},"D":{"marcada":false,"motivo":"status solo desde health, sin N+1"},"rango":"0ac6233..445e993"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Important | la salud no compara el project_id de status con el de la configuracion: con el enlace a otro proyecto doctor dice sano mientras toda llamada sale con exit 4 y la cola queda en configuracion sin diagnostico (B) | T-36 | pendiente: fix1 | skills/knowledge-services/backends/kairos.py:862-866 (sonda MISMATCH de f7rev1-probe) |
| 2 | Minor | con el contrato real una sesion caducada da logged_in false y expires_at null, asi que el error al caducar no llega nunca; el test usa un doble que viola el contrato y el error contradice la politica de doctor de no salir con exit 1 por un backend externo (A) | T-26 | pendiente: fix1: doble conforme al contrato y aviso, no error | skills/knowledge-services/backends/kairos.py:911-913; agent-kits/shared/doctor.py:1971-1982 |
| 3 | Minor | temporal_projection null, que segun el esquema significa no informado, se trata como no proyecta hechos y avisa (B) | T-36 | pendiente: fix1 | skills/knowledge-services/backends/kairos.py:879 (sonda TPNULL) |
| 4 | Minor | un retry_after de 86400 s o mas se descarta en vez de acotarse y se reintenta cada 60 s (B) | T-36 | pendiente: fix1: acotar al maximo admitido | skills/knowledge-services/backends/kairos.py:275 (sonda RA) |
| 5 | Minor | un exit 7 con 409 conflict va a dead-letter sin la conciliacion de conflicto: un remember cortado con exit 8 y reenviado acaba en dead-letter aunque llego (B) | T-36 | pendiente: fix1: 409 conflict pasa por la conciliacion como en la via MCP | skills/knowledge-services/backends/kairos.py:279-287; skills/knowledge-services/backends/_delivery.py:588-593 |

Selección (`review-lens-select`, `0ac6233..445e993`): C marcada · D no marcada.
Lentes: A con hallazgos · B con hallazgos · C sin hallazgos · D no aplica. Resultado: 0 Critical, 1 Important, 4 Minor. Por tarea: T-36 con hallazgos, T-26 limpia.
<!-- fin del registro de revisión -->

## Revisión de dos lentes — intento 4: Fases 6 y 7 (T-35, T-21, T-36 y T-26) - arreglos revisados juntos; 0 Critical ni Important; 4 Minor a deuda en el cierre transversal — ciclo 2, abierto con OK del usuario: «Sí, una sección conjunta» (T-35, T-21, T-36, T-26)

**Veredicto del plugin**: limpio

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-35","T-21","T-36","T-26"],"hallazgos":[{"correccion":"deuda con destino T-32, prioridad alta: aplicar el filtro de shims tambien a node","estado":"deuda","evidencia":"skills/knowledge-services/backends/kairos.py:196,269-273 (sonda f67probe/probe_f67c.py)","gap":"el node de install.json no pasa por el filtro de shims: con node apuntando a un .cmd y un --root con & se ejecuta la orden inyectada (CWE-78); exige un install.json que el instalador nunca escribe","grado":"Minor","id":"H1","origen":["C"],"reclasificado_desde":null,"tareas":["T-35"]},{"correccion":"deuda con destino T-32, prioridad alta: normalizar espacios y puntos finales antes de clasificar la extension","estado":"deuda","evidencia":"skills/knowledge-services/backends/kairos.py:122,152,269 (sonda f67probe/probe_f67c.py)","gap":"_SHIM no reconoce .cmd con espacio o punto final, que Windows ignora: KAIROS_MEM_BIN o bin con x.cmd seguido de espacio permite la inyeccion (CWE-78); precondicion de configuracion del usuario","grado":"Minor","id":"H2","origen":["C"],"reclasificado_desde":null,"tareas":["T-35"]},{"correccion":"deuda con destino T-32: corregir el texto de la Descripcion","estado":"deuda","evidencia":"docs/roadmap/2026-12-16-kairos-cliente/tasks.md:1222; skills/knowledge-services/backends/kairos.py:1017","gap":"la Descripcion de T-26 sigue diciendo error al caducar, pero tras revertir doctor.py una sesion caducada sale degradada con aviso","grado":"Minor","id":"H3","origen":["A"],"reclasificado_desde":null,"tareas":["T-26"]},{"correccion":"deuda con destino T-32: descartar no finitos antes de acotar","estado":"deuda","evidencia":"skills/knowledge-services/backends/kairos.py:370-371","gap":"regresion del acotado: un retry_after infinito lanza ValueError al redondear en vez de devolver transitorio; un kairos-mem conforme no lo emite","grado":"Minor","id":"H4","origen":["B"],"reclasificado_desde":null,"tareas":["T-36"]}],"id":"R4:T-35,T-21,T-36,T-26","intento":4,"lentes":{"A":"hallazgos","B":"hallazgos","C":"hallazgos","D":"no-aplica"},"registro":"revision","resultado":{"T-21":"limpia","T-26":"limpia","T-35":"limpia","T-36":"limpia"},"seleccion":{"C":{"marcada":true,"motivo":"lanzamiento de binarios externos, shims de Windows y salida hacia cola y doctor"},"D":{"marcada":false,"motivo":"sin motivos de rendimiento"},"rango":"d645279..ccfa88b"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Minor | el node de install.json no pasa por el filtro de shims: con node apuntando a un .cmd y un --root con & se ejecuta la orden inyectada (CWE-78); exige un install.json que el instalador nunca escribe (C) | T-35 | deuda aceptada: deuda con destino T-32, prioridad alta: aplicar el filtro de shims tambien a node | skills/knowledge-services/backends/kairos.py:196,269-273 (sonda f67probe/probe_f67c.py) |
| 2 | Minor | _SHIM no reconoce .cmd con espacio o punto final, que Windows ignora: KAIROS_MEM_BIN o bin con x.cmd seguido de espacio permite la inyeccion (CWE-78); precondicion de configuracion del usuario (C) | T-35 | deuda aceptada: deuda con destino T-32, prioridad alta: normalizar espacios y puntos finales antes de clasificar la extension | skills/knowledge-services/backends/kairos.py:122,152,269 (sonda f67probe/probe_f67c.py) |
| 3 | Minor | la Descripcion de T-26 sigue diciendo error al caducar, pero tras revertir doctor.py una sesion caducada sale degradada con aviso (A) | T-26 | deuda aceptada: deuda con destino T-32: corregir el texto de la Descripcion | docs/roadmap/2026-12-16-kairos-cliente/tasks.md:1222; skills/knowledge-services/backends/kairos.py:1017 |
| 4 | Minor | regresion del acotado: un retry_after infinito lanza ValueError al redondear en vez de devolver transitorio; un kairos-mem conforme no lo emite (B) | T-36 | deuda aceptada: deuda con destino T-32: descartar no finitos antes de acotar | skills/knowledge-services/backends/kairos.py:370-371 |

Selección (`review-lens-select`, `d645279..ccfa88b`): C marcada · D no marcada.
Lentes: A con hallazgos · B con hallazgos · C con hallazgos · D no aplica. Resultado: 0 Critical, 0 Important, 4 Minor. Por tarea: T-35 limpia, T-21 limpia, T-36 limpia, T-26 limpia.
<!-- fin del registro de revisión -->

## Revisión de dos lentes — intento 1: T-32 - deuda verificada; 0 Critical ni Important; 3 Minor residuales al fix1 (shim con sufijo, corte de lineas en recertify, rutas personales) (T-32)

Pendiente de revisión; sin veredicto.

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-32"],"hallazgos":[{"correccion":"fix1: resolver la ruta real estricta, clasificar sobre el nombre final resuelto, lanzar esa ruta y reutilizar el binario negociado","estado":"pendiente","evidencia":"skills/knowledge-services/backends/kairos.py:128,137 (sondas scratchpad kc/probe)","gap":"la lista blanca de extensiones mira el nombre sin canonicalizar la ruta: un shim con sufijo barra punto pasa como directo y cmd.exe ejecuta lo inyectado en --root; ademas _ejecutar relocaliza el binario sin renegociar (CWE-78); tercera forma de la misma clase","grado":"Minor","id":"H1","origen":["C"],"reclasificado_desde":null,"tareas":["T-32"]},{"correccion":"fix1: el mismo criterio de corte en los dos lados","estado":"pendiente","evidencia":"agent-kits/shared/knowledge-curation.py:647; agent-kits/shared/knowledge-curation-rules.py:324","gap":"regresion: una recertificacion legitima con U+2028, U+0085 o salto de pagina en un valor del frontmatter se rechaza porque recertify corta con splitlines y la comparacion con split de salto de linea","grado":"Minor","id":"H2","origen":["B"],"reclasificado_desde":null,"tareas":["T-32"]},{"correccion":"fix1: lista blanca de rutas relativas del repo en toca y redaccion de cualquier forma de ruta absoluta en la cita","estado":"pendiente","evidencia":"skills/knowledge-services/scripts/episodic_relations.py:20,113","gap":"siguen viajando rutas personales en evidence_quote o toca: UNC, rutas tras coma, file URI y rutas raiz sin unidad (CWE-200); clase abierta","grado":"Minor","id":"H3","origen":["C"],"reclasificado_desde":null,"tareas":["T-32"]}],"id":"R1:T-32","intento":1,"lentes":{"A":"sin-hallazgos","B":"hallazgos","C":"hallazgos","D":"no-aplica"},"registro":"revision","resultado":{"T-32":"limpia"},"seleccion":{"C":{"marcada":true,"motivo":"lanzamiento de binarios, integridad del canon y rutas enviadas al servidor"},"D":{"marcada":false,"motivo":"sin motivos de rendimiento"},"rango":"2752bd7..d0fd310"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Minor | la lista blanca de extensiones mira el nombre sin canonicalizar la ruta: un shim con sufijo barra punto pasa como directo y cmd.exe ejecuta lo inyectado en --root; ademas _ejecutar relocaliza el binario sin renegociar (CWE-78); tercera forma de la misma clase (C) | T-32 | pendiente: fix1: resolver la ruta real estricta, clasificar sobre el nombre final resuelto, lanzar esa ruta y reutilizar el binario negociado | skills/knowledge-services/backends/kairos.py:128,137 (sondas scratchpad kc/probe) |
| 2 | Minor | regresion: una recertificacion legitima con U+2028, U+0085 o salto de pagina en un valor del frontmatter se rechaza porque recertify corta con splitlines y la comparacion con split de salto de linea (B) | T-32 | pendiente: fix1: el mismo criterio de corte en los dos lados | agent-kits/shared/knowledge-curation.py:647; agent-kits/shared/knowledge-curation-rules.py:324 |
| 3 | Minor | siguen viajando rutas personales en evidence_quote o toca: UNC, rutas tras coma, file URI y rutas raiz sin unidad (CWE-200); clase abierta (C) | T-32 | pendiente: fix1: lista blanca de rutas relativas del repo en toca y redaccion de cualquier forma de ruta absoluta en la cita | skills/knowledge-services/scripts/episodic_relations.py:20,113 |

Selección (`review-lens-select`, `2752bd7..d0fd310`): C marcada · D no marcada.
Lentes: A sin hallazgos · B con hallazgos · C con hallazgos · D no aplica. Resultado: 0 Critical, 0 Important, 3 Minor. Por tarea: T-32 limpia.
<!-- fin del registro de revisión -->

## Revisión de dos lentes — intento 1: T-29 - ronda final de seguridad de la delegacion; 0 Critical ni Important; 4 Minor del canario al fix1 (T-29)

Pendiente de revisión; sin veredicto.

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-29"],"hallazgos":[{"correccion":"fix1: validar version y cli con un patron estricto y redactar; canario dentro de version","estado":"pendiente","evidencia":"skills/knowledge-services/backends/kairos.py:343,997 (sonda probe/test_probe_version.py)","gap":"version y contracts.cli de version --json se repiten en health, doctor y check sin validar el formato ni redactar; el doble mete los canarios en claves extra y no en version (CWE-200)","grado":"Minor","id":"H1","origen":["C"],"reclasificado_desde":null,"tareas":["T-29"]},{"correccion":"fix1: comparar contra cada elemento de argv y el stdin en crudo","estado":"pendiente","evidencia":"agent-kits/shared/test_seguridad_transversal_kairos_cliente.py:600 (mutacion M2)","gap":"en Windows el canario no ve la ruta del hogar en argv ni en stdin porque compara contra json.dumps, que duplica las barras; la mutacion que mete el home en argv sigue en verde (CWE-200)","grado":"Minor","id":"H2","origen":["C"],"reclasificado_desde":null,"tareas":["T-29"]},{"correccion":"fix1: espiar tambien io.open y os.open","estado":"pendiente","evidencia":"agent-kits/shared/test_seguridad_transversal_kairos_cliente.py:641-644 (mutacion M3b)","gap":"el espia de ficheros solo cubre builtins.open y Path: leer tokens con io.open u os.open pasa en verde (CWE-522)","grado":"Minor","id":"H3","origen":["C"],"reclasificado_desde":null,"tareas":["T-29"]},{"correccion":"fix1: ruta skills/adversarial-review/scripts/review-lens-select.py con su salida","estado":"pendiente","evidencia":"docs/roadmap/2026-12-16-kairos-cliente/tasks.md:1336","gap":"la Verificacion cita agent-kits/shared/review-lens-select.py, que no existe, y falta la seleccion de lentes pegada","grado":"Minor","id":"H4","origen":["A"],"reclasificado_desde":null,"tareas":["T-29"]}],"id":"R1:T-29","intento":1,"lentes":{"A":"hallazgos","B":"sin-hallazgos","C":"hallazgos","D":"no-aplica"},"registro":"revision","resultado":{"T-29":"limpia"},"seleccion":{"C":{"marcada":true,"motivo":"ronda final de seguridad de toda la delegacion en kairos-mem"},"D":{"marcada":false,"motivo":"sin motivos de rendimiento"},"rango":"d1082dc~1..7188ddd"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Minor | version y contracts.cli de version --json se repiten en health, doctor y check sin validar el formato ni redactar; el doble mete los canarios en claves extra y no en version (CWE-200) (C) | T-29 | pendiente: fix1: validar version y cli con un patron estricto y redactar; canario dentro de version | skills/knowledge-services/backends/kairos.py:343,997 (sonda probe/test_probe_version.py) |
| 2 | Minor | en Windows el canario no ve la ruta del hogar en argv ni en stdin porque compara contra json.dumps, que duplica las barras; la mutacion que mete el home en argv sigue en verde (CWE-200) (C) | T-29 | pendiente: fix1: comparar contra cada elemento de argv y el stdin en crudo | agent-kits/shared/test_seguridad_transversal_kairos_cliente.py:600 (mutacion M2) |
| 3 | Minor | el espia de ficheros solo cubre builtins.open y Path: leer tokens con io.open u os.open pasa en verde (CWE-522) (C) | T-29 | pendiente: fix1: espiar tambien io.open y os.open | agent-kits/shared/test_seguridad_transversal_kairos_cliente.py:641-644 (mutacion M3b) |
| 4 | Minor | la Verificacion cita agent-kits/shared/review-lens-select.py, que no existe, y falta la seleccion de lentes pegada (A) | T-29 | pendiente: fix1: ruta skills/adversarial-review/scripts/review-lens-select.py con su salida | docs/roadmap/2026-12-16-kairos-cliente/tasks.md:1336 |

Selección (`review-lens-select`, `d1082dc~1..7188ddd`): C marcada · D no marcada.
Lentes: A con hallazgos · B sin hallazgos · C con hallazgos · D no aplica. Resultado: 0 Critical, 0 Important, 4 Minor. Por tarea: T-29 limpia.
<!-- fin del registro de revisión -->

## Revisión de dos lentes — intento 2: T-32 - fix1 verificado en recertify, toca y lanzamiento; 1 Important nuevo (se lanza el destino del enlace) y 5 Minor al fix2 (T-32)

**Veredicto del plugin**: gaps (T-32)

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-32"],"hallazgos":[{"correccion":"fix2: clasificar sobre la ruta resuelta pero lanzar la ruta original normalizada cuando su propio nombre clasifica igual y no lleva sufijos de punto, espacio o separador","estado":"pendiente","evidencia":"skills/knowledge-services/backends/kairos.py:143,245,312 (sonda probe/linux_symlink.py en python:3.11-slim)","gap":"se lanza el destino resuelto del enlace y no el enlace: los lanzadores que eligen programa por su nombre de invocacion, como Volta o snap, dejan de funcionar y kairos-mem falla con JSONDecodeError","grado":"Important","id":"H1","origen":["B"],"reclasificado_desde":null,"tareas":["T-32"]},{"correccion":"fix2","estado":"pendiente","evidencia":"skills/knowledge-services/scripts/test_t32_fix1.py:33","gap":"el RED principal del punto 1 pasa con el codigo anterior porque solo exige error y que no se cree pwned; no comprueba la clase del candidato ni el mensaje","grado":"Minor","id":"H2","origen":["A"],"reclasificado_desde":null,"tareas":["T-32"]},{"correccion":"fix2: exigir que el hijo llegue a arrancar","estado":"pendiente","evidencia":"skills/knowledge-services/scripts/test_kairos_mem_deteccion.py:212-213","gap":"las pruebas de muerte del arbol pasan aunque no se lance nada: un mutante con OSError en el lanzador da verde","grado":"Minor","id":"H3","origen":["A"],"reclasificado_desde":null,"tareas":["T-32"]},{"correccion":"fix2: diagnostico propio de ruta no resoluble","estado":"pendiente","evidencia":"skills/knowledge-services/backends/kairos.py:143,210","gap":"si resolve estricto falla con OSError el diagnostico dice que es un shim .cmd y desde el PATH se descarta sin aviso","grado":"Minor","id":"H4","origen":["B"],"reclasificado_desde":null,"tareas":["T-32"]},{"correccion":"fix2: ampliar los caracteres permitidos sin admitir raices, unidades, home ni sintaxis de variable","estado":"pendiente","evidencia":"skills/knowledge-services/scripts/episodic_relations.py:34","gap":"la lista blanca de toca descarta rutas legitimas con corchetes, parentesis, dolar intermedio, acentos o espacios","grado":"Minor","id":"H5","origen":["B"],"reclasificado_desde":null,"tareas":["T-32"]},{"correccion":"fix2: lista blanca, la relacion se descarta si la cita contiene cualquier secuencia con forma de ruta que no sea una ruta del repo admitida","estado":"pendiente","evidencia":"skills/knowledge-services/scripts/episodic_relations.py:24-40,69; skills/knowledge-services/backends/kairos.py:2242","gap":"la cita sigue con lista de formas prohibidas: UNC tras parentesis, ~usuario y unidad sin barra pasan, y una ruta con espacios se redacta solo hasta el espacio (CWE-200); clase abierta","grado":"Minor","id":"H6","origen":["C"],"reclasificado_desde":null,"tareas":["T-32"]}],"id":"R2:T-32","intento":2,"lentes":{"A":"hallazgos","B":"hallazgos","C":"hallazgos","D":"no-aplica"},"registro":"revision","resultado":{"T-32":"con-hallazgos"},"seleccion":{"C":{"marcada":true,"motivo":"lanzamiento de binarios y rutas enviadas al servidor"},"D":{"marcada":false,"motivo":"sin motivos de rendimiento"},"rango":"d6ff279~1..c8b42e7"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Important | se lanza el destino resuelto del enlace y no el enlace: los lanzadores que eligen programa por su nombre de invocacion, como Volta o snap, dejan de funcionar y kairos-mem falla con JSONDecodeError (B) | T-32 | pendiente: fix2: clasificar sobre la ruta resuelta pero lanzar la ruta original normalizada cuando su propio nombre clasifica igual y no lleva sufijos de punto, espacio o separador | skills/knowledge-services/backends/kairos.py:143,245,312 (sonda probe/linux_symlink.py en python:3.11-slim) |
| 2 | Minor | el RED principal del punto 1 pasa con el codigo anterior porque solo exige error y que no se cree pwned; no comprueba la clase del candidato ni el mensaje (A) | T-32 | pendiente: fix2 | skills/knowledge-services/scripts/test_t32_fix1.py:33 |
| 3 | Minor | las pruebas de muerte del arbol pasan aunque no se lance nada: un mutante con OSError en el lanzador da verde (A) | T-32 | pendiente: fix2: exigir que el hijo llegue a arrancar | skills/knowledge-services/scripts/test_kairos_mem_deteccion.py:212-213 |
| 4 | Minor | si resolve estricto falla con OSError el diagnostico dice que es un shim .cmd y desde el PATH se descarta sin aviso (B) | T-32 | pendiente: fix2: diagnostico propio de ruta no resoluble | skills/knowledge-services/backends/kairos.py:143,210 |
| 5 | Minor | la lista blanca de toca descarta rutas legitimas con corchetes, parentesis, dolar intermedio, acentos o espacios (B) | T-32 | pendiente: fix2: ampliar los caracteres permitidos sin admitir raices, unidades, home ni sintaxis de variable | skills/knowledge-services/scripts/episodic_relations.py:34 |
| 6 | Minor | la cita sigue con lista de formas prohibidas: UNC tras parentesis, ~usuario y unidad sin barra pasan, y una ruta con espacios se redacta solo hasta el espacio (CWE-200); clase abierta (C) | T-32 | pendiente: fix2: lista blanca, la relacion se descarta si la cita contiene cualquier secuencia con forma de ruta que no sea una ruta del repo admitida | skills/knowledge-services/scripts/episodic_relations.py:24-40,69; skills/knowledge-services/backends/kairos.py:2242 |

Selección (`review-lens-select`, `d6ff279~1..c8b42e7`): C marcada · D no marcada.
Lentes: A con hallazgos · B con hallazgos · C con hallazgos · D no aplica. Resultado: 0 Critical, 1 Important, 5 Minor. Por tarea: T-32 con hallazgos.
<!-- fin del registro de revisión -->
