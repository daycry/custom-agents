---
generacion:
  inicio: 2026-12-09T13:47:58Z
  fin: 2026-12-09T13:51:42Z
  fuente: medido
  fuente_id: src-d2ceb5c719af848b4c213bb2d521d0f003976923acb613d7512912ccbeb6a09e
  ventana_id: win-438dee4b1f7b485b84c3d064a2869a92
  revision_medicion: 1
  medicion_persistida: true
  tokens_reales: { entrada: 34, salida: 42875, cache_creacion: 125835, cache_lectura: 3087678 }
  eur: 1.94
  horas_ia: 0.24
  duracion: 14m
  ratio_usado: 716989.5
---

# 2026-12-09-memoria-adaptadores

> Evaluación de los adaptadores opcionales `claude-mem` y `kwipu` sobre el marco `knowledge-services`, montados sobre las piezas genéricas de kairos-memory sin tocar el núcleo. Sirve para la puerta go/no-go del usuario: coste, riesgo y condiciones de entrada.

| | |
|---|---|
| **Fecha** | 2026-12-09 |
| **Estado** | en-revision |
| **Prioridad global** | Media |
| **Solicitante** | Usuario (dueño del plugin) |
| **Spec** | [`spec.md`](spec.md) (`aprobada`, 25 criterios; depende de [`kairos-memory`](../2026-11-26-kairos-memory/spec.md)) |
| **Plan** | pendiente (handoff a planner) |
| **Características evaluadas** | 8 |

---

## Cuadro de mando

| Métrica | Total estimado | Confianza |
|--------|----------------|-----------|
| Esfuerzo humano equivalente | **104,4 h** (87 h base +20 %) | Baja (las horas humanas nunca se han validado en este repo: aprendizaje 2 de `CALIBRATION.md`) |
| Tiempo IA (ejecución) | **46,3 h** (38,6 h base +20 %: 13,8 h implementar · 6,4 h revisión · 18,4 h corrección) (+ 11,6 h supervisión) | Media-Baja (histórico de adaptadores de red: +53 % a +761 % sobre lo estimado) |
| Coste de referencia (humano equivalente + tokens + proceso) | **≈ 5.486 €** | Media (dominado por la tarifa × horas humanas, que es un supuesto) |
| Coste previsto del ciclo agéntico (tokens + proceso + supervisión) | **≈ 845 €** | Baja |
| Tokens IA | **≈ 33,2 M facturables** (in 30,6 M / out 2,7 M) + ≈ 399 M de lectura de caché | Baja |
| Multiplicador productividad | **×1,80** | — |
| Características | **8** | — |

---

## Resumen ejecutivo

La spec aprobada pide dos adaptadores incluidos y apagados hasta `/setup`: `claude-mem` (worker HTTP local: lectura por `--intent`, publicación de `approved/` con huella, versiones y revocación por `DELETE`, hitos opcionales) y `kwipu` (la interfaz del adaptador retirado en v3.3.0 sobre el marco nuevo: exportación a Markdown, manifiesto, diario, verificación por snapshot y lectura vinculada). Todo se monta sobre lo que construye kairos-memory (capa HTTP, `_delivery.py`, `backend-config.py`, `/doctor` por capacidad, `redactar_para`, `episodic-sync.py`), que **no se presupuesta aquí**. Se estima en **87 h humanas base (104,4 h con margen)** y **46,3 h de IA con margen**, de las que casi la mitad es corrección de revisión: así se comportaron las últimas retros en código defensivo de red, estado y secretos. Veredicto: **go condicionado** a que kairos-memory cierre antes (P-10) y a que su T-04 exponga la capa HTTP como función pública (P-04).

---

## Requerimientos recibidos

