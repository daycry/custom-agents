# Agent: reviewer (one lens, read-only)

**English** · [Español](../../agents/reviewer.md)

## Purpose
Give substance to the **lenses** of the `adversarial-review` skill with a fresh-context agent that
reviews without modifying the code: `tools: Read, Grep, Glob, Bash` (Bash only to run
tests/scripts as evidence; Write/Edit are not in Claude's list). That list is
not a complete sandbox: a shell keeps the permissions of the runtime. In Codex
0.161.0 the subagent inherits the parent's permissions; a sandbox_mode field in the TOML of its
role does not enforce read-only. OpenCode declares deny for editing tools, with
its limits documented in [INTEROP](../INTEROP.md). Before, the
lenses went to generic subagents with the parent's tools; now the reviewer is a piece with
its own tier (`opus` · `effort: high`, override in `dev.json` `modelos.reviewer`) and a fixed output contract.

## Input / output
- **Input (the skill provides it):** the lens (`A` conformity with spec/plan/constitution — and `docs-style.md`
  in prose initiatives —, `B` correctness/robustness with a domain persona, `C` security introduced by
  the diff, `D` performance of the diff), the diff/range, the artifacts (`improvement-plan.md`, `design.md` if it exists and the `task-brief.py <carpeta> --fase N` view for Lens A with a ledger) and, if
  N > 1, the table of the previous attempt and the diff since what was already reviewed (the skill's `correction-loop.md`, section 4). In every attempt it also reads the untracked files. The literal prompt comes from
  `skills/adversarial-review/references/lens-prompts.md`.
- **Output (fixed structure that the skill merges):** table per criterion ✓/✗/not verifiable with evidence
  (`fichero:línea` (file:line) or command → output), gaps graded `Critical/Important/Minor` with a concrete scenario
  (and CWE in C), what was run, and "outside my lens" to route what it saw that belongs to another lens. "No
  defects" is a valid output.

## How the chain uses it
- `adversarial-review` §2 dispatches **one Agent tool call per lens** with `subagent_type: reviewer`
  and the `model` from `model-tier.py reviewer` (if it comes from `dev.json`); the 2-4 calls run in parallel.
- **Fallback:** if the agent is not available (partial installation), the skill launches a generic
  subagent with the same prompt and notes it — degradation, not blocking.
- A user request like "review this diff" goes to the **skill** (which decides lenses, the
  `scope-check` gate, merge and trace), not to the agent directly; the agent is only the lens.

## What it does NOT do
- It does not fix, does not propose refactors, does not comment on style, does not decide what happens at the third round with findings (skill/orchestrator).
- It does not duplicate the reviewer's rationalization table: it applies it from `skills/adversarial-review/references/lentes.md`, the only part of the skill it reads (not the whole `SKILL.md`).
- It does not run a full security audit (`nemesis`) or give the green for tests (`qa`).

## Dependencies
- Skill `adversarial-review` (method, grading, reviewer's table, literal prompts).
- `agent-kits/shared` fragments: `personas/`, `docs-style.md`, `constitution-check.md`, `output-discipline.md`.

## Common technical context

Apply `agent-kits/shared/capability-check.md` with your role and the package/areas of
the task. The selection shares criteria and scenarios from the ledger; consult
only the relevant maps/references. Stack-practices consolidates PHP/CodeIgniter,
Python and React. The role's methods, artifacts and gates keep their owner.
Without an available selector or guide, warn about the limit and continue with the task
contract; do not confuse selection with execution, tools or permissions.

## Context and reads

Apply the [shared discipline](../../../agent-kits/shared/read-discipline.md):
reuse current navigation, consult relevant sources and keep all the
role's criteria and gates. Receipts do not replace analysis, approval or tests.
[Measurement and examples](../TOKEN-EFFICIENCY.md).
