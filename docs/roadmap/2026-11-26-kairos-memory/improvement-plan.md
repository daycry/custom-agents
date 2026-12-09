---
design: design.md
test-plan: n/a (sin UI)
generacion:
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
---

# 2026-11-26-kairos-memory

> Kairos como memoria opcional de los agentes: cliente MCP genérico, motor de entrega reutilizable y primer adaptador incluido (lectura, publicación de lo aprobado, journal e hitos), sin acoplar el núcleo a ningún backend.

| | |
|---|---|
| **Fecha** | 2026-12-09 |
| **Estado** | en-progreso |
| **Tipo** | Nueva Funcionalidad |
| **Prioridad** | Alta 🟠 |
| **Solicitante** | Usuario (dueño del plugin); la sesión «kairos» valida el contrato |
| **Responsable** | `implementer` y `reviewer` sobre **Claude Opus** (rama `feat/kairos-memory`) |
| **Spec** | [`spec.md`](spec.md) (`aprobada`, 29 criterios) |
| **Evaluación** | [`evaluation.md`](evaluation.md) (go condicionado; las dos condiciones se cumplen el 2026-12-09) |
| **Diseño** | [`design.md`](design.md) — opción elegida O2 (variante: motor de entrega reutilizable `backends/_delivery.py`) |

---

## Cuadro de mando

| Métrica | Estimado | Real | Confianza |
|--------|---------|------|-----------|
| Tiempo humano | **153,0h** (127,5h base +20 %) | 0h | Baja (las horas humanas nunca se han validado en este repo) |
| Tiempo IA (ejecución) | **62,6h** (52,2h base +20 %: 20,0h implementar + 11,6h revisión + 20,6h corrección) (+ 15,7h supervisión) | 0h | Media-Baja |
| Coste total | **≈ 8.020 €** de referencia · **≈ 1.150 €** previstos del ciclo agéntico | 0 € | Media (referencia) · Baja (agéntico) |
| Tokens IA | **≈ 44,9M facturables** (in 41,3M / out 3,6M) + ≈ 539M de lectura de caché | 0 | Baja |
| Multiplicador productividad | **×1,95** | — | — |
| Tareas | **25** en 9 fases | 0 hechas | — |

---

## Estimación por fase

Horas IA con margen; cada fase incluye su partida explícita de revisión (3 intentos) y de corrección.

| Fase | IA (h) | Implementar · Revisión · Corrección (base) | Tokens (in / out) | Coste € |
|------|-------------|---------|-------------------|---------|
| F1 — Redacción por destino | 7,2 | 2,0 · 1,5 · 2,5 | 4,75M / 0,41M | 761 |
| F2 — Cliente MCP genérico y servidor falso | 9,0 | 3,0 · 1,5 · 3,0 | 5,94M / 0,52M | 1.371 |
| F3 — Adaptador kairos: salud y lectura | 6,96 | 2,4 · 1,4 · 2,0 | 4,59M / 0,40M | 999 |
| F4 — /setup y /doctor | 6,0 | 2,0 · 1,2 · 1,8 | 3,96M / 0,34M | 754 |
| F5 — Motor de entrega reutilizable | 4,8 | 1,5 · 1,0 · 1,5 | 3,17M / 0,28M | 447 |
| F6 — Publicación documental | 11,4 | 3,0 · 2,0 · 4,5 | 7,52M / 0,65M | 1.385 |
| F7 — Envío episódico (journal e hitos) | 10,8 | 3,0 · 2,0 · 4,0 | 7,12M / 0,62M | 1.321 |
| F8 — Extensibilidad, ciclo, documentación e interop | 4,8 | 2,3 · 0,7 · 1,0 | 3,17M / 0,28M | 657 |
| F9 — Integración real | 1,68 | 0,8 · 0,3 · 0,3 | 1,11M / 0,10M | 310 |
| **Total** | **62,64h** | **20,0 · 11,6 · 20,6** | **41,3M / 3,6M** | **8.005 €** (+ proceso ≈ 12 €) |

Coste por fase = horas humanas con margen × 50 €/h + tokens de la fase (incluida la lectura de caché estimada).

---

## Presupuesto económico

