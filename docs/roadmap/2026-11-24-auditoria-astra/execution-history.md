# Historial de ejecución — auditoria-astra

## Archivado 2026-12-08 — Revisión de dos lentes — intento 1: Fase 0 (T-12) — tests desacoplados de los ledgers reales (T-12) (bytes sin cambios)

SHA-256 del bloque: `5b6a9b6a81c3b7e4e050a20be086ba856c9d508b376cdeeb86492fad0e37c726`.

## Revisión de dos lentes — intento 1: Fase 0 (T-12) — tests desacoplados de los ledgers reales (T-12)

**Veredicto del plugin**: gaps (T-12)

Lentes: A+B (Opus, contexto fresco) sobre `b22dcba..f237f85` y la parte de estado de `9c9aad8`. C y D no aplican: el diff es de tests y fixtures, sin código de producción. Verificación en Linux (réplica de CI, orquestador): `15081 passed`, `1 failed`. Las 11 copias tienen el mismo blob que sus originales; las aserciones no cambian y caen 5 `skip`. C1-C4 ✓, C5 ✗. Resultado: 0 Critical, 4 Important, 4 Minor.

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Important | C5 no se cumple: `test_cifras_medidas` (en la lista blanca solo por un ledger «doc») mide las cifras `base_*` sobre el corpus vivo vía `changelog-sync`. Con las 72 carpetas renombradas caen 48 tests suyos y 70 de `test_roadmap_index`; la Evidencia decía «ninguno por el roadmap» (A, sonda) | T-12 | corregido en fix1 (`eb8fdaf`/`c1077a4`; verificado en el intento 2) | `tests/test_cifras_medidas.py:103`; `tests/test_no_real_ledger_coupling.py:52-53` |
| 2 | Important | La línea de autorización seguía diciendo «Ninguna todavía: el plan está en `borrador`» tras el OK de `9c9aad8`, y no registraba que T-12 se implementó antes del OK (A) | T-12 | corregido (orquestador, 2026-12-08; en el commit de esta traza) | `tasks.md` (Autorización) |
| 3 | Important | La exención por temporal se aplica a toda la línea, comentarios incluidos. No caza `shutil.copy(ROOT/"docs/roadmap/<slug>/tasks.md", tmp_path/…)`, `copytree`, `write_text(…read_text())`, `cpSync(…, tmpdir())` en `.mjs`, ni una lectura real con `# tmp` detrás (B) | T-12 | corregido en fix1 (`eb8fdaf`/`c1077a4`; verificado en el intento 2) | `tests/test_no_real_ledger_coupling.py:155-159,174` |
| 4 | Important | CI rojo en Linux: `tests/test_project_extensions_skill.py::test_ninguna_pieza_cita_ya_plugin_dev` no excluye `tests/fixtures/ledger-copies/`, que son historia (orquestador) | T-12 | corregido en fix1 (`eb8fdaf`/`c1077a4`; verificado en el intento 2) | `tests/test_project_extensions_skill.py:175` |
| 5 | Minor | `evals/test_evals.py` no entra en el recorrido de la guardia aunque CI lo ejecuta; en los `.mjs` solo se detectan slugs, no la raíz `docs/roadmap` (B) | T-12 | corregido en fix1 (`eb8fdaf`/`c1077a4`; verificado en el intento 2) | `tests/test_no_real_ledger_coupling.py:169-182` |
| 6 | Minor | La raíz del corpus solo se reconoce en algunas formas: no caza `ROOT.glob("docs/roadmap/*")`, `joinpath`, `ROOT_DIR`, `Path("docs/roadmap")` relativo ni `--root=docs/roadmap` (B) | T-12 | deuda aceptada (criterio de cierre del usuario, 2026-11-20) | `tests/test_no_real_ledger_coupling.py:31-33,117-137` |
| 7 | Minor | La lista blanca es por (fichero, clave), no por línea: una lectura nueva en un fichero ya permitido no falla (B) | T-12 | deuda aceptada (criterio de cierre del usuario, 2026-11-20) | `tests/test_no_real_ledger_coupling.py:209` |
| 8 | Minor | Las pruebas de registro de iniciativas cerradas (`test_dev_cycle_dataset_is_closed_as_superseded_with_a_pointer`, `test_deuda_de_recover_registrada_en_su_ledger`, `test_ledger_records_verification`…) leen una copia fija y ya no pueden fallar (A y B, fuera de lente) | T-12 | deuda aceptada (criterio de cierre del usuario, 2026-11-20); consecuencia aceptada del desacoplamiento (registros cerrados) | `tests/fixtures/ledger-copies/README.md` |


## Archivado 2026-12-08 — Revisión de dos lentes — intento 1: Fase 1 (T-01) — qa-gate: recuentos desde results[] y flaky por identidad completa (T-01) (bytes sin cambios)

SHA-256 del bloque: `add81f8fa5e1d6ef8418df6f6073a5405f73a8e32a52ce2058eba322515ef137`.

## Revisión de dos lentes — intento 1: Fase 1 (T-01) — qa-gate: recuentos desde results[] y flaky por identidad completa (T-01)

**Veredicto del plugin**: gaps (T-01)

Lentes: A+B (Opus, contexto fresco, en un solo agente por el límite de dos en paralelo) sobre `364eae7` y `e84d9e8`. C y D no aplican: es un script de veredicto local, sin red ni datos de usuario. C1-C5 ✓: `tests/test_qa_gate.py` da 18 passed y `scope-check` no deja nada fuera de alcance; los casos históricos 8 y 9 se ajustan por C1 sin relajar ninguna puerta. Resultado: 0 Critical, 1 Important, 3 Minor (todos al fix1).

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Important | `outcome_playwright` cuenta un `skipped` no final como fallo cuando `expectedStatus` ≠ `skipped`. Playwright (`computeTestCaseOutcome`) lo ignora. En modo serial con reintentos (A=[failed,passed], B=[skipped,passed]), Playwright emite `flaky 1` y el gate calcula 2: «stats incoherente» y NO-VERDE sin salida, aunque los flaky estén justificados (B) | T-01 | corregido en fix1 (`86e0ca1`/`88c6ab3`; verificado en el intento 2) | `agent-kits/qa/qa-gate.py:80` |
| 2 | Minor | El prompt del agente (`agents/qa.md:89`) sigue diciendo que la clave de `flaky-justify.json` es el título y que el verde es «0 failed, 0 flaky sin justificar», sin la coherencia de `stats`; contradice la conducta y `docs/agents/qa.md` (A) | T-01 | corregido en fix1 (`86e0ca1`/`88c6ab3`; verificado en el intento 2); `agents/qa.md` entra en `Archivos` y se regenera interop | `agents/qa.md:89` |
| 3 | Minor | C2 pide rechazar `stats` ausente; el gate solo avisa «ausente» y da VERDE (A) | T-01 | corregido en fix1 (`86e0ca1`/`88c6ab3`; verificado en el intento 2): se rechaza (falla cerrado, como pide C2; el reporter JSON de Playwright siempre lo emite) | `agent-kits/qa/qa-gate.py:213-214` |
| 4 | Minor | Con `--repeat-each`, dos ejecuciones comparten identidad y una justificación sale ambigua frente a sí misma: NO-VERDE (falla cerrado) (B) | T-01 | corregido en fix1 (`86e0ca1`/`88c6ab3`; verificado en el intento 2) | `agent-kits/qa/qa-gate.py:99,136` |


## Archivado 2026-12-08 — Revisión de dos lentes — intento 2: Fase 0 (T-12) — verificación del fix1 (T-12) (bytes sin cambios)

SHA-256 del bloque: `d153658947c662334e2bf78c149c627090ad4f752adc41f03c8225307cd6bea4`.

## Revisión de dos lentes — intento 2: Fase 0 (T-12) — verificación del fix1 (T-12)

**Veredicto del plugin**: gaps (T-12)

Lentes: A+B (Opus, contexto fresco, en un solo agente) sobre el fix1 (`eb8fdaf`, `c1077a4`, `15b5f62`). Filas 1, 3, 4 y 5 del intento 1 ✓:
- C5 rehecho con 72 carpetas renombradas y el plan en `aprobada`: `test_cifras_medidas` da 0 rojos y fuera de la lista blanca solo caen los 7 que ya fallan en el control sin `.git`;
- los 17 rojos de «testing/» cumplen C5 tal como está escrito: están en la lista blanca con la categoría que lo declara.

`scope-check` sale sin nada fuera de alcance ni criterios alterados. La Lente A no encuentra gaps. Resultado: 0 Critical, 1 Important (B), 0 Minor.

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Important | El fix1 abre un falso negativo que el intento 1 sí cazaba. `_variables_temporales` junta las asignaciones de todos los ámbitos del fichero e ignora parámetros, `for`, `with` y `AnnAssign`: con un `root = tmp_path / "r"` en un test, cualquier `root` del fichero cuenta como temporal, incluido `def _leer(root)` llamado con `ROOT`. En `.mjs` pasa lo mismo con `const dir = mkdtempSync(…)`. Hay 102 ficheros expuestos (B, reproducido contra `f237f85`) | T-12 | corregido en fix2 (`3338c3b`/`21adfef`; verificado en el intento 3) | `tests/test_no_real_ledger_coupling.py:143-157,281-288` |


## Archivado 2026-12-08 — Revisión de dos lentes — intento 1: Fase 1 (T-14) — registro estructurado de revisión y lector único (T-14) (bytes sin cambios)

SHA-256 del bloque: `76344a8942d9d2154d106f161f6d29d8ea57bebdda1c8afbd5efcc7bff2fc67f`.

## Revisión de dos lentes — intento 1: Fase 1 (T-14) — registro estructurado de revisión y lector único (T-14)

**Veredicto del plugin**: gaps (T-14)

Lentes: A+B (Opus, contexto fresco, en un solo agente) sobre `5953e4b`, `2d71087` y `79b58bf`. C y D no aplican: son herramientas locales del ledger, sin red ni datos de usuario; B midió el rendimiento. C1-C6 ✓ en tests. La migración en seco da 0 aprobaciones recuperadas en 614 tareas. La copia de `jira-flow` es literal. «Indeterminada» nunca aprueba en writer, brief ni Jira. En 833 tareas de 89 ledgers ninguna gana Done (217 lo pierden por el endurecimiento declarado). El lector tarda ≤ 0,06 s en ledgers reales y 6 `record` simultáneos dejan una sola región. Resultado: 0 Critical, 3 Important, 3 Minor.

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Important | `_leer_registro` busca la valla `revision-registro` en el texto original de la sección: un ejemplo de registro citado dentro de otra valla (```` ```` ```` o `~~~`) se toma por el real y aprueba una tarea con un Important `pendiente` (`decision_revision` → `limpia`; Jira da Done con y sin kit) (B, reproducido) | T-14 | corregido en fix1 (`aabf68a`/`e43443a`; verificado en el intento 2) | `agent-kits/shared/ledger-lint.py:886-893` (y la copia de `jira-flow.py`) |
| 2 | Important | `ledger-archive --fases-cerradas` escribe «veredicto final: aprobado» con el criterio antiguo (`veredicto_ultima_revision`): una tarea `indeterminada` pasa a `limpia` (fuente archivo) tras archivar. Es un escritor de decisiones fuera del lector único (rompe C4 y C5) (B, reproducido) | T-14 | corregido en fix1 (`aabf68a`/`e43443a`; verificado en el intento 2) | `agent-kits/shared/ledger-archive.py:270-286` |
| 3 | Important | `validar_registro` acepta en silencio un registro cuyo `alcance` no coincide con las tareas de la cabecera de su sección: un registro de T-01 en la sección de T-02 supera un Important pendiente (B, fuera de lente, reproducido; el orquestador lo gradúa Important porque falla abierto en la puerta de aprobación) | T-14 | corregido en fix1 (`aabf68a`/`e43443a`; verificado en el intento 2) | `agent-kits/shared/ledger-lint.py:826-851` |
| 4 | Minor | `grado_de_celda` toma siempre el paréntesis como el grado anterior: «Minor (reclasificado a Important)» no bloquea y desactiva el aviso de recuento (B) | T-14 | corregido en fix1 (`aabf68a`/`e43443a`; verificado en el intento 2) | `agent-kits/shared/ledger-lint.py:751,763-780` |
| 5 | Minor | El recuento en palabras deja pasar «an Important», «a Critical», «trece Important» e «Important: dos» (B) | T-14 | corregido en fix1 (`aabf68a`/`e43443a`; verificado en el intento 2) | `agent-kits/shared/ledger-lint.py:752-761` |
| 6 | Minor | El contrato del registro no sirve a T-02 para exigir «C/D si `review-lens-select` las marcó»: C y D se declaran `no-aplica` sin la selección ni el rango del diff, con claves v1 cerradas (A) | T-14 | corregido en fix1 (`aabf68a`/`e43443a`; verificado en el intento 2) | `agent-kits/shared/ledger-lint.py:826-851` |


## Archivado 2026-12-08 — Revisión de dos lentes — intento 1: Fase 1 (T-02) — verdict limpio con evidencia de las lentes y Cerrada vigente (T-02) (bytes sin cambios)

SHA-256 del bloque: `7efe9ed1e3bc40fe8f45f29712188fb2429f549035fe6a26c77b8f99f539d2b3`.

## Revisión de dos lentes — intento 1: Fase 1 (T-02) — verdict limpio con evidencia de las lentes y Cerrada vigente (T-02)

**Veredicto del plugin**: gaps (T-02)

