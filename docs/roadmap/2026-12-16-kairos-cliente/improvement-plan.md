---
design: n/a
test-plan: n/a (sin UI)
generacion:                # ventana compartida con tasks.md
  inicio: 2026-12-16T17:56:16Z
  fin: 2026-12-16T18:41:26Z
  fuente: estimado
  tokens_reales: null
  eur: null
  horas_ia: 0.1   # estimado a juicio: reloj de la ventana, sin tokens medidos (el meter degradó: sin transcripciones)
  duracion: 45m
  ratio_usado: 716989.5
---

# 2026-12-16-kairos-cliente

> Kairos desde el plugin: cliente MCP robusto, journal útil, `recertify`, hitos legibles y relaciones, y delegación en el plugin aparte `kairos-mem` para el login y las credenciales, sin centralizar nada en el servidor.

| | |
|---|---|
| **Fecha** | 2026-12-16 |
| **Estado** | en-progreso |
| **Tipo** | Nueva Funcionalidad |
| **Prioridad** | Alta 🟠 |
| **Solicitante** | usuario del repo (decisión del 2026-12-16) |
| **Responsable** | `implementer` (Claude) con revisión de `reviewer` (opus) |
| **Spec** | [`spec.md`](spec.md) |
| **Evaluación** | [`evaluation.md`](evaluation.md) |
| **Diseño** | n/a (sin paso de diseño) |

---

## Cuadro de mando

| Métrica | Estimado | Real | Confianza |
|--------|---------|------|-----------|
| Tiempo humano | **13h** (108,6h base +20 %) | 0h | Baja (las horas humanas nunca se han validado en este repo) |
| Tiempo IA (ejecución) | **73,2h** (+ 18,3h supervisión) | 0h | Media-Baja |
| Coste total | **6929 €** de referencia (humano equivalente con margen + tokens 415 €) · ciclo agéntico ≈ **1338 €** | 0 € | Media (referencia) / Baja (ciclo) |
| Tokens IA | **52,48M** facturables (in 48,28M / out 4,20M) + ≈ 630M de lectura de caché | 0 | Baja |
| Multiplicador productividad | **×1,42** | — | — |
| Tareas | **40** | 0 hechas | — |

> Hereda las cifras de la evaluación por característica (sin re-estimar) y las reparte en tareas con el mismo reparto por característica; la suma por fase cuadra con ella. El coste de referencia del cuadro de mando es la cifra de la evaluación (7.646 €); la suma de las partidas calculadas aquí puede diferir por redondeo.

---

## Estimación por fase

| Fase | Estimado (h IA, con margen) | Tokens (in / out) | Coste € (tokens) |
|------|-------------|-------------------|---------|
| Fase 1 — Cimientos transversales (C-07) | 4,5 | 2,97M / 258k | 25,5 |
| Fase 2 — Cliente MCP: User-Agent y errores (C-01, F1) | 4,8 | 3,17M / 275k | 27,2 |
| Fase 3 — `recertify` (C-03, F1) | 4,8 | 3,17M / 275k | 27,2 |
| Fase 4 — Journal útil (C-02, F1) | 8,4 | 5,54M / 482k | 47,6 |
| Fase 5 — Ergonomía del adaptador y relaciones de hitos (C-04, F2) | 14,4 | 9,50M / 826k | 81,7 |
| Fase 6 — Delegación en `kairos-mem` y `--status` (C-05, F3) | 6 | 3,96M / 344k | 34 |
| Fase 7 — Llamadas, errores tipados, retirada de lo duplicado y captura única vía `kairos-mem` (C-06, F4) | 13,8 | 9,10M / 792k | 78,3 |
| Fase 8 — Cierre transversal y migración a v5.0.0 (C-07, parte final) | 13,5 | 8,91M / 774k | 76,6 |
| Fase 9 — Validación contra `kairos-mem` v1.0.0 publicado (C-08, externa) | 3 | 1,98M / 172k | 17 |
| **Total** | **73,2h** | **48,28M / 4,20M** | **415,1 €** |

