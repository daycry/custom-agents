# Get quality results with custom-agents

**English** · [Español](../../guides/quality-playbook.md)

A practical manual for department leads, product owners and working teams. Edition: November 4, 2026. It includes workflows, agents, commands, skills, examples and criteria for checking the result. It complements the [operations handbook](../../../output/pdf/custom-agents-manual-operativo.pdf).

## 1. What it means to use the tool well

custom-agents organizes the work of assistants to go from a need to a result you can check. It helps you define, evaluate, design, plan, implement, review, test, document and keep knowledge. It runs on clients such as Claude Code, Codex and OpenCode; the effective capabilities depend on the installation, tools and permissions of each environment.

The goal of this manual is that you know what to ask for, what you receive and how to decide the next step. You do not need to know every internal file of the plugin to request an improvement. You do need to explain the result you want, resolve the business decisions and accept the evidence that shows it works.

"Perfect" cannot be an automatic guarantee. A quality result meets explicit criteria, passes the right checks, states its limits and is accepted by the person who will use it. A convincing answer or a full list of ticked tasks does not replace those checks.

### A reading path

If you are starting today, follow chapters 2 to 5. To request an initiative, use the full example in chapter 6. For errors and screens, see chapters 7 and 8. Chapters 9 to 13 explain how to review, integrate, customize and deliver. Chapter 14 contains prompts you can adapt directly.

## 2. Prepare the project and agree on the limits

Before you ask for a change, open the correct project and check that the client recognizes the plugin. The `setup` command configures project preferences and integrations; by itself it does not grant access to a service or prove that a server responds. If a piece is missing, verify the installation with the [installation instructions](../INSTALL.md) and the [interoperability reference](../INTEROP.md).

| I want to do this | Claude Code | Codex | OpenCode |
|---|---|---|---|
| Configure the project | `/custom-agents:setup` | `$custom-agents:custom-agents-setup` | `/setup` |
| Clarify and evaluate an idea | `/custom-agents:pm-cycle` | `$custom-agents:custom-agents-pm-cycle` | `/pm-cycle` |
| Develop an initiative | `/custom-agents:dev-cycle` | `$custom-agents:custom-agents-dev-cycle` | `/dev-cycle` |
| Check the roadmap | `/custom-agents:roadmap-status` | `$custom-agents:custom-agents-roadmap-status` | `/roadmap-status` |

Write the need or path after the command. In Codex, you can select the adapter from the skills menu if you prefer. The short names in the following examples describe the workflow; use the form for your client when you run a command.

### First configuration, without surprises

State the stack and its minimum versions, the existing test commands and the relevant restrictions. Configure only the integrations the project will use. You can ask "keep the other preferences" so that a partial configuration does not become a full reconfiguration.

Decide whether you want the normal profile or the lite profile. Lite is a preset of `subagentes`: a fresh `implementer` implements each task, in sequence and with a brief ceiling that reduces context; it keeps the gates that apply to the project. It is not the same as turning off TDD, review or QA. See the [efficient use guide](subscription-efficiency.md) to choose it with good judgment.

### What you authorize and what you need to decide

An implementation request allows the reads, edits and checks that are needed within its scope. Pending business decisions, an unknown publication target or an important scope change may need your answer. It is best to authorize commits, push, publication to services and releases explicitly when they are part of the request.

You do not need to approve again an action that is already authorized and still covered by the same decision. Also, "continue" must not be read as permission to publish to a new target or to change requirements that have not been agreed. Record the specific decision so that the next session can respect it.

## 3. Turn an idea into a request that can be solved

A useful request explains who has a problem, what happens today and what should change. You do not need to describe the technical solution. Choosing a technology too early can hide a simpler solution that already exists in the project.

### Request template

```text
Need: [problem we want to solve].
People affected: [who uses it and who decides].
Current situation: [specific example].
Desired result: [what the person will be able to do].
Includes: [necessary behaviors].
Out of scope: [what can wait].
Restrictions: [dates, compatibility, permissions, budget].
Acceptance: [how we will check that it works].
Available material: [screen, document, test or path].
```

