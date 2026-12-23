# 3. Working with Jira and Confluence while keeping control of the project

**English** · [Español](../../guides/atlassian.md)

Jira organizes work as issues on a board. Confluence shares documents as pages.
They are two separate Atlassian products: you can use one, both or neither. Having
access to Jira does not mean you have access to Confluence.

custom-agents can prepare and maintain a view of the work in these tools when the
project configures it and the session has a compatible connector. The project's own
documents and checks are still required. In this chapter, keys such as `AREA-101`
are made-up examples.

## W-08. Prepare Atlassian for a team

### What you need to decide

Before connecting anything, answer these questions with the team. Which Jira project
will receive the issues? Who can see and change them? Where will the instructions live
in Confluence? Who authorizes publications? A Jira project is a workspace for issues;
a Confluence space groups documentation pages.

```text
We want to use Jira to track the portal tasks and Confluence for its
instructions. Help me choose among the destinations my account can see.
Show me a trial operation before publishing the whole plan.
```

```mermaid
flowchart TD
    A[Team chooses where to collaborate] --> B[Administrator connects the account]
    B --> C[Check destinations and permissions]
    C --> D[Save project preferences]
    D --> E[Review a pilot operation]
    E --> F{Is the result as expected?}
    F -->|Yes| G[Ready for the agreed use]
    F -->|No| C
```

### Steps the preparation should follow

1. The administrator authorizes the connector in the environment the team will use.
   The account and its credentials belong to that environment. Do not paste them into
   a request or save them in the handbook's examples.
2. The `/setup` command records which functions you want to use. Task tracking and
   document publication are chosen separately.
3. The adapter lists the destinations that are really accessible. Choose the project
   or space by its name and check that it belongs to the right department. Do not reuse
   an example key as if it were a valid identifier.
4. The team decides how issues are organized, who they are assigned to at first and
   where the pages go. The next section explains "per task" and "per phase". A domain
   persona defined in the project is not an account you can assign issues to.
5. The project preferences are saved. The diagnostic checks that they are well formed;
   that does not yet show that the account can write.
6. A pilot operation is prepared: one issue or one page, clearly labeled as a test, in
   the agreed destination. Review what will be created and with which account.
7. Once it has been authorized and run, check the link to the result. If it appears
   where you expected and with the right content, the team can accept that
   configuration for its intended use.

### Components involved

`/setup` coordinates the preparation. `jira-sync` is the skill that adapts the plan to
Jira; `confluence-publish` publishes documentation and, in its pull mode, brings changes
back. The connector's actual tools must exist and have the necessary permissions. Their
names and availability can vary with the installed integration.

The final answer should distinguish "preferences saved", "read checked" and "pilot write
checked". If access is missing, ask the administrator for the specific permission; the
assistant must not try to grant it to itself.

## Choose one issue per task or one issue per phase

This choice affects what the team sees on the board. It does not reduce the criteria each
task must meet in the local record.

**One issue per task** makes it easier to have different owners, individual priorities and
detailed tracking. For the portal you might have `AREA-101 Permissions`, `AREA-102 Record
decision`, `AREA-103 Screen` and `AREA-104 Verification`. Each issue represents its task.

**One issue per phase** gives a more condensed board. You might have "Foundation", "Use"
and "Delivery". The "Foundation" issue contains or references T-01 and T-02. It is not
finished when only T-01 is complete: the phase is judged on all the tasks that belong to it.

| Question from the owner | Per task | Per phase |
|---|---|---|
| Do I need to assign each part to a different person? | Usually clearer | You must explain how that detail is kept |
| Do I want an executive view with few issues? | There will be more issues | Groups the work without removing the plan's tasks |
| Where do I see the full criteria? | In the local task and its external reference | In the local tasks and the phase breakdown |
| What happens if one part is pending? | Its issue stays pending | The phase stays open until its conditions are met |

