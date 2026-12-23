# 6. Get started with the team and solve everyday problems

**English** · [Español](../../guides/operations.md)

The best first trial is a small initiative with a result everyone can recognize. In our
example: resolve a request with a rejection reason and prevent a second decision. The
pilot's goal is to check the workflow, the responsibilities and the ability to recover
from a failure.

## W-18. Run a pilot and adopt the product

### What you need and what to ask

Choose a business owner, a technical contact and an administrator. There can be fewer
people if someone takes on several roles, but the decisions must be clear. You need a test
project, one correct case and one incorrect case, and a pilot destination if you are going
to publish issues or documentation.

```text
Let's prepare a pilot for the portal. I want to understand each stage, review
the plan before it is implemented and check an approved request, a rejection
without a reason and a second decision. At the end, show me the results,
the limits and what is pending.
```

```mermaid
flowchart TD
    A[Choose case and owners] --> B[Prepare and check access]
    B --> C[Agree scope and plan]
    C --> D[Run review and tests]
    D --> E[Check delivery and integrations]
    E --> F{The team can use it and recover}
    F -- No --> G[Fix and repeat the pending case]
    G --> D
    F -- Yes --> H[Adopt with instructions and owners]
```

1. **Prepare.** With W-01, the administrator reviews the installation and tools. `/setup`
   configures what was chosen and `/doctor` diagnoses. You do not need to enable every
   capability to use the core. The owner can ask for the result in everyday language: what
   is ready and what needs attention.
2. **Agree on the work.** W-02 and W-03 define the requirements, evaluation and plan. The
   owner reviews examples and decides whether to continue. Approving a title is not enough:
   the owner must understand which conditions will allow each task to be accepted.
3. **Run and observe.** With W-04 the team implements, reviews and tests. The owner asks for
   a demonstration of the three chosen cases. A known failure must appear as pending
   correction and keep its evidence.
4. **Try external collaboration if you use it.** In Jira or Redmine, check at least one
   creation, one note, one transition and one uncertain response. In the wiki, check
   publication, update and conflict. Do not rehearse effects in a production project by
   default.
5. **Accept the delivery.** With W-05 you review documentation, tests, pending items and
   publication conditions. The team can explain how to resume the initiative after the
   session closes. A commit does not mean it has been deployed.
6. **Leave a team guide.** Write down who maintains access, who approves publications, where
   the plans are and how to escalate incidents. Repeat any case that failed before extending
   use to other departments. Adoption does not depend only on green tests: the intended user
   must be able to understand the result and follow the workflow.

### Check before extending it

| Question from the owner | Evidence you should be able to see |
|---|---|
| Was what we agreed actually done? | Plan, criteria and result of each case |
| Who reviewed and who tested? | Separate verdicts and references to the report |
| Was the right issue created? | Real link to the pilot project and checked fields |
| What happens if a publication is interrupted? | Diagnosis and recovery without duplicates |
| Can we continue tomorrow? | Clear current status, next task and blockers |
| What is not validated yet? | An explicit list of limits, without turning absence into success |

If the pilot gets stuck, keep the point it reached and any known external effect. Do not
repeat a creation or publication whose result is uncertain. The technical contact isolates
the case and the owner decides whether the scope must change. A missing permission is
resolved with the administrator, not by relaxing the project's controls.

## A simple daily routine

At the start, ask "Summarize the portal plan: finished, in progress, blocked and next step;
check it against the evidence". `/roadmap-status` helps with the portfolio and `/work-resume`
prepares the resumption. Do not take an old view of the board as live status.

During the work, ask "Show me the status of T-02, its latest review and what remains to be
tested". For a decision, ask for options and consequences you can understand. If an extension
comes up, decide whether it belongs in the scope before adding work.

At the end, ask "Save the resume point, summarize changes and checks, and point out what is
pending". `/retro` helps you learn from a closed initiative. Up-to-date documentation lets
someone else continue without reading the whole conversation.

## If a problem appears