**Coste = (horas × tarifa) + coste de tokens de IA.** Todos los importes en **EUR**.

### Supuestos (ajustables)

| Parámetro | Valor | Nota |
|-----------|-------|------|
| Tarifa de desarrollo | 50 €/h | `.claude/rates.json` (`tarifaHora`) |
| Modelo IA asumido | claude-opus-5-5 | Implementa y revisa Claude Opus (`implementer` y `reviewer`) |
| Precio input | 4,60 € / 1M tokens (escritura de caché, 5 USD) · lectura de caché 0,18 € (0,2 USD) | Heredado de la evaluación (`rates.json`, verificado 2026-10-20); revisar con `rates-verify` antes de facturar |
| Precio output | 18,40 € / 1M tokens (20 USD) | Ídem |
| Tipo de cambio | 1 USD = 0,92 € | **Supuesto**, no dato verificado |
| Margen de contingencia | 20 % | Sobre horas base (humanas e IA) |
| Supervisión | 25 % de las horas IA | `ratioSupervision` |
| Ratio tokens → hora | **716.990 tok/h** | Ratio vigente de `CALIBRATION.md` (mediana de 8 muestras); la evaluación usó 531.798,5 |
| Reparto de facturables | 92 % entrada/escritura de caché · 8 % salida | Heredado de la evaluación |
| Lectura de caché | ≈ 12 × los facturables | Heredado de la evaluación |

### Desglose

| Concepto | Cálculo | Importe |
|----------|---------|---------|
| Desarrollo (humano equivalente, base) | 127,5h × 50 €/h | 6.375 € |
| Margen de contingencia | +20 % sobre desarrollo base | 1.275 € |
| Tokens IA (input) | 41,3M tok × 4,60 €/M | 190 € |
| Tokens IA (output) | 3,6M tok × 18,40 €/M | 66 € |
| Tokens IA (lectura de caché) | ≈ 539M tok × 0,184 €/M | 99 € |
| Coste de proceso (LES-008) | spec 3,25 + evaluación 1,77 + diseño 4,14 medidos + plan 2,80 medidos | ≈ 12 € |
| **Total estimado (con margen)** | | **≈ 8.017 €** |

**Lectura correcta (LES-007):** los 7.650 € de desarrollo son la referencia de horas humanas equivalentes; la ejecución es íntegra por agentes. El desembolso previsto del ciclo agéntico es **≈ 1.150 €** = tokens (355 €) + proceso (12 €) + supervisión (15,66h × 50 € = 783 €).

**Herencia de la evaluación y diferencias declaradas.** Las horas por característica (C-01..C-08) se heredan tal cual y se reparten en fases: C-05 → F1, C-01 → F2, C-02 → F3, C-06 → F4, C-03 y C-04 → F5 + F6 + F7 (el motor `_delivery.py` toma 2,5h IA base de C-03 y 1,5h de C-04, y 4h + 3h humanas), C-07 → F8, C-08 → F9. Diferencias: **+2,2h IA base y +5,5h humanas base** por dos tareas que la evaluación no conocía (arnés `kairos-it`, pedido por la sesión kairos el 2026-12-09: +1,2h IA y +3h humanas; prueba de extensibilidad sin MCP T-25, requisito del usuario del 2026-12-09: +1,0h IA y +2,5h humanas). Los tokens cambian además por el ratio vigente (716.990 frente a 531.798,5): mismas horas, ×1,35 tokens.

---

## Previsión de tokens (por fase)

Base: claude-opus-5-5 · precios de la tabla de supuestos.

| Fase | Input (tok) | Output (tok) | Total (tok) | Coste € |
|------|------------|-------------|-------------|---------|
| F1 | 4,75M | 0,41M | 5,16M | 41 |
| F2 | 5,94M | 0,52M | 6,45M | 51 |
| F3 | 4,59M | 0,40M | 4,99M | 39 |
| F4 | 3,96M | 0,34M | 4,30M | 34 |
| F5 | 3,17M | 0,28M | 3,44M | 27 |
| F6 | 7,52M | 0,65M | 8,17M | 65 |
| F7 | 7,12M | 0,62M | 7,74M | 61 |
| F8 | 3,17M | 0,28M | 3,44M | 27 |
| F9 | 1,11M | 0,10M | 1,20M | 10 |
| **Total** | **41,3M** | **3,6M** | **44,9M** | **355 €** |

