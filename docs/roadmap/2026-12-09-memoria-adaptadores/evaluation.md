---
generacion:
  inicio: 2026-12-10T11:46:15Z
  fin: 2026-12-10T11:54:39Z
  fuente: medido
  fuente_id: src-d2ceb5c719af848b4c213bb2d521d0f003976923acb613d7512912ccbeb6a09e
  ventana_id: win-bb5f3bf2daea4821b7c88699d495b1fd
  revision_medicion: 1
  medicion_persistida: true
  tokens_reales: { entrada: 40, salida: 37658, cache_creacion: 93787, cache_lectura: 2409712 }
  eur: 1.57
  horas_ia: 0.18
  duracion: 11m
  ratio_usado: 716989.5
---

# 2026-12-09-memoria-adaptadores

> Evaluación de los adaptadores opcionales `claude-mem` y `kwipu` sobre el marco `knowledge-services`. Se montan sobre las piezas genéricas que kairos-memory ya ha construido, sin tocar el núcleo. **Revisada el 2026-12-10** por la enmienda de la spec (P-11 y verificación del código de claude-mem) y por el avance real de kairos-memory. Sirve para la puerta go/no-go del usuario: coste, riesgo y condiciones de entrada.

| | |
|---|---|
| **Fecha** | 2026-12-09 (revisada el 2026-12-10) |
| **Estado** | aprobada |
| **Prioridad global** | Media |
| **Solicitante** | Usuario (dueño del plugin) |
| **Spec** | [`spec.md`](spec.md) (`aprobada`, enmendada el 2026-12-09: 29 criterios, CA-26..CA-29 nuevos; depende de [`kairos-memory`](../2026-11-26-kairos-memory/spec.md)) |
| **Plan** | pendiente (handoff a planner) |
| **Características evaluadas** | 8 |

---

## Cuadro de mando

| Métrica | Total estimado | Confianza |
|--------|----------------|-----------|
| Esfuerzo humano equivalente | **116,4 h** (97 h base +20 %; antes 104,4 h) | Baja (las horas humanas nunca se han validado en este repo: aprendizaje 2 de `CALIBRATION.md`) |
| Tiempo IA (ejecución) | **51,6 h** (43,0 h base +20 %: 15,2 h implementar · 7,2 h revisión · 20,6 h corrección) (+ 12,9 h supervisión); antes 46,3 h | Media (sube desde Media-Baja: P-04 cumplida, motor y patrones reales a la vista) |
| Coste de referencia (humano equivalente + tokens + proceso) | **≈ 6.118 €** (antes ≈ 5.486 €) | Media (dominado por la tarifa × horas humanas, que es un supuesto) |
| Coste previsto del ciclo agéntico (tokens + proceso + supervisión) | **≈ 943 €** (antes ≈ 845 €) | Baja |
| Tokens IA | **≈ 37,0 M facturables** (in 34,0 M / out 3,0 M) + ≈ 444 M de lectura de caché | Baja |
| Multiplicador productividad | **×1,80** | — |
| Características | **8** | — |

---

## Resumen ejecutivo

La spec aprobada pide dos adaptadores incluidos y apagados hasta `/setup`. El primero, `claude-mem`, habla con un worker HTTP local: lee por `--intent` y publica `approved/` con huella, identidad por versión y revocación por `DELETE`; los hitos son opcionales. El segundo, `kwipu`, recupera la interfaz retirada en `v3.3.0` sobre el marco nuevo: exportación a Markdown, manifiesto, diario, verificación por snapshot y lectura vinculada.

Desde la primera evaluación han pasado dos cosas. **La enmienda de la spec agranda claude-mem**: identidad única y conciliación antes de revocar, `cwd` solo en loopback (P-11, ya autorizada), la matriz de `DELETE` 400/401/403/404/503 y la revocación registrada al confirmar el alta. También añade un `--check` que nunca reenvía, lectura JSON por lotes ≤ 100 asociada por ID, sugerencias de `/setup` y cinco filas de `/doctor`, cuatro criterios nuevos (CA-26..CA-29) y un falso mucho más rico. **Además, kairos-memory ya ha entregado casi todo lo que esta iniciativa reutiliza**, con fases 1-5 cerradas: `http_request` pública (P-04), cargador por `type`, `_delivery.py` con `probar_acceso` y `pendiente` por antigüedad, router de lectura, `backend-config.py` y `/doctor` por capacidades. Eso baja la incertidumbre y algo el trabajo de Kwipu. Nada de eso se presupuesta aquí.

Resultado: **97 h humanas base (116,4 h con margen)** y **51,6 h de IA con margen**, de las que el 48 % es corrección de revisión; antes eran 46,3 h. La subida (+5,3 h IA) está casi entera en la publicación de claude-mem. Veredicto: **go condicionado**. P-04 ya está cumplida; siguen pendientes las fases 7 y 8 de kairos-memory (`episodic-sync.py` y T-25) y la integración tras su cierre (P-10).

---

## Requerimientos recibidos

| ID | Característica | Requisito origen (ref.) | ¿Claro? |
|----|---------------|-------------------------|---------|
| C-01 | `claude-mem`: configuración, salud y lectura (+ worker falso) | §Decisiones (transporte, qué se lee, proyecto, credencial, host), §Configuración, §Flujo 1-4, 6-7; CA-04, CA-13, CA-14, CA-15 | Claro (P-03 y P-08 resueltas en la enmienda) |
| C-02 | `claude-mem`: publicación de `approved/` (huella, identidad por versión, `cwd` en loopback, `DELETE` con matriz, revocación persistente, mapa por destino, `--check` sin reenvío, `--rebuild`, topes) | §Decisiones (qué se escribe, identidad, exclusión y `cwd`, idempotencia, versiones, redacción, tamaño), §Flujo 8-9, 11, §Manejo de errores; CA-06, CA-07, CA-08, CA-11, CA-12 (parte claude-mem), CA-26, CA-27, CA-28, CA-29 | Claro (P-02, P-07 y P-11 resueltas); ver ambigüedad A-1 sobre el tope del cuerpo |
| C-03 | `claude-mem`: hitos opcionales (`#ocurrencia`) y descarte de sesiones | §Decisiones (journal nunca, hitos opcionales), §Flujo 12; CA-09, CA-10 | Claro; P-09 la decide el usuario (apagado por defecto) |
| C-04 | `kwipu`: configuración, salud y lectura vinculada (+ bridge falso) | §Decisiones Kwipu (base, transporte, `type`, reindexado, `projects.yaml`, actualizaciones), §Configuración, §Flujo 5, 7; CA-05, CA-18, CA-19 | Claro; P-05 fuera de alcance |
| C-05 | `kwipu`: exportación y publicación (Markdown, manifiesto, diario, `pendiente` por snapshot, revocación) | §«Qué gana Kwipu», §Flujo 10-11; CA-16, CA-17, CA-12 (parte kwipu) | Claro; P-06 (vigilante incremental) cambia el remedio de CA-17 |
| C-06 | Transversal: errores, convivencia, núcleo intacto, red y arneses | §Manejo de errores, §Pruebas; CA-01, CA-02, CA-03, CA-20, CA-21, CA-22, CA-25 | Claro |
| C-07 | Documentación, interop, CHANGELOG y barridos | §Alcance (Documentación); CA-23, CA-24 | Claro |
| C-08 | Integración real contra cada servicio cuando el usuario lo levante | CA-25 (resultado real), decisión confirmada 5 (P-01: upstream `benmaster82/Kwipu`), P-06 | Claro en el qué; depende del usuario en el cuándo |