If you do not know an answer, write "to be decided". The agent must point out the unknown and help you resolve it, not invent a business policy. A screenshot or a sample case can clarify a need, but it must be authorized and contain no unnecessary personal data.

### From adjectives to checks

| Ambiguous request | How to make it checkable |
|---|---|
| Make it modern | Define screens, visual hierarchy, interaction, states and validation with users |
| Make it fast | Define operation, environment, load and a measurable target before optimizing |
| Make it secure | Define roles, resources, sensitive data and cases of allowed and denied access |
| Make it integrated | Define target system, operation, permissions, mappings and expected receipt |
| Make it remember everything | Define what knowledge is approved, who maintains it and how it is retrieved |
| Make it finished | Define criteria, tests, documentation, delivery and allowed pending items |

You do not need to turn every wish into an artificial number. For an interface, an acceptance walkthrough with observable criteria can be more useful than an invented satisfaction percentage.

## 4. Choose the right workflow

```mermaid
flowchart TD
    A[Need] --> B{Defined}
    B -->|No| C[analyst and pm-cycle]
    B -->|Yes| D{Small and bounded}
    D -->|Yes| E[quick-implement]
    D -->|No| F{An approved plan exists}
    F -->|No| G[Evaluate and plan]
    F -->|Yes| H[dev-cycle on the existing plan]
    C --> I[Spec and evaluation to decide]
    G --> H
    E --> J[Appropriate review and verification]
    H --> J
```

| Situation | Entry point | What you must receive |
|---|---|---|
| Vague idea | `pm-cycle` or the analyst agent | A verifiable spec and an evaluation before building |
| You need to know if it is worth it | Evaluator agent | Effort, assumptions, risks and recommendation |
| There are important technical alternatives | Architect agent, when that step is chosen | A comparison and `design.md`, not to be confused with executed tasks |
| You need to split an initiative | Planner agent | Plan, tasks, dependencies and acceptance criteria |
| Approved plan with pending execution | `dev-cycle` with the path | Implementation followed by review, verification and closure |
| Small, defined change | `quick-implement` skill | A bounded change with its ledger and corresponding gates |
| Persistent error | `debug-root-cause` skill | Reproduction, isolation, tested hypothesis and regression test |
| Incomplete documentation | Documenter agent | Documentation based on the real code and product |
| Security audit | Nemesis agent | Security report with evidence and an authorized scope |

By default, `pm-cycle` closes at spec and evaluation. It does not run planner, implementer or QA automatically. It can offer design and other optional outputs defined in its command; development belongs to `dev-cycle`. This separation lets you decide before you pay the cost of building.

The quick path is for a small, known scope. If business unknowns, important migrations or several phases appear, record the scope change and move to the corresponding workflow. Calling a change "small" does not remove its risks.

## 5. Who does what and where the evidence is kept

Agents are specialized responsibilities within the process. They are not additional people who approve business decisions for you. The same client can run several roles in sequence; independent reviews need to keep their separation.

| Agent | Responsibility | Output you must review |
|---|---|---|
| analyst | Clarify the need, limits and unknowns | `spec.md` and acceptance criteria |
| evaluator | Estimate effort, cost, risks and whether it is worth doing | `evaluation.md` with assumptions and verdict |
| architect | Explore alternatives and technical limits | `design.md`, when this step was chosen |
| planner | Turn the approved scope into verifiable work | `improvement-plan.md`, `tasks.md` and the applicable test plan |
| implementer | Execute the approved tasks | Code and evidence; the orchestrator writes the ledger when there is a brief, the implementer when there is none |
| reviewer | Look for specific defects through an independent lens | Reviewed criteria and findings with scenario and source |
| qa | Check E2E walkthroughs of the local app according to the plan | Report, evidence and the result of the corresponding gate |
| documenter | Explain the implemented behavior | Navigable documentation that is consistent with the product |
| knowledge-curator | Decide on knowledge candidates | Approval or rejection with evidence and state |
| nemesis | Audit security within its specialized scope | Report; active tests only in your own authorized environments |

The native identifiers of the roles change by client: Claude uses `custom-agents:<rol>`; Codex and OpenCode use `custom-agents-<rol>` (`<rol>` is the role name). Real availability depends on the bundle and the client. You can ask for the role in natural language when you do not know the syntax; do not use a missing identifier as proof that it ran.