Lentes: A+B (Opus, contexto fresco, en un solo agente) sobre `5056a78`, `948898a` y `f1f5e3d`. A ✓ en C1-C5: `verdict limpio` exige el registro y las lentes que tocan; la regla tiene una sola fuente (§6) con un puntero en `classic-flow`; FLOWS y TOKEN-EFFICIENCY ES/EN están al día (17.431, medido); interop da 84 al día; `scope-check` no deja nada fuera de alcance y la Verificación da 220 passed. B comprobó sin defecto: un registro de otro intento da `invalid_record`; `handoff` y `--new-cycle-ok` no cierran; `Cerrada` se retira al reabrir. Resultado: 0 Critical, 1 Important, 2 Minor.

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Important | `reconcile` cierra una tarea sin registro de lentes: lee una decisión `limpia` de una traza solo en prosa (fuente `prosa`) y escribe `completado` y `Cerrada`. Es la salida obvia cuando `verdict` responde `review_record_missing`, y un test fija esa conducta (B, sondas 1 y 2) | T-02 | corregido en fix1 (`f0a2ede`/`67dd46d`; verificado en el intento 2): cerrar exige fuente `registro` o `archivo`; las tareas legadas ya `completado` no cambian | `agent-kits/shared/ledger-write.py:303-306`; `agent-kits/shared/test_ledger_write_transitions.py:1224-1229` |
| 2 | Minor | `state --state completado` cierra con solo las casillas aunque haya una revisión abierta sin registro; está documentado como corrección explícita, pero no remite a la regla de §6 (B) | T-02 | corregido en fix1 (`f0a2ede`/`67dd46d`; verificado en el intento 2) | `agent-kits/shared/ledger-write.py:411-412,666-667`; `agent-kits/shared/ledger-write.md:16-19` |
| 3 | Minor | Repetir `verdict limpio` sobre una sección anterior a T-02 que ya tiene `**Veredicto del plugin**: limpio` devuelve `review_record_missing` en lugar de exit 0 idempotente (`ledger-write.md:98`) (B) | T-02 | corregido en fix1 (`f0a2ede`/`67dd46d`; verificado en el intento 2) | `agent-kits/shared/ledger-write.py:262-267` |


## Archivado 2026-12-08 — Revisión de dos lentes — intento 1: Fase 3 (T-03) — instalador: escritura atómica sin pérdida de datos y desinstalación de OpenCode (T-03) (bytes sin cambios)

SHA-256 del bloque: `fd48880c563c4c959f3a129c8521effa270ee53c23288c5107b1cc6435a2f329`.

## Revisión de dos lentes — intento 1: Fase 3 (T-03) — instalador: escritura atómica sin pérdida de datos y desinstalación de OpenCode (T-03)

**Veredicto del plugin**: gaps (T-03)