| What you see | What it means or what is still unknown | What to do |
|---|---|---|
| A skill does not appear | Installation, location or compatibility may be the issue | Administrator: review the inventory and environment with `/doctor` |
| Configured but not connected | There is a declaration; the operation has yet to be shown | Try a specific read with the right account and destination |
| Uncertain publication | The response was lost; the effect may already have happened | Look it up and reconcile before repeating |
| Failed review or QA | A criterion or a test did not pass | Read the evidence, fix the case and repeat the check |
| Timeout before testing | The business check was never reached | Separate preparation from execution; do not blame the product without evidence |
| Board status differs from the plan | Synchronization may be missing, or there may be external changes | Compare both, resolve differences and keep receipts |
| A memory search does not use an external service | It may be off, unauthorized or out of date | Review the reason; the local search is still valid |

### Hooks: automatic notices and approval

A hook is an automatic action tied to a moment, for example the start of a session. A hook
failure does not prove that the whole implementation failed; you must identify which action
failed and what effect it had.

"Plugin contents changed; hook approval required" means the environment needs approval for the
plugin's current contents. The administrator reviews the origin and the changes and uses the
environment's trust interface. In the Codex CLI, the `/hooks` screen may let you select an entry
and approve it with `t`; check the help of the installed version. An entry that says "Unnamed
hook" is an identification problem in that view, not proof of a failed run. It is not fixed by
blindly accepting everything or by editing trust hashes by hand.

"The system cannot find the file specified" means you must review the launcher's actual path, the
installed version and the executable. Windows error 206 points to a name or arguments that are too
long, but the case has to be reconstructed before attributing it to the plugin. An "unknown
conversation" notice in Desktop may be a notification problem; on its own it does not contain the
result of the hook process.

## How to ask for help without sending a whole conversation

Explain what you were trying to do, what you expected, what happened, in which environment and
version, and whether there may have been an external effect. Add the relevant task or link and a
short extract of the error message. The technical contact can ask for specific, redacted logs. Do
not paste passwords, keys or complete private conversations.

For recurring code problems, `debug-root-cause` organizes reproduction, isolation, testing the
cause and the fix. For configuration, start with `/doctor`. For memory, `knowledge-curator` decides
which knowledge is approved, and the administrator of each optional service handles its connection
and recovery; continue with [chapter 7](memory.md).

## Glossary for reference while using the product

| Term | Simple explanation |
|---|---|
| Core | The common method that organizes and verifies the work |
| CLI | An application you use by typing in a terminal |
| Desktop | A desktop application; it does not imply the same interfaces as a CLI |
| Runtime or environment | The application that loads and runs agents and tools |
| Workflow | A path with steps, decisions and a result |
| Skill | Reusable instructions for doing a job |
| Tool | A concrete operation the session can run |
| MCP | A protocol for offering a system's operations to the assistant |
| Adapter | A component that translates the plugin's method to a service |
| Binding | Configuration that chooses adapter, capabilities and moments of use |
| Event | A notice that something happened: for example, a task started |
| Ledger | The main local record of tasks and statuses, `tasks.md` |
| Kanban | A board of cards grouped by status |
| Gate | A mandatory check before continuing |
| QA | Verification carried out with tests and evidence |
| Receipt | A reference that confirms a specific operation and its observed result |
| Correlation | A reference that links a task and an operation without duplicating them |
| Reconcile | Look up what happened and resolve differences before repeating |
| Idempotency | Repeating an operation without duplicating its effect, when its contract allows it |
| Outbox | A local queue of operations to be sent or recovered |
| Routing | A rule that decides which content can go to which service |
| Hash | A fingerprint of the content used to detect changes |
| Frontmatter | Header data that describes a document |
| Snapshot | A picture of the status observed at one moment |
| Evidence | A result or source that lets you check a statement |
| Opt-in | A capability that is only enabled if you choose it explicitly |

Advanced packaging, migration and diagnostic procedures are in the
[operations reference](../reference/operations.md). The [dashboard chapter](dashboard.md) explains
the local console and how to recover it.