**Método de estimación:** horas IA con margen × 716.990 tok/h (ratio vigente de `CALIBRATION.md`), repartidas 92/8 entre entrada y salida; el coste en € incluye la lectura de caché estimada (×12). Las horas IA de cada fase vienen de la evaluación más una partida explícita de corrección por la lección de las últimas retros (`plugin-audit-2`, `auditoria-astra`: la corrección de revisión fue el 47 % del real y no estaba presupuestada).

---

## Productividad IA (humano vs. IA)

| KPI | Valor |
|-----|-------|
| Horas humanas estimadas | 153,0 h (127,5 h base +20 %) |
| Horas IA (ejecución) | 62,6 h (52,2 h base +20 %) |
| Supervisión humana | 15,7 h |
| **Horas totales (IA + supervisión)** | **78,3 h** |
| Horas ahorradas | 74,7 h |
| **Ahorro** | **48,8 %** |
| **Multiplicador de productividad** | **×1,95** |
| FTE equivalentes *(opcional)* | 0,47 |

> Horas **con el margen de contingencia (+20 %)**. El multiplicador es bajo a propósito: en adaptadores de red con estado durable la revisión y la corrección cuestan más que la implementación (histórico de `CALIBRATION.md`: `graphiti-memory` ×2,5, `training-data-services` ×8). Las horas IA son una estimación aproximada.

---

## Resumen ejecutivo

El plan entrega Kairos como memoria opcional de los agentes en 9 fases cerrables por separado y 25 tareas. Sigue el orden de dependencias del diseño aprobado (O2 con motor de entrega reutilizable): primero la redacción y el cliente MCP genérico, que son la base; después la lectura y `/doctor`, que dan valor sin escribir nada en Kairos; luego el motor de entrega, la publicación y el envío episódico, que concentran el riesgo. El núcleo no conoce Kairos: todo lo suyo vive en su adaptador, y un segundo adaptador sin MCP demuestra que cualquier otra memoria se enchufa igual. Implementa y revisa Claude Opus. Las dos condiciones del go se cumplen: plugin-audit-2 está publicado como v4.0.0 y el diseño está aprobado.

### Objetivos

- Leer la memoria de Kairos desde `knowledge-find.py --intent` con la clave de lectura y respaldo local (CA-04, CA-10, CA-11).
- Publicar solo `approved/` con evidencia del curator, identidad estable y conciliación remota antes de cualquier reenvío (CA-05..CA-09, CA-22, CA-26, CA-28).
- Enviar journal e hitos cuando la política de captura lo permite, sin duplicados ni conflictos (CA-12..CA-14, CA-24).
- Cero acoplamiento: lo específico de Kairos solo en su adaptador; cliente MCP y motor reutilizables; segundo adaptador sin MCP sin tocar el núcleo (CA-16, R-ADAPT).
- Cero red en hooks y en proyectos sin backend; multi-runtime con `export-interop.py --check` en 0 (CA-01, CA-17, CA-18).

---

## Datos necesarios para un informe completo

- [x] **Requisitos funcionales** confirmados (spec `aprobada`, 29 CA; decisiones del usuario del 2026-11-18, 2026-11-26 y 2026-12-09)
- [x] **Alcance** cerrado (spec §Alcance; esta iteración no incluye REST `/v1` ni un segundo adaptador real)
- [x] **Criterios de éxito / métricas** acordados (CA-01..CA-29, más R-ADAPT)
- [ ] **Accesos y credenciales** para CA-20: pila Kairos aislada y claves de prueba de scopes mínimos, a cargo de la sesión kairos o del usuario (no bloquea las fases 1-8)
- [x] **Entornos** disponibles: servidor MCP falso local para todas las `[GWT]` (T-03)
- [x] **Stakeholders**: usuario y sesión «kairos» (valida el adaptador contra su servidor; su repo no se edita)
- [ ] **Dependencias externas** sin fecha: hito B de Kairos (tasa, cuota, redacción ampliada) y `redaction-cases.json` (su T-43)
- [x] **Restricciones**: constitución (solo stdlib, hooks sin red, `redact.py`, red opt-in local/privada), TDD, multi-runtime, sin nombres retirados, sin rutas absolutas ni datos personales en ficheros versionados
- [x] **Tarifa/hora y supuestos de coste** (`.claude/rates.json`; ratio vigente de `CALIBRATION.md`)