You can say "I prefer one issue per task because the owners change" or "I prefer one per
phase for management, keeping the local breakdown". If issues have already been published,
changing this decision means reconciling the existing ones. Deleting the map to start over
can create duplicates and break the relationship with the plan.

## W-09. Create the plan's issues in Jira

### What must be ready

You need an approved local plan, the chosen destination, an account with permissions and a
decision about tasks or phases. The planner prepares the work; the `jira-sync` skill adapts
it to the board through the available tools.

```text
Prepare the publication of the portal plan in the chosen Jira project.
Use one issue per task. Before creating anything, show me how many issues
there will be, their titles, the assignment and any parent item.
```

```mermaid
flowchart TD
    A[Approved plan and chosen destination] --> B[Read fields and existing issues]
    B --> C[Show the creation proposal]
    C --> D[Check authorization for the batch]
    D --> E[Create only what is missing]
    E --> F[Save confirmed keys and links]
    F --> G[Summary of created and pending]
```

### What happens with the portal example

The adapter reads T-01 to T-04 and looks up the issue types and fields the Jira project
requires. Some projects use epics or subtasks; others have different structures. A **parent
item** is an issue that groups others. The integration must check which relationships the
project allows instead of assuming they are universal.

The preview shows four issues, their titles and their assignment. If the team wants to group
them under an existing epic, the adapter checks which one it is and whether the relationship
is allowed. If Jira requires a field that is missing, it is resolved before creating anything.

Once the batch is authorized, the adapter checks the map of earlier publications. That map
remembers which issue corresponds to each task or phase. An issue with the same title is not
enough to prove that link, and may need reconciliation. The missing issues are created and
the identifiers confirmed by Jira are saved. When work resumes, the system can recognize
those issues and avoid creating them again.

### What you should receive, and what to do with a partial result

Ask for separate lists of new, already existing, failed and uncertain issues, with links
where they are confirmed. Open one and check its title, project, content and owner. "I have
prepared the JSON" does not mean "I have created the issues".

Imagine that Jira confirms three issues and the fourth is interrupted by a timeout: the
waiting time ends before the result is known. Do not repeat all four. Keep the three that
were confirmed and find out whether the fourth was created. If that cannot be shown, it
stays pending reconciliation. You can ask: "Check the result of the fourth one before
sending it again".

## W-10. Understand comments and status changes

### What each moment represents

An issue tells the story of the work. The implementation comment explains what changed; the
review comment, what was found; the QA comment, what was tested. None of them should be
published twice because a conversation was resumed.

Column names depend on your Jira. In this handbook "In progress" and "Done" are working
goals, not identifiers that work in every project. The adapter checks which status changes
are allowed for that issue.

```mermaid
stateDiagram-v2
    [*] --> Pending
    Pending --> InProgress: The task starts
    InProgress --> Review: Implementation ready
    Review --> InProgress: Confirmed problems
    Review --> Testing: Review satisfied
    Testing --> InProgress: Test failed
    Testing --> Closure: Tests pass and the coordinator closes
    Closure --> [*]
```

This diagram explains the method. **It does not promise that your board has those six
columns.** Review and testing can be shown through comments, with fewer statuses. What is
kept is the condition for considering the work finished.

### An example from start to finish

1. T-02 starts. The implementer announces it; the adapter can request whichever status your
   workflow uses for work in progress.
2. Saving the decision is implemented. The comment explains the changes and the checks that
   were run, with a link to the evidence. The issue does not move to Done just because the
   implementer has finished their part.
3. The review finds that a rejection without a reason is accepted. A comment for that attempt
   is added and the issue is reopened or kept open as needed.
4. The problem is fixed and the next attempt is recorded. The history keeps the earlier
   problem and its resolution; it is not deleted to look as if it never existed.
5. QA runs the cases and adds its result. If a case fails, the work goes back to correction.
   If they pass, QA hands the evidence to the coordinator.
6. The coordinator verifies the required checks and can request that the issue be closed. If
   the Jira workflow does not allow that transition, the limitation is explained and the
   external update stays pending.

### What the comments contain

