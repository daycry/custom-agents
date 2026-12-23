---
spec: kairos-cliente
descripcion: Mejoras del plugin como cliente de Kairos (diagnóstico, journal, recertificación, hitos, registro del MCP y credenciales OAuth) sin centralizar nada en el servidor.
estado: implementada          # borrador | aprobada | implementada | obsoleta
creado: 2026-12-16
actualizado: 2026-12-16
autorizacion: decisión del usuario del 2026-12-16 («implementa todo incluyendo el análisis de oauth»); aprueba la spec, no la evaluación ni el plan
evaluacion: evaluation.md
design: n/a
plan: improvement-plan.md
generacion:
  inicio: 2026-12-16T17:43:47Z
  fin: 2026-12-16T17:45:16Z
  fuente: estimado   # el meter degradó: sin transcripción disponible; tokens y horas no medidos
  tokens_reales: null
  eur: null
  horas_ia: null
  duracion: 1m
  ratio_usado: 716989.5
---

# Kairos desde el plugin: cliente robusto, journal útil y credenciales OAuth

> **Evaluación:** [`evaluation.md`](evaluation.md) — `en-revision`: 144 h humanas equivalentes · 78,6 h IA · 7.646 € de referencia · go (decidido por el usuario el 2026-12-16)
> **Plan de implementación:** [`improvement-plan.md`](improvement-plan.md) — `en-progreso`: 40 tareas en 9 fases (10 trasladadas a `kairos-mem` o retiradas; v5.0.0 sin modo heredado)

> **Terminología:**
> - **Adaptador `kairos`**: `backends/kairos.py` del marco `knowledge-services`. Todo lo específico de Kairos entra por aquí o por el cliente MCP genérico; el núcleo nunca nombra un backend (`test_nucleo_sin_backend_concreto.py`).
> - **Clave `mp_`**: API key actual de Kairos. **Token `mpo_`**: token opaco OAuth que Kairos publicará (K4): sin refresh token, validez fija de 90 días, 6 meses o 1 año, ligado al `resource` (RFC 8707) del Kairos concreto.
> - **Proceso sin cabeza**: `knowledge-sync` y `episodic-sync`, que no tienen navegador.
> - **Fixture de contrato**: respuesta de Kairos congelada en el repo con el commit de origen. Solo se vendorizan commits que ya están en el remoto de Kairos.
> - **K0 / K4**: fases del plan de Kairos (alias, `key.scopes`, `capabilities.features`; servidor de autorización OAuth).

## Contexto y objetivo

El informe de cliente de Social Scheduler (2026-12-16, Kairos 0.4.2 tras Cloudflare) halló tres fallos P1 del plugin, varios P2/P3 y la necesidad de credenciales sin copiar claves a mano. El análisis conjunto con la sesión de Kairos fijó el reparto: **no se centraliza nada en Kairos**. Redacción, cola con reintentos, curación, journal e hitos y `/doctor` siguen enteros en el plugin (ADR-018, ADR-010). El plugin es independiente del backend.

Objetivo: que un proyecto con Kairos funcione sin rodeos manuales y con diagnósticos correctos: pasar Cloudflare, un journal que sirva como memoria, recertificar entradas antiguas, hitos legibles, el MCP de Kairos registrado para los agentes y, cuando Kairos publique K4, credenciales OAuth con caducidad avisada. Hasta entonces el plugin sigue con claves `mp_` y todo lo nuevo debe convivir con ellas.

Fuentes: informe «Kairos y custom-agents: informe de cliente desde Social Scheduler» (sección «Equipo del plugin custom-agents») y «Análisis conjunto Kairos/custom-agents» del 2026-12-16 (secciones 5, 7, 9.2, 10 y 10.1, vigentes). Origen citado por título; sin rutas locales.

## Decisiones de diseño

