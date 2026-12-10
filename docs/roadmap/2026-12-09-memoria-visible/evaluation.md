---
generacion:
  inicio: 2026-12-09T16:16:02Z
  fin: 2026-12-09T16:24:07Z
  fuente: medido
  fuente_id: src-d2ceb5c719af848b4c213bb2d521d0f003976923acb613d7512912ccbeb6a09e
  ventana_id: win-9a3813d9083f474fbe342be46846e9d4
  revision_medicion: 1
  medicion_persistida: true
  tokens_reales: { entrada: 40, salida: 38766, cache_creacion: 84934, cache_lectura: 2110438 }
  eur: 1.49
  horas_ia: 0.17
  duracion: 10m
  ratio_usado: 716989.5
---

# 2026-12-09-memoria-visible

> Evaluación de la memoria visible (frescura y procedencia en la consola, del índice al detalle, medición de la consola, consulta y contexto por fichero, procedencia en el arranque) y del piloto A/B del hook por fichero en este repo. Sirve para la puerta go/no-go del usuario y para fijar el orden respecto a `kairos-memory` y `memoria-adaptadores`.

| | |
|---|---|
| **Fecha** | 2026-12-09 |
| **Estado** | en-revision |
| **Prioridad global** | Media |
| **Solicitante** | Usuario (dueño del plugin) |
| **Spec** | [`spec.md`](spec.md) (`aprobada`, 22 criterios; hermana de [`memoria-adaptadores`](../2026-12-09-memoria-adaptadores/spec.md); comparte `knowledge-find.py` con [`kairos-memory`](../2026-11-26-kairos-memory/spec.md)) |
| **Plan** | [`improvement-plan.md`](improvement-plan.md) + [`tasks.md`](tasks.md) (plan conjunto con `consola-ux`) |
| **Características evaluadas** | 8 |

---

## Cuadro de mando

| Métrica | Total estimado | Confianza |
|--------|----------------|-----------|
| Esfuerzo humano equivalente | **147,6 h** (123 h base +20 %) | Baja (las horas humanas nunca se han validado en este repo: aprendizaje 2 de `CALIBRATION.md`) |
| Tiempo IA (ejecución) | **52,9 h** (44,1 h base +20 %: 16,5 h implementar · 6,6 h revisión · 15,95 h corrección · 5,0 h ejecuciones del A/B) (+ 13,2 h supervisión) | Media-Baja (histórico: la IA se desvía por el bucle de revisión, +9 % a +761 %) |
| Coste de referencia (humano equivalente + tokens + proceso) | **≈ 7.683 €** | Media (dominado por tarifa × horas humanas, que es un supuesto) |
| Coste previsto del ciclo agéntico (tokens + proceso + supervisión) | **≈ 964 €** (tokens ≈ 300 €, de ellos ≈ 255 € de Codex a precio de referencia ⚠️ verificar) | Baja |
| Tokens IA | **≈ 37,9 M facturables** (in 34,9 M / out 3,0 M) + ≈ 455 M de lectura de caché | Baja |
| Multiplicador productividad | **×2,23** | — |
| Características | **8** | — |

---

## Resumen ejecutivo

La spec aprobada pide hacer visible la memoria que ya existe: la consola muestra de cuándo y de dónde es cada dato (E1), se va del acierto al detalle curado con su versión vigente y las sesiones que lo citan (E2), se mide si el sondeo basta antes de hablar de SSE (E3a), el brief y un hook opt-in reciben lo aprobado que declara el fichero en `fuentes:` (E4a, E4b, E4c) y el bloque de arranque dice el origen y la fecha (E5). El usuario añade un **piloto en este repo**: el hook se enciende aquí al implementarlo y se mide con `outcome-evals` (defectos que llegan a revisión, intentos por fase, tokens) con y sin él, para decidir con datos si cambia su valor por defecto. Se estima en **123 h humanas base (147,6 h con margen)** y **52,9 h de IA con margen**: el 36 % es corrección de revisión, concentrada en el hook multi-runtime y en la consulta por fichero. Veredicto: **go condicionado**. Consola y medición pueden empezar ya desde `master`. Lo que toca `knowledge-find.py` espera a que kairos-memory cierre su T-07. El hook espera a resolver P-07, porque si Codex no admite contexto antes de la herramienta, el piloto no llegaría al agente que implementa.

---

## Requerimientos recibidos

| ID | Característica | Requisito origen (ref.) | ¿Claro? |
|----|---------------|-------------------------|---------|
| C-01 | E1 — Frescura y procedencia en la vista Memoria de la consola | §Decisiones E1, §Flujo consola 1-2, §Manejo de errores (parcial, refresco fallido); CA-01..CA-04 | Claro |
| C-02 | E2 — Del índice al detalle: versión vigente, curador, sesiones que citan el ID | §Decisiones E2, «Fuente única de vigente», «Sesiones relacionadas», §Flujo consola 3-4; CA-05..CA-08 | Claro. Falta decidir si `detail` es operación nueva o amplía `show` (lo deja a `architect`/`planner`) |
| C-03 | E3a — Medición de latencia y carga de la consola, y decisión sobre E3b | §Decisiones E3a/E3b, §Flujo medición; CA-09, CA-10 | Claro en el método. El umbral (P-01) está mal planteado para la vista Memoria (ver abajo) |
| C-04 | E4a + E4b — `knowledge-find.py --fichero` y memoria por `Archivos` en el brief | §Decisiones E4a/E4b, «Qué entra en el contexto por fichero», «Núcleo sin backends»; CA-11, CA-12 | Claro; P-05 (directorio) con recomendación propia |
| C-05 | E5 — Origen y fecha en el bloque de memoria de `SessionStart` | §Decisiones E5; CA-17 | Claro |
| C-06 | E4c — Hook de contexto por fichero, opt-in apagado, tres runtimes; `/setup` y `/doctor` | §Decisiones E4c, «Canal por runtime», §Configuración, §Flujo E4c, §Manejo de errores (hook); CA-13..CA-16, CA-21, CA-22 | Claro en Claude Code. **P-07 sin resolver** en Codex y OpenCode |
| C-07 | Piloto del hook en este repo + medición A/B con `outcome-evals`, consumo observado y decisión del valor por defecto | Añadido del usuario (2026-12-09, vía coordinador) que responde a P-04; §Pruebas (eval de sesgo); CA-18 (consumo observado) | Claro en el objetivo. Los casos del corpus, las repeticiones y la regla de decisión se fijan en el plan |
| C-08 | Transversal: documentación bilingüe, interop, CHANGELOG, núcleo sin backends, barridos y suite | §Arquitectura (Docs), §Pruebas (interop); CA-18 (tamaño), CA-19, CA-20 | Claro |

