> Advanced reference. Start with the [step-by-step handbook](../CUSTOMIZATION.md). This chapter keeps the implementation and configuration contracts.

# 2. Detailed core workflows

**English** · [Español](../../reference/core-workflows.md)

Each workflow states who starts it, who acts, what it needs and what it leaves behind.
Skills are activated according to the work; a list of applicable skills does not mean
preloading them all. Agents are dispatched with the runtime's actual IDs.

## W-01. Prepare a project

**Trigger:** someone in charge wants to start using the product in a repository.
**Commands:** `/setup`, and `/doctor` for the diagnosis before or after.
**Agent:** the thread running the command; no extra onboarding agent is needed.
**Skills:** `rates-verify` and `unit-tests` if the user chooses their options.
**Tools:** local reads and writes; official pricing sources when requested.

| Step | Actor and action | Input/configuration | Output or gate |
|---|---|---|---|
| 1 | Orchestrator identifies the project and installation | Explicit root and runtime | Correct scope; no configuration taken from another project |
| 2 | `/doctor` reviews what exists if it was already configured | Bundle and the project's `.claude/` | Report of problems and actions; does not reconfigure by itself |
| 3 | User confirms financial parameters | Rates template and hourly rate/working day/supervision | `.claude/rates.json`; unverified prices are flagged |
| 4 | User chooses external functions, or none | Tracking, documentation or other functions | `.claude/integrations.json` with bindings or an empty list |
| 5 | Adapter defines its preferences, without publishing | Destination, granularity, permissions, statuses | Provider settings; credentials outside Git |
| 6 | User chooses discipline and permanent criteria | TDD, worktrees, subagents, constitution | `.claude/dev.json`, and a constitution if approved |
| 7 | Orchestrator shows observability/model options | Setup and runtime options | Only accepted choices are changed |
| 8 | The configuration is validated and summarized | Integration router and doctor | Configured; connectivity and permissions stay unverified until checked |

**Example request:** "Configure this project for local work, TDD and coverage; do not
connect external tools for now". The result includes no accounts, publications, new remote
tasks or automatically installed MCP servers. A corrupt configuration is reviewed; it is
not deleted to ask everything again.

## W-02. From an idea to a product decision

**Trigger:** "We need request approval; prepare the proposal".
**Command:** `/pm-cycle <objective>`.
**Agents:** optional analyst, evaluator and optional architect after the go.
**Skills:** `research-first` when a solution is compared; `code-health` for evidence of
debt; `rates-verify` when needed. Stack context and memory on demand.
**Tools:** repository search and reads, estimation/measurement scripts, document writes;
official browsing when research is needed.

| Step | Owner | Work and artifact | Decision/handoff |
|---|---|---|---|
| 1 | Orchestrator | Reuses or creates the initiative folder | Does not duplicate an existing initiative |
| 2 | Analyst, if there is ambiguity | Clarifies users, permissions, scope, exclusions and criteria; produces the spec | User reviews verifiable requirements |
| 3 | Evaluator | Reads code and requirements; evaluates effort, cost, tokens, complexity and risks | `evaluation.md` in review; estimated figures identified |
| 4 | User | Decides go, revise or no-go | Approved spec/completed evaluation, iteration or recorded cancellation |
| 5 | Architect, if a design is chosen | Compares options and their consequences; user chooses | Approved `design.md` and linked decision |
| 6 | Orchestrator | Summarizes the decision and offers `/dev-cycle` on the same folder | The PM cycle ends here; it does not implement automatically |

For the example, the spec must clarify who can approve, what happens to a request that is
already resolved, what audit trail is kept and how a rejection without a reason is checked.
"Approval screen" is not enough as an acceptance criterion.

**Integrations:** an external container is prepared only if the user asks for it and an
adapter compatible with `plan.container` exists. The tasks are not all created during the
evaluation. `docs.changed` can project approved documentation according to the binding and
its policy; it does not replace the go/no-go gate.

## W-03. Select capabilities and plan

**Trigger:** running an initiative is approved.
**Commands:** `/work-context` to get to know the project; `/dev-cycle <initiative>` to go
through the cycle. An already approved spec/evaluation is reused.
**Agent:** planner, with the chosen design when there is one.
**Skills:** `stack-practices`, `backend-practices`, `frontend-quality`,
`delivery-practices`, `api-contract`, `dependency-upgrade` or `research-first`,
depending on the manifests and the objective; `roadmap-dashboard` for portfolio data.

