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
| Fase 4 — Journal útil (C-02, F1) | 5 | 5 | 100.0% | 0 / 16,8h | 0 / 8,4h | 0 / 2,1h | 0 / 6,02M |
| Fase 5 — Ergonomía del adaptador y relaciones de hitos (C-04, F2) | 6 | 6 | 100.0% | 0 / 26,9h | 0 / 14,4h | 0 / 3,6h | 0 / 10,32M |
| Fase 6 — Delegación en `kairos-mem` y `--status` (C-05, F3) | 2 | 5 | 40.0% | 0 / 9,8h | 0 / 6,3h | 0 / 1,6h | 0 / 4,51M |
| Fase 7 — Llamadas y errores tipados vía `kairos-mem` (C-06, F4) | 3 | 11 | 27.3% | 0 / 15,6h | 0 / 7,8h | 0 / 1,95h | 0 / 5,59M |
| Fase 8 — Cierre transversal (C-07, parte final) | 2 | 6 | 33.3% | 0 / 13,6h | 0 / 8,7h | 0 / 2,18h | 0 / 6,24M |
| Fase 9 — Validación contra `kairos-mem` v1.0.0 publicado (C-08, externa) | 0 | 1 | 0% | 0 / 4,8h | 0 / 3h | 0 / 0,75h | 0 / 2,15M |
| **TOTAL** | **24** | **41** | **58.5%** | **0 / 113h** | **0 / 62,7h** | **0 / 15,7h** | **0 / 44,94M** |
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

**Evidencia archivada**: [execution-history.md](execution-history.md).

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

**Evidencia archivada**: [execution-history.md](execution-history.md).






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

**Evidencia archivada**: [execution-history.md](execution-history.md).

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

**Evidencia archivada**: [execution-history.md](execution-history.md).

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
- **Cerrada**: 2026-12-18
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

**Evidencia archivada**: [execution-history.md](execution-history.md).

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

**Evidencia archivada**: [execution-history.md](execution-history.md).

**Evidencia fix1 (2026-12-17)** — RED `98a2e32`, GREEN `5f83867`: la huella del aprobado que el adaptador compara con su recibo ignora CRLF y BOM (B2 de T-06): `test_una_entrada_con_recibo_se_publica_con_cualquier_final_de_linea_sin_avisar[crlf|lf]` → `2 passed`; el aviso de «sin recibo válido» ya no manda a `recertify` por una simple diferencia de final de línea.

**Notas**: sin notas.

---


RED: `skills/knowledge-services/scripts/test_knowledge_sync_aviso_recertify.py` falló con AssertionError: 'knowledge-curation.py recertify antigua' not in stderr (1 failed, 4 passed) · 2026-12-16.


RED: `skills/knowledge-services/scripts/test_knowledge_sync_aviso_recertify.py (fix1)` falló con AssertionError: 'sin recibo válido' con un aprobado CRLF y recibo valido (1 failed) · 2026-12-17.

## Fase 4 — Journal útil (C-02, F1)

**Estado**: completado · **Estimado**: 8,4h IA · **Real**: — · **Coste est.**: 48 € · **Tokens est.**: 6,02M · **Lentes**: A + B

> Empieza por la investigación con evidencia; si no hay marca fiable, se decide con el usuario antes de filtrar.

### T-08 — Investigación: qué marca del payload distingue subagente, petición interna y turno sin cambios

- **Descripción**: Averiguar con evidencia qué campo del payload de `SessionEnd`/`UserPromptSubmit` (y `SessionStart`) distingue a un subagente, una petición interna de la app y una sesión de un turno sin cambios, en Claude Code y, si hay muestra, Codex y OpenCode. Fuentes: la documentación oficial de hooks de cada runtime (Context7) y muestras reales redactadas de las sesiones locales. Resultado: informe con la marca, la muestra redactada y la fuente. Si no hay marca fiable para algún caso, se detiene aquí y se decide con el usuario antes de T-09.
- **Estado**: completado
- **Cerrada**: 2026-12-21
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
- [x] Extraer muestras de payload reales y redactarlas — 15 capturas en `fixtures/journal_payloads/claude_real_*.json`
- [x] Redactar el informe y la tabla caso → marca → fuente
- [x] Si falta una marca, avisar al orquestador y pedir decisión al usuario

T-08 · 2026-12-21 · Tres sesiones limpias con `claude -p` 2.1.353 confirman `agent_id`/`agent_type` en SubagentStop. 15 payloads redactados y 8 documentales.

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
- **Estado**: completado
- **Cerrada**: 2026-12-21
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
- [x] [GWT] CA-05 — Dado un payload de subagente, de petición interna de la app o de una sesión de un turno sin cambios en el repo, Cuando termina la sesión, Entonces `journal.py` no crea entrada. — `test_journal_filtro_de_sesiones.py:72,110,123` (filtro parcial aprobado)
- [x] [GWT] Sesión no distinguible — Dado un payload sin marca fiable, Cuando termina la sesión, Entonces se conserva y se registra el motivo. — `test_journal_filtro_de_sesiones.py:175,216`
- [x] El filtro no añade llamadas de red y los tests de plazo de `SessionEnd` siguen en verde. — `test_la_captura_y_el_cierre_no_lanzan_git_ni_abren_red` y `test_journal_io_deadline.py` (10 passed)

**Subtareas**
- [x] RED: un test por caso con payload redactado de T-08 — `test_journal_filtro_de_sesiones.py` · 3 RED en `b5deb96` y control positivo verde
- [x] Predicado de filtro en `journal.py` — `85a481e` y `test_journal_filtro_de_sesiones.py:110,143,164`
- [x] Registro del motivo de conservar — `test_journal_filtro_de_sesiones.py:175,216` (avisos persistidos)
- [x] Regenerar interop — `python scripts/export-interop.py --check` (86 ficheros al día)

T-09 · 2026-12-21 · En `b5deb96` se encoló SubagentStop y se crearon entradas sin cambios y sin turnos (app documental). Con nota.txt se conserva. Los cuatro pasan en `3fcb8ec` con estas pruebas.

**Evidencia archivada**: [execution-history.md](execution-history.md).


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
- **Estado**: completado
- **Cerrada**: 2026-12-21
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
- [x] [GWT] CA-06 — Dado una sesión sin iniciativa y con cambios, Cuando se escribe la entrada con resumen determinista, Entonces el resumen es «Sesión sin iniciativa: N turnos, ficheros tocados…» y no contiene texto literal del turno. — `test_journal_resumen_sin_cita.py:28,43,95`

**Subtareas**
- [x] RED: resumen con un turno de texto distintivo — `533ea2c` y `test_el_resumen_nunca_contiene_texto_literal_del_turno`
- [x] Plantilla del resumen — `f000560` y `test_una_sesion_sin_iniciativa_y_con_cambios_se_resume_con_turnos_y_ficheros`
- [x] Comprobar que `<private>` sigue excluyendo el turno — `test_un_turno_privado_no_aporta_ni_turnos_ni_texto_al_resumen`

**Evidencia archivada**: [execution-history.md](execution-history.md).

**Evidencia fix1 (2026-12-17)** — `docs/observability.md` y `docs/en/observability.md` ya no dicen que el resumen lleva «la primera decisión»: describen el resumen actual (recuentos y ficheros, nunca una cita del turno). Commit `f78de9e`.

**Notas**: sin notas.


RED: `agent-kits/shared/test_journal_resumen_sin_cita.py` falló con AssertionError: el resumen cita la decision del turno y dice Sesion sobre n/a (10 failed) · 2026-12-17.

### T-11 — Listado de candidatas del journal en solo lectura

- **Descripción**: `journal.py depurar` lista las candidatas y no borra nunca. El borrado lo hace `kairos-mem`.
- **Changelog**: `journal.py depurar` lista las candidatas sin borrarlas y deja el borrado en manos de `kairos-mem`.
- **Estado**: completado
- **Cerrada**: 2026-12-21
- **Tiempo humano**: est. 3h · real —
- **Tiempo IA (ejec.)**: est. 1,5h · real —
- **Supervisión**: est. 0,38h (≈25 % IA) · real —
- **Previsión IA**: 989k in / 86k out tok · 8,5 €
- **Dependencias**: T-09
- **Tipo**: hooks
- **Archivos**: `agent-kits/shared/journal.py`, `agent-kits/shared/test_journal_depuracion.py`, `docs/observability.md`, `docs/en/observability.md`
- **Cubre (tests)**: `agent-kits/shared/test_journal_depuracion.py`
- **Verificación**:
  - `python -m pytest -q agent-kits/shared/test_journal_depuracion.py` → todos en verde. La CLI rechaza `--apply` sin modificar el journal.

**Criterios de aceptación**
- [x] [GWT] CA-07 — Dado un journal con entradas basura previas, Cuando se ejecuta el comando de depuración, Entonces lista las candidatas, no borra nada sin confirmación o `--apply`, y conserva las entradas con resumen real. — Ampliado por decisión del usuario (2026-12-21, «Quitar --apply»): `depurar` lista las candidatas y no borra nunca; el borrado lo hace `kairos-mem`.

**Subtareas**
- [x] RED: depuración en seco y con `--apply` — con la decisión «Quitar --apply», el RED comprueba que la CLI rechaza `--apply` sin borrar (`756aeeb`).
- [x] Subcomando y salida
- [x] Documentar en `observability.md` (EN y ES)

Decisión del usuario (2026-12-21): «Quitar --apply»

**Evidencia archivada**: [execution-history.md](execution-history.md).


**Evidencia fix2 (2026-12-17)** — RED `18a2889`, GREEN `6dddfab`:
- H1 (Important): `depurar` ya no lee `sesion.captura`; `_es_basura` decide con lo que lleva escrito la entrada y descarta cualquier entrada con una viñeta «conservada: …» en `## Avisos` (`MARCA_CONSERVADA`, la misma constante con la que `_motivo_de_descarte` la escribe). Se sustituye la prueba que conservaba todo con la captura apagada por cinco que fijan la conducta nueva (entrada conservada + captura reactivada, resultado igual con `false`/`true`/ausente, marca en cualquier posición y con cualquier motivo, entrada sin marca sí se depura).
- H3: `docs/observability.md` y `docs/en/observability.md` recogen que `depurar` no toca el formato anterior ni lo conservado por duda y que decide con la propia entrada.
- `python -m pytest -q agent-kits/shared/test_journal_depuracion.py` → verde (con `test_journal_filtro_de_sesiones.py`: `46 passed`).

**Notas**: sin notas.


RED: `agent-kits/shared/test_journal_depuracion.py` falló con journal.py: error: argument cmd: invalid choice: 'depurar' · 2026-12-17.


RED: `agent-kits/shared/test_journal_depuracion.py (fix1)` falló con AssertionError: depurar --apply borra una entrada del formato anterior sin turnos ni resumen_por (4 failed) · 2026-12-17.


RED: `agent-kits/shared/test_journal_depuracion.py` falló con 7 failed (depurar borra una entrada conservada con la captura apagada al reactivarla y decide con la configuración de ahora) · 2026-12-17.
RED: `agent-kits/shared/test_journal_depuracion.py` falló con 3 failed, 15 passed in 36.55s (CLI --apply borra candidatas y devuelve 0 != 2, depurar(apply=True) DID NOT RAISE TypeError y el texto sigue sugiriendo --apply) · 2026-12-21.
GREEN (2026-12-21) · `test_journal_depuracion.py` → 18 passed. La CLI rechaza `--apply` (rc 2), Python rechaza `apply` y el journal queda intacto. El texto atribuye el borrado a `kairos-mem`.

### T-12 — `/setup` explica `sesion.resumen: true`

- **Descripción**: `/setup` explica qué hace `sesion.resumen: true`, que requiere `ANTHROPIC_API_KEY` y `claude` en el PATH, y que por defecto está apagado.
- **Changelog**: `/setup` explica la opción de resumen por IA del journal y lo que necesita.
- **Estado**: completado
- **Cerrada**: 2026-12-21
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
- [x] `/setup` explica `sesion.resumen: true` (qué hace, `ANTHROPIC_API_KEY`, `claude` en el PATH). — `04b2a2b` y comprobación de `commands/setup.md:37`

**Subtareas**
- [x] Redactar el párrafo en `/setup` — `04b2a2b` (`commands/setup.md:37`)
- [x] Regenerar interop — `04b2a2b` y `python scripts/export-interop.py --check` (86 ficheros al día)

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

**Evidencia archivada**: [execution-history.md](execution-history.md).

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

**Evidencia archivada**: [execution-history.md](execution-history.md).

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

**Evidencia archivada**: [execution-history.md](execution-history.md).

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
- **Cerrada**: 2026-12-17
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
- **Cerrada**: 2026-12-17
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
- **Cerrada**: 2026-12-17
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

**Evidencia archivada**: [execution-history.md](execution-history.md).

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

**Evidencia archivada**: [execution-history.md](execution-history.md).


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

**Estado**: completado · **Estimado**: 7,8h IA · **Real**: — · **Coste est.**: 44 € · **Tokens est.**: 5,59M · **Lentes**: A + B + **C** (obligatoria: tokens y credenciales)

> El adaptador `kairos` llama solo con `kairos-mem call` y traduce sus errores tipados. La retirada de lo duplicado (T-38) y la captura de sesiones (T-37) pasan a `memoria-proveedor` (reparto de la memoria, 2026-12-17); `mcp-client.py` se queda porque lo usan otros backends.

### T-22 — Módulo OAuth: descubrimiento RFC 9728/8414 y `resource` validado (RFC 8707)

- **Descripción**: Módulo nuevo `oauth-client.py` (solo stdlib) con descubrimiento del recurso protegido (RFC 9728) y del servidor de autorización (RFC 8414), y validación de que el `resource` coincide con el host configurado. Servidor de autorización falso para tests basado solo en lo que piden los RFC. Los hooks no lo importan.
- **Changelog**: El cliente descubre el servidor de autorización de Kairos y comprueba que el recurso es el host configurado.
- **Estado**: cancelado
- **Cerrada**: 2026-12-17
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
- **Cerrada**: 2026-12-17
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
- **Cerrada**: 2026-12-17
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
- **Cerrada**: 2026-12-17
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

**Evidencia archivada**: [execution-history.md](execution-history.md).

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
- **Cerrada**: 2026-12-17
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
- **Cerrada**: 2026-12-17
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
- **Estado**: completado
- **Cerrada**: 2026-12-17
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
- [x] Lente C sin Critical/Important abiertos. — intento 2 limpio (`d7b1231`).

**Subtareas**
- [x] Enganchar los flujos de `kairos-mem` al canario
- [x] Lente C de contexto fresco — intentos 1 (`c10161e`) y 2 (`d7b1231`).
- [x] Corregir Critical/Important — no hubo ninguno; los Minor se corrigieron en el fix1.

**Evidencia archivada**: [execution-history.md](execution-history.md).

**Evidencia fix1 (2026-12-17)** — RED `a599329`, GREEN `abb660a`:
- `version` y `contracts.cli`/`contracts.memory` de `version --json` se validan con un patrón estricto (versión numérica con sufijo corto; contratos de 1 a 3 dígitos) antes de mostrarse. Si no casan: error «contrato de CLI no válido» sin repetir el valor, y la salud, `/doctor` y `--check` dicen «versión no válida». El canario va dentro de `version` y de `contracts` (flujo `mem-version-con-canario`, y en `/doctor` y `--check`).
- El canario compara contra cada elemento de `argv` y contra el stdin en crudo (`_comprobar_llamadas`), no contra `json.dumps`. Con la mutación «meter `--home str(Path.home())` en argv» y con un secreto en el stdin, la comprobación se pone en rojo (test propio).
- El espía de ficheros cubre `open`, `io.open`, `os.open` y los métodos de `Path`; con la mutación de leer `tokens/` por cada una de esas vías se pone en rojo (test parametrizado).
- Verificación corregida: `python skills/adversarial-review/scripts/review-lens-select.py --help` → exit 0; salida: `usage: review-lens-select.py [-h] [--base BASE] [--files [FILES ...]] [--json] [--root ROOT]` con `--base`, `--files`, `--json` y `--root`.
- `scope-check --base 4db7149` → exit 0 (`sin fuera de alcance`).

- Suites: Windows, `test_t32_fix*.py`, `test_kairos_lanzamiento_seguro_y_relaciones.py`, `test_kairos_mem_*.py`, `test_caducidad_credencial_aviso.py`, `test_episodic_relaciones.py` y `test_kairos_hechos_desde_relaciones.py` → `268 passed, 4 skipped`; seguridad (canario, mutaciones, espía, flujos de `kairos-mem`) → `70 passed`. En `python:3.11-slim` (Linux) la pasada completa de `skills/knowledge-services/scripts`, curación, seguridad y `/doctor` da 65 fallos de entorno del contenedor, y el CONJUNTO de fallos es idéntico en el árbol anterior (`4db7149`) y en este: ninguno es nuevo. Curación y curador en Linux → `211 passed`.

**Cierre de la revisión (2026-12-17):** Lente C de contexto fresco hecha en el intento 1 (`c10161e`: 0 Critical ni Important, 4 Minor corregidos en el fix1) y en el intento 2 (`d7b1231`: limpio, 1 Minor a deuda de T-32, resuelto en el fix3 de T-32: el canario compara contra los valores decodificados de cada campo, no contra `json.dumps`, y así salió y se corrigió que `/doctor` repetía el hogar). No hubo Critical ni Important que corregir.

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

**Evidencia archivada**: [execution-history.md](execution-history.md).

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
- **Cerrada**: 2026-12-17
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
- **Cerrada**: 2026-12-17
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

**Estado**: en-progreso · **Estimado**: 8,7h IA · **Real**: — · **Coste est.**: 49,4 € · **Tokens est.**: 6,24M · **Lentes**: A + B

> Documentación, CHANGELOG, interop, réplica Linux y mantenimiento del ciclo: la parte de C-07 que la evaluación reparte al cierre. La migración a la v5.0.0 y el marketplace pasan a `memoria-proveedor`.