Horas IA base por característica tras los cambios de reparto del 2026-12-16 (con la T-34 de hitos): C-07 15 · C-01 4 · C-03 4 · C-02 7 · C-04 12 · C-05 8 · C-06 8,5 · C-08 2,5 = 61 h IA (73,2 h con margen). La evaluación original sumaba 65,5 h base. Salen el cliente OAuth, el registro del MCP, los diagnósticos de red del adaptador y la clave de lectura (trasladados a `kairos-mem` o eliminados en la v5.0.0); entran T-34 (hitos), la delegación (T-35..T-37), la retirada de lo duplicado (T-38) y la migración (T-39). La Fase 8 recoge la parte de C-07 que la evaluación reparte al cierre.

---

## Presupuesto económico

**Coste = (horas × tarifa) + coste de tokens de IA.** Importes en **EUR**.

### Supuestos (ajustables)

| Parámetro | Valor | Nota |
|-----------|-------|------|
| Tarifa de desarrollo | 50 €/h | `.claude/rates.json` (`tarifaHora`) |
| Modelo IA asumido | claude-opus-5-5 | `rates.json`; implementa Claude y revisa `reviewer` con opus (Codex suspendido) |
| Precio input | 3,68 € / 1M tokens (escritura de caché 4,60 €, lectura 0,184 €) | `rates.json`, verificado el 2026-10-20 |
| Precio output | 18,40 € / 1M tokens | Ídem |
| Tipo de cambio | 1 USD = 0,92 € | **Supuesto** (`_nota_fx`), no verificado |
| Margen de contingencia | 20 % | Sobre horas base humanas e IA |
| Supervisión | 25 % de las horas IA | `ratioSupervision` |
| Ratio tokens→hora | 716.989,5 tok/h | Mediana de `CALIBRATION.md` |
| Coste combinado | ≈ 7,91 € por M facturable | 92 % entrada y escritura de caché, 8 % salida y lectura de caché ≈ 12× (heredado de kairos-memory) |

### Desglose

| Concepto | Cálculo | Importe |
|----------|---------|---------|
| Desarrollo (humano, base) | 108,6 h × 50 €/h | 5428 € |
| Margen de contingencia | +20 % sobre desarrollo base | 1086 € |
| Tokens IA (input y escritura de caché) | 48.28 M × 4,60 € | 222,1 € |
| Tokens IA (output) | 4.20 M × 18,40 € | 77,3 € |
| Tokens IA (lectura de caché) | ≈ 630 M × 0,184 € | 115,9 € |
| **Total estimado de referencia (con margen)** | | **6929 €** (la evaluación original decía 7.646 €; ver el cambio de reparto) |
| Ciclo agéntico previsto | tokens ≈ 415 € + supervisión 18,3 h × 50 € + proceso ≈ 8 € | **≈ 1338 €** |

---

## Previsión de tokens (por fase)

Base: claude-opus-5-5 · precios de la tabla de supuestos.

| Fase | Input (tok) | Output (tok) | Total (tok) | Coste € |
|------|------------|-------------|-------------|---------|
| Fase 1 — Cimientos transversales (C-07) | 2,97M | 258k | 3,23M | 25,5 |
| Fase 2 — Cliente MCP: User-Agent y errores (C-01, F1) | 3,17M | 275k | 3,44M | 27,2 |
| Fase 3 — `recertify` (C-03, F1) | 3,17M | 275k | 3,44M | 27,2 |
| Fase 4 — Journal útil (C-02, F1) | 5,54M | 482k | 6,02M | 47,6 |
| Fase 5 — Ergonomía del adaptador y relaciones de hitos (C-04, F2) | 9,50M | 826k | 10,32M | 81,7 |
| Fase 6 — Delegación en `kairos-mem` y `--status` (C-05, F3) | 3,96M | 344k | 4,30M | 34 |
| Fase 7 — Llamadas, errores tipados, retirada de lo duplicado y captura única vía `kairos-mem` (C-06, F4) | 9,10M | 792k | 9,89M | 78,3 |
| Fase 8 — Cierre transversal y migración a v5.0.0 (C-07, parte final) | 8,91M | 774k | 9,68M | 76,6 |
| Fase 9 — Validación contra `kairos-mem` v1.0.0 publicado (C-08, externa) | 1,98M | 172k | 2,15M | 17 |
| **Total** | **48,28M** | **4,20M** | **52,48M** | **415,1 €** |

