> Advanced reference. Start with the [step-by-step handbook](../CUSTOMIZATION.md). This chapter keeps the implementation and configuration contracts.

# 4. Redmine, wiki and project providers

**English** · [Español](../../reference/redmine.md)

Redmine is added as a project adapter. There is no need to add another brand to the core
or publish a version of the plugin for each organization. The same pattern works for a
wiki of your own: function, contract, tool, configuration and receipts.

This example includes a [reference skill](../examples/integrations/project-redmine/SKILL.md)
to implement and adapt, not an installed Redmine connector or a certified real connection.
The administrator must choose a trusted transport and verify it on their instance and version.

## What belongs to Redmine and what belongs to the plugin

The documented Redmine API can handle issues and notes, look up allowed statuses and manage
wiki pages. What is actually possible depends on the instance's version, role and
configuration. See the [issues API](https://www.redmine.org/projects/redmine/wiki/Rest_Issues)
and the [wiki API](https://www.redmine.org/projects/redmine/wiki/Rest_WikiPages).

The plugin provides the ledger and the events. The adapter translates fields, identities,
tracker, project, statuses and wiki format. Neither `T-01` nor a plugin phase is automatically
equivalent to a Redmine tracker, version or project.

## W-13. Add the project's Redmine adapter

**People:** department lead and administrative/technical team.
**Commands:** use `/setup` and `/work-context` with the project's Redmine integration.
**Project skill:** `project-redmine`. **Tools:** those exposed by the selected connector,
discovered in the session. **Core:** not modified.

| Step | Actor | Action | Result and criterion |
|---|---|---|---|
| 1 | Lead | Decides task/phase and what information the team needs | Collaboration and assignment policy |
| 2 | Administrator | Selects transport/server and account | Minimum access and a test destination |
| 3 | Team | Adds the project skill with its contract | Unique name, instructions and adapter tests |
| 4 | Team | Defines the map of operations and statuses | Each declared capability has a real tool or is disabled |
| 5 | Setup | Adds a binding based on `docs/examples/integrations/project.json` | This project's `.claude/integrations.json` |
| 6 | Team | Adds non-secret preferences | `.claude/integration-settings/redmine.json` |
| 7 | Router and piece reader | Validate declarations and inventory skill/MCP | Availability still unverified until checked against the session |
| 8 | Team + user | Try reads and one authorized change in a pilot destination | Real receipts; an empty contract is not promoted to "connected" |

Example preferences for the **project's** adapter, whose schema the core router does not
interpret:

```json
{
  "version": 1,
  "project_identifier": "requests",
  "granularity": "task",
  "tracker": "discovered-on-the-instance",
  "assignee_policy": "unassigned",
  "state_policy": {
    "started": "in-progress",
    "review_failed": "reopen",
    "accepted": "closed"
  },
  "map_file": ".claude/integration-state/redmine.json"
}
```

The status values are logical targets of the example adapter. They are not Redmine IDs. The
implementer must resolve them against the actual configuration and reject ambiguities. Do not
copy these strings directly into `status_id`.

## Minimum contract for project-redmine

| Capability | Input from the core | Adapter translation | Required evidence |
|---|---|---|---|
| `plan.export` | Approved ledger, task/phase and destination | Issue with valid subject, description, project and tracker | Returned/confirmed ID and local map |
| `task.read` | Issue reference and needed fields | Bounded read of that project | ID, fields and query date |
| `task.progress` | Event, task, actor and evidence | Note and allowed status according to policy | Note receipt and observed status |
| `task.comment` | Review or QA event, attempt and evidence | Note without a status change, or with a reopening if the policy allows it | Note receipt for that attempt |
| `worklog.write` | Explicit measurement and unit | Time entry according to the instance's contract | Actual record and prevention of repetition |
| `docs.publish` | Approved document and revision | Another wiki skill/binding, if there is one | Title/ID and actual page version |

Do not declare every capability as an aspiration. If the connector can only read issues, declare
`task.read` and do not subscribe to write events. If a tool combines a note and a status change
in one operation, document its partial result and how it is reconciled; do not assume that any
error reverts both effects.

## W-14. Run an initiative with Redmine

The local workflow is W-02 to W-05: analyst/evaluator define and evaluate; architect can design;
planner creates phases/tasks; implementer, review and QA do their work. The project skill
complements their events without replacing the agents.

| Moment | Emitting agent/component | Adapter action | Evidence and control |
|---|---|---|---|
| Approved plan | Planner, `plan.created` | Presents issues per task or phase and requests authorization | Account, project, tracker and assignment visible |
| Creation | Project-redmine | Looks up map/correlation key and creates what is missing | One ID per confirmed object; no falsely atomic batch |
| Start | Implementer, `task.started` | Resolves an allowed working status | If it cannot transition, leaves a warning without changing the ledger |
| Implemented | Implementer, `task.implemented` | Publishes a note with summary and verification | Role signature, event and task; does not close the issue |
| Review | Adversarial-review, `review.completed`/`review.gaps` | One note per attempt, and reopening when applicable | Does not duplicate the reviewer's comment or impersonate their identity |
| Review time | Orchestrator, `review.worklog` | Time entry for that attempt, if `worklog.write` is supported | Actual measurement; no hours are deduced from the notes |
| QA | QA, `task.qa-passed`/`task.qa-failed` | Note with result and evidence reference | Does not treat a note as a run of the gate |
| Acceptance | Orchestrator, `task.done` | Final transition only with both verdicts | Allowed status and real receipt; per phase, all its tasks must meet their conditions |
| Phase closure | Implementer, `phase.completed` | Handoff to the documentation binding | Does not publish raw evidence by default |

### Example implementation note

```text
[custom-agents · implementer] · task.implemented · T-02
Change: approval endpoint with authorization per resource.
Verification: actual command and observed result from the project.
Evidence: local report path or an approved link the team can open.
Review and QA pending. This event does not close the issue.
```

This template illustrates the contract. The project's skill must add the chosen correlation key
and use the format its instance accepts. Do not attach raw output, secrets or conversations to
give a comment context.

### How to avoid duplicates

Correlation relates initiative, task/phase, event and attempt. The local map records the remote
object and the confirmed receipt, never credentials. Before repeating a note, the correlated
remote record is looked up. A timeout after sending is marked as uncertain and requires
reconciliation; it is not read as "it did not arrive". If the map is lost, the issues are not all
recreated automatically.

## W-15. Publish to a project wiki

**Binding:** `purpose: documentation`; the `project-wiki` skill or another one you choose.
**Event:** `phase.completed`; reading on request if `docs.pull` is implemented.
**Input:** approved documents and explicit scope. **Tools:** page reads, writes/versioning and,
only if needed, attachments as a separate operation.

The adapter establishes the conversion from Markdown to the accepted format, the page tree, the
stable key of each document and the conflict policy. It reads the current page/revision, shows the
preview, obtains the applicable authorization and publishes. It records the version and local hash
after checking the receipt. If the provider does not offer conditional writes, it states that limit
and revalidates before updating; it does not promise atomicity that does not exist.

Permissions, edit conflicts, deletions and attachments are separate cases. A document withdrawn
locally is not deleted from the wiki without a policy and an authorized operation. The pull, if
added, compares both sides and keeps local frontmatter and conflicts, like any documentation
adapter.

## If you use another platform

GitHub/GitLab for issues, Linear for tracking, Notion for documents or a corporate wiki can
implement the same ports. Being listed here does not make them ready-made adapters. The project
chooses and tests its transport and its actual capabilities. A messaging system needs another
purpose and a notification contract: `docs.publish` is not used as a shortcut for sending messages
to people.