### T-30 — Documentación, CHANGELOG EN/ES e interop de la iniciativa

- **Descripción**: Documentar lo que entrega esta iniciativa (diagnóstico del cliente MCP, filtro y depuración del journal, `recertify`, hitos con relaciones, detección y llamadas por `kairos-mem` y `--status`) con su espejo EN, entradas de `[Unreleased]`/`[Sin publicar]` desde el ledger (skill `changelog-sync`) y regenerar interop. Se mide la huella de contexto por si `/setup` creció. El CHANGELOG describe solo lo ya hecho aquí. La v5.0.0, la guía de migración y la retirada del transporte son de la iniciativa `memoria-proveedor` (absorbió T-38, T-39 y T-40); aquí solo se cita el reparto de la memoria del 2026-12-17 y la dependencia de `kairos-mem` (contrato CLI v1 y de memoria v1).
- **Changelog**: Documentación y CHANGELOG al día con el cliente Kairos, y los tres runtimes regenerados.
- **Estado**: completado
- **Cerrada**: 2026-12-18
- **Tiempo humano**: est. 3,27h · real —
- **Tiempo IA (ejec.)**: est. 2,1h · real —
- **Supervisión**: est. 0,53h (≈25 % IA) · real —
- **Previsión IA**: 1,39M in / 120k out tok · 11,9 €
- **Dependencias**: T-29
- **Tipo**: docs
- **Archivos**: `CHANGELOG.md`, `CHANGELOG.es.md`, `docs/CUSTOMIZATION.md`, `docs/FLOWS.md`, `docs/en/FLOWS.md`, `docs/TOKEN-EFFICIENCY.md`, `docs/en/TOKEN-EFFICIENCY.md`, `docs/agents/CONTRACTS.md`, `interop/**` (regenerado: `commands/` o `hooks/` tocados), `docs/README.md`, `docs/en/README.md`
- **Cubre (tests)**: —
- **Verificación**:
  - `python scripts/export-interop.py --check` → exit 0
  - `python scripts/lint_plugin.py` → 0 errores
  - `python -m pytest -q agent-kits/shared/test_context_footprint.py agent-kits/shared/test_source_snapshot.py tests/test_skill_size.py` → en verde

**Criterios de aceptación**
- [x] Las piezas nuevas sirven a Claude Code, Codex y OpenCode; `export-interop.py --check` en verde. — no hay piezas nuevas de `agents/`, `commands/` ni `hooks/` en este cambio; `--check` en verde.
- [x] `test_nucleo_sin_backend_concreto.py` sigue en verde: el núcleo no nombra Kairos.
- [x] CHANGELOG EN y ES con sus entradas y la doc bilingüe actualizada.

**Subtareas**
- [x] Docs y espejos EN
- [x] `changelog-sync` — no aplica con el ledger abierto: entradas escritas a mano con el mismo formato
- [x] Regenerar interop
- [x] Tests de huella y tamaño

**Evidencia (2026-12-17)** — TDD n/a: es documentación, sin comportamiento que un test pueda poner en rojo; las puertas son las comprobaciones de abajo.
- `changelog-sync` no aplica todavía: solo trabaja con ledgers cerrados y este sigue abierto (`--check` → «sin entradas pendientes»). Las entradas se escribieron a mano, con su formato (una o dos frases, sin truncar), en `[Unreleased]` y `[Sin publicar]` de los dos CHANGELOG, sin abrir sección de versión. Cubren: cliente MCP (User-Agent y errores), `recertify`, filtro y depuración del journal (con su limitación conocida y aceptada), `/setup` y `--check`, hitos con relaciones, detección y llamadas por `kairos-mem` (con el reparto: captura de sesiones, journal y memoria episódica pasan a `kairos-mem` en `memoria-proveedor`, y el camino con claves `mp_` sigue hasta entonces), `--status` y las pruebas de no-fuga.
- Docs: fila de `knowledge-services` de `docs/README.md` y de su espejo `docs/en/README.md`, en el mismo cambio, con la detección por `kairos-mem` y el reparto de la memoria. La guía `docs/guides/memory.md` (fuente del manual operativo en PDF) no se toca: el PDF se regeneraría con otro paso y `check-handbook.py` fallaba con `source_changed:docs/guides/memory.md` en la réplica de CI; el detalle de `kairos-mem` vive en `skills/knowledge-services/references/kairos.md`. `docs/CUSTOMIZATION.md`, `docs/FLOWS.md` y sus espejos, `docs/TOKEN-EFFICIENCY.md` y `docs/agents/CONTRACTS.md` no cambian: no hay flujo nuevo ni cambio de la disciplina de contexto, y la memoria ya vive en esa guía.
- `python scripts/lint_plugin.py` → 0 errores y 0 avisos (sin rutas citadas inexistentes ni avisos nuevos); `python evals/check.py` → 0 errores; `python scripts/export-interop.py --check` → `86 ficheros al día` (no se tocaron agentes, comandos ni hooks: no hay nada que regenerar); `python scripts/release.py --check` → coherente en 4.1.0.
- Pruebas: `test_context_footprint.py`, `test_source_snapshot.py`, `tests/test_skill_size.py`, `test_docs_alignment_with_code_and_shipped_paths.py`, `test_docs_pending_marker_is_scoped_to_project_docs.py`, `test_doctor_notes_in_docs.py`, `test_changelog_sync.py` y `test_nucleo_sin_backend_concreto.py` → `192 passed, 1 skipped`.


**Notas**: Replanificada el 2026-12-17: absorbe la parte de T-39 que solo concierne a `kairos-cliente` (el CHANGELOG de lo ya hecho); sin cambio de presupuesto.

**Evidencia fix1 (2026-12-18):** las rutas de la Verificación apuntaban a `tests/`, pero `test_context_footprint.py` y `test_source_snapshot.py` viven en `agent-kits/shared/`. Corregida: `python -m pytest -q agent-kits/shared/test_context_footprint.py agent-kits/shared/test_source_snapshot.py tests/test_skill_size.py` → `84 passed, 1 skipped`.

### T-31 — Réplica de `ci.yml` en Linux y puerta final de suites

- **Descripción**: Replicar `ci.yml` en `python:3.11-slim` (normalizando CRLF con `git -c core.autocrlf=false archive`) y correr linter, evals y suites. Ningún rojo «de siempre» se acepta: se investiga y se arregla. El mismo método se aplica al cierre de cada fase.
- **Changelog**: La iniciativa pasa la integración continua en Linux antes de publicarse.
- **Estado**: completado
- **Cerrada**: 2026-12-21
- **Tiempo humano**: est. 1,87h · real —
- **Tiempo IA (ejec.)**: est. 1,2h · real —
- **Supervisión**: est. 0,3h (≈25 % IA) · real —
- **Previsión IA**: 792k in / 69k out tok · 6,8 €
- **Dependencias**: T-30
- **Tipo**: test
- **Archivos**: `agent-kits/shared/test_seguridad_transversal_kairos_cliente.py`, `tests/`, `evals/`, `scripts/`, `agent-kits/shared/fixtures/redaction-cases-copy.json`, `agent-kits/shared/fixtures/redaction-server-copy.json`, `agent-kits/shared/test_redact_para.py`, `agent-kits/shared/test_ledger_write_hitos.py`, `docs/guides/memory.md`, `docs/en/guides/memory.md`, `tests/test_suite_evidence.py`, `agent-kits/shared/redact.py`, `agent-kits/shared/fixtures/privacy-oracle-copy.py`, `agent-kits/shared/fixtures/privacy-client-copy.mjs`, `agent-kits/shared/ledger-write.py`, `agent-kits/shared/test_ledger_write_cancelacion.py`, `agent-kits/shared/test_redact_cabecera_sensible_anidada.py`, `agent-kits/shared/redact_comprobador.py`, `agent-kits/shared/test_redact_propiedad.py`, `agent-kits/shared/test_redact_cierre_de_clase.py`, `agent-kits/shared/fixtures/redact-referencia-66f4c31.py`, `agent-kits/shared/fixtures/redact-referencia-66f4c31.json`, `agent-kits/shared/test_redact_cobertura_xml_y_cabeceras_reabiertas.py`, `agent-kits/shared/redact.py`, `tests/codex-plugin-state.test.mjs` (sondeo del descendiente tras el timeout)
- **Cubre (tests)**: —
- **Verificación**:
  - `python scripts/lint_plugin.py && python evals/check.py` → 0 errores y evals en verde
  - `python -m pytest -q tests agent-kits skills` → mismo conjunto de fallos previos de Windows o menos; cero rojos en Linux

**Criterios de aceptación**
- [x] Réplica de `ci.yml` en Linux en verde. — `dca0ded` en `t23m:ci` desde `git bundle`: pytest 19844 passed/0 failed, serie 105, node 683/0, lint 0, evals 0, interop 86, bench, sintaxis, JSON y release --check en verde.
- [x] Copias `.MANUAL-COPY` al día. — ci, headless y release idénticos a `.github/workflows`; `test_ci_manual_copy.py` 13 passed.

**Subtareas**
- [x] Réplica en contenedor
- [x] Investigar cualquier rojo — 1.ª réplica (`8c44b66`): `curl` de la copia vendorizada en `test_knowledge_services` y un docstring con backend retirado → `135c488`; 2.ª: carrera del test de plazo de Codex en node (6/6 aislado) → `dca0ded`.
- [x] Comparar conjuntos, no cuentas, con los fallos conocidos de Windows — suite completa en Windows (`dca0ded`): 8 FAILED; aislados, 7 pasan (carga, 1 h 16 min) y 1 era propio de la rama (test del bloqueo del journal con la caché de T-09 caliente en el mismo proceso; producto correcto con caché fría) → test corregido; conjunto final de fallos persistentes de Windows: vacío.

- **Notas** (completo en `2558d86:<ledger>`): `Archivos` ampliado (2026-12-17, a peticion del coordinador) con los ficheros del corpus de redaccion de Kairos; el corpus vendorizado sigue al commit de su rama de identidad, con su hash junto a la copia y en el test.
- **Decision de redaccion (2026-12-17, coordinador)**: el gap de los 32 casos del corpus `9881e52` se resuelve en el CLIENTE: journal local, outbox y dead-letter guardan el texto antes de llegar a Kairos. RED `1db2eec`, GREEN `cb6f68e`; completo en `2558d86`.
- **Los 52 casos de sobre-redacción** de `deb9f62` se justifican en la lista cerrada (38 en `25aa40a`, detalle en `2558d86`).
- **Decision de vendorizar el comprobador (2026-12-18, a revisar)**: `redact_comprobador.py` copia byte a byte el comprobador del servidor (sha256 fijado) como red de seguridad y, desde el intento 5, como regla sobre la entrada original. GREEN `13db8f5`; completo en `2558d86`.
- **Replica de CI (2026-12-17)**: `docs/guides/memory.md` y su espejo EN quedan como estaban (el manual PDF depende de esa guia: `check-handbook` fallo con `source_changed`); `test_ledger_write_hitos` reintenta el exit 4 documentado. Completo en `2558d86`.

- RED → GREEN (17–18 dic., detalle en `2558d86`): corpus `1de5378` → `e3552b8`, `1db2eec` → `cb6f68e`. Canceladas `1d35443` → `842a2eb`.
- Cabeceras y corpus, RED → GREEN: `8cd5c4e` y `cda630f` → `28247c1`, `fcc3654` → `4308e4f`. Propiedad v2 `2f94aa1` → `13db8f5` y `2558d86`.
- XML lineal y cabeceras `814d80c` → `4a495b4`. Cierre por crecimiento sobre el tope `1686fa8` → `395c013`.
- Intento 5, RED `ad6af66` → GREEN `4f30530`. Comprobación original, propiedad (c), XML sin corte y caché de comillas. 2809 passed, rc 0.

RED: `test_redact_para.py::test_previa_*`, copias y `test_redact_propiedad.py::test_el_corpus_v2_trae_*` fallaron con 15 failed en 143,10 s · 2026-12-21. Claves y argv sin excepción, nodos 4,25 s CPU, profundidad tardía, texto_excede envuelto, dos campos rechazados, red 77,344 s CPU, _auth visible y corpus de 1002 en vez de 1241.

- **Ciclo 3 (2026-12-21)**. RED `04fd6a3`. Kairos admite sobre-redacción. En `deb9f62` hay 1170 salidas conformes, 5 errores previstos, 14 cierres por bloque abierto y 52 sobre-redacciones (14 nuevas). Se corrigieron 19 casos con fragmentos visibles. En 21 payloads hay 4 salidas, 2 rechazos previstos y 15 cierres por bloque abierto.
- **Archivos ampliados**. El test transversal distingue dos literales OAuth del detector HTTP, con SHA fijado y control de imports.

- **GREEN de redacción** `1a630a3`. Clave y argv → bloque_privado, topes antes de escanear (4,25 → <0,01 s CPU), texto_excede intacto, 2 × 619k aceptados, XML → redaccion_inestable (77,344 → 7,859 s CPU), _auth oculto en los cuatro tipos. 15/15 verdes.
- Redacción (a/b/c) y egreso 2563 passed. Total -n 4 rc 1 con 3442 passed, 5 skipped, 289 failed y 111 errors en transversal y knowledge-services (WinError 5 en ACL, entre otros). Temporales con ACL heredada. Ledger 0 incoherencias, alcance 9/9, lint e interop rc 0. Puerta integral pendiente.

RED: tests de marcadores contiguos, tupla secreta, fuzz (c) contiguo, exencion por sha y test_la_lista_de_excepciones (ciclo 3, 2026-12-21) → 8 failed, rc 1. Cuatro fusiones y fuzz con redaccion_inestable, tupla sin rechazo, copia incluida y 53 excepciones en vez de 52.
- **Fix1 del ciclo 3** (RED `11bdd97`, revisión `737518d`). El corte compara el texto completo. Convergen las cuatro fusiones y el fuzz (c). XML de 978930 caracteres, 90000 atributos → redaccion_inestable en 5,344 s CPU (<15).
- Consola: solo se exime la ruta del comprobador con SHA-256 LF fijado. El mutante vuelve al control. Tuplas normalizadas antes del escaneo → bloque_privado.
- Corregidos los SHA del ciclo 3 y el recuento de PowerShell (1170 conformes, 52 sobre-redacciones). Regresiones y coste: 9 passed, rc 0.
- Fix1 sobre `11bdd97`: pytest -n 4 → 3491 passed, 27 failed (rc 1). 24 de transversal por icacls y 3 de captura nativa por spawn EPERM (consola aislada 794 passed, 3 failed). Lint 0 errores/avisos, interop 86 al día, evals 235 casos, ledger 0 incoherencias y alcance 7/7 sobre `737518d`. Puerta integral pendiente.
- CI (2026-12-21). Dos rojos de Linux corregidos en tests (solo curl en redact_comprobador.py, mutante socket y docstring de proyeccion). Windows 3.13 con permisos temporales ajustados para pytest, 97 passed en los tres ficheros y lint_plugin sin errores ni avisos (rc 0 ambos). Pendiente repetir Linux.
- Node (2026-12-21, Windows). `node --test tests/codex-plugin-state.test.mjs` rc 1 en 3/3 por `spawn EPERM` antes de cargar el fichero. Sintaxis y 4 casos simulados de sondeo OK. Pendiente ejecución nativa.
- Journal Windows (2026-12-21, permisos temporales ajustados). RED: entry-read materializaba 1. GREEN: el test simula un hook nuevo y verifica el reintento. Con caché caliente se materializa el sobre y el índice conserva ambas sesiones. Journal 21 passed y nombres 172 passed.

### T-32 — Mantenimiento del ciclo: ledger, instalador y archivo de evidencia

- **Descripción**: Vigilar el tamaño del ledger (aviso de `ledger-lint.py` cerca de 256 KiB → `ledger-archive.py --apply`), probar el instalador multi-proveedor con las piezas nuevas (junctions en Windows) y archivar la evidencia de las fases cerradas.
- **Estado**: en-revision
- **Tiempo humano**: est. 4,67h · real —
- **Tiempo IA (ejec.)**: est. 3h · real —
- **Supervisión**: est. 0,75h (≈25 % IA) · real —
- **Previsión IA**: 1,98M in / 172k out tok · 17 €
- **Dependencias**: T-30
- **Tipo**: devops
- **Archivos**: `docs/roadmap/2026-12-16-kairos-cliente/tasks.md`, `install/`, `tests/`, `skills/knowledge-services/scripts/episodic_relations.py`, `skills/knowledge-services/backends/kairos.py`, `skills/knowledge-services/scripts/test_kairos_lanzamiento_seguro_y_relaciones.py`, `skills/knowledge-services/scripts/test_nucleo_sin_backend_concreto.py`, `skills/knowledge-services/scripts/test_kairos_recibo_con_huella_cruda.py`, `agent-kits/shared/knowledge-curation.py`, `agent-kits/shared/knowledge-curation-rules.py`, `agent-kits/knowledge-curator/curator-gate.py`, `agent-kits/shared/test_knowledge_curation_recertify_texto_y_separadores.py`, `skills/knowledge-services/scripts/test_kairos_entrega_documental.py`, `skills/knowledge-services/scripts/test_kairos_ruta_resuelta_y_toca_por_lista_blanca.py`, `skills/knowledge-services/scripts/episodic_relations.py`, `skills/knowledge-services/scripts/test_kairos_enlaces_diagnosticos_y_cita_fail_closed.py`, `skills/knowledge-services/scripts/test_kairos_ventana_hogar_y_doctor.py`, `agent-kits/shared/test_knowledge_curation_recertify_t32.py`, `skills/knowledge-services/scripts/test_deuda_t32.py`, `skills/knowledge-services/scripts/test_deuda_t32_recibos.py`, `skills/knowledge-services/scripts/test_t32_fix1.py`, `skills/knowledge-services/scripts/test_t32_fix2.py`, `skills/knowledge-services/scripts/test_t32_fix3.py`, `agent-kits/shared/test_doctor.py`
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