| Step | Component | Concrete work | Output and check |
|---|---|---|---|
| 1 | Shared context | Inspects manifests/versions and the task area | IDs and provenance of relevant capabilities |
| 2 | `project-pieces.py` | Inventories declared agents, skills, personas, tools and MCP | Extension references; availability still unverified |
| 3 | Planner | Turns criteria into phases and `T-XX` tasks | `improvement-plan.md` and `tasks.md` in the same folder |
| 4 | Planner | Sets description, type, files, acceptance and verification per task | Concrete, checkable scope; estimates identified |
| 5 | Planner | Records the chosen capabilities/extensions and scenarios | Implementer, reviewer and QA share the same contract |
| 6 | Ledger scripts | Validate the structure and consistency of the plan | `ledger-lint.py` without errors before execution |
| 7 | User/orchestrator | Reviews the plan and its dependencies | The work to be executed is approved |
| 8 | Optional adapter | Receives `plan.created`/`plan.export` | Preview of task/phase and destination; creation only when authorized |

Example breakdown: Phase 1, permissions and model; Phase 2, API and UI; Phase 3,
verification and documentation. Each task keeps its acceptance criteria even if you choose
one remote issue per phase. The external tool does not reduce that detail in the ledger.

## W-04. Implement, review and check a task

**Trigger:** approved plan and a task ready to start.
**Command:** `/dev-cycle` coordinates; review and QA are not run as if they were the same role.
**Agents:** implementer, independent reviewers and qa.
**Skills:** `tdd` when enabled; the selected stack guides; `adversarial-review`,
`unit-tests` and `debug-root-cause` when applicable.
**Tools:** editor, shell, the project's official runner, ledger/measurement/gate scripts;
Playwright for applicable E2E, without inventing visual tests where there is no UI.

| Step | Owner | Action | Evidence and optional external effect |
|---|---|---|---|
| 1 | Orchestrator | Selects a task and a bounded brief; applies normal/lite mode and the chosen delegation | Scope, persona, capabilities and extensions of that task |
| 2 | Implementer without a brief; orchestrator with a brief | Opens the measurement with `usage-meter.py start`; the script moves the task to `en-progreso` | `tasks.md`; event `task.started` |
| 3 | Implementer + TDD skill | Observes a red test before the code when TDD applies | Case, failure and date; a fixture failure does not count as a product red |
| 4 | Implementer; the orchestrator closes it when there is a brief | Implements, runs the declared verification and closes the measurement; the script moves the task to `en-revision` | Actual command and result, files and measurements; `task.implemented` |
| 5 | Review skill | Checks scope and selects lenses A/B and conditional C/D | Lens A: conformance; B: defects; C: security; D: performance |
| 6 | Reviewers | Inspect with fresh context and provide scenarios/evidence | Graded findings; they do not edit the code they review |
| 7 | Review skill | Arbitrates findings and rebuttals and records the attempt; the script marks the task `completado` if it is clean or returns it to `en-progreso` if there are gaps | Verdicts per criterion; `review.completed` or `review.gaps` |
| 8 | Implementer | Fixes valid findings with a dedicated regression test | New reviewable change; does not dismiss feedback without evidence |
| 9 | QA | Runs applicable tests and the official runner/gate | `testing/`, count, screenshots if applicable and the result of `qa-gate.py` |
| 10 | QA | Returns the verdict to the orchestrator | `task.qa-passed` or `task.qa-failed`; does not move to Done by itself |
| 11 | Orchestrator | Checks review without gaps, green QA and, with `scope-check.py --desde-qa`, that the code is the one QA tested; if QA is red, reopens the task | Allows the acceptance to be projected; emits `task.done` with evidence |

The implementer provides criteria and evidence: with a brief it returns them in its report and
the orchestrator records them; without a brief it records them. It does not decide final acceptance of the
delivery. The orchestrator's gate checks both verdicts before projecting Done. The ledger's
allowed statuses are not extended by hand to imitate every column of an external board.

**If something fails:** the correction cycle is bounded. After three red QA results, one
pass of `debug-root-cause` is run, with reproduction, isolation, a tested hypothesis and a
proposal. The diagnosis is presented and the user decides whether to continue, replan or
cancel. Coverage is not lowered and the gate is not falsified in order to close.

**If the integration fails:** the local result is kept and the pending external operation is
reported. An uncertain creation or comment is not repeated without first finding out whether
the provider received it. A problem with the board does not turn a red review green, nor does
it force you to repeat an already valid test without a reason.

## W-05. Close a phase and deliver the initiative

**Trigger:** the tasks of a phase have their evidence and required gates.
**Command:** the closure of `/dev-cycle`; `/retro` for the learning step of the ritual.
**Agents:** implementer verifies the phase; documenter maintains documentation;
knowledge-curator judges knowledge proposals when there are any.
**Skills:** `changelog-sync`, `roadmap-dashboard`, `knowledge-services` only with opt-in;
`to-pdf` when a document is requested and the module/tool are available.