**Ambigüedades o información que falta (revisadas el 2026-12-10):**

- **A-1. Tope del cuerpo de guardado: 5 MiB en la spec y 256 KiB en el núcleo.** La spec fija el presupuesto del cuerpo serializado en 5.242.880 bytes, que es el límite de Express en el worker. Pero `http_request` rechaza antes cualquier cuerpo de más de **262.144 bytes** como `request_too_large` permanente (`agent-kits/shared/mcp-client.py`, `_REQUEST_LIMIT`). El límite efectivo es el del núcleo. CA-11 se sigue cumpliendo, porque nunca se envía y es permanente, pero el criterio y el motivo deben nombrar el tope real. **Supuesto:** el planner reescribe el criterio contra el tope del núcleo sin tocarlo. Con `max_texto` de 8.000 caracteres no se alcanza en uso normal.
- **A-2. Respuesta del lote frente al tope de 2 MiB.** Un lote de 100 observaciones con narrativas largas puede superar los 2 MiB de respuesta de `http_request`, porque en UTF-8 y JSON caben casi 2,4 MB en el peor caso. **Supuesto:** el adaptador parte el lote ante `response_too_large`; la partida va en C-01.
- **A-3. Nombre del fichero del adaptador.** La spec dice `backends/claude-mem.py`, pero el cargador busca `<type con "-" por "_">.py` (`backends/__init__.py`, `_nombres_candidatos`). El fichero será `claude_mem.py`. `test_nucleo_sin_backend_concreto.py` ya deriva las dos grafías del nombre a partir de `backends/`, así que los nombres prohibidos del núcleo crecen solos. Las rutas del worker (`/api/memory/save`…) sí hay que añadirlas a mano (CA-02).
- **A-4. P-11, incoherencia de la spec.** La tabla de preguntas abiertas aún dice «requiere OK del usuario», mientras que las decisiones confirmadas (punto 6) y la enmienda registran el OK, solo en loopback. Esta evaluación da P-11 por **resuelta**. Conviene que el dueño de la spec limpie la fila.
- **A-5. `capturar` que descarta sesiones (CA-09).** Sigue sin poder comprobarse: `episodic-sync.py` no existe todavía (kairos-memory F7, T-17..T-20 en `borrador`). **Supuesto:** admite un descarte con motivo propio sin tratarlo como error; si no, es un cambio del núcleo, fuera de alcance.
- **A-6. Revocación sin atribución y `--check` con cientos de entradas.** La Fase 6 de kairos-memory sigue abierta con dos Important de este tipo: G2 (`--check` no termina en 5 s con 200 entradas, porque la caché solo vive en el proceso) y G3 (un documento sin marca de publicación no se revoca nunca). Si kairos-memory los resuelve **dentro de `kairos.py`**, cada adaptador repite la solución. Si los resuelve en una pieza común, la reutiliza. **Supuesto:** cada adaptador la repite; está presupuestado en C-02 y C-05.
- **A-7. Contrato de terceros sin versionar.** claude-mem cambia rápido; la enmienda ancla las citas en `f8e3fb9` (v17.3.1). El upstream de Kwipu sigue en `9fee13a` (2026-10-22), comprobado de nuevo en solo lectura el 2026-12-10: ningún commit nuevo desde la spec.

---

## Datos necesarios para una evaluación completa

- [x] **Requerimientos** completos (spec aprobada y enmendada; quedan las ambigüedades A-1..A-7, ninguna bloquea la estimación)
- [x] **Alcance** de cada característica acotado (spec §Alcance, con lista «Fuera» explícita)
- [x] **Criterios de aceptación / éxito** por característica (CA-01..CA-29; 25 `[GWT]`)
- [x] **Restricciones** (constitución: solo stdlib, hooks sin red, redacción antes de salir, red opt-in local/privada; multi-runtime; núcleo intacto)
- [ ] **Dependencias externas** cumplidas solo en parte: kairos-memory tiene F1-F5 en `completado` (P-04 incluida en T-04), la F6 en revisión (intento 2, 3 Important) y F7-F9 en `borrador`
- [x] **Contexto técnico** disponible y leído en el repo: `mcp-client.py` (`http_request`), `backends/__init__.py`, `_delivery.py`, `backend-config.py`, `kairos.py` como implementación de referencia, `scripts/fixtures/adaptador_prueba.py` y el adaptador retirado en `v3.3.0`
- [x] **Tarifa/hora y supuestos de coste** confirmados (`.claude/rates.json`, verificado el 2026-10-20; ratio vigente de `CALIBRATION.md`)

---

## Supuestos económicos (ajustables)

**Coste = (horas × tarifa) + coste de tokens de IA.** Importes en **EUR**.

