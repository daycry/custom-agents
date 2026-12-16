---
generacion:
  inicio: 2026-12-16T17:47:26Z
  fin: 2026-12-16T17:53:16Z
  fuente: estimado   # el meter degradó: carpeta de transcripciones no disponible desde el worktree; tokens no medidos
  tokens_reales: null
  eur: null
  horas_ia: 0.1      # estimado a juicio: reloj de la ventana (6m), sin tokens medidos
  duracion: 6m
  ratio_usado: 716989.5
---

# 2026-12-16-kairos-cliente

> Presupuesto del plugin como cliente de Kairos (F1-F4): diagnóstico de red, journal útil, `recertify`, hitos legibles, registro del MCP y credenciales OAuth. La evaluación sirve para planificar la ejecución ya decidida y fijar el orden de las fases.

| | |
|---|---|
| **Fecha** | 2026-12-16 |
| **Estado** | completado |
| **Prioridad global** | Alta |
| **Solicitante** | usuario del repo (decisión del 2026-12-16: «implementa todo incluyendo el análisis de oauth») |
| **Spec** | [`spec.md`](spec.md) |
| **Plan** | [`improvement-plan.md`](improvement-plan.md) |
| **Características evaluadas** | 8 |

---

## Cuadro de mando

| Métrica | Total estimado | Confianza |
|--------|----------------|-----------|
| Esfuerzo humano equivalente | **144 h** (120 h base +20 %) | Baja: las horas humanas nunca se han validado en este repo; todas las iniciativas recientes imputan 0 h humanas |
| Tiempo IA (ejecución) | **78,6 h** (65,5 h base +20 %: 22,0 h implementar + 43,5 h revisión, corrección y ciclos de contrato) (+ 19,65 h supervisión) | Media-Baja: kairos-memory se presupuestó en 60 h IA y cerró con 68,28 h IA y 36 secciones de revisión |
| Coste de referencia (humano equivalente + tokens) | **7.646 €** | Media: lo domina la tarifa por las horas humanas, que es un supuesto |
| Coste previsto del ciclo agéntico (tokens + supervisión + proceso) | **≈ 1.436 €** | Baja |
| Tokens IA | **≈ 56,4 M facturables** (in 51,9 M / out 4,5 M) + ≈ 676 M de lectura de caché | Baja: se derivan de las horas IA con el ratio vigente |
| Multiplicador productividad | **×1,47** | — |
| Características | **8** (6 de producto, 1 transversal y 1 pendiente externo) | — |

---

## Resumen ejecutivo

La spec reúne lo que pidió el informe de cliente de Social Scheduler y el análisis conjunto con Kairos: tres P1 del cliente (User-Agent ante Cloudflare, diagnóstico de 401/403 y journal con entradas basura), varias mejoras P2/P3 y OAuth del cliente para cuando Kairos publique K4. El conjunto se presupuesta en **78,6 h IA con margen** (≈ 98 h con supervisión) y **≈ 56 M tokens facturables**. Aproximadamente el 30 % es F4 (OAuth), que es código de seguridad y lleva la Lente C. El go ya lo decidió el usuario el 2026-12-16. Esta evaluación fija el orden y los márgenes: un ciclo de revisión extra por cada contrato compartido con un sistema externo y una línea propia para mantener el ciclo (ledger, instalador y CI). La validación real de F4 depende de K4 y no bloquea el cierre de F1-F3.

---

## Requerimientos recibidos

