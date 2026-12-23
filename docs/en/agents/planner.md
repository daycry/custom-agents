# `planner` agent documentation

**English** · [Español](../../agents/planner.md)

Agent that turns a request ("I want to do X") — or an **approved spec/evaluation** — into a **detailed and budgeted implementation plan**. It does not implement: it plans. Its output is two Markdown files per plan, saved in the project's `docs/roadmap/`.

> **Measured cost:** this agent starts/closes `usage-meter.py` on its artifact: the `generacion:` (generation) frontmatter records the REAL tokens consumed to produce it (dates = context · tokens = measurement · hours = tokens × calibrated ratio). `/roadmap-status --metrics` aggregates it as process cost.

It is the last link of the **spec → evaluation → plan** chain: when the plan comes from a spec/evaluation, it references them (**Spec** and **Evaluación** rows of `improvement-plan.md`) and, when it is created, **updates backwards** the `plan:` of the spec and the **Plan** row of the evaluation. It shares `<slug>` with them.

---

## 1. What it produces

For each plan it creates a folder `docs/roadmap/<YYYY-MM-DD>-<slug>/` with two files in a fixed format:

| File | Content |
|---------|-----------|
| `improvement-plan.md` | Dashboard, estimate per phase, financial budget, token forecast, executive summary, goals, required data, impact analysis, architectural changes, files, dependencies, acceptance criteria, risks and mitigations, success metrics, changelog. |
| `tasks.md` | Progress summary + phases, with each task structured: description, state, time, token/cost forecast, dependencies, type (optional and **free**, with no closed list — e.g. `frontend/backend/db/devops/test/docs` — it activates the persona of the subagent dispatch), files, acceptance criteria (checkboxes) and subtasks. |

The base templates live in `agent-kits/planner/templates/` and are the canonical format: the agent copies and fills them, it does not improvise another format.

**Initiative without UI.** `test-plan.md` is only generated if there is an interface. When there is none, the planner **does not silently omit the file**: it writes `test-plan: n/a (sin UI)` (without UI) in the frontmatter of `improvement-plan.md` (exact literal, next to `design:`). `/dev-cycle` (Phase 3, to invoke `qa` in no-UI mode) and `qa` itself (`coverage-check.py` recognizes it) read that marker to finish cleanly instead of asking for a test plan that will never exist. Decision: `ADR-017`; gap E1 of [`CONTRACTS.md`](CONTRACTS.md).

---

## 2. Estimates it calculates

What sets the agent apart is that it **budgets** the plan on several axes:

- **Time** — human hours per task and per phase, with a confidence level (Alta/Media/Baja: high/medium/low).
- **Financial cost (EUR)** — `(hours × rate) + AI token cost`. The hourly rate is configurable (default `50 €/h`).
- **AI tokens** — input/output forecast per phase, with the assumed model and prices declared as adjustable assumptions.
- **AI productivity (human vs. AI)** — AI hours (execution) + human supervision → total hours, hours saved, **savings %**, **multiplier ×** and equivalent FTE. It shows how much faster the work is with AI than by hand.

The assumptions (rate, model, token price, USD→EUR exchange rate) are written in the plan itself, so the budget can be recalculated if prices change. If the current token price is not known with certainty, the agent marks it `⚠️ verificar` (verify) instead of inventing a figure.

---

## 3. Workflow

1. **Intake** — understands the request; asks only what is blocking and fills in the "Datos necesarios para un informe completo" (data needed for a complete report) checklist.
2. **Recon** — explores the repo (Read/Grep/Glob) to base the impact on real paths and modules.
3. **Breakdown** — phases → tasks with ID `T-01`, `T-02`…
3-bis. **Full scope in `Archivos`** (files) — the field does not list only what is edited by hand: if the task touches `commands/`, `agents/` or `hooks/` it carries the pattern `interop/**` (what is **generated**, which `implementer` regenerates with `scripts/export-interop.py` and Lens A checks with `--check`), and it carries the pieces that **describe** what is touched, copied from the «Piezas que describen» (describing pieces) column of [`CONTRACTS.md`](CONTRACTS.md) instead of being improvised per task. They are edges E2 and E3 of that matrix, and whoever skips them meets them later as a scope gap in `scope-check.py`. Since plugin-audit-2 T-22 the generic agent only carries the project rule ("what is generated and what describes it, in the same task"); the exact recipe of this repository lives in [`custom-agents-repo.md`](../../../skills/project-extensions/references/custom-agents-repo.md), so a consumer project does not load rules that do not apply to it. Form of the entries that `scope-check.py` reads: a path with spaces goes whole between backticks and contains a `/` (`docs/User Guide.md`; at the root, `./Guía de uso.md`); a rename declares source and destination; and the braces of an entry cannot generate more than 1024 patterns (otherwise, exit 2): for more, use a glob or a folder.
4. **Estimation** — time, tokens and cost per task/phase, with a declared method.
5. **Writing** — fills in the two templates (replaces placeholders, removes guide comments).
6. **Closing** — writes the files (the `docs/roadmap/README.md` row is written by `roadmap-sync.py`, single owner) and summarizes path, time, cost, tokens and number of tasks.

