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

> **Revisión 2 (2026-12-09).** Esta revisión incorpora la validación kairos 2026-12-09 del plan `2ab0ac8` contra su servidor (`08fa8b6`): 3 bloqueantes (B1 oráculo y terminador del marcador; B2 redacción del documento entero; B3 requisitos del arnés) y 13 ajustes (A1-A13), además de P-04 (capa HTTP pública de `mcp-client.py`, pedida por la spec de `docs/roadmap/2026-12-09-memoria-adaptadores/`). Cada punto está en el criterio de su tarea; los cambios de regla (M4, M6, `event_status`) también en `design.md`. Presupuesto: +4,1 h IA base y +9,5 h humanas base.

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
| Tiempo humano | **166,8h** (139,0h base +20 %) | 0h | Baja (las horas humanas nunca se han validado en este repo) |
| Tiempo IA (ejecución) | **68,3h** (56,9h base +20 %: 22,3h implementar + 11,6h revisión + 23,0h corrección) (+ 17,1h supervisión) | 0h | Media-Baja |
| Coste total | **≈ 8.739 €** de referencia · **≈ 1.253 €** previstos del ciclo agéntico | 0 € | Media (referencia) · Baja (agéntico) |
| Tokens IA | **≈ 49,0M facturables** (in 45,0M / out 3,9M) + ≈ 588M de lectura de caché | 0 | Baja |
| Multiplicador productividad | **×1,95** | — | — |
| Tareas | **25** en 9 fases | 0 hechas | — |

---

## Estimación por fase

Horas IA con margen; cada fase incluye su partida explícita de revisión (3 intentos) y de corrección.

| Fase | IA (h) | Implementar · Revisión · Corrección (base) | Tokens (in / out) | Coste € |
|------|-------------|---------|-------------------|---------|
| F1 — Redacción por destino | 8,4 | 2,0 · 1,5 · 3,5 | 5,54M / 0,48M | 888 |
| F2 — Cliente MCP genérico y servidor falso | 10,2 | 3,6 · 1,5 · 3,4 | 6,73M / 0,59M | 1.558 |
| F3 — Adaptador kairos: salud y lectura | 8,28 | 3,1 · 1,4 · 2,4 | 5,46M / 0,47M | 1.187 |
| F4 — /setup y /doctor | 6,24 | 2,1 · 1,2 · 1,9 | 4,12M / 0,36M | 785 |
| F5 — Motor de entrega reutilizable | 5,04 | 1,6 · 1,0 · 1,6 | 3,32M / 0,29M | 479 |
| F6 — Publicación documental | 12,12 | 3,4 · 2,0 · 4,7 | 7,99M / 0,70M | 1.449 |
| F7 — Envío episódico (journal e hitos) | 11,4 | 3,3 · 2,0 · 4,2 | 7,52M / 0,65M | 1.385 |
| F8 — Extensibilidad, ciclo, documentación e interop | 4,8 | 2,3 · 0,7 · 1,0 | 3,17M / 0,28M | 657 |
| F9 — Integración real | 1,8 | 0,9 · 0,3 · 0,3 | 1,19M / 0,10M | 340 |
| **Total** | **68,28h** | **22,3 · 11,6 · 23,0** | **45,0M / 3,9M** | **8.728 €** (+ proceso ≈ 12 €) |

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
| Desarrollo (humano equivalente, base) | 139,0h × 50 €/h | 6.950 € |
| Margen de contingencia | +20 % sobre desarrollo base | 1.390 € |
| Tokens IA (input) | 45,0M tok × 4,60 €/M | 207 € |
| Tokens IA (output) | 3,9M tok × 18,40 €/M | 72 € |
| Tokens IA (lectura de caché) | ≈ 588M tok × 0,184 €/M | 108 € |
| Coste de proceso (LES-008) | spec 3,25 + evaluación 1,77 + diseño 4,14 medidos + plan 2,80 medidos | ≈ 12 € |
| **Total estimado (con margen)** | | **≈ 8.739 €** |

