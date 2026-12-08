# Evaluación de training-data-services frente a una exportación a posteriori (T-31)

> Evaluación sin código de producción (`TDD n/a: evaluación sin código`). Fecha: 2026-12-04, rama
> `feat/plugin-audit-2` en `f6a9682`. Las líneas son `wc -l` medidas, no estimadas. Las citas son
> `fichero:línea` del árbol de trabajo salvo que se indique otra rama.

## Medida de partida

`wc -l skills/training-data-services/scripts/*.py`:

| Fichero | Líneas | Tipo |
|---|---:|---|
| `case-recorder.py` | 3.343 | código |
| `case_schema.py` | 661 | código |
| `dataset-assembler.py` | 1.455 | código |
| `dedup.py` | 659 | código |
| `propose-from-case.py` | 282 | código |
| **Código** | **6.400** | |
| `test_case_recorder.py` | 6.414 | test |
| `test_case_schema.py` | 954 | test |
| `test_dataset_assembler.py` | 2.743 | test |
| `test_dedup.py` | 842 | test |
| `test_propose_from_case.py` | 700 | test |
| `test_assets.py` | 244 | test |
| **Test** | **11.897** | (el plan decía 11.808; la diferencia es posterior a la medida del plan) |

Fuera de `scripts/`: `SKILL.md` + `references/*.md` + `assets/README.md` = 659 líneas de prosa;
`assets/` (todos sus ficheros) = 223 líneas. Hay 38 ficheros vivos fuera de la skill que la citan
(`git grep -l "case_schema\|case-recorder\|training-data-services\|dataset-assembler"`, sin contar
`docs/roadmap`, `docs/knowledge`, CHANGELOG e `interop`), entre ellos
`agent-kits/shared/capabilities.py:233-241`, que carga `case_schema.py`.

## 1. Campos del caso que no se reconstruyen después

Campos del caso (`case_schema.py:493-571`, `validar_caso`): `family`/`variant`/`version`/`case_id`/
`created_at` (`:499-531`), `request` (`:535-537`), `context` (`:428-449`), `constraints` (`:540-541`),
`trajectory` (`:543-548`), `metrics` (`:550-551`), `validation` (`:553-556` y `:474-491`),
`outcome` + `supersedes_case` (`:558-568`) y `artifacts` (`:570`, `:452-471`).

En el dominio del propio ciclo, el diseño aprobado de `2026-09-16-dev-cycle-dataset` ya da una
fuente a posteriori para cada campo (`docs/roadmap/2026-09-16-dev-cycle-dataset/design.md:20-32`):
`request` = Descripción de la T-XX, `context` = design/brief, `constraints` = criterios + `Archivos`,
`metrics` = gaps por lente, intentos y tokens del ledger, `outcome`/`supersedes_case` = trazas
«Revisión de dos lentes — intento N» y marcadores `T-XX-fixN` (`design.md:50-59`), `artifacts` = commits.
Esa iniciativa sigue en `borrador` con 0/8 tareas (`docs/roadmap/2026-09-16-dev-cycle-dataset/tasks.md:7`):
hoy no se graba ningún caso del ciclo en vivo.

Lo que **no** se reconstruye desde ledger, git, brief y transcripciones:

- **La decisión humana de Gold**: `validation.approved_by_human`, `approved_at` y `reviewer_note`
  (`case_schema.py:474-491`). Es un acto humano que el ledger no registra. `design.md:29` propone sacar
  `approved` de qa-gate + revisión, pero `spec.md:33` y su CA-06 (`spec.md:50`) exigen confirmación humana
  en la Fase 6. Si esa confirmación no se registra en ningún sitio, el dato se pierde.
- **Las `metrics` de un proyecto de dominio**: el esquema las declara opacas, calculadas por el proyecto
  (`case_schema.py:550-551`; `SKILL.md:13-16`). Ejemplo de simulación:
  `assets/case-store-example/cases/ramp.steep/v001/metrics.json`. Fuera del ciclo de este plugin, nada
  de eso está en un ledger ni en git, salvo que el proyecto lo persista.
- **La petición y la trayectoria de un trabajo que no es una T-XX**, el caso genérico de la skill
  (`ramp.steep`, `request.json` y `trajectory.jsonl`): no hay ledger del que sacarlos.
- **La trayectoria, cuando la transcripción no está en la máquina**: vive fuera del repo, por usuario
  y por máquina (`agent-kits/shared/usage-meter.py:12-13`, `:168-180`, `:640-647`). La rama de routing
  la registra como ausente: `git show docs/model-routing-discovery-2e32c1:docs/roadmap/2026-11-06-model-routing-lab/spec.md`,
  líneas 27 y 35 (`transcripts_leidos: null`, «carpeta de transcripciones no disponible»).

