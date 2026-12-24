# Plugin flows — diagrams

**English** · [Español](../FLOWS.md)

## Modular architecture and project integrations

Core works with local `tasks.md` and `docs/`. Functions are bound in project `.claude/integrations.json`; Jira and Confluence are optional adapters. Projects can add Redmine, a wiki or other providers without changing core. A declaration neither connects accounts nor authorizes external effects.

The versioned `agent-kits/shared/modules.json` catalog resolves profiles and dependencies. Portable export and profiled Claude copies filter files; native plugins remain complete bundles. Shared caches are not modified to simulate per-project installation.

The [complete handbook](CUSTOMIZATION.md) details workflows, agents, commands, skills, tools, settings, artifacts, gates, Atlassian/Redmine examples and recovery. Provider-specific sections below describe optional adapters rather than core requirements. This update includes contract changes for the next major version; see [migration and limits](guides/operations.md).

Visual overview of how agents, commands and skills fit together. The diagrams are Mermaid
(they render on GitHub and in compatible editors).

**Legend:** **solid** arrow = main flow · **dotted** arrow = optional, return or feedback · diamond = decision/gate · green = forward path (*go*/green) · red = rejection or step back (*no-go*/red).

## 0 · General map — who uses what

### Shared console: choose a project and work in its context

The operator registers authorized roots and opens one console. The selector keeps
sessions, plans, notes and memory within their project; it does not assign access
rights to different people. Actions retain the native review and QA workflow.
Local memory remains in core; `memory-integrations` delivers optional external
adapters. Configuration neither proves a connection nor authorizes publication.

```mermaid
flowchart TD
    R[Explicit project registry] --> C[One console and one port]
    C --> P[Choose project]
    P --> S[Native session and chat]
    P --> L[Plans, kanban and local notes]
    P --> M[Local memory and sources]
    L --> V[Review message and plan version]
    V --> S
    S --> D{Native decision pending}
    D -->|Yes| H[Explicit human response]
    H --> E[Confirm result and evidence]
    D -->|No| E
    M -.-> O[Selected and authorized external integration]
```

[Workflows W-23 through W-27](guides/dashboard.md) explain startup, chat,
recovery and checks when switching projects.

```mermaid
flowchart TD
    PM(["👤 PM / product"]) --> S0["/setup"]
    PM --> P1["/pm-cycle<br/>defines and budgets"]
    PM --> P2["/pm-backlog<br/>prioritizes portfolio"]
    PM --> P3["confluence-publish pull mode<br/>docs without git"]
    DEV(["👩‍💻 Dev / team"]) --> D1["/dev-cycle<br/>builds"]
    DEV --> D2["/retro<br/>learns"]
    DEV --> D3["/work-resume<br/>current ledger + selected history"]
    DIR(["👔 Management"]) --> V1["/roadmap-brief<br/>one-pager PDF"]
    TODOS(["👀 Anyone"]) --> V0["/doctor<br/>is it installed correctly?"]
    TODOS --> V2["/roadmap-status<br/>dashboard"]
    TODOS --> V5["/plugin-catalog<br/>plugin capabilities"]
    TODOS --> V3["/roadmap-status --metrics<br/>actual vs estimated"]
    TODOS --> V4["/roadmap-live<br/>remote tracking"]
    P1 -->|go| D1
    D1 --> V3
    D2 -.->|CALIBRATION.md| P1
```

## Common technical context

`/work-context` and `agent-kits/shared/capability-check.md` use the same trusted
catalog. Planner records IDs and scenarios in each task; subsequent roles share
those criteria. Local manifests only select guidance; they cannot execute code,
grant permissions or prove tool availability. Partial installs warn and continue.
TDD, independent review, qa-gate and Knowledge Gate keep their existing owners.

The same fragment uses `project-pieces.py` to inspect project and user extensions.
Planner records IDs and sources in `Extensiones` and `Procedencia de extensiones`.
Briefs refresh the selection and carry bounded references; personas retain `Tipo`.
Roles check session availability before invocation. [Folders and contracts](PROJECT-EXTENSIONS.md).

```mermaid
flowchart LR
  Package[Task package and areas] --> Selection[Shared capability selection]
  Personal[Project and user declarations] --> Reader[Local extension inventory]
  Reader --> Choice[Explicit IDs and sources]
  Choice --> Ledger
  Selection --> Design[Architect and planner]
  Design --> Ledger[Task IDs and scenarios]
  Ledger --> Implement[Implementer]
  Ledger --> Review[Reviewer]
  Ledger --> QA[QA]
  QA --> Memory[Knowledge Gate]
```

## Local memory, documentary reads and AST context

`knowledge-find.py --fichero src/example.py --json` matches explicit project sources in current approved entries. Repeat `--fichero` for multiple paths. The lookup stays local and rejects `--intent`. The task brief alternates file matches and area results, deduplicated by ID within 2,400 characters. Session startup identifies inherited and approved entries and gives the approval date when available.

`knowledge-find.py` retrieves local memory without Docker. An explicit `--intent`
can request an authorized read from a backend the project plugs in.
The router requires backend, `read.enabled`, intent, a complete canonical corpus,
routing and filters for the entire published set before importing the adapter or transmitting the question.

```mermaid
flowchart LR
    Request[Manual query] --> Local[Local legacy and approved]
    Request -.->|explicit intent| Canon[Backend and read enabled<br/>intent routing filters canon manifest]
    Canon --> Binding[Healthy service and complete snapshot<br/>every chunk bound]
    Binding --> Query[Query with one deadline and bounded bodies]
    Query --> Refresh[Revalidate canon and snapshot]
    Refresh --> Generated[Bound sources<br/>unverified answer without authority]
    Canon -.->|rejection| Local
    Binding -.->|rejection| Local
    Query -.->|failure| Local
    Refresh -.->|change or incompatible output| Local
```

Binding checks chunk ID, version, hash, project and scope against the owned
canonical corpus, projection and manifest. `source_nodes` are retrieved sources,
without citations per claim. Observed stability does not guarantee atomicity or detect ABA.
Details and opt-in: [adapter contract](../../skills/knowledge-services/backends/README.md).

```mermaid
flowchart LR
    Manual[Explicit manual AST production] --> Producer[code-context-build<br/>trusted external library and declared inputs]
    Producer --> Pair[Local graph and byte receipt]
    Pair --> Reader[code-context<br/>rehash every input and apply selector]
    Reader --> Context[Quoted unapproved AST<br/>coverage unknown]
    Reader -.->|stale invalid or unavailable| Empty[Empty context and diagnostics]
```

AST queries do not import the producer or install Graphify. A valid receipt
establishes only `verified-declared-inputs`, without producer authentication or global
or semantic coverage. The producer requires new artifact and receipt destinations before
importing the extractor. Exclusive creation never overwrites a target; the pair is not atomic.
Receipt failure may leave the artifact behind: failure cleanup never deletes final destinations
and the next build needs a new destination. This does not guarantee ABA detection.
Selectors, CLI and dependencies: [CODE_CONTEXT](CODE_CONTEXT.md).

The panel and hooks retain local reading. Opening them does not activate these
queries, start services or add backend polling.

## Recoverable memory publication

