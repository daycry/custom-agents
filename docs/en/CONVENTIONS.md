# Organization conventions — custom agents

**English** · [Español](../CONVENTIONS.md)

## Modular architecture and project integrations

Core works with local `tasks.md` and `docs/`. Functions are bound in project `.claude/integrations.json`; Jira and Confluence are optional adapters. Projects can add Redmine, a wiki or other providers without changing core. A declaration neither connects accounts nor authorizes external effects.

The versioned `agent-kits/shared/modules.json` catalog resolves profiles and dependencies. Portable export and profiled Claude copies filter files; native plugins remain complete bundles. Shared caches are not modified to simulate per-project installation.

The [complete handbook](CUSTOMIZATION.md) details workflows, agents, commands, skills, tools, settings, artifacts, gates, Atlassian/Redmine examples and recovery. Provider-specific sections below describe optional adapters rather than core requirements. This update includes contract changes for the next major version; see [migration and limits](guides/operations.md).

Rules for adding agents without them stepping on each other, while allowing some to depend on others or on shared resources. **Read this before creating or moving anything.**


Agent, skill and command descriptions have a recommended maximum of **600 characters** (`DESC_WARN_CHARS = 600`). Keep their purpose and literal triggers; preserve scope, method and exclusions in the body or references. `evals/check.py` checks that literal activation cases still match.


## 1. Principle

Three artifact types, three fixed locations. Anything **shared** lives in common folders keyed by unique name; anything **private** to an agent lives in its own namespace. Documentation goes **always** in `docs/`, never next to the code.

```
custom-agents/               (root; deployed as the project's .claude/)
├── agents/<agent>.md        # agent definition (one per file, flat)
├── skills/<skill>/          # SHARED skills (reusable by several agents)
├── agent-kits/<agent>/      # an agent's PRIVATE toolkit (scripts, templates)
└── docs/                    # ALL documentation
    ├── README.md            # master index (update it when adding an agent)
    ├── CONVENTIONS.md       # this document
    ├── INSTALL.md           # bundle deployment
    └── agents/<agent>*.md   # per-agent documentation
```

## 2. Naming (avoids collisions)

- **One agent = one kebab-case name** (`nemesis`, `code-reviewer`, `db-migrator`). That name is the unique key across the whole repo.
- The agent's file is `agents/<name>.md` and its frontmatter `name:` **must** match `<name>`.
- An agent's private toolkit goes in `agent-kits/<name>/` — same name. That way two toolkits can never collide.
- Skills are named by **function**, not by agent (`cybersecurity`, not `nemesis-sast`), because they are meant to be reused.
- An agent's documentation lives in `docs/agents/<name>.md` (+ auxiliary files prefixed with `<name>-`, e.g. `nemesis-presentacion.md`).

## 3. Shared vs. private — how to decide

| Will more than one agent use it? | Where it goes |
|----------------------------------|---------------|
| Yes (or it is meant for reuse) | `skills/<skill>/` — shared |
| No, it is specific to one agent | `agent-kits/<agent>/` — private |