| ID | Característica | Requisito origen (ref.) | ¿Claro? |
|----|---------------|-------------------------|---------|
| C-01 | `claude-mem`: configuración, salud y lectura (+ worker falso) | §Decisiones (transporte, qué se lee, proyecto, credencial, host), §Configuración (tabla claude-mem), §Flujo 1-4, 6-7; CA-04, CA-13, CA-14, CA-15 | Claro; P-03 y P-08 se resuelven en `/setup`/`/doctor` |
| C-02 | `claude-mem`: publicación de `approved/` (huella, `Idempotency-Key`, versión nueva → `DELETE`, mapa y `--rebuild`, tope de texto) | §Decisiones (qué se escribe, idempotencia, versiones, redacción, tamaño), §Flujo 8-9, 11; CA-06, CA-07, CA-08, CA-11, CA-12 (parte claude-mem) | Claro; P-02 (tope real) y P-07 (restricciones de `DELETE`) abiertas |
| C-03 | `claude-mem`: hitos opcionales y descarte de sesiones | §Decisiones (journal nunca, hitos opcionales), §Flujo 12; CA-09, CA-10 | Claro; P-09 decide el usuario (apagado por defecto) |
| C-04 | `kwipu`: configuración, salud y lectura vinculada (+ bridge falso) | §Decisiones Kwipu (base, transporte, `type`, reindexado, `projects.yaml`), §Configuración (tabla Kwipu), §Flujo 5, 7; CA-05, CA-18, CA-19 | Claro; P-05 fuera de alcance |
| C-05 | `kwipu`: exportación y publicación (Markdown, manifiesto, diario, `pendiente` por snapshot, revocación) | §«Qué gana Kwipu», §Flujo 10-11; CA-16, CA-17, CA-12 (parte kwipu) | Claro; P-06 (vigilante incremental) cambia el remedio de CA-17 |
| C-06 | Transversal: errores, convivencia, núcleo intacto, red y arneses | §Manejo de errores, §Pruebas; CA-01, CA-02, CA-03, CA-20, CA-21, CA-22, CA-25 | Claro |
| C-07 | Documentación, interop, CHANGELOG y barridos | §Alcance (Documentación); CA-23, CA-24 | Claro |
| C-08 | Integración real contra cada servicio cuando el usuario lo levante | CA-25 (resultado real), Decisión confirmada 5, P-01..P-03, P-06..P-08 | Claro en el qué; depende del usuario en el cuándo |

**Ambigüedades / información que falta:**

- **P-04 (capa HTTP pública de `mcp-client.py`).** Es la condición técnica más cara. Si kairos-memory no la expone en su T-04, cada adaptador tendría que reescribir el guardarraíl de host (el retirado ocupaba buena parte de 1.804 líneas, y el de plugin-audit-2 T-06 necesitó 20 intentos). **Supuesto de esta evaluación:** la capa existe como función pública con guardarraíl, sin redirecciones, sin proxy, topes y plazos. Sin ella, la estimación sube unas **+8 h IA base** y hay que re-evaluar.
- **Primeros consumidores reales de `_delivery.py` fuera de Kairos.** Dos casos no tienen equivalente en Kairos: el estado «escrito pero no indexado» de Kwipu (`pendiente` con aviso por antigüedad, CA-17) y el «reenviar idéntico para recuperar el ID» de claude-mem (CA-07). **Supuesto:** el motor los expresa con su contrato (`estado_remoto` → `pendiente`/`completo`). Si no, el arreglo es del núcleo, fuera de alcance (la spec lo para y lo devuelve a kairos-memory o a otra spec).
- **`capturar` que descarta sesiones (CA-09).** Supone que `episodic-sync.py` admite que un adaptador rechace un tipo de episodio con un motivo propio («sesiones: las captura claude-mem») sin tratarlo como error. Lo prueba T-25 con `memoria-local` solo si su fixture ejerce ese camino. **Supuesto:** sí; si no, es un cambio del núcleo.
- **Contrato de terceros no versionado.** claude-mem va por la v17.3.1 y cambia rápido; dos páginas de su doc discrepan (`/api/health` frente a `/health`). Kwipu no tiene API de ingesta y su HEAD lleva 22 commits sobre el anclaje antiguo. Las cifras suponen que las rutas citadas en la spec siguen vigentes al implementar.
- **P-06 y P-07 se deciden «en el diseño», pero la spec tiene `design: n/a`.** Se presupuestan como una lectura dirigida del código fuente del tercero dentro de C-02 (`deleteSyncedContent`) y C-05 (vigilante incremental de Kwipu), sin paso de `architect`.

---

## Datos necesarios para una evaluación completa

- [x] **Requerimientos** completos y sin ambigüedades (spec aprobada; quedan las cinco ambigüedades de arriba, ninguna bloquea la estimación)
- [x] **Alcance** de cada característica acotado (spec §Alcance, con lista «Fuera» explícita)
- [x] **Criterios de aceptación / éxito** por característica (CA-01..CA-25, 21 `[GWT]`)
- [x] **Restricciones** (constitución: solo stdlib, hooks sin red, redacción antes de salir, red opt-in local/privada; multi-runtime; núcleo intacto)
- [ ] **Dependencias externas** identificadas pero no cumplidas: kairos-memory en curso (F1 en revisión, F2-F9 en borrador) y P-04 sin pedir todavía en su T-04
- [x] **Contexto técnico** del proyecto disponible (marco `knowledge-services`, adaptador retirado en `v3.3.0`, plan y ledger de kairos-memory)
- [x] **Tarifa/hora y supuestos de coste** confirmados (`.claude/rates.json`, verificado el 2026-10-20; ratio vigente de `CALIBRATION.md`)

---

## Supuestos económicos (ajustables)

**Coste = (horas × tarifa) + coste de tokens de IA.** Importes en **EUR**.