Real synchronization reads the canonical corpus and routing, drains its due outbox,
then calculates a fresh plan against the observed destination. Replay does not
approve knowledge: fresh planning reconciles withdrawals and current canonical
content. Dry-run only plans and does not drain; check does not publish. Services
retain their opt-in and local retrieval works without Docker.

```mermaid
flowchart LR
  Canon[Approved corpus and project routing] --> Replay[Own due outbox]
  Replay --> Plan[Fresh plan against destination]
  Plan --> Envelope[Own envelope]
  Envelope --> Apply[Adapter publication]
  Apply --> Done[Done receipt]
  Apply -.->|failure| Pending[Partial state and backoff requeue]
  Pending -.-> Replay
```

An adapter that publishes per file keeps a pending manifest; a failure may leave updated
or revoked files and does not roll back the batch. The CLI reports this possibility
and `--outbox-status`. There is no compare-and-swap against external writers.
[Adapter contract](../../skills/knowledge-services/backends/README.md).

## Directed resume from existing records

`/work-resume` calls `progress-report.py resume` and shows the current ledger first.
Next comes curation from its explicit associations. The `journal.py` selector
finally supplies history for the requested identity.
A failed explicit selection never switches sessions. Ambiguity, unreadable entries
and incomplete scans retain distinct states. [Selection, limits and reads](WORK-RESUME.md). With `--json`, it publishes the whole composer object, including `status`;
an ambiguous response waits for a new request without opening another interaction.

```mermaid
flowchart LR
  Selector[Initiative · session · runtime · exact file] --> Resume[progress-report resume]
  Tasks[(Current tasks.md)] --> Resume
  Reviews[(Local review receipts)] --> Observe[plan-review: read-only query]
  Observe --> Resume
  Journal[(Local journal)] --> Select[journal: bounded selection]
  Select --> Resume
  Resume --> View[Ledger · reviews · observed curation · historical quotations]
  View -.-> Decision[The user chooses how to continue]
```

Startup/resume uses the same compositor with `--history-only`; compact omits
history. Replay and the progress block remain separate: the complete hook still
adds review observations within its 15-line progress block, without opening,
delivering or consuming decisions. The complete hook still
performs recovery. The manual dossier runs no recovery, meter, Git or backends
and creates no additional cycle or store.


```mermaid
flowchart LR
    P["Producers · evidence"] --> S["knowledge-curation propose<br/>pending + SHA · no estado"]
    S --> L["Ledger owner<br/>explicit candidate + SHA"]
    L --> C["Curator judgment<br/>approved + accepted legacy"]
    C -.->|"conflict / high impact"| U["Traced human resolution"]
    U --> C
    C --> A["service apply<br/>expected SHA + reason + metadata"]
    A --> D["Verified destination<br/>intent / receipt / recover"]
    D --> R["Local retrieval<br/>compatible legacy + approved"]
    D -.->|"operation-id / receipt to owner"| L
    L -.-> V["work-resume · read-only observation<br/>no recover or implicit QA"]
```

Publication can precede the final receipt; this is not an atomic multi-file transaction.
The declared role and cooperative lock prove neither authenticated actors nor a universal
sandbox. Native acceptance and Block 23 implementation acceptance remain pending.

## 1 · The complete chain of an initiative

Research-first supports targeted research. A shared capability selection step routes
stack-practices, backend-practices, frontend-quality and delivery-practices to
design, planning, implementation, review and QA. Context is loaded on demand.

**Product** phase: `analyst → evaluator` (+ optional `architect` after the go). **Development** phase: `planner → implementer → qa`. The adversarial review dispatches its lenses to the read-only `reviewer` agent.

```mermaid
flowchart LR
    idea(["💡 Idea / request"]) --> analyst["🗣️ analyst<br/>requirements gathering"]
    analyst -->|spec aprobada| evaluator["💶 evaluator<br/>budgets<br/>(+ code-health opt-in: measured risk)"]
    evaluator -->|go| planner["🗺️ planner<br/>plan + tasks"]
    evaluator -.->|"go + High complexity<br/>(opt-in)"| architect["🏗️ architect<br/>2-3 options → design.md<br/>2 passes: options → user choice → proposal"]
    architect -->|design approved| planner
    evaluator -.->|no-go| fin1(["✋ discarded"])
    planner --> implementer["⚙️ implementer<br/>code (+ ledger without a brief)"]
    implementer --> scope{"scope-check.py<br/>diff ⊆ Archivos?"}
    scope -.->|out of scope| implementer
    scope -->|exit 0| review["🔍 skill adversarial-review<br/>lenses A+B → reviewer agent (read-only)<br/>in parallel, fresh context<br/>(+ security lens C when the diff warrants it)"]
    review -->|no gaps| qa["✅ qa<br/>E2E Playwright"]
    review -.->|correctness gaps| implementer
    qa -->|green| documenter["📚 documenter<br/>project docs"]
    qa -.->|red| implementer
    review -.->|"plan with test-plan: n/a (sin UI)"| qasinui["✅ qa · no-UI mode<br/>ledger-lint + coverage-check<br/>no Playwright, no URL"]
    qasinui --> documenter
    documenter -.->|"candidate proposed<br/>(optional, mailbox)"| kcurator["🗂️ knowledge-curator<br/>Knowledge Gate<br/>approve/needs_changes/reject"]
    documenter --> retro["🔁 /retro<br/>calibration"]
    kcurator --> retro
    nemesis["🛡️ nemesis<br/>audit"] -.->|critical findings| analyst
    retro -.->|CALIBRATION.md| evaluator
    style fin1 fill:#fdecea,stroke:#ef9a9a
    style documenter fill:#e8f5e9,stroke:#81c784
    style kcurator fill:#e8f5e9,stroke:#81c784
```

Everything lives in **one folder per initiative**: `docs/roadmap/<fecha>-<slug>/`
(`spec.md → evaluation.md → [design.md] → improvement-plan.md + tasks.md → testing/ → retro.md`).

## 2 · `/pm-cycle` — product role (defines and budgets, closes at the gate)

```mermaid
flowchart TD
    A["/pm-cycle objective"] --> B{"objective<br/>well defined?"}
    B -->|no| C["@analyst<br/>interview → spec.md"]
    B -->|yes| D["evaluator<br/>spec + evaluation.md"]
    C --> D
    D --> E{"gate<br/>go / no-go"}
    E -->|no-go| F["evaluation → cancelado<br/>spec → obsoleta"]
    E -->|needs revision| C
    E -->|go| G["spec → aprobada<br/>evaluation → completado"]
    G -.->|"opt-in (recommended when<br/>complexity is High)"| AR["architect<br/>design.md: 2-3 options<br/>2 passes · user choice · proposal"]
    AR -.-> H
    G --> H["opt-in outputs:<br/>📄 brief PDF · 🎫 epic in Jira"]
    H --> I(["offers handoff to /dev-cycle<br/>without running it"])
    style F fill:#fdecea,stroke:#ef9a9a
    style G fill:#e8f5e9,stroke:#81c784
    style I fill:#e8f5e9,stroke:#81c784
```

## 3 · `/dev-cycle` — development cycle (with gates)