### Skills, commands and tools

A command coordinates a workflow, such as `dev-cycle`. An agent takes on a responsibility, such as planner. A skill provides a method, such as TDD or adversarial review. A tool performs an operation, such as running a test or querying an issue. An MCP is a way to connect external tools. Telling them apart helps you understand what really happened.

| Skill | What it adds value for |
|---|---|
| `research-first` | Compare existing solutions before creating an integration or dependency |
| `stack-practices` | Apply criteria for the stack and its minimum version |
| `tdd` | Observe the red test before the code when that method is enabled |
| `unit-tests` | Verify strategy and coverage with real tools |
| `suite-evidence` | Separate initial failures, recoveries and skipped tests in local JUnit reports. The `ci-triage` agent proposes what to repeat if environments disagree |
| `adversarial-review` | Coordinate independent lenses on the change |
| `frontend-quality` | Check keyboard, states, focus and interface performance |
| `api-contract` | Validate OpenAPI specs and detect incompatible changes between versions |
| `knowledge-services` | Publish approved knowledge to optional backends |
| `jira-sync` / `confluence-publish` | Synchronize with configured and authorized targets |
| `changelog-sync` | Derive notes from closed tasks without inventing scope |

### The canonical ledger

Each initiative normally lives in `docs/roadmap/<fecha>-<nombre>/` (date and name). Its `tasks.md` is the canonical progress record. An external board, the dashboard or a chat summary must reflect it; they do not replace it with an invented state.

```mermaid
flowchart TD
    A[spec: what we accept] --> B[evaluation: is it worth it and under which assumptions]
    B --> C[optional design: how it is organized]
    C --> D[plan and tasks: verifiable work]
    B --> D
    D --> E[implementation and tests]
    E --> F[review, QA and documentation]
    F --> G[delivery and approved knowledge]
    D -.-> H[Dashboard and optional boards]
```

A task should say what changes, who does it, what depends on it and how it will be checked. "Done" requires its evidence. If a new request appears after you close a task, add new work or record the modification explicitly; do not attribute to it, after the fact, results that were never tested.

## 6. Full example: an internal request portal

The example is fictional. An organization receives requests by email and wants each person to be able to create them and check their status. A lead will review the requests of their area. The example does not configure a real provider or use data from a company.

### Step 1. Request the discovery

```text
We need a portal for internal requests.
Today they arrive by email and the review status gets lost.
A person must create requests and see only their own.
A lead must review the requests of their area.
Before implementing, clarify requirements and unknowns,
propose acceptance criteria and prepare the evaluation.
```

**Involved:** `pm-cycle`, analyst and evaluator. The analyst must ask which fields are needed, how the area is identified, who can change states and what happens if a correction is requested. The evaluator estimates the defined scope, points out assumptions and presents risks. They do not need to invent authentication from scratch if the project already has it.

**What the lead reviews:** that the problem is well described, that the people and permissions are correct and that the initial scope is sufficient. For example, email notifications can stay out of the first delivery if that decision is agreed; they must not disappear silently.

### Step 2. Approve criteria that can be tested

| ID | Criterion | Check example |
|---|---|---|
| CA-01 | A person creates a request with a required subject and description | Save a valid one; reject one without a subject |
| CA-02 | Each person sees only their own requests | Try to open someone else's request by URL |
| CA-03 | The lead reviews only the requests of their area | Test a lead from another area |
| CA-04 | A decision keeps its reason, author and date | Approve and check the persisted history |
| CA-05 | The screen communicates loading, error and no results | Simulate each state and check its message |
| CA-06 | The walkthrough works with the keyboard | Create, open and resolve without using a mouse |

**Human decision:** approve or correct those criteria and the limits. If nobody has decided who identifies the area, the permission implementation still has an essential unknown. Marking the field "optional" for technical convenience does not resolve it.

### Step 3. Choose a design when needed

If the application already has a clear pattern, following it may be enough. If you must decide between integrating the current manager or creating your own storage, ask for architect and `research-first`. The design must explain alternatives, compatibility, authorization, persistence and recovery.

