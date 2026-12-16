---
design: n/a
test-plan: n/a (sin UI)
generacion:                # ventana compartida con tasks.md
  inicio: 2026-12-16T17:56:16Z
  fin: 2026-12-16T18:28:18Z
  fuente: estimado
  tokens_reales: null
  eur: null
  horas_ia: 0.1   # estimado a juicio: reloj de la ventana, sin tokens medidos (el meter degradó: sin transcripciones)
  duracion: 32m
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
| Tiempo humano | **124h** (103,3h base +20 %) | 0h | Baja (las horas humanas nunca se han validado en este repo) |
| Tiempo IA (ejecución) | **68,4h** (+ 17,1h supervisión) | 0h | Media-Baja |
| Coste total | **6585 €** de referencia (humano equivalente con margen + tokens 388 €) · ciclo agéntico ≈ **1251 €** | 0 € | Media (referencia) / Baja (ciclo) |
| Tokens IA | **49,04M** facturables (in 45,12M / out 3,92M) + ≈ 589M de lectura de caché | 0 | Baja |
| Multiplicador productividad | **×1,45** | — | — |
| Tareas | **37** | 0 hechas | — |

> Hereda las cifras de la evaluación por característica (sin re-estimar) y las reparte en tareas con el mismo reparto por característica; la suma por fase cuadra con ella. El coste de referencia del cuadro de mando es la cifra de la evaluación (7.646 €); la suma de las partidas calculadas aquí puede diferir por redondeo.

---

## Estimación por fase

| Fase | Estimado (h IA, con margen) | Tokens (in / out) | Coste € (tokens) |
|------|-------------|-------------------|---------|
| Fase 1 — Cimientos transversales (C-07) | 4,5 | 2,97M / 258k | 25,5 |
| Fase 2 — Cliente MCP: User-Agent y errores (C-01, F1) | 7,8 | 5,15M / 447k | 44,2 |
| Fase 3 — `recertify` (C-03, F1) | 4,8 | 3,17M / 275k | 27,2 |
| Fase 4 — Journal útil (C-02, F1) | 8,4 | 5,54M / 482k | 47,6 |
| Fase 5 — Ergonomía del adaptador y relaciones de hitos (C-04, F2) | 14,4 | 9,50M / 826k | 81,7 |
| Fase 6 — Delegación en `kairos-mem`, lectura y `--status` (C-05, F3) | 8,4 | 5,54M / 482k | 47,6 |
| Fase 7 — Credenciales vía `kairos-mem`: token, caducidad y captura única (C-06, F4) | 10,8 | 7,12M / 619k | 61,3 |
| Fase 8 — Cierre transversal (C-07, parte final) | 6,3 | 4,16M / 361k | 35,7 |
| Fase 9 — Validación contra `kairos-mem` publicado (C-08, externa) | 3 | 1,98M / 172k | 17 |
| **Total** | **68,4h** | **45,12M / 3,92M** | **387,9 €** |

Horas IA base por característica tras el cambio de reparto del 2026-12-16 (con la T-34 de hitos): C-07 9 · C-01 6,5 · C-03 4 · C-02 7 · C-04 12 · C-05 7 · C-06 9 · C-08 2,5 = 57 h IA (68,4 h con margen). La evaluación original sumaba 65,5 h base; salen 21,5 h (cliente OAuth y registro MCP, trasladados a `kairos-mem`), entran 4,5 (T-34) y 9,0 (delegación, T-35..T-37). La Fase 8 recoge la parte de C-07 que la evaluación reparte al cierre.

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
| Desarrollo (humano, base) | 103,3 h × 50 €/h | 5164 € |
| Margen de contingencia | +20 % sobre desarrollo base | 1033 € |
| Tokens IA (input y escritura de caché) | 45.12 M × 4,60 € | 207,5 € |
| Tokens IA (output) | 3.92 M × 18,40 € | 72,2 € |
| Tokens IA (lectura de caché) | ≈ 589 M × 0,184 € | 108,3 € |
| **Total estimado de referencia (con margen)** | | **6585 €** (la evaluación original decía 7.646 €; ver el cambio de reparto) |
| Ciclo agéntico previsto | tokens ≈ 388 € + supervisión 17,1 h × 50 € + proceso ≈ 8 € | **≈ 1251 €** |

