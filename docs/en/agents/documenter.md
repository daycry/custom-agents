# Agent: documenter

**English** · [Español](../../agents/documenter.md)

Generates and maintains the **technical and product documentation** of a project, in a
structured and detailed way, under `docs/`. It explores the repository and produces real documentation
(with evidence: paths, classes, commands), **deriving the structure from the project itself** — it does not
impose folder names.

## What it does

- **Recon** of the repo (code, config, dependencies, scripts, CI, existing README/ADRs) to
  base everything on real data.
- **Proposes** a `docs/` structure with the project's own names (modules / packages /
  services / components / domains…) and asks for confirmation before writing everything.
- **Writes**, covering the categories that apply: index/entry point, knowledge
  index for AI/RAG, architecture and decisions, tech stack, system units
  (one page per module/component according to how the code is really divided), how-to guides and
  product/user documentation.
- **Indexes**: maintains the `README.md` of `docs/` (table of contents + quick start + summary
  of architecture/stack + commands) and a `RAG-INDEX.md` (dense summary per area for AI agents),
  with "Última actualización" (last updated).
- **Idempotent**: on a rerun it updates what is affected and creates what is missing, without overwriting content
  written by hand.
- **Proposes knowledge (optional, inbox — T-05, `ADR-018`)**: if, while documenting, it detects a
  decision, pattern, gotcha or lesson with real evidence that is not yet in
  `docs/knowledge/approved/`, it proposes it with `agent-kits/shared/knowledge-curation.py propose`
  (`--producer documenter`, Markdown through stdin and JSON output); the service redacts and creates
  a new pending entry without `estado` (state), and returns path/SHA. Having no candidate is not a failure; without the service
  it reports the item as pending and does not use a Write/Edit alternative.

## What it does NOT do

- It does not implement or modify the project's code (it only reads).
- It does not manage `docs/roadmap/**` (it belongs to `planner`/`evaluator`/`qa`): it only links to it.
- It does not touch `docs/security-scan/**` (sensitive data from `nemesis`).
- **It does not approve or move** a knowledge candidate to `approved/`/`needs_changes/`/`rejected/`,
  and does not write the `estado` field: Curator decides and the `apply` service persists with the original SHA, reason and metadata. It does not modify the legacy store or existing candidates.

## Structure: derived, not fixed

There are no mandatory folders. The organization of `docs/` is **derived from how the repository is
divided** and from its vocabulary, respecting existing conventions and docs. The `docs/` of
a well-documented modular project serves as a **reference for style and level of detail**, not as a
schema to clone. Full guide in `agent-kits/documenter/taxonomy.md`.

## Project technical memory

Before documenting (always active, no opt-in), if `docs/knowledge/` exists it reads its `README.md` and opens **everything it lists** (`adr/`, `gotchas/`, `lessons/` — shared step `agent-kits/shared/knowledge-check.md`). `documenter` is the only agent that reads it whole: it **indexes** it in the "architecture and decisions" category of the taxonomy without deriving the decisions again from the code; the technical memory is the source, `documenter` organizes it.

## Documentation integrations

When it writes documents, it resolves `docs.changed` through `project-integrations.md`.
The configuration of this project chooses the adapter and its destination; Confluence is not
offered by default. Without a binding or an available tool, the local documentation is
kept and the pending item is reported. The adapter controls scope, conflicts,
permissions and receipts; sensitive evidence and unapproved knowledge are not published
by default. Publication does not approve memory or change the ledger.

## Dependencies

- Shared fragment: `project-integrations.md`; optional adapter chosen by the project.
- Private kit: `agent-kits/documenter` (`taxonomy.md` + format templates).

## Usage

```
@documenter document the project
@documenter generate the technical and product documentation
@documenter update the docs after the latest changes
```

## How it fits with the rest

`documenter` covers the project's **reference documentation** (architecture, stack, units,
guides, product), which lives directly under `docs/`. The **initiative chain** (spec →
evaluation → plan → testing) is managed by `evaluator`, `planner` and `qa` in `docs/roadmap/`.
Both worlds can project documentation through the project's optional binding, without changing their local owners.

## Common technical context

Apply `agent-kits/shared/capability-check.md` with your role and the package/areas of
the task. The selection shares criteria and scenarios from the ledger; consult
only the relevant maps/references. Stack-practices consolidates PHP/CodeIgniter,
Python and React. The role's methods, artifacts and gates keep their owner.
Without an available selector or guide, warn about the limit and continue with the task
contract; do not confuse selection with execution, tools or permissions.

Conflicts with approved or accepted legacy entries and high impact require a traceable human resolution;
date, review/QA/Gold do not approve memory. [Curation contract](../../roadmap/2026-10-07-catalog-capabilities/comparisons/memory-curation-contract.md).

## Optional integrations per project

The role uses `project-integrations.md` for its events, without requiring Jira or Confluence. See the [detailed workflow](../guides/core-workflows.md) and the [project adapters](../CUSTOMIZATION.md). The remote destination, receipts and permissions belong to the adapter; the local gates keep their owner.

## Context and reads

Apply the [shared discipline](../../../agent-kits/shared/read-discipline.md):
reuse current navigation, consult relevant sources and keep all the
role's criteria and gates. Receipts do not replace analysis, approval or tests.
[Measurement and examples](../TOKEN-EFFICIENCY.md).