**Lectura correcta (LES-007):** los 8.340 € de desarrollo son la referencia de horas humanas equivalentes; la ejecución es íntegra por agentes. El desembolso previsto del ciclo agéntico es **≈ 1.253 €** = tokens (387 €) + proceso (12 €) + supervisión (17,07h × 50 € = 854 €).

**Herencia de la evaluación y diferencias declaradas.** Las horas por característica (C-01..C-08) se heredan tal cual y se reparten en fases: C-05 → F1, C-01 → F2, C-02 → F3, C-06 → F4, C-03 y C-04 → F5 + F6 + F7 (el motor `_delivery.py` toma 2,5h IA base de C-03 y 1,5h de C-04, y 4h + 3h humanas), C-07 → F8, C-08 → F9. Diferencias: **+2,2h IA base y +5,5h humanas base** por dos tareas que la evaluación no conocía (arnés `kairos-it`, pedido por la sesión kairos el 2026-12-09: +1,2h IA y +3h humanas; prueba de extensibilidad sin MCP T-25, requisito del usuario del 2026-12-09: +1,0h IA y +2,5h humanas). **Revisión 2 (validación kairos 2026-12-09):** +4,1h IA base y +9,5h humanas base repartidas en las tareas que la validación toca (T-01/T-02 fix1 por B1/A11 +1,0h; T-03..T-05 por A1/A3/A6/A7 y P-04 +1,0h; T-06/T-07/T-09 por A5/A7/B3 +0,5h; T-11 por A2 +0,2h; T-12 por A4/A13 +0,2h; T-14/T-16 por B2/B3 +0,6h; T-19/T-20 por A8/A9 +0,5h; T-24 +0,1h). **Lectura con varios backends (petición del usuario 2026-12-09, lectura con varios backends):** +0,6h IA base y +2,0h humanas base en T-07 (el router consulta y combina todos los backends del intent). Los tokens cambian además por el ratio vigente (716.990 frente a 531.798,5): mismas horas, ×1,35 tokens.

---

## Previsión de tokens (por fase)

Base: claude-opus-5-5 · precios de la tabla de supuestos.

| Fase | Input (tok) | Output (tok) | Total (tok) | Coste € |
|------|------------|-------------|-------------|---------|
| F1 | 5,54M | 0,48M | 6,02M | 48 |
| F2 | 6,73M | 0,59M | 7,31M | 58 |
| F3 | 5,46M | 0,47M | 5,94M | 47 |
| F4 | 4,12M | 0,36M | 4,47M | 35 |
| F5 | 3,32M | 0,29M | 3,61M | 29 |
| F6 | 7,99M | 0,70M | 8,69M | 69 |
| F7 | 7,52M | 0,65M | 8,17M | 65 |
| F8 | 3,17M | 0,28M | 3,44M | 27 |
| F9 | 1,19M | 0,10M | 1,29M | 10 |
| **Total** | **45,0M** | **3,9M** | **49,0M** | **387 €** |

**Método de estimación:** horas IA con margen × 716.990 tok/h (ratio vigente de `CALIBRATION.md`), repartidas 92/8 entre entrada y salida; el coste en € incluye la lectura de caché estimada (×12). Las horas IA de cada fase vienen de la evaluación más una partida explícita de corrección por la lección de las últimas retros (`plugin-audit-2`, `auditoria-astra`: la corrección de revisión fue el 47 % del real y no estaba presupuestada).

---

## Productividad IA (humano vs. IA)

