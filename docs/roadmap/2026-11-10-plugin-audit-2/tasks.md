---
generacion:
  inicio: 2026-11-10T14:59:35Z
  fin: 2026-11-10T15:11:05Z
  fuente: medido
  fuente_id: src-d2ceb5c719af848b4c213bb2d521d0f003976923acb613d7512912ccbeb6a09e
  ventana_id: win-7439aa476c2e4d7d9e3305e4ad55af80
  revision_medicion: 1
  medicion_persistida: true
  tokens_reales: { entrada: 96, salida: 91884, cache_creacion: 111999, cache_lectura: 6949813 }
  eur: 3.48
  horas_ia: 0.38
  duracion: 23m
  ratio_usado: 531798.5
  tokens_procedencia: transcript
  tokens_cobertura: completa
  coste_procedencia: estimado_tarifa
  coste_cobertura: completa
  tarifa_verificada_el: 2026-10-20
  avisos: ["CALIBRATION: filas marcadas (estimado) fuera de la mediana (x8)"]
  # ventana compartida con improvement-plan.md
tasks: plugin-audit-2
estado: en-progreso
creado: 2026-11-10
verificacion: obligatoria
changelog: Changed
---

# Segunda auditoría del plugin: defectos, retirada, tokens, código, alcance e higiene

> Ledger canónico de progreso. Fuente única. Autorización: el usuario autorizó la ejecución del plan el 2026-11-11 («continua con la implementación de los planes»), en la rama `feat/plugin-audit-2` desde `fb3bb37` (v3.3.0). Decisiones del 2026-11-10 en el plan; no queda ninguna pendiente: la puerta de T-32 la cerró el usuario el 2026-12-04 (opción a).

[Plan](improvement-plan.md) · [Análisis](analysis.md)

> **Puertas comunes.** *Runtimes* (todo funciona en Claude Code, Codex y OpenCode; la cierra toda tarea que toque un agente, comando, skill, hook, el instalador o un manifiesto): `python scripts/export-interop.py --check` → exit 0 · `pytest -q tests/test_export_interop.py tests/test_plugin_root_resolution.py tests/test_native_role_context.py tests/test_native_guardrail_dispatch.py tests/test_native_prefilter_parity.py` → verde · `node --test tests/opencode-plugin.test.mjs tests/codex-native-install.test.mjs tests/installer.test.mjs tests/hook-runtime.test.mjs` → verde. *Tokens* (fase 3 y toda tarea sobre `agents/`, `commands/` o `skills/`): puertas de tokens (cabecera) → verde (vía rápida ≥ 6.000; `agents/evaluator.md` ≤ 15.513 bytes en LF; `--diet-check` sin párrafos perdidos). *Verificación manual*: lo que ninguna suite demuestra es un paso `lectura (manual…)` de su tarea y consta en «acciones del usuario» del plan (M-A…M-F). `context-footprint.py` estima (caracteres/4); línea base tras la fase 2.

## Resumen de progreso

| Fase | Completadas | Total | Progreso | H. humanas (real/est) | H. IA ejec. (real/est) | Supervisión (real/est) | Tokens (real/est) |
|------|------------|-------|----------|-----------------------|------------------------|------------------------|-------------------|
| Fase 1 — Defectos | 7 | 8 | 87.5% | 0 / 16h | 0 / 5.0h | 0 / 1.25h | 0 / 1090k |
| Fase 2 — Retirada decidida (Kwipu, Graphiti, plugin-dev) | 5 | 5 | 100.0% | 0 / 32h | 0 / 7.9h | 0 / 1.98h | 0 / 2100k |
| Fase 3 — Tokens | 11 | 12 | 91.7% | 0 / 36h | 1.1 / 9.7h | 0 / 2.42h | 0 / 2260k |
| Fase 4 — Simplificación del código | 8 | 8 | 100.0% | 0 / 34.5h | 0 / 8.5h | 0 / 2.12h | 0 / 2470k |
| Fase 5 — Alcance y entrenamiento | 5 | 5 | 100.0% | 0 / 32h | 0 / 7.5h | 0 / 1.88h | 0 / 2300k |
| Fase 6 — Higiene del roadmap | 6 | 7 | 85.7% | 0 / 34h | 0 / 9.5h | 0 / 2.37h | 0 / 2350k |
| **TOTAL** | **42** | **45** | **93.3%** | **0 / 184.5h** | **0 / 48.1h** | **0 / 12.02h** | **0 / 12570k** |

Supervisión = 25 % de las horas IA (se suma por fase). Estimaciones BASE (el +20 % está en el plan); tokens al precio de `.claude/rates.json`.

---

## Fase 1 — Defectos

**Estado**: en-revision · **Est.**: 15h humanas · **Real**: — · 750 € · 1090k tokens

### T-01 — Aviso falso de progress-report (1.1)

- **Descripción**: `session-snapshot` marca como «ilegible (redirected_path)» todo lo que `docs/roadmap/` contiene y no es carpeta (`CALIBRATION.md`, `README.md`). Hay que saltar lo que no sea directorio y reservar el aviso para carpetas realmente redirigidas.
- **Changelog**: El aviso de arranque ya no acusa de ilegibles a CALIBRATION.md y README.md del roadmap.
- **Estado**: completado
- **Cerrada**: 2026-11-10
- **Tiempo humano**: est. 1.5h · real —
- **Tiempo IA (ejec.)**: est. 0.4h · real 0.1h (estimado)
- **Archivos**: `agent-kits/shared/progress-report.py` (líneas 479-481 y 495-497), `agent-kits/shared/test_progress_report.py`
- RED: test_session_archivos_sueltos_no_avisan_ni_entran_en_la_firma falló con AssertionError: ['CALIBRATION.md: tasks.md ilegible (redirected_path)', 'README.md: tasks.md ilegible (redirected_path)'] · 2026-11-10
- **Evidencia**: GREEN: `1 passed, 45 deselected`; el arreglo salta en silencio los ficheros regulares (`S_ISREG` sin redirección) antes de la firma; enlaces/junctions siguen como «redirected».
- **Runtimes**: Sin diferencia: `progress-report.py` lo ejecutan los lanzadores de los tres runtimes.
- **Verificación**:
  - `pytest -q agent-kits/shared/test_progress_report.py -k archivos_sueltos` → `1 passed` (rojo antes del arreglo: el test nuevo falla)
  - `pytest -q agent-kits/shared/test_progress_report.py` → sin regresiones
  - puertas de runtimes (cabecera) → verde

**Criterios de aceptación**
- [x] Un fichero suelto en `docs/roadmap/` no genera aviso ni entra en la firma de la caché.
- [x] Una carpeta realmente redirigida sigue avisando (tests existentes intactos).

### T-02 — Invocar skills sin depender de la herramienta Skill (1.2)

- **Descripción**: El cuerpo de `implementer` ordena invocar `tdd`, `dependency-upgrade` y `debug-root-cause` y `qa` declara `to-pdf`, pero su `tools:` no incluye `Skill`, concepto solo de Claude Code. Solución común: el cuerpo da siempre la ruta `skills/<x>/SKILL.md` como vía que no depende de la herramienta (patrón de `nemesis`).
- **Changelog**: Los agentes dicen dónde leer cada skill y funcionan igual en los tres runtimes.
- **Estado**: en-revision
- **Tiempo humano**: est. 3h · real —
- **Tiempo IA (ejec.)**: est. 0.7h · real 0.4h (estimado)
- **Archivos**: `agents/implementer.md`, `agents/qa.md`, `tests/test_agent_tools_skill.py` (nuevo), `tests/test_export_interop.py`, `tests/test_f4fix2_misc.py` (fix1), `docs/{,en/}TOKEN-EFFICIENCY.md` (el commit `14adaca` publica ahí el tamaño de implementer y el ahorro de la vía rápida; fix1, gap 8), `docs/agents/implementer.md`, `docs/agents/qa.md`, `evals/cases/agent-implementer.json`, `interop/**` (regenerado)
- **Evidencia**: GREEN: `tests/test_agent_tools_skill.py` → `12 passed` (recorre `agents/*.md`; implementer y qa llevan ahora la ruta `skills/<x>/SKILL.md` de cada skill que ordenan invocar); `Skill` NO se añade a `tools:` (el criterio no depende de ella). Puertas de runtimes: `export-interop.py --check` → `88 ficheros al día`; `pytest -q` de las 5 suites de la cabecera + `test_agent_tools_skill.py` → `112 passed`; `node --test` opencode-plugin, codex-native-install y hook-runtime → verde; `installer.test.mjs` no termina en Windows en 900 s (carga de la máquina): verificado en Linux (`python:3.11-slim`, Node 22, HEAD `14adaca`): `node --test --test-concurrency=2 tests/*.test.mjs` → `tests 537 · pass 512 · fail 0` (incluye `installer.test.mjs`, `opencode-plugin`, `codex-native-install`, `hook-runtime`).
- **M-A (antes pendiente del usuario)**: hecho en Claude Code el 2026-12-07 (línea M-A, abajo); la parte de Codex y OpenCode queda como deuda aceptada en la revisión intento 1 de T-45/T-02.
- **Runtimes**: Claude: `Skill` en `tools:` opcional; Codex: agente sin `tools`, skill por `$custom-agents:X` (`docs/INTEROP.md:79`); OpenCode: `skill: allow` fijo (`scripts/export-interop.py:589`). La ruta del `SKILL.md` vale en los tres.
- **Verificación**:
  - `pytest -q tests/test_agent_tools_skill.py` → `passed` (rojo antes: implementer y qa nombran skills sin ruta del `SKILL.md`)
  - `pytest -q tests/test_export_interop.py -k skill` → los agentes generados de Codex y OpenCode conservan la ruta; `Skill` en `tools:` (si se añade) no altera `permissions` ni el agente de Codex
  - puertas de runtimes (cabecera) → verde
  - lectura (manual, sesión real; M-A) → en Claude Code se anota si un agente sin `Skill` puede invocar una skill; en Codex y OpenCode el agente sigue la skill leyendo `skills/tdd/SKILL.md` por su ruta

**Criterios de aceptación**
- [x] Todo agente cuyo cuerpo ordena invocar una skill da la ruta de su `SKILL.md`; el test recorre `agents/*.md`.
- [x] `Skill` en `tools:` solo se añade si una prueba en sesión real de Claude Code la necesita (anotada); el criterio no depende de ella.
- **M-A (Claude Code, sesión real, 2026-12-07, orquestador)**: se despachó `custom-agents:reviewer` (`tools: Read, Grep, Glob, Bash`). Su lista de herramientas es Read, Grep, Glob, Bash y SubagentHandback, sin `Skill`: no puede invocar una skill. Sí la sigue por su ruta: Glob + Read de `skills/tdd/SKILL.md` → «# tdd — test primero, con prueba de que falló». No hace falta añadir `Skill` a `tools:`; la ruta del `SKILL.md` es la vía que vale. Codex y OpenCode no se ejecutaron (decisión del usuario del 2026-11-26: solo Opus trabaja): los agentes generados conservan la ruta (`tests/test_export_interop.py -k skill`) y en los dos runtimes se lee con sus herramientas de fichero.


RED: `tests/test_agent_tools_skill.py::test_toda_skill_que_el_agente_ordena_invocar_lleva_su_ruta[implementer.md|qa.md]` falló con AssertionError: implementer.md ordena invocar [adversarial-review, debug-root-cause, dependency-upgrade, tdd, unit-tests] y qa.md [to-pdf, unit-tests] sin dar skills/<x>/SKILL.md · 2026-11-11.

**fix1 (revisión de dos lentes, intento 1: gaps 2a, 8 y 9)** — clave de medición `plugin-audit-2/T-02-fix1`.

RED: `tests/test_f4fix2_misc.py::test_f4fix2_5_the_published_figures_match_context_footprint_on_head` falló con `AssertionError: ('agents/implementer.md', '29.280', 'testing/tokens.md')`: exigía que el registro CERRADO `docs/roadmap/2026-11-09-plugin-audit-remediation/testing/tokens.md` citara los tamaños de HEAD · 2026-11-11.

GREEN (gap 2a): no es una puerta relajada, es un registro inmutable: ese fichero fija las cifras del día en que se cerró la iniciativa anterior y `CLAUDE.md` prohíbe reescribir los registros de `docs/roadmap/`; HEAD cambia con cada fase, así que compararlos solo podía fallar. El test ya no lee el registro (solo si se pide a propósito con `F4FIX2_TOKENS_MD=<ruta de un registro vivo>`) y conserva TODAS las comprobaciones de `docs/TOKEN-EFFICIENCY.md` y `docs/en/TOKEN-EFFICIENCY.md` contra HEAD y la del ahorro de la vía rápida (≥ 6.000). Test dedicado `test_f4fix2_5_does_not_read_the_closed_dated_record` (un `tokens.md` obsoleto en `testing/` no lo hace fallar). `pytest -q tests/test_f4fix2_misc.py` → `7 passed`. Gap 8: `docs/{,en/}TOKEN-EFFICIENCY.md` figuran ya en `Archivos`. TDD n/a: prosa/ledger (el gap 8 es un campo `Archivos` del ledger; no hay código que un test pueda hacer fallar; `scope-check.py` es su comprobación). Añadido en el intento 2 (gap 8).

Gap 9 (Verificación 2): `pytest -q tests/test_export_interop.py -k skill` → `5 passed, 48 deselected` (3 previos + `test_los_agentes_generados_conservan_la_ruta_skill_md_de_cada_skill[implementer|qa]`, nuevo: los agentes generados de Codex y OpenCode conservan cada `skills/<x>/SKILL.md` del cuerpo; no había ningún test que vigilara esa ruta en lo generado). TDD n/a para ese test: caracteriza lo ya generado (pasa desde el primer momento); el detector se comprueba contra una mutación en la propia prueba (sin `SKILL.md` el conjunto deja de incluir la ruta). `export-interop.py --check` → `88 ficheros al día`.

### T-03 — Comando y skill confluence-pull con el mismo nombre (1.3)

- **Descripción**: `commands/confluence-pull.md` y `skills/confluence-pull/SKILL.md` (`user-invocable: true`) comparten nombre, colisión propia de Claude Code (Codex ya antepone `custom-agents-` al adaptador, `export-interop.py:559-572`). Se borra el comando y el linter falla si un comando y una skill `user-invocable` colisionan. T-35 retirará después la skill (ver T-35).
- **Changelog**: Un solo confluence-pull: se retira el comando duplicado y el linter vigila la colisión.
- **Estado**: completado
- **Cerrada**: 2026-11-11
- **Tiempo humano**: est. 2h · real —
- **Tiempo IA (ejec.)**: est. 0.5h · real 0.4h (estimado)
- **Archivos**: `commands/confluence-pull.md` (borrar), `scripts/lint_plugin.py`, `tests/test_lint_plugin.py`, `agent-kits/shared/modules.json`, `docs/README.md`, `docs/{,en/}FLOWS.md`, `CLAUDE.md`, `evals/cases/command-confluence-pull.json`, `interop/**` (regenerado) · añadidos por la nota de alcance: `tests/test_codex_command_transport.py` (el adaptador `custom-agents-confluence-pull` ya no existe), `README.md`, `README.es.md` (fila del comando, insignia y recuento 16→15), `docs/INSTALL.md`, `docs/en/INSTALL.md`, `docs/guides/atlassian.md`, `docs/reference/atlassian.md` (citaban `/confluence-pull` como comando: el linter de citas lo avisa), `.claude-plugin/plugin.json`, `.claude-plugin/marketplace.json`, `.agents/plugins/marketplace.json`, `.codex-plugin/plugin.json` (lista «Comandos:»)
- **Evidencia**: archivada LITERALMENTE (bytes sin cambios) en [execution-history.md](execution-history.md), sección «Archivado 2026-11-26 — Evidencia de T-03» · SHA-256 `b7a2e05c05c5017f588b85c6bbf5e61cb6b3f25dc9a0d1d6925a160946545bf5`. Tarea cerrada; se movió por el tope de lectura de 256 KiB.
- **Runtimes**: Claude: se borra el duplicado; Codex: desaparece `custom-agents-confluence-pull` (queda `$custom-agents:confluence-pull`); OpenCode: desaparece `/confluence-pull` (queda la skill).
- **Verificación**:
  - `pytest -q tests/test_lint_plugin.py -k colision_comando_skill` → `1 passed` (rojo antes)
  - `python scripts/lint_plugin.py` → 0 errores · `python evals/check.py` → exit 0
  - puertas de runtimes (cabecera) → verde

**Criterios de aceptación**
- [x] `commands/confluence-pull.md` no existe y `modules.json` no lo lista.
- [x] El linter da error si un nombre de comando coincide con el de una skill `user-invocable`.
- [x] Ninguna referencia viva al comando; los registros fechados no se reescriben.


RED: `tests/test_lint_plugin.py::test_colision_comando_skill_es_error` falló con assert 0 == 1: el linter no marca la colision de commands/duplo.md con la skill invocable duplo (exit 0, 0 errores) · 2026-11-11.

**fix1 (revisión de dos lentes, intento 1: gaps 2b y 15)** — clave de medición `plugin-audit-2/T-03-fix1`.

RED: `pytest -q tests/test_lint_plugin.py -k colision` → `3 failed, 2 passed` (los tres nuevos): `test_colision_comando_skill_se_busca_por_name_y_no_por_carpeta` (una carpeta `otra-carpeta` con `name: duplo` choca con `/duplo` y el linter daba exit 0), `…_no_salta_si_name_es_otro_aunque_la_carpeta_coincida` (carpeta `duplo` con `name: distinta` daba un falso error) y `…_con_bom_y_user_invocable_false_no_cuenta_como_invocable` (el BOM escondía el frontmatter y la skill se daba por invocable) · 2026-11-11.

GREEN (gap 15): `_lint_colision_comando_skill` recorre las skills, lee con `utf-8-sig` y toma el `name:` del frontmatter (la carpeta solo si falta). `pytest -q tests/test_lint_plugin.py -k colision` → `5 passed`; `python scripts/lint_plugin.py` → `10 agentes · 0 errores · 16 avisos`.

Gap 2b — (RESUELTO por T-38, 2026-11-12: las ediciones de `output/pdf/` se regeneraron con el generador del repo y `check-handbook` y `test_npm_payload` salen en verde; ya no hay rojo conocido. Lo que sigue es el registro histórico.) ROJO CONOCIDO, pendiente de una acción del USUARIO (no se relaja la puerta ni se tocan los PDF): `python scripts/check-handbook.py` → exit 1 con
```
check-handbook: source_changed:docs/guides/atlassian.md
check-handbook: source_changed:docs/reference/atlassian.md
check-handbook: source_changed:agent-kits/shared/modules.json
```
Los tres ficheros fuente cambiaron al retirar el comando `confluence-pull` (commit `efd60b0`, esta tarea) y las ediciones del manual `output/pdf/*` no se regeneran desde el repo (no hay generador). Acción del usuario: regenerar las ediciones de `output/pdf/*` y volver a ejecutar el script. La fase 2 cambiará más fuentes del manual: conviene regenerar una sola vez al cerrar la iniciativa. Hasta entonces quedan en rojo, por esta única causa, DOS comprobaciones de la CI: el paso «Manual PDF y fuentes coherentes» (`check-handbook`) y, en el paso pytest, `tests/test_npm_payload.py::test_npm_contains_pdf_editions_linked_from_its_readme` (lee los mismos `output/pdf/*.manifest.json`; corrección del intento 2, gap 7).

### T-04 — Contradicciones de prosa en pm-cycle, dev-cycle y nemesis (1.4, 1.6, 1.7)

- **Descripción**: `pm-cycle` dice que `architect` escribe el ADR (solo lo propone); `dev-cycle` no aclara quién implementa en el perfil normal; `nemesis` declara `Agent` pero desde `/dev-cycle` no puede anidar y no tiene alternativa en serie. Se alinea la prosa con lo que ya ocurre.
- **Changelog**: Los comandos y el agente de seguridad dicen lo que hacen: el ADR se propone, el implementer implementa y nemesis tiene alternativa en serie.
- **Estado**: completado
- **Cerrada**: 2026-11-11
- **Tiempo humano**: est. 2h · real —
- **Tiempo IA (ejec.)**: est. 0.5h · real 0.2h (estimado)
- **Archivos**: `commands/pm-cycle.md`, `commands/dev-cycle.md`, `agents/nemesis.md`, `docs/agents/nemesis.md`, `docs/{,en/}FLOWS.md`, `interop/**` (regenerado)
TDD n/a: prosa de dos comandos y un agente, sin código testeable; la puerta es determinista (test_source_snapshot, test_dev_cycle_split, test_skill_size, test_context_footprint).
- **Evidencia**: archivada LITERALMENTE (bytes sin cambios) en [execution-history.md](execution-history.md), sección «Archivado 2026-11-26 — Evidencia de T-04» · SHA-256 `0624771500596f4cc251a7be30cecadcd22d58f433c09ade42cf51e2dc2a2c0d`. Tarea cerrada; se movió por el tope de lectura de 256 KiB.
- **Runtimes**: Prosa común; se regenera en los tres (cabecera de orquestación `export-interop.py:107`); nemesis gana una alternativa en serie donde no hay anidado.
- **Verificación**:
  - `pytest -q agent-kits/shared/test_source_snapshot.py tests/test_dev_cycle_split.py tests/test_skill_size.py` → verde
  - `python scripts/lint_plugin.py --diet-check` (según `docs/CONVENTIONS.md`) → 0 párrafos perdidos
  - puertas de runtimes (cabecera) → verde

**Criterios de aceptación**
- [x] `pm-cycle` repite la redacción de `phase2-planning.md` (architect propone, el curator aprueba).
- [x] `dev-cycle` nombra un solo implementador por perfil.
- [x] `nemesis` describe el modo en serie cuando no puede despachar.

**fix1 (revisión de dos lentes, intento 1: gap 11)** — puerta de runtimes completa de T-04, ejecutada sobre HEAD tras los fix1 (clave `plugin-audit-2/T-04-fix1`; prosa: TDD n/a como arriba):
- `python scripts/export-interop.py --check` → `88 ficheros al día` (exit 0).
- `pytest -q tests/test_export_interop.py tests/test_plugin_root_resolution.py tests/test_native_role_context.py tests/test_native_guardrail_dispatch.py tests/test_native_prefilter_parity.py` → `102 passed in 101.61s`.
- `node --test tests/opencode-plugin.test.mjs tests/codex-native-install.test.mjs tests/hook-runtime.test.mjs` (Windows) → `tests 68 · pass 68 · fail 0` (exit 0). `tests/installer.test.mjs` no termina en Windows por la carga de la máquina (ver T-02): su resultado consta en la verificación en Linux de T-23 (`node --test --test-concurrency=2 tests/*.test.mjs`).

### T-05 — Descriptions que mienten y temporal no portable (1.5, 1.10)

- **Descripción**: `/roadmap-metrics` y `/roadmap-brief` se declaran «solo lectura» pero escriben (`docs/roadmap/metrics.md`, `/tmp/roadmap.json`, `/tmp/metrics.md`; `/tmp` no existe en Windows nativo). La description de `plugin-panel` dispara con «dashboard» a secas, que choca con `roadmap-dashboard`.
- **Changelog**: Los comandos de informe dicen qué escriben y usan un temporal portable; plugin-panel solo se activa con disparadores con sujeto.
- **Estado**: completado
- **Cerrada**: 2026-11-11
- **Tiempo humano**: est. 1.5h · real —
- **Tiempo IA (ejec.)**: est. 0.4h · real 0.2h (estimado)
- **Archivos**: `commands/roadmap-metrics.md`, `commands/roadmap-brief.md`, `skills/plugin-panel/SKILL.md`, `evals/cases/command-roadmap-metrics.json`, `evals/cases/command-roadmap-brief.json`, `evals/cases/skill-plugin-panel.json`, `docs/agents/ROLES.md`, `interop/**` (regenerado)
TDD n/a: prosa de descriptions y de dos comandos; la puerta determinista es evals/check.py (caso nuevo) + lint_plugin.py.
- **Evidencia**: archivada LITERALMENTE (bytes sin cambios) en [execution-history.md](execution-history.md), sección «Archivado 2026-11-26 — Evidencia de T-05» · SHA-256 `d90963359ee7adbd5d2c67476dacf076eeaabb53c1c01e4fc14e3440f5ba5862`. Tarea cerrada; se movió por el tope de lectura de 256 KiB.
- **Runtimes**: Descriptions comunes; cada `description` de skill ≤ 1.024 caracteres (límite de OpenCode); el temporal portable vale en los tres.
- **Verificación**:
  - `python evals/check.py` → exit 0 (≥ 2 positivos y 1 negativo siguen casando con la description real)
  - `python scripts/lint_plugin.py` → 0 errores y sin aviso de disparador literal duplicado
  - puertas de runtimes (cabecera) → verde

**Criterios de aceptación**
- [x] Las descriptions describen exactamente lo que se escribe.
- [x] El brief usa un directorio temporal obtenido del sistema (no `/tmp`).
- [x] `plugin-panel` sin el disparador «dashboard» pelado; su caso de evals se actualiza.

### T-06 — Guardarraíl: restauraciones destructivas sin denegar (1.8)

- **Descripción**: `guardrail-check.py` solo trata `git checkout`/`switch` como cambio de rama; `git checkout -- .`, `git restore .` y `checkout -f` pasan (deuda de F1 de la iniciativa anterior). Se añaden pocas reglas (descartan trabajo sin commit) con tests que fallan primero, sin tocar el alcance por rol (ADR-007).
- **Changelog**: El guardarraíl del implementer también deniega git checkout -- ., git restore . y checkout -f.
- **Estado**: completado
- **Cerrada**: 2026-11-14
- **Tiempo humano**: est. 2h · real —
- **Tiempo IA (ejec.)**: est. 0.5h · real 111.45h (0.4h del cierre original estimado + 2.53h medidas en fix5 + 0.78h en fix6 + 1.33h en fix7 + 1.55h en fix8 + 3.22h en fix9 + 1.21h en fix10 + 0.43h en fix11 + 2.11h en fix12 + 0.95h en fix13 + 0.45h en fix14 + 1.07h en fix15 + 47.14h en fix16 + 45.00h en fix17 + 2.08h en fix18 `(medido; la ventana de fix18 es la misma de T-06 y de T-23, 21:22 UTC del 2026-11-17 a las 05:34 del 2026-11-18, con espera de suites)` + 0.14h en fix18d `(estimado: ventana de pared del marcador 12:01-12:17 UTC = 0.28h x 0.52, ratio IA/pared medido en fix20)` + 0.64h en fix20 `(medido, marcador T-06-fix20)` + 0.26h en fix22 `(estimado: sin marcador; ventana de pared por commits 16:04-16:36 del 2026-11-19 = 0.5h x 0.52)` + 1.55 en fix24 `(0.55 medido (marcador abierto tras el RED y parte del GREEN; el resto de la sesión, ~1.0 h, estimado))` + 1.2 en fix25 `(0.04 medido (marcador abierto tras el GREEN); resto estimado)`; las ventanas de fix5 a fix15 están compartidas con T-07 y T-23; la cifra anterior, 11.42h, no sumaba las 2.11h de fix12)
- **Archivos**: `agent-kits/shared/guardrail-check.py`, `agent-kits/shared/test_guardrail_check.py`, `agent-kits/shared/test_guardrail_differential.py` (fix5), `tests/test_native_guardrail_dispatch.py`, `docs/agents/implementer.md`, `docs/CONVENTIONS.md` · fix6: `agent-kits/shared/native-guardrail.py`, `hooks/run-hook.mjs`, `hooks/opencode-plugin.js`, `interop/opencode/plugins/custom-agents/index.js` (regenerado), `tests/test_native_guard_failclosed.py` (nuevo), `tests/hook-guard-failclosed.test.mjs` (nuevo), `docs/FLOWS.md`, `docs/en/FLOWS.md` · fix7: `agent-kits/shared/test_guardrail_fix7.py`, `agent-kits/shared/test_guardrail_differential7.py`, `tests/test_native_guard_failclosed7.py`, `tests/native-guard-adapter-failclosed.test.mjs` (nuevos), `docs/INTEROP.md`, `docs/en/INTEROP.md`, `interop/opencode/plugins/custom-agents/index.js` (regenerado), `agent-kits/shared/test_guardrail_differential.py` · fix8: `tests/test_native_guard_scan8.py` y `tests/native-guard-adapter-fix8.test.mjs` y `agent-kits/shared/test_guardrail_fix8.py` (nuevos), `agent-kits/shared/guardrail-check.py`, `agent-kits/shared/native-guardrail.py`, `hooks/run-hook.mjs`, `hooks/opencode-plugin.js`, `interop/opencode/plugins/custom-agents/index.js` (regenerado), `agent-kits/shared/test_guardrail_differential.py`, `agent-kits/shared/test_guardrail_differential7.py`, `tests/test_native_guard_failclosed.py`, `tests/test_graphiti_security.py` (huella del lanzador), `docs/INTEROP.md`, `docs/en/INTEROP.md`, `docs/agents/implementer.md` · fix9: `agent-kits/shared/test_guardrail_fix9.py` y `tests/test_native_guard_parity9.py` y `tests/native-guard-adapter-fix9.test.mjs` (nuevos), `agent-kits/shared/guardrail-check.py`, `agent-kits/shared/native-guardrail.py`, `hooks/opencode-plugin.js`, `interop/opencode/plugins/custom-agents/index.js` (regenerado), `agent-kits/shared/test_guardrail_differential7.py` (BAD9_PARIDAD y LEGIT9), `agent-kits/shared/test_guardrail_fix8.py` (`env -S 'echo "hola'` pasa a denegado), `docs/agents/implementer.md`, `docs/INTEROP.md`, `docs/en/INTEROP.md` · fix10: `agent-kits/shared/guardrail-check.py`, `agent-kits/shared/native-guardrail.py`, `hooks/run-hook.mjs`, `hooks/opencode-plugin.js`, `interop/opencode/plugins/custom-agents/index.js` (regenerado), `agent-kits/shared/test_guardrail_differential7.py`, `agent-kits/shared/test_guardrail_fix10.py` (nuevo), `tests/test_native_guard_parity9.py`, `tests/opencode-realpath-fix10.test.mjs` (nuevo), `tests/native-guard-adapter-fix9.test.mjs`, `tests/test_graphiti_security.py` (huella), `docs/agents/implementer.md`, `docs/INTEROP.md`, `docs/en/INTEROP.md` · fix11: `agent-kits/shared/guardrail-check.py`, `agent-kits/shared/test_guardrail_differential7.py`, `agent-kits/shared/test_guardrail_fix11.py` (nuevo), `hooks/opencode-plugin.js`, `interop/opencode/plugins/custom-agents/index.js` (regenerado), `tests/opencode-realpath-fix11.test.mjs` (nuevo), `docs/agents/implementer.md` · fix12: `agent-kits/shared/guardrail-check.py`, `agent-kits/shared/test_guardrail_fix12.py` (nuevo), `agent-kits/shared/test_guardrail_fix11.py`, `agent-kits/shared/test_guardrail_differential.py`, `agent-kits/shared/test_guardrail_differential7.py`, `docs/agents/implementer.md` · fix13: `agent-kits/shared/test_guardrail_fix13.py` (nuevo), `agent-kits/shared/guardrail-check.py`, `agent-kits/shared/test_guardrail_fix12.py`, `agent-kits/shared/test_guardrail_differential7.py`, `docs/agents/implementer.md`, `docs/roadmap/2026-11-10-plugin-audit-2/execution-history.md` · fix14: `agent-kits/shared/guardrail-check.py`, `agent-kits/shared/test_guardrail_fix14.py` (nuevo), `agent-kits/shared/test_guardrail_fix14_corpus.py` (nuevo), `agent-kits/shared/test_guardrail_fix10.py`, `agent-kits/shared/test_guardrail_fix12.py`, `agent-kits/shared/test_guardrail_fix13.py`, `docs/agents/implementer.md` · fix14 y fix15 (declarados en fix15, gap 14): `agent-kits/shared/test_guardrail_fix14.py`, `agent-kits/shared/test_guardrail_fix14_corpus.py`, `agent-kits/shared/test_guardrail_fix15.py` y `agent-kits/shared/test_guardrail_fix15_corpus.py` (nuevos), `install/install.mjs` (fix14: `detached: true`; fix15: vigilante de señales; declarado también en T-23), `agent-kits/shared/journal-capture.py`, `agent-kits/shared/journal-io.py`, `agent-kits/shared/journal.py`, `hooks/opencode-plugin.js` (ver T-23) · fix16: `agent-kits/shared/test_guardrail_fix16.py` (nuevo), `agent-kits/shared/test_guardrail_fix16_corpus.py` (nuevo: BYPASS16, PROBES16, G1_PROBES16, LIMITE16), `agent-kits/shared/test_journal_fix16.py` (nuevo), `agent-kits/shared/test_guardrail_differential.py` y `agent-kits/shared/test_guardrail_differential7.py` (las formas que eran LIMITE y ahora se deniegan pasan a BAD6/BAD7), `agent-kits/shared/test_guardrail_fix15.py` (límites de rondas), `agent-kits/shared/native-guardrail.py` (rama barata), `docs/agents/implementer.md`, `agent-kits/shared/test_guardrail_fix17.py` y `agent-kits/shared/test_guardrail_fix17_corpus.py` (fix17: nuevos), `agent-kits/shared/test_guardrail_fix7.py`, `agent-kits/shared/test_guardrail_check.py` y `agent-kits/shared/test_guardrail_fix16.py` (fix17: las formas de «otra rama de trabajo» pasan a la lista de denegadas por la lista blanca; el arnés de fix16 acepta `locale`), `agent-kits/shared/test_guardrail_fix15.py` (fix17, gap 6: el arnés decide por el registro del shim) · fix18: `agent-kits/shared/guardrail-check.py`, `agent-kits/shared/test_guardrail_fix18.py`, `agent-kits/shared/test_guardrail_fix18_corpus.py`, `agent-kits/shared/test_guardrail_fix17.py`, `agent-kits/shared/test_guardrail_fix17_corpus.py`, `docs/agents/implementer.md` · fix18d: `agent-kits/shared/agent-activity-store.py`, `tests/test_agent_activity_tail.py` · fix25 (intento 20): `agent-kits/shared/guardrail-check.py`, `agent-kits/shared/test_guardrail_fix25.py` (nuevo), `agent-kits/shared/test_guardrail_check.py`, `agent-kits/shared/test_guardrail_differential.py`, `agent-kits/shared/test_guardrail_differential7.py`, `agent-kits/shared/test_guardrail_fix17_corpus.py`, `agent-kits/shared/test_guardrail_fix18_corpus.py`, `docs/agents/implementer.md` · fix24 (intento 19): `agent-kits/shared/guardrail-check.py`, `agent-kits/shared/test_guardrail_fix24.py`, `agent-kits/shared/test_guardrail_check.py`, `agent-kits/shared/test_guardrail_fix17.py`, `agent-kits/shared/test_guardrail_fix17_corpus.py`, `agent-kits/shared/test_guardrail_fix18.py`, `agent-kits/shared/test_guardrail_fix18_corpus.py`, `docs/agents/implementer.md`, `tests/test_agent_activity_tail.py` (D2 con la cola cerca del umbral, docstring de fix20), `tests/test_agent_activity_store.py` (hijos de D2 con plazos reales)
- **Evidencia**: archivada LITERALMENTE (bytes sin cambios) en [execution-history.md](execution-history.md), sección «Archivado 2026-11-26 — Evidencia de T-06» · SHA-256 `04bf4d94e4c7f4ac5844410393ec591951c9359ccbd35e90695850a1582adbe2`. Tarea cerrada; se movió por el tope de lectura de 256 KiB.
- **Runtimes**: Una sola política (`guardrail-check.py`); `native-guardrail.py` la sirve a Codex y OpenCode (`tests/native-guard-adapter.test.mjs`).
- **Verificación**:
  - `pytest -q agent-kits/shared/test_guardrail_check.py -k restauracion` → `passed` (rojo antes)
  - `pytest -q tests/test_native_guardrail_dispatch.py` → sin regresiones
  - puertas de runtimes (cabecera) → verde

**Criterios de aceptación**
- [x] Se deniegan `git checkout -- .`, `git restore .`, `git restore --worktree` y `git checkout -f`.
- [x] Siguen permitidos `git checkout main -- fichero` y `git checkout -b` (ya cubiertos).


RED: `agent-kits/shared/test_guardrail_check.py -k restauracion` falló con 15 failed, 8 passed: git checkout -- ., checkout -f, restore ., restore --worktree... devuelven None (no se deniegan) · 2026-11-11.

**fix1 a fix9 de T-06** — archivados LITERALMENTE (bytes sin cambios, cada RED, GREEN, interpretación y tabla de pasadas) en [execution-history.md](execution-history.md), sección «Archivado 2026-11-15 — T-06 fix1 a fix9» · SHA-256 `db0957254c129c41d1090bf250a64f4551a07d26d81b18e61316178a522f70b9`. Se movieron en fix13 para dejar sitio al ledger bajo el tope de lectura de 256 KiB; lo vigente (fix15) sigue abajo; fix10 a fix12 y fix13 y fix14 también están archivados (punteros siguientes).

**fix10 a fix12 de T-06** — archivados LITERALMENTE (bytes sin cambios; el condensado de fix10 y fix11, el diseño, el RED, el GREEN, las interpretaciones y el cierre de fix12) en [execution-history.md](execution-history.md), sección «Archivado 2026-11-15 — T-06 fix10 a fix12» · SHA-256 `3f174fead60b8433386988a212f9beb8d6dadb45e7b6c75aa1126618ef622ec3`. Se movieron en fix14 para dejar sitio al ledger bajo el tope de lectura de 256 KiB; lo vigente (fix15) sigue abajo; fix13 y fix14 están archivados (puntero siguiente). Las cifras íntegras de fix10 y fix11 están además en las secciones «Recuperado de 5bed9d0».