| ID | Característica | Requisito origen (ref.) | ¿Claro? |
|----|---------------|-------------------------|---------|
| C-01 | Cliente MCP: User-Agent, clasificación de errores y host fijo | §Configuración (User-Agent), §Manejo de errores, §Alcance F1; CA-01..CA-04; criterio de seguridad «`resource` y host fijos» | Claro |
| C-02 | Journal: investigación del payload, filtro, resumen sin cita y depuración | §Flujo (investigación previa de F1), §Alcance F1; CA-05..CA-07; `sesion.resumen` en `/setup` | Ambiguo: la marca del payload es una incógnita y puede requerir una decisión del usuario |
| C-03 | `recertify` de entradas aprobadas sin recibo | §Alcance F1; CA-08; aviso de `knowledge-sync` | Claro |
| C-04 | Ergonomía del adaptador: `id_prefix`, `--check`, `--dry-run --verbose`, hitos y `evidence/` | §Alcance F2; CA-09..CA-13; idempotencia del `event_id` | Claro; `category` depende de que K0 anuncie `capabilities.features` |
| C-05 | Registro del MCP en los tres clientes, `read_key_file` opcional y `--status` | §Alcance F3; CA-14..CA-16 | Ambiguo: el formato de MCP remoto en Codex y OpenCode está sin reverificar (§Supuestos) |
| C-06 | OAuth del cliente: descubrimiento, PKCE en loopback, flujo de dispositivo, token y caducidad | §Decisiones (Credenciales, Alcance OAuth, Flujos sin cabeza, Caducidad, CI), §Alcance F4; CA-17..CA-22 y criterios sin GWT de F4 | Ambiguo: la forma de los endpoints de K4 no se conoce; se prueba contra un servidor falso basado en los RFC |
| C-07 | Transversal: fixtures de contrato, tests de seguridad, docs, CHANGELOG, interop y mantenimiento del ciclo | §Decisiones (Contratos, Runtimes, Hooks), §Criterios (Seguridad, Transversales), §Pruebas | Claro |
| C-08 | Validación real de F4 contra Kairos con K4 | §Alcance (Fuera: validación con Kairos real hasta K4), criterio «Pendiente externo» | Claro en el qué; el cuándo depende de Kairos |

**Ambigüedades / información que falta:**

- **Marca del payload de los hooks (C-02).** Si `SessionEnd`/`SessionStart` no traen ninguna marca fiable de subagente, petición interna o turno sin cambios, el filtro se decide con el usuario. Supuesto: hay al menos una señal útil (por ejemplo, la ausencia de cambios en el repo se puede deducir sin el payload) y la decisión no reabre la spec.
- **Endpoints OAuth de K4 (C-06).** Supuesto: K4 sigue RFC 9728, RFC 8414, RFC 7636, RFC 8628 y RFC 8707 sin extensiones propias. Si se desvía, se paga en C-08.
- **Formato de MCP remoto en Codex y OpenCode (C-05, C-06).** Supuesto: se reverifica con la doc oficial al empezar F3 (skill `research-first`) y cabe en una plantilla por cliente.
- **Tope de presupuesto y plazo.** La spec no los fija. Supuesto: no hay tope. Las cifras de esta evaluación sirven de referencia para el plan.

---

## Datos necesarios para una evaluación completa

- [x] **Requerimientos** completos y sin ambigüedades (salvo las tres incógnitas declaradas)
- [x] **Alcance** de cada característica acotado (qué entra y qué NO)
- [x] **Criterios de aceptación / éxito** por característica
- [ ] **Restricciones** (deadline, presupuesto, compliance, técnicas): sin tope de presupuesto ni plazo
- [x] **Dependencias externas** (equipos, proveedores, APIs) identificadas: K0 y K4 de Kairos, formatos MCP de Codex y OpenCode
- [x] **Contexto técnico** del proyecto (stack, integraciones) disponible
- [x] **Tarifa/hora y supuestos de coste** confirmados (`.claude/rates.json`)

---

## Supuestos económicos (ajustables)

**Coste = (horas × tarifa) + coste de tokens de IA.** Importes en **EUR**.

| Parámetro | Valor | Nota |
|-----------|-------|------|
| Tarifa de desarrollo | 50 €/h | `.claude/rates.json` (`tarifaHora`) |
| Modelo IA asumido | claude-opus-5-5 | `rates.json` (`modeloIA`). Implementa Claude con `implementer` y revisa `reviewer` con opus. Codex está suspendido para implementar |
| Precio input | 3,68 € / 1M tokens (4 USD) · escritura de caché 4,60 € (5 USD) · lectura de caché 0,184 € (0,2 USD) | `rates.json`, verificado el 2026-10-20 (57 días, dentro de la ventana de 90) |
| Precio output | 18,40 € / 1M tokens (20 USD) | Ídem |
| Tipo de cambio | 1 USD = 0,92 € | **Supuesto** (`_nota_fx` de `rates.json`), no es un dato verificado |
| Margen de contingencia | 20 % | Sobre las horas base humanas e IA |
| Supervisión | 25 % de las horas IA | `ratioSupervision` |
| Ratio tokens→hora | 716.989,5 tok/h | Mediana vigente de `CALIBRATION.md` (la que usa `usage-meter.py`; precedencia sobre el default de 300.000) |
| Reparto de tokens facturables | 92 % entrada y escritura de caché · 8 % salida | Supuesto heredado de kairos-memory (ventanas medidas del repo) |
| Lectura de caché | ≈ 12 × los facturables | Supuesto bajo-medio, el mismo que en kairos-memory |
| Coste combinado | ≈ 7,91 € por M facturable | 0,92 × 4,60 + 0,08 × 18,40 + 12 × 0,184 |
| Revisión y corrección | línea propia por característica, de ×1,4 a ×2 la implementación | Doctrina LES-009 y `CALIBRATION.md` (graphiti-memory, training-data-services, auditoria-astra: los fixes de revisión no presupuestados suman del 50 % al 700 %) |
| Ciclo extra por contrato compartido | +1,5 h a +2,0 h IA por contrato | Retro de kairos-memory: el contrato de redacción de Kairos cambió tres veces. Contratos contados: sobre de errores (C-01), eventos y `capabilities.features` (C-04), `/v1/auth/me` y formatos MCP de los clientes (C-05), servidor de autorización K4 (C-06 y C-08) |
| Mantenimiento del ciclo | 2,5 h IA en C-07 | Retro de kairos-memory: T-28 (ledger cerca de 256 KiB), T-30 y T-31 (instalador por junctions), más la réplica de la CI en Linux al cerrar cada fase |
| Proceso (evaluación + plan) | ≈ 1,0 M facturables ≈ 8 € | Analogía con kairos-memory (1,06 M medidos en spec, evaluación, diseño y plan). Va aparte (LES-008) |