| Parámetro | Valor | Nota |
|-----------|-------|------|
| Tarifa de desarrollo | 50 €/h | `.claude/rates.json` (`tarifaHora`) |
| Modelo IA asumido | claude-opus-5-5 | Implementa y revisa Claude Opus (`implementer` y `reviewer`) |
| Precio input | 4,60 € / 1M tokens (escritura de caché, 5 USD) · lectura de caché 0,184 € (0,2 USD) | `rates.json`, verificado el 2026-10-20 con `rates-verify`; ⚠️ verificar antes de facturar (más de 45 días) |
| Precio output | 18,40 € / 1M tokens (20 USD) | Ídem |
| Tipo de cambio | 1 USD = 0,92 € | **Supuesto**, no dato verificado (`_nota_fx` de `rates.json`) |
| Margen de contingencia | 20 % | Sobre horas base (humanas e IA) |
| Supervisión | 25 % de las horas IA | `ratioSupervision` |
| Ratio tokens → hora | **716.990 tok/h** | Mediana vigente de `CALIBRATION.md` (8 muestras); precedencia sobre el default de `estimation-defaults.md` |
| Reparto de facturables | 92 % entrada/escritura de caché · 8 % salida | Heredado de kairos-memory (misma familia de trabajo) |
| Lectura de caché | ≈ 12 × los facturables | Heredado de kairos-memory |
| Partida de corrección | **≈ 100 % de (implementar + revisión)** en código defensivo; **25 %** en prosa | Retros `auditoria-astra` (47 % del real en corrección) y `plugin-audit-2`; equivale a que la corrección sea ≈ 50 % del real |
| Revisión | **3 intentos por fase**, Lentes A y B siempre, Lente C en todo lo que toca red, ficheros o el token | Retros `plugin-audit-remediation`, `project-specialization`, `modular-integrations` |

**Calibración aplicada (P2-bis).** El histórico dice que en este repo la IA se desvía hacia arriba por el bucle de revisión, no por escribir (`graphiti-memory`: implementar 6,6 h y cerrar la revisión 16 h; `training-data-services` +761 %; `auditoria-astra` +9 % solo porque los fixes llegaron al 47 %). Por eso cada característica de código defensivo lleva su partida de corrección igual a implementar + revisar. Las horas humanas se conservan como referencia de valor (LES-007): ninguna iniciativa de este repo ha imputado horas humanas reales.

**Lo que NO se presupuesta (lo construye kairos-memory):** cliente MCP genérico y su capa HTTP pública (T-04, T-05, con P-04 añadida a T-04), `_delivery.py` (T-12, T-13), `backend-config.py --type` y el paso guiado de `/setup` (T-10), las filas de `/doctor` por capacidad (T-11), `redactar_para`/`redactar_estructura_para` (T-01, T-02), `capturar`/`episodic-sync.py` (T-19, T-20), la prueba de extensibilidad sin MCP y `test_nucleo_sin_backend_concreto.py` (T-25, T-04).

---

## Evaluación por característica

### C-01 — `claude-mem`: configuración, salud y lectura (+ worker falso)

- **Requisito origen**: spec §Decisiones (transporte, qué se lee, proyecto, credencial, host), §Configuración, §Flujo 1-4 y 6-7; CA-04, CA-13, CA-14, CA-15.
- **Descripción**: `backends/claude-mem.py` con `campos_config`/`validar_config` (proyecto, puerto, host, `token_file` fuera del proyecto sin leer su contenido), `health` con `capacidades` (worker, proyecto contra `GET /api/projects`, lectura; escritura «no verificable sin escribir»), `puede_leer`/`consultar` sobre `GET /api/search` y `POST /api/observations/batch` con procedencia y marca de dato no confiable. Incluye el worker falso en proceso (búsqueda, lote, proyectos, token opcional, 401/403).
- **Complejidad**: Media-Alta (token que no puede filtrarse a ningún sitio; lectura con respaldo local dentro de `timeout_ms`).
- **Esfuerzo**: 12 h humanas base (14,4 h con margen) · IA 6,0 h base (2,0 implementar · 1,0 revisión · 3,0 corrección) → **7,2 h** con margen (+ 1,8 h supervisión) · confianza Media-Baja
- **Previsión IA**: 4,75 M in / 413 k out tok (+ ≈ 62 M de lectura de caché) · 41 €
- **Coste**: (14,4 h × 50 €/h) + tokens = **761 €**
- **Impacto / áreas afectadas**: `skills/knowledge-services/backends/claude-mem.py` (nuevo), `backends/claude-mem_assets/` (nuevo), `scripts/fixtures/claude_mem_worker/` (nuevo), tests nuevos en `skills/knowledge-services/scripts/`.
- **Dependencias y prerequisitos**: kairos-memory T-04 con la capa HTTP pública (P-04), T-10 y T-11 cerrados; T-01/T-02 para la redacción de la consulta.
- **Riesgos**: fuga del token por excepción, `repr` o log (CA-15, Lente C); la cabecera debe ir solo al host de `base_url`, lo que exige que la capa HTTP no la propague en ningún reintento; `GET /api/projects` puede no existir en versiones antiguas del worker.
- **Incógnitas / preguntas abiertas**: P-03 (nombre de proyecto de este checkout), P-08 (puerto por defecto en Windows); `/api/health` frente a `/health`.