---

## Previsión de tokens (por fase)

Base: claude-opus-5-5 · precios de la tabla de supuestos.

| Fase | Input (tok) | Output (tok) | Total (tok) | Coste € |
|------|------------|-------------|-------------|---------|
| Fase 1 — Cimientos transversales (C-07) | 2,97M | 258k | 3,23M | 25,5 |
| Fase 2 — Cliente MCP: User-Agent y errores (C-01, F1) | 5,15M | 447k | 5,59M | 44,2 |
| Fase 3 — `recertify` (C-03, F1) | 3,17M | 275k | 3,44M | 27,2 |
| Fase 4 — Journal útil (C-02, F1) | 5,54M | 482k | 6,02M | 47,6 |
| Fase 5 — Ergonomía del adaptador y relaciones de hitos (C-04, F2) | 9,50M | 826k | 10,32M | 81,7 |
| Fase 6 — Delegación en `kairos-mem`, lectura y `--status` (C-05, F3) | 5,54M | 482k | 6,02M | 47,6 |
| Fase 7 — Credenciales vía `kairos-mem`: token, caducidad y captura única (C-06, F4) | 7,12M | 619k | 7,74M | 61,3 |
| Fase 8 — Cierre transversal (C-07, parte final) | 4,16M | 361k | 4,52M | 35,7 |
| Fase 9 — Validación contra `kairos-mem` publicado (C-08, externa) | 1,98M | 172k | 2,15M | 17 |
| **Total** | **45,12M** | **3,92M** | **49,04M** | **387,9 €** |

**Método de estimación:** horas IA con margen × 716.989,5 tok/h, repartidas 92 % / 8 %; la lectura de caché (≈ 676 M) va aparte. Las fases incluyen la revisión y corrección (de ×1,4 a ×2 la implementación, LES-009) y un ciclo extra por contrato compartido con un sistema externo.

---

## Productividad IA (humano vs. IA)

| KPI | Valor |
|-----|-------|
| Horas humanas estimadas | 123,9 h (103,3 h base +20 %) |
| Horas IA (ejecución) | 68,4 h (57 h base +20 %) — estimación aproximada, supuesto |
| Supervisión humana | 17,1 h |
| **Horas totales (IA + supervisión)** | **85,5 h** |
| Horas ahorradas | 38,4 h |
| **Ahorro** | **31 %** |
| **Multiplicador de productividad** | **×1,45** |
| FTE equivalentes *(opcional)* | 0,24 |

> Horas con el margen del 20 % ya aplicado. El multiplicador es bajo porque dos tercios de las horas IA son revisión y corrección (histórico de integraciones de red del repo). No es un rendimiento del agente.

---

## Resumen ejecutivo

El plugin se comporta como cliente de Kairos sin centralizar nada en el servidor. Se corrigen los tres P1 del informe de cliente (User-Agent ante Cloudflare, diagnóstico de 401/403, journal con entradas basura), se añaden `recertify`, hitos legibles con relaciones deterministas (T-34) y la delegación en `kairos-mem`. Por decisión del usuario del 2026-12-16, el login con Google, el registro del MCP en los tres clientes y el cliente OAuth se trasladan al plugin aparte `kairos-mem`; aquí el adaptador `kairos` lo detecta, negocia el contrato (`version --json`), obtiene el token y llama a través de él sin leer nunca credenciales, y apaga la captura de sesiones duplicada. Sin `kairos-mem` queda el modo actual con clave `mp_`. Son 37 tareas en 9 fases (8 canceladas por el traslado; la última fase, la validación contra `kairos-mem` publicado, bloqueada y externa), con 68,4 h IA con margen.

### Objetivos