| Parámetro | Valor | Nota |
|-----------|-------|------|
| Tarifa de desarrollo | 50 €/h | `.claude/rates.json` (`tarifaHora`) |
| Modelo IA asumido | claude-opus-5-5 | `rates.json`. En kairos-memory implementa Codex y revisa Opus. Los tokens de Codex no tienen precio en `rates.json`, así que todo se presupuesta a tarifa de Opus como **cota superior** ⚠️ verificar |
| Precio input | 4,60 € / 1M tokens (escritura de caché, 5 USD) · lectura de caché 0,184 € (0,2 USD) | `rates.json`, verificado el 2026-10-20 con `rates-verify` (51 días); ⚠️ verificar antes de facturar |
| Precio output | 18,40 € / 1M tokens (20 USD) | Ídem |
| Tipo de cambio | 1 USD = 0,92 € | **Supuesto**, no dato verificado (`_nota_fx` de `rates.json`) |
| Margen de contingencia | 20 % | Sobre horas base (humanas e IA) |
| Supervisión | 25 % de las horas IA | `ratioSupervision` |
| Ratio tokens → hora | **716.990 tok/h** | Mediana vigente de `CALIBRATION.md` (8 muestras, sin cambios desde la primera evaluación); precedencia sobre el default |
| Reparto de facturables | 92 % entrada/escritura de caché · 8 % salida | Heredado de kairos-memory (misma familia de trabajo) |
| Lectura de caché | ≈ 12 × los facturables | Heredado de kairos-memory |
| Partida de corrección | **≈ 100 % de (implementar + revisión)** en código defensivo; **25 %** en prosa | Retros `auditoria-astra` (47 % del real en corrección) y `plugin-audit-2`; equivale a que la corrección sea ≈ 50 % del real |
| Revisión | **3 intentos por fase**, Lentes A y B siempre, Lente C en lo que toca red, ficheros o el token, Lente D en `--check`/`verify` con muchas entradas | kairos-memory confirma el patrón: F1, F4 y F5 cerraron en el intento 3, F2 y F3 en el 2, y F6 va por el 2 con 3 Important |

**Calibración aplicada (P2-bis).** `CALIBRATION.md` no ha cambiado desde la primera evaluación: el ratio sigue en 716.990 tok/h y no hay retros nuevas. El histórico dice que la IA se desvía hacia arriba por el bucle de revisión, no por escribir (`graphiti-memory`: implementar 6,6 h y cerrar la revisión 16 h; `training-data-services` +761 %). Por eso cada característica de código defensivo lleva una partida de corrección igual a implementar más revisar.

La evidencia nueva sale del ledger de kairos-memory, aunque no trae horas reales (`Real: —` en todas sus fases). Las fases cierran en 2-3 intentos, y la de publicación (F6, la más parecida a C-02 y C-05) abrió 8 Important en el intento 1: revocación fuera de la cola, entrada retirada con el sobre en cola, `rebuild` sin atribución, plazos de `verify` y `--check`. Es la misma clase de trabajo que la publicación de claude-mem, que además añade la deduplicación por contenido y la matriz de `DELETE`. Las horas humanas se conservan como referencia de valor (LES-007).

**Lo que NO se presupuesta (ya existe en el repo, entregado por kairos-memory):**

| Pieza | Estado real (2026-12-10) | Qué ahorra a estos adaptadores |
|---|---|---|
| `http_request` pública en `agent-kits/shared/mcp-client.py` (P-04) | T-04 `completado`, con `test_mcp_client_http.py` | Guardarraíl de host por lista blanca, sin redirecciones ni proxy, topes (256 KiB de cuerpo, 2 MiB de respuesta) y plazos (5 s de lectura, 40 s de escritura). Sustituye la red propia del adaptador retirado (≈ 450 de sus 1.804 líneas) |
| Cargador por `type` (`backends/__init__.py`) | Vigente | `claude-mem` → `claude_mem.py`, `kwipu` → `kwipu.py` sin tocar el núcleo |
| `_delivery.py` (colas por identidad, conciliación, `probar_acceso`, `pendiente` por antigüedad con umbral de 24 h, rechazo de credencial) | T-12, T-13 `completado` | El estado «escrito sin indexar» de Kwipu y el reenvío idempotente tras `incierto` ya tienen sitio en el motor |
| Router de lectura multi-backend (`knowledge-find.py`) | T-07 `completado` | `puede_leer`/`consultar` con respaldo local |
| `backend-config.py` (`campos_config`/`validar_config`) y paso guiado de `/setup` | T-10 `completado` | Validación sin red |
| `/doctor` por capacidades | T-11 `completado` | Filas con veredicto y remedio desde `health` |
| Adaptador de fixture MCP y `adaptador_prueba` (Markdown con manifiesto y diario) | T-08 `completado`; fixture del marco | Patrón de prueba y referencia de exportación |
| `kairos.py` (1.746 líneas) | F3-F5 cerradas, F6 en revisión | Implementación de referencia de todo el contrato: fichero de clave con ACL de Windows, salud por capacidad, lectura y entrega |
| `redactar_para` / `redactar_estructura_para` | T-01, T-02 `completado` | Redacción antes de hashear y encolar |

**Aún no existe (dependencia abierta, tampoco se presupuesta aquí):** `episodic-sync.py` y `capturar` (F7: T-17..T-20), la prueba de extensibilidad sin MCP (T-25, F8) y el barrido de nombres retirados (T-23, F8).

---

## Evaluación por característica

### C-01 — `claude-mem`: configuración, salud y lectura (+ worker falso)

- **Requisito origen**: spec §Decisiones (transporte, qué se lee, proyecto, credencial, host), §Configuración, §Flujo 1-4 y 6-7; CA-04, CA-13, CA-14, CA-15.
- **Descripción**: `backends/claude_mem.py` con `campos_config`/`validar_config` (proyecto que no sea ruta absoluta, puerto, host, `token_file` fuera del proyecto sin leer su contenido). `/setup` hace sugerencias sin red: puerto desde `CLAUDE_MEM_WORKER_PORT` o derivado (`37700 + uid % 100`; en Windows, SHA-256 de la carpeta de datos), y proyecto desde la raíz de Git. `health` da **cinco filas**: worker (`/api/health`, exento de token; 503 = degradado), credencial y proyecto (`/api/projects?includeCheckoutPaths=true`; 401 frente a 403; propuesta solo ante una coincidencia inequívoca), lectura, exclusión y escritura («no verificable sin escribir»). La lectura usa `GET /api/search` con `type=observations&format=json`, y el detalle va por `POST /api/observations/batch` en lotes ≤ 100 asociados por ID, filtrados por proyecto y tipo y partidos ante `response_too_large` (A-2). Incluye el worker falso de lectura y diagnóstico.
- **Complejidad**: Media-Alta (token que no puede filtrarse; asociación por ID con filas omitidas o ajenas; derivación del puerto en Windows).
- **Esfuerzo**: 15 h humanas base (18,0 h con margen) · IA 7,6 h base (2,6 implementar · 1,2 revisión · 3,8 corrección) → **9,1 h** con margen (+ 2,3 h supervisión) · confianza Media. Antes: 12 h · 6,0 h base. Sube por la enmienda E-05/E-06 y baja algo por `kairos.py` como referencia (fichero de clave con ACL, filas de `/doctor`, lectura con respaldo).
- **Previsión IA**: 6,02 M in / 523 k out tok (+ ≈ 78 M de lectura de caché) · 52 €
- **Coste**: (18,0 h × 50 €/h) + tokens = **952 €**
- **Impacto / áreas afectadas**: `skills/knowledge-services/backends/claude_mem.py` y `backends/claude_mem_assets/` (nuevos), `scripts/fixtures/claude_mem_worker/` (nuevo), tests nuevos en `skills/knowledge-services/scripts/`.
- **Dependencias y prerequisitos**: ninguna abierta en kairos-memory (T-04, T-07, T-10, T-11, T-01 y T-02 cerrados).
- **Riesgos**: fuga del token por excepción, `repr` o log (CA-15, Lente C); `/doctor` dentro de su tope con tres llamadas al worker; proponer un proyecto con dos candidatos (CA-14 exige no proponer ninguno).
- **Incógnitas / preguntas abiertas**: ninguna propia; A-2 se resuelve en el diseño de la tarea.