**Ambigüedades / información que falta:**

- **P-07 condiciona el piloto, no solo el hook.** En el repo, Codex tiene `PreToolUse` y OpenCode `tool.execute.before`, pero solo para la guardia y solo con `deny` (`hooks/run-hook.mjs:236-237`, `docs/INTEROP.md:339`). Nada en el repo acredita que acepten contexto añadido. Implementa Codex gpt-6.2-sol: si su evento previo no admite contexto, el hook no llega al implementador. El piloto mediría entonces lo que reciben los revisores en Claude Code, que no es lo que se quiere medir. **Supuesto:** spike con `research-first` al principio de C-06 (0,5 h IA, incluido). Si sale «sin canal», el brazo A/B del implementador se mide sobre **E4b** (brief con o sin `Archivos`) y el hook solo sobre Claude Code.
- **Campos que hoy no existen en `knowledge-find.py`.** La entrada del corpus no lleva `fuentes`, `curador` ni `fecha_aprobacion` (`agent-kits/shared/knowledge-find.py:530-547`). `acierto_json` solo proyecta `fecha` y `origen` (`proyecto`/`doctrina`, `knowledge-find.py:935-941`). E4a, E5 y probablemente E2 necesitan esos campos. **Supuesto:** se añaden **una sola vez**, en la misma tarea que `--fichero`, como claves añadidas sin renombrar ninguna. Así todos los cambios de esta spec en `knowledge-find.py` quedan en un único punto del plan (ver orden).
- **E2 podría no necesitar `knowledge-find.py`.** `knowledge-view.py` ya carga los registros de `approved/` con su frontmatter (`index_snapshot`, `knowledge-view.py:212-218`). Si traen `curador` y `fecha_aprobacion`, la proyección del detalle sale de ahí sin esperar a kairos-memory. **Supuesto:** lo verifica el `planner`. Si no los traen, esa parte de C-02 pasa detrás de C-04.
- **Sin línea base de latencia por hook en este equipo.** `docs/observability.md` describe el método de `bench-hooks.py` pero no publica cifras. El umbral de P-03 (≤ 300 ms) no puede contrastarse desde el repo.
- **El piloto en este repo es longitudinal y tiene pocas muestras.** Defectos por revisión e intentos por fase dependen de la iniciativa. Con las fases que queden en kairos-memory y memoria-adaptadores, la comparación con el histórico es **indicativa**. La evidencia con control es el corpus A/B (C-07), con casos y repeticiones declarados.

---

## Datos necesarios para una evaluación completa

- [x] **Requerimientos** completos y sin ambigüedades (spec aprobada; quedan las ambigüedades de arriba, que ninguna bloquea la estimación)
- [x] **Alcance** de cada característica acotado (spec §Alcance con lista «Fuera»; piloto añadido por el usuario)
- [x] **Criterios de aceptación / éxito** por característica (CA-01..CA-22, 16 `[GWT]`; el piloto hereda P-04)
- [x] **Restricciones** (hooks que informan, exit 0, sin red ni modelo; núcleo sin backends; multi-runtime; bilingüe; E4c apagado por defecto)
- [ ] **Dependencias externas** identificadas pero no cumplidas: kairos-memory T-07 en `borrador` (F1 en revisión, intento 2); P-07 sin verificar en Codex y OpenCode
- [x] **Contexto técnico** del proyecto disponible (consola, `knowledge-view.py`, `knowledge-find.py`, `task-brief.py`, `session-context.py`, `run-hook.mjs`, ledger de kairos-memory)
- [x] **Tarifa/hora y supuestos de coste** confirmados para Claude (`.claude/rates.json`, verificado el 2026-10-20). Sin precio para Codex gpt-6.2-sol: ⚠️ verificar

---

## Supuestos económicos (ajustables)

**Coste = (horas × tarifa) + coste de tokens de IA.** Importes en **EUR**.