---

## Evaluación por característica

### C-01 — Cliente MCP: User-Agent, clasificación de errores y host fijo

- **Requisito origen**: §Manejo de errores, §Alcance F1; CA-01..CA-04; criterio de seguridad del host fijo.
- **Descripción**: el cliente envía `User-Agent: custom-agents/<versión>`. Además clasifica 401, 403 `forbidden`, Cloudflare 1xxx, 429 con `Retry-After`, 5xx con entrega incierta y 422 desconocido como rechazo permanente. Cada caso tiene su fila en `/doctor` y en `references/kairos.md`. Corrige el P1 de Cloudflare.
- **Complejidad**: Media. `mcp-client.py` (520 líneas) ya no registra manejadores de redirección y ya lee `Retry-After` (líneas 290-364). El trabajo consiste en ampliar la tabla de clases y los remedios.
- **Esfuerzo**: 12 h humanas · 6,5 h IA (2,0 implementar + 3,0 revisión + 1,5 ciclo del contrato de errores) · confianza Media
- **Previsión IA**: 4,29 M in / 0,37 M out tok · 36,9 €
- **Coste**: (12 h × 50 €/h) + 36,9 € = **637 €**
- **Impacto / áreas afectadas**: `agent-kits/shared/mcp-client.py`, `agent-kits/shared/doctor.py`, `skills/knowledge-services/backends/kairos.py`, `skills/knowledge-services/references/kairos.md`, `skills/knowledge-services/scripts/fixtures/mcp_fake_server.py`
- **Dependencias y prerequisitos**: fixtures de contrato de C-07 (commit `6d8590b`). Es la base del diagnóstico de C-05 (lectura real) y de C-06 (401 con `WWW-Authenticate`).
- **Riesgos**: que el cuerpo de error de Cloudflare cambie según la regla del proxy. La versión debe salir de `package.json` sin abrir ficheros en caliente desde los hooks.
- **Incógnitas / preguntas abiertas**: ¿el 429 `too_many_streams` necesita otro plazo de espera que `rate_limited`? Por defecto se trata igual.

### C-02 — Journal: investigación del payload, filtro, resumen sin cita y depuración

- **Requisito origen**: §Flujo (investigación previa de F1), §Alcance F1; CA-05..CA-07; `sesion.resumen` en `/setup`.
- **Descripción**: primero se investiga qué marca del payload distingue un subagente, una petición interna y una sesión de un turno sin cambios, con muestras redactadas. Después, el journal deja de escribir esas sesiones. El resumen determinista nunca cita el turno y hay un comando de depuración con `--apply`. `/setup` explica `sesion.resumen`.
- **Complejidad**: Alta. `journal.py` tiene 2.850 líneas, con outbox, `capture-end` y recuperación temprana, y en Windows la captura de `SessionEnd` ya no cabe en su presupuesto de 1,5 s.
- **Esfuerzo**: 14 h humanas · 7,0 h IA (1,0 investigación + 2,5 implementar + 3,5 revisión y corrección) · confianza Media-Baja
- **Previsión IA**: 4,62 M in / 0,40 M out tok · 39,7 €
- **Coste**: (14 h × 50 €/h) + 39,7 € = **740 €**
- **Impacto / áreas afectadas**: `agent-kits/shared/journal.py`, `hooks/session-context.py`, launcher de `SessionEnd`, `commands/setup.md`, tests del journal
- **Dependencias y prerequisitos**: ninguna de Kairos. Si no aparece una marca fiable, hay que decidir con el usuario antes de filtrar.
- **Riesgos**: perder memoria al filtrar de más (la spec manda conservar ante la duda). Los payloads difieren entre Claude Code, Codex y OpenCode. La depuración puede borrar entradas útiles si no se exige `--apply`.
- **Incógnitas / preguntas abiertas**: la marca del payload; ¿la muestra debe cubrir los tres runtimes o basta con Claude Code y degradar en el resto?