| Step | Owner | Work | Result or gate |
|---|---|---|---|
| 1 | Implementer/orchestrator | Verifies the phase criteria and progress summary | Consistent ledger; no hidden unresolved task |
| 2 | Implementer | Emits `phase.completed` | Publishable documentation of the phase, once per revision |
| 3 | Documenter | Updates the documents that own the changes, with tests green | Indexes, guides and examples consistent with the product |
| 4 | Producers/curator | Propose and judge knowledge with evidence | Candidates separate from approved; no automatic promotion |
| 5 | Orchestrator | Verifies branch, own changes and tests before Git, and closes the ledger with `roadmap-sync.py --cerrar` | Commits and PR according to the project's approved flow |
| 6 | User/CI | Delivery review and required checks | A push is not confused with green CI or deployment |
| 7 | Changelog-sync | Generates notes from the tasks of the closed ledger | User-facing changes; does not invent scope or a version number |
| 8 | Retro | Compares estimated/actual, failures and decisions | `retro.md` and calibration, with missing data explicit |
| 9 | Orchestrator | Closes statuses only when `retro-gate.py` opens the gate | Completed plan/implemented spec according to the contract |

Publishing a release and deploying are separate operations, subject to the repository's flow.
Asking for a PDF or closing tasks does not by itself authorize a release. External publication
of docs excludes sensitive evidence according to the adapter's policy; attaching a PDF is
another operation, not an implicit effect.

## W-06. Make a small change through the quick path

**Trigger:** a defined, contained change that needs no discovery or design.
**Entry:** the `quick-implement` skill or the quick path of `/dev-cycle`.
**Agents:** implementer, review and QA; documenter only when the flow requires it.
**Skills:** the implementation and quality skills of W-04, without skipping the chosen TDD.

The orchestrator creates a lightweight ledger with one phase, minimal tasks, criteria and
verifications. It skips the extensive spec/evaluation/plan; it keeps adversarial review and
QA. The same circuit of evidence and external events is used. A change with uncertain
requirements or several structural decisions goes back to the ordinary cycle. This path is
not chosen to save a mandatory test.

## W-07. Consult portfolio and drift, and resume work

| Need and command | Actor/skill | Reads or produces | Limit and next step |
|---|---|---|---|
| `/pm-backlog` | PM role; data from `roadmap-dashboard` | Portfolio evaluations and priorities | Prioritizing neither implements nor silently cancels tasks |
| `/roadmap-status` | `roadmap-dashboard`, and `plugin-panel` if available | Local ledgers; summary/panel | Local snapshot, not dispatch or live processes |
| `/roadmap-brief` | `roadmap-dashboard`; optional PDF | Executive summary and budget | Source and date visible; does not invent measurements |
| `/roadmap-status --metrics` | `roadmap-dashboard` | Estimated versus actual | Missing data stays missing; clock time is not AI effort |
| `/roadmap-live` | Tracking adapter with `task.read` | Remote status at that moment | Does not modify the ledger or promise constant polling |
| `/spec-drift` | Comparison command | Spec, plan, code and evidence | Presents deviations; does not rewrite approved scope by itself |
| `/work-resume` | Progress and history composer | Current ledger, reviews and selected session | History does not replace the current status; an ambiguous selection is clarified |
| `/plugin-catalog` | `plugin-panel`, optional catalog module | Bundle and extensions, conflicts/provenance; with `--serve`, the local console | Declared does not mean loaded or connected |

When resuming, give the initiative's folder or slug. The orchestrator recovers the current
ledger and the associated decisions, checks what is still open and continues from there. It
does not create another initiative or reactivate cancelled tasks just because it finds an old
message saying "continue".

## Context between phases and consumption

`read-discipline.md` governs exploration and reuse; `output-discipline.md` governs handoff
responses and waits. Roles and commands keep full criteria, permissions and gates. The kits'
conditional references keep the original procedures and are read when their condition is met.

`agent-kits/shared/source-snapshot.py snapshot --project <root> --file <path>` emits a JSON
receipt on stdout. `verify --project <root>` receives it on stdin. `fresh` verifies the bytes
and the local identity of the project, not the meaning of the finding, its coverage or an
approval. A `stale`, partial, invalid or missing receipt means going back to the relevant
sources. The producer inserts receipt and findings only in artifacts that were already
allowed; write guards do not change.

`context-footprint.py --project <root> [--file <path>] [--baseline <relative-path>]` compares
exactly the same complete paths. It separates physical bytes, LF-normalized characters and a
`characters/4` estimate. References are counted separately, by their path. The result does not
observe native loading, caching or billing: both actual-usage fields are unknown.
`usage-meter.py` still owns session measurements. A static reduction does not establish
end-to-end savings. Limits, statuses and examples are in
[TOKEN-EFFICIENCY](../TOKEN-EFFICIENCY.md).