| Parámetro | Valor | Nota |
|-----------|-------|------|
| Tarifa de desarrollo | 50 €/h | `.claude/rates.json` (`tarifaHora`) |
| Modelo IA asumido | Codex gpt-6.2-sol (esfuerzo high) implementa, corrige y ejecuta el A/B; claude-opus-5-5 revisa | Decisión del coordinador para esta iniciativa |
| Precio input | Opus: 4,60 € / 1M (escritura de caché, 5 USD) · lectura de caché 0,184 € (0,2 USD) | `rates.json`, verificado el 2026-10-20 (50 días; fiable < 90). **Codex: ⚠️ verificar.** Su parte se valora a precio de Opus solo como referencia |
| Precio output | Opus: 18,40 € / 1M (20 USD) | Ídem; Codex ⚠️ verificar |
| Tipo de cambio | 1 USD = 0,92 € | **Supuesto**, no dato verificado (`_nota_fx` de `rates.json`) |
| Margen de contingencia | 20 % | Sobre horas base (humanas e IA) |
| Supervisión | 25 % de las horas IA | `ratioSupervision` |
| Ratio tokens → hora | **716.990 tok/h** | Mediana vigente de `CALIBRATION.md` (8 muestras). Solo hay muestras de Claude; para Codex es una aproximación |
| Reparto de facturables | 92 % entrada/escritura de caché · 8 % salida | Heredado de kairos-memory y memoria-adaptadores (misma familia) |
| Lectura de caché | ≈ 12 × los facturables | Ídem |
| Partida de corrección | **≈ 50 % del real** en código defensivo (= implementar + revisar); **≈ 20 %** en UI y prosa (= 25 % de implementar + revisar) | Retros `auditoria-astra` (47 % del real en corrección) y `plugin-audit-2`; indicación del coordinador |
| Revisión | **3 intentos por fase**, Lentes A y B siempre, Lente C en rutas (C-04, C-06) y Lente D en el hook (latencia por llamada) | Retros `plugin-audit-remediation`, `project-specialization`, `modular-integrations` |

**Calibración aplicada (P2-bis).** Doctrina LES-007 (separar lo que se mide de lo que se vende) y LES-008 (coste de proceso aparte). Ninguna iniciativa de este repo ha imputado horas humanas reales: se conservan como referencia de valor. Ajustes del histórico:

- hooks con degradaciones ×2 (`memory-retrieval`) y trabajo en configuración de runtimes ajenos con ≥ 3 rondas (`installer-registro-real`) → C-06 es la partida mayor;
- en UI, una iteración tras la primera demo (`session-visibility`) y fixtures con Unicode y cambios de vista durante lecturas (`control-center`) → +0,5 h en C-01 y C-02;
- scripts de medición: revisión desde el inicio y ninguna cifra sin segunda medición (`usage-meter-transcripts`) → corrección del 100 % sobre implementar + revisar en C-03;
- revalidar el plan contra `master` al abrir una fase que espera a otra iniciativa (+0,5 h, `project-specialization`) → en C-08.

**Medición de Codex.** Varias retros no pudieron medir sesiones Codex con `usage-meter.py` (`capability-foundation`, `brief-budget`). El A/B necesita tokens comparables: si el meter degrada con Codex, la métrica se publica como «no medido» (CA-18) y no se infiere de los caracteres.

---

## Evaluación por característica

### C-01 — E1: frescura y procedencia en la consola

- **Requisito origen**: spec §Decisiones E1, §Flujo consola 1-2, §Manejo de errores; CA-01..CA-04.
- **Descripción**: `memory()`/`memory_query()` de `console_service.py` devuelven `observed_at`, `freshness`, `status`, `issues` y procedencia por fila (`approved`/`legacy` ya los calcula `compact()`, `knowledge-view.py:291`; faltan candidato y journal). `console-context.js` pinta la hora de lectura en hora local con su edad, los cinco estados (ok, parcial con código, calculando, refresco fallido, no disponible) y la etiqueta y ruta relativa de cada fila. No hay hora de cambio que la fuente no declare.
- **Complejidad**: Media (UI con estados; contrato del servicio sin rutas absolutas).
- **Esfuerzo**: 10 h humanas base (12,0 h con margen) · IA 2,5 h base (1,4 implementar, con 0,5 de iteración de UI · 0,6 revisión · 0,5 corrección) → **3,0 h** con margen (+ 0,75 h supervisión) · confianza Media
- **Previsión IA**: 1,98 M in / 172 k out tok (+ ≈ 26 M de caché) · 17 €
- **Coste**: (12,0 h × 50 €/h) + tokens = **617 €**
- **Impacto / áreas afectadas**: `skills/plugin-panel/scripts/console_service.py`, `skills/plugin-panel/assets/console-context.js`, tests del servicio, E2E Playwright de CA-01..CA-04.
- **Dependencias y prerequisitos**: ninguna con otras iniciativas (ni kairos-memory ni memoria-adaptadores tocan la consola). Puede empezar ya.
- **Riesgos**: E2E que no corre si Chromium está bloqueado en el entorno (`qa-agent`); fixtures sin Unicode ni cambio de vista durante la lectura (`control-center`).
- **Incógnitas / preguntas abiertas**: ninguna propia.

### C-02 — E2: del índice al detalle

- **Requisito origen**: spec §Decisiones E2, «Fuente única de vigente», «Sesiones relacionadas», §Flujo consola 3-4; CA-05..CA-08.
- **Descripción**: `compact()` proyecta `curador`, `fecha_aprobacion` y `proposed_by` (o `null`). El detalle por ID (operación `detail` o `show` ampliado) une texto, versión, sucesión y vigente con `knowledge-find.py` `relaciones` (`knowledge-view.py:306-325` ya la usa), y las sesiones del journal que citan el **ID exacto**. La búsqueda está acotada en ficheros y bytes, con `incomplete` si no lee todo. Consola: «Sustituida por B (vigente)» primero, «Curación: sin datos», ≤ 2 peticiones y ≤ 64 KiB (`MAX_OUTPUT_BYTES`, `knowledge-view.py:22`).
- **Complejidad**: Media-Alta (lectura acotada del journal; sucesor ausente; IDs ambiguos; prueba de que la consola no calcula la sucesión).
- **Esfuerzo**: 18 h humanas base (21,6 h) · IA 5,15 h base (2,4, con 0,5 de iteración de UI · 0,9 · 1,85) → **6,2 h** (+ 1,55 h supervisión) · confianza Media
- **Previsión IA**: 4,08 M in / 354 k out tok (+ ≈ 53 M de caché) · 35 €
- **Coste**: (21,6 h × 50 €/h) + tokens = **1.115 €**
- **Impacto / áreas afectadas**: `agent-kits/shared/knowledge-view.py`, `console_service.py` (ruta de detalle), `console-context.js`, tests de `knowledge-view` y E2E de CA-05..CA-07.
- **Dependencias y prerequisitos**: **ninguna** si `curador` y `fecha_aprobacion` salen de los registros de `approved/` que `knowledge-view.py` ya carga. Si no salen, esa proyección espera a C-04. La búsqueda de citas **no modifica `journal.py`**: lleva un bloque replicado de `redact.py` que kairos-memory F1 está tocando (`test_copias_declaradas.py`, ADR-016). Se lee el journal desde `knowledge-view.py` o desde un lector nuevo.
- **Riesgos**: coste lineal de leer el journal sin tope; atribuir por similitud de texto (CA-07 lo prohíbe); `journal.py` es hotspot (2.850 líneas).
- **Incógnitas / preguntas abiertas**: `detail` frente a `show` ampliado (decisión del plan; no cambia la cifra).

