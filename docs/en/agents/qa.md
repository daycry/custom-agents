# `qa` agent documentation

**English** · [Español](../../agents/qa.md)

Agent that **audits a plan** by running its E2E tests with **Playwright** against the local app. It captures evidence and delivers an **md + pdf** report with a manual checklist. The green/red verdict **is not an impression**: scripts with exit codes give it.

```mermaid
flowchart LR
    IN["test-plan.md<br/>(E2E-xx · M-xx · API/A11Y opt-in)<br/>+ [GWT] criteria from the spec"] --> G1["deterministic gates:<br/>ledger-lint · coverage-check"]
    G1 --> RUN["Playwright<br/>(local hosts only)"]
    RUN --> V{"qa-gate.py<br/>exit code"}
    V -->|green| OK["md+pdf report<br/>→ handoff to documenter"]
    V -.->|"red (max. 3;<br/>on the 3rd, debug-root-cause)"| BACK["back to implementer"]
    style OK fill:#e8f5e9,stroke:#81c784
    style BACK fill:#fdecea,stroke:#ef9a9a
```

---

## 1. Input and output

- **Input:** an initiative in `docs/roadmap/<fecha>-<slug>/` (`<fecha>` = date) with its `test-plan.md` (automatic `E2E-xx` blocks and manual `M-xx` blocks, which `planner` generates), plus the **local URL** of the running app.
- **Output:** `docs/roadmap/<fecha>-<slug>/testing/` with `report.md` and an optional PDF, `screenshots/` and `raw/` (results.json + traces).

---

## 2. How it works