---

## 4. How to invoke it

Inside the project, in Claude Code:

- `usa el agente planner` (use the planner agent)
- `planner, prepara un plan para añadir autenticación 2FA` (planner, prepare a plan to add 2FA authentication)
- `genera un plan de refactor del módulo de caché` (generate a refactoring plan for the cache module)

The first time, it confirms the estimation parameters (hourly rate, model, token prices). The plans are saved in `docs/roadmap/<fecha>-<slug>/`.

---

## 4-bis. Project technical memory

It consults relevant memory with `agent-kits/shared/knowledge-check.md`: accepted legacy entries and
approved entries keep their states/authority; proposals are not applied as doctrine. A design decision that closes an alternative and crosses the threshold is proposed with sources from the plan.
Use `agent-kits/shared/knowledge-curation.py propose --root <proyecto> --filename <nombre.md>
--producer planner` with Markdown through stdin and JSON output. The service redacts, creates only a pending entry
without `estado` (state) and returns path/SHA. It does not write or promote new entries in the legacy store. Without the service,
it reports the item as pending and does not fall back to Write/Edit. Curator decides; `apply` persists bound to the original SHA,
with a reason and valid metadata. Conflict/high impact require human resolution, not a date.
[Contract](../../roadmap/2026-10-07-catalog-capabilities/comparisons/memory-curation-contract.md).

---

## 5. Key rules

The agent does not implement or touch the code: it only reads the project and writes inside `docs/roadmap/`. Every figure has a method or assumption behind it; what cannot be verified is marked instead of invented. The format is always that of the two templates, with valid Markdown (blank line before lists and after headings, real checkboxes). Task IDs are stable and, when a plan is updated, its files are edited and a line is added to the changelog instead of duplicating folders. A new rule since the contract matrix: **whatever describes a piece is updated in the SAME task that touches it** (edge E3), so those paths go in `Archivos` from the plan onwards — they are not work for later, and that is why the planner's DoD checks them.

---

## 6. States

**Single** vocabulary for plan, phase and task (a newly generated plan/task starts in `borrador`):

`borrador` (draft) 📝 · `en-progreso` (in progress) 🚧 · `en-revision` (in review) 🔍 · `completado` (completed) ✅ · `cancelado` (cancelled) ❌

**Priorities** (four levels with color, default `Media`):

`Baja` (low) 🟢 · `Media` (medium) 🟡 · `Alta` (high) 🟠 · `Crítica` (critical) 🔴

## Common technical context

Apply `agent-kits/shared/capability-check.md` with your role and the package/areas of
the task. The selection shares criteria and scenarios from the ledger; consult
only the relevant maps/references. Stack-practices consolidates PHP/CodeIgniter,
Python and React. The role's methods, artifacts and gates keep their owner.
Without an available selector or guide, warn about the limit and continue with the task
contract; do not confuse selection with execution, tools or permissions.

## Optional integrations per project

The role uses `project-integrations.md` for its events, without requiring Jira or Confluence. See the [detailed workflow](../guides/core-workflows.md) and the [project adapters](../CUSTOMIZATION.md). The remote destination, receipts and permissions belong to the adapter; the local gates keep their owner.

## Context and reads

Apply the [shared discipline](../../../agent-kits/shared/read-discipline.md):
reuse current navigation, consult relevant sources and keep all the
role's criteria and gates. Receipts do not replace analysis, approval or tests.
[Measurement and examples](../TOKEN-EFFICIENCY.md).
