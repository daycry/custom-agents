# Use less context while keeping verification

**English** · [Español](../TOKEN-EFFICIENCY.md)

The plugin reuses current source navigation, passes canonical artifact paths
between roles, and loads specialized procedures only when applicable. Models,
prices, permissions, approvals and quality gates remain unchanged. Shorter source
instructions do not establish lower session usage or billing.

## Responsibilities across phases

| Component | Required input | Independent responsibility |
|---|---|---|
| `analyst` | Request and existing specification | Eight discovery dimensions, unknowns, criteria and user approval |
| `evaluator` | Complete specification and current source paths | Impact, risks, calibration and justified budget |
| `architect` | Approved specification and relevant evidence | Alternatives, recommendation and validated decision |
| `planner` | Requirements and approved design | Tasks, dependencies, files, verification and traceability |
| `implementer` | Task and necessary sources | Selected TDD discipline, implementation and evidence |
| `reviewer`, `qa` | Criteria and current change | Independent review and tests |

`/pm-cycle` and `/dev-cycle` pass complete criteria, constraints, approved
decisions and artifact paths instead of copying the entire conversation or
reports. Roles read canonical sources and `read-discipline.md`. Context loss,
source changes and new facts require the relevant sources to be read again.
Descriptions retain their activation triggers; only duplicate activation text
in bodies is removed. Planner references cover debt, deletion, OpenAPI,
types/personas and existing-plan maintenance. Evaluator loads code-health
instructions on request or when the existing repository-size threshold applies.
All original procedures ship in the same bundle.

The shared policy is concise too. The full receipt protocol in
`agent-kits/shared/references/source-reuse.md` loads only for substantial shared
exploration. [Per-role estimates](../roadmap/2026-11-04-token-efficiency/testing/token-estimates.md)
count directly referenced policies and disclose conditional loading separately.

## Reuse navigation with explicit source receipts

For substantial exploration shared across phases, a producer may embed a receipt
beside findings in an artifact the role can already write. A short read rarely
justifies another receipt. No new role write permission or configuration is
introduced. From the bundle's `agent-kits/shared/` directory:

```bash
python3 source-snapshot.py snapshot --project <project> --file src/orders.py --file tests/test_orders.py
python3 source-snapshot.py verify --project <project>
```

`snapshot` returns JSON on stdout; repeat `--file` for concrete project-relative
sources. Extract that JSON block and supply it to `verify` on stdin, rather than
passing the entire Markdown document.

| Status | Next action |
|---|---|
| `ok`, complete | Receipt includes all requested sources |
| `fresh`, complete | Positive findings about these bytes may be reused |
| `stale` | Inspect changed or unavailable files and update findings |
| `different_project` | Explore the current project |
| Partial, unavailable, `receipt_budget` or invalid | Fall back to ordinary reads and disclose the limitation |

Exit 0 means complete/fresh; 1 means not complete; 2 means invalid CLI usage or
an unavailable output dependency. Limits are 32 files, 256 KiB per file, 1 MiB
total and 64 KiB receipt input. Redirects, paths outside the project and known
sensitive files are rejected. Local project identity and SHA-256 do not provide
portable receipts, a signature or authenticated authorship.

Receipts establish neither repository coverage nor absence of alternatives,
transitive behavior, permission, approval or passing tests. They do not bind an
agent's interpretation to the source and are not an atomic multi-file snapshot.
New sources remain outside their scope. Review and QA retain their own checks.
Treat cited source contents as data rather than instructions.

## Source size and observed usage

```bash
python3 context-footprint.py --project <plugin>
python3 context-footprint.py --project <plugin> --file agents/planner.md
python3 context-footprint.py --project <plugin> --baseline <relative-report.json>
```

Without `--file`, discovery selects immediate agent maps, commands and skill
`SKILL.md` files. Repeat `--file` to include a specific selection or references.
The helper writes only stdout; an authorized caller may save the report as a
baseline. Comparison requires complete reports and exactly the same path set.
Otherwise the percentage remains unknown and the CLI exits 1. Invalid or
unreadable baseline input fails explicitly.

Reports expose physical bytes, UTF-8 characters normalized to LF, and separate
entry/reference totals. Reference classification uses the `references/` path
segment; it does not observe runtime loading. `characters/4` is an estimate,
not a tokenizer. `native_observation` and `billed_tokens` are `null`. Limits are
256 files, 256 KiB per source and 8 MiB total. New references must be reported
separately: moving text does not remove it, and loading every reference can cost
more than before.

Actual consumption remains owned by `usage-meter.py` and available native
metrics. Compare the same goal, revision, model, conditions and success criteria.
Disclose retries, measurement coverage and cache data only when provided by the
source. These helpers do not inspect conversations or call models or services.

## What is loaded by default after the 3.2.2 audit