### C-02 — `claude-mem`: publicación de `approved/`

- **Requisito origen**: spec §Decisiones (qué se escribe, idempotencia, versiones y revocación, redacción, tamaño), §Flujo 8-9 y 11; CA-06, CA-07, CA-08, CA-11, CA-12 (parte claude-mem).
- **Descripción**: `enviar`/`estado_remoto` para `_delivery.py`: nota por entrada con `title`, `text` redactado, `project` y `metadata.sourceFingerprint` = SHA-256 de (proyecto, ID, versión, SHA-256 del texto redactado), más `Idempotency-Key`; versión nueva → guardar y **después** `DELETE` de la anterior; revocación con 404 como hecho; mapa local ID → observación reconstruible con `--rebuild` por reenvío idempotente; tope `max_texto` con modo `summary` y fallo permanente sin recortar; `project_excluded` como `configuracion`.
- **Complejidad**: Alta (estado durable, orden de operaciones, reenvío tras `incierto` byte a byte).
- **Esfuerzo**: 16 h humanas base (19,2 h) · IA 7,4 h base (2,5 · 1,2 · 3,7) → **8,9 h** (+ 2,2 h supervisión) · confianza Media-Baja
- **Previsión IA**: 5,86 M in / 509 k out tok (+ ≈ 76 M de caché) · 50 €
- **Coste**: (19,2 h × 50 €/h) + tokens = **1.010 €**
- **Impacto / áreas afectadas**: `backends/claude-mem.py`, worker falso (deduplicación por huella, `DELETE`, `duplicate: true`, `skipped`), tests de publicación.
- **Dependencias y prerequisitos**: C-01; kairos-memory T-12/T-13 (`_delivery.py`) y T-02 (`redactar_estructura_para`).
- **Riesgos**: es la clase de trabajo que más se ha desviado en este repo («estados intermedios de una cola tienen dueño», `session-end-durable-capture`); un fallo entre el guardado nuevo y el `DELETE` deja dos notas vivas, que hay que conciliar sin borrar la buena; que `_delivery.py` no exprese el «reenviar para recuperar el ID» sin tocar el núcleo.
- **Incógnitas / preguntas abiertas**: P-02 (tope real de `save_memory`), P-07 (restricciones de `DELETE /api/observation/:id`: se presupuesta una lectura dirigida de `deleteSyncedContent`, ≈ 0,3 h dentro de implementar).

### C-03 — `claude-mem`: hitos opcionales y descarte de sesiones

- **Requisito origen**: spec §Decisiones (journal nunca, hitos opcionales), §Flujo 12; CA-09, CA-10.
- **Descripción**: `capturar` descarta los resúmenes de sesión con el motivo «las captura claude-mem» y, solo con `config.hitos: true`, guarda cada hito como nota con huella por ocurrencia (tarea reabierta = nota nueva, la anterior sigue).
- **Complejidad**: Media.
- **Esfuerzo**: 5 h humanas base (6,0 h) · IA 2,6 h base (0,8 · 0,5 · 1,3) → **3,1 h** (+ 0,8 h supervisión) · confianza Media
- **Previsión IA**: 2,06 M in / 179 k out tok (+ ≈ 27 M de caché) · 18 €
- **Coste**: (6,0 h × 50 €/h) + tokens = **318 €**
- **Impacto / áreas afectadas**: `backends/claude-mem.py` (`capturar`), tests episódicos.
- **Dependencias y prerequisitos**: C-02; kairos-memory T-18..T-20 (registro de hitos con ocurrencias y `episodic-sync.py`).
- **Riesgos**: que `episodic-sync.py` trate el descarte como error o como pendiente eterno (sería un cambio del núcleo, fuera de alcance).
- **Incógnitas / preguntas abiertas**: P-09 (si el usuario los quiere; por defecto apagados, así que el valor es bajo).

### C-04 — `kwipu`: configuración, salud y lectura vinculada (+ bridge falso)