### C-02 — `claude-mem`: publicación de `approved/`

- **Requisito origen**: spec §Decisiones (qué se escribe, identidad, exclusión y `cwd`, idempotencia, versiones, redacción, tamaño), §Flujo 8-9 y 11, §Manejo de errores; CA-06, CA-07, CA-08, CA-11, CA-12 (parte claude-mem), CA-26, CA-27, CA-28, CA-29.
- **Descripción**: `enviar`/`estado_remoto` para `_delivery.py`. Cada nota lleva un título con identidad (`<título> · <knowledge_id> v<n>`), `text` redactado, `project` siempre y `cwd` **solo en loopback** (P-11). La huella `metadata.sourceFingerprint` va sin `Idempotency-Key` ni `platformSource`. Un HTTP 200 con `skipped: true`, o sin `success: true` e `id`, cuenta como no guardado, y `project_excluded` como `configuracion`. Una versión nueva primero guarda y comprueba `idNuevo ≠ idAnterior`, la propiedad en el mapa de **este destino** (`base_url` + `project`) y la unicidad del ID; si algo no cuadra, va a conciliación. Solo después hace `DELETE`, con la revocación registrada en el mismo paso que confirma el alta (CA-28). Matriz de `DELETE`: 400 permanente, 401/403 `configuracion` con remedios distintos, 404 completo solo con el ID en el mapa, 503 transitorio sin dead-letter (CA-27). `--check` coteja por lote y no reenvía nunca (CA-29); `--rebuild` reconstruye el mapa reenviando. Topes: `max_texto` tras redactar y el cuerpo dentro del límite de `http_request` (A-1). El worker falso deduplica por huella **y** por contenido e incluye exclusión por `cwd`, proyecto por defecto `claude-mem`, códigos programables por ID, 413, reinicio, concurrencia y corte tras commit.
- **Complejidad**: Alta (estado durable entre alta y borrado, deduplicación por contenido que puede devolver el ID vigente, orden de operaciones y reenvío byte a byte tras `incierto`).
- **Esfuerzo**: 24 h humanas base (28,8 h) · IA 10,8 h base (3,6 · 1,8 · 5,4) → **13,0 h** (+ 3,2 h supervisión) · confianza Media-Baja. Antes: 16 h · 7,4 h base. Es la característica que más crece (+3,4 h IA base): E-02, E-03, E-04, E-07, E-08 y cuatro criterios nuevos, más la clase de defectos que destapó la F6 de kairos-memory (revocar por la cola, entrada retirada con el sobre en cola, atribución antes de revocar, `--check` en plazo con cientos de entradas). Ya no hace falta leer `deleteSyncedContent` (−0,3 h).
- **Previsión IA**: 8,55 M in / 743 k out tok (+ ≈ 112 M de lectura de caché) · 74 €
- **Coste**: (28,8 h × 50 €/h) + tokens = **1.514 €**
- **Impacto / áreas afectadas**: `backends/claude_mem.py`, `backends/claude_mem_assets/` (mapa de errores y remedios), worker falso, tests de publicación, revocación y `--check`.
- **Dependencias y prerequisitos**: C-01; `_delivery.py` (cerrado). Conviene esperar al cierre de la F6 de kairos-memory para heredar la solución de G2/G3 (A-6).
- **Riesgos**: borrar la nota vigente si la deduplicación por contenido devuelve el mismo ID (la mitiga la comprobación de identidad; CA-08 la prueba); dos notas vivas tras una caída entre alta y borrado (CA-28); el `--check` se pasa del plazo con muchas entradas (G2 de kairos-memory); `cwd` enviado a un host remoto (fuga de una ruta del equipo, Lente C).
- **Incógnitas / preguntas abiertas**: A-1 (tope del cuerpo) y A-6 (dónde vive la solución de G2/G3).

### C-03 — `claude-mem`: hitos opcionales y descarte de sesiones

- **Requisito origen**: spec §Decisiones (journal nunca, hitos opcionales), §Flujo 12; CA-09, CA-10.
- **Descripción**: `capturar` descarta los resúmenes de sesión con el motivo «las captura claude-mem». Solo con `config.hitos: true` guarda cada hito como nota con huella y título por ocurrencia (`<hito> · <T-XX> #<n>`), para que dos ocurrencias o dos hitos con el mismo texto no se unan por contenido.
- **Complejidad**: Media.
- **Esfuerzo**: 5,5 h humanas base (6,6 h) · IA 2,8 h base (0,9 · 0,5 · 1,4) → **3,4 h** (+ 0,8 h supervisión) · confianza Media-Baja (baja desde Media porque su base, F7, aún no existe).
- **Previsión IA**: 2,22 M in / 193 k out tok (+ ≈ 29 M de lectura de caché) · 19 €
- **Coste**: (6,6 h × 50 €/h) + tokens = **349 €**
- **Impacto / áreas afectadas**: `backends/claude_mem.py` (`capturar`), tests episódicos.
- **Dependencias y prerequisitos**: C-02; kairos-memory **F7 (T-17..T-20) sin empezar**: `episodic-sync.py` no existe en el repo.
- **Riesgos**: que `episodic-sync.py` trate el descarte como error o como pendiente eterno (A-5, cambio del núcleo fuera de alcance); que el contrato de `capturar` cambie al implementarse la F7.
- **Incógnitas / preguntas abiertas**: P-09 (si el usuario quiere los hitos; por defecto apagados, así que el valor es bajo y la característica puede diferirse).