---

## Análisis de impacto

- **`agent-kits/shared/redact.py`** — funciones nuevas `redactar_para` y `redactar_estructura_para` **fuera** del bloque replicado; `redactar()` y la copia de `journal.py` no cambian (ADR-016).
- **`agent-kits/shared/mcp-client.py`** (nuevo) — cliente MCP *streamable HTTP* genérico; no sabe de Kairos.
- **`agent-kits/shared/schema-subset.py`** (nuevo) — validador de esquemas por subconjunto, falla cerrado.
- **`agent-kits/shared/ledger-write.py`** — registro append-only de hitos en `.ledger-write/hitos.jsonl` (ignorado por git).
- **`agent-kits/shared/doctor.py`** (hotspot n.º 1) — una función: filas por capacidad a partir de la lista opcional `capacidades` de `health`; sin nombrar backends.
- **`skills/knowledge-services/backends/_delivery.py`** (nuevo) — motor de entrega reutilizable sobre `outbox.py`.
- **`skills/knowledge-services/backends/kairos.py` y `kairos_assets/`** (nuevos) — todo lo específico de Kairos.
- **`skills/knowledge-services/scripts/episodic-sync.py` y `backend-config.py`** (nuevos, genéricos) — envío episódico y validación de configuración por `type`.
- **`commands/setup.md`, `commands/dev-cycle.md`, `commands/retro.md`** — paso guiado genérico y paso de envío episódico; `interop/` regenerado.
- **Sin cambios**: `agent-kits/shared/outbox.py`, `skills/knowledge-services/scripts/knowledge-sync.py`, `skills/knowledge-services/backends/__init__.py`, `hooks/`.

---

## Cambios arquitectónicos

La arquitectura es la del diseño aprobado ([`design.md`](design.md) §4, opción O2 con motor reutilizable); el plan no la rediseña. Decisiones que el plan añade o concreta:

- **D-01 — 401 terminal (hito A de Kairos, 2026-12-09).** Una clave caducada, revocada, rotada fuera de la gracia o de un propietario deshabilitado da un 401 indistinguible. El cliente lo devuelve como `credencial_rechazada`: nunca se reintenta. El motor para el drenaje, **retiene** los registros (no dead-letter: el dato sigue siendo válido) y guarda la huella de la clave como rechazada; ninguna ejecución con esa huella vuelve a escribir hasta que cambie el fichero de clave. `/doctor` (acción explícita del usuario) sí hace su comprobación. Remedio único: «clave caducada, revocada o rotada: crea o rota la clave y actualiza el fichero». *Choque con la spec:* su tabla dice «escritura reencola» para el 401; se resuelve reteniendo sin reintento automático. Es una ampliación del resultado `configuracion` del diseño (retenido + fin de drenaje), no un cambio de opción.
- **D-02 — Permisos efectivos y 404 de proyecto (hito A).** El permiso efectivo es la intersección de los scopes de la clave con los permisos actuales del propietario; quitar uno da 403/404 sin cambiar la clave. Se trata como `configuracion` retenida (M5, M7). Un 404 de proyecto significa «no visible para esta clave»: `/doctor` nombra las dos posibilidades (el proyecto no existe o el propietario perdió el acceso). Un HTTP 403 de la petición entera conserva el remedio de origen de CA-27 y añade «si el origen ya está admitido, revisa los permisos del propietario».
- **D-03 — 429 del hito B.** Llegan como `isError` con texto fijo (`Rate limit exceeded [code=rate_limited retry_after=N]`, `Daily write quota exceeded …` con `quota_exceeded`, `Too many activity streams …` con `too_many_streams`). Se casa la cadena entera con `re.fullmatch`; la espera se acota a [1 s, 24 h] y no consume intentos (`ceder_paso`, M6). Las reglas viven en `kairos_assets/errores.json` con parte central tolerante hasta que Kairos publique el texto exacto: cambiarlas no toca código.
- **D-04 — Validación sin red de `/setup` (pregunta abierta del diseño).** Dos funciones OPCIONALES nuevas del contrato (`campos_config`, `validar_config`) y un script genérico `backend-config.py --type <t>`. `/setup` recorre los campos del tipo elegido y solo escribe `taxonomy.json` si la validación sale 0. Descartado `--propose-config` (lee un `taxonomy.json` ya escrito, lo que rompe CA-02) y un subcomando de `kairos.py` (obligaría a `/setup` a conocer el fichero del backend, contra R-ADAPT). La comprobación en vivo con la clave de escritura queda en `/doctor`.
- **D-05 — Arnés de integración real `tests/integration/kairos-it.py`.** Pedido por la sesión kairos (2026-12-09). Variables `KAIROS_IT_URL`, `KAIROS_IT_PROJECT`, `KAIROS_IT_READ_KEY`, `KAIROS_IT_WRITE_KEY` (y opcional `KAIROS_IT_ALLOW_REMOTE=1`); claves en ficheros temporales privados fuera del proyecto; proyecto temporal propio (nunca el `.claude/` del repo); última línea `kairos-it: OK <n> comprobaciones` (exit 0), `kairos-it: FALLO <comprobación>: <motivo>` (exit 1) u `kairos-it: OMITIDO …` (exit 0 sin variables). Vive en `tests/integration/` sin prefijo `test_` (la CI no lo recoge) y fuera del paquete del plugin; un test de CI lo ejecuta contra el servidor falso. Crece por fases (`--fase lectura` en F3, `publicacion` en F6, `episodica` en F7, `todo` en F9). Kairos confirmará en su pila la base MCP exacta.
- **D-06 — Requisito de adaptadores (R-ADAPT, usuario, 2026-12-09).** Lo específico de Kairos solo en `kairos.py` y `kairos_assets/`; `mcp-client.py`, `_delivery.py`, `knowledge-sync.py`, `episodic-sync.py`, `backend-config.py`, `/setup` y `/doctor` no lo nombran ni tienen ramas por `type` (test `test_nucleo_sin_backend_concreto.py`). El cliente MCP es opcional: un adaptador no MCP o un MCP por stdio cumple el mismo contrato. T-25 lo prueba con un segundo adaptador sin MCP por `/setup`, `/doctor`, publicación y envío episódico. **La Lente A comprueba R-ADAPT en todas las fases.**
- **D-07 — Revisión.** Lentes A y B en todas las fases; **Lente C obligatoria en F1-F7** (secretos, red, claves y estado durable; se fuerza con `dev.json` `revision.lenteSeguridad` si `review-lens-select.py` no la elige). Hasta 3 intentos por fase; 0 Critical/Important cierra la fase y los Minor van a deuda.

### Ajustes de spec pendientes (dueño: `analyst`; no los edita el planner)

El diseño pidió estos ajustes y el plan ya los implementa en los criterios de las tareas. Quedan para que `analyst` los incorpore a `spec.md` (no bloquean el arranque; la Lente A usa la spec más esta tabla):

| Criterio | Ajuste | Tarea |
|---|---|---|
| §Manejo de errores, CA-04, CA-23 | `Memory service temporarily unavailable`, 502/504, timeout y conexión cortada **tras una escritura** son `incierto`; solo `busy` y `took too long` son transitorios puros (M3) | T-15 |
| CA-07, CA-22 | Conflicto tras enviar → conciliar primero (M2); tabla completa de `document_status` | T-15 |
| CA-08 | Acceso probado por (huella, `project_id`) con invalidación (M5); clave de cola con la operación | T-13, T-16 |
| CA-26 | `jobs[].state` antes que `complete`; lista vacía = `completo`; `unknown` reclamable; `status` desconocido permanente | T-15, T-20 |
| CA-12, §Manejo de errores | `Capture is disabled for this project` → configuración retenida (M7) | T-20 |
| CA-02, CA-21, §Flujo 2 | Validación sin red por `backend-config.py`; `capture_policy` con la clave de escritura en `/doctor` (D-04) | T-10, T-11 |
| CA-13, CA-14 | `event_id` con `project_id`; ≥ 60 s tras `incierto`; ≤ 2 reenvíos por drenaje (M4) | T-12, T-19 |
| CA-15 | Parada total del drenaje ante `retry_after` o transitorio al conciliar (M6); espera acotada a [1 s, 24 h] (D-03) | T-05, T-12 |
| CA-09 | Igualdad por `source_sha256` declarada parcial | T-15, T-16 |
| §Manejo de errores (401, 403/404) | 401 terminal sin reintento; permisos efectivos; 404 de proyecto con dos causas (D-01, D-02) | T-05, T-11, T-13 |