- Un proyecto con Kairos funciona detrás de Cloudflare y los errores se diagnostican por su causa (CA-01..CA-04).
- El journal deja de guardar subagentes, peticiones internas y turnos sin cambios, y se puede depurar (CA-05..CA-07).
- Las entradas aprobadas sin recibo se recertifican por la vía del curador (CA-08).
- Los hitos llegan legibles, con relaciones que Kairos proyecta como hechos (CA-09..CA-13, T-34).
- Con `kairos-mem` presente, el adaptador delega el token y las llamadas, avisa de la caducidad y no duplica la captura de sesiones; sin él, sigue el modo `mp_` (CA-14..CA-16, CA-20, CA-21 reinterpretados).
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
- [x] **Alcance** cerrado (F1-F4; F6 y K0-K5 fuera; login, registro MCP y OAuth en `kairos-mem`)
- [x] **Criterios de éxito / métricas** acordados (CA-01..CA-22 y criterios de seguridad)
- [x] **Accesos y credenciales**: ninguno nuevo; las claves y los tokens los crea el usuario, un admin o `kairos-mem`
- [x] **Entornos**: servidores falsos locales, doble local de la CLI `kairos-mem` y fixtures; pila aislada de Kairos opcional
- [x] **Stakeholders** identificados: usuario del repo y sesiones de Kairos y de `kairos-mem`
- [ ] **Dependencias externas** mapeadas: primera versión publicada de `kairos-mem` e imagen del servidor de Kairos fijada por digest, sin fecha (T-33 bloqueada); K0 sin fecha
- [ ] **Restricciones** (deadline, presupuesto): sin tope ni plazo fijados
- [x] **Tarifa/hora y supuestos de coste** confirmados (`rates.json`)

---

## Análisis de impacto

- **`agent-kits/shared/mcp-client.py`** — User-Agent, clasificación de errores, host fijo (T-03, T-04).
- **`agent-kits/shared/doctor.py` y `capabilities.py`** — filas de diagnóstico, lectura real, caducidad y vía de captura de sesiones (T-05, T-20, T-26, T-34, T-37).
- **`agent-kits/shared/journal.py`, `journal-capture.py` y `hooks/session-context.py`** — filtro, resumen sin cita y depuración (T-09..T-11).
- **`agent-kits/shared/knowledge-curation.py` y `agent-kits/knowledge-curator/curator-gate.py`** — `recertify` y carpeta de evidencia (T-06, T-17).
- **`skills/knowledge-services/`** — `backends/kairos.py`, `scripts/knowledge-sync.py`, `scripts/episodic-sync.py` y `references/kairos.md` (T-05, T-07, T-14..T-16, T-34, T-20, T-21, T-35..T-37).
- **`commands/setup.md`** — `sesion.resumen` e `id_prefix` (T-12, T-13). El registro del MCP, los tokens y `mcp login` ya no se tocan aquí: son de `kairos-mem`.
- **Módulos nuevos** — doble local de la CLI `kairos-mem` y fixtures de contrato en `skills/knowledge-services/scripts/fixtures/`; generador de relaciones `episodic_relations.py` (T-34).

---

## Cambios arquitectónicos