### C-03 — `recertify` de entradas aprobadas sin recibo

- **Requisito origen**: §Alcance F1; CA-08; aviso de `knowledge-sync` que nombra `recertify`.
- **Descripción**: la nueva operación `knowledge-curation.py recertify <id>` genera candidato y recibo conservando ID, ruta y cuerpo. El curador lo aprueba por la vía normal y `curator-gate.py` lo admite sin `id_collision`.
- **Complejidad**: Media. Toca el canon del curador (ADR-018) y por eso la revisión pesa más que la implementación.
- **Esfuerzo**: 8 h humanas · 4,0 h IA (1,5 implementar + 2,5 revisión) · confianza Media-Alta
- **Previsión IA**: 2,64 M in / 0,23 M out tok · 22,7 €
- **Coste**: (8 h × 50 €/h) + 22,7 € = **423 €**
- **Impacto / áreas afectadas**: `agent-kits/shared/knowledge-curation.py`, `agent-kits/knowledge-curator/curator-gate.py`, `skills/knowledge-services/scripts/knowledge-sync.py`
- **Dependencias y prerequisitos**: ninguna externa.
- **Riesgos**: abrir una vía para reescribir `approved/` sin pasar por el curador. Hay que probar que el cuerpo no cambia.
- **Incógnitas / preguntas abiertas**: ninguna relevante.

### C-04 — Ergonomía del adaptador: `id_prefix`, `--check`, `--dry-run --verbose`, hitos y `evidence/`

- **Requisito origen**: §Alcance F2; CA-09..CA-13; idempotencia del `event_id`.
- **Descripción**: son cinco mejoras pequeñas: prefijo dominante con aviso, «no aplica» en `--check`, descarte explicado en `episodic-sync`, título y etiquetas de hitos con `category` condicional y carpeta de evidencia con redacción.
- **Complejidad**: Media. Cada pieza es pequeña, pero toca `kairos.py` (2.671 líneas) y el contrato de eventos.
- **Esfuerzo**: 14 h humanas · 7,5 h IA (2,5 implementar + 3,5 revisión + 1,5 ciclo del contrato de eventos y `capabilities.features`) · confianza Media
- **Previsión IA**: 4,95 M in / 0,43 M out tok · 42,5 €
- **Coste**: (14 h × 50 €/h) + 42,5 € = **743 €**
- **Impacto / áreas afectadas**: `skills/knowledge-services/backends/kairos.py`, `skills/knowledge-services/scripts/episodic-sync.py`, `skills/knowledge-services/scripts/knowledge-sync.py`, `commands/setup.md`, redacción del curador
- **Dependencias y prerequisitos**: C-01 (clasificación de errores en `--check`). `category` solo con K0, así que se prueba con una fixture que lo anuncie y con otra que no.
- **Riesgos**: cambiar el `event_id` de hitos ya enviados (rompería la idempotencia en Kairos). Que la evidencia copie un secreto sin redactar.
- **Incógnitas / preguntas abiertas**: cuándo publica K0 `capabilities.features`. No bloquea.

### C-05 — Registro del MCP en los tres clientes, `read_key_file` opcional y `--status`