> **Entry gate (Phase 0-bis):** `/dev-cycle` first asks **full flow** vs **fast track**. The fast track skips evaluator+architect+planner (creates a lightweight `tasks.md`) and goes straight into implementation, but keeps the two-lens review + qa. **The review is the `adversarial-review` skill** (single source of the method: `scope-check.py` gate, lenses A/B dispatched to the read-only **`reviewer`** agent — fallback to a generic subagent —, **conditional** lenses C (security) and **D (performance)** decided by `review-lens-select.py` (sensitive paths/lines · N+1, `await`/regex in a loop, blocking `sleep` patterns; `dev.json` `revision.lenteSeguridad`/`revision.lenteRendimiento`), loop bounded to 3); `/dev-cycle` only invokes it, keeps the attempt counter and logs the `[revisión]` worklog. It is also used on demand ("review this diff") without a ledger. **Phase 2-a (optional):** `architect` before `planner` when `design.md` exists or the user asks for it. **Model per agent:** before each dispatch, `model-tier.py <agent>` (frontmatter + `dev.json` `modelos`) → the Agent tool's `model` parameter.
>
> **Two entry points into the same gate:** the `/dev-cycle` command (explicit, with the slash) and the `quick-implement` skill, which auto-invokes from natural language ("implement X quickly") and enters through the fast-track branch after its suitability filter. The skill defines no method of its own: it delegates to this very Phase 0-bis.

The core in `commands/dev-cycle.md` retains the common gates and routes to
`agent-kits/dev-cycle/references/` when each condition applies: evaluation and
planning in full flow, enabled subagents, pending knowledge proposals, and the
close (Phase 6 and the transition table, `phase6-close.md`).
`quick-implement` reads that core and the applicable references. Codex/OpenCode
adapters retain deferred reading from the same bundle; the installer includes
these references with the kits.

The C/D selector shares one file read between content and header checks. Explicit
`--files` and untracked inputs retain the complete lines; tracked inputs analyze
Git's added lines and only need the local header for prompt-flow detection.
Binary probing and exclusions retain their existing rules.

```mermaid
flowchart TD
    NL(["natural-language request<br/>\"implement X quickly\""]) -.->|"quick-implement skill<br/>(suitability filter)"| Z
    A["/dev-cycle objective"] --> CT["Brief: outcome · requirements and sources<br/>constraints · patterns with paths · open questions"]
    CT --> Z{"full flow<br/>or fast track?"}
    Z -->|fast track| Q["lightweight tasks.md<br/>requirement/source → criterion → verification<br/>(no spec/eval/plan)"]
    Q --> H
    Z -->|full| B{"folder with<br/>spec+evaluation<br/>from /pm-cycle?"}
    B -->|yes| AD
    B -->|no| C["evaluator → go/no-go gate<br/>roadmap-sync.py gate"]
    C -->|go| AD{"design.md present or<br/>requested by the user?"}
    AD -->|yes| AR["architect<br/>options → approved design.md"]
    AR --> D
    AD -->|no| D["planner<br/>improvement-plan + tasks.md<br/>requirement/source → criterion → verification"]
    C -->|no-go| X(["stop"])
    D --> E["opt-in: push plan to Jira<br/>jira-sync: 1 issue per task"]
    E --> PO{"Sufficient approval<br/>already in conversation?"}
    PO -->|yes: no new confirmation| H
    PO -->|no| RV{"Visual review<br/>requested?"}
    RV -->|no| CO["Existing conversational approval"]
    CO -->|authorized| H
    RV -->|yes| PB["Bash or PowerShell caller<br/>real Python · common bundle · validated open"]
    PB --> PV["Plan view and section comments<br/>separately held server<br/>plan-ok gate · exact version"]
    PV --> RC["CLI consume · common owner<br/>selection → receive → ack → current view"]
    RC -->|approve consumed and current| H
    RC -->|request_changes consumed<br/>planner already authorized| D
    RC -.->|waiting / changed / conflict<br/>no work from this decision| PV
    D -.->|"response to an already consumed comment"| PF["CLI result<br/>declared response · historical version<br/>no new approval"]
    H -.->|"response to an already consumed comment"| PF
    PF -.->|"human observation already received<br/>optional"| VF["CLI verify-result<br/>communicated annotation · unauthenticated<br/>no additional gate"]
    H["implementer<br/>task by task<br/>(dev.json opt-in: TDD ·<br/>worktree · fresh subagents)<br/>P5: coverage gate, unit-tests skill<br/>(coverage-gate.py --changed-only)"]
    H -->|"start → en-progreso<br/>close → en-revision"| SC{"scope-check.py<br/>changed files ⊆<br/>ledger's Archivos?"}
    SC -.->|"exit 1: Important gap<br/>(no reviewers spent)"| H
    SC -->|exit 0| R["🔍 skill adversarial-review<br/>lenses A+B → reviewer agent<br/>(read-only, tier from model-tier.py)<br/>+ C security + D performance<br/>(conditional: review-lens-select.py)<br/>(merge + dedupe)"]
    R -.->|"verdict gaps → en-progreso<br/>next round: diff not reviewed yet"| H
    R -->|"record + verdict limpio → completado<br/>+ security-minors pass<br/>+ scope-check.py --marca-qa"| I["qa · local E2E<br/>verdict: qa-gate.py"]
    I -->|"red (max 3 attempts, then ask)<br/>the fix goes back through scope and review"| H
    I -->|green| J["documenter<br/>once at the end<br/>states: roadmap-sync in Phase 6"]
    J --> KG{"any candidates in<br/>pending or needs_changes?"}
    KG -->|yes| KC["knowledge-curator<br/>judgment + read-only gate<br/>service apply · original SHA"]
    KG -.->|"no: honest omission<br/>(one line, no failure)"| CP
    KC --> CP["Phase 6: verifies the literal selection per task<br/>(implementer commits, P4: commit-selection.py)<br/>selection · patch · other staging"]
    CP -.->|"scope-check.py --desde-qa exit 1:<br/>code changed since what qa tested<br/>reopen, repeat review and qa"| H
    CP --> CV{"validate on stdin<br/>current snapshot · exit 0?"}
    CV -->|yes| GC["Native Git commit --only<br/>reviewed UTF-8/NUL list<br/>check tree and preserved staging"]
    CV -.->|no| CH["commit pending<br/>visible reason · new preview"]
    GC --> GV{"matching result and<br/>other staging preserved?"}
    GV -->|yes| CL["step 3: roadmap-sync.py --cerrar<br/>ledger completado before the PR"]
    CL --> CS["changelog-sync skill<br/>[Unreleased] EN + [Sin publicar] ES<br/>from the closed ledger"]
    GV -.->|no| CE["report discrepancy<br/>without rewriting the commit"]
    CS --> K["optional: nemesis<br/>audit"]
    K --> RG["step 8: /retro + retro-gate.py --sync<br/>retro.md + row in CALIBRATION.md<br/>(gate: exit 0; open tasks → exit 1)"]
    RG -.->|"new proposal: service propose"| RH["Curator handoff<br/>or visible pending route/ID"]
    RG -->|"exit 0"| L(["closeout: retro-gate.py --sync → roadmap-sync.py --cerrar<br/>ledger and plan completado · spec implementada<br/>index row cerrada"])
    RG -.->|after writing retro.md| EP["episodic-sync.py for each backend with capture enabled<br/>warns on failure and continues"]
    L -.->|after closeout| EP
    RG -.->|"exit 1"| P(["no closeout: retro missing,<br/>open tasks or unverifiable ledger<br/>(> 256 KiB: ledger-archive.py)"])
    RG -.->|"fast path (flujo: rapido) without retro:<br/>exit 0 with a warning"| L
    style X fill:#fdecea,stroke:#ef9a9a
    style L fill:#e8f5e9,stroke:#81c784
```