### C-04 — `kwipu`: configuración, salud y lectura vinculada (+ bridge falso)

- **Requisito origen**: spec §Decisiones Kwipu (base, transporte, `type`, reindexado, `projects.yaml`, actualizaciones), §Configuración, §Flujo 5 y 7; CA-05, CA-18, CA-19.
- **Descripción**: `backends/kwipu.py` con `campos_config`/`validar_config`. La contención de `export_dir` exige que no sea la raíz ni un ancestro de ella, que no esté dentro de `docs/knowledge/` ni la contenga, y que no use `..` ni enlaces; nunca crea la carpeta. `health` da filas por capacidad: bridge (mapa de `/health` de v3.3.0), carpeta escribible, indexado al día y lectura, más el bloque de `projects.yaml` para pegar a mano. La lectura solo llama a `POST /query` si el snapshot vincula todos los chunks con lo aprobado, antes y después. La red va por `http_request`; de `v3.3.0` se recuperan la interfaz y los casos de test, no la red propia. El bridge falso sirve `/health`, `/graph/snapshot` (con indexado diferido) y `/query`.
- **Complejidad**: Alta (contención de rutas en Windows y Linux: enlaces, unidades, mayúsculas; regla de vinculación del snapshot).
- **Esfuerzo**: 13 h humanas base (15,6 h) · IA 6,0 h base (2,0 · 1,0 · 3,0) → **7,2 h** (+ 1,8 h supervisión) · confianza Media. Antes: 14 h · 6,4 h base. Baja algo porque `http_request` ya existe (y sustituye ≈ 450 líneas de red del código retirado) y por la referencia de `kairos.py`; la enmienda no toca Kwipu.
- **Previsión IA**: 4,75 M in / 413 k out tok (+ ≈ 62 M de lectura de caché) · 41 €
- **Coste**: (15,6 h × 50 €/h) + tokens = **821 €**
- **Impacto / áreas afectadas**: `backends/kwipu.py` y `backends/kwipu_assets/` (nuevos), `scripts/fixtures/kwipu_bridge/` (nuevo). Se leen de `v3.3.0` en solo lectura `markdown_export.py` (1.804 líneas), `test_backend_markdown_export.py` (1.184) y `references/kwipu-adapter.md` (479), todos comprobados en el tag.
- **Dependencias y prerequisitos**: ninguna abierta en kairos-memory.
- **Riesgos**: copiar a ciegas los casos de red del código retirado, que seguía hasta 5 redirecciones, contra una capa que no sigue ninguna (tests contradictorios); la contención de `export_dir` es seguridad de rutas, la familia que más intentos de revisión ha costado; el snapshot de más de 2 MiB lo corta `http_request` (coincide con el tope de v3.3.0).
- **Incógnitas / preguntas abiertas**: P-05 (fuera de alcance). El upstream sigue en `9fee13a`, comprobado el 2026-12-10.

### C-05 — `kwipu`: exportación y publicación

- **Requisito origen**: spec §«Qué gana Kwipu» (escritura, redacción), §Flujo 10-11; CA-16, CA-17, CA-12 (parte kwipu).
- **Descripción**: `enviar` hace la escritura atómica de `<knowledge_id>.md` (frontmatter de v3.3.0, hash sobre el texto ya redactado) y de `manifest.json` con el diario de publicación. Una segunda ejecución no reescribe nada, y un fallo a mitad se completa en la siguiente. `estado_remoto` = `fm.hash` del snapshot, con «escrito sin indexar» como `pendiente`, que el motor ya avisa por antigüedad. La revocación solo borra ficheros del manifiesto propio. `--check` nombra el reindexado sin ejecutarlo y debe terminar en plazo.
- **Complejidad**: Alta (atomicidad y reintentos ante ficheros bloqueados en Windows; diario recuperable).
- **Esfuerzo**: 15 h humanas base (18,0 h) · IA 7,0 h base (2,3 · 1,2 · 3,5) → **8,4 h** (+ 2,1 h supervisión) · confianza Media-Baja. Antes: 16 h · 7,4 h base. Baja algo porque el motor ya tiene `pendiente` por antigüedad y `adaptador_prueba` es la referencia de Markdown con manifiesto y diario. No baja más porque la F6 de kairos-memory muestra que el `--check` en plazo y la atribución antes de revocar cuestan rondas (A-6).
- **Previsión IA**: 5,54 M in / 482 k out tok (+ ≈ 72 M de lectura de caché) · 48 €
- **Coste**: (18,0 h × 50 €/h) + tokens = **948 €**
- **Impacto / áreas afectadas**: `backends/kwipu.py`, bridge falso, tests de exportación y de diario.
- **Dependencias y prerequisitos**: C-04; `_delivery.py` y `redactar_para` (cerrados).
- **Riesgos**: `os.replace` sobre un fichero abierto por el indexador en Windows; que un manifiesto corrupto lleve a borrar ficheros ajenos; que un `pendiente` de días se escale a dead-letter (el umbral de 24 h del motor solo avisa: hay que probarlo con el falso).
- **Incógnitas / preguntas abiertas**: P-06 (si el vigilante incremental indexa solo, el remedio de CA-17 pasa a «espera al vigilante»; ≈ 0,3 h de lectura dirigida dentro de implementar).

### C-06 — Transversal: errores, convivencia, núcleo intacto, red y arneses