- **Requisito origen**: §Alcance F3; CA-14..CA-16.
- **Descripción**: `/setup` registra Kairos como MCP en Claude Code, Codex y OpenCode con la clave de solo lectura y sin escribirla en el repo. `read_key_file` pasa a ser opcional si la clave de escritura lee (con una lectura real). `--status` resume por iniciativa y ofrece marcar lo histórico.
- **Complejidad**: Media-Alta. Hay tres formatos de configuración que evolucionan por separado y la clave no puede acabar en un fichero versionado.
- **Esfuerzo**: 14 h humanas · 9,0 h IA (2,5 implementar + 3,5 revisión + 1,5 ciclo de `/v1/auth/me` + 1,5 ciclo de los formatos MCP de Codex y OpenCode) · confianza Media-Baja
- **Previsión IA**: 5,94 M in / 0,52 M out tok · 51,1 €
- **Coste**: (14 h × 50 €/h) + 51,1 € = **751 €**
- **Impacto / áreas afectadas**: `commands/setup.md`, `agent-kits/shared/doctor.py`, `agent-kits/shared/capabilities.py`, `skills/knowledge-services/backends/kairos.py`, `scripts/export-interop.py` (si cambia `/setup`)
- **Dependencias y prerequisitos**: C-01. Reverificar con la doc oficial el formato de MCP remoto de cada cliente (`research-first`).
- **Riesgos**: escribir la clave en `.mcp.json`, `opencode.json` o `config.toml` del proyecto (versionados). Que el formato de Codex u OpenCode cambie durante la iniciativa.
- **Incógnitas / preguntas abiertas**: ¿registro de usuario o de proyecto en cada cliente? Supuesto: de usuario, para no tocar ficheros versionados.

### C-06 — OAuth del cliente: descubrimiento, PKCE en loopback, flujo de dispositivo, token y caducidad

- **Requisito origen**: §Decisiones (Credenciales, Alcance OAuth, Flujos sin cabeza, Caducidad, CI), §Alcance F4; CA-17..CA-22; criterios de seguridad transversales.
- **Descripción**: es un módulo nuevo en `agent-kits/shared/`. Cubre el descubrimiento RFC 9728/8414 con el `resource` validado, PKCE `S256` con `state` y un puerto efímero en loopback, el flujo de dispositivo RFC 8628 con `interval`/`slow_down`, y el token `mpo_` guardado como la clave. También la convivencia con `mp_`, el aviso a 14 días desde `GET /v1/auth/me`, la reconexión, los dos tokens por uso, `mcp login` y el diagnóstico del 401 con `WWW-Authenticate`. Se prueba contra un servidor de autorización falso.
- **Complejidad**: Muy alta. Es código de seguridad nuevo, con servidor HTTP local, flujos con estado y el requisito de no filtrar secretos en ningún canal.
- **Esfuerzo**: 40 h humanas · 20,0 h IA (6,0 implementar + 12,0 revisión con Lente C y corrección + 2,0 ciclo del contrato K4) · confianza Baja
- **Previsión IA**: 13,19 M in / 1,15 M out tok · 113,5 €
- **Coste**: (40 h × 50 €/h) + 113,5 € = **2.113 €**
- **Impacto / áreas afectadas**: módulo OAuth nuevo en `agent-kits/shared/`, `agent-kits/shared/mcp-client.py`, `agent-kits/shared/doctor.py`, `commands/setup.md`, `skills/knowledge-services/backends/kairos.py` (lectura del fichero de token con la validación de permisos actual, POSIX y ACL de Windows), servidor de autorización falso en los fixtures de tests
- **Dependencias y prerequisitos**: C-01 (clasificación del 401) y C-05 (registro MCP que luego usa `mcp login`). Lente C obligatoria (`review-lens-select.py` la activará por rutas de autenticación y tokens).
- **Riesgos**: fugas del `code_verifier`, del código de dispositivo o del token en logs y errores. Secuestro del puerto de loopback. Seguir redirecciones hacia otro host. En Windows, el cortafuegos puede interferir con el loopback. Retrabajo cuando K4 se publique si se desvía de los RFC.
- **Incógnitas / preguntas abiertas**: endpoints y `scopes` exactos de K4; cómo pide el portal de Kairos los dos tokens por usuario.

### C-07 — Transversal: fixtures de contrato, tests de seguridad, documentación y mantenimiento del ciclo

