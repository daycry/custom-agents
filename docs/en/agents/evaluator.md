# `evaluator` agent documentation

**English** · [Español](../../agents/evaluator.md)

Agent that **evaluates and budgets** the cost of implementing a **specification (spec)**. It answers "how much would this cost, and is it worth doing?" — to decide, not to execute. It is the central link of the **spec → evaluation → plan** chain: first you specify, then you evaluate/decide with `evaluator`, and finally you plan the detail with `planner`.

> **Measured cost:** this agent starts/closes `usage-meter.py` on its artifact: the `generacion:` (generation) frontmatter records the REAL tokens consumed to produce it (dates = context · tokens = measurement · hours = tokens × calibrated ratio). `/roadmap-status --metrics` aggregates it as process cost.

---

## 1. Input and output

- **Input:** a spec in `docs/roadmap/<fecha>-<slug>/spec.md`. If the specification arrives **through the prompt** (or only loose requirements arrive), the agent **creates the spec first** in `docs/roadmap/<fecha>-<slug>/spec.md` (with the `spec.md` template, initial state `borrador` (draft)) and then evaluates it.
- **Output:** `docs/roadmap/<YYYY-MM-DD>-<slug>/evaluation.md` (same `<slug>` as the spec), generated from the templates in `agent-kits/evaluator/templates/` (`spec.md` and `evaluation.md`). Its row in the `docs/roadmap/README.md` index is written by `roadmap-sync.py` (single owner).
- **Bidirectional linking:** the evaluation points to its spec and, when it is created, updates the spec so that it points to the evaluation. `planner` completes the link to the plan at the handoff.

---

## 2. What the evaluation contains

The document brings together, in a fixed format: a dashboard with the totals (human effort, AI time, cost €, tokens, productivity multiplier, confidence), an executive summary, a map of the **requirements received** (with ambiguities marked), the checklist of **data needed for a complete evaluation**, the **financial assumptions**, an **evaluation block per feature** (`C-01`, `C-02`…), and — when there are several — a **comparison table** and a **recommendation** of order. It closes with the **total budget**, the cross-cutting risks and the **handoff to `planner`**.

Each feature is evaluated with: source requirement, description, complexity, effort (h) and confidence, token forecast (in/out) and cost €, impact/affected areas, dependencies, risks and unknowns.

---

## 3. Estimates

Like `planner`, it budgets on several axes: **time** (human hours), **financial cost in EUR** (`hours × rate + AI tokens`), **AI tokens** (input/output) and **AI productivity** (AI hours + supervision → total hours, hours saved, **savings %**, **multiplier ×** and equivalent FTE). The assumptions (hourly rate, model, token price, exchange rate, supervision ratio, hours/employee-month) are written down and adjustable, so the budget can be recalculated. If the current token price is not known with certainty, it is marked `⚠️ verificar` (verify) instead of inventing a figure. When the spec is ambiguous or incomplete, the agent says so, budgets under explicit assumptions and lowers the confidence.

---

## 4. Relationship with `planner`

`evaluator` does not generate the execution plan: at the end it states which features are approved for planning and refers to the **`planner`** agent, which will create `docs/roadmap/<fecha>-<slug>/` with `improvement-plan.md` + `tasks.md`. The dependency is declared in the frontmatter (`agents: [planner]`).

| | `evaluator` | `planner` |
|---|-------------|-----------|
| Question it answers | How much does it cost, and is it worth it? | How is it executed, step by step? |
| Input | spec (`docs/roadmap/<fecha>-<slug>/`) | approved evaluation/spec |
| Output | `docs/roadmap/…/evaluation.md` | `docs/roadmap/…/improvement-plan.md` + `tasks.md` |

When it creates the plan, `planner` fills in backwards the `plan:` of the spec and the **Plan** row of the evaluation, which closes the chain.

---

## 5. How to invoke it

Inside the project, in Claude Code:

- `usa el agente evaluator con docs/roadmap/<fecha>-login-magic-code/spec.md` (use the evaluator agent with this spec)
- `evaluator, presupuesta esta especificación: …` (evaluator, budget this specification; if you paste it, it creates the spec first and then evaluates)
- `evalúa el coste de estas tres características: …` (evaluate the cost of these three features)

The first time, it confirms the estimation parameters (hourly rate, model, token prices).

---

## 5-bis. Project technical memory

Before budgeting (always active, no opt-in) the agent consults two collections with `agent-kits/shared/knowledge-find.py`: the **plugin doctrine** (`--doctrina --area estimacion`: the 9 estimation/calibration lessons `LES-001…009`, which travel in `agent-kits/evaluator/assets/doctrina/` and are available from day one, also in a project without `docs/knowledge/` — `memory-retrieval` T-15/T-16) and, if the project has `docs/knowledge/`, the **project memory** (`--area estimacion --tipo lesson`), opening with `--show <ID>` only the one that applies — shared step `agent-kits/shared/knowledge-check.md`. `evaluator` only **reads** this memory: it does not write ADRs or gotchas.

---

## 6. States and priorities

The repo's **single** vocabulary (an evaluation starts in `borrador`):

States: `borrador` 📝 · `en-progreso` (in progress) 🚧 · `en-revision` (in review) 🔍 · `completado` (completed) ✅ · `cancelado` (cancelled) ❌

Priorities (default `Media`): `Baja` (low) 🟢 · `Media` (medium) 🟡 · `Alta` (high) 🟠 · `Crítica` (critical) 🔴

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