**Método de estimación:** horas IA con margen × 716.989,5 tok/h, repartidas 92 % / 8 %; la lectura de caché (≈ 676 M) va aparte. Las fases incluyen la revisión y corrección (de ×1,4 a ×2 la implementación, LES-009) y un ciclo extra por contrato compartido con un sistema externo.

---

## Productividad IA (humano vs. IA)

| KPI | Valor |
|-----|-------|
| Horas humanas estimadas | 130,3 h (108,6 h base +20 %) |
| Horas IA (ejecución) | 73,2 h (61 h base +20 %) — estimación aproximada, supuesto |
| Supervisión humana | 18,3 h |
| **Horas totales (IA + supervisión)** | **91,5 h** |
| Horas ahorradas | 38,8 h |
| **Ahorro** | **29,8 %** |
| **Multiplicador de productividad** | **×1,42** |
| FTE equivalentes *(opcional)* | 0,24 |

> Horas con el margen del 20 % ya aplicado. El multiplicador es bajo porque dos tercios de las horas IA son revisión y corrección (histórico de integraciones de red del repo). No es un rendimiento del agente.

---

## Resumen ejecutivo

El plugin se comporta como cliente de Kairos sin centralizar nada en el servidor. Se corrigen los P1 del informe de cliente en lo que sigue siendo de custom-agents (User-Agent y diagnósticos del cliente MCP genérico, journal con entradas basura), se añaden `recertify`, hitos legibles con relaciones deterministas (T-34) y la delegación en `kairos-mem`. Por decisión del usuario del 2026-12-16, la separación es limpia y no compatible con versiones anteriores: **custom-agents v5.0.0 y `kairos-mem` v1.0.0**. Todo lo que va hacia Kairos (transporte, autenticación, registro del MCP, captura de sesiones) lo hace `kairos-mem`; el adaptador `kairos` solo llama a `kairos-mem call`, negocia con `version --json` y no tiene modo heredado ni claves `mp_`. Se retira del adaptador lo que lo duplica y se prepara la migración (CHANGELOG, guía ES/EN, aviso en `/doctor`). Son 40 tareas en 9 fases (10 canceladas; la última, la validación contra `kairos-mem` v1.0.0 publicado, bloqueada y externa), con 73,2 h IA con margen.

### Objetivos

- El cliente MCP genérico explica sus errores por causa y los proyectos detrás de Cloudflare funcionan (CA-01, CA-04).
- El journal deja de guardar subagentes, peticiones internas y turnos sin cambios, y se puede depurar (CA-05..CA-07).
- Las entradas aprobadas sin recibo se recertifican por la vía del curador (CA-08).
- Los hitos llegan legibles, con relaciones que Kairos proyecta como hechos (CA-09..CA-13, T-34).
- El adaptador `kairos` llama solo a `kairos-mem`, traduce sus errores tipados, avisa de la caducidad y no duplica la captura de sesiones (CA-15 y CA-20 reinterpretados); sin `kairos-mem`, error claro «instala kairos-mem».
- Migración documentada y detectada por `/doctor` para la v5.0.0.
- Ningún secreto sale a repo, journal, logs ni errores (criterios de seguridad).

---

## Reglas del implementer para esta iniciativa

- **TDD con commits RED y GREEN separados**; la salida del rojo se anota como `RED:` en el ledger.
- **Nombres de test que describen la conducta**, no el artefacto.
- **Sin red en los hooks** (test estático en T-02) y sin red real en la suite.
- **Fixtures de Kairos versionadas con el commit `6d8590b`** (T-01); nada de commits no publicados.
- **Comprobación de privacidad antes de cada commit**: `git grep --cached -lniE '<patrones de datos personales del usuario y la empresa, los de la regla de privacidad del repo>' -- . ':!.claude'` sin salida.
- **Lente C** en T-04, T-26, T-29, T-35, T-36 y T-33; cierre de fase con 0 Critical/Important, Minor a deuda y réplica de CI en Linux.
- **Multi-runtime**: las piezas no conocen runtimes; traduce `export-interop.py`, que se regenera al tocar `commands/`, `agents/` o `hooks/`.

