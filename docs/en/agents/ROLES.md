# Role map — one role, one owner

**English** · [Español](../../agents/ROLES.md)

> This file says **who decides and who writes**. How the pieces talk to each other —flags, exit codes, files, markers and the **executable gate** of each edge— is in [`CONTRACTS.md`](CONTRACTS.md).

**Piece × responsibility** matrix: who **DECIDES** (own judgment on the result), who
**WRITES** (the artifact it owns) and who only **READS** (consults it as input, without
touching it). It comes from `ADR-011` (retired agents and merged responsibilities) — read it for the
reason behind each merge. It covers the **11 agents** in `agents/` plus the plugin's **3 orchestrators**:
`/pm-cycle` and `/dev-cycle` (commands) and the `adversarial-review` skill (it orchestrates the `reviewer` agent per lens — the same
method/executor pattern that a command applies to the agents, on a smaller scale).

> **Why `adversarial-review` counts as an orchestrator and not as "just another skill".** An
> orchestrator in this plugin is the piece that **decides a sequence** and **coordinates executor
> pieces** without implementing the final result itself. `/pm-cycle` sequences `evaluator`
> (+ optional `architect`); `/dev-cycle` sequences `planner` → `implementer` → review → `qa` →
> `documenter` → `knowledge-curator` (Phase 4-bis, optional depending on whether there are candidates);
> `adversarial-review` sequences 2-4 lenses run by `reviewer` in parallel,
> then merges and grades them. The other shared skills (`jira-sync`, `confluence-publish`,
> `roadmap-dashboard`…) do not coordinate other pieces with their own judgment: they run a procedure.

## Matrix

