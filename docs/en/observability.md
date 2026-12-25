# Observability — what this plugin measures and how it coexists with session monitors

**English** · [Español](../observability.md)

The turn and close hooks always save the session, also with `kairos-mem` installed. Duplicates are resolved later, when the journal entry is created or the session is sent to external memory: `custom-agents` asks `kairos-mem` about that session (`kairos-mem status --session-id`, no network) and discards it only if the answer is that it was already captured.
It also discards it if `kairos-mem` has capture turned off where it could capture: it is enabled in the client that ran the session, and the project is a git repository or has `.kairos/project.json` at the root. If the client is not known, the session is kept.
With any other answer, or if it does not reply in time, gives an incomplete answer, is not installed or is an earlier version, the session is kept: a duplicate is better than a loss.
It asks at most once per session and run, only when something is pending and `kairos-mem` is installed. At startup there are 4 s for all the questions, apart from the `replay` budget: each one usually takes one to two seconds, and that is the delay it adds. When less than 2 s remain, the other sessions wait for the next startup and one line says how many there are. They wait at most 3 days after closing: past that, a session with no time left for its question is saved without asking. The log of a waiting session is not purged by age. On demand (`journal.py replay` or `recover`), each question has 5 s and there is no overall limit.
A session started without `kairos-mem` and resumed with it counts as captured: the turns before the resume are discarded with it.

Having `kairos-mem` enabled in the current runtime and profile only changes what is shown: the journal summary is not repeated at startup and `/doctor` says who captures.
Claude Code requires installation and applies user, project and local project settings in that order. Settings managed by the organization are not read.
Codex reads `config.toml` with `tomllib`. OpenCode checks `plugins` and `plugin` in `opencode.json` or `opencode.jsonc` in the project and in `$XDG_CONFIG_HOME/opencode` (default `~/.config/opencode`).
These plugins are declared in `skills/knowledge-services/backends/proveedores-sesion.json`.
The index, ledger, curated knowledge and milestones remain available.

The `SessionStart` launcher retains the `session-context.sh` identity and runs
`session-context.py` without Bash. It imports journal, index, progress and memory
services in the same interpreter, preserves context order and limits, and forces
`--ia no` during replay. Windows still uses the supervisor and process cleanup.
Direct invocation of the previous shell remains available. The timeout is retained
until its measured validation is complete.

Those services load each other, and every load creates an instance with its own
state. `code-memo.py` keeps the compiled code in memory, so each file is compiled
only once per process, and again if it changes. It writes no `.pyc` files.
`SubagentStop` and the ledger hook do the same.

**Without node.** Every plugin hook is launched with `node hooks/run-hook.mjs`: if `node`
is not on the PATH, each hook prints «command not found» (exit 127). Work is not blocked,
but there is no journal, session index, live progress or guards; `/doctor` warns about it
with its fix (install node and restart the session). The rest of the plugin (commands,
agents and the gate scripts) only needs Python.


**Which Python the launcher uses.** `CUSTOM_AGENTS_PYTHON`, when set, is the only
interpreter tried: a path, or a name that is looked up in `PATH`. Otherwise the launcher walks `PATH` (absolute entries only) and accepts a
`python3`/`python` only if it is a regular file. On POSIX it also requires the execute bit;
on Windows, which has none, it skips a venv `python.exe` whose `pyvenv.cfg` `home` (a local
drive path) certainly no longer holds an interpreter (it would exit 103, «No Python at»);
any doubt (an unreadable cfg, a UNC or relative `home`, an error other than «does not
exist», such as the `EACCES` of Microsoft Store aliases) keeps it. One that still fails to
start (missing shebang interpreter, invalid image) is skipped and the next one is tried; a
hook that started and failed is never re-run. On Windows, once `PATH` is exhausted, the
fallback is the interpreter reported by `py.exe -3`. Every attempt shares one absolute
deadline (the child budget): time spent searching and on candidates that fail to start is
discounted and, once it is spent (before the first attempt too), none is launched. With no
valid interpreter the hook warns on
stderr and exits 0.

The pending documentation marker (`.claude/.confluence-pending`) is created
directly by the Node launcher for all three runtimes, without Python or a shell.
It retains the `docs/` filter and excludes `docs/security-scan/` and `docs/confluence/`.
The marker is an empty file; invalid inputs, observed links and write failures
produce a diagnostic without blocking the edit. Existing nonempty files are
preserved with a warning. Direct invocation of the legacy shell wrapper remains
available for compatibility.

Ledger edits use one combined lint/progress hook. It reads and parses each ledger
once and runs one business Python process (plus the Windows supervisor). Lint
reports on every call; identical progress is emitted once under the cooperative
`.claude/.progress-last.lock`, with an atomic `.claude/.progress-last` update.
The separate wrappers remain available. The hook only reads project ledgers and
rejects observed links; if saving debounce state fails, it warns and emits
progress, which may be duplicated.
Emitted messages and the saved progress line pass through the canonical
redactor, including when a ledger title contains a credential.

The memory reader loads its governed detail when the consumer project has
`docs/knowledge/`; that condition covers legacy and approved memory and does not
depend on a remote backend. The journal, code context and plugin estimation
doctrine retain their own rules. Projects without that directory read only the
router; projects with it read both files, so no text saving is claimed for the
latter case.

Two different questions need two different tools:

| Question | Tool | What you get |
|---|---|---|
| **How much did it cost to produce this?** (a spec, a plan, task T-03, the whole initiative) | **This plugin** — `usage-meter.py` (shared kit) | Real tokens measured per artifact/task, € (with `rates.json`), AI-hours derived via a calibrated ratio, a `generacion:` (generation) block in the frontmatter, a **Process cost** section in `/roadmap-status --metrics`, calibration via `/retro`. It is cost **with business meaning**: it is logged to Jira, feeds the budget and calibrates future estimates. |
| **What is the agent doing RIGHT NOW?** (live sessions, tools, subagents, errors) | An **external session monitor** — e.g. [hoangsonww/Claude-Code-Agent-Monitor](https://github.com/hoangsonww/Claude-Code-Agent-Monitor) | Real-time dashboard via Claude Code hooks: per-session activity, agent kanban (Working/Waiting/Completed/Error), per-session token analytics, subagent orchestration DAGs, notifications. It is **operational activity**, with no notion of initiative/task/€. |

They are **complementary, not competitors**: the monitor does not know what an initiative is nor
logs to Jira; the usage-meter does not show you a live dashboard of what the agent is typing.
This plugin does **not reimplement** a session monitor (server + UI + WebSockets is an entire
product); if you want that view, install one alongside.

**`duracion` vs. `duracion_reloj` in the `close` JSON:** `duracion` is billable tokens ÷ the
calibrated ratio (the one dashboards, templates and Jira worklogs use — its semantics never
change); `duracion_reloj` is additive and measures wall-clock time (`fin − inicio`), useful for
spotting long sessions with little real token usage (pauses, reading), but it **never** replaces
`duracion` in any calculation.

**Usage by runtime.** Run `usage-meter.py start --artefacto <key> --runtime codex` and
`close` with the same key from the project root. You can also select `claude` or `opencode`.
`--runtime` takes precedence over `CUSTOM_AGENTS_RUNTIME`. When you omit the
flag, `close` uses the runtime stored in the marker. The environment variable is
the fallback when both are absent. Claude Code is the default.

- Codex reads `token_count` events from `CODEX_HOME/sessions` (default
  `~/.codex/sessions`). At start it saves the inventory of local file names,
  sizes and signatures under `~/.cache/custom-agents/codex-usage-index/`,
  outside the project. Each start prunes that meter's indexes for windows left
  open for more than 30 days or last closed more than 30 days ago. If the
  private cache is unavailable, the meter saves the markers and reports
  partial coverage. Close checks the active thread
  (`CODEX_THREAD_ID`), the measurement dates, and new or changed files, including
  older sessions that grow with an unchanged `mtime`. It counts events for the
  project's `cwd` between start and close. Subsequent closes return cumulative
  totals. The receipt reports partial coverage when historical activity cannot
  be ruled out.
- OpenCode reads the local version 2 SQLite database in read-only mode
  (`$XDG_DATA_HOME/opencode/opencode.db` or `~/.local/share/opencode/opencode.db`).
  It counts completed responses for the project directory within the window.

The output contains aggregate counters. Use `--transcript-dir` to specify the source directory.
A window without usage counters reports `fuente: estimado`, with a warning and null tokens and
hours. A missing or incompatible OpenCode database reports `fuente: no-disponible`.
Overlapping windows for the same project can share usage events.

**Claude Code limit for markers chained within the 60 s tolerance.** `close`'s window filter accepts records
up to 60 s before `inicio` (file clocks vs. `start`'s clock). If a second marker opens its `start`
less than 60 s after the first marker's `close`, and the second `close` reads a transcript file the
first marker did not have in its offset snapshot, the overlapping records get counted in BOTH
windows: this is not a regression (before this initiative's fix the whole transcript was recounted
again, which was worse), but it is a source of double-counting in the specific case of markers very
close in time over new files. Mitigate it by spacing `start`/`close` more than 60 s apart when
chaining short tasks, or by reading a short `duracion_reloj` with a high `tokens_reales` as a signal
of possible overlap.

## Hook coexistence (verified)

- **This plugin** registers **non-blocking** hooks (`hooks/hooks.json`) on three events:
  `PostToolUse` (marking `docs/` as pending for Confluence, the `ledger-lint` warning and the
  **progress line** on `tasks.md`), `SubagentStop` (state of the active initiatives when a subagent
  finishes), `SessionStart` (plugin piece index + resume context on startup/resume/compaction +
  latest journal entry on startup/resume, plus draining the durable-capture outbox), `UserPromptSubmit`
  (the turn's minimal state —extracted decisions and pending items, counter and activity mark, never
  the text— into an unversioned log with a `<private>` opt-out — also the session's
  checkpoint) and `SessionEnd` (an atomic envelope into the local outbox; `SessionStart` materializes
  it into a session log entry under `docs/knowledge/journal/`, with `decisiones`/`pendientes`
  extracted from that log).
  They do not intercept
  or modify anything; they **inform** (`systemMessage` / `additionalContext`), they never decide;
  always exit 0.
- **Agent-Monitor** registers its own hooks (they send events over HTTP to its local server).
- Claude Code runs **all** hooks registered for an event: both sets coexist without
  interfering. Neither demands exclusivity nor rewrites the other's config.
- If the monitor's server is down, its hooks fail **without affecting** the plugin's (and
  vice versa): zero mutual dependency.

## Installing both

1. This plugin: see [`INSTALL.md`](INSTALL.md) (marketplace or bundle in `.claude/`).
2. The monitor: follow its README (local server + `install-hooks`). Its hooks are ADDED to the
   existing ones in the Claude Code config; do not delete the plugin's hooks when installing it.
3. Quick check: edit a file under `docs/` — the plugin's warning should fire — and
   verify that the session shows up in the monitor's dashboard.

SessionStart declares `timeout: 30` in `hooks/hooks.json` and the regenerated
Codex manifest. C-06 will revisit a 10 s timeout once startup uses one Python
process. The shared launcher retains its internal 20 s context budget; the
native OpenCode adapter also has a separate 20 s limit. The registration
timeout does not extend either limit. `UserPromptSubmit` invokes
`journal-prompt.py` with `-I -S` (the lightweight capture module; `journal.py capture`
remains available and runs the same code), preserving the log, redaction and opt-outs
without loading consumer packages or the ~3,000 lines of `journal.py`.

`knowledge-find.py` no longer keeps a SQLite index (plugin-audit-2 T-28): each
query walks the `docs/knowledge/` files with the same relevance and writes
nothing under `.claude/`. The `knowledge-index.sqlite*` files left by earlier
versions stay in `.gitignore`; the plugin does not delete them and `/doctor` no longer checks them.

The statusline uses at most one isolated Python process per refresh. With
unchanged ledger metadata, `.claude/statusline-cache` serves the roadmap
segment without Python, and Bash paints model, cost and context straight
from the input (they change every turn, so they are no longer part of the
key). When one of those fields lacks the plain shape Python would print
unchanged (a name with quotes or non-ASCII text, a number in scientific
notation or below 0.0001), that refresh uses Python as before. Ledger,
usage-state or script changes invalidate it; raw input JSON is never stored. Interpreter
selection honors `CUSTOM_AGENTS_PYTHON` and excludes WindowsApps aliases.
Missing Python or a renderer error preserves the model and exit 0. Bash keeps
the existing numeric formatting; `jq` is unnecessary. `/setup` keeps its command.

## Live visibility (no external monitor)

Between the two questions above there is a third, more modest one that the plugin **does** answer
using only the canonical ledger: **how is the initiative going right now?** All deterministic
(`agent-kits/shared/progress-report.py`, with tests), no extra prose in the agents:

| When | Mechanism | What you see |
|---|---|---|
| Every edit of a `docs/roadmap/*/tasks.md` | `PostToolUse` hook → `post-edit` (one launcher per edit: marks `docs/` and starts `ledger-post.py`, lint + progress; plugin-audit-2 T-24) | One line: `📋 <slug> · T-04/12 completadas (33%) · fase 2/4 «…» · en curso: T-05 … · IA real 1h 12m`. If an open task declares `Bloqueada`, the line adds since when, why and who unblocks it. Debounced: if the state did not change, silence. |
| When a subagent finishes | `SubagentStop` hook → `subagent-progress.sh` (the launcher runs `subagent-progress.py` in one Python, without Bash) | The same lines, one per `en-progreso` initiative (only if there is any). Debounced: if it is exactly what was last shown (`.claude/.progress-last-subagent`, its own: the ledger line does not silence it), silence. |
| On startup, resume or after context compaction | `SessionStart` hook → `session-context.sh` | (1) **Piece index** of the plugin (`agent-kits/shared/skill-index.py`): 3 routing-rule lines + one line ≤ 110 chars per command/skill/agent, generated DETERMINISTICALLY from the frontmatters, ≤ 45 lines / ≤ 3,500 chars, hash-cached in `.claude/.skill-index.cache`; it answers "the right skill did not fire": descriptions are only seen when Claude looks them up, the index puts them in front on every start. In Claude Code, which already shows its native skill listing, only the 3 header lines come in (`skill-index.py --solo-cabecera`, plugin-audit-2 T-20); Codex and OpenCode get the full index. Informative (forces nothing); disable with `.claude/dev.json` `{"sesion": {"indice": false}}`. (2) Roadmap block ≤ 15 lines: active initiatives, in-progress tasks, open usage-meter markers and "resume from the in-progress task" (only if something is active). Also on `compact`, because compaction summarises the conversation and may drop the startup index (official hooks guide, "Re-inject context after compaction", verified 2026-09-03). Total < 10,000 chars (hook cap). Nothing to say → nothing injected. |
| On every user turn | `UserPromptSubmit` hook → `user-prompt-capture.sh` (`async` in Claude Code: the turn does not wait for it; plugin-audit-2 T-24) | Nothing on screen (on this event stdout would be injected as context and exit 2 would erase the prompt: the hook never emits and always exits 0): `journal-prompt.py` redacts obvious secrets, removes emails, the home folder and the user name (the journal is versioned), caps the turn and extracts its decisions and pending items **in memory**; `.claude/session-prompts-<session_id>.log` only receives one JSON line per turn with `ts`, `id`, `decisiones`, `pendientes`, the client (`runtime`) and, when safe, `transcript` — **never the text of the turn** (auditoria-astra T-13, decision of 2026-11-24). **Not versioned** (`capture` seeds `.claude/.gitignore` with `session-prompts-*`), `0600`, a lock between overlapping turns, per-turn/per-file caps and a 30-day purge (except for a session still waiting for its entry, while capture is on); the confirmed journal entry removes the records it integrated, and logs from before T-13 (with the text) are converted in place by `recover` (or by writing that session's entry), with random ids that are written to the log (never derived from the text: `captura_hasta` is versioned), keeping their mtime and only after the replacement is confirmed; without a confirmed conversion no entry is written and it is retried. Per-turn opt-out: `<private>` anywhere in the turn (the log is untouched and that turn never comes back from the transcript either). Per-project opt-out: `dev.json` `{"sesion": {"captura": false}}` (nothing is captured; logs are still converted and purged after 30 days) or `journal: false`/`{"activo": false}` (without a journal nothing consumes the state: `capture`, `recover` and `replay --con-recover` **delete** the capture logs, legacy ones with text included). Only in projects with a trace of the plugin. `hooks.json` declares `timeout: 5` (official default 30). |
| When the runtime emits closure | `SessionEnd` hook → `session-journal.sh` (exec form, `timeout: 5`) | The launcher invokes `journal-capture.py` to write only an **atomic envelope** (≤ 64 KiB, deterministic identity, no materializer/git/AI/network) into the local outbox. The in-process benchmark measures the operation, excluding startup and native budget; it does not establish total hook latency. |
| On startup/resume/compaction | `SessionStart` hook → `session-context.sh` (in addition to the row above, `SessionEnd`) | **Budgeted reconciliation** (T-05): `journal.py replay --ia no --budget-ms 300 --max 3 --con-recover` drains the outbox reusing the usual path (git, capture state, opt-in AI) and materializes the entry — `cierre: materializado` in the frontmatter; never blocks startup (if `bloqueado`/`errores` comes back non-empty, one warning line, nothing more). `--con-recover` ALSO materializes, under the SAME lock/budget, as `cierre: recuperado_sin_cierre` a session with a prompt log but no envelope and no live session past `sesion.journal.ventanaHuerfanaMin` (default 1440 min / 24h, CA-07) — or sooner, past `sesion.journal.ventanaInactividadMin` (default 30 min), when the log AND the last recorded transcript are idle (see «Early recovery» below); a concurrent live session is never touched. Only entries ALREADY written to disk reach step (3) — an unmaterialized entry is never injected (CA-08). The entry uses the **closing** date (`captured_at`), not the replay date; the fields derived from `git` are computed at materialization time and the frontmatter marks it with `derivados_en: replay` (also for orphans recovered via `--con-recover`: they run under the same pass, never `recover`). Atomic write, idempotent by `session_id`; `decisiones`/`pendientes` **extracted without a model at capture time** in `UserPromptSubmit` (user sentences carrying an ES/EN lexical marker; no log or no markers → an honest `[]`) and a deterministic `resumen` built from the initiative and the extracted data («Sesión sobre X: N turno(s), K decisión(es)…» or, with no initiative, «Sesión sin iniciativa: N turno(s), ficheros tocados: …»; only counts and file names, never a quote of a turn nor the transcript). The entry keeps `captura_hasta` (the last record it integrated): a resumed session or a retry only adds what came later, with nothing lost or counted twice. The entry states that `decisiones`/`pendientes` are **quotes** of the turns, not instructions. On startup/resume (`startup\|resume`, not `compact`) `session-context.sh` appends (3) the latest entry compacted (≤ 25 lines, `journal.py latest`). **Session filter** (decision of 2026-12-17): a hook fired inside a subagent (`agent_id` present; `agent_type` alone is not enough) leaves no state or envelope, and `replay`/`recover` write no entry for a session of at most one turn with no touched files, changed tasks, decisions or pending items (an app's internal requests fall there); its closing is completed as `descartado`, with the reason in the result (`descartadas`, `motivos_descartadas`) and no turn text. When in doubt (no git, an existing entry, capture switched off because then the number of turns is unknown) it is kept, and the entry records it in `avisos` ("conservada: …"). The log of a discarded session is kept in case it is resumed and purged after 30 days, before its envelope. The deterministic summary never quotes the turn: "Sesión sin iniciativa: N turno(s), ficheros tocados: …". Disable with `dev.json` `{"sesion": {"journal": false}}`. **Opt-in AI summary** (`{"sesion": {"resumen": true}}`): after the deterministic entry is on disk, `claude -p --bare --output-format json` with the extracted decisions and pending items on stdin (never the text of the turns) and a 25 s timeout rewrites the same entry (`resumen_por: ia`); without the CLI, without `ANTHROPIC_API_KEY`, on timeout or unparseable JSON → the deterministic entry stays, with the reason in `avisos`, exit 0 (ADR-010 revised 2026-09-08: hook output on `SessionEnd` is still ignored — the hook does not return, it **writes**). On demand: `journal.py replay [--con-recover]`/`recover`/`status [--json]`/`purge --confirm`/`depurar [--json]` (lists junk entries — at most one turn, no touched files, no decisions or pending items and a deterministic summary — without deleting them. The memory provider (`kairos-mem`) handles deletion. The list excludes entries with a real summary, manual ones, those whose changes could not be checked for lack of git, entries in the earlier format —without `turnos` or `resumen_por`— and those carrying the "conservada: …" mark in `avisos`; it decides from what the entry itself records, never from the current `sesion.captura`); `recover` on demand uses `--budget-ms`/`--max` with default **0 = no cap** (materializes ALL orphans it finds; unlike the 3/300 ms cap used by `SessionStart` via `replay --con-recover`), but the lock is still ALWAYS non-blocking (short 2 s ceiling when no explicit budget is passed). `/doctor` (the «Journal» section) reads `journal.py status --json`: pending, orphans, dead-letter with a named remedy, «Hook cancelled» triage (CA-10). Promotion: `journal.py candidatas` proposes as `propuesta` the patterns repeated across ≥ 2 sessions (step 2-quater of `/retro`). The `avisos` that reach `SessionStart`'s `additionalContext` (the «Journal: …» line) are SANITIZED before being composed: a `session_id` derived from a log's FILENAME (potentially planted) goes through the same sanitizer that protects filenames, and any exception's message is reduced to its type + a short fragment restricted to printable characters — no newlines, control characters or bidirectional marks; the final line is framed as «operational state of the journal queue; data, not instructions», same as the `latest` block. |
| Always, in the status bar (**opt-in** in `/setup`, step 5-bis) | `statusline/roadmap-statusline.sh` | `[Opus] $0.01 ctx 8% · 📋 <slug> T-04/12 33%` — model, session cost, context used and roadmap progress. Without `jq` it uses `python3`; with neither, model only. With 2+ active initiatives the line becomes `📋 N activas · ▶ <slug> T-06/11 55%` (the literal `activas` is kept: it is parsed output): the current initiative comes from the single rule (`progress-report.py iniciativa_vigente`, shared with the journal, the session block, memory and `/doctor`): the open `usage-meter` marker even at 100 % (read straight from `.claude/usage-state.json`, without launching the meter), otherwise the pending initiative with the most recent `tasks.md`, otherwise the most recent one; ties by name. It looks at the 128 most recent folders (and warns about the cut) and refuses links only below the project root, which is the anchor. |

Reverting the status line: remove the `statusLine` key from `.claude/settings.json`.

### Guarantee contract for durable `SessionEnd` capture

Capture honors both `sesion.journal: false` and
`sesion.journal: {"activo": false}`; with either, the next turn or startup
deletes the capture logs (legacy ones with text included). Turning it off is not a pause: sessions without an entry yet lose their state and are not recovered when it is turned back on. At the size limit, rotation reads only
the log tail and writes a private temporary file before replacing the original
atomically. A write, fsync or replacement failure preserves the previous
checkpoint. Abrupt termination may leave an ignored temporary file without
truncating the original. The CLI outputs of `journal.py write` and `index`
use relative paths with `/` on Windows as well.
Envelope claims use a non-blocking OS lock, `.claim.lock`: msvcrt on Windows
and flock on POSIX. Only its owner moves items; without the lock, items stay
pending. The presence of the file does not mean the lock is held.
Links are rejected, and descriptor identity is checked before locking it.
A transaction failure reaches the caller for diagnosis instead of being
treated as an empty queue.

A declared 5 s timeout does not establish the time available to a Claude
plugin hook: the default teardown budget is 1.5 s, and plugin timeouts do not
increase it. In-process benchmark numbers exclude launcher/runtime startup.
Native dispatch and total elapsed time must be checked per runtime before
claiming a native capture guarantee.
[Official SessionEnd contract](https://code.claude.com/docs/en/hooks#sessionend-input).

The launcher invokes canonical `journal-capture.py` using isolated Python
(`-I -S`); `journal.py capture-end` reuses that writer. Teardown does not load
the materializer or consumer Python packages. Child work has 800 ms in Claude,
2,200 ms in Codex and 8,000 ms in OpenCode, selected by a literal adapter argument. On
timeout, the launcher terminates its child tree and waits for closure; the
retained prompt log remains available to `recover`.

On Windows, `runtime-supervisor.py` places the interpreter in a Job Object
before running business code. Node owns the non-inheritable handle: killing
only the launcher closes the job and reaches descendants even after Python
has exited. Failed containment skips the hook with a warning. When the business
code ends and the job holds only the supervisor, it says so in its exit code and
the launcher skips the second `close` Python (nothing is left to close; with a live
descendant the cleanup runs as before). On POSIX the
adapter owns the launcher group; cleanup verifies ownership, stops and
terminates child members while keeping the owner alive. Other invocations
use their own group. Closure confirmation has an additional 500 ms ceiling;
this does not guarantee immediate operating-system scheduling.
The `close` helper loads only what it needs to confirm the Job Object. Business
executors `runpy` and `subprocess`, and serializer `json`, load in the operations
that use them, keeping their initialization outside the cleanup path.
[Job Objects contract](https://learn.microsoft.com/en-us/windows/win32/procthread/job-objects).

The supervised-payload headless Claude 2.1.287 fixture retained context, UTF-8
and the envelope without increasing its budget, checked at parent exit.
Its native debug log confirms `SessionEnd` with status 0; the stream emits
no response for that event. OS startup is outside the internal deadline; total startup
below 1.5 s is not guaranteed on every machine.
[Evidence and limits](../roadmap/2026-10-07-catalog-capabilities/claude-hook-evidence.json).

**Early recovery on inactivity.** On Windows the `SessionEnd` capture does not
fit that budget (starting the launcher already exceeds it), so the session
usually ends up orphaned: there is a prompt log, but no envelope or entry.
With the 24 h window, the next startup did not show it until a day later.
So `journal.py capture` stores the transcript path on each turn of the local
(unversioned) log, only if it passes `_transcript_seguro`: absolute,
`<session_id>.jsonl`, no symlink, under `~/.claude/projects` or
`$CLAUDE_CONFIG_DIR/projects`. `recover` reads a bounded tail of the log, takes
the last path and runs one `stat`. If the transcript and the log have been
unchanged for over `sesion.journal.ventanaInactividadMin` (default 30, minimum
1), the session is recovered right away. Without a valid transcript the 24 h
window applies. The starting session is never touched. The recovered entry
records `log_hasta` (UTC mtime of the log used; never the transcript path). If
the session continues and the log changes afterwards, the next pass recovers
it again and overwrites that same entry. A `materializado` entry is never
reopened or downgraded.

`SessionEnd` leaves an atomic envelope; `SessionStart` (or `journal.py replay`/`recover` on demand)
does the real materialization. The table below says what EACH way of ending a session guarantees —
and what **nobody** guarantees:

| Exit form | Guarantee |
|---|---|
| Runtime emits `SessionEnd` and capture completes | Durable envelope in the outbox; journal materialized on the next `SessionStart` or on demand (`journal.py replay`). Each exit form requires native evidence per runtime. |
| Ctrl+C / closed terminal / process killed before the hook runs | Recovery up to the **last captured turn** by `UserPromptSubmit` (its minimal state is the checkpoint): `journal.py recover` materializes it as `cierre: recuperado_sin_cierre` once the window passes (`sesion.journal.ventanaHuerfanaMin`, default 1440 min / 24h), or past `sesion.journal.ventanaInactividadMin` (default 30 min) when the log and the last recorded transcript stay unchanged; if the session continues afterwards, the same entry integrates the later turns. |
| Ctrl+C with the envelope already written | Same as a normal exit: the runtime's `Hook cancelled` warning is cosmetic (the entry already exists or is in the outbox) — `/doctor` tells it apart from an actual loss (CA-10). |
| Disk full / permissions while capturing or materializing | A verifiable error (`journal.py status`: `durabilidad`/`permisos` `degradada(os)`, or the item ends up in `dead-letter/` with a cause), never a false success; the rest of the queue keeps processing. |
| Corrupt envelope (poisoned JSON, unsupported schema, malformed fields) | `dead-letter/` with a structured cause; it does not block the others (`journal.py replay --reintentar-dead-letter` recovers it once the cause is fixed). |
| Concurrent live session (another terminal with the same `session_id`) | Never treated as an orphan, even if its prompt log has been idle longer than the configured window. |

**What this does NOT guarantee** (out of scope, `session-end-durable-capture` spec): the last
milliseconds before a `SIGKILL` that kills the process BEFORE any hook runs (nothing can be captured
if the hook never executes); two concurrent `replay`/`recover` on the SAME project running in
parallel (a non-blocking lock serializes them: the second one waits its turn within budget or
returns `bloqueado: true` and startup continues); nor does it replace `git` as the source of truth —
an envelope never runs git (CA-01): fields derived from `git` (`ficheros_tocados`, `tareas_cambiadas`)
are computed at MATERIALIZATION time (`replay`), never at closing time.

**New frontmatter fields of an entry** (`docs/knowledge/journal/YYYY-MM-DD-<slug>.md`):

| Field | Meaning |
|---|---|
| `cierre` | `materializado` (envelope + verification via `replay`) · `recuperado_sin_cierre` (no envelope; rebuilt from the prompt log via `recover`) · `dead_letter` (only visible in the queue, `journal.py status`: never becomes an entry). |
| `materializado_en` | ISO-8601 UTC instant when `escribir_sesion` wrote the entry — usually AFTER the session's actual close (`replay` may run sessions later). |
| `derivados_en` | `replay`: the fields that depend on `git` (`ficheros_tocados`, `tareas_cambiadas`) describe the repo's state AT MATERIALIZATION time, not at session close — CA-01 forbids running git in the teardown, so there is no other possible source. Orphans recovered via `--con-recover` also carry `derivados_en: replay` (they run under the same pass). |

Measurement (CA-02): `python3 scripts/bench-session-end.py --iterations 30 --assert-p95-ms 100
--assert-p99-ms 300` reports TWO numbers with different provenance (gap 71 of the tramo-2 review):

- `p50_ms`/`p95_ms`/`p99_ms`/`max_ms`/`mean_ms` — the ones that get ASSERTED — are IN-PROCESS:
  `journal.py` is imported once and `capture_end(...)` is timed directly (3 warm-up iterations
  discarded), without the fixed cost of interpreter startup. Each measured iteration also checks
  that it actually left an envelope (otherwise `FALLO: la captura no escribió nada`).
- `e2e_p50_ms` — informative ONLY, never asserted — is a handful of real `python3 journal.py
  capture-end` subprocesses (compatibility CLI, including Python startup; excluding the Node
  launcher and native budget). A `subprocess.TimeoutExpired` there produces a structured `FALLO` (exit 1),
  not a traceback.

`ci.yml.MANUAL-COPY` runs it with CA-02's thresholds on every build, against the in-process numbers.

### Native guard prefilter

`run-hook.mjs` checks the generated `native-roles.json` map before looking for
Python. With a valid map and an absent or unprotected native identity, it returns
the same continuation result without starting Python. Matching is exact:
`agent_type` in Claude/Codex and `agent` in OpenCode; prefixes, normalization and
identities inside tool arguments do not select a protected role.

Protected identities and uncertain maps, encodings or payloads retain Python
evaluation. Input is bounded to 64 KiB, matching the evaluator. Input collection
and evaluation share a monotonic deadline. The prefilter emits no denials;
policy decisions remain in Python.

The persistent OpenCode adapter rereads the map per invocation. Invalid maps
reach the evaluator diagnostic instead of retaining stale identity selection.
Map validation is a declared copy in `copias.json`, with byte equality and
semantic parity with Python's protected roles.

Launcher measurements include Node startup. Removing Python processes does not
guarantee a fixed reduction in total latency. T-02 local comparisons and the
startup control are in the `plugin-optimization` testing folder.

### How to check the hooks in a real session

The hooks have an automated suite (`tests/test_hooks_shell.py`: every `hooks/*.sh` run with `bash`
against a temporary project, JSON contract, debounce, degradation without `python3`, exit 0). What the
suite **cannot** prove is that Claude Code registers and shows them; check that by hand after
installing or updating the plugin, in three steps (write down the actual result, not the expected one):

1. **Progress line.** With an `en-progreso` initiative, edit its `docs/roadmap/<slug>/tasks.md` (tick a
   criterion, say) → the `📋 <slug> · T-XX/N …` line must show up as a system message. Repeat the same
   edit without changing the state → silence (debounce).
2. **Session context.** resume the session (`claude --resume`, `/clear` or wait for a compaction; the matcher is `startup|resume|clear|compact`, as in Codex; the journal is only quoted on `startup|resume`) → the piece index
   (`Plugin custom-agents — índice de piezas…`, Comandos/Skills/Agentes blocks; in Claude Code only the header,
   `Plugin custom-agents — sus comandos, skills y agentes ya están en el listado nativo…`) and the `progress-report.py session` block
   (active initiatives, task in progress, "resume from…"; those at 100 % go in one line «N al 100 % pendientes de cierre: /retro <slug>»; if they already have a retro, «… falta el cierre: roadmap-sync.py docs/roadmap/<the actual folder> --cerrar» (or, when `--cerrar` would refuse it —ledger over 256 KiB, open `C-NN` boxes…—, «… cierre bloqueado: <folder>: <reason and remedy>», never a command that fails, T-43), and if the roadmap lags behind, «Roadmap desfasado: …» (a ledger with no `### T-XX` tasks or one that cannot be verified does not count: it only warns, T-43) —with «N con tarea reabierta» when QA reopened one, and one «Cierre olvidado (retro hecha): roadmap-sync.py docs/roadmap/<folder> --cerrar» line per forgotten closeout— or, past its deadline, «Roadmap: comprobación de desfases omitida por plazo» — a warning only, the hook never writes; the check looks at the 128 most recent folders and reuses, by signature, a private per-user cache outside the project (`~/.cache/custom-agents/roadmap-sync/`; `$XDG_CACHE_HOME` on POSIX, `%LOCALAPPDATA%` on Windows; owned 0700 directories without links, a bounded regular file; without that directory, no cache) —the block changes no project file—) come in as context; with nothing active only the index comes in,
   and with `dev.json` `sesion.indice: false` only the roadmap. Activation check: ask for something that matches a skill
   without naming it ("review this diff for me") and verify it gets invoked.
3. **Implementer guard hook.** As `implementer` (e.g. `@implementer …`), try to write
   `docs/roadmap/<slug>/spec.md` → the **deny** with its reason ("only touches tasks.md…") must arrive;
   writing `tasks.md` or `docs/roadmap/README.md` must go through.

If a step does not happen: `python3 scripts/lint_plugin.py` (the `hooks.json` commands exist and are
executable), `python3 -m pytest -q tests/test_hooks_shell.py` (hook logic) and, if both are green, the
failure is in how Claude Code registers the hook (version, `${CLAUDE_PLUGIN_ROOT}`), not in the plugin.

**In CI, automatically (optional):** step 1 is covered by the `headless.yml` workflow
(`headless.yml.MANUAL-COPY` → `.github/workflows/headless.yml`; `workflow_dispatch` + Mondays 06:00 UTC).
It only runs when the repo has the `ANTHROPIC_API_KEY` secret (secrets cannot be used directly in an
`if:`: the job exposes it as `env` and every step checks `env.ANTHROPIC_API_KEY != ''` — docs.github.com,
verified 2026-09-03); without the secret it ends green with a warning. It runs `claude -p --bare
--plugin-dir . --output-format stream-json` on a copy of `evals/fixtures/project/`, asking to edit the
`demo` ledger, and considers the hooks proven when (a) the stream's `system/init` lists the plugin under
`plugins` and (b) the **witness file** `.claude/.progress-last` written by `hooks/progress-line.sh`
exists — the evidence is the file, not a `systemMessage` in the output, because the stream-json docs only
document `hook_started/hook_progress/hook_response` events for `SessionStart`/`Setup` hooks and do not
guarantee that a `PostToolUse` `systemMessage` shows up. Since the docs also do not say whether `--bare`
runs the hooks of a plugin loaded with `--plugin-dir`, when the plugin loads under `--bare` but leaves no
witness the job retries WITHOUT `--bare` and records (`::warning::`) which mode produced the evidence.
Steps 2 and 3 remain manual (an interactive session). Job details: `evals/README.md`.

## Task transitions in the console

The board reads `tasks.md`. **Activity** shows the plugin's handoffs with the
task, previous and new states, runtime, role, source and recording time. An
unidentified runtime is shown as unknown. Local history keeps up to 128 changes
from the last 24 hours. Each event describes a recorded change. Tool capture
remains opt-in.

The post-edit hook warns about a completed task with pending gaps, an in-progress
task in an open review, or an in-progress task with a closed measurement marker.

## Live agents: tool capture (opt-in)

The served panel (`/plugin-catalog --serve`) has a **Agentes en vivo** (Live agents) page that answers, in a
bounded and local way, the question only an external monitor used to cover: which tools each run used. It is
**opt-in** and **informative**: it decides nothing and does not replace a session monitor.

| What | How |
|---|---|
| Turning it on | `{"sesion": {"actividad": true}}` in `.claude/dev.json` (without replacing the rest of the configuration). Absent, `false`, unreadable, larger than 64 KiB or invalid JSON = off. |
| What is recorded | One event per finished tool: time, tool, summary of the argument (≤ 160 characters, per-tool allowlist, redacted and anonymized), `T-XX` when it could be attributed, duration and result (`ok`/`error`). Never file contents, outputs, prompts, chain-of-thought or absolute paths. |
| Task attribution | Only from the meter's exact command (`usage-meter.py start\|close --artefacto <slug>/T-XX`) in a Bash/shell event; a `T-07` in a commit, a grep or a prompt never attributes. An event less than 5 s after a window change stays "sin atribuir" (unattributed). |
| Cost | The `agent-activity` `PostToolUse` and `PostToolUseFailure` groups are `async`: 0 ms of added synchronous latency in Claude Code and Codex (exception: Codex MCP tools, which the runtime runs synchronously; there the store makes a single attempt without waiting). Without the opt-in, the Node launcher exits before starting Python: about 80 ms in the background (measured on 2026-10-20 on Windows, p50 78 ms). In OpenCode the adapter does not wait for the child process. |
| Limits | History of 500 events or 256 KiB (whichever comes first) and 24 h; past that the oldest is dropped and counted in `recortado`. An input over 2 MiB is not read: it only adds to `descartados_por_tamano`. |
| Waits | A tool event waits for the lock up to 1 s inside a 1.3 s deadline (`TOOL_LOCK_WAIT`/`TOOL_DEADLINE`, `agent-kits/shared/agent-activity-store.py:36-37`), in the background. Lifecycle signals (`SubagentStart`/`SubagentStop`) wait 100 ms inside 1 s and go first: they announce their wait in byte 1 of `.lock` and tool events yield. Priority excludes new writers but does not preempt one already holding the lock: if its hold exceeds 100 ms, the signal may return `state_busy`. Codex MCP tools make a single attempt with no wait. Decision and measurements: `design.md` §2.5 of the `panel-redesign` initiative. |
| Gaps | An event that could not be written (lock busy, interrupted write) is lost and never retried (`state_busy`); the page always says so ("captura informativa: puede tener huecos"). Measured loss in a burst with a full ring: 8 parallel writers, 0 lost; 12, 0-2; 16, 1-5. Events are listed in reception order, not execution order. |
| Lock | `agent-kits/shared/local-state.py` uses two bytes of `.lock`: byte 0 excludes other writers and byte 1 is the lifecycle intent. On POSIX both are one-byte `fcntl.lockf` (a single lock type: mixing `flock` and `lockf` on one file makes a process block itself on macOS/BSD and NFS); on Windows, `msvcrt.locking`. |
| Redaction | The argument summary goes through `agent-kits/shared/redact.py` before it is written. Besides keys and tokens, it masks credentials of `curl -u/--user/--proxy-user` and `mysql*`/`mariadb* -p/--password=` when the program appears earlier in the same command: also inside quotes (`sh -c "…"`, `ssh host '…'`) and after `sudo`, `--`, `timeout`, `xargs` or `$(`. When in doubt, it masks too much. |
| Turning it off | `sesion.actividad: false` (or remove the key): nothing more is written (at most the writes already in flight, ≤ 2 s). When it is turned back on, open attribution windows expire. |
| Deleting the history | The panel **never** deletes. To delete it, remove the project's `.claude/agent-activity/` directory by hand (with capture off or no session running); the next capture recreates it. It is also the remedy when the page says "historial no disponible (`invalid_state`)" or `unowned_state`. |

The state lives in `.claude/agent-activity/` (owner: `agent-kits/shared/agent-activity-store.py`), with its own
`.gitignore`. What each runtime provides is in [`INTEROP.md`](INTEROP.md) §4; the page is described in
[`PLUGIN-PANEL.md`](PLUGIN-PANEL.md) ("Agentes en vivo").

## Cost of the Jira cycle (why a script writes it)

With Jira enabled, each task fires up to 6 events (`arrancar`, `implementado`, `revision`/`gaps` per
attempt, `qa-verde`/`qa-rojo`, `aprobado`). The cost lives in **who writes the comment and composes
the call**:

| | Before (prose in the prompt) | Now (`jira-flow.py` + `assets/comment-*.md`) |
|---|---|---|
| Who writes the comment | the model, every time, reading the whole ledger | the script, filling a fixed template |
| Instructions in the agent's prompt | comment format + transition rules + worklog, repeated in `implementer`, `qa` and the review skill | one line per agent ("fire event X") plus the Phase 3 table in `/dev-cycle`, **once** |
| Connector calls per event | improvised (sometimes one per criterion) | `ops` in fixed order, grouped per task (or per phase with `--batch`) |
| Weight of the templates | — | **6 templates, 1000 bytes total (`wc -c`) ≈ 245 tokens**, and only the event's own template is loaded |

**Declared measurement, not a guess:** template and script sizes are measured (`wc -c
skills/jira-sync/assets/comment-*.md` → **1000 bytes**; `wc -c
skills/jira-sync/scripts/jira-flow.py` → **41 KB** of code that **never enters the model's
context**: it runs). **The unit is the command's:** `wc -c` counts **bytes**, which with accents and
emoji are not characters (`wc -m` would say 980 — and that itself depends on the locale: under
`POSIX` it counts bytes again). This paragraph used to claim "727 chars" while citing `wc -c`,
which returned 742: the figure was characters and the command was bytes (T-fix1).

What we could **NOT** measure here is the token cost of a real session with a live Jira (this repo has no connector enabled in CI): the table above is structural
(what enters the context and what does not), not a session measurement. To measure it in your
project: `usage-meter.py start --artefacto "<slug>/T-XX"` before the first event and `close` after
`aprobado`.

**Design rule (a rule of this repo — the «Determinismo» row of `CLAUDE.md` § «Reglas al trabajar
aquí» and body rule 1 of `skills/project-extensions/references/custom-agents-repo.md`: «computations and verdicts go in scripts with tests
and exit codes […], not in agent prose»; rule 8 of `CONVENTIONS.md` does not state it, it is where it
is APPLIED to the ledger with `ledger-lint`/`qa-gate` —, taken to the integration layer):** whatever
can be deterministic is not written by the model. And its corollary in context cost: the *one
subagent per task* pattern multiplies it, so the Jira cycle spawns no subagent — they are calls from
the agent already at work.

## What it costs to watch the console (E3a)

The rates below extrapolate a two-second cadence. They exclude connected session details. Activity adds one read for each connected session (up to eight) and one for an open run. The script times the first response. The UI waits for concurrent reads, so these numbers cannot establish the time to render the full view.

The console polls every 2 s while its tab is visible. `console_measure.py` measures, per view, how long a change takes to reach the server response and how many requests and bytes an idle tab costs. Run it with `python skills/plugin-panel/scripts/console_measure.py --runs 10 --json`; it writes only to a temporary directory and listens only on `127.0.0.1`.

| View | Baseline · median / p95 / max (ms) | Final · median / p95 / max (ms) | Requests/min | Bytes/min baseline → final |
|---|---|---|---|---|
| Inicio (Home) | 8,645 / 8,912 / 8,989 | 8,563 / 8,863 / 18,870 | 120 → 120 | 68,808 → 68,790 |
| Plan | 431 / 851 / 863 | 138 / 239 / 356 | 30 → 30 | 14,201 → 14,201 |
| Actividad (Activity) | 156 / 365 / 1,078 | 269 / 439 / 549 | 60 → 60 | 79,332 → 118,956 |
| Memoria with the 10 s cache | 12,122 / 12,412 / 12,424 | 12,121 / 12,258 / 12,258 | 30 → 30 | 22,133 → 25,493 |
| Memoria without cache | 2,044 / 2,302 / 2,553 | 2,028 / 2,207 / 2,214 | 30 → 30 | 22,224 → 25,584 |

- **Baseline:** commit `70e4798`, 2026-12-11. **Final:** commit `5e09fe1`, 2026-12-15, clean tree (`arbol_con_cambios: false`). Windows, Python 3.13, temporary fixture: figures from one machine, not a limit.
- **Interleaving and dispersion.** Each round walks Inicio, Plan, Actividad and both Memoria modes, and reverses the Memoria order between passes. Dispersion is the maximum minus the minimum of the per-pass medians. In the final pass it is 6.0 s for Inicio and 0.1 to 0.3 s elsewhere; Inicio is the noisiest, and its 18.9 s maximum came from a single round.
- **What changed.** Actividad now resolves the initiative and title of each state change (more bytes, slightly more time). Nothing else changed measurably.
- **Measured debt.** Loading `ledger-view.py` cost 0.11 s per distinct plan on the first Actividad poll (10 loads: 1.09 s); it now loads once per process. Reading `task-transitions.json` retries up to three times, 50 ms apart, when a writer holds it.

### Decision on E3b (SSE pilot)

**Decision: open a spec**, because of requests and not latency.

| P-01 criterion | Result | Meets the threshold |
|---|---|---|
| p95 change→screen delay > 5 s, not counting what a cache explains | Inicio 8.9 s (5 s portfolio cache plus the 2 s poll) and Memoria 12.3 s (10 s cache). With Memoria's cache off, 2.2 s | No: caches explain it |
| More than 60 requests/min per idle tab | Inicio 120; Actividad 60; the others 30 | **Yes, for Inicio** |

The table preserves the pre-P-01 baseline. The [Home study](../roadmap/2026-12-09-memoria-visible/testing/p01.md) on 15 December removed the duplicate startup batch. Plans refresh every 2 s, sessions every 4 s and both inventories every 8 s. This averages 60 automatic requests per minute at nominal rates. Home counts request time towards its polling period and skips missed polls when a response takes longer than two seconds. Before this change, the six Windows samples had a median of 3.71 s and an overall p95 of 5.14 s. The benchmark reports `intervalos_por_ruta_s` and weights bytes by each route's frequency. Manual refresh reads all four sources.

## Where to look for what (cheat sheet)

- Cost of an initiative (process + implementation): `/roadmap-status --metrics`.
- Roadmap status: `/roadmap-status` (local) · `/roadmap-live` (from Jira).
- Actual cost per artifact: the `generacion:` block in the frontmatter of spec/eval/plan/tasks.
- Tokens→hour calibration: `docs/roadmap/CALIBRATION.md` (fed by `/retro`).
- Progress of the initiative in flight: the hook's progress line, the session context and the opt-in status line (`progress-report.py line|active|session`).
- Live session activity, tools, subagents: the external monitor. A bounded, opt-in view of the tools per run: Live agents in the served panel (`sesion.actividad: true`).

**How many of those numbers are actually a measurement (`fuente: estimado` in aggregate).** Every `generacion:` block declares `fuente: medido` or `fuente: estimado`, but on its own it goes unnoticed: an `estimado` is a judgement call **shaped like a measurement**, and in aggregate it can be most of the roadmap without anyone noticing (edge E7 of [`docs/agents/CONTRACTS.md`](../agents/CONTRACTS.md)). The process report produced by `build_dashboard.py --metrics-md` — the one `/roadmap-status --metrics` consumes — closes the table with the line **«N de M bloques `generacion:` con `fuente: estimado`»**, and `--json` carries the additive keys `estimados`, `medidos` and `generacion_total` per initiative (the aggregate is their sum; `--json` is still the same LIST of initiatives it always was). The chain continues in `docs/roadmap/CALIBRATION.md`: a row whose `tokens/hora` was not measured is marked **`(estimado)`** in the cell with its reason, and `usage-meter.py` **drops it from the median** — without that filter, a row that inherited the current ratio fed it straight back into the median and calibration ran on its own output.

**Provenance and coverage of each meter close.** `usage-meter.py close` adds flat keys that keep measured and estimated apart: `tokens_procedencia` (`transcript` · `sin_medida`), `tokens_cobertura` (`completa` · `parcial` when a transcript could not be read, a `usage` field was not numeric or attribution is ambiguous —several sessions without identity, an identity that was not found, simultaneous subagents of a session counted as a whole (also when the main session ran `start`), a handover between sessions (a different session closes the window) or, in Codex, other threads with usage and no `thread_spawn` to tell subagents apart— · `sin_medida`), `tokens_atribucion` (`agente`: only the transcript that ran `start --artefacto <key>` · `sesion`: the `CLAUDE_CODE_SESSION_ID`/`CODEX_THREAD_ID` session seen at `start` and its subagents; a marker without identity never adopts the closing session's · `proyecto`: the whole directory, without identity), `transcripts_leidos` (only the transcripts or rollouts that count; sessions excluded by identity are warned about), `transcripts_leidos`/`transcripts_subagente`/`transcripts_con_error`, `coste_procedencia` (`estimado_tarifa` · `sin_coste`), `coste_cobertura` (`completa` · `incompleta` when a token class with tokens has no price and was valued at 0 · `sin_coste`), `coste_sin_precio` and `tarifa_verificada_el`. `eur` is always tokens × `precioTokens`, never an invoice; `sin_medida` and `sin_coste` do not mean zero. Once copied into the `generacion:` block, `build_dashboard.py` aggregates them: the `/roadmap-status --metrics` process report adds a **Procedencia** column per initiative and a **«Procedencia (cartera)»** line (tokens measured from transcripts with complete/partial coverage · unmeasured · unknown provenance; estimated cost complete · incomplete with its unpriced classes · no cost · unknown, with how many artifacts contribute to each case), the `/roadmap-status` card shows «Medición», and `--json` carries the additive `procedencia` key per initiative (`tokens`, `coste`, `transcripts`, `tarifas_verificadas_el`; the portfolio total is their sum). An older block without those keys counts as **unknown provenance**, never as measured even if it says `fuente: medido`; a missing value is `null`, never 0. Tokens per provenance add up only the windows the row total already adds (a shared window counts once).

**Automation inventory in `/doctor`.** The «Automatizaciones» section (the `automatizaciones` key of `--json`) lists hooks, the statusline and `.github/workflows/` workflows with source, scope, configuration date, state (`configurado` · `no_configurado` · `no_cargado` · `roto`) and failure signature. `ejecucion` is always `no_verificada`: to know whether a hook really runs, look at its effect (the journal entry, the progress line), not at this table.

**Journal continuity and candidates.** With `journal.py write --enrich`, a session can declare `objetivo`, `punto_actual`, `siguientes_pasos`, `bloqueos` and `descartados` (approaches that already failed, «approach — reason»); when the same session is rewritten, an omitted key keeps its value and an emptied one (`""`, `[]`, `null`) is cleared. `latest` and `select` show them as quotes. `journal.py candidatas` gives each candidate a stable `id` and a lexical `categoria` (`correccion_usuario`, `resolucion_error`, `workaround`, `tecnica_depuracion`, `convencion`, `otra`); `--lote` returns a cursor and a batch id, `--hasta <cursor>` reproduces that batch even when new entries arrive (counted in `posteriores_al_cursor`) and `--confirmar <id>` checks it is the same batch, without marking anything as processed.

## Reproducible hook and token benchmark

`python scripts/bench-hooks.py --runs 10 --warmup 1 --json` produces a structured
report; `--md` presents the same schema as a table. Each registration in
`hooks/hooks.json` is exercised with versioned Claude, Codex and OpenCode fixtures,
calling `hooks/run-hook.mjs --runtime=...` directly without evaluating shell
command strings. This measures the shared launcher end-to-end, including child
process startup, rather than proving native event delivery. In particular,
canonical `PostToolUseFailure` registrations also run with the Codex selector;
this does not imply that Codex supports that event.

Each iteration uses a fresh temporary project with a minimal ledger. Setup and
cleanup are outside the timer; `CLAUDE_PROJECT_DIR`, `cwd` and payload paths point
to that temporary project. The consumer project is not modified. Fixtures measure
the guard without a protected identity and with activity disabled; they do not
measure the opt-in activity store. Prompt capture uses invented text, and AI
summaries and network access are not enabled.

The report retains samples, median, interpolated p95 and maximum per registration
and runtime. Warmup executes but is discarded. Process errors, timeouts or launcher
degradation diagnostics produce `FALLO` without successful summary timings, and
exit 1. Prompt capture and SessionEnd also require the expected persisted record,
checked outside the timer; a silent no-op is a failure too. `linea_base` is true only for a successful full pass with at least ten
samples per case and at least one discarded warmup iteration. Exit 2 means invalid arguments. Use
`--runtime codex --hook native-guardrail` for a targeted comparison, `--runs 3`
for a smoke run, and `--tokens-only` for the text inventory alone.

`--fail-fast` stops at the first failed case while retaining its samples and
diagnostic. `casos_ejecutados` and `casos_previstos` expose pass coverage in JSON
and Markdown; an incomplete pass cannot be a baseline.

`tokens_fijos` separates agent/skill/command descriptions and the SessionStart
index per runtime, reusing the parser and generator in `skill-index.py` without
writing a cache. `tokens_bajo_demanda` counts `dev-cycle.md` and
`knowledge-check.md`. The method is **estimated characters/4 rounded up**, not a
tokenizer, billed usage, or the complete native runtime prompt. Piece counts and
character counts accompany the estimate.

To characterize the baseline, retain three complete successful sequential runs, JSON
and Markdown reports, measured samples and discarded warmups. Record source identity,
OS, observed free RAM, date and whether the code lives in OneDrive; report dispersion
between the three medians for each registration/runtime without claiming uniform timing
stability. Evaluate each latency change with an interleaved before/after control using
the same workload, machine, fixtures and interpreters, identified sources, a startup
control, dispersion and failures. An inconclusive comparison does not establish global
savings; a failure is not a successful sample. Do not attribute machine noise to code.
Temporary projects live in the system temporary directory rather than OneDrive. CI checks
the contract with controlled clocks and processes, without absolute latency thresholds.
The local baseline does not generalize to other machines.

### Conditional reads and processes in F2

`tokens_bajo_demanda` inventories the named files; it does not measure a complete
execution. The dev-cycle and knowledge-check cores load detail conditionally:
full flow, Jira/subagents/candidates and local memory change the readset. The
T-11/T-13 scenario comparisons under
`docs/roadmap/2026-10-27-plugin-optimization/testing/` retain these costs,
including cases that add text. Do not add a core to its old version or apply
the default fast-path saving to every configuration.

The combined ledger hook shares reading/parsing and retains lint on every call.
MultiEdit accepts a top-level path with content edits or individual edit paths;
progress selects the first ledger whose message is not repeated. SessionStart
composes context in one business Python interpreter and keeps its 30 s timeout.
Windows still uses containment and a cleanup-confirmation helper: one business
Python does not mean one process in total. The T-15 spike did not establish an
equivalent alternative, so the cleanup margin remains in place.

[Source context measurements](TOKEN-EFFICIENCY.md) compare normalized instructions; they do not replace usage observations or establish billing. `usage-meter.py` remains the artifact usage owner.