| Decisión | Elección | Motivo |
|---|---|---|
| Reparto con Kairos | **Nada se centraliza**; Kairos aporta redacción de servidor e idempotencia por `event_id` | Decisión del usuario 2026-12-16 (9.2) |
| Acoplamiento | **Todo lo de Kairos por el adaptador `kairos`** y el cliente MCP genérico | ADR-018, ADR-010, test del núcleo |
| Credenciales | **Convivencia `mp_` y `mpo_`**: mismo fichero privado fuera del repo, misma validación; el prefijo no cambia el flujo del cliente | Kairos aún no publica K4 |
| Alcance OAuth | **Un token por uso**: uno para el MCP de agentes y otro para `/setup`; consentimiento mínimo: lectura, y escritura solo si hay publicación o captura | Mínimo privilegio |
| Flujos sin cabeza | **PKCE con loopback y flujo de dispositivo (RFC 8628)** | SSH, devcontainers, WSL sin navegador, servidores remotos |
| Caducidad | **Sin refresh**; `/doctor` avisa 14 días antes leyendo `GET /v1/auth/me` → `key.expires_at`; `/setup` reconecta | Refrescar en disco sería frágil |
| CI | Token emitido desde el portal y pegado como secreto del runner | La CI no tiene navegador |
| Contratos | **Fixtures versionadas** con commit de origen (Kairos `main` `6d8590b`); sin vendorizar commits no publicados | Pruebas sin red y sin deriva silenciosa |
| Categorías de hitos | Lecciones → `learning`, decisiones → `note`, con etiquetas `iniciativa:`, `artefacto:`, `categoria:`; `category` solo si `capabilities.features` anuncia `event_category` | `event_type` es cerrado; K0 añade `features` |
| Runtimes | **Claude Code, Codex y OpenCode**; las piezas no conocen runtimes, traduce `export-interop.py` | Requisito del proyecto |
| Hooks | **Sin red**; el envío ocurre fuera de los hooks | `docs/CONSTITUTION.md`, ADR-010 |

## Configuración / parámetros

| Parámetro | Clave / mecanismo | Default | Valor objetivo |
|---|---|---|---|
| User-Agent | constante del cliente MCP | `Python-urllib/3.x` | **`custom-agents/<versión>`** (de `package.json`/manifiesto) |
| Prefijo de ID | `id_prefix` de `taxonomy.json` | el que fija `/setup` | el **dominante** en `approved/`, con aviso de discrepancia |
| Clave de lectura | `config.read_key_file` | obligatoria | **opcional** si la de escritura ya lee (comprobado con una lectura real) |
| Resumen por IA | `dev.json` `sesion.resumen` | `false` | explicado en `/setup` (requiere `ANTHROPIC_API_KEY` y `claude` en el PATH) |
| Fichero de token | el de la clave actual (`write_key_file`/`read_key_file`) | n/a | mismo lugar, permisos privados |
| Aviso de caducidad | `/doctor` | n/a | 14 días antes de `key.expires_at` |
| Evidencia | `docs/knowledge/evidence/<fecha>-<slug>/` | inexistente | fuente aceptada por el curador, con redacción |

## Arquitectura y componentes

| Pieza | Nueva / reutilizada | Papel |
|---|---|---|
| `agent-kits/shared/mcp-client.py` | Ampliada | User-Agent; clasificación de 401, 403 `forbidden`, Cloudflare 1xxx, 429, 5xx y 422; descubrimiento OAuth y `WWW-Authenticate` |
| `skills/knowledge-services/backends/kairos.py`, `references/kairos.md` | Ampliados | Títulos y etiquetas de hitos, `category` condicional, `--check`, remedios |
| `agent-kits/shared/journal.py` (+ hooks `SessionEnd`) | Ampliado | Filtro de sesiones, resumen determinista sin cita, comando de depuración |
| `agent-kits/shared/knowledge-curation.py`, `curator-gate.py` | Ampliados | Operación `recertify` |
| `skills/knowledge-services/scripts/knowledge-sync.py` y envío episódico | Ampliados | `--dry-run --verbose`, `--status` por iniciativa, aviso con `recertify` |
| Módulo OAuth del cliente (en `agent-kits/shared/`) | **Nuevo** | RFC 9728/8414, PKCE loopback, dispositivo RFC 8628, guardado del token |
| `commands/setup.md`, `agent-kits/shared/doctor.py`, `capabilities.py` | Ampliados | Registro MCP en los tres clientes, reconexión, filas de diagnóstico |
| `tests/integration/kairos-it.py` | Reutilizada | Prueba de contrato contra la pila aislada de Kairos |
| Servidor de autorización falso local | **Nuevo (tests)** | Pruebas de F4 sin Kairos real |