Se reconstruyen con trabajo, pero sin perder datos: el `created_at` de cada intento (commits) y las
versiones `failure` → `corrected` (commits RED/GREEN/fix más las trazas de revisión, incluidas las
archivadas que leen `leer_historial`/`veredictos_archivados` de `ledger-lint.py`).

## 2. Qué aporta Gold frente a «pasó revisión y qa»

- «Pasó revisión y qa» certifica corrección: 0 Critical/Important y `qa-gate.py` exit 0
  (`design.md:29`). Gold añade un juicio humano: el caso **sirve como ejemplo de entrenamiento**
  (`SKILL.md:18-19`: «Gold es siempre una acción humana explícita y solo Gold se exporta»).
- Gold además queda atado al contenido: `dataset-assembler.py:365-371` (`atado`: `content_hash`)
  impide que una edición posterior herede la aprobación; `firma_gold`/`hash_contenido` en
  `case-recorder.py:1110-1127`.
- **Puede ser un paso opcional sobre el JSONL**: una exportación determinista (byte a byte) da un
  hash estable por línea; un fichero aparte `gold.jsonl` con `{case_id, content_hash, approved_by,
  approved_at}` reproduce `es_gold` + `atado` (`dataset-assembler.py:359-371`) sin almacén. Sin ese
  fichero, el JSONL sale con la etiqueta derivada (revisión + qa) y `validation.status: pending`,
  que es lo que ya prevé `design.md:59` cuando faltan señales.

## 3. Qué merece conservarse del ensamblado, y cuántas líneas son

| Pieza | Dónde | Líneas | ¿Autónoma? |
|---|---|---:|---|
| Near-duplicates por shingles + Jaccard (PPJoin, boilerplate) | `dedup.py` entero (imports solo de la stdlib: `dedup.py:85-94`) | 659 código + 842 test | Sí |
| Benchmark por familia completa + exclusión anti-leakage | `dataset-assembler.py:185-247` (`_familias_benchmark`, `_cadenas`, `particionar`) | 63 | Casi: usa `rec._texto_ruta` y `Rechazo` |
| Exportación sin sobrescribir (`exports/<id>/`, manifiesto el último) | `dataset-assembler.py:1174-1360` (`_verificar` … `_publicar_en`) | 187 | No: usa `rec._abrir_exclusivo` (`case-recorder.py:1135`) y `rec._enlazar_sin_sobrescribir` (`:1244`) |

El resto del ensamblador (lectura del almacén, marca de frescura, `--estado`) depende del formato de
`cases/<family>.<variant>/vNNN/` y no tiene sentido sin el grabador. **El ensamblador no se puede
separar del grabador tal como está**: `dataset-assembler.py:153` carga `case-recorder.py` y usa 56
símbolos distintos (`grep -o "rec\.[A-Za-z_]*" | sort -u`). `propose-from-case.py:73-75` llega al
grabador a través del ensamblador (22 símbolos). Para conservar las tres piezas habría que reescribirlas
sobre el JSONL: ≈ 659 + 63 + 187 = 909 líneas de origen, de las que solo `dedup.py` se mueve sin tocar.

## 4. Qué necesita la rama `docs/model-routing-discovery-2e32c1`

Lectura con `git show docs/model-routing-discovery-2e32c1:docs/roadmap/2026-11-06-model-routing-lab/spec.md`
y `git show docs/model-routing-discovery-2e32c1:docs/roadmap/2026-11-06-model-routing-lab/tasks.md`:

- La spec no menciona la skill (0 apariciones de «training»). Sus «casos» son los del laboratorio de
  routing (`agent-kits/shared/routing_lab.py:Lab.start`, spec líneas 90-93): en RAM por defecto, con
  retención propia, opt-in y fuera de Git (spec líneas 133 y 235; CA-21 en la línea 263). No usan
  el almacén, el esquema ni el ensamblador de `training-data-services`.
- El ledger cita la skill una sola vez: en la línea 612, dentro de la Verificación de su T-35
  («QA completo»), aparece `skills/training-data-services/scripts` en la lista de suites de pytest.
- **No necesita nada funcional de la skill.** Con (a) o (b), solo hay que quitar o ajustar esa ruta
  en su Verificación cuando la rama se integre.

## 5. De dónde sale la trayectoria en cada runtime

Inspeccioné solo la estructura de los ficheros locales (tipos de registro), nunca su contenido.