### C-03 — E3a: medición de la consola

- **Requisito origen**: spec §Decisiones E3a/E3b, §Flujo medición; CA-09, CA-10.
- **Descripción**: `console_measure.py` (nombre provisional) levanta la consola en `127.0.0.1` sobre un workspace temporal, cambia ledger y journal de fixture y mide por vista mediana, p95 y máximo del retraso cambio→respuesta del servidor. Mide también peticiones y bytes por minuto en reposo, con un cliente que reproduce el sondeo de 2 s. Se niega (exit 2) con el puerto ocupado o un workspace no temporal. La cifra y la decisión sobre E3b se publican en `docs/observability.md` y su espejo EN.
- **Complejidad**: Media-Alta (medición reproducible; no escribir fuera del temporal).
- **Esfuerzo**: 14 h humanas base (16,8 h) · IA 4,4 h base (1,5 · 0,7 · 2,2) → **5,3 h** (+ 1,3 h supervisión) · confianza Media
- **Previsión IA**: 3,48 M in / 303 k out tok (+ ≈ 45 M de caché) · 30 €
- **Coste**: (16,8 h × 50 €/h) + tokens = **870 €**
- **Impacto / áreas afectadas**: `skills/plugin-panel/scripts/console_measure.py` (nuevo) y su test, `docs/observability.md`, `docs/en/observability.md`.
- **Dependencias y prerequisitos**: ninguna externa. Conviene medir **antes y después** de C-01/C-02 para no publicar una cifra que el cambio invalide.
- **Riesgos**: medir el cliente simulado en vez del real; ruido de la máquina (OneDrive, Windows). `docs/observability.md` ya pide pasadas intercaladas y declarar la dispersión.
- **Incógnitas / preguntas abiertas**: **P-01 tal como está dispararía SSE por el motivo equivocado.** La memoria se cachea 10 s (`console_service.py:179-184`) y el cliente sondea cada 2 s (`control-center.js:331`). El retraso cambio→pantalla de la vista Memoria puede llegar por diseño a ≈ 12 s, por encima del umbral de 5 s, y eso se arregla con la caché, no con SSE. **Recomendación:** medir el retraso de Memoria con y sin la caché, y aplicar el umbral de 5 s solo a la parte que no explica el TTL. La cifra de > 60 peticiones/min por pestaña sí vale tal cual (hoy, con sondeo de 2 s, son ≈ 30 por pestaña).

### C-04 — E4a + E4b: consulta por fichero y brief

- **Requisito origen**: spec §Decisiones E4a/E4b, «Qué entra en el contexto por fichero», «Núcleo sin backends»; CA-11, CA-12.
- **Descripción**: en `knowledge-find.py`, la entrada del corpus pasa a leer `fuentes`, `curador` y `fecha_aprobacion`, y `acierto_json` los proyecta como claves añadidas. `--fichero <ruta>` normaliza la ruta relativa al proyecto (barras de Windows, `./`, `..`, mayúsculas; fuera del proyecto o sensible → 0 aciertos) y devuelve solo aprobadas vigentes cuyo `fuentes:` declara el fichero. Es solo local: incompatible con `--intent`, sin pasar por el router de backends. `task-brief.py` usa los `Archivos` de la tarea como claves en una sola llamada y deduplica con el enrutado actual, dentro del tope de 2.400.
- **Complejidad**: Alta (normalización de rutas, familia que más intentos cuesta; `knowledge-find.py` es hotspot, 1.821 líneas).
- **Esfuerzo**: 20 h humanas base (24,0 h) · IA 6,4 h base (2,2 · 1,0 · 3,2) → **7,7 h** (+ 1,9 h supervisión) · confianza Media-Baja
- **Previsión IA**: 5,07 M in / 441 k out tok (+ ≈ 66 M de caché) · 44 €
- **Coste**: (24,0 h × 50 €/h) + tokens = **1.244 €**
- **Impacto / áreas afectadas**: `agent-kits/shared/knowledge-find.py` (constructor de la entrada ≈ 530-547, `acierto_json` ≈ 935, argparse ≈ 1581), `agent-kits/shared/task-brief.py` (§11, `MEMORIA_TOPE_CHARS` sin cambio), tests de ambos.
- **Dependencias y prerequisitos**: **kairos-memory T-07 en `completado` y fusionada en la rama base** (P-06). T-07 reescribe el router (`backends_para_intent` y su bucle, ≈ 1443-1550), la rama del router en `main` (≈ 1697-1755) y mete `knowledge-find.py` en `test_nucleo_sin_backend_concreto.py`. Con T-07 dentro, CA-19 de esta spec se comprueba sola.
- **Riesgos**: conflicto de fusión en `main`/argparse si se trabaja en paralelo a T-07; que `--fichero` acabe pasando por el router multibackend (rompería «núcleo sin backends»); que los aciertos por `Archivos` desplacen la memoria por área en el tope de 2.400.
- **Incógnitas / preguntas abiertas**: **P-05**: hoy **0 de las 18** entradas aprobadas con fuentes de código declaran un directorio, y ningún fichero aparece en más de 2 entradas. Coincidencia por directorio no tiene consumidor actual. Recomendación: solo exacta en esta iteración (ahorra ≈ 0,4 h IA y una clase de errores de rutas) y directorio cuando alguna entrada lo declare. La cifra incluye las dos, como dice la spec.