| KPI | Valor |
|-----|-------|
| Horas humanas estimadas | 166,8 h (139,0 h base +20 %) |
| Horas IA (ejecución) | 68,3 h (56,9 h base +20 %) |
| Supervisión humana | 17,1 h |
| **Horas totales (IA + supervisión)** | **85,4 h** |
| Horas ahorradas | 81,4 h |
| **Ahorro** | **48,8 %** |
| **Multiplicador de productividad** | **×1,95** |
| FTE equivalentes *(opcional)* | 0,51 |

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
- **`agent-kits/shared/knowledge-find.py`** (hotspot) — el router de `--intent` consulta y combina todos los backends que declaran el intent, en vez de quedarse con el primero que responde (petición del usuario 2026-12-09, lectura con varios backends; T-07).
- **`skills/knowledge-services/backends/_delivery.py`** (nuevo) — motor de entrega reutilizable sobre `outbox.py`.
- **`skills/knowledge-services/backends/kairos.py` y `kairos_assets/`** (nuevos) — todo lo específico de Kairos.
- **`skills/knowledge-services/scripts/episodic-sync.py` y `backend-config.py`** (nuevos, genéricos) — envío episódico y validación de configuración por `type`.
- **`commands/setup.md`, `commands/dev-cycle.md`, `commands/retro.md`** — paso guiado genérico y paso de envío episódico; `interop/` regenerado.
- **Sin cambios**: `agent-kits/shared/outbox.py`, `skills/knowledge-services/scripts/knowledge-sync.py`, `skills/knowledge-services/backends/__init__.py`, `hooks/`.

---

## Cambios arquitectónicos

La arquitectura es la del diseño aprobado ([`design.md`](design.md) §4, opción O2 con motor reutilizable); el plan no la rediseña. Decisiones que el plan añade o concreta:

- **D-01 — 401 terminal (hito A de Kairos, 2026-12-09).** Una clave caducada, revocada, rotada fuera de la gracia o de un propietario deshabilitado da un 401 indistinguible. El cliente lo devuelve como `credencial_rechazada`: nunca se reintenta. El motor para el drenaje, **retiene** los registros (no dead-letter: el dato sigue siendo válido) y guarda la huella de la clave como rechazada; ninguna ejecución con esa huella vuelve a escribir hasta que cambie el fichero de clave. `/doctor` (acción explícita del usuario) sí hace su comprobación. Remedio único: «clave caducada, revocada o rotada: crea o rota la clave y actualiza el fichero». *Choque con la spec:* su tabla dice «escritura reencola» para el 401; se resuelve reteniendo sin reintento automático. Es una ampliación del resultado `configuracion` del diseño (retenido + fin de drenaje), no un cambio de opción.
- **D-02 — Permisos efectivos y proyecto no visible (hito A; corregida por la validación kairos 2026-12-09, A2).** El permiso efectivo es la intersección de los scopes de la clave con los permisos actuales del propietario. Por MCP, quitar un permiso **no** llega como HTTP 403/404: llega como error de herramienta, `Operation not permitted` o `Resource not found` (`store_auth.py:79-95`). Se trata como `configuracion` retenida (M5, M7). `Resource not found` sobre un proyecto significa «no visible para esta clave», con tres causas que el servidor no distingue: el proyecto no existe, su propietario perdió el acceso o no está en los `project_ids` de la clave; `/doctor` nombra las tres. Un HTTP 403 solo puede ser de origen (el cliente no envía `Origin`) y conserva el remedio de CA-27; un HTTP 404 es «`base_url` incorrecta» (A1).
- **D-03 — 429 del hito B (corregida por la validación kairos 2026-12-09, A3).** Llegan como `isError` y todos salen de un constructor que añade ` [code=<code> retry_after=<N≥1>]` (`limits.py:5-6, 30-34`): `Rate limit exceeded [code=rate_limited retry_after=N]` (implementado en Kairos), `Daily write quota exceeded [code=quota_exceeded retry_after=N]` y `Too many activity streams [code=too_many_streams retry_after=N]` (deducidos; Kairos confirmará los textos). Se reconocen **solo** con `re.fullmatch` sobre la cadena entera, sin reconocimiento por prefijo. La espera se acota a [1 s, 24 h] y no consume intentos (`ceder_paso`). El 429 es por credencial: para todo el drenaje de esa clave, al enviar o al conciliar; `quota_exceeded` bloquea solo sus escrituras y las lecturas siguen (M6 revisada, A4). `too_many_streams` es inalcanzable por MCP; la regla queda por defensa. Las reglas viven en `kairos_assets/errores.json`: cambiarlas no toca código.
- **D-04 — Validación sin red de `/setup` (pregunta abierta del diseño).** Dos funciones OPCIONALES nuevas del contrato (`campos_config`, `validar_config`) y un script genérico `backend-config.py --type <t>`. `/setup` recorre los campos del tipo elegido y solo escribe `taxonomy.json` si la validación sale 0. Descartado `--propose-config` (lee un `taxonomy.json` ya escrito, lo que rompe CA-02) y un subcomando de `kairos.py` (obligaría a `/setup` a conocer el fichero del backend, contra R-ADAPT). La comprobación en vivo con la clave de escritura queda en `/doctor`.
- **D-05 — Arnés de integración real `tests/integration/kairos-it.py`.** Pedido por la sesión kairos (2026-12-09). Variables `KAIROS_IT_URL`, `KAIROS_IT_PROJECT`, `KAIROS_IT_READ_KEY`, `KAIROS_IT_WRITE_KEY` (y opcional `KAIROS_IT_ALLOW_REMOTE=1`); claves en ficheros temporales privados fuera del proyecto; proyecto temporal propio (nunca el `.claude/` del repo); última línea `kairos-it: OK <n> comprobaciones` (exit 0), `kairos-it: FALLO <comprobación>: <motivo>` (exit 1) u `kairos-it: OMITIDO …` (exit 0 sin variables). Requisitos de la pila (validación kairos 2026-12-09, B3 y A10): proyecto con `capture_mode` `summary`/`full` puesto por un admin y permisos del dueño de la clave de escritura; nonce por ejecución en los ID locales y el slug del fixture; limpieza por lápidas (no hay borrado real); `complete` solo se exige con `KAIROS_IT_WORKER=1`. Vive en `tests/integration/` sin prefijo `test_` (la CI no lo recoge) y fuera del paquete del plugin; un test de CI lo ejecuta contra el servidor falso. Crece por fases (`--fase lectura` en F3, `publicacion` en F6, `episodica` en F7, `todo` en F9). Kairos confirmará en su pila la base MCP exacta.
- **D-06 — Requisito de adaptadores (R-ADAPT, usuario, 2026-12-09).** Lo específico de Kairos solo en `kairos.py` y `kairos_assets/`; `mcp-client.py`, `_delivery.py`, `knowledge-sync.py`, `episodic-sync.py`, `backend-config.py`, `/setup` y `/doctor` no lo nombran ni tienen ramas por `type` (test `test_nucleo_sin_backend_concreto.py`). El cliente MCP es opcional: un adaptador no MCP o un MCP por stdio cumple el mismo contrato. T-25 lo prueba con un segundo adaptador sin MCP por `/setup`, `/doctor`, publicación y envío episódico. **La Lente A comprueba R-ADAPT en todas las fases.**
- **D-08 — Capa HTTP pública de `mcp-client.py` (P-04).** La spec aprobada de `docs/roadmap/2026-12-09-memoria-adaptadores/` pide que el guardarraíl de host, los topes, los plazos y la ausencia de redirecciones sean una función pública reutilizable por adaptadores sin MCP (un worker HTTP local o un bridge HTTP), sin reescribir el guardarraíl ni tocar el núcleo. La capa MCP se construye sobre ella (T-04).
- **D-09 — Redacción contra el oráculo del servidor (validación kairos 2026-12-09, B1, B2 y A11).** La redacción local se prueba contra el comprobador del servidor vendorizado entero, fijado a un commit con su sha256 y con comprobación de deriva opcional fuera de CI. Debe ser un superconjunto del servidor, respetar su terminador y su regla de marcador seguro, y no tocar identificadores (hex de 64, UUID, `curator:operation:…`, `custom-agents:…#gN`). En publicación se redacta el documento entero, porque `publish_document` revisa todos sus campos. `redaction-cases.json` de Kairos sustituirá a la copia cuando exista.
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
| §Manejo de errores (401, 403/404) | 401 terminal sin reintento; permisos efectivos por error de herramienta, no por HTTP; proyecto no visible con tres causas (D-01, D-02; validación kairos 2026-12-09, A2) | T-05, T-11, T-13 |
| §Manejo de errores, CA-23 | Añadir 202 (`notifications/initialized`), 307 (base sin barra), 404 HTTP («`base_url` incorrecta») y 415; `Unknown tool` y los errores de validación de argumentos llegan con prefijo `Error executing tool <x>:` y en varias líneas (validación kairos 2026-12-09, A1 y A7) | T-03, T-05, T-06 |
| CA-15, §Manejo de errores (cuota y flujos) | Reconocer `Daily write quota exceeded` y `Too many activity streams` por `fullmatch` con el sufijo `[code=… retry_after=N]`, no por prefijo (validación kairos 2026-12-09, A3) | T-05, T-06 |
| CA-25, §Configuración (tope de respuesta) | Tope de respuesta de 2 MiB en lugar de 1 MiB (validación kairos 2026-12-09, A6) | T-04 |
| CA-12 | Un `remember` por entrada `SessionEnd` del journal, no por sesión (una sesión reanudada tiene otro resumen; validación kairos 2026-12-09, A9) | T-19 |
| CA-19, CA-29 | El marcador solo es seguro si le sigue fin, espacio o `,;&}]"'`; el valor sin comillas acaba en el terminador del servidor; en publicación se revisan todos los campos del documento (validación kairos 2026-12-09, B1 y B2) | T-01, T-02, T-14 |
| CA-04, CA-10 (lectura) | `semantic_budget_ms` ≈ 3000 y respuesta «Degraded» como acierto con motivo (validación kairos 2026-12-09, A5) | T-07 |
| §Referencias | Citas de `web/nginx.conf` desfasadas: `/mcp` en `:73-79`, `/v1` en `:63-69` (validación kairos 2026-12-09, A12) | T-24 |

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
| Redacción local que el servidor no da por segura (marcador seguido de `)` o `.`; campos del documento sin redactar) | Alta antes del fix1 | Alto | Oráculo vendorizado del servidor con deriva vigilada y redacción del documento entero (validación kairos 2026-12-09, B1 y B2; T-01, T-02, T-14) |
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
| 2026-12-09 | Revisión 3: T-07 añade la lectura con varios backends a la vez (petición del usuario 2026-12-09, lectura con varios backends): el router de `knowledge-find.py` consulta todos los backends del intent con plazo propio, combina y deduplica con procedencia, ordena de forma determinista y aplica `--limit` al final. +0,6h IA base y +2,0h humanas base (68,3h IA, ≈ 8.739 €) | planner |
| 2026-12-09 | Revisión 2: incorpora la validación kairos 2026-12-09 (B1-B3, A1-A13) y P-04 en los criterios de T-01..T-07, T-09, T-11, T-12, T-14, T-16, T-19, T-20 y T-24; corrige D-02 y D-03; añade D-08 y D-09 y ocho ajustes de spec pendientes. +4,1h IA base y +9,5h humanas base (67,6h IA, ≈ 8.615 €). T-01 y T-02 siguen `en-revision`: lo nuevo queda pendiente para su fix1 | planner |
| 2026-12-09 | Creación del plan: 9 fases y 25 tareas; incorpora el hito A y la nota m-019 de Kairos (D-01..D-03), el arnés `kairos-it` (D-05) y el requisito de adaptadores del usuario (D-06, T-25) | planner |

---

## Siguiente paso

Con el **OK del plan** del usuario (puerta de control), el agente **`implementer`** (Claude Opus) lo ejecuta fase a fase en `feat/kairos-memory`, marcando `tasks.md` como **ledger canónico**; `reviewer` (Claude Opus) revisa cada fase con las lentes de D-07. Al terminar, handoff a `qa` y cierre con `documenter`; con `test-plan: n/a (sin UI)` en el frontmatter, `qa` corre sus puertas deterministas y sale limpio sin pedir test-plan (ADR-017).