- **Requisito origen**: §Decisiones (Contratos, Runtimes, Hooks), §Criterios (Seguridad y Transversales), §Pruebas.
- **Descripción**: fixtures versionadas desde Kairos `main` `6d8590b` (`/v1/auth/me`, errores, `event_type`). Tests de seguridad transversales: un secreto que no aparece tras cada flujo, hooks sin red y el módulo OAuth no importado por ellos. También documentación, CHANGELOG EN/ES, regenerar interop, una prueba de humo contra Kairos real con `mp_` en F1, la réplica de la CI en Linux al cerrar cada fase y el mantenimiento del ciclo (ledger, instalador y CI).
- **Complejidad**: Media.
- **Esfuerzo**: 14 h humanas · 9,0 h IA (1,0 fixtures + 1,5 tests de seguridad + 1,5 docs, CHANGELOG e interop + 1,0 réplica Linux + 2,5 mantenimiento del ciclo + 1,5 revisión) · confianza Media
- **Previsión IA**: 5,94 M in / 0,52 M out tok · 51,1 €
- **Coste**: (14 h × 50 €/h) + 51,1 € = **751 €**
- **Impacto / áreas afectadas**: `skills/knowledge-services/scripts/fixtures/`, `tests/integration/kairos-it.py`, `docs/`, `CHANGELOG.md`, `CHANGELOG.es.md`, `interop/`, `skills/knowledge-services/scripts/test_nucleo_sin_backend_concreto.py`
- **Dependencias y prerequisitos**: el commit `6d8590b` ya está en el remoto de Kairos (lo afirma la spec). Pila aislada de Kairos para `kairos-it.py`.
- **Riesgos**: la deriva entre fixtures y Kairos real. Con más de 20 tareas, el ledger se acerca al tope de 256 KiB (pasó en kairos-memory).
- **Incógnitas / preguntas abiertas**: disponibilidad de la pila aislada para la prueba de humo de F1.

### C-08 — Validación real de F4 contra Kairos con K4 (pendiente externo)

- **Requisito origen**: §Alcance (Fuera), criterio «Pendiente externo» de F4.
- **Descripción**: cuando Kairos publique K4, se repiten CA-17..CA-22 contra el servidor real y se corrige la diferencia con el servidor falso.
- **Complejidad**: Media.
- **Esfuerzo**: 4 h humanas · 2,5 h IA (1,5 prueba y corrección + 1,0 ciclo del contrato) · confianza Baja
- **Previsión IA**: 1,65 M in / 0,14 M out tok · 14,2 €
- **Coste**: (4 h × 50 €/h) + 14,2 € = **214 €**
- **Impacto / áreas afectadas**: módulo OAuth, `tests/integration/kairos-it.py`
- **Dependencias y prerequisitos**: **K4 publicado** (externo). No bloquea el cierre de F1-F4.
- **Riesgos**: si K4 se desvía de los RFC, esta línea se queda corta. La desviación se presupuesta aparte, no con este margen.
- **Incógnitas / preguntas abiertas**: fecha de K4.

---

## Comparativa

| # | Característica | Complejidad | Horas humanas | Horas IA (base) | Coste € | Tokens | Prioridad | Confianza |
|---|---------------|-------------|-------|-------|---------|--------|-----------|-----------|
| C-06 | OAuth del cliente (F4) | Muy alta | 40 h | 20,0 h | 2.113 € | 14,34 M | Alta | Baja |
| C-05 | Registro MCP, lectura y `--status` (F3) | Media-Alta | 14 h | 9,0 h | 751 € | 6,45 M | Media | Media-Baja |
| C-07 | Transversal y ciclo | Media | 14 h | 9,0 h | 751 € | 6,45 M | Alta | Media |
| C-04 | Ergonomía del adaptador (F2) | Media | 14 h | 7,5 h | 743 € | 5,38 M | Media | Media |
| C-02 | Journal (F1) | Alta | 14 h | 7,0 h | 740 € | 5,02 M | Alta | Media-Baja |
| C-01 | Cliente MCP y errores (F1) | Media | 12 h | 6,5 h | 637 € | 4,66 M | Crítica | Media |
| C-03 | `recertify` (F1) | Media | 8 h | 4,0 h | 423 € | 2,87 M | Alta | Media-Alta |
| C-08 | Validación con K4 (externo) | Media | 4 h | 2,5 h | 214 € | 1,79 M | Baja | Baja |
| | **Total (base, sin margen)** | | **120 h** | **65,5 h** | **6.372 €** | **46,96 M** | | |

Horas IA por fase (base → con margen del 20 %): **F1** 17,5 → 21,0 h · **F2** 7,5 → 9,0 h · **F3** 9,0 → 10,8 h · **F4** 20,0 → 24,0 h · **transversal** (repartido entre fases) 9,0 → 10,8 h · **validación K4** (externa) 2,5 → 3,0 h.

---

## Presupuesto total