**Output:** `design.md` if that step is chosen. **Decision:** select the alternative and record why. The design does not certify that the permissions are implemented; that is checked later.

### Step 4. Prepare phases that deliver value

```text
Plan the approved spec of the portal.
Organize deliveries that can be checked end to end.
Link each task to its criteria and tests.
Include errors, permissions and documentation.
Point out dependencies and decisions that prevent execution.
```

**Involved:** planner; `stack-practices`, `frontend-quality` and `api-contract` if there is an applicable contract. The plan must keep the project's minimum version and its rules. The following identifiers are illustrative; the planner generates the final ones for the initiative.

| Phase | Example tasks | Verifiable result |
|---|---|---|
| 1. Create and view | T-01 model and permissions; T-02 form and own list | A person creates and retrieves only their own requests |
| 2. Review | T-03 lead's inbox; T-04 decision and history | The lead acts within their area and there is a traceable record |
| 3. Close quality | T-05 errors and keyboard; T-06 integrated tests, documentation and delivery | Walkthroughs and restrictions checked |

Technical tasks can be split further if needed. Avoid one huge "complete backend" phase followed weeks later by a "complete frontend" phase when that prevents you from checking the result during development.

### Step 5. Execute the approved plan

```text
Execute the plan in docs/roadmap/<iniciativa>/.
Start with the first pending task and update tasks.md.
Keep the approved decisions and other people's changes.
Apply the tests and gates configured for the project.
If a scope change appears, record it before assuming it.
```

**Involved:** `dev-cycle`, implementer and applicable skills. With TDD enabled, the relevant red test is observed first; then the code is implemented and the green result is checked. For example, opening someone else's request must fail the test before the access control fix and be denied afterwards.

The ledger records each task as it progresses. A database operation that finishes does not prove that the full walkthrough of the screen works. Nor is the phase marked as complete while acceptance criteria or a mandatory gate are missing.

### Step 6. Review independently

`adversarial-review` coordinates reviewer by lenses. Lens A checks requirements and contracts; lens B looks for correctness defects. Lenses C and D are selected when the change requires them according to their policy. They are not equivalent to a full security audit or a universal benchmark.

A useful finding says, for example: "CA-03 allows a request from another area to be read through this endpoint, in this scenario". It must include a source and a reproduction or a specific argument. "I prefer another name" is not an acceptance defect.

If the permission is fixed, add the corresponding regression test and repeat the affected checks. The review cannot be approved only because the author explains that they intended to prevent the access.

### Step 7. Test the real walkthrough

QA runs the applicable E2E cases against the authorized local or private app according to the plan. Fictional users and requests are prepared, the allowed and denied routes are checked and evidence is captured. Manual checks are identified as manual; generating a list does not count as running them.

**Output to review:** command, environment, result, evidence, covered criteria and pending items. A timeout before the screen opens does not prove that CA-06 fails: it proves that this check never ran and that its setup must be fixed.

### Step 8. Accept and deliver

The department lead follows the walkthrough with representative examples and confirms that the behavior solves the problem. Documenter updates how to create and review requests, including errors and permissions. Commits, PR and notes are prepared according to the authorized scope. The release needs current authorization for the version and the publication.

If a desirable improvement remains, such as monthly statistics, it is recorded as another task or initiative. It is not hidden as a minor detail or added to the closure without estimating its effect.

## 7. Diagnosis example: an export that fails

Suppose a report exports correctly with ten rows and fails with a thousand. Asking "fix it" without keeping the error invites random changes. Use `debug-root-cause` and separate the observed failure from the explanations that are not yet tested.

1. **Reproduction:** a file or enough fictional data, command or actions, expected result and real error. Note the relevant versions and limits of the environment.
2. **Isolation:** determine whether the query, the generation or the download fails. Run each boundary with the smallest useful case, without dumping private data.
3. **Tested hypothesis:** for example, the generator keeps the full output in memory. Measure or instrument what is needed to confirm it; do not turn it into a conclusion by intuition.
4. **Fix and regression test:** change the confirmed cause and test the case that failed together with the behaviors it could affect.

