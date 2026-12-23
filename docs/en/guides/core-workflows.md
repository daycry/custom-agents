# 2. From a request to a delivery: the core workflows

**English** · [Español](../../guides/core-workflows.md)

The core is the part that organizes the work even when nothing is connected to Jira,
Redmine or a wiki. In this chapter we follow the internal request portal. You can start
each workflow with a request in plain language; the commands shown are shortcuts for
people who already have them available in their environment.

## W-01. Prepare the project to start working

### When you need it and what you must have

Use this workflow when a team is going to work in a project for the first time. You need
access to the workspace and someone who can decide its rules: what to measure, how work
will be reviewed and whether external tools will be used. The relevant administrator must
already have prepared the installation and the accounts.

You can ask:

```text
Prepare this project for our team. We want to organize the work
locally and review the tests before accepting a delivery.
Explain the options and do not publish anything to external systems yet.
```

```mermaid
flowchart TD
    A[Choose the right project] --> B[Review what is available]
    B --> C[The team chooses its rules]
    C --> D[Save and check the configuration]
    D --> E[Summary: ready and pending]
```

### What happens step by step

1. The coordinator identifies the project. If you have several open, confirm which one to
   prepare. That way another team's preferences are not used by mistake.
2. The installation check, `/doctor`, reports what is missing or cannot be verified.
   Diagnosing does not mean the product will change it on its own.
3. The configuration command, `/setup`, presents the decisions: development and review
   rules, measurement preferences and external functions. You can choose "local work only".
4. If costs are going to be estimated, a responsible person reviews the financial data. A
   rate typed in by hand is a team decision, not an invoice or a guarantee of the final
   cost. The `rates-verify` skill checks prices when you ask for it.
5. If you choose an external tool, its preferences are prepared. The administrator checks
   the account and permissions separately. Saving "we will use Jira" does not prove access.
6. The coordinator summarizes what is ready, what has not been checked and what needs action
   from the administrator. That summary is the team's starting point.

### Who takes part and how to recognize the result

The person in charge, the coordinator and, for installation or accounts, an administrator
take part. `/setup` and `/doctor` are the main commands, and `/work-context` shows which
guides and components apply to the project. The tools read and write the project's
configuration. If you choose test coverage, `unit-tests` applies the agreed criteria.

Ask: "Tell me which options you have saved and what is not connected yet". A correct result
distinguishes **configured**, **available** and **tested**. If a configuration file is
damaged, it is reviewed and recovered; it is not deleted to make the problem disappear. If
an optional integration has no access, you can start locally.

## W-02. Turn an idea into a proposal you can approve

### The situation in the example

"Add request approval" does not yet explain who approves or what happens with a rejection.
The product workflow, `/pm-cycle`, helps clarify it and decide whether it is worth
continuing. Its result is a proposal, not changes that have already been implemented.

```text
We want a manager to approve or reject internal requests.
Help me define the behavior, the risks and the scope before building it.
```

```mermaid
flowchart TD
    A[You explain the problem] --> B[Clarify what must happen]
    B --> C[Assess effort and risks]
    C --> D{The owner decides}
    D -->|Continue| E[Approved proposal, ready to plan]
    D -->|Change| B
    D -->|Stop| F[Decision recorded]
```

### The conversation you should expect

When the idea needs clarifying, the analyst (`analyst`) asks about specific situations. For
example: "Can anyone approve?", "Is a reason required for a rejection?" or "What happens if
two managers act at the same time?".

You can answer that only the assigned manager can decide, that a rejection needs an
explanation and that a resolved request does not accept a second decision. The analyst turns
these answers into requirements and acceptance criteria: observable conditions that will make
it possible to check the result.

The evaluator (`evaluator`) studies effort, risks and the available cost data. If a figure is
an estimate, it must say so. If data is missing, it must remain an open question. You can ask
which part of the estimate depends on that assumption.

When it makes sense to compare solutions, the architect (`architect`) presents options. One
may be quicker and another better suited to later extensions. The recommendation does not
replace the decision the workflow asks you to make.

