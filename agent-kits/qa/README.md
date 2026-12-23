# agent-kits/qa — toolkit privado del agente `qa`

Ejecuta E2E con Playwright contra la app local y produce el informe. Uso interno del agente `qa`.

- `runner/` — proyecto Playwright base: `package.json`, `playwright.config.mjs` (**modo estricto**: `retries: 2` con detección de flaky, `forbidOnly`, timeout configurable `QA_TIMEOUT_MS`, reporter JSON + capturas + trazas, solo Chromium) y `tests/E2E-example.spec.mjs` (plantilla que el agente adapta por cada `E2E-xx`).
- `lib-guardrail.sh` — gate local-only para la URL objetivo: misma decisión que la copia de `nemesis` (lo asegura `tests/test_active_tools_reach_only_local_hosts.py`). Acepta `http(s)://host[:puerto][/ruta]` sin credenciales, solo con hosts locales o privados; rechaza lo demás con código 3. Solo comprueba la URL de partida: durante la prueba, la app puede cargar recursos o redirigir a hosts externos, como en un navegador normal.
- `qa-gate.py` — **veredicto determinista**: parsea `results.json` y decide verde/rojo por exit code (0 failed y 0 flaky sin justificar; justificaciones con `--justify fichero.json`). La ausencia de evidencia es rojo. Los recuentos salen siempre de los `results[]` de cada test: un bloque `stats` ausente, que no sea de enteros ≥ 0 o que los contradiga según `computeTestCaseOutcome` de Playwright (un `skipped` no esperado es didNotRun) da NO-VERDE. Cada ejecución se identifica como `fichero::describes::título::proyecto`; una justificación que nombra a más de una (p. ej. `fichero::título` con móvil y escritorio) se rechaza como ambigua y sale en `justificaciones_ambiguas`; las repeticiones de `--repeat-each` comparten identidad y una justificación las cubre. Tests en `tests/test_qa_gate.py`.
- `coverage-check.py` — **puerta de cobertura** criterios↔tests: cruza el campo «Cubre (tests)» de `tasks.md` con los bloques del `test-plan.md`; referencias rotas = error, tareas sin cobertura y tests sin referenciar = avisos para triage.
- `templates/report.md` — plantilla del informe de QA (resultados + evidencias + checklist manual).
- `references/e2e-evidence.md` — cómo escribir specs estables (localizadores accesibles, aserciones web-first, sin `waitForTimeout`/`networkidle`), flaky y cuarentena visibles, baseline visual con entorno fijado y clasificación de cada resultado. Se lee en P3 y al redactar el informe.

Playwright + Chromium se instalan **fuera del repo**, en `~/.claude/tool-cache/qa/`, con **permiso previo** (descarga pesada). La salida va a `docs/roadmap/<fecha>-<slug>/testing/`. El PDF se genera con la skill compartida `to-pdf`.

**Documentación completa:** [`docs/agents/qa.md`](../../docs/agents/qa.md)
**Convención del repo:** [`docs/CONVENTIONS.md`](../../docs/CONVENTIONS.md)