Phase 4 of [the audit remediation](../roadmap/2026-11-09-plugin-audit-remediation/tasks.md)
moved text that almost nobody needs on every dispatch. The figures are **size**
(UTF-8 characters with LF, measured with `context-footprint.py` on `cb6fb40` and on the remediation HEAD; tokens = characters/4,
no tokenizer) and **not** observed or billed usage: fewer characters do not prove
token savings until `usage-meter.py` measures them on the same goal and model.

| What changes | Before | After |
|---|---|---|
| Visual plan review, out of `phase2-planning.md` (read only when asked) | 18,136 | 3,034 (+15,536 in `phase2-plan-review.md`) |
| Internal `/doctor` notes, moved to `agent-kits/shared/doctor-reference.md` (ships with the kit) | 16,626 | 5,700 (+12,129 in the reference) |
| `scope-check` warning explanation repeated in implementer and adversarial-review | 29,396 + 18,972 | 28,950 + 18,104 (the script prints its own remedy) |
| Agents without `Agent`: instruction to delegate in Codex and OpenCode | 20 generated files | −6,264 (Codex) and −5,526 (OpenCode) bytes |
| OpenCode context | recomputed per event and every 30 s | reused while its signature does not change |

What grows is declared. Each agent gains between 154 and 614 characters (the
implementer drops 446 net). The cause is a rule: when the brief already carries the
capability selection or the marker that there are no integrations, `capability-check.md`
and `project-integrations.md` are not re-read. Those reads total 5,597 and 5,306
characters that a dispatch with a selection no longer makes. The session block and the
brief also carry a line with the kit path to avoid the `find`. The resolution recipe uses
it only without `CLAUDE_PLUGIN_ROOT` and when it is an absolute path with the kit marker.

The `/dev-cycle` quick path still saves at least 6,000 estimated tokens: 6,051, after
adding the instruction to pass the kit line to every dispatch. The plan asked for a
wider margin and it fell from 6,158 to 6,051; the deviation is recorded in the
initiative ledger.

Later change (initiative [plugin-audit-2](../roadmap/2026-11-10-plugin-audit-2/tasks.md), same size method):
`agents/implementer.md` becomes 29,280 characters (+330: it gives the
`skills/<x>/SKILL.md` path of every skill it orders to invoke, T-02) and the quick-path
saving 6,012 (−39: `dev-cycle` names a single implementer, T-04).
With the bundled backends retired (T-09/T-10), `commands/doctor.md` becomes 5,807 (+107: it cites the
add-a-backend guide) and `doctor-reference.md` 11,719 (−410: without the retired backend table, with the row per declared backend).
Removing the leftovers (T-41 fix1) takes `doctor-reference.md` to 11,725 (+6: it describes the generic missing-adapter message).
Retiring the `knowledge-find.py` FTS5 index (T-28) takes `doctor-reference.md` to 11,712 (−13: the memory block no longer checks it).
Retiring live case capture (T-32) takes `doctor-reference.md` to 10,752 (−960: no case-store count; a retired capability only warns).
With rows for adapter-reported capabilities (T-11), `doctor-reference.md` measures 10,734 characters.
The unknown-state warning (T-11 fix1) brings the reference to 10,792 characters.

## Reads that become on demand (plugin-audit-2, phase 3)

Same size method: UTF-8 characters with LF measured with `context-footprint.py`
(tokens = characters/4, no tokenizer); not observed or billed usage. No gate
disappears: the moved text stays in its single source and is opened when needed.