- **Nada se centraliza en Kairos** (spec, decisión 1): redacción, cola, curación, journal, hitos y `/doctor` siguen en el plugin (ADR-018, ADR-010).
- **Cambio de reparto (usuario, 2026-12-16, «Sí, cread kairos-mem»):** el plugin aparte `kairos-mem` (sale del `client/` de Kairos) lleva el login con Google, el registro del MCP en los tres clientes, las skills y la captura de sesiones. Se cancelan T-18, T-19, T-22..T-25, T-27 y T-28 («trasladado a kairos-mem por decisión del usuario del 2026-12-16») y entran T-35 a T-37.
- **Delegación**: el adaptador `kairos` detecta `kairos-mem` (`KAIROS_MEM_BIN`, PATH, `~/.kairos/install.json`), negocia con `kairos-mem version --json` (`{version, contract}`), obtiene el token con `kairos-mem token --resource <url>` (`{token, expires_at}` o error tipado `not_logged_in`, `expired`, `resource_mismatch`) y llama con `kairos-mem call <tool> --json` con el cuerpo por stdin. **Criterio de seguridad:** por defecto la vía `call`, para que el token no entre en el proceso del plugin ni en sus logs; `token` solo sirve para leer `expires_at` y se descarta en el acto; el `mcp-client.py` propio con ese token es solo respaldo. Nunca lee un fichero de credenciales.
- **Respaldo**: sin `kairos-mem`, el modo actual con clave `mp_`.
- **Sin captura duplicada**: con `kairos-mem` se apaga la vía episódica de sesiones hacia Kairos (la captura de sesiones es solo suya); se sigue enviando lo curado, los hitos y las relaciones (T-34, T-37).
- **Todo lo de Kairos entra por `backends/kairos.py` o el cliente MCP genérico**; el núcleo no nombra un backend (`test_nucleo_sin_backend_concreto.py`).
- **Sin red en hooks**: el envío ocurre fuera de ellos (`docs/CONSTITUTION.md`, ADR-010).
- **Contratos congelados** con el commit `6d8590b` de Kairos como fixtures versionadas; pasarán a vendorizarse desde `kairos-mem` cuando publique su primera versión (evolución de T-01, sin rehacerla).
- Sin ADR nuevo previsto salvo que T-08 obligue a decidir el filtro con el usuario (candidato por `knowledge-curation.py propose`).

---

## Archivos a crear/modificar

| Archivo | Acción | Propósito |
|---------|--------|-----------|
| `skills/knowledge-services/scripts/fixtures/kairos_mem_doble.py` | Crear | Doble local de la CLI `kairos-mem` con su contrato (T-35..T-37) |
| `skills/knowledge-services/scripts/fixtures/kairos_contract/` | Crear | Fixtures de contrato `6d8590b` (T-01) |
| `agent-kits/shared/mcp-client.py` | Modificar | User-Agent y clasificación de errores |
| `agent-kits/shared/journal.py` | Modificar | Filtro, resumen y depuración |
| `agent-kits/shared/knowledge-curation.py` | Modificar | `recertify` y evidencia |
| `agent-kits/knowledge-curator/curator-gate.py` | Modificar | Admite el recertificado y la evidencia |
| `agent-kits/shared/doctor.py` | Modificar | Diagnóstico de red, permisos, lectura y caducidad |
| `skills/knowledge-services/backends/kairos.py` | Modificar | Remedios, hitos, `category` condicional, credencial |
| `skills/knowledge-services/scripts/knowledge-sync.py y episodic-sync.py` | Modificar | `--check`, `--dry-run --verbose`, `--status`, aviso |
| `commands/setup.md` | Modificar | `sesion.resumen` e `id_prefix` |
| `tests/integration/kairos-it.py` | Modificar | Contratos de las fixtures, hechos (T-34) y fase `delegacion` (T-33) |
| `skills/knowledge-services/scripts/episodic_relations.py` | Crear | Generador neutro de relaciones deterministas (T-34) |
| `CHANGELOG.md, CHANGELOG.es.md, docs/ y interop/` | Modificar / regenerar | Documentación y los tres runtimes |
| `docs/roadmap/2026-12-16-kairos-cliente/testing/` | Crear | Informe de investigación (T-08) y validación con `kairos-mem` (T-33) |

---

## Dependencias y prerequisitos

- Orden: C-07 → C-01 → C-03 → C-02 → C-04 → C-05 → C-06, y el cierre transversal (Fase 8). C-01 es la base del diagnóstico de C-04, C-05 y C-06.
- La investigación de T-08 puede arrancar en paralelo con la Fase 2 para no retrasar F1 si hay que preguntar al usuario.
- **Bloqueado externamente:** T-33 (primera versión publicada de `kairos-mem` e imagen del servidor de Kairos fijada por digest). No bloquea el cierre de las fases 1-8; `roadmap-sync.py --cerrar` exige todas las tareas cerradas, así que el orquestador la traslada a una iniciativa propia con una cancelación autorizada y motivo al cerrar.
- Los contratos de la CLI `kairos-mem` (`version`, `token`, `call`) los fija el usuario; se prueban con un doble local hasta que `kairos-mem` publique.
- Pila aislada de Kairos opcional para `kairos-it.py`.