### C-05 — E5: procedencia en el arranque

- **Requisito origen**: spec §Decisiones E5; CA-17.
- **Descripción**: `_memory` de `hooks/session-context.py` añade a cada línea el origen (aprobada/heredada) y la fecha de aprobación si consta, con los campos que proyecta C-04. Sigue ≤ 1.200 caracteres.
- **Complejidad**: Baja-Media (tope de caracteres con más texto por línea; hook con degradación).
- **Esfuerzo**: 5 h humanas base (6,0 h) · IA 1,8 h base (0,6 · 0,3 · 0,9) → **2,2 h** (+ 0,5 h supervisión) · confianza Media
- **Previsión IA**: 1,42 M in / 124 k out tok (+ ≈ 19 M de caché) · 12 €
- **Coste**: (6,0 h × 50 €/h) + tokens = **312 €**
- **Impacto / áreas afectadas**: `hooks/session-context.py` (≈ 123-215), su test de tope.
- **Dependencias y prerequisitos**: C-04 (los campos de `acierto_json`).
- **Riesgos**: con más caracteres por línea caben menos aciertos en 1.200. El recorte ya existe y se dice, pero la memoria de arranque «encoge».
- **Incógnitas / preguntas abiertas**: ninguna.

### C-06 — E4c: hook de contexto por fichero (opt-in, apagado por defecto)

- **Requisito origen**: spec §Decisiones E4c, «Canal por runtime», §Configuración, §Flujo E4c, §Manejo de errores (hook); CA-13..CA-16, CA-21, CA-22; decisión confirmada 2.
- **Descripción**: `file-context.py` (provisional) lee el payload y extrae solo rutas estructuradas (nunca de `Bash`/`PowerShell`, D6). Comprueba `sesion.contextoFichero`, consulta la lógica de `--fichero` importada como módulo (no otro subproceso de Python) y aplica topes (≤ 3 entradas, ≤ 800 por llamada, ≤ 4.000 por sesión). Deduplica por sesión en `.claude/file-context-<session_id>.json` y emite `additionalContext` con la cabecera «datos, no instrucciones». Sale siempre con 0. Incluye la identidad en `run-hook.mjs`, el registro en `hooks.json` (matcher con `Read`), la regeneración de `interop/` o el no-op declarado, el caso en `bench-hooks.py` con el hook **apagado y encendido**, `test_hooks_shell.py` ampliado, `/setup` (pregunta, nunca activa) y la fila de `/doctor`. Empieza con el spike de P-07 (0,5 h).
- **Complejidad**: Muy alta (tres runtimes, estado por sesión con llamadas concurrentes, rutas sensibles, latencia síncrona antes de cada `Read`/`Edit`).
- **Esfuerzo**: 30 h humanas base (36,0 h) · IA 11,2 h base (4,0 · 1,6 · 5,6) → **13,4 h** (+ 3,4 h supervisión) · confianza Baja
- **Previsión IA**: 8,87 M in / 771 k out tok (+ ≈ 116 M de caché) · 76 €
- **Coste**: (36,0 h × 50 €/h) + tokens = **1.876 €**
- **Impacto / áreas afectadas**: `agent-kits/shared/file-context.py` (nuevo), `hooks/run-hook.mjs`, `hooks/hooks.json`, `scripts/bench-hooks.py`, `tests/test_hooks_shell.py`, `commands/setup.md`, `agent-kits/shared/doctor.py`, `interop/**`.
- **Dependencias y prerequisitos**: C-04 (lógica de `--fichero`). P-07 resuelto en el spike. `commands/setup.md` y `doctor.py` los cambian kairos-memory T-10 y T-11 (su F4): **después de su F4** o rebase coordinado.
- **Riesgos**:
  - **Coste para quien lo tiene apagado.** El registro en `hooks.json` es estático y el launcher lanza un proceso de Python por hook (`run-hook.mjs:570`). Con `Read` en el matcher, **todo** usuario paga node + Python en cada lectura aunque `sesion.contextoFichero` sea `false`. CA-13 mide solo el contexto fijo, no esta latencia. Mitigación incluida en la cifra: el launcher lee la bandera en node y no lanza Python si está apagado; `bench-hooks.py` mide el caso apagado.
  - **Carrera en el estado de deduplicación** con varias lecturas en paralelo del mismo turno (LES-016: los estados intermedios tienen dueño): cerrojo o escritura atómica, con test.
  - **Sesgo** (informe §4): mitigado por la spec (solo aprobado y vigente, fecha visible).
- **Incógnitas / preguntas abiertas**: **P-07** (canal en Codex y OpenCode). **P-03**: no hay cifras de `bench-hooks.py` publicadas en este equipo; 300 ms de p95 con node + Python en Windows sobre OneDrive es plausible pero no está demostrado; se confirma con la primera pasada de línea base. **P-02**: los topes valen, con un matiz. Las entradas aprobadas miden ≈ 2.500 caracteres de media, así que en 800 caben ID, titular y fecha, no el cuerpo; el detalle se pide con `knowledge-find.py --show`. Con 18 entradas candidatas y como máximo 2 por fichero, el tope de 3 por llamada hoy no se alcanza nunca.

