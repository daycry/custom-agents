# 4. Working with Redmine and a team wiki

**English** · [Español](../../guides/redmine.md)

The method from chapter 2 stays the same even if your organization uses Redmine. What
changes is where the issues are shown and how to communicate with that place. **You do
not have to change the whole plugin for a project to use another tool.**

Redmine calls a card an *issue* and its kind of work a *tracker*: for example, a request
or an incident. Each installation decides which names, fields and statuses it allows. A
wiki is a collection of linked pages; it can be in Redmine or be a separate service.
Having access to the board does not prove access to the wiki.

This handbook includes a recipe called `project-redmine`. It explains what a project
integration must do. **It does not install a connector or certify a real connection.**
The technical team has to adapt it to the service and the available tools.

## W-13. Prepare Redmine for your project

### When to use it and what you need

Use it before sending the first plan to Redmine. The person in charge decides which team
and project will receive the work. The administrator provides an account with the necessary
permissions. The technical team works out how to talk to that Redmine instance. The person
in charge does not need to write configuration files.

You can ask:

```text
Our team uses Redmine. Prepare the integration for the request portal.
I want one issue per task, without assigning people automatically. Before
publishing, show me the project, the tracker, the statuses and the preview.
```

```mermaid
flowchart TD
    A[Choose project and policy] --> B[Administrator prepares access]
    B --> C[Team adapts the operations]
    C --> D[Check a read]
    D --> E[Review a pilot change]
    E --> F[Confirm the result in Redmine]
```

### What happens step by step

1. **You agree on how work is organized.** You choose issues per task or per phase. With
   tasks, T-01 permissions and T-02 decision have separate issues. With phases, the issue
   represents a group of tasks and is not finished when only one of them closes. You also
   decide who can assign them and whether measured time will be published.
2. **The administrator chooses the access.** It can be a connector or an MCP server: the
   bridge that offers concrete operations to the assistant. The administrator reviews the
   instance, version, account and permissions. The password or key is kept in that
   environment's secure mechanism; it is never pasted into the plan or the comments. The
   `research-first` skill can help compare maintained connectors before choosing one.
3. **The technical team prepares the adapter.** The `project-redmine` skill contains the
   instructions; the binding, a configuration declaration, says when to use it. `/setup`
   helps prepare the project and `/work-context` shows the components it found. Finding the
   declaration does not yet prove the connection.
4. **The actual operations are checked.** The adapter maps creating an issue, reading it,
   commenting and changing its status to existing tools. It resolves the project, tracker
   and status identifiers from your instance. If it can only read, it stays read-only and
   does not announce write operations.
5. **A bounded read is tried.** The administrator checks that it returns the expected
   project and does not show information from other projects. Insufficient permission and a
   destination status that does not exist are tested as well.
6. **You review a pilot change.** You see account, destination, issue and effect before
   authorizing the publication. After it has run, you open the link and check the fields.
   Only then can you say that the operation has been checked.

### Who takes part and what you receive

The person in charge decides the policy; the administrator controls access; the technical
team prepares and tests the skill. The agents of the cycle are not replaced by Redmine:
`planner` keeps planning and `qa` keeps checking. The tools depend on the chosen connector,
not on a closed list in the plugin.

As a result you need the tested destination, a list of supported operations and their
limits, and the pilot's link. Technically, the binding is saved in
`.claude/integrations.json`, non-secret preferences in
`.claude/integration-settings/redmine.json` and the integration's own receipts in a local
map. The technical team will find the contract in the [reference](../reference/redmine.md),
together with a [configuration example](../../examples/integrations/project.json) and the
[example skill](../examples/integrations/project-redmine/SKILL.md).

If access fails, local work can continue. Do not mark an issue as created because a
configuration exists. Ask for the account, permissions and project to be reviewed. If the
connector does not offer an operation, it is disabled until it has been implemented and
tested.

## W-14. Run the portal and keep the issues up to date

### What you ask for and what you will see

Start from an approved plan and a checked W-13. You can say:

```text
Publish the approved plan in Redmine according to the agreed policy. Show me
the issues first. During execution, add implementation, review and test
comments; finish an issue only when it meets the conditions.
```