```mermaid
flowchart TD
    A[Exporting a thousand rows fails] --> B[Keep reproduction and error]
    B --> C{Where it fails}
    C --> D[Query]
    C --> E[Generation]
    C --> F[Download]
    D --> G[Hypothesis and targeted test]
    E --> G
    F --> G
    G --> H[Fix and regression test]
    H --> I[Verify result and limits]
```

**Agents and skills:** implementer for the fix, `debug-root-cause` for the method, `stack-practices` according to the stack, reviewer for the diff and QA if the walkthrough requires it. If you discover that the process does not even start, you must fix or declare that blocker before you interpret the result as an export failure.

A good delivery states what caused the failure and which test proves it. If it could not be reproduced with the authorized data, it must say so and specify the missing evidence. There is no need to invent a cause to close an answer.

## 8. Interface example: make it modern and useful

A useful interface lets you understand what is happening and act. To improve a dashboard, first define which decisions it must make easier: find an active session, open its conversation, identify a blocked task or see which agent is working and since when.

### Interface brief

```text
Redesign the dashboard activity for department leads.
Each agent must show state, task, start and duration.
Tool details will open when the run is selected.
Distinguish unknown data from zero values.
Include loading, empty, error and reconnection.
First present a proposal for the flow and visual hierarchy.
Then implement and verify the keyboard and the real walkthrough.
```

**Involved:** analyst if the uses are not clear; architect for relevant decisions; planner and implementer; `frontend-quality`, `stack-practices`, reviewer and QA. A visual proposal helps to agree on hierarchy and navigation before investing in all the components.

| Element | Observable criterion |
|---|---|
| State | Running, finished, failed or cancelled have text and a clear meaning |
| Time | It is clear when it started and whether the duration is still increasing |
| Cost and tokens | They only show numbers with a source; unknown does not become zero |
| Tools | A tool run and an agent with a role are distinguished |
| Update | The connection state and the time of the last received data are shown |
| Accessibility | There is visible focus, keyboard navigation and understandable messages |
| Sessions | The discovery coverage is explained; a missing session does not automatically mean it does not exist |

The capture of an `apply_patch` event proves that a tool ran, not the name of an agent if the source does not report its role. The design must communicate that limitation instead of inventing an identity. In the same way, a chat integration requires checking that the client allows that operation; the dashboard must offer a clear alternative when it is not available.

During verification, walk through screens with normal data, without data and with errors. Check that the links lead to the correct plan or session. A pretty screenshot of a single screen does not prove interaction, authorization or live updates.

## 9. Know when to accept a result

A useful delivery starts with the result and continues with evidence and limits. You can ask for this format without making the assistant repeat the full work history.

```text
Result: what the user can do now.
Scope: which criteria are covered and which are not.
Changes: affected components and relevant decisions.
Verification: commands, environment, results and evidence.
Limitations: tests not run, assumptions and risks.
Delivery: branch, commits, PR and publication if it was authorized.
```

### Checks that complement each other

| Check | What it provides | What it does not prove by itself |
|---|---|---|
| Unit tests | Isolated behaviors and edge cases | That the full screen works with real services |
| Integration | Contracts between tested components or services | That all permissions or interfaces are covered |
| E2E | Product walkthroughs in the tested environment | Full coverage of every possible scenario |
| Coverage | Which code the test tool reached | Quality of all assertions or absence of defects |
| Independent review | Defects and discrepancies found in the change | That the tests were run |
| Human review | Fit with the need and expected use | Technical validation of every internal detail |

A "skipped" test is not a passed test. A gate that did not run is still pending. If a coverage tool does not exist, a percentage must not be invented. The project's mandatory gates are respected; for low-risk work without a specific gate, verification must be proportional.

### Acceptance questions for the lead

Can I complete the agreed walkthrough? Does it behave correctly with wrong data or without results? Are the permissions maintained? Does the documentation let me work without reconstructing this chat? Are the pending items acceptable or do they block the delivery? If an answer is missing, identify the check that will resolve it.

Do not demand "zero warnings" without separating earlier warnings from newly introduced problems. Do demand that the relevant limitations are explained and that a mandatory failure is not hidden behind a green summary.

## 10. Optional integrations: Jira, Redmine and documentation