An illustrative comment, not a real publication:

```text
[custom-agents · qa] Verification of T-02

A resolved request does not accept another decision,
and a rejection requires an explanation.
Result: satisfactory in the cases listed in the report.
Evidence: the initiative's test report.
Closing is up to the coordinator, once review and QA are complete.
```

The signature shows which role contributed the comment. The account that appears as the
author in Jira is the connector's account; no new human identity is created for each agent.
Mentions and assignments must use real identities from your system, with the corresponding
permissions.

`adversarial-review` coordinates the review comments for each attempt; `qa` provides the
verification result; the coordinator reflects the closure. The Jira adapter translates these
moments into concrete operations. Internal records prevent an already confirmed event from
being published again.

### Hours and operations that could not be confirmed

If time logging is enabled, it is calculated from the project's configuration and
measurements. Implementation and review are kept separate and the working-day rules apply. A
terminal's running time or an estimate does not become actual hours without explaining where
it came from.

A comment sent just before an interruption may exist even if its confirmation never arrived.
The adapter must look for it before repeating it. If it cannot be checked, ask for the result
to be reconciled. "Pending" does not always mean "it did not happen".

## W-11. Publish the instructions in Confluence

### When to publish

When a phase closes, the team can share the documentation that is ready. The documenter
maintains the instructions; `confluence-publish` adapts them for publication. The integration
does not replace reviewing what is about to be shared.

```text
Prepare the publication of the portal instructions in the agreed space.
Show me which pages will be created or updated and which documents
will be left out.
```

```mermaid
flowchart TD
    A[Phase documents ready] --> B[Choose pages and destination]
    B --> C[Compare with what is published]
    C --> D[Review changes and authorization]
    D --> E[Create or update pages]
    E --> F[Check links and pending items]
```

The adapter reads the chosen space and root page. It prepares a readable tree, for example
"Request portal" with pages for use, permissions and operation. It reads the existing pages
to keep their identity when updating and to detect changes made by other people.

The preview must say which documents are included and which are left out. Test reports with
screenshots, and other material excluded by the policy, are not published just because they
are inside the project. If you want to widen the scope, decide it explicitly and check what
the connector supports.

After the authorized publication, the confirmed identifiers and versions are saved. Ask for
the links and open the pages: check titles, hierarchy, text and any images that could be
published. If someone has edited a page since the last synchronization, it is not overwritten
to get rid of the conflict; the changes are compared.

A correct answer might be: "Use and Permissions were updated. Operation is pending because it
conflicts with a remote edit". That pending item needs a decision, not a general claim that
"Confluence is synchronized".

## W-12. Bring a Confluence change into the local files

### An everyday case

A manager improves the user instructions directly in Confluence. The local project still has
the previous version. The pull mode of `confluence-publish` lets you review the difference and
bring it in.

```text
Review the portal changes in Confluence and compare them with our documents.
Before updating the local files, explain the conflicts and what you would keep.
```

```mermaid
flowchart TD
    A[Read linked pages] --> B[Compare with local documents]
    B --> C{Are there incompatible changes?}
    C -->|Yes| D[Choose how to resolve them]
    C -->|No| E[Prepare the local update]
    D --> E
    E --> F[Apply authorized changes and review]
```

First, the relationship between the remote page and the local document is checked. A page that
appears in a search is not imported as if it were part of the project. Then the available
versions are compared and a proposal is prepared.

If only Confluence changed, the improvement can be brought in after the agreed review. If the
local file changed too, the conflict is shown. You can ask to keep one paragraph, bring in
another and review the combined result. The update must respect the local metadata the project
uses.

At the end, the coordinator summarizes updated files, skipped changes and pending conflicts.
Downloading the document does not prove that a program feature has been implemented; the plan
and its checks still follow their own path. If the edited text changes what the product must
do, treat it as a scope change, not as an editorial correction.

For configuration files, events, idempotency and tool contracts, see the
[Atlassian technical reference](../reference/atlassian.md).