- **Requisito origen**: spec §Manejo de errores, §Pruebas; CA-01, CA-02, CA-03, CA-20, CA-21, CA-22, CA-25.
- **Descripción**: la matriz de errores de CA-20 contra los dos falsos (conexión rechazada, 5xx, no JSON, por encima del tope, 302) se ejercita en `/doctor`, lectura y publicación. CA-21 activa a la vez `kairos` (el adaptador real, con su falso MCP), `claude-mem` y `kwipu`. CA-01 usa un socket espía y comprueba que no se crea `export_dir` ni ningún estado. CA-02/CA-03 añaden las rutas de cada servicio a los nombres prohibidos (los nombres de `type` ya los deriva el test, A-3) y comprueban el diff contra la lista cerrada. CA-22 sin red real. Arneses `tests/integration/claude-mem-it.py` y `kwipu-it.py` con la salida de `kairos-it.py`, y su test de CI contra el falso.
- **Complejidad**: Media-Alta.
- **Esfuerzo**: 12 h humanas base (14,4 h) · IA 5,0 h base (1,7 · 0,8 · 2,5) → **6,0 h** (+ 1,5 h supervisión) · confianza Media. Antes: 5,2 h base. Baja un poco porque el test de núcleo ya deriva los nombres y `kairos-it.py` existe como patrón.
- **Previsión IA**: 3,96 M in / 344 k out tok (+ ≈ 52 M de lectura de caché) · 34 €
- **Coste**: (14,4 h × 50 €/h) + tokens = **754 €**
- **Impacto / áreas afectadas**: `tests/integration/` (dos arneses nuevos), `skills/knowledge-services/scripts/test_nucleo_sin_backend_concreto.py` (solo su lista de rutas prohibidas; es un test, no una pieza del núcleo), tests nuevos de convivencia y egress.
- **Dependencias y prerequisitos**: C-01..C-05; kairos-memory T-25 (patrón «sin MCP» de punta a punta, en `borrador`).
- **Riesgos**: que ampliar la lista de nombres prohibidos choque con el barrido CA-17 de kairos-memory si se integra antes de su T-23 (P-10); falsos que no reproduzcan el comportamiento real (lo corrige C-08).
- **Incógnitas / preguntas abiertas**: ninguna propia.

### C-07 — Documentación, interop, CHANGELOG y barridos

- **Requisito origen**: spec §Alcance (Documentación); CA-23, CA-24.
- **Descripción**: `references/` (activar claude-mem y Kwipu, incluidos `cwd`, exclusiones, puerto sugerido e identidad de publicación), tabla de adaptadores incluidos en `backends/README.md`, `SKILL.md` (con su tope de 200 líneas y la `description` ≤ 1.024 caracteres), CHANGELOG EN/ES, `interop/` regenerado, barrido de rutas absolutas y datos personales, y suite completa en Windows y en `python:3.11-slim`. Incluye revalidar el plan contra `master` al abrir (lección de `project-specialization`: +0,5 h).
- **Complejidad**: Baja.
- **Esfuerzo**: 6,5 h humanas base (7,8 h) · IA 2,2 h base (1,3 · 0,4 · 0,5) → **2,6 h** (+ 0,7 h supervisión) · confianza Media. Antes: 2,0 h base; la guía de claude-mem crece con la enmienda.
- **Previsión IA**: 1,74 M in / 151 k out tok (+ ≈ 23 M de lectura de caché) · 15 €
- **Coste**: (7,8 h × 50 €/h) + tokens = **405 €**
- **Impacto / áreas afectadas**: `skills/knowledge-services/SKILL.md`, `references/`, `backends/README.md`, `CHANGELOG.md`, `CHANGELOG.es.md`, `interop/**`.
- **Dependencias y prerequisitos**: C-01..C-06.
- **Riesgos**: afirmaciones sobre el comportamiento del tercero sin contrastar con su fuente (lección de `user-handbooks`); cada afirmación de la guía cita el código de claude-mem (`f8e3fb9`) o de Kwipu (`9fee13a`).
- **Incógnitas / preguntas abiertas**: ninguna.

### C-08 — Integración real (cuando el usuario levante cada servicio)

- **Requisito origen**: CA-25 (resultado real), decisión confirmada 5 (P-01: upstream `benmaster82/Kwipu`), P-06.
- **Descripción**: ejecutar `claude-mem-it.py` contra el worker real y `kwipu-it.py` contra el upstream que levante el usuario, y dejar el resultado en `testing/` sin tokens. La prueba confirma lo que solo se ha visto por lectura de código: deduplicación por contenido, `skipped` con 200, códigos de `DELETE`, puerto en Windows y vigilante de Kwipu. Es por servicio e independiente: uno puede cerrarse sin el otro.
- **Complejidad**: Media (depende de terceros en el cuándo).
- **Esfuerzo**: 6 h humanas base (7,2 h) · IA 1,6 h base (0,8 · 0,3 · 0,5) → **1,9 h** (+ 0,5 h supervisión) · confianza Baja. Sin cambios: la enmienda añade comprobaciones, pero también resuelve por código P-02, P-07 y P-08, que eran las sorpresas probables.
- **Previsión IA**: 1,27 M in / 110 k out tok (+ ≈ 17 M de lectura de caché) · 11 €
- **Coste**: (7,2 h × 50 €/h) + tokens = **371 €**
- **Impacto / áreas afectadas**: `docs/roadmap/2026-12-09-memoria-adaptadores/testing/`; ajustes acotados en los adaptadores y sus `_assets` si la realidad difiere del falso.
- **Dependencias y prerequisitos**: C-06; el usuario levanta claude-mem y el upstream de Kwipu (instalar, arrancar y reindexar es suyo y queda fuera del alcance del plugin).
- **Riesgos**: diferencias reales que obliguen a rehacer parte del adaptador (no presupuestado más allá de la corrección de C-08); si un servicio no está disponible al cierre, se declara pendiente sin bloquear el cierre técnico. **No incluye** el tiempo del usuario para instalar y levantar cada servicio.
- **Incógnitas / preguntas abiertas**: fecha en que el usuario levante cada servicio.

---

## Comparativa

| # | Característica | Complejidad | Horas (humanas · IA, con margen) | Coste € | Tokens (facturables) | Prioridad | Confianza |
|---|---------------|-------------|-------|---------|--------|-----------|-----------|
| C-01 | `claude-mem`: configuración, salud y lectura | Media-Alta | 18,0 h · 9,1 h | 952 € | 6,54 M | Alta | Media |
| C-02 | `claude-mem`: publicación | Alta | 28,8 h · 13,0 h | 1.514 € | 9,29 M | Alta | Media-Baja |
| C-03 | `claude-mem`: hitos opcionales | Media | 6,6 h · 3,4 h | 349 € | 2,41 M | Baja | Media-Baja |
| C-04 | `kwipu`: configuración, salud y lectura vinculada | Alta | 15,6 h · 7,2 h | 821 € | 5,16 M | Media | Media |
| C-05 | `kwipu`: exportación y publicación | Alta | 18,0 h · 8,4 h | 948 € | 6,02 M | Media | Media-Baja |
| C-06 | Transversal: errores, convivencia, núcleo, arneses | Media-Alta | 14,4 h · 6,0 h | 754 € | 4,30 M | Alta | Media |
| C-07 | Documentación, interop, barridos | Baja | 7,8 h · 2,6 h | 405 € | 1,89 M | Alta | Media |
| C-08 | Integración real | Media | 7,2 h · 1,9 h | 371 € | 1,38 M | Media | Baja |
| | **Total** | | **116,4 h · 51,6 h** | **6.114 €** (+ proceso ≈ 5 €) | **37,0 M** | | |