- Evidencia superada, RED → GREEN (`66e8a88`): lanzamiento `de75e50` → `ac9e07a`, recertificación `9c9e63e` → `229e2be`.

- **Archivado del ledger:** `ledger-archive.py` dice «nada que archivar» con tareas sin cerrar; se hace al cerrar la iniciativa (paso de T-31 o del cierre), por decisión del coordinador. El criterio de tamaño queda diferido hasta entonces.

- Fix1–4, RED → GREEN (`66e8a88`): `d6ff279` → `c8b42e7`, `a599329` → `abb660a`, `aef1cd1` → `643f4b7`, `1240727` → `26c2caf`.

**Renombrados (2026-12-17):** los seis ficheros de prueba de T-32 cuyo nombre contaba su historia pasaron a nombres por conducta (`test_kairos_*` y `test_knowledge_curation_recertify_texto_y_separadores.py`) porque `test_test_names_by_behaviour.py` falla con nombres como `t32` o `fix`; los nombres antiguos quedan en `Archivos` solo para que `scope-check` reconozca las bajas.

**Notas**: 2,5 h reservadas por la evaluación (retro de kairos-memory: ledger, instalador por junctions).
- RED: pruebas de lanzamiento, recertificación, rutas, enlaces, ventana y panel (41/7/33/33/8/6 fallos y scope_mismatch). Detalles en `11bdd97` L1616–1636. Fix5 `8cd5c4e` → `28247c1`.

**Evidencia fix6 (2026-12-18):** el test del panel afirma ahora `consumido['status'] == 'accepted'` en vez de `!= 'scope_mismatch'` (pasa; `test_doctor.py` en las suites de T-31, `2284 passed, 38 skipped`). El Minor de `scope_key` sin sal no se toca: `doctor` es de solo lectura y no puede guardar una sal; queda como deuda registrada por el coordinador.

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

### T-41 — Sin captura de sesión duplicada cuando está kairos-mem

- **Descripción**: Delegar turnos, cierre, reinyección y episodios de sesión al detectar `kairos-mem`. Conservar la conducta local cuando falta y mantener el conocimiento curado, los hitos y sus relaciones en custom-agents.
- **Changelog**: Con kairos-mem instalado, las sesiones dejan de duplicarse cuando este confirma a tiempo que las capturó; si no contesta, se conservan. /doctor indica quién captura.
- **Estado**: en-progreso
- **Tiempo humano**: est. 3,8h · real —
- **Tiempo IA (ejec.)**: est. 2,4h · real —
- **Supervisión**: est. 0,6h (≈25 % IA) · real —
- **Previsión IA**: 1,58M in / 137k out tok · 13,6 €
- **Dependencias**: T-35, T-36, T-26
- **Tipo**: backend
- **Archivos**: `agent-kits/shared/test_captura_delegada_en_kairos_mem.py`, `agent-kits/shared/journal-prompt.py`, `agent-kits/shared/journal-capture.py`, `hooks/session-context.py`, `skills/knowledge-services/backends/kairos.py`, `conftest.py`, `agent-kits/shared/doctor.py`, `docs/roadmap/2026-12-16-kairos-cliente/improvement-plan.md`, `agent-kits/shared/kairos-presencia.py` (renombrado), `agent-kits/shared/captura-delegada.py`, `skills/knowledge-services/backends/proveedores-sesion.json`, `skills/knowledge-services/backends/README.md`, `skills/knowledge-services/references/add-backend.md`, `agent-kits/shared/journal.py`, `agent-kits/shared/test_journal_depuracion.py`, `tests/test_kit_token_neutralised_in_consumer_text.py`, `tests/test_npm_payload.py`, `tests/test_console_encoding.py`, `skills/knowledge-services/scripts/test_kairos_doctor.py`, `tests/test_hook_network_egress.py`, `tests/test_session_context.py`, `docs/observability.md`, `docs/en/observability.md`, `CHANGELOG.md`, `CHANGELOG.es.md`, `agent-kits/shared/test_sesion_capturada_por_otro_plugin.py`, `skills/knowledge-services/scripts/test_kairos_mem_delegacion.py`, `skills/knowledge-services/scripts/test_episodic_sync.py`, `skills/knowledge-services/scripts/test_kairos_salud.py`, `skills/knowledge-services/scripts/test_kairos_ruta_resuelta_y_toca_por_lista_blanca.py`, `skills/knowledge-services/scripts/fixtures/reloj_inspeccion.py`, `tests/test_kairos_it_harness.py`
- **Cubre (tests)**: `agent-kits/shared/test_captura_delegada_en_kairos_mem.py`, `agent-kits/shared/test_sesion_capturada_por_otro_plugin.py`
- **Verificación**:
  - `python -m pytest -q agent-kits/shared/test_captura_delegada_en_kairos_mem.py` → en verde (RED abajo).
  - `python agent-kits/shared/ledger-lint.py docs/roadmap/2026-12-16-kairos-cliente/tasks.md` → 0 incoherencias.
  - `python scripts/export-interop.py --check` → exit 0 tras el GREEN.

**Criterios de aceptación**
- [x] [GWT] Dado un turno válido, cuando llega UserPromptSubmit, entonces con kairos-mem se omite el registro y sin él se guarda un turno según la configuración. Ampliación fix1: el turno se guarda siempre, porque un plugin habilitado puede no ejecutarse; se omite al convertir la sesión en entrada, si kairos-mem confirma que la capturó.
- [x] [GWT] Dada una sesión propia, cuando llega SessionEnd, entonces con kairos-mem no queda pendiente, sobre ni entrada y sin él se conserva el sobre para materializar la entrada. Ampliación fix1: el sobre se guarda siempre y se cierra como descartado, sin entrada, cuando kairos-mem responde `session_captured: true` (o tiene la captura apagada donde podría capturar). Con cualquier otra respuesta la sesión acaba en una entrada.
- [x] [GWT] Dado un journal previo, cuando SessionStart recibe startup o resume, entonces con kairos-mem se omite el resumen y sin él se reinyecta. El ledger sigue visible en ambos casos.
- [x] [GWT] Dada la captura episódica habilitada, cuando se sincronizan sesiones nuevas o pendientes, entonces con kairos-mem no se encolan ni se envían sesiones y sin él se mantienen la cola y la llamada a remember. Ampliación fix1: se decide sesión a sesión con la misma respuesta, sin depender del runtime; un sobre ya encolado de una sesión capturada se cierra como `session_captured_elsewhere`.
- [x] [GWT] Dado kairos-mem instalado, cuando se consulta /doctor, entonces aparece «captura de sesión delegada en kairos-mem». Ampliación fix1: también sin memoria externa configurada, en el bloque de journal.
- [x] La detección en hooks es local, sin red ni procesos adicionales. Se preservan los plazos, el contenido curado, los hitos y las relaciones. Ampliación fix1: «sin procesos adicionales» se cumple en los hooks de turno y de cierre y en un arranque sin nada pendiente. Con una sesión pendiente, el arranque lanza `kairos-mem status` una vez por sesión, sin red y dentro del presupuesto de `replay`, porque solo kairos-mem sabe si llegó a capturarla.

- **Evidencia GREEN** (2026-12-22): perfil `ae12641` → `99e3b99` (26 failed → 74 passed). Repositorio git o enlace en la raíz `c6f8e55` → `867881d` (252 passed con `test_session_context.py` y egress). Detector genérico con los proveedores declarados en `proveedores-sesion.json`: `7b8f26e` → GREEN (18 failed → 219 passed; 409 y 57 más en pruebas vecinas). Inspección de la cola sin tiempo de terminar `c6f3fac` → GREEN: aviso «sin comprobar», sin degradar; un hallazgo real sigue degradando (3 failed → 36 passed). Coste orientativo de `delegada()`, mediana de 30 con la máquina cargada: 3-6 ms con el módulo cargado, 20 ms al cargarlo; sin `pathlib`, que sumaba 14-50 ms.

**Subtareas**
- [x] Trazar las rutas reales y reproducir cada conducta con un doble local y un entorno sin instalación.
- [x] Compartir la detección local y cortar la captura y la reinyección sin inhibir el resto del contexto.
- [x] Filtrar solo sesiones nuevas y pendientes y mostrar la delegación en /doctor.
- [x] Verificar las pruebas vecinas, los plazos de cierre y la regeneración de interop.

**Notas**: Decisión del usuario del 2026-12-21 («Sí, añádela») conforme al reparto con Kairos del 2026-12-17. T-37 sigue cancelada. El GREEN añade el detector común, su dependencia en los controles de red y carga de servicios y los dos pares de documentos bilingües.

- RED: test_turno_solo_se_registra_con_captura_propia[habilitado] falló con 1 log en vez de 0. Suite de perfil, 40 failed, 30 passed, 1 skipped · 2026-12-22
- RED: `test_captura_delegada_en_kairos_mem.py::test_cierre_solo_deja_sobre_de_journal_con_captura_propia` falló con un sobre en vez de cero · 2026-12-21
- RED: `test_captura_delegada_en_kairos_mem.py::test_arranque_conserva_el_ledger_y_solo_reinyecta_el_journal_propio` falló con el resumen presente en startup y resume · 2026-12-21
- RED: `test_captura_delegada_en_kairos_mem.py::test_solo_se_encola_el_episodio_de_sesion_con_captura_propia` falló con un episodio en vez de cero · 2026-12-21
- RED: `test_captura_delegada_en_kairos_mem.py::test_solo_se_envia_la_sesion_ya_encolada_con_captura_propia` falló con una llamada a remember en vez de cero · 2026-12-21
- RED: `test_fuera_de_un_repositorio_no_se_delega` (y Codex y enlace en carpeta superior) falló con `assert 0 == 1`, nadie guardaba el turno sin repositorio git (4 failed, 5 passed) · 2026-12-22
- RED: `test_cualquier_proveedor_declarado_recibe_la_captura_sin_cambiar_el_detector` falló con `FileNotFoundError` (no existe el detector genérico) y `test_nucleo_sin_backend_concreto[doctor.py]` con `['kairos']`: el núcleo nombraba un backend (18 failed) · 2026-12-22
- RED: `test_una_cola_vacia_que_no_dio_tiempo_a_inspeccionar_queda_sin_comprobar` falló con `degradado` en vez de `aviso`: con la cola vacía y el plazo de 0,25 s vencido, `/doctor` culpaba a la cola (3 failed, 6 passed) · 2026-12-22
- RED: `test_captura_delegada_en_kairos_mem.py::test_doctor_informa_de_la_captura_delegada_con_kairos_mem` falló con el aviso ausente en las filas de salud · 2026-12-21
- RED fix1 (revisión, intento 1): `python -m pytest -q agent-kits/shared/test_sesion_capturada_por_otro_plugin.py agent-kits/shared/test_captura_delegada_en_kairos_mem.py`, con los hooks reales de kairos-mem 1.0.0 → `68 failed, 82 passed in 340.33s` · 2026-12-22. Por hallazgo:
  - H1 (OpenCode), H2 (Claude) y H4 (Codex): `test_con_el_plugin_habilitado_pero_sin_ejecutarse_la_sesion_acaba_en_una_entrada` falló en los tres runtimes con 0 entradas en vez de 1. H2 también en `test_habilitar_el_plugin_con_la_sesion_abierta_no_pierde_ni_deja_varado_nada`.
  - H3: `test_un_enlace_roto_del_plugin_no_pierde_la_sesion` (BOM, sin `schema` y coma sobrante) falló con 0 entradas en vez de 1.
  - H5: `test_solo_se_encola_y_se_envia_la_sesion_que_el_otro_plugin_no_capturo` falló en el caso «sí», sin runtime en el entorno: se envió una sesión ya capturada (los otros dos casos fallaron por un doble mal montado en la prueba, corregido en el GREEN).
  - H6: `test_doctor_dice_quien_captura_sin_memoria_externa_configurada[True]` falló sin el aviso en el bloque de journal. H7: `test_leer_la_configuracion_de_opencode_tiene_coste_lineal` falló con comilla y con comentario sin cerrar.
  - H8: cubierto por la cola que vuelve a vaciarse en H2. H10: `test_un_plugin_registrado_sin_su_carpeta_no_se_da_por_habilitado`. H11: `test_los_registros_antiguos_se_purgan_con_el_plugin_habilitado` falló con y sin `sesion.journal: false`.
  - Hooks reales de los dos plugins: `test_con_los_hooks_reales_de_los_dos_plugins_hay_una_sola_captura[capturada]` falló con 1 entrada en vez de 0.
- **Evidencia GREEN fix1** (2026-12-23), sobre el código final:
  - `test_sesion_capturada_por_otro_plugin.py` y `test_captura_delegada_en_kairos_mem.py`, con los hooks reales de kairos-mem 1.0.0 → `150 passed`.
  - Adaptadores y episodios (14 ficheros de `skills/knowledge-services/scripts`) → `559 passed, 4 skipped`. Seguridad transversal → `154 passed`.
  - Egreso, contexto de sesión y hooks → `251 passed`. Consola, paquete npm, kit y doctor → `1107 passed, 1 skipped`.
  - Journal (4 ficheros) → `311 passed, 11 skipped`, antes de devolver la consulta a `kairos.py`; `journal.py` no cambió después.
  - Una tanda anterior dio rojo una vez en `test_session_context_recupera_huerfana_pasada_la_ventana`: con la máquina cargada el presupuesto de 300 ms vence y la huérfana queda para el arranque siguiente. Sola pasó 3 de 3 y en la tanda final también.
- **Pruebas inestables corregidas** (`0afe1d6`, `22485ba`): las de salud usan un reloj propio y la de ACL no lanza PowerShell. `test_las_claves_son_privadas` aún puede fallar con carga extrema, porque vence el plazo de las sondas del arnés.
- **Coste medido** (Windows, máquina cargada, mediana de 7 arranques completos): sin nada pendiente, 5586 ms antes y 5656 ms ahora, sin consulta. Con un sobre pendiente, 9840 ms antes, 7451 ms sin kairos-mem y 8870 ms con él; la dispersión supera la diferencia. `kairos-mem status` solo: mediana 1464 ms, mínimo 1109 ms.
- **Límite del presupuesto**: en esa máquina, con 300 ms quedó entrada duplicada en 5 de 7 arranques, porque la consulta vence; con `budgetMs: 5000`, en 0 de 7. No se pierde ninguna sesión.
- **Límite conocido**: una sesión empezada sin kairos-mem y reanudada con él responde `true`; los turnos anteriores a la reanudación se descartan. Documentado en observability.
- **Solo presentación, sin corregir**: H9, los ajustes gestionados de Claude no se leen (documentado). H12, un `.git` vacío aún cuenta como repositorio para `/doctor` y para aceptar «captura apagada»; no basta para descartar una sesión sin respuesta de kairos-mem.

---

## Fase 9 — Validación contra `kairos-mem` v1.0.0 publicado (C-08, externa)

**Estado**: borrador · **Estimado**: 3h IA · **Real**: — · **Coste est.**: 17 € · **Tokens est.**: 2,15M · **Lentes**: A + B + **C** · **BLOQUEADA por K4 (externa)**

> Pendiente externo: bloqueada hasta que `kairos-mem` v1.0.0 esté publicado y la imagen del servidor de Kairos fijada por digest; NO bloquea el cierre de las fases 1-8.

### T-33 — Validar contra `kairos-mem` v1.0.0 publicado y la imagen del servidor fijada por digest — BLOQUEADA, pendiente externo

- **Descripción**: Cuando `kairos-mem` publique su primera versión y la imagen del servidor de Kairos esté fijada por digest, repetir contra ambos reales el contrato de delegación: `version --json`, `status`, `call`, los códigos de salida, caducidad y diagnósticos de 401/403/Cloudflare. Los contratos pasan entonces a vendorizarse desde `kairos-mem` (evolución de T-01, sin rehacerla). Pendientes externos declarados: `kairos-mem` v1.0.0 publicado, digest de la imagen del servidor, valores reales de `contract` y de `expires_at`, y fecha de publicación (la confirma la sesión de `kairos-mem`). Una desviación grande se presupuesta aparte.
- **Changelog**: Con `kairos-mem`, `/doctor` pide primero el enlace con la orden exacta, lee los permisos del servidor y nombra las causas de una salida 64; la cuota diaria solo detiene las escrituras.
- **Estado**: borrador
- **Tiempo humano**: est. 4,8h · real —
- **Tiempo IA (ejec.)**: est. 3h · real —
- **Supervisión**: est. 0,75h (≈25 % IA) · real —
- **Previsión IA**: 1,98M in / 172k out tok · 17 €
- **Dependencias**: `kairos-mem` v1.0.0 publicado e imagen del servidor de Kairos fijada por digest (externo)
- **Tipo**: validación
- **Archivos**: `tests/integration/kairos-it.py`, `skills/knowledge-services/backends/kairos.py`, `docs/roadmap/2026-12-16-kairos-cliente/testing/kairos-mem-validacion.md`, `tests/integration/kairos_delegacion.py`, `tests/test_kairos_it_harness.py`, `.gitattributes`, `skills/knowledge-services/references/kairos.md`, `skills/knowledge-services/scripts/fixtures/kairos_mem_cli_v1/**`, `skills/knowledge-services/scripts/fixtures/kairos_mem_contrato.py`, `skills/knowledge-services/scripts/fixtures/kairos_mem_doble.py`, `skills/knowledge-services/scripts/test_kairos_*.py`, `skills/knowledge-services/scripts/test_caducidad_credencial_aviso.py`, `agent-kits/shared/test_captura_delegada_en_kairos_mem.py`, `agent-kits/shared/test_seguridad_transversal_kairos_cliente.py`, `tests/test_console_encoding.py`, `CHANGELOG.md`, `CHANGELOG.es.md` (añadidos al vendorizar el contrato y corregir el doble)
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
- [x] Vendorizar los contratos desde `kairos-mem`
- [x] Corregir diferencias con el doble