### What you decide and what remains at the end

You can approve the proposal, ask for changes or discard it. A clear approval would be: "We
go ahead with those three requirements; automatic notifications are out". The specification
keeps that scope and the evaluation keeps the assumptions.

The `research-first` and `code-health` skills can provide information when a tool is being
compared or the state of the code needs to be known. They do not have to be used in every
proposal. The tools read the project and produce documents.

The coordinator offers to move on to `/dev-cycle` with the same initiative. It does not turn
the proposal into an implementation by itself, nor does it create all the external issues. If
you do not understand an estimate, ask for an explanation with an example before approving it.

## W-03. Divide the proposal into understandable phases and tasks

### What the plan is for

A phase groups related work. A task is a unit with a result that can be checked. In our
portal, one phase might cover permissions and rules, another the screen, and a third testing
and documentation. The tasks spell those parts out.

```text
Plan the approved portal proposal. I want to see the phases,
what each task delivers and how we will know it is finished.
Do not create external issues until we have reviewed the breakdown.
```

```mermaid
flowchart TD
    A[Approved proposal] --> B[Planner organizes phases]
    B --> C[Defines tasks and criteria]
    C --> D[Review dependencies and checks]
    D --> E{Does the plan reflect the agreement?}
    E -->|Change| B
    E -->|Yes| F[Plan ready to execute]
```

### A possible breakdown of the example

| Phase | Example task | Expected result | How it is checked |
|---|---|---|---|
| Foundation | T-01: approval permissions | Only the authorized manager decides | A person without permission is denied |
| Foundation | T-02: record a decision | Approval or rejection is saved with its reason | A resolved request cannot be decided again |
| Use | T-03: show the action on screen | People understand what they can do and what happened | The screen shows success, rejection and error clearly |
| Delivery | T-04: verify and document | The team has tests and instructions | Satisfactory review and tests; user guide available |

This table is a planning example, not a plan that has been executed. The planner (`planner`)
adapts the breakdown to the real project, the chosen design and the approved criteria. It must
explain which task depends on another and what can be verified separately.

The work context, which you can consult with `/work-context`, helps choose the right guides.
For example, `stack-practices` provides language or framework criteria; `api-contract` helps
when there is an API contract; `frontend-quality`, when screen interaction changes. An API is
a way for programs to communicate; you do not have to design it yourself to review the result
it must give the user.

### What to review before moving to execution

Check that every task has a purpose and an acceptance test, not just a title such as "do the
backend". Ask what is left out and how a scope change will be handled. The plan files and the
task record stay in the same folder.

If an integration is configured and projecting the plan is authorized, its external
representation can be created. The choice between "one issue per task" and "one per phase" is
explained in the Atlassian chapter. The detail of the local tasks is kept in both cases. If
there is no connection, the plan is still usable.

## W-04. Do a task, review it and check that it works

### What starts the workflow

The plan is approved and a task is selected. `/dev-cycle` coordinates the execution. You do
not need to direct each specialist by hand; you do need to be able to see their results and
the pending decisions.

```text
Continue with T-02 of the portal according to the approved plan.
When you finish, show me what was implemented, the review and the tests.
If a scope change comes up, explain it before including it.
```

```mermaid
flowchart TD
    A[Task ready to start] --> B[Implement and leave evidence]
    B --> C[Review the change]
    C --> D{Are there problems?}
    D -->|Yes| B
    D -->|No| E[Run tests]
    E --> F{Do the checks pass?}
    F -->|No| B
    F -->|Yes| G[Coordinator prepares closure]
```

### What the assistants do

The plugin moves the task to **In progress** when it is dispatched or its measurement starts.
The implementer makes the changes and records which criteria have been verified. When the
measurement closes, the task moves to **In review**. If the project uses TDD, the `tdd` skill
requires first seeing a test fail because the behavior is missing. TDD means developing with
the support of tests from the start; it does not mean writing a test at the end that always
confirms the code.