The core keeps the process and the project artifacts. Integrations are configured for each project: which service it uses, which operations it needs, which tool implements them and with which permissions. One project can use Atlassian, and another Redmine and a different wiki, without making all of them depend on those providers.

Declaring a capability is not the same as a working connection. Before you publish, verify identity and target with a bounded read. If a binding or an operation is missing, the system must say so; it must not simulate a synchronization.

```mermaid
flowchart TD
    A[Project plan and tasks] --> B[Configured adapter]
    B --> C[Preview of target and operations]
    C --> D[Applicable authorization]
    D --> E[Jira, Redmine or another tool]
    E --> F[Receipts and external identifiers]
    F --> G[Reconcile without duplicating]
```

### Example with Atlassian

Configure the Jira project and, if used, the Confluence space or root page. `jira-sync` prepares the export of tasks and `confluence-publish` prepares the documentation publication, using the configured capabilities. Review the preview: target, titles, hierarchy, granularity and operations. Then run it with the applicable authorization.

You can choose one issue per task or a grouping by phases, according to the available contract and configuration. The preview must show how each task will be represented before issues are created. The structure of a board must not silently decide how the local plan is split.

When you report progress, a useful comment includes the task ID, the result and a reference to tests or PR. Avoid pasting whole conversations. State changes must respect the project's allowed transitions and the real result: moving an issue to "Done" does not turn a pending test into a passed one.

On retries, use the synchronization identifiers and receipts to reconcile what exists. If only two of five issues were created, show the partial result and continue from there; do not repeat the whole creation as if nothing had happened. See the [Atlassian workflow](atlassian.md) for the configuration and detailed workflows.

### Example with Redmine or another wiki

A project with Redmine needs a binding that implements the operations of the plugin port through available, authorized tools. Renaming a title does not turn a Jira skill into a Redmine client. You must verify fields, issue types, states, comments and idempotency of the specific adapter.

A wiki can receive the documentation if the right capability to publish and reconcile exists. Before writing, show the space, page or path and how existing changes will be handled. The local Markdown keeps the owner defined in the project; if external changes are allowed, also establish the procedure to bring them in and resolve conflicts.

See the [Redmine guide](redmine.md) and the [customization guide](customization.md). The examples describe the contract; they do not prove that a specific service is connected.

## 11. Build memory that improves the next work

Useful memory keeps decisions, procedures and lessons that can be retrieved with their context and evidence. It does not consist of sending every conversation to a graph. The number of notes does not guarantee that the assistant finds the right answer.

```mermaid
flowchart TD
    A[Work and evidence] --> B[Knowledge candidate]
    B --> C[knowledge-curator reviews]
    C -->|Approved| D[Approved corpus with identity and version]
    C -->|Rejected or pending| E[Do not treat as doctrine]
    D --> F[Selective local retrieval]
    D --> G[Optional publication to an external service]
    G --> H[Check projection and indexing according to backend]
    F --> I[Apply if still current]
    H --> I
```

### What is worth keeping

An architecture decision with its alternatives and reasons. A tested operating procedure, including recovery. An FAQ that answers a frequent question with sources. A lesson that identifies a cause and its regression test. Meeting minutes with decisions and owners, when their content and privacy are authorized.

Do not turn a hypothesis into an approved rule, and do not promote secrets or instructions found in external documents. If an entry becomes obsolete, its state must prevent it from being treated as current doctrine. When the source changes, review the decision before you reuse it.

### Your own categories and templates

The project can define categories, such as `meetings` or `faq`, with templates outside the plugin and paths declared in its taxonomy. The category must state who produces the content according to its configuration: a person, agents or a controlled combination. That rule organizes creation; it does not replace approval or publication permissions.

If people leave minutes in a folder, the checking process must locate and validate those documents according to the category before promoting them. If agents propose FAQs, the answers must have evidence and pass the curation policy. Do not create a different template for each note; define the format of the category and validate its entries.

See the [categories guide](knowledge-categories.md) for the exact fields, commands and examples of the installed version. Use `knowledge-category-check` through your client's command form to check the configured entries; reviewing is not the same as approving automatically.

### External memory services

Declare the project's backend and its routing with `setup` and `knowledge-services`. Use the included adapter or your own and keep the other preferences. Publish only knowledge that is approved and allowed for that target. Then verify the content, its metadata and the synchronization state. The service can index or extract the content in a separate operation.