**Notas**: Alcance tras el reparto de la memoria (2026-12-17): solo detección, `version --json` y `call`; la validación del contrato de memoria es de `memoria-proveedor`. BLOQUEADA externamente: no se implementa en este ciclo. Antes «Validación con Kairos real de F4 (K4)». `roadmap-sync.py --cerrar` exige todas las tareas cerradas, así que al cerrar F1-F8 el orquestador la traslada a una iniciativa propia con una cancelación autorizada y motivo explícito (decisión del usuario). Lente C obligatoria al corregir la delegación.

- RED: `test_kairos_mem_contrato_cli.py` falló con 23 failed, 27 passed, y `kairos-it.py --fase delegacion` contra kairos-mem 1.0.0 real con 11 FALLO de 15: `la salud no trae la fila «proyecto»` (pedía `login` sin enlace), `KairosMemError` en salida 64 · 2026-12-22

**Evidencia** (2026-12-22): contrato CLI v1 del tag `kairos-mem--v1.0.0` (`9fce5a3`; origen y sha256 en `PROCEDENCIA.json`). `kairos-it.py --fase delegacion` contra ese CLI y un Kairos local → `OK 15 comprobaciones, 0 fallos, 1 sin comprobar` (publicar documentos: la credencial de prueba no tiene `publish`). RED `ae96225`. Los dos criterios siguen abiertos: falta la imagen del servidor por digest y que qa anote las diferencias en `testing/kairos-mem-validacion.md`.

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
{"alcance":["T-32"],"hallazgos":[{"correccion":"fix2: clasificar sobre la ruta resuelta pero lanzar la ruta original normalizada cuando su propio nombre clasifica igual y no lleva sufijos de punto, espacio o separador","estado":"pendiente","evidencia":"skills/knowledge-services/backends/kairos.py:143,245,312 (sonda probe/linux_symlink.py en python:3.11-slim)","gap":"se lanza el destino resuelto del enlace y no el enlace: los lanzadores que eligen programa por su nombre de invocacion, como Volta o snap, dejan de funcionar y kairos-mem falla con JSONDecodeError","grado":"Important","id":"H1","origen":["B"],"reclasificado_desde":null,"tareas":["T-32"]},{"correccion":"fix2","estado":"pendiente","evidencia":"skills/knowledge-services/scripts/test_kairos_ruta_resuelta_y_toca_por_lista_blanca.py:33","gap":"el RED principal del punto 1 pasa con el codigo anterior porque solo exige error y que no se cree pwned; no comprueba la clase del candidato ni el mensaje","grado":"Minor","id":"H2","origen":["A"],"reclasificado_desde":null,"tareas":["T-32"]},{"correccion":"fix2: exigir que el hijo llegue a arrancar","estado":"pendiente","evidencia":"skills/knowledge-services/scripts/test_kairos_mem_deteccion.py:212-213","gap":"las pruebas de muerte del arbol pasan aunque no se lance nada: un mutante con OSError en el lanzador da verde","grado":"Minor","id":"H3","origen":["A"],"reclasificado_desde":null,"tareas":["T-32"]},{"correccion":"fix2: diagnostico propio de ruta no resoluble","estado":"pendiente","evidencia":"skills/knowledge-services/backends/kairos.py:143,210","gap":"si resolve estricto falla con OSError el diagnostico dice que es un shim .cmd y desde el PATH se descarta sin aviso","grado":"Minor","id":"H4","origen":["B"],"reclasificado_desde":null,"tareas":["T-32"]},{"correccion":"fix2: ampliar los caracteres permitidos sin admitir raices, unidades, home ni sintaxis de variable","estado":"pendiente","evidencia":"skills/knowledge-services/scripts/episodic_relations.py:34","gap":"la lista blanca de toca descarta rutas legitimas con corchetes, parentesis, dolar intermedio, acentos o espacios","grado":"Minor","id":"H5","origen":["B"],"reclasificado_desde":null,"tareas":["T-32"]},{"correccion":"fix2: lista blanca, la relacion se descarta si la cita contiene cualquier secuencia con forma de ruta que no sea una ruta del repo admitida","estado":"pendiente","evidencia":"skills/knowledge-services/scripts/episodic_relations.py:24-40,69; skills/knowledge-services/backends/kairos.py:2242","gap":"la cita sigue con lista de formas prohibidas: UNC tras parentesis, ~usuario y unidad sin barra pasan, y una ruta con espacios se redacta solo hasta el espacio (CWE-200); clase abierta","grado":"Minor","id":"H6","origen":["C"],"reclasificado_desde":null,"tareas":["T-32"]}],"id":"R2:T-32","intento":2,"lentes":{"A":"hallazgos","B":"hallazgos","C":"hallazgos","D":"no-aplica"},"registro":"revision","resultado":{"T-32":"con-hallazgos"},"seleccion":{"C":{"marcada":true,"motivo":"lanzamiento de binarios y rutas enviadas al servidor"},"D":{"marcada":false,"motivo":"sin motivos de rendimiento"},"rango":"d6ff279~1..c8b42e7"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Important | se lanza el destino resuelto del enlace y no el enlace: los lanzadores que eligen programa por su nombre de invocacion, como Volta o snap, dejan de funcionar y kairos-mem falla con JSONDecodeError (B) | T-32 | pendiente: fix2: clasificar sobre la ruta resuelta pero lanzar la ruta original normalizada cuando su propio nombre clasifica igual y no lleva sufijos de punto, espacio o separador | skills/knowledge-services/backends/kairos.py:143,245,312 (sonda probe/linux_symlink.py en python:3.11-slim) |
| 2 | Minor | el RED principal del punto 1 pasa con el codigo anterior porque solo exige error y que no se cree pwned; no comprueba la clase del candidato ni el mensaje (A) | T-32 | pendiente: fix2 | skills/knowledge-services/scripts/test_kairos_ruta_resuelta_y_toca_por_lista_blanca.py:33 |
| 3 | Minor | las pruebas de muerte del arbol pasan aunque no se lance nada: un mutante con OSError en el lanzador da verde (A) | T-32 | pendiente: fix2: exigir que el hijo llegue a arrancar | skills/knowledge-services/scripts/test_kairos_mem_deteccion.py:212-213 |
| 4 | Minor | si resolve estricto falla con OSError el diagnostico dice que es un shim .cmd y desde el PATH se descarta sin aviso (B) | T-32 | pendiente: fix2: diagnostico propio de ruta no resoluble | skills/knowledge-services/backends/kairos.py:143,210 |
| 5 | Minor | la lista blanca de toca descarta rutas legitimas con corchetes, parentesis, dolar intermedio, acentos o espacios (B) | T-32 | pendiente: fix2: ampliar los caracteres permitidos sin admitir raices, unidades, home ni sintaxis de variable | skills/knowledge-services/scripts/episodic_relations.py:34 |
| 6 | Minor | la cita sigue con lista de formas prohibidas: UNC tras parentesis, ~usuario y unidad sin barra pasan, y una ruta con espacios se redacta solo hasta el espacio (CWE-200); clase abierta (C) | T-32 | pendiente: fix2: lista blanca, la relacion se descarta si la cita contiene cualquier secuencia con forma de ruta que no sea una ruta del repo admitida | skills/knowledge-services/scripts/episodic_relations.py:24-40,69; skills/knowledge-services/backends/kairos.py:2242 |

Selección (`review-lens-select`, `d6ff279~1..c8b42e7`): C marcada · D no marcada.
Lentes: A con hallazgos · B con hallazgos · C con hallazgos · D no aplica. Resultado: 0 Critical, 1 Important, 5 Minor. Por tarea: T-32 con hallazgos.
<!-- fin del registro de revisión -->

## Historial archivado

- 2026-12-17 · «Revisión de dos lentes — intento 1: Fase 3 (T-06, T-07) - 3 Important de recertify en T-06 y 1 Minor al fix1 (T-06, T-07)» → [execution-history.md](execution-history.md) · SHA-256 `5d09faefbd756e73fc8fe3ff143bed5a60c11d4aaada8e18b5778509b2057e3d`
- 2026-12-17 · «Revisión de dos lentes — intento 2: Fase 3 (T-06, T-07) - fix1 verificado; 0 Critical ni Important; 3 Minor a deuda en el cierre transversal (T-06, T-07)» → [execution-history.md](execution-history.md) · SHA-256 `bf467933a66a7db0afdc818a4a87fc980758951e7849ea53c98f9f1ab5385d0e` · veredicto final: T-06 aprobado (intento 2), T-07 aprobado (intento 2)
- 2026-12-17 · «Revisión de dos lentes — intento 1: Fase 5 (T-13 a T-17 y T-34) - 2 Important en T-16, T-34 y T-17 y 5 Minor al fix1 (T-13, T-14, T-15, T-16, T-17, T-34)» → [execution-history.md](execution-history.md) · SHA-256 `0f5fa00b6a0d80e15f65b5ba365a7551b0f78d060f91e8ae436a749a427dfe01`
- 2026-12-17 · «Revisión de dos lentes — intento 2: Fase 5 (T-13 a T-17 y T-34) - fix1 verificado; 0 Critical ni Important; 4 Minor a deuda del cierre transversal (T-13, T-14, T-15, T-16, T-17, T-34)» → [execution-history.md](execution-history.md) · SHA-256 `42e7114a2ae426631319abe92882e9a54495d6248ff8684cc2fe56e54612ad06` · veredicto final: T-13 aprobado (intento 2), T-14 aprobado (intento 2), T-15 aprobado (intento 2), T-16 aprobado (intento 2), T-17 aprobado (intento 2), T-34 aprobado (intento 2)
- 2026-12-17 · «Revisión de dos lentes — intento 1: Fase 6 (T-35 y T-21) - 4 Important y 3 Minor al fix1 (T-35, T-21)» → [execution-history.md](execution-history.md) · SHA-256 `211350a2be57dc5c53a56d662c10251897db683a002a1aace8e70fd3298c5e87`
- 2026-12-17 · «Revisión de dos lentes — intento 2: Fase 6 (T-35 y T-21) - fix1 verificado en T-21; 3 Important nuevos en T-35 (negociacion sin plazo, taskkill desde el cwd, inyeccion con shim cmd) y 3 Minor al fix2 (T-35, T-21)» → [execution-history.md](execution-history.md) · SHA-256 `a76d7edb5f87613373db82d76faa142f22a7c881c9d4d8e06da47ab967165a84`
- 2026-12-17 · «Revisión de dos lentes — intento 3: Fase 7 (T-36 y T-26) - primera revision de la fase, numerada 3 porque T-36 ya figuraba en el intento 2 de la Fase 6; 1 Important de T-36 (project_id sin comparar en la salud) y 4 Minor al fix1 (T-36, T-26)» → [execution-history.md](execution-history.md) · SHA-256 `f3a95dff3455a684efd6070e2011c37581885ea43ea74bb92675150eabf33f95`
- 2026-12-17 · «Revisión de dos lentes — intento 4: Fases 6 y 7 (T-35, T-21, T-36 y T-26) - arreglos revisados juntos; 0 Critical ni Important; 4 Minor a deuda en el cierre transversal — ciclo 2, abierto con OK del usuario: «Sí, una sección conjunta» (T-35, T-21, T-36, T-26)» → [execution-history.md](execution-history.md) · SHA-256 `5002d5a71caef3a03e5e19dca623d3d6d19913c0efa2be6784d1a1997538259f` · veredicto final: T-21 aprobado (intento 4), T-26 aprobado (intento 4), T-35 aprobado (intento 4), T-36 aprobado (intento 4)
- 2026-12-18 · «Revisión de dos lentes — intento 1: Fase 1 (T-01, T-02) - 1 Important del canario de T-02 y 6 Minor al fix1; Lente C sin hallazgos (T-01, T-02)» → [execution-history.md](execution-history.md) · SHA-256 `189719999f70bdbb33f7ea60646f6e2cbaa478ef4b782b6fe914459dd3c103f8`
- 2026-12-18 · «Revisión de dos lentes — intento 2: Fase 1 (T-01, T-02) - Minor de T-01 corregidos; 1 Important del canario del cliente MCP en T-02 y 1 Minor al fix2 (T-01, T-02)» → [execution-history.md](execution-history.md) · SHA-256 `e777bab318e605b424093106a5497569cee665cd31f9a42f404a29823ba37ff6`
- 2026-12-18 · «Revisión de dos lentes — intento 1: Fase 2 (T-03, T-04) - 1 Important de T-04 y 4 Minor al fix1 (T-03, T-04)» → [execution-history.md](execution-history.md) · SHA-256 `83e0b797c26d9ae9dffa8ef3b05b34280c47b3f546e14f6b7f6a70726da99d4c`
- 2026-12-18 · «Revisión de dos lentes — intento 3: Fase 1 (T-01, T-02) - fix2 verificado; 0 Critical ni Important; 1 Minor de estabilidad del arnes a deuda (T-01, T-02)» → [execution-history.md](execution-history.md) · SHA-256 `ef951ad4e478f3108d5d98d66133565c2953e1e4ebe66eee7452182500a1e328` · veredicto final: T-01 aprobado (intento 3)
- 2026-12-18 · «Revisión de dos lentes — intento 2: Fase 2 (T-03, T-04) - fix1 verificado; 0 Critical ni Important; 1 Minor del arnes a deuda (T-03, T-04)» → [execution-history.md](execution-history.md) · SHA-256 `184719599543030bfc341fe96fe30c99be0f86fede8025ca63a9a3ebefbafd68` · veredicto final: T-02 aprobado (intento 3), T-03 aprobado (intento 2), T-04 aprobado (intento 2)
- 2026-12-21 · «Revisión de dos lentes — intento 1: Fase 4 (T-08 a T-12) - 2 Important en T-09 y T-11 y 4 Minor al fix1; Lente C sin hallazgos (T-08, T-09, T-10, T-11, T-12)» → [execution-history.md](execution-history.md) · SHA-256 `7dd208d6de822a87049438c67c5310e68e5954cc9358155a896ab8b573a24269`
- 2026-12-21 · «Revisión de dos lentes — intento 2: Fase 4 (T-08 a T-12) - fix1 verificado; 1 Important de depurar en T-11 y 3 Minor al fix2 (T-08, T-09, T-10, T-11, T-12)» → [execution-history.md](execution-history.md) · SHA-256 `09d187af379db2b52f48816431711d746c6abb0e5f4394b8d3431b835f67161a`
- 2026-12-21 · «Revisión de dos lentes — intento 3: Fase 4 (T-08 a T-12) - fix2 verificado; 1 Important de depurar en T-11 aceptado como deuda porque el journal pasa a kairos-mem (T-08, T-09, T-10, T-11, T-12)» → [execution-history.md](execution-history.md) · SHA-256 `74c2b3f46f7ae06bd8eddb0c75d0e6295adc8ddae2dd2c0807d52c86912229db`
- 2026-12-21 · «Revisión de dos lentes — intento 4: Fase 4 (T-08 a T-12) - depurar en solo lectura cierra el Important del intento 3; sin hallazgos — ciclo 2, abierto con OK del usuario: «Quitar --apply» (T-08, T-09, T-10, T-11, T-12)» → [execution-history.md](execution-history.md) · SHA-256 `424af1f5245cda4cb908c7b93fc62829d9dc03b138a954a5bdfaea718adb3eb7` · veredicto final: T-08 aprobado (intento 4), T-09 aprobado (intento 4), T-10 aprobado (intento 4), T-11 aprobado (intento 4), T-12 aprobado (intento 4)

## Revisión de dos lentes — intento 3: T-32 - fix2 verificado salvo la cita; 1 Important nuevo (cita validada sobre la ventana recortada) y 3 Minor; bucle agotado (T-32)

**Veredicto del plugin**: gaps (T-32)

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-32"],"hallazgos":[{"correccion":"validar la linea entera antes de recortar y descartar si no es segura","estado":"pendiente","evidencia":"skills/knowledge-services/scripts/episodic_relations.py:153-154,237; skills/knowledge-services/backends/kairos.py:2339 (sonda probe-fin test_probe3_ventana)","gap":"regresion: la cita de toca se valida sobre la ventana de 300 caracteres y no sobre la linea entera; si el corte cae dentro de una ruta absoluta ajena queda un trozo con forma relativa que llega al content de Kairos (CWE-200)","grado":"Important","id":"H1","origen":["C"],"reclasificado_desde":null,"tareas":["T-32"]},{"correccion":"nombrar el origen del candidato sin la ruta o con el hogar anonimizado","estado":"pendiente","evidencia":"skills/knowledge-services/backends/kairos.py:219,260,272,348","gap":"el diagnostico nuevo incluye la ruta absoluta del candidato descartado, normalmente bajo el hogar, en health, doctor y check (CWE-200)","grado":"Minor","id":"H2","origen":["C"],"reclasificado_desde":null,"tareas":["T-32"]},{"correccion":"rechazar rutas originales con componentes ..","estado":"pendiente","evidencia":"skills/knowledge-services/backends/kairos.py:176 (sonda linux_dotdot)","gap":"normpath colapsa .. de forma lexica y resolve sigue enlaces: se clasifica un fichero y se lanza otro de la misma clase (CWE-59)","grado":"Minor","id":"H3","origen":["B"],"reclasificado_desde":null,"tareas":["T-32"]},{"correccion":"plazo total claramente menor que el plazo por llamada","estado":"pendiente","evidencia":"skills/knowledge-services/scripts/test_kairos_mem_deteccion.py:236-237","gap":"la prueba de respeta el plazo total no discrimina: el mutante que ignora deadline_at pasa con el margen actual","grado":"Minor","id":"H4","origen":["A"],"reclasificado_desde":null,"tareas":["T-32"]}],"id":"R3:T-32","intento":3,"lentes":{"A":"hallazgos","B":"hallazgos","C":"hallazgos","D":"no-aplica"},"registro":"revision","resultado":{"T-32":"con-hallazgos"},"seleccion":{"C":{"marcada":true,"motivo":"lanzamiento de binarios y rutas enviadas al servidor"},"D":{"marcada":false,"motivo":"sin motivos de rendimiento"},"rango":"4db7149..5ed826a"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Important | regresion: la cita de toca se valida sobre la ventana de 300 caracteres y no sobre la linea entera; si el corte cae dentro de una ruta absoluta ajena queda un trozo con forma relativa que llega al content de Kairos (CWE-200) (C) | T-32 | pendiente: validar la linea entera antes de recortar y descartar si no es segura | skills/knowledge-services/scripts/episodic_relations.py:153-154,237; skills/knowledge-services/backends/kairos.py:2339 (sonda probe-fin test_probe3_ventana) |
| 2 | Minor | el diagnostico nuevo incluye la ruta absoluta del candidato descartado, normalmente bajo el hogar, en health, doctor y check (CWE-200) (C) | T-32 | pendiente: nombrar el origen del candidato sin la ruta o con el hogar anonimizado | skills/knowledge-services/backends/kairos.py:219,260,272,348 |
| 3 | Minor | normpath colapsa .. de forma lexica y resolve sigue enlaces: se clasifica un fichero y se lanza otro de la misma clase (CWE-59) (B) | T-32 | pendiente: rechazar rutas originales con componentes .. | skills/knowledge-services/backends/kairos.py:176 (sonda linux_dotdot) |
| 4 | Minor | la prueba de respeta el plazo total no discrimina: el mutante que ignora deadline_at pasa con el margen actual (A) | T-32 | pendiente: plazo total claramente menor que el plazo por llamada | skills/knowledge-services/scripts/test_kairos_mem_deteccion.py:236-237 |

Selección (`review-lens-select`, `4db7149..5ed826a`): C marcada · D no marcada.
Lentes: A con hallazgos · B con hallazgos · C con hallazgos · D no aplica. Resultado: 0 Critical, 1 Important, 3 Minor. Por tarea: T-32 con hallazgos.
<!-- fin del registro de revisión -->

## Revisión de dos lentes — intento 2: T-29 - fix1 verificado con mutaciones; 0 Critical ni Important; 1 Minor del canario a deuda (T-29)

**Veredicto del plugin**: limpio

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-29"],"hallazgos":[{"correccion":"deuda con destino T-32: comparar contra los valores en crudo de cada campo","estado":"deuda","evidencia":"agent-kits/shared/test_seguridad_transversal_kairos_cliente.py:631","gap":"el canario de salidas compara health contra json.dumps y en Windows no ve el hogar; el punto 8 solo cubrio argv y stdin (CWE-200)","grado":"Minor","id":"H1","origen":["C"],"reclasificado_desde":null,"tareas":["T-29"]}],"id":"R2:T-29","intento":2,"lentes":{"A":"sin-hallazgos","B":"sin-hallazgos","C":"hallazgos","D":"no-aplica"},"registro":"revision","resultado":{"T-29":"limpia"},"seleccion":{"C":{"marcada":true,"motivo":"canario de no-fuga de la delegacion"},"D":{"marcada":false,"motivo":"sin motivos de rendimiento"},"rango":"4db7149..5ed826a"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Minor | el canario de salidas compara health contra json.dumps y en Windows no ve el hogar; el punto 8 solo cubrio argv y stdin (CWE-200) (C) | T-29 | deuda aceptada: deuda con destino T-32: comparar contra los valores en crudo de cada campo | agent-kits/shared/test_seguridad_transversal_kairos_cliente.py:631 |

Selección (`review-lens-select`, `4db7149..5ed826a`): C marcada · D no marcada.
Lentes: A sin hallazgos · B sin hallazgos · C con hallazgos · D no aplica. Resultado: 0 Critical, 0 Important, 1 Minor. Por tarea: T-29 limpia.
<!-- fin del registro de revisión -->

## Revisión de dos lentes — intento 4: T-32 - fix3 verificado en la cita, el rechazo de puntos y el plazo; 2 Important nuevos (prueba que falla en Linux, hogar sin abreviar en acciones de doctor) y 4 Minor al fix4 — ciclo 2, abierto con OK del usuario: «Sí, ciclo nuevo» (T-32)

**Veredicto del plugin**: gaps (T-32)

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-32"],"hallazgos":[{"correccion":"fix4: fixture POSIX o skip explicito de Windows con su equivalente POSIX","estado":"pendiente","evidencia":"skills/knowledge-services/scripts/test_kairos_ventana_hogar_y_doctor.py:94; skills/knowledge-services/backends/kairos.py:266","gap":"una prueba del fix3 falla en Linux: el fixture crea kairos-mem.cmd y en POSIX solo se busca kairos-mem, asi que no hay diagnostico","grado":"Important","id":"H1","origen":["A","B"],"reclasificado_desde":null,"tareas":["T-32"]},{"correccion":"fix4: anonimizar en la frontera de salida de doctor, sobre todo el informe serializado","estado":"pendiente","evidencia":"agent-kits/shared/doctor.py:3136,2835,3150","gap":"abreviar_hogar solo reescribe los bloques: acciones_prioritarias copia que, detalle y arreglo y saca la ruta del hogar sin abreviar en --json y en Markdown (CWE-200)","grado":"Important","id":"H2","origen":["C"],"reclasificado_desde":null,"tareas":["T-32"]},{"correccion":"fix4: misma frontera de salida","estado":"pendiente","evidencia":"agent-kits/shared/doctor.py:3143","gap":"quedan con el hogar la cabecera Markdown y proyecto y plugin_root en --json (CWE-200)","grado":"Minor","id":"H3","origen":["C"],"reclasificado_desde":null,"tareas":["T-32"]},{"correccion":"fix4: exigir separador o fin de cadena","estado":"pendiente","evidencia":"agent-kits/shared/doctor.py:3127; skills/knowledge-services/backends/kairos.py:146","gap":"la sustitucion por ~ no exige separador tras el hogar: anabel sale como ~bel y un HOME con barra final da ~.claude","grado":"Minor","id":"H4","origen":["B"],"reclasificado_desde":null,"tareas":["T-32"]},{"correccion":"fix4: considerar tambien la forma corta y larga del hogar","estado":"pendiente","evidencia":"skills/knowledge-services/backends/kairos.py:146,2647; skills/knowledge-services/scripts/knowledge-sync.py:211","gap":"no se abrevian nombres cortos 8.3 del hogar: una entrada de PATH con el nombre corto llega a la causa del dead-letter (CWE-532)","grado":"Minor","id":"H5","origen":["C"],"reclasificado_desde":null,"tareas":["T-32"]},{"correccion":"fix4: asercion sobre la ruta lanzada exacta","estado":"pendiente","evidencia":"skills/knowledge-services/scripts/test_kairos_ruta_resuelta_y_toca_por_lista_blanca.py:57","gap":"una asercion del fix1 con b/./ ya no comprueba nada: un mutante que lance la ruta sin normalizar pasaria","grado":"Minor","id":"H6","origen":["A"],"reclasificado_desde":null,"tareas":["T-32"]}],"id":"R4:T-32","intento":4,"lentes":{"A":"hallazgos","B":"hallazgos","C":"hallazgos","D":"no-aplica"},"registro":"revision","resultado":{"T-32":"con-hallazgos"},"seleccion":{"C":{"marcada":true,"motivo":"rutas personales en salidas de doctor, diagnosticos y citas"},"D":{"marcada":false,"motivo":"sin motivos de rendimiento"},"rango":"d7b1231..2645ec5"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Important | una prueba del fix3 falla en Linux: el fixture crea kairos-mem.cmd y en POSIX solo se busca kairos-mem, asi que no hay diagnostico (A, B) | T-32 | pendiente: fix4: fixture POSIX o skip explicito de Windows con su equivalente POSIX | skills/knowledge-services/scripts/test_kairos_ventana_hogar_y_doctor.py:94; skills/knowledge-services/backends/kairos.py:266 |
| 2 | Important | abreviar_hogar solo reescribe los bloques: acciones_prioritarias copia que, detalle y arreglo y saca la ruta del hogar sin abreviar en --json y en Markdown (CWE-200) (C) | T-32 | pendiente: fix4: anonimizar en la frontera de salida de doctor, sobre todo el informe serializado | agent-kits/shared/doctor.py:3136,2835,3150 |
| 3 | Minor | quedan con el hogar la cabecera Markdown y proyecto y plugin_root en --json (CWE-200) (C) | T-32 | pendiente: fix4: misma frontera de salida | agent-kits/shared/doctor.py:3143 |
| 4 | Minor | la sustitucion por ~ no exige separador tras el hogar: anabel sale como ~bel y un HOME con barra final da ~.claude (B) | T-32 | pendiente: fix4: exigir separador o fin de cadena | agent-kits/shared/doctor.py:3127; skills/knowledge-services/backends/kairos.py:146 |
| 5 | Minor | no se abrevian nombres cortos 8.3 del hogar: una entrada de PATH con el nombre corto llega a la causa del dead-letter (CWE-532) (C) | T-32 | pendiente: fix4: considerar tambien la forma corta y larga del hogar | skills/knowledge-services/backends/kairos.py:146,2647; skills/knowledge-services/scripts/knowledge-sync.py:211 |
| 6 | Minor | una asercion del fix1 con b/./ ya no comprueba nada: un mutante que lance la ruta sin normalizar pasaria (A) | T-32 | pendiente: fix4: asercion sobre la ruta lanzada exacta | skills/knowledge-services/scripts/test_kairos_ruta_resuelta_y_toca_por_lista_blanca.py:57 |

Selección (`review-lens-select`, `d7b1231..2645ec5`): C marcada · D no marcada.
Lentes: A con hallazgos · B con hallazgos · C con hallazgos · D no aplica. Resultado: 0 Critical, 2 Important, 4 Minor. Por tarea: T-32 con hallazgos.
<!-- fin del registro de revisión -->

## Revisión de dos lentes — intento 5: T-32 - fix4 corrige 5 de los 6 hallazgos del intento 4; 1 Important nuevo (el panel pierde el alcance por anonimizar antes de proyectar) y el Minor de la asercion con punto sigue - ciclo 2 (T-32)

**Veredicto del plugin**: gaps (T-32)

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-32"],"hallazgos":[{"correccion":"fix5: proyectar el panel desde el informe crudo y anonimizar solo --json y Markdown; test con la raiz bajo HOME sin scope_mismatch","estado":"pendiente","evidencia":"agent-kits/shared/doctor.py:3240; agent-kits/shared/diagnostic-report.py:81,146","gap":"regresion del fix4: abreviar_hogar corre antes de --panel-json, la proyeccion calcula scope_key sobre ~/proyecto y consume con la raiz real devuelve scope_mismatch en todo proyecto dentro del hogar","grado":"Important","id":"H1","origen":["B"],"reclasificado_desde":null,"tareas":["T-32"]},{"correccion":"fix5: construir la entrada como cadena con el punto y afirmar que lo lleva antes de comparar","estado":"pendiente","evidencia":"skills/knowledge-services/scripts/test_kairos_ruta_resuelta_y_toca_por_lista_blanca.py:47,54","gap":"el hallazgo 6 del intento 4 sigue: pathlib quita el punto al construir la ruta, la entrada nunca lleva /./ y la asercion queda vacia","grado":"Minor","id":"H2","origen":["A","B"],"reclasificado_desde":null,"tareas":["T-32"]}],"id":"R5:T-32","intento":5,"lentes":{"A":"hallazgos","B":"hallazgos","C":"sin-hallazgos","D":"no-aplica"},"registro":"revision","resultado":{"T-32":"con-hallazgos"},"seleccion":{"C":{"marcada":true,"motivo":"marcada a mano: el diff toca la redaccion de secretos y la anonimizacion de rutas personales"},"D":{"marcada":false,"motivo":"sin motivos de rendimiento"},"rango":"2645ec5..66f4c31"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Important | regresion del fix4: abreviar_hogar corre antes de --panel-json, la proyeccion calcula scope_key sobre ~/proyecto y consume con la raiz real devuelve scope_mismatch en todo proyecto dentro del hogar (B) | T-32 | pendiente: fix5: proyectar el panel desde el informe crudo y anonimizar solo --json y Markdown; test con la raiz bajo HOME sin scope_mismatch | agent-kits/shared/doctor.py:3240; agent-kits/shared/diagnostic-report.py:81,146 |
| 2 | Minor | el hallazgo 6 del intento 4 sigue: pathlib quita el punto al construir la ruta, la entrada nunca lleva /./ y la asercion queda vacia (A, B) | T-32 | pendiente: fix5: construir la entrada como cadena con el punto y afirmar que lo lleva antes de comparar | skills/knowledge-services/scripts/test_kairos_ruta_resuelta_y_toca_por_lista_blanca.py:47,54 |

Selección (`review-lens-select`, `2645ec5..66f4c31`): C marcada · D no marcada.
Lentes: A con hallazgos · B con hallazgos · C sin hallazgos · D no aplica. Resultado: 0 Critical, 1 Important, 1 Minor. Por tarea: T-32 con hallazgos.
<!-- fin del registro de revisión -->

## Revisión de dos lentes — intento 1: T-30 y T-31 - corpus 9881e52 y revendorizacion correctos y sin ReDoS; 1 Important (las formas nuevas dejan salir el secreto de una asignacion pegada) y 2 Minor (T-30, T-31)

**Veredicto del plugin**: gaps (T-31)

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-30","T-31"],"hallazgos":[{"correccion":"fix1: no saltar un nombre sensible cuyo valor acaba despues de la posicion; casos de regresion con las 5 reproducciones y aviso a Kairos para su corpus","estado":"pendiente","evidencia":"agent-kits/shared/redact.py:1697,1542-1563,1624,959-968","gap":"las formas nuevas set, Set-Item Env, os.environ y la llave de placeholder absorben la cabecera de otra asignacion sensible y su secreto sale, cuando la base lo redactaba (CWE-532); el oraculo 9881e52 hace lo mismo","grado":"Important","id":"H1","origen":["C"],"reclasificado_desde":null,"tareas":["T-31"]},{"correccion":"fix1: cubrirlas en el cliente, sobre-redactar es aceptable, y proponerlas al corpus de Kairos","estado":"pendiente","evidencia":"agent-kits/shared/redact.py:503,1542,1553,1557-1563","gap":"variantes cercanas que salen en base y en HEAD: atributo entre key y value, CDATA, value de Spring, Set-Item Env con barra, os.environ con signo igual pequeno o de ancho completo (CWE-532)","grado":"Minor","id":"H2","origen":["C"],"reclasificado_desde":null,"tareas":["T-31"]},{"correccion":"fix1: corregir las rutas de la Verificacion","estado":"pendiente","evidencia":"docs/roadmap/2026-12-16-kairos-cliente/tasks.md:1475","gap":"la Verificacion cita tests/test_context_footprint.py y tests/test_source_snapshot.py, que viven en agent-kits/shared, y el comando literal no corre ningun test","grado":"Minor","id":"H3","origen":["A"],"reclasificado_desde":null,"tareas":["T-30"]}],"id":"R1:T-30,T-31","intento":1,"lentes":{"A":"hallazgos","B":"sin-hallazgos","C":"hallazgos","D":"no-aplica"},"registro":"revision","resultado":{"T-30":"limpia","T-31":"con-hallazgos"},"seleccion":{"C":{"marcada":true,"motivo":"marcada a mano: el diff toca la redaccion de secretos y la anonimizacion de rutas personales"},"D":{"marcada":false,"motivo":"sin motivos de rendimiento"},"rango":"2645ec5..66f4c31"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Important | las formas nuevas set, Set-Item Env, os.environ y la llave de placeholder absorben la cabecera de otra asignacion sensible y su secreto sale, cuando la base lo redactaba (CWE-532); el oraculo 9881e52 hace lo mismo (C) | T-31 | pendiente: fix1: no saltar un nombre sensible cuyo valor acaba despues de la posicion; casos de regresion con las 5 reproducciones y aviso a Kairos para su corpus | agent-kits/shared/redact.py:1697,1542-1563,1624,959-968 |
| 2 | Minor | variantes cercanas que salen en base y en HEAD: atributo entre key y value, CDATA, value de Spring, Set-Item Env con barra, os.environ con signo igual pequeno o de ancho completo (CWE-532) (C) | T-31 | pendiente: fix1: cubrirlas en el cliente, sobre-redactar es aceptable, y proponerlas al corpus de Kairos | agent-kits/shared/redact.py:503,1542,1553,1557-1563 |
| 3 | Minor | la Verificacion cita tests/test_context_footprint.py y tests/test_source_snapshot.py, que viven en agent-kits/shared, y el comando literal no corre ningun test (A) | T-30 | pendiente: fix1: corregir las rutas de la Verificacion | docs/roadmap/2026-12-16-kairos-cliente/tasks.md:1475 |

Selección (`review-lens-select`, `2645ec5..66f4c31`): C marcada · D no marcada.
Lentes: A con hallazgos · B sin hallazgos · C con hallazgos · D no aplica. Resultado: 0 Critical, 1 Important, 2 Minor. Por tarea: T-30 limpia, T-31 con hallazgos.
<!-- fin del registro de revisión -->

## Revisión de dos lentes — intento 6: T-32 - fix5 corrige el Important del panel y la asercion con punto; 0 Critical ni Important, 2 Minor (asercion debil del alcance y scope_key sin sal) - ultimo intento del ciclo 2 (T-32)

Pendiente de revisión; sin veredicto.

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-32"],"hallazgos":[{"correccion":"afirmar status accepted","estado":"pendiente","evidencia":"agent-kits/shared/test_doctor.py:69","gap":"la asercion del test nuevo del panel solo exige distinto de scope_mismatch y pasaria con incompatible o scope_unbound","grado":"Minor","id":"H1","origen":["B"],"reclasificado_desde":null,"tareas":["T-32"]},{"correccion":"HMAC con sal local o id de alcance aleatorio persistido","estado":"pendiente","evidencia":"agent-kits/shared/doctor.py:3240,3251; agent-kits/shared/diagnostic-report.py:35-38","gap":"--panel-json publica scope_key como sha256 sin sal de la raiz real, que contiene el usuario y es adivinable por diccionario (CWE-760)","grado":"Minor","id":"H2","origen":["C"],"reclasificado_desde":null,"tareas":["T-32"]}],"id":"R6:T-32","intento":6,"lentes":{"A":"sin-hallazgos","B":"hallazgos","C":"hallazgos","D":"no-aplica"},"registro":"revision","resultado":{"T-32":"limpia"},"seleccion":{"C":{"marcada":true,"motivo":"marcada a mano: el diff toca la redaccion de secretos y la anonimizacion de rutas personales"},"D":{"marcada":false,"motivo":"sin motivos de rendimiento"},"rango":"66f4c31..bea9c2d"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Minor | la asercion del test nuevo del panel solo exige distinto de scope_mismatch y pasaria con incompatible o scope_unbound (B) | T-32 | pendiente: afirmar status accepted | agent-kits/shared/test_doctor.py:69 |
| 2 | Minor | --panel-json publica scope_key como sha256 sin sal de la raiz real, que contiene el usuario y es adivinable por diccionario (CWE-760) (C) | T-32 | pendiente: HMAC con sal local o id de alcance aleatorio persistido | agent-kits/shared/doctor.py:3240,3251; agent-kits/shared/diagnostic-report.py:35-38 |

Selección (`review-lens-select`, `66f4c31..bea9c2d`): C marcada · D no marcada.
Lentes: A sin hallazgos · B con hallazgos · C con hallazgos · D no aplica. Resultado: 0 Critical, 0 Important, 2 Minor. Por tarea: T-32 limpia.
<!-- fin del registro de revisión -->

## Revisión de dos lentes — intento 2: T-30 - rutas de la Verificacion corregidas; sin hallazgos (T-30)

**Veredicto del plugin**: limpio

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-30"],"hallazgos":[],"id":"R2:T-30","intento":2,"lentes":{"A":"sin-hallazgos","B":"sin-hallazgos","C":"sin-hallazgos","D":"no-aplica"},"registro":"revision","resultado":{"T-30":"limpia"},"seleccion":{"C":{"marcada":true,"motivo":"marcada a mano: el diff toca la redaccion de secretos y la anonimizacion de rutas personales"},"D":{"marcada":false,"motivo":"sin motivos de rendimiento"},"rango":"66f4c31..bea9c2d"},"version":1}
```

Selección (`review-lens-select`, `66f4c31..bea9c2d`): C marcada · D no marcada.
Lentes: A sin hallazgos · B sin hallazgos · C sin hallazgos · D no aplica. Resultado: 0 Critical, 0 Important, 0 Minor. Por tarea: T-30 limpia.
<!-- fin del registro de revisión -->

## Revisión de dos lentes — intento 2: T-31 - fix1 corrige la cabecera absorbida y las variantes; 2 Important nuevos (regresion con cabecera pegada al valor y ReDoS en la forma XML) y 2 Minor (T-31)

**Veredicto del plugin**: gaps (T-31)

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-31"],"hallazgos":[{"correccion":"fix2: acortar solo si la cabecera anidada empieza en un limite real; si no, redactar el exterior hasta el fin de esa cabecera; casos de test y fuzz con prefijo pegado","estado":"pendiente","evidencia":"agent-kits/shared/redact.py:1727-1732,1846-1849","gap":"regresion del fix1: un valor cuyo texto forma un nombre sensible seguido de igual o dos puntos se toma como cabecera anidada desde inicio_valor o pegada a caracteres de nombre, el exterior no se redacta y el secreto sale; 7 ejemplos en el informe de la revision (CWE-532)","grado":"Important","id":"H1","origen":["B","C"],"reclasificado_desde":null,"tareas":["T-31"]},{"correccion":"fix2: acotar o anclar la repeticion, o trocear por etiqueta; caso de coste lineal con esta forma","estado":"pendiente","evidencia":"agent-kits/shared/redact.py:1563-1566","gap":"ReDoS cuadratico en _FORMA_XML_AJUSTE_RE: la repeticion de atributos intermedios no esta acotada ni anclada a la etiqueta y un atributo key con nombre sensible repetido cuesta O(N2), 77 s a 200k caracteres (CWE-1333)","grado":"Important","id":"H2","origen":["C"],"reclasificado_desde":null,"tareas":["T-31"]},{"correccion":"fix2: reconcile de T-05","estado":"pendiente","evidencia":"docs/roadmap/2026-12-16-kairos-cliente/tasks.md:267","gap":"T-05 cancelada sin Cerrada: el reconcile solo cubrio las 11 del replan y la Fase 2 no se archiva","grado":"Minor","id":"H3","origen":["A"],"reclasificado_desde":null,"tareas":["T-31"]},{"correccion":"fix2: comparar con expect normalizando el marcador o exigir que el contenido privado no aparezca","estado":"pendiente","evidencia":"agent-kits/shared/test_redact_para.py:168-176","gap":"dos payload_cases cumplidos no comprueban nada: must_remove vacio y sin comparar con expect","grado":"Minor","id":"H4","origen":["B"],"reclasificado_desde":null,"tareas":["T-31"]}],"id":"R2:T-31","intento":2,"lentes":{"A":"hallazgos","B":"hallazgos","C":"hallazgos","D":"no-aplica"},"registro":"revision","resultado":{"T-31":"con-hallazgos"},"seleccion":{"C":{"marcada":true,"motivo":"marcada a mano: el diff toca la redaccion de secretos y la anonimizacion de rutas personales"},"D":{"marcada":false,"motivo":"sin motivos de rendimiento"},"rango":"66f4c31..bea9c2d"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Important | regresion del fix1: un valor cuyo texto forma un nombre sensible seguido de igual o dos puntos se toma como cabecera anidada desde inicio_valor o pegada a caracteres de nombre, el exterior no se redacta y el secreto sale; 7 ejemplos en el informe de la revision (CWE-532) (B, C) | T-31 | pendiente: fix2: acortar solo si la cabecera anidada empieza en un limite real; si no, redactar el exterior hasta el fin de esa cabecera; casos de test y fuzz con prefijo pegado | agent-kits/shared/redact.py:1727-1732,1846-1849 |
| 2 | Important | ReDoS cuadratico en _FORMA_XML_AJUSTE_RE: la repeticion de atributos intermedios no esta acotada ni anclada a la etiqueta y un atributo key con nombre sensible repetido cuesta O(N2), 77 s a 200k caracteres (CWE-1333) (C) | T-31 | pendiente: fix2: acotar o anclar la repeticion, o trocear por etiqueta; caso de coste lineal con esta forma | agent-kits/shared/redact.py:1563-1566 |
| 3 | Minor | T-05 cancelada sin Cerrada: el reconcile solo cubrio las 11 del replan y la Fase 2 no se archiva (A) | T-31 | pendiente: fix2: reconcile de T-05 | docs/roadmap/2026-12-16-kairos-cliente/tasks.md:267 |
| 4 | Minor | dos payload_cases cumplidos no comprueban nada: must_remove vacio y sin comparar con expect (B) | T-31 | pendiente: fix2: comparar con expect normalizando el marcador o exigir que el contenido privado no aparezca | agent-kits/shared/test_redact_para.py:168-176 |

Selección (`review-lens-select`, `66f4c31..bea9c2d`): C marcada · D no marcada.
Lentes: A con hallazgos · B con hallazgos · C con hallazgos · D no aplica. Resultado: 0 Critical, 2 Important, 2 Minor. Por tarea: T-31 con hallazgos.
<!-- fin del registro de revisión -->

## Revisión de dos lentes — intento 3: T-31 - fix2 cierra la cabecera pegada y el ReDoS; 2 Important (placeholder tras comilla escapada y tope XML por debajo del servidor) y 3 Minor - bucle de 3 agotado (T-31)

**Veredicto del plugin**: gaps (T-31)

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-31"],"hallazgos":[{"correccion":"la via legado salta la llave de un placeholder abierto como la via principal; caso de test y fuzz con comilla escapada y placeholder","estado":"pendiente","evidencia":"agent-kits/shared/redact.py:982-987,1720-1726,1828","gap":"regresion del fix2: al reabrir el valor de una cabecera anidada con comilla escapada entra en la via legado de _fin_sin_comillas, que corta en la llave de un placeholder; la cabecera siguiente se salta y la cola de su valor sale en claro, y el oraculo no detecta la salida (CWE-532)","grado":"Important","id":"H1","origen":["C"],"reclasificado_desde":null,"tareas":["T-31"]},{"correccion":"recorrer los atributos de cada etiqueta en una pasada lineal o al menos el tope del servidor","estado":"pendiente","evidencia":"agent-kits/shared/redact.py:1560-1564","gap":"el tope de 8 atributos intermedios en la forma XML queda por debajo de los 16 del oraculo: con 9 a 16 el secreto sale y el oraculo detecta entrada y salida, incumpliendo el contrato de paso por el comprobador (CWE-532)","grado":"Important","id":"H2","origen":["B","C"],"reclasificado_desde":null,"tareas":["T-31"]},{"correccion":"contar el marcador como contexto en la ventana de entropia","estado":"pendiente","evidencia":"agent-kits/shared/redact.py:1550-1556,1955-1970","gap":"al redactar el valor exterior entero o absorberlo set -x con nombre en minusculas, la ventana de entropia pierde la palabra de contexto y valores de alta entropia que antes se tapaban por cercania salen (15 de 40000 en fuzz)","grado":"Minor","id":"H3","origen":["B","C"],"reclasificado_desde":null,"tareas":["T-31"]},{"correccion":"analizar el resto del valor tras la comilla prematura","estado":"pendiente","evidencia":"agent-kits/shared/redact.py:1561-1564","gap":"con XML mal formado (comilla del mismo tipo dentro de value con atributos intermedios) el valor termina en esa comilla y la asignacion interior se salta; heredado del fix1","grado":"Minor","id":"H4","origen":["C"],"reclasificado_desde":null,"tareas":["T-31"]},{"correccion":"copiar el tramo antes del marcador o no aplicar hueco_mixto si esta reabierta","estado":"pendiente","evidencia":"agent-kits/shared/redact.py:1724-1727,1807-1811","gap":"en una cabecera reabierta la rama hueco_mixto no copia el texto entre posicion y la comilla y pega dos marcadores; perdida de texto sin fuga","grado":"Minor","id":"H5","origen":["B"],"reclasificado_desde":null,"tareas":["T-31"]}],"id":"R3:T-31","intento":3,"lentes":{"A":"sin-hallazgos","B":"hallazgos","C":"hallazgos","D":"no-aplica"},"registro":"revision","resultado":{"T-31":"con-hallazgos"},"seleccion":{"C":{"marcada":true,"motivo":"marcada a mano: el diff toca la redaccion de secretos"},"D":{"marcada":false,"motivo":"sin motivos de rendimiento"},"rango":"3fb0e4f..4308e4f"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Important | regresion del fix2: al reabrir el valor de una cabecera anidada con comilla escapada entra en la via legado de _fin_sin_comillas, que corta en la llave de un placeholder; la cabecera siguiente se salta y la cola de su valor sale en claro, y el oraculo no detecta la salida (CWE-532) (C) | T-31 | pendiente: la via legado salta la llave de un placeholder abierto como la via principal; caso de test y fuzz con comilla escapada y placeholder | agent-kits/shared/redact.py:982-987,1720-1726,1828 |
| 2 | Important | el tope de 8 atributos intermedios en la forma XML queda por debajo de los 16 del oraculo: con 9 a 16 el secreto sale y el oraculo detecta entrada y salida, incumpliendo el contrato de paso por el comprobador (CWE-532) (B, C) | T-31 | pendiente: recorrer los atributos de cada etiqueta en una pasada lineal o al menos el tope del servidor | agent-kits/shared/redact.py:1560-1564 |
| 3 | Minor | al redactar el valor exterior entero o absorberlo set -x con nombre en minusculas, la ventana de entropia pierde la palabra de contexto y valores de alta entropia que antes se tapaban por cercania salen (15 de 40000 en fuzz) (B, C) | T-31 | pendiente: contar el marcador como contexto en la ventana de entropia | agent-kits/shared/redact.py:1550-1556,1955-1970 |
| 4 | Minor | con XML mal formado (comilla del mismo tipo dentro de value con atributos intermedios) el valor termina en esa comilla y la asignacion interior se salta; heredado del fix1 (C) | T-31 | pendiente: analizar el resto del valor tras la comilla prematura | agent-kits/shared/redact.py:1561-1564 |
| 5 | Minor | en una cabecera reabierta la rama hueco_mixto no copia el texto entre posicion y la comilla y pega dos marcadores; perdida de texto sin fuga (B) | T-31 | pendiente: copiar el tramo antes del marcador o no aplicar hueco_mixto si esta reabierta | agent-kits/shared/redact.py:1724-1727,1807-1811 |

Selección (`review-lens-select`, `3fb0e4f..4308e4f`): C marcada · D no marcada.
Lentes: A sin hallazgos · B con hallazgos · C con hallazgos · D no aplica. Resultado: 0 Critical, 2 Important, 3 Minor. Por tarea: T-31 con hallazgos.
<!-- fin del registro de revisión -->

## Revisión de dos lentes — intento 4: T-31 ciclo 2 - propiedad y red de seguridad; 4 Important (coste cuadratico XML, diferencial en la reapertura, XML del motor y salto de 1 MiB, private sin cerrar) y 2 Minor — ciclo 2, abierto con OK del usuario: «Ciclo nuevo con propiedad» (T-31)

**Veredicto del plugin**: gaps (T-31)

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-31"],"hallazgos":[{"correccion":"emparejar cada nombre con su value una sola vez por etiqueta y no recorrer el tramo intermedio por forma; caso de coste con muchos key y un value final en el test de linealidad","estado":"pendiente","evidencia":"agent-kits/shared/redact.py:1611,1874,1886-1887","gap":"el recorrido XML del arreglo de G2 es cuadratico: cada atributo key o name genera una forma cuyo inicio es el value posterior y por cada forma se copia y se aplica sub sobre todo el tramo intermedio; con muchos key repetidos y un value al final, 20k 0,36 s, 40k 1,59 s, 80k 5,75 s de CPU (medido), cuando la referencia y el servidor son lineales (CWE-407)","grado":"Important","id":"H1","origen":["C"],"reclasificado_desde":null,"tareas":["T-31"]},{"correccion":"la reapertura no consume el nombre de la asignacion siguiente; las dos formas minimizadas como casos del diferencial y un generador del fuzz que las cubra","estado":"pendiente","evidencia":"agent-kits/shared/redact.py:1840-1843,1970","gap":"la propiedad (b) no se cumple: la reapertura de una cabecera consume el nombre de la asignacion siguiente y esa asignacion se salta, asi que dos formas (cabecera Authorization repetida antes de una asignacion con valor tras comilla inversa, y cabecera X-Api-Key con valor entrecomillado seguido de igual de ancho completo) dejan en claro un valor que 66f4c31 redactaba; heredado de un ciclo anterior y no cerrado por este, y el oraculo no lo ve porque el servidor da la misma salida (CWE-212)","grado":"Important","id":"H2","origen":["C"],"reclasificado_desde":null,"tareas":["T-31"]},{"correccion":"recuperar en el motor propio la cobertura XML de la referencia (forma sin etiqueta y angulos en atributos) en una pasada lineal, y por encima de MAX_TEXT fallar cerrado con codigo propio o aplicar la red por tramos de linea; decidir sobre la entrada original, con test por encima de 1 MiB","estado":"pendiente","evidencia":"agent-kits/shared/redact.py:1574,1596,2237","gap":"por encima de MAX_TEXT la red de seguridad se omite, y el tamano se mide sobre el texto ya redactado; al quitar la forma XML de ajuste el motor propio ya no ve key y value sin etiqueta ni atributos con angulos dentro, asi que en textos de mas de 1 MiB (claude-mem y Kwipu via _projection.clean) el valor sale en claro cuando 66f4c31 lo redactaba; ademas esas formas hacen fallar cerrado entradas que la referencia redactaba (CWE-636)","grado":"Important","id":"H3","origen":["A","B","C"],"reclasificado_desde":null,"tareas":["T-31"]},{"correccion":"detectar una apertura private sin cierre en la entrada original antes de redactar y fallar cerrado siempre con bloque_privado; reducir la lista de saltos a lo que de verdad falla cerrado y corregir la justificacion","estado":"pendiente","evidencia":"agent-kits/shared/test_redact_para.py:91,122; docs/roadmap/2026-12-16-kairos-cliente/tasks.md:1563","gap":"un bloque private sin cerrar dentro del valor de una clave secreta no falla cerrado: el valor se redacta, el marcador de apertura desaparece con el y lo posterior sale en claro, incluido contenido que el corpus pone en must_remove (2 de los 14 casos saltados y 4 payloads); la lista cerrada de saltos se justifica en test y ledger con un fallo cerrado que no ocurre (CWE-359)","grado":"Important","id":"H4","origen":["A","B"],"reclasificado_desde":null,"tareas":["T-31"]},{"correccion":"test que monta un arbol de hooks con la copia alterada (sha distinto o import de red) y exige el fallo del escaneo de egress","estado":"pendiente","evidencia":"tests/test_hook_network_egress.py:852","gap":"la excepcion de egress para la copia vendorizada esta condicionada por ruta, sha256 y AST, pero ningun test comprueba que la condicion este conectada: un mutante que la exime sin condicion sobrevive a la suite","grado":"Minor","id":"H5","origen":["A","B"],"reclasificado_desde":null,"tareas":["T-31"]},{"correccion":"actualizar la nota a 1002 casos y 21 payloads de 25aa40a","estado":"pendiente","evidencia":"agent-kits/shared/fixtures/redaction-server-copy.json","gap":"la nota de fixtures/redaction-server-copy.json sigue describiendo el corpus anterior (744 casos y 13 payloads) en vez del v2 de 25aa40a","grado":"Minor","id":"H6","origen":["A"],"reclasificado_desde":null,"tareas":["T-31"]}],"id":"R4:T-31","intento":4,"lentes":{"A":"hallazgos","B":"hallazgos","C":"hallazgos","D":"no-aplica"},"registro":"revision","resultado":{"T-31":"con-hallazgos"},"seleccion":{"C":{"marcada":true,"motivo":"marcada a mano: el diff toca la redaccion de secretos"},"D":{"marcada":false,"motivo":"sin motivos de rendimiento; el coste lo midio la lente C"},"rango":"36fdaf6..2558d86"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Important | el recorrido XML del arreglo de G2 es cuadratico: cada atributo key o name genera una forma cuyo inicio es el value posterior y por cada forma se copia y se aplica sub sobre todo el tramo intermedio; con muchos key repetidos y un value al final, 20k 0,36 s, 40k 1,59 s, 80k 5,75 s de CPU (medido), cuando la referencia y el servidor son lineales (CWE-407) (C) | T-31 | pendiente: emparejar cada nombre con su value una sola vez por etiqueta y no recorrer el tramo intermedio por forma; caso de coste con muchos key y un value final en el test de linealidad | agent-kits/shared/redact.py:1611,1874,1886-1887 |
| 2 | Important | la propiedad (b) no se cumple: la reapertura de una cabecera consume el nombre de la asignacion siguiente y esa asignacion se salta, asi que dos formas (cabecera Authorization repetida antes de una asignacion con valor tras comilla inversa, y cabecera X-Api-Key con valor entrecomillado seguido de igual de ancho completo) dejan en claro un valor que 66f4c31 redactaba; heredado de un ciclo anterior y no cerrado por este, y el oraculo no lo ve porque el servidor da la misma salida (CWE-212) (C) | T-31 | pendiente: la reapertura no consume el nombre de la asignacion siguiente; las dos formas minimizadas como casos del diferencial y un generador del fuzz que las cubra | agent-kits/shared/redact.py:1840-1843,1970 |
| 3 | Important | por encima de MAX_TEXT la red de seguridad se omite, y el tamano se mide sobre el texto ya redactado; al quitar la forma XML de ajuste el motor propio ya no ve key y value sin etiqueta ni atributos con angulos dentro, asi que en textos de mas de 1 MiB (claude-mem y Kwipu via _projection.clean) el valor sale en claro cuando 66f4c31 lo redactaba; ademas esas formas hacen fallar cerrado entradas que la referencia redactaba (CWE-636) (A, B, C) | T-31 | pendiente: recuperar en el motor propio la cobertura XML de la referencia (forma sin etiqueta y angulos en atributos) en una pasada lineal, y por encima de MAX_TEXT fallar cerrado con codigo propio o aplicar la red por tramos de linea; decidir sobre la entrada original, con test por encima de 1 MiB | agent-kits/shared/redact.py:1574,1596,2237 |
| 4 | Important | un bloque private sin cerrar dentro del valor de una clave secreta no falla cerrado: el valor se redacta, el marcador de apertura desaparece con el y lo posterior sale en claro, incluido contenido que el corpus pone en must_remove (2 de los 14 casos saltados y 4 payloads); la lista cerrada de saltos se justifica en test y ledger con un fallo cerrado que no ocurre (CWE-359) (A, B) | T-31 | pendiente: detectar una apertura private sin cierre en la entrada original antes de redactar y fallar cerrado siempre con bloque_privado; reducir la lista de saltos a lo que de verdad falla cerrado y corregir la justificacion | agent-kits/shared/test_redact_para.py:91,122; docs/roadmap/2026-12-16-kairos-cliente/tasks.md:1563 |
| 5 | Minor | la excepcion de egress para la copia vendorizada esta condicionada por ruta, sha256 y AST, pero ningun test comprueba que la condicion este conectada: un mutante que la exime sin condicion sobrevive a la suite (A, B) | T-31 | pendiente: test que monta un arbol de hooks con la copia alterada (sha distinto o import de red) y exige el fallo del escaneo de egress | tests/test_hook_network_egress.py:852 |
| 6 | Minor | la nota de fixtures/redaction-server-copy.json sigue describiendo el corpus anterior (744 casos y 13 payloads) en vez del v2 de 25aa40a (A) | T-31 | pendiente: actualizar la nota a 1002 casos y 21 payloads de 25aa40a | agent-kits/shared/fixtures/redaction-server-copy.json |

Selección (`review-lens-select`, `36fdaf6..2558d86`): C marcada · D no marcada.
Lentes: A con hallazgos · B con hallazgos · C con hallazgos · D no aplica. Resultado: 0 Critical, 4 Important, 2 Minor. Por tarea: T-31 con hallazgos.
<!-- fin del registro de revisión -->

## Revisión de dos lentes — intento 5: T-31 ciclo 2 - I1 a I4 corregidos; 4 Important (serie XML cortada, comilla sin cierre reabierta, cache de comillas, private en profundidad y estructuras) y 2 Minor (T-31)

**Veredicto del plugin**: gaps (T-31)

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-31"],"hallazgos":[{"correccion":"emparejar dentro de la etiqueta sin tope de distancia en una pasada lineal; generador del fuzz con huecos largos, atributos sin comillas y value antes de key","estado":"pendiente","evidencia":"agent-kits/shared/redact.py:1601-1622,1665-1686","gap":"el arreglo de I1 corta la serie de atributos a 200 caracteres y ya no empareja value dentro de la etiqueta: value y key secreta separados por mas de 200 caracteres de atributos dejan el valor en claro, el servidor no lo detecta y 66f4c31 lo redactaba (CWE-212)","grado":"Important","id":"H1","origen":["B","C"],"reclasificado_desde":null,"tareas":["T-31"]},{"correccion":"si el comprobador vendorizado rechaza la entrada original, fallar cerrado con el mismo codigo; quitar el salto cuando la comilla no esta dentro de lo sustituido","estado":"pendiente","evidencia":"agent-kits/shared/redact.py:1892-1909,2005","gap":"regresion del arreglo de I2: una cabecera reabierta con comilla sin cierre fuera de lo ya sustituido se salta con continue y su valor sale; el servidor rechaza esa entrada y la base fallaba cerrado (CWE-636)","grado":"Important","id":"H2","origen":["B"],"reclasificado_desde":null,"tareas":["T-31"]},{"correccion":"una sola funcion de clave para la cache usada por _comilla_cierra y _fin_cadena_pegada","estado":"pendiente","evidencia":"agent-kits/shared/redact.py:1836,1895,1908","gap":"la cache de comillas guarda la triple sin cierre con la clave de la simple, y una asignacion posterior con cadena pegada se corta en el primer espacio: sale la cola de su valor; la base fallaba cerrado (CWE-212)","grado":"Important","id":"H3","origen":["B"],"reclasificado_desde":null,"tareas":["T-31"]},{"correccion":"decidir la apertura sin cierre con la propia funcion del comprobador vendorizado sobre la entrada original y sobre la estructura serializada, en todas las vias de envio","estado":"pendiente","evidencia":"agent-kits/shared/redact.py:2368,2376,2574-2578,2604,2614-2616","gap":"la clase I4 sigue abierta: un private sin cerrar escapa a la validacion previa a profundidad JSON 7 o mas, dentro de una clave con token, en el sufijo de un argv de curl, y en redactar_estructura_para y preparar_envio, que no validan; lo posterior sale en claro (CWE-359)","grado":"Important","id":"H4","origen":["B","C"],"reclasificado_desde":null,"tareas":["T-31"]},{"correccion":"volver a 1 MiB las formas que no crecen","estado":"pendiente","evidencia":"agent-kits/shared/test_redact_para.py:1686-1688","gap":"los tests de coste lineal pasaron de 1 MiB a 512 KiB con la misma cota de CPU, aunque dos de las tres formas no crecen y caben a 1 MiB","grado":"Minor","id":"H5","origen":["B"],"reclasificado_desde":null,"tareas":["T-31"]},{"correccion":"restaurar las decisiones en lineas breves y apuntar cada RED recortada a su commit","estado":"pendiente","evidencia":"docs/roadmap/2026-12-16-kairos-cliente/tasks.md:1504-1533","gap":"la condensacion de T-31 perdio decisiones (redaccion del coordinador, 38 casos de sobre-redaccion, vendorizar el comprobador, nota de la replica y campo Notas) y recorto lineas RED sin puntero al commit completo","grado":"Minor","id":"H6","origen":["A"],"reclasificado_desde":null,"tareas":["T-31"]}],"id":"R5:T-31","intento":5,"lentes":{"A":"hallazgos","B":"hallazgos","C":"hallazgos","D":"no-aplica"},"registro":"revision","resultado":{"T-31":"con-hallazgos"},"seleccion":{"C":{"marcada":true,"motivo":"marcada a mano: el diff toca la redaccion de secretos"},"D":{"marcada":false,"motivo":"el coste lo midieron B y C"},"rango":"cff96b3..395c013"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Important | el arreglo de I1 corta la serie de atributos a 200 caracteres y ya no empareja value dentro de la etiqueta: value y key secreta separados por mas de 200 caracteres de atributos dejan el valor en claro, el servidor no lo detecta y 66f4c31 lo redactaba (CWE-212) (B, C) | T-31 | pendiente: emparejar dentro de la etiqueta sin tope de distancia en una pasada lineal; generador del fuzz con huecos largos, atributos sin comillas y value antes de key | agent-kits/shared/redact.py:1601-1622,1665-1686 |
| 2 | Important | regresion del arreglo de I2: una cabecera reabierta con comilla sin cierre fuera de lo ya sustituido se salta con continue y su valor sale; el servidor rechaza esa entrada y la base fallaba cerrado (CWE-636) (B) | T-31 | pendiente: si el comprobador vendorizado rechaza la entrada original, fallar cerrado con el mismo codigo; quitar el salto cuando la comilla no esta dentro de lo sustituido | agent-kits/shared/redact.py:1892-1909,2005 |
| 3 | Important | la cache de comillas guarda la triple sin cierre con la clave de la simple, y una asignacion posterior con cadena pegada se corta en el primer espacio: sale la cola de su valor; la base fallaba cerrado (CWE-212) (B) | T-31 | pendiente: una sola funcion de clave para la cache usada por _comilla_cierra y _fin_cadena_pegada | agent-kits/shared/redact.py:1836,1895,1908 |
| 4 | Important | la clase I4 sigue abierta: un private sin cerrar escapa a la validacion previa a profundidad JSON 7 o mas, dentro de una clave con token, en el sufijo de un argv de curl, y en redactar_estructura_para y preparar_envio, que no validan; lo posterior sale en claro (CWE-359) (B, C) | T-31 | pendiente: decidir la apertura sin cierre con la propia funcion del comprobador vendorizado sobre la entrada original y sobre la estructura serializada, en todas las vias de envio | agent-kits/shared/redact.py:2368,2376,2574-2578,2604,2614-2616 |
| 5 | Minor | los tests de coste lineal pasaron de 1 MiB a 512 KiB con la misma cota de CPU, aunque dos de las tres formas no crecen y caben a 1 MiB (B) | T-31 | pendiente: volver a 1 MiB las formas que no crecen | agent-kits/shared/test_redact_para.py:1686-1688 |
| 6 | Minor | la condensacion de T-31 perdio decisiones (redaccion del coordinador, 38 casos de sobre-redaccion, vendorizar el comprobador, nota de la replica y campo Notas) y recorto lineas RED sin puntero al commit completo (A) | T-31 | pendiente: restaurar las decisiones en lineas breves y apuntar cada RED recortada a su commit | docs/roadmap/2026-12-16-kairos-cliente/tasks.md:1504-1533 |

Selección (`review-lens-select`, `cff96b3..395c013`): C marcada · D no marcada.
Lentes: A con hallazgos · B con hallazgos · C con hallazgos · D no aplica. Resultado: 0 Critical, 4 Important, 2 Minor. Por tarea: T-31 con hallazgos.
<!-- fin del registro de revisión -->

## Revisión de dos lentes — intento 6: T-31 ciclo 2 - intento 5 corregido y clase cerrada; 0 Critical, 0 Important y 6 Minor del lado seguro (T-31)

Pendiente de revisión; sin veredicto.

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-31"],"hallazgos":[{"correccion":"comprobar las claves de primer nivel y las listas como argv igual que el resto","estado":"pendiente","evidencia":"agent-kits/shared/redact.py:2335,2340-2356","gap":"la comprobacion previa trata cualquier dict de redactar_estructura_para como payload raiz: no mira sus claves de primer nivel y parte por elementos las listas de facts, evidence y tags, asi que un private sin cerrar ahi pasa por la API publica; no se alcanza desde las vias de Kairos y el servidor tampoco lo oculta (CWE-359)","grado":"Minor","id":"H1","origen":["C"],"reclasificado_desde":null,"tareas":["T-31"]},{"correccion":"aplicar los topes de nodos y profundidad antes de la comprobacion previa","estado":"pendiente","evidencia":"agent-kits/shared/redact.py:2713-2714","gap":"la comprobacion previa recorre y serializa la estructura entera antes de aplicar los topes de nodos y profundidad: una lista de 100 000 elementos tarda 5 s en vez de 0,03 s antes de fallar cerrado (CWE-400)","grado":"Minor","id":"H2","origen":["C"],"reclasificado_desde":null,"tareas":["T-31"]},{"correccion":"dejar pasar RedaccionInvalida sin envolverla","estado":"pendiente","evidencia":"agent-kits/shared/redact.py:2384,2388","gap":"texto_excede lanzado dentro de la comprobacion previa lo recaptura el except de ValueError y sale como comprobador_rechaza; sin fuga","grado":"Minor","id":"H3","origen":["B"],"reclasificado_desde":null,"tareas":["T-31"]},{"correccion":"comprobar cada cadena por separado como hace el servidor","estado":"pendiente","evidencia":"agent-kits/shared/redact.py:2358","gap":"structured, el resto de un hecho y los metadatos se comprueban como una sola cadena JSON y no cadena a cadena como el servidor: dos campos de 619k o un JSON anidado 8 veces fallan cerrado cuando el servidor los acepta; hoy no se alcanza desde kairos","grado":"Minor","id":"H4","origen":["B"],"reclasificado_desde":null,"tareas":["T-31"]},{"correccion":"cortar antes el bucle cuando una pasada no reduce lo detectado","estado":"pendiente","evidencia":"agent-kits/shared/redact.py:2452,2464-2475","gap":"las 64 pasadas de la red multiplican el peor caso: una linea de unos 979k caracteres tarda 69 s de CPU en acabar en redaccion_inestable frente a 11 s antes","grado":"Minor","id":"H5","origen":["B"],"reclasificado_desde":null,"tareas":["T-31"]},{"correccion":"tratar _auth como clave secreta en la via de estructuras","estado":"pendiente","evidencia":"agent-kits/shared/redact.py:2713","gap":"previo, no lo introduce el diff: redactar_estructura_para deja en claro el valor de una clave _auth de npm dentro de structured, y el servidor no sanea structured (CWE-312)","grado":"Minor","id":"H6","origen":["C"],"reclasificado_desde":null,"tareas":["T-31"]}],"id":"R6:T-31","intento":6,"lentes":{"A":"sin-hallazgos","B":"hallazgos","C":"hallazgos","D":"no-aplica"},"registro":"revision","resultado":{"T-31":"limpia"},"seleccion":{"C":{"marcada":true,"motivo":"marcada a mano: el diff toca la redaccion de secretos"},"D":{"marcada":false,"motivo":"el coste lo midieron B y C"},"rango":"7b2fe18..4f30530"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Minor | la comprobacion previa trata cualquier dict de redactar_estructura_para como payload raiz: no mira sus claves de primer nivel y parte por elementos las listas de facts, evidence y tags, asi que un private sin cerrar ahi pasa por la API publica; no se alcanza desde las vias de Kairos y el servidor tampoco lo oculta (CWE-359) (C) | T-31 | pendiente: comprobar las claves de primer nivel y las listas como argv igual que el resto | agent-kits/shared/redact.py:2335,2340-2356 |
| 2 | Minor | la comprobacion previa recorre y serializa la estructura entera antes de aplicar los topes de nodos y profundidad: una lista de 100 000 elementos tarda 5 s en vez de 0,03 s antes de fallar cerrado (CWE-400) (C) | T-31 | pendiente: aplicar los topes de nodos y profundidad antes de la comprobacion previa | agent-kits/shared/redact.py:2713-2714 |
| 3 | Minor | texto_excede lanzado dentro de la comprobacion previa lo recaptura el except de ValueError y sale como comprobador_rechaza; sin fuga (B) | T-31 | pendiente: dejar pasar RedaccionInvalida sin envolverla | agent-kits/shared/redact.py:2384,2388 |
| 4 | Minor | structured, el resto de un hecho y los metadatos se comprueban como una sola cadena JSON y no cadena a cadena como el servidor: dos campos de 619k o un JSON anidado 8 veces fallan cerrado cuando el servidor los acepta; hoy no se alcanza desde kairos (B) | T-31 | pendiente: comprobar cada cadena por separado como hace el servidor | agent-kits/shared/redact.py:2358 |
| 5 | Minor | las 64 pasadas de la red multiplican el peor caso: una linea de unos 979k caracteres tarda 69 s de CPU en acabar en redaccion_inestable frente a 11 s antes (B) | T-31 | pendiente: cortar antes el bucle cuando una pasada no reduce lo detectado | agent-kits/shared/redact.py:2452,2464-2475 |
| 6 | Minor | previo, no lo introduce el diff: redactar_estructura_para deja en claro el valor de una clave _auth de npm dentro de structured, y el servidor no sanea structured (CWE-312) (C) | T-31 | pendiente: tratar _auth como clave secreta en la via de estructuras | agent-kits/shared/redact.py:2713 |

Selección (`review-lens-select`, `7b2fe18..4f30530`): C marcada · D no marcada.
Lentes: A sin hallazgos · B con hallazgos · C con hallazgos · D no aplica. Resultado: 0 Critical, 0 Important, 6 Minor. Por tarea: T-31 limpia.
<!-- fin del registro de revisión -->

## Revisión de dos lentes — intento 7: T-31 ciclo 3 - corpus deb9f62 y 6 Minor cerrados; 2 Important que fallan cerrado (corte temprano de la red, suite de codificacion) y 3 Minor — ciclo 3, abierto con OK del usuario: «Revendorizar y ciclo nuevo» (T-31)

**Veredicto del plugin**: gaps (T-31)

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-31"],"hallazgos":[{"correccion":"medir el progreso por lo detectado o por cambio de texto, no por caracteres sin marcador; casos de marcadores contiguos y bloques cerrados seguidos","estado":"pendiente","evidencia":"agent-kits/shared/redact.py:2489-2504","gap":"el corte temprano de la red mide el progreso como caracteres sin marcador; si una pasada del servidor solo fusiona marcadores contiguos no baja y salta redaccion_inestable en entradas que antes convergian y el servidor acepta sin ocultar (password con dos bloques private cerrados seguidos o dos marcadores seguidos); falla cerrado sin fuga pero rechaza texto ya redactado de journal y outbox","grado":"Important","id":"H1","origen":["B"],"reclasificado_desde":null,"tareas":["T-31"]},{"correccion":"exencion nominal por ruta y sha256 fijado en el bloque compartido es_pieza, replicada literal en el linter y en el test; la copia no se edita","estado":"pendiente","evidencia":"agent-kits/shared/redact_comprobador.py; tests/test_console_encoding.py:817-829","gap":"la copia revendorizada del comprobador contiene caracteres no ASCII y tests/test_console_encoding.py falla 8 tests sobre ella (8 failed, 796 passed): una suite de CI en rojo, no solo un aviso del linter","grado":"Important","id":"H2","origen":["A","B"],"reclasificado_desde":null,"tareas":["T-31"]},{"correccion":"normalizar tuplas a listas antes de la comprobacion previa","estado":"pendiente","evidencia":"agent-kits/shared/redact.py:2380","gap":"un private sin cerrar dentro de una tupla que es valor de una clave secreta ya no falla cerrado, porque la comprobacion cadena a cadena delega en el recorrido del servidor que solo mira dict y list; el secreto se redacta pero las cadenas posteriores salen (CWE-693)","grado":"Minor","id":"H3","origen":["C"],"reclasificado_desde":null,"tareas":["T-31"]},{"correccion":"citar 04fd6a3 y 1a630a3","estado":"pendiente","evidencia":"docs/roadmap/2026-12-16-kairos-cliente/tasks.md:1559,1562","gap":"el ledger cita como RED y GREEN los commits del repo auxiliar de Codex, que no estan en la rama (los reales son 04fd6a3 y 1a630a3)","grado":"Minor","id":"H4","origen":["A"],"reclasificado_desde":null,"tareas":["T-31"]},{"correccion":"sacar el caso de la lista y corregir los recuentos en test, fixture y ledger","estado":"pendiente","evidencia":"agent-kits/shared/test_redact_para.py:197,260; agent-kits/shared/fixtures/redaction-server-copy.json:27","gap":"recuentos inexactos: un caso de PowerShell esta en la lista de sobre-redaccion pero ya cumple must_keep (52 y 1170, no 53 y 1169) y la nota sigue diciendo 38 casos","grado":"Minor","id":"H5","origen":["A"],"reclasificado_desde":null,"tareas":["T-31"]}],"id":"R7:T-31","intento":7,"lentes":{"A":"hallazgos","B":"hallazgos","C":"hallazgos","D":"no-aplica"},"registro":"revision","resultado":{"T-31":"con-hallazgos"},"seleccion":{"C":{"marcada":true,"motivo":"marcada a mano: el diff toca la redaccion de secretos"},"D":{"marcada":false,"motivo":"el coste lo midieron B y C"},"rango":"66e8a88..1ad036a"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Important | el corte temprano de la red mide el progreso como caracteres sin marcador; si una pasada del servidor solo fusiona marcadores contiguos no baja y salta redaccion_inestable en entradas que antes convergian y el servidor acepta sin ocultar (password con dos bloques private cerrados seguidos o dos marcadores seguidos); falla cerrado sin fuga pero rechaza texto ya redactado de journal y outbox (B) | T-31 | pendiente: medir el progreso por lo detectado o por cambio de texto, no por caracteres sin marcador; casos de marcadores contiguos y bloques cerrados seguidos | agent-kits/shared/redact.py:2489-2504 |
| 2 | Important | la copia revendorizada del comprobador contiene caracteres no ASCII y tests/test_console_encoding.py falla 8 tests sobre ella (8 failed, 796 passed): una suite de CI en rojo, no solo un aviso del linter (A, B) | T-31 | pendiente: exencion nominal por ruta y sha256 fijado en el bloque compartido es_pieza, replicada literal en el linter y en el test; la copia no se edita | agent-kits/shared/redact_comprobador.py; tests/test_console_encoding.py:817-829 |
| 3 | Minor | un private sin cerrar dentro de una tupla que es valor de una clave secreta ya no falla cerrado, porque la comprobacion cadena a cadena delega en el recorrido del servidor que solo mira dict y list; el secreto se redacta pero las cadenas posteriores salen (CWE-693) (C) | T-31 | pendiente: normalizar tuplas a listas antes de la comprobacion previa | agent-kits/shared/redact.py:2380 |
| 4 | Minor | el ledger cita como RED y GREEN los commits del repo auxiliar de Codex, que no estan en la rama (los reales son 04fd6a3 y 1a630a3) (A) | T-31 | pendiente: citar 04fd6a3 y 1a630a3 | docs/roadmap/2026-12-16-kairos-cliente/tasks.md:1559,1562 |
| 5 | Minor | recuentos inexactos: un caso de PowerShell esta en la lista de sobre-redaccion pero ya cumple must_keep (52 y 1170, no 53 y 1169) y la nota sigue diciendo 38 casos (A) | T-31 | pendiente: sacar el caso de la lista y corregir los recuentos en test, fixture y ledger | agent-kits/shared/test_redact_para.py:197,260; agent-kits/shared/fixtures/redaction-server-copy.json:27 |

Selección (`review-lens-select`, `66e8a88..1ad036a`): C marcada · D no marcada.
Lentes: A con hallazgos · B con hallazgos · C con hallazgos · D no aplica. Resultado: 0 Critical, 2 Important, 3 Minor. Por tarea: T-31 con hallazgos.
<!-- fin del registro de revisión -->

## Revisión de dos lentes — intento 8: T-31 ciclo 3 - intento 7 corregido; 0 Critical, 0 Important y 1 Minor previo a deuda (T-31)

**Veredicto del plugin**: limpio

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-31"],"hallazgos":[{"correccion":"deuda para memoria-proveedor: lista blanca de tipos en _validar_arbol que rechace todo contenedor que no sea dict, list, tuple o str","estado":"deuda","evidencia":"agent-kits/shared/redact.py:2361,2367-2373","gap":"previo al diff y no alcanzable desde Kairos (entradas que salen de JSON): un private sin cerrar dentro de un set, frozenset, UserList o MappingProxyType como valor de una clave secreta no falla cerrado, y redactar_estructura_para devuelve sin redactar las cadenas de un set o una UserList (preparar_envio si falla cerrado con no_serializable)","grado":"Minor","id":"H1","origen":["B"],"reclasificado_desde":null,"tareas":["T-31"]}],"id":"R8:T-31","intento":8,"lentes":{"A":"sin-hallazgos","B":"hallazgos","C":"sin-hallazgos","D":"no-aplica"},"registro":"revision","resultado":{"T-31":"limpia"},"seleccion":{"C":{"marcada":true,"motivo":"marcada a mano: el diff toca la redaccion de secretos"},"D":{"marcada":false,"motivo":"el coste lo midieron B y C"},"rango":"737518d..fb9260a"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Minor | previo al diff y no alcanzable desde Kairos (entradas que salen de JSON): un private sin cerrar dentro de un set, frozenset, UserList o MappingProxyType como valor de una clave secreta no falla cerrado, y redactar_estructura_para devuelve sin redactar las cadenas de un set o una UserList (preparar_envio si falla cerrado con no_serializable) (B) | T-31 | deuda aceptada: deuda para memoria-proveedor: lista blanca de tipos en _validar_arbol que rechace todo contenedor que no sea dict, list, tuple o str | agent-kits/shared/redact.py:2361,2367-2373 |

Selección (`review-lens-select`, `737518d..fb9260a`): C marcada · D no marcada.
Lentes: A sin hallazgos · B con hallazgos · C sin hallazgos · D no aplica. Resultado: 0 Critical, 0 Important, 1 Minor. Por tarea: T-31 limpia.
<!-- fin del registro de revisión -->


## Revisión de dos lentes — intento 1: T-41: delegar por configuracion pierde sesiones; 1 Critical, 6 Important y 5 Minor (T-41)

**Veredicto del plugin**: gaps (T-41)

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-41"],"hallazgos":[{"correccion":"fix1: guardar siempre y descartar solo si kairos-mem responde session_captured true","estado":"pendiente","evidencia":"agent-kits/shared/captura-delegada.py:145-159","gap":"en OpenCode V2 se delega en un kairos-mem con forma V1 que no se ejecuta: se pierden todas las sesiones","grado":"Critical","id":"H1","origen":["B"],"reclasificado_desde":null,"tareas":["T-41"]},{"correccion":"fix1: guardar siempre y descartar solo si kairos-mem responde session_captured true","estado":"pendiente","evidencia":"agent-kits/shared/journal-capture.py:60-62","gap":"habilitar kairos-mem con una sesion abierta pierde sus turnos y su cierre y deja varado lo anterior (reproducido con los lanzadores reales)","grado":"Important","id":"H2","origen":["B"],"reclasificado_desde":null,"tareas":["T-41"]},{"correccion":"fix1: guardar siempre y descartar solo si kairos-mem responde session_captured true","estado":"pendiente","evidencia":"agent-kits/shared/captura-delegada.py:162-175","gap":"con .kairos/project.json roto (BOM, sin schema, coma sobrante) se delega y kairos-mem no captura (reproducido)","grado":"Important","id":"H3","origen":["B"],"reclasificado_desde":null,"tareas":["T-41"]},{"correccion":"fix1: guardar siempre y descartar solo si kairos-mem responde session_captured true","estado":"pendiente","evidencia":"agent-kits/shared/captura-delegada.py:129-142","gap":"en Codex el plugin habilitado no implica hooks aprobados: se delega y nadie captura","grado":"Important","id":"H4","origen":["B"],"reclasificado_desde":null,"tareas":["T-41"]},{"correccion":"la consulta por sesion no depende del runtime","estado":"pendiente","evidencia":"skills/knowledge-services/scripts/episodic-sync.py:354","gap":"episodic-sync no pasa el runtime y envia sesiones que kairos-mem ya captura (reproducido con la CLI)","grado":"Important","id":"H5","origen":["A","B"],"reclasificado_desde":null,"tareas":["T-41"]},{"correccion":"linea en el bloque de journal, independiente del backend","estado":"pendiente","evidencia":"skills/knowledge-services/backends/kairos.py:1162-1179","gap":"/doctor no dice quien captura si no hay backend de memoria en modo kairos-mem, contra el criterio y la documentacion (reproducido)","grado":"Important","id":"H6","origen":["A","B"],"reclasificado_desde":null,"tareas":["T-41"]},{"correccion":"analisis lineal con prueba a 16, 32 y 64 KB","estado":"pendiente","evidencia":"agent-kits/shared/captura-delegada.py:58-62","gap":"coste cuadratico al limpiar un opencode.jsonc hostil de menos de 64 KB: retiene el turno hasta el plazo del hook (CWE-1333)","grado":"Important","id":"H7","origen":["C"],"reclasificado_desde":null,"tareas":["T-41"]},{"correccion":"el replay sigue activo tras fix1","estado":"pendiente","evidencia":"agent-kits/shared/doctor.py:2680-2683","gap":"/doctor promete recuperar una cola que ya nadie procesa con la delegacion activa","grado":"Minor","id":"H8","origen":["B"],"reclasificado_desde":null,"tareas":["T-41"]},{"correccion":"solo afectara a la presentacion tras fix1","estado":"pendiente","evidencia":"agent-kits/shared/captura-delegada.py:104","gap":"no se miran los ajustes gestionados de Claude","grado":"Minor","id":"H9","origen":["B"],"reclasificado_desde":null,"tareas":["T-41"]},{"correccion":"solo afectara a la presentacion tras fix1","estado":"pendiente","evidencia":"agent-kits/shared/captura-delegada.py:117-126","gap":"se da por instalado un plugin cuya carpeta ya no existe","grado":"Minor","id":"H10","origen":["B"],"reclasificado_desde":null,"tareas":["T-41"]},{"correccion":"la captura del turno vuelve a ejecutarse siempre","estado":"pendiente","evidencia":"agent-kits/shared/journal-prompt.py:384","gap":"con la captura delegada no se purgan los session-prompts antiguos, ni con sesion.journal false (CWE-459)","grado":"Minor","id":"H11","origen":["C"],"reclasificado_desde":null,"tareas":["T-41"]},{"correccion":"fix1: guardar siempre y descartar solo si kairos-mem responde session_captured true","estado":"pendiente","evidencia":"agent-kits/shared/captura-delegada.py:162-175","gap":"un .git vacio o un enlace falso bastan para delegar","grado":"Minor","id":"H12","origen":["C"],"reclasificado_desde":null,"tareas":["T-41"]}],"id":"R1:T-41","intento":1,"lentes":{"A":"hallazgos","B":"hallazgos","C":"hallazgos","D":"no-aplica"},"registro":"revision","resultado":{"T-41":"con-hallazgos"},"seleccion":{"C":{"marcada":true,"motivo":"marcada a mano: lee configuracion de un repositorio no confiable; la mezcla c8d9241 no entro en la revision"},"D":{"marcada":false,"motivo":"el coste lo midio C"},"rango":"fc5d08b..64f10ae"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Critical | en OpenCode V2 se delega en un kairos-mem con forma V1 que no se ejecuta: se pierden todas las sesiones (B) | T-41 | pendiente: fix1: guardar siempre y descartar solo si kairos-mem responde session_captured true | agent-kits/shared/captura-delegada.py:145-159 |
| 2 | Important | habilitar kairos-mem con una sesion abierta pierde sus turnos y su cierre y deja varado lo anterior (reproducido con los lanzadores reales) (B) | T-41 | pendiente: fix1: guardar siempre y descartar solo si kairos-mem responde session_captured true | agent-kits/shared/journal-capture.py:60-62 |
| 3 | Important | con .kairos/project.json roto (BOM, sin schema, coma sobrante) se delega y kairos-mem no captura (reproducido) (B) | T-41 | pendiente: fix1: guardar siempre y descartar solo si kairos-mem responde session_captured true | agent-kits/shared/captura-delegada.py:162-175 |
| 4 | Important | en Codex el plugin habilitado no implica hooks aprobados: se delega y nadie captura (B) | T-41 | pendiente: fix1: guardar siempre y descartar solo si kairos-mem responde session_captured true | agent-kits/shared/captura-delegada.py:129-142 |
| 5 | Important | episodic-sync no pasa el runtime y envia sesiones que kairos-mem ya captura (reproducido con la CLI) (A, B) | T-41 | pendiente: la consulta por sesion no depende del runtime | skills/knowledge-services/scripts/episodic-sync.py:354 |
| 6 | Important | /doctor no dice quien captura si no hay backend de memoria en modo kairos-mem, contra el criterio y la documentacion (reproducido) (A, B) | T-41 | pendiente: linea en el bloque de journal, independiente del backend | skills/knowledge-services/backends/kairos.py:1162-1179 |
| 7 | Important | coste cuadratico al limpiar un opencode.jsonc hostil de menos de 64 KB: retiene el turno hasta el plazo del hook (CWE-1333) (C) | T-41 | pendiente: analisis lineal con prueba a 16, 32 y 64 KB | agent-kits/shared/captura-delegada.py:58-62 |
| 8 | Minor | /doctor promete recuperar una cola que ya nadie procesa con la delegacion activa (B) | T-41 | pendiente: el replay sigue activo tras fix1 | agent-kits/shared/doctor.py:2680-2683 |
| 9 | Minor | no se miran los ajustes gestionados de Claude (B) | T-41 | pendiente: solo afectara a la presentacion tras fix1 | agent-kits/shared/captura-delegada.py:104 |
| 10 | Minor | se da por instalado un plugin cuya carpeta ya no existe (B) | T-41 | pendiente: solo afectara a la presentacion tras fix1 | agent-kits/shared/captura-delegada.py:117-126 |
| 11 | Minor | con la captura delegada no se purgan los session-prompts antiguos, ni con sesion.journal false (CWE-459) (C) | T-41 | pendiente: la captura del turno vuelve a ejecutarse siempre | agent-kits/shared/journal-prompt.py:384 |
| 12 | Minor | un .git vacio o un enlace falso bastan para delegar (C) | T-41 | pendiente: fix1: guardar siempre y descartar solo si kairos-mem responde session_captured true | agent-kits/shared/captura-delegada.py:162-175 |

Selección (`review-lens-select`, `fc5d08b..64f10ae`): C marcada · D no marcada.
Lentes: A con hallazgos · B con hallazgos · C con hallazgos · D no aplica. Resultado: 1 Critical, 6 Important, 5 Minor. Por tarea: T-41 con hallazgos.
<!-- fin del registro de revisión -->