---

## Archivos a crear/modificar

| Archivo | Acción | Propósito |
|---------|--------|-----------|
| `agent-kits/shared/redact.py` | Modificar | Redacción por destino fuera del bloque replicado (T-01, T-02) |
| `agent-kits/shared/mcp-client.py` | Crear | Cliente MCP genérico (T-04, T-05) |
| `agent-kits/shared/schema-subset.py` | Crear | Validador de esquemas (T-17) |
| `agent-kits/shared/ledger-write.py` | Modificar | Registro de hitos (T-18) |
| `agent-kits/shared/doctor.py` | Modificar | Filas por capacidad (T-11) |
| `skills/knowledge-services/backends/_delivery.py` | Crear | Motor de entrega (T-12, T-13) |
| `skills/knowledge-services/backends/kairos.py` | Crear | Adaptador Kairos (T-06, T-07, T-10, T-11, T-14..T-16, T-19, T-20) |
| `skills/knowledge-services/backends/kairos_assets/` | Crear | `errores.json`, esquemas `*.v1` y ejemplos con origen (T-06, T-17) |
| `skills/knowledge-services/scripts/backend-config.py` | Crear | Validación de configuración por `type` (T-10) |
| `skills/knowledge-services/scripts/episodic-sync.py` | Crear | Envío episódico genérico (T-20) |
| `skills/knowledge-services/scripts/fixtures/` | Crear | Servidor MCP falso, `mcp-fixture`, consumidor falso, adaptador `memoria-local` (T-03, T-08, T-12, T-25) |
| `tests/integration/kairos-it.py` | Crear | Arnés de integración real (T-09, T-16, T-20, T-24) |
| `commands/setup.md`, `commands/dev-cycle.md`, `commands/retro.md` | Modificar | Paso guiado y envío episódico (T-10, T-21) |
| `interop/**` | Regenerar | `export-interop.py` (T-10, T-21, T-22) |
| `skills/knowledge-services/SKILL.md`, `backends/README.md`, `references/` | Modificar / crear | Contrato ampliado, activar Kairos, patrones MCP y no MCP (T-11, T-22) |
| `docs/agents/CONTRACTS.md` y documentación viva | Modificar | Aristas nuevas; «el plugin incluye un adaptador» (T-10, T-21, T-22) |
| `CHANGELOG.md`, `CHANGELOG.es.md` | Modificar | `[Unreleased]` / `[Sin publicar]` (T-22) |

---

## Dependencias y prerequisitos

- **Cumplidas (2026-12-09):** plugin-audit-2 fusionado en `master` y publicado como v4.0.0 (Kwipu y Graphiti retirados; el marco de `knowledge-services` sin adaptadores); diseño `aprobado`.
- **Contrato estable:** MCP de Kairos en 0.4.1 sin cambios. El hito A solo cambió su API REST de control de acceso (`expires_at`, rotación con `replaced_by`); el plugin no usa `/v1` y lo trata por el 401 (D-01), sin red extra en `/doctor`.
- **Orden de fases (diseño):** F1 → F2 → F3 → F4; F5 depende de F1; F6 de F2 + F5; F7 de F1 + F5 (T-17 y T-18 pueden adelantarse en paralelo); F8 de F4 + F6 + F7; F9 de F8.
- **Externas, no bloqueantes:** pila Kairos aislada y claves de prueba (F9 y pruebas reales opcionales por fase); hito B y `redaction-cases.json` (se prueban contra el falso hasta que existan).
- **El repo de Kairos no se edita.** Ningún fichero versionado lleva rutas absolutas ni datos personales.