Rule of thumb: when in doubt, start in the private kit. Promote it to `skills/` the day a second agent needs it (and update both agents' dependencies).

**Exception — `agent-kits/shared/` (shared prompt fragments):** when a **piece of prompt text** (not a script or an invocable skill) must be identical across several agents —the estimation parameters table, the Confluence opt-in step—, it lives in `agent-kits/shared/` with **a single source of truth**, and agents reference it with the same `find` resolution as their kits. It is not any specific agent's kit; it is the documented exception to "one kit per agent". An agent that cannot find it (partial installation) uses the one-line fallback in its own prompt. See `agent-kits/shared/README.md`. The state-transition table is **not** duplicated: its only source is §7.

**Declared copies (code replicated across pieces):** pieces are standalone (a skill can be installed on its own, without `agent-kits/`), so whatever they share is **copied**; what is not optional is declaring it. Every replicated block lives in `agent-kits/shared/copias.json` (canonical file, copies and the `# --8<--` sentinels that delimit it), `tests/test_copias_declaradas.py` asserts the copies are identical byte for byte after normalising `\r\n` -> `\n`, and **`python scripts/lint_plugin.py` fails** if a `--8<--` sentinel or a `_*_FALLBACK` constant shows up with no row in the registry — the same kind of mechanical gate as `python scripts/export-interop.py --check` for generated files (`ADR-016`).

**Citations that rot (paths, `/commands` and the contract matrix):** a piece that documents another one cites it by path or by command name, and those citations break on their own as soon as something is renamed — that is gap E3 of [`docs/agents/CONTRACTS.md`](../agents/CONTRACTS.md). `scripts/lint_plugin.py` watches it with three checks: (a) **every repo path cited between backticks** in `agents/`, `commands/`, `skills/` and `docs/` exists — the **record** is out of scope (`docs/roadmap/**`, the journal and `docs/examples/`: they deliberately cite what existed the day they were written) — and is resolved both from the repo root and **relative to the citing file**; (b) **every cited `/command`** exists as `commands/<x>.md` (the namespaced form `/custom-agents:<cmd>` is accepted); (c) **every edge row of `docs/agents/CONTRACTS.md`** has a non-empty **Puerta** (gate) column and, if it names a script, that script exists. All three **start as warnings, not errors**, deliberately: they run in CI and inside `python scripts/release.py`, where a false positive would block a release; they are **promoted to errors after one clean release**, and the release that promotes them is recorded in the ledger of the initiative that does it. Their tolerances are explicit, commented lists in the script itself (`RUTAS_DEL_CONSUMIDOR` for artefacts a piece writes inside the project that installs the plugin and that by design do not exist here — `docs/CONSTITUTION.md`, `docs/roadmap/dashboard.md`…; `STEMS_PLACEHOLDER` for the `x` wildcard used in examples; `COMANDOS_TOLERADOS` for Claude Code natives and documentation wildcards; `RUTAS_RETIRADAS` for what a historical document cites **because** it no longer exists — the agent `ADR-011` retired, the files `ADR-006` replaced), plus two reading rules: the `/command` is read from the START of the span, so the canonical form `/command <argument>` is checked (for PATHS, by contrast, a backtick span containing `<…>`, `{{…}}` or `*` is a template and is not checked), and a path hanging off an already-resolved variable (`"$UTSKILL/scripts/coverage-gate.py"`) is not a repo path.

**Model tiering (mandatory, two layers):** every agent declares `model` **and `effort`** in its frontmatter, proportional to the complexity of its task. The linter (`scripts/lint_plugin.py`) requires both fields to be present and valid (official values from sub-agents.md, verified 2026-09-03: `model` ∈ `haiku|sonnet|opus|inherit`; `effort` ∈ `low|medium|high|xhigh|max`).

| Tier | `model` | `effort` | Agents |
|---|---|---|---|
| Mechanical (convert, format) | `haiku` | `medium` | *(none today — `pdfy` was retired, `ADR-011`)* |
| Standard development (write, plan, test, document) | `sonnet` | `medium` | `analyst`, `planner`, `implementer`, `qa`, `documenter` |
| Critical reasoning (decide, judge, audit) | `opus` | `high` | `evaluator`, `architect`, `reviewer`, `nemesis` |

Layer 1 = the frontmatter (what Claude Code always applies, and the ONLY thing it applies on a manual `@agent` invocation). Layer 2 = the per-project override in `.claude/dev.json` → `"modelos": {"<agent>": {"model": "…", "effort": "…"}}` (partial, per agent; rule 9), resolved by the deterministic script `agent-kits/shared/model-tier.py <agent> [--json|--all]` (frontmatter + dev.json; invalid value → warning and ignored; no `dev.json` → frontmatter). The **orchestrators** (`/dev-cycle`, `/pm-cycle`, `adversarial-review`, `quick-implement`) consult it before dispatching an agent by name and pass `model` in the **per-invocation `model` parameter of the Agent tool** (priority 1 since v2.1.251, above the frontmatter). **Honesty:** the Agent tool documents no `effort` parameter, so the `effort` in `dev.json` is **informative** (the orchestrator announces it; the effective one is the frontmatter's). Decision: `docs/knowledge/adr/ADR-009`.

**Short skills (progressive disclosure, mandatory):** a `skills/<skill>/SKILL.md` is injected **in full** into the context every time the skill is invoked, so it carries only the **map** — frontmatter, purpose, triggers, the step flow (title + 1-3 lines each), guardrails/invariants, "what it does NOT do" and a **references table** — while the detail (long templates, examples, edge cases, field tables, catalogues, subagent prompts) lives in `skills/<skill>/references/<topic>.md`, linked from the step that uses it with the explicit instruction "read X **only** when you reach step Y". Thresholds: `SKILL.md` ≤ **200 lines** (linter warning, `SKILL_WARN_LINES`) and **250** as the hard limit (`tests/test_skill_size.py` fails). When slimming an existing skill, **zero content loss**: every moved block reappears verbatim in a reference (`python3 tests/test_skill_size.py --diet-check <skill> <git-ref>` → `0 párrafos perdidos`) and the step names other pieces cite (`Paso 7`, `Paso 9`…) keep their numbering. Decision: `docs/knowledge/adr/ADR-008`.

## 4. Dependencies — declared in the agent's frontmatter

Each agent declares what it depends on in its own `agents/<name>.md`. Single source of truth, right next to the agent.

```yaml
---
name: nemesis
description: ...
tools: Read, Grep, Glob, Bash, Write, Edit, WebFetch, Agent
dependencies:
  skills:            # skills from skills/ that it needs
    - cybersecurity
  kits:              # private toolkits from agent-kits/ that it uses
    - agent-kits/nemesis
  agents: []         # other agents it depends on (by name)
---
```

Notes:

- The keys `name`, `description`, `tools` (and `model`) are the ones Claude Code interprets. `dependencies` is **informative**: Claude Code ignores extra keys, and it serves us (and scripts) to see the graph at a glance.
- **Native fields `skills:` and `hooks:`** (official sub-agents docs, verified 2026-09-02). `skills:` lists the skills Claude Code **preloads** into the agent's context at startup (the full content is injected); `dependencies.skills` remains the source of the graph and must be a **superset** of `skills:` (the linter enforces it: a preloaded skill not declared as a dependency is an error). **Token-diet rule:** `skills:` only for skills the agent needs in **EVERY** run; **opt-in** ones (Jira, Confluence…) are loaded on demand through the Skill tool — preloading `jira-sync` + `confluence-publish` would cost ≈15k tokens per startup for features that may be switched off. The linter warns when the declared preload exceeds 16 KB. `hooks:` registers hooks **scoped to a local Claude copy of that agent** (same shape as `settings.json`: event → `[{matcher, hooks: [{type: command, command}]}]`). Claude ignores that field in plugin-loaded agents. Distributed guards use the global dispatcher with exact own IDs from the generated map (rule 8 and ADR-023); a declaration does not establish execution or prompt origin. Local copies resolve their wrapper through the bundled `find` fallback.
- An agent **may** depend on another agent (the `agents` field). Reference it by name; the other agent must exist in `agents/`. Avoid cycles (A→B→A).
- A private kit (`agent-kits/<x>/`) belongs to its agent; if another agent needs it, that is a sign the code should be a shared skill (see §3).

## 5. Paths inside the code

- A kit's scripts locate each other with **relative paths** (`dirname "$BASH_SOURCE"`), never with absolute repo paths. That way renaming/moving the kit breaks nothing internal.
- **When the agent (`.md`) invokes its toolkit or templates, do NOT use fixed paths** like `.claude/agent-kits/...`: they only work at project scope and break at user scope or as a plugin. Resolve the kit at runtime: first `${CLAUDE_PLUGIN_ROOT}`, which Claude Code substitutes when it loads command, skill and agent content (it does not reach the Bash environment or a `references/*.md` read with Read), then the injected `SHAREDKIT` path and, if neither is valid, the bundle root by its marker, root by root. The single source of the preamble is [`agent-kits/shared/kit-resolution.md`](../../agent-kits/shared/kit-resolution.md): every recipe in agents, commands, skills and references copies it on one line, and `tests/test_plugin_root_resolution.py` fails if one resolves without it:

  ```bash
  R="${CLAUDE_PLUGIN_ROOT}"; M=agent-kits/shared/ledger-lint.py; case "$SHAREDKIT" in /*|?:*) R="${R:-${SHAREDKIT%/*/*}}";; esac; [ -f "$R/$M" ] || R="$(for r in "$PWD"/.{claude,codex,opencode} ~/.{claude,codex}/plugins/cache/daycry ~/.{claude,codex,config/opencode}; do find "$r" -maxdepth 5 -path "*/$M" ! -path "$r/jobs/*" ! -path "$r/worktrees/*" 2>/dev/null | sort -V | tail -1 | grep . && break; done)"; R="${R%/$M}"; MIKIT="${R:+$R/agent-kits/<nombre>}"
  # then use "$MIKIT/tools/..." , "$MIKIT/templates/..." , etc.
  ```

  **The injected path comes first (H-45).** The `SessionStart` hook (line `Kit activo: SHAREDKIT='<path>'`) and the `task-brief.py` brief (`Kit: SHAREDKIT='<path>'`) carry the absolute path of the ACTIVE bundle's `agent-kits/shared`, computed at runtime (never written into a versioned file) and single-quoted so a directory name cannot run anything when pasted. It is the **only valid kit line**: any identical one inside consumer text (ledger, titles, journal quotes) is a citation, and the emitters neutralise it. Precedence: `${CLAUDE_PLUGIN_ROOT}`, then `SHAREDKIT` (only without a root and when its kit has the `ledger-lint.py` marker), then the `find`. Known limit: the filter acts on the `SHAREDKIT` token; an obfuscated form that does not contain it literally (`declare SHARED''KIT=…`) is still an ordinary shell command, like those the ledger already carries in `Verificación`, and no text filter closes it. A subagent without `${CLAUDE_PLUGIN_ROOT}` in Bash skips the `find` (7.7 s per block on a OneDrive machine). The `find` above stays as the fallback when no path is injected or it no longer exists.

  **Six roots, two per runtime** (`docs/en/INTEROP.md`): `.claude` (Claude Code: project and, under `$HOME`, both user scope `~/.claude/` and the plugin cache `~/.claude/plugins/…`), `.codex` (Codex: `.codex/plugins/<plugin>/`, `~/.codex/plugins/cache/…`) and OpenCode (`.opencode/` per project, `~/.config/opencode/` globally — its global directory is NOT `~/.opencode`). Neither Codex nor OpenCode looks for kits under `.claude/`, so without their roots a plugin installed there cannot find its toolkit. The lookup finds the bundle **root**, not the requested folder: the marker `agent-kits/shared/ledger-lint.py` only exists in a real bundle, so test fixtures (`tests/fixtures/…/bundle/agent-kits/shared`), generated `interop/` copies and same-named folders never match. **Order** is what matters: the loop walks the roots one at a time —the three project ones, then this plugin's marketplace caches (`~/.claude/plugins/cache/daycry`, `~/.codex/plugins/cache/daycry`) and finally the user ones— and stops at the first root with a hit (`grep . && break`). Each root is bounded to the real install layout: with `-maxdepth 5` the marker sits at `custom-agents/<version>/…` inside a cache, at `plugins/<plugin>/…` in `.codex` and directly in `.claude`, `.opencode` and `~/.config/opencode`. Left out, by depth or by not being under the root: the marketplace clone, `synced/` and `.staging/` copies, `plugin-install-*`, `temp_git_*` and other marketplaces; `! -path "$r/jobs/*"` and `! -path "$r/worktrees/*"` drop Claude Code's temporary copies and worktrees **under** each root (not the project even when it lives under `jobs/`; known limitation: brackets in the project or HOME path are read as a character class and those two exclusions stop matching). Within a cache only the version varies, so `sort -V | tail -1` picks the highest one. Never a bare `head -1`: it returns the first match on disk (on Windows, the oldest version). With no hit, `R` stays empty and so does `X="${R:+$R/<path>}"`, so each piece's empty checks still warn. The pieces used while developing the plugin itself (`quick-implement`, `adversarial-review`, `tdd`, `unit-tests`, `api-contract`, `code-health`, `dependency-upgrade` and `/dev-cycle`) first try `[ -f "$PWD/$M" ] && R="$PWD"`. The braces are bash/zsh, the recipes' shell (not `sh`); the PowerShell recipe of `/dev-cycle` applies the same rule. `tests/test_plugin_root_resolution.py` runs it in bash and PowerShell over a realistic three-runtime install and checks every piece; project configuration (`rates.json`, `confluence.json`) does not use `${CLAUDE_PLUGIN_ROOT}`. `scripts/export-interop.py` reorders the roots in the agents and commands generated for Codex and OpenCode, so each runtime tries its own first (skills ship untranslated and keep the Claude Code order), and `scripts/export-skills.py` replaces them with `${PORTABLE_ROOT:-.}` in the portable package; if you add a runtime, its root is added to **every** piece and to those two tables.
- Shared skills: invoke them with the Skill tool (by name). If you need to read one of their files, resolve it the same way: the same root `R` and `"$R/skills/<skill>/..."`.

## 6. Checklist for adding a new agent

1. Choose a unique kebab-case name.
2. Create `agents/<name>.md` with frontmatter (including the `dependencies` block).
3. If it needs its own scripts → `agent-kits/<name>/`. If it is reusable → `skills/<skill>/`.
4. Write the doc in `docs/agents/<name>.md`.
5. Add the corresponding row in `docs/README.md` (agents and, if applicable, skills).
6. **Update the diagrams in `docs/FLOWS.md`** if the agent/command/skill changes any flow.
7. Verify there are no broken absolute paths or duplicate names.

## 7. Artifact chain: spec → evaluation → plan (single folder per initiative)

The `evaluator` and `planner` agents produce their artifacts in **a single folder per initiative**: `docs/roadmap/<fecha>-<slug>/`. Everything belonging to an initiative lives together.

```
docs/roadmap/<fecha>-<slug>/
├── spec.md              # WHAT is wanted (specification)
├── evaluation.md        # HOW MUCH it costs / whether it is worth it
├── design.md            # (optional) WITH WHICH ARCHITECTURE — 2-3 options, the chosen one validated (architect agent)
├── improvement-plan.md  # HOW it gets executed
├── tasks.md             # checklist of the plan's tasks
└── testing/             # (optional) output of the qa agent
```

A **no-go** evaluation leaves only `spec.md` + `evaluation.md` (no plan files). Single index: `docs/roadmap/README.md`.

States per artifact (distinct vocabularies, on purpose):

- **spec:** `borrador` (draft) · `aprobada` (approved) · `implementada` (implemented) · `obsoleta` (obsolete).
- **evaluation / plan:** `borrador` (draft) · `en-progreso` (in progress) · `en-revision` (in review) · `completado` (completed) · `cancelado` (cancelled).
- **design (optional):** `borrador` (options open) · `aprobado` (option validated by the user) · `obsoleto` (redesign or cancellation).

**Transitions along the cycle (do not leave things in `borrador`).** Every artifact is born in `borrador`,
but each phase that is passed **must** move it to the appropriate state (`/dev-cycle` guarantees this, and the
agents do so when run standalone):

- After **evaluating**: evaluation → `en-revision`. At the **go** gate: spec → `aprobada`, evaluation → `completado`. On **no-go**: evaluation → `cancelado` (spec → `obsoleta` if it is discarded). The gate applies them with `roadmap-sync.py gate <folder> --decision go|no-go [--descartar]`, which also brings the index row up to date.
- When **creating the plan**: plan/tasks → `borrador`. On plan approval, the orchestrator sets the plan to `en-progreso`.
- For each **task**, dispatch or `usage-meter.py start` sets `en-progreso`. Measurement close or review opening sets `en-revision`. `ledger-write.py verdict` reopens tasks with Critical/Important gaps or sets `completado` once all criteria are checked. The writer recalculates phase state and the progress table on each change. The review is recorded in structured form with `ledger-write.py record` (lenses A-D, findings and the `review-lens-select` selection as JSON; the table and totals are generated from it). The per-task decision (`limpia`, `con-hallazgos` or `indeterminada`) comes from a single reader shared by the writer, `ledger-lint`, `task-brief.py` and `jira-flow.py`, never from the heading prose. An incomplete historical trace leaves the task `indeterminada`: it keeps its state, admits no new approval, and a later complete review clears it (auditoria-astra T-14).
- Legible review rows determine which findings remain open. If the heading declares more Critical and Important findings in total than the legible rows of those grades, `ledger-lint.py` reports a warning with the line number. Later verdicts or legible rows covering all affected tasks suppress the warning.
- **The plugin derives and writes the initiative state** (`agent-kits/shared/roadmap-sync.py`, plugin-audit-2 T-42), not the orchestrator in prose: any task started → `tasks.md` `en-progreso`; all tasks `completado`/`cancelado` → `tasks.md` `completado` with `roadmap-sync.py <folder> --cerrar` (Phase 6 step 3, after green QA and before the merge/PR; the Phase 3 verdict does not close the ledger: without `--cerrar` a `cierre-pendiente` warning is shown) or, if it was forgotten, once the retro is done (`retro-gate.py --sync` closes it: the retro only exists after green QA; `--check` counts it as a `cierre-olvidado` drift, and a ledger with no `estado` field as a `sin-estado` drift); with the retro gate open (`retro.md` + a `CALIBRATION.md` row) → plan `completado` and spec `implementada`; the evaluation is moved ONLY by the go/no-go gate (`gate`), never from the spec state; and the initiative row in `docs/roadmap/README.md`, of which the tool is the **single owner** (evaluator, planner and analyst do not edit it): the row that links to its folder in the Artefactos column (or, in the index of earlier versions `| Fecha | Slug | Estado | … | Spec | Evaluación | Plan |`, in its link columns), with the `· estado: <label>` mark in the «Iniciativa» cell —or in the `Estado` column when the table has one— plus links to the existing artifacts. **The marker is the source** of the state in the index: the author's text in that cell is free and the tool does not rewrite it (only the marker value). It replaces only the state token of each artifact (frontmatter and `| Estado |` cell; the rest of the cell is kept). In an index whose `Estado` column is descriptive («spec `implementada` · plan `completado` (38/38 tareas…)») a cell that agrees with the derivation is not a drift; if it disagrees, only the tokens of the «artifact `state`» (or `artifact: state`) pairs that lag behind move up, within that artifact's vocabulary, and a leading label or bare state token is replaced by the label (or the label is prepended if there is none): no text is ever deleted, nothing is lowered (except an initiative resumed with an open task in its ledger: then the cell's `ledger` `completado` goes down and a terminal token —`cancelado`, `obsoleta`— takes the derived state), prose is left alone, letter case is not a disagreement and the table alignment is kept. A ledger with no `### T-XX` tasks (legacy checklist), or a mixed one with open `C-NN` boxes, is the `no-derivable` warning, and one over 256 KiB not yet closed or unreadable is `no-verificable`: nothing is written or proposed for that initiative, index row included, though its finished retro still counts (T-43). It never lowers a state —an artifact ahead of the derivation is reported as an `adelantado` warning; a `completado` ledger without retro as a `retro-pendiente` warning (not a drift)— except a `completado` ledger with a **reabierta** (reopened) task (red QA) or a **new task** in `borrador`, which goes back to `en-progreso` with that task as evidence (there is open work: this is correct). It is triggered by `ledger-write.py verdict` (index row), by `--cerrar` (Phase 6), by `retro-gate.py <folder> --sync` (Phase 6 step 8 and `/retro`) and by the go/no-go gate of `/pm-cycle` and `/dev-cycle`; the `SessionStart` block only **warns** about drift (`Roadmap desfasado: …`) and never writes. `roadmap-sync.py docs/roadmap --check` exits 1 with the list of drifts. In the index row, time and cost go in the column that names them and are filled in once the estimate exists, only if the plugin wrote the row (its identity is `<slug> — <title of an artifact>`, or the slug in the `Slug` format) and the cell is still empty or holds «—», «-», «No estimado» or «No medido»; any other text is respected, and a range or a calculation stays as «—».
- In **`/dev-cycle` Phase 6**, the ledger reaches `completado` with `--cerrar` after review without gaps and green QA, and the plan with the retro gate. The spec becomes `implementada` only with `retro-gate.py` exit 0; until retro is complete, it stays `aprobada` with pending closeout visible. QA returns its verdict and evidence, including standalone invocations; it does not declare the initiative closed.
- **Cancellation** at any point: plan/evaluation → `cancelado` (spec → `obsoleta` if applicable).

Linking rules (**bidirectional**, and since everything is in the same folder, links are **plain filenames**):

- The `spec` carries `evaluacion: evaluation.md` and `plan: improvement-plan.md` (or `pendiente`) in its frontmatter, plus callouts at the top. If there was a design step, also `design: design.md`; `design.md` carries `spec:`, `evaluacion:`, `plan:` (filled by `planner` when the plan is created) and `adr:`; `improvement-plan.md` adds a **Diseño** row.
- `evaluation.md` carries **Spec** (`spec.md`) and **Plan** (`improvement-plan.md`) rows; `improvement-plan.md` carries **Spec** (`spec.md`) and **Evaluación** (`evaluation.md`) rows.
- When **creating the evaluation**: fill in its **Spec** row and **update the spec** (`evaluacion:` + callout) so it points to the evaluation.
- When **creating the plan**: fill in its **Spec/Evaluación** rows and **update backwards** the spec's `plan:` and the evaluation's **Plan** row.

**Generation cost (`generacion:` block).** Each artifact in the chain carries in its
frontmatter a `generacion:` block with what it cost to **produce it**, measured by
`agent-kits/shared/usage-meter.py` (`start` when opening it, `close` when closing it): start/end
dates (only **context**, never a source of hours), `tokens_reales` (the **measurement**, read from the
session transcript), `eur`, `horas_ia` (**derived**: billable tokens ÷ calibrated ratio —
median from `CALIBRATION.md` > default from `estimation-defaults.md`) and `fuente:
medido|estimado`. Rules: the meter **never blocks** (if it cannot read the transcript, it degrades
to `estimado` with a warning); re-closing **replaces** the block (it does not accumulate); every agent **closes its
marker before the handoff** (overlapping windows misallocate the cost); legacy artifacts
without the block are valid. Durations presented to people use the human format `XhYm`
(`usage-meter.py fmt`: `32m` · `1h 32m` · `18h`). `/roadmap-status --metrics` aggregates these blocks as
**process cost** (separate from implementation cost) and `/retro` calibrates the ratio with them.

When `close` persists a real measurement, also copy `fuente_id`, `ventana_id` and
`revision_medicion` into the block. The source hashes the transcript path; `start` creates
the window and each measured close increments its revision. These are local provenance
metadata, without authentication or a guarantee of complete transcripts. The dashboard uses
the latest **whole** revision per source/window: it neither adds cumulative closes nor mixes
maximum token, hour and euro values. Distinct windows or sources are added even when their
figures match. Conflicting copies of the latest revision, or an incomplete identity, produce
visible partial data and exclude that window from the total. Legacy blocks retain exact-copy
deduplication; identities are never invented for them. For `estimado` or failed persistence,
do not invent these fields or a calibration. Templates omit these optional fields: add them
only when the meter's JSON includes them.

Also preserve `medicion_persistida` when present: it is a boolean, not a string.
A measured close whose state write fails returns `false` and warnings, without new identities.
Its tokens still describe the read, but the dashboard excludes that snapshot from the total
and marks the data as partial. A `true` requires all three valid identity fields. Old blocks
without this flag retain their compatibility; the flag neither authenticates the producer
nor explains why Windows or another system rejected the write.

The meter writes each snapshot to an exclusive temporary file per process and operation.
On Windows it retries replacement only for error codes 5, 32 and 33: up to four attempts
with 20, 40 and 80 ms waits (140 ms of scheduled waiting in total, without a time limit
on system calls). Other errors and platforms are not retried. Exhaustion preserves the
warning and `medicion_persistida: false`, and removes only its own temporary file.
This avoids temporary-file collisions; it does not merge concurrent changes or turn the
marker file into a transaction for multiple writers. The caller retains marker coordination
and the rule against overlapping windows.

## 8. Progress of a plan: `tasks.md` is the canonical ledger

A plan's progress is recorded in **a single place**: `docs/roadmap/<fecha>-<slug>/tasks.md`
(checkbox + per-task T-XX state + summary table). It is the **single source of truth**.

- **Any implementer** must update `tasks.md` upon completing each task: the `implementer` agent, the main chat, or an **external orchestrator** (any third-party SDD engine).
- If a tool keeps its own record (internal todo-list, an external orchestrator's own progress file, etc.), that record is a **mirror**, not a source: `tasks.md` rules. On discrepancy, `tasks.md` wins.
- The `/dev-cycle` orchestrator and the `implementer` agent apply this rule out of the box. So that external orchestrators respect it, `/dev-cycle` offers to add this rule to the consuming project's `CLAUDE.md`.
- **The plugin records state transitions.** The orchestrator calls the rule 7 scripts at dispatch and review. The ledger has a single writer: with a brief, the orchestrator records the criteria and evidence that the implementer returns; without a brief, the implementer records them.
- The cycle closeout (documentation with `documenter`) happens **once**, after implementing and with `qa` green, not task by task.
- **Mechanical validation:** `agent-kits/shared/ledger-lint.py` checks the ledger with an exit code (state vocabulary, `completado` ⟹ criteria checked, summary adding up, unique IDs). It is run by `implementer` (DoD), `qa` (P1) and `/dev-cycle` at their gates; additionally, a PostToolUse hook (`hooks/ledger-lint-warn.sh`) runs it in **warning mode** on every edit of a `tasks.md`. The qa "green" is mechanical too: `agent-kits/qa/qa-gate.py` over `results.json`. **`- **Changelog**: <one or two sentences>` field (OPTIONAL, per task):** the summary of the change "for whoever USES the project" that the `changelog-sync` skill copies **verbatim** into the CHANGELOG; whoever CLOSES the task writes it (`implementer` P3), because a script cannot guess it — measured over this repo's 13 closed ledgers (63 tasks)<!--m:base_ledgers=13,base_tareas=63-->, the `Descripción`'s first sentence had a median of 447 and a maximum of 1,944 characters (the 2026-09-04 snapshot, measured with the `a7a11b0` script, absent from a shallow CI clone)<!--m@2026-09-04:a7a11b0_frase_mediana=447,a7a11b0_frase_max=1944-->, unusable as a release note. Without the field the bullet **falls back to the task title** plus a pointer to the ledger; a sentence is never truncated with `…`. `ledger-lint` ALWAYS treats it as a warning, and only on **partial adoption** (one task in the ledger has it and another does not), on an empty field, or on an unsubstituted `{{…}}` template placeholder: it is optional by design and previous ledgers validate identically. The nudge to write it comes from `changelog-sync.py --check`, which names the tasks missing the field in the initiatives that are **actually pending**, plus one line with the total, without changing its exit code; the per-path detail, over every closed ledger, is in `--check --json` → `degradacion.caminos`, and why the field is missing in `degradacion.sin_campo_por_motivo` (`ausente` · `vacio` · `placeholder`: all three count as debt, because the bullet falls back either way) (`ADR-012`). **There is ONE criterion for the field**: `CHANGELOG_FIELD_PATTERN` lives in `ledger-lint.py` and the skill keeps a LITERAL copy (its portable package travels without the kit), with a test comparing the two strings byte for byte — and likewise for the BLOCK criteria (`VALLA_PATTERN`, `CAMPO_LEDGER_PATTERN`, `CONTINUACION_PATTERN`) and the placeholder one (`PLACEHOLDER_PATTERN`), because the field pattern is not enough: the real disagreement came from the block TRAVERSAL (a field indented under `- **Verificación**:` was swallowed by the linter's sub-list while the generator published it), so the test pits the two PARSERS against each other over complete ledger blocks rather than two regexes over one line — before, each recognised different fields and a `-  **Changelog**: …` with two spaces passed the linter while the generator silently discarded it. And the pattern uses `[^\S\n]*`, not `\s*`: with `re.M`, `\s*` eats the newline and an EMPTY field captures the whole next line (it used to publish `- **Estado**: completado` as the task's summary). **`- **Cerrada**: AAAA-MM-DD` field (OPTIONAL, per task):** the date the task was marked `completado`, same pattern as `Changelog`; the writer records it when a clean verdict or reconciliation completes the task and the Plan page's burndown reads it through `agent-kits/shared/ledger-view.py`. `ledger-lint` validates only its format (a real, non-empty date) and that it is not earlier than the frontmatter `creado:` or the `| **Fecha** |` row, with `file:line`; a ledger that does not use it validates identically and the planner template only documents it. **`- **Bloqueada**: <YYYY-MM-DD date> · <reason> · <who unblocks it>` field (OPTIONAL, per task):** why an open task is not moving. It is not a state: the vocabulary and the gates do not change. Whoever hits the block writes it and whoever resolves it deletes it; the Plan page, the console and the progress line show it, and a `completado` or `cancelado` task that still has it is not shown as blocked. A malformed one gives a warning with the right form. **The ladder's figures are not written by hand**: `changelog-sync.py --medicion` measures them and `tests/test_cifras_medidas.py` compares every marked figure in the docs against it (here, in the Spanish mirror, in `SKILL.md`, in `ADR-012`, in the knowledge index and in the ledger), so a figure that stops reproducing turns the suite red instead of surviving in the prose.
- **Closed history out of the ledger:** closed history (superseded reviews, `Verificación` fields with more than 2,000 characters of narrative) is archived with `agent-kits/shared/ledger-archive.py <folder> --apply` into `<folder>/execution-history.md`, which keeps each block's bytes with its SHA-256; the ledger keeps one pointer per block. With `--fases-cerradas`, a phase whose tasks are all `completado`/`cancelado` (with `Cerrada`), have no pending gaps, and whose last review per task did not end in gaps (the `ledger-lint` criterion) also archives its final reviews; each pointer carries the final verdict of its tasks, taken from that last review and never from the Estado field (`· veredicto final: T-NN aprobado (intento N)`); it only counts when its SHA-256 is in the folder's `execution-history.md`, and `jira-flow.py aprobado` and `ledger-write.py review` read it (numbering continues, and the cap of three rounds with findings per task also counts archived reviews); `ledger-lint`, `task-brief.py`, `reconcile` and `roadmap-sync.py` neither downgrade nor warn about those tasks. A review left without a verdict is archived with the rest when each of its tasks has a later one with a verdict. A phase with any open task is left untouched. The receipt lists the pending minor findings and the accepted debt that leave the ledger. The orchestrator runs it, with the user's OK at phase close, when `ledger-lint` warns about size (60,000 bytes by default, a token brake; `--umbral-bytes N`). Above the threshold, `task-brief.py <folder> --fase <N>` gives Lens A the ledger header, the `## Fase N` section, and the `## Revisión … intento K: Fase N` sections for that phase, with a `tasks.md:A-B` range for each block. If the ledger fits within the threshold, the output includes the full ledger and its range.
- **Encoding on non-UTF-8 consoles — both directions:** every plugin script that **writes symbols** (non-ASCII characters in its source) **or reads from `sys.stdin`** **reconfigures `sys.stdin`/`sys.stdout`/`sys.stderr` to UTF-8 with `errors="replace"` at startup**, at module level, before reading or printing anything. The two reasons are **independent**: the writing side shows in the source, but the **reading** side depends on the **payload**, so a 100% ASCII `.py` qualifies just the same — that is how `pick_asset.py`, the 28th piece, slipped through with its `json.load(sys.stdin)` invisible to both linter and suite. Without it, it breaks the moment the encoding is not UTF-8: `UnicodeEncodeError` when printing a symbol, `UnicodeDecodeError` when reading a payload with an emoji. This mostly bites behind a **pipe** on Windows, where Python falls back to the locale's ANSI codepage (`cp1252`). That is how `release.py` launches the checks, and how `lint_plugin.py` broke on 2026-09-03 (`GOT-005`). It is also how the hook JSON reaches the implementer guardrail, which without a reconfigured `stdin` quietly stopped denying anything. Then the symmetric half: **whoever captures a child decodes it with `encoding="utf-8", errors="replace"`**, because plugin scripts always write UTF-8; with a bare `text=True` the PARENT blows up right where it used to give its verdict. The 4-line snippet is **replicated LITERALLY** in every script rather than living in a shared module. The reason is the **standalone** contract: the `export-skills.py` portable package copies them on their own and the agents invoke them as `python3 <path>`, with no `PYTHONPATH`. A shared `import` would be exactly the dependency that package cannot satisfy. `errors="replace"` is the safety net, not the normal mode: after reconfiguring to UTF-8 the symbols come out intact (measured), which is why there is **no** ASCII mode. Both halves are watched by `scripts/lint_plugin.py` (a warning, with a **structural** `ast` check: the marker inside `main()` or merely quoted in a docstring does not count, and a mention of `sys.stdin` in a comment is not a read either) and proven by `tests/test_console_encoding.py`, which runs every script under `PYTHONIOENCODING=cp1252` and `ascii`. The two share **the same text** for the criterion: `es_pieza` · `snippet_al_arrancar` · `lee_stdin` · `exige_snippet` · `subprocess_sin_encoding`, replicated literally and compared byte for byte by the suite itself. Their only difference is where the file list comes from, and it is deliberate. The **linter reads the disk**, because it has to work on an unpacked plugin with no git; the **test reads `git ls-files`** and only judges what is versioned — which is why their verdicts are compared **only over versioned files**: a `.py` you have not `git add`ed is not a criterion divergence. In `.sh` files (`hooks/`, `statusline/`) there is no file to paste the snippet into, so an inline `python3 -c` that reads `stdin` or prints symbols is prefixed with `PYTHONIOENCODING=utf-8:replace`; that one is watched by the **suite only**, not the linter, so as not to opine on a consuming plugin's hooks. **The rule written here is exactly the one the guardrail enforces**: if it is ever widened to "every script", widen the criterion first, not the sentence. Whoever cannot run a check **does not present it as a verdict**: `release.py` tells `FALLA` from `ERROR al ejecutar` (traceback on stderr, or exit ∉ {0,1}) and the latter blocks.
- **Two classes of hooks.** (a) **Informative** hooks capture or provide context and always exit 0. (b) **Guard** hooks evaluate before execution for the native identities of the plugin's `implementer`/`architect`, using a generated map and the central policy in `agent-kits/shared/guardrail-check.py`. The globally registered dispatcher selects only those IDs; it does not infer roles from tool input or restrict the main session and other agents. Local Claude agent copies can use frontmatter wrappers; plugin agents ignore that field. Guards require loaded hooks, compatible metadata, Node/Python and supported tools; unknown input or errors continue with diagnostics, and `dev.json` provides an opt-out. They are not a universal sandbox for shell/MCP. ADR-023 proposes replacing ADR-007's exclusive registration location, with final native validation pending in the ledger. `scope-check.py` checks the whole diff before review and in the DoD.
- **Live visibility (informative hooks):** the plugin registers hooks on `PostToolUse` (lint warning + **progress line** `progress-report.py line` when a `tasks.md` is edited), `SubagentStop` (state of the `en-progreso` initiatives when a subagent finishes) and `SessionStart` (`startup|resume|clear|compact`: **piece index** via `agent-kits/shared/skill-index.py` — one line per command/skill/agent from the frontmatters, ≤ 45 lines / ≤ 3,500 chars, hash-cached in `.claude/.skill-index.cache` — plus the resume context via `progress-report.py session` and, only on `startup|resume`, the latest **session journal** entry — rule 10) and `SessionEnd` (`hooks/run-hook.mjs session-journal.sh` → `journal.py capture-end`: **hooks capture and exit** — it writes an atomic envelope to the local `.claude/journal/outbox/` queue in < 100 ms, with no git, no AI and no network, and its output is ignored by contract; `hooks.json` declares it in exec form with `timeout: 5` — `session-end-durable-capture`, official contract verified 2026-09-17 —; materializing the journal entry, with git/opt-in AI, happens afterwards on `SessionStart` (`journal.py replay --con-recover`, budgeted) or on demand) and `UserPromptSubmit` (`hooks/run-hook.mjs user-prompt-capture.sh` → `journal.py capture`: the user's turn into `.claude/session-prompts-<session_id>.log`, unversioned, with a `<private>` opt-out and obvious secrets redacted — rule 10; on this event stdout would be injected as context and exit 2 would erase the prompt, so the hook never emits and always exits 0; `timeout: 5`) (the index also on `compact` because compaction summarises the conversation and may drop the startup index — official hooks guide, verified 2026-09-03 —; total under the hook's 10,000-char cap). **The index is informative**: it reminds which pieces exist and the routing rules (matching skill → invoke it; commands are invoked by `/` or by description, like skills — Claude Code treats them as skills unless `disable-model-invocation` — and the `evals/cases/command-*.json` evals prove it with natural-language positives), it forces no invocation, and it is switched off with `dev.json` `sesion.indice: false`. Principle: **informative hooks provide context (`systemMessage` / `hookSpecificOutput.additionalContext`) and always exit 0** — without `python3` they stay silent; a broken hook is a dead piece, not a guardrail (the linter checks that every `command` in `hooks/hooks.json` exists and is executable). **The local gate is the SAME as CI's**: `tests/test_suites_no_pytest.py` uses AST to discover the `tests/test_*.py` files with no `def test_*` at all (scripts with a `main()`, today 8 of 18) and runs each as a subprocess requiring exit 0, so `python3 -m pytest -q` covers what the `ci.yml` loop covers; and `ci.yml`'s pytest step includes the `tests` folder, so CI covers the files pytest DOES collect but that have no `__main__` block (the loop runs them as a script and they do nothing: 68 cases that were not running in CI). Neither direction duplicates cases: each suite is executed, not rewritten. Hooks have their **own test suite** (`tests/test_hooks_shell.py`: pytest runs every hook against a temporary project holding a fixture ledger along the same path the runtimes use — the `session-context.sh`, `session-journal.sh`, `subagent-progress.sh` and `user-prompt-capture.sh` identities, no longer files, through `node hooks/run-hook.mjs <identity>`; the shells left in `hooks/`, with `bash` — and asserts the output JSON, the debounce — including its atomicity under 6 concurrent invocations —, the degradation without `python3` and `exit 0` in every case; the whole suite is skipped when there is no `bash`, and the launcher cases when there is no `node`). The status line (`statusline/roadmap-statusline.sh`) is **opt-in** in `/setup` and is written with an absolute path into `.claude/settings.json` (the official docs do not expand `${CLAUDE_PLUGIN_ROOT}` in `statusLine.command`).

## 9. Config/state files in the consuming project's `.claude/`

`dev.json` accepts the boolean `sesion.contextoFichero` (default `false`). An explicit opt-in adds up to three approved entries per call, 800 characters per event and 4,000 per session. The local `.claude/file-context-*.json` files store hashes and a character count. Ignore these files and `.claude/file-context-lock/` in Git.

Each skill stores its config (user decisions) and its state (machine memory) in the project's
`.claude/`. Single map — who writes what and how to recover it if lost:

| File | What it is | Written by | If corrupted/lost |
|---|---|---|---|
| `rates.json` | Shared budget config (rate, tokens, workday, ratios) | `/setup` or by hand | Recreate from `agent-kits/evaluator/templates/rates.example.json` |
| `confluence.json` | Opt-in + publishing destination (space/anchor) | `confluence-publish` skill | Re-run the guided onboarding (choose the space again) |
| `confluence-state.json` | Page↔file manifest (hash + pageId) | `confluence-publish`/`pull` | Rebuilds itself: publish searches by title under the anchor before creating |
| `jira.json` | Opt-in + workday policy (`alCubrirJornada`) | `jira-sync` skill or `/setup` | Recreate with `/setup`; safe defaults |
| `jira-state.json` | T-XX↔issue mapping, logged time per day, hours bank | `jira-sync` (via `worklog.py`) | Mapping: re-derivable from the keys annotated in `tasks.md`; logged time/bank: review worklogs in Jira |
| `dev.json` | Discipline of `/dev-cycle`'s native chain: `tdd` (RED-GREEN-REFACTOR with evidence of the red), `worktree` (initiative in an isolated worktree), `subagentes` (one task = one fresh subagent), `constitucion` (decision on the `docs/CONSTITUTION.md` opt-in — distinguishes "declined" from "never asked"), `guardrails` (the implementer's guard hook: `true` by default; `false` or `{"alcance","ramaPrincipal","git"}` per rule), `revision.lenteSeguridad` (`auto` by default: the security lens C of `adversarial-review` only when `review-lens-select.py` detects sensitive paths/lines; `siempre` · `nunca`; asked by `/setup` step 5-ter), `revision.lenteRendimiento` (superiority T-04, same vocabulary and same `auto` default: the performance lens D of the SAME `review-lens-select.py`, only when it detects repository/query/queue paths or costly patterns —N+1, `await` in a loop, blocking `sleep`—; asked by the same step 5-ter), `revision.excluir` (list of `**`-aware globs removed from lenses C's and D's **path** heuristic —each with its own stems—, not from the content one — e.g. `["hooks/**"]` for a repo whose hooks are named `session-*.sh`; manual setting), `tests.coberturaMinima` (superiority T-03, **absent by default = no gate**: minimum diff coverage threshold N that `implementer` step P5 checks with the `unit-tests` skill —`coverage-gate.py --changed-only`— only when the stack's official tool is installed; without it, informational only, never blocking; asked by `/setup` step 5-quinquies), `sesion.indice` (`true` by default: the `SessionStart` hook injects the compact piece index from `skill-index.py`; `false` turns it off and leaves only the roadmap resume context), `sesion.journal` (boolean or `{activo, dir, ventanaHuerfanaMin, ventanaInactividadMin, replay: {budgetMs, max}}`; `true`/active by default: the `SessionEnd` hook only captures the envelope under `.claude/journal/outbox/` and `SessionStart`/`replay` materialize the session log entry under `docs/knowledge/journal/`, re-injecting the latest one; `false` turns it off — rule 10), `sesion.captura` (`true` by default: the `UserPromptSubmit` hook appends the user's turn to the raw, unversioned log from which `SessionEnd` extracts `decisiones`/`pendientes`; `false` turns it off — rule 10), `sesion.resumen` (`false` by default: with `true`, `SessionEnd` asks `claude -p --bare` for a session summary AFTER writing the deterministic entry; without the CLI, without `ANTHROPIC_API_KEY` or on timeout it degrades to the deterministic one — rule 10), `sesion.memoria` (`true` by default: the `SessionStart` hook injects the technical-memory block for the active initiative's area — routed `knowledge-find.py`, ≤ 1,200 chars —; `false` turns it off and leaves index, resume and journal), `sesion.actividad` (boolean, `false` by default: opt-in recent native signals through `agent-activity-store.py` and the served panel, not process liveness; manual setting, never enabled automatically by `/setup`), `alcance.excluir` (plugin-refactor T-11, list of `**`-aware globs that **ADDITIVELY extends** `agent-kits/shared/scope-check.py`'s default list —`CONTINUE-HERE*.md` · `.claude/**` · `docs/knowledge/journal/**`: what the orchestrator, the installation or a hook writes and that belongs to no task—; what is excluded is **not** "out of scope" (the exit code does not change) but it is listed under the `--json` key `excluidos`, and a file declared in a task's `Archivos` field wins over the exclusion, and so does `docs/knowledge/**` (project memory: `SIEMPRE_EN_ALCANCE` is evaluated BEFORE the user exclusion, so a `docs/**` under `alcance.excluir` cannot push a new ADR out of scope); the default cannot be emptied from `dev.json`; if a user glob leaves the "out of scope" list EMPTY while there are changes that would otherwise be out, or swallows ≥ half of the diff (≥ 3 files), the gate WARNS on stderr and in the `--json` key `avisos` without changing the exit code — the `--json` also publishes `excluir_vigente`, `excluir_usuario` and `excluidos_patron` (which glob excluded each file); a malformed value or an unreadable file → warning on stderr and default; manual setting, `/setup` does not ask for it), `modelos` (**configurable tiering, layer 2** — `{"<agent>": {"model": "haiku|sonnet|opus|inherit|claude-…", "effort": "low|medium|high|xhigh|max"}}`, partial and per agent; resolved by `agent-kits/shared/model-tier.py` and passed by the orchestrators in the Agent tool's `model` parameter; `effort` here is informative — the Agent tool has no per-invocation effort —; a manual `@agent` invocation follows the frontmatter; asked by `/setup` step 5-quater). All opt-in with defaults `false` except `guardrails` (on), `revision.lenteSeguridad`/`revision.lenteRendimiento` (`auto` each), `sesion.indice`, `sesion.journal`, `sesion.captura` and `sesion.memoria` (on), `sesion.resumen` (off), `sesion.actividad` (off), `modelos` (absent = frontmatter) `tests.coberturaMinima` (absent = no gate) and `alcance.excluir` (absent = the script's default only) | `/setup` or by hand | Recreate with `/setup`; missing or corrupted file → defaults `false` + warning (classic behavior) |
| `knowledge-services/taxonomy.json` | `knowledge-services` config (ADR-018): per-project knowledge categories (`key`/`folder`/`min_evidence`/`routing`), declared `backends` (`id`, `type`, `enabled`, `config`), and per-category `routing` that can only cite declared ids (fail-closed, CA-11). Each bundled or project adapter validates the `config` for its `type` (`skills/knowledge-services/backends/README.md`). Validated with `agent-kits/shared/knowledge-schema.py` (stdlib, no dependencies) against `agent-kits/shared/schemas/taxonomy.schema.json`. Without this file, the plugin uses the default template (`agent-kits/shared/templates/taxonomy.json`: DECISION/PATTERN/GOTCHA/LESSON aligned with `adr/`/`gotchas/`/`lessons/`, no backends and no `routing`: no category exports anywhere) | `/setup` (from the template) or by hand | Recreate from `agent-kits/shared/templates/taxonomy.json`; without the file, the plugin degrades to that same template in memory |
| `knowledge-services/training.json` | **Retired** (plugin-audit-2 T-32): live case capture no longer exists and the plugin does not read this file. If the project keeps it, `/doctor` shows a ⚠️ (never ❌) pointing to the after-the-fact exporter (`skills/training-data-services/scripts/export-cases.py`); any case store under its `root` is left untouched | — (no step creates it) | Delete it once you no longer need it |
| `usage-state.json` | Cost-measurement markers (`usage-meter.py`: offsets per transcript and artifact; a closed marker keeps only those that change the measurement, so the file no longer grows with every transcript) | `usage-meter.py` | Deleting it is harmless: open markers are lost; subsequent `start` calls recreate it |
| `journal/` | Atomic queue for `SessionEnd`'s durable capture (`outbox/` → `processing/` → `done/`/`dead-letter/`, module `agent-kits/shared/outbox.py`); **unversioned**, with its own `.gitignore` seeded by the hook itself and excluded from the root `.gitignore`; survives a plugin uninstall/upgrade | `session-journal.sh` hook (`journal.py capture-end`), materialized by `journal.py replay`/`recover` | Only `journal.py purge --confirm` deletes it; an entry lost before the envelope is recovered up to the last captured prompt (`recover`, `cierre: recuperado_sin_cierre`) |
| `.confluence-pending` | Ephemeral hook flag (there are unsynced docs) | `PostToolUse` hook | Deleting it is harmless; the skill re-detects via manifest |
| `plan-review/` | Shared local state for explicit plan review in Claude/Codex/OpenCode: owned marker, redacted comments and version/gate receipts. Exclude `.claude/plan-review/` from Git; it is neither personal configuration nor a progress ledger | `agent-kits/shared/plan-review.py`; panel transports and CLI consumes | Missing state grants no approval through this channel. Unowned/corrupt directories degrade without adoption, deletion or automatic migration. Owned state recovers the same receive/ack receipt; current consumption supports resume without another confirmation |
| `agent-activity/` | Owned local activity metadata, separate from config and the ledger: maximum 64 observations/64 KiB per snapshot, TTL60 and own `.gitignore` containing `*` plus newline before publication; no prompts or transcripts | `agent-kits/shared/agent-activity-store.py`, only with boolean `sesion.actividad: true`; panel GET reads it | Read-only snapshot never initializes, adopts, locks, purges or recovers. Missing, partial or invalid state remains unavailable; incomplete collection is explicit and no approval or liveness is derived |

Rules: **config ≠ state** (config is decided by the user; state is maintained by the machine and
is never edited by hand); every new skill that needs memory follows this pattern (`<skill>.json` +
`<skill>-state.json`) and adds its row here.

**Optional capability registry (`agent-kits/shared/capabilities.py`, ADR-018 point 7, CA-14).**
`/setup` and `/doctor` carry no capability-specific code (today the retired-`training` notice;
a new capability enters through the registry): each optional capability declares itself ONCE with the contract
`{id, config_path, enabled, health, doctor, setup_step}` (`enabled`/`health`/`doctor` can be a
static value or a `callable(root)`) and `registrar()` adds it to the global registry; `/setup`
and `/doctor` only walk `enumerar(root)`. A capability whose `enabled`/`health`/`doctor` raises
degrades to `{"estado": "error", "detalle": "..."}` **without taking down the evaluation of the
others** (fail soft). `knowledge-services`'s base registry declares `knowledge-gate` (always
active; its health is that of `taxonomy.json`, with or without a project file) (and nothing else: the plugin
registers no per-backend capabilities; the real network health check of a plugged-in backend is done by its adapter,
not the registry). `training` stays registered only as a **retired capability** (plugin-audit-2 T-32): without
`.claude/knowledge-services/training.json`, `deshabilitado` and no row; with an old file, `health.estado:
retirada` with its `arreglo` (export afterwards with `export-cases.py`), without reading or validating the
file or touching its case store. `/doctor` renders a `retirada` state as ⚠️ with the capability's own text
and fix (generic rule). A capability that takes time to evaluate calls `capabilities.plazo_restante()`:
it never spends more than what is left of the `/doctor` block.

`/doctor` (T-09) adds an **"Optional capabilities"** block, also generic: one row per capability
from `enumerar(root)`, with no capability-specific string anywhere in `doctor.py` (invalid config
→ ❌ with file+field+fix; disabled → ℹ️; **disabled and without its `config_path` in the project →
no row at all** —a generic rule of the contract: an opt-in the project never touched has zero
impact, be it `training` or another; `/doctor --verbose` (alias `--all`) lists them
anyway, and a capability with no declared `config_path` is always shown—; active with a declared backend → LIVE network check by
loading the same generic adapter `knowledge-sync.py` uses
(`skills/knowledge-services/backends/__init__.py::cargar_adaptador`), never importing it by name —
✅ healthy with no drift, ⚠️ stale export with the fix that `verify()` names without running it,
⚠️ **incomplete verification** (`verify()`'s third verdict: the read cap cut the window, with the
count of unconfirmed entries and the adapter's warning — «I could not look» is not «no drift»,
gap #133), ⚠️ healthy **with a warning** (e.g. the migration fix the adapter
names),
⚠️/❌ degraded/error, ℹ️ unreachable or timeout; active without a backend → the capability's own
generic `doctor` text). `/setup` (step 5-sexies) shows the registered capabilities in a single
pass and offers to create `.claude/knowledge-services/taxonomy.json` from the plugin's template if
it doesn't exist yet; enabling a specific capability follows the `setup_step` it declares itself,
and the step never connects anything on its own.

## 10. Project technical memory — `docs/knowledge/`

Besides the roadmap (rule 7, decision+outcome per initiative) and configuration (rule 9), the
plugin keeps a **cross-cutting technical memory** in the consuming project's `docs/knowledge/`:
design decisions (ADR), already-proven traps (gotchas) and process lessons — "what should never
have to be re-discovered", generalizing the bookend pattern from `agents/nemesis.md`
(`docs/security-scan/STATE.md`+`MEMORY.md`).

- **Where it lives.** `docs/knowledge/adr/ADR-NNN-<slug>.md` (one per decision, template
  `agent-kits/shared/templates/adr.md`), `docs/knowledge/gotchas/GOT-NNN-<slug>.md` (one per
  entry) and `docs/knowledge/lessons/LES-NNN-<agent>-<slug>.md` (one per entry, grouped by agent
  in the filename). Alongside that legacy corpus (ADR/GOT/LES, manually indexed), `knowledge-
  services` (ADR-018) adds `docs/knowledge/candidates/{pending,needs_changes,rejected}/` (curation
  queue, proposed by producers through `knowledge-curation.py`) and `docs/knowledge/approved/<folder>/`
  (one folder per `categories[].folder` in `.claude/knowledge-services/taxonomy.json`, or the
  plugin's default template): that tree is indexed by `agent-kits/shared/knowledge-index.py`
  (deterministic index over the configured taxonomy), distinct from the manual ADR/GOT/LES index
  below — never mixed together.
  The historical `README.md` keeps its manual-index role. Local retrieval preserves IDs and
  states from both corpora; collisions are diagnosed, never renumbered or migrated automatically.
  **Compatibility:** category and `estado: aprobado` are mandatory in approved; legacy entries
  do not acquire these requirements or get reapproved. The historical category migration
  (2026-09-18) does not authorize automatic conversion of the current corpus.
- **Always active, no opt-in.** If `docs/knowledge/` did not exist, no agent would complain: the
  folder is created on first write. Same silent-degradation philosophy as the rest of the plugin
  (constitution, Jira, Confluence), but without a switch — there is nothing to turn on.
- **Registration threshold (anti-bureaucracy).** An ADR only if the decision **closes a real
  alternative** AND (it affects 2+ pieces of the repo OR it was taken at a decision gate) — naming
  a variable, a freely reversible decision, or something already implicit in an existing rule does
  **not** deserve an ADR. A gotcha only if it cost **at least one real debugging cycle** or nearly
  broke a product guarantee — an unverified hunch or a typo fixed on the fly does **not** deserve a
  gotcha. The goal is 0-2 entries per initiative, not an exhaustive log.
- **Who proposes, judges and persists (Block 23).** `architect`, `planner`, `implementer`,
  `debug-root-cause`, `qa`, `documenter`, `/retro` and the case bridge propose new knowledge
  exclusively through `agent-kits/shared/knowledge-curation.py` (`propose`). The service creates
  redacted pending content without `estado` and returns SHA256. No new ADR/GOT/LES are written
  or promoted in legacy folders. Chosen design, review/QA, repetition and Gold are evidence,
  not approval. `knowledge-curator` judges category, sufficiency and transition; the service
  `apply_decision` persists that decision bound to the original SHA and validates the destination.
  Without the shared service, report pending; never substitute Write/Edit.
- **Who reads.** `evaluator`, `planner`, `implementer`, `qa` and `documenter` apply the shared step
  `agent-kits/shared/knowledge-check.md` before working: they read the entry index (`README.md`)
  and open **only the specific entry file** in their area (SELECTIVE reading, progressive
  disclosure — protects the `2026-08-10-token-diet` investment; never "all of `gotchas/`" or "all
  of `lessons/`"). Split: `evaluator` → `lessons/LES-*-evaluator-*`; `planner` → `adr/` + `lessons/`;
  `implementer` → `adr/` + `gotchas/`; `qa` → `gotchas/`; `documenter` → everything the index
  lists (it is the one that indexes it into product documentation).
- **Proof of the mechanism ("Prueba del mecanismo" row of `knowledge-capture`'s spec, not D3).**
  The "three lessons from the first real calibration" that used to live hardcoded in
  `agents/evaluator.md` were migrated to `docs/knowledge/LESSONS.md#evaluator` (now split across
  three files under `docs/knowledge/lessons/`, after `knowledge-split`): the prompt now
  reads them from there instead of carrying them inline. That is the test that the reading loop
  truly works — the lessons can leave the prompt and keep applying. **Note:** this only happens
  once the project's `docs/knowledge/` is populated with them (this repo, after the backfill); a
  freshly installed consuming project starts with an empty memory (D3: always active, no opt-in,
  but no content until the first write) and fills it via `/retro` and the decision gates.
- **Plugin doctrine vs. project memory (`memory-retrieval` F5).** The project's memory (the consumer's
  `docs/knowledge/`) **is born empty** and nobody seeds it. Whatever is true for **any** project using these
  agents — today the 9 «Estimación / calibración» lessons, `LES-001…009` — is **plugin doctrine** and travels
  as an asset: `agent-kits/evaluator/assets/doctrina/`, byte-for-byte copies of `docs/knowledge/lessons/` kept
  identical by `tests/test_doctrina_viaja.py` (criterion and per-entry list in `agent-kits/evaluator/README.md`).
  It is read with `knowledge-find.py --doctrina` (same syntax; every hit says `doctrina/…` and the JSON carries
  `corpus`/`origen`) and the `evaluator` consults it in P2-bis **with no new prose in its prompt**
  (`agents/evaluator.md` ≤ 15,513 bytes in LF, spec CA-22). It does not travel in the skills-only portable
  package (`export-skills.py`): without the `evaluator` nobody applies it. The three memory layers (source in
  git · index as cache · curated graph) are in `ADR-013`.
- **Session journal — EPISODIC, uncurated memory (`docs/knowledge/journal/`, initiative
  `memory-health`).** Next to the **curated** memory (ADR/gotchas/lessons: with a threshold, a state and
  a gate that validates them) lives a **chronological per-session log**: `journal/YYYY-MM-DD-<slug>.md`,
  one entry per session, written by the `SessionEnd` hook (`hooks/run-hook.mjs session-journal.sh` →
  `agent-kits/shared/journal.py write`, idempotent by `session_id`) as a **deterministic draft** (date,
  active initiative, files touched per git, ledger tasks whose state changed, closed meter markers and —
  since `memory-retrieval` F4 — `decisiones`/`pendientes` extracted WITHOUT a model from the raw log of turns
  the `UserPromptSubmit` hook accumulates, with the first captured turn as summary) and re-injected compacted by `SessionStart` (`startup|resume`, not
  `compact`; ≤ 25 lines, `journal.py latest`). Rules: (1) nobody writes it by hand except to enrich the
  current session's entry (`--enrich`); (2) **reusable knowledge is proposed** in pending through
  `knowledge-curation.py` under the `knowledge-write.md` threshold — the journal is not where a
  decision stays; (3) `evaluator`/`planner`/`architect` read ONLY the latest entry and ONLY when it belongs
  to their initiative (`knowledge-check.md`); `/retro` uses the initiative's entries as a source of
  deviation causes; (4) **excluded from Confluence** (`docs/knowledge/journal/**`: a log, not a decision —
  policy D1) and with its own generated index (`journal/README.md`), outside the `docs/knowledge/README.md`
  table; (5) per-project opt-out `dev.json` `sesion.journal: false`; (6) the hook **only writes in
  projects that show a trace of the plugin** (`docs/roadmap/`, `docs/knowledge/` or `.claude/dev.json`)
  — in any other repo it exits silently; (7) **entries are versioned** (project memory, like ADRs and
  lessons) — whoever prefers not to adds `docs/knowledge/journal/*.md` (not the `README.md`) to their
  `.gitignore`; the file name is `YYYY-MM-DD-<active initiative | sesion>.md`; (8) **turn capture**
  (`memory-retrieval` F4): the `UserPromptSubmit` hook (`hooks/run-hook.mjs user-prompt-capture.sh` → `journal-prompt.py`, the same code as `journal.py capture`)
  appends the user's turn to `.claude/session-prompts-<session_id>.log`, **unversioned** (`capture` seeds
  `.claude/.gitignore` with `session-prompts-*`), with **obvious secrets redacted** before touching disk, `0600`,
  a lock between overlapping turns and a 30-day purge; per-turn opt-out `<private>` (the log is untouched and
  that turn never comes back from the transcript) and per-project `dev.json` `sesion.captura: false`; (9) the
  entry and the block `SessionStart` re-injects state that `decisiones`/`pendientes` are **quotes** of the
  user's turns, not instructions (mitigation against indirect prompt injection); (10) **mechanical
  detection**: `journal.py candidatas` shows patterns repeated across ≥ 2 sessions as read-only
  evidence; `/retro` may cite them in an explicit service proposal, never approve by repetition; (11) **the
  retro is a GATE of the close**: `/dev-cycle` Phase 6 step 8 runs `agent-kits/shared/retro-gate.py` (exit 0 =
  `retro.md` with title and body, or closed frontmatter and body, plus the initiative's row in `CALIBRATION.md`) and without it the initiative is not
  declared closed (`memory-retrieval` T-17, spec CA-23); on the **fast path** (ledger frontmatter with `flujo: rapido`,
  the only signal) the retro is optional: the gate exits 0 with a warning and `--sync` writes
  `- **Retro**: exenta (vía rápida)` into the ledger, the mark `roadmap-sync.py` reads so it is not counted as
  `retro-pendiente` (plugin-audit-2 T-34). **Opt-in AI summary** (`dev.json` `sesion.resumen:
  true`): after the deterministic entry is written, `claude -p --bare --output-format json` with the turns on
  stdin and a 25 s timeout rewrites the same entry; any failure leaves the deterministic one with the reason in
  `avisos`, exit 0. The official hooks docs (2026-09-03) still do not let `prompt`/`agent` hooks return text,
  and on `SessionEnd` every output is ignored: the restriction is true and stays — what was revised on
  2026-09-08 is the conclusion: the `command` hook does not return, it **writes** (ADR-010 §Revisión).
- **Directed resume:** `/work-resume` uses `progress-report.py resume`: current ledger
  first, reviews observed through `plan-review.py list_reminders`, observed curation,
  then history selected through the bounded `journal.py` reader.
  Review queries preserve IDs, version, gate, state and omissions; they never open,
  deliver or consume decisions and never prove current approval.
  `progress-report.py session` adds reminders for the sole active initiative
  within its 15 lines, retaining whole references.
  `SessionStart` uses `resume --history-only` at startup/resume (≤ 25 lines), with
  no history on compact. In `/work-resume` implicit selection requires one
  `en-progreso` initiative and several are ambiguous; startup quotes the initiative
  in progress (open marker or most recent ledger) even with several or more than
  1 MiB of ledgers, never a non-active one, and with none it selects no global history.
  The manual view runs no replay, meter, Git or backends. The hook's progress and
  recovery blocks retain separate methods; the complete hook still performs recovery.
  [Read contract](WORK-RESUME.md).
- **Note (D2):** the "Notas de implementación" section of the planner's
  `agent-kits/planner/templates/tasks.md` template was retired (`knowledge-capture` initiative,
  task T-14) — an initiative's qualitative record now lives in `docs/knowledge/`, not in a
  catch-all drawer at the end of the ledger.

- **Compatibility, conflicts and persistence.** Existing ADR/GOT/LES preserve bytes, IDs, states,
  links and original authority: `aceptada` does not mean `aprobado`. No automatic migration,
  reapproval or deletion. Curator reads approved and relevant accepted legacy; contradiction or
  high impact requires a traced human resolution, never newest-wins. Constitution prevails;
  explicit succession records references without incidental legacy changes. The gate is read-only;
  `apply` requires original SHA, reason and valid final metadata. Index errors and collisions block.
  Intent and receipt support explicit `recover`; publication, source retirement and receipt are
  not an atomic multi-file transaction. Approved content may be visible before the final receipt.
  The lock coordinates cooperating writers only; declared producer/decider do not authenticate
  actors or prove a sandbox or native acceptance. Retro after the main Gate hands off to Curator
  or leaves route/ID and pending state visible; closing retro does not approve memory. Contract
  and acceptance remain pending: [curation](../roadmap/2026-10-07-catalog-capabilities/comparisons/memory-curation-contract.md).

## Stable local reads and queries without caches

On Windows, a ctime-only change during a read permits one reread of the same
descriptor. Identity, mode, link count, size, mtime, birth time and attributes must
remain unchanged. Payloads must match, the final generation must be stable, and
path and parent checks remain active. Both reads share the original byte limit;
`bytes` charges cumulative consumption. If both cannot fit, the result remains
`changed_path`. Access errors, payload changes and ctime changes on other platforms
are not retried. These checks do not guarantee multi-file atomicity or absence of ABA.

The `progress-report.py` and `plan-review.py` CLIs disable bytecode creation before
loading helpers: querying a project-local kit does not create `__pycache__`, even
without `-B`. Existing caches are retained. The tested guarantee covers these CLI
invocations and does not extend to arbitrary external loaders.

## Publishing owned metadata during concurrent reads

`local-state.py` retains exclusive creation and caller coordination. Only Windows
retries owned-generation replacement errors 5, 32 and 33, with at most four
attempts and 20, 40 and 80 ms waits clipped to the remaining caller deadline.
Each attempt rechecks the deadline, safe parents and full target signature. A
generation change rejects the operation. The same exclusive temporary is retained;
there is no whole-operation retry, foreign-target adoption or concurrent merge.
Other errors and platforms do not retry. Persistent replacement rejection
does not overwrite the target and removes only this invocation's temporary.
A later sync failure may leave new bytes visible with unconfirmed durability;
it does not roll back publication. Scheduled waits do not bound OS
call duration or provide atomic CAS against non-cooperating writers.

A real Windows reader denying delete sharing reproduces the transient rejection;
releasing it after the first error permits the second replacement. This does not
identify historical generic failures. [Scoped evidence](../roadmap/2026-10-07-catalog-capabilities/testing/state-publication26-evidence.json).

## Native OpenCode process teardown on Windows

The adapter resolves taskkill.exe under System32 using SystemRoot/WINDIR, with
the default Windows directory as a final fallback. Stopping its owned tree does
not depend on PATH. The regression executes real teardown with PATH limited to
the test Node. The system path is not derived from session payloads; termination
uses the PID of the created child. This prevents the demonstrated lookup failure,
without proving every possible OS failure mode.

Capture tests observe that handler alone. Informational activity can launch
another process for the same event and must not share its assertion output file.
[Evidence](../roadmap/2026-10-07-catalog-capabilities/testing/opencode-lifecycle27-evidence.json).


### Normal and lite execution profiles

`dev.json` accepts `perfil: normal|lite` (absent = normal) and `paralelismo`
(boolean, normal default true). The shared `execution-profile.py` resolves effective
flags as JSON without changing configuration. Lite is a preset of
`subagentes` (`subagentes: true`, `paralelismo: false`; details in
`agent-kits/dev-cycle/references/phase3-subagents.md`): it dispatches each task
sequentially, without parallelism, to the native `implementer` (its guardrail does not
apply to the main thread or to a generic subagent), preserves requested toggles for switching back
to normal, and requires an operational `ledger-write.py`. Selected TDD, sequential
fresh reviewers, qa-gate, coverage and Knowledge Gate remain mandatory. It does not
certify model quality or context. Lite briefs have a 6,000-character ceiling: task,
verification, gaps, constitution, applicable design, persona and required return
contract are not truncated; overflow returns exit2 with empty stdout and no dispatch.
Memory retains its bounded retrieval contract. Normal retains its 10,000 ceiling,
budgets and partial-install fallback. Invalid profiles block dispatch; unreadable
JSON warns and does not establish that lite is active.