Then `adversarial-review` organizes the review. It compares the change with what was agreed
and looks for functional errors; it adds security or performance perspectives when they apply.
The reviewer agent (`reviewer`) returns findings. The implementer fixes the confirmed ones and
explains with evidence why any mistaken finding is rejected. The plugin reopens the tasks
affected by Critical or Important gaps, or marks a task as **Completed** when it has a clean
verdict and all its criteria are verified. The record keeps the earlier attempts.

QA (`qa`) runs the applicable tests and prepares its report. The `unit-tests` skill uses the
project's runner and threshold. A runner is the program that runs the tests; "green QA" means
that the defined check gave a satisfactory result, not that any future error is impossible.

### How to read the rejection example

The implementer adds saving the reason. The reviewer finds that it is possible to reject with
an empty reason. That is fixed. QA tries to reject without an explanation and confirms that it
is prevented; then it verifies that a valid rejection is recorded. If one of those cases
fails, the task goes back to correction.

The coordinator checks review and QA before reflecting the closure. "Code written" or "one
part tested locally" is progress, but it does not replace all the agreed checks. Jira and
Redmine comments are explained in their own chapters; publishing a comment does not change the
result of a failed test.

### What to ask for and what happens when something fails

Ask for the report, the cases that were run and those that could not be checked. An answer
such as "all the tests pass" must identify which run shows it. A timeout while preparing a
test does not prove that a business rule failed: ask which part was never checked. If the
correction cycle reaches three red QA results, the method calls for a root-cause analysis with
`debug-root-cause` before deciding how to continue. The problem is explained; a threshold is
not lowered to declare success.

If an external connection fails, the local result and its evidence are kept. What remains is
to publish or reconcile that result, not to repeat everything automatically.

## W-05. Close a phase and deliver the result to the department

### Closing means gathering what was promised

When the tasks of a phase have the required verifications, the coordinator can close that part
of the plan. At the end of the initiative it gathers the results, the documentation and what
is still pending. This closure is part of `/dev-cycle`.

```text
Prepare the portal delivery for the department.
Relate the approved requirements to what you have finished, its tests,
the user instructions and any remaining limitation.
```

```mermaid
flowchart TD
    A[Phase tasks verified] --> B[Gather results and pending items]
    B --> C[Update instructions]
    C --> D[Prepare delivery and authorized publications]
    D --> E[Explain what the department receives]
    E --> F[Record useful lessons]
```

The implementer checks the phase; the documenter (`documenter`) maintains the instructions;
`changelog-sync` helps leave change notes. A change note explains what was added or fixed to
the people who use the product. It is not the same as publishing a version or deploying it to
a production environment.

If you agreed to publish documents in Confluence or another wiki, check what was actually
published. If you agreed to deliver a PDF, the available capability is used to generate and
review it. When that optional extension is missing, readable documentation in the available
format is still required.

In the portal, the delivery must make it possible to check who can approve, what happens with a
rejection and where to look up the decision. If notifications were left out, that exclusion
must remain visible; it must not turn up later as an unresolved defect in a feature that was
never approved.

`/retro` helps review what was learned. If someone proposes keeping technical knowledge,
`knowledge-curator` decides whether it deserves approval. An assistant's note does not become a
permanent rule without that review. Approved knowledge reaches an external service only if the
project has enabled that publication. Missing metrics are shown as "not measured"; a long wait
is not presented as measured programming effort.

## W-06. Solve a small change without inventing a huge initiative

### When to use the quick path

A small change has a concrete goal and a clear way of checking it. For example: "The button
text must say Reject request and keep its function". The `quick-implement` skill provides a
shorter path through the same method.

```text
Make this small change: replace the text of the Reject button with
Reject request. Keep its behavior and verify that the user can
still use it from the keyboard.
```

```mermaid
flowchart TD
    A[Small, concrete request] --> B{Is it clear what to change?}
    B -->|Yes| C[Record and implement]
    C --> D[Review and check]
    D --> E[Report the result]
    B -->|No| F[Clarify the scope before continuing]
```