- **Requisito origen**: spec §Decisiones Kwipu (base, transporte, `type`, reindexado, `projects.yaml`), §Configuración, §Flujo 5 y 7; CA-05, CA-18, CA-19.
- **Descripción**: `backends/kwipu.py` con `campos_config`/`validar_config` (contención de `export_dir`: ni raíz, ni ancestro, ni dentro ni conteniendo `docs/knowledge/`, sin `..` ni enlaces, sin crear la carpeta), `health` por capacidad (bridge con el mapa de `/health` de v3.3.0, carpeta escribible, indexado al día, lectura; bloque de `projects.yaml` para pegar a mano) y lectura que solo llama a `POST /query` si el snapshot vincula todos los chunks con lo aprobado, antes y después. Bridge falso con `/health`, `/graph/snapshot` (indexado diferido) y `/query`.
- **Complejidad**: Alta (contención de rutas en Windows y Linux: enlaces, unidades, mayúsculas; regla de vinculación del snapshot).
- **Esfuerzo**: 14 h humanas base (16,8 h) · IA 6,4 h base (2,2 · 1,0 · 3,2) → **7,7 h** (+ 1,9 h supervisión) · confianza Media-Baja
- **Previsión IA**: 5,07 M in / 441 k out tok (+ ≈ 66 M de caché) · 44 €
- **Coste**: (16,8 h × 50 €/h) + tokens = **884 €**
- **Impacto / áreas afectadas**: `backends/kwipu.py` y `backends/kwipu_assets/` (nuevos), `scripts/fixtures/kwipu_bridge/` (nuevo). Se recuperan en solo lectura de `v3.3.0` la interfaz y los casos de test (`markdown_export.py` 1.804 líneas, `test_backend_markdown_export.py` 1.184, `references/kwipu-adapter.md` 479, tres fixtures JSON del 2026-09-18), no la red propia.
- **Dependencias y prerequisitos**: kairos-memory T-04 (P-04), T-10, T-11.
- **Riesgos**: el código retirado tenía su propio guardarraíl con redirecciones seguidas; mezclar sus casos con la capa HTTP nueva (que no sigue ninguna) da tests contradictorios si se copian a ciegas; la contención de `export_dir` es seguridad de rutas, la familia que más intentos de revisión ha costado.
- **Incógnitas / preguntas abiertas**: P-05 (fuera de alcance); qué campos de `/health` del upstream HEAD `9fee13a` siguen siendo los de v3.3.0.

### C-05 — `kwipu`: exportación y publicación

- **Requisito origen**: spec §«Qué gana Kwipu» (escritura, redacción), §Flujo 10-11; CA-16, CA-17, CA-12 (parte kwipu).
- **Descripción**: `enviar` = escritura atómica de `<knowledge_id>.md` (frontmatter de v3.3.0, hash sobre el texto ya redactado) y de `manifest.json` con el diario de publicación; segunda ejecución sin reescrituras; fallo a mitad completado en la siguiente; `estado_remoto` = `fm.hash` del snapshot, con «escrito sin indexar» como `pendiente` y aviso por antigüedad; revocación que solo borra ficheros del manifiesto propio; `--check` nombra el reindexado sin ejecutarlo.
- **Complejidad**: Alta (atomicidad y reintentos ante ficheros bloqueados en Windows; diario recuperable).
- **Esfuerzo**: 16 h humanas base (19,2 h) · IA 7,4 h base (2,5 · 1,2 · 3,7) → **8,9 h** (+ 2,2 h supervisión) · confianza Media-Baja
- **Previsión IA**: 5,86 M in / 509 k out tok (+ ≈ 76 M de caché) · 50 €
- **Coste**: (19,2 h × 50 €/h) + tokens = **1.010 €**
- **Impacto / áreas afectadas**: `backends/kwipu.py`, bridge falso, tests de exportación y de diario.
- **Dependencias y prerequisitos**: C-04; kairos-memory T-12/T-13 y T-02.
- **Riesgos**: que `_delivery.py` no admita un `pendiente` de duración indefinida sin escalarlo a dead-letter ni reintentar en bucle (sería cambio del núcleo); `os.replace` sobre un fichero abierto por el indexador en Windows; un manifiesto corrupto no puede llevar a borrar ficheros ajenos.
- **Incógnitas / preguntas abiertas**: P-06 (si el vigilante incremental del upstream indexa solo, el remedio de CA-17 cambia a «espera al vigilante»; ≈ 0,3 h de lectura dirigida dentro de implementar).

### C-06 — Transversal: errores, convivencia, núcleo intacto, red y arneses

- **Requisito origen**: spec §Manejo de errores, §Pruebas; CA-01, CA-02, CA-03, CA-20, CA-21, CA-22, CA-25.
- **Descripción**: matriz de errores de CA-20 contra los dos falsos (conexión rechazada, 5xx, no JSON, por encima del tope, 302) en `/doctor`, lectura y publicación; CA-21 con `kairos` (fixture), `claude-mem` y `kwipu` activos a la vez; CA-01 con socket espía y sin crear `export_dir` ni estado; CA-02/CA-03 ampliando la lista de nombres prohibidos del núcleo y comprobando el diff contra la lista cerrada; CA-22 sin red real; arneses `tests/integration/claude-mem-it.py` y `kwipu-it.py` con la salida de `kairos-it.py` y su test de CI contra el falso.
- **Complejidad**: Media-Alta.
- **Esfuerzo**: 12 h humanas base (14,4 h) · IA 5,2 h base (1,8 · 0,8 · 2,6) → **6,2 h** (+ 1,6 h supervisión) · confianza Media
- **Previsión IA**: 4,12 M in / 358 k out tok (+ ≈ 54 M de caché) · 35 €
- **Coste**: (14,4 h × 50 €/h) + tokens = **755 €**
- **Impacto / áreas afectadas**: `tests/integration/` (dos arneses nuevos), `skills/knowledge-services/scripts/test_nucleo_sin_backend_concreto.py` (solo su lista de nombres prohibidos; es un test, no una pieza del núcleo), tests nuevos de convivencia y egress.
- **Dependencias y prerequisitos**: C-01..C-05; kairos-memory T-09/T-24 (patrón de `kairos-it.py`) y T-25.
- **Riesgos**: que ampliar la lista de nombres prohibidos choque con el barrido CA-17 de kairos-memory si se integra antes de su T-23 (P-10); falsos que no reproduzcan el comportamiento real (lo corrige C-08).
- **Incógnitas / preguntas abiertas**: ninguna propia.

