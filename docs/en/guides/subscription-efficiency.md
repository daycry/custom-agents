# Get the most out of Claude and Codex with a subscription of about 20 USD

**English** · [Español](../../guides/subscription-efficiency.md)

A practical guide for custom-agents users. Edition: November 4, 2026. Provider prices and commands were checked against official documentation on that date; check your account for current availability, taxes, quota and resets.

## 1. What you will achieve with this manual

You will learn to spend the capacity of your account on the work that adds value: understand the problem, change what is needed and check the result. The goal is to finish more acceptable tasks with the same subscription, by reducing irrelevant context, repeated exploration and retries without a diagnosis.

You do not need to know how to program to apply the routines and prompts. When a command appears, type it in the indicated client; terminal commands are not universal messages for any chat. Chapter 4 distinguishes the interfaces.

Start with chapters 2 to 5. Use chapters 6 to 11 while you work. Keep chapter 12 as a daily routine and see chapter 14 when the quota runs out too soon. For the complete quality process, follow the [guide to results with custom-agents](quality-playbook.md).

### The decision that helps most

Give the assistant a goal that can be checked and the context needed to solve it. A four-line request that forces guessing usually causes more work than a fifteen-line request with a good example and an acceptance criterion.

For example, replace "improve the reports" with "in the monthly report, add a start and end date filter; keep the current export and check the case without results". The second request makes it possible to locate, implement and verify a specific improvement.

## 2. Understand what you are paying for

