# Agent: analyst (requirements gathering and discovery)

**English** · [Español](../../agents/analyst.md)

## Purpose
Turn a vague idea or request into an **approved specification**, through conversation. It is the
human entry point of the chain: it sits down with the person, asks good questions and leaves a solid `spec.md`
**in a fixed format** so that `evaluator` can budget it. It does not estimate, plan or implement.
**Single entry door** to discovery (`docs/agents/ROLES.md`, `ADR-011`): there was a parallel
`discovery` skill that produced the same `spec.md` with the same handoff; it was retired as redundant
and its checklist now lives inside this agent.

> **Measured cost:** this agent starts/closes `usage-meter.py` on its artifact: the `generacion:` (generation) frontmatter records the REAL tokens consumed to produce it (dates = context · tokens = measurement · hours = tokens × calibrated ratio). `/roadmap-status --metrics` aggregates it as process cost.

## Input / output
- **Input:** an idea, request or loose requirements (by chat), or an existing `spec.md` to refine.
- **Output (invariant):** `docs/roadmap/<fecha>-<slug>/spec.md` with the **`spec.md` template of the `evaluator` kit** — context/goal, users, scope in/out, acceptance criteria, constraints, data/integrations and assumptions/unknowns. The initiative enters `docs/roadmap/README.md` with `roadmap-sync.py` (single owner of the row).

## How it works
It covers 8 internal dimensions (goal, users, scope in/out, success criteria,
constraints, data/integrations, assumptions/unknowns) **choosing the technique** for each case:
guided interview (default), concrete examples, user stories/scenarios, counterexamples and limits
("what if…?", "what must it NOT do?") and rephrasing to detect contradictions. One question per
turn, plain language, it prioritizes what moves cost/risk, and what the user does not know is recorded
as an **unknown** (it is not invented).

## Approval gate
It presents an executive summary of the spec and asks for explicit approval. With changes, it iterates (the spec stays
`borrador` (draft)); once approved → spec to **`aprobada`** (approved) and **handoff to `evaluator`** (or `/pm-cycle`, which
chains it). The analyst never budgets.

## Dependencies
- `spec.md` template of the `agent-kits/evaluator` kit (the discovery checklist is internal, see above).
- Handoff to the `evaluator` agent.
- Optional external documentation when it writes in `docs/`: the `docs.changed` capability of `project-integrations.md`.

## Place in the chain
`analyst` (WHAT, approved) → `evaluator` (HOW MUCH) → `planner` (HOW) → `implementer` → `qa` →
`documenter`. `/pm-cycle` offers it when the goal arrives poorly defined; it is also the
remediation route when `nemesis` proposes turning findings into initiatives.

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