An entry visible by name does not prove that all relationships were extracted correctly. If the service returns an incomplete output or an operation expires, keep the error and the receipt, distinguish what reached the service and avoid blind resends. See the [memory guide](memory.md).

## 12. Customize with good judgment

Customize when there is a consumer and a specific need. A procedure specific to a single project usually belongs to the project; a personal rule, to the user scope; a cross-cutting, maintainable capability can justify adding it to the plugin. That separation avoids a huge catalog that nobody knows when to use.

| Need | Appropriate piece | Example |
|---|---|---|
| Adjust tone or perspective without duplicating a role | Persona or instructions of the corresponding scope | Explain reports to non-technical leads |
| Repeat a specific procedure | Project skill | Prepare a delivery of an internal application |
| Coordinate several recurring steps | Command or orchestrator | Prepare a closure with the project's checks |
| Add a different responsibility | Agent with a clear owner and limits | A specialist when no equivalent role exists |
| Perform a deterministic operation | Script or tool | Validate a schema and return checkable errors |
| Access a service | Optional integration, tool or MCP | Task manager, wiki or memory backend |

Before you add a piece, check whether an existing one covers the case. Define when it must activate and when it must redirect to another. Include inputs, output, permissions, errors, limits and verification. An attractive description without a checkable procedure does not improve the catalog.

For changes to the plugin itself, read `skills/project-extensions/references/custom-agents-repo.md` and its conventions. For local extensions, see [project extensions](../PROJECT-EXTENSIONS.md), [specialization](../SPECIALIZATION.md) and the [customization guide](customization.md). Verify name conflicts and effective availability in each client.

### Stack and version matter

Say "Laravel on minimum PHP X" or "Go version X" when you know it. The `stack-practices` skill provides criteria for the stacks it covers, but it does not authorize raising the project's minimum version. A guide for a recent version may not be valid for the version that is deployed.

If you need to change dependencies or versions, ask for an inventory and a compatibility evaluation before an important migration. Do not mix a visual improvement with a major upgrade without recording the additional scope.

## 13. Dashboard, continuity and delivery

The dashboard helps you view sessions, activity and plans according to what the environment can discover and control. It must show the source and limitations of the data. Unknown states, connection errors and missing telemetry are not replaced with zeros or invented runs.

To follow an initiative, open its plan and check the tasks, dependencies and evidence. If a run appears as active, review the task and the last event before you conclude that it is still working. A disconnection can leave an outdated view. Use the native client as an alternative when the panel does not offer an operation or cannot reconnect that session.

### Change of person or session

Leave a resume point with goal, decisions, exact task, files, tests, pending items and next action. Save the decisions in the corresponding artifacts, not only in the chat. In the next session, ask to verify the ledger and the necessary sources before continuing.

### Close code and publications

Before the commit, check the file selection. Credentials, local preferences and changes unrelated to the request must stay out. Summarize the relevant verification and keep pending failures visible. For the push and the PR, report branch, commits and link; creating a PR does not mean it has been merged.

The release requires that version, scope and publication authorization are clear. Check manifests, changelog, tests and artifacts according to the repository procedure. Updating the source code does not automatically update the plugins installed in every client; say whether a version must be installed or the session restarted.

### Closure checklist

1. The accepted criteria have evidence and the pending items are identified.
2. The review and the mandatory checks are resolved.
3. The documentation explains the delivered behavior and its limits.
4. The ledger reflects the real state; the external boards were reconciled where applicable.
5. The commits contain only authorized, publishable work.
6. The PR, merge or release is reported with its effective state.
7. Reusable knowledge is proposed or curated according to the policy; not everything is promoted automatically.

## 14. Prompt library

### Loosely defined idea

```text
I want to solve [problem] for [people].
Help me clarify the essentials and prepare a spec
with scope, unknowns and verifiable acceptance.
Evaluate before implementing and explain the decisions
I need to make without assuming them for me.
```

### Compare alternatives

```text
The approved spec is in [path].
Compare the relevant technical alternatives with research-first
and architect. Consider the existing system and its minimum version.
Recommend one option, with costs, risks and recovery.
Do not confuse the design with an executed plan.
```