Claude Pro advertises 20 USD with monthly billing and includes Claude Code; the annual option has a different price and is paid in advance. Taxes and conditions may vary. [Official Claude pricing](https://claude.com/pricing).

The Codex documentation includes ChatGPT Plus among the plans with access and publishes its monthly price of 20 USD. The included usage depends on the work and on the plan conditions. Using an API key is a different billing mode. [Codex plans and usage](https://learn.chatgpt.com/docs/pricing).

| Concept | What it means | What to do |
|---|---|---|
| Subscription | Access to capabilities and to a usage quota under the plan conditions | Check the plan and the account you signed in with |
| Usage quota | Capacity available during a period; there may be several limits | Look at the indicator and the reset date of your account |
| Context window | Information a conversation can handle at that moment | Keep the useful state and remove what no longer applies |
| Tokens | Units with which the model processes and produces information | Use them to compare compatible measurements, without converting them automatically into quota |
| API or additional credits | Another form of consumption that can generate charges | Enable it only with a deliberate budget |
| Cache | Technical reuse of processed content | Take advantage of stable, relevant context; do not assume everything is free |

In Claude, usage limits and length limits are different. The documentation describes five-hour and weekly limits for paid plans, with the particular conditions of each plan. Usage across its interfaces shares the account limit. A new conversation frees context, but does not reset that quota. [How Claude limits work](https://support.claude.com/en/articles/11647753-how-do-usage-and-length-limits-work).

In Codex, do not deduce "I have twenty tasks left" from a percentage or from the price of an API. The documentation warns that model, task size, context and tools have an influence; message estimates are not a guaranteed amount. Check the usage panel for the current state. [Codex usage](https://learn.chatgpt.com/docs/pricing).

### Three indicators worth separating

If the conversation is almost full, you need to manage context. If the quota is used up, you need to wait for the indicated reset or decide consciously on another mode. If an external tool fails, you need to diagnose that tool: compacting the conversation does not fix a wrong URL or a denied permission.

```mermaid
flowchart TD
    A[The session cannot continue] --> B{Which warning appears}
    B -->|Context or length| C[Save state and compact or open another session]
    B -->|Plan quota| D[Check the reset and pause model work]
    B -->|Tool or permissions| E[Diagnose the specific error]
    C --> F[Resume with pending sources and task]
    D --> G[Prepare materials or run local checks]
    E --> H[Repeat only the corrected operation]
```

## 3. Prepare a session in ten minutes

### Step 1. Check where you are working

Open the correct project folder and confirm which client you are using. In a project with several branches, state the working branch. If you only want analysis, say so before modifications start. Do not paste passwords or complete configuration files to show that a connection exists.

### Step 2. Check your access mode

In the application, review the account and the plan. In Claude Code, check `/usage`; in Codex CLI, `/status` and the usage panel. These are state checks, not instructions to change the plan. If API usage or additional credits appear, check whether that matches your intention.

### Step 3. Choose a task with a clear end

"Finish T-03 of the plan" or "explain why this test case fails" lets you decide when to stop. "Review everything and make it perfect" leaves open the number of searches, changes and checks. You can ask for a broad review, but define its areas and its output: for example, a risk report before changing anything.

### Step 4. Give an entry point

Point to a file, a screen, a failing test or the path of the plan. You do not need to guess all the affected files: the assistant can locate them. The entry point reduces the need to inspect areas unrelated to the problem.

### Step 5. Ask for a proportional check

A text correction can be verified by reading the result. A permission change needs allowed and denied cases. An interface change requires checking states and navigation. Saving does not mean declaring success without evidence.

Prompt to start:

```text
Goal: add the date filter to the monthly report.
Entry point: Reports screen and its current test.
Keep the existing export.
Acceptance: valid range, inverted range and no results.
First locate the responsible files and work there.
Extend the scope if you find a necessary dependency.
Deliver changes, checks and pending limitations.
```

## 4. Commands and screens: where each thing works

The following commands belong to the indicated clients. A Desktop application can include a code view and a general chat with different capabilities. If a command does not appear, check the help of the installed client instead of moving it to another interface by intuition.

| Action | Claude Code CLI | Codex CLI |
|---|---|---|
| See usage or state | `/usage` | `/status`; account usage panel |
| See the context distribution | `/context` | Context information available in the status or interface of your version |
| Choose a model | `/model` | `/model` |
| Adjust effort | `/effort`, if the model and version allow it | `/model` or `/model --reasoning=high`, if the model allows it |
| Summarize the active history | `/compact` | `/compact` |
| Start a different conversation | `/clear` or a new session | New session from the interface |
| Review MCP servers | `/mcp` | `/mcp` |

The Claude Code commands above are documented in [cost management](https://code.claude.com/docs/en/costs) and [model configuration](https://code.claude.com/docs/en/model-config). For Codex, see [developer commands](https://learn.chatgpt.com/docs/developer-commands?surface=cli). The effective options can depend on version, plan and organization policies.

In the general chat of Claude or ChatGPT you can apply the techniques of this manual in natural language, even without those commands or direct access to the repository. In that case, provide relevant fragments or authorized files and ask for the checks that can really be run. Do not confuse an explanation of a change with a change applied in the project.

OpenCode uses the authentication and provider it has configured. Installing custom-agents there does not prove that the usage is included in Claude Pro or ChatGPT Plus. Check the official conditions of the access route you use before you assume it.

### Plugin commands

These are different from the commands of the client itself:

| Goal | Claude Code | Codex | OpenCode |
|---|---|---|---|
| Configure the project | `/custom-agents:setup` | `$custom-agents:custom-agents-setup` | `/setup` |
| Define and evaluate an idea | `/custom-agents:pm-cycle` | `$custom-agents:custom-agents-pm-cycle` | `/pm-cycle` |
| Run the development cycle | `/custom-agents:dev-cycle` | `$custom-agents:custom-agents-dev-cycle` | `/dev-cycle` |

Add the description of the work after the name. In Codex you can select the adapter in the skills menu. If it is not available, verify the installation with the [interoperability guide](../INTEROP.md); typing its name does not install the capability.

## 5. Choose model and effort according to the work

Use the most efficient model that completes the task with the necessary checks. For a difficult decision, a more capable model can avoid several failed attempts. That is why it is worth comparing the cost of the accepted result, including rework, and not only the first answer.

| Work | Recommended starting point | When to scale up |
|---|---|---|
| Correct text or explain a fragment | Efficient model available, low effort where appropriate | The explanation contradicts the source or essential context is missing |
| Small change with clear acceptance | Usual coding model, moderate effort | The change crosses several modules or difficult failures appear |
| Investigate a reproducible error | Usual model with evidence and one hypothesis at a time | The problem has concurrency, hidden states or contradictory causes |
| Architecture, migration or permissions | Model with greater reasoning capacity | Specialized review and additional tests according to the risk |
| Run a deterministic check | Test tool or suitable script | The model interprets the results when needed |

This table is a working recommendation. It does not force you to use a specific model or replace the project policy. Claude lets you configure model and effort; skill or subagent definitions and managed policies can change the effective level. [Claude Code configuration](https://code.claude.com/docs/en/model-config).

Codex also distinguishes models suited to speed, coding and complex reasoning. Choose among those your account offers and verify the result on your task. [Model selection in Codex](https://learn.chatgpt.com/docs/model-selection).

### Speed is not the same as savings

Accelerated modes can consume more quota or credits than standard mode. Review the conditions before you enable them. In Codex, `/fast` changes the mode; do not run it as if it were a state query. If the goal is to stretch the subscription, start in standard mode and change because of a specific time need. [Codex usage and modes](https://learn.chatgpt.com/docs/pricing).

Do not ask "always reason at maximum" as a permanent instruction. Reserve the additional effort for the decision that needs it and keep the checks. Also, do not downgrade the reviewers of a critical project only because the implementation looked simple.

## 6. Give useful context without loading the whole project

Context is the assistant's work table. It must contain the applicable rules, the problem and the sources needed to decide. An irrelevant file takes up space; an omitted essential file can cause a wrong solution.

### A reading order that works

First, the goal and the acceptance criteria. Then, the responsible file or component and its tests. Next, the dependencies the change uses. Finally, the specific documentation that resolves a doubt. If the behavior is spread across several services, the assistant must extend the reading and explain the limit it found.

It is reasonable to ask for searches by name, symbol or error before opening complete files. For long logs, keep the original as evidence and show the fragment that contains the failure, its context and the exit code. A summary without the real error makes diagnosis harder.

Prompt for a bounded exploration:

```text
Investigate where the date range of the report is validated.
Start with the form, the endpoint and their tests.
State the responsible files and a verifiable hypothesis.
Do not modify the code yet.
If a necessary dependency is missing, locate it and explain why.
```

### Permanent instructions and detailed documentation

Keep in `CLAUDE.md` or `AGENTS.md` the stable rules that really apply to the project: check commands, essential restrictions and where the extended information is. Avoid turning them into a full copy of the product manual. Claude documents how it loads these persistent instructions. [Claude Code memory and instructions](https://code.claude.com/docs/en/memory).

Put specific procedures in skills or linked documents and load them when they are relevant. Having a skill installed does not mean that all its content always enters every conversation: Claude distinguishes discovery from loading the body, with particular rules according to the invocation. [How skills work](https://code.claude.com/docs/en/skills).

### Reuse a read without trusting an old summary

If the assistant has already read a file, it does not need to read it again out of habit. But it must check whether the file changed when that information will decide something important. The custom-agents source receipt lets you check declared bytes; it does not certify that the read covers the whole project or that the conclusion is correct.

See the [plugin's efficiency policy](../TOKEN-EFFICIENCY.md) for its limits. Do not copy receipts between projects or present a matching hash as a functional test.

## 7. Continue, compact or open another session

Continue in the same session when the task and the sources are still the same. Compact when you need to keep the goal but the history accumulates details that no longer help. Open another session when you change problem or project; provide a handoff summary if there is a real dependency.

```mermaid
flowchart TD
    A[I am about to start the next step] --> B{Is it the same goal}
    B -->|No| C[New session with the minimum necessary context]
    B -->|Yes| D{Is the history still useful}
    D -->|Yes| E[Continue and read only necessary changes]
    D -->|No| F[Save a resume point]
    F --> G[Compact, keeping decisions and pending items]
    G --> H[Verify the sources that may have changed]
```

### A good resume point

It must let another session understand what remains and how to check it, without reconstructing the whole conversation. Save it in an authorized location of the project or copy it at the start of the next session. Do not include secrets, private transcripts or claims of success without a reference to their evidence.

```text
Goal and scope: date filter of the monthly report.
Plan and task: docs/roadmap/<iniciativa>/tasks.md, T-03.
Done: range validation and unit tests.
Pending: check the screen with the keyboard and the export.
Decisions: keep the current format of the exported file.
Evidence: command, result and path of the test report.
Changes: branch and files; state other people's changes that were preserved.
Blockers: none known / describe the specific blocker.
Next step: run the pending check of T-03.
```

Then ask "resume T-03 with this state; verify the ledger and the necessary sources". Avoid "analyze everything again" if there is no reason. Compaction can lose details; the project's ledger and evidence keep the state that can be checked. Do not compact to try to reset subscription limits.

In Codex, a fork with `/fork` starts from the existing history. Use it to explore a related alternative; do not assume that it creates an empty, cheap context for another topic. [Codex session commands](https://learn.chatgpt.com/docs/developer-commands?surface=cli).

## 8. Use custom-agents without multiplying work

The choice of workflow matters more than arbitrarily shortening each answer. For a small, defined change, the `quick-implement` skill avoids an unnecessary discovery phase and keeps the ledger and the corresponding checks. For a vague idea, `pm-cycle` lets you clarify and evaluate it before you pay the cost of implementing a wrong solution.

If an approved plan already exists, state its path and the pending task. Do not ask the system to create another equivalent plan. If the scope changed, add or adjust the tasks explicitly before executing them; a finished task must not appear to cover a later request.

### Lite profile

Ask the `setup` command to configure only the `lite` profile and keep the other preferences. This profile is a preset of `subagentes`: it limits the dispatch context with a brief ceiling, and a fresh `implementer` implements each task, in sequence (without a parallel batch), never the main thread. It keeps sequential fresh reviewers, the chosen TDD, review, QA and coverage; by itself it does not change your commercial plan or guarantee a model or a number of tokens.

```text
Configure only the lite profile of custom-agents for
this project. Keep the other preferences and show me
the effective profile. Keep the project's checks.
```

If the mandatory brief does not fit or the component that must write it is missing, split the task or repair the bundle. Do not cut acceptance requirements to force the dispatch to continue. The effective rules are in the [setup command](../../../commands/setup.md).

### When another agent adds value

An independent review or a specific question about a module can justify another context. Asking three agents to read the complete project for the same goal usually duplicates information. For each one, define a question, sources, responsibility and output format. Parallelism sometimes reduces waiting time; it does not mean less total consumption.

Do not remove the independence of the review to save. In tasks with mandatory review, use a concise handoff with criteria and evidence. See the [quality workflow](quality-playbook.md) to distinguish implementation, review and QA.

## 9. Tools, MCP and memory

Connect what the task needs. A project that only needs to correct a form does not have to query an issue tracker, a knowledge graph and five external search engines. Keeping integrations available does not force you to use them at every step.

Review `/mcp` and, in Claude Code, `/context` to understand what is loaded. Tool definitions can be discovered in a deferred way; do not assume that all of them load in full at startup. Also, do not disable a tool required by your organization's policy without considering its function. [Context and tool management in Claude Code](https://code.claude.com/docs/en/costs).

### Search memory by question

Ask "retrieve the approved decision about delivery retries" instead of "load all our memory". Check the identity, version, state and source of each relevant result. An unapproved proposal does not have the same value as an accepted decision; an obsolete fact must not override the current code.

External memory services are optional integrations. Publication, indexing and querying are different operations, and their services can have their own costs. Configuring a URL does not prove that the connection works or grant permission to send the whole project. See the [memory guide](memory.md) for the approval workflow and the configuration.

### Wait without asking the model again

If a suite or a pipeline is already running, use its waiting or tracking mechanism. Do not ask "has it finished yet?" every few seconds if that causes new model turns. When it ends, the result and the actionable errors are enough; keep the complete log to investigate failures.

## 10. Avoid loops that consume the session

When a test fails unexpectedly, keep the exact command, the error and the exit code. Formulate a hypothesis, change one cause and repeat the relevant check. If the evidence does not change, stop repeating the same attempt and start a root cause diagnosis.

An expected RED failure when you write the test first is part of TDD. A service that does not start, or a test that expires before it reaches the semantic case, is a different problem; do not present it as proof that the business logic fails.

```mermaid
flowchart TD
    A[Unexpected failure] --> B[Capture error and reproduction]
    B --> C[Specific hypothesis]
    C --> D[Minimum change that tests it]
    D --> E{What the evidence shows}
    E -->|Confirms| F[Fix and run the regression test]
    E -->|Refutes| G[Isolate another cause]
    G --> C
    F --> H[Verify criteria and close]
```

Prompt to get out of a loop:

```text
Stop equivalent retries. Summarize the reproduction,
the tested hypotheses and the evidence for each one.
Apply debug-root-cause to isolate the remaining cause.
Keep the complete error and do not declare a timeout green.
```

Do not repeat the whole suite after a prose edit if it does not affect any checked contract. Do run the checks the project requires, and extend verification when a failure or a new change justifies it. Proportionality depends on the risk, not only on the number of changed lines.

## 11. Reusable prompts

### Ask for a bounded change

```text
Implement [change] in [component].
It must meet [specific criteria].
Keep [behavior that must not change].
Start with the responsible sources and their tests.
Keep the project's gates and justify any scope extension.
At the end: result, tests and real pending items.
```

### Resume without reconstructing the project

```text
Resume [plan path], task [ID].
Check the ledger and the changes since the last evidence.
Reuse the reads that are still valid; reread what changed.
Continue with the next pending criterion.
```

### Ask for a concise answer that keeps the evidence

```text
Give the result briefly, with affected files,
verification commands, result and limitations.
Keep the complete logs in the authorized evidence.
Do not hide errors or omit criteria to shorten the delivery.
```

### Choose before running expensive research

```text
I need to decide between [A] and [B] for [goal].
Compare compatibility, maintenance and operating cost
with official sources. End with a recommendation and open questions.
Do not build prototypes or make additional paid calls
unless we have agreed on their scope and budget.
```

### Close before the quota runs out

```text
Finish the safe operation in progress and leave a resume
point: done, pending, tests, files, branch and risks.
Do not mark missing checks as completed.
Then stop the model's work until we resume it.
```

These spending limits are useful when you want to impose them. Do not add confirmations to every read or reversible change that is already authorized: constantly interrupting a clear task also produces rework and additional context.

## 12. Routine for a working day

### Before you start

Look at the available usage and the next reset. Choose a task from the plan with an acceptable result. Have ready an example of the problem, the reference of the component and the criteria. Check whether there are other people's changes that must be kept.

### While you work

Use one conversation per coherent goal. Group related clarifications in one message, without holding back an urgent correction until the end. Ask for updates on findings and decisions, not a narration of every opened file. Keep the evidence and let the tools do calculations and deterministic checks.

### Before you stop

Check what is really finished, which tests were run and what is still pending. Save a resume point. If you have authorized commits or push, require an explicit selection of files; do not allow local preferences or secrets to be included to simplify the closure.

### Usage record without inventing precision

| Data | Example note |
|---|---|
| Task | Date filter, T-03 |
| Model and mode | Those shown by the client; note changes |
| Initial and final usage | Indicators of the same account and period |
| Reset in between | Yes/no and the time given by the provider |
| Other simultaneous consumption | Chat, other sessions, known automations |
| Result | Accepted, partial or blocked, with evidence |
| Rework | Reason and number of relevant attempts |

A difference between percentages does not prove causality if there were other sessions or a reset. If the interface does not report tokens or money, write "not available". Compare several similar tasks and consider the quality obtained; do not conclude that a model saves more because of a single, especially easy task.

## 13. How much saving is demonstrated in custom-agents

The plugin optimization compares a defined scenario: analyst, evaluator, architect and planner, each with a new context, its input instructions and the referenced shared policies, without loading the new conditional guides. Text is normalized and one token is estimated for every four characters; it is not a reading of the native counter or an invoice.

| Role | Estimated reduction of input tokens |
|---|---|
| analyst | 89.50 |
| evaluator | 361.75 |
| architect | 464.75 |
| planner | 515.50 |
| Scenario total | 1,431.50 |

If the four conditional references are read once, they add 2,084 estimated tokens. In that case the balance would be 652.50 additional tokens before counting avoided project reads. The optimization aims to load detail when it is needed; it does not guarantee a reduction in every workflow.

See the [reproducible measurement and its assumptions](../../roadmap/2026-11-04-token-efficiency/testing/token-estimates.md). Do not convert 1,431.50 into a percentage of the Pro or Plus quota or into dollars saved. It also does not mean that the answers, tools or tests consume that same amount.

A purely illustrative example: avoiding a second read of 20,000 characters is equivalent to about 5,000 tokens with that approximation, before subtracting the receipt and the instructions to reuse it. It only counts as observed savings if that reread would have happened and the source is still valid.

## 14. Common problems and recommended response

| Symptom | What to check | Useful action |
|---|---|---|
| The quota drops quickly with short messages | History, files, tools and other work on the account | Bound the task and review context; a short message can trigger many operations |
| A new session is still blocked | Plan limit and reset time | Wait or consciously decide on another mode; do not keep creating chats |
| Compacting does not improve the answer | Criteria or sources were lost | Recover the resume point and verify the responsible files |
| The assistant reads the same thing again | Real changes, missing receipt or handoff | Reuse only checked sources and share the current decision |
| There are too many agents | Duplicated questions and responsibilities | Use the appropriate profile and keep the independence required in review |
| The small model repeats failures | Real difficulty and quality of the information | Correct the context or scale up the difficult task; evaluate the cost of the final result |
| External searches are made for everything | Need for up-to-date information or external sources | Check the project sources first when they are sufficient |
| Charges appear outside the monthly fee | API, additional credits and connected providers | Review mode, spending limits and active automations |
| The dashboard shows empty money or tokens | Availability and source of telemetry | Treat it as unknown; check the provider for your quota |
| It never finishes | Vague acceptance or growing scope | Define the next result and record the rest as new work |

## 15. Glossary and list to keep

| Term | Practical meaning |
|---|---|
| Context | Information available to solve the current step |
| Compact | Summarize the active history to free space, keeping what matters |
| Ledger | Canonical record of tasks and state, normally `tasks.md` |
| MCP | Mechanism to connect tools; it is not a subscription or a universal authorization |
| Model | Engine that solves the task |
| Effort | Reasoning setting, when available |
| Evidence | Checkable result of a read, test or operation |
| Rework | Repeat or correct work that did not meet the goal |

Before you send a request, check: clear goal, an input that can be located and acceptance. While you work: relevant sources, suitable model and proportional checks. When you close: evidence, honest pending items and a resume point. If you run out of capacity: check the real quota; changing conversation does not refill it.

The organization recommendations and prompts in this manual are practical proposals, not provider guarantees. For complete technical procedures of the plugin, see the [operations handbook](../../../output/pdf/custom-agents-manual-operativo.pdf), the [results guide](quality-playbook.md) and the [interoperability reference](../INTEROP.md).