The coordinator checks that the assignment is contained. It keeps a task and its evidence, but
avoids repeating an evaluation or a design that adds no real decision. Implementer, review and
QA keep their responsibilities; "quick" does not mean hiding the checks.

If studying the button reveals that who can reject also changes, it is no longer just a piece
of text. The extension is explained and the right scope is defined. A trivial typo can be
fixed directly; there is no need to turn every word into a project ceremony either.

When it closes, ask what changed and what was checked. The answer must distinguish the checks
that were run from the steps that were not needed for that assignment.

## W-07. Check the status and resume work without losing the context

### What to ask in daily use

A manager does not need to open every file to know where the team stands. You can ask a
specific question. Distinguish a snapshot of the current status from a view that updates
continuously: not every panel is "live".

```text
Resume the internal request portal initiative.
Before continuing, tell me what is finished, what is pending,
what is blocking progress and the next decision you need from me.
```

```mermaid
flowchart TD
    A[Name the project and initiative] --> B[Read the current record]
    B --> C[Summarize finished and pending]
    C --> D{Is there a decision or a blocker?}
    D -->|Yes| E[Explain it and resolve it]
    D -->|No| F[Continue with the next task]
    E --> F
```

| Common question | Component that helps | What you should receive |
|---|---|---|
| "Which initiatives should we prioritize?" | `/pm-backlog` | A comparison of proposals and criteria, without changing priorities behind your back |
| "How is the whole roadmap going?" | `/roadmap-status`, with `roadmap-dashboard` | A summary of the local records; an additional panel if available |
| "I want to see it as a board" | `/plugin-catalog --serve`, with `plugin-panel` | A local console with plans and a kanban based on the same records |
| "I need a summary for management" | `/roadmap-brief` | A short explanation in an available format, with its date and missing data visible |
| "What did we spend compared with the estimate?" | `/roadmap-status --metrics` | A comparison with the source and coverage of the measurements |
| "Check the external board now" | `/roadmap-live` and a compatible adapter | The remote status at that moment; not a promise of continuous refresh |
| "Are we drifting from what was approved?" | `/spec-drift` | Differences between requirements, plan, work and evidence |
| "Let's continue where we left off" | `/work-resume` | The initiative and the next step, taken from the current record |

Local queries need no connection to Jira. A remote query needs an available tool with read
permission. If the result is out of date, ask which date and source it uses. A task in progress
does not prove that an assistant is working right now. If there is no cost measurement, "no
data" does not mean "zero cost". If there are several initiatives, say which one you want to
resume.

The [technical reference of the cycle](../reference/core-workflows.md) describes the files,
events and internal tools behind these workflows. You do not need those identifiers to follow
the decisions in this chapter.

## Work with fewer repeated reads

You do not need to turn on another service to benefit from this discipline. For example, if
the analyst has already located where requests are validated, the evaluator and the planner
start from that location and check that it is still current. They investigate what their
decision needs, without going through the whole project again.

| Moment | What happens | What you still control |
|---|---|---|
| Clarify the idea | `analyst` refines only what is pending in the existing specification | Scope, open questions and approval of requirements |
| Budget | `evaluator` uses the specification and current sources | Risks, assumptions and the decision to continue |
| Design and plan | `architect` and `planner` consult the applicable details | Approved architecture, tasks and checkable criteria |
| Build | `/dev-cycle` gives `implementer` the task and the necessary references | Independent review, tests and evidence |
| Check progress | You receive the status, available figures and next step | The full reports remain in their files |

You can ask for it like this: "Resume this specification and reuse the findings that are still
valid. Ask only about what is missing; keep all the criteria and checks". If files change, the
affected findings are reviewed. A technical receipt can check that the sources still have the
same bytes; it does not approve the conclusions or replace tests.

Less text does not guarantee a percentage of savings. Size reports are for comparing
instructions; actual usage needs measurements from the session. Without a measurement, it must
say "unknown". The [efficiency guide](../TOKEN-EFFICIENCY.md) explains the options for whoever
administers the product.