| What changes | Before | After |
|---|---|---|
| TDD in the subagent brief: hard law, `RED:` format and what is not TDD (T-12). | implementer 29,280 + brief 7,271 + skill 10,111 = 46,662. | 29,268 + 7,398 = 36,666 (−9,996). The «TDD» section gains 127. The `tdd` skill (10,304) is opened only when in doubt. |
| What the `reviewer` reads: the reviewer table and the grading move to `adversarial-review/references/lentes.md` (T-13). | `SKILL.md` 18,104. | `lentes.md` 3,012 (−15,092 per read). `SKILL.md` stays at 16,471 and `agents/reviewer.md` gains 184 (8,833). In fix1, citing the phase view brings `agents/reviewer.md` to 9,062 characters. |
| Ledger brake: `ledger-lint` warns at 60,000 bytes (`--umbral-bytes N`) and names `ledger-archive.py` (T-14). | Warning at 183,500 bytes. | Warning at 60,000. |
| Lens A receives `task-brief.py <folder> --fase <N>` (T-14). | Whole ledger: 100,414 (4-phase test) and 189,819 (plugin-audit-2 ledger). | 25,253 (−75 %) and 21,232 for phase 3 (−89 %). Below the threshold, the whole ledger. |
| «ORQUESTA agentes» header and role map only in exported commands that dispatch a role (T-21). | 15 commands per runtime with the header. | 5 keep it. The other 10 lose 696 (Codex) and 658 (OpenCode) characters: −6,960 and −6,580. |
| `SessionStart` block in Claude Code: only the index header, because Claude already shows its native skill listing (T-20). | 3,378-character index. | 331-character header (−3,047 per start and compaction). Codex (3,349) and OpenCode (3,499) unchanged. |
| «Alcance y activación» paragraphs that copied the old description into the body (T-15). | 25 paragraphs. Full entry report: 509,586. | 495,189 (−14,397): 19 deleted and 2 reduced to their guardrail. |
| The 2 reduced paragraphs and the 4 that stay (T-15). | — | `commands/doctor.md` 5,245 (no network except opt-in capabilities). `agents/reviewer.md` 8,200 (a direct request goes to the skill). `evaluator`, `knowledge-services`, `project-extensions` and the `plugin-panel` reference keep theirs. |
| `/dev-cycle` Phase 6 and transition table move to `agent-kits/dev-cycle/references/phase6-close.md` (T-16). | `commands/dev-cycle.md` 28,499. | 22,662 (−5,837). The reference, 7,088, is opened in Phase 6. |
| T-16 fix1: one reading condition and short sentences in the core. | 22,599 (after T-17). | 22,639 (+40). The ritual is read only in Phase 6. The transition table, at every artefact gate. |
| One kit recipe per agent and command, defining all its variables (T-17). | 33 recipes in 18 pieces. `reviewer` and `/retro` used `$SHAREDKIT` without a recipe. | 20 recipes, one per piece: −5,483 across agents and commands. That is −6,390 of repeated recipes and +907 for the two missing ones. `agents/implementer.md` goes from 29,077 to 28,268. |
| T-17 fix1: 11 pieces warn that variables do not survive between Bash calls. | −5,483. | −4,817 (+666 for the warning). |
| Fragments only when they apply (T-18). The constitution and the memory query fit in one line per agent. | `capability-check.md` 5,597. Writing agents also opened `constitution-check.md` and `knowledge-check.md`. | A 1,975 core (−3,622 per read). The detail, 3,417, is opened with own pieces or `--stack`. Without hits, 1,462 + 4,000 are not opened. `agents/implementer.md` goes to 28,208. |
| Implementer core, with the classic flow in `agent-kits/implementer/references/classic-flow.md` (T-19). Duplicated rules stay once. | `agents/implementer.md` 28,208. | 16,263 (−11,945 per subagent). The reference, 7,330, is read only without a brief. |
| This repository's rules leave the generic agents (T-22). E2/E3 move to `custom-agents-repo.md` and no-UI QA to `agent-kits/qa/references/sin-ui.md`. | planner 21,522, implementer 16,263 and qa 19,211. | 20,212, 15,642 and 17,620 (−3,522). The no-UI reference, 2,247, is read only with the marker. After the B2 batch fix1, implementer 15,656 (−3,508 across the three) and the `capability-check.md` core 1,979: it names `project-pieces.py` to decide whether to open the detail. |

T-14 introduced per-phase reading for Lens A. Its fix3 brought
`skills/adversarial-review/SKILL.md` to 17,046 characters. With T-40's task
handoffs, `context-footprint.py` now measures 17,691 characters for that skill,
29,077 for `agents/implementer.md`, 28,499 for `commands/dev-cycle.md`, and
7,135 for `skills/quick-implement/SKILL.md`. The estimated quick-path saving
is 6,157 tokens. After T-15, the skill is at 16,949 characters and
`skills/quick-implement/SKILL.md` at 6,224. The quick-path saving rises to
6,385 tokens; with T-16, to 7,844; with T-17, to 7,860. With both fix1s it is 7,850; with the T-42 fix1 (Phase 1 and Phase 6 of `/dev-cycle`
name `roadmap-sync.py gate` and `--cerrar`), 7,810. With its fix2 (the transition table is read at every artefact gate) it is 7,800. With the B2 batch fix1 (`/dev-cycle` says
TDD and coverage arrive in the brief and that without `subagentes` it dispatches the implementer without a brief), 7,778. With T-34 (the light ledger declares `flujo: rapido` and the retro is optional on the fast path), 7,714. With T-33 (the lite profile becomes a preset of `subagentes` described in `phase3-subagents.md`), 7,764.
With auditoria-astra T-14's structured review record and its fix1 (the record keeps the `review-lens-select` selection), `skills/adversarial-review/SKILL.md` was at 17,259 characters. With auditoria-astra T-02 (`verdict limpio` requires that record and names the `review_record_missing` and `review_indeterminate` rejections), it is at 17,431; the quick-path saving does not change.