| Piece | Type | DECIDES | WRITES | READS (only) | Does not do |
|---|---|---|---|---|---|
| **analyst** | Agent | Which discovery technique to use in each conversation (guided interview / examples / user stories / counterexamples); when the spec is ready to ask for approval. Absorbs the discovery step (formerly the `discovery` skill, retired — ADR-011 §2). | `spec.md` (creates or refines it); its row in `docs/roadmap/README.md` is written by `roadmap-sync.py` (single owner). | The repo (light recon), `docs/CONSTITUTION.md` if it exists. | Does not estimate hours/cost (`evaluator`), does not plan tasks (`planner`), does not implement, does not approve the spec itself — the user approves it. |
| **evaluator** | Agent | Cost, effort, estimated tokens per feature; complexity and risks; recommended order if there are several. It **proposes** the go/no-go verdict; the user/orchestrator closes the gate. | `evaluation.md`; `spec.md` ONLY if it did not exist (creates it from the prompt); backlink `evaluacion:` in the spec. | `CALIBRATION.md`, `docs/knowledge/lessons/LES-*-evaluator-*`, the repo. | Does not plan tasks, does not implement, does not design architecture (`architect`), does not force the go/no-go. |
| **architect** | Agent (opt-in) | Which design options are real and comparable; which one it recommends. **It does not select the final option** — the user does, in a second pass. | `design.md`; proposal of the decision through `knowledge-curation.py propose`, with no new ADR in the legacy store; ONLY the `design:` field of `spec.md`/`improvement-plan.md` (via Edit, scope enforced by a guard hook). | `spec.md`, `evaluation.md`, `docs/knowledge/adr/`, the repo. | Does not estimate hours (`evaluator`), does not break down into tasks (`planner`), does not implement, does not reopen an `aceptada` (accepted) ADR without saying so, does not settle on the option without the user's validation; choosing a design does not approve new memory. |
| **planner** | Agent | Breakdown into phases and T-XX tasks; verifiable acceptance criteria per task; budget per phase. | `improvement-plan.md`, `tasks.md` (born from the canonical ledger); backlinks to spec/evaluation/design. | `spec.md`, `evaluation.md`, `design.md` (if it exists, respects the chosen option), the repo. | Does not implement, does not re-decide the total cost (uses `evaluator`'s as a reference), emits `plan.created` through `project-integrations.md`; the projection belongs to the chosen adapter. |
| **implementer** | Agent | How to meet each acceptance criterion with real code; when a task is `DONE`. | The **project's code** (the only agent that touches it); `tasks.md` only without a brief (criteria and evidence; with a brief it returns them and the orchestrator writes them; the scripts apply the states); `task.started` and `task.implemented` events through `project-integrations.md`, with opt-in projection per adapter. | `improvement-plan.md`, `tasks.md`, `design.md` (chosen option), `docs/knowledge/adr/` and `gotchas/`. | Does not write reference documentation (`documenter`), does not write the test report (`qa`), does not approve its own work — the two-lens review and `qa` approve it. |
| **reviewer** | Agent | ✓/✗ verdict per criterion of **its lens** (A, B, C or D); proposed grade for each gap it finds, with `fichero:línea` (file:line) and scenario. The `adversarial-review` skill is the METHOD (which lenses apply, how they are merged); `reviewer` is the EXECUTOR of one lens — it reviews without modifying the code. | Nothing in the repo: `tools: Read, Grep, Glob, Bash` (Bash only to RUN evidence, never to write); its output goes back to the skill/orchestrator, which records it in the ledger. | The diff, `improvement-plan.md`/`tasks.md`/`docs/CONSTITUTION.md` (or the declared goal, in no-ledger mode); the verdict table of the previous attempt if N > 1. | Fixes nothing, does not propose refactors, does not comment on style, does not decide what happens at the 3rd attempt (returns it to the orchestrator/user), does not publish external comments: the `adversarial-review` skill emits the event of its attempt and the adapter projects it. |
| **qa** | Agent | Green/red verdict, mechanical via `qa-gate.py` (never an impression); what remains as a manual checklist for the person. E2E is ITS responsibility; unit/integration is the shared skill `unit-tests` (used by `implementer` P5 and cited here in the report) — **with no new "tester" agent** (see the note below). | `docs/roadmap/<…>/testing/` (Markdown report, optional PDF and evidence); `task.qa-passed`/`task.qa-failed` events through the optional port. | `test-plan.md`, the running local app. | Does not implement the app, does not write unit tests, does not document the project (`documenter`). |
| **ci-triage** | Agent | Which symptom to investigate first and which reproduction tells the causes apart. | CI incident sheet in the conversation. | Matrix, revisions and local results through `suite-evidence`. | QA keeps the E2E verdict and implementer modifies the code. |
| **documenter** | Agent | Documentation structure, and the evidence/category it proposes for candidates. | Reference docs tree except roadmap/security-scan and governed memory; asks the service to `propose` for a new pending entry. | Repo and relevant memory, preserving origin/state. | Does not approve candidates or move them between states; does not persist directly or modify the legacy store; without the service it leaves the proposal pending. |
| **knowledge-curator** | Agent | Exact category, sufficiency, contradiction/high impact and approve/needs_changes/reject; asks the user on conflict/high impact. | Requests `apply_decision`/`recover` from the shared service; sole owner of the judgment and of the transitions to approved. The service persists bytes, it does not decide. | Taxonomy, approved index and relevant accepted legacy entries. | Does not export or incidentally modify the legacy store; does not approve with errors; date/score/Gold do not decide. The decider label does not authenticate native identity. |
| **nemesis** | Agent | Severity of each security finding; whether the active pentest is safe to launch (non-negotiable guardrail: local/private hosts only). | `docs/security-scan/**` (visual report + persistent memory); single root exception: add exactly `docs/security-scan/` to `.gitignore`, keeping the existing rules. | All the audited code, CVEs (WebFetch). | Does not fix findings (proposes them; remediation is an `implementer` cycle via `/dev-cycle`/`/pm-cycle`), does not run active pentests outside local/private, does not replace `unit-tests`/`api-contract` (those pieces cover coverage and contract, not vulnerabilities). |
| **/pm-cycle** | Orchestrator (command) | Go/no-go gate; whether to offer `architect` (design), the PDF brief or a compatible external container at closing. | State transitions of spec/evaluation (the CONTENT is written by `evaluator`/`architect`). | The whole initiative folder. | Does not plan, does not implement, does not test, does not document — it closes at the evaluation (explicit rule in its own `description`). |
| **/dev-cycle** | Orchestrator (command) | Mode (fast track / full), agent sequence, when to rerun review/qa, state transitions of the plan/`tasks.md`; how the `project-integrations.md` events and the `task.done` close are coordinated; whether there are knowledge candidates to curate after `documenter` (Phase 4-bis, `knowledge-services` T-06) — with an honest omission if there are none, and without an external backend ever conditioning the close. | State transitions of the artifacts (spec/plan, table in `agent-kits/dev-cycle/references/phase6-close.md`, read at closing) and reopening after a QA red; the scripts (`usage-meter.py`, `ledger-write.py`) move the task ones; emits the external close only with valid review and QA. After the close it can run `episodic-sync.py` for backends with capture enabled (E69), with a warning if it fails. | The whole initiative folder; `docs/knowledge/candidates/**` to decide whether there is something to curate. | Does not write code or documentation (delegates to the agents), does not decide the review/qa verdict (their scripts give it, `qa-gate.py`/the merge in `adversarial-review`), does not make the knowledge judgment (it belongs to `knowledge-curator`); the gate validates the contract and the service confirms persistence bound to the SHA, with no approval by closing the cycle. |
| **adversarial-review** | Orchestrator (skill) | Which lenses apply (A/B always; C security and D performance, conditional via `review-lens-select.py`); how the outputs of 2-4 `reviewer` runs are merged and graded (Critical/Important/Minor). | The `## Revisión de dos lentes — intento N` (two-lens review, attempt N) section in `tasks.md`; the review provides evidence without approving or promoting new memory; keeps historical acceptance; **emits `review.completed`/`review.gaps` for each attempt** to `project-integrations.md`, with optional projection and a single publisher. | The diff, the initiative's artifacts, the table of the previous attempt. | Does not implement or fix (that is `implementer`), does not give the green for tests (`qa`), does not log hours (that belongs to the `/dev-cycle` orchestrator, through the chosen time-logging adapter), does not decide what happens at the 3rd attempt with gaps (returns it). |

## Resolved overlaps (detail in ADR-011)

1. **`pdfy` (agent) vs the `to-pdf` skill** — same trigger, same result, zero added value in
   the "agent" layer. `pdfy` was retired; the skill invokes itself through its own `description` for
   any agent that needs to export to PDF (`qa`, `/roadmap-brief`).
2. **`analyst` (agent) vs `discovery` (skill)** — both produced the SAME `spec.md` with the SAME
   template and the SAME handoff; no other agent used `discovery` (it did not meet "shared
   by 2+", rule 3 of CONVENTIONS) and `/pm-cycle` invoked it directly, which left `analyst`'s own
   promise unmet ("when `/pm-cycle` receives a poorly defined goal"). **Merge
   by absorption**: the `discovery` checklist now lives inside `agents/analyst.md`; the
   `description` of `analyst` absorbs its triggers; `/pm-cycle` now offers `analyst`.
3. **`qa` vs a future unit test skill** — already resolved in practice (`unit-tests` skill,
   `superiority` initiative, prior to this one): E2E belongs to `qa`; unit/integration is the shared
   skill `unit-tests`, used by `implementer` (P5, optional gate through `dev.json`
   `tests.coberturaMinima`) and cited by `qa` in its report (test pyramid). **No new
   "tester" agent.** This row puts the agreement in writing so that nobody reopens it.
4. **`reviewer` (agent) vs the `adversarial-review` skill** — method (the skill, which decides which
   lenses apply and how they are merged) / executor of one lens (an agent that reviews without modifying the code) relationship. It
   already worked this way; now it is explicit in the matrix above, not only in the code.
5. **`roadmap-dashboard` vs `plugin-panel` (and `/roadmap-status`)** — two HTML generators for the
   portfolio status. **Data / presentation** relationship: `roadmap-dashboard` owns the
   **portfolio data** (scans `docs/roadmap/`, writes `dashboard.md`, `--metrics-md` and `--json`)
   and **no longer generates HTML**; `plugin-panel` owns the **presentation** (multi-page panel, with
   the Iniciativas (initiatives) page); `/roadmap-status` is the **portfolio entry point that delegates**: it writes the
   `.md` and exports the panel to `docs/roadmap/panel/`. An old `dashboard.html` is never deleted.

## Mechanical guardrail (heuristic, does not replace human judgment)

`scripts/lint_plugin.py` warns if two pieces (agent/skill/command) declare the **same quoted literal
trigger** in their `description`, normalized in lowercase and spaces (`lint_duplicate_triggers`,
`tests/test_lint_plugin.py`). It is a warning, not an error: we catch the cheapest collision (copying a
trigger from one piece to another) — the overlaps in this document used **different** phrases
that a literal match would not have found; those are still caught by human review at the
"new piece" gate of `skills/project-extensions/references/custom-agents-repo.md`.

## Prospective memory and limits (Block 23)

Architect/planner/implementer/debug-root-cause/qa/documenter/retro/bridge propose through
`agent-kits/shared/knowledge-curation.py`; the service only persists. Curator judges and applies with
the original SHA/reason/metadata. Review, design, QA, Gold and repetition do not approve memory.
A retro that runs after the Gate delivers a handoff or leaves the pending path/ID visible. The legacy store keeps
its bytes/states/authority, with no migrations or reapproval; the Constitution prevails and conflicts
require a traceable human resolution. Role labels do not authenticate the caller; native
confinement and acceptance are still pending. [Contract](../../roadmap/2026-10-07-catalog-capabilities/comparisons/memory-curation-contract.md).