Por adaptador: **claude-mem** (C-01..C-03) suma 53,4 h humanas, 25,4 h IA y ≈ 2.815 € (antes 19,2 h IA); **kwipu** (C-04, C-05), 33,6 h humanas, 15,6 h IA y ≈ 1.769 € (antes 16,6 h IA); lo común (C-06..C-08), 29,4 h humanas, 10,6 h IA y ≈ 1.530 €. Los dos adaptadores son separables: si uno no se quiere ya, lo común baja en proporción (≈ 40 %).

**Antes y ahora (IA base, sin margen):**

| Característica | 2026-12-09 | 2026-12-10 | Diferencia | Motivo principal |
|---|---|---|---|---|
| C-01 | 6,0 h | 7,6 h | +1,6 h | Lectura por índice y lote, sugerencias de `/setup`, cinco filas de `/doctor` (E-05, E-06) |
| C-02 | 7,4 h | 10,8 h | +3,4 h | Identidad, `cwd`, matriz de `DELETE`, revocación persistente, `--check` sin reenvío, falso con deduplicación por contenido (E-02..E-04, E-07, E-08, CA-26..CA-29) |
| C-03 | 2,6 h | 2,8 h | +0,2 h | Título y huella por ocurrencia frente a la deduplicación por contenido (CA-10) |
| C-04 | 6,4 h | 6,0 h | −0,4 h | `http_request` y `kairos.py` ya existen |
| C-05 | 7,4 h | 7,0 h | −0,4 h | `pendiente` por antigüedad ya está en el motor |
| C-06 | 5,2 h | 5,0 h | −0,2 h | El test de núcleo ya deriva los nombres |
| C-07 | 2,0 h | 2,2 h | +0,2 h | Guía de claude-mem más larga |
| C-08 | 1,6 h | 1,6 h | 0 | — |
| **Total** | **38,6 h** | **43,0 h** | **+4,4 h** | Con margen: 46,3 h → 51,6 h (+5,3 h) |

Ya no aplica la escalada de P-04 (+8 h IA base si la capa HTTP no era pública): T-04 la entregó.

---

## Presupuesto total

| Concepto | Cálculo | Importe |
|----------|---------|---------|
| Desarrollo (humano equivalente, base) | 97 h × 50 €/h | 4.850 € |
| Margen de contingencia | +20 % sobre desarrollo base | 970 € |
| Tokens IA (input) | 34,04 M tok × 4,60 €/M | 157 € |
| Tokens IA (output) | 2,96 M tok × 18,40 €/M | 54 € |
| Tokens IA (lectura de caché) | ≈ 444 M tok × 0,184 €/M | 82 € |
| Coste de proceso (LES-008) | spec 0,84 € + enmienda 0,93 € + evaluación original 1,94 € + esta revisión 1,57 € (medidos; bloque `generacion:` y changelog) | ≈ 5 € |
| **Total estimado (con margen)** | | **≈ 6.118 €** |

**Lectura correcta (LES-007).** Los 5.820 € de desarrollo son la referencia de horas humanas equivalentes; la ejecución es íntegra por agentes. El desembolso previsto del ciclo agéntico es **≈ 943 €**: tokens (293 €), proceso (≈ 5 €) y supervisión (12,9 h × 50 € = 645 €). Si implementa Codex, como en kairos-memory, la parte de tokens de implementación tiene otro precio (no está en `rates.json`; ⚠️ verificar). Los 293 € son una cota a tarifa de Opus.

**Método de tokens.** Horas IA con margen × 716.990 tok/h, repartidas 92/8 entre entrada y salida; la lectura de caché se estima en ×12 de los facturables, como en kairos-memory. Es una cota razonable, no una medida: las últimas retros con ventanas abiertas durante esperas inflaron los tokens medidos.

---

## Productividad IA (humano vs. IA)

| KPI | Valor |
|-----|-------|
| Horas humanas estimadas | 116,4 h (97 h base) |
| Horas IA (ejecución) | 51,6 h (43,0 h base) |
| Supervisión humana | 12,9 h |
| **Horas totales (IA + supervisión)** | **64,5 h** |
| Horas ahorradas | 51,9 h |
| **Ahorro** | **44,6 %** |
| **Multiplicador de productividad** | **×1,80** |
| FTE equivalentes *(opcional)* | 0,32 |

> Horas mostradas **con el margen de contingencia (+20 %)** ya aplicado sobre las horas base (humanas e IA). El multiplicador es bajo a propósito: en adaptadores de red con estado durable y secretos, la revisión y la corrección cuestan tanto como implementar (`graphiti-memory`, `auditoria-astra`, y ahora la F6 de kairos-memory). Las horas IA son una estimación aproximada; las horas humanas, un supuesto sin muestra real en este repo.

---

## Recomendación

- **Veredicto**: **go condicionado**. Estado de las condiciones de la primera evaluación y de las que se añaden:
  1. ~~P-04 en T-04 de kairos-memory~~ **Cumplida**: T-04 está en `completado` con el criterio P-04 marcado, y `test_mcp_client_http.py` la cubre.
  2. **Cierre de las fases de kairos-memory de las que depende.** Ya están en `completado` F1 (T-01, T-02), F2 (T-03..T-05), F4 (T-10, T-11) y F5 (T-12, T-13). **Faltan** F7 (T-17..T-20: `episodic-sync.py` y `capturar`, en `borrador`) y T-25 de F8 (prueba sin MCP, en `borrador`). Solo C-03 depende directamente de F7, y C-06 de T-25.
  3. **Recomendado: cerrar antes la F6 de kairos-memory.** No es una dependencia de la spec, pero sus Important abiertos G2 (`--check` en plazo) y G3 (adopción de lo no atribuido) son los mismos problemas que tendrán C-02 y C-05 (A-6). Heredar la solución ahorra rondas de revisión.
  4. **P-10: integrar después de que kairos-memory cierre del todo** (T-23 con su barrido CA-17). Esta rama sale de `master` con kairos-memory ya fusionada; nunca de `feat/kairos-memory` a medias.
  5. **Al planificar, ajustar la spec por las ambigüedades A-1, A-3 y A-4**: el tope del cuerpo es el de `http_request`, el fichero se llama `claude_mem.py` y P-11 está resuelta. Son correcciones de redacción, no de alcance.
  6. Al abrir, **revalidar el plan contra `master`** (incluido en C-07).
  7. La **integración real (C-08) no bloquea el cierre técnico**: se hace cuando el usuario levante cada servicio; si no está, queda declarada pendiente con lo verificado solo contra el falso.