### C-07 — Documentación, interop, CHANGELOG y barridos

- **Requisito origen**: spec §Alcance (Documentación); CA-23, CA-24.
- **Descripción**: `references/` (activar claude-mem y Kwipu), tabla de adaptadores incluidos en `backends/README.md`, `SKILL.md` (respetando su tope de 200 líneas y la `description` ≤ 1.024 caracteres), CHANGELOG EN/ES, `interop/` regenerado, barrido de rutas absolutas y datos personales, suite completa en Windows y en `python:3.11-slim`. Incluye revalidar el plan contra `master` al abrir (lección de `project-specialization`: +0,5 h), porque la iniciativa espera a kairos-memory.
- **Complejidad**: Baja.
- **Esfuerzo**: 6 h humanas base (7,2 h) · IA 2,0 h base (1,2 · 0,4 · 0,4) → **2,4 h** (+ 0,6 h supervisión) · confianza Media
- **Previsión IA**: 1,58 M in / 138 k out tok (+ ≈ 21 M de caché) · 14 €
- **Coste**: (7,2 h × 50 €/h) + tokens = **374 €**
- **Impacto / áreas afectadas**: `skills/knowledge-services/SKILL.md`, `references/`, `backends/README.md`, `CHANGELOG.md`, `CHANGELOG.es.md`, `interop/**`.
- **Dependencias y prerequisitos**: C-01..C-06.
- **Riesgos**: afirmaciones sobre el comportamiento del tercero sin contrastar con su fuente (lección de `user-handbooks`); cada afirmación de la guía lleva cita al código o a la doc de claude-mem/Kwipu.
- **Incógnitas / preguntas abiertas**: ninguna.

### C-08 — Integración real (cuando el usuario levante cada servicio)

- **Requisito origen**: CA-25 (resultado real), decisión confirmada 5 (P-01 resuelta: upstream `benmaster82/Kwipu`), P-02, P-03, P-06, P-07, P-08.
- **Descripción**: ejecutar `claude-mem-it.py` contra el worker real y `kwipu-it.py` contra el upstream levantado por el usuario; dejar el resultado en `testing/` sin tokens; confirmar o corregir lo que la spec deja como supuesto (tope de texto, ruta de salud, puerto en Windows, restricciones de `DELETE`, vigilante). Es por servicio e independiente: uno puede cerrarse sin el otro.
- **Complejidad**: Media (depende de terceros en el cuándo).
- **Esfuerzo**: 6 h humanas base (7,2 h) · IA 1,6 h base (0,8 · 0,3 · 0,5) → **1,9 h** (+ 0,5 h supervisión) · confianza Baja
- **Previsión IA**: 1,27 M in / 110 k out tok (+ ≈ 17 M de caché) · 11 €
- **Coste**: (7,2 h × 50 €/h) + tokens = **371 €**
- **Impacto / áreas afectadas**: `docs/roadmap/2026-12-09-memoria-adaptadores/testing/`; ajustes acotados en los adaptadores y sus `_assets` si la realidad difiere del falso.
- **Dependencias y prerequisitos**: C-06; el usuario levanta claude-mem y el upstream de Kwipu (instalar, arrancar y reindexar es suyo; fuera de alcance del plugin).
- **Riesgos**: diferencias reales que obliguen a rehacer parte del adaptador (no presupuestado más allá de la corrección de C-08); servicio no disponible al cierre → se declara pendiente, como CA-20 en kairos-memory, sin bloquear el cierre técnico. **No incluye** el tiempo del usuario para instalar y levantar cada servicio.
- **Incógnitas / preguntas abiertas**: fecha en que el usuario levante cada servicio.

---

## Comparativa