---

## Datos necesarios para un informe completo

- [x] **Requisitos funcionales** confirmados por el solicitante (spec aprobada y reparto del 2026-12-16)
- [x] **Alcance** cerrado (F1-F4; F6 y K0-K5 fuera; login, registro MCP, OAuth y captura de sesiones en `kairos-mem`; v5.0.0 sin modo heredado)
- [x] **Criterios de éxito / métricas** acordados (CA-01..CA-22 reinterpretados y criterios de seguridad)
- [x] **Accesos y credenciales**: ninguno nuevo; los tokens los gestiona `kairos-mem`
- [x] **Entornos**: doble local de la CLI `kairos-mem`, servidores falsos y fixtures; pila aislada de Kairos opcional
- [x] **Stakeholders** identificados: usuario del repo y sesiones de Kairos y de `kairos-mem`
- [ ] **Dependencias externas** mapeadas: `kairos-mem` v1.0.0 publicado e imagen del servidor de Kairos fijada por digest, sin fecha (T-33 bloqueada); K0 sin fecha
- [ ] **Restricciones** (deadline, presupuesto): sin tope ni plazo fijados
- [x] **Tarifa/hora y supuestos de coste** confirmados (`rates.json`)

---

## Análisis de impacto

- **`agent-kits/shared/mcp-client.py`** — se queda (genérico; lo usan `mcp-fixture`, `_projection.py` y otros backends): User-Agent, clasificación de errores y host fijo (T-03, T-04).
- **`agent-kits/shared/doctor.py` y `capabilities.py`** — errores tipados de `kairos-mem`, caducidad, vía de captura de sesiones y configuración antigua (T-26, T-36, T-37, T-39).
- **`agent-kits/shared/journal.py`, `journal-capture.py` y `hooks/session-context.py`** — filtro, resumen sin cita y depuración (T-09..T-11).
- **`agent-kits/shared/knowledge-curation.py` y `agent-kits/knowledge-curator/curator-gate.py`** — `recertify` y carpeta de evidencia (T-06, T-17).
- **`skills/knowledge-services/`** — `backends/kairos.py` pasa a llamar solo a `kairos-mem` y pierde el cliente MCP propio y `read_key_file`/`write_key_file` (T-35, T-36, T-38); `scripts/knowledge-sync.py`, `scripts/episodic-sync.py` y `references/kairos.md` (T-07, T-14..T-16, T-21, T-34, T-37).
- **`commands/setup.md`** — `sesion.resumen` e `id_prefix` (T-12, T-13). El registro del MCP, los tokens y el login son de `kairos-mem`.
- **Módulos nuevos** — doble local de la CLI `kairos-mem` y fixtures de contrato en `skills/knowledge-services/scripts/fixtures/`; generador de relaciones `episodic_relations.py` (T-34); guía `docs/MIGRATION-5.0.md` y su espejo EN (T-39).

---

## Cambios arquitectónicos