Lentes: A+B+C (Opus, contexto fresco, en un solo agente) sobre `38c53f7`, `7a41c04` y `e0fe2e4`. C se lanza porque el instalador escribe en el HOME y en los proyectos del usuario.
- **Lente A:** C1-C5 ✓; INSTALL e INTEROP ES/EN al día.
- **Lente C, sin hallazgos:** el temporal creado con `wx` no sigue un enlace plantado y `rename` no escribe a través de un enlace (CWE-59/367); el nombre es `pid` + `randomUUID` (CWE-377); el temporal nace 0600 y se publica con el modo del original (CWE-732); el diff no añade superficie de path traversal (CWE-22).
- **Clave `plugins` de OpenCode:** se contrastó con el esquema y la documentación oficiales (https://opencode.ai/config.json, https://opencode.ai/docs/plugins/): es la correcta, y `plugin` está obsoleta.

Resultado: 0 Critical, 0 Important, 4 Minor.

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Minor | Al actualizar desde un instalador anterior a T-03, `listaCreada` queda en false y desinstalar deja `"plugins": []` aunque esa lista la creó el instalador: es el camino de todos los usuarios actuales (B, sonda) | T-03 | corregido en fix1 (`67e6c03`/`590e084`; verificado en el intento 2) | `install/install.mjs:2415,2819` |
| 2 | Minor | Ante un conflicto en `uninstall`, el aviso dice «vuelve a ejecutar uninstall», pero el manifiesto se borra justo después: repetir el comando ya no puede quitar `enabledPlugins` ni la clave TOML (Claude y Codex) (B, leído) | T-03 | corregido en fix1 (`67e6c03`/`590e084`; verificado en el intento 2) | `install/install.mjs:2754,2831-2840` |
| 3 | Minor | En win32, un original de solo lectura da EPERM en el rename y el error lo achaca a «otro proceso lo tiene abierto», cuando la causa es el atributo de solo lectura (B, sonda) | T-03 | corregido en fix1 (`67e6c03`/`590e084`; verificado en el intento 2) | `install/install.mjs:272` |
| 4 | Minor | La decisión sobre la clave `plugins` (fichero de un tercero) se cerró sin citar su documentación, como exige la Nota de T-03 (A) | T-03 | corregido en fix1 (`67e6c03`/`590e084`; verificado en el intento 2): se añade la cita de arriba a la Evidencia | `tasks.md` (T-03, Decisiones) |

Observación del revisor fuera de lente, anterior a T-03 y sin verificar porque requiere un OpenCode real: OpenCode también descubre solo los directorios de `.opencode/plugins/` y `~/.config/opencode/plugins/`, así que el adaptador declarado además en `plugins` podría cargarse dos veces. Queda como pregunta al usuario.


## Archivado 2026-12-08 — Revisión de dos lentes — intento 1: Fase 3 (T-13) — journal: el texto de los turnos no se persiste (T-13) (bytes sin cambios)

SHA-256 del bloque: `9ad3667f823d5e3bcab3b51faa5ebf51167c4cf2792830c60e41ea9f2527030e`.

## Revisión de dos lentes — intento 1: Fase 3 (T-13) — journal: el texto de los turnos no se persiste (T-13)

**Veredicto del plugin**: gaps (T-13)

Lentes: A+B+C (Opus, contexto fresco, en un solo agente) sobre `61fc820`, `59fd287` y `c43ff1d`. C se lanza porque la tarea es de privacidad.
- **Lente A:** C1-C5 ✓ (con los gaps de C), docs ES/EN al día, ADR-010 como propuesta, `scope-check` sin nada fuera de alcance.
- **Lente B, sin defectos de corrección:** `captura_hasta` usa la última aparición; la retirada va bajo cerrojo y conserva lo llegado después; un fallo de retirada no duplica; las ids heredadas son deterministas.
- **Lente C:** un registro nuevo solo lleva `ts`, `id` aleatorio, las frases con marcador ya redactadas y `transcript`; ningún texto llega a los pendientes, a la cuarentena, a stderr ni a los avisos; la IA recibe solo lo extraído, por stdin.
- **`unsafe_state` de `ledger-write state`:** reproducido. Es la conducta correcta ante otro escritor ajeno al cerrojo (la sincronización de OneDrive); basta con reintentar. No es un defecto de T-02.

Resultado: 0 Critical, 1 Important, 2 Minor.

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Important | El `id` de una línea heredada es `sha256(línea)[:16]` sin sal; la línea lleva `ts` y el texto del turno, y ese id pasa a `captura_hasta` en el frontmatter de la entrada del journal. Un turno corto o previsible se recupera por diccionario × segundos del día en menos de 1 s (C, sonda `probe_hash.py`; CWE-759) | T-13 | corregido en fix1 (`28f287a`/`e5f4298`; verificado en el intento 2) | `agent-kits/shared/journal-prompt.py:350-363`; `agent-kits/shared/journal.py:1671,1747` |
| 2 | Minor | Con `sesion.journal: false`, los logs heredados conservan el texto para siempre: `recover` y `replay` salen antes de convertir, y `capture` sale antes de purgar; las docs dicen que «se convierten al arrancar» (C, sonda `probe_optout.py`; CWE-359) | T-13 | corregido en fix1 (`28f287a`/`e5f4298`; verificado en el intento 2) | `agent-kits/shared/journal.py:625,1092`; `agent-kits/shared/journal-prompt.py:385,400` |
| 3 | Minor | El ledger dice que ninguno de los ficheros tocados tiene tests `serie`, pero `test_redact.py:57,629` los tiene: en serie pasan 8, así que la evidencia es inexacta (A) | T-13 | corregido en fix1 (`28f287a`/`e5f4298`; verificado en el intento 2) | `tasks.md` (T-13, Evidencia) |


## Archivado 2026-12-08 — Revisión de dos lentes — intento 1: Fase 4 (T-05) — knowledge-sync y outbox: identidad única por publicación (T-05) (bytes sin cambios)

SHA-256 del bloque: `f149ee7b0936ceabc2ca96f1a050dd0c61a443155667a1fe2e3b8b410ca7f8a3`.

## Revisión de dos lentes — intento 1: Fase 4 (T-05) — knowledge-sync y outbox: identidad única por publicación (T-05)

**Veredicto del plugin**: gaps (T-05)

Lentes: A+B (Opus, contexto fresco, en un solo agente) sobre `f67f5d0` y `133fdfd`. A: C1, C2 y C4 ✓; C3 ✓ en el camino principal. B, sin defecto en:
- la exclusividad de la publicación (`os.link`, y `os.rename` en Windows, con FS sin enlaces simulado);
- la limpieza de temporales;
- la idempotencia y `ClaveOcupada`;
- los sobres huérfanos, que recoge el drenaje siguiente;
- el camino `with_io` del journal;
- la prueba de dos procesos (15/15 en Windows; en Linux, según el orquestador, 138 passed tres veces seguidas).

Resultado: 0 Critical, 1 Important, 4 Minor.

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Important | La corrida B sale con código 0 y el recibo de su lote aunque sus `ops` nunca se aplicaron. El drenaje de una corrida concurrente A reclama el lote de B y replanifica con la instantánea de A, no con las `ops` del sobre, así que una entrada queda sin publicar con éxito declarado. Antes de T-05, B salía con 1 en ese cruce (B, sonda P1) | T-05 | corregido en fix1 (`2023609`/`0d5a7c5`; verificado en el intento 2) | `skills/knowledge-services/scripts/knowledge-sync.py:180-206,589-605` |
| 2 | Minor | Tras esperar 10 s, B achaca el fallo a «otra corrida mantiene el cerrojo» cuando el lote está reencolado con backoff (o `.claim.lock` no es usable). No se pierden datos (B, sonda P2) | T-05 | corregido en fix1 (`2023609`/`0d5a7c5`; verificado en el intento 2) | `skills/knowledge-services/scripts/knowledge-sync.py:235-249,606-609` |
| 3 | Minor | En un FS POSIX sin enlaces duros (vfat, exFAT, algunos FUSE), `crear` lanza `_SinCreacionExclusiva` y toda corrida sale con 1, cuando antes publicaba. El docstring lo documenta y `SKILL.md` no. Tampoco está verificado el errno de `os.link` en SMB (B, sonda P3) | T-05 | corregido en fix1 (`2023609`/`0d5a7c5`; verificado en el intento 2) | `agent-kits/shared/outbox.py:424-425,485-498` |
| 4 | Minor | El test modificado ya no caza lo mismo: antes cubría la limpieza del temporal de `_escribir_atomico`, que sigue en uso (manifiestos, `.causa.json`, sidecars), y ahora solo la de `_publicar_sin_pisar`. Un mutante sin esa limpieza pasa la suite (A) | T-05 | corregido en fix1 (`2023609`/`0d5a7c5`; verificado en el intento 2) | `agent-kits/shared/test_outbox.py:281-299` |
| 5 | Minor | Ramas nuevas sin test, contra la constitución §1 (TDD): reintento con clave nueva y propagación tras 3 intentos, salida 0 cuando otra corrida completó el lote, dead-letter de un sobre ilegible o de otro backend, y agotar la espera de 10 s (A) | T-05 | corregido en fix1 (`2023609`/`0d5a7c5`; verificado en el intento 2) | `skills/knowledge-services/scripts/knowledge-sync.py:219-229,589-613` |


## Archivado 2026-12-08 — Revisión de dos lentes — intento 1: Fase 4 (T-09) — hooks: validación de grupos en el linter y lanzador con Python no ejecutable (T-09) (bytes sin cambios)

SHA-256 del bloque: `55cb4224e3cee592c007c31695397216ad41f40ec417d1c30956145ccfcc4458`.

## Revisión de dos lentes — intento 1: Fase 4 (T-09) — hooks: validación de grupos en el linter y lanzador con Python no ejecutable (T-09)

**Veredicto del plugin**: gaps (T-09)

Lentes: A+B+C (Opus, contexto fresco, en un solo agente) sobre `efcd1a5` y `aba3f80`. C se lanza porque el lanzador decide qué binario ejecutar.

- **Lente A:** C1-C3 ✓ en Windows (POSIX, en Linux). El linter no da falsos positivos sobre el `hooks.json` real. Los tests modificados siguen cazando lo mismo.
- **Lente B:** sin defectos de corrección en lo principal:
  - la búsqueda perezosa se detiene en el primer candidato válido;
  - el reintento cubre tanto el `error` como la excepción;
  - stdin se alimenta solo tras arrancar, sin pérdida;
  - `CUSTOM_AGENTS_PYTHON` es el único candidato;
  - el exit es siempre 0;
  - el plazo del guard es absoluto;
  - el linter cubre los 6 casos.
- **Lente C:** sin hallazgos. Las entradas relativas del PATH siguen excluidas y saltar a otra entrada solo ocurre si la anterior no arranca, como `execvp`.

Resultado: 0 Critical, 0 Important, 4 Minor (más uno de la misma clase, anotado como deuda por el implementer).

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Minor | Ningún test distingue el filtro de `startable()`: con `existsSync` en su lugar los dos tests siguen en verde, porque el reintento tapa el directorio y el fichero sin `x` (A, mutación) | T-09 | corregido en fix1 (`a346616`/`7bb4d94`; verificado en el intento 2; la fila 3 abre los gaps 1 y 2 del intento 2) | `tests/hook-runtime.test.mjs:414-460` |
| 2 | Minor | La documentación ES/EN dice «con permiso de ejecución» y en Windows no se comprueba; tampoco menciona el respaldo de `py.exe` (A) | T-09 | corregido en fix1 (`a346616`/`7bb4d94`; verificado en el intento 2; la fila 3 abre los gaps 1 y 2 del intento 2) | `docs/observability.md:19-23`; `hooks/run-hook.mjs:268` |
| 3 | Minor | Un `python.exe` de un venv obsoleto (con el `home` de `pyvenv.cfg` borrado) arranca y sale con 103: no se reintenta y eclipsa al intérprete válido que viene después. Ya pasaba antes y contradice la doc (B, sonda `stalevenv.mjs`) | T-09 | corregido en fix1 (`a346616`/`7bb4d94`; verificado en el intento 2; la fila 3 abre los gaps 1 y 2 del intento 2) | `hooks/run-hook.mjs:585-586` |
| 4 | Minor | Para los hooks que no son el guard, el temporizador del hijo empieza de cero en cada intento: los fallidos no se descuentan de `childBudgetMs` (unos 50-60 ms por candidato roto en Windows) (B) | T-09 | corregido en fix1 (`a346616`/`7bb4d94`; verificado en el intento 2; la fila 3 abre los gaps 1 y 2 del intento 2) | `hooks/run-hook.mjs:540-544` |
| 5 | Minor | `doctor.py` lanza `TypeError` con `hooks: null`, la misma clase que el hallazgo 19; anotado como deuda por el implementer y fuera de su `Archivos` (A y B) | T-09 | corregido en fix1 (`a346616`/`7bb4d94`; verificado en el intento 2; la fila 3 abre los gaps 1 y 2 del intento 2) | `agent-kits/shared/doctor.py:375,2695` |


## Archivado 2026-12-08 — Revisión de dos lentes — intento 1: Fase 4 (T-04) — jira-sync: idempotencia de la creación tras un timeout (T-04) (bytes sin cambios)

SHA-256 del bloque: `15ab06c348f7177a5d9d8ac886a7c2ac5eeedc850b95be6024491b20d5589fb4`.

## Revisión de dos lentes — intento 1: Fase 4 (T-04) — jira-sync: idempotencia de la creación tras un timeout (T-04)

**Veredicto del plugin**: gaps (T-04)

Lentes: A+B (Opus, contexto fresco, en un solo agente) sobre `787be81`, `406d7e7` y `ccc3a77`. Sin red. A da ✓ a C1-C4, a interop y a las puertas de tokens; `plan`/`confirmar` no cambian y la copia literal del lector sigue intacta. Resultado: 0 Critical, 2 Important, 7 Minor.

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Important | El `summary` que se envía a Jira y el `resumen` que se guarda en el estado no pasan por `redact.py` (constitución §4); un token en el título de la tarea viaja en claro (A, sonda) | T-04 | corregido en fix1 (`158e5c3`/`5d002d3`; verificado en el intento 2) | `skills/jira-sync/scripts/jira-flow.py:1873-1881`; `docs/CONSTITUTION.md:34` |
| 2 | Important | Lectura-modificación-escritura del manifiesto sin cerrojo: dos `alta` en paralelo pierden una intención (8 de 10 ejecuciones), y luego `alta-confirmar` sale con 2 y `alta` devuelve `crear`, con un issue duplicado (B, sonda `probe2.py`) | T-04 | corregido en fix1 (`158e5c3`/`5d002d3`; verificado en el intento 2) | `skills/jira-sync/scripts/jira-flow.py:1768-1813` |
| 3 | Minor | La op pide pasar solo las «claves cuyo resumen casa», cuando la decisión es que manda la label; si el issue se renombra en Jira, el agente lo descarta y duplica (A) | T-04 | corregido en fix1 (`158e5c3`/`5d002d3`; verificado en el intento 2) | `skills/jira-sync/scripts/jira-flow.py:1846`; `create-and-writeback.md:17` |
| 4 | Minor | Se acepta `--sin-coincidencias` justo tras un timeout, aunque la búsqueda de Jira puede tardar en indexar; la referencia no lo advierte (B, no verificable sin red) | T-04 | corregido en fix1 (`158e5c3`/`5d002d3`; verificado en el intento 2) | `create-and-writeback.md:17` |
| 5 | Minor | `plan` lee un estado corrupto como `{}` y lo reescribe sin escritura atómica, borrando intenciones e `issueKey` (defecto previo, adyacente) (B) | T-04 | corregido en fix1 (`158e5c3`/`5d002d3`; verificado en el intento 2) | `skills/jira-sync/scripts/jira-flow.py:1386-1397` |
| 6 | Minor | La `etiqueta` guardada entra sin validar en la JQL y en las labels (solo con el manifiesto editado a mano) (B) | T-04 | corregido en fix1 (`158e5c3`/`5d002d3`; verificado en el intento 2) | `skills/jira-sync/scripts/jira-flow.py:1838,1842` |
| 7 | Minor | `fase-1` y `fase-01` son unidades distintas para la misma fase: dos labels y dos issues (B) | T-04 | corregido en fix1 (`158e5c3`/`5d002d3`; verificado en el intento 2) | `skills/jira-sync/scripts/jira-flow.py:1725` |
| 8 | Minor | Si el issue se borró en Jira, no hay salida: `existe` no tiene rama de «no existe» y `--sin-coincidencias` se rechaza (B) | T-04 | corregido en fix1 (`158e5c3`/`5d002d3`; verificado en el intento 2) | `skills/jira-sync/scripts/jira-flow.py:1829-1832` |
| 9 | Minor | Nota del revisor: lanzó por error la suite completa con `-n 2` y paró su propio proceso a los 3 minutos; no dejó cambios (sin defecto del código) | T-04 | sin acción | — |


## Archivado 2026-12-08 — Revisión de dos lentes — intento 2: Fase 4 (T-09) — verificación del fix1 (T-09) (bytes sin cambios)

SHA-256 del bloque: `4be53b1c56d6bc5cc806b450f8a2afa19044e46030f09f1d05025460fc7e805e`.

## Revisión de dos lentes — intento 2: Fase 4 (T-09) — verificación del fix1 (T-09)

**Veredicto del plugin**: gaps (T-09)

Lentes: A+B+C (Opus, contexto fresco, en un solo agente) sobre el fix1 (`a346616`, `7bb4d94`, `272d536`). Filas 1, 2 y 5 del intento 1 ✓:
- el test del filtro `startable()` cae con la mutación;
- la documentación ES/EN dice lo que hace el lanzador;
- `doctor.py` sigue el criterio del linter.

Las filas 3 y 4 abren gaps. Los venv de uv (normal y `--relocatable`) siguen siendo candidatos. Resultado: 0 Critical, 2 Important, 1 Minor.

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Important | Un venv válido cuyo `home` es una carpeta de App Execution Alias (Python de Microsoft Store, `%LOCALAPPDATA%\Microsoft\WindowsApps\PythonSoftwareFoundation.Python.3.X_…`) se descarta como obsoleto: `statSync` da `EACCES` sobre los alias y el `catch` lo toma por «no hay intérprete». A esos usuarios no les queda ninguna vía, y la guardia del implementer deniega hasta un `Read` (`interpreter-missing`). Es una regresión respecto a `aba3f80` (B, sondas `aliashome.mjs` y `aliasguard.mjs`) | T-09 | corregido en fix2 (`62938f3`/`ea4db1c`; verificado en el intento 3) | `hooks/run-hook.mjs:270,289` |
| 2 | Important | La regex de `home` tarda un tiempo cuadrático y corre síncrona antes de que pueda dispararse ningún temporizador. Un `pyvenv.cfg` de 64 KiB bloquea unos 13 s por candidato y la guardia responde después del timeout del anfitrión (10 s), que deja pasar la escritura (ADR-023). El rol protegido puede escribir `.venv/pyvenv.cfg`. Un `home` UNC inalcanzable bloquearía igual con el `statSync` síncrono (C, sondas `redos.mjs` y `redosguard.mjs`: 29,8 s hasta el `deny`; CWE-1333 → CWE-636) | T-09 | corregido en fix2 (`62938f3`/`ea4db1c`; verificado en el intento 3) | `hooks/run-hook.mjs:283,286` |
| 3 | Minor | El control del plazo solo actúa desde el segundo intento (`tried &&`): con el plazo ya agotado, el primer candidato se lanza igual y muere al instante, y el mensaje dice «timed out» en lugar de «could not start before its deadline» (B) | T-09 | corregido en fix2 (`62938f3`/`ea4db1c`; verificado en el intento 3) | `hooks/run-hook.mjs:511` |


## Archivado 2026-12-08 — Revisión de dos lentes — intento 1: Fase 4 (T-11) — usage-meter: atribución de tokens por sesión en tareas simultáneas (T-11) (bytes sin cambios)

SHA-256 del bloque: `9323489237c67728b7b219c82ee671bd5b2307872caa722b8d8e3b0a6e49c243`.

## Revisión de dos lentes — intento 1: Fase 4 (T-11) — usage-meter: atribución de tokens por sesión en tareas simultáneas (T-11)

**Veredicto del plugin**: gaps (T-11)

Lentes: A+B+C (Opus, contexto fresco, en un solo agente) sobre `fa0f942`, `9b94fd0` y `3aa8534`, con transcripts sintéticos.
- **Lente A:** C1-C4 ✓, con un test por runtime; E7 y observability ES/EN al día.
- **Lente B:** sin defecto en claves que son prefijo de otra, transcripts truncados, re-close ni coste (como mucho 256 KiB por fichero, con prefiltro).
- **Lente C, sin hallazgos:** solo extrae la marca y la ruta relativa del propio `start`; no persiste ni imprime texto del usuario; la identidad solo va a `.claude/usage-state.json`, que está ignorado.

Resultado: 0 Critical, 2 Important, 5 Minor.

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Important | Cuando el dueño de la ventana es la sesión principal, cuenta toda su carpeta como `completa` sin comprobar subagentes solapados. El orquestador que lanza `start` y despacha dos implementers en paralelo mide los tokens de los dos (10210 en lugar de unos 210), sin aviso: es el hallazgo 9. Sin dueño, ese mismo caso sí da `parcial` (B, sonda P2b) | T-11 | corregido en fix1 (`39d6c70`/`74b6381`; verificado en el intento 2) | `agent-kits/shared/usage-meter.py:647-653` |
| 2 | Important | CI en rojo: `tests/test_hook_network_egress.py` da 4 fallos por `usage-meter.py` (cadenas «ejecutable claude» y `'\.py'` sin resolver en la huella de egress) desde `9b94fd0` (revisor del intento 3 de T-09, fuera de lente) | T-11 | corregido en fix1 (`39d6c70`/`74b6381`; verificado en el intento 2) | `agent-kits/shared/usage-meter.py:886,930,1097,1659` |
| 3 | Minor | El test de C4 se escribió en la fase GREEN, sin rojo evidenciado (constitución §1): la línea `RED:` cuenta 14 y la evidencia, 15 (A) | T-11 | corregido en fix1 (`39d6c70`/`74b6381`; verificado en el intento 2) | `agent-kits/shared/test_usage_meter_runtimes.py:605` |
| 4 | Minor | Un marcador antiguo, sin `sesion`, toma la identidad de quien cierra y `validos` descarta el `start` real hecho en otra sesión (antes daba 730 y ahora 30) (B, sonda P3) | T-11 | corregido en fix1 (`39d6c70`/`74b6381`; verificado en el intento 2) | `agent-kits/shared/usage-meter.py:531,641-645,1530` |
| 5 | Minor | Si la tarea sigue en otra sesión, el cierre cuenta solo la sesión del marcador como `completa`, sin avisar de que la identidad del entorno es otra (relevo entre sesiones) (B, sonda P4) | T-11 | corregido en fix1 (`39d6c70`/`74b6381`; verificado en el intento 2) | `agent-kits/shared/usage-meter.py:531,655` |
| 6 | Minor | El `.*?` de `_patron_start` (con `re.S`) salta entre órdenes: un `start` de otra clave seguido de `--artefacto <clave>` en el mismo comando se toma como el arranque de esa clave (B, sonda P6) | T-11 | corregido en fix1 (`39d6c70`/`74b6381`; verificado en el intento 2) | `agent-kits/shared/usage-meter.py:579` |
| 7 | Minor | En Codex, `transcripts_leidos` incluye las sesiones excluidas; con identidad se excluye sin aviso el uso de otras sesiones; si el formato `thread_spawn` (sin contrastar) no aparece, los subagentes se pierden y sale `completa` (B) | T-11 | corregido en fix1 (`39d6c70`/`74b6381`; verificado en el intento 2) | `agent-kits/shared/usage-meter.py:563-564,1063` |


## Archivado 2026-12-08 — Revisión de dos lentes — intento 2: Fase 1 (T-01) — verificación del fix1 (T-01) (bytes sin cambios)

SHA-256 del bloque: `251e5e477c2c592af6ed4a76c34d53a468025f42b1bf07e42dbbe60d0cd7c50c`.

## Revisión de dos lentes — intento 2: Fase 1 (T-01) — verificación del fix1 (T-01)

**Veredicto del plugin**: limpio

Lentes: A+B (Opus, contexto fresco, en un solo agente) sobre el fix1 (`86e0ca1`, `88c6ab3`). Filas 1-4 del intento 1 ✓:
- `outcome_playwright` coincide con `computeTestCaseOutcome` en todas las secuencias de hasta 4 resultados con cada `expectedStatus`, y `clasificar` nunca es más permisivo (B, fuerza bruta: 0 discrepancias);
- el prompt de `qa` explica la identidad y la coherencia de `stats`, y `export-interop --check` sale con exit 0;
- un informe sin `stats` da NO-VERDE;
- las repeticiones de `--repeat-each` no salen ambiguas.

`scope-check` no deja nada fuera de alcance ni criterios alterados. Resultado: 0 Critical, 0 Important, 2 Minor, los dos corregidos por el orquestador.

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Minor | El gap 2 del intento 1 (prompt de `qa`) se dio por corregido sin un test que lo nombre (`docs/CONSTITUTION.md:13`) (A) | T-01 | corregido (orquestador, 2026-12-08; RED `ab00a89`, GREEN `9c8b52c`): `test_el_prompt_de_qa_describe_la_identidad_del_flaky_y_la_coherencia_de_stats` | `agents/qa.md:90` |
| 2 | Minor | El fix1 mide la ambigüedad por `uid`, que solo usa `projectName`. Dos proyectos sin nombre (o con el nombre repetido) comparten `uid`, así que una justificación cubría los dos: VERDE falso, que antes del fix1 era NO-VERDE (B, reproducido) | T-01 | corregido (orquestador, 2026-12-08; RED `ab00a89`, GREEN `9c8b52c`): la ambigüedad se mide por (`uid`, `projectId`); la sonda `unnamed.py` da NO-VERDE y `brute.py`, 0 discrepancias | `agent-kits/qa/qa-gate.py:113-116,157-162` |


## Archivado 2026-12-08 — Revisión de dos lentes — intento 3: Fase 0 (T-12) — verificación del fix2 (T-12) (bytes sin cambios)

SHA-256 del bloque: `44fb86b3eee7635fc5c7bdfeef8cbe7c4ccdf1a43032f7a8af8c197192731ed5`.

## Revisión de dos lentes — intento 3: Fase 0 (T-12) — verificación del fix2 (T-12)

**Veredicto del plugin**: limpio

Lentes: A+B (Opus, contexto fresco, en un solo agente) sobre el fix2 (`3338c3b`, `21adfef`). La fila 1 del intento 2 queda ✓: la exención por temporal se decide por ámbito en Python y en `.mjs`, y las sondas del intento 2 detectan. La entrada nueva `test_task_brief.py:887` es un recorrido real del corpus. El inventario de `230fdbb` frente a `21adfef` solo difiere en ella. `scope-check` no deja nada fuera de alcance; el gap tiene su test (constitución, línea 13) y ninguna puerta se relaja. El detector tarda 6,6-7,0 s sobre 115 ficheros, asumible. Resultado: 0 Critical, 0 Important, 4 Minor.

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Minor | El Inventario (C1) seguía diciendo «11 de corpus» y no listaba `test_task_brief.py:887` (A) | T-12 | corregido (orquestador, 2026-12-08; en el commit de esta traza) | `tasks.md` (T-12, Inventario) |
| 2 | Minor | La línea RED del fix2 decía «5 `.mjs`»; fallaban 4 (A) | T-12 | corregido (orquestador, 2026-12-08; en el commit de esta traza) | `tasks.md` (T-12, RED fix2) |
| 3 | Minor | El ancla `*` derivada ignora la exclusión de `fixtures/`: `BASE = ROOT / "tests" / "fixtures" / "p"` y luego `(BASE / "docs" / "roadmap").glob(…)` da `*`. No ocurre hoy en el repo (B) | T-12 | deuda aceptada (criterio de cierre del usuario, 2026-11-20) | `tests/test_no_real_ledger_coupling.py:208-211,410-411` |
| 4 | Minor | `_argumentos` empareja llamadas por nombre suelto, incluidos métodos de otros objetos (`subprocess.run(…, cwd=ROOT)` con un `def run(root)` propio da `*`). No ocurre hoy en el repo (B) | T-12 | deuda aceptada (criterio de cierre del usuario, 2026-11-20) | `tests/test_no_real_ledger_coupling.py:220-225,301-302` |


## Archivado 2026-12-08 — Revisión de dos lentes — intento 1: Fase 2 (T-06) — scope-check: renombrados, rutas con espacios y presupuesto de llaves (T-06) (bytes sin cambios)

SHA-256 del bloque: `d507571f12705f581bafcc717cd34c25d19cb02830c3c5830546ee1b785ccb75`.

## Revisión de dos lentes — intento 1: Fase 2 (T-06) — scope-check: renombrados, rutas con espacios y presupuesto de llaves (T-06)

**Veredicto del plugin**: limpio

Lentes: A+B (Opus, contexto fresco, en un solo agente) sobre `1ba5c70`, `98e6bb9` y `32ee24a`. C y D no se lanzan: B cubrió las fronteras de seguridad de la puerta y midió el coste del tope (60 entradas de 1024 patrones se analizan en 0,33 s).
- **Lente A:** C1-C4 ✓, con un test por criterio, la Verificación y la línea `RED:` en el ledger, y sin puertas relajadas.
- **Lente B, sin defectos:** probó renombrados y copias con `renames=copies` (preparados, comiteados, en cadena y de solo mayúsculas), unicode con `core.quotepath`, ficheros sin seguimiento anidados y submódulos, y comparó con la versión de `b22dcba`. Ninguna sonda abre un falso negativo nuevo. `tamano_llaves` coincide con la expansión en 200.000 tokens aleatorios y en el recorrido exhaustivo de longitud ≤ 7. En los 70 ledgers reales, los patrones no cambian.
- **Llamante E12:** `coverage-check.py` no sufre ninguna regresión.

Nota de A: el criterio C4 dice «15 claves» y la salida tiene 17, igual en `b22dcba` y en HEAD; es texto del plan y el contrato no cambia.

Resultado: 0 Critical, 0 Important, 0 Minor.


## Archivado 2026-12-08 — Revisión de dos lentes — intento 2: Fase 1 (T-14) — verificación del fix1 (T-14) (bytes sin cambios)

SHA-256 del bloque: `1c435286d55b929c8b7671f8610760831196e9d3f3330d83fe8f3bd3d8f06cef`.

## Revisión de dos lentes — intento 2: Fase 1 (T-14) — verificación del fix1 (T-14)

**Veredicto del plugin**: limpio

Lentes: A+B (Opus, contexto fresco, en un solo agente) sobre el fix1 (`aabf68a`, `e43443a`, `e7e4e3b`). Filas 1-6 del intento 1 ✓:
- el registro solo cuenta en el nivel superior;
- el archivado usa el lector único y no archiva una fase con tareas `indeterminada` (decisión aceptada; quedan 174 tareas históricas sin archivar hasta una revisión posterior);
- el alcance tiene que coincidir con la cabecera;
- la reclasificación «X (reclasificado a Y)» cuenta Y;
- el recuento en palabras se lee;
- el registro lleva la `seleccion`.

Ningún escritor de decisiones queda fuera del lector único. La copia de `jira-flow` es literal y TOKEN-EFFICIENCY ES/EN publica la cifra (33 passed). `scope-check` no deja nada fuera de alcance. La ampliación de v1 se acepta, pero su justificación era falsa: la rama sí estaba publicada. Resultado: 0 Critical, 0 Important, 3 Minor, los tres corregidos por el orquestador.

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Minor | Regresión del fix1 que falla cerrado: el cero escrito («Important: cero», «Critical: ninguno», «Important: none») y el markdown tras `Grado:` («**Important:** 1») dejaban la tarea `indeterminada` (B) | T-14 | corregido (orquestador, 2026-12-08; RED `0152b58`, GREEN `ef83807`) | `agent-kits/shared/ledger-lint.py:774,824` |
| 2 | Minor | «a» contaba uno también como preposición castellana («subido de Minor a Important») y dejaba la tarea `indeterminada`; falla cerrado (B) | T-14 | corregido (orquestador, 2026-12-08; RED `0152b58`, GREEN `ef83807`): «a»/«an» solo cuentan al inicio de una cláusula | `agent-kits/shared/ledger-lint.py:762` |
| 3 | Minor | «dos críticos» y «un crítico» fallaban abierto: con solo filas Minor la tarea salía `limpia` y Jira daba Done (B) | T-14 | corregido (orquestador, 2026-12-08; RED `0152b58`, GREEN `ef83807`): `Cr[ií]tic[oa]s?` declara Critical | `agent-kits/shared/ledger-lint.py:774` |


## Archivado 2026-12-08 — Revisión de dos lentes — intento 1: Fase 2 (T-08) — consola: caché por firma del ledger (T-08) (bytes sin cambios)

SHA-256 del bloque: `9bcbc3b301ef93415843d2203014ee996d56dde76c297de8779340e4a4a2608c`.

## Revisión de dos lentes — intento 1: Fase 2 (T-08) — consola: caché por firma del ledger (T-08)

**Veredicto del plugin**: limpio

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-08"],"hallazgos":[{"correccion":"b4fd4e3/97d3c4e","estado":"corregido","evidencia":"docs/PLUGIN-PANEL.md:5","gap":"la doc decia que el sondeo no relee el ledger; lo lee para el hash","grado":"Minor","id":"H1","origen":["A"],"reclasificado_desde":null,"tareas":["T-08"]},{"correccion":"b4fd4e3/97d3c4e","estado":"corregido","evidencia":"skills/plugin-panel/scripts/console_service.py:93","gap":"un error transitorio de lectura quedaba en cache hasta 60 s","grado":"Minor","id":"H2","origen":["B"],"reclasificado_desde":null,"tareas":["T-08"]},{"correccion":"b4fd4e3/97d3c4e","estado":"corregido","evidencia":"skills/plugin-panel/scripts/console_service.py:88-94","gap":"proyeccion de un contenido intermedio guardada con la firma anterior","grado":"Minor","id":"H3","origen":["B"],"reclasificado_desde":null,"tareas":["T-08"]}],"id":"R1:T-08","intento":1,"lentes":{"A":"hallazgos","B":"hallazgos","C":"no-aplica","D":"sin-hallazgos"},"registro":"revision","resultado":{"T-08":"limpia"},"seleccion":{"C":{"marcada":false,"motivo":"sin superficie de seguridad: cache local de respuestas ya saneadas"},"D":{"marcada":true,"motivo":"tarea de rendimiento (criterio del orquestador)"},"rango":"b22dcba..c897f3d"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Minor | la doc decia que el sondeo no relee el ledger; lo lee para el hash (A) | T-08 | corregido: b4fd4e3/97d3c4e | docs/PLUGIN-PANEL.md:5 |
| 2 | Minor | un error transitorio de lectura quedaba en cache hasta 60 s (B) | T-08 | corregido: b4fd4e3/97d3c4e | skills/plugin-panel/scripts/console_service.py:93 |
| 3 | Minor | proyeccion de un contenido intermedio guardada con la firma anterior (B) | T-08 | corregido: b4fd4e3/97d3c4e | skills/plugin-panel/scripts/console_service.py:88-94 |

Selección (`review-lens-select`, `b22dcba..c897f3d`): C no marcada · D marcada.
Lentes: A con hallazgos · B con hallazgos · C no aplica · D sin hallazgos. Resultado: 0 Critical, 0 Important, 3 Minor. Por tarea: T-08 limpia.
<!-- fin del registro de revisión -->

Lentes: A+B+D (Opus, contexto fresco, en un solo agente) sobre `73a21b4`, `b236a51` y `c897f3d`. D se lanza porque la tarea es de rendimiento.
- **Lente A:** C1-C4 ✓, con un test por criterio, la Verificación y la línea `RED:` en el ledger. No toca interop.
- **Lente B:** un ledger borrado, sustituido por un directorio o con bytes inválidos nunca sirve la entrada vieja. Un rename atómico con el mismo tamaño y mtime invalida la entrada. 8 hilos × 4000 operaciones no dan errores. No se cruzan workspaces ni iniciativas. Se respetan los topes. Un acierto sale igual de saneado que una respuesta fresca.
- **Lente D, sin gaps:** el sondeo con un ledger de 250 KB pasa de 131-185 ms a 11-23 ms (de un 6,4-8,8 % a un 0,6-1,1 % de un núcleo). El hash cuesta 0,22 ms, el 1,8 % de la firma.

Resultado: 0 Critical, 0 Important, 3 Minor, los tres corregidos por el orquestador.

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Minor | La documentación decía que un sondeo sin cambios «no vuelve a leer ni proyectar el ledger»; sí lo lee entero, para el hash (A) | T-08 | corregido (orquestador, 2026-12-08; RED `b4fd4e3`, GREEN `97d3c4e`): PLUGIN-PANEL ES/EN corregido | `docs/PLUGIN-PANEL.md:5`, `docs/en/PLUGIN-PANEL.md:5` |
| 2 | Minor | Un error transitorio de la proyección (`sin_lectura` por un bloqueo de antivirus u OneDrive, con firma válida) quedaba guardado hasta 60 s; antes de T-08 se recuperaba en el sondeo siguiente (B) | T-08 | corregido (orquestador, 2026-12-08; RED `b4fd4e3`, GREEN `97d3c4e`): los estados transitorios no se guardan | `skills/plugin-panel/scripts/console_service.py:93` |
| 3 | Minor | La firma solo se tomaba antes de proyectar: con A→B→A y el mismo `mtime_ns`, la proyección de B quedaba guardada con la firma de A (B) | T-08 | corregido (orquestador, 2026-12-08; RED `b4fd4e3`, GREEN `97d3c4e`): se guarda solo si la firma sigue igual tras proyectar | `skills/plugin-panel/scripts/console_service.py:88-94` |


## Archivado 2026-12-08 — Revisión de dos lentes — intento 2: Fase 1 (T-02) — verificación del fix1 (T-02) (bytes sin cambios)

SHA-256 del bloque: `545b29c38607d7ffba335d7ca2e5da3e9ab8a08a93a92af1b9a5a1bbb1090e25`.

## Revisión de dos lentes — intento 2: Fase 1 (T-02) — verificación del fix1 (T-02)

**Veredicto del plugin**: limpio

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-02"],"hallazgos":[{"correccion":"af9af02 y su GREEN","estado":"corregido","evidencia":"agent-kits/shared/ledger-write.py:439-441","gap":"state completado miraba solo la ultima seccion que menciona la tarea y una seccion posterior de otra tarea tapaba su revision abierta","grado":"Minor","id":"H1","origen":["B"],"reclasificado_desde":null,"tareas":["T-02"]}],"id":"R2:T-02","intento":2,"lentes":{"A":"sin-hallazgos","B":"hallazgos","C":"no-aplica","D":"no-aplica"},"registro":"revision","resultado":{"T-02":"limpia"},"seleccion":{"C":{"marcada":false,"motivo":"herramienta local del ledger, sin red ni datos de usuario"},"D":{"marcada":false,"motivo":"sin bucles de E/S nuevos"},"rango":"b22dcba..e64ea2b"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Minor | state completado miraba solo la ultima seccion que menciona la tarea y una seccion posterior de otra tarea tapaba su revision abierta (B) | T-02 | corregido: af9af02 y su GREEN | agent-kits/shared/ledger-write.py:439-441 |

Selección (`review-lens-select`, `b22dcba..e64ea2b`): C no marcada · D no marcada.
Lentes: A sin hallazgos · B con hallazgos · C no aplica · D no aplica. Resultado: 0 Critical, 0 Important, 1 Minor. Por tarea: T-02 limpia.
<!-- fin del registro de revisión -->

Lentes: A+B (Opus, contexto fresco, en un solo agente) sobre el fix1 (`f0a2ede`, `67dd46d`, `e64ea2b`). Filas 1-3 del intento 1 ✓:
- `reconcile` exige el registro de la última revisión o un puntero archivado;
- `state completado` se rechaza con la revisión abierta;
- el `verdict` repetido no hace nada solo sobre tareas ya cerradas.

Cada fila tiene su test, `scope-check` no deja nada fuera de alcance y la Verificación da 23 passed. B comprobó sin defecto: un intento posterior en prosa no se apoya en un registro anterior; una sección anónima escrita a mano no abre ninguna vía de cierre; `roadmap-sync` y `handoff` no escriben `completado`.

B encontró 1 Minor, que corrigió el orquestador (RED `af9af02`, GREEN en el commit siguiente). `state completado` miraba solo la última sección que *menciona* la tarea, así que una sección posterior de otra tarea que la citaba en una fila tapaba su revisión propia abierta. Ahora cualquier revisión abierta cuya cabecera nombra la tarea bloquea el cierre manual.

Resultado: 0 Critical, 0 Important, 1 Minor, corregido.


## Archivado 2026-12-08 — Revisión de dos lentes — intento 2: Fase 3 (T-03) — verificación del fix1 (T-03) (bytes sin cambios)

SHA-256 del bloque: `0dbd57416d3b6e448b06070bdda36fabbe6146537fdb4c4be049480fc6511975`.

## Revisión de dos lentes — intento 2: Fase 3 (T-03) — verificación del fix1 (T-03)

**Veredicto del plugin**: limpio

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-03"],"hallazgos":[{"correccion":"deuda aceptada (criterio de cierre del usuario, 2026-11-20)","estado":"deuda","evidencia":"install/install.mjs:496,2434","gap":"quien actualiza desde el adaptador mas antiguo (custom-agents-hooks.js, que retira el paso retire) acaba con plugins [] al desinstalar; sin efecto funcional","grado":"Minor","id":"H1","origen":["B"],"reclasificado_desde":null,"tareas":["T-03"]}],"id":"R2:T-03","intento":2,"lentes":{"A":"sin-hallazgos","B":"hallazgos","C":"sin-hallazgos","D":"no-aplica"},"registro":"revision","resultado":{"T-03":"limpia"},"seleccion":{"C":{"marcada":true,"motivo":"el instalador escribe en el HOME y en los proyectos del usuario (criterio del orquestador)"},"D":{"marcada":false,"motivo":"sin bucles de E/S nuevos"},"rango":"b22dcba..590e084"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Minor | quien actualiza desde el adaptador mas antiguo (custom-agents-hooks.js, que retira el paso retire) acaba con plugins [] al desinstalar; sin efecto funcional (B) | T-03 | deuda aceptada: deuda aceptada (criterio de cierre del usuario, 2026-11-20) | install/install.mjs:496,2434 |

Selección (`review-lens-select`, `b22dcba..590e084`): C marcada · D no marcada.
Lentes: A sin hallazgos · B con hallazgos · C sin hallazgos · D no aplica. Resultado: 0 Critical, 0 Important, 1 Minor. Por tarea: T-03 limpia.
<!-- fin del registro de revisión -->

Lentes: A+B+C (Opus, contexto fresco, en un solo agente) sobre el fix1 (`67e6c03`, `590e084`).

- **Lente A:** filas 1-4 del intento 1 ✓.
  - Al actualizar desde la versión anterior, la lista heredada solo se trata como del instalador si es exactamente `[entrada]` y el manifiesto previo no la apuntaba.
  - Ante un conflicto, el manifiesto pendiente, firmado, conserva solo los apuntes que quedan y `status` lo muestra.
  - El diagnóstico de solo lectura en win32 tarda 19 ms y deja el original intacto.
  - Se cita la documentación oficial de OpenCode.
  - Hay un test por fila; la regresión de `leerJsonEstricto` (campo `huella`) se corrige endureciendo la aserción.
- **Lente C:** sin hallazgos. El manifiesto pendiente lleva la misma HMAC y el mismo contexto, y un manifiesto manipulado da `unverified installation manifest` sin tocar la víctima. El rename no sigue enlaces. `attrib -R` solo aparece en el texto del error.
- **Lente B:** 1 Minor, aceptado como deuda.

Verificación en Linux (orquestador, imagen de CI): `node --test tests/*.test.mjs` sobre `590e084`: 621 tests, 587 pass, 0 fail, 34 skipped, `installer.test.mjs` incluido. Resultado: 0 Critical, 0 Important, 1 Minor.


## Archivado 2026-12-08 — Revisión de dos lentes — intento 2: Fase 3 (T-13) — verificación del fix1 (T-13) (bytes sin cambios)

SHA-256 del bloque: `70bf6ad57c2a7448a829c9f1674e376575ab63cf351e5a4d2e7840ba52359f79`.

## Revisión de dos lentes — intento 2: Fase 3 (T-13) — verificación del fix1 (T-13)

**Veredicto del plugin**: limpio

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-13"],"hallazgos":[{"correccion":"afa41e3/cc02fb9","estado":"corregido","evidencia":"docs/INSTALL.md:352","gap":"la documentacion no avisaba de que apagar el journal no es una pausa","grado":"Minor","id":"H1","origen":["A"],"reclasificado_desde":null,"tareas":["T-13"]}],"id":"R2:T-13","intento":2,"lentes":{"A":"hallazgos","B":"sin-hallazgos","C":"sin-hallazgos","D":"no-aplica"},"registro":"revision","resultado":{"T-13":"limpia"},"seleccion":{"C":{"marcada":true,"motivo":"tarea de privacidad del journal (criterio del orquestador)"},"D":{"marcada":false,"motivo":"sin bucles de E/S nuevos de coste relevante"},"rango":"b22dcba..8f0ae4d"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Minor | la documentacion no avisaba de que apagar el journal no es una pausa (A) | T-13 | corregido: afa41e3/cc02fb9 | docs/INSTALL.md:352 |

Selección (`review-lens-select`, `b22dcba..8f0ae4d`): C marcada · D no marcada.
Lentes: A con hallazgos · B sin hallazgos · C sin hallazgos · D no aplica. Resultado: 0 Critical, 0 Important, 1 Minor. Por tarea: T-13 limpia.
<!-- fin del registro de revisión -->

Lentes: A+B+C (Opus, contexto fresco, en un solo agente) sobre el fix1 (`28f287a`, `e5f4298`, `8f0ae4d`). Las filas 1-3 del intento 1 quedan ✓:
- el id de una línea heredada es aleatorio y se persiste en disco antes de consumirse; si quedan líneas sin convertir, salta `OSError` y la entrada no se escribe;
- con el journal apagado, `capture`, `recover` y `replay` borran los logs;
- la evidencia de los tests `serie` está corregida.

Lente B, sin defectos de corrección:
- `captura_hasta` es estable;
- reanudar con 2 turnos nuevos da 4 turnos en una sola entrada;
- 3 procesos concurrentes con 12 turnos cada uno, más 3 heredados, dan 39 turnos en 5 de 5 ejecuciones, también con un plugin anterior escribiendo a la vez.

Lente C, sin hallazgos de privacidad: lo versionado es aleatorio, un mtime, un recuento o citas redactadas; `event_id` y `sequence` solo viven en la cola local, que está ignorada.

La Lente A encontró 1 Minor, que corrigió el orquestador (RED `afa41e3`, GREEN `cc02fb9`): la documentación no avisaba de que apagar el journal no es una pausa (las sesiones sin entrada pierden su estado). Ahora lo dicen INSTALL y observability, en ES y en EN, con su test.

Resultado: 0 Critical, 0 Important, 1 Minor, corregido.


## Archivado 2026-12-08 — Revisión de dos lentes — intento 2: Fase 4 (T-05) — verificación del fix1 (T-05) (bytes sin cambios)

SHA-256 del bloque: `da0e0893df9ad68066f2a10776576a020a00603337bf052054a471e09db79558`.

## Revisión de dos lentes — intento 2: Fase 4 (T-05) — verificación del fix1 (T-05)

**Veredicto del plugin**: limpio

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-05"],"hallazgos":[{"correccion":"deuda aceptada (criterio de cierre del usuario, 2026-11-20)","estado":"deuda","evidencia":"agent-kits/shared/outbox.py:966,998","gap":"si falla utime (SMB/FUSE) el motivo anotado es sin_pendientes y la corrida espera 10 s diciendo que el lote no esta en la outbox","grado":"Minor","id":"H1","origen":["B"],"reclasificado_desde":null,"tareas":["T-05"]},{"correccion":"deuda aceptada (criterio de cierre del usuario, 2026-11-20)","estado":"deuda","evidencia":"agent-kits/shared/outbox.py:951","gap":"una reserva vacia que aparenta mas de CLAIMING_TTL_S (escritor parado >30 s o reloj SMB atrasado) la reclama un drenaje como ilegible y ceder_paso puede pisarla; la corrida sale con 1, sin exito falso","grado":"Minor","id":"H2","origen":["B"],"reclasificado_desde":null,"tareas":["T-05"]},{"correccion":"deuda aceptada (criterio de cierre del usuario, 2026-11-20)","estado":"deuda","evidencia":"skills/knowledge-services/scripts/knowledge-sync.py:200","gap":"una reserva huerfana (escritor muerto entre O_EXCL y replace) nunca va a dead-letter: se cede para siempre con intentos 0","grado":"Minor","id":"H3","origen":["B"],"reclasificado_desde":null,"tareas":["T-05"]}],"id":"R2:T-05","intento":2,"lentes":{"A":"sin-hallazgos","B":"hallazgos","C":"no-aplica","D":"no-aplica"},"registro":"revision","resultado":{"T-05":"limpia"},"seleccion":{"C":{"marcada":false,"motivo":"cola local de publicacion, sin entrada externa nueva"},"D":{"marcada":false,"motivo":"esperas acotadas y sin bucles de E/S nuevos de coste relevante"},"rango":"b22dcba..47981cf"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Minor | si falla utime (SMB/FUSE) el motivo anotado es sin_pendientes y la corrida espera 10 s diciendo que el lote no esta en la outbox (B) | T-05 | deuda aceptada: deuda aceptada (criterio de cierre del usuario, 2026-11-20) | agent-kits/shared/outbox.py:966,998 |
| 2 | Minor | una reserva vacia que aparenta mas de CLAIMING_TTL_S (escritor parado >30 s o reloj SMB atrasado) la reclama un drenaje como ilegible y ceder_paso puede pisarla; la corrida sale con 1, sin exito falso (B) | T-05 | deuda aceptada: deuda aceptada (criterio de cierre del usuario, 2026-11-20) | agent-kits/shared/outbox.py:951 |
| 3 | Minor | una reserva huerfana (escritor muerto entre O_EXCL y replace) nunca va a dead-letter: se cede para siempre con intentos 0 (B) | T-05 | deuda aceptada: deuda aceptada (criterio de cierre del usuario, 2026-11-20) | skills/knowledge-services/scripts/knowledge-sync.py:200 |

Selección (`review-lens-select`, `b22dcba..47981cf`): C no marcada · D no marcada.
Lentes: A sin hallazgos · B con hallazgos · C no aplica · D no aplica. Resultado: 0 Critical, 0 Important, 3 Minor. Por tarea: T-05 limpia.
<!-- fin del registro de revisión -->

Lentes: A+B (Opus, contexto fresco, en un solo agente) sobre el fix1 (`2023609`, `0d5a7c5`, `47981cf`).
- **Lente A, sin defectos:** filas 1-5 del intento 1 ✓.
  - El recibo del drenaje lleva `huellas`; la corrida dueña publica lo que falte o sale con error.
  - `reclamar` informa el motivo.
  - En POSIX sin enlaces duros se usa `O_EXCL` + `replace`, con `EACCES` incluido.
  - El mutante de `_escribir_atomico` cae.
  - Las ramas nuevas tienen sus tests.
- **Lente B:** no hay éxito falso. Un recibo ilegible republica de forma conservadora (las `ops` son idempotentes por contrato). La reclamación por clave es exclusiva. Los tests concurrentes pasan 5 de 5.

Verificación en Linux (orquestador, réplica de CI): réplica de CI sobre `d54ef33`, con el fix1: pytest con 15308 passed; los 4 rojos eran de T-13/T-03, ya corregidos en `583129c`, y ninguno de T-05. Los tests de T-05 en Linux dan 138 passed tres veces seguidas.

Resultado: 0 Critical, 0 Important, 3 Minor, aceptados como deuda (caminos degradados y latentes).


## Archivado 2026-12-08 — Revisión de dos lentes — intento 1: Fase 4 (T-07) — publicación: verificador obligatorio ausente y exports enlazados (T-07) (bytes sin cambios)

SHA-256 del bloque: `8ea32ddb63169d244e1954cc186e859ebccdfead07f9ef295fe3d8d54456166c`.

## Revisión de dos lentes — intento 1: Fase 4 (T-07) — publicación: verificador obligatorio ausente y exports enlazados (T-07)

**Veredicto del plugin**: limpio

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-07"],"hallazgos":[{"correccion":"c731465 y su GREEN","estado":"corregido","evidencia":"scripts/export-interop.py:900","gap":"--check declaraba irregular un marcador de la nube de OneDrive que el escritor acepta","grado":"Minor","id":"H1","origen":["B"],"reclasificado_desde":null,"tareas":["T-07"]},{"correccion":"c731465 y su GREEN","estado":"corregido","evidencia":"scripts/export-interop.py:899","gap":"ENOTDIR/EACCES se tomaban por ausente","grado":"Minor","id":"H2","origen":["B"],"reclasificado_desde":null,"tareas":["T-07"]},{"correccion":"c731465 y su GREEN","estado":"corregido","evidencia":"scripts/release.py:319-320","gap":"la pista git checkout no servia con el borrado ya comiteado","grado":"Minor","id":"H3","origen":["B"],"reclasificado_desde":null,"tareas":["T-07"]}],"id":"R1:T-07","intento":1,"lentes":{"A":"sin-hallazgos","B":"hallazgos","C":"no-aplica","D":"no-aplica"},"registro":"revision","resultado":{"T-07":"limpia"},"seleccion":{"C":{"marcada":false,"motivo":"scripts de release locales; los enlaces se tratan como integridad de la comprobacion"},"D":{"marcada":false,"motivo":"sin bucles de E/S nuevos de coste relevante"},"rango":"b22dcba..193e5d9"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Minor | --check declaraba irregular un marcador de la nube de OneDrive que el escritor acepta (B) | T-07 | corregido: c731465 y su GREEN | scripts/export-interop.py:900 |
| 2 | Minor | ENOTDIR/EACCES se tomaban por ausente (B) | T-07 | corregido: c731465 y su GREEN | scripts/export-interop.py:899 |
| 3 | Minor | la pista git checkout no servia con el borrado ya comiteado (B) | T-07 | corregido: c731465 y su GREEN | scripts/release.py:319-320 |

Selección (`review-lens-select`, `b22dcba..193e5d9`): C no marcada · D no marcada.
Lentes: A sin hallazgos · B con hallazgos · C no aplica · D no aplica. Resultado: 0 Critical, 0 Important, 3 Minor. Por tarea: T-07 limpia.
<!-- fin del registro de revisión -->

Lentes: A+B (Opus, contexto fresco, en un solo agente) sobre `aa1d53c`, `47b24e7` y `193e5d9`.
- **Lente A:** C1-C3 ✓; INTEROP ES/EN en espejo; `interop/` intacto; ninguna puerta relajada.
- **Lente B:** aparte de `--skip-checks`, no queda otra vía para publicar sin verificar. En Linux (orquestador), los tests de T-07, incluida la variante symlink, dan 138 passed.

Resultado: 0 Critical, 0 Important, 3 Minor de la Lente B, que corrigió el orquestador (RED `c731465`, GREEN en el commit siguiente):
1. `--check` declaraba irregular un marcador de la nube de OneDrive (etiqueta CLOUD) que el escritor acepta; en un repo en OneDrive habría bloqueado el release. Ahora usa la misma regla de redirección que `local-read._redirected`.
2. ENOTDIR y EACCES se tomaban por `ausente` y el diagnóstico era engañoso. Ahora son `irregular`, y un componente intermedio que no es directorio también.
3. La pista `git checkout -- <rel>` no servía si el borrado ya estaba comiteado. Ahora indica `git log --diff-filter=D` y `git restore --source`.


## Archivado 2026-12-08 — Revisión de dos lentes — intento 2: Fase 4 (T-04) — verificación del fix1 (T-04) (bytes sin cambios)

SHA-256 del bloque: `c78aaf5ce9a28d502f9259f8a232386dc63e3e298f0129af105e0f09f02b1516`.

## Revisión de dos lentes — intento 2: Fase 4 (T-04) — verificación del fix1 (T-04)

**Veredicto del plugin**: limpio

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-04"],"hallazgos":[{"correccion":"3655492 y su GREEN","estado":"corregido","evidencia":"skills/jira-sync/references/config.md:18","gap":"config.md no documentaba primeraBusquedaVacia ni borrados","grado":"Minor","id":"H1","origen":["A"],"reclasificado_desde":null,"tareas":["T-04"]},{"correccion":"47f6dc5 y su GREEN","estado":"corregido","evidencia":"skills/jira-sync/scripts/jira-flow.py:1372","gap":"un manifiesto con BOM se trataba como corrupto en plan/confirmar","grado":"Minor","id":"H2","origen":["B"],"reclasificado_desde":null,"tareas":["T-04"]},{"correccion":"3655492 y su GREEN","estado":"corregido","evidencia":"skills/jira-sync/references/create-and-writeback.md:15","gap":"un 404 por falta de permiso se trataba como borrado","grado":"Minor","id":"H3","origen":["B"],"reclasificado_desde":null,"tareas":["T-04"]}],"id":"R2:T-04","intento":2,"lentes":{"A":"hallazgos","B":"hallazgos","C":"no-aplica","D":"no-aplica"},"registro":"revision","resultado":{"T-04":"limpia"},"seleccion":{"C":{"marcada":false,"motivo":"sin red ni superficie nueva; la redaccion y la etiqueta validada ya estan cubiertas por B"},"D":{"marcada":false,"motivo":"sin bucles de E/S nuevos de coste relevante"},"rango":"b22dcba..6f373ed"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Minor | config.md no documentaba primeraBusquedaVacia ni borrados (A) | T-04 | corregido: 3655492 y su GREEN | skills/jira-sync/references/config.md:18 |
| 2 | Minor | un manifiesto con BOM se trataba como corrupto en plan/confirmar (B) | T-04 | corregido: 47f6dc5 y su GREEN | skills/jira-sync/scripts/jira-flow.py:1372 |
| 3 | Minor | un 404 por falta de permiso se trataba como borrado (B) | T-04 | corregido: 3655492 y su GREEN | skills/jira-sync/references/create-and-writeback.md:15 |

Selección (`review-lens-select`, `b22dcba..6f373ed`): C no marcada · D no marcada.
Lentes: A con hallazgos · B con hallazgos · C no aplica · D no aplica. Resultado: 0 Critical, 0 Important, 3 Minor. Por tarea: T-04 limpia.
<!-- fin del registro de revisión -->

Lentes: A+B (Opus, contexto fresco, en un solo agente) sobre el fix1 (`158e5c3`, `5d002d3`, `6f373ed`). Sin red.

Filas 1-8 del intento 1 ✓, cada una con su test:
- el `summary` y el `resumen` van redactados;
- un cerrojo de bytes del sistema operativo pierde 0 intenciones de 10, sin bloqueos mutuos, y se libera si el proceso muere;
- `reconfirmar` cuenta la espera en el propio script y no se puede saltar sin editar el manifiesto;
- `--no-existe` nunca retira una clave equivocada;
- `fase-01` se normaliza.

El cambio de contrato de `plan` con un estado corrupto (exit 2) no viola «lo opcional degrada»: Jira solo deja de publicar, con diagnóstico, y el ledger sigue. La copia literal del lector sigue intacta e interop da 84 al día.

Resultado: 0 Critical, 0 Important y 3 Minor, que corrigió el orquestador (RED `47f6dc5` y `3655492`, GREEN en el commit siguiente):
- A1: `config.md` no documentaba `primeraBusquedaVacia` ni `borrados`;
- B1: `plan` y `confirmar` leían el manifiesto con `utf-8` y la transacción con `utf-8-sig`, así que un manifiesto con BOM, como el que deja PowerShell 5.1 al repararlo a mano, se tomaba por corrupto;
- B2: la referencia no avisaba de que Jira también da 404 sin permiso de lectura antes de `--no-existe`.

Fuera de lente, anterior al fix1 y anotado: `plan` decide si un evento ya se publicó sin tener el cerrojo, así que dos `plan` simultáneos del mismo evento podrían publicar dos veces.


## Archivado 2026-12-08 — Revisión de dos lentes — intento 3: Fase 4 (T-09) — verificación del fix2 (T-09) (bytes sin cambios)

SHA-256 del bloque: `1cda2fa3a789011eb9df0db203f63f054896a714d7369830796283e9a5d206f0`.

## Revisión de dos lentes — intento 3: Fase 4 (T-09) — verificación del fix2 (T-09)

**Veredicto del plugin**: limpio

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-09"],"hallazgos":[{"correccion":"deuda aceptada (criterio de cierre del usuario, 2026-11-20)","estado":"deuda","evidencia":"hooks/run-hook.mjs:553","gap":"ningun test cubre en exclusiva el control del plazo del bucle principal (camino py.exe)","grado":"Minor","id":"H1","origen":["A"],"reclasificado_desde":null,"tareas":["T-09"]},{"correccion":"deuda aceptada (criterio de cierre del usuario, 2026-11-20)","estado":"deuda","evidencia":"hooks/run-hook.mjs:297","gap":"pyvenv.cfg editado a mano con HOME y home en distinta mayuscula puede descartar un Python valido","grado":"Minor","id":"H2","origen":["B"],"reclasificado_desde":null,"tareas":["T-09"]},{"correccion":"deuda aceptada (criterio de cierre del usuario, 2026-11-20)","estado":"deuda","evidencia":"hooks/run-hook.mjs:323,325","gap":"una letra de unidad mapeada a red pasa el filtro y recibe hasta dos statSync sincronos","grado":"Minor","id":"H3","origen":["C"],"reclasificado_desde":null,"tareas":["T-09"]}],"id":"R3:T-09","intento":3,"lentes":{"A":"hallazgos","B":"hallazgos","C":"hallazgos","D":"no-aplica"},"registro":"revision","resultado":{"T-09":"limpia"},"seleccion":{"C":{"marcada":true,"motivo":"el lanzador decide que binario ejecutar y la guardia de rol depende de su plazo (criterio del orquestador)"},"D":{"marcada":false,"motivo":"el coste se mide en C y B (plazo y parseo lineal)"},"rango":"b22dcba..947d5d3"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Minor | ningun test cubre en exclusiva el control del plazo del bucle principal (camino py.exe) (A) | T-09 | deuda aceptada: deuda aceptada (criterio de cierre del usuario, 2026-11-20) | hooks/run-hook.mjs:553 |
| 2 | Minor | pyvenv.cfg editado a mano con HOME y home en distinta mayuscula puede descartar un Python valido (B) | T-09 | deuda aceptada: deuda aceptada (criterio de cierre del usuario, 2026-11-20) | hooks/run-hook.mjs:297 |
| 3 | Minor | una letra de unidad mapeada a red pasa el filtro y recibe hasta dos statSync sincronos (C) | T-09 | deuda aceptada: deuda aceptada (criterio de cierre del usuario, 2026-11-20) | hooks/run-hook.mjs:323,325 |

Selección (`review-lens-select`, `b22dcba..947d5d3`): C marcada · D no marcada.
Lentes: A con hallazgos · B con hallazgos · C con hallazgos · D no aplica. Resultado: 0 Critical, 0 Important, 3 Minor. Por tarea: T-09 limpia.
<!-- fin del registro de revisión -->

Lentes: A+B+C (Opus, contexto fresco, en un solo agente) sobre el fix2 (`62938f3`, `ea4db1c`, `947d5d3`). Último intento del ciclo. Filas 1-3 del intento 2 ✓:
- solo ENOENT/ENOTDIR descartan un candidato, así que los alias de WindowsApps se conservan;
- el parseo de `home` es lineal, la lectura se acota a 64 KiB y no se hace `stat` de rutas UNC ni relativas (sonda `redosguard`: `deny` a los 915 ms, antes 29,8 s);
- el plazo se comprueba antes de cada intento;
- el bloque `venv-check` que evalúan los tests es el mismo código que corre en producción;
- el test estructural de `candidates()` conserva su poder (la mutación cae).

Verificación en Linux (orquestador): sobre `947d5d3`, `node --test tests/*.test.mjs` da 634 tests (596 pass, 0 fail, 38 skipped) con un usuario no root; linter, egress y doctor dan 347 passed.

Resultado: 0 Critical, 0 Important y 3 Minor, aceptados como deuda (criterio de cierre del usuario, 2026-11-20):
- A1: ningún test cubre solo el control del plazo del bucle principal (camino de `py.exe`);
- B1: un `pyvenv.cfg` editado a mano con `HOME` y `home` en distintas mayúsculas puede descartar un Python válido (el redirector distingue mayúsculas);
- C1: una letra de unidad mapeada a red pasa el filtro y recibe hasta dos `statSync` síncronos.

Fuera de lente: el revisor detectó 4 fallos de `tests/test_hook_network_egress.py` causados por T-11 (`9b94fd0`); se tratan en la revisión de T-11.


## Archivado 2026-12-08 — Revisión de dos lentes — intento 2: Fase 4 (T-11) — verificación del fix1 (T-11) (bytes sin cambios)

SHA-256 del bloque: `f446bf3e3af7998f9b0ad88cd41b84d822ab2a8a4c264dc73d89f425b204eb92`.

## Revisión de dos lentes — intento 2: Fase 4 (T-11) — verificación del fix1 (T-11)

**Veredicto del plugin**: limpio

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-11"],"hallazgos":[{"correccion":"e5873c3 y su GREEN","estado":"corregido","evidencia":"agent-kits/shared/usage-meter.py:610","gap":"un start valido en una sola orden con continuacion, 2>&1 o & entre comillas no se reconocia como dueno","grado":"Minor","id":"H1","origen":["B"],"reclasificado_desde":null,"tareas":["T-11"]},{"correccion":"deuda aceptada (criterio de cierre del usuario, 2026-11-20)","estado":"deuda","evidencia":"agent-kits/shared/usage-meter.py:574-575","gap":"en Codex _relevo toma por relevo un hilo hijo y su padre (falso aviso y parcial)","grado":"Minor","id":"H2","origen":["B"],"reclasificado_desde":null,"tareas":["T-11"]},{"correccion":"deuda aceptada (criterio de cierre del usuario, 2026-11-20)","estado":"deuda","evidencia":"agent-kits/shared/usage-meter.py:583-593","gap":"en Codex la regla de subagentes solapados de la fila 1 aun no se aplica","grado":"Minor","id":"H3","origen":["B"],"reclasificado_desde":null,"tareas":["T-11"]}],"id":"R2:T-11","intento":2,"lentes":{"A":"sin-hallazgos","B":"hallazgos","C":"sin-hallazgos","D":"no-aplica"},"registro":"revision","resultado":{"T-11":"limpia"},"seleccion":{"C":{"marcada":true,"motivo":"el medidor lee transcripts del usuario (criterio del orquestador)"},"D":{"marcada":false,"motivo":"lectura acotada a 256 KiB por fichero; medida en B"},"rango":"b22dcba..9eb53c5"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Minor | un start valido en una sola orden con continuacion, 2>&1 o & entre comillas no se reconocia como dueno (B) | T-11 | corregido: e5873c3 y su GREEN | agent-kits/shared/usage-meter.py:610 |
| 2 | Minor | en Codex _relevo toma por relevo un hilo hijo y su padre (falso aviso y parcial) (B) | T-11 | deuda aceptada: deuda aceptada (criterio de cierre del usuario, 2026-11-20) | agent-kits/shared/usage-meter.py:574-575 |
| 3 | Minor | en Codex la regla de subagentes solapados de la fila 1 aun no se aplica (B) | T-11 | deuda aceptada: deuda aceptada (criterio de cierre del usuario, 2026-11-20) | agent-kits/shared/usage-meter.py:583-593 |

Selección (`review-lens-select`, `b22dcba..9eb53c5`): C marcada · D no marcada.
Lentes: A sin hallazgos · B con hallazgos · C sin hallazgos · D no aplica. Resultado: 0 Critical, 0 Important, 3 Minor. Por tarea: T-11 limpia.
<!-- fin del registro de revisión -->

Lentes: A+B+C (Opus, contexto fresco, en un solo agente) sobre el fix1 (`39d6c70`, `74b6381`, `9eb53c5`), con transcripts sintéticos. Filas 1-7 del intento 1 ✓:
- la sesión principal dueña con subagentes solapados da `parcial`; la decisión de no excluirlos es correcta, porque nada ata un subagente a la clave;
- la puerta de egress queda verde corrigiendo el código, sin debilitar su detección;
- el RED de C4 se reprodujo;
- el relevo entre sesiones y los marcadores antiguos dan `parcial`;
- `start` y `--artefacto` van en la misma orden;
- `transcripts_leidos` en Codex cuenta solo lo incluido.

`test_cold_history` se endurece. La Lente C no encuentra hallazgos.

Resultado: 0 Critical, 0 Important y 3 Minor de la Lente B:
- **1, corregido por el orquestador** (RED `e5873c3`, GREEN en el commit siguiente). La clase de caracteres de la fila 6 rechazaba un `start` válido escrito en una sola orden: continuación de bash o PowerShell, `2>&1`, o un `&` entre comillas. Sin dueño, el cierre sumaba la sesión principal como `completa`. Ahora `_ordenes` parte el comando orden a orden, fuera de comillas.
- **2 y 3, deuda aceptada** (criterio de cierre del usuario, 2026-11-20):
  - en Codex, `_relevo` toma por relevo un hilo hijo y su padre, lo que da un falso aviso y `parcial` aunque se cuenta el árbol correcto;
  - en Codex, la regla de subagentes solapados de la fila 1 aún no se aplica (`completa` con dos hijos solapados). No es verificable contra Codex real.


## Archivado 2026-12-08 — Revisión de dos lentes — intento 1: Fase 5 (T-10) — resolución de kits: un único preámbulo que respeta SHAREDKIT (T-10) (bytes sin cambios)

SHA-256 del bloque: `77f5da7bc5a7a721e6d9227da7bc6ef0945d3d515cae7c4deab140c9f9e8f784`.

## Revisión de dos lentes — intento 1: Fase 5 (T-10) — resolución de kits: un único preámbulo que respeta SHAREDKIT (T-10)

**Veredicto del plugin**: limpio

<!-- registro de revisión: generado por ledger-write.py record; no editar a mano -->
```revision-registro
{"alcance":["T-10"],"hallazgos":[{"correccion":"7081377 y 9c9620f","estado":"corregido","evidencia":"agent-kits/shared/kit-resolution.md","gap":"kit-resolution.md no recogia la prohibicion de rutas fijas","grado":"Minor","id":"H1","origen":["A"],"reclasificado_desde":null,"tareas":["T-10"]},{"correccion":"7081377 y 9c9620f","estado":"corregido","evidencia":"skills/confluence-publish/references/publish-and-sync.md","gap":"el staging de confluence-publish con $SCOPE vacio en otra llamada salia en silencio","grado":"Minor","id":"H2","origen":["B"],"reclasificado_desde":null,"tareas":["T-10"]}],"id":"R1:T-10","intento":1,"lentes":{"A":"hallazgos","B":"hallazgos","C":"no-aplica","D":"no-aplica"},"registro":"revision","resultado":{"T-10":"limpia"},"seleccion":{"C":{"marcada":false,"motivo":"review-lens-select.py: sin rutas ni lineas sensibles (receta en prosa)"},"D":{"marcada":false,"motivo":"review-lens-select.py: sin rutas ni patrones de rendimiento"},"rango":"b22dcba..8262789"},"version":1}
```

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Minor | kit-resolution.md no recogia la prohibicion de rutas fijas (A) | T-10 | corregido: 7081377 y 9c9620f | agent-kits/shared/kit-resolution.md |
| 2 | Minor | el staging de confluence-publish con $SCOPE vacio en otra llamada salia en silencio (B) | T-10 | corregido: 7081377 y 9c9620f | skills/confluence-publish/references/publish-and-sync.md |

Selección (`review-lens-select`, `b22dcba..8262789`): C no marcada · D no marcada.
Lentes: A con hallazgos · B con hallazgos · C no aplica · D no aplica. Resultado: 0 Critical, 0 Important, 2 Minor. Por tarea: T-10 limpia.
<!-- fin del registro de revisión -->

Lentes: A+B (Opus, contexto fresco, en un solo agente) sobre `b22dcba..8262789`. `review-lens-select.py` no marca C ni D: el diff cambia la receta de prosa de agentes, skills y kits, sin rutas sensibles ni bucles. El revisor ejecutó el preámbulo único en bash y en PowerShell con SHAREDKIT válido, vacío, relativo y con `CLAUDE_PLUGIN_ROOT` fijado: la precedencia se conserva y el `find` sigue como red.

Resultado: 0 Critical, 0 Important y 2 Minor, los dos corregidos por el orquestador (RED `7081377`, GREEN `9c9620f`):

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| A1 | Minor | `kit-resolution.md`, ahora fuente única de la receta, no recogía la prohibición de rutas fijas que llevaban las skills antes de fundirse | T-10 | corregido en fix1 (`7081377`/`9c9620f`) | `agent-kits/shared/kit-resolution.md` |
| B1 | Minor | al fundir las recetas de `confluence-publish`, el bloque de staging que usa `$SCOPE` en otra llamada de Bash salía con exit 1 en silencio y no publicaba | T-10 | corregido en fix1 (`7081377`/`9c9620f`): avisa por stderr si `$SCOPE` llega vacío | `skills/confluence-publish/references/publish-and-sync.md` |

La réplica de CI en Linux sobre `8262789` sacó además 3 regresiones de pruebas, corregidas en `19cfa20` sin tocar código:
- el test de precedencia aún buscaba la forma antigua `[ -z "$R" ] && …`; ahora comprueba la forma `case "$SHAREDKIT"` en `capability-check.md` y en los agentes;
- el fixture de párrafos de `knowledge-check` encadena el reemplazo antiguo de la receta y registra el nuevo, cada uno con su motivo;
- un test de `jira-flow` llevaba su historia en el nombre; ahora se nombra por su comportamiento.

## Archivado 2026-12-08 — T-01 · Notas (bytes sin cambios)

SHA-256 del bloque: `2619098f43678d1ea45906b79f41fbb61ebb2929b184c97063507de005ca50e2`.

**Notas**: Grado reajustado: Important (auditoría: Critical para #1). Agrupa #1+#6 por compartir fichero y fixtures. Patrón de tests: `tests/test_qa_gate.py` (fixtures de informe JSON en el propio fichero). **Fix1 (revisión intento 1, 2026-12-08):** gap 1 → `outcome_playwright` es ahora una copia regla a regla de `computeTestCaseOutcome` (Playwright `lib/common/index.js`; un `skipped` con expectedStatus ≠ skipped es didNotRun y no cuenta; `expected` y `unexpected` a 0 → skipped; sin `expected` ni `skipped` esperado → unexpected; si no, flaky) y `clasificar` descarta también los didNotRun, así que en serie A=[failed,passed] + B=[skipped,passed] da flaky 1 (solo A pide justificación), coherente con `stats`. Gap 2 → `agents/qa.md` P4-bis describe la identidad `fichero::describes::título::proyecto` (clave por proyecto) y el verde con `stats` coherente; interop regenerado. Gap 3 → sin `stats` el informe es NO-VERDE «stats ausente», exit 1 (sustituye la decisión 1 de abajo, a petición de la revisión y de C2; los helpers `results()`/`_informe()` de los tests emiten ahora el `stats` que construiría Playwright, con un oráculo `outcome_referencia` copiado del original, y los casos de la regla se comprueban con valores literales). Gap 4 → una clave es ambigua solo si casa con identidades DISTINTAS; las repeticiones de `--repeat-each` (misma identidad) quedan todas cubiertas. **Decisiones de implementación (2026-12-08):** (1) [sustituida por el fix1, gap 3] `stats` ausente no se rechaza: el resumen dice «ausente: recuentos derivados de results[]» y el veredicto sale de los tests; rechazarlo rompería el criterio 5 (los informes coherentes sin `stats` de los tests existentes conservan VERDE). `stats` presente pero no objeto, incompleto (sin expected/unexpected/flaky), con booleanos, decimales, cadenas o negativos → NO-VERDE con diagnóstico. (2) `stats` se contrasta con la regla `TestCase.outcome()` de Playwright (interrumpidos ignorados, todos saltados → skipped), no con la clasificación más estricta de la puerta, para no dar «incoherente» en informes legítimos. (3) La ambigüedad se mide sobre todas las ejecuciones del informe, no solo los flaky: un motivo de móvil no vale si la clave nombra también al escritorio que pasó. Una clave ambigua no justifica nada y se lista en `justificaciones_ambiguas`; las demás claves siguen valiendo. (4) Los casos históricos 8 y 9 de `tests/test_qa_gate.py` codificaban el defecto (verde y recuento desde `stats` sin tests): el 8 lleva ahora tests coherentes con su `stats` y el 9 espera «stats incoherente». (5) [resuelta en el fix1, gap 2] `agents/qa.md:89` sigue describiendo la clave como `{"<título del test>": …}`, que vale si el título es único; no se toca (fuera de `Archivos` y obligaría a regenerar interop): la salida del gate da la identidad exacta en `flaky_sin_justificar` y `justificaciones_ambiguas`.

## Archivado 2026-12-08 — T-05 · Notas (bytes sin cambios)

SHA-256 del bloque: `3e1c3d57d4e86070f475521f366fd299d9ef2dca9dfd6a0f13396de542f407af`.

**Notas**: Grado reajustado: Minor (auditoría: Important). Implementación (2026-12-08): `outbox.crear` publica con temporal + `os.link` (exclusivo en POSIX y NTFS; sin enlaces duros, `os.rename` en Windows y error explícito en otro sistema); mismo contenido = idempotente, otro contenido = `ClaveOcupada` y `knowledge-sync` prueba otra clave (máx. 3). `escribir` usa la misma publicación exclusiva (el primero manda también en la carrera) salvo con E/S delegada (`with_io`, journal), que conserva su camino. `reclamar(..., clave=)` entrega solo el lote propio: desaparece el bucle de ceder el paso del sync fresco, que con dos corridas concurrentes dejaba el lote del otro en cortesía de 5 s y lo hacía fallar; como el cerrojo de `reclamar` no bloquea, la corrida reintenta con pausa de 50 ms hasta 10 s (reloj monotónico). Si el drenaje de una corrida concurrente ya completó el lote, la corrida informa ese recibo y sale 0. El recibo (`.manifest.json`) y la salida llevan `lote`, también en el drenaje. Un sobre reclamado ilegible o de otro backend va a dead-letter. Ajuste de test existente: `test_escribir_no_deja_tmp_a_medias_tras_fallo_a_mitad` simula el fallo en `os.link` (la publicación) además de `os.replace`, con `ENOSPC`.
  **Fix1 (2026-12-08, filas 1-5 del intento 1):** (1) se elige la opción (b): el drenaje sigue replanificando con su instantánea, porque un sobre en cola no es consentimiento vigente para publicar (docstring de `_drenar_outbox_propia`). Su recibo lleva `huellas` (sha256 corto de cada op aplicada). Si la corrida dueña encuentra su lote en `done/`, coteja sus `ops` con esas huellas; las que faltan van a un lote nuevo, hasta 3 rondas. Si no lo logra, sale con 1, sin recibo y con el número de operaciones sin aplicar; un recibo sin `huellas` cuenta como nada aplicado. La sonda P1 da ahora rc 1 con ese motivo; el test con un solo cruce publica las dos entradas. (2) `reclamar(..., motivo=[])` informa `cerrojo_ocupado`, `cerrojo_inutilizable`, `backoff` (con intento y `no_antes_de`) o `sin_pendientes`. La corrida sale al momento ante backoff o un cerrojo no usable, y solo espera los 10 s con el cerrojo ocupado o el lote en `processing/` de otra corrida. El mensaje nombra la causa (sonda P2: rc 1 en 0,1 s, «reencoló con backoff hasta …»). (3) En POSIX sin enlaces duros, `_reservar_y_reemplazar` reserva el destino con `O_CREAT|O_EXCL` y pone encima el temporal con `os.replace`; si eso falla, borra la reserva vacía. `_reclamar` ignora un sobre vacío reciente y, pasado `CLAIMING_TTL_S`, lo entrega como ilegible. Windows conserva `os.rename`. `EACCES` (SMB) cuenta como «sin enlaces». `escribir` ya no tiene el camino de reemplazo sin exclusividad. `SKILL.md` lo documenta. (4) El test `test_escribir_atomico_limpia_el_temporal_si_falla_el_reemplazo` mata el mutante de `_escribir_atomico`; el de `_publicar_sin_pisar` sigue muerto (8 failed). (5) Tests nuevos: clave nueva y propagación tras 3 intentos, cruce con la misma instantánea (sale 0 con su recibo), dead-letter de un sobre ilegible, de otro backend o con `ops` no lista, espera agotada con el cerrojo ocupado, backoff y cerrojo no usable.
- **Evidencia** (GREEN, 2026-12-08, salida real de la `Verificación`):
  - `python -m pytest -q agent-kits/shared/test_outbox.py skills/knowledge-services/scripts/test_knowledge_sync.py -k "clave_unica or creacion_exclusiva or ops_del_sobre"` → `7 passed, 102 deselected in 9.04s` (exit 0); el de dos procesos concurrentes, 5 de 5 en verde repetido.
  - `python -m pytest -q -n 2 skills/knowledge-services/scripts agent-kits/shared/test_outbox.py` → `137 passed, 2 skipped in 15.59s` (exit 0; incluye replay y dead-letter).
  - Consumidores de `outbox.py`/`knowledge-sync.py` (12 suites: journal capture, console encoding, redact, red evidence, knowledge-services, publication, memory recovery, hook egress, router, outbox red line, sync write gate, index canónico) → `1105 passed, 1 skipped in 370.23s` (exit 0).
  - Puertas de tokens (cambia prosa de `SKILL.md`): `agent-kits/shared/test_source_snapshot.py` + `test_context_footprint.py` → `48 passed, 1 skipped`; `python scripts/export-interop.py --check` → `84 ficheros al día` (exit 0); `python scripts/lint_plugin.py` → `0 errores · 16 avisos` (los mismos de antes).
- **Evidencia fix1** (2026-12-08, RED `2023609`, GREEN `0d5a7c5`, salida real):
  - `python -m pytest -q agent-kits/shared/test_outbox.py skills/knowledge-services/scripts/test_knowledge_sync.py -k "clave_unica or creacion_exclusiva or ops_del_sobre"` → `17 passed, 108 deselected in 5.39s` (exit 0). Los 23 tests nuevos y afectados, tres veces seguidas → `23 passed` en las tres. El test de dos procesos, cinco veces → `1 passed` en las cinco.
  - `python -m pytest -q -n 2 skills/knowledge-services/scripts agent-kits/shared/test_outbox.py` → `153 passed, 2 skipped in 15.97s` (exit 0).
  - Consumidores de `outbox.py` (13 suites: `test_journal`, `test_redact`, `test_doctor`, `test_knowledge_services`, outbox red line, sync write gate, memory local recovery, journal capture, publication, console encoding, hook egress, red evidence y replay de knowledge-sync) → `1506 passed, 12 skipped in 524.70s` (exit 0). Incluye el camino `with_io` del journal, con el fix1 de T-13 en curso en el árbol.
  - Mutantes del revisor, recreados sobre el código nuevo: sin la limpieza de `_escribir_atomico` → `1 failed` (`test_escribir_atomico_limpia_el_temporal_si_falla_el_reemplazo`); sin la de `_publicar_sin_pisar` → `8 failed`.
  - Sondas `probe_t05.py`. P1: rc 1 con «quedan 2 de 2 operación(es) sin aplicar», tres lotes y ningún recibo. La sonda planifica con `modo: full` y la corrida, con `completo`, así que ninguna op coincide. P2: rc 1 en 0,1 s, «lo reencoló con backoff hasta … (intento 1)». P3 en Windows: el lote se crea (reserva + replace), pero la sonda falsea `os.name = posix` y el cerrojo no encuentra `fcntl`, así que sale «`.claim.lock` no es usable (ModuleNotFoundError: fcntl)»; el test cubre ese camino en Windows y en Linux. P4: `ClaveOcupada` y `FileExistsError` en la carrera, sin pisar.
  - Puertas: `test_source_snapshot.py` + `test_context_footprint.py` → `48 passed, 1 skipped`; `export-interop.py --check` → `84 ficheros al día`; `lint_plugin.py` → `0 errores · 16 avisos`; `scope-check.py … --base b22dcba` → `112 en alcance, 0 fuera de alcance` (exit 0).

## Archivado 2026-12-08 — T-07 · Notas (bytes sin cambios)

SHA-256 del bloque: `c3156f88a7662ee4498ae2f7b4f78821082de32234921a2fc9037468b334dae0`.

**Notas**: Grado reajustado: ambos Minor. Un test con symlink se salta con motivo en Windows sin privilegios; confirmar en Linux.
- Decisión: `_regular_export_path` se apoya ahora en `_export_path_state` (`regular`/`ausente`/`irregular`) para que `--check` distinga `FALTA` de `NO REGULAR` con una sola regla; la escritura y `obsoletos` no cambian de comportamiento. Los tres verificadores de `run_checks` son obligatorios (no solo `export-interop.py`): el criterio habla de «un verificador obligatorio» y los tres lo son; `--skip-checks` sigue siendo la salida consciente. La fixture `repo` de `tests/test_release.py` gana un `scripts/export-interop.py` que sale 0.
- En Windows la variante `padre` usa una junction (sin privilegio) y la de hardlink, `os.link`: ambas corren aquí; solo `symlink` se salta (WinError 1314) y queda para Linux.

## Archivado 2026-12-08 — T-09 · Notas (bytes sin cambios)

SHA-256 del bloque: `0f0d9a8e443094414284c9e3f530529cbea0fe509aa684b4c862780a2a6103e9`.

**Notas**: Ambos Minor. Probar #20 en Linux (verificar en `python:3.11-slim` antes de push).
- Decisión (linter): un grupo es válido solo si `hooks` es una lista no vacía de objetos; si no, un error `hooks/hooks.json [<evento>] grupo <n>` y el grupo se salta (también grupo no objeto y `hooks` ausente).
- Decisión (lanzador): `candidates()` pasa a generador perezoso y filtra con `startable()` (fichero regular + `X_OK` en POSIX); `interpreters()` recorre override → `PATH` → `py.exe`. `launch()` alimenta stdin en el evento `spawn`, y un intérprete que no arranca (evento `error` antes de `spawn` o `spawn` que lanza) se reintenta con el siguiente sin consumir la entrada. `CUSTOM_AGENTS_PYTHON` sigue siendo el único candidato si está definido. Sin candidato: `Python unavailable` + guard `interpreter-missing`; con candidatos que no arrancan: `could not start` + guard `start-failed` (el diagnóstico previo de un override roto). Presupuestos de `childBudgetMs` intactos; el camino feliz hace menos `stat` que antes (para en el primer candidato).
- `docs/agents/CONTRACTS.md` no tiene fila propia del lanzador (solo E61, de actividad): sin cambio. `export-interop.py` no copia `run-hook.mjs`: la regeneración no cambia `interop/` y no requiere tocar el script (T-07).
- Fuera de alcance, para deuda: `agent-kits/shared/doctor.py:375` y `:2695` repiten `g.get("hooks", [])` y lanzan el mismo `TypeError` con `hooks: null`. → Resuelto en el fix1 (fila 5).
- Decisión (fix1, fila 3): el venv obsoleto se detecta ANTES de arrancar, no por el exit 103. En Windows, `startable()` lee el `pyvenv.cfg` junto al ejecutable o un nivel arriba (el primero que exista, ≤ 64 KiB) y descarta el candidato si su `home` no contiene `python.exe` ni un fichero con el nombre del candidato. Reintentar por `103` + «No Python at» volvería a ejecutar un hook que salió con 103 de verdad, y en los hooks que no son post/guard el stdin ya se habría consumido. Un cfg ilegible o sin `home` conserva el candidato. En POSIX no aplica: el `python` de un venv es un enlace (colgante = ya no es fichero regular) y una copia `--copies` cae al prefijo compilado.
- Decisión (fix1, fila 4): `main()` fija un único plazo absoluto (el del guard o `ahora + childBudgetMs`) antes del primer intento; el temporizador de cada hijo usa lo que queda, la consulta a `py.exe` se acota a `min(500 ms, lo que queda)` y, agotado el plazo tras un fallo, no se lanza otro candidato (`no interpreter started within the hook budget; hook skipped`; el guard deniega/continúa con `deadline`). El bloque `child-budget` no cambia: Claude 0,8 s (máx. 4,3 s), Codex 2,2 s, OpenCode 8 s.
- Decisión (fix1, fila 5): `doctor.py` comparte con el linter el criterio del grupo (`_handlers_de_grupo`) y el mensaje. El bloque de hooks lo muestra como «registro de hooks inválido» (ERROR) sin dar el ✅, también para un evento que no es lista (antes salía como «hook sin script»), y las automatizaciones añaden una fila `roto` `<evento>:grupo <n>`.

## Archivado 2026-12-08 — T-11 · Notas (bytes sin cambios)

SHA-256 del bloque: `11c6a5959fd39aeb339e6ef2dac50af70ff4b41b3324f2a636d1bab929041483`.

**Notas**: Grado reajustado: Minor (auditoría: Important).
- Decisión (identidad): `start` guarda en el marcador `sesion` = `CLAUDE_CODE_SESSION_ID` (Claude) o `CODEX_THREAD_ID` (Codex), validada `[A-Za-z0-9][A-Za-z0-9_-]{0,127}`; `close` usa la del marcador y, si falta (marcador anterior), la del entorno. Nueva clave plana `tokens_atribucion` (`agente` · `sesion` · `proyecto`; `null` sin medida) y `tokens_cobertura: parcial` cuando la atribución es ambigua.
- Decisión (Codex): cada rollout aporta `(sesión, padre)`: `session_meta.payload.id` (o el UUID del nombre) y `source.subagent.thread_spawn.parent_thread_id`; se guardan en el cursor para no reabrir ficheros sin cambios (un cursor antiguo sin `sesion` se relee una vez). Con identidad localizada cuentan el hilo y sus descendientes (cualquier profundidad); identidad no localizada → atribución por proyecto y `parcial`; sin identidad, más de un árbol de sesiones con uso en la ventana → `parcial`. Formato de `thread_spawn` tomado del protocolo de Codex sin poder contrastarlo con un rollout real (prohibido leer los del usuario): si no aparece, el subagente cuenta como sesión aparte (con identidad se excluye; sin ella, `parcial`).
- Decisión (OpenCode): no hay identidad de sesión en el entorno; se agrupa por `session_v2.parent_id` (o `parentID`) si la columna existe y, si no, cada sesión es su árbol. Más de un árbol → `parcial` con aviso.
- Decisión (Claude, el caso de esta iniciativa): el dueño de la ventana es el transcript con un `tool_use` de shell (`input.command`, nunca el `prompt` de un Agent) que ejecuta `usage-meter … start … --artefacto <clave>` (clave exacta, no prefijo), con la marca de tiempo más cercana antes de `inicio + 60 s`; se busca en los 256 KiB previos al offset y en la ventana. Dueño subagente → solo su transcript (`agente`); dueño la sesión principal → su carpeta entera (`sesion`, el lote del orquestador). Sin dueño: la sesión declarada (`sesion`, `parcial` si dos subagentes con uso se solapan en el tiempo) o el proyecto (`parcial` con dos sesiones). La clave escrita como variable (`--artefacto "$K"`) no se reconoce: degrada a sesión/proyecto con su cobertura real.
- Tests ajustados: `test_resumed_sessions` (el «sibling» pasa a ser subagente del hilo: con o sin `CODEX_THREAD_ID` sigue `completa`), `test_cold_history_warns_and_includes_thread` (con identidad solo cuenta el hilo: `respuestas == 1`, `parcial` por el histórico sin índice) y `test_procedencia_medida_completa_con_subagente_y_tarifa` (el subagente vive bajo la carpeta de SU sesión, como en Claude Code). Fixture autouse en `test_usage_meter.py` y `delenv` en el de runtimes: la identidad del runtime que lanza pytest no filtra los transcripts sintéticos. `test_codex_sesiones_simultaneas_idle_thread_degrades_to_estimate` se añadió en el GREEN (criterio 4).