| # | Característica | Complejidad | Horas (humanas · IA, con margen) | Coste € | Tokens (facturables) | Prioridad | Confianza |
|---|---------------|-------------|-------|---------|--------|-----------|-----------|
| C-01 | `claude-mem`: configuración, salud y lectura | Media-Alta | 14,4 h · 7,2 h | 761 € | 5,16 M | Alta | Media-Baja |
| C-02 | `claude-mem`: publicación | Alta | 19,2 h · 8,9 h | 1.010 € | 6,37 M | Alta | Media-Baja |
| C-03 | `claude-mem`: hitos opcionales | Media | 6,0 h · 3,1 h | 318 € | 2,24 M | Baja | Media |
| C-04 | `kwipu`: configuración, salud y lectura vinculada | Alta | 16,8 h · 7,7 h | 884 € | 5,51 M | Media | Media-Baja |
| C-05 | `kwipu`: exportación y publicación | Alta | 19,2 h · 8,9 h | 1.010 € | 6,37 M | Media | Media-Baja |
| C-06 | Transversal: errores, convivencia, núcleo, arneses | Media-Alta | 14,4 h · 6,2 h | 755 € | 4,47 M | Alta | Media |
| C-07 | Documentación, interop, barridos | Baja | 7,2 h · 2,4 h | 374 € | 1,72 M | Alta | Media |
| C-08 | Integración real | Media | 7,2 h · 1,9 h | 371 € | 1,38 M | Media | Baja |
| | **Total** | | **104,4 h · 46,3 h** | **5.483 €** (+ proceso ≈ 3 €) | **33,2 M** | | |

Por adaptador: **claude-mem** (C-01..C-03) 39,6 h humanas · 19,2 h IA · ≈ 2.089 €; **kwipu** (C-04, C-05) 36,0 h humanas · 16,6 h IA · ≈ 1.894 €; lo común (C-06..C-08) 28,8 h humanas · 10,6 h IA · ≈ 1.500 €. Los dos adaptadores son separables: si uno no se quiere ya, lo común baja en proporción (≈ 40 %).

---

## Presupuesto total

| Concepto | Cálculo | Importe |
|----------|---------|---------|
| Desarrollo (humano equivalente, base) | 87 h × 50 €/h | 4.350 € |
| Margen de contingencia | +20 % sobre desarrollo base | 870 € |
| Tokens IA (input) | 30,55 M tok × 4,60 €/M | 141 € |
| Tokens IA (output) | 2,66 M tok × 18,40 €/M | 49 € |
| Tokens IA (lectura de caché) | ≈ 398,5 M tok × 0,184 €/M | 73 € |
| Coste de proceso (LES-008) | spec 0,84 € + esta evaluación 1,94 € (medidos, bloques `generacion:`) | ≈ 3 € |
| **Total estimado (con margen)** | | **≈ 5.486 €** |

**Lectura correcta (LES-007).** Los 5.220 € de desarrollo son la referencia de horas humanas equivalentes; la ejecución es íntegra por agentes (Claude Opus implementa y revisa). El desembolso previsto del ciclo agéntico es **≈ 845 €** = tokens (263 €) + proceso (≈ 3 €) + supervisión (11,58 h × 50 € = 579 €). La escalada de P-04 (capa HTTP no pública) añadiría ≈ +8 h IA base (+9,6 h con margen, ≈ +55 € de tokens) y obligaría a re-evaluar.

**Método de tokens.** Horas IA con margen × 716.990 tok/h, repartidas 92/8 entre entrada y salida; la lectura de caché se estima en ×12 de los facturables, como en kairos-memory. Es una cota razonable, no una medida: las últimas retros con ventanas abiertas durante esperas inflaron los tokens medidos.

---

## Productividad IA (humano vs. IA)

| KPI | Valor |
|-----|-------|
| Horas humanas estimadas | 104,4 h (87 h base) |
| Horas IA (ejecución) | 46,3 h (38,6 h base) |
| Supervisión humana | 11,6 h |
| **Horas totales (IA + supervisión)** | **57,9 h** |
| Horas ahorradas | 46,5 h |
| **Ahorro** | **44,5 %** |
| **Multiplicador de productividad** | **×1,80** |
| FTE equivalentes *(opcional)* | 0,29 |

> Horas mostradas **con el margen de contingencia (+20 %)** ya aplicado sobre las horas base (humanas e IA). El multiplicador es bajo a propósito: en adaptadores de red con estado durable y secretos, la revisión y la corrección cuestan tanto como implementar (`graphiti-memory`, `auditoria-astra`). Las horas IA son una estimación aproximada; las horas humanas, un supuesto sin muestra real en este repo.

---

## Recomendación