## Flujo (paso a paso)

1. **F1 (sin dependencias de Kairos):** User-Agent y diagnósticos de red/permisos; filtro y resumen del journal con su comando de depuración; `recertify`.
2. **F2:** `id_prefix`, `--check`, `--dry-run --verbose`, títulos y etiquetas de hitos, carpeta de evidencia.
3. **F3:** `/setup` registra el MCP de Kairos en los tres clientes con clave de solo lectura; `read_key_file` opcional; `--status` por iniciativa.
4. **F4:** OAuth del cliente: descubrimiento, PKCE loopback y dispositivo, token guardado como la clave, convivencia con `mp_`, aviso de caducidad, reconexión, `mcp login`, diagnóstico del 401.

Investigación previa de F1: averiguar qué marca del payload del hook (`SessionEnd`/`SessionStart`) distingue subagentes, peticiones internas de la app y sesiones de un turno sin cambios. Se documenta con muestras reales redactadas; si no hay marca fiable, se decide con el usuario antes de filtrar.

## Alcance

- **Dentro (esta iniciativa):**
  - **F1:** User-Agent; diagnóstico de 401, 403 `forbidden` y Cloudflare 1xxx con fila en `/doctor` y `references/kairos.md`; journal (no escribir sesiones de subagentes, peticiones internas ni un turno sin cambios; resumen determinista que nunca es cita; comando de depuración o purga; `sesion.resumen` explicado en `/setup`); `recertify`.
  - **F2:** `id_prefix` dominante; `--check` con «no aplica»; `--dry-run --verbose` episódico con motivo de descarte; título «<iniciativa> · Diseño: <título>» y etiquetas en hitos; carpeta `evidence/` con redacción.
  - **F3:** registro del MCP en Claude Code, Codex y OpenCode con clave de solo lectura; `read_key_file` opcional; `--status` resumido.
  - **F4:** OAuth del cliente completo (ver flujo), probado contra servidor falso.
  - Fixtures de contrato versionadas; documentación, CHANGELOG EN/ES y regeneración de interop.
- **Fuera (siguientes specs):**
  - **F6** (sincronizar el ledger con `team_work_write`, publicar reglas, documentar intents): depende de K0; iniciativa posterior, salvo lo que no dependa.
  - Centralizar en Kairos redacción, cola, curación, journal, hitos o `/doctor`; `diagnose`, clasificación de hitos en servidor y vista de candidatos.
  - Cambios en el servidor Kairos (K0-K5), su portal o su despliegue; crear claves o tokens, cambiar la captura, el reindexado: los hace el usuario, un admin o el operador.
  - Refresh de tokens; guardar secretos en el repo; red desde hooks.
  - Validación con Kairos real de F4 hasta que publique K4 (pendiente externo).
  - Basar el alcance de una clave en `key.scopes`/`project_ids` (aún no existen).

## Manejo de errores

Contratos congelados de Kairos `main` `6d8590b`. Cuerpo de error: `{"error":{"code","message",…}}`.