| Runtime | Lector en `usage-meter.py` | Ruta de la transcripción | ¿Transcripción equivalente para la trayectoria? |
|---|---|---|---|
| Claude Code | `_project_transcript_dir` (`usage-meter.py:168-180`); lee solo `message.usage` (`:15-19`, `:590`) | `~/.claude/projects/<cwd codificado>/*.jsonl` + `<sesión>/subagents/**/*.jsonl` (`:12-29`) | **Sí.** Una sesión local tiene registros `user` (`tool_result`) y `assistant` (`text`, `tool_use`, `thinking`). Los `thinking` son chain-of-thought y se descartan (`case_schema.py:78`, `CLAVES_COT`). |
| Codex | `_read_codex_session` (`usage-meter.py:684-721`) sobre `_native_store("codex")` (`:640-647`); lee solo `session_meta` + `event_msg/token_count` | `$CODEX_HOME/sessions/AAAA/MM/DD/rollout-*.jsonl` (por defecto `~/.codex/sessions`; `_codex_days`, `:724-733`) | **Sí, en el mismo fichero**, aunque `usage-meter.py` hoy no lo lee. Un rollout local tiene `response_item` de tipo `message` (`user`/`assistant`/`developer`), `function_call`/`function_call_output`, `custom_tool_call`/`_output` y `reasoning`. `reasoning` es chain-of-thought: se descarta. Hace falta un lector nuevo. |
| OpenCode | `_read_opencode` (`usage-meter.py:883-917`) sobre `opencode.db` (SQLite, solo lectura); lee solo `data.tokens` de `session_message` | `$XDG_DATA_HOME/opencode/opencode.db` (por defecto `~/.local/share/opencode`; `:643-647`, `:887`) | **Sí, en la misma base**, aunque `usage-meter.py` hoy no la lee. `session_message.type` vale `user`/`assistant`/…; `data.content` de `assistant` trae partes `text`, `tool` y `reasoning`, y `reasoning` se descarta. Hace falta un lector nuevo, atado al esquema `session_v2`/`session_message` (consulta en `:895-903`). |

Conclusión del punto 5: en los tres runtimes hay una fuente local con turnos y llamadas a
herramientas, la misma de la que `usage-meter.py` saca la medida. Pero `usage-meter.py` no extrae la
trayectoria de ninguna: solo lee tokens. En Codex y OpenCode, la exportación necesita un lector propio
por formato. Si la fuente no está en la máquina que exporta, el caso queda **sin trayectoria** y lo
declara. El plan de T-32 suponía que Codex y OpenCode no tenían transcripción equivalente, y no es así:
sí la tienen, con formato propio.

## Líneas que desaparecen en cada opción (medidas)

| Opción | Código retirado | Test retirado | Notas |
|---|---:|---:|---|
| (a) sustituir y retirar la captura en vivo | 6.400 (los 5 scripts) | 11.897 | Si se conserva `dedup.py` para la exportación: 5.741 / 11.055. Además, 659 líneas de prosa de la skill, 223 de `assets/` y el ajuste de 38 ficheros que la citan. Se añade el exportador nuevo, con un lector por runtime. |
| (b) conservar el ensamblado y retirar el grabador | 3.625 (`case-recorder.py` 3.343 + `propose-from-case.py` 282) | 7.114 (6.414 + 700) | **No es un corte limpio**: el ensamblador carga el grabador (`dataset-assembler.py:153`, 56 símbolos), así que esas líneas no se borran sin reescribir el ensamblador sobre otro almacén. |
| (c) dejarlo | 0 | 0 | |

## Veredicto

**Conclusión: (a) para el dominio del propio ciclo, pero la condición de T-32 NO se cumple en sentido
estricto.** Por tanto, **T-32 no procede sin volver al usuario.**

- A favor de (a): el único consumidor previsto, `dev-cycle-dataset`, tiene todos sus campos mapeados a
  fuentes a posteriori (`design.md:20-32`) y no ha grabado ningún caso (0/8 tareas). La rama de routing
  no usa la skill (§4). Este checkout no tiene `.claude/knowledge-services/training.json`, así que no
  hay almacén vivo que migrar. Las tres fuentes de trayectoria existen (§5).
- (b) queda descartada con evidencia: el ensamblador no sobrevive al grabador sin reescribirlo (§3).
- **Datos que no se reconstruyen después** (§1). La condición de T-32 obliga a devolverlos al usuario:
  (i) la decisión humana de Gold. Se resuelve con un paso opcional sobre el JSONL (§2) y la propia
  T-32 lo prevé. (ii) Las `metrics` opacas y la petición o trayectoria de un proyecto de dominio que no
  trabaja con T-XX. Ese es el caso genérico para el que nació la skill (`SKILL.md:13-16`), y con (a) se
  pierde. No he encontrado ningún consumidor de ese caso genérico ni en el repo ni en la rama de routing;
  si lo hay fuera del repo, no lo puedo verificar.
- Además, falla la premisa de T-32 de que Codex y OpenCode no tienen trayectoria: sí la tienen, aunque
  hace falta un lector nuevo por formato. Eso cambia el alcance de T-32: no basta con reutilizar
  `usage-meter.py`.

Decisión que vuelve al usuario: aceptar la pérdida del caso genérico (ii) y ejecutar T-32 como (a),
con Gold como paso opcional y un lector por runtime, o mantener (c) hasta que haya un consumidor real.