**fix13 y fix14 de T-06** — archivados LITERALMENTE (bytes sin cambios; el diseño, el RED, el GREEN, las interpretaciones i1 a i9, las mutaciones y diferenciales y el cierre con la réplica Linux de fix14, y el diseño, el RED, el GREEN y el cierre de fix13) en [execution-history.md](execution-history.md), sección «Archivado 2026-11-15 — T-06 fix13 y fix14» · SHA-256 `ea9c12d34da3e2cdaeba939a0d9290a839449d267a72aafbadc712a319250dad`. Se movieron en fix15 para dejar sitio al ledger bajo el tope de lectura de 256 KiB; lo vigente (fix15) sigue abajo. Antes de moverlos se corrigieron en su sitio las erratas del gap 14 del intento 15 (cabecera «i1 a i9», el tercer test del journal que pasa en el RED y el tamaño de 234 KiB); la errata de las filas 5 y 6 de la tabla del intento 14 (archivada) está en la traza de fix15.

**fix15 de T-06** — archivado LITERALMENTE (bytes sin cambios; el diseño, el RED `b208568`, el GREEN, las interpretaciones i1 a i12, los diferenciales, la estabilidad con carga, las mutaciones y el cierre con la réplica Linux) en [execution-history.md](execution-history.md), sección «Archivado 2026-11-16 — T-06 fix15» · SHA-256 `c51d79b662f1d86f0722e7e29d6e04a1950430fd640f78030716bbb446de47f1`. Se movió en fix16 para dejar sitio al ledger bajo el tope de lectura de 256 KiB; lo vigente (fix16) sigue abajo.

**fix16 de T-06** — archivado LITERALMENTE (bytes sin cambios) en [execution-history.md](execution-history.md), sección «Archivado 2026-11-16 — T-06 fix16» · SHA-256 `d087b5b4ffa48ce8efb6c321866c6caf0ceb9ab3fe02b6666e40793414ecfc4d`. Se movió en fix17 por el tope de lectura de 256 KiB; lo vigente (fix17) sigue abajo.

**fix17 de T-06** — archivado LITERALMENTE (bytes sin cambios) en [execution-history.md](execution-history.md), sección «Archivado 2026-11-17 — T-06 fix17» · SHA-256 `f61d57fed82cd38ec72cf97ec643b5ad030481e48059b633af25952b1ec7c385`. Se movió en fix18 por el tope de lectura de 256 KiB; lo vigente (fix18) sigue abajo.

**fix18, fix24 y fix25 de T-06** — archivados LITERALMENTE (bytes sin cambios: diseño k1-k13, RED, GREEN, diferenciales, lista blanca de subcomandos y de opciones, mutantes y verificaciones) en [execution-history.md](execution-history.md), sección «Archivado 2026-11-20 — T-06 fix18, fix24 y fix25» · SHA-256 `5ad46404cea7a8a4f6c643b45fd3ea9c473e34f430ea62089b4315218c88a9fa`. Se movieron el 2026-11-20 por el tope de lectura de 256 KiB, antes de la Fase 3. Cierre de la Fase 1 y deuda aceptada: trazas de los intentos 19 y 21 (abajo).

### T-07 — code-health no termina sobre el repo completo (1.9)

- **Descripción**: El auditor reporta timeout de 300 s con `code-health.py` sobre este repo. No lo reprodujo el orquestador: se mide primero qué lo hace lento (sin exclusiones de `worktrees`, `node_modules`, `interop`, `*.sqlite`, o comparación de shingles cuadrática) y se arregla la causa, con un tope de tiempo declarado.
- **Changelog**: code-health termina en un tiempo acotado sobre repos grandes y excluye directorios generados.
- **Estado**: completado
- **Cerrada**: 2026-11-14
- **Tiempo humano**: est. 3h · real —
- **Tiempo IA (ejec.)**: est. 1h · real 0.8h (estimado) + fix5 a fix8 sin horas propias (ventanas medidas de 2.53h, 0.78h, 1.33h y 1.55h compartidas con T-06 y T-23, imputadas a T-06)
- **Archivos**: `skills/code-health/scripts/code-health.py`, `skills/code-health/scripts/test_code_health.py`, `skills/code-health/SKILL.md`, `agent-kits/shared/copias.json` (fix1: el rango del docstring de uso cambia con la línea nueva de flags)
- **Evidencia**: archivada LITERALMENTE (bytes sin cambios) en [execution-history.md](execution-history.md), sección «Archivado 2026-11-26 — Evidencia de T-07» · SHA-256 `7d165d747a31b284cf31842c229bf0254816e4cc8b740b7a9f9ec00b6c38cefd`. Tarea cerrada; se movió por el tope de lectura de 256 KiB.
- **Bloque archivado** «T-07 — Evidencia (2): SEGUNDA C» — LITERAL (bytes sin cambios) en [execution-history.md](execution-history.md) · SHA-256 `f79a8c302b5d07ef645c2a2465094463ce1f6e39769675a0d74b8724ee83f0f9`. Tarea cerrada.
- **Runtimes**: Sin diferencia: script Python de skill.
- **Verificación**:
  - `pytest -q skills/code-health/scripts/test_code_health.py -k rendimiento` → `passed` (rojo antes: un fixture con muchos ficheros supera el tope)
  - `python skills/code-health/scripts/code-health.py` sobre este repo → termina en < 120 s; medida registrada en `testing/tokens.md`
  - puertas de runtimes (cabecera) → verde

**Criterios de aceptación**
- [x] La causa queda medida (perfil de tiempo por fase) antes de cambiar nada.
- [x] Hay exclusiones por defecto de directorios generados y un tope por tiempo/ficheros con aviso, nunca un resultado inventado.
- [x] Mismos resultados sobre el corpus de pruebas existente.


RED: `skills/code-health/scripts/test_code_health.py -k rendimiento` falló con 4 failed: ficheros() incluye .mypy_cache/.pytest_cache/worktrees; analizar() sin max_files/max_seconds (TypeError); CLI sin --max-files · 2026-11-11.


RED: `skills/code-health/scripts/test_code_health.py::test_rendimiento_las_ventanas_repetidas_no_explotan_y_se_declaran` falló con TypeError: duplicados() got an unexpected keyword argument max_occ (sin tope por ventana el emparejado agotaba 1 GiB con 120 ficheros identicos) · 2026-11-11.

**T-07 fix1 a fix8** — archivado LITERALMENTE (bytes sin cambios: RED, GREEN, gaps corregidos y verificaciones) en [execution-history.md](execution-history.md), sección «Archivado 2026-11-24 — T-07 fix1 a fix8» · SHA-256 `1a2d3fc7f867a4d3012f110942bfc05ed46a660f4edd269b32fcd576ced92c0a`. Tarea cerrada; se movió el 2026-11-24 por el tope de lectura de 256 KiB.
### T-38 — Manual PDF regenerable y al día (decidido por el usuario el 2026-11-12)

- **Descripción**: `scripts/check-handbook.py` y `tests/test_npm_payload.py::test_npm_contains_pdf_editions_linked_from_its_readme` están en rojo desde T-03, porque las ediciones de `output/pdf/` fijan el hash de sus fuentes y el repo no tiene generador. El usuario exige que no quede nada en rojo («no puede quedar nada en rojo»), también los artefactos generados. Se trae a esta rama solo el generador reproducible que existe en la rama `docs/model-routing-discovery-2e32c1` (`scripts/build-handbook.py`, `scripts/handbook-render.mjs`, `scripts/handbook-runtime.mjs`, `scripts/handbook-theme.css` y `tests/test_handbook_build.py`), con lo que necesite de su `check-handbook.py`, y se regeneran las ediciones desfasadas. Desde aquí, la tarea que cambie una fuente del manual lo regenera en el mismo commit (o, si son varias de la misma fase, en una sola regeneración antes del cierre de la fase, sin dejar ningún commit de cierre en rojo).
- **Changelog**: El manual PDF se regenera con un generador reproducible del repo y su verificación vuelve a verde.
- **Estado**: completado
- **Cerrada**: 2026-11-12
- **Tiempo humano**: est. 1h · real —
- **Tiempo IA (ejec.)**: est. 1h · real 1.02h (medido)
- **Archivos**: `scripts/build-handbook.py`, `scripts/handbook-render.mjs`, `scripts/handbook-runtime.mjs`, `scripts/handbook-theme.css`, `scripts/check-handbook.py`, `tests/test_handbook_build.py`, `tests/test_handbook_integrity.py`, `output/pdf/**`, `package.json` (solo si el generador declara un script), `docs/CUSTOMIZATION.md` y su espejo EN (una línea sobre cómo regenerar), `agent-kits/shared/copias.json` (si aplica)
- **Verificación**:
  - `python scripts/check-handbook.py` → exit 0
  - `pytest -q tests/test_handbook_integrity.py tests/test_handbook_build.py tests/test_npm_payload.py` → todo passed
  - El generador no instala nada ni descarga navegadores: usa Node, Puppeteer, markdown-it y Mermaid ya instalados, por rutas explícitas

**Criterios de aceptación**
- [x] El generador está en el repo con sus tests y no amplía las dependencias de ejecución del plugin (solo herramientas de autoría opcionales).
- [x] Las ediciones de `output/pdf/` corresponden a las fuentes de HEAD y `check-handbook.py` sale en verde.
- [x] El test de npm de las ediciones PDF sale en verde.

**Evidencia (T-38, clave de medición `plugin-audit-2/T-38`)**

RED: `python scripts/check-handbook.py` → exit 1 con `source_changed:docs/guides/atlassian.md`, `source_changed:docs/reference/atlassian.md` y `source_changed:agent-kits/shared/modules.json` (el rojo actual desde T-03), y `tests/test_npm_payload.py::test_npm_contains_pdf_editions_linked_from_its_readme` con el mismo `sha256` de fuente ≠ manifiesto · 2026-11-12.

- **Bloque archivado** «T-38 — ajo: se traen de la rama» — LITERAL (bytes sin cambios) en [execution-history.md](execution-history.md) · SHA-256 `abc99afdb1479ba41974d213d9ef4981c8e78df694574f85730d4490550f39d8`. Tarea cerrada.

- **Bloque archivado** «T-38 — N: python scripts/build-h» — LITERAL (bytes sin cambios) en [execution-history.md](execution-history.md) · SHA-256 `d9084c963a691a39fd67fcd98750059820d3cd6231c0ebd7996adcf6893c32fd`. Tarea cerrada.

## Fase 2 — Retirada decidida (Kwipu, Graphiti, plugin-dev)

**Estado**: completado · **Est.**: 32h humanas · **Real**: ≈ 3.1h IA medidas (T-08 1.43 + T-09 0.4 + T-10 1.33 + T-11 0.35; las ventanas de T-08 y T-10 se solapan) · 1600 € · 2100k tokens · Decidida por el usuario el 2026-11-10. Nota de `scope-check.py`: sus 6 «criterios aprobados alterados» de T-08, T-10 y T-11 son la replanificación del usuario del 2026-11-19 (commit `21ad63f`), posterior a la base `fb3bb37`; no los ha tocado quien los cumple. Pendiente (usuario): la verificación manual M-B de T-11.

### T-08 — Retirar Kwipu y Graphiti: código, tests y configuración (decidido)

- **Descripción**: Primera mitad de la retirada decidida (la segunda, T-09, es documentación). Antes de borrar se anota en `testing/retirada.md` el commit recuperable (`git rev-parse HEAD`; hoy `129dbeb`, y la release 3.2.3). Se borran 39 ficheros de `skills/knowledge-services/` (18.287 líneas medidas: código 7.351, test 8.494, fixtures 1.963, docs 479) y `tests/test_graphiti_model.py` (418). Se edita el resto: `capabilities.py` pierde `_kwipu_*` y `_graphiti_*` (`:243-470`), `knowledge-schema.py` su validación de backends, y las claves `routing.kwipu|graphiti` salen de plantilla, schema y taxonomía por defecto. TRAMPA: `tests/test_graphiti_security.py` (2.953 líneas) NO se borra entero: guarda el escáner «ningún hook hace red» que cargan `test_hook_launcher_security.py` y `hook-budget.test.mjs`; se renombra `tests/test_hook_network_egress.py` y solo se borran sus ≈718 líneas Graphiti-específicas (clasificación por nombre de test; se revisa al ejecutar). El cliente MCP de `graphiti.py` no se extrae: sin consumidor, se recupera del commit anotado.
- **Changelog**: Cambio rompedor, versión mayor: se retiran los backends Kwipu y Graphiti; la memoria local de docs/knowledge sigue igual.
- **Estado**: completado
- **Cerrada**: 2026-11-19
- **Tiempo humano**: est. 14h · real —
- **Tiempo IA (ejec.)**: est. 3.5h · real 1.43h (medido, `plugin-audit-2/T-08`; ventana de 1h 26m compartida con el trabajo anticipado de T-10)
- **Archivos**: **Se borran (35):** `skills/knowledge-services/backends/{graphiti,graphiti_model,graphiti_provenance,graphiti_providers,graphiti_publication,graphiti_rebuild,graphiti_scope,markdown_export}.py`, `skills/knowledge-services/scripts/{_mcp_fake,kwipu-project-add}.py`, `skills/knowledge-services/scripts/test_{backend_graphiti,backend_markdown_export,backend_markdown_read,backend_markdown_http,graphiti_*,kwipu_metadata,kwipu_project_add}.py`, `skills/knowledge-services/scripts/fixtures/graphiti/`, `skills/knowledge-services/scripts/fixtures/kwipu-*.json`, `tests/test_graphiti_model.py`. **Se divide:** `tests/test_graphiti_security.py` → `tests/test_hook_network_egress.py` (nuevo nombre). **Se editan (código y config):** `agent-kits/shared/{capabilities,knowledge-schema,knowledge-taxonomy-local}.py` (solo claves y funciones de backend; `outbox.py` solo cambia un comentario de cabecera), `agent-kits/shared/copias.json`, `agent-kits/shared/templates/taxonomy.json`, `agent-kits/shared/schemas/taxonomy.schema.json`, `skills/knowledge-services/scripts/knowledge-sync.py` (2 menciones), `skills/plugin-panel/scripts/panel_data.py`, `skills/plugin-panel/assets/{console-context,page-memoria}.js`. **Se editan (tests, 30):** `agent-kits/shared/test_{capabilities,doctor,knowledge_schema,knowledge_routing,knowledge_derivative_surface}.py`, `skills/knowledge-services/scripts/test_{knowledge_sync,backends_init,backend_verification}.py`, `skills/knowledge-category-template/scripts/test_category_template.py`, `tests/{memoria_fixture,test_audit_journal,test_audit_knowledge,test_console_encoding,test_control_center_http,test_knowledge_approved_retrieval,test_knowledge_candidates,test_knowledge_find,test_knowledge_prompt_split,test_knowledge_router,test_knowledge_router_read,test_knowledge_services,test_panel_data,test_panel_fix4,test_panel_memoria_fix1,test_private_state_dirs,test_training_data_services,test_hook_launcher_security}.py`, `tests/test_panel_memoria_ui.py`, `tests/hook-budget.test.mjs` (comentario), `interop/**` (regenerado). **Añadidos al ejecutar (nota 2026-11-19):** `skills/knowledge-services/backends/__init__.py` (mensaje «retirado»: `RETIRADOS`, `VERSION_RETIRADA`), `docs/roadmap/2026-11-10-plugin-audit-2/testing/retirada.md`, `agent-kits/shared/{knowledge-find,knowledge-local,doctor,outbox}.py` (el router deja de derivar `group_id`; comentarios), `agent-kits/shared/{test_knowledge_routing.py,fixtures/derived-read.json}` (renombrada de `graphiti-derived-read.json`), `skills/knowledge-services/{SKILL.md,backends/README.md,references/project-integration.md}` (reescritos como marco sin adaptadores: sin ello el paquete portable cita ficheros borrados), `skills/knowledge-services/scripts/test_backend_verification.py` (reescrita sobre el adaptador de prueba), `skills/knowledge-services/scripts/test_manifest_publication.py` (borrada: probaba la finalización del manifiesto Windows del adaptador Kwipu), `tests/{test_knowledge_router_read,test_audit_knowledge,test_audit_journal,test_hook_network_egress}.py`, `tests/fixtures/opencode-v2-agent-contract.json`, `skills/knowledge-category-template/scripts/test_category_template.py`, `.gitignore`. **No se toca:** `skills/training-data-services/**` (congelada; su clave `bridge_to_kwipu` la retira T-32 si se aprueba), `.claude/knowledge-services/taxonomy.json` (local del usuario, ver «acciones»). **Añadidos en fix1/fix2 (nota):** `tests/test_sync_write_gate.py` (puerta CA-05 restaurada).
- **Runtimes**: Sin diferencia por runtime en lo que se borra (Python común). En `interop/` desaparecen las menciones del agente `knowledge-curator` en Codex y OpenCode; el instalador y los manifiestos no citan los backends (0 menciones en `install/`).
- RED: `test_registro_base_declara_knowledge_gate_y_training_sin_backends_retirados` falló con `AssertionError` (el registro aún declaraba `kwipu` y `graphiti`) y `test_backend_retirado_sale_con_mensaje_retirado_sin_traceback[kwipu-markdown-export|graphiti-graphiti|otro-kwipu]` falló con `assert 1 == 2` / «no se encontró un adaptador» (sin «retirado») · 2026-11-19 (commit `8b68ec3`)
- **Evidencia**: archivada LITERALMENTE (bytes sin cambios) en [execution-history.md](execution-history.md), sección «Archivado 2026-11-26 — Evidencia de T-08» · SHA-256 `67b226f0e103e86ce2e56df199b65462ff0a2d5d71340fb187ec676bcc09a8ae`. Tarea cerrada; se movió por el tope de lectura de 256 KiB.
- **Verificación**:
  - `git grep -il -E "graphiti|kwipu" -- agent-kits skills tests install hooks scripts evals` → solo `skills/training-data-services/**` y las menciones declaradas en `testing/retirada.md` (rojo antes: ≈75 ficheros)
  - `pytest -q tests/test_hook_network_egress.py tests/test_hook_launcher_security.py tests/test_copias_declaradas.py tests/test_knowledge_router.py tests/test_knowledge_find.py tests/test_panel_data.py tests/test_panel_memoria_fix1.py agent-kits/shared skills/knowledge-services/scripts` → verde (rojo antes: un test nuevo de `test_capabilities.py` exige que el registro ya no declare `kwipu` ni `graphiti` y que `knowledge-sync.py --backend kwipu` falle con «retirado»)
  - `node --test tests/hook-budget.test.mjs` → verde; `python -m pytest --collect-only -q tests/test_hook_network_egress.py` → el número de tests es el de antes menos los Graphiti-específicos listados en `testing/retirada.md`
  - `wc -l` antes y después, anotado en `testing/retirada.md`
  - puertas de runtimes (cabecera) → verde

**T-08 fix1 y fix2** — archivado LITERALMENTE (bytes sin cambios: RED, GREEN, gaps corregidos y verificaciones) en [execution-history.md](execution-history.md), sección «Archivado 2026-11-24 — T-08 fix1 y fix2» · SHA-256 `108652b2944cf5330a86bd82495ae9aad5187dffff0fcc836721b9bf89275645`. Tarea cerrada; se movió el 2026-11-24 por el tope de lectura de 256 KiB.

**Criterios de aceptación**
- [x] No queda código ni test de Kwipu o Graphiti fuera de `skills/training-data-services/`; `knowledge-sync.py --backend kwipu|graphiti` y una taxonomía que los declare fallan con un mensaje claro («retirado en la versión X; ver CHANGELOG»).
- [x] La suite «ningún hook hace red» sigue íntegra con su nuevo nombre (mismos tests menos los Graphiti-específicos, listados en `testing/retirada.md`) y `test_hook_launcher_security.py` y `hook-budget.test.mjs` apuntan al fichero nuevo.
- [x] `capabilities.py` sin `_kwipu_*` ni `_graphiti_*`; `/doctor` y el panel de memoria funcionan sin backends; `copias.json` y `test_copias_declaradas.py` coherentes.
- [x] Los tests de router (`test_knowledge_router*.py`) siguen en verde con un adaptador de prueba (el marco se conserva, T-10 revisada 2026-11-19).

### T-09 — Retirar Kwipu y Graphiti: documentación, ejemplos y evals (decidido)

- **Descripción**: Segunda mitad de la retirada. De los 137 ficheros con menciones: 37 se borran, 1 se divide (T-08), 96 se editan, 2 son PDF generados y 1 es config local del usuario (cifras y criterio en el plan). Aquí se borran las guías de Graphiti (ES y EN) y `kwipu-adapter.md`; se editan 38 docs y READMEs, ejemplos, `knowledge-curator`, `/setup`, `/doctor`, `phase4-knowledge-gate.md`, 3 `SKILL.md` y 3 casos de evals; los CHANGELOG declaran el cambio rompedor. ADR-020, ADR-021 y una nota en ADR-018 se proponen con `knowledge-curation.py propose`.
- **Changelog**: Se retira la documentación, los ejemplos y los pasos de /setup y /doctor de Kwipu y Graphiti.
- **Estado**: completado
- **Cerrada**: 2026-11-19
- **Tiempo humano**: est. 7h · real —
- **Tiempo IA (ejec.)**: est. 1.7h · real 0.4h (medido, `plugin-audit-2/T-09`)
- **Dependencias**: T-08
- **Archivos**: **Se borran:** `docs/{,en/}knowledge-services-graphiti.md`, `skills/knowledge-services/references/kwipu-adapter.md`. **Docs ES y EN (38):** `README.md`, `README.es.md`, `CLAUDE.md`, `docs/{CODE_CONTEXT,CONVENTIONS,CUSTOMIZATION,FLOWS,INTEROP,MEMORY-PORTABILITY,PLUGIN-PANEL,README}.md`, `docs/en/{CODE_CONTEXT,CONVENTIONS,CUSTOMIZATION,FLOWS,INTEROP,MEMORY-PORTABILITY,PLUGIN-PANEL,README}.md`, `docs/agents/{CONTRACTS,ROLES,knowledge-curator}.md`, `docs/guides/{audit-remediation,dashboard,knowledge-categories,memory,quality-playbook,subscription-efficiency}.md`, `docs/en/guides/{audit-remediation,dashboard,knowledge-categories,memory,product}.md`, `docs/reference/product.md`, `docs/en/reference/{doctor,product}.md`. **Ejemplos y config versionada:** `docs/examples/integrations/memory.json`, `docs/examples/memory/taxonomy.json`, `.gitignore` (línea `kwipu-export/`; `*-export/` se queda). **Piezas:** `agents/knowledge-curator.md`, `commands/{setup,doctor}.md`, `agent-kits/dev-cycle/references/phase4-knowledge-gate.md`, `agent-kits/shared/{README,doctor-reference}.md`, `skills/knowledge-services/{SKILL.md,backends/README.md,references/project-integration.md}`, `skills/{knowledge-category-template,plugin-panel,training-data-services}/SKILL.md` (solo prosa), `evals/cases/{command-setup,skill-knowledge-category-template,skill-knowledge-services}.json`, `CHANGELOG.md`, `CHANGELOG.es.md`, `interop/**` (regenerado). **Añadidos al ejecutar (nota 2026-11-19):** `docs/{,en/}guides/memory.md` (W-20 pasa a «Conectar un servicio de memoria propio»; W-22 deja de ser Graphiti y pasa a «Elegir y retirar integraciones», porque el generador del manual exige workflows contiguos), `docs/{,en/}reference/doctor.md` (ES en `agent-kits/shared/doctor-reference.md`), `agent-kits/shared/{README.md,doctor-reference.md}`, `docs/agents/{ROLES,CONTRACTS,knowledge-curator}.md` (filas E45 y E55 retiradas, E16/E18/E60 generalizadas), `docs/guides/{audit-remediation,dashboard,knowledge-categories,quality-playbook,subscription-efficiency}.md` (+ espejos EN), `skills/training-data-services/SKILL.md` (una frase), `tests/fixtures/opencode-v2-agent-contract.json` (descripción de `knowledge-curator`). **No se editan:** `output/pdf/custom-agents-manual-operativo.pdf` y `output/pdf/guia-resultados-calidad-custom-agents.pdf` (binarios generados; se regeneran, ver «acciones»).
- **Runtimes**: Los textos de `/setup` y `/doctor` se exportan a Codex (`command-skills/custom-agents-setup`, `custom-agents-doctor`) y a OpenCode (`commands/`): se regeneran sin los pasos; sin diferencia de conducta.
TDD n/a: documentación, ejemplos y evals sin código testeable; el rojo medible fue la búsqueda de la verificación (`git grep -il -E "graphiti|kwipu"` fuera de registros → 95 ficheros tras T-08, 7 ahora) y `evals/check.py` como puerta · 2026-11-19
- **Evidencia**: archivada LITERALMENTE (bytes sin cambios) en [execution-history.md](execution-history.md), sección «Archivado 2026-11-26 — Evidencia de T-09» · SHA-256 `35372f378dc5b43862ee036c20c0eb3b8207955bb3d74ad56367aa5cfaeefe44`. Tarea cerrada; se movió por el tope de lectura de 256 KiB.
- **Verificación**:
  - `git grep -il -E "graphiti|kwipu" -- . ':!docs/roadmap' ':!docs/knowledge' ':!CHANGELOG*' ':!output' ':!interop' ':!.claude' ':!skills/training-data-services'` → vacío (rojo antes: ≈95 ficheros)
  - `python evals/check.py` → exit 0 (sin enlaces ni rutas citadas inexistentes)
  - `grep -n -i "cambio rompedor\|breaking" CHANGELOG.md CHANGELOG.es.md` → ambas lo declaran, con la versión mayor
  - puertas de runtimes (cabecera) → verde

**T-09 fix1 y fix2** — archivado LITERALMENTE (bytes sin cambios: RED, GREEN, gaps corregidos y verificaciones) en [execution-history.md](execution-history.md), sección «Archivado 2026-11-24 — T-09 fix1 y fix2» · SHA-256 `6d5a8876fb7626570b4cc59854d7657efc4db267354da1f4eae117686a416941`. Tarea cerrada; se movió el 2026-11-24 por el tope de lectura de 256 KiB.

**Criterios de aceptación**
- [x] Docs ES y EN sin menciones de Kwipu ni Graphiti, con sus espejos en el mismo cambio; `/setup` sin paso 5-sexies de Kwipu/Graphiti y `/doctor` sin sus comprobaciones.
- [x] Los dos CHANGELOG declaran el cambio rompedor, qué se retira, cómo migrar (memoria local o Kairos) y el commit recuperable.
- [x] ADR-020, ADR-021 y la nota de ADR-018 quedan propuestos por el servicio de memoria (no a mano).

### T-10 — Conservar el marco de knowledge-services sin adaptadores incluidos (revisado 2026-11-18)

- **Descripción** (replanificada 2026-11-19 tras la revisión del 2026-11-18): el marco de `knowledge-services` se queda **sin adaptadores incluidos**: `backends/__init__.py` (cargador por `type`, contrato de 6 funciones `health/plan/apply/verify/rebuild/revoke`, `AdaptadorNoDisponible` fail-closed, `_TIPO_VALIDO_RE`), `knowledge-sync.py` (576 líneas; `routing` fail-closed y `outbox.py`), `REGISTRO`/`registrar()` de `capabilities.py` y la lectura `knowledge-find.py --intent`/`--backends-dir` (sin backend declarado devuelve solo lo local). Hoy sus 5 suites (`test_{backends_init,backend_verification,knowledge_sync,knowledge_sync_replay,manifest_publication}.py`) se apoyan en `markdown_export` (Kwipu), que T-08 borra: se reapuntan a un **adaptador de prueba** que vive en `fixtures/` y se carga por el parámetro `directorios` del cargador (nunca desde `backends/`, para que el plugin siga sin adaptadores incluidos). Se añade la guía «Cómo añadir un backend» (contrato, convención `type → backends/<type>.py` o directorio extra, routing, config en `taxonomy.json`, verificación con `/doctor`), y la skill/`/setup`/`/doctor` dejan de prometer Kwipu o Graphiti: dicen «sin backends incluidos; ver la guía». El adaptador MCP genérico NO entra aquí: llega con la iniciativa de Kairos.
- **Decidido por el usuario el 2026-11-10**: opción (b): el marco se retira y la iniciativa de Kairos lo recupera del commit anotado en T-08.
- **Revisado por el usuario el 2026-11-18 (supersede la opción (b))**: el marco **se conserva**. El plugin debe permitir enchufar cualquier MCP de memoria externo (Kwipu, Kairos u otro) y no fijarse a Kairos. Se quedan el contrato de 6 funciones, la carga de adaptadores por `type`, el `routing` fail-closed, `knowledge-sync.py`, `outbox.py` y `REGISTRO`/`registrar()` de `capabilities.py`, sin adaptadores incluidos, con sus tests sobre el adaptador de prueba y una guía de «cómo añadir un backend». T-08 y T-09 solo quitan los adaptadores concretos de Kwipu y Graphiti. El adaptador MCP genérico (mapa de herramientas, configurable en `/setup`) llega con la iniciativa de Kairos. Orden: la retirada T-08..T-10 se adelanta y va justo después de cerrar la Fase 1. Descripción, Archivos, Verificación y criterios replanificados el 2026-11-19.
- **Changelog**: El marco de knowledge-services se conserva sin adaptadores incluidos: cualquier MCP de memoria externo se puede añadir como backend.
- **Estado**: completado
- **Cerrada**: 2026-11-19
- **Tiempo humano**: est. 6h · real —
- **Tiempo IA (ejec.)**: est. 1.5h · real 1.33h (medido, `plugin-audit-2/T-10`; su ventana se solapa con la de T-08 porque el adaptador de prueba y la reapuntada de las suites se hicieron ANTES de borrar `markdown_export`, para no dejar el árbol en rojo)
- **Dependencias**: T-08
- **Archivos**: **Se crean:** `skills/knowledge-services/scripts/fixtures/adaptador_prueba.py` (las 6 funciones, en memoria, deterministas), `skills/knowledge-services/references/add-backend.md` (guía; espejo EN si la guía entra en `docs/en/`). **Se editan:** `skills/knowledge-services/{SKILL.md,backends/README.md,references/project-integration.md}`, `skills/knowledge-services/scripts/test_{backends_init,backend_verification,knowledge_sync,knowledge_sync_replay,manifest_publication}.py` (adaptador de prueba en vez de `markdown_export`), `agent-kits/shared/capabilities.py` (solo si queda una referencia a los adaptadores retirados), `agent-kits/shared/test_capabilities.py`, `evals/cases/skill-knowledge-services.json` (description real), `docs/{,en/}guides/memory.md` (enlace a la guía), `interop/**` (regenerado). **Añadidos al ejecutar (nota 2026-11-19):** `skills/knowledge-services/scripts/test_backends_init.py` (nuevo test de la guía y de que `backends/` no trae adaptadores), `commands/{setup,doctor}.md`, `agent-kits/shared/doctor-reference.md` y `docs/en/reference/doctor.md` (citan la guía), `docs/{,en/}guides/memory.md` (enlace a la guía, W-20), `skills/knowledge-services/references/project-integration.md`. `test_manifest_publication.py` se BORRA en vez de reapuntarse: probaba la finalización del manifiesto Windows (`_retryable_manifest_error`, lector nativo con `CreateFileW`) del adaptador Kwipu; el adaptador de prueba no tiene ese comportamiento y el diario de recuperación del marco lo cubre `test_knowledge_sync_replay.py` (parcial + reanudación). El adaptador de prueba guarda su estado en una carpeta (`cfg["dir"]`), no «en memoria»: el cargador relee el módulo en cada corrida y las suites de reanudación necesitan que el estado sobreviva entre llamadas. **No se borra:** nada del marco; `outbox.py`, el journal y `knowledge-find.py --intent` quedan intactos. **Añadidos en fix1/fix2 (nota):** `skills/knowledge-services/scripts/test_adaptador_prueba_contencion.py` (contención del adaptador de prueba).
- **Runtimes**: Sin diferencia por runtime: el marco es Python común; en `interop/` la skill sigue exportándose (Codex por el bundle, OpenCode por el índice).
- RED: `test_el_plugin_no_incluye_adaptadores_en_backends` falló con `AssertionError: ['__init__.py', 'graphiti.py', …]` (8 adaptadores en `backends/`) en el commit `a0a6696`, deliberadamente rojo hasta el borrado de T-08; y `test_la_guia_add_backend_existe_y_la_citan_la_skill_setup_y_doctor_sin_prometer_sustitutos` falló con `assert False` sobre `os.path.isfile(…/add-backend.md)` al retirar la guía (y pasó al restaurarla) · 2026-11-19
- **Evidencia**: archivada LITERALMENTE (bytes sin cambios) en [execution-history.md](execution-history.md), sección «Archivado 2026-11-26 — Evidencia de T-10» · SHA-256 `bbc4282a7edfc9ebb258fa53489d5ec2833505133621df01dd9969c2eddb20f9`. Tarea cerrada; se movió por el tope de lectura de 256 KiB.
- **Verificación**:
  - `pytest -q skills/knowledge-services/scripts agent-kits/shared/test_capabilities.py tests/test_knowledge_find.py tests/test_knowledge_router.py tests/test_knowledge_router_read.py tests/test_knowledge_services.py tests/test_hook_network_egress.py` → verde (rojo antes: tras T-08 las 5 suites del marco fallan al no encontrar `markdown_export`)
  - `git ls-files skills/knowledge-services/backends` → solo `__init__.py` y `README.md` (el plugin no incluye adaptadores)
  - un `taxonomy.json` que declare `type: kwipu` o `graphiti` → `knowledge-sync.py` sale con exit 2 y el mensaje «adaptador no disponible … ver add-backend.md», sin traceback; uno que declare el adaptador de prueba por `directorios` → `plan/apply/verify` en verde
  - puertas de runtimes (cabecera) → verde

**T-10 fix1 y fix2** — archivado LITERALMENTE (bytes sin cambios: RED, GREEN, gaps corregidos y verificaciones) en [execution-history.md](execution-history.md), sección «Archivado 2026-11-24 — T-10 fix1 y fix2» · SHA-256 `d7950dbe26c076f0497418cd41b647a4950a8bf76ab4484ce3d646be1d900449`. Tarea cerrada; se movió el 2026-11-24 por el tope de lectura de 256 KiB.

