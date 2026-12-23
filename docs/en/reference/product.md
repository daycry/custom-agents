> Advanced reference. Start with the [step-by-step handbook](../CUSTOMIZATION.md). This chapter keeps the implementation and configuration contracts.

# 1. Product, modules and responsibilities

**English** · [Español](../../reference/product.md)

## The problem it solves

custom-agents organizes AI-assisted work from an idea to a verified delivery. It separates
defining the result, evaluating its cost, choosing the design, planning, implementing,
reviewing and checking. Decisions and evidence stay in the project. The team can use Jira,
Redmine or another tool to collaborate, without making that tool a requirement of the cycle or
an authority over the tests.

A running example in the handbook is **"Add request approval"**. The department wants a manager
to be able to approve or reject a request, with a record of who acted and an explanation of the
rejection. Product defines the criteria; the team decides the design; the implementation is
divided into permissions, API, interface and tests. The remote IDs in the examples are made up.

## Five concepts worth telling apart

| Concept | What it is | What it does not prove |
|---|---|---|
| Command | A user entry point that coordinates a workflow, such as `/dev-cycle` | That the environment has loaded that command |
| Agent | A role with its own objective, tools and responsibility | That it is authorized to modify another artifact |
| Skill | A reusable method, activated when the task needs it | That it must be loaded in every task |
| Tool or MCP | An operation the runtime exposes in the session | That it has permissions for any destination |
| Persona | Domain criteria applied to a task | That another agent or a real human identity exists |

The documentation uses the agents' short names. Their native ID may be prefixed, for example
`custom-agents-planner`; check the generated runtime map. Invoking a name that does not exist is
not solved by inventing an agent.

## Core and modules

The versioned catalog is in `agent-kits/shared/modules.json`. The core groups the capabilities of
the development and quality cycle. Jira, Confluence, specialist auditing, PDF, training, catalog,
content, voice and relationship planning have their own modules. `memory-integrations`
distributes the `knowledge-services` framework, includes Kairos and supports your own adapters for
optional projections. The journal, the Curator and local memory queries belong to the common
cycle. Graphify is a chosen external extraction of code context, not a memory authority. Module
dependencies are resolved deterministically.

| Profile | Initial selection | Suggested use |
|---|---|---|
| `core` | Core | Local product and development cycle |
| `developer` | Core and specialist security | A team that needs that specialty |
| `research` | Core, content and its voice dependency | Research and content production |
| `full` | Every module in the bundle | Complete library on demand |

The catalog also declares an `application-data` module, included in `developer` and `full`, which
currently contains no skills: the backend, frontend and stack guides are in the core.

A profile does not identify an external provider. You can choose `core` with the `jira` module, or
work with `core` and a Redmine adapter in the project. The plugin's catalog lists what the plugin
itself distributes, not every system you are allowed to use.

The physical selection depends on the means of delivery. The portable exporter filters skills and
their resources; it does not deliver the complete cycle of agents/commands/hooks. Claude's copy
mode supports file profiles. Native plugins deliver their complete bundle; their cache is not
edited to simulate a partial installation. Check in the session whether a skill or tool is really
available.

## Who owns the work

| Role | Decides or produces | Does not replace |
|---|---|---|
| Person in charge/user | Objective, approved scope, destination and authorizations | QA or testing tools |
| `analyst` | Discovery and a verifiable specification | Planner or implementer |
| `evaluator` | Estimate, risks and evaluation | Business approval |
| `architect` | Technical options and the chosen design | The human decision when the flow asks for it |
| `planner` | Plan, phases, tasks and criteria | Execution and verification |
| `implementer` | Code and implementation checks | Independent review or final QA |
| `reviewer` | Review findings with evidence | Fixing the reviewed code |
| `qa` | Test execution and gate verdict | Business approval or remote closure |
| `ci-triage` | Diagnosis of contradictory CI results and the smallest reproduction | Fixing the code or rerunning paid jobs |
| `documenter` | Maintainable product documentation | External publication without permission |
| `knowledge-curator` | Judgment on candidate knowledge | Automatic approval by a producer |
| `nemesis` | Specialist audit, when available and requested | Ordinary review or functional QA |
| Orchestrator | Order of stages, handoffs and closure with all the verdicts | The work of the specialist roles |

The `adversarial-review` skill coordinates the review and its lenses. The reviewer agent issues
findings; the skill keeps the record of the attempt and its external projection. This split prevents
two pieces from publishing the same comment.

## The records of truth

An initiative's folder is `docs/roadmap/<date>-<slug>/`. `spec.md` explains the result being sought;
`evaluation.md` estimates and evaluates; `design.md` keeps the design when there is one;
`improvement-plan.md` develops the plan; `tasks.md` is the canonical progress ledger. `testing/`
keeps results and evidence.

A task completed on an external board does not prove a test. A green QA report does not prove that a
comment was published. A publication receipt does not approve the specification. Each result keeps its
own authority and evidence.

## Integrations by function

The bindings in `.claude/integrations.json` declare functions such as `task-tracking` or
`documentation`. Each one points to a skill or tool and the operations it expects.
`integration-route.py` validates and selects declarations; it does not run tools, connect accounts or
authorize writes. Checking and running belong to the workflow and the chosen adapter.

An optional integration can be missing or fail. The team continues locally and leaves the external
projection pending. The core's mandatory checks remain just as strict: a red QA is still red even if
Jira is unavailable.

## Criteria for extending the product

Before adding a piece, check whether it already has an owner, whether it meets a real need, whether it
does more than wrap another tool, whether it can be tested and who will maintain it. What is specific to
one organization normally belongs in its project. A reusable, stable and justified capability can be a
candidate for the catalog.

The plugin does not need to know every provider: a project can add its adapter without waiting for a new
version of the core. This separation is modularity with ports and adapters; it does not assume that the
whole product must be modeled with DDD.