| Concepto | Cálculo | Importe |
|----------|---------|---------|
| Desarrollo (humano equivalente, base) | 120 h × 50 €/h | 6.000 € |
| Margen de contingencia | +20 % sobre desarrollo base | 1.200 € |
| Tokens IA (input y escritura de caché) | 51,85 M × 4,60 € | 238,5 € |
| Tokens IA (output) | 4,51 M × 18,40 € | 83,0 € |
| Tokens IA (lectura de caché) | ≈ 676 M × 0,184 € | 124,4 € |
| **Total de referencia (con margen)** | | **7.646 €** |
| Ciclo agéntico previsto | tokens 445,9 € + supervisión 19,65 h × 50 € (982,5 €) + proceso ≈ 8 € | **≈ 1.436 €** |

Los tokens se calculan sobre las horas IA con margen (78,6 h × 716.989,5 tok/h). El coste de referencia supone un desarrollo humano. El del ciclo agéntico es el que se espera pagar con `implementer` y `reviewer`.

---

## Productividad IA (humano vs. IA)

| KPI | Valor |
|-----|-------|
| Horas humanas estimadas | 144 h (120 h base) |
| Horas IA (ejecución) | 78,6 h (65,5 h base) |
| Supervisión humana | 19,65 h |
| **Horas totales (IA + supervisión)** | **98,25 h** |
| Horas ahorradas | 45,75 h |
| **Ahorro** | **31,8 %** |
| **Multiplicador de productividad** | **×1,47** |
| FTE equivalentes *(opcional)* | 0,29 |

> Las horas se muestran **con el margen de contingencia (+20 %)** ya aplicado sobre las horas base (humanas e IA). El multiplicador es bajo porque dos tercios de las horas IA son revisión y corrección. Así lo marca el histórico de integraciones de red en este repo (graphiti-memory, kairos-memory y training-data-services). No es un rendimiento del agente.

---

## Recomendación

- **Veredicto**: **go**, que el usuario ya decidió el 2026-12-16. F1-F4 se cierran contra fixtures y el servidor falso. La validación de F4 con Kairos real (C-08) queda como pendiente externo hasta K4 y no bloquea el cierre.
- **Quick wins** (bajo coste, alto valor): C-01 (el User-Agent y el diagnóstico de Cloudflare desbloquean a los proyectos detrás del proxy) y C-03 (`recertify`, acotada y sin dependencias).
- **Costosas / a valorar**: C-06 (≈ 30 % de las horas IA, y su revisión con Lente C es la partida más grande) y C-05 (dos contratos externos en movimiento).
- **Orden sugerido**: C-07 (fixtures `6d8590b` y humo con `mp_`) → C-01 → C-03 → C-02 → C-04 → C-05 → C-06 → C-08 cuando haya K4. C-01 es la base del diagnóstico de C-04, C-05 y C-06. La investigación de C-02 puede arrancar en paralelo con C-01 para no retrasar F1 si hay que preguntar al usuario. C-05 registra el MCP con `mp_` antes de que C-06 añada `mcp login`. El resto de C-07 (tests de seguridad, docs, interop y réplica Linux) se reparte al cierre de cada fase.
- **Fuera de alcance recomendado**: F6 (depende de K0), el refresh de tokens y cualquier dependencia de `key.scopes`/`project_ids`, como dice la spec.

---

## Riesgos transversales

| Riesgo | Probabilidad | Impacto | Mitigación |
|--------|-------------|---------|------------|
| Kairos cambia un contrato durante la iniciativa (en kairos-memory, el de redacción cambió tres veces) | Media | Alto | Fixtures versionadas con commit de origen, un ciclo de revisión extra por contrato ya presupuestado y humo contra Kairos real en F1 |
| K4 se desvía de los RFC y F4 hay que rehacerlo en parte | Media | Medio | Módulo OAuth aislado, servidor falso solo con lo que piden los RFC y C-08 como línea propia. Si la desviación es grande, se presupuesta aparte |
| Fuga de un secreto (token, `code_verifier`, código de dispositivo, clave) en logs, journal, errores o ficheros versionados | Baja | Crítico | Lente C en C-01, C-05 y C-06; test que busca el valor tras cada flujo; reutilizar la validación de permisos actual (POSIX y ACL de Windows) |
| La revisión se dispara por encima del presupuesto (hay retros con +168 % a +761 % en IA) | Alta | Medio | Revisión presupuestada en su propia línea (de ×1,4 a ×2), cierre de fase con 0 Critical/Important y los Minor a deuda, bucle acotado a 3 |
| El journal filtra de más y se pierde memoria, o el `SessionEnd` se pasa de su plazo en Windows | Media | Medio | Conservar ante la duda (spec), medir el coste del filtro en el hook y no abrir red ni git en el camino caliente |
| Los formatos MCP de Codex u OpenCode cambian o no admiten OAuth remoto como se espera | Media | Medio | `research-first` al empezar F3, un test de generación por cliente y degradar con aviso |
| Mantenimiento del ciclo: el ledger pasa de 256 KiB, el instalador falla o hay rojos en Linux al final | Media | Medio | 2,5 h reservadas en C-07, archivar la evidencia de las fases cerradas y réplica de `ci.yml` en Linux al cierre de cada fase |