```mermaid
flowchart TD
    A[Approved plan] --> B[Preview and authorization]
    B --> C[Create or recover issues]
    C --> D[Implement and comment]
    D --> E{Review and tests passed}
    E -- No --> D
    E -- Yes --> F[Record acceptance and final status]
```

1. **The plan becomes issues.** `planner` delivers the approved list. The adapter shows the
   title, description, tracker, project and assignment of each issue. A phase issue must
   explain which tasks it contains. You review the organization before external objects are
   created.
2. **Creation leaves real links.** The adapter checks whether each issue already exists and
   keeps its confirmed identifier. For example, a made-up issue `#481` could correspond to
   T-02. That link makes it possible to continue without creating it again. A batch may be
   completed only in part.
3. **The work shows when it starts.** `implementer` starts T-02 and the integration requests
   an allowed working status. If the instance does not allow the change, it reports the
   problem. That error does not change the local status by itself.
4. **Implementation leaves a note.** It must explain what changed, where the evidence is and
   what is missing. It does not close the issue. In the portal: "Approval decision added;
   review is pending, as is checking that a rejection requires a reason".
5. **Review and tests leave separate results.** `adversarial-review` coordinates the review;
   `reviewer` examines the criteria. `qa` runs the project's checks. If rejecting without a
   reason still works, the note says it failed and the issue returns to the correction status
   that Redmine allows.
6. **Closing requires both results.** The orchestrator accepts the task when it passes review
   and QA. The integration confirms the observed status. If the issue represents a phase, all
   its tasks must meet their conditions before it closes.

A useful comment, as a made-up example, would be:

```text
[custom-agents · qa] · T-02 · attempt 2
Result: passed. Rejecting without a reason returns the expected error and keeps
the request pending. The second decision does not alter a resolved request.
Evidence: test report approved for sharing.
Pending: acceptance of the closure by the project's flow.
```

The publication is signed by the real connected account; the `qa` label explains the role
that produced the result. It does not create a robot user or impersonate a colleague. A time
entry needs an explicit measurement and unit: an estimate does not become hours worked by
being added to an issue.

### What to check and how to recover

Open an issue and compare task, comments, status and evidence. If a review fails, the pending
correction must be visible. A note that says "tested" needs a verifiable result, not just
generated text.

If a write times out after it has been sent, its result is **uncertain**: it may have arrived.
The adapter looks up the issue and its operation reference before repeating. If the local map is
lost, the links are rebuilt by checking against Redmine; the issues are not all created again. A
comment failure and a status failure can be independent and must be told apart.

## W-15. Share instructions in a wiki

Use this when the team wants to read the portal guide from its wiki. You need the approved
documents, a destination and a checked documentation integration. Having the issue integration
is not enough.

```text
Publish the portal approval guide in our wiki. Show me the pages you will
create or update and their differences. Do not publish private screenshots
or delete existing pages without a separate decision.
```

```mermaid
flowchart TD
    A[Choose approved documents] --> B[Read current pages]
    B --> C[Show tree and differences]
    C --> D{There is an edit conflict}
    D -- Yes --> E[Resolve it with the person in charge]
    E --> C
    D -- No --> F[Authorize and publish]
    F --> G[Check page and version]
```

1. `documenter` prepares an understandable guide and reviews its index. Closing a phase can
   hand documents to the adapter; that does not authorize just any content.
2. The project's documentation skill, for example `project-wiki`, reads the destination
   pages. The administrator must already have verified the read, update and versioning
   operations its tool offers.
3. The preview shows the structure and what changes. The adapter converts the Markdown to the
   wiki's format. If the page changed after it was read, the conflict is resolved before
   overwriting it. A platform without conditional version control keeps that limit; an
   indivisible update is not promised.
4. After the applicable authorization, it is published and the actual title, link and
   revision are checked. The receipts make a later update possible without duplicates.
5. If you want to bring changes back into the project, that capability must be implemented and
   checked separately. Both sides are compared, and conflicts and local metadata are kept; the
   local copy is not silently replaced.

Check the page with the account of a reader on the team. If a document is withdrawn locally,
its page is not deleted automatically. Attachments, deletions and permission changes need
specific decisions.

The same method works for a corporate wiki, Notion or another provider. They are integration
possibilities, not connectors that are installed because they appear in this text. The
[Redmine reference](../reference/redmine.md) keeps the contracts and official sources for
whoever prepares the adapter.