`planner` defines the tests in `test-plan.md`; `qa` runs them. From the ledger it reads the index of all the criteria and the view of each phase it tests (`task-brief.py --fase N`; the whole ledger when it has no `## Fase N`); the gates always read the complete file. Before anything else it runs two **deterministic gates**: `ledger-lint.py` (consistent ledger) and `coverage-check.py` (criteria↔tests coverage — it includes the spec's **`[GWT]` criteria**: each `- [ ] [GWT] CA-XX — Dado…, Cuando…, Entonces…` (Given…, When…, Then…) must have its E2E block; an uncovered GWT is red). Then it translates each `E2E-xx` scenario into a Playwright test (the `[GWT]` ones translate 1:1: Dado→setup, Cuando→actions, Entonces→assertions), runs them against the local URL, captures screenshots and collects results as JSON. **`qa-gate.py` issues the green/red verdict** on that JSON (green ⟺ consistent `stats`, 0 failures, 0 unjustified flaky tests, 0 interrupted, ≥1 test executed). The counts come from the results of each test; the `stats` summary is only compared with Playwright's `computeTestCaseOutcome` rule and, if it is missing, contradicts them or its values are not integers ≥ 0, the verdict is NO-VERDE (not green). A flaky test is justified by its identity `fichero::describes::título::proyecto` (file, describes, title, project; the one that `flaky_sin_justificar` lists); a justification that matches more than one execution, such as `fichero::título` with mobile and desktop, is rejected as ambiguous; the repetitions of `--repeat-each` share an identity and one justification covers them. The report includes the global state, the result per scenario with screenshots, the manual `M-xx` checklist and task→result traceability; the PDF is optional: it is generated with `to-pdf` when available and requested; without the module/engine, qa delivers Markdown without blocking the gates.

QA gives the orchestrator the verdict, the exit codes of the gates and the evidence paths, and hands off to `documenter` on green. The orchestrator controls the transitions: plan/tasks to `completado` (completed) in Phase 6 and spec to `implementada` (implemented) only after documentation and `retro-gate.py` with exit 0. A standalone QA invocation reports that this closeout is pending. On red, it identifies the affected tasks so that the orchestrator returns them to `en-progreso` (in progress).

**Initiative without UI (`test-plan: n/a (sin UI)`).** When `improvement-plan.md` (or, on the fast track, the lightweight `tasks.md`) declares that marker in its frontmatter, there is no `test-plan.md` **by design**: `qa` runs only its two deterministic gates (`ledger-lint.py` and `coverage-check.py`, which recognizes the marker and exits with 0 and says so), leaves ONE line in the report — «sin UI por diseño» (no UI by design) — and finishes; no Playwright, no URL, no request to regenerate anything. The `[GWT]` criteria of a spec without UI are not covered with E2E: `coverage-check` lists them so that the review sees them, and their evidence is the `Verificación` (verification) field of the task that closes them in `tasks.md`. Without the marker **and** without `test-plan.md`, there is **one** warning —with the command that sets the marker— and `qa` finishes: it is not a loop. Two more warnings from the same JSON go to the report when they appear: **`marcador_no_canonico`** (the marker exempts, but when it is written with capitals, a tab, a double space or quotes, the `grep -F` of the literal does not find it and the rest of the chain does not see it) and **`rutas_ui_degradado`** (the diff was not inspected: no `git`, outside a repo, with a `.git` present whose `git rev-parse` fails —broken config, `safe.directory`, corrupt repo: the reason quotes git's stderr—, no determinable base, or a base that gives no diff —`HEAD` on the main branch—; in that case only the declared scope was inspected, and that does not mean "there is no interface"). The "paths that look like interface" are read from the diff and from the `Archivos` (files) fields: a folder declared WITHOUT a trailing slash (`src/components`, `frontend`) counts if it really is a directory —the same question to the file system that `scope-check.casa()` asks—, and when the only clue is the folder name, the extension must be an interface one (`db/views/v.sql`, `templates/mail.json` or `assets/fuente.ttf` are data, not views). Decision: `ADR-017`; gap E1 of [`CONTRACTS.md`](CONTRACTS.md). The detail of this mode lives in [`sin-ui.md`](../../../agent-kits/qa/references/sin-ui.md), which `agents/qa.md` reads only when the plan declares the marker (plugin-audit-2 T-22).

---

## 3. Requirements and guardrail

- **Node** on the machine. Playwright + Chromium are installed **outside the repo** in `~/.claude/tool-cache/qa/`, with **prior permission** (heavy download) — the same opt-in pattern as `nemesis`.
- **Guardrail:** E2E tests only run against **local/private** hosts (`localhost`, `127.0.0.1`, `*.test`, private networks). An external URL is rejected, with the same rules as in [`nemesis`](nemesis.md#which-targets-are-accepted), including the characters you must encode. Playwright receives the rebuilt URL, so `localhost:3000` without a scheme also works. The starting URL is checked: during the test, the app can load resources from external hosts or redirect to them, as in a normal browser.

- **Skills without the `Skill` tool:** the agent body gives the paths `skills/unit-tests/SKILL.md` and `skills/to-pdf/SKILL.md` (valid in Claude Code, Codex and OpenCode); `tests/test_agent_tools_skill.py` watches it.

---

## 4. Relationship with `planner`

`planner` generates `test-plan.md` (and the **Cubre (tests)** labels, "covers (tests)", in the UI tasks); `qa` consumes it. With `test-plan: n/a (sin UI)`, it applies the no-UI mode described above. Without that marker and without `test-plan.md`, it reports once that `planner` must generate it and finishes the audit.

---

## 5. How to invoke it

Inside the project, in Claude Code:

- `usa el agente qa contra https://miapp.test` ("use the qa agent against https://miapp.test")
- `qa, audita el plan docs/roadmap/2026-07-09-mi-feature con la app en http://localhost:8080` ("qa, audit the plan … with the app at …")
- `prueba la UI con Playwright y genera el informe` ("test the UI with Playwright and generate the report")

The first time it asks for permission to install Playwright/Chromium and confirms the local URL.

---

## 5-bis. Project technical memory

Look up relevant memory with `agent-kits/shared/knowledge-check.md`: accepted legacy and
approved entries keep their states/authority; proposals are not applied as doctrine. A confirmed flaky/debugging pattern is proposed with result and evidence; green QA does not approve knowledge.
Use `agent-kits/shared/knowledge-curation.py propose --root <proyecto> --filename <nombre.md>
--producer qa` with Markdown on stdin and JSON output. The service redacts, creates only pending entries
without `estado` and returns path/SHA. It does not write or promote new entries in legacy. Without the service,
report it as pending and do not fall back to Write/Edit. Curator decides; `apply` persists tied to the original SHA,
with a reason and valid metadata. Conflict/high impact requires human resolution, not a date.
[Contract](../../roadmap/2026-10-07-catalog-capabilities/comparisons/memory-curation-contract.md).

---

## 6. Kit (`agent-kits/qa/`)

- `runner/` — Playwright project (config with JSON reporter + screenshots + traces; `tests/E2E-example.spec.mjs` as a pattern).
- `lib-guardrail.sh` — local-only gate for the URL.
- `qa-gate.py` — **deterministic verdict** green/red on `results.json` (exit code; with tests): counts from `results[]`, `stats` only compared, flaky justifications by unique identity.
- `coverage-check.py` — criteria↔tests coverage: `tasks.md` ↔ `test-plan.md` ↔ `[GWT]` criteria from the spec (with tests).
- `templates/report.md` — report template.

## Common technical context

Apply `agent-kits/shared/capability-check.md` with your role and the package/areas of
the task. The selection shares the ledger's criteria and scenarios; read
only the relevant maps/references. Stack-practices consolidates PHP/CodeIgniter,
Python and React. The role's methods, artifacts and gates keep their owner.
If no selector or guide is available, warn about the limit and continue with the
task contract; do not confuse selection with execution, tools or permissions.

## Optional per-project integrations

The role uses `project-integrations.md` for its events and requires neither Jira nor Confluence. See the [detailed workflow](../guides/core-workflows.md) and the [project adapters](../CUSTOMIZATION.md). The remote destination, receipts and permissions belong to the adapter; the local gates keep their owner.

## Context and reads

Apply the [shared discipline](../../../agent-kits/shared/read-discipline.md):
reuse current navigation, read relevant sources and keep all the
criteria and gates of the role. Receipts do not replace analysis, approval or tests.
[Measurement and examples](../TOKEN-EFFICIENCY.md).