`tasks.md` is the **canonical ledger** of progress for the whole cycle.

Commit selection retains the scope gate and does not authorize external integration.
Revalidation and committing are separate operations; check the actual result and
report any discrepancy. [Contract and CLI](COMMIT-SELECTION.md).

Visual review replaces pending plan approval without reopening prior authorization.
`plan-review.py` owns the common receipts; the panel only presents and transports.
The caller uses `consume`: selection/view → receive → ack → current view, with
owner validation between operations. The receive/ack primitives still use CLI, never HTTP. A current consumed receipt supports resume
without another signal or confirmation; it proves neither external effects nor agent activity.
Resume checks the current ledger/plan: ack cannot prove work finished before a crash.
Continue pending work without replaying changes already addressed by planner.
Closing makes no decision. Changed plans require explicitly selecting the new version.
Failure of this optional channel preserves conversational approval or prior authorization.
[View, limits and persistence](PLUGIN-PANEL.md).

## 4 · Jira (opt-in) — pushing the plan when it is created

> **Granularity** (`.claude/jira.json` → `granularidad`): **task** = one issue per `T-XX` (default); **phase** = one issue per Phase with its tasks as a checklist. In phase mode, comments/worklog/Done go to the phase's issue; the orchestrator closes it with `aprobado` when all its tasks are `completado`, review has no gaps and QA is green. Additionally, the **reviewer's result** is published as a comment (per criterion ✓/✗ + number of attempts) and its time is logged as a separate `[revisión]` worklog — at the chosen granularity.

```mermaid
flowchart TD
    A["destination selector<br/>+ task/phase granularity<br/>artifact or conversational"] --> B{"parent?"}
    B -->|new epic| C["create Epic<br/>+ Tasks below it"]
    B -->|existing issue| D{"parent level<br/>discovered"}
    B -->|no parent| E["standalone Tasks<br/>in the project"]
    D -->|epic / initiative| C2["Tasks"]
    D -->|task / story| C3["Subtasks"]
    C --> F["dry-run + confirmation<br/>→ create issues<br/>keys → tasks.md"]
    C2 --> F
    C3 --> F
    E --> F
    O["/roadmap-live<br/>live status by label"] -.->|reads| F
```

## 4b · Jira (opt-in) — time logging when each task is completed

> **Careful: completing a task does NOT move it to Done.** The worklog is logged when the task
> closes; the issue only reaches *Done* through the `aprobado` event of the cycle below (4c), after
> review and `qa`.

```mermaid
flowchart TD
    G["task completado<br/>in tasks.md"] --> H["worklog.py plan<br/>AI + supervision, actual→est"]
    H --> I{"does it fit in<br/>today's workday?"}
    I -->|yes| J["log worklog<br/>(issue STAYS in progress)"]
    I -->|no| K{"policy"}
    K -->|bank| L["log the rest of today<br/>excess → bank per issue<br/>paid off on following days"]
    K -->|stop| M["log the rest<br/>and HALT implementation"]
    K -->|continue| N["log everything<br/>even beyond the workday"]
    P["read-back<br/>Jira → tasks.md with confirmation"] -.-> G
```

## 4c · Jira (opt-in) — the Phase 3 event cycle (who fires what)

The 7 events are generated by `skills/jira-sync/scripts/jira-flow.py` (deterministic `ops`: label →
transition → signed comment → worklog); the agent only **executes** them through the connector. Each
event has a fixed `--actor`: a mismatch is exit 2. Core routing is defined by
`agent-kits/shared/project-integrations.md`; the optional Jira adapter maps neutral events
to these semantic plans. The provider-specific reference is not a mandatory core step.

| Event | Who fires it | Issue transition | Comment (label) |
|---|---|---|---|
| `arrancar` | `implementer` | → *In Progress* (`en-curso`) | — |
| `implementado` | `implementer` | — (stays In Progress) | `ca-implementer` |
| `revision` (attempt with no gaps) | `adversarial-review` skill (signs as `--actor reviewer`) | — | `ca-reviewer` |
| `gaps` (attempt with gaps) | `adversarial-review` skill (signs as `--actor reviewer`) | → *In Progress* (`reabrir`) | `ca-reviewer` |
| `qa-verde` / `qa-rojo` | `qa` | — | `ca-qa` |
| `aprobado` | **the orchestrator** (`/dev-cycle`) | → *Done* (`done`) | `ca-orquestador` |

```mermaid
flowchart LR
    A["arrancar<br/>implementer"] --> B["implementado<br/>implementer"]
    B --> C{"two-lens<br/>review"}
    C -->|no gaps| D["revision<br/>adversarial-review"]
    C -->|gaps| E["gaps<br/>adversarial-review<br/>REOPENS the issue"]
    E -->|brief with gaps| B
    D --> F{"qa-gate.py"}
    F -->|red| G["qa-rojo<br/>qa"]
    G --> B
    F -->|green| H["qa-verde<br/>qa"]
    H --> I["aprobado<br/>ORCHESTRATOR<br/>needs evidence + --qa-verde"]
    I --> J[("issue → Done")]
```

> **Done is a gate, not a side effect.** `aprobado` is the ONLY event that moves the issue to *Done*,
> only the orchestrator fires it, and `jira-flow.py` rejects it (exit 2, `ops: []`) when the ledger
> has no latest review section free of pending gaps, or when `--qa-verde` (the exit 0 of
> `qa-gate.py`) is missing. With `.claude/jira.json` `enabled` ≠ `true` the whole cycle returns
> `ops: []` with no noise, and every published event is recorded (`flow` in `jira-state.json`) so it
> is not repeated.

## 5 · Confluence — bidirectional (opt-in)

```mermaid
flowchart LR
    A["local docs/: written by the agents<br/>evaluator · planner · qa · documenter"] -->|hook marks pending| C["confluence-publish<br/>hash+pageId manifest<br/>create/update without duplicating"]
    B["dashboard.md<br/>regenerated if the roadmap changes"] --> C
    C --> D[("🌐 Confluence<br/>page tree")]
    D -->|"pull mode · PM without git"| E["local docs/ up to date<br/>preserves frontmatter<br/>warns about conflicts"]
    D -.->|deletion not allowed| F["obsolete page<br/>→ manual deletion"]
```