| Caso | Comportamiento |
|---|---|
| 401 `unauthorized` | Terminal: «credencial rechazada o caducada», remedio (reconectar en `/setup` o renovar la clave); nunca imprime el token. Con `WWW-Authenticate`: «este endpoint usa OAuth; para procesos sin cabeza usa `/setup` o una clave» |
| 403 `forbidden` | «Sin permiso en el proyecto», distinto de credencial rechazada; no reintenta |
| 403 de Cloudflare con `error_code` 1xxx | «Bloqueado por el proxy (Cloudflare <código>)», sin sugerir `MEMORY_ALLOWED_ORIGINS` |
| 429 (`rate_limited`, `quota_exceeded`, `too_many_streams`) | Reintentable respetando `Retry-After`; si supera el plazo, reencola |
| 5xx | Reintentable; tras enviar una escritura, entrega incierta (se concilia, no se descarta) |
| 422 con código desconocido | Rechazo **permanente** del envío; el conjunto de códigos es abierto |
| Redirección o host distinto del `resource` | Se rechaza antes de enviar; el token nunca sale a otro host |
| Token `mpo_` caducado | `/doctor` ⚠ 14 días antes y ❌ al caducar; `/setup` reconecta |
| `/v1/auth/me` sin `key.expires_at` (clave `mp_` sin caducidad) | Sin aviso de caducidad; no es un error |
| Flujo de dispositivo denegado, expirado o `slow_down` | Mensaje claro; respeta el intervalo; sin bucle infinito |
| Fichero de token con permisos abiertos o dentro del repo | Se rechaza con el remedio, como hoy la clave |
| Sesión no distinguible por falta de marca en el payload | Se conserva (no se pierde memoria); se registra el motivo y se avisa |

## Criterios de aceptación

**Seguridad (transversal, no debe ocurrir):**

- [ ] Ningún secreto (clave, token, `code_verifier`, códigos de dispositivo) se escribe en el repo, en el journal, en logs ni en mensajes de error. Verificable con un test que busca el valor tras cada flujo.
- [ ] Los hooks no abren conexiones de red (test sobre `hooks/` y el módulo OAuth no importado por ellos).
- [ ] El fichero de token se crea con permisos privados y fuera del repo, con la misma validación que la clave actual.
- [ ] El `resource` y el host del token son fijos: el cliente no envía el token a otro host y no sigue redirecciones.

**F1**

- [ ] [GWT] CA-01 — Dado un servidor que responde 403 a `Python-urllib` y 200 a otro User-Agent, Cuando el cliente MCP hace cualquier petición, Entonces envía `User-Agent: custom-agents/<versión>` y obtiene 200.
- [ ] [GWT] CA-02 — Dado un 403 con cuerpo de Cloudflare y `error_code` 1010, Cuando corre `knowledge-sync --check` o `/doctor`, Entonces dice «bloqueado por el proxy (Cloudflare 1010)» y no sugiere `MEMORY_ALLOWED_ORIGINS`.
- [ ] [GWT] CA-03 — Dado un 403 `forbidden` y un 401 `unauthorized` de Kairos, Cuando `/doctor` los diagnostica, Entonces muestra remedios distintos («sin permiso en el proyecto» frente a «credencial rechazada») y fila propia en `references/kairos.md`.
- [ ] [GWT] CA-04 — Dado un 422 con un código no listado, Cuando se envía un evento, Entonces se marca rechazo permanente y no se reencola.
- [ ] Informe de investigación con la marca del payload que distingue subagente, petición interna y sesión de un turno sin cambios, con muestras redactadas y la fuente.
- [ ] [GWT] CA-05 — Dado un payload de subagente, de petición interna de la app o de una sesión de un turno sin cambios en el repo, Cuando termina la sesión, Entonces `journal.py` no crea entrada.
- [ ] [GWT] CA-06 — Dado una sesión sin iniciativa y con cambios, Cuando se escribe la entrada con resumen determinista, Entonces el resumen es «Sesión sin iniciativa: N turnos, ficheros tocados…» y no contiene texto literal del turno.
- [ ] [GWT] CA-07 — Dado un journal con entradas basura previas, Cuando se ejecuta el comando de depuración, Entonces lista las candidatas, no borra nada sin confirmación o `--apply`, y conserva las entradas con resumen real.
- [ ] `/setup` explica `sesion.resumen: true` (qué hace, `ANTHROPIC_API_KEY`, `claude` en el PATH).
- [ ] [GWT] CA-08 — Dado un ID ya presente en `approved/` sin recibo, Cuando se ejecuta `knowledge-curation.py recertify <id>`, Entonces se genera candidato y recibo conservando ID, ruta y cuerpo, el curador lo aprueba por la vía normal y `curator-gate.py` lo admite; no se edita `approved/` a mano ni hay `id_collision`.
- [ ] El aviso de `knowledge-sync` por una entrada sin recibo nombra `recertify`.

**F2**