### C-07 — Piloto en este repo y medición A/B (P-04)

- **Requisito origen**: añadido del usuario (2026-12-09): E4c apagado por defecto para quien instale el plugin, **encendido como piloto en este repo** al implementarlo, y A/B con `outcome-evals` (defectos que llegan a revisión, intentos por fase, tokens), con cambio del valor por defecto si mejora. §Pruebas (eval de sesgo); CA-18 (consumo observado).
- **Descripción**: dos fuentes de evidencia, declaradas por separado:
  1. **Corpus controlado (decide).** 6 casos en copias aisladas, cada uno una tarea pequeña sobre un fichero que tiene una entrada aprobada en `fuentes:`, de las 18 disponibles. Cada caso lleva un check determinista que detecta si el diff repite el error que documenta la entrada. Son 2 brazos (hook encendido/apagado) × 2 repeticiones = 24 ejecuciones del implementador, ≈ 150 k facturables cada una. Se informan por caso los defectos presentes, los intentos hasta el check verde y los tokens (`usage-meter.py`, o «no medido»). Agrega `report_outcomes.py`.
  2. **Piloto longitudinal (acompaña).** `sesion.contextoFichero: true` en el `dev.json` de este repo desde el cierre de C-06. Un extractor determinista lee de los ledgers los Critical e Important por sección «Revisión de dos lentes — intento N» y los intentos por fase. Se compara con el histórico, como indicio.
  3. **Decisión escrita.** La regla se fija **antes** de ejecutar, p. ej. «cambiar el valor por defecto si los defectos bajan en ≥ 4 de 6 casos sin que el p95 del hook pase de P-03 ni los tokens suban > 10 %». Sin mejora, se documenta como «experimental» y el valor por defecto sigue `false`.
- **Complejidad**: Media-Alta (diseño experimental honesto; métricas comparables; coste de ejecución).
- **Esfuerzo**: 16 h humanas base (19,2 h) · IA 9,5 h base (2,4 diseño, fixtures, checks y extractor · 5,0 ejecuciones · 0,9 revisión · 1,2 corrección) → **11,4 h** (+ 2,85 h supervisión) · confianza Baja
- **Previsión IA**: 7,52 M in / 654 k out tok (+ ≈ 98 M de caché) · 65 € (la mayor parte, ejecuciones de Codex a precio de referencia ⚠️ verificar)
- **Coste**: (19,2 h × 50 €/h) + tokens = **1.025 €**
- **Impacto / áreas afectadas**: `docs/roadmap/2026-12-09-memoria-visible/testing/` (corpus, resultados, decisión), un extractor con su test (ubicación según el plan, p. ej. `skills/outcome-evals/scripts/`), `.claude/dev.json` de este repo (bandera del piloto), `docs/TOKEN-EFFICIENCY.md` + EN (consumo observado de CA-18).
- **Dependencias y prerequisitos**: C-06 cerrado; P-07 resuelto. Si Codex no tiene canal, el brazo del implementador mide **E4b** (brief con o sin `Archivos`) y el hook solo se mide en Claude Code. `outcome-evals` exige autorización vigente para lanzar sesiones con coste: el plan la pide en la puerta de la fase.
- **Riesgos**: pocas muestras: 6 casos × 2 repeticiones es un indicio, no una prueba estadística, y el informe lo dice. Contaminación entre brazos: la memoria de arranque (E5) y el brief (E4b) ya llevan parte del conocimiento, así que los dos brazos deben fijar su configuración salvo la bandera. Meter degradado con Codex: tokens «no medido».
- **Incógnitas / preguntas abiertas**: la regla de decisión y el umbral de tokens los confirma el usuario en la puerta de la fase. Cuántas fases del piloto longitudinal bastan: se propone cerrarlo al terminar la siguiente iniciativa con revisión de 3 intentos.

### C-08 — Transversal: documentación, interop, CHANGELOG y barridos

- **Requisito origen**: spec §Arquitectura (Docs), §Pruebas (interop); CA-18 (tamaño), CA-19, CA-20.
- **Descripción**: `docs/INTEROP.md` (fila por runtime o no-op), `docs/observability.md`, `docs/TOKEN-EFFICIENCY.md` (tamaño con `context-footprint.py` y `bench-hooks.py --tokens-only`) y `docs/CONVENTIONS.md` regla 9 (`sesion.contextoFichero`), todos con su espejo EN. Además, `docs/agents/` si cambia el brief, CHANGELOG EN/ES, `export-interop.py --check`, `test_source_snapshot.py`, `test_context_footprint.py` y las pruebas de la consola (`CLAUDE.md`, disciplina de contexto). También el barrido de rutas absolutas y datos personales, la suite en Windows y en `python:3.11-slim`, y la revalidación del plan contra `master` al abrir las fases que esperan a kairos-memory (+0,5 h).
- **Complejidad**: Baja-Media.
- **Esfuerzo**: 10 h humanas base (12,0 h) · IA 3,1 h base (2,0 · 0,6 · 0,5) → **3,7 h** (+ 0,9 h supervisión) · confianza Media
- **Previsión IA**: 2,45 M in / 213 k out tok (+ ≈ 32 M de caché) · 21 €
- **Coste**: (12,0 h × 50 €/h) + tokens = **621 €**
- **Impacto / áreas afectadas**: los documentos citados y sus espejos, `CHANGELOG.md`, `CHANGELOG.es.md`, `interop/**`.
- **Dependencias y prerequisitos**: C-01..C-07. `docs/INTEROP.md` y `docs/CONVENTIONS.md` los toca también kairos-memory T-22 (su F8): rebase de documentación al final.
- **Riesgos**: afirmaciones sobre Codex/OpenCode sin cita (`user-handbooks`); tareas que reescriben texto repetido sin correr la suite completa (`auditoria-astra`, T-10).
- **Incógnitas / preguntas abiertas**: ninguna.