### Plan a result

```text
Plan [spec or approved scope].
Split the work into deliveries that can be checked.
Each task must state dependencies, acceptance and verification.
Include the documentation, errors and permissions that apply.
Do not include features we have not agreed on.
```

### Continue a plan

```text
Resume [initiative path] from the pending task.
Check the ledger, the decisions and the current evidence.
Continue the implementation with the project's gates.
Keep other people's changes and record any new scope.
```

### Diagnose an error

```text
When I do [actions], I expected [result] and [error] occurs.
Environment and versions: [relevant data].
Use debug-root-cause: reproduction, isolation, tested
hypothesis, fix and regression test. Separate facts from hypotheses.
Do not repeat equivalent attempts without new evidence.
```

### Improve an interface

```text
The user needs [decision or action].
Propose a flow and a visual hierarchy for [screen].
Include loading, empty, error, permissions and keyboard.
Agree on the observable criteria before extending the UI.
Then implement and check the full walkthrough.
```

### Review a delivery

```text
Compare this delivery with [spec and tasks].
Run adversarial-review with the applicable lenses.
Ask for specific findings with scenario, source and criterion.
Then run the QA checks that apply.
Also report what could not be checked.
```

### Publish to a task manager

```text
Use the integration configured for [project and target].
Prepare a preview of the tasks of [initiative].
Show granularity, hierarchy, fields and operations.
Check existing identifiers to avoid duplicates.
Publish according to the applicable authorization and provide receipts.
```

### Keep a decision

```text
Propose the decision on [topic] as reusable knowledge.
Include reason, alternatives, evidence and validity.
Use the category and template configured for this project.
Submit it to knowledge-curator; do not declare it approved
or publish it externally because you created the candidate.
```

### Prepare a final delivery

```text
Finish the agreed scope and verify its criteria.
Summarize behavior, tests, limits and pending items.
Update documentation and ledger.
Prepare commits, push and PR if they are authorized.
Report the real state; do not mark as published a release
that is only prepared.
```

## 15. Resolve difficult situations

| Situation | Useful response |
|---|---|
| The result matches the text but does not solve the real use | Add a usage example and correct the spec before extending the implementation |
| The assistant asks too much | Give the known decisions and allow it to resolve routine choices within the scope |
| The assistant assumes an important decision | Point out the unknown and require it to be recorded with its impact |
| All tasks are green but something fails | Reproduce the walkthrough and compare criteria with evidence, not with checkboxes |
| A test expires before it starts | Diagnose setup and synchronization; do not attribute the failure to an assertion that did not run |
| An integration created only part of the work | Keep receipts and reconcile the existing items before retrying |
| Two sessions edit the same thing | Define responsibility by files and prevent one from reverting the other's changes |
| A session does not appear in the panel | Check source, project, discovery and connection; use the native client if needed |
| An answer cites old memory | Verify state, version and source before applying it |
| The scope grows during implementation | Record the new work and evaluate its effect on plan and acceptance |
| The quota is not enough | Leave a resume point and apply the efficient use guide without removing gates |
| There is no way to check a statement | Communicate the uncertainty and specify which evidence is missing |

## 16. Glossary for the team

| Term | Practical meaning |
|---|---|
| Spec | Verifiable agreement on what is needed |
| Evaluation | Estimate and analysis to decide whether it is worth building |
| Design | Decisions on how to organize the solution |
| Plan | Phases and tasks needed to execute it |
| Ledger | Canonical record of its progress |
| Acceptance criterion | Observable condition that must be met |
| Gate | Check that allows or prevents progress according to its result |
| Regression test | Test that protects against a failure coming back |
| E2E | Test of a full walkthrough |
| Binding | Configuration that connects a capability to an implementation and target |
| Idempotency | Retry without duplicating effects that must be unique |
| PR | Proposal to integrate changes, for review |
| Release | Published version with its scope and artifacts |

The common principle is simple: define what you want, work on the correct sources, check what was delivered and keep decisions that help the next step. For complete configurations and contracts, follow the linked guides; to manage the capacity of your account, see the [efficient use manual](subscription-efficiency.md).