- [ ] [GWT] CA-09 — Dado `approved/` con prefijo dominante distinto del de `taxonomy.json`, Cuando se ejecuta `/setup`, Entonces propone el dominante y avisa de la discrepancia.
- [ ] [GWT] CA-10 — Dado una capacidad opcional desactivada y el resto sano, Cuando se ejecuta `--check`, Entonces la cuenta como «no aplica», sale con 0 y nombra la capacidad que falla si la hay.
- [ ] [GWT] CA-11 — Dado hitos descartados, Cuando se ejecuta `episodic-sync --dry-run --verbose`, Entonces cada hito sale con título, extracto saneado y motivo del descarte o del envío.
- [ ] [GWT] CA-12 — Dado un hito de diseño, Cuando se prepara el evento, Entonces el título es «<iniciativa> · Diseño: <título>», lleva etiquetas `iniciativa:`, `artefacto:`, `categoria:`; lección → `learning`, decisión → `note`; `category` solo si `capabilities.features` incluye `event_category`.
- [ ] [GWT] CA-13 — Dado un fichero en `docs/knowledge/evidence/<fecha>-<slug>/` con un secreto, Cuando el curador lo usa como fuente, Entonces la evidencia se acepta con el secreto redactado y el original no se copia sin redactar.
- [ ] Idempotencia: el `event_id` de un hito no cambia entre ejecuciones (test).

**F3**

- [ ] [GWT] CA-14 — Dado `/setup` con Kairos activo, Cuando el usuario acepta, Entonces Kairos queda registrado como MCP en Claude Code, Codex y OpenCode con la clave de solo lectura, sin escribir la clave en ficheros del repo; los tres formatos tienen test de generación.
- [ ] [GWT] CA-15 — Dado solo `write_key_file` y una lectura real correcta con ella, Cuando corre `/doctor`, Entonces la capacidad de lectura está sana sin `read_key_file`; si la lectura falla, avisa.
- [ ] [GWT] CA-16 — Dado un ledger con tareas cerradas anteriores al registro de hitos, Cuando se ejecuta `--status`, Entonces resume por iniciativa y ofrece marcarlas como históricas, sin listar cada tarea.

**F4 (OAuth del cliente)**

- [ ] [GWT] CA-17 — Dado un servidor falso con metadatos RFC 9728 y RFC 8414, Cuando `/setup` descubre el servidor de autorización, Entonces obtiene los endpoints y valida que el `resource` coincide con el host configurado.
- [ ] [GWT] CA-18 — Dado un servidor falso, Cuando `/setup` ejecuta PKCE con redirección a loopback, Entonces usa `S256`, `state` verificado y puerto local efímero, canjea el código y guarda el token `mpo_` en el fichero privado.
- [ ] [GWT] CA-19 — Dado un entorno sin navegador, Cuando `/setup` usa el flujo de dispositivo (RFC 8628), Entonces muestra URL y código, respeta `interval`/`slow_down`, y termina con token, denegación o expiración.
- [ ] [GWT] CA-20 — Dado un token `mpo_` con `key.expires_at` a 14 días o menos, Cuando corre `/doctor`, Entonces avisa de la caducidad (leída de `GET /v1/auth/me`, sin decodificar el token) y `/setup` ofrece reconectar.
- [ ] [GWT] CA-21 — Dado que coexisten una clave `mp_` y un token `mpo_`, Cuando se ejecutan `knowledge-sync` y `episodic-sync`, Entonces ambos funcionan igual y `/doctor` indica el tipo de credencial sin mostrarla.
- [ ] [GWT] CA-22 — Dado un 401 con `WWW-Authenticate`, Cuando `/doctor` lo diagnostica, Entonces dice que el endpoint usa OAuth y qué hacer, distinto del 401 de clave.
- [ ] `/setup` crea dos tokens por usuario (MCP de agentes y `/setup`) y pide solo lectura, o escritura solo si hay publicación o captura.
- [ ] `/setup` indica el `mcp login` de Claude Code, Codex y OpenCode sin cabecera; documenta el token del portal para la CI.
- [ ] Pendiente externo: validación con Kairos real cuando publique K4 (no bloquea el cierre de las demás fases).