- **Quick wins** (bajo coste, alto valor): C-01 (lectura de claude-mem: valor sin escribir nada en el tercero y sin ninguna dependencia abierta) y C-07.
- **Costosas / a valorar**: C-02 y C-05 (publicación con estado durable: el 41 % de las horas IA). C-03 (hitos) aporta poco si el usuario no los activa (P-09) y es la única que espera a la F7: **diferible**.
- **Orden sugerido**: C-01 → C-02 → C-04 → C-05 → C-06 → C-07 → C-03 → C-08 (C-08 por servicio, cuando esté levantado). Respecto a la primera evaluación, C-03 pasa al final porque es lo único que depende de la F7 sin empezar; si la F7 no ha cerrado, se cierra la iniciativa sin hitos y C-03 queda como seguimiento. Cada adaptador cierra la lectura antes que la escritura, como kairos-memory.
- **Fuera de alcance recomendado**: lo que ya lista la spec (MCP de ambos, journal hacia claude-mem, `projects.yaml`, reindexado, Cloud Sync, migración entre memorias). Recuperar `kwipu-project-add.py` (674 líneas que escribían en el stack del usuario) sigue fuera: se decide aparte.

---

## Riesgos transversales

| Riesgo | Probabilidad | Impacto | Mitigación |
|--------|-------------|---------|------------|
| Bucle de revisión mayor de lo presupuestado (histórico +53 % a +761 % en IA; la F6 de kairos-memory abrió 8 Important en el intento 1) | Alta | Alto | Partida de corrección del 100 % sobre implementar más revisar en código defensivo; 3 intentos por fase; 0 Critical/Important cierra la fase y los Minor van a deuda |
| Borrar la nota vigente de claude-mem por la deduplicación por contenido, o dejar dos vivas tras una caída | Media | Alto | Comprobación de identidad y propiedad antes de `DELETE`; revocación registrada al confirmar el alta; CA-08, CA-27 y CA-28 contra un falso que deduplica por contenido y corta tras el commit |
| Los primeros consumidores reales del núcleo fuera de Kairos descubren un hueco (descarte de sesiones en `capturar`, tope de 256 KiB, respuesta de 2 MiB, remedio propio del 401) | Media | Medio | El `pendiente` por antigüedad y el reenvío idempotente ya están en el motor. Lo que falte se para y se devuelve a kairos-memory o a otra spec (la spec lo exige) |
| Dependencia de la F7 y de T-25 de kairos-memory, sin empezar | Alta | Medio | C-03 al final y diferible; el resto no espera a F7. C-06 usa T-25 como patrón, pero puede apoyarse en `kairos-it.py` |
| Fuga del token de claude-mem, de contenido `<private>` o de la ruta del checkout (`cwd`) hacia un host remoto | Baja | Alto | Lente C obligatoria en C-01, C-02, C-03 y C-05; CA-12, CA-15 y CA-26 con búsqueda literal en salida, logs, cola y estado |
| `--check` y `verify` fuera de plazo con cientos de entradas (G2 abierto en kairos-memory) | Media | Medio | Lente D en C-02 y C-05; heredar la solución de G2 si cierra antes la F6 (condición 3) |
| Contención de `export_dir` y escrituras atómicas en Windows | Media | Medio | Recuperar como RED los casos de `v3.3.0`; suite en Windows y en `python:3.11-slim` antes de revisión |
| Contrato de terceros cambia o difiere del falso (claude-mem evoluciona rápido; Kwipu sin API de ingesta) | Media | Medio | Citas ancladas en `f8e3fb9` y `9fee13a` (este último sin cambios a 2026-12-10); reglas en `_assets` (dato, no código); C-08 por servicio |
| La espera a kairos-memory envejece la spec y el plan | Media | Medio | Revalidar el plan contra `master` al abrir (C-07). La espera es más corta que en la primera evaluación: la mitad de kairos-memory está cerrada |
| Choque con el barrido CA-17 de kairos-memory (P-10) | Baja | Medio | Condición 4: integrar después de su T-23 |

---

## Siguiente paso

Para **ejecutar** lo aprobado, genera el plan detallado con el agente **`planner`** (en esta misma carpeta, `improvement-plan.md` + `tasks.md`). Se proponen para planificar **C-01..C-08** en el orden sugerido, con C-03 diferible si la F7 de kairos-memory no ha cerrado o si el usuario no quiere los hitos. El plan puede escribirse ya, pero no debe arrancar la implementación hasta que se cumpla la condición 2 (y, recomendado, la 3). El `planner` heredará las horas y costes de esta evaluación por característica, mantendrá la partida de corrección por fase, recogerá A-1, A-3 y A-4 en los criterios y actualizará la fila **Plan** de esta evaluación y el campo `plan:` de la spec al crear el plan.

---

## Changelog

| Fecha | Cambio | Autor |
|-------|--------|-------|
| 2026-12-09 | Creación de la evaluación: 8 características, go condicionado (P-04 en T-04, cierre de las fases dependientes de kairos-memory, P-10). Coste de proceso medido: 1,94 €, 0,24 h IA, 14m (ventana `win-438dee4b…`) | evaluator |
| 2026-12-10 | Revisión por la enmienda de la spec (E-01..E-10, P-11 resuelta, CA-26..CA-29) y por el avance real de kairos-memory (F1-F5 cerradas, P-04 cumplida, F6 en revisión, F7-F9 pendientes). IA con margen 46,3 h → 51,6 h; humanas 104,4 h → 116,4 h; coste de referencia ≈ 5.486 € → ≈ 6.118 €. Ambigüedades nuevas A-1..A-7. C-03 pasa al final y queda diferible. Upstream de Kwipu comprobado: sigue en `9fee13a`. El bloque `generacion:` pasa a medir esta revisión: 1,57 €, 0,18 h IA, 11m (ventana `win-bb5f3bf2…`) | evaluator |
| 2026-12-10 | **Go del usuario** («go a memoria-adaptadores»), con las condiciones del veredicto: el plan y la implementación empiezan después de cerrar la Fase 6 de kairos-memory y su T-25; C-03 (hitos) espera a su F7. |