- **Nada se centraliza en Kairos** (spec, decisión 1): redacción, cola, curación, journal, hitos y `/doctor` siguen en el plugin (ADR-018, ADR-010).
- **Separación limpia, versión mayor (usuario, 2026-12-16):** «la separación de custom-agents y kairos-mem no hace falta que sea compatible con versiones anteriores, vamos a hacerlo limpio y bien con una versión v5.0.0 y v1.0.0 para kairos-mem». El plugin aparte `kairos-mem` v1.0.0 lleva transporte, autenticación (login con Google), registro del MCP en los tres clientes, skills y la captura de sesiones. Se cancelan T-05, T-18, T-19, T-20, T-22..T-25, T-27 y T-28 y entran T-35..T-39.
- **Sin modo heredado ni clave `mp_`:** el adaptador `kairos` detecta `kairos-mem` (`KAIROS_MEM_BIN`, PATH, `~/.kairos/install.json`), negocia con `kairos-mem version --json` (`{"contract": "1"}`) y llama con `kairos-mem call <tool> --json` (cuerpo por stdin). Si no lo encuentra, error claro con el remedio «instala kairos-mem». **Criterio de seguridad:** el token nunca entra en el proceso del plugin; `kairos-mem token` es un comando avanzado que custom-agents no usa. Contrato CLI v1 acordado con la sesión de `kairos-mem`: salidas 0 ok, 2 `not_logged_in`, 3 `expired`, 4 `resource_mismatch`, 5 transitorio (`retry_after`), 6 `insufficient_scope`, 7 rechazo permanente (`server_code`, `http_status`), 8 incierto, 64 uso, con el error como JSON por stdout; `call` admite `--root`, `--project` y `--timeout-ms`, y `status --json --root <dir>` da `{logged_in, resource, project_id, scopes, expires_at, capture}`. La cola traduce 5 a reintento, 7 a dead-letter con motivo y 8 a incierto conciliado con `event_status`; 2, 3 y 6 dan error con remedio (`kairos-mem login`, `kairos-mem login --scope write`).
- **Retirada de lo duplicado (T-38):** fuera del adaptador `kairos` el cliente MCP propio y `read_key_file`/`write_key_file`. **`mcp-client.py` se queda**: es genérico y lo usan otros backends; antes de retirar nada se comprueba con grep quién lo usa.
- **Captura de sesiones solo de `kairos-mem`:** custom-agents no envía sesiones a Kairos; envía lo curado, los hitos y las relaciones (T-34, T-37).
- **Todo lo de Kairos entra por `backends/kairos.py`**; el núcleo no nombra un backend (`test_nucleo_sin_backend_concreto.py`).
- **Sin red en hooks**: el envío ocurre fuera de ellos (`docs/CONSTITUTION.md`, ADR-010).
- **Contratos congelados** con el commit `6d8590b` de Kairos como fixtures versionadas; pasarán a vendorizarse desde `kairos-mem` v1.0.0 al publicarse (evolución de T-01, sin rehacerla).
- Sin ADR nuevo previsto salvo que T-08 obligue a decidir el filtro con el usuario; la ruptura de v5.0.0 se documenta en el CHANGELOG y la guía de migración (T-39).

---

## Archivos a crear/modificar

| Archivo | Acción | Propósito |
|---------|--------|-----------|
| `skills/knowledge-services/scripts/fixtures/kairos_mem_doble.py` | Crear | Doble local de la CLI `kairos-mem` con su contrato (T-35..T-37) |
| `docs/MIGRATION-5.0.md y docs/en/MIGRATION-5.0.md` | Crear | Guía de migración a la v5.0.0 (T-39) |
| `.claude-plugin/marketplace.json y .agents/plugins/marketplace.json` | Modificar | Entrada `kairos-mem` por comodidad, sin dependencia dura en `plugin.json` (T-40, bloqueada hasta el tag o SHA) |
| `scripts/release.py y scripts/lint_plugin.py` | Modificar | Soporte de varios plugins: el release solo cambia la versión de custom-agents (T-40) |
| `skills/knowledge-services/scripts/fixtures/kairos_contract/` | Crear | Fixtures de contrato `6d8590b` (T-01) |
| `agent-kits/shared/mcp-client.py` | Modificar | User-Agent y clasificación de errores |
| `agent-kits/shared/journal.py` | Modificar | Filtro, resumen y depuración |
| `agent-kits/shared/knowledge-curation.py` | Modificar | `recertify` y evidencia |
| `agent-kits/knowledge-curator/curator-gate.py` | Modificar | Admite el recertificado y la evidencia |
| `agent-kits/shared/doctor.py` | Modificar | Errores por código de salida, caducidad (`status`), captura de sesiones y configuración antigua |
| `skills/knowledge-services/backends/kairos.py` | Modificar | Delegación en `kairos-mem`, errores tipados, hitos y `category` condicional; se retiran el cliente MCP propio y las claves |
| `skills/knowledge-services/scripts/knowledge-sync.py y episodic-sync.py` | Modificar | `--check`, `--dry-run --verbose`, `--status`, aviso |
| `commands/setup.md` | Modificar | `sesion.resumen` e `id_prefix` |
| `tests/integration/kairos-it.py` | Modificar | Contratos de las fixtures, hechos (T-34) y fase `delegacion` (T-33) |
| `skills/knowledge-services/scripts/episodic_relations.py` | Crear | Generador neutro de relaciones deterministas (T-34) |
| `CHANGELOG.md, CHANGELOG.es.md, docs/ y interop/` | Modificar / regenerar | Documentación y los tres runtimes |
| `docs/roadmap/2026-12-16-kairos-cliente/testing/` | Crear | Informe de investigación (T-08) y validación con `kairos-mem` (T-33) |