---

## Criterios de aceptación (global)

- [ ] CA-01..CA-19 y CA-21..CA-29 en verde con sus tests (mapeo en `tasks.md`), todos contra el servidor MCP falso local.
- [ ] CA-20 con evidencia real en `testing/`, o declarado pendiente con lo verificado solo en el falso.
- [ ] R-ADAPT: `test_nucleo_sin_backend_concreto.py` en verde y T-25 cerrada sin cambios en el núcleo.
- [ ] `outbox.py`, `knowledge-sync.py`, `backends/__init__.py` y `hooks/` sin cambios de semántica; `tests/test_hook_network_egress.py` en verde.
- [ ] `python scripts/export-interop.py --check` → 0; `python scripts/lint_plugin.py` y `python evals/check.py` sin errores; suite completa de `ci.yml` en verde en Windows y Linux.
- [ ] `python agent-kits/shared/scope-check.py docs/roadmap/2026-11-26-kairos-memory` → 0.

---

## Riesgos y mitigaciones

| Riesgo | Probabilidad | Impacto | Mitigación |
|--------|-------------|---------|------------|
| Bucle de revisión mayor de lo presupuestado (histórico +53 % a +761 % en IA) | Alta | Alto | Diseño aprobado; partida de corrección explícita por fase; 3 intentos; Minor a deuda; 0 Critical/Important cierra |
| Guardarraíl de host cerrado forma a forma (plugin-audit-2 T-06: 20 intentos) | Media | Alto | Lista blanca desde el primer commit y batería de evasiones en el RED (T-04) |
| Entrega incierta mal clasificada → reenvío que choca | Media | Alto | M2-M4, servidor falso que confirma tras el error, tabla de `document_status` probada fila a fila (T-15) |
| Acoplamiento del núcleo a Kairos | Media | Alto | R-ADAPT con test determinista y T-25 sin MCP; Lente A en cada fase |
| Regresión del journal local al ampliar `redact.py` | Media | Alto | Funciones fuera del bloque replicado; suites del journal y de copias sin cambiar expectativas |
| Conflictos en hotspots (`doctor.py`, `knowledge-find.py`) | Media | Medio | Cambio limitado a una función; `knowledge-find.py` sin cambios previstos |
| Hito B cambia textos de error sin fecha | Media | Medio | Reglas en `errores.json` (dato, no código); `kairos-it` y CA-20 reconfirman |
| Deriva de esquemas y listas vendorizadas | Media | Medio | Origen y fecha; validador que falla cerrado; `redaction-cases.json` cuando exista |
| Ledger grande (≈ 77 KB, aviso de `ledger-lint`) | Alta | Bajo | Archivar cada fase al cerrarla con `ledger-archive.py --apply` |
| CA-20 depende de terceros | Media | Medio | Arnés listo desde F3; cierre técnico sin bloquear; informe «real» frente a «solo falso» |

---

## Métricas de éxito

- 28 de 29 CA verificados por test en CI (CA-20 por informe real) y R-ADAPT verificado por test.
- Desviación de horas IA por fase registrada en `/retro` frente a la partida de corrección presupuestada (objetivo: corrección ≤ 1,1 × lo previsto).
- `kairos-it: OK <n> comprobaciones` en la pila aislada de Kairos al cierre de F9.

---

## Changelog del plan

| Fecha | Cambio | Autor |
|-------|--------|-------|
| 2026-12-09 | Creación del plan: 9 fases y 25 tareas; incorpora el hito A y la nota m-019 de Kairos (D-01..D-03), el arnés `kairos-it` (D-05) y el requisito de adaptadores del usuario (D-06, T-25) | planner |

---

## Siguiente paso

Con el **OK del plan** del usuario (puerta de control), el agente **`implementer`** (Claude Opus) lo ejecuta fase a fase en `feat/kairos-memory`, marcando `tasks.md` como **ledger canónico**; `reviewer` (Claude Opus) revisa cada fase con las lentes de D-07. Al terminar, handoff a `qa` y cierre con `documenter`; con `test-plan: n/a (sin UI)` en el frontmatter, `qa` corre sus puertas deterministas y sale limpio sin pedir test-plan (ADR-017).
