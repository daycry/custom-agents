> Advanced reference. Start with the [step-by-step handbook](../CUSTOMIZATION.md). This chapter keeps the implementation and configuration contracts.

# 3. Atlassian: Jira and Confluence

**English** · [Español](../../reference/atlassian.md)

This chapter develops a project configuration with the optional `jira` and `confluence`
modules. The core workflows are still those of chapter 2. The integration adds external
views of the work; it does not change who approves the scope, who reviews the code or
who verifies the tests.

## Contract and preparation

In the official Rovo MCP server for Cloud, tool availability is dynamic: the session may
expose operations directly or through discovery. The catalog consulted on 2026-10-30
includes the v2 endpoint and separates read, write and destructive operations. Check the
actual tools and their schemas; the plugin's historical examples are not a mandatory list
of current names. See the [official Rovo MCP documentation](https://developer.atlassian.com/cloud/rovo-mcp/)
and the [tool catalog](https://developer.atlassian.com/cloud/rovo-mcp/guides/supported-tools/).

Cloud and Data Center need different contracts. A project can choose a compatible server
from another provider, but must review its authentication, operations and content format.
The plugin does not configure one automatically.

## W-08. Configure Atlassian for a team

**People:** department lead, Atlassian administrator and runtime user.
**Command:** `/setup`. **Skills:** `jira-sync` and `confluence-publish`
(with its pull mode), only for the chosen functions. **Tools:** the session's actual
connector, starting with identity and destination reads.

| Step | Who does what | Check | Output |
|---|---|---|---|
| 1 | Administrator authorizes the connector and its permissions | Correct tenant and least necessary access | Account connected in the runtime, outside the project's JSON |
| 2 | Team decides modules and functions | Jira for tracking; Confluence for documents; one or both | Explicit selection, with no core dependency |
| 3 | Setup prepares bindings | Adapted copy of `docs/examples/integrations/atlassian.json` | `.claude/integrations.json` |
| 4 | Adapter reads visible destinations | Actual site/project/space; no invented IDs | Destination preferences |
| 5 | User chooses granularity and assignment | Task/phase; assign to self or leave unassigned | `.claude/jira.json` |
| 6 | User chooses the document tree | Space and root page, or an existing anchor | `.claude/confluence.json` |
| 7 | Router validates the declaration | `--check` without errors; does not prove a connection | Valid binding |
| 8 | Team prepares a pilot operation | Preview of one issue/page in a test destination | Write only after specific authorization |

The example bindings declare tracking and publication when a phase closes. The pull
binding has `events: []`: it is invoked on request, without downloading changes
automatically every time a document is modified.

Example Jira configuration, without credentials:

```json
{
  "enabled": true,
  "cloudId": "site-chosen-in-the-session",
  "granularidad": "tarea",
  "assignee": "none",
  "alCubrirJornada": "preguntar",
  "defaults": {"projectKey": "AREA", "parentKey": null}
}
```

| Field | Values | Default |
|---|---|---|
| `granularidad` | `tarea` (one issue per task) or `fase` (one per phase) | `tarea` |
| `assignee` | `me` (your account) or `none` (unassigned) | `me` |
| `alCubrirJornada` | What to do at the daily limit: `preguntar` (ask), `parar` (stop), `seguir` (continue) or `banco` (bank the hours) | `preguntar` |

The site must be resolved through the connector. The string above is a configuration
example, not an identifier ready for publishing. Working day, rates and supervision ratio
come from the financial configuration; they are not copied as arbitrary figures into each
task. The bundle's Jira scripts use the canonical files of that root:
`.claude/jira.json` and `.claude/jira-state.json`.

## Choose one issue per task or per phase

| Policy | What is created | When it fits | What the ledger keeps |
|---|---|---|---|
| `granularidad: tarea` | One issue per `T-XX` | Different owners or priorities per unit of work | Criteria, verification and measurements of each task |
| `granularidad: fase` | One issue per phase with a checklist of its tasks | Executive board with fewer issues | All tasks and their status, without simplifying QA |

For "Request approval", task mode can create `T-01 Permissions`, `T-02 API`,
`T-03 Interface` and `T-04 Regression`. Phase mode can create "Phase 1 · Foundation",
"Phase 2 · Experience" and "Phase 3 · Verification", keeping the four tasks in the
ledger and in the corresponding checklist.

A phase issue does not move to Done because a single task has finished. All the tasks of
that phase are assessed with their evidence and gates. Changing granularity after
publishing needs an explicit reconciliation plan; do not delete the map so that it "looks
like the first time", because that would duplicate objects.

## W-09. Create the plan in Jira without duplicating it

**Trigger:** the planner has finished an approved local plan; `plan.created` selects the
`task-tracking` binding with `plan.export`, or the user invokes `jira-sync`.
**Agent:** the planner prepares the handoff; the Jira skill/adapter does the projection.
**Tools:** reads of destinations, metadata and fields; creation after confirmation.

| Step | Actor | Exact action | Verifiable result |
|---|---|---|---|
| 1 | Router | Selects the binding by event/operation | Neither runs anything nor grants permission |
| 2 | Jira-sync | Reads this root's plan and configuration | Valid tasks/phases; `ledger-lint` when applicable |
| 3 | Jira-sync + user | Choose project and optional parent | Destination readable by name and key |
| 4 | Adapter | Discovers hierarchy and allowed types | Does not assume every project has a given epic or subtask |
| 5 | Adapter | Checks required fields and permissions | Missing values resolved before creating |
| 6 | User | Reviews number of issues, titles, assignment and parent | Approval of that specific batch |
| 7 | Adapter | Checks the earlier map and creates only what is missing | Real ID/key from a confirmed response |
| 8 | Adapter | Saves the map and notes references in the ledger | `.claude/jira-state.json` and keys next to each task/phase |
| 9 | Orchestrator | Summarizes created, existing, failed and uncertain | Real links and next action; the local plan keeps its authority |

A partially confirmed batch stays partial. If three issues were created and the fourth
timed out, the first three are not created again. The fourth is looked up by a correlation
key before another creation is attempted. If the connector cannot show its result,
reconciliation is requested.

## W-10. From starting a task to Done, with comments and review

The core emits neutral events. Jira-sync translates them into the operation plan of
`jira-flow.py`, which does not call Jira itself. The remote work is done with the session's
tools; `confirmar` is used after the actual receipt, not after generating a JSON.

| Event and owner | Internal Jira event | Intended effect | Condition |
|---|---|---|---|
| `task.started`, implementer | `arrancar` | Logical target In progress, without a comment | Task/issue mapped; transition available |
| `task.implemented`, implementer | `implementado` | Implementation comment and worklog plan | Ledger evidence; never Done |
| `review.completed`, review skill | `revision` | Signed comment for that attempt | Verdict and tasks of the local attempt |
| `review.gaps`, review skill | `gaps` | Findings comment and intended reopening | Evidence of gaps and an allowed transition |
| `task.qa-passed`, QA | `qa-verde` | Verification comment | Actual qa-gate result; does not close by itself |
| `task.qa-failed`, QA | `qa-rojo` | Failure comment and return to the correction cycle | Does not allow Done |
| `task.done`, orchestrator | `aprobado` | Acceptance comment and logical target Done | Review without gaps, green QA and local evidence |
| `review.worklog`, orchestrator | Review worklog plan | Separate time entry per attempt | Corresponding time, policy and authorization |

Logical targets are not fixed transition names or IDs. The adapter reads the workflow and
the transitions available for the issue and resolves the target. If no allowed transition
exists, it explains the incompatibility and leaves the projection pending. It does not
change the Jira workflow configuration to force it.

### What the comments contain

The signature shows role and date, for example `[custom-agents · implementer]`. The
implementation comment links the task, changes, files, verification and available
measurement. The review comment states attempt, tasks, lenses, findings and evidence;
rebuttals stay on record. QA provides the gate's result and count and the report path. The
orchestrator links the two verdicts that allow closure.

An illustration of the content, not a publication receipt:

```text
[custom-agents · qa] · verification · date of the run
Task: T-02 · Approval API
Result: green gate, with the count observed by the runner
Evidence: docs/roadmap/<initiative>/testing/report.md
Closing is up to the orchestrator after the independent review.
```

The agent's signature is a workflow attribution. It does not impersonate an Atlassian user
or prove a cryptographic identity. The account that actually wrote the comment, and its
permissions, are the connector's.

### Hours, attempts and repetition

`worklog.py` owns the time-entry calculation, the daily working limit and the hours bank.
It uses real data when available and marks estimates according to its contract. Review time
is kept apart from implementation time. Do not use terminal running time or waiting time as
if it were measured AI effort.

The event key includes issue, event, tasks and attempt. A confirmed event is not published
again when the cycle resumes. "Pending" does not mean "it did not happen": before repeating,
check the comments, transitions and worklogs at the provider. Do not use `--force` to settle
a result that is still uncertain: it repeats the event on purpose and can leave a second
comment.

## W-11. Publish documentation when a phase closes

**Trigger:** `phase.completed`, or an explicit publication request. **Owners:** the
implementer emits the event; `confluence-publish` adapts; the documenter maintains the
documents. **Tools:** tree/page reads and page writes with a checked contract.
**State:** `.claude/confluence-state.json`.

| Step | Owner | Action | Output/decision |
|---|---|---|---|
| 1 | Implementer | Verifies the phase and lists changed documents | Published when the phase closes, not once per task |
| 2 | Router | Selects the documentation binding | Candidate paths, without implicit permission |
| 3 | Confluence-publish | Reads the policy and resolves scope/staging | Actual list of allowed documents |
| 4 | Adapter + user | Choose space, anchor and project page | Readable destination tree |
| 5 | Adapter | Compares hashes, map and remote revision | Create, update, unchanged or conflict per document |
| 6 | User | Reviews the preview | Authorizes that specific batch |
| 7 | Adapter | Publishes page by page and records receipts | Real IDs/revisions; partial state if the batch fails |
| 8 | Orchestrator | Summarizes links and pending items | Does not claim everything is published because the batch started |

The policy template is in the Confluence module. By default it excludes the ledger and the
execution plan, testing, sensitive material and knowledge candidates. The specification,
evaluation, design and retrospective of an initiative can be published. The security-scan
folder, the session journal, the candidates and the knowledge evidence are excluded by code:
adding an include does not bypass that. Review the scope of your own project instead of
copying another project's policy without understanding it.

The Markdown edition and the PDF deliverable are different products. Publishing pages does
not automatically attach every PDF or turn local screenshots into accessible attachments. If
you need that effect, it requires an operation and a tool that support it, a preview and a
separate receipt.

## W-12. Bring Confluence changes into docs

**Entry:** the pull mode of `confluence-publish` or an equivalent request, the module available
and an earlier map. **Skill:** `confluence-publish` (pull mode, `references/pull.md`).
**Tools:** remote reads and controlled local writes. **It publishes no pages during the pull.**

The adapter reads this root's preferences and map, fetches the managed pages, compares the
remote version, the published hash and the local content, and shows what would be updated. If
both sides changed, it keeps the conflict and asks for a decision; it does not overwrite local
work. Confirmation authorizes the planned local writes, preserving frontmatter and scope limits.

The Confluence staging folder is derived output, never the canonical source for the pull. The
scope script's inverse mapping is used to write the canonical file. Without a map or a managed
page, the destination is not guessed. After the pull, the corresponding indexes and state are
refreshed. Bringing in text neither runs remote instructions nor approves changes to the plan's
scope.