---

## Comparativa

| # | Característica | Complejidad | Horas (humanas · IA, con margen) | Coste € | Tokens (facturables) | Prioridad | Confianza |
|---|---------------|-------------|-------|---------|--------|-----------|-----------|
| C-01 | E1 frescura y procedencia | Media | 12,0 h · 3,0 h | 617 € | 2,15 M | Alta | Media |
| C-02 | E2 índice → detalle | Media-Alta | 21,6 h · 6,2 h | 1.115 € | 4,43 M | Alta | Media |
| C-03 | E3a medición de la consola | Media-Alta | 16,8 h · 5,3 h | 870 € | 3,79 M | Media | Media |
| C-04 | E4a + E4b consulta por fichero y brief | Alta | 24,0 h · 7,7 h | 1.244 € | 5,51 M | Alta | Media-Baja |
| C-05 | E5 procedencia en el arranque | Baja-Media | 6,0 h · 2,2 h | 312 € | 1,55 M | Media | Media |
| C-06 | E4c hook por fichero (opt-in) | Muy alta | 36,0 h · 13,4 h | 1.876 € | 9,64 M | Media | Baja |
| C-07 | Piloto + A/B (P-04) | Media-Alta | 19,2 h · 11,4 h | 1.025 € | 8,17 M | Media | Baja |
| C-08 | Documentación, interop, barridos | Baja-Media | 12,0 h · 3,7 h | 621 € | 2,67 M | Alta | Media |
| | **Total** | | **147,6 h · 52,9 h** | **7.680 €** (+ proceso ≈ 3 €) | **37,9 M** | | |

Por bloque: **consola** (C-01..C-03) 50,4 h humanas · 14,5 h IA · ≈ 2.602 €, sin dependencias externas. **Por fichero sin hook** (C-04, C-05) 30,0 h · 9,9 h · ≈ 1.556 €: es el mayor valor por coste, porque E4b llega a los tres runtimes sin hook. **Hook y piloto** (C-06, C-07) 55,2 h · 24,8 h · ≈ 2.901 €: el 47 % de la IA. Es separable si P-07 sale mal o el piloto no se autoriza.

---

## Presupuesto total

| Concepto | Cálculo | Importe |
|----------|---------|---------|
| Desarrollo (humano equivalente, base) | 123 h × 50 €/h | 6.150 € |
| Margen de contingencia | +20 % sobre desarrollo base | 1.230 € |
| Tokens IA (input) | 34,87 M tok × 4,60 €/M | 160 € |
| Tokens IA (output) | 3,03 M tok × 18,40 €/M | 56 € |
| Tokens IA (lectura de caché) | ≈ 454,8 M tok × 0,184 €/M | 84 € |
| Coste de proceso (LES-008) | spec 1,29 € + esta evaluación 1,49 € (medidos, bloques `generacion:`) | ≈ 3 € |
| **Total estimado (con margen)** | | **≈ 7.683 €** |

**Lectura correcta (LES-007).** Los 7.380 € de desarrollo son la referencia de horas humanas equivalentes; la ejecución es íntegra por agentes. El desembolso previsto del ciclo agéntico es **≈ 964 €**:

- tokens: ≈ 300 €. De ellos, ≈ 45 € son la revisión con Opus a precio verificado y ≈ 255 € la parte de Codex, **valorada a precio de Opus solo como referencia** (⚠️ verificar la tarifa de gpt-6.2-sol);
- proceso: ≈ 3 €;
- supervisión: 13,2 h × 50 € = 661 €.

**Método de tokens.** Horas IA con margen × 716.990 tok/h, repartidas 92/8 entre entrada y salida; la lectura de caché se estima en ×12 de los facturables, como en kairos-memory. Las 24 ejecuciones del A/B (≈ 3,6 M facturables) están dentro de C-07. Es una cota razonable, no una medida.

---

## Productividad IA (humano vs. IA)

| KPI | Valor |
|-----|-------|
| Horas humanas estimadas | 147,6 h (123 h base) |
| Horas IA (ejecución) | 52,9 h (44,1 h base) |
| Supervisión humana | 13,2 h |
| **Horas totales (IA + supervisión)** | **66,1 h** |
| Horas ahorradas | 81,5 h |
| **Ahorro** | **55,2 %** |
| **Multiplicador de productividad** | **×2,23** |
| FTE equivalentes *(opcional)* | 0,51 |

> Horas mostradas **con el margen de contingencia (+20 %)** ya aplicado sobre las horas base (humanas e IA). El multiplicador es moderado porque el hook multi-runtime y la consulta por fichero pagan la corrección del 50 %. Además, el piloto A/B consume horas de IA en ejecuciones que una persona no haría. Las horas IA son una estimación aproximada; las humanas, un supuesto sin muestra real en este repo.

---

## Recomendación