**Transversales**

- [ ] Las piezas nuevas sirven a Claude Code, Codex y OpenCode; `export-interop.py --check` en verde.
- [ ] `test_nucleo_sin_backend_concreto.py` sigue en verde: el núcleo no nombra Kairos.
- [ ] `tests/integration/kairos-it.py` cubre los contratos de las fixtures contra la pila aislada de Kairos (cuando esté disponible).

## Pruebas

- Tests unitarios por fase con fixtures de contrato versionadas (commit `6d8590b` de Kairos, ya en su remoto): `/v1/auth/me` (`Identity{actor, csrf_token, key?, capabilities?}`, `KeyIdentity{id, name, prefix, expires_at?}`), errores, `event_type`.
- Servidor HTTP local falso para Cloudflare 1010 y para el servidor de autorización de F4 (metadatos, PKCE, dispositivo, caducidad).
- Tests del journal con payloads reales redactados; comprobación de «no cita» sobre el resumen.
- Linter, `evals/check.py`, interop `--check`, tests de tamaño de skills y de huella de contexto; verificación en Linux antes del push.
- Sin red real en la suite; la integración con Kairos real queda para `kairos-it.py` y K4.

## Referencias

- Informe de cliente de Social Scheduler (2026-12-16), sección «Equipo del plugin custom-agents».
- Análisis conjunto Kairos/custom-agents (2026-12-16), secciones 5, 7, 9.2, 10 y 10.1.
- `docs/roadmap/2026-11-26-kairos-memory/spec.md` (adaptador y cliente MCP); ADR-010, ADR-018; `docs/CONSTITUTION.md`.
- RFC 9728, RFC 8414, RFC 8707, RFC 8628, RFC 7636 (PKCE).

## Decisiones confirmadas (revisión del usuario · 2026-12-16)

1. No se centraliza nada en Kairos; el plugin sigue independiente del backend. **Confirmado.**
2. Kairos pasa a solo OAuth de Google con token `mpo_` opaco, sin refresh y con validez de 90 días, 6 meses o 1 año; el plugin convive con `mp_` hasta entonces. **Confirmado.**
3. `/setup` ofrece PKCE con loopback y flujo de dispositivo; dos tokens por usuario; aviso a 14 días; CI con token del portal. **Confirmado.**
4. `/setup` registra el MCP de Kairos en los tres clientes (OAuth sin cabecera; mientras tanto, clave de solo lectura). **Confirmado.**
5. F6 queda fuera por depender de K0. **Confirmado.**
6. Se implementa todo, incluido el análisis OAuth («implementa todo incluyendo el análisis de oauth»). **Confirmado.**

## Supuestos

- **Hecho técnico:** el cliente MCP no envía User-Agent propio y sale como `Python-urllib` — `agent-kits/shared/mcp-client.py`, creación de la petición (informe de cliente, líneas 291-293).
- **Hecho técnico:** `knowledge-curation.py apply` rechaza un ID existente (`id_collision`) y `curator-gate.py` rechaza rutas de `approved/` — informe de cliente.
- **Hecho técnico:** `/v1/auth/me` no incluye proyectos ni permisos de la clave; K0 añadirá `key.project_ids`, `key.scopes` y `capabilities.features` como opcionales — análisis conjunto, sección 5.
- **Incógnita:** marca del payload del hook que distingue subagentes, peticiones internas y sesiones sin cambios; la resuelve la investigación de F1.
- **Incógnita:** forma exacta de los endpoints OAuth de Kairos (K4); se prueba con un servidor falso basado en los RFC y se revalida con Kairos real.
- **Incógnita:** formato de registro de MCP remoto con OAuth en Codex y OpenCode; el análisis pide reverificarlo antes de comprometerlo.
- **Restricción de negocio (supuesto hasta confirmar):** fecha de publicación de K4 — la confirmaría la sesión de Kairos; las fases F1-F3 no dependen de ella.
- **Restricción de negocio (supuesto hasta confirmar):** tope de presupuesto y plazo — los fija el evaluator con el usuario; no hay cifras todavía.