> **Publication policy (2026-08-20-confluence-policy):** opt-out over `include: ["**/*.md"]` — a
> new document is published by default unless it falls under a known exclusion. Full normative
> detail and exclusion table: `skills/confluence-publish/SKILL.md`, "qué sube y qué no" (what
> ships and what doesn't) section.

**Trigger → artifact → does it publish? matrix** (the 11 known triggers that apply, or explicitly
declare they do not apply, the `agent-kits/shared/confluence-optin.md` step):

| Trigger | Artifact(s) it produces | Does it publish? |
|---|---|---|
| `analyst` | `spec.md` | ✅ Yes |
| `evaluator` | `evaluation.md` (+ `spec.md` if it creates it) | ✅ Yes |
| `architect` | `design.md` + pending proposal through the service | ✅ Design; ❌ candidate: no approval by choosing design |
| `planner` | `improvement-plan.md`, `tasks.md` | ❌ No — plan and ledger (D1): they live in the repo and in Jira, not in Confluence |
| `implementer` | updates `tasks.md` per task (with a brief, the orchestrator does it); triggers the sync **when closing each phase** (D3) | ⚠️ The trigger DOES fire, but `tasks.md` itself does **not** get published (D1) — it refreshes whatever else changed under `docs/` (typically `dashboard.md`) |
| `qa` | `testing/report.md` + `report.pdf`, `screenshots/`, `raw/` | ❌ No — `**/testing/**` (D4): the report embeds screenshots the connector cannot attach; stays local-only |
| `documenter` | reference documentation under `docs/` (architecture, stack, guides, product…) | ✅ Yes |
| `/pm-backlog` | `docs/roadmap/BACKLOG.md` | ✅ Yes |
| `/retro` | `retro.md` + `docs/roadmap/CALIBRATION.md` | ✅ Yes |
| `/spec-drift` | `docs/roadmap/DRIFT.md` | ✅ Yes |
| `/roadmap-brief` | `docs/roadmap/brief.md` + `brief.pdf` | ⚠️ The `.md` does; the `.pdf` is not part of the mirror (it is not `.md`) |

**Structural "no"s** (not tied to a specific trigger — policy exclusions that always apply,
whoever writes them): `docs/en/**` (duplicated EN tree, for GitHub readers), `docs/examples/**`
and `docs/agents/**` (the plugin's own internal documentation, not the consumer project's
product), `docs/**/atlassian-connector-notes.md` and, as always, `docs/security-scan/**`
(non-negotiable `nemesis` invariant). Verifiable with `confluence-scope.py --status` / `--check`
(`skills/confluence-publish/scripts/`).

**New knowledge and compatible legacy (Block 23).** Producers submit through
`knowledge-curation.py propose`; Curator judges and the service `apply` persists with original
SHA, reason and final metadata. Design/review/QA/Gold and repeated sessions are evidence,
not approval. Existing ADR/GOT/LES remain readable with unchanged bytes/states and authority;
no automatic migration or newest-wins. Conflicts/high impact require traced human resolution.
Retro follows the main Gate: explicit handoff or visible route/ID and pending state.
Candidates and journal are excluded from curated publication: `confluence-scope.py` forces
their exclusion even with explicit include and case differences, including staging generation;
valid approved remains publishable. This source correction is under review; it proves neither
external publication nor global/native acceptance. Details: rule 10 of
[CONVENTIONS.md](CONVENTIONS.md) and [curation contract](../roadmap/2026-10-07-catalog-capabilities/comparisons/memory-curation-contract.md).

## 6 · Visibility and learning (all read-only)

> **Generation cost (usage-meter):** each artifact of the cycle (and each task) is **measured** with real tokens from the transcript (`agent-kits/shared/usage-meter.py`); the `generacion:` block in its frontmatter feeds the **process cost** section of `/roadmap-status --metrics`, and `/retro` uses it to calibrate the **tokens→hour ratio** used by the evaluator and by the meter itself. Dates = context · tokens = measurement · hours = derived.

```mermaid
flowchart TD
    M["usage-meter.py<br/>start/close per artifact and task<br/>(real tokens from the transcript)"] -->|generacion: block| R
    R[("docs/roadmap/*/<br/>spec · evaluation · plan · tasks")] --> S["/roadmap-status<br/>HTML + md dashboard"]
    R --> T["/pm-backlog<br/>prioritizes the portfolio<br/>BACKLOG.md"]
    R --> U["/roadmap-status --metrics<br/>actual vs estimated<br/>+ process cost<br/>metrics.md"]
    S --> V["/roadmap-brief<br/>one-pager PDF<br/>for management"]
    T --> V
    U --> V
    J[("Jira<br/>issues + worklogs")] --> W["/roadmap-live<br/>real-time status"]
    U --> X["/retro per initiative<br/>causes of deviation<br/>+ measured tokens/hour ratio"]
    R --> DR["/spec-drift<br/>spec↔code drift<br/>current ✓ · drifted ✗ · not verifiable<br/>→ DRIFT.md"]
    DR -.->|"drift → /pm-cycle"| R
    X --> Y[("CALIBRATION.md")]
    Y -->|calibrates estimates<br/>and tokens→hour ratio| Z["evaluator"]
    Y -.->|ratio| M
```

## 6b · Live visibility (deterministic hooks + opt-in status line)

> While `implementer`/subagents work, the user sees progress without anyone writing it up:
> everything comes from `progress-report.py` over the **canonical ledger** (`tasks.md`). Hooks
> **inform, they never decide** (always exit 0). Details: [`observability.md`](observability.md).
> **Session journal** (memory-health + memory-retrieval F4 + **session-end-durable-capture**): on every
> turn, `UserPromptSubmit` extracts the decisions and pending items from the user's text in memory and
> only that minimal state (with the counter and activity mark, **never the text**; auditoria-astra T-13)
> reaches an unversioned log (`.claude/session-prompts-<session_id>.log`, `<private>` opt-out, obvious
> secrets redacted — that log is also the session's **checkpoint**, and the confirmed entry removes what
> it integrated). Claude registers `SessionEnd` with a 5 s timeout
> in exec form; Codex registers it with 3 s and a shell command. That includes startup;
> registration does not guarantee a completed closure. OpenCode captures on
> `session.execution`, within its adapter budget, rather than as SessionEnd teardown.
> The launcher invokes `journal-capture.py` to write only an **atomic envelope** (≤ 64 KiB, no
> git/AI/network, CA-01) into a local **outbox** (`agent-kits/shared/outbox.py`). **Materialization**
> runs afterwards, recoverably: `SessionStart` calls `journal.py replay --budget-ms 300 --max 3` (drains
> the outbox reusing git/capture state/opt-in AI, never blocks startup) and `journal.py recover` (a session
> with a log but no envelope and no live session past the configured window is materialized as
> `recuperado_sin_cierre`, CA-07) — or `journal.py replay/recover` on demand. Before publishing, capture writes the envelope ahead
> to `.claude/session-prompts-pendiente-<event_id>.json` (no fsync, unversioned) and deletes it once published: if the
> launcher kills the process (0.8 s in Claude Code, 2.2 s in Codex) or I/O fails or stalls (the 5 s deadline of
> `journal-io.py`, unchanged), the pending file survives and the next startup's `replay` returns it to the queue,
> within its budget, and says so in the `Journal` line (only the count). If the envelope was already queued it is
> deleted silently; an invalid pending file is quarantined (`.invalido`) with its relative path in the notice. A pending
> file younger than 5 s is left alone: it may belong to a close that is still publishing (`/clear`, another session); the next start decides. Only then is the
> deterministic entry written under `docs/knowledge/journal/` (idempotent by `session_id`, atomic); on
> startup/resume, `SessionStart` re-injects it compacted. AI summary is **opt-in** (`sesion.resumen`) and
> always degrades. `/doctor` diagnoses the queue (`journal.py status`: pending, orphans, dead-letter with
> a named remedy, «Hook cancelled» triage). Whatever repeats across ≥ 2 sessions is proposed by
> `journal.py candidatas` as read-only evidence; `/retro` explicitly proposes through the service.

```mermaid
flowchart LR
    L[("docs/roadmap/*/tasks.md<br/>canonical ledger")] -->|Write/Edit| H1["PostToolUse hook<br/>progress-line.sh"]
    H1 -->|"systemMessage (debounced)"| U(["👀 user<br/>📋 slug · T-04/12 (33%) · fase 2/4 · en curso T-05"])
    SA["subagent finishes"] --> H2["SubagentStop hook<br/>subagent-progress.sh → subagent-progress.py (one Python)"]
    H2 -->|"systemMessage: active initiatives (own debounce)"| U
    OC["OpenCode V2: session.context"] --> H3
    OCP["OpenCode V2: session.prompt"] --> H5
    OCI["OpenCode V2: session.execution<br/>succeeded · failed · interrupted"] --> H4
    SS["session: startup · resume · compact"] --> H3["SessionStart hook<br/>session-context.sh"]
    H3 -->|"additionalContext: catalog header in Claude Code<br/>full index in Codex and OpenCode (≤ 45 lines, hash-cached)<br/>+ resume ≤ 15 lines (in-progress task)<br/>+ journal ≤ 25 lines (startup · resume only)"| C(["🧠 session context"])
    UP["user turn"] --> H5["UserPromptSubmit hook<br/>user-prompt-capture.sh (timeout 5)"]
    H5 -->|"journal-prompt.py, lightweight capture (no stdout, exit 0; private opt-out; extracted data only, no text)"| LOG[(".claude/session-prompts-sid.log<br/>unversioned · 0600 · 30-day purge<br/>= session checkpoint")]
    SE["Claude: closure / clear<br/>Codex: main thread ends"] --> H4["shared capture<br/>Claude: registration 5 s · Codex: registration 3 s<br/>OpenCode: adapter 20 s"]
    H4 -->|"journal-capture.py<br/>(atomic envelope ≤ 64 KiB, no materializer/git/AI/network)"| OB[(".claude/journal/outbox/<br/>event_id.json")]
    H4 -.->|"write-ahead: survives a killed process or failed I/O"| PEND[(".claude/session-prompts-pendiente-<br/>event_id.json")]
    PEND -->|"journal.py replay: back to the queue<br/>+ notice in the Journal line"| OB
    OB -->|"journal.py replay --budget-ms 300 --max 3<br/>(claim → materialize with git/log/opt-in AI → done/dead-letter)"| H3
    LOG -->|"journal.py recover<br/>(no envelope, no live session, window → recuperado_sin_cierre)"| H3
    H3 -->|"journal.py write (idempotent by session_id, atomic)"| J[("docs/knowledge/journal/<br/>YYYY-MM-DD-slug.md")]
    J -->|"progress-report.py resume --history-only<br/>(ledger selection, no recovery)"| H3
    OB -.->|"journal.py status<br/>(pending · orphans · dead-letter)"| DOC["/doctor<br/>Journal section"]
    FM[("frontmatters<br/>commands · skills · agents")] --> SI["skill-index.py<br/>(dev.json sesion.indice)"]
    SI --> H3
    L --> P["progress-report.py<br/>line · active · session · --json"]
    P --> H1 & H2 & H3
    P -.->|"active --json"| SL["statusline/roadmap-statusline.sh<br/>(opt-in in /setup 5-bis)"]
    SL -.->|"[Opus] $0.01 ctx 8% · 📋 slug T-04/12 33%"| U
```

### Tool capture for Live agents (opt-in, panel-redesign F3)

> One event per finished tool, in the background: the `agent-activity` `PostToolUse`/`PostToolUseFailure`
> hooks are `async` in Claude Code and Codex, and the OpenCode adapter does not wait for the child. Without
> `sesion.actividad: true` the Node launcher exits before starting Python; the store checks again. The hook
> never retries: an event that is not written is lost (the page says so). Details:
> [`observability.md`](observability.md) ("Live agents") and [`INTEROP.md`](INTEROP.md) §4.

```mermaid
flowchart LR
    T["tool finished"] --> CC["Claude: PostToolUse · PostToolUseFailure<br/>(async, timeout 5)"]
    T --> CX["Codex: PostToolUse (async)<br/>no subagent, no duration"]
    T --> OC["OpenCode: tool.execute.after<br/>tool-activity binding, no await"]
    CC & CX & OC --> L["hooks/run-hook.mjs agent-activity"]
    L -->|"no sesion.actividad: true<br/>(dev.json ≤ 64 KiB)"| X(["exits 0<br/>no Python"])
    L -->|"opt-in"| S["agent-activity-store.py<br/>capture → record"]
    S -->|"allowlisted, redacted summary<br/>T-XX only from usage-meter.py start/close<br/>CAS, no retry<br/>appended to events.tail (the ring is not re-read)"| E[(".claude/agent-activity/events.json<br/>runs · windows · events<br/>500 / 256 KiB / 24 h")]
    E -->|"history() without lock"| A["panel_data.py → serve_panel.py<br/>api/actividad-runs<br/>api/actividad-run-key16 (≤ 64 KiB)"]
    A --> P(["agentes.html: runs + timeline<br/>index.html: recent activity"])
```

## 6c · Deterministic `implementer` and `architect` guardrails (agent scope)

> Distributed guards use a global dispatcher before tool execution, matching exact owned
> native IDs from the generated map. `native-guardrail.py` normalizes mutations and applies
> `guardrail-check.py`; similar names do not give unknown roles restrictions.
> Claude ignores hook frontmatter in plugin agents; local copies retain their wrapper.
> The map does not prove prompt origin or an effective sandbox. ADR-023 and CONVENTIONS
> rule 8; opt-out in `.claude/dev.json`.
> The launcher validates one bounded structured response. Without a valid
> evaluation it **fails closed for the protected role** (it denies `implementer` and
> `architect`) and, for any other identity, warns through the native channel and
> retains normal permissions (ADR-023). Complete denials survive later failures.

```mermaid
flowchart LR
    T["owned implementer/architect attempt a mutation<br/>Claude · Codex · OpenCode"] --> W["pre-tool dispatcher<br/>native-guardrail.py + ID map"]
    W -->|"no Python / timeout without decision / input > 64 KiB<br/>missing or invalid response / evaluator error"| M(["protected role: ❌ deny (fails closed)<br/>other identity: native warning<br/>+ exit 0 and normal permissions"])
    W --> G["guardrail-check.py pre-tool<br/>(dev.json → guardrails)"]
    G -->|"implementer: roadmap ≠ tasks.md<br/>both: docs/security-scan/**"| D(["❌ deny + reason:<br/>«only tasks.md; planner changes the plan»"])
    G -->|"HEAD on main/master<br/>+ write outside the ledger"| D2(["❌ deny: «work on feature/<slug>»"])
    G -->|"git push --force · branch -D<br/>checkout main from a feature<br/>rm -rf / ~ .git<br/>commit without verify / core.hooksPath override"| D3(["❌ deny + how to proceed"])
    G -->|"architect: outside design.md<br/>or the design link in spec/plan"| DA(["❌ deny: preserve design scope"])
    G -->|"both producers: direct Write/Edit<br/>docs/knowledge/**"| DM(["❌ deny: use the memory service<br/>preserve legacy bytes"])
    G -->|"everything else"| A(["✅ no deny, exit 0<br/>(normal permission flow)"])
    D & D2 & D3 & DM & DA -.->|"read the reason, switch file/branch"| T
```

The `git` rule protects exact owned `implementer` and `architect` IDs.
It consumes option values, including unique long-option prefixes, and respects
`--` before paths; messages are not flags. A later `--verify` or
`--no-no-verify` restores verification, and `--amend` alone passes
this check. An explicit `core.hooksPath` override requires review; changing
the path does not always disable hooks.

The grammar recognizes literal assignments and wrappers `env -i` or
`--ignore-environment`; `-u NAME`, `-uNAME` or `--unset=NAME`; `-C DIR` or
`--chdir=DIR`; `command -p`; `exec -a NAME`, `-c` or `-l`. It parses Git
options `-c` and `--config-env` against an ALLOWLIST (`user.name`, `user.email`,
`core.quotepath`, `commit.gpgsign` (only set to true), `init.defaultBranch`, `color.*`, `advice.*`;
any other key is denied), classifies `git config` as read or write (it only
writes allowlisted keys, never with `--file`/`--blob`, and never renames or
removes sections) and denies `GIT_*`, `HOME` and `XDG_CONFIG_HOME` variables
when the command runs git (in the same segment or exported earlier). Executable basename matching ignores case and
handles Windows names ending in `.exe`.

The guardrail stops the mistakes of an honest agent; it is not a sandbox. A heredoc body
is always analyzed as commands (except the two exact `git commit` message forms)
and `timeout`, `nice`, `stdbuf`, `time`, `setsid`, `sudo`, `flock`, `env -S` and `xargs`
are unwrapped by a single implementation (also with a detached option value, e.g.
`timeout --kill-after 5 30`; an unknown wrapper option in a command with `git` is
denied, and `xargs … git restore|checkout|reset|clean|rm` is always denied). The exact
`git commit` form only holds when it starts a real statement (not after a comment)
and no body line starts with the delimiter. Deliberate indirections (variables as the program, code piped to
an interpreter, `find -exec`), scripts the agent writes itself and hand-edited
configuration files stay out of scope by the user's decision (ADR-023, ADR-007).
When it cannot decide (deadline, input over 64 KiB, error), the launcher denies
for `implementer` and `architect` and keeps `continue` for every other role.

Each command retains its own decision, including across lines. Quoting,
comments and escaped line continuations keep flags separate from text.
Wrappers accept supported short option clusters and attached values,
such as `exec -cl` and `env -C.`.

Existing shell `-c` and `eval` recursion stops at depth 3. It does not expand
variables, resolve aliases, open scripts or inspect external Git configuration.
The dispatcher recognizes the PowerShell tool, but PowerShell assignments
and scripts fall outside the literal grammar. This is not a sandbox; setting
`{"guardrails": {"git": false}}` in `.claude/dev.json` disables the rule.

## 6d · Project specialization — personas and own pieces

> The plugin knows **how** to work but not **where**. The project teaches it in two ways:
> **personas** (`.claude/personas/<type>.md`), which `task-brief.py` injects into the brief of
> tasks carrying `- **Tipo**:`, and **own pieces** written by hand in each runtime's native folders,
> which `project-pieces.py` discovers and `/work-context` selects. Specialization **reads**
> `docs/knowledge/` and **never writes** to it. The former *specialize* (generating and adopting
> pieces) was cancelled on 2026-10-27. Detail: [`SPECIALIZATION.md`](SPECIALIZATION.md) ·
> [`PROJECT-EXTENSIONS.md`](PROJECT-EXTENSIONS.md).

```mermaid
flowchart LR
  subgraph MEM["🧠 Memory — what the project knows"]
    K["docs/knowledge/<br/>ADR · gotchas · lessons · approved"]
  end
  subgraph ESP["🧬 Specialization — how it behaves here"]
    PE[".claude/personas/&lt;type&gt;.md<br/>(cascade: project → catalog → none)"]
    PZ["own pieces per runtime<br/>skills · agents · commands · MCP"]
    REG[".claude/pieces.json<br/>optional registry, read-only"]
    INV["project-pieces.py · /work-context"]
  end
  subgraph CIC["⚙️ Cycle — what gets built"]
    T["tasks.md<br/>canonical ledger"]
  end
  PZ --> INV
  REG -.->|"ownership by hash"| INV
  INV -->|"references in the brief"| T
  PE -->|"task-brief.py injects persona"| T
  K -.->|"knowledge-find.py: hints"| T
  T -.->|"/retro: propose service → Curator"| K
```

## 7 · Configuration (one pass with `/setup`)

```mermaid
flowchart LR
    A["/setup"] --> B[".claude/rates.json<br/>rate · tokens · workday · ratios<br/>read by evaluator, planner and jira-sync"]
    A --> C[".claude/confluence.json<br/>opt-in + destination"]
    A --> D[".claude/jira.json<br/>opt-in + workday policy"]
    A --> G[".claude/dev.json<br/>tdd · worktree · subagents · statusline<br/>revision.lenteSeguridad/lenteRendimiento ·<br/>tests.coberturaMinima<br/>(+ constitution decision)"]
    A -.->|"opt-in 5-bis"| SL[".claude/settings.json<br/>statusLine → roadmap-statusline.sh<br/>(absolute path)"]
    A --> H["docs/CONSTITUTION.md<br/>permanent principles (opt-in)<br/>read by ALL agents;<br/>lens A enforces them"]
    C -.->|state| E[".claude/confluence-state.json"]
    D -.->|state| F[".claude/jira-state.json<br/>mapping · logged/day · bank"]
```

> **Checking the installation:** `/doctor` reads all of this (plus hooks, status line and work state) without
> writing anything and gives a ✅/⚠️/❌ verdict per line with the fix next to it. It is the first stop when a hook
> "does not fire" or a skill does not activate; `/setup` offers it when `.claude/` already has config.

```mermaid
flowchart LR
    Checks[Canonical doctor rows] --> Report[Complete tables and counts]
    Checks --> Priority[Errors before warnings with a remedy]
    Priority --> Actions[Up to three actions with block and row]
    Actions --> Output[The same selection in JSON and Markdown]
    Report --> Output
```

Actions do not execute remedies. Informational rows remain in the report and
do not produce recommendations. Enabled optional capabilities may check their
backend within the network budget; the report alone does not prove hook
execution or global health.

The `/plugin-catalog` catalog follows a separate read-only flow:

```mermaid
flowchart LR
    Claude[Claude registry] --> Panel[Inventory by runtime and event]
    Codex[Codex registry] --> Panel
    Catalog[OpenCode adapter JSON catalog] --> Adapter[OpenCode registration and supervision]
    Catalog --> Panel
    Roles[Central role map] --> Panel
    Doctor[Explicit doctor with --panel-json] --> Projection[Portable report with date and scope]
    Projection -->|explicit selection| Panel
    Panel --> View[JSON with sources and limits]
    Panel -->|--export| Exported["Static file:// copy with the pages that have data"]
    Portfolio["roadmap-dashboard: portfolio data"] --> Panel
    Status["/roadmap-status"] -->|"dashboard.md and export to docs/roadmap/panel"| Exported
    Panel -->|explicit --serve| Server[Loopback server with private access]
    Ledger[Canonical tasks.md ledger] --> Reader[Bounded local-read]
    Reader --> Summary[progress-report over supplied text]
    Summary --> Redactor[Canonical redactor and public fields]
    Redactor --> Server
    Server --> Progress[Progress view with read date]
    Action[Explicit Search Show Relations] --> Query[knowledge-view local query]
    Corpus[Canonical legacy and approved] --> Snapshot[Bounded snapshot and local approved validation]
    Snapshot --> Query
    Query -->|parser ranking relations and redaction| Server
    Server --> Memory[View with state version evidence and source]
    Server -->|ledger-view, read-only| Plan[Home · Initiatives · Plan with kanban and charts]
    Server -->|--review-panel: summary| Summary2[Review state per initiative]
    Server -->|POST api/review-open, requested-review gate| Owner[plan-review: local receipts]
```

One command, two modes. The served panel has seven pages (Home, Initiatives, Plan, Live agents, Memory,
Catalogue, Diagnostics) with live scripts under a nonce CSP. The exported one is static and network-free, and carries
only Home, Initiatives, Plan and Memory, when they have data; the catalogue, with `--with-catalog`. `roadmap-dashboard` computes the portfolio data and no
longer generates HTML; `/roadmap-status` delegates presentation to the panel
(`docs/en/PLUGIN-PANEL.md`).

Home, Initiatives and Plan project the portfolio and the ledger (`ledger-view.py`) read-only. With
`--review-panel`, the panel summarises the review state of each plan (`plan-review.py summary`) and can
open a review from the Plan page (`api/review-open`, always with the `requested-review` gate): it is
the panel's only write, onto the receipts in `.claude/plan-review/`. The browser never opens
`plan-ok` (that belongs to `/dev-cycle`).

The panel executes neither doctor nor hooks. Source presence and declared budgets
do not prove loading or execution; OpenCode's terminal stream has its own contract
and does not inherit Codex's teardown timeout.

Details on each file: rule 9 of [`CONVENTIONS.md`](CONVENTIONS.md). Atlassian connector
behaviors: [`atlassian-connector-notes.md`](atlassian-connector-notes.md).

> **Note (Confluence):** if this page is published to Confluence via `confluence-publish`, the
> Mermaid diagrams only render if the space has a Mermaid app/macro installed; otherwise
> the diagram's source code will be shown. On GitHub and in compatible editors they always render.

> **Maintenance:** when adding or changing an agent, command or skill, update the corresponding
> diagram in this document (see the checklist in `CONVENTIONS.md`).


## Memory reconstruction by generations

Graph queries link episode UUIDs or Entity membership to confirmed current sources.
Extracted text remains derivative content without authority.

```mermaid
flowchart LR
    H[Facts and entities] --> U[Episode UUID or membership]
    U --> V[Confirmed scope, version and content]
    V --> D[Derivative result with current source]
```

The coordinator retains snapshots and receipts, verifies corpus and history, and switches
publication last. Interruption preserves the prior group; the bounded compatible-server
check passed. Native workflows and global acceptance remain pending.

```mermaid
flowchart LR
    S[Validate snapshot] --> B[Build isolated group]
    B --> V[Confirm corpus and history]
    V --> P[Publish active generation]
    P --> A[Retain previous group]
    B --> R[Resume from owned receipts]
    R --> B
```

## Reading native Codex plugin state

The shared reader queries state and returns sanitized JSON. Its 6,000 ms
deadline (`CUSTOM_AGENTS_CODEX_QUERY_TIMEOUT_MS` raises it, from 1,000 to
60,000) runs from the moment the worker is ready and is clipped to the outer
cap (limit + 3 s, minimum 7 s) minus a 2 s cleanup reserve: with a slow worker
the query expires earlier instead of receiving the SIGKILL mid-cleanup. The helper `/doctor` launches (10 s cap) discounts its own startup: outer cap = 8 s − startup (minimum 3 s) and limit = that cap − 3 s. Output
received after the deadline is discarded and returns `unknown` with
`cli-timeout`; on Windows the CLI tree is killed with the root alive
(`taskkill /T`, without waiting for the fallback sweep) and only processes born after the launch count; with the root already dead, the identity sweep runs outside the worker's job
(`cmd /c start /b`) and outlives its exit. This read
leaves project configuration unchanged.

OpenCode 2.0.12 on the current candidate has confirmed loading, context,
write/post-tool handling, capture/replay across two loops and opt-in
execution-end activity with a controlled local provider. Observed activity
does not prove liveness or every agent; native role guards and human UI
approval still require their specific acceptance checks.


Both producer memory guards deny direct writing tools under `docs/knowledge/`, including legacy ADR/index, approved entries and candidates. New knowledge uses `knowledge-curation.py`; journal/index persistence remains with its services. Explicit opt-out and agents outside the owned map retain their behavior. [Native evidence and limits](../roadmap/2026-10-07-catalog-capabilities/testing/native-memory-guard90-status.md).


Opt-in OpenCode activity receives execution start through its own binding; SessionEnd capture keeps end/idle only. A native held-provider probe observes start with an intact prompt and no premature envelopes, followed by execution end. Recent signals prove neither liveness nor complete collection. [Evidence](../roadmap/2026-10-07-catalog-capabilities/testing/native-activity103-status.md).

```mermaid
flowchart LR
  Start["OpenCode: session.execution.started"] --> Activity["ActivityObserved: opt-in metadata"]
  End["OpenCode: execution end / idle"] --> Activity
  End --> Capture["SessionEnd: canonical capture"]
  Activity --> Store["Shared activity owner / recent signal"]
  Store --> Panel["Panel: observed time and scope"]
```


The hook inventory validates distinct exact event vocabularies: ActivityObserved includes execution.started; SessionEnd does not. The reviewed local owner retains dependency closure and network mutation checks. [Evidence](../roadmap/2026-10-07-catalog-capabilities/testing/activity-catalog-closure114-status.md).


## Project categories and templates

[Workflows W-28 to W-30](guides/knowledge-categories.md) cover human, agent and
mixed categories. `knowledge-category-template` prepares the project template
and contract; `/knowledge-category-check` checks originals without editing them.
An explicit proposal uses `knowledge-curation.py` to create pending candidates.

```mermaid
flowchart LR
  Purpose --> Template[Project template and contract]
  Template --> Original[Document in the configured inbox]
  Original --> Check[knowledge-category-check]
  Check -->|explicit proposal| Pending[Pending candidate]
  Pending --> Curator[knowledge-curator]
  Curator --> Approved[Approved knowledge]
  Approved -->|authorized publication| Backend[Project external service]
```

Review preserves declared origin. This declaration does not authenticate a person
or grant permissions. Each category selects destinations through existing routing.

## Lite profile

Resolve the effective profile before dispatch. Lite is a preset of
`subagentes` (`subagentes: true`, no parallelism): it loads the core, the references
whose conditions remain active and the preset in `phase3-subagents.md`. Each task is dispatched sequentially to the native `implementer`, whose
guardrail does not apply to the main thread. Each reviewer retains a separate fresh context.

```mermaid
flowchart LR
  Config[dev.json perfil lite] --> Resolver[execution-profile.py]
  Resolver --> Brief[Complete brief up to 6000]
  Resolver --> Writer[Required writer]
  Brief --> Implement[Native implementer in sequence]
  Implement --> A[Fresh reviewer A]
  A --> B[Fresh reviewer B and sequential conditional lenses]
  B --> QA[qa-gate and coverage]
  QA --> KG[Knowledge Gate]
  Brief -->|does not fit| Adjust[No dispatch: split task]
```