- **Bloque archivado** «Fix1 de la tanda D2 (revisión de dos len» — LITERAL (bytes sin cambios) en [execution-history.md](execution-history.md) · SHA-256 `076590f4a2a94813af460123ff0e09d79263d5b85ca3c4c277bc8bae0c32b5f8`. Tarea cerrada.

**Criterios de aceptación**
- [x] El marco (cargador, contrato de 6 funciones, routing fail-closed, `knowledge-sync.py`, outbox, `REGISTRO`/`registrar()`, `knowledge-find --intent`) sigue funcionando y probado, sin ningún adaptador concreto en `backends/`.
- [x] Sus tests usan un adaptador de prueba fuera de `backends/`, cargado por `directorios`; ninguno depende de Kwipu ni de Graphiti.
- [x] Existe la guía «Cómo añadir un backend» y la skill, `/setup` y `/doctor` la citan en vez de prometer backends concretos; nada promete Kairos.

### T-11 — Generalizar plugin-dev en `project-extensions`: crear piezas en cualquier proyecto (replanificada por el usuario el 2026-11-19)

- **Descripción**: Supersede «sacar plugin-dev del plugin distribuido» (decisión del usuario 2026-11-19: sin una skill de autoría, quien usa el plugin no tiene cómo añadir agentes, skills, comandos, hooks, tools o MCP). `plugin-dev` (691 líneas) está escrita para ESTE repo (24 menciones a `lint_plugin.py`, `export-interop.py`, `agent-kits/`, CHANGELOG, `release.py`) y en un proyecto consumidor da instrucciones que no aplican. Se convierte en la skill distribuida **`project-extensions`**: crea piezas en el proyecto del usuario, en la carpeta y formato de cada runtime según la tabla de `docs/PROJECT-EXTENSIONS.md` (Claude Code `.claude/{agents,skills,commands}/`, Codex `.codex/agents/*.toml` + `.agents/skills/`, OpenCode `.opencode/{agents,commands,tools}/` + `.agents/skills/` o `.claude/skills/`; MCP en `.mcp.json`, `.codex/config.toml` u `opencode.json`), pregunta para qué runtimes, nunca escribe en la caché del plugin y al terminar comprueba con `agent-kits/shared/project-pieces.py` que la pieza aparece en el inventario (lo que ven `/work-context` y el panel). Conserva lo genérico de plugin-dev (árbol de decisión de piezas, frontmatter y tools mínimos, description con disparadores, `SKILL.md` corto + `references/`, scripts deterministas con tests, degradar sin bloquear, anti-patrones) y mueve lo propio de este repo (linter, interop, espejos EN/ES, CHANGELOG, `release.py`, `docs/agents/`, `CONTRIBUTING.md`) a `references/custom-agents-repo.md`, que solo se lee al trabajar en este repositorio. Nada va a `.claude/` del repo.
- **Changelog**: plugin-dev pasa a llamarse project-extensions y sirve en cualquier proyecto: crea agentes, skills, comandos, hooks, tools y MCP propios para Claude Code, Codex y OpenCode.
- **Estado**: completado
- **Cerrada**: 2026-11-19
- **Tiempo humano**: est. 9h · real —
- **Tiempo IA (ejec.)**: est. 2.5h · real 0.35h (medido, `plugin-audit-2/T-11`)
- **Archivos**: `skills/plugin-dev/**` → `skills/project-extensions/**` (`SKILL.md` ≤ 200 líneas; `templates/` por runtime: agente Claude/OpenCode `.md`, agente Codex `.toml`, skill, comando, hook, tool OpenCode, entrada MCP; `references/{piece-boundaries,claude-code-contracts,tool-observation-contracts,persistent-workflows,architecture-diagnostics}.md` revisadas a genérico; `references/custom-agents-repo.md` nuevo), `agent-kits/shared/{README.md,capability-selection.md,modules.json,rationalization-table.md,skill-index.py}`, `scripts/{export-skills,lint_plugin}.py`, `tests/{test_export_skills,test_session_context}.py`, `tests/test_project_extensions_skill.py` (nuevo), `evals/cases/skill-plugin-dev.json` → `evals/cases/skill-project-extensions.json`, `evals/cases/skill-changelog-sync.json`, `.github/ISSUE_TEMPLATE/pieza-nueva.yml`, `github-templates.MANUAL-COPY/ISSUE_TEMPLATE/pieza-nueva.yml`, `hooks/session-journal.sh` (comentario), `CLAUDE.md`, `CONTRIBUTING.md`, `README.md`, `README.es.md`, `docs/{PROJECT-EXTENSIONS,CUSTOMIZATION,INSTALL,INTEGRATION-ROADMAP,README,observability}.md`, `docs/en/{PROJECT-EXTENSIONS,CUSTOMIZATION,INSTALL,INTEGRATION-ROADMAP,README,observability}.md`, `docs/agents/ROLES.md`, `docs/guides/quality-playbook.md`, `.claude-plugin/{plugin,marketplace}.json` (si listan skills), `interop/**`, `.codex-plugin/plugin.json` y `.agents/plugins/marketplace.json` (regenerados) **Añadido en fix2 (nota):** `tests/test_project_pieces.py` (aviso de línea de frontmatter sin clave) y `agent-kits/shared/project-pieces.py`.
- **Archivos añadidos al ejecutar (nota 2026-11-19)**: `skills/project-extensions/templates/*` (las 14 plantillas: agente Claude/OpenCode/Codex, skill, comando Claude/OpenCode, hook `settings.json` + script informativo, tool OpenCode, MCP Claude/Codex/OpenCode) y `references/verify-inventory.md` (nuevo: cómo localizar y leer `project-pieces.py`, para que `SKILL.md` no cite `agent-kits/`); `agent-kits/shared/copias.json` (el rango del bloque `imports_de_cabecera` de `scripts/export-skills.py` bajó una línea); `docs/guides/memory.md` y su espejo EN (W-22 pasa a «Elegir y retirar integraciones»: el generador del manual exige workflows contiguos); `output/pdf/**` (regenerado una sola vez al cierre de la fase, como manda T-38); `evals/cases/skill-project-extensions.json` (5 casos, incl. el del repo). `export-skills.py` ya NO excluye la skill: viaja en el paquete portable (con `references/custom-agents-repo.md` sin rutas `scripts/…` que no existen allí).
- **Runtimes**: La skill viaja en los tres (Claude y Codex por el bundle, OpenCode por el índice exportado). Lo que crea depende del runtime elegido por el usuario; para Codex los comandos no tienen carpeta de proyecto (se dice, no se inventa), para Claude las tools no tienen ejecutor genérico (se crea el script y se declara en el agente).
- RED: `pytest -q tests/test_project_extensions_skill.py` → `11 failed in 5.90s` (no existía `skills/project-extensions/`: falla la forma de la skill, las plantillas de los tres runtimes, la tabla de rutas, la cita desde `CONTRIBUTING.md`/`CLAUDE.md` y la ausencia de `plugin-dev`) · 2026-11-19 (commit `036a5c6`)
- **Evidencia**: archivada LITERALMENTE (bytes sin cambios) en [execution-history.md](execution-history.md), sección «Archivado 2026-11-26 — Evidencia de T-11» · SHA-256 `a1a32c85ef6e8b6480822cc15ffdedc5828a8ebe21c05f7439a903ac3fb8a9c6`. Tarea cerrada; se movió por el tope de lectura de 256 KiB.
- **Verificación**:
  - `pytest -q tests/test_project_extensions_skill.py` → verde (rojo antes: no existe `skills/project-extensions/`; el test genera con las plantillas, en un proyecto temporal, un agente, una skill y un comando para cada runtime y exige que `project-pieces.py` los inventaríe sin avisos)
  - `git grep -l "plugin-dev" -- . ':!docs/roadmap' ':!docs/knowledge' ':!CHANGELOG*'` → vacío; `wc -l skills/project-extensions/SKILL.md` ≤ 200
  - `grep -c -E "lint_plugin|export-interop|release.py|agent-kits/" skills/project-extensions/SKILL.md` → 0 (lo propio del repo vive en `references/custom-agents-repo.md`)
  - `pytest -q tests/test_export_skills.py tests/test_session_context.py tests/test_export_interop.py tests/test_skill_size.py` → verde · `python evals/check.py` → exit 0 · `python scripts/lint_plugin.py` → 0 errores
  - puertas de runtimes (cabecera) → verde
  - Pendiente (usuario) — lectura (manual, sesión real; M-B) → en un proyecto con el plugin instalado, «crea un agente para revisar SQL» dispara `project-extensions` en Claude Code, Codex y OpenCode y la pieza aparece en `/work-context`

**T-11 fix1 y fix2** — archivado LITERALMENTE (bytes sin cambios: RED, GREEN, gaps corregidos y verificaciones) en [execution-history.md](execution-history.md), sección «Archivado 2026-11-24 — T-11 fix1 y fix2» · SHA-256 `b98fd76e198cba3c031deadd0d9fca0740fc9a7220370430f19463088ccb9984`. Tarea cerrada; se movió el 2026-11-24 por el tope de lectura de 256 KiB.

**Criterios de aceptación**
- [x] `skills/project-extensions/` existe y `skills/plugin-dev/` no; sus disparadores son genéricos («crea un agente/skill/comando/hook», «añade un MCP al proyecto») y no citan rutas de este repo.
- [x] Crea agentes, skills, comandos, hooks, tools y MCP en la carpeta y formato de cada runtime de la tabla de `docs/PROJECT-EXTENSIONS.md`, nunca en la caché del plugin, y verifica la pieza con `project-pieces.py`.
- [x] Las reglas propias de este repo están en `references/custom-agents-repo.md` y la skill solo lo lee dentro de custom-agents; `CONTRIBUTING.md` y `CLAUDE.md` apuntan a él.

**Puerta de runtimes de la fase 2** — archivado LITERALMENTE (bytes sin cambios: RED, GREEN, gaps corregidos y verificaciones) en [execution-history.md](execution-history.md), sección «Archivado 2026-11-24 — Puerta de runtimes de la fase 2» · SHA-256 `e0692797dfc9ddb3771a97948d6c1c4ddaa938a187678b70df9fc241120e4762`. Tarea cerrada; se movió el 2026-11-24 por el tope de lectura de 256 KiB.

### T-41 — Borrar los restos de Kwipu y Graphiti del código vivo (decidido por el usuario el 2026-11-26)

- **Descripción**: T-08 y T-09 retiraron los adaptadores, pero el código vivo aún los nombra. El cargador de `knowledge-services` mantiene `RETIRADOS = ("kwipu", "graphiti", "markdown-export")` con un mensaje propio de «retirado», el panel (`panel_data.py`) lee esa constante, y unos 15 tests y fixtures los citan (asserts sueltos de «no aparece», plantillas 3.x con esos `type`, un test que lee el ledger histórico `2026-09-15-graphiti-memory`). El usuario decide (2026-11-26) que todo lo relacionado con Graphiti y Kwipu se elimina porque ya no existen: un `type` desconocido recibe el mismo mensaje que cualquier adaptador ausente, sin lista de retirados. Quedan como se escribieron los registros fechados (`docs/roadmap/**`, `docs/knowledge/**`, secciones publicadas del CHANGELOG) y la entrada `[Unreleased]`/`[Sin publicar]` que anuncia la retirada a quien actualice. Los asserts dispersos se sustituyen por UN test de no regresión que recorre el árbol vivo con una lista blanca de esas rutas históricas (es el único sitio que puede nombrarlos). El test que lee el ledger histórico pasa a una fixture copiada, sin el nombre en el test.
- **Changelog**: El cargador de backends de memoria ya no conserva una lista de backends retirados: un `type` sin adaptador recibe siempre el mismo aviso.
- **Estado**: completado
- **Cerrada**: 2026-12-03
- **Tiempo humano**: est. 2h · real —
- **Tiempo IA (ejec.)**: est. 0.6h · real 0.41h (medido)
- **Archivos**: `skills/knowledge-services/backends/__init__.py`, `skills/knowledge-services/backends/README.md`, `skills/knowledge-services/scripts/test_knowledge_sync.py`, `skills/plugin-panel/scripts/panel_data.py`, `tests/test_panel_data.py`, `agent-kits/shared/test_capabilities.py`, `agent-kits/shared/test_doctor.py`, `agent-kits/shared/test_knowledge_schema.py`, `agent-kits/shared/test_knowledge_portability.py`, `agent-kits/shared/test_task_brief.py`, `agent-kits/shared/fixtures/**`, `skills/training-data-services/scripts/test_case_schema.py`, `tests/test_knowledge_router.py`, `tests/test_knowledge_router_read.py`, `tests/test_hook_network_egress.py`, `tests/test_sync_write_gate.py`, `tests/test_doctor_notes_in_docs.py`, `tests/fixtures/dev-cycle-modular-replacements.json`, `tests/test_retired_backends_absent.py`, `CHANGELOG.md`, `CHANGELOG.es.md`, `skills/knowledge-services/SKILL.md`, `skills/knowledge-services/references/add-backend.md` y `skills/plugin-panel/assets/page-memoria.js` (añadidos: decían que un `type` retirado recibía «retirado» y la página pintaba esa situación), `tests/test_knowledge_services.py` (añadido: su lista de términos de red citaba el módulo del adaptador retirado). Añadidos fix1: `agent-kits/shared/doctor-reference.md`, `docs/en/reference/doctor.md`, `docs/README.md`, `docs/en/README.md` (gap 2: describían el aviso «retirado»), `docs/TOKEN-EFFICIENCY.md` + `docs/en/TOKEN-EFFICIENCY.md` (cifra medida de `doctor-reference.md`, `test_f4fix2_misc`), `tests/test_panel_memoria_ui.py` (gap 10: arnés Node de la página)
- **Verificación**:
  - `pytest -q -p no:xdist tests/test_retired_backends_absent.py` → `passed` (rojo antes: lista las rutas vivas que aún nombran kwipu, graphiti o markdown-export)
  - `git grep -ilE "kwipu|graphiti|markdown-export" -- . ':!docs/roadmap' ':!docs/knowledge' ':!CHANGELOG*' ':!.claude' ':!tests/test_retired_backends_absent.py' ':!agent-kits/shared/fixtures/task-brief-historical-t08.md'` → vacío (enmendado por decisión del usuario del 2026-12-03: la copia literal del criterio 4 es historia)
  - `python agent-kits/shared/ledger-lint.py docs/roadmap/2026-11-10-plugin-audit-2/tasks.md` → `0 incoherencias`
- **Bloque archivado** «T-41 — Evidencia: RED ac5af0d» — LITERAL (bytes sin cambios) en [execution-history.md](execution-history.md) · SHA-256 `d42f8b1c5c13ba33193bd2ecdd43db82b949ea0adeb787b122697a376546c8cf`. Tarea cerrada.
- **Bloque archivado** «T-41 — Evidencia fix1 (2026-12-» — LITERAL (bytes sin cambios) en [execution-history.md](execution-history.md) · SHA-256 `04194a9e462c36723dd049195c64d1097a9764bbeec7b0f036cf9f1284d535b8`. Tarea cerrada.

**Criterios de aceptación**
- [x] Ningún fichero vivo (fuera de `docs/roadmap/**`, `docs/knowledge/**`, los CHANGELOG y el propio test de no regresión) nombra Kwipu, Graphiti ni `markdown-export`. Excepción: `agent-kits/shared/fixtures/task-brief-historical-t08.md` (enmendado por decisión del usuario del 2026-12-03: la copia literal del criterio 4 es historia).
- [x] El cargador no tiene lista de retirados: un `type` sin adaptador da el aviso genérico de adaptador ausente, con test; el panel deja de leer `RETIRADOS` y sigue mostrando los backends declarados.
- [x] Un único test de no regresión recorre el árbol vivo con lista blanca explícita de las rutas históricas; los asserts sueltos de «no aparece» desaparecen.
- [x] El test que leía `docs/roadmap/2026-09-15-graphiti-memory/tasks.md` lee una fixture copiada (bytes iguales, SHA-256 en la Evidencia), con la misma aserción.
- [x] La entrada `[Unreleased]`/`[Sin publicar]` del CHANGELOG sigue anunciando la retirada y suma esta línea.


RED: `tests/test_retired_backends_absent.py::test_ningun_fichero_vivo_nombra_los_backends_retirados` falló con AssertionError (15 rutas vivas), y `test_t41_*` de `test_panel_data.py`/`test_knowledge_sync.py` con `hasattr(..., '_tipos_retirados'/'RETIRADOS')` True · 2026-11-27.

RED fix1: `tests/test_retired_backends_absent.py::test_t4143_fix1_gap{1,2,3}_*`, `tests/test_panel_data.py::test_t4143_fix1_gap10_*` y `tests/test_panel_memoria_ui.py::test_t4143_fix1_gap10_*` fallaron con AssertionError/TypeError/KeyError (criterio sin la fixture, aviso «retirado», `_ficheros_vivos(root)`, sin `sin_adaptador`, página «Sin datos.») · 2026-12-03.

## Fase 3 — Tokens

**Estado**: en-progreso · **Est.**: 30h humanas · **Real**: — · 1500 € · 2260k tokens

### T-12 — TDD en el brief, skill bajo demanda (2.4)

- **Descripción**: Con `tdd: true` cada subagente carga la skill `tdd` entera (≈10 KB) aunque el brief de `task-brief.py` ya trae la sección TDD. Se mueve al brief la ley dura y el formato `RED:` y se manda abrir la skill solo ante una duda (stack concreto, `TDD n/a`). Ahorro estimado ≈ 25 K tokens por ciclo con subagentes.
- **Changelog**: El brief de cada tarea trae la regla TDD esencial y el subagente ya no carga la skill completa.
- **Estado**: completado
- **Cerrada**: 2026-11-20
- **Tiempo humano**: est. 2h · real —
- **Tiempo IA (ejec.)**: est. 0.5h · real 0.58h (medido, `plugin-audit-2/T-12`)
- **Archivos**: `agent-kits/shared/task-brief.py`, `agent-kits/shared/test_task_brief.py`, `agent-kits/dev-cycle/references/phase3-subagents.md`, `agents/implementer.md`, `skills/tdd/SKILL.md`, `docs/{,en/}TOKEN-EFFICIENCY.md`, `interop/**` (regenerado), `tests/fixtures/dev-cycle-modular-replacements.json` (nota: el paréntesis TDD de `phase3-subagents.md` cambia y su fila de sustitución pasa al hash nuevo, o `test_dev_cycle_split.py::test_no_original_paragraph_is_lost` falla), `docs/roadmap/2026-11-10-plugin-audit-2/testing/tokens.md` (nota del orquestador, 2026-11-23: registro de medidas de toda la Fase 3 que citan las Verificaciones; lo escribe el orquestador desde el informe del implementer) Fix2: `CHANGELOG.md` y `CHANGELOG.es.md` (nota bilingüe en Changed, desde Changelog).
- RED: agent-kits/shared/test_task_brief.py::test_tdd_resumido_trae_lo_esencial_y_la_skill_queda_bajo_demanda falló con AssertionError: 'Ley dura' no estaba en la sección TDD del brief (commit `e2b7cc0`) · 2026-11-20
- **Evidencia**: archivada LITERALMENTE (bytes sin cambios) en [execution-history.md](execution-history.md), sección «Archivado 2026-11-26 — Evidencia de T-12» · SHA-256 `4ec381fb174f2bcc93a4f9df66eb2703fef6961c4d99a1f5d8a51d388fa447d4`. Tarea cerrada; se movió por el tope de lectura de 256 KiB.
- **Runtimes**: El brief es texto de `task-brief.py` que recibe el subagente en cualquier runtime.
- **Verificación**:
  - `pytest -q agent-kits/shared/test_task_brief.py -k tdd_resumido` → `passed` (rojo antes: el brief no incluye el formato `RED:` ni la ley dura)
  - `context-footprint.py --project . --file agents/implementer.md` antes/después → menos bytes (`testing/tokens.md`) · tamaño del brief generado (`task-brief.py` sobre una tarea de prueba) medido antes y después
  - puertas de runtimes (cabecera) → verde
- **Bloque archivado** «- Verificación ejecutada (2026-11-20): -» — LITERAL (bytes sin cambios) en [execution-history.md](execution-history.md) · SHA-256 `3f97dcb66fefd845b032905ff0083ff024c11b6e97895927991b4288dcd9b990`. Tarea cerrada.

**Criterios de aceptación**
- [x] El brief con `tdd: true` incluye la ley dura y el formato `RED:`; sin `tdd` no cambia.
- [x] Ninguna puerta de la skill `tdd` desaparece: sigue siendo la fuente única y el brief la cita.
- [x] Medida antes/después registrada (estimada, no consumo facturado).
- [x] Medido: agente + brief con `tdd: true` baja ≥ 8 KB (la skill ≈ 10 KB deja de cargarse; el brief gana ≤ 2 KB).

**fix2 (intento 2 de la Fase 3, gaps 9; 2026-11-23; Codex gpt-6.2-sol)**
- Changelog bilingüe en Changed desde el campo Changelog. `test_fix2_gap9_changelogs_bilingues_en_changed_y_trazados_por_tarea` verde en `04d719b` (RED `41cf29c`).

### T-13 — Tabla de lentes fuera de adversarial-review/SKILL.md (2.5)

- **Descripción**: El revisor abre `skills/adversarial-review/SKILL.md` (18,6 KB) para leer una tabla de ≈4 KB. La tabla pasa a `references/` o al prompt de la lente y el SKILL conserva el mapa. Ahorro estimado hasta ≈21 K tokens por ciclo.
- **Changelog**: El revisor lee solo la tabla de lentes que necesita, no toda la skill de revisión adversarial.
- **Estado**: completado
- **Cerrada**: 2026-11-20
- **Tiempo humano**: est. 1.5h · real —
- **Tiempo IA (ejec.)**: est. 0.4h · real 0.08h (medido, `plugin-audit-2/T-13`; su ventana se solapa con el cierre de T-12)
- **Archivos**: `skills/adversarial-review/SKILL.md`, `skills/adversarial-review/references/lentes.md` (nuevo), `agents/reviewer.md`, `docs/agents/reviewer.md`, `interop/**` (regenerado), `docs/{,en/}TOKEN-EFFICIENCY.md` (nota: regla de CLAUDE.md al cambiar la disciplina de contexto), `tests/test_rationalization_tables.py` (nota: fijaba la tabla del revisor dentro de `SKILL.md`; ahora la busca en `lentes.md` y afirma que el SKILL y el reviewer remiten a ella), `agent-kits/shared/rationalization-table.md` (nota: «Quién la lleva hoy» citaba el SKILL) Fix2: `CHANGELOG.md` y `CHANGELOG.es.md` (nota bilingüe en Changed, desde Changelog). `tests/test_phase3_review_contract.py` (contrato de la vista y revisión, índice por runtime y M-C, según tarea).
- TDD n/a: prosa (traslado de texto entre `SKILL.md` y una referencia; lo fijan el diet-check y `test_rationalization_tables.py`)
- **Evidencia**: archivada LITERALMENTE (bytes sin cambios) en [execution-history.md](execution-history.md), sección «Archivado 2026-11-26 — Evidencia de T-13» · SHA-256 `3741539ea795957597a6c776855fd113c608943773d050a7f97016e9d97893c2`. Tarea cerrada; se movió por el tope de lectura de 256 KiB.
- **Runtimes**: La referencia vive en `skills/`, que viaja sin traducir (`docs/INTEROP.md:31`); el revisor la halla con la receta de seis raíces.
- **Verificación**:
  - `context-footprint.py --project . --file skills/adversarial-review/SKILL.md` antes/después → menos bytes (`testing/tokens.md`); fichero nuevo medido aparte
  - puertas de runtimes (cabecera) → verde
- **Bloque archivado** «- Verificación ejecutada (2026-11-20): S» — LITERAL (bytes sin cambios) en [execution-history.md](execution-history.md) · SHA-256 `26cfb4efa0d5d7862fb87716a7c38cd513508f6fef49b7136c6921f3ab8e54fd`. Tarea cerrada.

**fix1 (intento 1 de la Fase 3, gaps 1; 2026-11-23; implementado por Codex gpt-6.2-sol)**
- TDD n/a: prosa. Criterios literales conservados en el prompt de la Lente A.
- GREEN `f627de3`: `--diet-check adversarial-review a701e11`, 0 párrafos perdidos. `context-footprint.py --file agents/reviewer.md` mide 9.062 caracteres (antes 8.833).

**Criterios de aceptación**
- [x] El reviewer lee solo la referencia de la lente.
- [x] La skill conserva todos los criterios y severidades (`--diet-check`: 0 párrafos perdidos).
- [x] Medido: lo que lee el revisor baja de 18,6 KB a ≤ 5 KB (≥ 13 KB menos por lectura).

**fix2 (intento 2 de la Fase 3, gaps 2 y 9; 2026-11-23; Codex gpt-6.2-sol)**
- El contrato de Lente A se comprueba en el prompt literal y el revisor (`test_intento1_gap1_lente_a_y_reviewer_piden_la_vista_de_fase`); el mutante «y `tasks.md`» cae y `cmp` confirma la restauración.
- Changelog bilingüe por tarea (`test_fix2_gap9_changelogs_bilingues_en_changed_y_trazados_por_tarea`). RED `41cf29c` · GREEN `04d719b`.

### T-14 — Freno de tokens del ledger (2.1)

- **Descripción**: `ledger-lint.py` avisa a 183.500 bytes (`UMBRAL_TAMANO_BYTES`), cuando una lectura ya cuesta ≈45 K tokens. Umbral a 40-60 KB, archivado por fase con `ledger-archive.py` (ya existe) y Lente A solo sobre la fase revisada. Ahorro [E] ≈30 K tokens por lectura.
- **Changelog**: Los ledgers avisan antes de crecer, se archivan por fase y la revisión lee solo la fase en curso.
- **Estado**: completado
- **Cerrada**: 2026-11-20
- **Tiempo humano**: est. 5h · real —
- **Tiempo IA (ejec.)**: est. 1.5h · real 0.31h (medido, `plugin-audit-2/T-14`; el GREEN de T-21 y parte de T-20 se escribieron en esta misma ventana mientras corrían las suites)
- **Archivos**: `agent-kits/shared/ledger-lint.py`, `tests/test_ledger_lint.py`, `agent-kits/shared/ledger-archive.py`, `agent-kits/shared/test_ledger_archive.py`, `commands/dev-cycle.md`, `skills/adversarial-review/SKILL.md`, `agent-kits/shared/task-brief.py`, `docs/{,en/}CONVENTIONS.md`, `docs/{,en/}TOKEN-EFFICIENCY.md`, `interop/**` (regenerado), `agent-kits/shared/test_task_brief.py` (nota: tests del modo `--fase`), `agent-kits/shared/README.md` (nota: su fila de `ledger-lint.py` decía «70 % del tope»), `tests/fixtures/dev-cycle-modular-replacements.json` (nota: el párrafo «Ledger grande» de `dev-cycle.md` cambia y su fila de sustitución pasa al hash nuevo). `ledger-archive.py` y su test no cambian: el archivado ya conservaba bytes y SHA. Fix1: `skills/adversarial-review/references/lens-prompts.md` y `agents/reviewer.md` (contrato de entrada de la Lente A); `docs/agents/CONTRACTS.md` (arista E8). Fix2: `CHANGELOG.md` y `CHANGELOG.es.md` (nota bilingüe en Changed, desde Changelog). `tests/test_phase3_review_contract.py` (contrato de la vista y revisión, índice por runtime y M-C, según tarea).
- RED: tests/test_ledger_lint.py::test_umbral_tokens_un_ledger_de_70_kb_avisa_y_nombra_ledger_archive falló con AssertionError: «ledger-lint: 0 incoherencias · 0 avisos» (un ledger de 70 KB no avisaba); ::test_umbral_tokens_por_defecto_a_60_kb_como_mucho_y_configurable falló con assert 183500 <= 60000 (commit `b69d54d`) · 2026-11-20
- RED: agent-kits/shared/test_task_brief.py::test_fase_lente_a_recibe_solo_la_fase_revisada_de_un_ledger_grande (y los 2 de `fase_lente_a`) falló con SystemExit 2: «unrecognized arguments: --fase» (commit `b69d54d`) · 2026-11-20
- RED fix1: agent-kits/shared/test_task_brief.py::test_fase_lente_a_sin_ledger_lint_entrega_el_ledger_entero falló con AssertionError (sin ledger-lint.py la vista recortaba con una copia del umbral) sobre el `task-brief.py` del commit `e8cceba` puesto en su sitio y restaurado con `cmp` (commit `2f70905`) · 2026-11-20
- **Evidencia** (GREEN `04ab577`, fix1 `9839d05`; tamaños en bytes; estimación, no consumo facturado):
  - Riesgo de cierre (fix2): `changelog-sync` saltará `plugin-audit-2` al cerrar porque el slug ya figura en la sección sin publicar (regla de idempotencia, `skills/changelog-sync/SKILL.md:103`).
  - `ledger-lint.py`: `UMBRAL_TAMANO_BYTES` 183.500 → **60.000**, configurable con `--umbral-bytes N` (y `lint(..., umbral_bytes=)`); el aviso dice «ledger de N KB (aviso a 60 KB por tokens; tope de lectura 256 KiB): archiva la historia cerrada con `python3 agent-kits/shared/ledger-archive.py <carpeta> --apply`». Un ledger de 20 KB no avisa. Este ledger (≈190 KB) pasa a avisar: esperado, no se archiva aquí.
  - `task-brief.py <carpeta> --fase <N>`: por encima del umbral, la cabecera del ledger (lo anterior a la primera `## `) + la sección `## Fase N` íntegra (todas sus tareas, criterios y verificaciones); por debajo, el ledger entero como hoy; fase inexistente → exit 1; sin `ledger-lint.py`, el ledger entero (fix1: `lint_plugin.py` daba `❌ constante de respaldo _LEDGER_FALLBACK SIN fila en copias.json (ADR-016)` por la copia del umbral; se quita la copia).
  - Medido: Lente A para el ledger de prueba de 4 fases (100.414 bytes) → 25.253 (**−75 %**); sobre una copia del ledger real (189.819): fase 1 57.123, fase 2 52.268, fase 3 21.232 (−70 % a −89 %).
  - `/dev-cycle` (cierre de fase, «Ledger grande»): OFRECE archivar — plan en seco de `ledger-archive.py` y, con OK del usuario, `--apply`; `adversarial-review` §2 manda pasar a la Lente A la vista `--fase N`; `CONVENTIONS` ES/EN y la fila de `README.md` del kit al día.
  - `pytest -q -n 3` de `tests/test_ledger_lint.py`, `test_ledger_archive.py`, `test_ledger_view.py`, `test_progress_report.py`, `tests/test_ledger_post.py`, `test_ledger_single_parser.py`, `test_ledger_write.py`, `test_audit_ledger.py`, `test_audit_briefs.py`, `test_task_brief.py`, `test_dev_cycle_split.py`, `test_skill_size.py`, `test_rationalization_tables.py`, `test_f4fix2_misc.py`, `test_token_efficiency_distribution.py`, `test_context_footprint.py`, `test_source_snapshot.py` → `417 passed, 5 skipped`; tras fix1, `-k fase_lente_a` → `4 passed` y `lint_plugin.py` → `0 errores · 16 avisos`.
  - Puertas de tokens: vía rápida 6.012 → **6.023**; `agents/evaluator.md` 15.465 bytes LF; diet-check `adversarial-review` → 0 párrafos perdidos.
  - Interpretaciones: **k5** «configurable» = `--umbral-bytes N` en la CLI y en `lint()`, no una clave de `dev.json` (`doctor.py` valida las claves de `dev.json` y no está en `Archivos`). **k6** «archivado por fase» se cumple con la oferta de `ledger-archive.py` al cerrar cada fase; no se añade un modo nuevo de archivado por fase (la Lente A ya recibe solo la fase con `--fase`). **k7** la Verificación pedía `-k umbral_tokens` con «un ledger de 70 KB no avisa» como rojo: así fue.
- **Runtimes**: Sin diferencia: script y prosa de `dev-cycle`; la Lente A es la misma.
- **Verificación**:
  - `pytest -q tests/test_ledger_lint.py -k umbral_tokens` → `passed` (rojo antes: un ledger de 70 KB no avisa)
  - `pytest -q agent-kits/shared/test_ledger_archive.py agent-kits/shared/test_task_brief.py` → verde (archivar conserva bytes y SHA)
  - puertas de runtimes (cabecera) → verde
- **Bloque archivado** «T-14 — Verificación ejecutada (» — LITERAL (bytes sin cambios) en [execution-history.md](execution-history.md) · SHA-256 `82d843bebc2e8370912f6f4ab775af6a6943ea3c4b09a2a51b169b8230afc1d1`. Tarea cerrada.

**T-14 fix1 (Fase 3)** — archivado LITERALMENTE (bytes sin cambios: RED, GREEN, gaps corregidos y verificaciones) en [execution-history.md](execution-history.md), sección «Archivado 2026-11-24 — T-14 fix1 (Fase 3)» · SHA-256 `bb0b1fcc41d3e120ec42b4b9e0a54f7fccfabdb9dcca99573189785aa03b7bad`. Tarea cerrada (tanda A de la Fase 3); se movió el 2026-11-24 por el tope de lectura de 256 KiB.

**Criterios de aceptación**
- [x] El aviso salta en el umbral nuevo (configurable) y su texto nombra `ledger-archive.py`.
- [x] El cierre de fase del `/dev-cycle` ofrece archivar; el archivado conserva bytes y SHA.
- [x] La Lente A recibe la fase revisada, no el ledger entero, sin perder los criterios de esa fase.
- [x] Un ledger pequeño se lee igual que hoy.
- [x] Medido: el aviso del ledger salta a ≤ 60.000 bytes (hoy 183.500) y la entrada de la Lente A para 100 KB baja ≥ 50 %.

**T-14 fix2 y fix3 (Fase 3)** — archivado LITERALMENTE (bytes sin cambios: RED, GREEN, gaps corregidos y verificaciones) en [execution-history.md](execution-history.md), sección «Archivado 2026-11-24 — T-14 fix2 y fix3 (Fase 3)» · SHA-256 `1aa9655ffd2aa4b368978edcbdbab9bdcfeba1205475934c39788630fe36c544`. Tarea cerrada (tanda A de la Fase 3); se movió el 2026-11-24 por el tope de lectura de 256 KiB.

### T-15 — Borrar «Alcance y activación» duplicado (2.9)

- **Descripción**: Párrafos que repiten la description antigua dentro del cuerpo (25 ocurrencias de «Alcance y activación» en `agents/`, `commands/` y `skills/`; el análisis contó 21: se clasifica pieza a pieza). Se borran los que duplican la description y se conserva lo que aporta un guardarraíl. Ahorro estimado ≈15 KB.
- **Changelog**: Los cuerpos de agentes, comandos y skills ya no repiten su propia description.
- **Estado**: completado
- **Cerrada**: 2026-11-26
- **Tiempo humano**: est. 2h · real —
- **Tiempo IA (ejec.)**: est. 0.6h · real 0.54h (medido, `plugin-audit-2/T-15`; incluye la espera de `node --test` y la preparación del RED de T-16)
- **Dependencias**: T-12, T-13, T-11
- **Archivos**: `agents/*.md`, `commands/*.md`, `skills/*/SKILL.md` (solo los párrafos «Alcance y activación»), `agent-kits/shared/test_source_snapshot.py` (líneas base de párrafos, con motivo), `docs/{,en/}TOKEN-EFFICIENCY.md`, `interop/**` (regenerado), `tests/test_skill_size.py` (nota: test RED/GREEN de la lista de conservados), `tests/fixtures/opencode-v2-agent-contract.json` y `tests/fixtures/dev-cycle-modular-replacements.json` (nota: son las líneas base reales de esos párrafos; `test_source_snapshot.py` no fija ninguno y no cambia)
- **Runtimes**: Los cuerpos se copian a los agentes generados de Codex y OpenCode: se regenera y los evals de description siguen casando.
- RED: tests/test_skill_size.py::test_alcance_y_activacion_solo_donde_aporta_una_regla falló con AssertionError (25 piezas con la sección frente a 5 conservadas) (commit `16170b0`) · 2026-11-26
- **Evidencia**: archivada LITERALMENTE (bytes sin cambios) en [execution-history.md](execution-history.md), sección «Archivado 2026-11-26 — Evidencia de T-15» · SHA-256 `e325c246d242bdf3e97ea202537f5a1dad2a3ee3fefb1c6848132bafa7fa6342`. Tarea cerrada; se movió por el tope de lectura de 256 KiB.
- **Verificación**:
  - `grep -rn "Alcance y activaci" agents commands skills --include=*.md` → solo los párrafos que aportan una regla que la description no tiene
  - `python agent-kits/shared/context-footprint.py --project .` antes y después → ≈15 KB menos, en `testing/tokens.md`
  - puertas de runtimes (cabecera) → verde
- **Bloque archivado** «T-15 — Verificación ejecutada (» — LITERAL (bytes sin cambios) en [execution-history.md](execution-history.md) · SHA-256 `83258649e38634a49bb3be94526d9d982f89af478b8feb39eca3d872bee01ff9`. Tarea cerrada.

**Criterios de aceptación**
- [x] Ningún párrafo borrado contiene un criterio ausente de la description (revisión pieza a pieza).
- [x] `python evals/check.py` sigue casando.
- [x] Los reemplazos en líneas base llevan motivo.
- [x] Medido: `context-footprint.py --project .` baja ≥ 12 KB (estimado 15 KB).

### T-16 — Cierre de /dev-cycle bajo demanda (2.11)

- **Descripción**: `dev-cycle.md` (29,5 KB) carga la Fase 6 y la tabla de transiciones desde el primer turno (≈10 KB). Pasan a `references/phase6-close.md` con «léelo solo al llegar a la Fase 6». El paso Kwipu/Graphiti de `/setup` (2.10) NO se mueve: T-08 lo borra. Mejora el margen de la vía rápida.
- **Changelog**: dev-cycle carga el cierre solo cuando llega a esa fase.
- **Estado**: completado
- **Cerrada**: 2026-11-26
- **Tiempo humano**: est. 2h · real —
- **Tiempo IA (ejec.)**: est. 0.5h · real 0.16h (medido, `plugin-audit-2/T-16`; la preparación del RED y la espera de `node --test` cayeron en las ventanas de T-15 y T-17)
- **Dependencias**: T-15
- **Archivos**: `commands/dev-cycle.md`, `agent-kits/dev-cycle/references/phase6-close.md` (nuevo), `tests/test_dev_cycle_split.py`, `docs/{,en/}FLOWS.md`, `docs/agents/ROLES.md`, `interop/**` (regenerado), `tests/fixtures/dev-cycle-modular-replacements.json` (nota: 6 filas cuyo párrafo destino se mudó literal a la referencia), `tests/installer.test.mjs` y `tests/test_review_cycle_owner.py` (nota: leen la Fase 6 en su sitio nuevo), `docs/{,en/}TOKEN-EFFICIENCY.md` (nota: `test_f4fix2_misc` fija el ahorro de la vía rápida publicado)
- **Runtimes**: `dev-cycle` es command-skill en Codex y comando en OpenCode; `phase6-close.md` viaja en `agent-kits/` (`install/providers.mjs:30,34`) y se lee con la 
- **Verificación**:
  - `context-footprint.py --project . --file commands/dev-cycle.md` antes y después → ≤ 23.000 bytes LF tras el traslado (criterio ajustado por el usuario el 2026-11-26; medido 28.499 → 22.639 caracteres, 22.999 bytes LF; en `testing/tokens.md`)
  - `python scripts/lint_plugin.py --diet-check` → 0 párrafos perdidos
  - puertas de runtimes (cabecera) → verde

- RED: tests/test_dev_cycle_split.py::test_phase6_closing_and_state_table_load_only_at_closing (y 4 más del mismo fichero) falló con FileNotFoundError: `phase6-close.md` no existía (commit `3e0c1f3`) · 2026-11-26
- **Evidencia**: archivada LITERALMENTE (bytes sin cambios) en [execution-history.md](execution-history.md), sección «Archivado 2026-11-26 — Evidencia de T-16» · SHA-256 `589df11a244975e625163162a7767297cfdbb2fda9843066fce1ac1b16fe8d79`. Tarea cerrada; se movió por el tope de lectura de 256 KiB.
- **Bloque archivado** «T-16 — Verificación ejecutada (» — LITERAL (bytes sin cambios) en [execution-history.md](execution-history.md) · SHA-256 `eda4b43b91aedaabbb25161c9e66088381bd40121540210bbbaf267180457467`. Tarea cerrada.
- RED (fix1): tests/test_dev_cycle_split.py::test_fix1_gap4_relative_links_in_kit_references_resolve falló con AssertionError (`phase6-close.md -> ../docs/COMMIT-SELECTION.md`), ::test_fix1_gap5_one_reading_condition_for_phase6_close («la primera puerta de estado») y ::test_fix1_gap8_phase6_and_transition_sentences_are_short (41 palabras); ::test_fix1_gap3_only_paragraphs_declared_with_after_file_phase6_leave_the_core falló con AssertionError sobre el mutante que mueve «Bucle de corrección de qa ACOTADO» a `phase6-close.md`, que el assert viejo dejaba en verde (commit `647c9c0`) · 2026-11-26
- TDD n/a (gap 1): decisión del usuario sobre una cifra.
- **Bloque archivado** «T-16 — Fix1 (GREEN a77c2f5):» — LITERAL (bytes sin cambios) en [execution-history.md](execution-history.md) · SHA-256 `e42025200f7222565c89b94c08149a34a704b04174d3f67359aacd2b1605c7f6`. Tarea cerrada.
**Criterios de aceptación**
- [x] El ahorro de la vía rápida sigue ≥ 6.000 (idealmente mayor).
- [x] Los pasos movidos dicen cuándo leerlos; `retro-gate.py` y la tabla de transiciones se leen en el cierre.
- [x] Ninguna puerta del cierre se pierde (`--diet-check`).
- [x] Los comandos exportados a Codex/OpenCode resuelven las referencias nuevas.
- [x] Medido: `dev-cycle.md` baja de 29,5 KB a ≤ 23 KB (cifra ajustada por decisión del usuario el 2026-11-26: la Fase 6 medía 6,9 KB, no ~10 KB; revisión intento 1, gap 1) y el ahorro de la vía rápida sigue ≥ 6.000.

### T-17 — Una receta del kit por pieza (2.6)

- **Descripción**: La receta que localiza el kit aparece 19 veces en 9 agentes y 14 en 9 comandos (verificado con `grep -c`). Una por pieza que derive todas las variables (`PLANKIT`, `DEVKIT`…) en vez de repetirla por paso. Ahorro medido −7,5 KB.
- **Changelog**: Cada agente y comando resuelve el kit una sola vez.
- **Estado**: completado
- **Cerrada**: 2026-11-26
- **Tiempo humano**: est. 3h · real —
- **Tiempo IA (ejec.)**: est. 0.7h · real 0.23h (medido, `plugin-audit-2/T-17`; incluye el fix de T-15 `61453ef` y la espera de las suites)
- **Dependencias**: T-15, T-16
- **Archivos**: `agents/*.md`, `commands/*.md`, `agent-kits/shared/test_source_snapshot.py`, `tests/test_recipe_once.py` (nuevo), `docs/{,en/}TOKEN-EFFICIENCY.md`, `interop/**` (regenerado), `tests/test_plugin_root_resolution.py` (nota: lo nombra el criterio 2; además el umbral de resoluciones reconocidas baja de 60 a 45 con motivo), `tests/test_hooks_shell.py` (nota: `/setup` ya no tiene 4 `find`, sino 1), `tests/fixtures/dev-cycle-modular-replacements.json` (nota: el párrafo del tiering de `dev-cycle` cambia de hash al salir la reasignación de `SHAREDKIT`)
- **Runtimes**: Solo Claude define `CLAUDE_PLUGIN_ROOT`; el criterio prueba Codex/OpenCode con la variable sin definir.
- **Verificación**:
  - `pytest -q tests/test_recipe_once.py` → `passed` (rojo antes: varias piezas repiten la receta)
  - `grep -c "M=agent-kits/shared/ledger-lint.py" agents/*.md commands/*.md` → ≤ 1 por fichero
  - puertas de runtimes (cabecera) → verde

- RED: tests/test_recipe_once.py::test_como_mucho_una_receta_por_pieza (8 piezas), ::test_la_receta_define_todas_las_variables_de_kit_que_usa_la_pieza (13) y ::test_el_recuento_baja_a_una_receta_por_fichero fallaron con AssertionError (p. ej. «agents/qa.md: 3 recetas»; reviewer y /retro usaban `$SHAREDKIT` sin receta) (commit `595f304`) · 2026-11-26
- **Evidencia**: archivada LITERALMENTE (bytes sin cambios) en [execution-history.md](execution-history.md), sección «Archivado 2026-11-26 — Evidencia de T-17» · SHA-256 `be06c31689653b204b61b366b5ecfed1ba044db09653e82c53532b4a9fc7c007`. Tarea cerrada; se movió por el tope de lectura de 256 KiB.
- **Bloque archivado** «T-17 — Verificación ejecutada (» — LITERAL (bytes sin cambios) en [execution-history.md](execution-history.md) · SHA-256 `abb62648f4eba48e132400c3d675b64f95ecdb9b362cb39047d5d0b0d760be9b`. Tarea cerrada.
- RED (fix1): tests/test_recipe_once.py::test_fix1_gap6_la_receta_avisa_de_reutilizar_la_ruta_si_hay_usos_en_otras_llamadas falló con AssertionError en 11 piezas (analyst, architect, documenter, evaluator, knowledge-curator, nemesis, planner, qa, reviewer, /retro, /setup) (commit `647c9c0`) · 2026-11-26; `test_f4fix1_15` (rojo previo) es el RED del gap 7.
- TDD n/a (gap 2): decisión del usuario sobre una cifra.
- **Bloque archivado** «T-17 — Fix1 (GREEN a77c2f5):» — LITERAL (bytes sin cambios) en [execution-history.md](execution-history.md) · SHA-256 `24b307c1651936625ec9bb9962dab62189b5ac72fc19cb2b6ce85f566f4547e3`. Tarea cerrada.
**Criterios de aceptación**
- [x] Cada pieza tiene una receta que define todas las variables que usa y solo acepta un `SHAREDKIT` absoluto.
- [x] Resuelve SIN `CLAUDE_PLUGIN_ROOT` (variable solo de Claude Code): el test la deja sin definir y usa raíces `.codex` y `.opencode` falsas (`tests/test_plugin_root_resolution.py`).
- [x] Medido: ≥ 4,5 KB menos entre agentes y comandos (cifra ajustada dos veces por decisión del usuario el 2026-11-26: ≥ 7 → ≥ 5 KB porque ya queda una receta por pieza y `reviewer` y `/retro` necesitaban la suya, revisión intento 1, gap 2; ≥ 5 → ≥ 4,5 KB porque el aviso de reutilizar la ruta del kit entre llamadas, gap 6, cuesta +666 y evita variables vacías en Codex/OpenCode). Medido −4.817 ✓; ≤ 1 receta por pieza (`grep -c`) ✓.

### T-18 — Fragmentos solo si hay aciertos y capability-check mínimo (2.3, 2.12)

- **Descripción**: El agente resume la regla y además manda leer el fragmento (`knowledge-check*`, `constitution-check`): doble pago de hasta ≈28 K tokens por ciclo [E]. Se lee el fragmento solo con aciertos y se quita el puntero a `rationalization-table`. `capability-check.md` (5,7 KB) pasa a un núcleo de ≈1,8 KB.
- **Changelog**: Los agentes leen los fragmentos de conocimiento y capacidades solo cuando aplican.
- **Estado**: completado
- **Cerrada**: 2026-11-27
- **Tiempo humano**: est. 3h · real —
- **Tiempo IA (ejec.)**: est. 0.8h · real 0.73h (medido, `plugin-audit-2/T-18`; incluye 46 min de la suite de 94 ficheros)
- **Dependencias**: T-17
- **Archivos**: `agent-kits/shared/knowledge-check.md`, `agent-kits/shared/knowledge-check-governed.md`, `agent-kits/shared/constitution-check.md`, `agent-kits/shared/capability-check.md`, `agent-kits/shared/rationalization-table.md`, `agents/implementer.md`, `agents/qa.md`, `agents/planner.md`, `agents/evaluator.md`, `docs/agents/ROLES.md`, `interop/**` (regenerado), `agent-kits/shared/capability-check-detail.md` (nuevo; nota: el detalle que sale del núcleo), `agent-kits/shared/README.md` (nota: inventario del fragmento nuevo), `tests/test_fragments_on_demand.py` y `tests/fixtures/capability-check-paragraphs.json` (nuevos), `tests/test_rationalization_tables.py` (nota: implementer y qa ya no remiten al fragmento), `docs/{,en/}TOKEN-EFFICIENCY.md` (nota: `test_f4fix2_misc` fija las cifras publicadas). Fix1: `commands/work-context.md` (gap 5), `docs/agents/implementer.md` (gap 7), `tests/test_b2_fix1.py` (nuevo)
- **Runtimes**: Los fragmentos se leen con la receta; mismo texto en los tres; no cambia la forma de invocar skills.
- **Verificación**:
  - `git show :agents/evaluator.md | tr -d '\r' | wc -c` → ≤ 15.513 (bytes en LF)
  - `context-footprint.py --project . --file agent-kits/shared/capability-check.md` antes/después → menos bytes (`testing/tokens.md`) → núcleo ≈1,8 KB
  - puertas de runtimes (cabecera) → verde

- RED: tests/test_fragments_on_demand.py (14 de 16: núcleo > 2 KB, sin `capability-check-detail.md`, constitución y memoria que mandan abrir el fragmento, puntero a la tabla) y tests/test_rationalization_tables.py::test_implementer_tiene_tabla_antes_del_dod (y qa) fallaron con AssertionError (commit `3bc4710`) · 2026-11-27
- **Bloque archivado** «T-18 — Evidencia: archivada LIT» — LITERAL (bytes sin cambios) en [execution-history.md](execution-history.md) · SHA-256 `b9fe38b85a003497ba39096bfa644d17758972e1a3c8b4961b08738bccd367ea`. Tarea cerrada.
- **Bloque archivado** «T-18 — Verificación ejecutada (» — LITERAL (bytes sin cambios) en [execution-history.md](execution-history.md) · SHA-256 `957e3d5f7d4298f3f7fc1d61c4bf1bb9b416cefeea6d683cd893c735017d8292`. Tarea cerrada.
- **Bloque archivado** «T-18 — Fix1 (revisión intento 1» — LITERAL (bytes sin cambios) en [execution-history.md](execution-history.md) · SHA-256 `d22ffc4639f2698559fdd8d5490fdc54e6e8afa3ab77db75a9909e1e667fd20c`. Tarea cerrada.
**Criterios de aceptación**
- [x] `evaluator.md` ≤ 15.513 bytes en LF.
- [x] La salida de capacidades sigue siendo la misma (200-300 caracteres) con el núcleo.
- [x] Ningún agente pierde la obligación de respetar ADR/lecciones aplicables.
- [x] Medido: `capability-check.md` ≤ 2 KB (hoy 5,7 KB) y `evaluator.md` ≤ 15.513 bytes en LF.

### T-19 — Cuerpo de implementer: núcleo + referencia del flujo clásico (2.2, parte de 2.13)

- **Descripción**: El subagente con brief carga el cuerpo entero de `implementer` (29,5 KB) con secciones que no puede usar. Núcleo corto, flujo clásico a `agent-kits/implementer/references/` (directorio nuevo) y reglas repetidas 2-5 veces, una sola vez. Ahorro [E] 24-30 K tokens por ciclo.
- **Changelog**: El implementer carga un núcleo corto y lee el flujo clásico solo cuando no hay brief.
- **Estado**: completado
- **Cerrada**: 2026-11-27
- **Tiempo humano**: est. 5h · real —
- **Tiempo IA (ejec.)**: est. 1.5h · real 2.23h (medido: `plugin-audit-2/T-19` 1.4h, incluye 54 min de la suite de 103 ficheros, + `T-19-fix1` 0.83h, fix1 de los gaps 1, 2 y 4-8 de las tres tareas)
- **Dependencias**: T-12, T-18
- **Archivos**: `agents/implementer.md`, `agent-kits/implementer/references/classic-flow.md` (nuevo), `agent-kits/shared/task-brief.py`, `agent-kits/shared/test_task_brief.py`, `docs/agents/implementer.md`, `evals/cases/agent-implementer.json`, `install/providers.mjs` (solo si no copia `agent-kits/` entero), `interop/**` (regenerado), `tests/test_implementer_core.py` y `tests/fixtures/implementer-core-lines.json` (nuevos), `tests/test_fragments_on_demand.py` y `tests/test_quick_path_gates.py` (nota: la constitución, la memoria y P1 se leen ahora en `classic-flow.md`), `docs/{,en/}TOKEN-EFFICIENCY.md` (nota: `test_f4fix2_misc` fija la cifra publicada del implementer). Fix1: `agent-kits/shared/guardrail-check.py` (gap 4), `commands/dev-cycle.md` y `agent-kits/dev-cycle/references/phase6-close.md` (gaps 1 y 8), `tests/test_b2_fix1.py` (nuevo), `tests/test_hook_network_egress.py` (la cita del brief se declara texto de prompt), `tests/fixtures/dev-cycle-modular-replacements.json` (paso 1 de la Fase 6)
- **Runtimes**: `agent-kits/implementer/references/` viaja en el payload común (`install/providers.mjs:34`); sin brief.
- **Verificación**:
  - `context-footprint.py --project . --file agents/implementer.md` antes/después → menos bytes (`testing/tokens.md`) → ≤ 16 KB (16.384 bytes LF; cifra ajustada por el usuario el 2026-11-27)
  - puertas de tokens (cabecera) → verde · `pytest -q agent-kits/shared/test_task_brief.py agent-kits/shared/test_guardrail_check.py` → verde
  - puertas de runtimes (cabecera) → verde

- RED: tests/test_implementer_core.py (6 de 7: núcleo ≥ 15 KB, sin `classic-flow.md`, reglas duplicadas, brief y exportación) y agent-kits/shared/test_task_brief.py::test_t19_el_brief_sustituye_al_flujo_clasico_del_implementer fallaron con AssertionError/FileNotFoundError (commit `5db8b99`) · 2026-11-27
- **Bloque archivado** «T-19 — Evidencia: archivada LIT» — LITERAL (bytes sin cambios) en [execution-history.md](execution-history.md) · SHA-256 `be4a5533c3bb10b19f25c037f886966f92c7276788cbc0062339c76107a55617`. Tarea cerrada.
- **Bloque archivado** «T-19 — Verificación ejecutada (» — LITERAL (bytes sin cambios) en [execution-history.md](execution-history.md) · SHA-256 `50341006419b2990bae0ea0b18f77d0fb43392491a0b5bd01a86751fd5fb3bcb`. Tarea cerrada.
- TDD n/a: cifra decidida por el usuario (2026-11-27); los tests de tamaño exigen la cifra nueva sin xfail.
- RED: tests/test_b2_fix1.py (14 de 26: brief sin «Cobertura», punteros, «sin brief», 6 formas de commit) falló con AssertionError (commit `a0e8484`) · 2026-11-27
- **Bloque archivado** «T-19 — Fix1 (gaps 1, 4, 6 y 8;» — LITERAL (bytes sin cambios) en [execution-history.md](execution-history.md) · SHA-256 `8b91d5ec65d588a003ef0303b2d9b18cc53a9c1a5b5c31f833b57c047c3fc20a`. Tarea cerrada.
- **Bloque archivado** «T-19 — Verificación ejecutada fix» — LITERAL (bytes sin cambios) en [execution-history.md](execution-history.md) · SHA-256 `2a471a8a9432006633347edce369ccd62f250fac4973e96fa4ddbf574c8369bb`. Tarea cerrada.

**Criterios de aceptación**
- [x] El cuerpo de `implementer.md` baja a un núcleo (objetivo ≤ 16 KB por decisión del usuario del 2026-11-27; antes < 15 KB) que conserva DoD, Verificación, RED/GREEN y guardrails. Medido 15.841 bytes (15.855 tras el fix1 de la tanda B2); DoD, Verificación, TDD y guardarraíles en `agents/implementer.md:59-125` (revisión intento 1, Lente A).
- [x] Sin brief (flujo clásico) el agente sabe leer la referencia y funciona igual.
- [x] Cada regla duplicada queda una sola vez.
- [x] Medido: `implementer.md` ≤ 16 KB (16.384 bytes LF; hoy 29,5 KB) (cifra ajustada por decisión del usuario el 2026-11-27: el núcleo conserva DoD, guardarraíles y commits; < 15 KB sacaría reglas que usa el subagente, k6). Medido 15.841 bytes; 15.855 tras el fix1 de la tanda B2 ✓

### T-20 — Índice de SessionStart solo en Codex y OpenCode (2.7)

- **Descripción**: En Claude Code el índice de `SessionStart` duplica el listado nativo de skills (truncado, 18 de 34) y cuesta 844 tokens por arranque y compactación. En runtime `claude` se emite solo la cabecera; Codex y OpenCode conservan el índice. Se contrasta con los evals de activación antes de cerrar.
- **Changelog**: El arranque de Claude Code ya no repite el listado de skills; Codex y OpenCode lo conservan.
- **Estado**: completado
- **Cerrada**: 2026-11-20
- **Tiempo humano**: est. 2h · real —
- **Tiempo IA (ejec.)**: est. 0.5h · real 0.09h (medido, `plugin-audit-2/T-20`; buena parte del código se escribió en las ventanas de T-14 y T-21, ver la nota de T-14)
- **Archivos**: `hooks/session-context.py`, `agent-kits/shared/skill-index.py`, `tests/test_session_context.py`, `agent-kits/shared/test_skill_index.py`, `docs/{,en/}observability.md`, `interop/**` (regenerado), `hooks/session-context.sh` (nota: es el oráculo de paridad de `test_native_output_matches_shell_bytes`; pasa `--solo-cabecera` igual que el nativo), `tests/test_native_role_context.py` (nota: puerta de runtimes que exigía `custom-agents:planner` en el bloque de Claude; ahora exige la línea de delegación de Claude y ningún ID del runtime reclamado), `docs/{,en/}TOKEN-EFFICIENCY.md` (nota: regla de CLAUDE.md), `tests/hook-runtime.test.mjs` (nota: puerta `node --test` de la cabecera; exigía `.claude/.skill-index.cache` también en Claude, que ya no construye el listado: en Claude exige que no haya `Skills:`; commit `e93c90c`) Fix1: `tests/test_hooks_shell.py` (expectativas por runtime), `docs/{,en/}FLOWS.md` (diagrama de SessionStart). Fix2: `CHANGELOG.md` y `CHANGELOG.es.md` (nota bilingüe en Changed, desde Changelog). `tests/test_phase3_review_contract.py` (contrato de la vista y revisión, índice por runtime y M-C, según tarea).
- RED: tests/test_session_context.py::test_t20_runtime_claude_solo_trae_la_cabecera_del_indice falló con AssertionError: «Comandos:» en el bloque de Claude (índice completo) (commit `ec3eeee`) · 2026-11-20
- **Evidencia**: archivada LITERALMENTE (bytes sin cambios) en [execution-history.md](execution-history.md), sección «Archivado 2026-11-26 — Evidencia de T-20» · SHA-256 `736e5e899adc26c64aaff5a91e0967b8b820cbc4d00f068bc8386a44db17e7a6`. Tarea cerrada; se movió por el tope de lectura de 256 KiB.
- **Runtimes**: Solo Claude cambia; Codex y OpenCode conservan el índice completo (lo fija un test).
- **Verificación**:
  - `pytest -q tests/test_session_context.py -k runtime_claude` → `passed` (rojo antes: el bloque trae el índice completo)
  - `pytest -q agent-kits/shared/test_skill_index.py tests/test_hooks_config.py` → verde
  - lectura (manual, sesión real; M-C) → en Codex y OpenCode reales el arranque muestra el índice completo y en Claude solo la cabecera
  - puertas de runtimes (cabecera) → verde
- **Bloque archivado** «T-20 — Verificación ejecutada (» — LITERAL (bytes sin cambios) en [execution-history.md](execution-history.md) · SHA-256 `0deb890299e993f117a510070e8771809c605e1622c5d9b5d8f77ba768fc62fd`. Tarea cerrada.

**T-20 fix1 (Fase 3)** — archivado LITERALMENTE (bytes sin cambios: RED, GREEN, gaps corregidos y verificaciones) en [execution-history.md](execution-history.md), sección «Archivado 2026-11-24 — T-20 fix1 (Fase 3)» · SHA-256 `69cb81219bf4f797db9b1917f132528ff144952dea8fb3a8351cb9b98d0350a4`. Tarea cerrada (tanda A de la Fase 3); se movió el 2026-11-24 por el tope de lectura de 256 KiB.

**Criterios de aceptación**
- [x] Runtime `claude`: solo cabecera; `codex` y `opencode`: índice completo como hoy, fijado por test.
- [x] `dev.json` `sesion.indice` sigue mandando y la medida del bloque (≈4,6 KB → menos) queda anotada.
- [x] Medido: en `claude` el bloque de `SessionStart` baja ≈ 3,4 KB (844 tokens); en `codex` y `opencode` no cambia (`-k "runtime_codex or runtime_opencode"`).

**T-20 fix2 (Fase 3)** — archivado LITERALMENTE (bytes sin cambios: RED, GREEN, gaps corregidos y verificaciones) en [execution-history.md](execution-history.md), sección «Archivado 2026-11-24 — T-20 fix2 (Fase 3)» · SHA-256 `298156b1902a42c29c555fded774201597232197136744cc5d63cd97423daa35`. Tarea cerrada (tanda A de la Fase 3); se movió el 2026-11-24 por el tope de lectura de 256 KiB.

### T-21 — Cabecera «ORQUESTA agentes» solo donde despacha (2.14)

- **Descripción**: `export-interop.py` antepone «Este comando ORQUESTA agentes…» (línea 107) a los 16 comandos exportados aunque 12 no despachan (≈600 caracteres por invocación en Codex/OpenCode). Se emite solo si el cuerpo nombra un rol.
- **Changelog**: Los comandos de Codex y OpenCode que no despachan agentes ya no llevan la cabecera de orquestación.
- **Estado**: completado
- **Cerrada**: 2026-11-20
- **Tiempo humano**: est. 1.5h · real —
- **Tiempo IA (ejec.)**: est. 0.4h · real 0.04h (medido, `plugin-audit-2/T-21`; el código se escribió en la ventana de T-14 mientras corrían sus suites, así que la medida se queda corta)
- **Archivos**: `scripts/export-interop.py`, `tests/test_export_interop.py`, `docs/INTEROP.md`, `interop/**` (regenerado), `docs/en/INTEROP.md` (nota: espejo EN, regla bilingüe), `docs/{,en/}TOKEN-EFFICIENCY.md` (nota: regla de CLAUDE.md) Fix2: `CHANGELOG.md` y `CHANGELOG.es.md` (nota bilingüe en Changed, desde Changelog).
- RED: tests/test_export_interop.py::test_cabecera_orquesta_solo_en_los_comandos_que_despachan_un_agente falló con AssertionError (15 de 15 comandos por runtime con la cabecera); ::test_cabecera_orquesta_conserva_la_misma_lista_de_roles falló (el mapa de roles en comandos que no despachan) y ::test_cabecera_orquesta_detecta_el_despacho_en_el_cuerpo con AttributeError: sin `despacha_agentes` (commit `7dbbff9`) · 2026-11-20
- **Evidencia** (GREEN `e8cceba`; caracteres; estimación, no consumo facturado):
  - `despacha_agentes(cuerpo)`: «agente `X`» o un verbo de despacho (despachar, lanzar, invocar, delegar, entregar) seguido del rol en la misma cláusula (sin `.,;:` entre medias), o `subagent_type`; nombrar un rol al describir («`planner` estima», «`lite` despacha cada tarea, sin paralelismo, al `implementer`») no cuenta. Conservan la cabecera y el mapa completo de roles: `dev-cycle`, `pm-cycle`, `retro`, `knowledge-category-check`. Los 11 restantes llevan solo «Adaptación a …» + cómo se invocan las skills.
  - Medido: 11 de 15 comandos por runtime pierden 696 (Codex, `references/command.md`) y 658 (OpenCode) caracteres: **−7.656** y **−7.238**. Los agentes exportados no cambian (`export-interop.py` regenera 88 ficheros; solo cambian los 22 de comandos).
  - `pytest -q -n 3 tests/test_export_interop.py tests/test_plugin_root_resolution.py tests/test_native_role_context.py tests/test_native_guardrail_dispatch.py tests/test_native_prefilter_parity.py tests/test_codex_command_transport.py tests/test_dev_cycle_split.py` → `137 passed, 1 skipped` (+1 fallo de T-20 en `test_native_role_context.py[claude]`, corregido en T-20); `evals/check.py` → `0 errores`.
  - Interpretación **k8**: hoy hay 15 comandos (no 16: `confluence-pull` salió en T-03), así que «12 de 16» pasa a 11 de 15; `retro` y `knowledge-category-check` conservan la cabecera porque entregan a `knowledge-curator`.
- **Runtimes**: Solo Codex y OpenCode (es el exportador); Claude sin cambio.
- **Verificación**:
  - `pytest -q tests/test_export_interop.py -k cabecera_orquesta` → `passed` (rojo antes: 16 de 16 la llevan)
  - `python scripts/export-interop.py` y luego `python scripts/export-interop.py --check` → exit 0
  - puertas de runtimes (cabecera) → verde
- **Bloque archivado** «T-21 — Verificación ejecutada (» — LITERAL (bytes sin cambios) en [execution-history.md](execution-history.md) · SHA-256 `777196357529003753db77abb8fdc2940d3530516001bcfaaed2bfce624ff163`. Tarea cerrada.

**fix1 (intento 1 de la Fase 3, gaps 2 y 4; 2026-11-23; implementado por Codex gpt-6.2-sol)**
- RED: test_retired_opencode_command_is_reported_and_removed_only_with_matching_marker falló con AssertionError (check devolvió 0) · 2026-11-23
- RED: test_fix1_cabecera_orquesta_reconoce_redacciones_de_despacho y test_cabecera_orquesta_solo_en_los_comandos_que_despachan_un_agente fallaron con AssertionError (despachos omitidos) · 2026-11-23
- RED `31e26a7`; GREEN `f627de3`. `pytest -k 'retired_opencode or cabecera_orquesta'` pasó. La forma simple «Despacha … al rol» ya se reconocía (línea 126 de scripts/export-interop.py en c40fd0f).
- Medido en fix1 (GREEN `f627de3`): 10 de 15 comandos pierden la cabecera tras recuperarla para `spec-drift`. Codex −6.960 caracteres (10 × 696), OpenCode −6.580 (10 × 658). El huérfano queda fuera de los comandos vigentes.
- `export-interop.py`: 88 escritos; `--check`: 88 al día. Única retirada `interop/opencode/commands/confluence-pull.md`. El borrado exige marca original y nombre coincidente.
- Puerta común `pytest -q -n 3`, suites afectadas y runtimes: 509 passed, 2 skipped. Puerta `node --test` (cuatro suites de la cabecera, Linux): 256 passed, 7 skipped, 0 fallos. `lint_plugin.py` y `evals/check.py`, 0 errores.

**Criterios de aceptación**
- [x] La cabecera aparece solo en comandos cuyo cuerpo nombra un agente despachable.
- [x] Los agentes y comandos exportados conservan su conducta (misma lista de roles).
- [x] Medido: 12 de los 16 comandos exportados pierden ≈ 600 caracteres (≈ 7,2 KB).

**fix2 (intento 2 de la Fase 3, gaps 5, 6, 8 y 9; 2026-11-23; Codex gpt-6.2-sol)**
- RED: test_fix2_gap5_distingue_despachos_de_descripciones_y_negaciones falló con AssertionError: negaciones y despachos clasificados al revés · 2026-11-23
- RED: test_fix2_gap6_check_sanea_el_nombre_obsoleto_simulado falló con AssertionError: nombre partido por un salto · 2026-11-23
- RED `41cf29c` · GREEN `04d719b`. `test_fix2_gap5_los_15_comandos_conservan_el_conjunto_despachan`: cinco por runtime. Exportación y `--check`: 88.
- Gap 8: `test_fix3_gap1_t21_conserva_medidas_y_traza_del_intento2`. Restaurada la evidencia de GREEN `e8cceba`; las cifras de `f627de3` constan en fix1.
- Changed bilingüe: `test_fix2_gap9_changelogs_bilingues_en_changed_y_trazados_por_tarea`.

**fix3 (intento 3 de la Fase 3, gaps 1, 2, 4, 5, 7; 2026-11-23; Codex gpt-6.2-sol)**
- RED: test_fix3_gap1_t21_conserva_medidas_y_traza_del_intento2 falló con AssertionError (la traza no cita el test) · 2026-11-23
- RED: test_fix3_gap5_recupera_despachos_sin_avisos_ni_descripciones falló con AssertionError (7 despachos omitidos y 2 falsos positivos) · 2026-11-23
- RED `457e0e8` · GREEN `4369db5`. `test_export_interop.py` → 102 passed. Cinco de 15 comandos por runtime conservan la cabecera. `export-interop.py` y `--check` → 88 ficheros. El test de la evidencia detectó ambas mutaciones sobre copias del ledger.

### T-22 — Reglas de este repo fuera de los agentes genéricos y qa condicional (2.8, 2.13)

- **Descripción**: Reglas propias de este repositorio (`export-interop`, `CONTRACTS.md`) viven dentro de agentes genéricos (≈4,2 KB) y `qa.md:114` (2 KB) solo aplica al QA sin UI. Las primeras pasan a `skills/project-extensions/references/custom-agents-repo.md` (solo se lee dentro de custom-agents; replanificado por el orquestador el 2026-11-23: `plugin-dev` ya no existe tras T-11 y `docs/CONSTITUTION.md` no se toca); lo segundo, a una referencia condicional.
- **Changelog**: Los agentes genéricos dejan de cargar reglas que solo valen para el repositorio del plugin.
- **Estado**: completado
- **Cerrada**: 2026-11-27
- **Tiempo humano**: est. 3h · real —
- **Tiempo IA (ejec.)**: est. 0.8h · real 0.13h (medido, `plugin-audit-2/T-22`; reloj 1h 11m, casi todo espera de la suite de 112 ficheros)
- **Dependencias**: T-18, T-19, T-11
- **Archivos**: `agents/planner.md`, `agents/implementer.md`, `agents/qa.md`, `agent-kits/qa/references/sin-ui.md` (nuevo), `skills/project-extensions/references/custom-agents-repo.md` (sustituye a `.claude/skills/plugin-dev/SKILL.md` y `docs/CONSTITUTION.md`, replanificado 2026-11-23), `docs/agents/CONTRACTS.md`, `docs/agents/planner.md`, `docs/agents/qa.md`, `interop/**` (regenerado), `agents/knowledge-curator.md` (nota: la Verificación pide `grep` sin coincidencias en `agents/*.md`; pierde la cita a `CONTRACTS.md` E18, la regla queda), `tests/test_repo_rules_out_of_agents.py` y `tests/fixtures/repo-rules-baseline.json` (nuevos), `tests/test_implementer_core.py` y `tests/fixtures/implementer-core-lines.json` (nota: las líneas E2/E3 del núcleo de T-19 viven ahora en `custom-agents-repo.md`), `docs/{,en/}TOKEN-EFFICIENCY.md` (nota: `test_f4fix2_misc` fija la cifra del implementer)
- **Runtimes**: Constitución y referencias se leen igual en los tres; el consumidor no recibe reglas de este repo.
- **Verificación**:
  - `grep -n "export-interop\|CONTRACTS.md" agents/*.md` → sin coincidencias salvo un puntero a `custom-agents-repo.md`
  - `context-footprint.py --project . --file agents/qa.md` antes/después → menos bytes (`testing/tokens.md`) → ≈2 KB menos
  - puertas de runtimes (cabecera) → verde

- RED: tests/test_repo_rules_out_of_agents.py (8 de 15: agentes que nombran `export-interop`/`CONTRACTS.md`, E2/E3 sin regla de proyecto ni puerta genérica, qa sin referencia y pérdida medida) falló con AssertionError (commit `2990586`) · 2026-11-27
- **Bloque archivado** «T-22 — Evidencia: archivada LIT» — LITERAL (bytes sin cambios) en [execution-history.md](execution-history.md) · SHA-256 `b595af8cd2fe06e05d0b5ec36da9f42be1fc1ce6c6ec1a17d522adcd06e61964`. Tarea cerrada.
- **Bloque archivado** «T-22 — Verificación ejecutada (» — LITERAL (bytes sin cambios) en [execution-history.md](execution-history.md) · SHA-256 `6e2048b17b033253eb0017709b19f1d352d7bbfcf5273700f22a3201576a238e`. Tarea cerrada.
- TDD n/a: cifra decidida por el usuario (2026-11-27); los tests de tamaño exigen la cifra nueva sin xfail.

**Criterios de aceptación**
- [x] `planner` conserva el mecanismo E2/E3 como regla de PROYECTO (`skills/project-extensions/references/custom-agents-repo.md`), no como texto del agente genérico.
- [x] El QA sin UI carga la referencia solo cuando aplica.
- [x] Un proyecto consumidor no pierde ninguna puerta.
- [x] Medido: `planner`, `implementer` y `qa` pierden ≥ 3,5 KB entre los tres (cifra ajustada por decisión del usuario el 2026-11-27: se movieron ≈5,6 KB y las puertas genéricas que conserva un consumidor cuestan ≈1,4 KB, k7). Medido −3.522 caracteres; −3.508 tras el fix1 de la tanda B2 ✓

### T-40 — El plugin mueve el estado de cada tarea en todo el ciclo y el dashboard lo muestra en vivo (decidido por el usuario el 2026-11-23)

- **Descripción**: Hoy el estado de las tareas solo se mueve si el agente se acuerda. `implementer.md` pasa de `en-progreso` a `completado` sin `en-revision`. `adversarial-review` dice en prosa que con gaps las tareas «vuelven a `en-progreso`», pero ningún script lo hace. `ledger-write.py review` abre la cabecera sin tocar estados. Cuando implementa otro proveedor (Codex u OpenCode, o uno implementa y otro revisa), nada mueve el estado: en esta misma iniciativa T-12..T-21 quedaron `completado` con gaps abiertos. El usuario pide que lo haga el PLUGIN, no el orquestador ni el agente de memoria, y que el dashboard muestre en vivo todo lo que pasa. Las transiciones se escriben dentro de los scripts que el flujo ya obliga a ejecutar en los traspasos, sea cual sea el runtime o el proveedor: inicio de tarea → `en-progreso`; fin de la implementación → `en-revision`; apertura de la revisión → `en-revision`; veredicto con Critical/Important → `en-progreso`; veredicto sin Critical/Important → `completado` (con criterios marcados). Cada transición emite además un evento de actividad (tarea, de→a, runtime, rol, fuente) que la consola muestra en vivo.
- **Changelog**: Las tareas pasan solas por En marcha, En revisión y Completada en cualquier runtime, y el dashboard lo muestra en vivo.
- **Estado**: en-progreso
- **Cerrada**: 2026-11-25
- **Tiempo humano**: est. 6h · real —
- **Tiempo IA (ejec.)**: est. 1.5h · real —
- **Archivos**: `agent-kits/shared/ledger-write.py`, `agent-kits/shared/ledger-write.md`, `agent-kits/shared/test_ledger_write*.py`, `agent-kits/shared/usage-meter.py`, `agent-kits/shared/test_usage_meter*.py`, `agent-kits/shared/task-brief.py`, `agent-kits/shared/test_task_brief.py`, `agent-kits/shared/ledger-lint.py`, `tests/test_ledger_lint.py`, `agent-kits/shared/agent-activity.py`, `agent-kits/shared/agent-activity-store.py`, `agent-kits/shared/test_agent_activity*.py`, `hooks/` (solo el aviso de incoherencia del hook posterior a la edición del ledger), `agents/implementer.md`, `commands/dev-cycle.md`, `agent-kits/dev-cycle/references/phase3-subagents.md`, `skills/adversarial-review/SKILL.md`, `skills/adversarial-review/references/lentes.md`, `skills/quick-implement/SKILL.md`, `skills/jira-sync/` (solo si el mapeo de eventos cambia), `skills/plugin-panel/scripts/*.py` y `skills/plugin-panel/assets/*.js` (actividad y tablero), `tests/test_plugin_panel*.py`, `tests/console-*.test.mjs`, `docs/CONVENTIONS.md` + `docs/en/CONVENTIONS.md` (regla 7), `docs/FLOWS.md` + `docs/en/FLOWS.md`, `docs/agents/ROLES.md`, `docs/agents/CONTRACTS.md`, `docs/observability.md` + `docs/en/observability.md`, `docs/roadmap/2026-11-10-plugin-audit-2/tasks.md` (reconciliación de esta iniciativa con la herramienta), `interop/**` (regenerado), `skills/plugin-panel/references/control-center.md`, `tests/fixtures/dev-cycle-modular-replacements.json`, `tests/test_hook_network_egress.py` Fix1: `docs/agents/implementer.md`, `docs/guides/core-workflows.md`, `docs/en/guides/core-workflows.md`, `docs/PLUGIN-PANEL.md`, `docs/en/PLUGIN-PANEL.md`, `CLAUDE.md`, `agent-kits/shared/README.md` (contratos y guías del ciclo), `hooks/run-hook.mjs`, `tests/test_console_codex.py`, `tests/test_console_opencode.py`, `tests/fixtures/opencode-v2-agent-contract.json` (runtime en lanzadores existentes y verificación). Fix2: `skills/jira-sync/scripts/jira-flow.py` (paridad del parser de la columna Tarea). Fix3: `CHANGELOG.md` y `CHANGELOG.es.md` (notas de usuario). Fix4: `docs/TOKEN-EFFICIENCY.md` y `docs/en/TOKEN-EFFICIENCY.md` (cifras vigentes). Fix6: `.gitignore` (índices heredados de Codex). Fix7: `output/pdf/**` (tres ediciones y manifiestos regenerados).
- **Runtimes**: Las transiciones viven en scripts de `agent-kits/shared/` que llaman igual Claude, Codex y OpenCode; la prosa de las piezas solo deja de pedir el cambio manual. Se prueba con los tres runtimes (`--runtime claude|codex|opencode` en el evento) y con proveedores mezclados (implementa uno, revisa otro).
- **Verificación**:
  - `pytest -q agent-kits/shared/test_ledger_write*.py -k "transicion or verdict"` → `passed` (rojo antes: `review` no mueve estados y `verdict` no existe)
  - `pytest -q agent-kits/shared/test_usage_meter*.py -k estado_tarea` → `passed` (rojo antes: `start`/`close` de `<slug>/T-XX` no tocan el ledger)
  - `pytest -q tests/test_ledger_lint.py -k incoherencia_estado` → `passed` (rojo antes: `completado` con gap pendiente no avisa)
  - prueba de punta a punta con la consola arrancada (`control_center.py --project <tmp>`): transición por script → tablero y actividad la muestran en ≤ 7 s, en los tres runtimes
  - puertas de runtimes y de tokens (cabecera) → verde

**Criterios de aceptación**
- [x] Inicio de tarea (`usage-meter.py start --artefacto <slug>/T-XX`, y `task-brief.py` al despachar) → `en-progreso`, si la tarea estaba en `borrador`/`en-progreso`; nunca degrada una `completado` ni una `cancelado`.
- [x] Fin de la implementación (`usage-meter.py close` de la tarea) → `en-revision`; el implementer ya no marca `completado`.
- [x] `ledger-write.py review --tasks …` pone esas tareas en `en-revision` en la misma escritura atómica que abre la cabecera.
- [x] `ledger-write.py verdict --tasks … --attempt N --result gaps|limpio` (nuevo): `gaps` → las tareas con gap Critical/Important vuelven a `en-progreso`; `limpio` → `completado` solo si todos sus criterios están marcados (si no, exit 1 y no escribe). Lo invoca `adversarial-review` al escribir la traza.
- [x] Los estados de fase y la tabla «Resumen de progreso» se recalculan en cada transición.
- [x] Funciona igual con Claude, Codex y OpenCode y con proveedores distintos para implementar y revisar (tests parametrizados por runtime).
- [x] Cada transición emite un evento de actividad (tarea, estado anterior → nuevo, runtime, rol, fuente) sin datos personales; la consola muestra el cambio en el tablero y en Actividad en ≤ 7 s (prueba de punta a punta).
- [x] `ledger-lint` (y el hook posterior a la edición del ledger, que solo informa) avisa de incoherencias: `completado` con gap pendiente en su última revisión; revisión abierta sin veredicto con tareas en `en-progreso`; `en-progreso` con el marcador de medición ya cerrado.
- [x] Degrada sin bloquear: sin Python, ledger ilegible o lock ocupado → aviso y el ciclo sigue (la transición se reintenta en el siguiente traspaso).
- [x] Esta iniciativa se reconcilia con la propia herramienta (no a mano): T-12..T-21 quedan en el estado que les toca según su revisión.


RED: `test_transicion_review_opens_header_with_states_and_phase` falló con 0 tareas en revisión; la fase no transiciona · 2026-11-24.


RED: `test_verdict_clean_is_all_or_nothing_and_updates_summary` falló con verdict era una operación desconocida (exit 2) · 2026-11-24.


RED: `test_transicion_brief_only_writes_on_explicit_dispatch` falló con flag --dispatch no reconocido · 2026-11-24.


RED: `test_estado_tarea_handoffs_and_events` falló con flag --runtime no reconocido para los tres runtimes · 2026-11-24.


RED: `test_estado_tarea_busy_writer_is_nonblocking_and_next_handoff_recovers` falló con KeyError avisos con el writer ocupado · 2026-11-24.


RED: `test_incoherencia_estado_gap_and_open_review` falló con cero avisos ante incoherencias de estado · 2026-11-24.


RED: `test_task_transition_on_board_and_activity_within_seven_seconds` falló con meter rechazó --runtime antes de publicar tablero y actividad · 2026-11-24.


RED: `test_transicion_reconcile_uses_latest_review_without_inventing_one` falló con reconcile era una operación desconocida · 2026-11-24.

- **Verificación ejecutada** (2026-11-24): RED `df734b0` (16 failed, 2 passed). Pruebas Python de traspasos y regresión: 385 passed, 3 skipped. Puertas Python de runtimes, consola, fuentes y contexto: 346 passed, 3 skipped. Historial y consola: 344 passed, 2 skipped. Contratos y diagramas: 33 passed. Dos mutantes detectados en copia con cmp. Puerta Node de runtimes y consola (6 ficheros): 267 passed, 6 skipped, 0 failed. Tres traspasos con runtime constante y tres mezclados validados. Consola CLI aislada y tablero real en Edge, tiempos tablero/Actividad: Claude 2,556/2,928 s, Codex 2,722/3,137 s, OpenCode 2,281/2,582 s. Hook de edición: aviso visible, exit 0. Interop 88 al día; linter y evals 0 errores; dieta 0 pérdidas en ambas skills; vía rápida ahorra 6.167 tokens y evaluator 15.465 bytes LF.
- **Interpretaciones**: k1: `--dispatch` explicita que se va a despachar; la consulta sigue siendo de lectura. k2: los eventos del ledger tienen su propio historial local acotado y conservan el opt-in de los hooks. Si falla publicar actividad, queda un aviso tras el cambio canónico. k3: `reconcile` reconoce revisiones históricas y conserva el estado de tareas sin veredicto. Se entrega T-40 en revisión.
- **Bloque archivado** «T-40 — Fuera de Archivos inicial» — LITERAL (bytes sin cambios) en [execution-history.md](execution-history.md) · SHA-256 `ff1c67e5b07feb42c7511298d0254817c4103f94321e024c1df66422120b20c6`. Tarea cerrada.

**T-40 Fix7 a Fix3 y Fix1** — archivado LITERALMENTE (bytes sin cambios: RED, GREEN, gaps corregidos y verificaciones) en [execution-history.md](execution-history.md), sección «Archivado 2026-11-26 — T-40 Fix7 a Fix3 y Fix1» · SHA-256 `2eae7ead2b5b8392402d2b498ec5c3aa242fc5c4819222d463aabf7ec7ffcfe7`. Tarea cerrada (T-40, 2026-11-25); el bloque Fix2 sigue en el ledger porque lo leen tests; se movió el 2026-11-26 por el tope de lectura de 256 KiB.

**Fix2** · RED `e43426c`, `9d19226` · 0.01h sin medir.
RED: `test_fix2_gap1_ledger_records_verification` falló con bloque ausente · 2026-11-24
RED: `test_fix2_gap2_critical_cell_blocks_clean_verdict_brief_and_jira` falló con veredicto ok u omisión del gap · 2026-11-24
RED: `test_fix2_gap3_noop_handoff_only_reads_once` falló con parse completo; la escritura hizo 2 lints · 2026-11-24
RED: `test_fix2_gap3_meter_handoff_avoids_second_interpreter` falló con otro intérprete · 2026-11-24
RED: `test_fix2_gap4_phase_state_respects_cancellation` falló con completado/en-progreso · 2026-11-24
RED: `T-40 fix2 gap 5` falló con panel duplicado, posición y orden/ventana (3/3 mutantes; copia y cmp) · 2026-11-24
RED: `test_fix2_gap6_ledger_discloses_concurrent_doc_assertion` falló con nota ausente · 2026-11-24
RED: `test_fix2_gap7_start_reports_unsaved_marker_when_state_locked` falló con marker_saved ausente · 2026-11-24

TDD n/a: aserción de texto añadida con su doc (PLUGIN-PANEL, fix1).

Verificación fix1+fix2. pytest afectados 570 passed+2 omit.; consola Py 141+2 omit. (E2E 3/3 max. 0.681 s); node --test tests/console-live.test.mjs 8 passed, inventory 4; runtimes Py 151, Node 257+6 omit.; export-interop --check 88 al día; lint_plugin.py 0 errores/16 avisos; evals/check.py 228/0; tokens Py 96+1 omit., ahorro 6157, evaluator 15465 B LF, diet 0+0.

Medianas en s (226087 B, n=9, c34e9e0/5e397d0/af8dde3). Start cambio 0.191/0.833/0.557, sin cambio 0.203/0.587/0.337. Close cambio 0.188/0.777/0.577, sin cambio 0.202/0.561/0.359.

`reconcile --dry-run --tasks T-12..T-23,T-40` (antes de close):
`{"changed": false, "dry_run": true, "input_sha256": "2709569f8b2c9365766788fcea1bb5368698bf3d55f790d4e82eb57877a85180", "operation": "reconcile", "output_sha256": "2709569f8b2c9365766788fcea1bb5368698bf3d55f790d4e82eb57877a85180", "schema_version": 1, "states": {"T-12": "completado", "T-13": "completado", "T-14": "completado", "T-15": "borrador", "T-16": "borrador", "T-17": "borrador", "T-18": "borrador", "T-19": "borrador", "T-20": "completado", "T-21": "completado", "T-22": "borrador", "T-23": "en-progreso", "T-40": "en-progreso"}, "status": "ok", "warnings": ["T-02: en-progreso con medición cerrada", "T-23: en-progreso con medición cerrada", "ledger de 226087 bytes (aviso a 60000 bytes por tokens; tope de lectura 262144 bytes): archiva la historia cerrada con `python3 agent-kits/shared/ledger-archive.py docs/roadmap/2026-11-10-plugin-audit-2 --apply`"]}`

## Fase 4 — Simplificación del código

**Estado**: completado · **Est.**: 34.5h humanas · **Real**: — · 1725 € · 2470k tokens
- **Evidencia (corrección de offsets, revisión intento 2 de T-45, fila 2)**: (bd3ecdd) `inicio`/`fin` de `secciones_revision` traducidos al texto original por línea y columna (`ledger-lint.py` y su copia de respaldo en `jira-flow.py`; `sin_vallas` intacto); `ledger-archive.bloques_revision` usa `inicio`/`fin` directos; el aviso de recuento cuenta líneas reales; aviso nuevo de fila de revisión partida. `test_ledger_offsets.py` 11 passed; suites ledger, roadmap_sync, jira_flow y copias 417 passed, 10 skipped; ledger-lint 0 incoherencias; lint 0 errores y 16 avisos; interop 84 al día. Auditoría de las 53 versiones con archivado y las 413 de `tasks.md`: los SHA casan y cada bloque empieza en su cabecera; el único daño fue la fila 8 partida por `dd96550`, recompuesta en `aad09c0`. IA 0,47 h (medido).

RED: `agent-kits/shared/test_ledger_offsets.py` falló con 9 AssertionError en 65580ab: `texto[inicio:]` no empieza en «## Revisión de dos lentes» (canónico y jira-flow), `verdict` escribe fuera de su sección y falta el aviso de fila partida · 2026-12-07.

### T-23 — CI en paralelo y sin ejecuciones duplicadas (4.1)

- **Descripción**: La CI tarda 875 s: pytest en serie (749 s) y suites que son script y test corren dos veces (23 por recuento rápido, 27 según el análisis: se fija el número real). Se añade `pytest -n auto`, se quita el bucle donde pytest ya recoge el fichero y se publica `--durations`. Adelantable al inicio. Tras T-08 la CI pierde ≈11,8 K líneas de test de Kwipu y Graphiti.
- **Changelog**: La CI es unas 2,5 veces más rápida al paralelizar pytest y no repetir suites.
- **Estado**: completado
- **Cerrada**: 2026-12-03
- **Tiempo humano**: est. 2h · real —
- **Tiempo IA (ejec.)**: est. 0.5h · real 0.55h (medido; ventana compartida con T-02..T-07) + fix5 a fix16 sin horas propias (ventanas imputadas a T-06; la de fix16 y la de fix18 de T-23 se midieron en la misma ventana que las de T-06) + 0.32h en fix19 `(estimado: marcador T-23-fix19, ventana de pared 13:53-14:30 UTC = 0.61h x 0.52)` + 0.56h en fix21 `(estimado: marcador T-23-fix21, ventana de pared 09:03-10:08 UTC = 1.09h x 0.52)` + fix24 en la ventana de T-06-fix24 (la misma, imputada a T-06) + 0.19h en fix25 (medido: marcador T-23-fix25, 2.38 EUR)
- **Archivos**: `tests/codex-plugin-state.test.mjs` (intento 12, orquestador: la regex del test de `candidates()` acepta CRLF; en un checkout de Windows `run-hook.mjs` llega con CRLF y el test daba rojo) · `docs/roadmap/2026-11-10-plugin-audit-2/testing/perf.md` (lo escribe el orquestador con las medidas de T-07 y T-23; el guardarraíl veta `testing/` al implementer) · `ci.yml.MANUAL-COPY` y `.github/workflows/ci.yml` (idénticos, comprobado con `diff`; el paso `pip install pytest pyyaml` de `:30-31` añade `pytest-xdist`), `tests/test_ci_manual_copy.py`, `tests/test_ci_skill_suites.py`, `tests/test_suites_no_pytest.py` · añadidos por la nota de alcance: `pytest.ini` (solo registra el marcador `serie`), `tests/test_redact_fix3.py`, `tests/test_npm_payload.py` (fix4: timeout de `npm pack` 120 → 600 s), `tests/test_local_state_fix3.py` (fix4: módulo al paso serie, plazo de pared del almacén), `agent-kits/shared/test_redact.py`, `agent-kits/shared/test_plan_review_summary.py`, `tests/test_agent_activity_store.py`, `tests/test_bench_session_end.py`, `tests/opencode-plugin.test.mjs` (fix1: espera a que el hijo escriba el JSON), `tests/test_lint_plugin.py`, `tests/test_ledger_lint.py`, `tests/test_dashboard.py` (fix1: wrappers `test_suite_legada_*` de sus `main()`/`run()`) (marcados `@pytest.mark.serie`: miden tiempo de pared o dependen del orden de lecturas y fallan bajo `-n auto`; corren en un paso aparte sin xdist), `agent-kits/shared/agent-activity-store.py` (fix5), `agent-kits/shared/test_redact.py` (fix5) · fix7 (corrección de fix8, gap 9: faltaban): `agent-kits/shared/test_ledger_view.py` (paso serie), `tests/test_graphiti_security.py` (huella del lanzador) · fix8: `agent-kits/shared/test_journal_io_deadline.py` (nuevo), `agent-kits/shared/journal-io.py` (plazo inyectable solo bajo `PYTEST_CURRENT_TEST`), `agent-kits/shared/test_journal.py`, `tests/test_redact_fix3.py`, `tests/test_native_guard_failclosed.py` (prueba de plazo al paso serie), `tests/test_panel_review_panel_server.py` (2 pruebas al paso serie) · fix9: `tests/test_fix9_plazos_inyectados.py` (nuevo), `agent-kits/shared/test_journal.py` (sin aserciones de pared), `tests/test_panel_review_panel_server.py` (BODY_TIMEOUT inyectado, sin paso serie), `tests/test_redact_fix3.py` (demo ×12 por la decisión de la puerta y sonda al crecimiento real) · fix10: `agent-kits/shared/test_journal.py`, `tests/test_fix9_plazos_inyectados.py` (vigía), `tests/test_redact_fix3.py`, `agent-kits/shared/journal-io.py` y `journal-capture.py` (`settled`: espera el estado transitorio de dos enlaces), `skills/training-data-services/scripts/test_dataset_assembler.py` y `agent-kits/shared/test_knowledge_read_context.py` (rojos de réplica de tiempo de pared) · fix12: `agent-kits/shared/journal-io.py`, `agent-kits/shared/test_journal.py`, `tests/installer.test.mjs` (el test de la CLI colgada mide desde el arranque de la CLI) · fix14 y fix15 (declarados en fix15, gap 14): `install/install.mjs` (`detached: true` en `correr` y el vigilante de señales: cambio de conducta en Linux y macOS), `agent-kits/shared/journal-capture.py`, `agent-kits/shared/journal-io.py`, `agent-kits/shared/journal.py` (presupuesto por proceso y plazo desde el arranque), `agent-kits/shared/test_journal_fix14.py`, `agent-kits/shared/test_journal_fix15.py` (nuevo), `hooks/opencode-plugin.js` y `interop/opencode/plugins/custom-agents/index.js` (regenerado: opt-in de la actividad), `tests/opencode-plugin.test.mjs`, `tests/helpers/opencode-context.mjs`, `tests/installer.test.mjs` · fix16: `tests/codex-query-deadline.test.mjs` (RED 2: el plazo corre desde que el worker está listo), `tests/hook-budget.test.mjs`, `tests/opencode-plugin.test.mjs` (fixture de 120 s con sondeo), `tests/installer.test.mjs` (3 tests de registro previo), `agent-kits/shared/codex-plugin-state.mjs` (`terminateProcessTree` en paralelo, plazo desde que el worker está listo), `agent-kits/shared/journal-io.py` (mínimo en la primera espera real), `hooks/run-hook.mjs` (8 s de captura de OpenCode; la confirmación de la limpieza toma hasta 10 s dentro de la ventana de 20 s del catálogo del adaptador), `install/install.mjs` (registro previo, limpieza de restos; ya no existe `TIMEOUT_CAZA`: la caza de restos usa el barrido con identidad; fix18: las sondas `--version` no arrancan un worker), `tests/process-tree-fix17.test.mjs` (fix17: nuevo; el árbol con identidad, `queryPlan` y `runBounded`), `tests/artifact-dom-security.test.mjs` (fix17, gap 22: el navegador headless se relanza si sale con código ≠ 0), `docs/{,en/}FLOWS.md`, `docs/{,en/}INTEROP.md` y `docs/{,en/}observability.md` (fix17, gap 13: plazos reales), `tests/hook-docs-marker.test.mjs`, `tests/hook-guard-delivery.test.mjs`, `tests/test_console_transport.py` y `tests/test_mermaid_blocks.py` (fix17, gap 22: rojos de la suite completa atribuidos, ver j17) · `tests/test_statusline_cache.py` y `tests/test_agent_activity_store.py` (suite completa tras fix17, orquestador: dos tests que medían la máquina, ver «Suite completa tras fix17») · fix18: `agent-kits/shared/agent-activity-store.py`, `agent-kits/shared/local-state.py`, `agent-kits/shared/codex-plugin-state.mjs`, `install/install.mjs`, `statusline/roadmap-statusline.sh`, `tests/test_agent_activity_store.py`, `tests/test_agent_activity_tail.py`, `tests/process-tree-fix18.test.mjs`, `tests/test_statusline_scan_fix18.py`, `tests/installer.test.mjs`, `docs/FLOWS.md`, `docs/en/FLOWS.md` · fix18b: `agent-kits/shared/test_doctor.py`, `agent-kits/shared/test_plan_review_summary.py`, `agent-kits/shared/test_guardrail_fix14.py`, `tests/session-end-budget.test.mjs` · fix18c: `skills/training-data-services/scripts/test_case_recorder.py`, `skills/training-data-services/scripts/test_dataset_assembler.py` · fix18d: `skills/knowledge-services/scripts/test_backend_graphiti.py`, `skills/knowledge-services/scripts/test_backend_markdown_read.py` · fix19: `install/mkdir-p.mjs` (nuevo), `install/install.mjs`, `install/manifest-auth.mjs`, `tests/mkdir-p-fix19.test.mjs` (nuevo), `tests/codex-staging-fix19.test.mjs` (nuevo), `tests/installer.test.mjs` (fixture del bundle copia `mkdir-p.mjs`; `cli()` crea su TEMP con `mkdirP`) · fix24 (intento 19): `agent-kits/shared/agent-activity-store.py`, `agent-kits/shared/local-state.py`, `agent-kits/shared/codex-plugin-state.mjs`, `install/install.mjs`, `tests/test_agent_activity_fix24.py`, `tests/process-tree-fix24.test.mjs`, `tests/install-promover-fix24.test.mjs`, `tests/session-end-budget.test.mjs`, `tests/test_hook_network_egress.py` (huella revisada), `docs/INTEROP.md`, `docs/en/INTEROP.md` · fix25 (intento 20): `tests/test_agent_activity_fix25.py` (nuevo), `agent-kits/shared/agent-activity-store.py`, `agent-kits/shared/local-state.py`, `tests/test_hook_network_egress.py` (huella revisada: solo `import codecs`)
- **Bloque archivado** «T-23 — Evidencia: MEDIDA (Linux» — LITERAL (bytes sin cambios) en [execution-history.md](execution-history.md) · SHA-256 `6ef393f59c4f38e7c617387f6843f7f9b41c1f88d4d733842eed0ce880de612c`. Tarea cerrada.
- **Runtimes**: La CI sigue ejecutando `node --test` de Codex y OpenCode. Con diferencia de conducta: en Linux y macOS `correr` lanza la CLI con `detached: true` (fix14) y tras un vigilante de señales (fix15), y el adaptador de OpenCode solo lanza el handler de actividad con `sesion.actividad: true` (fix15); en Windows no cambia la conducta.
- **Verificación**:
  - `pytest -q tests/test_ci_manual_copy.py tests/test_ci_skill_suites.py tests/test_suites_no_pytest.py` → verde (rojo antes: un test exige que el bucle solo ejecute las suites sin `def test_`)
  - en Linux (`python:3.11-slim`, LF): `python -m pytest tests agent-kits/shared -n auto -q --durations=20` → mismos tests y resultado y tiempo < 50 % del serie, anotado en `testing/perf.md`

**Criterios de aceptación**
- [x] El bucle solo ejecuta los ficheros que pytest NO recoge (sin `def test_`).
- [x] `-n auto` no rompe los tests que usan puertos, `os.chdir` o ficheros compartidos (los que fallen se marcan `xdist_group`/serie, con motivo).
- [x] Se publica `--durations` en el resumen de la CI.


RED: `tests/test_suites_no_pytest.py::test_el_bucle_de_ci_solo_ejecuta_lo_que_pytest_no_recoge y ::test_la_ci_paraleliza_pytest_y_publica_durations` falló con AssertionError: el bucle itera todo tests/test_*.py (sin grep -L) y falta pip install pytest-xdist / -n auto / --durations en ci.yml · 2026-11-11.

**fix1 a fix14 de T-23** — archivado LITERALMENTE (bytes sin cambios) en [execution-history.md](execution-history.md), sección «Archivado 2026-11-16 — T-23 fix1 a fix14» · SHA-256 `915865a00e3410bb34d98c6e0764fce39c7fb0db2d0816cde2808ffa862aec3c`. Se movió en fix17 por el tope de lectura de 256 KiB; lo vigente (fix17) sigue abajo.

**fix15 de T-23** — archivado LITERALMENTE (bytes sin cambios) en [execution-history.md](execution-history.md), sección «Archivado 2026-11-16 — T-23 fix15» · SHA-256 `b23a3903f817680accd73068cb150fd44ed71e9e06e477b754a3eb7afe64e37c`. Se movió en fix16 para dejar sitio al ledger bajo el tope de lectura; lo vigente (fix16) sigue abajo.

**fix16 de T-23** — archivado LITERALMENTE (bytes sin cambios) en [execution-history.md](execution-history.md), sección «Archivado 2026-11-16 — T-23 fix16» · SHA-256 `9be0ab2e8a81513385bb906f9d5f91f5a7576e0d0e772d575ec61bcfbc911a7b`. Se movió en fix17 por el tope de lectura de 256 KiB; lo vigente (fix17) sigue abajo.

**fix17 de T-23** — archivado LITERALMENTE (bytes sin cambios; incluye la suite completa tras fix17) en [execution-history.md](execution-history.md), sección «Archivado 2026-11-17 — T-23 fix17» · SHA-256 `43584ded2e4a99e0fc2054096a3d1737322da12293518a62d55722d0bd0d6cd4`. Se movió en fix18 por el tope de lectura de 256 KiB; lo vigente (fix18) sigue abajo.

**fix18 a fix24 de T-23** (con fix18b, fix18c, fix18d y los rojos de suite de fix20 a fix23) — archivados LITERALMENTE (bytes sin cambios) en [execution-history.md](execution-history.md), sección «Archivado 2026-11-20 — T-23 fix18 a fix24» · SHA-256 `530a3319417d34a96ad58909359230ac9b9db8b67ea7eabe7093378ff36574fc`. Se movieron el 2026-11-20 por el tope de lectura de 256 KiB, antes de la Fase 3. La medida emparejada final se hizo el 2026-12-03 (orquestador): serie 1.314 s, paralelo 463 s = 35 %, mismos 14.337 tests, en `testing/perf.md` «Medida emparejada final»; T-23 pasó a revisión (intento 20).

**Fix25 de T-23** (intento 20, gaps 1-4) · RED `4e75fa9`, GREEN `a32f04e`. RED: `test_t23_fix25_*` falló con `invalid_state` tras un prefijo real de 40/1/7/120 B, `['T0','T1','T2','X','T0',…]`, ventana `caducada` y `StateIO.append reabre el fichero` · 2026-12-03. Gap 1: `append` recorta la línea cortada hasta el último `\n` en el mismo fd; el lector solo descarta un prefijo estricto de objeto JSON (`_json_prefix`, sin orden de clave). Gap 2: `plegado` acumula ids (512). Gap 3: firma revalidada bajo el cerrojo (línea y pliegue). Gap 4: `O_RDWR|O_APPEND` + `lseek`/`read`; Linux p50 2,57-2,64 ms (antes 2,62-3,77). Mutantes 5/5; Win 1.265 ✓; Linux `--init` 1.261 ✓; node fix24 ✓.

### T-24 — Hooks: UserPromptSubmit asíncrono, un handler post-edición, carga perezosa (4.8)

- **Descripción**: `UserPromptSubmit` es síncrono y no emite nada (`hooks/hooks.json:105-115`; 1,2-2,1 s por prompt medidos), cada edición lanza `node` por tres handlers y `SessionStart` compila 6.700 líneas de Python antes de comprobar si hay proyecto. Se marca `async`, se unen los handlers de `PostToolUse` en uno y se carga perezosamente.
- **Changelog**: Los hooks añaden menos latencia por prompt y por edición.
- **Estado**: completado
- **Cerrada**: 2026-12-04
- **Tiempo humano**: est. 5h · real —
- **Tiempo IA (ejec.)**: est. 1.2h · real 0.72h (medido)
- **Dependencias**: T-23
- **Archivos**: `hooks/hooks.json`, `hooks/run-hook.mjs`, `hooks/session-context.py`, `hooks/ledger-post.py`, `hooks/opencode-plugin.js`, `scripts/export-interop.py`, `interop/codex/hooks.json`, `interop/opencode/plugins/custom-agents/**`, `tests/{test_hooks_config,test_bench_hooks,test_session_context,test_export_interop}.py`, `tests/{opencode-plugin,hook-runtime,hook-budget}.test.mjs`, `docs/{,en/}INTEROP.md`, `docs/{,en/}observability.md`, `scripts/bench-hooks.py`, `tests/{test_hook_network_egress,test_hooks_shell,test_ledger_post,test_f4fix3_kit}.py` (nota: `test_f4fix3_kit` crea `.claude/` en el caso `drain`, la cola vive ahí; `launches()` mide el registro; el egress fija los SHA de `run-hook.mjs` y `session-context.py`; los otros dos leían el registro viejo)
- **Runtimes**: Claude: `async` y handler único; Codex y OpenCode: solo lo que el exportador y el adaptador soportan (ver criterio).
- **Verificación**:
  - `pytest -q tests/test_hooks_config.py -k async_prompt` → `passed` (rojo antes: `user-prompt-capture.sh` sin `async` en `hooks/hooks.json:105-115`)
  - `pytest -q tests/test_bench_hooks.py tests/test_session_context.py tests/test_export_interop.py` → verde; `node --test tests/opencode-plugin.test.mjs tests/hook-runtime.test.mjs` → verde
  - puertas de runtimes (cabecera) → verde
  - lectura (manual, sesión real; M-D) → en Codex el hook de `UserPromptSubmit` con `async` captura el prompt sin bloquear el turno; si no, el exportador no lo propaga

**Criterios de aceptación**
- [x] Medido (`test_bench_hooks.py`): el turno ya no espera al hook de `UserPromptSubmit` en Claude (hoy 1,2-2,1 s) y una edición dispara un solo `node`.
- [x] Codex: `interop/codex/hooks.json` solo marca `async` donde ya lo hace el exportador (`:103`, actividad); ninguna suite demuestra que lo honre en `UserPromptSubmit`: no se propaga sin M-D.
- [x] OpenCode no cambia: su catálogo de bindings (`hooks/opencode-plugin.js:28-34`) ya tiene un `post` único y no existe `async`; `SessionStart` sin proyecto no importa módulos pesados.

RED: `tests/test_hooks_config.py::test_async_prompt_{capture_does_not_hold_the_turn,one_post_edit_handler}` fallaron con AssertionError (`[None] != [True]`, handlers `mark-docs-pending.sh`+`ledger-post.py`), `tests/test_bench_hooks.py::test_turn_waits_on_no_prompt_hook_and_one_node_per_edit` con AttributeError (`launches` no existe), `tests/test_session_context.py::test_lazy_loading_*` (5 casos) con AssertionError (carga journal/progress/knowledge sin proyecto), `test_export_interop.py::test_codex_hooks_solo_eventos_que_dispara` (2 handlers) y `hook-runtime.test.mjs` «post-edit is the single edit handler» (`unknown hook`) · 2026-12-03.

- **Bloque archivado** «Evidencia (2026-12-03): UserPromptSubmit» — LITERAL (bytes sin cambios) en [execution-history.md](execution-history.md) · SHA-256 `987d2c428069dfcc46e9ff8e7b5f0ab7a1b2c038288124ff2556b7fc6df039ad`. Tarea cerrada.

### T-25 — Retirar los cuatro alias shell de hooks y apuntar sus tests al lanzador (4.2)

- **Descripción**: `hooks/run-hook.mjs:331-345` ejecuta Python para cuatro alias shell: `session-context.sh` (330 líneas), `session-journal.sh` (86), `subagent-progress.sh` (41) y `user-prompt-capture.sh` (54): 511 líneas. NO lo son `mark-docs-pending.sh` (registrado en `hooks.json`, pasa por `runtime-entry.sh`), las dos guardias de copias locales ni `ledger-lint-warn.sh`/`progress-line.sh` (en `known`, `:130-132`): se quedan. Los tests de los cuatro pasan al lanzador; los nombres `*.sh` se CONSERVAN como identidades de hook (`interop/codex/hooks.json`, `hooks/opencode-plugin.js:29-33`), o se declara la ruptura.
- **Changelog**: Los hooks ejecutan y se prueban por el mismo camino: se eliminan los scripts shell que nadie ejecuta.
- **Estado**: completado
- **Cerrada**: 2026-12-04
- **Tiempo humano**: est. 5h · real —
- **Tiempo IA (ejec.)**: est. 1.2h · real 1.14h (medido: 0.55h + fix1 0.59h)
- **Dependencias**: T-24
- **Archivos**: `hooks/{session-context,session-journal,subagent-progress,user-prompt-capture}.sh` (borrar), `hooks/run-hook.mjs`, `tests/{test_hooks_shell,test_session_context,test_hooks_config,test_export_interop,test_ledger_post,test_memory_path,test_native_guard_launcher,test_console_encoding,test_plugin_panel}.py`, `tests/{hook-runtime,hook-budget,hook-post-preflight,opencode-plugin}.test.mjs`, `tests/fixtures/panel-redesign/bundle/hooks/**`, `agent-kits/shared/{README.md,doctor-reference.md,doctor.py,journal.py,progress-report.py,skill-index.py,test_doctor.py}`, `skills/plugin-panel/scripts/build_panel.py`, `docs/{CONVENTIONS,FLOWS,SPECIALIZATION,observability}.md`, `docs/en/{CONVENTIONS,FLOWS,SPECIALIZATION,observability}.md`, `evals/README.md`, `.gitignore`, `interop/**` (regenerado); en todos solo las líneas que citan los cuatro alias; `tests/fixtures/session-context-golden.json` (nota T-25: la referencia fija que sustituye al oráculo shell de `test_session_context.py`); `docs/roadmap/2026-11-10-plugin-audit-2/testing/t25-tests-hooks.md` (tabla de los 74 casos de `test_hooks_shell.py`; la escribe el orquestador porque la guardia del implementer solo deja `tasks.md`); `tests/test_hook_network_egress.py` y `tests/test_native_role_context.py` (leían los shells retirados; añadidos por el orquestador en la revisión intento 1, Minor A2)
- **Runtimes**: Los `.sh` son identidades de hook: en Codex (`interop/codex/hooks.json`) y OpenCode (`hooks/opencode-plugin.js:29-33`, `tests/opencode-plugin.test.mjs`) se conservan los nombres; renombrarlos rompería instalaciones hechas.
- **Verificación**:
  - `pytest -q tests/test_hooks_shell.py tests/test_session_context.py tests/test_hooks_config.py` → verde: los 74 casos de `test_hooks_shell.py` siguen o se sustituyen con motivo escrito; `test_session_context.py:174` (que compara con el shell) pasa a una referencia fija
  - `node --test tests/hook-runtime.test.mjs tests/opencode-plugin.test.mjs tests/hook-post-preflight.test.mjs` → verde (aceptan los nombres `*.sh`, `opencode-plugin.test.mjs:125,179,461`)
  - puertas de runtimes (cabecera) → verde
  - lectura (manual, instalación real; M-E) → una instalación previa de Codex u OpenCode se actualiza y los hooks siguen disparando con los mismos nombres

**Criterios de aceptación**
- [x] Los cuatro `.sh` no existen y los hooks siguen funcionando en Claude, Codex y OpenCode con los mismos identificadores (`grep -c "\.sh" interop/codex/hooks.json hooks/hooks.json` igual que antes).
- [x] Los tests cubren Windows y Linux (comillas, `-I -S`, timeouts) y los casos que afloren se arreglan en el `.py`; los cinco shells que se quedan siguen con sus tests.


RED: `tests/test_hooks_config.py::test_t25_los_cuatro_alias_shell_no_existen_y_conservan_su_identidad` falló con AssertionError: alias shell retirados que siguen en hooks/: los cuatro · 2026-12-04.

- **Bloque archivado** «Evidencia (2026-12-04): −513 líneas (los» — LITERAL (bytes sin cambios) en [execution-history.md](execution-history.md) · SHA-256 `f02a5f38e5453bcd1bee7e750b566b909d900af12630f3d654844470686d9394`. Tarea cerrada.

- **Bloque archivado** «Fix1 (gaps 1-6; RED 55e0bf4 y 85e3a6a, G» — LITERAL (bytes sin cambios) en [execution-history.md](execution-history.md) · SHA-256 `f986b0085e42f1ee2e8cb798bdb1ca5e79a9057aff8ebd6136080e9b240ed5bf`. Tarea cerrada.

### T-26 — Quitar las copias literales dentro de agent-kits/shared (4.3)

- **Descripción**: `journal.py:262-553` replica `redact.py` y `task-brief.py:662-922` replica `ledger-lint.py`, módulos que ya se importan entre sí en `agent-kits/shared`. Se borran las copias intra-`shared` (−550 líneas) y se conservan las que cruzan a `skills/`. ADR-016 y `copias.json` las declaran: se enmiendan.
- **Changelog**: journal y task-brief usan directamente redact y ledger-lint en lugar de llevar su propia copia.
- **Estado**: completado
- **Cerrada**: 2026-12-04
- **Tiempo humano**: est. 4h · real —
- **Tiempo IA (ejec.)**: est. 1h · real 3.7h (medido; la ventana solapa el inicio de T-28 y el corte de sesión)
- **Dependencias**: T-19, T-08
- **Archivos**: `agent-kits/shared/copias.json`, `tests/test_copias_declaradas.py`, `agent-kits/shared/{journal,task-brief,redact,ledger-lint}.py`, `agent-kits/shared/test_{journal,task_brief}.py`, `docs/knowledge/adr/ADR-016-copias-declaradas-con-test-de-identidad.md` (enmienda vía `knowledge-curation.py propose`), `agent-kits/shared/{test_redact,test_ledger_write_transitions,test_ledger_archive}.py`, `agent-kits/shared/README.md`, `tests/test_redact_fix3.py`, `skills/jira-sync/scripts/jira-flow.py`, `scripts/lint_plugin.py`, `docs/agents/CONTRACTS.md` (nota: tests que comparaban las copias retiradas o cargaban el parser de task-brief; comentarios que nombraban a task-brief como respaldo, el de jira-flow idéntico al canónico)
- **Verificación**:
  - `pytest -q tests/test_copias_declaradas.py (la Verificación citaba `test_copias_identidad.py`, que no existe; corregido por el orquestador en la revisión intento 1)` → verde con el registro reducido (rojo antes: el test aún exige las copias que se borran)
  - `pytest -q agent-kits/shared/test_journal.py agent-kits/shared/test_task_brief.py agent-kits/shared/test_journal_selection.py` → verde; sin el módulo canónico → aviso, no traceback

**Criterios de aceptación**
- [x] Las copias borradas salen de `copias.json` y queda escrita la propuesta de enmienda de ADR-016.
- [x] Cuando el módulo canónico falta (kit suelto), journal y task-brief degradan con aviso (lo que antes cubría la copia).
- [x] Las copias que cruzan a `skills/` siguen guardadas por el test de identidad.

RED: `tests/test_copias_declaradas.py::test_t26_no_quedan_copias_dentro_de_agent_kits_shared` falló con AssertionError (6 copias intra-`shared`: `revision_hdr_pattern`, `sin_vallas`, `secciones_revision` en `task-brief.py`, `redact_redactar` en `journal.py` y dos fuera de T-26, `taxonomy_fallback` y `sanear_detalle`, por las que el test se acotó a esos dos ficheros), `agent-kits/shared/test_task_brief.py::test_t26_sin_ledger_lint_degrada_con_aviso_y_sin_copia_local` con `hasattr(tb, 'secciones_revision')`, `test_t26_kit_suelto_sin_ledger_lint_genera_el_brief` sin el aviso «ledger-lint.py no disponible» y `agent-kits/shared/test_redact.py::test_t26_journal_sin_redact_redacta_todo_y_avisa` con el centinela `--8<-- redact` aún en `journal.py` · 2026-12-03.

- **Bloque archivado** «Evidencia (2026-12-03): task-brief.py −5» — LITERAL (bytes sin cambios) en [execution-history.md](execution-history.md) · SHA-256 `2e6dd3020995f093a82ae1068dacdb7691ce418cff0fd4a8282e9d63568933e8`. Tarea cerrada.

### T-27 — Instalador: comprobaciones duplicadas y ramas muertas (4.10)

- **Descripción**: `install/install.mjs` (3.010 líneas) repite 5 comprobaciones de «dentro de la raíz» (`:1624-1646`); el análisis cree inalcanzables unas ramas legacy (`:466-497`), pero `:464-470` es la detección de copia heredada de OpenCode: hay que probar con cobertura cuáles están muertas. El hallazgo 4.12 (capa bash del lanzador solo para guardrails) no se sostiene: `runtime-entry.sh` también ejecuta `mark-docs-pending.sh`, registrado en `hooks/hooks.json`; queda fuera.
- **Changelog**: El instalador comprueba en un único sitio que cada ruta que escribe o borra queda dentro de su destino, sin cambiar lo que instala.
- **Estado**: completado
- **Cerrada**: 2026-12-04
- **Tiempo humano**: est. 2.5h · real —
- **Tiempo IA (ejec.)**: est. 0.7h · real 0.2h (medido)
- **Dependencias**: T-25
- **Archivos**: `install/install.mjs`, `install/providers.mjs`, `tests/{installer,install-auth,codex-native-install}.test.mjs`, `docs/{,en/}INSTALL.md`
- **Runtimes**: El instalador es la vía de Codex y OpenCode: no se retira ninguna vía de instalación.
- **Verificación**:
  - `node --test tests/installer.test.mjs tests/install-auth.test.mjs tests/codex-native-install.test.mjs` → mismos casos en verde (rojo antes: un test fija la comprobación única de raíz)
  - `node --experimental-test-coverage --test tests/installer.test.mjs` → las ramas que se retiran figuran sin cobertura; el resto se conserva
  - puertas de runtimes (cabecera) → verde
  - lectura (manual, instalación real; M-F) → instalar y desinstalar en un directorio temporal con OpenCode y Codex da el mismo manifiesto que antes

**Criterios de aceptación**
- [x] Una sola función comprueba «dentro de la raíz»; solo se retira lo que la cobertura prueba inalcanzable.
- [x] No se retira ninguna vía de instalación de Codex (nativo) ni de OpenCode (copia), incluida la detección de copia heredada; instalador y desinstalador dan el mismo manifiesto. (Marcado por el orquestador en la revisión intento 2, 2026-12-04: el diff no toca ninguna vía (Lentes A y C); OpenCode: `T-27 OpenCode: el manifiesto de la instalacion…` en `tests/installer.test.mjs`; Codex nativo, sin copia de ficheros: `owned marketplace keys undo precisely…` en `tests/codex-native-install.test.mjs:139`; los 3 en verde. M-F, la lectura con instalación real, sigue pendiente del usuario.)


RED: `tests/installer.test.mjs::T-27 dentroDeRaiz es la unica comprobacion de raiz del instalador` falló con install.mjs debe exportar dentroDeRaiz · 2026-12-04.

- **Bloque archivado** «Evidencia (2026-12-04): install.mjs +16/» — LITERAL (bytes sin cambios) en [execution-history.md](execution-history.md) · SHA-256 `9f3d19fc267bf4b2f64e6e9b7ca64d202b38c3bf92f1f1062ed480218bb587a7`. Tarea cerrada.

### T-28 — Borrar el índice FTS5 de knowledge-find (4.6)

- **Descripción**: El índice FTS5 (`knowledge-find.py:967-998`, `usar_indice`) no ahorra lectura ni parseo (`knowledge-index.sqlite` y sus `.tmp` aparecen en `.claude/`). Se borra tras comprobar con un test de caracterización que el orden de resultados no cambia. Hasta −280 líneas.
- **Changelog**: La búsqueda de memoria técnica ya no mantiene un índice SQLite que no acelera nada.
- **Estado**: completado
- **Cerrada**: 2026-12-04
- **Tiempo humano**: est. 5h · real —
- **Tiempo IA (ejec.)**: est. 1.2h · real 3.58h (medido; la ventana incluye el corte de sesión y la espera de suites)
- **Archivos**: `agent-kits/shared/{knowledge-find,doctor}.py`, `agent-kits/shared/{test_doctor,test_knowledge_view}.py`, `agent-kits/shared/{README,doctor-reference}.md`, `commands/doctor.md`, `docs/{observability,reference/doctor}.md`, `docs/en/{observability,reference/doctor}.md`, `tests/{test_knowledge_find,test_knowledge_candidates,test_memory_local_recovery}.py`, `.gitignore`, `interop/**` (regenerado), `tests/test_knowledge_approved_retrieval.py`, `docs/{,en/}TOKEN-EFFICIENCY.md` (nota: el primero comparaba caché y plano; las cifras de `doctor-reference.md` las fija `test_f4fix2_misc.py`)
- **Verificación**:
  - `pytest -q tests/test_knowledge_find.py -k orden_caracterizacion` → `passed` ANTES del borrado, sobre un corpus fijo (golden del orden actual)
  - el mismo test tras el borrado → `passed` y `knowledge-find.py --contexto x` sin crear `*.sqlite`; `pytest -q agent-kits/shared/test_doctor.py` → verde
  - puertas de runtimes (cabecera) → verde

**Criterios de aceptación**
- [x] El orden de resultados es idéntico (corpus de caracterización) y no se crean ficheros `.sqlite` ni `/doctor` los espera.
- [x] El tiempo de búsqueda del corpus de ejemplo no empeora (medida anotada en `testing/perf.md`); si el golden revela otro orden o tiempo, la tarea se cancela con motivo.

RED: `tests/test_knowledge_find.py::test_t28_la_consulta_no_crea_ningun_sqlite` falló con AssertionError (`['knowledge-index.sqlite'] != []`) y `agent-kits/shared/test_doctor.py::test_t28_doctor_ya_no_comprueba_el_indice_fts5` con la línea «índice de búsqueda (FTS5)» aún emitida · 2026-12-03. Caracterización ANTES del borrado: `pytest -q tests/test_knowledge_find.py -k orden_caracterizacion` → 2 passed (8 consultas; golden idéntico con índice y con `--no-index`).

- **Bloque archivado** «Evidencia (2026-12-04): knowledge-find.p» — LITERAL (bytes sin cambios) en [execution-history.md](execution-history.md) · SHA-256 `eb4f473ee91f536166f0e53b825b8d07dc0d17bf6c0e8c730bd49d812a5acc8c`. Tarea cerrada.

### T-29 — Reducir serve_panel a servidor de revisión de plan (4.7)

- **Descripción**: Hay dos servidores HTTP de panel; `serve_panel.py` (1.575 líneas) solo aporta la revisión de plan (`console_service.py:19` lo carga como `LEGACY`). Se reduce a esa función. Hasta −600-800 líneas.
- **Changelog**: El servidor del panel se queda en el transporte y la revisión de planes; la consola, el panel servido y la copia exportada sanean con un único módulo de proyección.
- **Estado**: completado
- **Cerrada**: 2026-12-04
- **Tiempo humano**: est. 6h · real —
- **Tiempo IA (ejec.)**: est. 1.5h · real 0.66h (medido)
- **Dependencias**: T-23
- **Archivos**: `skills/plugin-panel/scripts/{serve_panel,console_service,build_panel,panel_data}.py`, `skills/plugin-panel/assets/page-cartera.js`, `tests/e2e/panel-csp-spike.mjs`, `tests/{test_console_encoding,test_console_service,test_panel_activity_server,test_panel_console_perf,test_panel_fix1,test_panel_fix2,test_panel_fix3,test_panel_large_roadmaps,test_panel_memoria_fix1,test_panel_memory_server,test_panel_pages,test_panel_plan_ui,test_panel_privacy,test_panel_review_panel_server,test_panel_review_server,test_panel_server}.py`, `tests/test_console_codex.py`, `tests/test_console_opencode.py`, `agent-kits/shared/README.md`, `docs/agents/CONTRACTS.md` (11 menciones), `docs/{,en/}FLOWS.md`, `docs/{,en/}PLUGIN-PANEL.md`, `tests/{test_panel_export,test_panel_fix4,test_agent_activity_fix24}.py` (nota T-29: llaman o parchean lo movido a `panel_data.py`), `docs/roadmap/2026-11-10-plugin-audit-2/testing/t29-serve-panel.md` (inventario)
- **Runtimes**: La consola lee sesiones de los tres runtimes (`tests/test_console_*`).
- **Verificación**:
  - `pytest -q tests/test_panel_server.py tests/test_panel_review_server.py tests/test_panel_review_panel_server.py tests/test_panel_review_ui.py tests/test_plugin_panel.py tests/test_panel_contract_golden.py` → verde (los que cubren rutas retiradas se eliminan o reasignan con motivo)
  - `pytest -q tests/test_panel_console_perf.py tests/test_panel_privacy.py` → verde
  - puertas de runtimes (cabecera) → verde

**Criterios de aceptación**
- [x] La revisión de plan funciona igual (mismo contrato golden).
- [x] Las rutas HTTP retiradas no las usa ninguna página ni la consola (`grep` en `panel_pages.py`).
- [x] `wc -l skills/plugin-panel/scripts/serve_panel.py` < 800.

RED: `tests/test_panel_server.py::test_t29_serve_panel_es_transporte_y_revision_de_plan` falló con AssertionError (`panel_data` sin los 10 nombres de la proyección pública) y `::test_t29_plan_inventory_sin_llamantes_se_retira` con `plan_inventory` aún presente · 2026-12-04. Caracterización ANTES de mover: `-k t29` → 2 passed (huella SHA-256 del saneado público; rutas que piden las páginas).

- **Bloque archivado** «Evidencia (2026-12-04): serve_panel.py 1» — LITERAL (bytes sin cambios) en [execution-history.md](execution-history.md) · SHA-256 `af6ce48f314daf28804677011b8b65ee6e00af653c06a1ea8c788ec3eaa2cb63`. Tarea cerrada.

### T-30 — Renombrar los tests por conducta (4.11)

- **Descripción**: Entre 840 [V] y 1.275 [M] tests se llaman como la historia de la remediación (`test_f4fix2_5_*`; hay 8 ficheros `tests/test_f4fix*.py` y más funciones en otras suites) y 125 ficheros fijan prosa. Se renombran por conducta (sin cambiar aserciones) y los invariantes de prosa pasan al linter donde ya haya una puerta.
- **Changelog**: Los tests se nombran por lo que comprueban y no por la iniciativa que los creó.
- **Estado**: completado
- **Cerrada**: 2026-12-04
- **Tiempo humano**: est. 5h · real —
- **Tiempo IA (ejec.)**: est. 1.2h · real 0.48h (medido)
- **Dependencias**: T-26, T-08
- **Archivos**: `tests/test_f4fix1_kit.py`, `tests/test_f4fix1_misc.py`, `tests/test_f4fix2_{journal,kit,misc}.py`, `tests/test_f4fix3_{journal,kit,misc}.py`, `tests/test_hook_network_egress.py` (28 referencias a `test_f4fix`, tras T-08), `testing/renombrado.md` (mapa); añadidos en T-30: `tests/test_{kit_line_injection,red_line_replay_and_doc_notes,journal_initiative_at_capture,kit_line_precedence_and_roles,outbox_red_line_and_published_figures,journal_single_current_initiative_rule,kit_token_neutralised_in_consumer_text,red_evidence_and_recipe_docs}.py` (nombres nuevos), `tests/test_test_names_by_behaviour.py` (nuevo: puerta de nombres), `docs/agents/CONTRACTS.md`, `agent-kits/shared/test_capabilities.py`, `skills/training-data-services/scripts/test_propose_from_case.py` (tests citados por CONTRACTS), `docs/roadmap/2026-11-10-plugin-audit-2/testing/renombrado.md` (ruta completa del mapa)
- **Verificación**:
  - `python -m pytest --collect-only -q tests agent-kits/shared` antes y después → mismo número de tests y mismos nodos salvo el renombrado (mapa en `testing/renombrado.md`)
  - `python -m pytest tests agent-kits/shared -n auto -q` en Linux → mismo resultado (CONTRACTS cita tests existentes)

**Criterios de aceptación**
- [x] Cero aserciones cambiadas: el diff de cada test es solo el nombre.
- [x] Las filas de `docs/agents/CONTRACTS.md` que citan el test antiguo se actualizan (columna Puerta).
- [x] Ningún nombre nuevo menciona iniciativa, fase o `fixN`.

TDD n/a: renombrado sin cambio de conducta (el diff de cada test es solo el nombre). RED (puerta nueva): `tests/test_test_names_by_behaviour.py` 3 failed con AssertionError (`test_f4fix*` presentes, ficheros nuevos ausentes, `test_f1fix1_gap02_` citado) · 2026-12-04.

- **Bloque archivado** «Evidencia (2026-12-04): 952 funciones co» — LITERAL (bytes sin cambios) en [execution-history.md](execution-history.md) · SHA-256 `705160e655d3829e51221567734bc6c15d62b0e734ab08a6396cce23f774e47a`. Tarea cerrada.

- **Bloque archivado** «Fix1 (RED b29cd8c, GREEN 6743fef): RED:» — LITERAL (bytes sin cambios) en [execution-history.md](execution-history.md) · SHA-256 `241a2b34bc12f03e0acfe93439491355926a335be9292741009fb882be09a7d0`. Tarea cerrada.

## Fase 5 — Alcance y entrenamiento

**Estado**: completado · **Est.**: 32h humanas · **Real**: — · 1600 € · 2300k tokens · T-32: opción (a), decidida por el usuario el 2026-12-04 tras T-31.

### T-31 — Evaluar training-data-services frente a una exportación a posteriori (sin código)

- **Descripción**: Evaluación corta, sin código de producción, que lee `skills/training-data-services/` (`SKILL.md`, `case_schema.py`, `case-recorder.py`, `dataset-assembler.py`, `dedup.py`, `propose-from-case.py`) y la spec y el design de `2026-09-16-dev-cycle-dataset`, y responde con `fichero:línea`: (1) qué campos del caso no se reconstruyen después desde ledger, git, brief y transcripciones; (2) qué aporta la marca Gold humana frente a «pasó revisión y qa» y si queda como paso opcional sobre el JSONL; (3) qué del ensamblado merece conservarse (dedup por shingles, benchmark por familia, exportación sin sobrescribir) y cuántas líneas son; (4) qué necesita de la skill la rama `docs/model-routing-discovery-2e32c1` (solo `git show` de su ledger y spec); (5) de dónde sale la trayectoria en Codex y OpenCode. Veredicto: (a) sustituir y retirar la captura en vivo, (b) conservar el ensamblado y retirar el grabador, (c) dejarlo. Medida previa: la skill tiene 6.400 líneas de código y 11.808 de test; (a) las retira casi todas, (b) retira ≈3.625 de código y ≈7.073 de test, (c) ninguna.
- **Changelog**: Se documenta qué hace falta de training-data-services.
- **Estado**: completado
- **Cerrada**: 2026-12-04
- **Tiempo humano**: est. 3h · real —
- **Tiempo IA (ejec.)**: est. 0.8h · real —
- **Archivos**: `docs/roadmap/2026-11-10-plugin-audit-2/testing/evaluacion-training.md` (nuevo; solo lectura del resto)
- **Runtimes**: Pregunta 5: de dónde sale la trayectoria en Codex y OpenCode (o si el caso queda sin ella).
- **Verificación**:
  - `wc -l skills/training-data-services/scripts/*.py` → cifras por opción (a), (b), (c) en el informe
  - lectura: el informe responde los 5 puntos con `fichero:línea`, nombra el veredicto y cita `git show docs/model-routing-discovery-2e32c1:<ledger y spec>`

**Criterios de aceptación**
- [x] Los 5 puntos tienen respuesta con evidencia y las líneas de código y de test que desaparecen en cada opción, medidas.
- [x] El punto 5 dice, por runtime, si hay transcripción equivalente a la que lee `usage-meter.py`, o declara que el caso queda sin trayectoria.

TDD n/a: evaluación sin código.

- **Bloque archivado** «Evidencia (2026-12-04): informe en testi» — LITERAL (bytes sin cambios) en [execution-history.md](execution-history.md) · SHA-256 `6673bb345cf049f2313ea85af2c36ecc6f15779a48b356c4967d2390f4558f78`. Tarea cerrada.

### T-32 — Exportación a posteriori de casos y retirada de la captura en vivo (opción a)

- **Descripción**: `export-cases.py` (nuevo) escribe JSONL determinista de lo cerrado: petición, brief, diff, veredictos y trayectoria. Gold opcional: `gold.jsonl` `{case_id, content_hash, approved_by, approved_at}`. Se retiran los 5 scripts (6.400/11.897 líneas; `dedup.py` solo servía a la partición) y la capacidad `training`.
- **Decidido por el usuario el 2026-12-04**: «Ejecutar T-32 como (a)»; acepta perder el caso genérico (`testing/evaluacion-training.md` §1).
- **Changelog**: Casos de entrenamiento a posteriori, sin captura.
- **Estado**: completado
- **Cerrada**: 2026-12-07
- **Tiempo humano**: est. 16h · real —
- **Tiempo IA (ejec.)**: est. 3.5h · real 4.45h (medido: 1.01h + fix1 0.44h + fix2 2.18h + fix3 0.34h + fix4 0.26h + fix5 0.22h)
- **Dependencias**: T-31; T-08
- **Archivos**: `skills/{training-data-services,outcome-evals,code-health}/**`, `agent-kits/shared/{capabilities.py,test_capabilities.py,test_doctor.py,doctor-reference.md,README.md,modules.json,copias.json,capability-catalog.json}`, `commands/{setup,doctor}.md`, `agents/qa.md`, `evals/cases/skill-*.json`, `tests/test_{training_data_services,gold_handoff_additional,ci_skill_suites}.py`, `ci.yml.MANUAL-COPY`, `{CLAUDE,README,README.es,CHANGELOG,CHANGELOG.es}.md`, `docs/{,en/}{README,CONVENTIONS}.md`, `docs/{agents/CONTRACTS,en/reference/doctor}.md`, `docs/roadmap/**`, `interop/**`, `agent-kits/shared/doctor.py`, `tests/test_{console_encoding,hooks_shell,test_names_by_behaviour}.py`, `docs/{,en/}guides/audit-remediation.md`, `docs/{,en/}TOKEN-EFFICIENCY.md` (nota: regla «retirada» genérica en `/doctor`; tests y guías que citaban el grabador; cifra publicada de `doctor-reference.md`)
- **Runtimes**: lector por formato (Claude jsonl, Codex `~/.codex/sessions`, OpenCode `opencode.db`) sin razonamiento; sin fuente, sin trayectoria.
- **Verificación**:
  - `pytest -q skills/training-data-services/scripts agent-kits/shared/test_{capabilities,doctor}.py` → verde (rojo: sin exportador)
  - `export-cases.py` dos veces → JSONL idéntico; no sobrescribe
  - `git grep -l -E "case-recorder|case_schema|dedup\.py" -- . ':!docs/roadmap' ':!CHANGELOG*'` → vacío; runtimes → verde

**Criterios de aceptación**
- [x] Exportación determinista, sin sobrescribir; Gold solo con hash vigente (si no, `pending`).
- [x] Fixture por runtime; sin fuente, caso sin trayectoria.
- [x] `/setup`, `/doctor`, `capabilities.py` y `qa.md` sin el grabador; `dev-cycle-dataset` superada, con puntero.

RED: `test_export_cases.py` (17) falló sin exportador con «can't open file», exit 2; 4 tests de retirada con AssertionError; 2 de caracterización en verde antes de retirar · 2026-12-05 (7dc0126).

- **Bloque archivado** «Evidencia (2026-12-05): GREEN da87f08 +» — LITERAL (bytes sin cambios) en [execution-history.md](execution-history.md) · SHA-256 `e41c98cecbda669c230a332a579281924bc56dafe5576a0ed86c0217f85a0c58`. Tarea cerrada.

RED (fix1): 16 tests nuevos fallaron por assert contra e46a406 (bytes distintos con otra cuenta, hash con trayectoria, sin `motivo`, `sk-ant` en claro, 40 aperturas por rollout, enlaces seguidos, traceback, parcial) · 2026-12-05 (dbfb4cb).

- **Bloque archivado** «Fix1 (2026-12-05): GREEN 11bf35a. Cuenta» — LITERAL (bytes sin cambios) en [execution-history.md](execution-history.md) · SHA-256 `684b685c11a44e246e300ccab035309409ac1b50709bcc34f380781e63372161`. Tarea cerrada.

RED (fix2): 16 tests nuevos fallaron por assert contra 8f830b5 (hash con `/w` y HOME, cifras con otra config de git, clon superficial sin motivo, sin `trayectoria_hash`, junction sin `is_junction`, ilegibles sin motivo, runtime sin lector, 42 mensajes decodificados) · 2026-12-05 (13ab184); carga fuera de Windows: rojo por AttributeError, reproducido en Linux, y carpeta del runtime sin permiso: rojo por PermissionError · 2026-12-07 (c00a504, 6fa5b14).

- **Bloque archivado** «Fix2 (2026-12-07): GREEN 32de4c7, c00a50» — LITERAL (bytes sin cambios) en [execution-history.md](execution-history.md) · SHA-256 `8fa6a45c06af460c19deb454f2b98f60e197e1aacf95abf662202214d0962b54`. Tarea cerrada.

RED (fix3): 12 tests nuevos fallaron por assert contra 0d5fe49 (9 formas de home y la cuenta al final de una frase sin anonimizar; cifras con `.git/info/attributes` y `GIT_DIR`; atributos de la copia de trabajo) · 2026-12-07 (9375c18).

- **Bloque archivado** «Fix3 (2026-12-07): GREEN 992c83e. Homes» — LITERAL (bytes sin cambios) en [execution-history.md](execution-history.md) · SHA-256 `ebaca76733ee56e4f9b0e653e7dea7629c527bdd6cced441c3c0bee6059c1c82`. Tarea cerrada.

RED (fix4): 15 tests nuevos fallaron por assert contra 8ed3768 (homes con 2-4 separadores, escape doble, MSYS tras `/`, `+`/`=` en la cuenta; motivo falso con otro propietario, clon parcial y git antiguo; plantilla de init) · 2026-12-07 (d1b59b2).

- **Bloque archivado** «Fix4 (2026-12-07): GREEN 00933bd. Homes» — LITERAL (bytes sin cambios) en [execution-history.md](execution-history.md) · SHA-256 `7f3860835f66f79309a532ff5b35b4a74611c0916e6ef6d18a20860d1791a454`. Tarea cerrada.

RED (fix5): 8 tests nuevos fallaron por assert contra f6ba9c3 (clon parcial con HEAD ausente ejecuta `core.sshCommand`, propio y ajeno; `safe.directory` de sistema con `GIT_CONFIG_NOSYSTEM`; MSYS con 2+ barras; versión no reconocible como antigua) · 2026-12-07 (b00018b).

- **Bloque archivado** «Fix5 (2026-12-07): GREEN 2b6cb3e, fb26a7» — LITERAL (bytes sin cambios) en [execution-history.md](execution-history.md) · SHA-256 `86ee5f86992b5245dacc49a5ccb24a600ecd9f8be9c0319e33ffc12a5c50576b`. Tarea cerrada.
- **Corrección posterior (2026-12-07, orquestador)**: `6e82670` añade `encoding="utf-8"` a 2 `subprocess.run` en modo texto de `test_export_cases.py` (`test_console_encoding::test_las_suites_tambien_decodifican_a_sus_hijos_como_utf8` estaba rojo desde `2b6cb3e`); `834 passed`.

### T-33 — Fusionar los modos lite y subagentes (3.5)

- **Descripción**: Hoy conviven el flujo clásico, el perfil `lite` (secuencial, techo de brief, writer obligatorio; `commands/dev-cycle.md:78-90`) y `subagentes` (lote paralelo y worktrees por tarea). `lite` pasa a ser un preajuste de `subagentes` descrito en `phase3-subagents.md`, sin prosa propia en `dev-cycle.md`; `execution-profile.py` sigue aceptando `perfil: lite` como alias. El modo único queda fuera de este plan (ver «fuera de alcance»).
- **Decidido por el usuario el 2026-11-10**: se fusiona `lite` con `subagentes`; el modo único se aplaza y queda fuera de este plan (no hay datos de uso del lote paralelo).
- **Changelog**: El perfil lite del ciclo de desarrollo pasa a ser un preajuste de subagentes.
- **Estado**: completado
- **Cerrada**: 2026-12-05
- **Tiempo humano**: est. 5h · real —
- **Tiempo IA (ejec.)**: est. 1.2h · real 0.48h (medido)
- **Dependencias**: T-19
- **Archivos**: `agent-kits/shared/{execution-profile,task-brief,doctor}.py`, `agent-kits/shared/{README,ledger-write}.md`, `agent-kits/dev-cycle/references/phase3-subagents.md`, `commands/{dev-cycle,setup,doctor}.md`, `agents/implementer.md`, `skills/{adversarial-review,tdd}/SKILL.md`, `tests/{test_lite_profile,test_native_guardrail_dispatch}.py`, `docs/{CONVENTIONS,FLOWS,INTEROP}.md`, `docs/en/{CONVENTIONS,FLOWS,INTEROP}.md`, `docs/agents/{CONTRACTS,implementer}.md`, `docs/guides/{audit-remediation,quality-playbook,subscription-efficiency}.md`, `docs/en/guides/audit-remediation.md`, `docs/{,en/}reference/core-workflows.md`, `interop/**` (regenerado); añadidos en T-33: `CHANGELOG.md`, `CHANGELOG.es.md` (el 2.º criterio pide declarar la fusión), `tests/fixtures/lite-profile-characterization.json` (nuevo: brief y flags de un `perfil: lite` antiguo), `tests/fixtures/dev-cycle-modular-replacements.json` (cambia el párrafo de medición: «con subagentes o lite»), `docs/{,en/}TOKEN-EFFICIENCY.md` (cifra publicada de la vía rápida); añadido en fix1: `output/pdf/guia-{uso-eficiente-claude-codex,resultados-calidad-custom-agents}.{pdf,manifest.json}` (PDF de las guías corregidas)
- **Runtimes**: `dev.json` y `execution-profile.py` los leen los tres runtimes por igual; el cuerpo de `dev-cycle` se exporta a Codex (command-skill) y OpenCode (comando) y se regenera; sin diferencia de conducta.
- **Verificación**:
  - `pytest -q tests/test_lite_profile.py -k preajuste` → `passed` (rojo antes: `perfil: lite` no equivale a `subagentes: true` + secuencial + techo de brief)
  - `pytest -q tests/test_lite_profile.py tests/test_native_guardrail_dispatch.py tests/test_dev_cycle_split.py agent-kits/shared/test_task_brief.py agent-kits/shared/test_doctor.py` → verde
  - puertas de runtimes (cabecera) → verde

**Criterios de aceptación**
- [x] Un `dev.json` antiguo con `perfil: lite` sigue leyéndose sin error y produce el mismo brief y los mismos flags efectivos; `doctor.py` lo acepta.
- [x] `commands/dev-cycle.md` ya no tiene párrafo propio de `lite` y el ahorro de la vía rápida (`test_dev_cycle_split.py`) sigue ≥ 6.000; el lote paralelo y `worktree` se conservan y el CHANGELOG declara la fusión.

RED: `tests/test_lite_profile.py::test_lite_preajuste_is_sequential_subagents_with_a_brief_ceiling` falló con `assert (False is True)` (lite publicaba `subagentes: false`) y `…::test_lite_preajuste_lives_in_the_subagents_reference_not_in_the_core` con `assert (3 == 1)` (tres párrafos del núcleo hablaban de lite) · 2026-12-04 (f5e1ef9).

- **Bloque archivado** «Evidencia (2026-12-04): caracterización» — LITERAL (bytes sin cambios) en [execution-history.md](execution-history.md) · SHA-256 `ec536266bea445efa0ef285dd0e562a356a7c85c07543c69f1c4661d2c3b8627`. Tarea cerrada.

- **Bloque archivado** «Fix1 (revisión de dos lentes, intento 1:» — LITERAL (bytes sin cambios) en [execution-history.md](execution-history.md) · SHA-256 `99512c85276ecf548279bcbade4ed603bf652ba3c85a2a4a5cc2065d013dd42d`. Tarea cerrada.

### T-34 — Retro fuera de la vía rápida (3.6)

- **Descripción**: Hoy `retro-gate.py` exige `retro.md`, fila de calibración y entrevista incluso para un cambio de dos líneas. En la vía rápida la retro pasa a opcional (se ofrece si el cambio superó la estimación) y se conserva obligatoria en el flujo completo.
- **Decidido por el usuario el 2026-11-10**: sí: la retro es opcional en la vía rápida (se ofrece si el cambio superó la estimación) y sigue obligatoria en el flujo completo.
- **Changelog**: La vía rápida cierra sin entrevista de retro.
- **Estado**: completado
- **Cerrada**: 2026-12-04
- **Tiempo humano**: est. 2h · real —
- **Tiempo IA (ejec.)**: est. 0.5h · real 0.35h (medido)
- **Dependencias**: T-16
- **Archivos**: `agent-kits/shared/retro-gate.py`, `agent-kits/shared/test_retro_gate.py`, `commands/dev-cycle.md`, `agent-kits/dev-cycle/references/phase6-close.md`, `commands/retro.md`, `skills/quick-implement/SKILL.md`, `docs/{,en/}FLOWS.md`, `docs/{,en/}CONVENTIONS.md`, `interop/**` (regenerado); añadidos en T-34: `agent-kits/shared/roadmap-sync.py`, `agent-kits/shared/test_roadmap_sync.py` (la exención deja de contar como `retro-pendiente` por la misma marca), `tests/fixtures/dev-cycle-modular-replacements.json` (párrafos cambiados, con motivo), `docs/{,en/}TOKEN-EFFICIENCY.md` (ahorro de la vía rápida citado)
- **Runtimes**: `retro-gate.py` es Python común; el cuerpo del comando se exporta a Codex y OpenCode y se regenera; sin diferencia por runtime.
- **Verificación**:
  - `pytest -q agent-kits/shared/test_retro_gate.py -k via_rapida` → `passed` (rojo antes: la vía rápida sin retro da exit ≠ 0)
  - `pytest -q tests/test_dev_cycle_split.py` → verde
  - puertas de runtimes (cabecera) → verde

**Criterios de aceptación**
- [x] Vía rápida: sin retro el gate sale 0 con aviso; flujo completo: sin retro sigue bloqueando.
- [x] La excepción queda en el ledger (`- **Retro**: exenta (vía rápida)`).

RED: `test_retro_gate.py` 9 failed (KeyError `exenta`; vía rápida sin retro daba exit 1) y `test_roadmap_sync.py` 1 failed (`retro-pendiente`) · 2026-12-04 (07ce13e); 1 failed (marca tras `### T-01`) · 2026-12-04 (59fa7ab).

- **Bloque archivado** «Evidencia (2026-12-04): vía rápida = SOL» — LITERAL (bytes sin cambios) en [execution-history.md](execution-history.md) · SHA-256 `38f51a8f9fdfd0de09c77983c14fedaf01e4c864dde115cb28bd596b3c3d664b`. Tarea cerrada.

### T-35 — Fusionar skills y plegar /roadmap-metrics (3.4, 3.7)

- **Descripción**: `llm-pipeline` y `data-collection` pasan a referencias de `backend-practices`, `confluence-pull` a modo de `confluence-publish` y `/roadmap-metrics` a `/roadmap-status --metrics` (16 → 15 comandos). Coherencia con T-03: T-03 retira solo el COMANDO `/confluence-pull` y añade la regla del linter contra colisiones; aquí desaparece también la SKILL y `confluence-publish` hereda sus disparadores. No se unen: T-03 va en la fase 1 y T-35 depende de ella.
- **Decidido por el usuario el 2026-11-10**: sí a las tres: `llm-pipeline` y `data-collection` como referencias de `backend-practices`; `confluence-pull` como modo de `confluence-publish`; `/roadmap-metrics` dentro de `/roadmap-status --metrics`.
- **Changelog**: Menos skills y un comando menos: las guías viven como referencias y las métricas se piden con /roadmap-status --metrics.
- **Estado**: completado
- **Cerrada**: 2026-12-05
- **Tiempo humano**: est. 6h · real —
- **Tiempo IA (ejec.)**: est. 1.5h · real 0.53h (medido)
- **Dependencias**: T-03, T-05, T-16
- **Archivos**: `skills/llm-pipeline/**`, `skills/data-collection/**`, `skills/backend-practices/SKILL.md`, `skills/backend-practices/references/`, `skills/confluence-pull/**`, `skills/confluence-publish/SKILL.md`, `agent-kits/shared/modules.json`, `evals/cases/skill-llm-pipeline.json`, `evals/cases/skill-data-collection.json`, `evals/cases/skill-confluence-pull.json`, `docs/README.md`, `CLAUDE.md`, `commands/roadmap-metrics.md` (borrar), `commands/roadmap-status.md`, `evals/cases/command-roadmap-metrics.json`, `docs/{,en/}FLOWS.md`, `interop/**` (regenerado); añadidos con nota (las piezas que describen o prueban lo retirado, E3): `skills/confluence-publish/{references,scripts}/**`, `skills/roadmap-dashboard/**`, `evals/cases/{command-retro,command-roadmap-status,skill-backend-practices,skill-confluence-publish}.json`, `tests/**`, `agent-kits/shared/test_skill_index.py`, `scripts/{lint_plugin,export-skills}.py`, `docs/**` (guías, referencias, CONVENTIONS, INSTALL, INTEROP, observability, agents, ejemplos; ES/EN), `README{,.es}.md`, `CHANGELOG{,.es}.md`, `.claude-plugin/*.json`, `.codex-plugin/plugin.json`, `.agents/plugins/marketplace.json`, `output/pdf/**` (manuales regenerados), `docs/roadmap/2026-11-10-plugin-audit-2/testing/t35-fusion.md` (inventario; la guardia reserva `testing/` a qa y lo copió el orquestador); añadido en fix1: `install/**` (al actualizar se retira lo que el bundle ya no trae)
- **Runtimes**: Codex: desaparecen `custom-agents-roadmap-metrics`, el adaptador de `confluence-pull` y las skills fusionadas; OpenCode: desaparecen `/roadmap-metrics`, `/confluence-pull` y las skills fusionadas por nombre; Claude: los mismos nombres. El contenido sobrevive en referencias y modos.
- **Verificación**:
  - `python tests/test_skill_size.py --diet-check <skill> 3f97b66` (backend-practices, confluence-publish, roadmap-dashboard) → 0 perdidos en backend-practices; 2 reescritos declarados en confluence-publish y 2 en roadmap-dashboard · `python evals/check.py` → exit 0 · `pytest -q tests/test_skill_size.py tests/test_lint_plugin.py tests/test_export_interop.py` → verde
  - `python skills/roadmap-dashboard/scripts/build_dashboard.py --root docs/roadmap --metrics-md <tmp>` (modo `--metrics`) → mismo informe que el comando retirado
  - puertas de runtimes (cabecera) → verde

**Criterios de aceptación**
- [x] Ningún criterio de las skills fusionadas se pierde; cada `description` ≤ 1.024 caracteres; sin referencias vivas a lo retirado.
- [x] Codex: desaparece `custom-agents-roadmap-metrics` y se redirige a `roadmap-status`; OpenCode: `/roadmap-metrics` desaparece y las skills fusionadas dejan de existir por nombre.

RED: `tests/test_merged_pieces_keep_their_content.py` (5 tests) falló: las piezas seguían existiendo por nombre y las herederas no tenían sus párrafos ni sus disparadores · 2026-12-04 (a3051c7).

- **Bloque archivado** «Evidencia (2026-12-04; inventario en tes» — LITERAL (bytes sin cambios) en [execution-history.md](execution-history.md) · SHA-256 `0d924ccc265f6020b295af5065e740bd8e913dd9d46ec34ebab4cd38cd203dd4`. Tarea cerrada.

- **Bloque archivado** «Fix1 (revisión de dos lentes, intento 1:» — LITERAL (bytes sin cambios) en [execution-history.md](execution-history.md) · SHA-256 `692bb631ef4dd9bf918a5e17778a6b73118f9906a6e8f5090036424bbc15129e`. Tarea cerrada.

## Fase 6 — Higiene del roadmap

**Estado**: en-progreso · **Est.**: 10h humanas · **Real**: — · 500 € · 750k tokens

### T-36 — Cierres de iniciativas y estados rancios

- **Descripción**: Cerrar lo que quedó a medias: retro y estado de `session-visibility` y `knowledge-verification`; `kwipu-metadata` y la rama `fix/graphiti-add-memory-uuid` pasan a «cerrar o cancelar por retirada» (T-08); retro agrupada o exención escrita para 7 iniciativas `completado` sin retro; estados rancios de 6 planes/specs. `dev-cycle-dataset` se cierra como «superada por evaluación» (T-32 si se ejecuta; si no, aquí). La retro de `plugin-audit-remediation` espera al merge del PR #32. **Decisión del usuario (2026-12-07): «Retro agrupada»** para las 7 `completado` sin retro: una sola retro con los datos reales que existan y fila en CALIBRATION solo donde hay medida; las que no tienen datos quedan anotadas como no calibrables. `dev-cycle-dataset` ya la cerró T-32.
- **Changelog**: El roadmap refleja el estado real.
- **Estado**: completado
- **Cerrada**: 2026-12-07
- **Tiempo humano**: est. 4h · real —
- **Tiempo IA (ejec.)**: est. 1h · real —
- **Dependencias**: T-08
- **Archivos**: `docs/roadmap/2026-11-10-plugin-audit-2/improvement-plan.md` (estado `aprobado` al autorizar la ejecución, `57fb054`; el cierre lo pasa a su estado final), `docs/roadmap/2026-11-02-kwipu-metadata/tasks.md`, `docs/roadmap/2026-11-02-session-visibility/tasks.md`, `docs/roadmap/2026-11-03-knowledge-verification/tasks.md`, `docs/roadmap/2026-09-09-project-specialization/improvement-plan.md`, `docs/roadmap/2026-10-07-catalog-capabilities/improvement-plan.md`, `docs/roadmap/2026-10-31-control-center/improvement-plan.md`, `docs/roadmap/2026-09-09-brief-budget/spec.md`, `docs/roadmap/2026-11-05-audit-remediation/spec.md`, `docs/roadmap/2026-10-27-opencode-reader-fixes/`, `docs/roadmap/CALIBRATION.md`, `docs/roadmap/README.md`, `docs/roadmap/2026-09-16-dev-cycle-dataset/{spec,improvement-plan,tasks}.md` (solo si T-32 no la cierra)
- **Verificación**:
  - `retro-gate.py` por iniciativa → exit 0 en las cerradas, o exención escrita
  - `python agent-kits/shared/ledger-lint.py docs/roadmap/<iniciativa>/tasks.md` → exit 0 en cada una tocada · `python skills/roadmap-dashboard/scripts/build_dashboard.py --root docs/roadmap --json` → sin estados contradictorios

**Criterios de aceptación**
- [x] Las tres iniciativas con PR mergeado quedan `completado` con retro y fila.
- [x] Las 7 restantes tienen una retro agrupada o una exención firmada por el usuario.
- [x] Cada estado rancio se actualiza o queda con una nota fechada de por qué sigue abierto.
TDD n/a: T-36 solo cambia documentos del roadmap (retros, CALIBRATION, estados e índice); no hay código que probar · 2026-12-07.
- **Bloque archivado** «- Evidencia (2026-12-07, orquestador; ca» — LITERAL (bytes sin cambios) en [execution-history.md](execution-history.md) · SHA-256 `978bfc3aa4602434da4dc0ea925de52c9acb463343073663b685f812a88d745f`. Tarea cerrada.

### T-37 — Candidatos de memoria sin curar

- **Descripción**: Hay 6 candidatos en `docs/knowledge/candidates/pending/`: `knowledge-curator` (único que aprueba o rechaza, `curator-gate.py`) los resuelve, revisa la memoria aprobada que cita Kwipu o Graphiti (PAT-001, LES-018 y otras) y propone el ADR que sustituye a ADR-020 y ADR-021.
- **Changelog**: Memoria pendiente resuelta.
- **Estado**: completado
- **Cerrada**: 2026-12-07
- **Tiempo humano**: est. 3h · real —
- **Tiempo IA (ejec.)**: est. 0.7h · real 0.47h (duración medida de las dos pasadas de knowledge-curator)
- **Dependencias**: T-08, T-09, T-10
- **Archivos**: `docs/knowledge/candidates/pending/*`, `docs/knowledge/approved/**`, `docs/knowledge/README.md`
- **Verificación**:
  - `ls docs/knowledge/candidates/pending | wc -l` → 0 (o solo los marcados «pide cambios» con motivo)
  - `python agent-kits/knowledge-curator/curator-gate.py` (ver `--help`) por candidato → exit 0 en los aprobados

**Criterios de aceptación**
- [x] Cada candidato tiene decisión escrita.
- [x] El índice `docs/knowledge/README.md` incluye los aprobados.
- **Bloque archivado** «- Evidencia (2026-12-07; docs/knowledge/» — LITERAL (bytes sin cambios) en [execution-history.md](execution-history.md) · SHA-256 `38a8979f590a6e535e24f52ccb25476f3347d1d13f229d392372fff2ba322ccc`. Tarea cerrada.
TDD n/a: T-37 solo cura memoria local (`docs/knowledge/`, no versionada); no hay código que probar · 2026-12-07.

### T-39 — Captura de SessionEnd que no se pierde sin aviso ante un atasco de E/S (hallazgo de la revisión 8, gap 15)

- **Descripción**: La E/S acotada del journal tiene un plazo fijo de 5 s (`journal-io.py`). Si el disco se atasca más en SessionEnd, `journal_io_deadline` sube como `OSError` y `capture_end` lo traga: la sesión pierde su entrada con solo un aviso en stderr. Decidir con el usuario: reintentar, dejarla en la cola con aviso en el SessionStart siguiente, o subir el plazo (en fix8 el plazo de producción NO cambió). **Decisión del usuario (2026-12-07): «Cola + aviso»**: la captura que no se escribe queda en la cola de recuperación del journal (la de `recover`) y el siguiente SessionStart lo dice en su línea del journal; el plazo de 5 s no cambia.
- **Changelog**: Una sesión cuyo cierre coincide con un disco atascado ya no pierde su entrada del journal sin avisar.
- **Estado**: completado
- **Cerrada**: 2026-12-07
- **Tiempo humano**: est. 3h · real —
- **Tiempo IA (ejec.)**: est. 0.8h · real 2.31h (medido)
- **Archivos**: `agent-kits/shared/journal-capture.py`, `agent-kits/shared/journal-io.py`, `agent-kits/shared/test_journal.py`, `docs/FLOWS.md`, `docs/en/FLOWS.md`. Añadido (nota del implementer): `agent-kits/shared/journal.py` (el `replay` del materializador devuelve el pendiente a la cola y lo dice en `avisos`; `status` lo cuenta). `journal-io.py` sin cambios (el plazo de 5 s no cambia). fix1: los mismos ficheros; `outbox.py` sin cambios (`_localizar` se usa por el `GuardedOutbox`)
- **Verificación**:
  - `pytest -q agent-kits/shared/test_journal.py -k atasco` → `passed` (rojo antes: un fsync que pasa de 5 s pierde la captura sin que `SessionStart` lo diga)
  - `python agent-kits/shared/ledger-lint.py docs/roadmap/2026-11-10-plugin-audit-2/tasks.md` → exit 0

- **Evidencia**: commits 683376c (RED) y 0972baf (GREEN; por el índice compartido arrastró los ficheros de T-36, ver 279fdd7). `pytest -q agent-kits/shared/test_journal.py -k atasco` → `9 passed, 216 deselected`; `ledger-lint` → `0 incoherencias · 2 avisos` (exit 0). Suites del journal y hooks: Windows 506 passed, 10 skipped; Linux 515 passed, 1 skipped. Cobertura de las líneas añadidas 65/68 (95,6 %). Detalle: `testing/t39-journal.md`.
- **Evidencia (fix1)**: RED b87ed29 (13 tests fallan por assert), GREEN 93b4c54. Write-ahead: el pendiente se crea antes de publicar y se borra al publicar; sin comparar cadenas; inválidos a cuarentena `.invalido`; envelope ya en cola → borrado sin aviso; reposición con `budget_ms`/`max_n`. `pytest -n 2 agent-kits/shared/test_journal.py` → `230 passed, 11 skipped`; suites de journal y hooks → `1318 passed, 2 failed` (`test_h29_…` pasa solo: carga; `test_las_suites_tambien_decodifican…`: encoding del test nuevo, corregido; queda solo `test_export_cases.py`, ajeno). Diff 95/95 líneas (100 %); gate por fichero 81,7/79,4 % (deuda fila 8). Camino feliz +7,1 ms (mediana Windows). Tiempo IA: 0,93 h del intento inicial + 1,38 h de fix1, medido. Detalle: `testing/t39-fix1.md`.
- **Evidencia (revisión intento 2, orquestador)**: RED e91632b (2 tests fallan: aviso falso «de vuelta» con un SessionEnd que aún publica; `TypeError` en `status` con `schema_version` no hashable), GREEN 63fb942 (`replay` no adopta un pendiente de menos de 5 s; validar el pendiente es lista blanca: cualquier excepción = inválido). `test_journal.py` + suites que citan FLOWS → `322 passed, 11 skipped`. Matiz del criterio 2 (ventana de 5 s): un pendiente de menos de 5 s puede ser el de un cierre que aún publica, así que el arranque que llega antes (p. ej. `/clear`) no lo adopta y avisa el siguiente; la captura no se pierde y `status` la cuenta.
- **Runtimes**: Claude: el lanzador mata al hijo a 0,8 s (4,3 s como máximo); Codex: a 2,2 s; OpenCode: 8 s. En los tres el pendiente ya existe antes de la E/S lenta: sobrevive al kill o al plazo de 5 s y el SessionStart siguiente lo repone y avisa.

**Criterios de aceptación**
- [x] Un atasco de E/S de más de 5 s en SessionEnd no pierde la captura: queda en la cola o se reintenta. (`.claude/session-prompts-pendiente-<event_id>.json`, sin fsync; `replay` lo devuelve a la outbox, idempotente por `event_id`)
- [x] Si no se puede capturar, el siguiente SessionStart lo dice en la línea del journal. (solo el número; desaparece en el arranque siguiente; `status` lo cuenta)
- [x] El plazo de producción solo cambia con una decisión escrita del usuario. (sigue en 5 s: `journal-io.py` sin cambios, test que lo fija)


RED: `agent-kits/shared/test_journal.py -k atasco` falló con 4 failed: sin captura pendiente tras el atasco, SessionStart sin aviso en la linea Journal, status sin aviso · 2026-12-07.


RED: `agent-kits/shared/test_journal.py (fix1, 13 tests: write-ahead, cola inicializada, cuarentena, envelope publicado, presupuesto)` falló con 13 failed por AssertionError en b87ed29: sin pendiente tras fallo con la cola ya inicializada, pendiente inexistente durante la E/S, invalidos aceptados, aviso de vuelta falso, reposicion sin presupuesto · 2026-12-07.

RED: `agent-kits/shared/test_journal.py -k "aun_publica or hace_fallar_la_validacion"` falló con 2 failed en e91632b: aviso falso de vuelta en la cola y TypeError en status · 2026-12-07.

### T-42 — El plugin mantiene el roadmap al día por sí mismo (decidido por el usuario el 2026-11-26)

- **Descripción**: El usuario exige que el roadmap esté siempre al día y que lo haga el propio plugin, no el orquestador a mano. Hoy solo los ESTADOS DE TAREA los mueven scripts (T-40). El estado del ledger, del plan, de la spec y la fila del índice `docs/roadmap/README.md` dependen de que el orquestador los cambie en prosa (Fase 6 de `/dev-cycle`, `/retro`, puerta de `/pm-cycle`). Fallan: 3 ledgers al 100 % siguen `en-progreso` (`kwipu-metadata`, `session-visibility`, `knowledge-verification`), `catalog-capabilities` tiene el plan `en-progreso` con el ledger `completado`, `audit-remediation` tiene la spec `aprobada` con todo cerrado, y 7 iniciativas `completado` no tienen retro. El panel también muestra datos rancios: `build_dashboard.py` `_scan_fase` deduce la fase por los ficheros que existen («en pruebas» si hay `testing/`, «planificada» si hay plan), no por los estados ni por el progreso del ledger; `_scan_leer_eval` no lee coste ni esfuerzo de 6 evaluaciones, porque no reconoce las etiquetas que escribe el propio `evaluator`; y `progress-report.py` da como «pendiente de cierre /retro X» una iniciativa que ya tiene `retro.md` y su fila en `CALIBRATION.md` (caso de knowledge-graphs `three-components`), porque mira solo el estado del ledger. Corrección: (1) un script determinista, `roadmap-sync.py` o un subcomando `sync-initiative` de `ledger-write.py` (elegir uno, sin duplicar), que deriva el estado de la iniciativa de su ledger y de sus artefactos según la tabla de transiciones de `phase6-close.md`/CONVENTIONS: ledger al 100 % → `tasks.md` `completado`; con `retro.md` + fila en CALIBRATION → plan `completado` y spec `implementada`; fila del índice regenerada. Es idempotente, con `--dry-run` y `--check` (exit 1 si hay desfase). (2) Lo disparan el plugin y no el orquestador: `ledger-write.py verdict` (último limpio), `retro-gate.py`/`/retro` al escribir la retro, la puerta de `/pm-cycle` (spec/evaluación) y el hook de `SessionStart`, que solo AVISA del desfase (los hooks informan, no escriben fuera de su contrato; decide la constitución). (3) El panel deriva la fase de los estados y del progreso del ledger; lee las etiquetas reales de la plantilla del evaluator; y «pendiente de cierre» excluye las iniciativas con retro hecha, que el script cierra. (4) Con la herramienta se ponen al día las iniciativas rancias actuales (absorbe la parte de estados de T-36).
- **Changelog**: El plugin mantiene al día el estado de cada iniciativa (ledger, plan, spec e índice) y el panel muestra la fase real.
- **Estado**: completado
- **Cerrada**: 2026-11-27
- **Tiempo humano**: est. 8h · real —
- **Tiempo IA (ejec.)**: est. 2h · real —
- **Archivos**: `agent-kits/shared/ledger-write.py` o `agent-kits/shared/roadmap-sync.py` (+ test), `agent-kits/shared/retro-gate.py`, `agent-kits/shared/progress-report.py`, `agent-kits/shared/test_progress_report.py`, `skills/roadmap-dashboard/scripts/build_dashboard.py` (+ tests), `agent-kits/dev-cycle/references/phase6-close.md`, `commands/retro.md`, `commands/pm-cycle.md`, `hooks/**` (solo aviso), `docs/CONVENTIONS.md` + `docs/en/CONVENTIONS.md`, `docs/FLOWS.md` + `docs/en/FLOWS.md`, `docs/roadmap/README.md` y los artefactos rancios de las iniciativas listadas, `interop/**`. Añadidos (nota del implementer): `agent-kits/shared/test_roadmap_sync.py`, `tests/test_dashboard_estado.py`, `tests/test_dashboard.py` y `tests/fixtures/panel-redesign/golden/dashboard.{json,md}` (la fase cambia de regla), `agent-kits/shared/README.md` (fila del script nuevo), `docs/observability.md` + `docs/en/observability.md` (bloque de sesión), `docs/roadmap/2026-08-12-sdd-hardening/evaluation.md`, `docs/roadmap/2026-10-15-panel-redesign/{evaluation,improvement-plan}.md`, `docs/roadmap/2026-09-09-brief-budget/spec.md`, `docs/roadmap/2026-09-09-project-specialization/improvement-plan.md`, `docs/roadmap/2026-10-31-control-center/improvement-plan.md`, `docs/roadmap/2026-10-27-opencode-reader-fixes/tasks.md` (desfases que la herramienta encontró además de los citados). Añadidos fix1: `tests/test_t42_fix1_roadmap_owner.py`, `tests/test_dashboard_estado.py`, `agents/evaluator.md`, `agents/planner.md`, `agents/analyst.md`, `commands/dev-cycle.md`, `agent-kits/dev-cycle/references/phase1-evaluation.md`, `docs/agents/CONTRACTS.md`, `docs/agents/planner.md`, `skills/dependency-upgrade/SKILL.md`, `docs/TOKEN-EFFICIENCY.md` + `docs/en/TOKEN-EFFICIENCY.md`, `.gitignore` (gaps 5, 13 y 16; cifra de la vía rápida; caché de sesión). Añadidos fix2: `tests/test_t42_fix2_roadmap.py`, `tests/test_dev_cycle_split.py`, `tests/fixtures/dev-cycle-modular-replacements.json`, `tests/test_t42_fix1_roadmap_owner.py`, `agent-kits/shared/ledger-lint.py` (`estados_tareas`), `commands/retro.md`, `docs/agents/{evaluator,analyst,ROLES}.md`, `agents/analyst.md`, `docs/observability.md` + `docs/en/observability.md`, `tests/test_console_encoding.py` (gaps 1, 6, 9 y 11; regresiones de T-42 en otras suites). Añadidos fix3: `tests/test_private_state_dirs.py` (roadmap-sync crea su caché con `_mkdir_private`)
- **Verificación**:
  - `python agent-kits/shared/roadmap-sync.py docs/roadmap --check` → exit 0 tras la puesta al día (rojo antes: lista los desfases citados)
  - `python skills/roadmap-dashboard/scripts/build_dashboard.py --root docs/roadmap --strict` → sin avisos de «no se leyeron esfuerzo»
  - `pytest -q` de los tests nuevos → `passed`
- **Evidencia**: archivada LITERALMENTE (bytes sin cambios) en [execution-history.md](execution-history.md), sección «Archivado 2026-11-26 — Evidencia de T-42» · SHA-256 `64fb368e6ba248713fdd1d08d20e784cfb5b61dde5a6e1937dbb26a8891d7227`. Tarea cerrada; se movió por el tope de lectura de 256 KiB.
**Criterios de aceptación**
- [x] Ningún orquestador cambia a mano el estado del ledger, del plan, de la spec ni la fila del índice: lo hace el script, disparado por `verdict`, `retro-gate`/`/retro` y la puerta de `/pm-cycle`, con test por disparador.
- [x] `--check` detecta los 5 tipos de desfase citados y sale 1; la puesta al día los deja en 0. Enmendado en fix2 por la revisión intento 2: los tipos reales son ledger (rancio, reabierto y cierre olvidado con la retro hecha), plan, spec y fila del índice (la evaluación ya no es desfase: la mueve solo `gate`, fix1); los cubre `test_t42_fix2_gap2_check_cubre_los_tipos_del_criterio_2`.
- [x] El panel deriva la fase del estado y del progreso (completada · en curso N/M · planificada · evaluada · solo spec) y lee coste y esfuerzo de las 6 evaluaciones que hoy avisan.
- [x] «Pendiente de cierre» no lista iniciativas con `retro.md` y su fila en CALIBRATION.
- [x] `SessionStart` avisa del desfase sin escribir (hooks informan).
- [x] Funciona en Claude Code, Codex y OpenCode (`export-interop.py --check` exit 0).


RED: `agent-kits/shared/test_roadmap_sync.py::test_check_detecta_los_cinco_tipos_y_la_puesta_al_dia_los_deja_en_cero` falló con AssertionError (roadmap-sync.py no existía: --check sin salida) · 2026-11-26.


RED: `tests/test_dashboard_estado.py::test_fase_derivada_de_estados_y_progreso` falló con AssertionError: assert 'en pruebas' == 'en curso 1/2' · 2026-11-26.


RED: `agent-kits/shared/test_progress_report.py::test_t42_pendiente_de_cierre_excluye_las_que_tienen_retro` falló con AssertionError: '/retro con-retro' in la línea de pendientes de cierre · 2026-11-26.


RED: `agent-kits/shared/test_roadmap_sync.py::test_t42_fix1_gap1_sync_no_cierra_la_evaluacion_sin_go` (y 30 más del fix1) falló con AssertionError: evaluation.md en-revision → completado sin go · 2026-11-26.

- **Bloque archivado** «T-42 — Evidencia fix1 (2026-11-» — LITERAL (bytes sin cambios) en [execution-history.md](execution-history.md) · SHA-256 `7b65bbc7fd00d68050b594fd384e22242f536501a2265ec59708cf9392a274d4`. Tarea cerrada.
- **Bloque archivado** «T-42 — Evidencia fix2 (2026-11-» — LITERAL (bytes sin cambios) en [execution-history.md](execution-history.md) · SHA-256 `da5690a449deeb51be8eba6cc58f08c7d76aff91b8275cb243ac937102e510fb`. Tarea cerrada.
- **Bloque archivado** «T-42 — Evidencia fix3 (2026-11-» — LITERAL (bytes sin cambios) en [execution-history.md](execution-history.md) · SHA-256 `33e61cd1f8bfad7f585cb2c65d05d051a7f0223c447025b24649f533dca1a14d`. Tarea cerrada.
### T-43 — roadmap-sync respeta los roadmaps de otros proyectos: Estado descriptivo, ledgers heredados y ledgers no verificables (hallado por la sesión kairos, 2026-11-27)

- **Descripción**: Validando `roadmap-sync.py` (T-42, `ebf2ac2`) con `--check` sobre el `docs/roadmap` de otro proyecto consumidor (knowledge-graphs), la sesión kairos encontró tres fallos que en modo escritura destruirían información o harían retroceder estados. (1) Su índice tiene la columna `Estado` con texto descriptivo («spec `implementada` · evaluación `completado` · plan `completado` (38/38 tareas…; retro hecha)»); el script la compara con una palabra canónica (cerrada · en curso · planificada) y lo cuenta como desfase (5 de 6); sin `--check` sustituiría la celda por la palabra. (2) Ledgers anteriores al formato `T-XX` (checkboxes `- [x] C-01 …`) se derivan como «vía rápida» con 0/0 tareas y de ahí «planificada»; deben ser «no derivable» y no tocar el índice. (3) Con un ledger no verificable (> 256 KiB) el script propone escribir la fila del índice («en curso») aunque la iniciativa esté completada (74/74, PR fusionado): retroceso; con un ledger no verificable no se escribe nada de esa iniciativa. Corrección: una celda Estado que contiene estados de los artefactos (spec/plan/ledger) concordantes con lo derivado NO es desfase y no se reescribe; si discrepa, el modo escritura solo actualiza los tokens de estado dentro de la celda (como `con_estado` en T-42 gap 3) o antepone la palabra, nunca borra el texto; ledgers sin tareas `T-XX` → `no-derivable` (aviso, sin escritura, sin «vía rápida»), también en `build_dashboard.py`; ledger no verificable → ni escritura ni propuesta para esa iniciativa (solo el aviso `no-verificable`).
- **Changelog**: roadmap-sync ya no reescribe la columna Estado descriptiva de un índice ni deriva estados de ledgers antiguos o demasiado grandes para verificarlos.
- **Estado**: completado
- **Cerrada**: 2026-12-03
- **Tiempo humano**: est. 3h · real —
- **Tiempo IA (ejec.)**: est. 0.8h · real 0.22h (medido)
- **Archivos**: `agent-kits/shared/roadmap-sync.py`, `agent-kits/shared/test_roadmap_sync.py`, `skills/roadmap-dashboard/scripts/build_dashboard.py`, `tests/test_dashboard_estado.py`, `docs/CONVENTIONS.md`, `docs/en/CONVENTIONS.md`, `docs/observability.md`, `docs/en/observability.md`, `agent-kits/shared/progress-report.py` (fix2, gap 2: el bloque de sesión proponía el `--cerrar` que fallaba)
- **Verificación**:
  - `pytest -q -p no:xdist agent-kits/shared/test_roadmap_sync.py -k t43` → `passed` (rojo antes: celda Estado descriptiva marcada como desfase y reescrita; ledger `C-01` derivado como planificada; ledger > 256 KiB con propuesta de fila)
  - `python agent-kits/shared/roadmap-sync.py docs/roadmap --check` → exit 0
  - `python agent-kits/shared/ledger-lint.py docs/roadmap/2026-11-10-plugin-audit-2/tasks.md` → `0 incoherencias`
- **Bloque archivado** «T-43 — Evidencia: RED 39747d9» — LITERAL (bytes sin cambios) en [execution-history.md](execution-history.md) · SHA-256 `194fa6320ae3ba203882c9a50d76eb992fcf5757de91d8de5da9630294dc7655`. Tarea cerrada.
- **Bloque archivado** «T-43 — Evidencia fix1 (2026-12-» — LITERAL (bytes sin cambios) en [execution-history.md](execution-history.md) · SHA-256 `09868fad08ecd99c83119d0a880c65fab4fd7f8c6a506db8b4068c79c7da7483`. Tarea cerrada.
- **Lectura del criterio 2 en el panel** (fix1, gap 11): un ledger sin `### T-XX` que DECLARA `completado` o `en-progreso` conserva esa fase, con el aviso «no derivable»; sin estado declarado, la fase es «no derivable». Por eso el GREEN cambió el ledger del assert del RED de `en-progreso` a `borrador` (`test_t43_ledger_sin_tareas_txx_conserva_el_estado_que_declara_y_avisa` cubre lo declarado).
- **Bloque archivado** «T-43 — Evidencia fix2 (2026-12-» — LITERAL (bytes sin cambios) en [execution-history.md](execution-history.md) · SHA-256 `b4839947b35c82449cd1f4129d52640f8086bace4aea39dae718a4f24771a089`. Tarea cerrada.
- **Bloque archivado** «T-43 — Nota fix2 (gap 5): el GR» — LITERAL (bytes sin cambios) en [execution-history.md](execution-history.md) · SHA-256 `9dc2bf7757e7183fe8a59e18a0e31ff49ebed52fb386b606077aa41bce4d2f0e`. Tarea cerrada.

**Criterios de aceptación**
- [x] Una celda `Estado` descriptiva que concuerda con lo derivado no es desfase; si discrepa, la escritura conserva el texto (solo cambia tokens de estado o antepone la palabra). Test con el formato literal del índice de knowledge-graphs.
- [x] Un ledger sin tareas `T-XX` sale `no-derivable` (aviso) en `roadmap-sync` y en el panel; nunca «vía rápida» ni «planificada» por 0/0.
- [x] Con un ledger no verificable no se escribe ni se propone nada de esa iniciativa (fila del índice incluida).
- [x] La sesión kairos repite `--check` sobre su roadmap y solo quedan desfases reales. Evidencia externa (sesión «kairos», 2026-11-27, sobre `2d0c183`, código idéntico a HEAD): `python -I agent-kits/shared/roadmap-sync.py <docs/roadmap de knowledge-graphs> --check` → exit 0, «0 desfase(s) · 0 retro(s) pendiente(s) · 2 aviso(s) más · 5 iniciativa(s)» (avisos `no-derivable` automatic-memory y `no-verificable` three-components); `--json` → status ok, desfases 0, cambios 0, avisos 2. (pendiente de esa sesión: su roadmap no está en esta máquina; el formato literal de su índice está en los tests `t43`)

RED: `agent-kits/shared/test_roadmap_sync.py::test_t43_*` (6) y `tests/test_dashboard_estado.py::test_t43_*` fallaron con AssertionError (celda descriptiva reescrita a «en curso», desfase del índice, `--check` exit 1 con ledger `C-01`, aviso `no-escrito` en vez de `no-verificable`, fase «vía rápida») · 2026-11-27.

RED fix1: `agent-kits/shared/test_roadmap_sync.py::test_t4143_fix1_gap{4..9}_*` (8) fallaron con AssertionError (retro_abiertas vacía, plan rebajado a `aprobado`, prosa reescrita, `a` = etiqueta, desfase por mayúsculas y por relleno, etiqueta inicial sin tocar, `cierre-pendiente` en un ledger mixto) · 2026-12-03.

RED fix2: `agent-kits/shared/test_roadmap_sync.py::test_t43_fix2_gap{1,2,3}_*` (8) fallaron con AssertionError/KeyError (celda con `ledger` `completado` sin bajar, terminal sin corregir, sin `cierre_bloqueado`) · 2026-12-03.

### T-44 — ledger-archive archiva las revisiones de una fase cerrada (decidido por el usuario el 2026-12-03)

- **Descripción**: El ledger de esta iniciativa está en ~254 KB con un tope de lectura de 256 KiB y quedan 16 tareas. `ledger-archive.py` conserva a propósito la última sección de revisión que cubre cada tarea («ninguna sección posterior la supera»), así que las revisiones finales de las Fases 1-3 (~35 KB) no se pueden archivar. Nuevo modo: cuando TODAS las tareas de una fase están `completado`/`cancelado` (con `Cerrada`), sus secciones de revisión (incluidas las finales) pasan literales a `execution-history.md` con SHA-256, y en su lugar queda una línea por sección en «Historial archivado» con la cabecera, el SHA y el **veredicto final** de cada tarea, de modo que `ledger-lint`, `task-brief.py`, `reconcile`, `verdict`, `roadmap-sync.py` y `jira-flow` sigan viendo cada tarea cerrada como aprobada (sin rebajas ni avisos nuevos). Una fase con alguna tarea abierta no se toca. Idempotente, con `--dry-run`.
- **Changelog**: ledger-archive puede archivar las revisiones de una fase ya cerrada sin perder el veredicto de sus tareas.
- **Estado**: completado
- **Cerrada**: 2026-12-03
- **Tiempo humano**: est. 3h · real —
- **Tiempo IA (ejec.)**: est. 0.8h · real 0.65h (medido: 0.46h + fix1 0.19h)
- **Archivos**: `agent-kits/shared/ledger-archive.py`, `agent-kits/shared/test_ledger_archive.py`, `agent-kits/shared/ledger-lint.py` (si el veredicto archivado necesita lectura), `agent-kits/shared/ledger-write.py`, `agent-kits/shared/task-brief.py`, `tests/test_phase3_review_contract.py`, `tests/fixtures/plugin-audit-2-review-attempt2-phase3.md` (fixture literal: la sección se archivó), `skills/jira-sync/scripts/jira-flow.py` (copias idénticas del parser, si cambian), `docs/CONVENTIONS.md`, `docs/en/CONVENTIONS.md`, `docs/roadmap/2026-11-10-plugin-audit-2/tasks.md`, `docs/roadmap/2026-11-10-plugin-audit-2/execution-history.md`
- **Verificación**:
  - `pytest -q -p no:xdist agent-kits/shared/test_ledger_archive.py -k fase_cerrada` → `passed`
  - `python agent-kits/shared/ledger-archive.py docs/roadmap/2026-11-10-plugin-audit-2 --fases-cerradas --apply` → libera ≥ 24 KB (antes ≥ 25 KB; ajustado por decisión del usuario el 2026-12-03: la sección compartida con la Fase 6 abierta se conserva por diseño); después `ledger-lint` 0 incoherencias, `roadmap-sync.py docs/roadmap --check` exit 0 y `tests/test_phase3_review_contract.py` + `agent-kits/shared/test_ledger_write_transitions.py` en verde

- **Evidencia**: `ledger-archive.py --fases-cerradas` (además del modo normal): fase con todas sus tareas cerradas con `Cerrada` y sin gaps pendientes → sus revisiones van literales a `execution-history.md` (SHA-256) y el puntero lleva `· veredicto final: T-NN aprobado (intento N)`; lo leen `veredictos_archivados` (bloque compartido) y `jira-flow aprobado`/`ledger-write review`. Aplicado (`a4f7beb`): Fases 2 y 3 (la 1 no: T-02 abierta), 11 secciones, 256.726 → 231.927 B (−24.799 B, bajo el ≥ 25 KB estimado: T-41 comparte revisión con la Fase 6 abierta). Después: lint 0 incoherencias, mismos avisos; roadmap-sync `--check` exit 0; reconcile T-12..T-22 sin cambios; brief T-14 sin gaps; 2.ª pasada 0. `-k fase_cerrada` 8 passed; 31 suites 2202 passed (1 carrera de concurrencia ajena, verde aislada); Linux 565 passed. Fixture SHA `8a947be0…`. RED `fcb47b2`, GREEN `0cb1a14`.
- **Bloque archivado** «T-44 — Evidencia fix1: gap 1: l» — LITERAL (bytes sin cambios) en [execution-history.md](execution-history.md) · SHA-256 `4b7df0bb4838da1e869b08c07c530280b95cccc3a6f4e7d717d95096f105cc5d`. Tarea cerrada.

**Criterios de aceptación**
- [x] Con todas las tareas de una fase cerradas, sus secciones de revisión se archivan literales (SHA-256) y queda un puntero con el veredicto final por tarea.
- [x] Ninguna herramienta (lint, brief, reconcile, verdict, roadmap-sync, jira-flow) rebaja ni avisa de una tarea cerrada cuya revisión se archivó así.
- [x] Una fase con alguna tarea abierta no se toca; idempotente; `--dry-run` no escribe.
- [x] Los tests que leen bloques concretos del ledger real siguen en verde (o se desacoplan con una fixture literal, con su SHA).


RED: `agent-kits/shared/test_ledger_archive.py -k fase_cerrada` falló con 7 failed: unrecognized arguments --fases-cerradas · 2026-12-03.


RED: `agent-kits/shared/test_ledger_archive.py -k fix1` falló con 4 failed: sin leer_historial, T-02 con gaps archivada, veredicto cancelado desde Estado · 2026-12-03.

### T-45 — Renombrar el resto de los tests por conducta y llevar la prosa al linter (resto de 4.11, decidido por el usuario el 2026-12-04)

- **Descripción**: Lo que T-30 contó y no hizo (`testing/renombrado.md`): 1.358 funciones (92 ficheros, con el patrón ampliado en el fix1 de T-30), 38 ficheros y 75 títulos Node, en tandas revisables; E24 (`-k t10`) y E18 (`-k "router or f3fix1"`) conservan toda su familia en su puerta. Luego se miden los ficheros que fijan prosa (el plan dice 125) y al linter pasan solo los invariantes con puerta.
- **Changelog**: Todos los tests se nombran por lo que comprueban.
- **Estado**: en-progreso
- **Tiempo humano**: est. 24h · real —
- **Tiempo IA (ejec.)**: est. 7h · real — (T-30: 0.48h por 75 funciones)
- **Dependencias**: T-30
- **Archivos**: `tests/test_*.py`, `tests/*.test.mjs`, `agent-kits/shared/test_*.py`, `skills/*/scripts/test_*.py`, `docs/agents/CONTRACTS.md`, `scripts/lint_plugin.py`, `docs/roadmap/2026-11-10-plugin-audit-2/testing/{renombrado,prosa}.md` (prosa: nuevo). Añadido en la tanda A1 (citas de ruta de tests renombrados): `agent-kits/shared/guardrail-check.py` (un comentario), `docs/agents/implementer.md`; en la tanda C, `agent-kits/shared/ledger-lint.py` (un docstring); en la tanda A2, `agent-kits/knowledge-curator/test_*.py` (un renombrado; revisión intento 1); en el fix1, `evals/test_evals.py` (la puerta recorre `evals/`) y `agent-kits/shared/copias.json` (cita de ruta)
- **Runtimes**: Sin diferencia (solo tests y linter); toca `skills/`: puerta común «runtimes».
- **Verificación**:
  - `python -m pytest --collect-only -q tests agent-kits/shared skills` por tanda → mismos nodos salvo el mapa
  - `pytest -q tests/test_test_names_by_behaviour.py` → passed sobre `tests/`, `agent-kits/` y `skills/`
  - `python scripts/lint_plugin.py` → sin avisos nuevos

**Criterios de aceptación**
- [ ] Cero aserciones cambiadas: el diff de cada test es solo el nombre.
- [ ] Ninguna función, fichero ni título Node nombra iniciativa, fase, `fixN`, `gapN` ni `T-NN`.
- [ ] CONTRACTS al día; E24 y E18 sin selector histórico (`-k t10`, `f3fix1`).
- [ ] Prosa medida y listada en `testing/prosa.md`.
- [ ] Puerta de nombres sobre `tests/`, `agent-kits/` y `skills/`; resuelve citas con `*`, `[param]` y de `evals/`/`.mjs` (Minor del intento 2 de T-30).
- **Evidencia tanda A1** (0b3e08c): 190 funciones y 19 ficheros (`test_roadmap_sync`, `test_doctor`, `test_guardrail_check` y los 19 `test_guardrail_fixN`/`_corpus`) renombrados; nodos 3728→3728; `pytest -n 2` 3762 passed, 9 skipped; `rename_only` (AST igual salvo nombres de test, imports y rutas) puro en 21 ficheros, con 2 excepciones explicadas en el mapa (un docstring y una cadena que nombran un test); lint 16→16 avisos; interop y ledger-lint exit 0; IA 1,36 h (medido). Mapa en `testing/renombrado.md`.

RED: `python -m pytest -q tests/test_test_names_by_behaviour.py` falló con AssertionError en `test_renamed_files_and_their_tests_name_no_history` (tanda A1: 156 funciones con nombre histórico y 19 ficheros sin renombrar) en bbe11cf · 2026-12-07.
- **Evidencia tanda A2**: (3688af3) 226 funciones en 22 ficheros de `agent-kits/` y los 3 `test_journal_fixN` renombrados; 1802 nodos antes y después; `pytest -n 2` 1800 passed, 18 skipped + serie 9 passed; `rename_only` puro salvo un docstring que cita la ruta vieja (explicado en el mapa); lint 16→16 avisos; ledger-lint exit 0; IA 0,31 h (medido). Ya no queda ningún nombre histórico en `agent-kits/`.

RED: `python -m pytest -q tests/test_test_names_by_behaviour.py` falló con AssertionError en `test_renamed_files_and_their_tests_name_no_history` (tanda A2: los ficheros nuevos aún no existen) en 7597cd2 · 2026-12-07.
- **Evidencia tanda B**: (6fb13f3) 216 funciones (62 en `skills/`, 154 en panel, actividad, statusline y hooks de `tests/`) y 8 ficheros renombrados; 1059 nodos antes y después; `pytest -n 2` 243+696+293 passed, serie 6 passed; `rename_only` puro salvo 2 docstrings que citaban nombres viejos (explicado en el mapa); lint 16→16 avisos; `export-interop --check` exit 0; IA 0,18 h (medido). Ya no queda ningún nombre histórico en `skills/`.

RED: `python -m pytest -q tests/test_test_names_by_behaviour.py` falló con AssertionError en `test_renamed_files_and_their_tests_name_no_history` (tanda B: los ficheros nuevos aún no existen) en 4aec82d · 2026-12-07.
- **Evidencia tanda C**: (9aec6bd) 179 funciones en 33 ficheros de `tests/` y 8 ficheros renombrados; ya no queda ningún `.py` con nombre histórico; 1645 nodos antes y después; selector de E18 por fichero y `::` (45 → 45 nodos, los mismos con el mapa); `pytest -n 2` 559+1093 passed, serie 33 passed; `rename_only` puro salvo 2 docstrings con su propia ruta; lint 16→16 avisos; interop y ledger-lint exit 0; IA 0,3 h (medido).

RED: `python -m pytest -q tests/test_test_names_by_behaviour.py` falló con AssertionError en `test_renamed_files_and_their_tests_name_no_history` (tanda C: los ficheros nuevos aún no existen) en 853b734 · 2026-12-07.
- **Evidencia tanda D**: (7a949e6, a0b5566) puerta general sobre `tests/`, `agent-kits/`, `skills/` y `evals/` (285 `test_*.py` y 38 `.mjs`, `ALLOWED_HISTORY` vacía); 142 títulos Node, 10 ficheros `.mjs` y 42 funciones renombrados (406 títulos antes y después; `rename_only` puro en 10 ficheros); `HISTORY` caza gap/fix con letra; citas de CONTRACTS con `[param]`, `-k`, mayúsculas, `evals/` y `--test-name-pattern`; nodos 15040→15071 (+38 puerta, +3 linter, −10 movido); `pytest -n 2` 1303 passed, 3 skipped + serie 3 passed; `node --test` de 17 `.mjs` verde con los mismos tests; en Linux (imagen de CI, node 22) `node --test tests/*.test.mjs` 610 tests: 577 pass, 0 fail, 33 skipped, `installer.test.mjs` incluido; prosa medida en `testing/prosa.md` (109 ficheros y 651 aserciones; 107 pieza, 2 redacción, 1 invariante de clase al linter: `lint_agentes_sin_reglas_del_repo`); lint 16→16 avisos, evals 0 errores, interop y ledger-lint exit 0; IA 0,94 h (medido).

RED: `python -m pytest -q tests/test_test_names_by_behaviour.py` falló con AssertionError en `test_no_test_file_function_or_node_title_names_its_history` (tanda D: 188 nombres con historia: títulos Node, ficheros .mjs y funciones gap/fix con letra) en 89dadba · 2026-12-07.

RED: `python -m pytest -q tests/test_lint_plugin.py -k reglas_del_repo` falló con AssertionError en `test_un_agente_que_nombra_las_reglas_del_repo_es_error` y `test_ningun_agente_del_repo_nombra_las_reglas_del_repo` en 78e8015 · 2026-12-07.
- **Evidencia tanda fix1**: (16e738c) 5 ficheros, 177 funciones y 16 títulos Node renombrados por conducta; `HISTORY` por familias (R/B/N/A/C/D/O con número, Claude/QA/block/fila, corpus numerados, `criterio_N`/`CA_N`, `intento_N`, `fase_N`/`phase_N`, `fix_N`, `gap_ab12`, `t45b`, `f4fix2b`, `review_fixes`) sin falsos positivos en `utf8`, `sha256`, `h1`..`h6`, `a11y`, `E2E-01`; `ALLOWED_HISTORY` vacía; citas de CONTRACTS resueltas por fichero (`::`) y por palabra de `-k`; subtests `<ctx>.test` y `suite` (gaps 2 y 3); nodos 15119→15188 (+69 de la puerta); `rename_only` puro en 58 ficheros y 3 citas explicadas; `mjs_titles_only` 3/0; `pytest -n 2` 7002 passed, 39 skipped; en Linux (imagen de CI) puerta 132 passed, `serie` de `test_agent_activity_tail.py` 3/3 en tres pasadas (en Windows cae a ratos por plazo, carga de la máquina) y `node --test tests/*.test.mjs` 577 pass, 0 fail; lint 0 errores y 16 avisos; interop y evals al día; IA 0,69 h (medido).

RED: `python -m pytest -q tests/test_test_names_by_behaviour.py` falló con AssertionError en `test_no_test_file_function_or_node_title_names_its_history` (fix1: 197 nombres con historia: etiquetas de revisión y auditoría, corpus numerados, criterio, intento y fase) en 4d32006 · 2026-12-07.
- **Evidencia tanda fix2**: (17482c3) los 7 `tests/test_audit_*.py` repartidos por conducta en 15 ficheros (movimiento literal: `split_check` 47 = 47 funciones con AST igual, helpers idénticos, imports subconjunto); `test_knowledge_portability_regressions.py` y 13 funciones renombrados (fila 3 incluida); `HISTORY` con familias de origen (`review`/`revision`/`ronda`/`hallazgo` con número, `regresion` salvo `no_regresion`, `followup`, `remediation`) y `ORIGIN_FILE` para `test_audit_<área>` (salvo un registro de auditoría real), `ALLOWED_HISTORY` vacía; nodos iguales salvo +40 de la puerta; `rename_only` puro en 14 y 4 repartos; `pytest -n 2` 2296 passed, 2 skipped + serie 26 passed; lint 0 errores y 16 avisos, interop y evals al día; IA 0,31 h (medido).

RED: `python -m pytest -q tests/test_test_names_by_behaviour.py` falló con AssertionError en `test_no_test_file_function_or_node_title_names_its_history` (fix2: 18 nombres con historia: 7 `test_audit_*.py`, `test_knowledge_portability_regressions.py` y 10 funciones con regresión o remediación) en f7a6869 · 2026-12-07.

## Historial archivado

- 2026-11-17 · «Revisión de dos lentes — intento 1: Fase 1 (T-23, T-02..T-07) — 1 Critical, 6 Important, 11 Minor» → [execution-history.md](execution-history.md) · SHA-256 `96dd10df525bcf05591f40a2f518295f00dbb8645e91754ea554b1d6f810fd06`
- 2026-11-17 · «Revisión de dos lentes — intento 2: Fase 1 (T-23, T-02..T-07) — 0 Critical, 1 Important, 8 Minor» → [execution-history.md](execution-history.md) · SHA-256 `cf365ab9d3d1177b9af4ae54d0517d9a0318ba6d8656e9cfa83a5dc842d87359`
- 2026-11-17 · «Revisión de dos lentes — intento 3: Fase 1 (T-23, T-02..T-07) — 0 Critical, 2 Important, 8 Minor» → [execution-history.md](execution-history.md) · SHA-256 `185195397ddac43e49b324bfc026d929f455e1be4d46278be66738f54b310722`
- 2026-11-17 · «Revisión de dos lentes — intento 5: Fase 1 (T-06, T-07, T-23, T-38) — verificación dirigida del fix4: 5 Important, 5 Minor» → [execution-history.md](execution-history.md) · SHA-256 `bf382d611ac3a20f4c0b7b352a7a97239828c3cd18fa302349dff767b18d2f3b`
- 2026-11-14 · «Revisión de dos lentes — intento 4: Fase 1 (T-06, T-07, T-23) — verificación dirigida del ciclo final: 2 Important, 4 Minor» → [execution-history.md](execution-history.md) · SHA-256 `13284352f35a7954f4c505a3072e865f7f2a99a402bb511f6d8b4f5f42c576be`
- 2026-11-14 · «Revisión de dos lentes — intento 7: Fase 1 (T-06, T-07, T-23) — verificación dirigida del fix6: 4 Important, 15 Minor» → [execution-history.md](execution-history.md) · SHA-256 `d43914a5378d3f10b2d552fc27ff99621f17d1cddcabee8b5ee140a02c3d442f`
- 2026-11-14 · «Revisión de dos lentes — intento 8: Fase 1 (T-06, T-07, T-23) — verificación dirigida del fix7: 3 Important, 12 Minor» → [execution-history.md](execution-history.md) · SHA-256 `8f99caa7cbfcd4b2ea9c4de898ddab83ea09a2499e2d7a7fb05aa5fcb6a953b2`
- 2026-11-14 · «Revisión de dos lentes — intento 9: Fase 1 (T-06, T-07, T-23) — verificación dirigida del fix8: 2 Important, 6 Minor» → [execution-history.md](execution-history.md) · SHA-256 `1b1b64ce4682195575ef02b8c5d3959a52d6ef75f1414f85145000fd4b88c9d7`
- 2026-11-15 · «Revisión de dos lentes — intento 6: Fase 1 (T-06, T-07, T-23) — verificación dirigida del fix5: 7 Important, 9 Minor; cambio de modelo decidido por el usuario» → [execution-history.md](execution-history.md) · SHA-256 `6715d672c9310ff6f6f2982c80fde254dfc9f379b7a5f14ad09e38735c8d7c5c`
- 2026-11-15 · «Revisión de dos lentes — intento 10: Fase 1 (T-06, T-07, T-23) — verificación dirigida del fix9: 2 Important, 7 Minor» → [execution-history.md](execution-history.md) · SHA-256 `84599c0fd709810da0c69dacc4dc44dd1ed2779cbd3b43a53b2af6925d439153`
- 2026-11-15 · «Revisión de dos lentes — intento 11: Fase 1 (T-06, T-07, T-23) — verificación dirigida del fix10: 4 Important, 8 Minor» → [execution-history.md](execution-history.md) · SHA-256 `86e07fb16541591b6bbbe0316308e2176077dd1cff1e5d0b1ed5eb68a0609cd7`
- 2026-11-15 · «Revisión de dos lentes — intento 12: Fase 1 (T-06, T-07, T-23) — verificación dirigida del fix11: 2 Important, 9 Minor» → [execution-history.md](execution-history.md) · SHA-256 `9aa8dd06084d4eb2fb5f1204c3a17a37843b5ad2eef8c59912e9722cdee215ec`
- 2026-11-15 · «Revisión de dos lentes — intento 13: Fase 1 (T-06, T-07, T-23) — verificación dirigida del fix12: 1 Important, 9 Minor» → [execution-history.md](execution-history.md) · SHA-256 `5bd917906bc1b12c42fc1bb76eb25d05b7ef856d35227a9c474ee2c2a1b469f5`
- 2026-11-15 · «Revisión de dos lentes — intento 14: Fase 1 (T-06, T-07, T-23) — verificación dirigida del fix13: 2 Important, 10 Minor» → [execution-history.md](execution-history.md) · SHA-256 `8ee43f627c940b07874a61930729cf96fd1419454790d9d685ceb5a6e53c872b`
- 2026-11-16 · «Revisión de dos lentes — intento 15: Fase 1 (T-06, T-07, T-23) — verificación dirigida del fix14: 5 Important, 14 Minor» → [execution-history.md](execution-history.md) · SHA-256 `0905acd158a5004fb55fe20755648a0e31ede71994a020225cf3e526bd6579f1`
- 2026-11-16 · «Revisión de dos lentes — intento 16: Fase 1 (T-06, T-07, T-23) — verificación dirigida del fix15: 10 Important, 14 Minor» → [execution-history.md](execution-history.md) · SHA-256 `88b94bb2bf9e4044e2cffa9486dd4bc3fc18604405fe2e2b8e3cffb3d63e54ca`
- 2026-11-17 · «Revisión de dos lentes — intento 17: Fase 1 (T-06, T-07, T-23) — verificación dirigida del fix16: 5 Important, 17 Minor» → [execution-history.md](execution-history.md) · SHA-256 `fd42ff4435f07c003cf95b616aeb399d07fb7c498c48bffa59f766b7e8428f1f`
- 2026-11-20 · «Revisión de dos lentes — intento 20: Fase 1 (T-06) — 3 Important, 4 Minor (corrección: fix25)» → [execution-history.md](execution-history.md) · SHA-256 `b827b7b60885d785d4df8451b84863399b01ac62cfcd76194e86912c4620851e`
- 2026-11-20 · «Revisión de dos lentes — intento 1: Fase 2 (T-08, T-09, T-10, T-11) — 4 Important, 11 Minor (corrección: fix1)» → [execution-history.md](execution-history.md) · SHA-256 `538292f9392d32ce98fe9b5a4a9311ac1847847d98bc50ac510f53639c177026`
- 2026-11-24 · «Revisión de dos lentes — intento 3: Fase 3 (T-14, T-21) — verificación del fix2: 1 Important, 7 Minor (decisión del usuario: ciclo nuevo con fix3)» → [execution-history.md](execution-history.md) · SHA-256 `11982fd6f89ef6c92a355be6179484ed9a463a2b339d6c0523b0753265c6440a`
- 2026-11-26 · «Revisión de dos lentes — intento 1: Fase 3 (T-40) — estados de tarea movidos por el plugin y consola en vivo (T-40)» → [execution-history.md](execution-history.md) · SHA-256 `9661c168c5b91d241ffa5db898b0864cb48e21db3c4555ed78f5585a13773f0c`
- 2026-11-26 · «Revisión de dos lentes — intento 2: Fase 3 (T-40) — verificación del fix1 (T-40)» → [execution-history.md](execution-history.md) · SHA-256 `b0f412bd4523f40f6244e2c87aaa5ff77a58165293c06f4d5cab2816b5632609`
- 2026-11-26 · «Revisión de dos lentes — intento 3: Fase 3 (T-40) — verificación del fix2 (T-40)» → [execution-history.md](execution-history.md) · SHA-256 `c678f88ef18222418baa80cb101a7e17d96dedf7d3e3ac07f208b126feaf1ce4`
- 2026-11-26 · «Revisión de dos lentes — intento 5: Fase 3 (T-40) — verificación del fix4 (T-40)» → [execution-history.md](execution-history.md) · SHA-256 `f805f95dc4e283c0b8bed280832578cde47ae6279e6a3e085ed479db35a054e5`
- 2026-11-26 · «Revisión de dos lentes — intento 6: Fase 3 (T-40) — verificación del fix5 (T-40)» → [execution-history.md](execution-history.md) · SHA-256 `33735d6e3959f11c02126afc45d31b72b96ae4e1e8316fb81d1648a88f9d2d8a`
- 2026-11-26 · «Revisión de dos lentes — intento 7: Fase 3 (T-40) — verificación del fix6 — ciclo 3, abierto con OK del usuario: «Cerrar T‑40 y tarea nueva» (T-40)» → [execution-history.md](execution-history.md) · SHA-256 `bd80ff4464cf05d1495eb676329e3fb05a8b3730aee25d60be62262f9bf973e6`
- 2026-11-26 · «Revisión de dos lentes — intento 1: Fase 3 (T-15, T-16, T-17) — tanda B1 (T-15, T-16, T-17)» → [execution-history.md](execution-history.md) · SHA-256 `0abd9c5b561a5498697872adab8675568c8414d290480696d2bab64659fc9fb0`
- 2026-11-27 · «Revisión de dos lentes — intento 1: Fase 6 (T-42) — el plugin mantiene el roadmap al día (T-42)» → [execution-history.md](execution-history.md) · SHA-256 `784224a866c47fde5b5114f9db5122c31a33988f2494dd86078e2d981fab9c40`
- 2026-11-27 · «Revisión de dos lentes — intento 2: Fase 6 (T-42) — verificación del fix1 (T-42)» → [execution-history.md](execution-history.md) · SHA-256 `a9fb388ce4f6c5352102594932a6d287528ca87337fa0ed46510e8320e55d8c5`
- 2026-11-27 · «Revisión de dos lentes — intento 3: Fase 6 (T-42) — verificación del fix2 (T-42)» → [execution-history.md](execution-history.md) · SHA-256 `084a20e234827cdc2ba8bc67377e36e1117fcc5dc40f0b5c35ef55075d2ccdb2`
- 2026-11-27 · «Revisión de dos lentes — intento 1: Fase 3 (T-18, T-19, T-22) — tanda B2 (T-18, T-19, T-22)» → [execution-history.md](execution-history.md) · SHA-256 `4cdd7e2d24f95f929c0b440a8ee8a2d61724d1277b453e7d422087a4e91f88a6`
- 2026-12-03 · «Revisión de dos lentes — intento 1: Fase 2 y Fase 6 (T-41, T-43) — restos retirados y roadmap-sync con roadmaps ajenos (T-41, T-43)» → [execution-history.md](execution-history.md) · SHA-256 `08c3fc63f3ab5cbdc4484e124b7adfd2bfea1bf29510377f4cc7bebc08a8d212`
- 2026-12-03 · «Revisión de dos lentes — intento 2: Fase 2 y Fase 6 (T-41, T-43) — verificación del fix1 (T-41, T-43)» → [execution-history.md](execution-history.md) · SHA-256 `9354b17253d6ff1064c33fd9ffa11c411277d10be357202dbb95b853725385af`
- 2026-12-03 · «Revisión de dos lentes — intento 20: Fase 4 (T-23) — verificación del fix24 y medida emparejada — ciclo 7, abierto con OK del usuario: «Sí, ciclo nuevo para T‑23» (T-23)» → [execution-history.md](execution-history.md) · SHA-256 `4acc16cf51fc4df5d72a4786e5d68f5f1dfa9e12bd61279f09b4e674c911d9f2`
- 2026-12-03 · «Revisión de dos lentes — intento 2: Fase 2 (T-08, T-09, T-10, T-11) — 2 Important, 5 Minor (corrección: fix2)» → [execution-history.md](execution-history.md) · SHA-256 `299a2b971e0ccecb39b87c5de6669dc9f66b24b13f3b5af137e4760b6f163389` · veredicto final: T-09 aprobado (intento 2)
- 2026-12-03 · «Revisión de dos lentes — intento 3: Fase 2 (T-08, T-10, T-11) — verificación final del fix2: 0 Critical, 0 Important, 1 Minor (deuda aceptada); Fase 2 cerrada» → [execution-history.md](execution-history.md) · SHA-256 `cf6b3dc9b0d68a501066d333e51b320e7b3c665b8b6c2b034ec173e36055c045` · veredicto final: T-08 aprobado (intento 3), T-10 aprobado (intento 3), T-11 aprobado (intento 3)
- 2026-12-03 · «Revisión de dos lentes — intento 1: Fase 3 (T-12, T-13, T-14, T-20, T-21) — tanda A: 5 Important, 5 Minor (corrección: fix1)» → [execution-history.md](execution-history.md) · SHA-256 `535c22851e9b25e3b908f249d7bd15f9dd30f4d6b19470e8e5201961ce173cfb` · veredicto final: T-12 aprobado (intento 1)
- 2026-12-03 · «Revisión de dos lentes — intento 2: Fase 3 (T-13, T-14, T-20, T-21) — verificación del fix1: 2 Important, 8 Minor (corrección: fix2)» → [execution-history.md](execution-history.md) · SHA-256 `8a947be0de7372ee1a481bb47eef881e43a3b811aac82162982f6e630017c616` · veredicto final: T-13 aprobado (intento 2), T-20 aprobado (intento 2)
- 2026-12-03 · «Revisión de dos lentes — intento 4: Fase 3 (T-14, T-21) — verificación del fix3: 0 Critical, 0 Important, 3 Minor (deuda aceptada); tanda A cerrada» → [execution-history.md](execution-history.md) · SHA-256 `1d5d7744b4c20a35cefa0517c6574d57c25b62927034f73b279f4c0b9821939f` · veredicto final: T-21 aprobado (intento 4)
- 2026-12-03 · «Revisión de dos lentes — intento 4: Fase 3 (T-40) — verificación del fix3 — ciclo 2, abierto con OK del usuario: «Lista blanca + medir Codex» (T-40)» → [execution-history.md](execution-history.md) · SHA-256 `532c2986bcdc8079b9c0bde2c13fc0da7388aa12dc67f55fe05c2719e41c7493` · veredicto final: T-14 aprobado (intento 4)
- 2026-12-03 · «Revisión de dos lentes — intento 8: Fase 3 (T-40) — verificación del fix7 (T-40)» → [execution-history.md](execution-history.md) · SHA-256 `91a3c1031e75aa2b9f29559d7e338a2d83b41dd8a033945c2dabd43076f14581` · veredicto final: T-40 aprobado (intento 8)
- 2026-12-03 · «Revisión de dos lentes — intento 2: Fase 3 (T-15, T-16, T-17) — tanda B1, verificación del fix1 (T-15, T-16, T-17)» → [execution-history.md](execution-history.md) · SHA-256 `88994310f2f8f1d86e39f4ef5d89514ea6acee66cf51ac5284f7b8597b49f571` · veredicto final: T-15 aprobado (intento 2), T-16 aprobado (intento 2), T-17 aprobado (intento 2)
- 2026-12-03 · «Revisión de dos lentes — intento 2: Fase 3 (T-18, T-19, T-22) — tanda B2, verificación del fix1 (T-18, T-19, T-22)» → [execution-history.md](execution-history.md) · SHA-256 `bebd90684f2779641ae1cacaaf5b9a0e69887ac4cbcd856d07aaa00ff237463c` · veredicto final: T-18 aprobado (intento 2), T-19 aprobado (intento 2), T-22 aprobado (intento 2)
- 2026-12-03 · «Revisión de dos lentes — intento 1: Fase 6 (T-44) — archivo de las revisiones de una fase cerrada (T-44)» → [execution-history.md](execution-history.md) · SHA-256 `da3d6675e3efaa3b0c132e0fa838347237e52fa6083de3eea16292ccb27e4963`
- 2026-12-04 · «Revisión de dos lentes — intento 1: Fase 4 (T-25, T-27) — tanda C2 (T-25, T-27)» → [execution-history.md](execution-history.md) · SHA-256 `f24c281b64b5bc797b29ff4ef05d22b5714d5e858740d64c0c97df89595fe355`
- 2026-12-04 · «Revisión de dos lentes — intento 19: Fase 1 (T-06, T-23) — 5 Important, 20 Minor (corrección: fix24)» → [execution-history.md](execution-history.md) · SHA-256 `29ed33b6d637aaf6f706343f72e636f10c8b2e21d82c878970e3faef40b8acf2`
- 2026-12-04 · «Revisión de dos lentes — intento 21: Fase 1 (T-06) — verificación final de fix25: 0 Critical, 0 Important, 2 Minor (deuda aceptada); Fase 1 cerrada» → [execution-history.md](execution-history.md) · SHA-256 `1bcb6504a6453513207a6ec42c1faa3d17d990251f485eb56ddc6d722c30b7a5`
- 2026-12-04 · «Revisión de dos lentes — intento 21: Fase 4 (T-23) — verificación del fix25 (T-23)» → [execution-history.md](execution-history.md) · SHA-256 `4486fcbb281cfecbb77e27f9b5180595e3d40cf78405af556c5cb29e800a026d`
- 2026-12-04 · «Revisión de dos lentes — intento 1: Fase 4 (T-30) — tanda C4 (T-30)» → [execution-history.md](execution-history.md) · SHA-256 `10b0fb15630dea5b2deb1468ca2a5bb02a3583b1bb0bee81547c4d111782fdf7`
- 2026-12-04 · «Revisión de dos lentes — intento 1: Fase 4 (T-24, T-26, T-28) — tanda C1 (T-24, T-26, T-28)» → [execution-history.md](execution-history.md) · SHA-256 `1be9c5b589208d08f5826ff16ca3a06dc5e1a34c63c163aa2cf1724096493f64` · veredicto final: T-24 aprobado (intento 1), T-26 aprobado (intento 1), T-28 aprobado (intento 1)
- 2026-12-04 · «Revisión de dos lentes — intento 2: Fase 4 (T-25, T-27) — verificación del fix1 (T-25) (T-25, T-27)» → [execution-history.md](execution-history.md) · SHA-256 `23e43f8deb1970c5371ef6dee2cce72b58ed021efbd26d57180537fb7d60884d` · veredicto final: T-25 aprobado (intento 2), T-27 aprobado (intento 2)
- 2026-12-04 · «Revisión de dos lentes — intento 1: Revisión intento 1 de la tanda C3 de la Fase 4 (T-29) (T-29)» → [execution-history.md](execution-history.md) · SHA-256 `65fb644cc960708dda69276fe486e7405811af623dc5539beb9e5af111e4dc1f` · veredicto final: T-29 aprobado (intento 1)
- 2026-12-04 · «Revisión de dos lentes — intento 3: Fase 2 y Fase 6 (T-41, T-43) — verificación del fix2 (T-41, T-43)» → [execution-history.md](execution-history.md) · SHA-256 `a0bbdee6a96eb32c775fdd0221b7f6d75d822ebba72fc69070e9b975e748454b`
- 2026-12-04 · «Revisión de dos lentes — intento 2: Fase 6 (T-44) — verificación del fix1 (T-44)» → [execution-history.md](execution-history.md) · SHA-256 `1b514c527df3035d1c5d79f02b8cda3edbd08e7f861aad2c90ac946447d47cdf`
- 2026-12-04 · «Revisión de dos lentes — intento 2: Fase 4 (T-30) — verificación del fix1 (T-30)» → [execution-history.md](execution-history.md) · SHA-256 `cda045a397d5583f1ef830261670fab3f08a00712eb69eb20a50eed3faecfbe5`
- 2026-12-04 · «Revisión de dos lentes — intento 1: Fase 5 (T-31, T-34) — tanda D1 (T-31, T-34)» → [execution-history.md](execution-history.md) · SHA-256 `49111fb8a7086572499cde6bafc5530df9273f5b46fc80a2dbaf10eb91a2b799`
- 2026-12-05 · «Revisión de dos lentes — intento 1: Fase 5 (T-33, T-35) — tanda D2 (T-33, T-35)» → [execution-history.md](execution-history.md) · SHA-256 `4cc100044135f3f219ef1b90634b5ee22ca1e0e481c25da2476bc6f54a98ef26`
- 2026-12-05 · «Revisión de dos lentes — intento 2: Fase 5 (T-33, T-35) — verificación del fix1 (T-33, T-35)» → [execution-history.md](execution-history.md) · SHA-256 `ccf5baacb0e4bb5773fc8b71c883431803bc643f1b3a3fb9f441ccc1514e2525`
- 2026-12-05 · «Revisión de dos lentes — intento 1: Fase 5 (T-32) — tanda D3 (T-32)» → [execution-history.md](execution-history.md) · SHA-256 `1b5836ab2d99040804fa077a16db029c437d7490e4515e3c016d2d85a3748277`
- 2026-12-07 · «Revisión de dos lentes — intento 2: Fase 5 (T-32) — verificación del fix1 (T-32)» → [execution-history.md](execution-history.md) · SHA-256 `38794166fae3459c58a3359713e81e8054337237a0513bd636ff6e512e26072d`
- 2026-12-07 · «Revisión de dos lentes — intento 3: Fase 5 (T-32) — verificación del fix2 (T-32)» → [execution-history.md](execution-history.md) · SHA-256 `155372c29acd71fa1522e0e1769b29a50fcab6f2414edddae5450f9767985503`
- 2026-12-07 · «Revisión de dos lentes — intento 4: Fase 5 (T-32) — verificación del fix3 — ciclo 2, abierto con OK del usuario: «Fix3 acotado, respuesta del usuario 2026-12-07» (T-32)» → [execution-history.md](execution-history.md) · SHA-256 `d02e8281b5c467f306da557c0074c6b86903bd61d1360cae129d6ae54af589f0`
- 2026-12-07 · «Revisión de dos lentes — intento 5: Fase 5 (T-32) — verificación del fix4 (T-32)» → [execution-history.md](execution-history.md) · SHA-256 `5d87b0aec03a460a20e5bf1c941d3a36ccd36014a95554b682663d78983edc15`
- 2026-12-07 · «Revisión de dos lentes — intento 6: Fase 5 (T-32) — verificación del fix5 (T-32)» → [execution-history.md](execution-history.md) · SHA-256 `2ef85ffbbe8b12d79acce99681404641ebd2c110fffb972df5b565b5ad32fd0a` · veredicto final: T-32 aprobado (intento 6)
- 2026-12-07 · «Revisión de dos lentes — intento 1: Fase 6 (T-36, T-39) — cierres del roadmap y captura de SessionEnd ante un atasco (T-36, T-39)» → [execution-history.md](execution-history.md) · SHA-256 `ed064d5014ba8d0819d0e999a21aed228bcbb77e0616832ccbdcda319a30a798`
- 2026-12-07 · «Revisión de dos lentes — intento 1: Fase 6 (T-45) y Fase 1 (T-02) — renombrado por conducta, puerta general de nombres, prosa al linter y M-A en sesión real (T-02, T-45)» → [execution-history.md](execution-history.md) · SHA-256 `05ec6996b8082dd65b459b87cb97da90114e4827fbfaeec62c267fc042314de8`


## Revisión de dos lentes — intento 18: Fase 1 (T-06, T-07, T-23) — verificación dirigida del fix17: 4 Important, 13 Minor

Resultado archivado por tarea ([traza del intento 18](testing/intento18-traza.md)). T-07 sin gaps. T-06, gaps 1 y 2 corregidos y gap 5 como límite conocido. T-23, gaps 3 y 4 corregidos.

Lentes A+B+C+D sobre `e371259..ae56211`: 4 Important y 13 Minor, corregidos en fix18 (gap 5 = límite conocido; gap 13 rebatido). Cuerpo completo movido literal a [testing/intento18-traza.md](testing/intento18-traza.md) (2026-11-20, tope de lectura del ledger); superado por los intentos 19-21.

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Important | Rama con nombre de ruta | T-06 | corregido en fix18 | [traza](testing/intento18-traza.md) |
| 2 | Important | Operaciones forzadas sobre submódulos | T-06 | corregido en fix18 | [traza](testing/intento18-traza.md) |
| 3 | Important | Barrido del árbol de procesos en Windows | T-23 | corregido en fix18 | [traza](testing/intento18-traza.md) |
| 4 | Important | Pérdida de eventos en ráfaga | T-23 | corregido en fix18 | [traza](testing/intento18-traza.md) |
| 5 | Important | Envoltorios encadenados | T-06 | límite conocido | [decisión del usuario en la traza](testing/intento18-traza.md) |

## Revisión de dos lentes — intento 4: Fase 6 (T-42) — verificación del fix3 — ciclo 2, abierto con OK del usuario: «Ciclo nuevo con fix3 acotado» (T-42)

**Veredicto del plugin**: limpio

Lentes: A+B+C (Opus, con traspaso del intento 3). C añadida por el orquestador porque el gap 4 del intento 3 era de seguridad (`review-lens-select.py --base a8c1275` no la activaba); D no aplica. Diff `a8c1275..52a9f66`. Los 10 gaps del intento 3 verificados como corregidos (tests rojos en `53bc73e`, en Windows y en Linux `python:3.11-slim` sin root con umask 022; verdes en HEAD). Lente C: sin hallazgos (dos usuarios en Docker: enlace a `/etc/passwd`, FIFO, override compartido 0777, umask 022). Linux: `3876 passed` (implementer); `176 passed, 5 skipped` (Lente B); `test_npm_payload` en bookworm 3.11.2 es del entorno (la CI real con `setup-python` 3.11 da 5 passed). Resultado: 0 Critical, 0 Important, 5 Minor.

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Minor | Tests de sesión que escriben en la caché real del usuario (solo `test_roadmap_sync.py` la aísla) y la caché no se poda | T-42 | deuda aceptada (criterio de cierre del usuario, 2026-11-20) | `agent-kits/shared/test_progress_report.py:562`; `tests/test_session_context.py:87,340`; `tests/test_hook_processes.py` |
| 2 | Minor | `_preparar_dir` crea `roadmap-sync/` antes de comprobar el padre: si `custom-agents/` es un enlace o es ajeno, deja un directorio 0700 propio dentro (luego se rechaza y no se usa) | T-42 | deuda aceptada | `roadmap-sync.py` `_preparar_dir` |
| 3 | Minor | `~/.cache/custom-agents/` creado 0775 por `usage-meter` con umask 002 deja la sesión sin caché de forma permanente (aviso `sin-cache`) | T-42 | deuda aceptada | `roadmap-sync.py:357`; `usage-meter.py:1187` |
| 4 | Minor | `_escribir_cache` devuelve True aunque fallen `os.open`/`os.replace` (sin aviso `sin-cache`) | T-42 | deuda aceptada | `roadmap-sync.py:465-470` |
| 5 | Minor | El docstring de `_base_cache` dice «como el índice de Codex», pero `usage-meter.py:770` usa siempre `~/.cache` (en Windows son raíces distintas) | T-42 | deuda aceptada | `roadmap-sync.py:302-306` |

**T-42 cerrada (2026-11-27)** según el criterio del usuario: 0 Critical y 0 Important tras 4 intentos en dos ciclos (el 2.º abierto con «Ciclo nuevo con fix3 acotado»). Deuda aceptada: los 5 Minor de este intento.



## Revisión de dos lentes — intento 2: Fase 6 (T-36, T-37, T-39) — fix1 de T-39 y curación de T-37 (T-36, T-37, T-39)

**Veredicto del plugin**: limpio

Lentes: A+B+C (Opus, contexto fresco; C la lanza el orquestador: el diff crea, valida y renombra ficheros de estado bajo `.claude/`, CWE-59/367; `review-lens-select --base 35eac92` da C y D `false`). B+C sobre `35eac92..5c115bf` (fix1 de T-39); A sobre `35eac92..63fb942` con T-36, T-37 y T-39. Los commits de T-45 (`bbe11cf`, `0b3e08c`) quedan fuera. Filas 1-5 del intento 1: bien corregidas (B y C, con tests que caen al mutar). T-36: los Minor 6 y 7 del intento 1, bien corregidos. T-37: 12 candidatos con decisión (8 aprobados, 4 «pide cambios» con motivo y pregunta), ADR-030 aprobado en una segunda pasada, `pending` → 0, los 27 aprobados en el índice y `curator-gate` exit 0 en los 9 (A, sobre copias). T-39: `journal-io.py` sin cambios (plazo de 5 s), Runtimes correcto frente a `hooks/run-hook.mjs:13-33`, FLOWS ES/EN en espejo, RED antes de GREEN en los dos ciclos, `scope-check --base 35eac92` sin nada fuera de alcance. Resultado: 0 Critical, 0 Important, 4 Minor (todos corregidos).

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Minor | `replay` adoptaba en el acto el pendiente válido de un SessionEnd sano que aún publicaba (SessionStart concurrente: `/clear`, otra sesión, `drain` de OpenCode): aviso falso «de vuelta en la cola» y una posible segunda copia en la cola (B, reproducido) | T-39 | corregido (orquestador, 2026-12-07; RED e91632b, GREEN 63fb942) | `agent-kits/shared/journal.py:736-748` |
| 2 | Minor | Un pendiente con JSON válido y `schema_version` no hashable lanzaba `TypeError` en `_validar_envelope`: `status` rompía «nunca lanza» y `replay` no drenaba mientras existiera (B y C; CWE-754/20, reproducido) | T-39 | corregido (orquestador, 2026-12-07; RED e91632b, GREEN 63fb942) | `agent-kits/shared/journal.py:404,679` |
| 3 | Minor | Tras la fila 1, el criterio 2 seguía prometiendo que el siguiente SessionStart lo dice, sin la ventana de 5 s (A) | T-39 | corregido (orquestador, 2026-12-07; matiz en la Evidencia de la revisión intento 2, sin alterar el criterio aprobado) | `tasks.md` (T-39, Evidencia) |
| 4 | Minor | El ledger no tenía línea `RED:` ni Evidencia de la corrección del orquestador (`e91632b` → `63fb942`) con `tdd: true` (A) | T-39 | corregido (orquestador, 2026-12-07; en el commit de esta traza) | `tasks.md` (T-39) |

## Revisión de dos lentes — intento 2: Fase 6 (T-45) y Fase 1 (T-02) — fix1 de T-45: nombres con historia que quedaban (T-02, T-45)

**Veredicto del plugin**: gaps (T-45)

Lentes: A+B (Opus, contexto fresco; C y D no, por el mismo motivo que el intento 1). Re-evaluación de lo corregido: el fix1 de T-45 (`4d32006` RED, `16e738c` GREEN) y el ledger (`dd96550`, `cdbb203`). Filas 1-6 y 8 del intento 1 bien corregidas. `rename_only` sale puro en 58 ficheros y 3 citas explicadas; `mjs_titles_only` da 3/0. La puerta pasa 132 tests en 5,4 s con `ALLOWED_HISTORY` vacía. `scope-check --base b87ed29` sale sin nada fuera de alcance ni criterios alterados, y ningún assert se debilita. En Linux (orquestador) la puerta pasa 132, Node da 577 pass y 0 fail, y el `serie` pasa 3/3. Resultado: 0 Critical, 2 Important y 6 Minor.

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Important | Quedan 7 ficheros que nombran la auditoría que los creó, no su conducta: `tests/test_audit_{briefs,console,exports,jira,journal,knowledge,ledger}.py` (`4dabfd6`, audit-remediation; los docstrings citan R4-R17). Es la misma clase que `*review_fixes`, y `HISTORY` solo caza `plugin_?audit` (A) | T-45 | pendiente (fix2 de T-45) | `tests/test_audit_ledger.py:1`; `tests/test_test_names_by_behaviour.py:40` |
| 2 | Important | `secciones_revision` (`ledger-lint.py`) da `inicio`/`fin` sobre el texto de `sin_vallas()`, que vacía las vallas de código. La valla de la Fase 1 desplaza 180 caracteres cualquier sección posterior, y `ledger-write.py verdict` aplica esos desplazamientos al texto real: con la sección al final y sin marcador «pendiente», insertó `**Veredicto del plugin**` en mitad de la fila 8 del intento 1. Cualquier consumidor que corte el ledger con esos desplazamientos queda expuesto, `ledger-archive.py` incluido (A, con la causa reproducida por el orquestador) | T-40 | pendiente (fix2 de T-45); la fila 8 se recompone a mano en el commit de esta traza | `agent-kits/shared/ledger-lint.py:283-345`; `agent-kits/shared/ledger-write.py:207-223` |
| 3 | Minor | `test_las_cifras_que_la_revision_cazo_siguen_marcadas` nombra su origen, no su conducta (A) | T-45 | pendiente (fix2 de T-45) | `tests/test_cifras_medidas.py:278` |
| 4 | Minor | Falsos positivos de `HISTORY` con una letra y una cifra que son términos del dominio: `c1`, `o1`, `n1` (N+1), `f5`, `c99`, `f32`, `b64`, `a4`, `r2`. Latente, y existe `ALLOWED_HISTORY` (B) | T-45 | deuda aceptada (criterio de cierre del usuario, 2026-11-20) | `tests/test_test_names_by_behaviour.py:25,34,35` |
| 5 | Minor | Falsos negativos de `HISTORY`: `t_45`, `tarea_45`, `task45`, `review1`, `ronda2`, `attempt_2`, `hallazgo3`, `ca22b`. Ninguno existe hoy (B) | T-45 | deuda aceptada (criterio de cierre del usuario, 2026-11-20) | `tests/test_test_names_by_behaviour.py:24-41` |
| 6 | Minor | Las citas no resuelven igual que pytest: IDs de `[param]` en `-k`, rutas `./` o relativas a `cd`, `::test_x*`, `-k "a and b"` con palabras en tests distintos y `::Clase::test` en otro fichero. Las 5 citas reales de CONTRACTS resuelven (B) | T-45 | deuda aceptada (criterio de cierre del usuario, 2026-11-20) | `tests/test_test_names_by_behaviour.py:255-289` |
| 7 | Minor | Los contextos de subtest no se limitan a su callback, y unas opciones pasadas como identificador ocultan el callback. No se da en el repo (B) | T-45 | deuda aceptada (criterio de cierre del usuario, 2026-11-20) | `tests/test_test_names_by_behaviour.py:133-156` |
| 8 | Minor | La fila 8 del intento 1 estaba partida por el marcador del veredicto (consecuencia de la fila 2) (A) | T-45 | corregido (orquestador, 2026-12-07; en el commit de esta traza) | `tasks.md` (intento 1, fila 8) |