---

## Criterios de aceptación (global)

- [ ] CA-01..CA-16 y CA-20..CA-21 cubiertos por tests con nombres de conducta y trazados en `Cubre (tests)`/criterios de cada tarea (CA-14, CA-17..CA-19 y CA-22 se trasladan a `kairos-mem`; CA-20 y CA-21 se reinterpretan con la CLI).
- [ ] Criterios de seguridad transversales verificados por `test_seguridad_transversal_kairos_cliente.py` (sin secretos, hooks sin red, token no sale a otro host).
- [ ] `export-interop.py --check`, `lint_plugin.py`, `evals/check.py` y `test_nucleo_sin_backend_concreto.py` en verde; réplica Linux en verde.
- [ ] Cada fase cierra con revisión sin Critical/Important (Lente C donde se indica).
- [ ] Pendiente externo declarado: validación contra `kairos-mem` publicado y la imagen del servidor por digest (T-33).

---

## Riesgos y mitigaciones

| Riesgo | Probabilidad | Impacto | Mitigación |
|--------|-------------|---------|------------|
| Kairos cambia un contrato durante la iniciativa | Media | Alto | Fixtures con commit de origen (T-01) y un ciclo de revisión extra por contrato ya presupuestado |
| El contrato de la CLI `kairos-mem` cambia antes de publicarse o difiere del doble local | Media | Medio | Detección con negociación de `contract` y degradación a `mp_`, doble único en las fixtures y T-33 como línea propia |
| Fuga de un secreto en logs, journal, errores o ficheros versionados | Baja | Crítico | Lente C, canario en T-02/T-29, validación de permisos actual (POSIX y ACL de Windows) |
| La revisión supera el presupuesto | Alta | Medio | Línea propia de revisión por característica, cierre con 0 Critical/Important y bucle acotado a 3 |
| El journal filtra de más o `SessionEnd` se pasa de plazo en Windows | Media | Medio | Conservar ante la duda, medir el filtro y no abrir red ni git en el camino caliente |
| `kairos-mem` ausente o no autenticado en el entorno del usuario | Media | Medio | Respaldo con clave `mp_`, errores tipados con remedio y fila de `/doctor` (T-35..T-37) |
| El ledger supera 256 KiB o falla el instalador o la CI en Linux | Media | Medio | 2,5 h en T-32, archivo de evidencia y réplica de CI en cada cierre de fase |
| La marca del payload del hook no existe | Media | Medio | T-08 lo detecta antes de filtrar; si falta, se conserva y se decide con el usuario |

---

## Métricas de éxito

- Cero peticiones `Python-urllib` en el cliente y diagnóstico distinto para 401, 403, Cloudflare, 429, 5xx y 422.
- Cero entradas de journal de subagentes o turnos sin cambios en las sesiones nuevas.
- Cero apariciones del canario de secreto tras todos los flujos, incluida la delegación en `kairos-mem`.
- Fases 1-8 cerradas con `ledger-lint` exit 0 y CI Linux en verde; T-33 declarada como pendiente externo.

---

## Changelog del plan

| Fecha | Cambio |
|-------|--------|
| 2026-12-16 | Cambio de reparto (usuario, «Sí, cread kairos-mem»): se cancelan T-18, T-19, T-22..T-25, T-27 y T-28 («trasladado a kairos-mem por decisión del usuario del 2026-12-16»); entran T-35 (detección y contrato), T-36 (token y llamadas delegadas) y T-37 (sin captura duplicada); T-26, T-29 y T-33 se reconvierten. Totales recalculados |
| 2026-12-16 | Plan inicial: 34 tareas en 9 fases (T-34, relaciones deterministas de hitos, añadida a la Fase 5 por acuerdo con Kairos), heredadas de la evaluación (go del usuario el mismo día); estado `en-progreso` |