- **Veredicto**: **go condicionado**. Condiciones de entrada:
  1. **P-04 antes de que cierre la Fase 2 de kairos-memory.** Su T-04 expone la capa HTTP de `mcp-client.py` como función pública (guardarraíl de host por lista blanca, sin redirecciones, sin proxy, topes y plazos). Hoy el criterio no figura en T-04. Sin esto, la estimación no vale y hay que re-evaluar.
  2. **kairos-memory ha cerrado las fases de las que depende** antes de arrancar la implementación: F1 (T-01, T-02), F2 (T-04, T-05), F4 (T-10, T-11), F5 (T-12, T-13), F7 (T-19, T-20) y T-25 de F8, todas en `completado` en su ledger y con `test_nucleo_sin_backend_concreto.py` y `test_extensibilidad_sin_mcp.py` en verde.
  3. **P-10: integrar después de que kairos-memory cierre del todo** (T-23 con su barrido CA-17 incluido). Esta rama sale de `master` con kairos-memory ya fusionada; nunca de `feat/kairos-memory` a medias.
  4. Al abrir, **revalidar el plan contra `master`** (incluido en C-07): la espera puede ser larga, porque kairos-memory tiene 62,6 h IA estimadas y solo F1 está en revisión.
  5. La **integración real (C-08) no bloquea el cierre técnico**: se hace cuando el usuario levante cada servicio; si no está, queda declarada pendiente con lo verificado solo contra el falso.
- **Quick wins** (bajo coste, alto valor): C-01 (lectura de claude-mem: valor sin escribir nada en el tercero) y C-07.
- **Costosas / a valorar**: C-02 y C-05 (publicación con estado durable: el 37 % del presupuesto); C-03 (hitos) tiene poco valor si el usuario no los activa (P-09): puede diferirse.
- **Orden sugerido**: C-01 → C-02 → C-03 → C-04 → C-05 → C-06 → C-07 → C-08 (C-08 por servicio, cuando esté levantado). Motivo: claude-mem es el adaptador sin dependencia de P-01 ni de ficheros y ejercita primero el camino «sin MCP» de T-25 en real; cada adaptador cierra lectura antes que escritura, como kairos-memory.
- **Fuera de alcance recomendado**: lo que ya lista la spec (MCP stdio de ambos, journal hacia claude-mem, `projects.yaml`, reindexado, Cloud Sync, migración entre memorias). Recuperar `kwipu-project-add.py` (674 líneas que escribían en el stack del usuario) sigue fuera: se decide aparte.

---

## Riesgos transversales

| Riesgo | Probabilidad | Impacto | Mitigación |
|--------|-------------|---------|------------|
| Bucle de revisión mayor de lo presupuestado (histórico +53 % a +761 % en IA) | Alta | Alto | Partida de corrección del 100 % sobre implementar + revisar en código defensivo; 3 intentos por fase; 0 Critical/Important cierra la fase y los Minor van a deuda |
| Primeros consumidores reales del núcleo fuera de Kairos descubren un hueco (`pendiente` indefinido de Kwipu, reenvío idempotente de claude-mem, descarte de sesiones en `capturar`) | Media | Alto | La spec lo para y lo devuelve a kairos-memory o a otra spec; conviene que la Lente A de kairos-memory compruebe ahora estos tres casos contra T-12, T-20 y T-25 |
| P-04 no se añade a T-04 de kairos-memory | Media | Alto | Condición 1 del veredicto; pedirlo antes de que arranque F2 |
| Fuga del token de claude-mem o de contenido `<private>` | Baja | Alto | Lente C obligatoria en C-01, C-02, C-03 y C-05; CA-12 y CA-15 con búsqueda literal en salida, logs, cola y estado |
| Contención de `export_dir` y escrituras atómicas en Windows | Media | Medio | Recuperar como RED los casos de `v3.3.0`; suite en Windows y en `python:3.11-slim` antes de revisión |
| Contrato de terceros cambia o difiere del falso (claude-mem v17 evoluciona rápido; Kwipu sin API de ingesta y 22 commits por delante) | Media | Medio | Cada decisión con cita al código del tercero; reglas en `_assets` (dato, no código); C-08 por servicio |
| Espera larga a kairos-memory envejece la spec y el plan | Alta | Medio | Revalidar el plan contra `master` al abrir (C-07); no planificar hasta que se cumpla la condición 2 |
| Choque con el barrido CA-17 de kairos-memory (P-10) | Baja | Medio | Condición 3: integrar después de su T-23 |

---

## Siguiente paso

Para **ejecutar** lo aprobado, genera el plan detallado con el agente **`planner`** (en esta misma carpeta, `improvement-plan.md` + `tasks.md`). Se proponen para planificar **C-01..C-08** en el orden sugerido, con C-03 diferible si el usuario no quiere los hitos. Antes de planificar deben cumplirse las condiciones 1 y 2 del veredicto. El `planner` heredará las horas y costes de esta evaluación por característica, mantendrá la partida de corrección por fase y actualizará la fila **Plan** de esta evaluación y el campo `plan:` de la spec al crear el plan.

---

## Changelog

| Fecha | Cambio | Autor |
|-------|--------|-------|
| 2026-12-09 | Creación de la evaluación: 8 características, go condicionado (P-04 en T-04, cierre de las fases dependientes de kairos-memory, P-10) | evaluator |
