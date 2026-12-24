# custom-agents

**Budget a change before you build it. Keep review and test evidence with the plan.**

Custom Agents brings the same workflow to Claude Code, Codex, and OpenCode.

- Set acceptance criteria and estimate the budget before coding.
- Approve the plan before implementation starts.
- Keep review findings and test evidence in the project ledger.

### Try the plugin

| Runtime | Command |
|---|---|
| Claude Code | `/plugin marketplace add daycry/custom-agents` then `/plugin install custom-agents@daycry` |
| Codex | `npx @daycry/custom-agents install -p codex` |
| OpenCode | `npx @daycry/custom-agents install -p opencode` |

Use `npx @daycry/custom-agents install` to choose a runtime. npm gets each release after staging approval and can be behind; if so, [install from the GitHub release](docs/en/INSTALL.md#option-0--the-npx-installer-claude-code-codex-and-opencode). See the [installation guide](docs/en/INSTALL.md) for prerequisites and other installation options, and [Migrating to 5.0.0](docs/en/guides/migration-5.0.md) if you are updating.

### See the workflow in 60 seconds

![Animated terminal demo of an orders CSV export from requirements to review and roadmap status](docs/demo/demo.svg)

The opening request is illustrative. The spec, budget, plan, review, checks, and roadmap use captures from the sample orders project. [Scene-by-scene script](docs/en/demo/video-script.md)

[Workflows](docs/en/FLOWS.md) · [Usage and cost](docs/en/observability.md) · [Release notes](CHANGELOG.md) · [Español](README.es.md)

## Project resources

**Practical user manuals:** [Subscription efficiency](docs/en/guides/subscription-efficiency.md) / [PDF (Spanish)](output/pdf/guia-uso-eficiente-claude-codex.pdf) · [Quality workflows](docs/en/guides/quality-playbook.md) / [PDF (Spanish)](output/pdf/guia-resultados-calidad-custom-agents.pdf).

Context efficiency: [selective reads, current source receipts and honest source-size measurements](docs/en/TOKEN-EFFICIENCY.md).

The planning entry point went from 18,136 to 3,034 characters when the visual plan review moved to an on-demand reference. [Source size and measurement method](docs/en/TOKEN-EFFICIENCY.md)

Project knowledge: [custom categories, project-owned templates, human/agent contributions and inbox checks](docs/en/guides/knowledge-categories.md).


**Usage and customization handbook:** [Detailed core workflows, optional integrations, Atlassian/Redmine and project extensions](docs/en/CUSTOMIZATION.md). Native bundles are complete; configured does not mean connected or authorized.

[Illustrated PDF handbook for department leads (Spanish)](output/pdf/custom-agents-manual-operativo.pdf).

[![CI](https://github.com/daycry/custom-agents/actions/workflows/ci.yml/badge.svg?branch=master)](https://github.com/daycry/custom-agents/actions/workflows/ci.yml)
[![Version](https://img.shields.io/github/v/tag/daycry/custom-agents?label=version&color=informational)](CHANGELOG.md)
[![License](https://img.shields.io/badge/license-Apache--2.0-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.11%2B-3776AB.svg?logo=python&logoColor=white)](docs/en/INSTALL.md)

[![Stars](https://img.shields.io/github/stars/daycry/custom-agents?style=flat&label=stars&color=yellow&logo=github)](https://github.com/daycry/custom-agents/stargazers)
[![Forks](https://img.shields.io/github/forks/daycry/custom-agents?style=flat&label=forks&color=blueviolet&logo=github)](https://github.com/daycry/custom-agents/forks)
[![Open issues](https://img.shields.io/github/issues/daycry/custom-agents?label=open%20issues)](https://github.com/daycry/custom-agents/issues)
[![Last commit](https://img.shields.io/github/last-commit/daycry/custom-agents/master?label=last%20commit)](https://github.com/daycry/custom-agents/commits/master)
[![Commit activity](https://img.shields.io/github/commit-activity/m/daycry/custom-agents?label=commits%2Fmonth)](https://github.com/daycry/custom-agents/pulse)

[![Claude Code](https://img.shields.io/badge/Claude%20Code-plugin-8A2BE2.svg)](docs/en/INSTALL.md)
[![Codex](https://img.shields.io/badge/Codex-plugin-412991.svg)](docs/en/INTEROP.md)
[![OpenCode](https://img.shields.io/badge/OpenCode-agents%20%C2%B7%20commands%20%C2%B7%20skills-f59e0b.svg)](docs/en/INTEROP.md)
[![npx](https://img.shields.io/badge/install-npx-cb3837.svg?logo=npm&logoColor=white)](docs/en/INTEROP.md)
[![SDD](https://img.shields.io/badge/methodology-Spec--Driven-2ea44f.svg)](docs/en/FLOWS.md)
[![Agents](https://img.shields.io/badge/agents-11-0ea5e9.svg)](docs/en/README.md)
[![Skills](https://img.shields.io/badge/skills-32-0ea5e9.svg)](docs/en/README.md)
[![Commands](https://img.shields.io/badge/commands-14-0ea5e9.svg)](docs/en/README.md)
[![Portable skills](https://img.shields.io/badge/portable%20skills-AGENTS.md%20%C2%B7%20Cursor-0ea5e9.svg)](docs/en/INSTALL.md#using-the-skills-outside-claude-code-portable-package)

From idea to tested, documented code: `requirements → budget → plan → implementation → adversarial review → E2E → docs`, with **control gates** at every step, **real cost measured in tokens**, and learning that calibrates the next estimates. Eleven agents, fourteen commands, self-contained (no dependencies on other plugins) — and it runs in **three runtimes**: Claude Code, Codex and OpenCode.

> **How you type the commands.** Installed as a plugin, the real name carries the plugin
> namespace: **`/custom-agents:dev-cycle`**, `/custom-agents:retro`, `/custom-agents:doctor`…
> In Codex, use the generated native adapter: **`$custom-agents:custom-agents-dev-cycle`**
> followed by its arguments, or select it in `/skills`. In OpenCode it stays short: `/dev-cycle`.
> This document uses the short form (`/dev-cycle`) for brevity.

```mermaid
flowchart LR
    idea(["💡 idea"]) --> A["🗣️ analyst<br/>requirements"]
    A --> E["💶 evaluator<br/>how much? worth it?"]
    E -->|go| P["🗺️ planner<br/>plan + tasks"]
    E -.->|no-go| stop(["✋"])
    P --> I["⚙️ implementer<br/>code<br/>(TDD · worktrees ·<br/>opt-in subagents)"]
    I --> R["🔍 review<br/>2 adversarial lenses"]
    R -->|"✓"| Q["✅ qa<br/>E2E + qa-gate"]
    R -.->|gaps| I
    Q -->|green| D["📚 documenter"]
    Q -.->|"red ×3 →<br/>🔬 debug-root-cause"| I
    D --> retro["🔁 /retro<br/>calibration"]
    retro -.->|measured ratio| E
    style stop fill:#fdecea,stroke:#ef9a9a
    style D fill:#e8f5e9,stroke:#81c784
```

## What you get

Most tooling around coding agents answers *how* to write the code. This plugin also answers **what it costs, whether it's worth building, and how you prove it was done right** — the business layer around the code, wired into the same cycle.

| Capability | How it's guaranteed |
|---|---|
| **Per-initiative budget** (hours · € · tokens) | The `evaluator` prices the spec before anything gets built, using the project's `rates.json` |
| **REAL measured cost** per artifact and per task | `usage-meter.py` reads the actual tokens from the session transcript — measurement, not guesswork |
| **Economic go/no-go gate** | `/pm-cycle` closes at the decision: nothing is built without an explicit *go* |
| **Estimated vs actual + calibration** | `/roadmap-status --metrics` compares them; `/retro` turns each closure into a measured tokens/hour ratio in `CALIBRATION.md` that sharpens the next estimate |
| **Jira without friction** (opt-in) | One issue per task or per phase, issue type inferred from the hierarchy, worklog on completion with a daily cap, review outcome posted as a comment |
| **Bidirectional Confluence** (opt-in) | `docs/` ⇄ Confluence, idempotent, with a **curated publish scope** (opt-out `exclude` over `include: ["**/*.md"]`, `confluence-scope.py`) so a PM without git always sees the current state — never the roadmap's execution board |
| **spec → eval → plan → tasks chain** | One folder per initiative, artifacts linked both ways, `tasks.md` as the **canonical ledger** validated by `ledger-lint.py` |
| **Technical memory that outlives a chat** | `docs/knowledge/` captures design decisions, proven traps and process lessons. `knowledge-find.py` retrieves legacy ADR/gotchas/lessons and valid `approved/` entries, preserving identity, knowledge version and evidence in JSON; local fallback also works when an authorized backend read fails. Retrieval does not approve entries or activate services |
| **Cited local AST context** | `code-context.py` selects an exact node ID, an exact file/label pair, or a legacy symbol from an existing artifact. A producer-bound receipt can verify declared input bytes; context stays unapproved, coverage unknown. The optional `code-context-build.py` requires an explicitly trusted external Graphify library and never installs it |
| **Session journal (episodic memory, no MCP)** | `SessionEnd` only persists a local envelope (no git/AI/network during capture; total hook time also includes launcher/shell startup and depends on the runtime contract and environment); the deterministic entry under `docs/knowledge/journal/` (active initiative, files touched, tasks whose state changed, meter markers; idempotent by `session_id`) is materialized afterwards on `SessionStart` or on demand (`journal.py replay`/`recover`). Startup/resume selects history through the current ledger resolver; `/work-resume` provides an exact manual selection with ambiguity and read limits visible. `/doctor` shows the queue's state (outbox/processing/done/dead-letter). Excluded from Confluence; no AI summary unless you opt in |
| **Measured code health** | `code-health.py` (skill `code-health`): duplicates by token shingles with `file:line` pairs, long functions/nesting, hotspots (`git log` × size) and aged TODO/FIXME — Markdown or JSON, `--baseline` to see better/worse; `evaluator` uses it to ground risk, `planner` to open measured debt |
| **Dependency upgrades as a spec, not a gamble** | `deps-inventory.py` (skill `dependency-upgrade`): 7 manifests + lockfiles, declared/locked/latest (only from the official `outdated`, never invented), patch/minor/major jumps; the skill reads each major's upstream changelog and writes the `upgrade-<package>` spec for `evaluator` → `planner`. Vulnerabilities stay with `nemesis` |
| **Project constitution with enforcement** | Permanent principles that every writing agent reads — and the review turns a violation into a correction gap with a line citation |
| **Spec↔code drift** | `/spec-drift` re-verifies implemented specs against today's code (`vigente` / `derivado` / not verifiable, with evidence) |
| **Engineering discipline, opt-in** | `.claude/dev.json`: strict TDD (skill `tdd`, single source of RED-GREEN-REFACTOR with red-phase evidence), isolated worktrees, and fresh-context subagents with domain personas |
| **Design before planning** (opt-in) | The `architect` agent turns an approved spec into `design.md`: 2-3 options compared on complexity, risk, relative cost and reversibility, presented in digestible chunks and **validated with you** before the plan; the decision lands as an ADR |
| **Read-only reviewers** | The review lenses run on the `reviewer` agent (`tools: Read, Grep, Glob, Bash` — no Write/Edit by construction), with a generic-subagent fallback; fresh context, structured verdict per criterion |
| **Configurable model tiering** | Every agent declares `model` + `effort` (linted); `.claude/dev.json` `modelos` overrides them per agent and `model-tier.py` resolves the effective tier that orchestrators pass to the Agent tool — honestly documented: `effort` overrides are informative, manual `@agent` follows the frontmatter |
| **Root-cause debugging** | On the third failed qa attempt, `debug-root-cause` diagnoses with evidence in 4 phases before asking you — no blind fixes |
| **Deterministic gates** | Verdicts come from scripts with exit codes and their own tests (`qa-gate`, `ledger-lint`, `coverage-check`), never from agent prose |
| **Deterministic guardrails for the implementer** | A pre-tool dispatcher selects exact owned role IDs in Claude, Codex and OpenCode. The shared evaluator denies writes outside the role's scope, implementer edits on `main`/`master` and destructive Git commands. Its `git` rule also denies commits that disable verification or explicitly override `core.hooksPath`; `scope-check.py` gates review on "changed files ⊆ the ledger's `Archivos`". See [the flow and parser limits](docs/en/FLOWS.md#6c--deterministic-guardrails-of-the-implementer-agent-scoped-guard-hook); opt-out per rule in `.claude/dev.json` |
| **Live progress while tasks run** | Non-blocking hooks read the canonical ledger and show one progress line per edit (`📋 slug · T-04/12 (33%) · en curso T-05`), the state of active initiatives when a subagent finishes, and re-inject the resume context on startup/resume/compaction; an **opt-in status line** adds model · session cost · context · roadmap progress |
| **Reliable activation** | A `SessionStart` hook injects a compact **index of every command, skill and agent** (one line each, ≤ 3,500 chars, hash-cached) so the right piece fires even when the user does not name it; `evals/` holds positive and neighbouring-negative prompts per piece, checked statically in CI (`evals/check.py`) and runnable for real locally (`evals/run.py`) |

> **Portable skills:** the skills (not the agents, commands or hooks) also work **outside Claude Code** — Codex, Copilot, Cursor and any `AGENTS.md` reader — via `python3 scripts/export-skills.py` or the `custom-agents-skills-portable-<version>.zip` attached to every Release ([how](docs/en/INSTALL.md#using-the-skills-outside-claude-code-portable-package)).

> Self-contained: no dependency on other plugins. `tasks.md` is the canonical ledger for whoever implements — any other tool's own log is a mirror, never the source; and it [coexists](docs/en/observability.md) with live session monitors.

## Local memory and explicit external reads

Local memory works without Docker or a service. The panel and hooks keep their local
readers; they do not start a stack or poll an external backend.

The optional memory module includes Kairos and supports project adapters. An enabled
backend can serve an explicit `knowledge-find.py --intent` request when its adapter
supports it and the intent is authorized. If no backend serves it, the router returns
local results with a reason.

The generated answer remains `no_verificada`, with `autoridad: ninguna` and
`citas_por_afirmacion: false`. Its `source_nodes` identify retrieved sources; they do
not prove each claim or approve the answer. See the
[backend contract](skills/knowledge-services/backends/README.md).

AST queries use a separate local artifact. The optional producer declares inputs and
publishes an artifact-bound receipt; the reader rehashes every declared input per query.
`verified-declared-inputs` proves observed byte agreement only. It does not authenticate
the producer, find new files, establish global coverage or verify semantics.
See [selectors, receipts and portable dependencies](docs/en/CODE_CONTEXT.md).

## What makes it different

**💶 Every initiative is born budgeted and dies measured.** The `evaluator` budgets (hours, €, tokens) BEFORE building and a go/no-go gate decides. During the cycle, `usage-meter` measures the **real tokens** consumed by each artifact and each task (`generacion:` frontmatter, AI hours billable to Jira). `/roadmap-status --metrics` shows estimated vs actual, and `/retro` turns every closure into **calibration** for better estimates next time.

**🔍 Quality is not an opinion: it's gates.** Adversarial review (skill `adversarial-review`, reusable on demand) with **two parallel lenses** on fresh context (spec conformance + code robustness) plus **conditional security and performance lenses** (Lens C/D) when the diff touches sensitive paths/lines or performance-risk patterns — N+1 queries, awaits or regex compiled inside a loop, blocking `sleep` (`review-lens-select.py`), a qa verdict issued by **script with exit code** (`qa-gate.py`), criteria↔tests coverage verified (`coverage-check.py`, with `[GWT]` Given/When/Then criteria that translate 1:1 to E2E), a validated ledger (`ledger-lint.py`) and **bounded** correction loops (max 3 attempts — and on the third one, the `debug-root-cause` skill diagnoses the root cause with evidence before asking you).

**⚖️ Opt-in engineering discipline (`.claude/dev.json`, defaults off).** Turn it on per project: **TDD** (skill `tdd`: RED-GREEN-REFACTOR with red-phase evidence in the ledger), isolated git **worktrees** per initiative, and **fresh-context subagents** — each task is implemented by a subagent with a deterministic brief (`task-brief.py`) containing only its task, its criteria and the constitution: no noise carried over from previous tasks.

**📜 Project constitution.** Permanent principles in `docs/CONSTITUTION.md` (offered by `/setup`) that **every agent reads and the review enforces**: violating an explicit principle is a correction gap with a line citation. And `/spec-drift` re-verifies, whenever you want, that the code still honors what the `implementada` (implemented) specs promised.

**🎫 Frictionless Jira and Confluence (opt-in).** The plan is pushed to Jira (one issue per task or per phase, issue type discovered from the hierarchy), hours are logged on completion (with a daily cap and a bank), the review outcome is posted as a comment, and `docs/` is mirrored to Confluence in both directions — designed so a PM without git sees everything up to date.

## Where it runs

One install command per runtime — pick the ones you use:

```bash
npx @daycry/custom-agents            # interactive menu; marks the runtimes it detects
```

| Runtime | Install | What you get |
|---|---|---|
| **Claude Code** | `/plugin marketplace add daycry/custom-agents` (or the installer) | Everything: 11 agents, 14 commands, 32 skills, hooks, status line |
| **Codex** | `codex plugin marketplace add daycry/custom-agents` (or the installer) | Skills, agents as `.toml`, generated command adapters (`$custom-agents:custom-agents-<name>`), session hooks |
| **OpenCode** | `npx @daycry/custom-agents install -p opencode` | Skills, agents, commands, hook adapter |

The installer **registers the plugin with each runtime**, it does not just copy files: Claude Code's
registry (through its CLI or by writing it), `enabled = true` in Codex's `config.toml` and the
adapter in OpenCode's `opencode.json`. Check the result with `npx @daycry/custom-agents status`
("registered: yes/no" per runtime) or, inside Claude Code, with `/doctor`. If you prefer the classic
install — the bundle copied into `.claude/` — that is `--mode copy`, and then there are no hooks, no
status line and no `/custom-agents:` namespace.

The pieces stay in one place — `agents/`, `commands/`, `skills/`, `hooks/` — and
[`scripts/export-interop.py`](scripts/export-interop.py) translates them to each runtime's format
(`--check` is a CI and release gate, so a stale translation never ships).
**What degrades per runtime** — the per-agent guard hook, ledger progress notices, the status line —
is stated plainly in the degradation table of [INTEROP](docs/en/INTEROP.md). Read it before assuming
a guardrail is active outside Claude Code.

## Get started in 2 minutes

Five copy-paste steps, from zero to your first budgeted initiative:

**1. Add the marketplace** (inside a Claude Code session, `claude` in your terminal):

```
/plugin marketplace add daycry/custom-agents
```

**2. Install the plugin:**

```
/plugin install custom-agents@daycry
```

> The `/plugin` commands work in the **Claude Code CLI**; in VS Code or the desktop app, install from the *Customize → Plugins* menu or at user level (see [INSTALL](docs/en/INSTALL.md)).

> **Using Codex or OpenCode?** One command installs it there too — pick the runtimes from a menu, or name them:
>
> ```bash
> npx @daycry/custom-agents install -p codex,opencode
> ```
>
> Idempotent, it merges your config instead of overwriting it, and `uninstall` removes exactly what it wrote. What works the same and what degrades per runtime is in [INTEROP](docs/en/INTEROP.md).

**3. Set it up once per project** (rates, Jira/Confluence opt-ins, constitution, discipline — every question has a default):

```
/setup
```

**4. Define and budget your first initiative** (closes at the go/no-go gate; nothing gets built yet):

```
/pm-cycle add login with 2FA
```

**5. Build it with gates** (plan → code → adversarial review → E2E → docs) and look at the result:

```
/dev-cycle
/roadmap-status
```

<details>
<summary><b>What you'll see</b> (click to expand)</summary>


After step 4, one folder per initiative appears under `docs/roadmap/`:

```
docs/roadmap/2026-09-03-login-2fa/
├── spec.md          ← WHAT (approved by you; measured generation cost in the frontmatter)
└── evaluation.md    ← HOW MUCH: hours · € · tokens · risks · verdict → "go" or "no-go"
```

and the `evaluator` ends with a question like *"Estimated 14 h · ≈730 € · 290k tokens. Go ahead with /dev-cycle?"*. After step 5, the same folder gains `improvement-plan.md` + `tasks.md` (the **canonical ledger**: every `T-XX` with state, measured hours and its `Verificación` command) and `testing/`; while tasks run, a non-blocking hook prints one line per edit of the ledger:

```
📋 login-2fa · T-04/12 (33%) · phase 2/4 · in progress: T-05 …
```

`/roadmap-status` opens an HTML dashboard with every initiative, state, priority and budget; `/roadmap-status --metrics` shows actual vs estimated.

</details>

Small change? `/dev-cycle fix the header typo, quick` — the **fast track** skips the PM paperwork but keeps the review and qa.

```mermaid
flowchart LR
    S["/setup<br/>(once)"] --> PM["/pm-cycle<br/>define and budget"]
    PM -->|go| DEV["/dev-cycle<br/>build with gates"]
    DEV --> MET["/roadmap-status --metrics<br/>actual vs estimated<br/>+ process cost"]
    MET --> RET["/retro<br/>calibrate"]
    RET -.-> PM
    BL["/pm-backlog<br/>prioritize portfolio"] -.-> DEV
    ST["/roadmap-status · /roadmap-live<br/>/roadmap-brief · /spec-drift"] -.->|visibility and governance| DEV
```

<details>
<summary><b>The 11 agents and the 14 commands</b> (click to expand)</summary>

| Agent | What it does |
|--------|----------|
| **analyst** | Requirements gathering: turns a vague idea into an approved `spec.md` (interview, examples, user stories, counterexamples). |
| **evaluator** | Budgets the spec: effort, € cost, tokens, risks, verdict — calibrating against the real track record. |
| **architect** | Design with options (opt-in): 2-3 alternatives with trade-offs → `design.md` validated in chunks with you, plus the ADR. Does not estimate or plan. |
| **planner** | Executable plan: phases and `T-XX` tasks with verifiable acceptance criteria and a per-phase budget. |
| **implementer** | Writes the code phase by phase on a branch/worktree, with `tasks.md` as the canonical ledger and per-task measured cost; with a brief, the orchestrator writes and measures. |
| **reviewer** | One review lens (A/B/C) on fresh context, reviews without modifying code; structured output that `adversarial-review` merges. |
| **qa** | E2E with Playwright (local hosts only), verdict via `qa-gate.py`, Markdown report with evidence; optional PDF when the documents module and renderer are available. |
| **ci-triage** | Compares CI results across environments, accounts for retries and proposes the smallest useful reproduction. |
| **documenter** | Technical and product documentation derived from the project itself, once at cycle close. |
| **knowledge-curator** | Reviews and approves/rejects candidates in `docs/knowledge/candidates/`; only writer of `approved/` and `rejected/` (`curator-gate.py`). |
| **nemesis** | Cybersecurity audit: 8-dimension SAST + active pentest **local only** (non-negotiable guardrail). |

> Installed as a plugin, commands carry the plugin namespace: **`/custom-agents:dev-cycle`**, `/custom-agents:doctor`… The short form below works with the `--mode copy` bundle; `/custom-agents:doctor` tells you which applies.

| Command | What it does |
|---------|----------|
| `/setup` | One-pass onboarding: `rates.json`, Jira, Confluence, constitution, `dev.json` (discipline, status line, review's security/performance lenses and min. coverage gate: `auto`/`siempre`/`nunca`). |
| `/pm-cycle` | Product role: spec → evaluation → go/no-go gate. |
| `/dev-cycle` | Full development cycle (or fast track), with every gate. |
| `/pm-backlog` | Prioritizes the portfolio of evaluated initiatives. |
| `/roadmap-status` | Roadmap dashboard (HTML + md for Confluence). |
| `/roadmap-status --metrics` | Actual vs estimated + measured **process cost**. |
| `/roadmap-live` | Live status reading from Jira. |
| `/roadmap-brief` | Executive one-pager in Markdown; optional PDF. |
| `/spec-drift` | Does the code still honor the implemented specs? |
| `/retro` | Closes the loop: deviations + causes → `CALIBRATION.md`. |
| `/plugin-catalog` | Open the shared project console for native sessions/chat, plans and kanban, or export a capability inventory. |
| `/work-context` | Relevant guides and explicitly selected extensions for the task. |
| `/work-resume` | Current ledger and selected session history in a bounded read-only dossier. [Selection and limits](docs/en/WORK-RESUME.md). |
| `/doctor` | Deterministic install diagnosis: tools, plugin/hooks, statusline, `.claude/` configs, work state — ✅/⚠️/❌ verdict with the fix per line, read-only, no network except for the optional capabilities you turn on. |

Your agents, skills, personas, tool sources and MCP remain in native project/user
folders. Discovery preserves your files and distinguishes declarations from
session availability. [Extension guide](docs/en/PROJECT-EXTENSIONS.md).

Shared skills: `jira-sync` · `confluence-publish` · `roadmap-dashboard` · `debug-root-cause` · `adversarial-review` · `cybersecurity` · `to-pdf` · `rates-verify` · `project-extensions` · `quick-implement` · `tdd` · `code-health` · `dependency-upgrade` · `changelog-sync` · `unit-tests` · `suite-evidence` · `api-contract` · `knowledge-services` · `knowledge-category-template` · `training-data-services` · `research-first` · `plugin-panel` · `stack-practices` · `backend-practices` · `frontend-quality` · `delivery-practices` · `capability-audit` · `outcome-evals` · `voice-profile` · `content-production` · `relationship-planning` · `competitive-analysis`. Deterministic scripts (all with tests): `usage-meter` · `task-brief` · `model-tier` · `journal` · `code-health` · `deps-inventory` · `worklog` · `qa-gate` · `suite_evidence` · `ledger-lint` · `coverage-check` · `build_dashboard` · `lint_plugin`.

</details>

<details>
<summary><b>How it all fits together</b> — the per-initiative folder</summary>

```
docs/roadmap/<fecha>-<slug>/
├── spec.md              WHAT is wanted (+ real, measured cost of producing it)
├── evaluation.md        HOW MUCH it costs / whether it's worth it
├── improvement-plan.md  HOW, step by step, budgeted
├── tasks.md             canonical ledger (states + measured hours per task)
├── testing/             qa E2E report with evidence
└── retro.md             actual vs estimated + lessons learned
```

All artifacts link to each other, carry their **measured** generation cost in the frontmatter (`generacion:`) and feed the dashboards and the calibration. Full diagrams of every flow: [`docs/FLOWS.md`](docs/en/FLOWS.md).

</details>

<details>
<summary><b>Updating the plugin</b></summary>

Plugins do not auto-update; updates are detected by version.

1. **Publish**: `python scripts/release.py X.Y.Z` (keeps `plugin.json` and `marketplace.json` consistent, creates commit + tag) → `git push origin HEAD && git push origin vX.Y.Z`.
2. **Update in your client**: CLI → `/plugin marketplace update daycry` + `/plugin update custom-agents@daycry` + `/reload-plugins`. Desktop/Cowork → *Customize → Plugins → Update* (if disabled: remove and re-add the marketplace).
3. If the old version persists: reinstall or delete `~/.claude/plugins/cache/`.

Details in [`docs/INSTALL.md`](docs/en/INSTALL.md).

</details>

## Documentation

| | |
|---|---|
| 📖 [Master index](docs/en/README.md) | agents, commands and skills with their dependencies |
| 🗺️ [FLOWS](docs/en/FLOWS.md) | **every flow as Mermaid diagrams** |
| 📏 [CONVENTIONS](docs/en/CONVENTIONS.md) | where everything goes, states, configs, ledger |
| 🔌 [INSTALL](docs/en/INSTALL.md) | installation, Atlassian connector, updating |
| 📡 [observability](docs/en/observability.md) | what the plugin measures vs session monitors |
| 📜 [CHANGELOG](CHANGELOG.md) | version-by-version history |

## Quality and CI

Every push to `master` (and every PR) goes through [GitHub Actions](https://github.com/daycry/custom-agents/actions/workflows/ci.yml): the plugin linter (frontmatter, model tiering, dependency graph with no cycles, name collisions), the repo's 6 deterministic suites (dashboard, worklog, lint, qa-gate, ledger-lint, coverage-check), the 52 pytest tests for the shared kit's scripts (usage-meter, task-brief), the syntax of every Python script, and version consistency between `plugin.json` and `marketplace.json`. The badge above reflects the actual state of the latest run.

## Security

`nemesis` runs active pentests **only against local/private hosts** (`localhost`, `*.test`, private networks), enforced by a script guardrail — never against third parties. Active exploitation requires explicit opt-in and reports with findings stay gitignored.

## License

[Apache-2.0](LICENSE) © 2026 daycry