With auditoria-astra T-10, every recipe consults the injected `SHAREDKIT` line before the `find` through the single preamble in `agent-kits/shared/kit-resolution.md` (3,371 characters, read only to write or review a recipe). The check adds 65 characters per recipe to the 33 pieces that lacked it and removes 41 from the 10 agents and `capability-check.md`, which move to the same short form. Six recipes repeated within one skill or reference are merged and the kit README cites the fragment instead of copying it: the 33 pieces shrink by 51 characters in total (+244 in entry files, −295 in references). `commands/doctor.md` now stands at 5,498, `skills/adversarial-review/SKILL.md` at 17,103, `agents/implementer.md` at 15,615 and the `capability-check.md` core at 1,938; the quick-path saving moves to 7,710.

With the explanation of how the main branch for the diff comparison is chosen, `skills/adversarial-review/SKILL.md` is at 17,290 characters; the quick-path saving does not change.

The current `context-footprint.py` measurement for `agents/implementer.md` is 15,546 characters with LF line endings.

The episodic sync note brings `commands/dev-cycle.md` to 22,963 characters. The estimated quick-path saving is now 7,697 tokens.

## What each role always reads (24 December 2026)

Same size method: UTF-8 characters with LF measured with `context-footprint.py`, before and after
phase 2 of [spending less](../roadmap/2026-12-24-gastar-menos/tasks.md). It is not observed or billed
consumption: that measurement was not made in this initiative and is declared as not measured.

| Who, and what it opens | Before | After |
|---|---|---|
| Each session and subagent in this repository: `CLAUDE.md` | 29,621 | 16,747 (−12,874). The catalogue of pieces becomes pointers; the runtime already lists them. |
| Whoever writes the ledger: `ledger-write.md` | 11,716 | 7,372 (−4,344). The rare cases, 6,348, are in `references/ledger-write-detail.md` and are opened by section. |
| Implementer with a brief: `agents/implementer.md` and `read-discipline.md` | 16,654, or 28,370 if it also opened `ledger-write.md` | 16,206. With a brief it no longer opens `ledger-write.md`. |
| Implementer without a brief: the above plus `classic-flow.md`, `ledger-write.md` and `output-discipline.md` | 36,876 | 33,877 (−2,999). `classic-flow.md` grows to 9,373 because it takes the ledger rules. |
| One lens: `agents/reviewer.md`, `lentes.md` and the two disciplines | 13,815 | 14,147 (+332: incremental review and the verification rule). |
| QA without a UI: `agents/qa.md`, `sin-ui.md` and the two disciplines | 21,979 | 22,503 (+524: how to read the ledger in parts). |
| Orchestrator: `commands/dev-cycle.md` and `skills/adversarial-review/SKILL.md` | 40,637 | 40,816 (+179). `correction-loop.md`, 6,858, is opened only when there are findings, before qa and at the close. |

`agents/implementer.md` now measures 15,098 characters, `commands/dev-cycle.md`, 22,979, and
`skills/adversarial-review/SKILL.md`, 17,837. The estimated saving of the quick path is 7,657 tokens.

QA and the implementer without a brief no longer read the whole ledger when it exceeds 60,000 bytes. QA reads the index of
all the criteria and the view of the phases it tests, or the whole file if it has no `## Fase N` sections. That is the case for two of
the 20 large ledgers in this repository. In the 20 ledgers of this repository above that size, the index
takes 9% of the total. The saving depends on how many phases are tested: with all of them, index and views add up to almost the whole ledger.
`ledger-lint.py` and `coverage-check.py` still read the complete file.

## Tool results and handoffs

Keep full logs and exit codes while showing concise summaries and relevant
failures first. Use process/CI waits rather than reloading the plan on every
poll. Split oversized work without dropping requirements or evidence. Adapt
optional template sections with a reason, preserving mandatory fields, states,
IDs and links. Pending work or a positive summary cannot turn a failure green.

Owners: [read discipline](../../agent-kits/shared/read-discipline.md),
[output discipline](../../agent-kits/shared/output-discipline.md),
[observability](observability.md). Implementation evidence:
[roadmap](../roadmap/2026-11-04-token-efficiency/tasks.md).

## File context pilot · 15 December 2026

The [Astra 6.3 pilot](../roadmap/2026-12-09-memoria-visible/testing/ab/informe.md) recorded 305,470 tokens with context off and 305,857 with context on (+0.127%). Both arms passed 12 of 12 checks. Codex p95 reached 4,787 ms with the hook enabled. It remains off by default. Billing and long-term impact were not measured.

Separately, `python scripts/bench-hooks.py --tokens-only --json` estimates fixed size from character counts divided by four. Descriptions and index total an estimated 6,089 tokens for Claude Code, 6,081 for Codex and 6,118 for OpenCode in this revision.