---

## Siguiente paso

Se aprueban para planificar **C-01 a C-07** (F1-F4 y el transversal), en el orden sugerido. **C-08** entra en el plan como tarea bloqueada por K4, fuera del criterio de cierre. El agente **`planner`** genera `improvement-plan.md` + `tasks.md` en esta carpeta, hereda las horas y costes de cada característica sin re-estimar y marca la Lente C en las tareas de C-01, C-05 y C-06. Implementa Claude con `implementer` y revisa `reviewer` con opus; Codex está suspendido para implementar. Al crear el plan, `planner` actualiza la fila **Plan** de esta evaluación y el campo `plan:` de la spec.

---

## Changelog

| Fecha | Cambio |
|-------|--------|
| 2026-12-16 | Evaluación inicial (8 características, calibrada con la retro de kairos-memory); estado `en-revision` |
| 2026-12-16 | Nota del plan: el coordinador añade T-34 (relaciones deterministas de hitos y su traducción a `facts` en el adaptador `kairos`, acordada con Kairos y dentro del objetivo del usuario) en C-04: +4,5 h IA base (+5,4 h con margen) y +8,4 h humanas base (1 a 1,5 días). Totales con T-34: 84,0 h IA con margen (70,0 base), 154,1 h humanas con margen, ≈ 8.181 € de referencia y ≈ 1.535 € de ciclo agéntico. Las cifras de esta evaluación no se reescriben: el plan es la fuente vigente |
| 2026-12-16 | Nota del plan (cambio de reparto, «Sí, cread kairos-mem»): el login, el registro del MCP y el cliente OAuth (C-05 parcial y C-06) pasan al plugin aparte `kairos-mem`; aquí quedan la delegación (T-35..T-37), la caducidad y la captura sin duplicar, y C-08 pasa a validar contra `kairos-mem` publicado. Totales vigentes del plan: 68,4 h IA con margen (57,0 base), 124,0 h humanas con margen, ≈ 49,0 M tokens facturables. La evaluación original no se reescribe: el plan es la fuente vigente |
| 2026-12-16 | Nota del plan (versión mayor sin modo heredado, custom-agents v5.0.0 y `kairos-mem` v1.0.0): todo lo que va hacia Kairos lo hace `kairos-mem`; no hay modo con clave `mp_`. Se cancelan además T-05 (diagnósticos 401/403/Cloudflare del adaptador, ahora errores tipados de `kairos-mem`) y T-20 (clave de lectura opcional); entran T-38 (retirada de lo que duplica a `kairos-mem`; `mcp-client.py` se queda) y T-39 (migración: CHANGELOG, guía ES/EN, aviso en `/doctor`). Totales vigentes: 69,0 h IA con margen (57,5 base), 123,7 h humanas con margen, ≈ 49,5 M tokens facturables. La evaluación original no se reescribe: el plan es la fuente vigente |
| 2026-12-16 | Nota del plan: se añade T-40 (`kairos-mem` en el marketplace de daycry sin dependencia dura en `plugin.json` (el usuario la descartó: obligaría a instalarlo a todos y rompe la independencia del backend), oferta de instalación en `/setup`, test contra dependencias duras de un backend y adaptación de `release.py`, linter y tests a varios plugins; bloqueada externamente en el tag o SHA de v1.0.0), +3,5 h IA base (+4,2 con margen). Totales vigentes: 73,2 h IA con margen (61,0 base), 130,3 h humanas con margen, ≈ 52,5 M tokens facturables. La evaluación original no se reescribe: el plan es la fuente vigente |
| 2026-12-16 | Nota del plan: la sesión `kairos-mem` aceptó el contrato de su CLI v1 (salidas 0, 2..8 y 64, error JSON por stdout, `call` con `--root`/`--project`/`--timeout-ms`, `version` con `contract` "1" y `status` con `capture` y `expires_at`; `token` no lo usa custom-agents). Se reajustan T-26, T-35, T-36 y T-37 sin cambiar horas: los totales siguen en 73,2 h IA con margen. Los esquemas se vendorizarán desde `kairos-mem/contracts/cli/v1/` |