---

## Dependencias y prerequisitos

- Orden: C-07 → C-01 → C-03 → C-02 → C-04 → C-05 → C-06, y el cierre transversal con la migración (Fase 8). C-01 es la base del cliente genérico.
- La investigación de T-08 puede arrancar en paralelo con la Fase 2 para no retrasar F1 si hay que preguntar al usuario.
- T-38 (retirada) va después de T-36 y T-37: no se retira lo duplicado hasta que la delegación funciona.
- **Bloqueado externamente:** T-33 (`kairos-mem` v1.0.0 publicado e imagen del servidor de Kairos fijada por digest). No bloquea el cierre de las fases 1-8; `roadmap-sync.py --cerrar` exige todas las tareas cerradas, así que el orquestador la traslada a una iniciativa propia con una cancelación autorizada y motivo al cerrar.
- El contrato CLI v1 de `kairos-mem` (`version`, `status`, `call`, códigos de salida) está acordado con su sesión; se prueba con un doble local y los esquemas se vendorizarán desde `kairos-mem/contracts/cli/v1/`.
- T-40 (marketplace, oferta de instalación en `/setup` y guarda contra dependencias duras) queda bloqueada externamente en el `ref`/`sha` hasta que exista el tag o el SHA de `kairos-mem` v1.0.0; sus adaptaciones de `release.py`, linter y tests se hacen antes con TDD.
- La publicación de la v5.0.0 la hace `python3 scripts/release.py 5.0.0`.

---

## Criterios de aceptación (global)

- [ ] CA-01, CA-04..CA-13, CA-16, CA-20 y CA-21 (reinterpretados con `kairos-mem`) cubiertos por tests con nombres de conducta y trazados en las tareas; CA-02, CA-03, CA-14, CA-15 y CA-17..CA-19 y CA-22 se trasladan a `kairos-mem` o a sus errores tipados (T-36).
- [ ] Criterios de seguridad transversales verificados por `test_seguridad_transversal_kairos_cliente.py` (sin secretos, hooks sin red, token no sale a otro host).
- [ ] `export-interop.py --check`, `lint_plugin.py`, `evals/check.py` y `test_nucleo_sin_backend_concreto.py` en verde; réplica Linux en verde.
- [ ] Nada que use otro backend se retira: `mcp-client.py` y sus tests siguen en verde tras T-38.
- [ ] Cada fase cierra con revisión sin Critical/Important (Lente C donde se indica).
- [ ] Pendiente externo declarado: validación contra `kairos-mem` v1.0.0 publicado y la imagen del servidor por digest (T-33).

---

## Riesgos y mitigaciones