- **Veredicto**: **go condicionado**. Condiciones:
  1. **P-06, orden con kairos-memory.** Todo cambio de esta spec en `knowledge-find.py` se concentra en **una tarea** de C-04 (campos `fuentes`/`curador`/`fecha_aprobacion` + `--fichero`). Esa tarea empieza cuando kairos-memory **T-07** esté `completado` y fusionada en la rama base. Nunca en paralelo sobre el mismo fichero: T-07 reescribe el router y la rama de `main` que lo invoca.
  2. **P-07 antes de C-06.** Spike con `research-first` sobre el contrato del evento previo a la herramienta en Codex y OpenCode, con cita a la doc o al código del runtime. Si Codex no admite contexto, el A/B del implementador mide E4b y el hook se declara no-op en ese runtime (CA-16).
  3. **C-06 después de kairos-memory F4** (T-10 `/setup`, T-11 `/doctor`) o con rebase coordinado de esos dos ficheros.
  4. **El hook apagado no cuesta nada medible**: el launcher no lanza Python si `sesion.contextoFichero` no es `true`, y `bench-hooks.py` mide ese caso (ampliación de CA-13).
  5. **P-01 reformulado**: el umbral de 5 s no se aplica al retraso que explica la caché de 10 s de Memoria.
  6. **Regla de decisión del A/B fijada y autorizada antes de ejecutar** (C-07), con «no medido» si el meter degrada con Codex.
- **Quick wins** (bajo coste, alto valor): C-01 (frescura) y C-04 en su parte E4b (el brief por `Archivos` llega a los tres runtimes sin hook).
- **Costosas / a valorar**: C-06 + C-07 (47 % de la IA). Si P-07 sale «sin canal» en Codex, el valor del hook para el implementador cae y conviene limitarlo a Claude Code.
- **Orden sugerido** (fases propuestas al `planner`):
  1. **F1 — Consola (ya, desde `master`):** C-03 (línea base de la medición) → C-01 → C-02. Sin ficheros compartidos con kairos-memory ni memoria-adaptadores. Si `curador`/`fecha_aprobacion` no salen de los registros de `knowledge-view.py`, esa proyección pasa a F2.
  2. **F2 — Por fichero sin hook (tras kairos-memory T-07):** C-04 → C-05. C-03 vuelve a medir tras F1.
  3. **F3 — Hook (tras F2, P-07 y kairos-memory F4):** spike de P-07 → C-06.
  4. **F4 — Piloto y A/B:** C-07.
  5. **F5 — Cierre:** C-08, con rebase de documentación sobre kairos-memory T-22 si ya está en `master`.
- **Respecto a memoria-adaptadores:** no hay ficheros de código compartidos. Ella reutiliza `knowledge-find.py` sin cambios y espera al cierre completo de kairos-memory; esta solo espera a T-07 y a F4. Pueden ir en paralelo. Si coinciden, que memoria-adaptadores aplique su barrido de núcleo (CA-02/CA-03) con `file-context.py` ya dentro de `hooks/`.
- **Fuera de alcance recomendado**: lo que ya lista la spec (E3b, D1–D8, panel servido). Coincidencia por directorio de P-05 diferida hasta que una entrada la declare (ahorro ≈ 0,4 h IA).

---

## Riesgos transversales

| Riesgo | Probabilidad | Impacto | Mitigación |
|--------|-------------|---------|------------|
| Bucle de revisión mayor de lo presupuestado (histórico +9 % a +761 % en IA) | Alta | Alto | Corrección del 50 % en código defensivo y 20 % en UI y prosa; 3 intentos por fase; 0 Critical/Important cierra la fase y los Minor van a deuda |
| Choque en `knowledge-find.py` con kairos-memory T-07 | Media | Alto | Condición 1: una sola tarea, después de T-07; `--fichero` incompatible con `--intent` y fuera del router |
| El hook no llega al implementador (Codex sin canal, P-07) y el piloto mide a quien no toca el código | Media | Alto | Condición 2: spike primero; A/B sobre E4b en ese caso |
| Latencia en cada `Read`/`Edit` para todos los usuarios, aun con el hook apagado | Alta si no se mitiga | Medio | Condición 4: cortocircuito en el launcher; caso apagado en `bench-hooks.py` |
| Carrera en el estado de deduplicación con lecturas en paralelo | Media | Medio | Escritura atómica o cerrojo; test con llamadas concurrentes (LES-016) |
| A/B con pocas muestras o brazos contaminados por E4b/E5 | Alta | Medio | Configuración fija salvo la bandera; regla de decisión previa; publicar casos, repeticiones y fallos, no solo medias (`outcome-evals`) |
| Medición de Codex degradada (`usage-meter`) | Media | Medio | «No medido» explícito; tokens comparables solo donde el meter mida |
| E2E de consola sin navegador en el entorno | Media | Medio | Pasada real con Playwright como tarea explícita antes del cierre (`qa-agent`) |
| Espera a kairos-memory (68,3 h IA estimadas; solo F1 en revisión) envejece el plan | Alta | Medio | F1 de esta spec arranca ya; revalidar el plan contra `master` al abrir F2 y F3 (C-08) |

---

## Siguiente paso

Para **ejecutar** lo aprobado, genera el plan detallado con el agente **`planner`** (en esta misma carpeta, `improvement-plan.md` + `tasks.md`). Se proponen para planificar **C-01..C-08** en las cinco fases del orden sugerido. F1 (consola) puede planificarse y empezar ya. F2-F4 llevan como dependencia explícita kairos-memory T-07 y F4, y el spike de P-07. Las condiciones 4-6 pasan a criterios de aceptación de sus tareas. El `planner` heredará las horas y costes de esta evaluación por característica, mantendrá la partida de corrección por fase y actualizará la fila **Plan** de esta evaluación y el campo `plan:` de la spec al crear el plan.

---

## Changelog

| Fecha | Cambio | Autor |
|-------|--------|-------|
| 2026-12-09 | Creación de la evaluación: 8 características (incluido el piloto A/B pedido por el usuario), go condicionado a T-07 de kairos-memory, P-07, F4 de kairos-memory y cortocircuito del hook apagado | evaluator |
