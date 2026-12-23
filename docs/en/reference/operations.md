> Advanced reference. Start with the [step-by-step handbook](../CUSTOMIZATION.md). This chapter keeps the implementation and configuration contracts.

# 6. Operations, adoption and incident handling

**English** · [Español](../../reference/operations.md)

## Bringing a department on board

The person in charge chooses a pilot project, a small objective and the external functions
that are needed. A process owner, a connector administrator and a technical owner are
assigned. The team agrees which operations each account may perform, which documents can be
published and who approves changes with external effects.

First, run one complete local cycle. Then add a tracking integration and, if needed, the
documentation one. Test it with an issue or page in a controlled destination, including one
rejected operation and one reconciliation. Only then extend it to more initiatives. An
inventory of connected MCP servers does not replace this business and technical acceptance.

## W-18. Validate and operate an integration

**Commands:** `/doctor`, `/work-context` and the read-only router.
**Actors:** project user, administrator and adapter owner.
**Tools:** local diagnosis, and provider reads when requested.

| Step | Actor | Action | Correct interpretation |
|---|---|---|---|
| 1 | User | Sets project root and runtime | A diagnosis of another root proves nothing about this installation |
| 2 | Router | Validates bindings and filters by event/operation | `declared` only means a valid declaration |
| 3 | Doctor | Reviews installation, configuration and warnings | Does not certify earlier dispatches or remote permissions |
| 4 | Runtime/administrator | Checks connection, account and tools | Authentication is kept separate from permission on the destination |
| 5 | Adapter | Performs a bounded read | Checks the actual object/project and pagination |
| 6 | User | Reviews a specific operation | Authorization applicable to the intended effect |
| 7 | Adapter | Runs it and classifies the result | Confirmed, skipped, failed or uncertain |
| 8 | Owner | Keeps a minimal receipt or reconciles | Does not blindly retry an uncertain write |

Example of validation without remote calls:

```powershell
python agent-kits/shared/integration-route.py --project <project> --check
python agent-kits/shared/integration-route.py --project <project> --event task.started
python agent-kits/shared/project-pieces.py --project <project> --runtime codex --project-only --json
```

The scripts are located in the installed bundle; these examples from the checkout do not set
a user path. `--check` uses exit code 2 for invalid, partial or unavailable configuration. In
the ordinary workflow those problems are reported and the invalid projection is skipped,
while the gates of the local work are kept.

## Router statuses

| Status | Meaning | Action |
|---|---|---|
| `absent` | No declaration or recognized opt-in | Work locally or configure a function |
| `disabled` | No active bindings | Respect the choice; do not re-enable it because an MCP was detected |
| `declared` | There are valid, matching bindings | Check availability, contract, destination and permissions |
| `no_match` | There are active bindings, but not for that filter | Do not use another integration as an approximation |
| `partial` | Valid bindings match and there are rejected declarations | Show the diagnosis; use only the independent valid ones |
| `invalid` | The requested declaration cannot be used | Review schema/duplicates; do not reset or look for another account |
| `unavailable` | A safe read or a dependency could not be obtained | Restore the bundle or fix access; continue locally |

In the router's output, availability and permissions stay `unverified`, and execution
`not_run`. These are deliberate limits of that reader, not proof of a provider failure. The
actual execution must be evidenced by its adapter.

## Common incidents

| Symptom | What to check | Resolution |
|---|---|---|
| Valid configuration, missing tool | Runtime, connection, version and actual catalog | Enable/fix the connector; do not invent a tool name |
| User connected, write rejected | Account, destination, role and administrative policy | Administrator reviews permissions; no automatic escalation |
| Remote status not available | Transitions allowed for the specific object | Leave pending and agree a mapping; do not force an example ID |
| Timeout after creating/commenting | ID/correlation and provider data | Reconcile before repeating; keep the result as uncertain |
| Local and remote document both changed | Base hash and revision on both sides | Conflict preview and user's choice |
| Comments are duplicated | Event owner and attempt key | A single publisher; receipts per operation, not one global boolean |
| Phase plan closes too soon | Tasks in the batch and all their gates | Reopen/reconcile as authorized and fix the adapter |
| Partial inventory of extensions | Format, limits, links and conflicts | Fix the declaration; do not read an omission as permission |
| `plugin contents changed; hook approval required` | Installed version and bundle changes | Review/approve through the native interface; do not modify trust hashes to get around it |
| Hook without a name or without evidence of execution | Label in the installed version and process result | Update through the supported flow; separate UI problems from execution failures |

A UI message about an unknown conversation is not a receipt for a failed process. In the same
way, having an approved hash does not prove that a hook has run. The diagnosis is based on the
result and the relevant logs, bounded and without dumping conversations or complete private
configuration.

## Migrate to the modular contract

A major version can require you to review older configuration; this handbook does not promise
that any historical configuration works unchanged. The explicit contract is
`.claude/integrations.json`, version 1, with bindings per function.

Before changing anything, keep a private copy of preferences and maps. Identify the actual
destinations and the operations already published. Prepare the bindings with the new schema;
an explicit empty list disables external selection. If the new file exists, it takes precedence
over earlier opt-ins even if it is empty or invalid; it is not ignored to use an older
configuration without warning.

Only when the new file is absent are the local Jira and Confluence opt-ins with a boolean
`enabled` recognized. That read is kept as an explicit transition, without automatic migration.
Files from another project or from HOME are not used as substitutes. The Jira scripts require
the project root; they do not inherit the opt-in of a parent directory.

Modified portable packages are not regenerated in place: export to another destination, compare
changes and integrate what applies. Copy installations with a profile do not adopt historical
files because of their name. Use a clean destination, or reconcile the files and their ownership
before changing profile. Do not delete remote maps to get around a migration conflict.

## Maintain the handbook and the PDF

The Markdown chapters are the source of the delivered edition. The PDF edition is in Spanish.
When a workflow changes, its steps, owners, commands, skills, tools, configurations, events and
errors are updated in both languages. The examples must keep passing the router's validation and
the tests of the corresponding adapter. The PDF is regenerated from that same source and
reviewed visually before it is distributed.

Someone in charge can ask: "Prepare the spec for this initiative", "Show me the plan before
creating tasks", "Publish only the documents of this phase" or "Tell me what is still waiting to
be synchronized". The product must answer with results, evidence and pending decisions, without
making them learn internal IDs or read raw logs to understand what happened.

## Recover an interrupted copy installation

A profile update is not a transaction over the whole tree. If it is cancelled or fails, some
files may already have been applied. The incomplete manifest keeps the earlier own hashes and
the planned ones, so that intact files are recognized without adopting a change made by the
consumer. After the conflict is reconciled, repeating the installation keeps the selection and
resumes the change; uninstalling can also remove own files that stayed at their earlier version.

Each file is revalidated before it is replaced. In protected profiles, a persistent Windows lock
ends with an error: the file in use is not truncated as a fallback. This protection detects
observed changes; it is not a universal lock against external writers or a guarantee of
multi-file atomicity. Keep the error evidence and review the manifest before deciding whether to
repeat or uninstall.