| Riesgo | Probabilidad | Impacto | Mitigación |
|--------|-------------|---------|------------|
| Kairos cambia un contrato durante la iniciativa | Media | Alto | Fixtures con commit de origen (T-01) y un ciclo de revisión extra por contrato ya presupuestado |
| El contrato de la CLI `kairos-mem` cambia antes de publicarse o difiere del doble local | Media | Medio | Negociación de `contract` con error claro, doble único en las fixtures y T-33 como línea propia |
| Fuga de un secreto en logs, journal, errores o ficheros versionados | Baja | Crítico | Lente C, canario en T-02/T-29, validación de permisos actual (POSIX y ACL de Windows) |
| La revisión supera el presupuesto | Alta | Medio | Línea propia de revisión por característica, cierre con 0 Critical/Important y bucle acotado a 3 |
| El journal filtra de más o `SessionEnd` se pasa de plazo en Windows | Media | Medio | Conservar ante la duda, medir el filtro y no abrir red ni git en el camino caliente |
| `kairos-mem` ausente o no autenticado en el entorno del usuario (sin modo heredado en la v5.0.0) | Media | Alto | Error claro «instala kairos-mem», errores tipados con remedio, fila de `/doctor` y guía de migración (T-35, T-36, T-39) |
| Retirar de `kairos.py` algo que usan otros backends | Baja | Alto | Grep de usuarios antes de borrar (pegado en el ledger), `mcp-client.py` se queda y la Lente A comprueba los tests de los demás backends (T-38) |
| El ledger supera 256 KiB o falla el instalador o la CI en Linux | Media | Medio | 2,5 h en T-32, archivo de evidencia y réplica de CI en cada cierre de fase |
| La marca del payload del hook no existe | Media | Medio | T-08 lo detecta antes de filtrar; si falta, se conserva y se decide con el usuario |

---

## Métricas de éxito

- Cero usos del cliente MCP propio y de `read_key_file`/`write_key_file` en el adaptador `kairos`; `mcp-client.py` y los demás backends intactos.
- Diagnóstico distinto para 401, 403, Cloudflare, 429, 5xx y 422 en el cliente genérico y errores tipados de `kairos-mem` traducidos en el adaptador.
- Cero entradas de journal de subagentes o turnos sin cambios en las sesiones nuevas.
- Cero apariciones del canario de secreto tras todos los flujos, incluida la delegación en `kairos-mem`.
- Fases 1-8 cerradas con `ledger-lint` exit 0 y CI Linux en verde; T-33 declarada como pendiente externo.

---

## Changelog del plan

| Fecha | Cambio |
|-------|--------|
| 2026-12-16 | Contrato CLI v1 de `kairos-mem` aceptado por su sesión: T-26 usa `status` (sin `token`), T-36 usa `call` con `--root`/`--project`/`--timeout-ms` y traduce los códigos de salida a la cola, T-37 decide por `capture` del proyecto y T-35 negocia `contract` 1 (cadena); los esquemas se vendorizarán desde `kairos-mem/contracts/cli/v1/` |
| 2026-12-16 | Añade T-40 (`kairos-mem` en el marketplace, sin dependencia dura en `plugin.json`: el usuario descartó declararla; `/setup` ofrece instalarlo al activar Kairos y un test impide dependencias duras de un backend; bloqueada externamente en el tag o SHA) a la Fase 8 y recalcula totales |
| 2026-12-16 | Versión mayor sin modo heredado (usuario: custom-agents v5.0.0 y `kairos-mem` v1.0.0): se cancelan T-05 y T-20; entran T-38 (retirada de lo duplicado) y T-39 (migración); T-04, T-26, T-35, T-36, T-37, T-29, T-30 y T-33 se reajustan; `mcp-client.py` se queda. Totales recalculados |
| 2026-12-16 | Cambio de reparto (usuario, «Sí, cread kairos-mem»): se cancelan T-18, T-19, T-22..T-25, T-27 y T-28 («trasladado a kairos-mem por decisión del usuario del 2026-12-16»); entran T-35 (detección y contrato), T-36 (token y llamadas delegadas) y T-37 (sin captura duplicada); T-26, T-29 y T-33 se reconvierten. Totales recalculados |
| 2026-12-16 | Plan inicial: 34 tareas en 9 fases (T-34, relaciones deterministas de hitos, añadida a la Fase 5 por acuerdo con Kairos), heredadas de la evaluación (go del usuario el mismo día); estado `en-progreso` |
