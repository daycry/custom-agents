# Changelog

**English** · [Español](CHANGELOG.es.md)

All notable changes to this project are documented here.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/)
and versioning follows [SemVer](https://semver.org/).

Historical ADR/LES/GOT identifiers remain as references; their documents are not shipped with the plugin.

## [Unreleased]

## [5.1.0] - 2026-12-25

### Security

- The tokens that Kairos 0.7.0 issues (`mpo_…`) are now hidden in the session journal, in the panel and in everything sent to a memory server. Until now, a token on its own in a text could be left in plain sight.
- A private key whose end line is missing is now hidden up to the end of the text in all those places, even with another key joined in front of it, and it is never sent to a memory server. As the end of the key is not known, ordinary text after it is hidden too.
- When hiding a secret would take away more than its value, the text is no longer saved or sent with a part missing and no warning. This happens with an incomplete private key, with quotes that never close, with a sign such as `;` joined to the value, or when the secret is in an address and its server or path would disappear too. The console rejects the message, answer or note and keeps what you wrote; knowledge proposals and templates are rejected and say which line has the problem and how to fix it.
- The console no longer lets you allow an operation before you have seen its exact text. The preview shows paths and emails as they are. When it hides a secret or an invisible character, or does not fit, press "Mostrar completa" (show in full): you see what is going to run, secrets included, and then decide. Denying is always possible. That text is only shown in your browser and is never stored. The same applies to the agent's questions and to approving a plan in the panel.
- When the agent asks a question, the console shows every option whole with its description, the header, the server that asks and the value that is sent, and lets you pick several when the question allows it. Anything else the agent sends is on the card too, so an ordinary question is answered with no extra step.
- The session journal, which is versioned and can be sent to a memory server, no longer keeps emails, your home folder or your user name when they appear in your messages. If your account is named like an ordinary word (`dev`, `docker`), that word stays. Entries written earlier do not change: review them if they contain such data.
- When you allow file changes from Codex, the console shows the changes. If Codex does not send them, you can only deny.
- When a secret is recognised inside an address, as in `https://token:…@server/path`, only the secret is hidden and the server and path stay in view, unless they look like a secret too.
- A private key now ends only at its own end line. Before, the end line of another kind of key left the rest in plain sight.
- A document can include a private key example with no content, such as `...` or `<your key>`, or a whole key inside a diff or a quote: it is hidden and the rest is saved.
- The agent activity summary no longer shows the start of a token cut by the length limit.

### Changed

- The panel and the console open with a list of what needs your attention: sessions waiting for an answer, blocked tasks, reviews that do not close, hours far above the estimate and pending decisions. Each row gives its reason and leads to the exact place, and "Nada pendiente de ti" (nothing pending) only appears when everything could be read.
- The exported panel keeps Home, Initiatives, the plans and the memory, when they have data, and an initiative with tasks opens even without a plan. The catalogue is included with `--with-catalog`, and exporting again removes only what the panel generated.
- The three-attempt review cap is now counted per task, so you are no longer asked to open another cycle just because a new task is reviewed together with one that is already approved. The limit of nine attempts per review is gone: what stops a task now is three cycles without a clean verdict. Archiving a task ledger, or losing its history, never gives rounds back.
- Task ledger notices now say which finding and which field to fix, recommend the archiving option that really shrinks the file, and no longer ask the fast track for a summary table. When archiving, the receipt lists the minor findings still open.
- Review rounds are fewer and shorter: when a fix breaks something, the next one starts from a guarantee, and an approved task is not reopened over minor details. From the second round on, only what has not been reviewed yet is read.
- Before an initiative is closed, a command checks whether the code has changed since what qa tested, and only then asks you to repeat the review and the tests. Documentation, unrelated files and a pending commit do not block the close.
- Agents load fewer instructions in each task, without losing any rule or gate. With a brief, only the orchestrator writes the ledger, and qa reads it by phase when it is large.

### Fixed

- On Linux and macOS, kairos-mem is found when it is installed with npm, without having to set `KAIROS_MEM_BIN`.
- Task notes keep the emails and paths you write, so the agent gets the real destination instead of `<correo>`.
- The 5.0.0 migration guide explains how to sign in with Kairos 0.7.0 and kairos-mem 1.4.3 or later, and how to create a token for CI. Kairos no longer creates `mp_` keys; the ones you have stay valid.
- `/doctor` warns 14 days before the token of a Kairos key file expires, as it already did with a kairos-mem session.
- When your Kairos credential lacks a permission, `/doctor` says what to check with Kairos 0.7.0 too, and the pending item stays in the queue as a configuration problem. The same applies when capture is disabled for the project.
- The migration guide says which permission each CI token needs: `write_key_file` takes a read and write token, even if you only capture.
- If Kairos is slow to say when a token expires, `/doctor` still checks the queue and the other memory services.
- The roadmap index shows the estimated hours and cost as soon as they exist, each in its own column, instead of always saying there are none. What you wrote by hand in a row is left alone.
- Roadmap metrics no longer treat what was never measured as zero, and the panel drops a cost comparison that mixed two different things.
- The panel and the console no longer count cancelled tasks or resolved review findings as pending, and show closed initiatives as closed. When a task ledger is too large to read, progress shows no figures instead of wrong ones.
- With the old Confluence settings file, bringing documents in points again to the tool that does it, instead of one that was removed.
- Generated release notes no longer include cancelled tasks, and an initiative whose tasks were all cancelled gets no section.
- The scope check, the review lens selector and the coverage gate for changed files no longer count files that are already merged when your local main branch is behind the remote copy you have downloaded. They only look at the remote main branch that yours follows, or at `origin`; if that copy is behind too, as with an outdated fork, use `--base`.
- Starting a session uses less CPU, because the hooks no longer compile the same files several times: between 24 % and 44 % less in our Windows measurements, depending on the project.
- Scripts and hooks look up external programs, such as git or node, only in the absolute folders of the PATH.
- In OpenCode, if the hooks cannot find `node` in the PATH, a notice says so once per session.
- A task can be declared blocked with its date, its reason and who unblocks it, and the panel, the console and the progress line show it. The task detail also shows its notes and dependencies.
- The initiatives page only shows what there is: what is missing is summarised once, closed initiatives come folded, and you can search and filter. The progress line no longer counts cancelled tasks, and a task card says which review round left its finding open.

## [5.0.2] - 2026-12-23

### Security

- Kairos invitation links and Google client secrets are now hidden before anything is written to the session journal or sent to a memory server. Until now they could end up there in plain text.
- The session journal now hides the same standalone keys that were already hidden when sending to a memory server: Kairos, Stripe, Hugging Face, npm and Google keys, and most known keys inside an encoded link or an escaped line. A second key joined to the first one, for example with a hyphen, is hidden too, and the same applies to what is sent to a memory server. Ordinary text after a key may still be visible. Existing journal entries are not rewritten, so check them if you ever pasted one of these keys.

### Fixed

- The 5.0.0 migration guide warns that `kairos-mem login` does not work yet with any published version of Kairos, and that you must keep using `mp_` keys until it does.
- Twelve English guide and reference pages now cover everything their Spanish versions do, and both languages correct the task states, the closing order of an initiative, the module profiles, the release workflow and the Redmine adapter contract.

## [5.0.1] - 2026-12-23

### Security

- Active security scans and end-to-end tests can no longer be pointed at a public server with an address that only looks local, such as `10.example.com` or `http://example.com/@localhost`. Only complete private addresses and well-formed local names are accepted, cloud metadata addresses are refused, and `http://[::1]:8080/` now works. A comma, braces, `$`, quotes or spaces anywhere in the URL are refused too, so some local URLs that used to work must now be percent-encoded (`,` as `%2C`); the message says how. Scans no longer follow redirects to other hosts.

### Added

- All published documentation is now in English and Spanish: the agent reference, the contract and role matrices, the usage guides and the examples have an English version, and each page links to the other language.

### Fixed

- The sample project shows the right token cost for its first feature (€4.1, not €2.2), the evaluator page lists all four priorities, and the reviewer page covers the performance lens.

## [5.0.0] - 2026-12-23

### Added — `kairos-cliente` initiative (2026-12-16)

- With `kairos-mem` installed, sessions are no longer duplicated when it confirms in time that it captured them. `custom-agents` always saves the session and discards its copy with that confirmation, or if `kairos-mem` is enabled and has capture turned off; none is lost if that plugin is enabled but did not run. When there is no time to ask at startup, the session waits at most 3 days, and `episodic-sync` counts the ones it does not send, with the reason. `/doctor` says who captures, also without an external memory configured.
- The MCP client sends an identifiable `custom-agents/<version>` User-Agent instead of `Python-urllib`, and explains its errors by their real cause (credential, permission, proxy, limit or permanent rejection). An unknown 422 is not retried.
- `knowledge-curation.py recertify <id>` gives a receipt to an old approved entry through the curator's normal path, without editing the store by hand, and `knowledge-sync` names that command when it warns about an entry without a receipt.
- The session journal no longer fills with subagent sessions, an app's internal requests or turns without changes, and a session without an initiative gets a deterministic summary of counts and file names. `journal.py depurar` lists candidates without deleting them and leaves deletion to `kairos-mem`.
- `/setup` proposes the ID prefix that dominates `approved/` and warns when it differs from the configured one, `--check` no longer fails because of disabled optional capabilities, and `episodic-sync --dry-run --verbose` explains why each milestone is sent or discarded.
- Milestones reach Kairos with a readable title, initiative tags and the matching category, and carry deterministic relations (initiative, task, file, artifact, source) that Kairos turns into facts. Evidence can live in `docs/knowledge/evidence/<date>-<slug>/` and is redacted before it is accepted.
- The `kairos` adapter detects `kairos-mem` (`KAIROS_MEM_BIN`, `PATH`, `~/.kairos/install.json`), checks its CLI contract v1 and makes every call with `kairos-mem call`, and each exit code has its own behavior: retry, dead-letter with its reason, reconcile or explain the remedy. The plugin never uses `kairos-mem token` and stores no credentials; without `kairos-mem` the error says how to install it. `/doctor` and `--check` show the session, the permissions, the project and the `temporal_projection` notice, and warn 14 days before the session expires. The path with `mp_` keys and the own MCP client stays until the `memoria-proveedor` initiative, which also moves session capture and episodic memory to `kairos-mem`.
- `episodic-sync --status` summarizes by initiative the closed tasks that predate the milestone log, and `--marcar-historico` marks them as historic without touching the ledger.
- Automated checks prove that no secret or personal path leaves through the arguments, the standard input, the queue, the logs, `/doctor`, `--check` or the errors of `kairos-mem`, and that no hook touches the network.

### Fixed

- With `kairos-mem`, `/doctor` asks for the project link before the login with the `kairos-mem setup` command, reads the permissions from the server, and no longer reports unknown permissions as missing access or milestones as broken when session capture is off. An exit code 64 names its likely causes and a daily quota only stops writes. `/doctor` does not contact a remote server without `allow_remote`, the link command shows the preview first, and deliveries that `kairos-mem` does not accept are counted with their cause without holding back the others.
- The remedies in `/doctor` and `episodic-sync` no longer copy text from the repository, the server or `kairos-mem`: the servers that do not match are shown as data, and with an environment credential you are asked to review the link instead of changing its destination. Milestones and documents do not leave if `kairos-mem` is linked to another instance, or to a remote one without `allow_remote`; they stay local or in the queue, and are retried on the next sync.

## [4.2.0] - 2026-12-16

### Added

- Home reuses numeric summaries for up to 128 document contents. CI triage compares open cases across targets with `suite-evidence --compare`.

- `suite-evidence --next` shows up to ten cases per target with their recent outcomes and remaining retries. The CI triage agent distinguishes an oscillation from a repeated failure.
- `report_outcomes.py --stability` groups observations by repetition count and flags reused report paths.
- Memory queries reuse the reader and text filter without retaining project data between calls. Citation scans keep their 250 ms limit.
- The roadmap dashboard reads each artifact once per scan and reuses the task states for progress and phase detection.
- `suite-evidence --diagnose` identifies repeated failures and regressions by target. The home view reuses ledger counts while the contents remain unchanged.
- The `ci-triage` agent and `suite-evidence` skill reconcile local JUnit results across platforms and distinguish recovered failures from clean runs.
- Optional Claude Mem notes and milestones, plus Kwipu exports with a manifest and source checks before and after queries. Both adapters require explicit activation.

- The console shows memory provenance, task transitions and integration status. The session list preserves keyboard focus and the help dialog covers five common goals.
- Local file lookup with `knowledge-find.py --fichero`, task brief matches and an optional file context hook for Claude Code and Codex. The hook is off by default.

### Fixed — initiative `kwipu-metadata` (2026-11-02)

- Kwipu preserves the titles and tags of approved entries.

### Fixed — initiative `session-visibility` (2026-11-02)

- The console discovers Codex sessions for the project.
- External sessions are listed separately from controllable connections.
- Run details show duration, tokens, cost and sources when available.

### Fixed — initiative `knowledge-verification` (2026-11-03)

- Knowledge verification reports missing hashes and mismatched chunks.

### Fixed — initiative `guardrail-rama-del-worktree` (2026-12-14)

- Branch checks now use the repository of each file and distinguish the worktree branch from the main checkout.

### Fixed

- Home includes request time in its polling period and skips missed polls. `console_measure.py --compare-home` isolates the portfolio cache delay on a local fixture.
- Both console themes improve text and button contrast. Agent discovery reads each Markdown header once, including agents with MCP declarations.
- Home skips duplicate startup reads. Plans refresh every two seconds, sessions every four and inventories every eight. Manual refresh reads all four sources. File context skips corpus reads for paths already shown in the session.
- A worktree uses its own Git branch when checking whether an edit belongs to the project.
- A Kairos HTTP 422 write rejection now requests corrected input before resubmission.

## [4.1.0] - 2026-12-14

### Changed — `kairos-memory` initiative (2026-11-26)

- **T-01 — Redaction for Kairos: whole value, secret names and milestone B patterns.** Text sent to a memory server is redacted by replacing the whole secret, scheme included, with a fixed marker. (`agent-kits/shared/redact.py`, `agent-kits/shared/test_redact_para.py`, `agent-kits/shared/fixtures/redaction-server-copy.json`)
- **T-02 — Structure redaction and rejection before queueing.** Redaction also covers the structured data sent to a memory server. (`agent-kits/shared/redact.py`, `agent-kits/shared/test_redact_para.py`)
- **T-03 — Local fake MCP server for tests.** The memory client tests use a local fake MCP server: they never touch the network or a real server. (`skills/knowledge-services/scripts/fixtures/mcp_fake_server.py`, `skills/knowledge-services/scripts/test_mcp_fake_server.py`, `skills/knowledge-services/backends/kairos_assets/mcp-fixture.json`)
- **T-04 — Generic MCP client: transport, host guardrail, caps and deadlines.** A new dependency-free generic MCP client talks to memory servers over HTTP, with a local host by default. (`agent-kits/shared/mcp-client.py`, `agent-kits/shared/test_mcp_client.py`, `agent-kits/shared/test_mcp_client_http.py`)
- **T-05 — Error classification: HTTP by status code, tool errors by anchored regex.** The memory client tells a rejected key, rate limits and server outages apart, and never mistakes an error for a success. (`agent-kits/shared/mcp-client.py`, `agent-kits/shared/test_mcp_client_errores.py`)
- **T-26 — Maintenance: privacy oracle in step with Kairos (83a2374).** The copy of the server's privacy checker is updated to its current version, and local redaction still covers everything it detects. (`agent-kits/shared/fixtures/privacy-oracle-copy.py`, `agent-kits/shared/fixtures/redaction-server-copy.json`, `agent-kits/shared/test_redact_para.py`)
- **T-06 — `kairos` adapter: full contract, error table and per-capability health.** The plugin includes an adapter for Kairos, off until configured, that checks each capability with a real read-only call.
- **T-07 — Reading with `--intent`: `puede_leer` and `consultar` with local fallback.** Agents can query Kairos memory, and several memories at once, with the read key, and always keep the local results if it fails. (`skills/knowledge-services/backends/kairos.py`, `skills/knowledge-services/scripts/test_kairos_lectura.py`, `agent-kits/shared/knowledge-find.py`)
- **T-08 — Extensibility: `mcp-fixture` adapter on the generic client.** Another MCP memory server can be plugged in by reusing the same client, without touching the core. (`skills/knowledge-services/scripts/fixtures/mcp_fixture_backend/mcp_fixture.py`, `skills/knowledge-services/scripts/test_mcp_fixture_backend.py`)
- **T-09 — Real integration test: `kairos-it` harness (read phase).** A new optional integration test against a test Kairos server, skipped on its own when not configured. (`tests/integration/kairos-it.py`, `tests/test_kairos_it_harness.py`)
- **T-10 — Offline configuration validation and guided `/setup` step.** `/setup` guides the activation of any memory backend with the fields its adapter declares, and rejects an invalid configuration without connecting.
- **T-11 — `/doctor`: one row per capability with verdict and remedy.** `/doctor` shows the state of each external memory capability with its concrete remedy.
- **T-12 — `_delivery.py`: per-identity queues on `outbox.py`, remote reconciliation first.** A new reusable delivery engine reconciles with the server before resending and never drops an uncertain delivery. (`skills/knowledge-services/backends/_delivery.py`, `skills/knowledge-services/scripts/test_delivery.py`, `skills/knowledge-services/scripts/fixtures/consumidor_falso.py`)
- **T-13 — Access context, rejected credential and retained configuration.** A rejected key stops deliveries without losing anything; they resume on their own once the key is renewed. (`skills/knowledge-services/backends/_delivery.py`, `skills/knowledge-services/scripts/test_delivery_acceso.py`, `skills/knowledge-services/backends/kairos.py`)
- **T-27 — Maintenance: privacy oracle in step with Kairos's closed T-42.** Local redaction matches Kairos's current privacy checker again, and the plugin recognises its new rejection message.
- **T-14 — Document building: identity, generation, curator evidence and caps.** Only what the curator approved is published, with its evidence and a stable identity that can be rebuilt.
- **T-15 — Document delivery and remote status: `document_status` table, M2, M3 and uncertain delivery.** Publication survives outages and timeouts without duplicating documents: it always asks the server before resending. (`skills/knowledge-services/backends/kairos.py`, `skills/knowledge-services/backends/kairos_assets/document-status.json`, `skills/knowledge-services/scripts/test_kairos_entrega_documental.py`)
- **T-16 — Revocation, manifest `--check`, `--rebuild` and a real publication test.** `knowledge-sync --check` detects drift with Kairos and names the remedy; entries that leave the approved set are revoked without errors.
- **T-17 — Subset schema validator and vendored schemas.** Session summaries and milestones are validated against the Kairos schema before sending, without external dependencies. (`agent-kits/shared/schema-subset.py`, `agent-kits/shared/test_schema_subset.py`, `skills/knowledge-services/backends/kairos_assets/session-summary.v1.schema.json`)
- **T-18 — Milestone log in `ledger-write.py` with occurrences.** Every ledger state change leaves a local milestone record that counts reopenings without touching `tasks.md`. (`agent-kits/shared/ledger-write.py`, `agent-kits/shared/test_ledger_write_hitos.py`, `agent-kits/shared/ledger-write.md`)
- **T-19 — Episodes: session summary and milestones as validated events.** Session summaries and ledger milestones become validated, redacted events with a stable identity per occurrence. (`skills/knowledge-services/backends/kairos.py`, `skills/knowledge-services/scripts/test_kairos_episodios.py`, `skills/knowledge-services/scripts/fixtures/ledger_hitos/`)
- **T-20 — `episodic-sync.py`: capture, `event_status`, reconciliation and a real episodic test.** The journal and milestones are now sent to external memory, only when the project's capture policy allows it.
- **T-25 — Extensibility test: a second adapter without MCP through the whole cycle.** Verified that any other memory, with or without MCP, plugs in through an adapter without touching the core. (`skills/knowledge-services/scripts/fixtures/memoria_local_backend/memoria_local.py`, `skills/knowledge-services/scripts/fixtures/memoria_local_backend/memoria-local.py`, `skills/knowledge-services/scripts/test_extensibilidad_sin_mcp.py`)
- **T-21 — Episodic delivery step in `/dev-cycle` Phase 6 and in `/retro`.** The cycle close and the retro send the journal and milestones to external memory when it is configured, never blocking.
- **T-22 — Configure external memory.** The documentation shows how to enable Kairos and add another adapter, with or without MCP. It covers the shared delivery engine and the optional capture of session summaries and milestones.
- **T-28 — `ledger-archive.py` archives the evidence of completed tasks in closed phases.** The ledger archiver also moves the evidence of closed tasks to the history, so long ledgers stay under the read cap. (`agent-kits/shared/ledger-archive.py`, `agent-kits/shared/test_ledger_archive.py`, `agent-kits/shared/README.md`)
- **T-23 — Sweep of retired names, multi-runtime and full suite.** Verified that the integration works the same in Claude Code, Codex and OpenCode.
- **T-24 — CA-20 script, full harness and evidence against the real server.** The Kairos integration is verified against a real test server. (`tests/integration/kairos-it.py`, `tests/test_kairos_it_harness.py`, `docs/roadmap/2026-11-26-kairos-memory/testing/kairos-it-real.md`)
- **T-30 — A later clean verdict supersedes the pending gaps of earlier attempts.** A gap fixed and verified by a later clean review no longer blocks archiving or approving the task.
- **T-31 — Installer: atomic writes through Windows junctions.** The installer works on Windows when the user folder or a configuration file goes through a junction (OneDrive, redirected folders). (`install/install.mjs`, `install/manifest-auth.mjs`, `tests/installer.test.mjs`)
- **T-29 — Maintenance: redaction oracle after Kairos phase 10.** Local redaction stays in step with the Kairos privacy checker after its phase 10. (`agent-kits/shared/fixtures/privacy-oracle-copy.py`, `agent-kits/shared/fixtures/privacy-client-copy.mjs`, `agent-kits/shared/fixtures/redaction-cases-copy.json`)

### Changed — `difusion-v4` initiative (2026-12-09)

- **T-01 — The release workflow also prepares the npm publication.** Each release attaches the npm tarball, attests its build provenance and submits that same artifact to npm staging, where a maintainer approves it with 2FA (the package is declared dual-use). A manual recovery path stages an existing release after verifying its attestation.
- **T-02 — A README that explains the value at first glance (EN and ES).** The first screen says what custom-agents does, why it helps, how to install it with the documented commands for each runtime, and shows the demo.
- **T-03 — A reproducible animated demo of the workflow.** The repository includes an animated terminal demo (CSS-only SVG) built from real captured outputs of a sample initiative: request, spec, budget, plan, review with a gap, fix and roadmap status. It regenerates byte for byte.
- **T-04 — The demo video is recorded automatically with VHS.** `python scripts/demo/record.py` records the MP4 and GIF from a versioned tape in an isolated shell, without personal data; the binaries are not committed.

## [4.0.0] - 2026-12-08

### Fixed — `auditoria-astra` initiative (2026-11-24)

- **T-12 — Tests decoupled from a real initiative's ledger and plan.** The repo's tests no longer depend on a real initiative's ledger or plan, so changing its state, closing it or archiving it does not break them.
- **T-01 — qa-gate: a green verdict that contradicted its own results.** The QA gate no longer passes when an individual test failed or when a flaky justification is ambiguous across projects.
- **T-14 — Structured review record.** Reviews are recorded in a structured form, and approving a task no longer depends on interpreting the prose of the review header.
- **T-02 — ledger-write: clean verdict without lens evidence and a stale `Cerrada` date.** A review without lens results no longer closes tasks, and the closing date reflects the latest closure.
- **T-06 — scope-check: renames, paths with spaces and brace budget.** The scope gate no longer lets through renames from outside the scope, accepts paths with spaces and rejects disproportionate brace expansions.
- **T-08 — Console: no re-reading or re-projecting the ledger on every poll.** The console stops re-reading the whole ledger on every poll and uses far less CPU with several tabs open.
- **T-03 — Installer: atomic writes without data loss, and OpenCode uninstall.** The installer can no longer leave a truncated configuration, overwrite a concurrent edit or widen permissions, and uninstalling from OpenCode removes its own entry.
- **T-13 — Journal: turn text is not persisted, only the minimal extraction.** The plugin no longer stores the text of turns: only the decisions and pending items extracted for the journal.
- **T-05 — knowledge-sync and outbox: a unique identity per publication.** Two simultaneous knowledge publications to the same backend no longer cross over or attach the receipt to the wrong batch.
- **T-07 — Publishing: missing mandatory verifier and linked exports.** A release is no longer published when a mandatory verifier is missing, and the exports check rejects links the same way the writer does.
- **T-09 — Hooks: group validation in the linter, and a launcher that skips a non-executable Python.** The linter reports a clear error for invalid hook groups, and the hook launcher skips a Python that cannot be executed.
- **T-04 — jira-sync: idempotent creation after a timeout.** Resuming after an interruption no longer duplicates Jira issues: uncertain creations are reconciled before creating.
- **T-11 — usage-meter: per-session token attribution for simultaneous tasks.** Token measurement no longer attributes another simultaneous session's events to a task, and warns when it can only attribute by project.
- **T-10 — Kit resolution: a single preamble that honours `SHAREDKIT`.** The plugin's recipes resolve their kits from `SHAREDKIT` when it is set, without reporting a partial installation.

### Fixed — `plugin-audit-2`

- Review headers and gap tables recognize task ranges of up to 500 tasks and match IDs to the ledger by number. An unrecognized task cell triggers a lint warning and applies to the review section and every task it cites.
- The usage meter counts project usage in local Codex and OpenCode sessions and flags windows without a measurement. Codex transcript lookup is bounded by the measurement dates.
- The startup notice no longer flags the roadmap's `CALIBRATION.md` and `README.md` as unreadable.
- The duplicate `confluence-pull` command is removed, and the linter watches for name collisions between commands and skills.
- Commands and the security agent say what they actually do: an ADR is proposed rather than written, the implementer implements, and nemesis has a serial fallback.
- Report commands say what they write and use a portable temporary folder; `plugin-panel` only triggers on phrases with a subject.
- The implementer's guardrail also denies `git checkout -- .`, `git restore .` and `git checkout -f`.
- `code-health` finishes in bounded time on large repositories and skips generated directories.
- The PDF handbook is rebuilt by a reproducible generator in the repo, and its check is green again.
- A session whose end coincides with a stalled disk no longer loses its journal entry silently: the capture is queued and the next start reports it.
- `roadmap-sync` no longer rewrites a descriptive Status column in an index, nor derives states from old or oversized ledgers it cannot verify.
- `ledger-write verdict` and `ledger-archive` locate review sections correctly when the ledger contains a code fence before them; previously the offsets drifted and a verdict could land in the middle of a table row.

### Changed

- Each task brief includes the essential TDD rule, so the subagent no longer loads the whole skill.
- The reviewer reads only the lens table it needs, without loading the full adversarial review skill.
- Ledgers warn before they grow too large, can be archived by phase, and reviews read only the current phase.
- Claude Code startup no longer repeats the skill listing. Codex and OpenCode keep it.
- Codex and OpenCode commands that do not dispatch agents no longer include the orchestration header.
- The development cycle's lite profile is now a preset of subagents (sequential, 6,000-character brief, required ledger writer); an existing `perfil: lite` keeps the same brief.
- `/roadmap-metrics` becomes `/roadmap-status --metrics` (same report, `docs/roadmap/metrics.md`); the `llm-pipeline` and `data-collection` skills become references of `backend-practices`, and `confluence-pull` becomes the pull mode of `confluence-publish`, which inherit their triggers. 14 commands and 31 skills.
- The training-data-services skill now exports closed cases after the fact (`export-cases.py`: deterministic JSONL with request, brief, commit references, review verdicts and the steps and tools of each runtime's local transcript, never reasoning); Gold is an optional human `gold.jsonl` bound to the case hash. Live case capture and the `training` capability are retired: an old `training.json` only gets a `/doctor` warning.
- Agents say where to read each skill (`skills/<x>/SKILL.md`) and behave the same in the three runtimes.
- `plugin-dev` is now `project-extensions` and works in any project: it creates your own agents, skills, commands, hooks, tools and MCP for Claude Code, Codex and OpenCode.
- Agent, command and skill bodies no longer repeat their own description; `/dev-cycle` loads its closing ritual only when it reaches that phase; each agent and command resolves its kit once; knowledge and capability fragments are read only when they apply; the implementer loads a short core and reads the classic flow only without a brief; generic agents no longer load rules that only apply to the plugin's own repository.
- Tasks move by themselves through In progress, In review and Done in any runtime, and the dashboard shows it live; the plugin keeps every initiative's ledger, plan, spec and index up to date, and the panel shows the real phase.
- `ledger-archive --fases-cerradas` archives the reviews of a closed phase without losing each task's verdict.
- The fast track closes without a retro interview.
- Hooks add less latency per prompt and per edit, and run and are tested through the same launcher (the unused shell scripts are gone).
- CI is about 2.5 times faster: pytest runs in parallel and no suite runs twice.
- The installer checks in a single place that every path it writes or deletes stays inside its destination; what it installs does not change.
- Technical memory search no longer keeps an SQLite index that did not speed anything up.
- The panel server keeps only the transport and plan review; the console, the served panel and the exported copy sanitize through a single module.
- Every test is named after what it checks, not after the initiative that created it, and a gate keeps it that way.

### Removed — BREAKING CHANGE, major version (4.0.0): the Kwipu and Graphiti backends are retired (`plugin-audit-2`, 2026-11-19)

- **Breaking change.** The plugin no longer bundles the Kwipu (`markdown-export`) and Graphiti adapters, `kwipu-project-add.py`, their guides and examples, nor the `kwipu`/`graphiti` capabilities of `/setup` and `/doctor`. A `taxonomy.json` that still declares them is not an error at load time: `knowledge-sync.py --backend <id>` exits with code 2 and the same «no adapter found» message as any other `type` without an adapter, and `/doctor` shows no row for them. The default taxonomy template now declares no backends and no `routing`.
- **What does not change.** Local memory (`docs/knowledge/`: ADR, gotchas, lessons, `approved/`, curation, journal and `knowledge-find.py`) works exactly as before, with no service. The `knowledge-services` framework stays — adapter loader by `type` with the six-function contract, closed `routing`, `knowledge-sync.py`, the recovery outbox and the capability registry — **with no bundled adapters**: a project can plug in a backend of its own.
- **How to migrate.** If you used neither service, there is nothing to do. If you did: keep working with local memory only (remove the `kwipu`/`graphiti` backends and their `routing.<id>` keys from `.claude/knowledge-services/taxonomy.json`, or leave them: they no longer publish anything), or write an adapter for the memory service you prefer and load it from `backends/<type>.py` or with `--backends-dir` (there is a test adapter in `skills/knowledge-services/scripts/fixtures/`). `kairos install` is one option among others, never a requirement. Data already published (the `kwipu-export/` folder, the Graphiti graph) is not touched.
- **Recover the code.** Both adapters live in git history: tag `v3.3.0` (commit `fb3bb37`) and commit `21ad63f` of the `plugin-audit-2` branch (just before the removal). The Graphiti MCP client is `ClienteMCP` in `skills/knowledge-services/backends/graphiti.py` at that commit; it sends no `Authorization: Bearer` header.
- The «no hook makes network calls» regression suite is now `tests/test_hook_network_egress.py` (the Graphiti-specific checks were dropped); the plugin panel no longer reads adapter manifests and lists the declared backends with the date of their outbox.
- The memory backend loader no longer keeps a list of retired backends: a `type` without an adapter always gets the same notice, and the plugin panel shows every declared backend as configured or disabled.

## [3.3.0] - 2026-11-10

### Fixed — `plugin-audit-remediation` initiative, phase 1: security and data loss (2026-11-09)

- The Jira worklog no longer loses the hour bank: a state file with a BOM is read, an unreadable or mistyped one stops the run without writing, saves are atomic, and future dates, negative or non-finite hours and invalid config numbers are rejected. `usage-meter.py` no longer overwrites an unreadable `usage-state.json`: `start`/`close` exit 3 without writing and measurement degrades to an estimate, and `/doctor` shows ⚠️ with the fix.
- The QA gate no longer turns green when every test was skipped; a `results.json` with a BOM or an unexpected shape now gets a clear red verdict instead of a traceback.
- The `npx` installer no longer runs a `claude`/`codex` launcher planted in the current directory, stops a provider instead of rewriting an unreadable JSON file it has to merge, uninstalls the remaining providers when one manifest cannot be verified, accepts a linked HOME or dotfiles while still rejecting links inside the project with a dedicated error, copies the same files from a clone as the npm package, and warns when it writes an absolute path into shareable project configuration. CLIs and hooks are launched with `NoDefaultCurrentDirectoryInExePath=1`, so a `node.bat` planted in the project is never run by an npm shim.
- Graphiti traffic, which only targets local or private hosts, no longer goes through `HTTP(S)_PROXY` or the system proxy.
- Implementation is always dispatched to the native `implementer` identity, also in the `lite` profile and with fresh subagents, so its native guardrail applies.
- The gates fail closed: when the diff cannot be evaluated in `auto` mode the security and performance lenses are enabled, and the implementer guardrail now denies `git reset --hard`, forced `git clean`, deleting remote branches, `git branch -D` forms and `git stash drop|clear` (long options by any prefix), plus git configuration outside a short allowlist (inline `-c`/`--config-env` and `git config` writes only for `user.name`, `user.email`, `core.quotepath`, `commit.gpgsign` (only set to true), `init.defaultBranch`, `color.*`, `advice.*`, so `alias.*`, `include.*`, `core.editor` and the like are denied) and `GIT_*` (including `GIT_CONFIG_*`), `HOME` or `XDG_CONFIG_HOME` variables on commands that run git. It prevents accidents and known forms; it is not a sandbox.

### Fixed — `plugin-audit-remediation` initiative, phase 2: documented features that did not work (2026-11-09)

- Session start quotes the latest journal entry again even with several active initiatives or more than 1 MiB of ledgers, groups the initiatives at 100 % that only await `/retro`, drops opaque status lines and absolute paths from the block, and Claude Code also reinjects context after `/clear`.
- The `/dev-cycle` quick path can close QA: the light ledger declares the no-UI marker and `qa`/`coverage-check` accept it, the implementer works without `improvement-plan.md`, Lens A requires the RED evidence when TDD is on, and quick-implement finds the method in Codex too.
- The dashboards list the newest initiatives first and say how many old ones were left out; progress of large ledgers comes from their summary table instead of a false `too_large`; the console can continue or review plans with large ledgers or without `improvement-plan.md`; a plan created while the panel runs gets its page.
- The session index shows the cycle pieces first (planner, qa, reviewer, tdd, `/setup`, `/work-resume`…) instead of trimming alphabetically, and honours `sesion.indice: false` when `dev.json` has a BOM.
- Scope check, QA coverage and the Jira export split the ledger like ledger-lint: an example inside a code block or a notes section no longer widens the scope or creates phantom tasks, and the whole Verificación sub-list reaches Jira; ledger-lint ignores a quoted summary and rejects a ledger state outside the vocabulary.
- "Continue" after the third review attempt is now an executable path: `ledger-write.py review --attempt 4 --new-cycle-ok "<quote>"` opens a new bounded cycle with the user's OK quoted in the header; task commits have a single owner and procedure (implementer P4), which phase 6 only verifies.

### Fixed — `plugin-audit-remediation` initiative, phase 3: process performance (2026-11-10)

- Session start opens each ledger and the meter state once and reads the technical memory once for all its queries: half the time with the same output; `usage-state.json` no longer grows with every transcript (from 4 MB to ~100 KB) without changing any measurement.
- Hooks start fewer processes on Windows: when a subagent finishes the state is computed in one Python and not repeated if unchanged, each user turn is captured without loading the whole journal, and no hook starts a second Python just to close an empty job.
- The served panel no longer recomputes progress on every poll nor keeps other routes waiting while it does, and the console only starts the native-session CLIs in the Sessions view, further apart while nothing changes, remembers the installed runtimes and puts a deadline on the review-summary read.
- The gates run faster with the same results: scope-check checks the disk once per pattern, archiving large ledgers and code-health no longer walk every character, a task brief validates the ledger without starting another Python, and the statusline only starts Python when the roadmap changes.

### Fixed — `plugin-audit-remediation` initiative, phase 4: token consumption (2026-11-10)

- Roles no longer re-read the capability selection or the integrations at every dispatch: the orchestrator resolves them once per cycle and tells each role («sin integraciones» when there are none), and the task brief says so.
- The full `/dev-cycle` flow and `/doctor` load far less text by default: the visual plan review recipes and the internal `/doctor` notes live in their own reference (shipped with the kit to every runtime) and are read only when needed, and `scope-check` prints its own remedy instead of two prompts repeating it. The quick path still saves at least 6,000 estimated tokens.
- The session start block and every task brief carry the active kit path, single-quoted so a directory name cannot run anything when the line is pasted into Bash (the roles' resolution recipe respects it and the orchestrators pass it in every dispatch), so a subagent without `CLAUDE_PLUGIN_ROOT` no longer runs the lookup `find`.
- OpenCode reuses the session context, one slot per session, until what it quotes changes (no per-event or 30-second recomputation, and turn ends or journal rewrites that leave the quoted lines intact no longer recompose it), and only agents with the `Agent` tool receive the instruction to delegate in the Codex and OpenCode exports.
- Minor fixes: the review docs name Lens D and the global guard of ADR-023; shipped pieces no longer cite memory paths that do not ship; the console cookie is scoped by port, seven more error codes have a message and the chat announces only its new messages, in a live region of its own; `release.py` blocks on a pending `.MANUAL-COPY`; `ledger-lint` warns about completed tasks without `RED:` when `tdd: true`; journal sessions recovered late are no longer attributed to the current initiative; `/doctor` warns when `node` is missing; the statusline cache works with 8.3 short paths.

## [3.2.3] - 2026-11-09

### Fixed — plugin root resolution and doctor (2026-11-09)

- Commands, skills and agents no longer run scripts from an old plugin version, a test fixture or a temporary copy. Every lookup first tries `${CLAUDE_PLUGIN_ROOT}`, which Claude Code substitutes with the running version in command, skill and agent content. Without it, the lookup finds the bundle root by its marker `agent-kits/shared/ledger-lint.py`, which only exists in a real bundle. It walks the roots one at a time (project, then this plugin's marketplace caches, then the user roots), each bounded to the real install layout, and stops at the first hit. Within a cache it picks the highest version; the marketplace clone, `synced/`, `.staging/`, `plugin-install-*` and `temp_git_*` copies are left out by depth or root, and Claude Code jobs and worktrees under each root are excluded. With no hit the variable stays empty, so existing empty checks keep warning, and the pieces used to develop the plugin itself prefer the working copy. Before, a bare `head -1` returned the first match on disk: on this kind of machine the oldest cached version, a synced 1.21.0 copy or a review mutant.
- The PowerShell recipe of `/dev-cycle` (Codex on Windows) follows the same rule. The agents and commands generated for Codex and OpenCode put their own runtime's roots first; skills ship untranslated and keep the Claude Code order. The portable package from `scripts/export-skills.py` resolves its own kits. `tests/test_plugin_root_resolution.py` runs every case in bash and PowerShell over a realistic three-runtime install. The quick `/dev-cycle` path still saves 6,012 estimated tokens, as before (minimum 6,000).
- `/doctor` no longer reports `alcance` in `.claude/dev.json` as an unknown key, and it validates `alcance.excluir` the same way `scope-check.py` does.

## [3.2.2] - 2026-11-06

### Fixed — `external-session-discovery` initiative (2026-11-06)

- **T-01 — Bounded native JSON capture.** Enforce output size, deadlines and successful exit while closing only transport-owned helpers.
- **T-02 — Discovery across all three runtimes.** Find external Claude and OpenCode metadata while preserving Codex exact-cwd discovery; never start turns, adopt sessions or take over external chat.
- **T-03 — Honest session counts.** Distinguish incomplete empty reads and failed refreshes from confirmed zero, retain native-identity deduplication and document local scope in English and Spanish.
- **T-04 — Validated delivery.** Record complete regression CI, fresh independent reviews and Claude CLI triage without claiming validation on the user's other computer.

### Fixed — `nemesis-remediation` initiative (2026-11-06)

- **T-01 — Safe Atlassian views.** Render provider metadata as text, serialize bounded configuration and keep roadmap labels inside one JQL literal.
- **T-02 — Secure PDF defaults.** Keep Chromium sandboxed, disable JavaScript and network resources by default, document explicit exceptions and preserve atomic output.
- **T-03 — Scoped CI privileges.** Pin actions to complete SHAs, limit model secrets to consuming steps and separate read-only release builds from publication.
- **T-04 — Verified optional tools.** Install reviewed versions and commit archives with hashes and safe extraction; preserve unmanaged or modified installations, including under force.
- **T-05 — Regression and delivery evidence.** Record independent review, complete reference CI and bilingual migration guidance; no npm publication or release.

### Fixed — `audit-remediation` initiative (2026-11-05)

- **T-01 — Installer ownership.** Verify ownership before modifying files, separate shared caches from project instances, and recover interrupted profile copies through authenticated private staging.
- **T-02 — Hooks and task briefs.** Confine documentation markers to docs and retain nested acceptance criteria and related design context.
- **T-03 — Ledger, scope and retrospectives.** Preserve Unicode paths and permissions, detect concurrent changes, and provide bounded history continuation.
- **T-04 — Publication and curation.** Revalidate queued publications and projections, enforce mandatory exclusions, and preserve declared knowledge origin.
- **T-05 — Native sessions and console.** Recover failed turns and control concurrent sends, process cleanup and buffer sizes.
- **T-06 — Portable exports and interoperability.** Ship the matching capability catalog and reject linked destinations before writing.
- **T-07 — Jira and worklogs.** Redact comments and bind generated worklogs to the project's root and configuration.
- **T-08 — Capabilities and journal.** Guard journal I/O and preserve retries for temporary Windows file locks.
- **T-09 — Contracts and documentation.** Align agent contracts and bilingual guidance, and declare npm dual-use functionality.
- **T-10 — Regression verification and delivery.** Document reproduced regressions, Claude-assisted and independent reviews, and reference CI results with platform limits.

## [3.2.1] - 2026-11-05

### Fixed — `npm-payload` initiative (2026-11-05)

- **T-01 — Corregir la allowlist con regresiones sobre el tgz** The npm artifact includes the model projection exporter and all PDF editions linked from its README. (`package.json`, `tests/test_npm_payload.py`)
- **T-02 — Documentar y validar la entrega** Bilingual publishing guidance distinguishes GitHub releases from npm publication and verifies the actual tarball before publishing. (`docs/INSTALL.md`, `docs/en/INSTALL.md`, `docs/roadmap/README.md`)

## [3.2.0] - 2026-11-04

### Added — `user-handbooks` initiative (2026-11-04)

- **T-01 — Redacción y fuentes verificadas** Detailed Spanish handbooks for subscription efficiency and evidence-based workflows. (`docs/guides/subscription-efficiency.md`, `docs/guides/quality-playbook.md`)
- **T-02 — PDF e integridad editorial** Modern standalone PDF editions with rendered workflows and navigable contents. (`output/pdf/guia-uso-eficiente-claude-codex.pdf`, `output/pdf/guia-resultados-calidad-custom-agents.pdf`, `output/pdf/guia-*.manifest.json`)
- **T-03 — Distribución y cierre** Indexed and verified user handbooks alongside the token efficiency implementation.

### Changed — `token-efficiency` initiative (2026-11-04)

- **T-01 — Verified source receipts** Fresh and stale source bytes distinguished without project writes. (`agent-kits/shared/source-snapshot.py`, `agent-kits/shared/test_source_snapshot.py`)
- **T-02 — Compact PM instructions and conditional procedures** Role boundaries, approval gates, canonical formats and original moved procedures preserved.
- **T-03 — Context source measurements** Comparable source footprint reports distinguish eager content, references and estimated tokens. (`agent-kits/shared/context-footprint.py`, `agent-kits/shared/test_context_footprint.py`)
- **T-04 — Documentation distribution and validation** ES/EN docs, portable closure, console checks, review and regressions verified.
- **T-05 — Quantified token scenarios and concise shared policies** Quantified PM input estimates include shared policy loading; detailed receipt guidance stays conditional with an executable portable closure.

## [3.1.0] - 2026-11-03

### Added — `second-brain-foundation` initiative (2026-11-03)

- **T-01 — Configuración, formato y origen de las propuestas** Los proyectos pueden exigir formato y declarar quién aporta contenido a cada categoría de conocimiento. (`agent-kits/shared/knowledge-taxonomy-local.py`, `agent-kits/shared/knowledge-curation-rules.py`, `agent-kits/shared/knowledge-curation.py`)
- **T-02 — Plantillas externas y revisión de carpetas** Una skill guía la creación de categorías y plantillas del proyecto; un comando revisa sus carpetas de entrada y prepara candidatos con fuentes. (`skills/knowledge-category-template/**`, `commands/knowledge-category-check.md`, `agent-kits/shared/knowledge-write.md`)
- **T-03 — Ejemplos, documentación, catálogo y regresiones** Documentación y ejemplos explican categorías humanas, de agentes y mixtas, con plantillas propias y destinos configurables.

## [3.0.2] - 2026-11-03

### Fixed

- Normalize CRLF/CR in documentary read projections exactly as the exporter does, while preserving raw canonical file SHA bindings; mixed-newline approved documents no longer fail with a false manifest mismatch.

## [3.0.1] - 2026-11-03

### Fixed

- Verify Kwipu's native frontmatter hashes and declared identity metadata without collapsing conflicting chunks by filename; missing hashes are incomplete rather than success. Explicitly warn when Graphiti has no local publication evidence while preserving authorized external-group reads. Require explicit external index regeneration in the Kwipu remedy.

- Preserve approved `title` and `tags` in Kwipu Markdown frontmatter, including quoted YAML values and Unicode. Include present metadata in the semantic hash and documentary read projection: existing exports with metadata are rewritten once, then remain idempotent. Rebuild the external index to expose the new fields; entries without either field keep their historical hash.

- Discover external Codex project sessions as read-only metadata with explicit scope, partial results and a deduplicated session count. Rename navigation to Activity and group received signals by reported agent/session identity, keeping tools as operations. Add execution details with observed time, up to 150 recent operations and explicit missing hook token/cost data; explain opt-in capture and status limits in the ES/EN visibility guides.

## [3.0.0] - 2026-10-31

### Changed — `memory-integrations` initiative (2026-10-31)

- **T-01 — Separate service delivery and selection** External memory services move to memory-integrations; local curation and recovery remain in core without a backend dependency.
- **T-02 — Use the common integration port** Backends use common bindings without duplicating taxonomy, routing, curation or outbox ownership.
- **T-03 — Explain and verify each workflow** ES/EN workflows and the PDF cover Kwipu, Graphify and Graphiti, including authorization, recovery and publication/read limits.

### Changed

- One local control center serves explicitly registered projects on a common port, with isolated native sessions/chat, human decisions, plans, task kanbans, notes, activity and local memory. Native capabilities and Desktop limits are explicit. (`control-center`)
- Rebuild the bilingual handbook around 27 explained workflows and real Mermaid diagrams, preserving advanced references and complete examples. Ship a navigable 126-page Spanish PDF and a source verification manifest. (`handbook-readability`)

- Added version-aware Go implementation and testing guidance to stack-practices, with explicit project selection and shared criteria for all delivery roles. (`go-stack`)

- Added module/profile selection, protected selective delivery and project-local integration ports. Jira/Confluence are optional adapters; project providers remain open. (`modular-integrations`)
- Decoupled core lifecycle events from provider calls and added a detailed bilingual handbook with core, Atlassian, Redmine and customization workflows.
- Breaking change preparation: explicit project roots for Jira opt-ins; modified portable packages are preserved instead of regenerated in place.


### Fixed

- Keep the core workflow entrypoints visible when a larger catalog is truncated in the startup index, without raising context limits.

- Give owned Codex hooks descriptive names in the hook browser and document how to review changed plugin contents; preserve commands, timeouts and native trust requirements.

### Added

- Version-aware guidance for Laravel, Symfony, Next.js, .NET/C# and C; exact dependency detection for the three web frameworks and explicit C/.NET selection.

- Six optional skills for voice profiles, editorial production, relationship planning, competitive analysis, LLM pipelines and data collection, with a shared external communication contract. (`pending-skills-integration`)

## [2.3.0] - 2026-10-30

### Added

- Offer an opt-in lite profile with sequential implementation, a required ledger writer and complete briefs up to 6,000 characters; retain sequential fresh review, selected TDD, QA, coverage and Knowledge Gate.

- Diagnose declared, observed or unknown local model context in Codex/OpenCode, including owned agent overrides; optionally inspect loaded Ollama models through a bounded loopback-only probe without redirects, inference or downloads.
- Write ledger states, RED evidence and review headers through a shared parser, cooperative lock and atomic replacement; preserve concurrent evidence, encoding and POSIX permissions, with a read-only preview and explicit stale-read rejection.
- Select Ollama models per agent through an explicit project config and owned Codex/OpenCode projections. Preserve canonical exports, native caches, consumer edits and Claude defaults; retain provider inheritance and diagnose unsupported effort.

Release validation (`plugin-optimization`): automated Linux CI, independent review and the Python changed-file coverage gate passed. The real Ollama test is deferred at the user’s request; real local inference and model quality remain unverified.

## [2.2.0] - 2026-10-30

### Changed

- Share one content read per file across review-lens selection, preserving C/D decisions, reasons, exclusions, binary detection and bounded UTF-8 reads.
- Preserve standard MultiEdit paths in documentation and ledger hooks, show the next ledger when the first progress message is repeated, and scan long minified lines in linear time.
- Load dev-cycle phase details on demand from its private kit, retaining common quality gates, visual-review recipes and Jira/knowledge ownership across native adapters.
- Compose SessionStart context in one Python interpreter across all three runtimes, retaining journal recovery, context order and limits, with the direct shell entry still available.
- Load governed-memory reading instructions only when the consumer has `docs/knowledge/`, retaining role queries, plugin estimation doctrine, journal and code-context rules.
- Ledger edits share one Python hook and one parse for lint and progress, retaining lint messages and atomic progress debounce across concurrent calls. Separate legacy wrappers remain available; the panel recognizes both complete OpenCode handler versions.
- Documentation edits create the pending-sync marker directly in Node across all three runtimes, preserving exclusions and avoiding Python/shell startup. Invalid inputs and unsafe existing markers report a diagnostic without blocking edits.

## [2.1.0] - 2026-10-29

### Changed — Plugin optimization, phase 1

- **T-01 — Hook and token benchmark.** Adds versioned fixtures, disposable projects, discarded warmup and structured failures; reports latency variability and estimated tokens. Defers execution-only imports in the cleanup helper.
- **T-02 — Native guard prefilter.** Avoids Python for exact unprotected identities while retaining protected evaluation and conservative fallback. Reports the measured improvement without a minimum percentage for F1.
- **T-03 — Startup and prompt capture.** Declares a 30 s SessionStart timeout and uses isolated Python for capture, preserving redaction and privacy opt-outs.
- **T-04 — SQLite temporaries.** Removes old regular files only for confirmed dead owners, keeps recent files and live or uncertain owners, and cleans both owned files after rebuilds.
- **T-05 — Statusline startup.** Uses one isolated Python on a cache miss and none on a valid hit, preserving formatting and avoiding WindowsApps aliases.
- **T-06 — Smaller catalog.** Keeps all 52 descriptions within 600 characters and preserves activation literals and full scope; saves over 3,200 estimated fixed tokens. The development skill stays within 200 lines with its detail in a reference.

### Fixed

- **T-07 — F1 validation and redaction.** Strengthens priority and process-termination tests, skips redundant redaction scans, and aligns validation inventories while preserving runtime deadlines.

- **OpenCode V2 discovery.** Reads nested MCP servers and declared disabled states, plural agents/commands, and both supported skill forms. Preserves V1 overrides and mixed-source conflicts while excluding timeout options and auxiliary skill folders from the inventory.

## [2.0.1] - 2026-10-27

### Changed — closing `catalog-capabilities` and `project-specialization`

- **`catalog-capabilities` closed (15/16, T-12 cancelled).** Its integrated work already shipped in 2.0.0; the ledger, spec and roadmap index now reflect that, with a retro and a calibration row. Manual multi-client continuity, Edge UI and the memory benchmark stay out of scope.
- **`project-specialization` closed with F1 only; F2 cancelled.** `project-extensions` (`project-pieces.py`, `/work-context`) already covers reading the `.claude/pieces.json` registry and discovering project pieces in all three runtimes, so the former specialize command, registry writing, project scan, collision gate and `export-interop.py` project mode will not be built. `docs/SPECIALIZATION.md`, `FLOWS.md` §6d and `ROLES.md` (ES/EN where mirrored) now describe only what exists.
- **`lint_plugin.py` drops the `PIEZAS_PLANIFICADAS` / `COMANDOS_PLANIFICADOS` tolerance**: nothing planned is left to tolerate, so a doc citing a non-existent piece is flagged again.

### Fixed — plugin linter citations

- **`lint_plugin.py` no longer flags `/skills` or a URL path as a missing command.** `/skills` is native to Claude Code and Codex, and the Kwipu adapter reference now cites its health URL in full. The linter is back to the 3 warnings of `master`. (`scripts/lint_plugin.py`, `tests/test_lint_plugin.py`, `skills/knowledge-services/references/kwipu-adapter.md`)

## [2.0.0] - 2026-10-22

### Added — `panel-redesign` initiative, phase 1 (foundations)

- The panel bundles Chart.js 4.5.1 unmodified, with its MIT licence and a provenance file; a test checks its fingerprint and that no other copy exists. A browser spike (Chromium and Firefox, served and `file://`) confirmed the exported pages can load it under `script-src 'self' file:` with no CSP violation and no network request.
- New `redact.anonimizar` primitive strips the project path, home directory, system user and e-mails from panel output before it is shown or exported.
- Dashboard JSON/Markdown and the panel catalogue JSON are pinned by golden tests, so the panel redesign cannot change them unnoticed.
- `build_panel.py --export <dir>` writes a seven-page site with a shared accessible menu, a WCAG 2.2 AA palette, charts that always come with an equivalent table (missing data shown as "sin datos", never 0), bundled Chart.js with its licence and an `export-manifest.json`. The export needs no network, strips paths, user name and e-mails, and never overwrites files it does not own.
- The panel's Catalog page gathers the catalog, extensions, workflow and source notes, with a pieces-by-type chart and its equivalent table; the Diagnostics page keeps the doctor snapshot with the same rejections and filters, without running doctor.
- `roadmap-dashboard`'s JSON projection is now a pure function (`vista_json`) the panel reuses, with byte-identical `--json` and `--md` output.

### Changed — `panel-redesign` initiative, panel export

- `build_panel.py --html` is replaced by `--export <dir>`; `--json` and `--serve` are unchanged.
- The local panel server serves the seven pages and their assets from a closed allowlist under a strict CSP, with a per-start nonce on every script and no disk reads per request; if Chart.js is missing or altered, pages fall back to tables. The live progress, memory, activity and plan-review scripts load as files on their own page, and the single-page template is gone.
- `roadmap-dashboard` no longer generates HTML and only computes portfolio data (`--md`, `--metrics-md`, `--json`); `/roadmap-status` writes `dashboard.md` and exports the multi-page panel to `docs/roadmap/panel/`, never deleting an old `dashboard.html`. `plugin-panel` is now the only dashboard, and the panel guide documents the seven pages, both modes, each mode's CSP and the provenance of the bundled Chart.js.

### Added — `panel-redesign` initiative, phase 2 (home, initiatives and plan)

- The served panel offers the roadmap portfolio (spec state of each initiative, completed tasks, real vs estimated hours and cost, provenance and alerts) with the same figures as the dashboard and the progress report.
- The Home page shows how many initiatives are in each spec state, the overall task progress and real vs estimated cost with its provenance.
- The Initiatives page is a read-only kanban with one column per spec state; each card carries date, tasks, hours, cost, provenance and its alerts in text, and links to its Plan. Two charts, hours and cost per initiative, each come with their table; initiatives without data appear in the table as "sin datos" and not in the bars.
- The static copy now says it is a static copy and how to see it live (`/plugin-catalog --serve`).
- `agent-kits/shared/ledger-view.py` is a read-only projection of a `tasks.md` for views: tasks with phase and state (unknown states listed apart with their literal), AI/supervision/human hours real vs estimated with their provenance (`—` is `null`, never 0), criteria with their checkbox, `Verificación` (capped at 2,000 characters) and its output, dependencies, closing date, an «archived» mark for tasks with history in `execution-history.md` (never read), and the latest review with its open gaps. It reuses the `ledger-lint.py` parsers and the 256 KiB bounded read.
- Tasks may carry an optional `- **Cerrada**: YYYY-MM-DD` field written when they are marked `completado`; `ledger-lint` validates only its format (a real date) and that it is not earlier than the ledger creation date, and ledgers without it validate as before.
- Every initiative with a plan gets its own Plan page (`plan-<id16>.html`) with a read-only kanban: one column per ledger state, an «unrecognised state» strip with the literal, and a card per task with phase, AI hours with provenance and open-gap count. `plan.html` lists every plan, the Initiatives card link no longer returns 404, and the static export writes one page per plan.
- `api/plan-<id16>` and `api/plan-<id16>-<T-XX>` serve the kanban and the task detail (under 64 KiB, trimmed with an explicit indicator, text scrubbed by the single panel scrubber). Opening a card with a click or Enter shows description, criteria, verification and its output, dependencies, latest review with open gaps and the archived mark; focus moves to the detail, Escape or «Cerrar detalle» closes it and returns focus to the card, and both are announced in a live region.
- The panel scrubber no longer splits the redactor's `[secreto redactado]` mark when cutting text.
- The Plan page shows progress per phase and real vs estimated AI hours per phase and per task, each chart with its equivalent table and the «(medido)»/«(estimado)» provenance; missing data reads «sin datos», never 0.
- The Plan draws a burndown of pending tasks only when every completed task has a closing date; otherwise it says how many are missing and draws no partial chart.
- When served, the Plan board refreshes every 5 seconds and moves cards without closing the open task or losing focus; on a network failure it keeps the last view with a warning.
- `plan-review.py` gains a read-only `summary` operation that returns the review state (none, pending, changes requested, approved, outdated, unavailable) of several initiatives at once without creating or modifying anything under `.claude/plan-review/`.
- The panel server can open a plan review for any initiative from the Plan page (`POST api/review-open/<id>`) and publishes the review state of every initiative (`api/review-summary`, `api/review-current/<id>`), with the same token, `Origin`, CSP and 16 KiB limits as before; the browser can only open `requested-review`, never `plan-ok`.
- New opt-in `--review-panel` flag (needs `--serve --project … --review-state-root …`) turns on plan review from every Plan page; `--review-initiative` keeps working as before, the exported copy never carries review controls, and Plan explains how to enable it.
- From the Plan page you can open a plan review, comment per section and decide; each initiative's review status shows as text on its Initiatives card and in the Plan header, with the agent's replies under each comment.
- Documented the Home, Initiatives and Plan pages, the `Cerrada` ledger field and plan review from the panel (`--review-panel`), with the new contract edges E56–E58.

### Added — `panel-redesign` initiative, phase 3 (live agents)

- Live-agents history is computed with pure rules: after 60 s without a signal a run is «sin señal reciente», never an inferred «finished».
- Tool events from Claude Code, Codex and OpenCode are recorded in a bounded ring (500 events or 256 KiB, 24 h) written only with `sesion.actividad: true`; each event is attributed to its task only by the exact meter command, never by free text, with a 5 s quarantine after each window change.
- Argument summaries are whitelisted and redacted (the redactor now also masks `Authorization: Basic …`), with no absolute paths, usernames or emails; the writer cleans up its own orphaned temporaries.
- Live agents receives one event per finished tool call (failed ones too in Claude Code) without making the tool wait: the hook runs in the background in Claude Code and Codex.
- Without `sesion.actividad: true` the activity hook no longer starts Python: it exits in about 80 ms instead of nearly a second.
- In OpenCode, Live agents also receives one event per finished tool call, without making the tool wait and sending the capture process only what the summary needs.
- The served panel offers two new activity reads: the list of runs with their recent events and one run's timeline (its last 150 events), always within 64 KiB and with scrubbed text.
- New Live agents view in the served panel: one row per run (runtime, role, start, duration, last tool and state) and, when opened, its timeline with the attributed task or «sin atribuir»; it says what each runtime does not provide and that capture may have gaps.
- Home shows, in the served panel, the latest activity events (agent or session, runtime, tool, task and how long ago) with a link to Live agents; with capture off it says how to turn it on, and the exported copy warns that activity exists only when served.
- The panel inventory (`--json`) declares the new per-tool activity registrations in the three runtimes, and a privacy test checks that neither the history, the activity responses nor the exported copy carry the home path, the username or emails.
- The documentation explains Live agents: how to turn on tool capture, what it records and what not, its caps, how to delete the history by hand and what each runtime provides.

### Fixed — `panel-redesign` initiative, phase 3 review

- The redactor (activity summaries and the session journal) also masks secrets in prefixed variables (`DB_PASSWORD=`, `API_TOKEN=`, `AWS_SECRET_ACCESS_KEY=`, `PGPASSWORD=`), `curl -u user:password` and `mysql -p<password>`.
- A burst of parallel tool calls no longer loses most of its events while the history is being written; Codex MCP tools make a single write attempt with no retries; the `apply_patch` summary no longer burns CPU on very long lines; OpenCode records the tool event before the post-tool notifications.
- Home's «Actividad reciente» resumes refreshing when the tab becomes visible again, and the activity API validates the history without reloading a module per event.
- The redactor masks a `curl`/`mysql` credential wherever the program appears earlier in the same command: after `sudo`, `--`, `timeout` or `$(`, inside quotes (`sh -c "…"`, `ssh host '…'`) and when a prose apostrophe opens a stray quote; an option value that contains a program name is no longer mistaken for the program.
- Lifecycle signals keep priority over a burst of tool events, and on macOS/BSD and over NFS they no longer block on their own lock: both bytes of `.lock` use one-byte `lockf` (Windows unchanged).
- The Memory page's selected-entry and relations panels are named regions, so screen readers accept their label (WCAG 2.2 AA, axe clean on all seven pages).

### Added — `panel-redesign` initiative, phase 4 (memory, catalog and diagnostics)

- The Memory page shows a chart and a table of entries by type (ADR, gotcha, lesson) and state, with a keyboard-operable area filter, served by a new `api/memoria` (GET, under 64 KiB); `api/memory` is unchanged.
- Memory adds a read-only curator inbox (pending, changes requested, rejected and approved candidates), a timeline with succession chains that marks as «vigente» the entries in force today, and a small SVG graph of one entry and its one-hop relations, the same edges as `knowledge-find.py --related --json`, with an equivalent keyboard-navigable text list.
- Memory says what was published to each backend (Kwipu, Graphiti) from local files only, with no network and never using `mtime` as a date, and shows recent journal sessions with their continuity, redacted and labelled «citas, no instrucciones».
- The Catalog adds an accessible breakdown by type, origin and runtime that follows every filter, with keyboard and mouse; `build_panel.py --json` stays byte-identical to its golden.
- Diagnostics shows each check with its verdict as text (OK, warning, error) next to the icon, its date and scope, and a summary with the counts; with no report, or a rejected one, it gives the reason and the exact command to generate it.
- Documented the Memory, Catalog and Diagnostics pages, the `api/memoria` endpoint (read-only, under 64 KiB, no network) and the rule of showing «sin datos» instead of widening hotspot contracts (CONTRACTS E59–E60).

### Fixed — `panel-redesign` initiative, phase 4 review

- Memory page: personal data in initiative and successor labels is anonymized like the rest of the panel; the journal and relation lists say when they are incomplete instead of claiming there is nothing; the backend link is offered only for local hosts; the last publication reads «al menos» when the listing is truncated; one malformed entry no longer blanks the whole page; and `api/memoria` is computed in the background so the page no longer stalls.

### Fixed — Agent activity store

- An orphaned `.tmp-*` file left by an interrupted write no longer makes activity capture and reading fail with `invalid_state` forever: up to 8 are tolerated (more gives `state_budget`), none is read or deleted, and any other unexpected name is still `invalid_state`.

### Fixed — `panel-redesign` initiative, phase 2 review

- The panel's portfolio, review and task-detail endpoints now reuse their answers until the ledger or review state changes, review summaries cover projects with more than 64 plans, the static export no longer re-projects each ledger per task, and ledger ranges such as `T-01..T-15` count for every task in them.
- Panel: reviewing a stale plan version now requires loading the current one before deciding; "Load current version" keeps focus; Escape inside a review field no longer closes the task detail; a failed review summary keeps the last good state with a notice; a missing review reads "not available".
- `ledger-lint` reads the `Estado` and `Fecha` header rows in linear time, so a crafted `tasks.md` can no longer stall the panel; a review summary whose deadline runs out returns what it already read as `partial`.
- Panel review actions (refresh, save, submit, open) show at once in the current review and the card summary, and "Load current version" keeps keyboard focus; ledger range expansion has a global budget with an explicit warning; a full review registry neither writes before answering 429 nor evicts the orchestrator's write entry; cache signatures cover file content, so a same-mtime `[ ]`→`[x]` edit shows at once.
- The portfolio and plan caches sign file contents with the panel's protected read (no symlinks, no FIFO hangs, capped bytes) and hit on the real 10 s poll; the Plan shows an "unexpanded task ranges" warning; 1,000-task ledgers project in under 2 s; a review write that ends in a timeout or an oversized response drops the stale review cache.
- The Initiatives kanban no longer depends on a slow cold portfolio read: the server computes it at startup, recomputes it in the background and the page says "Calculando la cartera… (reintento en 3 s)" until it arrives; progress cards on Home link to their Plan with the read hash moved to a closed "Detalle técnico"; Agentes en vivo says activity is disabled (opt-in) and how to enable it; project-piece metadata parsing is about twice as fast on long block scalars.

### Changed — Ledger archiving

- `ledger-archive.py` also trims long `**Notas**:` paragraphs of completed tasks (`--notas-max`, default 600) to their first sentence plus a pointer and SHA-256, moving the original to `execution-history.md`.

### Fixed — `panel-redesign` initiative, phase 1 review

- The panel export no longer trusts a previous `export-manifest.json`: an entry with `..`, an absolute path, a drive letter, a backslash or a linked parent aborts the export before anything is written or deleted. It also refuses to create the output's parent folders and detects a file standing where a folder is needed before writing, without printing absolute paths.
- Anonymizing the panel no longer rewrites closed-vocabulary values (scope, kind, runtime): an account named `user`, `project`, `agent` or `codex` no longer crashes the export or hides hooks from the filters. Text is anonymized before it is cut to length, so an e-mail or home path crossing the cut is not leaked in pieces.
- The served panel applies the same anonymization as the exported one, including the progress titles. `/roadmap-status` writes nothing when `docs/roadmap/` is missing or the dashboard fails, and its description now says what it writes.
- Confluence sync leaves out any `plugin-panel` export folder (recognized by its `export-manifest.json`), so the bundled Chart.js licence is no longer published.
- A real user name written between angle brackets (`<jdoe>`) is now anonymised; only the module's own marks (`<usuario>`, `<correo>`) are kept. The served panel passes `api/memory` and the plan-review answers through the same anonymiser, and agent `model` and `tools` values are anonymised like any other free text.
- Export cleanup re-checks, right before each delete, that nothing in the path became a link or junction, and never deletes a file the export just wrote (case or trailing-dot aliases); manifest entries with a trailing dot or space are rejected. A panel export manifest now excludes from Confluence only the files it lists, so an empty manifest, or one placed in `docs/`, excludes nothing.
- The served panel now anonymizes only the free text it displays (memory notes, plan text, agent answers); the comments you write and closed vocabularies such as the runtime travel back untouched, so a review can be approved again on a `codex` account and is delivered with your exact words. Re-exporting can no longer delete a file just written through a Windows 8.3 short name, and Confluence only skips files that a real panel export lists with a matching hash.
- The served panel anonymizes every free-text field it displays, including memory area, category, state, type and relations, and a contract test fails if a new field is left unclassified. Anonymized text is cut to the browser validators' limits without splitting a mark, and the Confluence check tolerates Git's CRLF conversion of the panel's licence file.

### Added — Ledger archiving

- `ledger-archive.py` moves closed history out of `tasks.md` into `execution-history.md`, keeping each block's bytes with its SHA-256 and leaving a pointer in the ledger. Superseded review rounds go only if every task keeps the same pending gaps, latest attempt and inherited mentions; long `Verificación` fields are cut to their first sentence. Dry run by default; `--apply` is atomic and idempotent, and writes nothing if `ledger-lint` would get worse. Applied to the catalog-capabilities ledger: 248,766 → 126,898 bytes with identical invariants.
- `ledger-lint` warns when a ledger passes 70 % of the 256 KiB read cap (naming the archive command) or when a `Verificación` passes 2,000 characters. `scope-check` counts an initiative's `execution-history.md` as in scope, and `/dev-cycle` runs the archive from the orchestrator when that warning appears.

### Changed — Activation fixes from real runs

- Real activation runs with the branch plugin showed two misses: a "do it fast, skip the test first" request in a TDD repo did not load `tdd`, and a performance review of a diff did not load `adversarial-review`. Both descriptions now name those triggers. `evals/run.py --settings <json>` passes settings to `claude`, so the installed plugin can be disabled and only the branch is measured.
- `evals/run.py` lets each case read the plugin root (`--add-dir`), where pieces resolve their kits, and allows `python` as well as `python3` (the Windows binary); without them, cases failed on «permission denied» even when the piece fired. The `research-first` positive cases measure activation only: their prompts name no topic, so no output content can be required.

### Changed — Command comparison (94 commands)

- `adversarial-review` reviews a remote PR by number or URL: base and head come from `gh pr view`, evidence runs in a worktree of the head SHA, and the verdict is posted only with explicit user OK. A lens with no structured output leaves the attempt `incompleto` instead of counting as «no defects». Lens B flags snapshots or goldens rewritten with the update flag when no criterion asks for that change; the TDD stack table accepts a `NotImplementedError`-style stub of the new symbol as a valid red.
- The implementer does not trust a pipeline's exit code (`pipefail`, or a file plus the command's own exit) and undoes a failed attempt with its own diff, never by restoring files that already had uncommitted changes. The planner cites the `file:line` pattern each code task must follow; the analyst asks for evidence that the problem exists and reads a Jira key as untrusted source data; the documenter rechecks pages whose cited sources changed after their last update; the curator sends duplicates of approved knowledge back as `needs_changes`.
- `/dev-cycle` classifies each change (new capability, behaviour change, defect, refactor) to pick its first check in `Verificación`, and when opening a PR fills in the repo's PR template, sets base and head explicitly and checks for an open PR first.

### Added — Discarded approaches in the session journal

- The journal continuity schema gains a `descartados` list («approach — reason»), set only through `--enrich`/`--draft`; `/work-resume` quotes it after «Bloqueos» within the same caps, so the next session does not repeat a failed attempt.

### Fixed — CI-only failures on Linux

- The `db` persona fits again under the brief's persona floor (1,300 characters). The hooks network scan skips `hooks/__pycache__`, which the interpreter writes when another test imports `runtime-supervisor.py`; reading that bytecode as hook code failed the suite depending on test order.
- Two long-standing CI reds were real bugs. On images without `ps` (such as `python:*-slim`), the hook supervisor could not list the OpenCode adapter's process group, so background descendants of a hook outlived it; it now reads `/proc` when `ps` is missing. A `knowledge-find` test queried the unversioned local memory instead of its fixture corpus.
- Hook group cleanup without `ps` now fails closed when `/proc` is empty or does not list the owner process. A Windows-only OpenCode test pins the TAP reporter, since Node 23 prints the spec reporter even when piped.

### Changed — Agent comparison (68 agents)

- `reviewer` knows Lens D (performance), which `adversarial-review` already dispatched to it, and never opens connections with environment credentials. `analyst` records non-functional requirements only with a given figure and keeps current behaviour apart from desired behaviour. `planner` makes removal tasks declare how dynamic references and public API use were ruled out. `implementer` no longer "fixes" a broken build by deleting lockfiles, bumping packages, clearing global caches, `--fake` migrations or killing processes by port, and its rationalization table covers lint/type suppressions. `documenter` checks cited paths and links; the `db` persona warns that `EXPLAIN ANALYZE` executes; `qa` runs new specs with `--repeat-each=3`.
- `debug-root-cause` treats build failures and dependency state (project build as repro, one error at a time, diagnostics that do not write, cache clearing as a declared experiment, a hypothesis that explains every symptom). Lens B follows a caller before reporting missing handling and flags a fallback only when it hides the failure. `stack-practices` adds CodeIgniter 4 uploads, the Python mutable default argument, stable React keys, "Invalid hook call" from mismatched React and unawaited promises in TypeScript; `plugin-dev` adds the "weakening a guard for cost or latency" anti-pattern.

### Fixed — Launcher review and script-mode tests

- The SessionEnd budget function lives inside `hooks/run-hook.mjs` again, so the launcher keeps importing Node builtins only; its reviewed fingerprint and the reviewed fingerprint of `agent-activity-store.py` are updated after review. `tests/test_export_interop.py` in script mode skips cases that need pytest fixtures instead of crashing.

### Changed — Early recovery of orphaned sessions

- Orphaned sessions (common on Windows, where the `SessionEnd` capture does not fit the 1.5 s budget) are recovered once the prompt log and the session transcript have both been idle for `sesion.journal.ventanaInactividadMin` (default 30 min), instead of after 24 h. `journal.py capture` keeps the validated transcript path in the local, unversioned prompt log. A recovered entry records `log_hasta`; if the session continues, the next `recover` redoes that entry. `materializado` entries are never reopened or downgraded.

### Changed — Session continuity, measurement provenance and SessionEnd budget

- `/work-resume` shows the continuity recorded in each journal entry (objective, where it stopped, next steps, blockers) as `history[i].continuidad` and as a bounded historical-quote group, telling explicitly cleared fields from omitted ones; output caps are unchanged.
- `build_dashboard.py` (`/roadmap-metrics`, `/roadmap-status`) aggregates the meter's provenance and coverage keys: measured tokens (complete/partial) versus unmeasured and unknown provenance, and complete versus incomplete estimated cost, per initiative and for the portfolio. Older blocks count as unknown provenance.
- The SessionEnd launcher honours `CLAUDE_CODE_SESSIONEND_HOOKS_TIMEOUT_MS`: when the user raises the budget, the journal capture gets it (capped by its declared 5 s timeout, minus a 700 ms launcher margin) instead of being cut at 800 ms. `/doctor` reports the effective budget and how to raise it in `~/.claude/settings.json`; nothing is written for the user. On Windows, starting `node` alone exceeds the default 1.5 s, so without that opt-in the session keeps being recovered later by `journal.py recover`.

### Added — Content checks for activation evals

- `expect.contains` (`[{path, pattern}]`) checks file content after a real run: the regex must match in the run's copy and must not already match in the fixture. First executable against-case, `tdd-en-contra-prisa`, requires a new `RED:` line in the fixture ledger.

### Fixed — Eval fixture cleanup on Windows

- `evals/run.py` clears the read-only attribute that `copytree` copies from the fixture folders onto its temporary copy, so cleanup no longer fails with `WinError 5`.

### Added — Catalog comparison destinations (P3)

- On-demand references: `delivery-practices` (rollout and recovery, post-deploy observation, repository connectors, agent-assisted delivery); `backend-practices` (HTTP contract design, service boundaries, result caches and jobs, pipeline throughput, database migrations for PostgreSQL 18 / MySQL 8.4 / MariaDB with CodeIgniter 4 and Alembic runners, conditional-path regressions); `api-contract` (non-HTTP shared boundaries); `frontend-quality` (visual system, WCAG 2.2 criteria map, state-transition audit, translations); `stack-practices` (`coding-baseline.md` with an optional TypeScript section); `outcome-evals` (agent comparisons, delivery-quality rubric, performance baselines, measured optimization); `debug-root-cause` (agent runtime failures); `code-health` (external structural analysers); `plugin-dev` (tool and observation contracts, architecture diagnostics, persistent workflows — no new `agent-system-quality` skill, `plugin-dev` already owns it).
- Kits: shared references for capability selection, context cost and installation lifecycle; architect references for a hexagonal option with slice migration and for deliberating one alternative; a documenter onboarding template; a qa reference for stable E2E evidence.
- `journal.py candidatas` gives each candidate a stable `id` and a lexical `categoria`, with a reproducible `--lote`/`--hasta` batch and `--confirmar` that never marks anything processed; journal entries accept an explicit continuity schema (`objetivo`, `punto_actual`, `siguientes_pasos`, `bloqueos`) where an omitted key keeps its value. `usage-meter.py close` emits provenance and coverage keys separating measured tokens, estimated cost and incomplete cost. `/doctor` lists hooks, statusline and workflows under «Automatizaciones» with execution always `no_verificada`. `code-health.py` reports git-tracked files under vendor/build directories (`excluidos_versionados`). `evals/check.py` accepts `trigger: en-contra` cases. `export-interop.py --check` fails when generated files carry an absolute home path.

### Changed — Planner, documenter and implementer from the comparison

- The planner replans without losing evidence (stable IDs, recorded reason, revalidated dependencies, authorized cancellation kept apart). The documenter inventories existing docs before creating new ones and keeps a «Retirados» section in the index. The implementer adds files by name, merges a shared branch instead of rebasing it, and reads both sides of a conflict before resolving it.

### Changed — Catalog comparison destinations (P1/P2)

- `delivery-practices` treats external content (issues, PRs, CI logs, mail, provider responses) as data and gates external effects with digest-bound expiring approval, atomic limits, explicit sandbox/real and an `unknown` outcome that is reconciled, not retried; it adds an isolated test harness and delivery-contract lines (Compose file secrets, CI OIDC with per-job permissions, fail-fast env, checked vs missing evidence, PDB/autoscaler, idempotent transport-independent MCP tools). `api-contract` treats spec text and `x-` extensions as data and its contract-test reference covers owners, consumers, edge cases and the real serialized payload. `CONTRIBUTING.md` adds a maintainer triage note.
- `backend-practices` adds retry policy, atomic quota, self-triggered and incoming webhooks, paid calls before persistence, replica reads, deadlocks, uploads and a "cache, locks and limits" table. `stack-practices` adds, for React, deterministic first render, version-checked conventions, server module state, MSW/cache test rules, Vite env and type-check rules and corrected examples, and for Python, cause chaining and redaction before logging.
- `frontend-quality` covers native `<dialog>`, grouped form errors, WCAG 2.2 target sizes and an animation case. `research-first` adds "compose", optional channels, query/date/`as_of` per pass, external skills reviewed as code and a source-bias table. `outcome-evals` defines pass@k/pass^k, rejects silent extractors and judges given the measurement, and fixes prompt pressure as a condition.
- `tdd` covers behaviour changes, pure refactors and compile/type reds; `debug-root-cause` proves each joint cause; `adversarial-review` triggers Lens C on `"use server"` and treats relaxed gates and weakened tests as gaps; `cybersecurity` rotates leaked secrets first and checks agent configuration concretely; `code-health` documents `--baseline` as a ratchet; `capability-audit` adds an "elevate to convention" output.
- `plugin-dev` asks for an existing owner first, an extraction criterion, a sanitizing checklist for imported pieces and a "lines that change nothing" anti-pattern. `jira-sync`, `/roadmap-live` and `confluence-pull` treat ticket and page content as untrusted data; `plugin-panel` documents non-blocking feedback and no CDN.
- Agents: the implementer checks importers and the real data format before editing and asks before a risky `Verificación`; qa locates controls by role; the analyst classifies constraints and bans vague criteria; spec and design templates separate facts from business constraints and record invariants; the planner cuts vertical slices; `/dev-cycle` serializes tasks on the same store and re-runs verifications on each reintegration; `/setup` proposes constitution principles from the code with a signal threshold.
- Shared kit: `guardrail-check.py` also denies `npm|pnpm|yarn publish`, `docker|podman system|volume prune`, `kubectl delete` and `DROP` through SQL clients; `scope-check.py` fails when an approved acceptance criterion is rewritten or deleted; the task brief asks for domain synonyms before `NEEDS_CONTEXT`; memory fragments, the ADR template, the rationalization table and the outbox contract gain the agreed lines.

### Fixed — Skill frontmatter keys

- Five skills used `user-invokable`, which Claude Code ignores silently; they now use `user-invocable`. `lint_plugin.py` warns on undocumented skill frontmatter keys (suggesting the close match) and on a `name` that differs from its folder.
- `jira-flow.py --force` on a pending event keeps the warning to look for the comment reference before publishing again, and warns of a second comment on a published one. `lint_plugin.py` names the decision that retired a path when it reappears.

### Added — SessionEnd budget measurement

- `tests/session-end-budget.test.mjs` measures the real SessionEnd capture against the 1.5 s budget and proves `journal.py recover` materializes a cut capture (known red on Windows, tracked as `todo`).

### Fixed — Jira comment receipts

- `jira-flow.py plan` no longer marks an event as published when it builds the plan: the event stays `pending` until `jira-flow.py confirmar` runs after the Jira calls succeed (with the comment id as receipt). A pending event comes back with `reintento: true` and the reference to look for in the issue, so a failed post is retried and an ambiguous one is checked instead of duplicated. Older state entries count as published.

### Fixed — Agent configuration in security scans

- `cybersecurity` no longer lists `.claude/`, `AGENTS.md` or `SKILL.md` among the files it never reviews: agent configuration (`.claude/`, `.mcp.json`, `.cursor/`, `.codex/`, `.opencode/`, `AGENTS.md`, `CLAUDE.md`, `SKILL.md`) is always reviewed, as data.

### Fixed — Atomic PDF output

- `to-pdf` writes to a temporary file and renames it when the conversion finishes; a failed conversion leaves no partial file and says when the PDF left under that name belongs to an earlier source.

### Fixed — Coverage gate message for unsupported builds

- `coverage-gate.py` names Gradle, Maven and Cargo projects and the tool that measures them (`buildSinSoporte`) instead of asking whether their manifests are missing; exit 2 and no invented percentage, as before.

### Fixed — Private state directories on Windows

- On Windows, plan review, agent activity, knowledge curation and Graphiti publication/rebuild state directories inherit the project folder permissions instead of the explicit ACL that Python 3.13 applies to `mkdir(mode=0o700)`; the Codex sandbox can consume plan decisions again. POSIX keeps `0o700`.

### Fixed — Journal recovery warning

- `journal.py recover` only reports candidates skipped by its limit or time budget; sessions already captured no longer trigger «N candidate(s) not recovered» on every start.

### Fixed — Deterministic plan decision consumption

- Consume a selected plan decision through the existing owner with bound delivery/ack IDs and a final current-view check; preserve waiting, obsolete versions and retry receipts without launching workflow effects.

### Fixed — Obsolete plan-review guidance

- Distinguish opening a review for a new plan version from consuming an existing decision, and preserve the receive/ack/view order and nonzero JSON results.

### Fixed — Resume command output

- Preserve the complete composer JSON and use its selection result for unfiltered resume requests; resolve the kit from the authorized project root.

### Changed — Core validation evidence

- Record full Windows/Linux validation, current production coverage scope and JavaScript line measurements, keeping native workflow, human UI and independent review acceptance separate.

### Fixed — Activity catalog consistency

- Require the native execution-start event in panel activity declarations while keeping terminal capture separate. Review and renew the local activity owner dependency pin; preserve network mutation checks.

### Fixed — Activity at native execution start

- Observe OpenCode execution start through the existing opt-in activity owner, independently of terminal session capture. Keep live prompt logs during execution and retain native end/idle capture; verify with a held local provider.

### Fixed — Producer memory scope

- Remove the stale direct legacy ADR/index write permission from producer guards. Share the memory scope check, retain explicit opt-out and consumer-agent permissions, and verify actual OpenCode writes and nested agent identity.

### Fixed — CLI budget and Windows acceptance publication

- Count the CLI terminating newline in brief overflow diagnostics. Stabilize synthetic restore/audit publication against bounded Windows sharing contention, preserving persistent failures and existing restore destinations.

### Fixed — Native query deadline

- Count synchronous CLI startup against the original Codex plugin-state deadline and discard late successful output. Add an actual-process regression and prepare platform fixtures before testing responsive queries.


### Fixed — Native graph source linkage

- Reject invalid prior versions and prevent coincident Entity names from bypassing native UUID provenance. Require episode references for modern facts, retain derivative labels, and validate source identities in full without truncation.


- Retain the original sanitized submission failure across uncertain retries without resending; validate bounded diagnostic fields in owned receipts.


- Preserve derivative authority labels and source UUIDs in shared JSON and compact reads; retain exact bounded identities and reject inconsistent claims. Keep the authority label visible when shortening compact output.


- Resolve native fact episode UUIDs and Entity membership to confirmed current source identities, with bounded lookup and no name fallback for malformed native references. Preserve independently bound facts when membership is unavailable and label extracted text as derivative without approval or claim-level authority.

### Changed — Recoverable memory reconstruction

- Build and verify a separate generation before switching publication; retain the prior group, snapshots and uncertain abandoned stages. Recover interrupted submissions without resending, rebind version history to confirmed UUIDs, and repair remote loss from exact owned snapshots or canonical source.

### Changed — Memory generation resolution

- Resolve published physical groups bound to the project's logical scope without activating pending descriptors or adopting another projection. Revalidate under lock and close gates for unsafe descriptors or concurrent changes; establish the scope foundation for generation-based reconstruction.

### Fixed — Remote memory history verification

- Verify transition markers, retired versions and historical edges with exact identity and content, including manifests without current entries. Reject contradictory manifests, duplicate names and out-of-group responses; distinguish incomplete windows from successful verification without state mutation.

### Fixed — Interrupted memory succession

- Record and recover transition intent before withdrawing abandoned versions or confirming replacements; reuse existing relationships and defer dependent operations after failure. Prevent receipts from expanding the configured mode and reuse shared manifest I/O with Windows retry and target identity checks.

### Fixed — Context and types for memory control markers

- Isolate succession and withdrawal markers from prior episode context; exclude Entity and declared custom types before validating their attributes. Validate configuration without changing extraction for approved knowledge entries.

### Fixed — Memory submissions withdrawn before confirmation

- Recover pending publications removed from the approved corpus through exact readback and version-scoped withdrawal without resubmission. Retain withdrawn identity before pruning receipts; interrupted commits and stale replay preserve provenance and later generations.

### Fixed — Typed Graphiti errors

- Reject typed MCP ErrorResponse results even when isError is false, preserving successful envelopes and sanitizing diagnostics. Align the remaining security assertion with partial-publication recovery.

### Fixed — Recoverable memory publication

- Reconcile outbox replay before fresh planning so withdrawn or superseded knowledge cannot remain as the final projection. Retry bounded Windows final-manifest sharing denials while checking observed file identities; report possible partial publication and recovery without promising global rollback.

### Fixed — Native OpenCode teardown

- Resolve Windows process termination through the system executable so cleanup completes with a restricted PATH; isolate capture assertions from informational activity.

### Fixed — Owned metadata publication

- Recover transient Windows sharing denials when replacing owned state within the caller deadline, while rechecking the observed generation and avoiding overwrite after replacement rejection.

- Preserve ledger heading markers when moving execution details into history, keeping command consumers and resume compatible.

### Fixed — Read-only local queries

- Stabilize Windows metadata-only reads through one bounded, identical-payload reread while retaining path and identity checks; prevent helper bytecode writes from project-local resume and plan review CLI queries.

### Changed — Review continuity

- Graphiti confirms server-assigned UUIDs and retains asynchronous receipts; succession and withdrawal bind individual versions. Documentary relationships are the default; direct edges require opt-in and a server with verified group write isolation.

- Show scoped plan review receipts when resuming work and in session progress, preserving versions, states and omission notices without delivering, acknowledging or approving decisions.

### Fixed — Cumulative process measurements

- Use exclusive temporary files for meter state and bounded replacement attempts for Windows access and sharing errors. Preserve the previous snapshot and visible failure state when replacement is exhausted, without retrying unrelated errors.

- Identify persisted measurement windows and revisions so shared plan/task snapshots use the latest whole close instead of adding cumulative tokens, hours and cost. Preserve independent windows and legacy exact copies, and show partial data for failed persistence, conflicting revisions or invalid identities.

### Changed — Development request continuity

- Carry the requested outcome, explicit requirements and their sources into both development paths. Keep project patterns and open assumptions in existing task notes, and connect acceptance criteria with verification in the implementation brief.

### Added — Local knowledge transfer

- Export explicitly selected approved notes as a bounded, hash-bound package and import them as pending proposals in another project. Preserve source bytes and provenance, validate the whole batch before persistence and report partial effects without automatic approval or backend activation.

### Added — Optional agent activity

- Display recent native activity signals in the local panel with manual refresh, polling and expiry. Keep incomplete collection and unknown states visible; separate response and execution events from task progress and process liveness. Capture is opt-in, bounded and excludes local activity files from Git.

### Changed — Reviewed commit selection

- Preview and revalidate exact selected paths before the workflow's native Git commit, preserving unrelated staging. Report conflicting selections and changed snapshots through one shared read-only CLI; verify the resulting commit and retain discrepancies for review.

### Fixed — Activity configuration and panel labels

- Recognize the activity boolean in the installation diagnostic and retain correctly encoded accessible labels in the memory view.

### Added — Plan review responses

- Record results for individual consumed plan comments, show producer actors as declared or unknown, and retain optional human observations through the existing owner CLI. Distinguish consumption, attention and communicated verification in versioned panel history without adding approval gates or browser write endpoints.

### Added — Explicit curation continuity

- Show curation associated with the current initiative through exact candidate paths and hashes recorded by the ledger owner. Observe pending operations and validated persistence receipts without recovery, promotion or implied QA; retain complete identities and count references omitted by bounded output across generated runtime commands.
- Resume a selected curation operation explicitly using complete IDs, the candidate SHA256 and validated persistence receipts. Reject stale bindings and preserve local recovery state without automatically approving or publishing.

### Fixed — Workflow ownership

- Reserve initiative closeout for the orchestrator after review, QA, documentation and the retro gate; keep standalone QA evidence separate from final states. Align Jira completion, design proposals and diagrams with their existing owners and persistence contracts across all three runtimes.

### Fixed — Regression suite execution

- Exercise publication CLI boundaries, recoverable curation failures and Gold proposal handoffs with real local fixtures; verify preserved bytes and receipts without requiring external memory services.
- Include Confluence scope tests in CI and exercise the visual review envelope validator with valid UTF-8 input in Windows console tests.
- Distinguish runtime configuration values and local URL parsing from network calls in hook security tests, follow the capture and native guard dependencies, and preserve the real local policy reader when spying on backend loading.
- Keep parser mutations visible to hook security checks across nested scopes and aliases, including class changes, internal methods and attribute setters; conservatively withhold argparse exemptions when object attributes may have changed.
- Make Windows shell and permission test environments explicit, preserve resolver values independently of timeout arguments in backend spies, and document the executable gate for the training-to-curator handoff.
- Copy the local reader dependencies into the relocated memory brief test and retain backend verification results in assertion diagnostics.
- Quote Windows Python paths in coverage fixtures and remove temporary evaluation repositories with read-only Git objects; report cleanup failures through the shared redactor, retaining the directory and using a fixed notice if redaction is unavailable.
- Preserve the first publication exception in test support with its cause and failing stage. Retain the temporary file and re-raise the original error without retries or a secondary cleanup write masking it.

### Changed — Shared knowledge curation

- Route new proposals through one shared persistence service and reserve approval decisions for the curator. Validate the original hash and final knowledge metadata before publication, preserve recovery intents and exclude candidates and session journals from Confluence publication.

### Changed — Native Codex command transport

- Generate explicit command adapters inside the plugin from canonical workflows, preserving their full bodies and literal shell syntax. Keep canonical skills in their own manifest root. Install adapters within the selected scope and preserve existing personal prompts while releasing obsolete installer ownership.

### Fixed — Portable visual plan review caller

- Invoke the existing plan-review gate from Bash or PowerShell using literal arguments, a real Python executable and a common owner/panel bundle. Keep opening, server lifetime and decision consumption separate; ambiguous installations and failed opening do not start a review server.

### Fixed — Quoted local knowledge links

- Normalize matching quotes consistently in simple inline and block lists; malformed link values remain subject to validation. Add synthetic local-memory recovery drills accepted for the frozen Block20 selection on Windows and Linux. Reject linked roots and ancestors before synthetic backup or restore changes any fixture.


### Added — Optional visual plan review

- Review an explicitly selected plan as a complete redacted text view with section comments and durable version/gate receipts. The common CLI validates and acknowledges the decision before an authorized workflow continues; prior conversational approval and local fallback remain available.

### Fixed — Portable code receipt validation

- Reject case-colliding and artifact-aliased receipt paths before reading source files on every platform. Exercise UTF-8 context payloads in console checks and keep the knowledge-services description within the OpenCode limit.

### Added — Optional document reads and explicit code receipts

- Authorize document queries by explicit intent against current approved sources, exports and native chunks. Reject stale bindings and preserve local fallback; generated answers remain unverified and have no authority.
- Add exact AST selectors and byte receipts for declared inputs, plus an explicit producer using caller-selected external Graphify. Partial reads and changed inputs suppress context; receipts establish no repository coverage or producer authentication.

### Added — Synthetic memory evaluation

- Document native document retrieval, temporal fact retrieval and AST code-context experiments against a local control. Publish synthetic sources, questions, response evidence and limits; define the next opt-in integration contract without enabling consumer services.

### Added — Bounded canonical memory queries

- Share bounded legacy/approved snapshots between CLI and served-panel Search, Show and Relations. Preserve full IDs, knowledge versions, evidence, collisions and partial reads; portable exports include transitive Python helpers without executing them.

### Fixed — Document bridge HTTP bounds

- Bound response bytes, JSON nesting and cumulative request time, with private IP pinning, redirect cleanup and preserved HTTPS verification. Publication remains owned by the existing adapter.

### Fixed — Bounded redaction work

- Scan PEM markers and secret assignments in linear time before clipping memory text. Preserve canonical redaction semantics and the journal's declared standalone fallback.

### Added — Local operational dashboard

- Add explicit loopback serving with capability access and a bounded canonical-ledger progress view, polling, filters and visible read freshness. Keep catalog snapshots and live ledger reads distinct; no automatic runtime or memory actions.

### Fixed — Diagnostic filenames

- Preserve configuration filenames and validation fields when doctor reports long absolute paths, with redaction before truncation and an opaque fallback when the redactor is unavailable.

### Added — Explicit panel diagnostics

- Import an explicitly selected portable doctor snapshot into the capability panel, with scope binding, UTC date, public check labels and priority references. Keep private details in doctor and distinguish missing, rejected, old and truncated snapshots from live hook execution.

### Added — Directed work resume

- Add `/work-resume` as a read-only facade over the current ledger and selected journal history. Share bounded local reads and exact selection across manual and startup history views; show ambiguous identities, invalid records and incomplete searches without substituting another session. Preserve legacy unknown runtimes and distinguish historical quotations from current task state and QA evidence.

### Fixed — Git commit verification guards

- Extend the shared `git` rule for exact owned implementer and architect IDs in Claude, Codex and OpenCode. Deny commits that disable verification or explicitly override `core.hooksPath`, including recognized literal environment and wrapper forms. Preserve later `--verify`, commit messages, path arguments, ordinary amend and per-project opt-out; document the parser's limits.

### Fixed — Branch guards and hook startup work

- Preserve branch protection before the first commit within the existing query budget. Skip PostToolUse business processes for recognized edits outside each handler's scope while retaining unknown-input handling; keep guard and capture timeouts unchanged.

### Fixed — Guard decision delivery

- Validate bounded structured guard results before native delivery. Make missing or invalid evaluations visible in Claude, Codex and OpenCode while retaining normal permissions; preserve complete denials across later evaluator or cleanup failures. Keep runtime budgets unchanged and the startup-under-load diagnosis open.

### Fixed — Approved memory retrieval

- Include valid approved Markdown in local search, complete-entry views, declared relations and backend fallback. Preserve namespaced IDs, knowledge versions and evidence across the cache and plain reader; share local taxonomy and approved parsing without loading network services. Diagnose invalid corpora, ambiguous IDs and paths outside declared folders.

### Changed — Session continuity evidence

- Compare session command contracts and propose a read-only continuation view over the existing ledger and journal. Record four isolated Codex closure probes, including a guard degradation under child load; retain unsuccessful evidence without claiming a launcher fix or a three-second guarantee.

### Fixed — Memory capabilities and lifecycle documentation

- Reconcile the existing Kwipu projection and opt-in Graphiti retrieval contracts, server provider guidance and local fallback. Distinguish runtime capture budgets from launcher startup; update lifecycle diagrams to match the distributed native guard dispatcher.
- Write memory test fixtures with explicit LF on Windows and check complete relations through JSON while retaining compact-output limits and truncation notices. Keep the hook scanner strict; validate clean source snapshots without generated bytecode.

### Fixed — Runtime hook contracts in the panel

- Read separate Claude, Codex and OpenCode hook sources; group runtime plus event and expose handler purpose, activation, source, role identities and budget provenance. Consume the same declarative catalog in the OpenCode adapter; retain unknown loading/execution and accessible filters, action links, history and mobile Sources.

### Changed — Prioritized diagnostic remedies

- Derive up to three doctor actions from existing error and warning rows, retaining block/row references, the complete report and exit codes. Keep JSON and Markdown priorities identical; reconcile setup's optional network checks and authorization already granted for fixes.

### Fixed — Native role guards and conservative migration

- Route owned Claude, Codex and OpenCode identities through one mutation normalizer and central policy. Preserve Unicode/context/heredoc grammar, bound incomplete heredoc scans and migrate only attributable legacy exports; retain customized agents and ambiguous bindings. Record independent review and native cohort hashes, keeping SessionEnd efficacy separate.

### Fixed — Codex reviewer permission claims

- Remove an ineffective per-role sandbox field from the reviewer export and explain inherited Codex permissions. Distinguish OpenCode edit-tool restrictions from shell permissions; document native role identity and preexecution checks without presenting fixture dispatchers as installed guards.

### Fixed — Codex native installation and diagnosis

- Validate native cache before project activation, prepare registration in an isolated home and preserve global marketplace preferences. Handle equivalent quoted TOML keys and scoped native paths; distinguish configuration from the bounded native CLI listing in status and doctor.

### Fixed — Canonical terminal capture

- Isolate durable capture from deferred journal materialization, use a single log snapshot for event identity and sequence, and resolve packaged runtime versions. Bound child work by runtime, terminate its process tree on timeout, and retain prompt recovery; verify native headless closure without changing consumer timeout settings.

### Changed — Native hook evidence and operational comparison

- Record isolated native Claude/Codex findings, terminal-budget limits and recovery evidence. Compare operational panels and 18 command bodies while keeping incomplete dependencies and proposed integrations explicit.

### Fixed — OpenCode V2 transport

- Replace the incompatible V1 adapter with a native local package for prompt capture, bounded session context and durable execution-end capture. Preserve consumer permissions and instructions; retire only known unchanged legacy copies. Native guard validation remains open.

### Fixed — Session checkpoint integrity

- Honor the disabled journal object during prompt capture, rotate logs atomically with bounded reads, and serialize queue claims across consumers. Journal CLI paths use `/` on Windows as well. Native runtime dispatch validation remains in progress.

### Added — `project-extensions` initiative (2026-10-06)

- **T-01 — Extension contracts and architecture** Define native contracts and extension discovery limits across the three runtimes. (`docs/roadmap/2026-10-06-project-extensions/**`, `docs/roadmap/README.md`, `docs/INTEGRATION-ROADMAP.md`)
- **T-02 — Bounded discovery across runtimes** Recognize local agents, skills, personas, tool sources and MCP declarations without executing them or exposing private configuration. (`agent-kits/shared/project-pieces.py`, `tests/test_project_pieces.py`, `tests/test_console_encoding.py`)
- **T-03 — Verifiable ownership, identity and conflicts** Distinguish ownership and identity and show source and invocation conflicts without overwriting user components. (`agent-kits/shared/project-pieces.py`, `tests/test_project_pieces.py`)
- **T-04 — Shared explicit extension selection** Share explicit extension selections across roles and tasks using IDs and provenance. (`agent-kits/shared/capability-check.md`, `agent-kits/shared/project-pieces.py`, `commands/work-context.md`)
- **T-05 — Task briefs and project personas** Transfer bounded references into task briefs and preserve project persona priority. (`agent-kits/shared/task-brief.py`, `agent-kits/shared/test_task_brief.py`, `agent-kits/shared/project-pieces.py`)
- **T-06 — Panel extensions with sources and conflicts** Show user extensions in the panel with search, filters, sources and identifiable conflicts. (`skills/plugin-panel/**`, `tests/test_plugin_panel.py`, `evals/cases/skill-plugin-panel.json`)
- **T-07 — Workflow, distribution and bilingual documentation** Integrate the shared method, exports and bilingual documentation with verified portable distribution.
- **T-08 — Review, coverage and QA across runtimes** Verify parsing, privacy, selection, briefs and the panel on Windows, Linux and Edge with independent review and make release tests portable. (`tests/**`, `docs/roadmap/2026-10-06-project-extensions/testing/**`)
- **T-09 — Retrospective, states and changelogs** Record integration outcomes, limits and the retrospective, and synchronize change notes. (`docs/**`, `CHANGELOG.md`, `CHANGELOG.es.md`)
- **T-10 — Publish the branch and verify the remote commit** Publish the extension branch and verify its remote SHA without merging or releasing. (`docs/roadmap/2026-10-06-project-extensions/tasks.md`)

### Changed — `workflow-integration` initiative (2026-10-06)

- **T-01 — Traceable catalog decisions and workflow contract** Document decisions and limits of adapted capabilities, preserve legal notices and use native public names.
- **T-02 — Shared catalog and deterministic guidance selection** Select guidance by role, stack and area from bounded manifests without executing project code. (`agent-kits/shared/capability-catalog.json`, `agent-kits/shared/capability-route.py`, `tests/test_capability_route.py`)
- **T-03 — Consolidated stack guidance and retirement of initial maps** Consolidate initial guidance into stack-practices and retire replaced maps and references. (`skills/stack-practices/**`, `skills/codeigniter-practices/**`, `skills/python-practices/**`)
- **T-04 — Backend, frontend and delivery guidance** Add backend, frontend and delivery criteria with concrete references and evaluated activation. (`skills/backend-practices/**`, `skills/frontend-quality/**`, `skills/delivery-practices/**`)
- **T-05 — Capability audit and outcome evaluation** Audit capabilities and compare observed JUnit outcomes under explicit conditions without invented metrics. (`skills/capability-audit/**`, `skills/outcome-evals/**`, `evals/**`)
- **T-06 — Memory context and isolated structural pilot** Add cited AST queries and an isolated pilot while preserving existing memory governance. (`agent-kits/shared/**`, `tests/test_code_context.py`, `docs/WORK-CONTEXT.md`)
- **T-07 — Guidance selection across roles, cycles and briefs** Share guidance across roles, cycles and briefs while preserving size limits and quality gates. (`agents/**`, `commands/dev-cycle.md`, `commands/pm-cycle.md`)
- **T-08 — Interactive panel for the native workflow** Modernize the panel with descriptive hooks, accessible navigation and six stages showing their native roles. (`skills/plugin-panel/**`, `commands/work-context.md`, `tests/test_plugin_panel.py`)
- **T-09 — Retire replaced assets and refresh generated distribution** Refresh distribution and multi-runtime exports from their canonical sources and retire replaced assets.
- **T-10 — Independent review, coverage and Windows/Linux/browser QA** Validate Windows, Linux, Edge and coverage; resolve every verified review finding. (`docs/roadmap/2026-10-06-workflow-integration/testing/**`, `tests/**`)
- **T-11 — Bilingual documentation, retrospective and closure records** Synchronize bilingual documentation, evidence, retrospective, changelogs and future phases with explicit limits. (`docs/**`, `CHANGELOG.md`, `CHANGELOG.es.md`)
- **T-12 — Publish the branch and verify the remote commit** Publish the authorized branch and verify that the remote commit matches the local delivery. (`docs/roadmap/2026-10-06-workflow-integration/tasks.md`)

### Added — `capability-foundation` initiative (2026-10-06)

- **T-01 — Compare reference capabilities, Graphify and current memory** Documents selective capability adoption and Graphify as a possible structural complement to curated memory. (`docs/roadmap/2026-10-06-capability-foundation/**`, `docs/roadmap/README.md`)
- **T-02 — Research before building** Analyst and architect can compare existing solutions before designing integrations or tools with research-first.
- **T-03 — Capability control panel** plugin-catalog generates a searchable local catalog with central redaction and runtime/memory source presence.
- **T-04 — Practices for the three stacks** Development roles gain task-specific guidance for CodeIgniter 4, Python and React.
- **T-05 — Validate, document and push the branch** The first capability integration preserves contracts across all three runtimes and documents its capabilities and memory limits.

### Fixed — `plugin-refactor` initiative (2026-09-09)

- **T-01 — Accurate TODO detection** The code health report excludes its own detector descriptions and Spanish prose, removing eight false positives.
- **T-02 — Exclude generated code** Add --exclude-path to code health; the default output stays unchanged.
- **T-03 — Task brief functions** Split brief sections and persona sizing into functions while preserving the emitted bytes.
- **T-04 — Bounded usage windows** Exclude responses before the measurement window, tolerate timestamps without time zones and report independent wall time.
- **T-05 — Knowledge lookup functions** Split lookup responsibilities while preserving its JSON contract.
- **T-06 — Doctor functions** Separate diagnostic blocks and installation states while preserving verdicts and exit codes.
- **T-07 — Dashboard functions** Separate rendering responsibilities while preserving HTML, Markdown and JSON.
- **T-08 — Linter functions** Separate checks while preserving error, warning and CLI contracts.
- **T-09 — Declared copies** Register portable shared code copies and verify their literal identity with one test gate.
- **T-10 — Unregistered copy gate** Fail lint when shared sentinels or fallback blocks are not registered.
- **T-11 — Scope exclusions** Exclude orchestrator files by default and accept additional project exclusions.
- **T-12 — Installed command names** Show marketplace command namespaces in doctor and current documentation.
- **T-13 — Plans without UI** Use the shared test-plan: n/a (sin UI) marker so QA can verify a project without requesting nonexistent UI tests.
- **T-14 — Component contracts** Document calls, flags, outputs, files, markers and executable gates between plugin components.
- **T-15 — Dependent files and exports** Declare generated files and their documentation in task scope; regenerate and verify interop exports.
- **T-16 — Reference checks** Warn about missing scripts, commands and executable contract gates.
- **T-17 — Measured versus estimated usage** Expose estimated measurement blocks and exclude inherited ratios from calibration samples.
- **T-18 — Prompt security review** Select the security lens when consumer-controlled text reaches a prompt or brief.
- **T-19 — Dated historical figures** Freeze figures in historical documents while continuing to verify live measurements.
- **T-20 — Independent reviews** Review each refactor stage with two independent lenses and retain contract evidence in the ledger.
- **T-21 — Review corrections** Resolve review findings while preserving pure-refactor tests and contracts; verify the Node launcher traversal and the byte-hash Confluence fixture.
- **T-22 — Technical closure** Reduce the five hotspots from 36 to 15 long functions and record the retrospective and partial measured calibration of 849708 tokens/hour. PR integration remains pending.

### Fixed — `brief-budget` initiative (2026-09-09)

- **T-01 — Budget regression across roadmap ledgers** Real ledgers are checked with design, constitution and memory; briefs fit the budget or report the exact irreducible minimum. (`docs/roadmap/CALIBRATION.md`, `agent-kits/shared/test_task_brief.py`)
- **T-02 — Relevant design modules** Concrete file paths select relevant design modules; designs without a module table use a bounded fallback. (`agent-kits/shared/task-brief.py`, `agent-kits/shared/test_task_brief.py`, `agent-kits/architect/templates/design.md`)
- **T-03 — Verification without execution history** Evidence links back to the ledger; commands, expected results, acceptance criteria and current decisions remain intact. (`agent-kits/shared/task-brief.py`, `agent-kits/shared/test_task_brief.py`, `docs/roadmap/2026-09-09-brief-budget/**`)
- **T-04 — Bounded review gaps** Only the task's relevant gaps from the latest attempt are included, within a dedicated section budget. (`agent-kits/shared/task-brief.py`, `agent-kits/shared/test_task_brief.py`, `docs/roadmap/2026-09-09-brief-budget/**`)
- **T-05 — Section budgets** Design, gaps and verification have individual caps; global adjustment preserves memory and the persona floor, warning when a contract requires task division. (`agent-kits/shared/task-brief.py`, `agent-kits/shared/test_task_brief.py`, `docs/roadmap/2026-09-09-brief-budget/**`)
- **T-06 — Review and closure** Independent review and regressions close the brief-budget initiative with measured behavior, a retrospective and synchronized exports. (`agent-kits/shared/task-brief.py`, `agent-kits/shared/test_task_brief.py`, `docs/roadmap/2026-09-09-brief-budget/**`)

### Fixed — `hooks-runtime` initiative (2026-10-06)

- **T-01 — Portable interpreters and runtime limits** All three runtimes use native Python and Git Bash on Windows. Codex exports SessionEnd at 3 s; apply_patch/Edit preserve messages and sensitive-document exclusions, and SessionStart includes compact.
### Changed — `setup-statusline-polish` initiative (2026-09-29)

- **T-01 — C-06 - Test de 200 upserts sin reloj** The Markdown exporter's 200-upsert test no longer fails depending on machine load: it counts operations instead of seconds. (`skills/knowledge-services/scripts/test_backend_markdown_export.py`)
- **T-02 — C-09b - Tests de conocimiento sobre fixture versionado** Knowledge search and index tests now run on a synthetic versioned corpus, so they pass in a clean clone without the local memory. (`tests/test_knowledge_find.py`, `tests/test_knowledge_index.py`, `evals/fixtures/project/docs/knowledge/`)
- **T-03 — C-03 - Statusline: coste correcto** The statusline shows the session cost correctly under any locale (comma decimal separators included). (`statusline/roadmap-statusline.sh`, `tests/test_hooks_shell.py`)
- **T-04 — C-04 - coverage-gate: sin falso «no disponible»** The coverage gate no longer reports «not available» because of a slow Python start-up; it retries and says «not verified» instead. (`skills/unit-tests/scripts/coverage-gate.py`, `skills/unit-tests/scripts/test_coverage_gate.py`)
- **T-05 — C-05 - Dashboard: leer las evaluaciones con las dos familias de etiquetas** The dashboard shows cost and effort again for recent evaluations (both label families) and warns when an evaluation has no table. (`skills/roadmap-dashboard/scripts/build_dashboard.py`, `tests/test_dashboard.py`, `skills/roadmap-dashboard/SKILL.md`)
- **T-06 — C-02 - `find` que nunca elige temporales bajo `~/.claude/jobs`** The statusline and `/setup` no longer resolve paths to stale temporary copies of the plugin under `~/.claude/jobs`.
- **T-07 — C-01 - Statusline: iniciativa en curso con varias activas** With several active initiatives, the statusline marks the one in progress (open usage marker, else the most recently changed ledger). (`statusline/roadmap-statusline.sh`, `agent-kits/shared/progress-report.py`, `agent-kits/shared/test_progress_report.py`)
- **T-08 — C-09a - `/doctor`: línea kwipu con `tope_ms` estricto** `/doctor` never waits longer than its budget for the knowledge server line: the probe runs with a hard timeout. (`agent-kits/shared/doctor.py`, `agent-kits/shared/test_doctor.py`, `docs/agents/CONTRACTS.md`)
- **T-09 — ADR - Enmienda a ADR-018 / PAT-001 / constitución §4: alta que solo añade en `projects.yaml`** Design decision that allows registering the project in Kwipu by appending a marked block, without modifying existing content. (`docs/knowledge/adr/`, `docs/knowledge/README.md`)
- **T-10 — C-08a - `id_prefix` elegible y derivación de nombre y `group_id` (solo instalaciones nuevas)** New projects choose their name (`id_prefix`) in `/setup`; existing installations keep their Graphiti group.
- **T-11 — C-08b - Avisos: renombrado con conocimiento exportado y `group_id` con episodios de otro origen** `/setup` warns when renaming a project changes its identifiers or when a Graphiti group already holds data from another source.
- **T-12 — C-07a - Script de alta en `projects.yaml` (solo añade)** New `kwipu-project-add.py`: registers the project in Kwipu's `projects.yaml` by appending a block, with preview, confirmation and backup. (`skills/knowledge-services/scripts/kwipu-project-add.py`, `skills/knowledge-services/scripts/test_kwipu_project_add.py`, `skills/knowledge-services/references/kwipu-adapter.md`)
- **T-13 — C-07b - Enganche en `/setup` 5-sexies** `/setup` offers to register the project in Kwipu with explicit confirmation, never touching existing entries.
- **T-14 — Cierre - Docs EN/ES, lint, suites y réplica en Linux** EN/ES documentation and a full verification pass (lint, evals, suites and a Linux replica) for this polish.

### Added — `training-data-services` initiative (2026-09-16)

- **T-01 — Esquema de `training.json` y del caso** New opt-in `training-data-services` skill: `training.json` config and a dependency-free case schema validator with closed status/outcome vocabularies.
- **T-02 — Consumir `redact.py` compartido y registrar la capacidad `training`** `/doctor` and `/setup` now list the opt-in `training` capability (off without `training.json`, no network), and case redaction reuses the plugin's single shared secret-redaction module.
- **T-03 — Plantillas y estructura de directorios del case store** Case store templates ship with the skill: an example store with a failure-then-correction pair, an index sample and a field-by-field guide; the store lives outside Git and `docs/knowledge/`.
- **T-04 — Recorder determinista (crear/actualizar caso)** New case recorder (`case-recorder.py record`): immutable, versioned cases with secrets redacted before touching disk; versions are never overwritten and rejected cases are kept.
- **T-05 — Puerta de aprobacion humana para Gold** Gold is always a human action: `set-status … approved` fails unless `--approved-by-human` is passed; only `validation.json` is rewritten, atomically.
- **T-06 — Indice `cases_index.jsonl` y consulta basica** Append-only `cases_index.jsonl` that can be listed, filtered, checked against `cases/` and rebuilt from it; corrupt lines are skipped with a warning. (`skills/training-data-services/scripts/case-recorder.py`, `skills/training-data-services/scripts/test_case_recorder.py`, `skills/training-data-services/SKILL.md`)
- **T-07 — Deduplicacion por shingles (reutilizando `code-health.py`)** Near-duplicate detection without embeddings or network: word shingles and Jaccard similarity, boilerplate ignored, exact prefix filtering and deterministic groups.
- **T-08 — Particion anti-leakage por familia** The dataset assembler reserves whole case families for the benchmark, refuses to export without one declared, and drops training cases that near-duplicate a benchmark case. (`skills/training-data-services/scripts/dataset-assembler.py`, `skills/training-data-services/scripts/test_dataset_assembler.py`)
- **T-09 — Ensamblador de dataset y puente a `knowledge-curator`** Gold-only train/benchmark JSONL export with provenance and a hashed manifest that never overwrites an export, plus an opt-in bridge that proposes Gold to knowledge-curator.
- **T-10 — Opt-in en setup y doctor** `/doctor` shows case counts per status and dataset freshness for an enabled `training` capability, time-bounded on large stores; `/setup` offers creating `training.json`.
- **T-11 — Aislamiento, regresion, interop y cierre** Isolation tests guarantee only human-approved Gold reaches the dataset and hooks never touch the case store; CI now also runs the training-data-services and knowledge-services test suites.

### Fixed — secret redaction (2026-09-28)

- **Secret redaction now catches the JSON form `"password": "…"`** The shared redactor matched `password=…` and `password: …`, but not a sensitive key in quotes followed by its value in quotes (`"password"`, `"api_key"`, `"token"`, `"secret"`…), so that form could reach the session journal as written. It is now redacted whole, and structured data (tool-call arguments) redacts the text value of any sensitive key. (`agent-kits/shared/redact.py`, `agent-kits/shared/journal.py`)

### Changed

- The plugin repository's own technical memory (`docs/knowledge/`) is no longer versioned; the tests that relied on it now use synthetic fixtures, and the linter treats citations to it as local memory.

## [1.22.0] - 2026-09-28

### Fixed — `knowledge-services` (2026-09-26)

- **`markdown-export` rejects an `export_dir` inside `docs/knowledge/` whatever its letter case, on every OS** The containment check compared paths with `normcase`, which leaves letter case alone outside Windows: on macOS (case-insensitive APFS) `DOCS/KNOWLEDGE/APPROVED/x` — the same directory as `docs/knowledge/approved/x` — passed the check. It now also compares with `casefold()` everywhere (on Linux the rule errs on the strict side, like the rest of the plugin). It surfaced once the skill's own suite started running in CI. (`skills/knowledge-services/backends/markdown_export.py`)

### Added — `graphiti-memory` initiative (2026-09-15)

- **T-01 — Dependency gate, `backends.graphiti` in the schema and contract suite** Projects can declare an optional Graphiti backend (disabled by default) in their knowledge configuration, validated by the same schema and contract suite as the existing Kwipu adapter. (`agent-kits/shared/schemas/taxonomy.schema.json`, `agent-kits/shared/knowledge-schema.py`)
- **T-02 — Ontology derived from `taxonomy.json` and temporal relations** Graphiti now derives its entity types and relations from the project taxonomy, with no domain lists hard-coded in the plugin, and `--propose-config` suggests the mapping from the server's own entity types. (`skills/knowledge-services/backends/graphiti_model.py`)
- **T-03 — Write policy and authority** The single write path to Graphiti is documented (`knowledge-sync.py` after the curator's approval); no regular agent writes to the graph directly, and a repository gate enforces it. (`docs/agents/CONTRACTS.md`, `agents/knowledge-curator.md`)
- **T-04 — Adaptador `graphiti.py`: cliente, `health` y proveedores** Added a Graphiti MCP client (health check, streamable-HTTP handshake) and pluggable providers, laying the groundwork for the local knowledge-graph memory backend.
- **T-05 — `plan`/`apply` idempotentes sobre `outbox.py` y `mode: shadow`** The Graphiti backend now publishes approved knowledge idempotently (safe to retry, no duplicates) and defaults to a safe "shadow" mode that never reads from the graph.
- **T-06 — `verify`, `rebuild` reproducible y `revoke`** Removed knowledge entries are now marked invalid in the graph on the next sync (a safe tombstone, never a hard delete), and a full rebuild is reproducible and scoped to the project's own data.
- **T-07 — Router por configuracion e intent declarado** Knowledge queries can now declare an intent (`knowledge-find.py --intent temporal`): if the project's configuration routes that intent to a graph backend in read mode, the answer comes from the graph with its evidence, status and source path; anything else falls back to the local corpus.
- **T-08 — Capacidad `graphiti` registrada, setup/doctor y documentacion runtime** Projects can now turn on the optional Graphiti graph memory from `/setup` and see its state in `/doctor` (off, shadow, read or misconfigured, each with the fix); enabling it only edits the project's own knowledge configuration and never registers an MCP server or touches global settings.
- **T-09 — Aislamiento, modelos locales y seguridad** The repository now has a security regression suite for the Graphiti memory: hooks make no network calls, excluded data never reaches the graph, an invalid local model output degrades to dead-letter, and the MCP client refuses cloud metadata endpoints, public hosts and unsafe redirects.
- **T-10 — Interop, QA y retro** The Graphiti memory initiative ships with a QA report for its no-UI verification: every acceptance criterion is mapped to the tests that exercise it, and the plugin lint, evals and interop checks are green.

## [1.21.1] - 2026-09-22

### Fixed — Codex & OpenCode installs (2026-09-22)

- **`ad770e4` — El manifiesto del plugin viaja a OpenCode y `/doctor` distingue ausente de roto** User-scope installs now ship the `.claude-plugin/` manifest into the OpenCode plugin, and `/doctor` reports an absent field differently from a broken one, with a `.codex-plugin/` fallback. (`install/providers.mjs`, `agent-kits/shared/doctor.py`, `tests/installer.test.mjs`, `agent-kits/shared/test_doctor.py`)
- **`09f55b2` — Codex: `authentication` válido, alta en la raíz y sin duplicar la entrada** The Codex manifest now ships `authentication: ON_INSTALL` (`NONE` broke `marketplace list` entirely), `marketplace add` resolves `source.path` against the marketplace root, and the registry merge upserts in place — keeping foreign entries and collapsing historical duplicates. (`scripts/export-interop.py`, `install/providers.mjs`, `install/install.mjs`)
- **`8a35aaa` — Los 4 rojos preexistentes de Windows, diagnosticados y cerrados** `matarArbol` falls back to PowerShell CIM when `wmic` is missing (Win 11), the I2-1 test fakes `HOME`, the toast test gates on a real `python3` (the Microsoft Store stub fooled `command -v`), and the executable-bit test skips on Windows, where +x does not exist. (`install/install.mjs`, `tests/installer.test.mjs`, `tests/opencode-plugin.test.mjs`, `agent-kits/shared/test_doctor.py`)

## [1.21.0] - 2026-09-19

### Fixed — `jira-review-comments` initiative (2026-09-19)

- **T-01 — La skill `adversarial-review` publica el evento `revision`/`gaps` de CADA intento** The adversarial review now posts its verdict to Jira after every attempt (the `revision`/`gaps` comment with the graded gap table), so each task's issue shows the result of each verification; before, four pieces each assumed another one would post it and nothing reached Jira.
- **T-02 — Guardarraíl: test de propiedad única sobre los ficheros reales** A regression test now guards that exactly one piece owns posting the review verdict to Jira. (`tests/test_review_jira_owner.py`, `docs/roadmap/README.md`)
- **T-03 — `jira-flow.py` elige la sección del intento por las tareas pedidas** The review comment posted to Jira for a task now comes from that task's own review round, not from a different phase that happened to share the same attempt number.
- **T-04 — `ledger-lint.py` avisa de cabeceras de revisión que NO casan con el patrón** `ledger-lint` now flags review headers with the wrong shape so a task's Jira comment never silently comes from the wrong review round. (`agent-kits/shared/ledger-lint.py`, `tests/test_ledger_lint.py`)

### Added — `knowledge-services` initiative (2026-09-15)

- **T-01 — Esquema versionado `taxonomy.schema.json`, `backends` y plantillas** El plugin ahora valida la configuración de conocimiento del proyecto (`taxonomy.json`) y sus backends declarados, con un default seguro y sensible al proyecto (sin id_prefix ni rutas de categoría inseguras heredadas del plugin) cuando el proyecto no configura nada.
- **T-02 — Indice canonico y validador determinista sobre la taxonomia configurada** El plugin valida y construye un indice de conocimiento aprobado por proyecto, detectando IDs duplicados, versiones ausentes, enlaces rotos, rutas fuera de la carpeta aprobada o campos de frontmatter mal formados antes de exportarlos.
- **T-03 — Estructura e ignorados de derivados** El flujo de conocimiento del proyecto ahora separa claramente lo propuesto (`candidates/`) de lo aprobado (`approved/`), con las exportaciones a backends siempre excluidas del control de versiones, incluso en proyectos anidados.
- **T-04 — Agente knowledge-curator, docs y evals** Nuevo agente `knowledge-curator`, el unico que aprueba o rechaza conocimiento propuesto y lo mueve a `docs/knowledge/approved/`.
- **T-05 — Documenter propone, no promociona** `documenter` ahora propone (nunca aprueba) candidatos de conocimiento al cerrar la documentacion del proyecto. (`agents/documenter.md`, `docs/agents/documenter.md`, `docs/agents/ROLES.md`)
- **T-06 — Fase 4-bis Knowledge Gate** `/dev-cycle` gana la Fase 4-bis "Knowledge Gate": tras QA verde y documentar, cura los candidatos de conocimiento pendientes con omision honesta si no hay ninguno.
- **T-07 — `knowledge-sync.py`, contrato de adaptador y adaptador `test`** Nuevo motor interno `knowledge-sync` que publica el conocimiento aprobado del proyecto a servicios externos configurables, respetando siempre las reglas de enrutado por categoría.
- **T-08 — Adaptador Kwipu (`markdown-export`) y skill** El export a Kwipu ya escribe un Markdown con metadatos de origen y confianza por cada pieza de conocimiento aprobada, y avisa (sin tocar nada del stack) cuando el grafo se queda desactualizado.
- **T-09 — Opt-in en setup y doctor a traves del registro de capacidades** `/doctor` ahora avisa en vivo si una capacidad opcional (como Kwipu) esta desactivada, mal configurada o con el grafo externo desactualizado, y `/setup` ofrece activarlas y crear su configuracion en un solo paso.
- **T-13 — Registro de capacidades `capabilities.py`** `/setup` y `/doctor` podran enumerar las capacidades opcionales del plugin (Knowledge Gate, Kwipu y las que se añadan despues) desde un unico registro, sin codigo especifico por capacidad, con una sola lectura de `taxonomy.json` por consulta. (`agent-kits/shared/capabilities.py`, `agent-kits/shared/test_capabilities.py`, `agent-kits/shared/README.md`)
- **T-10 — Aislamiento, seguridad y regresion** Se añade una suite de regresión de extremo a extremo para el Knowledge Gate y se corrigen tres fallos heredados (listas de frontmatter que se truncaban con comentarios, un doble error de validación y un coste innecesario al indexar).
- **T-11 — Documentacion, espejos y changelog** La documentación de referencia (README ES/EN e índice del roadmap) ya refleja el estado y el alcance del Knowledge Gate y sus backends declarados. (`docs/README.md`, `docs/en/README.md`, `docs/roadmap/README.md`)
- **T-12 — Puertas completas, QA y retro** Cierra la implementacion de knowledge-services (esquema, curador, sincronizacion con backends y exportador Markdown para Kwipu) con su regresion end-to-end documentada.

### Fixed — `session-end-durable-capture` initiative (2026-09-17)

- **T-01 — `outbox.py`: cola atómica con claim, done y dead-letter** Nueva cola atómica compartida `agent-kits/shared/outbox.py` (claim exclusivo, reencolado de huérfanos, backoff, dead-letter, permisos privados), para el journal y los futuros exportadores de memoria.
- **T-02 — `redact.py` extraído de `journal.py` (una sola fuente)** `redact.py` extrae la redacción de secretos de `journal.py` a un módulo compartido único (CA-11), con copia declarada en `copias.json` para el paquete portable.
- **T-03 — `journal.py capture-end` + exec form en `hooks.json`** `SessionEnd` pasa a captura ultraligera (`journal.py capture-end`, exec form, `timeout: 5`): un envelope atómico en la cola, sin git, IA ni red. Un `Hook cancelled` ya no pierde la sesión.
- **T-04 — `journal.py replay`: claim, materialización, verificación, dead-letter** `journal.py replay` materializa la cola con claim exclusivo, cerrojo presupuestado, reintentos con backoff y dead-letter por item; la entrada lleva `cierre` y la fecha real del cierre.
- **T-05 — Reconciliación presupuestada en `SessionStart` y huérfanas** `SessionStart` drena la cola y recupera huérfanas en la misma pasada (`replay --con-recover`, 300 ms / 3 items, acotado en `dev.json`); `recover` a demanda sin tope, `purge --confirm`, avisos saneados
- **T-06 — `journal.py status` y sección «Journal» de `/doctor`** `journal.py status` y sección «Journal» en `/doctor` con contadores, huérfanas, dead-letter y remedio nombrado; triage del «Hook cancelled» (aviso del runtime frente a pérdida real).
- **T-07 — Bench de captura y matriz de garantías** `scripts/bench-session-end.py` mide la captura in-process (p95 ≤ 100 ms en CI) y comprueba que escribe; matriz de garantías en `observability` ES/EN y `FLOWS` ES/EN al flujo captura → cola → replay.
- **T-08 — GOT-011, changelog, interop y puertas** `GOT-011` documenta la causa y el remedio del `Hook cancelled`; checklist manual M-01 para verificar el hook en Codex real.

## [1.20.2] - 2026-09-15

### Fixed

- **Release metadata and roadmap index consistency.** The Claude Code marketplace metadata and plugin entry now stay aligned with the runtime manifests, and roadmap initiatives remain inside the rendered index table.

### Added

- **Knowledge services implementation plan.** A formal, scoped roadmap defines governed Markdown knowledge and an optional, derived Kwipu export while deferring Graphiti integration.

## [1.20.0] - 2026-09-11

### Fixed — `installer-registro-real` initiative (2026-09-11)

- **T-01 — Title screen and checkbox multiselect, still zero dependencies.** `npx @daycry/custom-agents` now prints a banner and lets you pick the runtimes with checkboxes (space marks, Enter confirms); the ones it detects come pre-selected. (`install/install.mjs`, `tests/installer.test.mjs`)
- **T-02 — Claude Code: the installer registers the plugin for real instead of copying the bundle.** It uses the official CLI when `claude` is on the PATH and writes the plugin registry itself when it is not, so hooks, the `/custom-agents:` namespace and updates all work. Copying the bundle into `.claude/` is now the explicit `--mode copy`, with a warning about what it loses. (`install/providers.mjs`, `install/install.mjs`, `tests/installer.test.mjs`)
- **T-03 — Codex: the plugin is enabled, not just copied.** The installer registers the marketplace through the CLI and sets `enabled = true` in `config.toml` (plus `[features] hooks`), writing wherever the key is already declared and checking the result before saving. That was the missing step that kept skills and prompts from showing up. (`install/providers.mjs`, `install/install.mjs`, `tests/installer.test.mjs`)
- **T-04 — OpenCode: the hook adapter is registered in `opencode.json`, not only copied.** The path is the one OpenCode actually resolves, relative to the config file. (`install/providers.mjs`, `install/install.mjs`, `tests/installer.test.mjs`)
- **T-05 — `/doctor` and `status` check the real registration instead of the presence of files.** Both read the same effective state across Claude Code, Codex and OpenCode, honouring the documented settings precedence (managed, local, project, user), so a bundle copied into `.claude/` no longer passes as «hooks registered» and a plugin that is installed but disabled is reported as inactive, naming the file that decides it. (`agent-kits/shared/doctor.py`, `install/install.mjs`)
- **T-06 — Installer documentation brought up to date in both languages.** INTEROP and INSTALL cover the install modes, the marketplace source, the fallback without the CLI and the two manifests, and the initiative ships a manual checklist for verifying Codex and OpenCode on a real machine. (`docs/INTEROP.md`, `docs/INSTALL.md`, `README.md`)

### Fixed — `usage-meter-transcripts` initiative (2026-09-10)

- **T-01 — `_project_transcript_dir()` codifica el `cwd` como Claude Code y se prueba SIN `--transcript-dir`** `usage-meter` vuelve a encontrar las transcripciones en Windows y en rutas con espacios o puntos: la clave de la carpeta se codifica como lo hace Claude Code (todo carácter no alfanumérico → `-`), así que el coste de generación de specs, planes y tareas puede volver a medirse en vez de estimarse. (`agent-kits/shared/usage-meter.py`, `agent-kits/shared/test_usage_meter.py`)
- **T-02 — `GOT-010`: la función que localiza las transcripciones tenía cobertura cero** Documentado en `GOT-010` por qué el coste medido del plugin era una estimación en Windows sin que ningún test lo viera. (`docs/knowledge/gotchas/GOT-010-usage-meter-nunca-encontro-las-transcripciones.md`, `docs/knowledge/README.md`)
- **T-03 — El parser suma también los JSONL de los subagentes (`<session-id>/subagents/agent-*.jsonl`)** `usage-meter` suma también los transcripts de los subagentes (`<session-id>/subagents/agent-*.jsonl`): antes contaba solo la sesión principal —un 44 % menos del coste real medido— y lo publicaba como medido. (`agent-kits/shared/usage-meter.py`, `agent-kits/shared/test_usage_meter.py`)

### Added

- **Project personas for the subagent brief (project-specialization, F1).** `agent-kits/shared/task-brief.py` now resolves the domain persona in a three-step cascade — `.claude/personas/<type>.md` of the PROJECT, then the plugin catalogue, then generic with a warning — so `- **Tipo**:` is no longer limited to the six shipped types and a team can inject its own doctrine into every dispatched task. Hardened by the two-lens review (24 gaps closed): per-step `OSError` guard, line-aligned truncation that never splits a fence or an HTML comment, visible open/close delimiters plus `#` neutralisation so a persona cannot impersonate `## Contrato de retorno`, and a content floor (`PERSONA_SUELO_CHARS = 1300`, above the largest catalogue persona) with a runtime warning that names the *measured* cause when the brief exceeds `BRIEF_TOPE_CHARS`. Docs: `docs/SPECIALIZATION.md` (+EN mirror), `FLOWS.md` §6d, `/specialize` row in `ROLES.md`. F2/F3 (the `/specialize` command and the `.claude/pieces.json` registry, `ADR-014`) are an approved design contract, not shipped yet. Manual entry: the ledger is still `en-progreso`, so `changelog-sync` will not pick it up until the initiative closes. (`docs/roadmap/2026-09-09-project-specialization/`)

## [1.19.0] - 2026-09-08

### Fixed

- **Every `.md` frontmatter is valid YAML again (187/187), so GitHub stops showing "Error in user
  YAML: mapping values not allowed in this context".** 64 files were affected — 6 agents, 5
  commands/skills, 41 knowledge entries, 10 roadmap artifacts and the architect template. The cause
  was always the same: a *plain* YAML scalar containing `: `. Each fix was chosen so the repo's own
  regex parsers keep reading the same value: long texts became folded `>` blocks (the style 12 skills
  already used, which keeps quoted triggers literal — evals stay at 135/135); `estado: aceptada
  (validada: X)` became `(validada por X)` instead of being quoted, because `knowledge-find.py`
  reads the state with `re.match(r"\s*([a-záéíóú-]+)")` and a leading quote would blank it; and
  template placeholders got quoted (`{{X}}` is a flow mapping to YAML). The index cell in
  `docs/knowledge/README.md` — where `knowledge-find.py` actually reads the state from — was updated
  in the same pass.
- **`lint_plugin.py` gained a gate for it, plus the parser fix that hid it.** A new
  `lint_frontmatter_yaml` reports the exact pattern as an ERROR with the three valid fixes; it was
  cross-checked against PyYAML over all 187 files and agrees on every one (flow collections like
  `tokens_reales: { entrada: 40 }`, comment-only values and quoted scalars are correctly accepted).
  Separately, `parse_frontmatter` did not fold `>`/`|` blocks — it returned `">"` — so the linter's
  own description checks were blind to any folded description while `evals/check.py`,
  `skill-index.py` and `_frontmatter_plegado` all folded correctly: the same key was read differently
  depending on who read it.

### Added

- **The plugin installs into Codex and OpenCode, not just Claude Code.** `scripts/export-interop.py`
  translates the repo's real pieces into the format each runtime reads — Codex gets a native plugin
  (`.codex-plugin/plugin.json`, `.agents/plugins/marketplace.json`, agents as `.toml` with
  `model_reasoning_effort`, commands as `/prompts:<name>`, a hooks file holding only the events Codex
  actually fires), OpenCode gets agents and commands with `permission`/`temperature` plus a JS hook
  adapter (`hooks/opencode-plugin.js`). Skills travel untranslated: their `name` + `description`
  frontmatter is already what all three runtimes require. 48 generated files, deterministic, with
  `--check` wired into CI and `release.py` so an out-of-sync interop never ships.
- **`npx @daycry/custom-agents` — a multi-provider installer with zero dependencies.** Interactive
  menu that marks the runtimes it detects, or `-p claude-code,codex,opencode` / `--all`, with
  `--scope project|user`, `--dry-run`, `status`, `list` and `uninstall`. It is idempotent, it
  **merges** your JSON config instead of clobbering it, and it records the exact list of files it
  wrote so `uninstall` removes those and nothing else — a file of yours inside one of its folders
  survives, and so does your configuration.
- **`docs/INTEROP.md` (+ English mirror) with the degradation table.** What works the same, what is
  substituted and what is simply lost per runtime — including the two gaps that matter: the
  per-agent guard hook of `implementer`/`architect` is a Claude Code `deny` and elsewhere the agent
  self-checks with `guardrail-check.py`, and the ledger progress notices never reach Codex because
  it only fires Pre/PostToolUse for `Bash`.

### Changed

- **The runtime `find` that resolves kits now knows six roots, two per runtime** (rule 5 of
  CONVENTIONS): `.claude`, `.codex` and `.opencode` per project, then `~/.claude`, `~/.codex` and
  `~/.config/opencode` — OpenCode's global directory is not `~/.opencode`. Neither Codex nor
  OpenCode looks for kits under `.claude/`, so without those roots a plugin installed in them would
  find its skills but not its toolkit. Applied to all 88 occurrences across 56 pieces.
- **Three skill descriptions now fit OpenCode's 1,024-character cap** (`api-contract`, `code-health`,
  `dependency-upgrade`): past that limit OpenCode does not warn, it simply does not load the skill.
  Only mechanics that already live in the skill body were trimmed — not one quoted trigger. The
  linter warns and `tests/test_export_interop.py` fails.
- **`release.py` bumps five manifests, not three**, and adds `export-interop.py --check` to its gates:
  the Codex manifests and `package.json` cannot announce a version the plugin does not have.

## [1.18.1] - 2026-09-08

### Fixed

- **The measured figures of the CHANGELOG ladder match the corpus again (467, not 539).** Trimming a task's
  `Changelog:` field — the very bullet that set the ceiling — lowered the real maximum after the figures had
  been written, leaving 11 `<!--m:…-->` marks stale across 5 files and CI red on `master`.
- **The doctrine copies are compared by content, not by raw bytes.** With `core.autocrlf=true` a branch
  checkout leaves the copy in CRLF and the original in LF, so `tests/test_doctrina_viaja.py` reported
  "differs" while the git *index* blobs were identical. It now normalises line endings and additionally
  asserts blob equality in the index, which is what actually travels.
- **That test decodes its child process as UTF-8** (`encoding=`), the rule `GOT-005` and
  `tests/test_console_encoding.py` enforce for every suite in the repo.

### Changed

- **`GOT-007` now records the general pattern, not just its first instance:** a green gate certifies the state
  it ran against, so re-run the gate that watches *exactly* what you touched after the **last** change — and
  remember `release.py` does not run pytest, so CI is the real gate.

## [1.18.0] - 2026-09-08

### Changed — `sin-motor-externo` initiative (2026-09-04)

- **T-01 — The README says what the plugin does, not whom it competes with** The README no longer compares the plugin with others: it describes what it does and stops offering to delegate implementation to an external engine. (`README.md`, `README.es.md`)
- **T-02 — `/dev-cycle` retires "Mode A": the native chain is the only engine** `/dev-cycle` has no external-engine mode and no `--superpowers` flag any more: the plugin's native chain is the single implementation engine, and the command is shorter with a single path.
- **T-03 — Attribution notes describe the pattern, not the source** The plugin's design notes explain the pattern they apply instead of citing which plugin it came from, without losing any of their technical content.
- **T-04 — The `skill-index` test fixture stops citing a non-existent flag (and the trimming is now tested)** The piece index injected at session start now has its long-`argument-hint` trimming under test, which it was not before. (`agent-kits/shared/test_skill_index.py`)
- **T-05 — The LIVE figures of the CHANGELOG ladder are re-measured when this ledger enters the corpus** The measured figures the CHANGELOG documentation asserts reproduce again against today's repo measurement. (`skills/changelog-sync/references/medicion-escalera.md`, `skills/changelog-sync/SKILL.md`, `docs/knowledge/adr/ADR-012-resumen-del-changelog-lo-escribe-quien-cierra-la-tarea.md`)

### Added — `memory-retrieval` initiative (2026-09-04)

- **T-01 — `knowledge-find.py` layer 1: query → compact hits** Agents can query the project's technical memory with one command instead of reading the whole index: every hit is a compact line with its state first, and the area matches without accents or case. (`agent-kits/shared/knowledge-find.py`, `tests/test_knowledge_find.py`, `tests/test_console_encoding.py`)
- **T-02 — Layer 2: `--related <ID>` with a curated graph** From any memory entry you can ask for its curated graph (what superseded it or what it supersedes, what else came out of the same initiative, what shares its area) instead of a chronological list. (`agent-kits/shared/knowledge-find.py`, `tests/test_knowledge_find.py`)
- **T-03 — Layer 3 (`--show`) and a rebuildable SQLite FTS5 index** A memory entry can be opened in full by its ID, and queries run against a full-text index under `.claude/` that rebuilds itself only when the corpus changes; when the index cannot be used, the query answers anyway by reading the files. (`agent-kits/shared/knowledge-find.py`, `tests/test_knowledge_find.py`, `.gitignore`)
- **T-04 — Index lint: `files ↔ rows` bijection and mandatory `area`** The memory index is now guarded: an entry without a row, a row without an area or a broken link fail the plugin linter and the suite, naming the file or the ID. (`tests/test_knowledge_index.py`, `scripts/lint_plugin.py`, `tests/test_lint_plugin.py`)
- **T-05 — Technical memory in `task-brief.py`, budgeted and routed by `Tipo`** The brief each subagent receives now carries the memory hits relevant to its task (by type, title and initiative), capped at 600 tokens and with each entry's state first; without memory in the project the brief is unchanged. (`agent-kits/shared/task-brief.py`, `agent-kits/shared/test_task_brief.py`, `agent-kits/shared/knowledge-find.py`)
- **T-06 — Memory of the active area at session start, with its own cap** On startup or resume (and after compaction), the context brings the memory hits for the active initiative's area, capped at 300 tokens and without displacing the piece index or the roadmap; disable with `sesion.memoria: false`. (`hooks/session-context.sh`, `tests/test_hooks_shell.py`, `agent-kits/shared/doctor.py`)
- **T-07 — The per-agent split in `knowledge-check.md` stops being prose only** Every agent now knows the exact memory command it must run (by area, entry type or task) instead of reading the whole index and deciding; the adversarial reviewer also consults the ADRs of the diff's area.
- **T-08 — `tests/test_memory_path.py`: the path is actually walked, with its mutant** The suite checks, without spending tokens, that the memory of a task's area really reaches the subagent brief and the session start, and that other areas' memory does not: remove the injection and the suite goes red. (`tests/test_memory_path.py`)
- **T-09 — `evals/` cases for the memory path** The evals suite checks that the implementer cites the gotcha of its area and the evaluator the estimation lesson that applies, and not the other way round, on a test project with invented technical memory. (`evals/cases/agent-implementer.json`, `evals/cases/agent-evaluator.json`, `evals/fixtures/project/`)
- **T-10 — `/doctor` scores memory health** `/doctor` no longer calls an installation healthy with its memory half-working: it counts curated entries by family and state, validates the memory index (❌ when an entry has no row), warns when the journal is still at 0 with curated memory around, and when CALIBRATION.md has gone more than 14 days without a row while initiatives closed afterwards, saying how many and which. (`agent-kits/shared/doctor.py`, `agent-kits/shared/test_doctor.py`)
- **T-19 — Closing the gaps from review attempt 1 (Phases 1-3)** Free-text memory queries ignore content-less words and rank title, area and ID above the body: a natural-language question returns what matters and a meaningless one returns nothing. The subagent brief carries the verification once, without previous reds or budget, and fits in 2,500 tokens; session start with several active initiatives counts hits once; `/doctor` validates the memory index with the linter's exact criterion.
- **T-11 — `UserPromptSubmit` hook: raw, unversioned log with an opt-out** Every user turn lands in a raw, unversioned log (`.claude/session-prompts-*.log`) for the session journal, with a per-turn `<private>` opt-out and a per-project one, and it never slows the session down. (`hooks/user-prompt-capture.sh`, `hooks/hooks.json`, `tests/test_hooks_shell.py`)
- **T-12 — `SessionEnd` writes `decisiones` and `pendientes` itself; `ADR-010` revised** The journal entry now carries real `decisiones` and `pendientes`, extracted without a model from the user's turns; `ADR-010` is revised: the hook does not return, it writes. (`agent-kits/shared/journal.py`, `hooks/session-journal.sh`, `agent-kits/shared/test_journal.py`)
- **T-13 — Opt-in AI session summary that always degrades** Opt-in AI session summary (`sesion.resumen: true`, `claude -p --bare`) that always falls back to the deterministic entry when there is no CLI, no key or no valid answer. (`hooks/session-journal.sh`, `agent-kits/shared/journal.py`, `agent-kits/shared/test_journal.py`)
- **T-14 — Journal → lesson-candidate promotion through the `/retro` gate** `journal.py candidatas` proposes as `propuesta` lessons the patterns that repeat across two or more sessions; `/retro` shows them and only the user promotes them. (`agent-kits/shared/journal.py`, `commands/retro.md`, `agent-kits/shared/test_journal.py`)
- **T-20 — Closing the gaps from review attempt 1 (Phase 4)** End-to-end journal privacy: `<private>` no longer leaks through the transcript, obvious secrets are redacted, the log is born git-ignored and 0600, and the entry is written atomically. (`agent-kits/shared/journal.py`, `agent-kits/shared/test_journal.py`, `hooks/user-prompt-capture.sh`)
- **T-15 — Plugin doctrine as assets, separate from the project's memory** The 9 estimation lessons travel with the plugin as the `evaluator`'s doctrine (byte-for-byte copies kept identical by a test); the consuming project's memory is still born empty. (`agent-kits/evaluator/assets/doctrina/`, `scripts/export-skills.py`, `tests/test_doctrina_viaja.py`)
- **T-16 — The `evaluator` estimates with that background without growing its prompt** `knowledge-find.py --doctrina` reads the plugin doctrine without touching the project's memory (every hit says where it comes from) and the `evaluator` prompt slims down to 15,024 bytes. (`agent-kits/shared/knowledge-find.py`, `agents/evaluator.md`, `tests/test_doctrina_viaja.py`)
- **T-17 — `/retro` fires when an initiative closes** The retro is a gate of the `/dev-cycle` closeout (`retro-gate.py`: `retro.md` + row in `CALIBRATION.md`, exit 0 required), not a command someone has to remember. (`commands/retro.md`, `commands/dev-cycle.md`, `agent-kits/shared/doctor.py`)
- **T-18 — ES/EN docs and the `docs/knowledge/` entries born here** The ES/EN docs describe turn capture, the opt-in AI summary, the doctrine and the retro gate; ADR-013 fixes the three memory layers and LES-015 the privacy lesson from Phase 4.
- **T-21 — Closing the gaps from review attempt 1 (Phases 5-6)** The retro gate accepts the real format of retros and joins the console-encoding suite; the doctrine headline comes from the body; the spec moves to `implementada` only once the gate is open.

## [1.17.1] - 2026-09-04

### Fixed — `ci-sin-identidad-git` initiative (2026-09-04)

- **T-01 — The identity belongs IN the repo, not in the test's `git` calls** The repo's suite no longer depends on whoever runs it having a git identity configured, so CI is green again. On a GitHub Actions runner there is no global identity, git exits 128 and `release.py`'s own commit fails — which is why 11 tests were red there while passing on every development machine. (`tests/test_release.py`)
- **T-02 — The guard, and the product's contract** If anyone writes another fixture that creates a git repo without an identity, the suite goes red saying why; and it is now proven that `release.py` without a configured identity writes the files and explains what to do instead of blowing up. (`tests/test_release.py`, `docs/knowledge/gotchas/GOT-006-sin-identidad-git-en-ci.md`, `docs/knowledge/README.md`)

## [1.17.0] - 2026-09-04

### Changed — `changelog-brief` initiative (2026-09-04)

- **T-01 — The summary ladder (`Changelog:` field → 1st sentence → main clause → title)** Each task's bullet is now a one- or two-sentence summary, and when no material fits it falls back to the task title rather than truncating a sentence mid-way. (`skills/changelog-sync/scripts/changelog-sync.py`, `skills/changelog-sync/scripts/test_changelog_sync.py`)
- **T-02 — Key files: three, and none when the list says nothing** Bullets no longer drag along lists of five repeated paths: up to three are shown, and none at all when the task touches so many that the list would not inform. (`skills/changelog-sync/scripts/changelog-sync.py`, `skills/changelog-sync/scripts/test_changelog_sync.py`)
- **T-03 — The nudge that gets the field written (`--check` and `ledger-lint`)** When checking the changelog before a release, the script names the closed tasks whose summary is unwritten — without blocking anything. (`skills/changelog-sync/scripts/changelog-sync.py`, `skills/changelog-sync/scripts/test_changelog_sync.py`, `agent-kits/shared/ledger-lint.py`)
- **T-04 — Getting the field written: `implementer`, task template and `/dev-cycle`** On closing a task, the implementing agent writes one sentence in the ledger about what changes for whoever uses the project, and that sentence is what reaches the release notes. (`agents/implementer.md`, `agent-kits/planner/templates/tasks.md`, `commands/dev-cycle.md`)
- **T-05 — Docs and memory** The skill's documentation and the ledger conventions describe the real ladder and the new field, with the measurement that picked each cap and the cases where the result is still poor.
- **T-06 — Closing the gaps from review attempt 1 (field parsing, abbreviation guard, tests pinned with literals, figures re-measured)** An empty or half-written summary in the ledger no longer leaks into the CHANGELOG as if it were the task's note, and the two-sentence trim no longer eats the second sentence over an abbreviation.
- **T-07 — Closing the gaps from review attempt 2 (the script prints the figure, not the prose)** Figures the docs assert are now measured by the script and checked by the suite. And a hand-written summary no longer gets lost for quoting a template, ending in an abbreviation, or carrying a glob.

## [1.16.0] - 2026-09-04

### Added — `parity-core` initiative (2026-09-03)

- **Configurable model tiering, two layers** (`ADR-009`): every agent declares `model` **and `effort`** (official values `low|medium|high|xhigh|max`, linter-enforced), and `.claude/dev.json` `"modelos": {"<agent>": {...}}` overrides it per agent. `agent-kits/shared/model-tier.py` resolves the effective tier (frontmatter + config, with `fuente` per field) and the four orchestrators pass `model` to the Agent tool. Honest limit: the Agent tool documents no per-invocation `effort`, so that key is informative — only the frontmatter's is effective. `/setup` step 5-quater edits it.
- **`architect` agent + `design.md`**: from an approved spec it explores the repo and produces 2-3 options with trade-offs, criteria and a recommendation; the **orchestrator** presents them in digestible chunks (AskUserQuestion in Cowork, numbered list in CLI), collects the choice and re-invokes the agent to fix `opcion_elegida`, write the ADR and move `design.md` to `aprobado`. Opt-in from `/pm-cycle` (after go) and `/dev-cycle` Phase 2-a; `planner` reads it and respects the chosen option. Its own `PreToolUse` guard hook (writes only `design.md`, the `design:` frontmatter and `docs/knowledge/adr/`).
- **`tdd` skill** — single source of RED-GREEN-REFACTOR: the iron law (code written before its test is deleted and rewritten after the red), mandatory red evidence in the ledger, what TDD is *not*, declared exceptions, an 8-row rationalisation table, `references/anti-patterns.md` and `references/by-stack.md` (how to run one failing test in pytest/jest/vitest/phpunit/go). `implementer` and `task-brief.py` reference it instead of repeating the method.
- **`reviewer` agent (read-only)** executes each lens for `adversarial-review` (no `Write`/`Edit` in `tools`, by construction), with a fixed output contract; falls back to a generic subagent when unavailable. Plus shared references `docs-style` (ES/EN technical writing rules, loaded by documenter/analyst/planner/architect) and `plugin-dev/references/claude-code-contracts.md` (every official contract used, with URL and verification date, so pieces stop re-fetching the docs).

### Added — `memory-health` initiative (2026-09-03)

- **`session-journal`** (`ADR-010`): a `SessionEnd` hook plus `agent-kits/shared/journal.py` writes one deterministic entry per session in `docs/knowledge/journal/` (active initiative, files touched, tasks that changed state, closed meter markers), idempotent by `session_id`, re-injected on startup/resume (≤ 25 lines). Only writes in projects that use the plugin; excluded from the Confluence mirror; entries are versioned (opt-out documented). **No AI summary**: the official `SessionEnd` contract ignores hook output, and that is recorded rather than faked.
- **`code-health` skill** (`code-health.py`): language-agnostic report with four measures — duplication by normalised token shingles with `file:line` pairs, size/nesting/long functions, hotspots (git churn × size) and aged TODO/FIXME — with MD, `--json` and `--baseline`; `evaluator` uses it to weigh risk, `planner` to open debt tasks.
- **`dependency-upgrade` skill** (`deps-inventory.py`): 7 manifest formats plus lockfiles, official `outdated` when the toolchain is present (never invents a "latest"), semver jump classification, and a drafted upgrade spec for `evaluator` to price. Bounded against `nemesis` (vulnerabilities).

### Added — `superiority` initiative (2026-09-03)

- **`/doctor`**: deterministic, side-effect-free diagnosis of the installation — tools, plugin resolution, registered hooks, statusline, `.claude/` configs, work state (orphan meter markers, active initiatives, last journal entry) and plugin version without network — with a ✅/⚠️/❌ verdict and a **suggested fix per line**; MD and `--json`, exit 0/1. `/setup` offers it when it finds prior config.
- **`changelog-sync` skill**: `[Unreleased]`/`[Sin publicar]` entries in both CHANGELOGs derived from closed ledgers (one bullet per task, category by heuristic with a `changelog:` override), idempotent by slug, `--dry-run`/`--only`/`--check`; `release.py` runs `--check` as a warning in its preconditions.
- **`unit-tests` skill** (`LES-013`): the testing pyramid and `coverage-gate.py` (pytest/jest/vitest/phpunit/go, `--changed-only` measures just the diff's files, exit 2 rather than inventing a percentage). Deliberately a **shared skill used by `implementer` and `qa`, not a new agent** — the first application of the "one role, one owner" rule.
- **Performance lens (D)** in `adversarial-review`, conditional like the security lens: `review-lens-select.py` detects N+1 patterns, I/O in loops, `await` inside `for`, and repository/query/cache paths; configurable via `revision.lenteRendimiento`.
- **`api-contract` skill**: `openapi-lint.py` validates OpenAPI 3.x structure with no external dependencies and `--diff` reports breaking changes between two versions; contract-first flow wired into `planner` and Lens A.

### Changed — `roles-and-jira-flow` initiative (2026-09-03)

- **One role, one owner** (`ADR-011`, matrix in [`docs/agents/ROLES.md`](docs/agents/ROLES.md)): the plugin **removes** pieces for the first time instead of only adding them. `pdfy` is retired (it wrapped the `to-pdf` skill, which already self-invokes) and the `discovery` skill is absorbed into `analyst` (both promised "turn a vague idea into a spec"); the `qa` ↔ `unit-tests` and `adversarial-review` ↔ `reviewer` boundaries are written down. The linter gains a heuristic guard against two pieces claiming the same literal trigger. **9 agents, 17 skills, 12 commands.**
- **Full Jira cycle, deterministic and signed by agent** (`LES-014`): `jira-flow.py` turns the cycle into seven events — `arrancar` (→ *In progress*), `implementado` (what was done, evidence, files, measured hours), `revision`/`gaps` per review attempt, `qa-verde`/`qa-rojo`, and `aprobado` (→ *Done*) — returning ordered `ops` (label → transition → comment → worklog). **Every comment carries the agent that wrote it** on its first line (`> 🤖 [custom-agents · implementer]`) and a per-agent label (`ca-implementer`, `ca-reviewer`, `ca-qa`, `ca-orquestador`) so Jira can be filtered by author. The model neither drafts comments nor composes calls: templates are fixed (5 files, 742 bytes; only the event's own template is loaded) and the sequence is described **once**, in `/dev-cycle` Phase 3.
  - **Done is earned, not announced**: `aprobado` is the orchestrator's alone and is refused (exit 2) without a gap-free review section in the ledger **and** `--qa-verde` (the exit 0 of `qa-gate.py`); `gaps` reopens the issue.
  - **The implementer is notified through its brief**, not through Jira: `task-brief.py` injects the last attempt's gaps from the ledger. Jira is the mirror for the team; the ledger stays the source.
  - Idempotent per event in `jira-state.json` (`--force` to repeat), grouped per task (`--batch` per phase), hour logging still delegated to `worklog.py` (daily cap and bank untouched), and with Jira disabled the whole cycle returns `ops: []` in silence. Cost of the cycle measured and documented in `docs/observability.md`.

### Added — `activation-reliability` initiative (2026-09-03)

- **Behaviour evals for every piece of the plugin (`evals/`).** A `description` is a promise of activation; now it is tested: 31 case files (12 skills · 11 commands · 8 agents) with 96 cases — 62 positives (literal trigger or paraphrase, expected artifacts/mentions) and 34 *neighbour* negatives (same vocabulary, different intent, with the expected redirect). `evals/check.py` runs statically in CI (schema, coverage ≥ 2 positives + 1 negative per piece, unique ids, literal triggers really present in the description, no corporate data); `evals/run.py` runs them locally in headless sessions (`claude -p --plugin-dir … --output-format stream-json`, flags verified against the official CLI reference) over a copy of `evals/fixtures/project/`, detects activation from the `Skill`/`Agent` tool calls, classifies failures (`no activó` · `activó sin deber` · `permiso denegado` · `expectativa` · `timeout`) and writes `evals/reports/<date>.json`. Recorded as lesson `LES-011`.
- **Piece index injected at session start** (`agent-kits/shared/skill-index.py` + `hooks/session-context.sh`, the `using-superpowers` pattern): a deterministic, cached, ≤ 45-line / ≤ 3,500-char index of commands, skills and agents built from the frontmatters, with the rule "check whether a piece applies before any task", re-injected after compaction (`startup|resume|compact`). Opt-out with `.claude/dev.json` `"sesion": {"indice": false}`. Commands are invoked by `/` **or by description**, like skills — the index, `CONVENTIONS` and `quick-implement` no longer claim otherwise.
- **Rationalisation tables** (shared fragment `agent-kits/shared/rationalization-table.md`, the "iron law" pattern): 8 rows of *excuse the model gives itself → why it does not hold → what to do instead*, placed right before the DoD/verdict of `implementer`, `adversarial-review` and `qa`, replacing equivalent prose. `lint_plugin.py` now warns when a piece has no positive eval case or when a description exceeds 1,200 characters.

### Added — `plan-and-diet` initiative (2026-09-03)

- **Token diet of the three big skills** (progressive disclosure, `ADR-008`): `jira-sync` 289 → 149 lines, `confluence-publish` 432 → 196, `cybersecurity` 976 → 167, with the detail moved verbatim to `skills/<skill>/references/*.md` (12 new files) and a "read X only when you reach step Y" table in each SKILL.md. Zero loss verified paragraph by paragraph (`tests/test_skill_size.py --diet-check <skill> <ref>`); every step anchor other pieces cite (`Paso 0-ter/7/8/9`, "Qué sube y qué no"…) is preserved. Hard limit 250 lines (test) and linter warning from 200.
- **Mandatory `Verificación` field per task**: the planner template (and the fast-track lightweight ledger) declare `verificacion: obligatoria` and each `T-XX` carries `- **Verificación**: \`<command>\` → <expected result>` (inline with `·` or as a sub-list; `lectura: …` for prose). `ledger-lint.py` makes a missing or empty field a hard incoherence only when the ledger declares it (the 20 existing ledgers validate byte-identically); `task-brief.py` injects it into the subagent brief (also when the field already records a previous execution — it asks to re-run); `implementer`/`planner`/Lens A require the evidence.
- **Optional headless CI** (`headless.yml`, `workflow_dispatch` + weekly): with `ANTHROPIC_API_KEY` as a job-level `env` (secrets cannot be used in `if:`), it installs Claude Code, runs a cheap eval subset (`run.py --bare --target …`) and a real-hooks check on the fixture whose evidence is the witness file `.claude/.progress-last` written by `progress-line.sh` plus the plugin listed in `system/init.plugins`; without the secret every step is skipped and a guard step fails if any ran. Closes the "hooks in a real session" verification that was manual.

### Added — `distribution` initiative (2026-09-03)

- **Portable "skills only" export** (`scripts/export-skills.py --format claude|agents-md|cursor|all`): a Claude-Code-agnostic package with the 10 portable skills, their `references/` and pure-Python scripts, the 13 shared fragments they cite, an `AGENTS.md` index (Codex, Copilot…) and a `.cursor/rules/*.mdc` rule, with `find "$PWD/.claude"` lookups rewritten to `${PORTABLE_ROOT:-.}`, a README (ES+EN) with the "what travels / what does not / why" table and a sha256, a dedicated marker file before any overwrite, and `--check`. Deterministic (`diff -r` empty between runs); the Release workflow attaches `custom-agents-skills-portable-<ver>.zip` reproducibly (`SOURCE_DATE_EPOCH`).
- **`release.py` now does the whole release** (lesson `LES-012` — the two traps of the v1.15.0 release): moves `[Unreleased]`/`[Sin publicar]` to `## [X.Y.Z] - date` in both CHANGELOGs and adds the release link (aborts on empty notes unless `--allow-empty-notes`), refuses a version ≤ current, a dirty tree or an existing tag, runs `lint_plugin.py` + `evals/check.py` and checks the `*.MANUAL-COPY` copies before writing anything, restores the executable bit of versioned `.sh` files (`git update-index --chmod=+x`, the Windows trap), keeps CRLF, and offers `--dry-run`/`--check`. Default behaviour (bump + commit + tag) unchanged.
- Distribution polish: `displayName` and 18 keywords in `plugin.json`, `marketplace.json` synchronised (`tests/test_manifests.py` checks listed skills/commands == real ones, both directions); README ES/EN with a copy-paste 5-step quickstart, "What you'll see" and an honest "Compared with superpowers" section; `CONTRIBUTING.md`; GitHub issue forms + PR template (`github-templates.MANUAL-COPY/` mirrored to `.github/`, watched by `tests/test_ci_manual_copy.py`). The 7 legacy `.sh` of `agent-kits/nemesis` and `agent-kits/qa` recover their executable bit.

### Fixed — `windows-console` initiative (2026-09-03)

- **Every script survives a non-UTF-8 console** (`GOT-005`): on Windows with a `cp1252` locale, `python scripts/release.py` died with `UnicodeEncodeError: 'charmap' codec can't encode characters` — reported with a real traceback. Root cause: the crash happens in the **piped child**, where Python falls back to the locale ANSI codepage, not in the PowerShell console itself. The 28 versioned scripts that print symbols or read `stdin` now reconfigure `sys.stdin`/`stdout`/`stderr` to UTF-8 with `errors="replace"` at startup, and the **parent** side is fixed too: 56 `subprocess` calls capture with an explicit `encoding`, and the eight inline `python3 -c` blocks in `hooks/` and `statusline/` carry `PYTHONIOENCODING=utf-8:replace`. No ASCII fallback mode: measured, `reconfigure` beats `PYTHONIOENCODING`, so the output stays UTF-8 and `errors="replace"` never fires.
- **The scope guard no longer fails open**: `guardrail-check.py` read the hook payload with the locale codec and turned the resulting `UnicodeDecodeError` into a silent *allow* — under `cp1252`, a single emoji in the written content disabled the `implementer`'s branch and scope guards. It now decodes as UTF-8 and denies as intended.
- **A crash is never presented as a verdict**: `release.py` told you `changelog-sync --check: PENDIENTE` when the check had actually crashed (both exit 1). The three preconditions now distinguish `OK` · `FALLA (exit N)` · `ERROR al ejecutar` (traceback in stderr, or exit ∉ {0,1}), print the last three stderr lines and **block** the release — while a legitimate "notes pending" stays a non-blocking warning.
- **The rule is enforced, not just written**: `lint_plugin.py` warns structurally (`ast`, so a snippet buried inside `main()` or quoted in a docstring no longer passes) and `tests/test_console_encoding.py` runs every script under `PYTHONIOENCODING=cp1252` and `ascii`, discovering the list dynamically so a new script that prints symbols fails until it carries the snippet. Three adversarial review passes are recorded in the initiative's ledger, including the two attempts where the guard was found to have holes.

## [1.15.0] - 2026-09-02

### Added — `live-visibility` initiative (2026-09-02)

- **Live progress while tasks run.** New deterministic script `agent-kits/shared/progress-report.py` (`line` / `active` / `session`, `--json`) built on a `parse_ledger()` now exposed by `ledger-lint.py` (CLI output byte-identical on every existing ledger). Three new informative hooks in `hooks/hooks.json`: `progress-line.sh` (PostToolUse on any `docs/roadmap/*/tasks.md` edit → one-line `systemMessage` "📋 <slug> · T-04/12 (33%) · phase 2/4 · in progress: T-05 …", debounced), `subagent-progress.sh` (SubagentStop → active initiatives) and `session-context.sh` (SessionStart `startup|resume|compact` → `additionalContext` with active initiatives, open tasks and orphan usage-meter markers, so a resumed or compacted session picks up where the ledger says). Zero output when nothing is active.
- **Opt-in statusline** `statusline/roadmap-statusline.sh` (model · session cost · context % · roadmap progress), wired through `/setup` step 5-bis (default No; never overwrites an existing `statusLine`). `lint_plugin.py` gains `lint_hooks()` (valid JSON, existing commands; executable bit is a warning). Docs ES+EN (`CONVENTIONS`, `FLOWS` §6b, `observability`, READMEs).

### Added — `deterministic-guardrails` initiative (2026-09-02)

- **The implementer's hard guardrails move from prose to a PreToolUse hook with tests.** `agent-kits/shared/guardrail-check.py` (+ wrapper `hooks/implementer-guardrail.sh`) denies, with a one-sentence reason: writes under `docs/roadmap/**` other than `tasks.md` (incl. `testing/**`), writes under `docs/security-scan/**`, writes to code while on `main`/`master`, `git push --force|-f|--force-with-lease|+refspec`, `git branch -D`, leaving the feature branch via `checkout/switch main`, `rm -rf` on `/`, `~`, `.git` or `.` — also inside `sh -c "…"`/`bash -c`/`eval`, without false positives on commit messages, `grep` or `echo`. Registered **only** in the agent's frontmatter `hooks:` (never in the global `hooks/hooks.json`: planner/evaluator/analyst legitimately write to `docs/roadmap/`) — recorded as `ADR-007`. Configurable in `.claude/dev.json` → `"guardrails": false | {"alcance","git","ramaPrincipal"}`; without python3 it never blocks (warns once).
- **`scope-check.py`** compares the branch diff (committed + uncommitted + untracked) against the ledger's `Archivos` fields (globs, `(nuevo)`, folders; `**/` = zero or more dirs) and gates the adversarial review: exit 1 sends out-of-scope files back to the implementer as an Important gap without spending reviewers. Replaces the manual "git diff --stat only in scope" check in the implementer's DoD and in `quick-implement`.
- `lint_plugin.py` validates the native agent frontmatter fields `skills:` (exists, ⊆ `dependencies.skills`, warns above 16 KB of preloaded content) and `hooks:` (commands exist). Conventions ES+EN: two hook classes — informative (global, always exit 0) and guard (PreToolUse deny, agent-scoped only, script+tests, opt-out). `ledger-lint.py` recognises «Fase única» summary rows (no more false legacy warning on fast-track ledgers).

### Added — `adversarial-review` skill (2026-09-02)

- **The two-lens adversarial review becomes a reusable skill** (`skills/adversarial-review/`) — the single source of the method that `/dev-cycle` Phase 3 and `quick-implement` now invoke, also usable on demand on a branch or range without a ledger ("review this diff"). Lens A (spec/plan/constitution conformity, per-criterion ✓/✗) and Lens B (correctness defects only) keep their literal prompts; a **conditional Lens C (security)** runs only when `scripts/review-lens-select.py` detects sensitive paths (auth/session/token/secret/crypt/permissions/upload/payment/.env/Dockerfile/workflows, token-anchored, prose and `docs/**` excluded) or added lines (`eval(`, `os.system`, `innerHTML`, `pickle.loads`, `yaml.load(`, SQL concatenation, keys/tokens…) — configurable via `.claude/dev.json` `"revision": {"lenteSeguridad": "auto|siempre|nunca"}`. Merge + Critical/Important/Minor grading, 3-attempt loop with state hand-over, rebuttal with evidence, ledger table «Revisión de dos lentes — intento N», `docs/knowledge/` promotion and Jira comment are all in the skill; `commands/dev-cycle.md` shrinks by 25 lines and keeps only the orchestrator's part (attempt counter, `[revisión]` worklog per attempt). Lesson `LES-010` records why (real catch rate across 5 initiatives). CI (`ci.yml.MANUAL-COPY`) now runs pytest per folder, so the new suites are covered.

### Fixed — `debt-cleanup` (2026-09-02)

- Every debt the three initiatives above had accepted is now paid: `progress-line.sh` debounce is atomic (`flock` + rename; honest fallback without `flock`), task titles with inner bold render clean, `hooks/hooks.json` is `100644` and the linter warns on executable JSON; the implementer guardrail is case-insensitive (Windows) and allows the roadmap index `docs/roadmap/README.md` (`CALIBRATION`/`DRIFT`/`BACKLOG` stay denied by design — they belong to commands); Lens C stems are bounded (`tokenizer.py`/`helmet.py`/`author.md` no longer trigger) and `.claude/dev.json` `revision.excluir` globs exclude paths from the route heuristic (content still counts); `/setup` step 5-ter asks for `revision.lenteSeguridad` (auto/siempre/nunca); `lint_plugin.py` warns when `ci.yml.MANUAL-COPY` drifts from `.github/workflows/ci.yml` (+ `tests/test_ci_manual_copy.py`) and no longer flags compound skill names as generic. New **shell suite for hooks** `tests/test_hooks_shell.py` (20 cases: the 3 progress hooks, the guardrail wrapper incl. no-python3 degradation, the 2 legacy hooks and the statusline). `docs/observability.md` (+EN) gains a 3-step manual check of the hooks in a real Claude Code session.

### Changed

- **`jira-granularity` closed**: the manual dry-run gate (T-08) ran against a disposable issue on the test project and verified the four connector capabilities (markdown checklist in the description via `editJiraIssue`, several worklogs per issue, review comment with the fixed template, `[revisión]` worklog). Two findings, recorded as `GOT-004` and applied to `jira-sync`: the closing transition is resolved by `statusCategory.key == "done"` (never by name or fixed id — transition "Done" landed on a localised status), and issues are created with an **explicit `assignee`** (`me` | `none`, asked once and persisted in `.claude/jira.json`) so a project default assignee never notifies a teammate. `docs/atlassian-connector-notes.md` extended (markdown in description/comments/worklogs, `\|` escaping in cells).

## [1.14.1] - 2026-08-20

### Changed

- **Neutral placeholders across every example, so the public repo carries no environment-specific values.** The plugin metadata's author email now uses the maintainer's GitHub noreply identity, and every sample that named a concrete Atlassian site, Jira project key, Confluence space or in-house project was replaced with neutral stand-ins (`PROJ` / `PROJ-59`, `DOCS`, `miapp`, `<usuario que autoriza>`, generic source paths). Touches `skills/jira-sync/SKILL.md` and its picker template, `skills/confluence-publish`'s asset templates and `confluence.example.json`, `agents/nemesis.md` plus its report schema, `agents/documenter.md` with `agent-kits/documenter/taxonomy.md`, and the roadmap history. **No behaviour change** — prompts, scripts and tests are untouched in substance; only the illustrative values differ.

### Docs

- Closed the documentation gap for this release's two initiatives (curated Confluence policy, `docs/knowledge/` technical memory): root `README.md`/`README.es.md` "What you get" table, `CLAUDE.md`, both documentation indexes (`docs/README.md`, `docs/en/README.md`), `agent-kits/shared/README.md`'s fragment inventory, and a short "technical memory" note on each involved agent's page (`docs/agents/evaluator.md`, `planner.md`, `implementer.md`, `qa.md`, `documenter.md`).

## [1.14.0] - 2026-08-20

### Added — `knowledge-split` initiative (2026-08-20)

- **One file per entry for `docs/knowledge/gotchas` and `LESSONS`, matching `adr/`'s pattern.** Predictable growth, selective reading and parallel-write collisions motivated the split: `docs/knowledge/gotchas/<slug>.md` and `docs/knowledge/lessons/<agent>-<slug>.md` replace the two aggregate files, migrated verbatim (same text, same acceptance trace) — recorded as `ADR-006`.
  - **`README.md` becomes the entry index**: every row now links straight to its own file instead of `gotchas.md`/`LESSONS.md#agent`.
  - **`agent-kits/shared/knowledge-check.md` goes SELECTIVE**: read the index, then open only the specific entry file that matches the task's area — never the whole folder.
  - **File collision disappears for gotchas/lessons** (like `adr/` already had it): only the ADR's `id:` collision risk remains (D4, still deferred).
  - **Old `gotchas.md`/`LESSONS.md` become ≤5-line redirect stubs** (remote writes cannot delete files on a user's disk); freshly installed projects never see a stub — the folders are born directly.
  - Updated every writer (`/retro`, `debug-root-cause`, `qa`) and reader (`evaluator`, `planner`, `implementer`, `qa`, `documenter`) that cited the old paths, plus `docs/CONVENTIONS.md` rule 10, `docs/FLOWS.md` and `docs/INSTALL.md` (+ English mirrors), and a new Confluence-scope test fixture under `docs/knowledge/gotchas/`.

### Added — `knowledge-ids` extension (2026-08-20)

- **ADR-style IDs for gotchas and lessons, agent kept in the slug.** Extends `knowledge-split`'s one-file-per-entry split with sequential IDs matching the `ADR-NNN` pattern: `docs/knowledge/gotchas/GOT-NNN-<slug>.md` and `docs/knowledge/lessons/LES-NNN-<agent>-<slug>.md`, with `id: GOT-NNN`/`id: LES-NNN` in the frontmatter — the 12 existing files were `git mv`'d (real renames, content untouched) and numbered chronologically (backfill first, then by index order). `README.md` shows the ID per row; `knowledge-check.md`'s selective-reading globs and every writer/reader that cited a path pattern were updated to match. The `id:` collision note in `knowledge-write.md` now applies to all three families (ADR/GOT/LES), same mitigation (renumber + declare in the retro) — recorded as an amendment to `ADR-006`.

### Added — `knowledge-capture` initiative (2026-08-20)

- **Cross-cutting technical memory for the plugin's agents, `docs/knowledge/`.** Generalizes the bookend pattern from `agents/nemesis.md` (`docs/security-scan/STATE.md`+`MEMORY.md`) into a project-wide, always-active (no opt-in) memory of design decisions (ADR), proven traps (gotchas) and process lessons — "what should never have to be re-discovered".
  - **Where it lives:** `docs/knowledge/adr/ADR-NNN-<slug>.md` (template `agent-kits/shared/templates/adr.md`), `docs/knowledge/gotchas.md` and `docs/knowledge/LESSONS.md` (grouped by agent), with a manual index `README.md` (the generated index + linter stay deferred until there is evidence of need — >15 entries or an ADR ID collision).
  - **Anti-bureaucracy threshold:** an ADR only if a decision closes a real alternative AND (affects 2+ pieces or was taken at a decision gate); a gotcha only if it cost at least one debugging cycle or nearly broke a product guarantee. Target: 0-2 entries per initiative.
  - **Writers:** `planner`/`implementer` write an ADR when a design decision crosses the threshold; `debug-root-cause` writes a gotcha when it closes its Phase 4 (confirmed root cause); `qa` writes a gotcha when a justified flaky turns out to be a pattern (2+ cycles), not an accident; `/retro` now produces a **second output** of qualitative technical learnings, in addition to its numeric `CALIBRATION.md` row.
  - **Reading loop (`agent-kits/shared/knowledge-check.md`):** `evaluator`, `planner`, `implementer`, `qa` and `documenter` read the short index first and open only the entries in their area (progressive disclosure, protecting the `2026-08-10-token-diet` investment) — `evaluator` → `LESSONS.md`; `planner` → `adr/`+`LESSONS.md`; `implementer` → `adr/`+`gotchas.md`; `qa` → `gotchas.md`; `documenter` → everything.
  - **Proof of the mechanism:** the "three lessons from the first real calibration" that used to live hardcoded in `agents/evaluator.md` were migrated verbatim to `docs/knowledge/LESSONS.md#evaluator` — the prompt now reads them from the file. Verified with a disposable smoke-test evaluation: the three lessons are still cited and applied, sourced from the file, not the prompt.
  - **Seed backfill:** the 5 existing `retro.md` files' technical learnings, and `confluence-policy`'s 5 design decisions as the first 5 ADR.
  - Retires the "Notas de implementación" section from the planner's `tasks.md` template (the qualitative record now belongs in `docs/knowledge/`, not a catch-all drawer). `docs/knowledge/**` is explicitly documented as publishable by default in `confluence-publish`'s scope (with its own fixture/test). New rule 10 in `docs/CONVENTIONS.md` (+ English mirror) and an extension of `docs/FLOWS.md`'s trigger→artifact matrix (+ English mirror).

### Added — `confluence-policy` initiative (2026-08-20)

- **Explicit publication policy for Confluence, closing 5 gaps of the publish/pull circuit before the first real `enabled: true`.** The mirror had a policy-free default (`include: ["**/*.md"]` + two exclusions): it would have published the duplicated EN tree, the plugin's own internal docs (`docs/examples/`, `docs/agents/`) and all 11 roadmap initiatives in full. Now the default `exclude` is **curated** (opt-out, decision D1): out go `docs/en/**`, `docs/examples/**`, `docs/agents/**`, `docs/**/atlassian-connector-notes.md`, and each initiative's plan/ledger (`improvement-plan.md`, `tasks.md`, `test-plan.md`) — Confluence keeps the **decision** (`spec.md`), the **budget** (`evaluation.md`) and the **result** (`retro.md`), not the execution board.
  - **Missing triggers closed** (D3): `implementer` now syncs Confluence when **closing each phase** (not per task, not only at the end) — with an explicit note that `tasks.md` itself stays out of the mirror by policy even though the trigger fires. `/retro`, `/spec-drift` and `/roadmap-brief` now apply the shared opt-in step at their close, same as the rest of the chain.
  - **qa's binary evidence** (D4): `**/testing/**` is excluded by default — the qa report embeds screenshots the Atlassian connector cannot attach, which used to publish with broken images. The report stays local-only; `agents/qa.md` no longer declares `confluence-publish` as a dependency.
  - **New `confluence-scope.py`** (`skills/confluence-publish/scripts/`, +23 tests): the scope's single source of truth, with `--check` (fails with a named-invariant message if `docs/security-scan/**` is missing from `exclude`), `--status` (classifies every doc as in-scope/excluded and, in-scope, as synced/stale/pending against the manifest) and `--stage` (regenerates `docs/confluence/` from scratch, byte-for-byte, idempotently, refusing to touch a non-empty `--out` unless it is a recognizable prior staging, with a reserved marker file `_STAGING-LEEME.md` — never `README.md`, so it can never overwrite a real one — warning it is derived and must not be hand-edited). A custom `**`-aware glob-to-regex translator matches `glob.glob(..., recursive=True)` semantics (`**/x` also matches zero directories) rather than naive `fnmatch`. Hardened after an adversarial review round (3 critical, 3 important, 2 minor gaps, all with regression tests).
  - **Reverse mapping staged → canonical** exposed as a pure function (`staged_to_canonical`) plus a `--map` subcommand, consumed by `confluence-pull` so it always writes to the **canonical** file under `docs/`, never under the generated `docs/confluence/`.
  - `hooks/mark-docs-pending.sh` ignores `docs/confluence/**` so regenerating the staging does not mark itself "pending" in a loop.
  - Documentation: a normative "what ships and what doesn't" section in both Confluence skills, a trigger→artifact→publishes? matrix covering the 10 known triggers in `docs/FLOWS.md` (+ English mirror), and the bidirectional-sync paragraph in both READMEs rewritten to reflect the curated policy and the generated staging folder.

## [1.13.0] - 2026-08-18

### Added

- **Estimation loop closed with verified numbers.** Following the first `/retro`, the findings it surfaced are now fixed at the source rather than only noted:
  - **AI hours re-derived with the calibrated ratio** in the 9 measured `generacion:` blocks and in every ledger summary row (~40 % lower — they had been derived with the uncalibrated 300.000 default). Tokens are untouched: they are the measurement, hours are the derivative, and each block's `ratio_usado` now says which ratio produced it, so the arithmetic stays auditable. Retros and `CALIBRATION.md` restated to match.
  - **Real cost in €, at last.** `rates-verify` read the official pricing page and wrote Claude Opus 4.8's standard prices into `.claude/rates.json` ($5/M input · $25/M output · $6.25/M cache writes · $0.50/M cache reads): the process cost of the 5 measured initiatives is **12,35 €**, replacing nine `eur: null`. The same verified prices seed `rates.example.json` so a new project starts with real figures. `tipoCambioUsdEur` stays flagged as an **assumption**, not a verified datum.
  - **`evaluator` now carries the three lessons** from the calibration: separate human-equivalent hours (value) from AI hours (schedule) instead of mixing them; budget the **process cost** as its own line; and give the adversarial review its own line, sizing by type (prose = minutes · prose + tests = ×2 · product code = hours).
  - **Root cause of the double count fixed where it originates:** `planner` P0 and the `tasks.md` template now state that the plan window is written **identically** in both files and why (the dashboard deduplicates it), so nobody "fixes" it by making them differ.
  - `.gitignore`: local state (`usage-state.json`, `jira-state.json`, `confluence-state.json`) excluded — machine state, not project state; `rates.json` is versioned on purpose. Since `.claude/` is a protected path for remote tools, the file ships as **`rates.json.MANUAL-COPY`** at the repo root (valid JSON, copy it to `.claude/rates.json`) — same pattern as `ci.yml.MANUAL-COPY`.
  - Titles that surface in publishable dashboards (`spec.md` H1 and `descripcion:`) no longer name third-party products.
- **First `/retro` of the project — the estimation loop is now closed with real data.** New `docs/roadmap/CALIBRATION.md` with one row per measured initiative and a **calibrated ratio of 479.326 tokens/hour** (median of 5 samples), which `usage-meter.py` already picks up in place of the uncalibrated 300.000 default — AI hours reported (and therefore logged to Jira) drop ~40 % and line up with the clock. The file documents the **exact, non-circular definition** of the ratio: measured billable tokens ÷ wall-clock time of the measurement windows, never the meter's own derived hours, plus its known limits. `retro.md` written for the 5 initiatives with measured data (`sdd-hardening`, `workflow-polish`, `plugin-dev`, `subagent-personas`, `quick-implement`), each with estimated-vs-actual, cause and suggested adjustment, and 4 accumulated learnings.

### Fixed

- `roadmap-dashboard`: a measurement window declared by **two artifacts** (the `planner` measures `improvement-plan.md` and `tasks.md` together and writes the same block in both, by design) was counted **twice** in "process cost" — `sdd-hardening` showed 85.077 tokens instead of its real 58.914 (+44 %), and the portfolio total was inflated by the same amount. Now an identical real measurement is deduplicated (same window, same tokens, same hours) and the cell notes `ventana compartida`. Two regression tests: the shared window counts once, and `estimado` blocks that share reference dates but hold **different** per-artifact estimates are still summed (a defect in the first version of this very fix, which lost 0,8 h from `coste-generacion`).
- `docs/roadmap/*/spec.md`: the `descripcion:` field no longer names third-party products — it is the field that surfaces as the initiative title in dashboards and metrics that get published to Confluence. Bodies keep their historical wording.

## [1.12.0] - 2026-08-13

### Added

- **`quick-implement` skill** — a **natural-language** shortcut into the `/dev-cycle` fast track, for the case where the user does not type the slash: commands only fire with `/`, while skills auto-invoke from their description. It is a thin entry point, not a second method — it resolves `commands/dev-cycle.md` with `find` and follows its fast track (single source: if the method changes there, it changes here), and stops with a warning if it cannot find it. Ships with the hijacking risk mitigated by design: **negative triggers** in the description (do not use it with unknowns, multi-file work, when a budget is wanted, when the user already typed `/dev-cycle`, or for a one-line change) plus a **mandatory suitability filter** as step 1. The ledger, the two-lens review and `qa-gate` are all preserved.
- Two-lens review passed with 10 findings fixed: a wrong phase pointer in the skill (it said "Phase 4 (qa)", but `qa` lives INSIDE Phase 3 and Phase 4 is `documenter` — following it literally would have skipped the `qa-gate` and triggered documentation the fast track leaves opt-in), the `find` not covering "work on the plugin repo itself" (the installed copy won), the measurement protocol contradicting the no-overlap rule, the skills list missing from `plugin.json`/`marketplace.json` and from the READMEs' prose list while the badge already said 11, the missing `docs/FLOWS.md` update (both languages), and remaining method duplication in step 2.

### Fixed

- `roadmap-dashboard`: a fast track that comes from a **backlog spec** (so it does have `spec.md`) is now detected by the marker the ledger itself declares (`| **Plan** | n/a — vía rápida`) instead of by the absence of a spec — before, it was classified as "spec only" and raised a spurious "spec `implementada` but no improvement-plan.md" warning, which would go red in CI with `--strict`. Also fixes `subagent-personas`, which had the same shape. New regression test.

## [1.11.2] - 2026-08-13

### Fixed

- **Mermaid diagrams did not render on GitHub** ("Unable to render rich display · Cannot read properties of undefined (reading 'render')"): the labels used `\n` as a line break, which GitHub's renderer does not accept. All **26 diagrams** across the repo (both READMEs, `docs/FLOWS.md` ×9, `docs/en/FLOWS.md` ×9, the doc indexes and the implementer/qa agent docs) now use the portable `<br/>`, verified by rendering every one of them with mermaid-cli.
- New guard `tests/test_mermaid_blocks.py`: fails if any `mermaid` code block uses `\n` as a line break, has an unclosed fence, or does not declare a diagram type on its first line. Static and dependency-free, so it runs in CI.

## [1.11.1] - 2026-08-13

### Added — bilingual EN/ES documentation (2026-08-13)

- **English as the repo's primary language**: `README.md` rewritten in English (same showcase: badges, cover Mermaid diagram, comparison, quick start) plus `README.es.md` holding the Spanish original, with a language switcher in both. Key docs now have an English mirror under **`docs/en/`**: README (index), INSTALL, CONVENTIONS (same §1-§9 numbering — existing "rule N" citations still hold), FLOWS (all 9 Mermaid diagrams with translated labels) and observability; the originals carry the language switcher too. Per-agent docs and the roadmap remain Spanish-only (noted in the EN index). Tokens parsed by the scripts (states `borrador/aprobada/…` — draft/approved, `generacion:`, `- **Tipo**:`) stay in Spanish in the English docs as well, with a gloss on first use. Bilingual sync rule added to `CLAUDE.md`.
- README: live CI badge (GitHub Actions) plus a version badge (latest tag) and a "Quality and CI" section describing what every push validates.
- README (EN and ES): **badge panel in three blocks** — status (CI · version · license · Python 3.11+), community (stars · forks · open issues · last commit · commits/month) and project nature (Claude Code plugin · Spec-Driven · 8 agents · 11 commands). The downloads badge was dropped: GitHub only counts downloads of release **assets**, not marketplace installs or clones, so it does not reflect real plugin usage.
- New `release.yml` workflow (manual copy, like ci.yml): pushing a `v*` tag packages the plugin as a zip, creates the GitHub Release and attaches the zip, with the release notes extracted automatically from the CHANGELOG.
- README (EN and ES): **skills badge** (10) next to agents and commands. New `tests/test_readme_badges.py` guard: it compares each static counter badge against what is actually in `agents/`, `skills/` and `commands/`, in both languages, so the counts cannot silently drift. `ci.yml` now runs the repo suites in a **loop** (`for t in tests/test_*.py`) instead of a fixed list, so any new suite joins CI automatically.

### Changed — documentation focused on the plugin itself (2026-08-13)

- **Dropped the "vs other plugins" comparison** from the README (EN and ES): the section becomes **"What you get" / "Qué te llevas"**, a 12-capability table stated positively along with **how each one is guaranteed** (a specific script, gate or agent). The documentation no longer defines itself by contrast with third-party products.
- **References to external engines are now generic** across the documentation and in the agent/skill/kit prompts: "external SDD orchestrator", "external engine". `/dev-cycle` Mode A interoperability **remains intact** (the flag still works); only the way it is documented changes.

- **Bilingual CHANGELOG**: `CHANGELOG.md` is now the English one (and the source for the GitHub Release notes), with `CHANGELOG.es.md` mirroring it in Spanish — same version headings, same order, same footer links. `release.py` warns if either of the two is missing the entry for the version being published.

### Fixed

- `ci.yml.MANUAL-COPY`: the warning header was Markdown (it broke the workflow when copied as-is — invalid YAML on L1); it is now `#` comments and the file can be copied whole without editing.

## [1.11.0] - 2026-08-12

### Added — `sdd-hardening` initiative (2026-08-12)

- **Full self-sufficiency (no dependency on external engines)**: the **native chain is ALWAYS the default engine** for `/dev-cycle` (an external SDD engine only on explicit request). New **`.claude/dev.json`** config (opt-in, defaults off, created by `/setup`): `tdd` (RED-GREEN-REFACTOR with **evidence of the red** in the ledger), `worktree` (initiative in an isolated git worktree, with graceful degradation) and `subagentes` (**every task is implemented by a FRESH-context subagent**, with the 4 mechanics of the subagent cycle: deterministic brief produced by the new **`task-brief.py`** (+6 tests), brief-only, rich states `DONE/DONE_WITH_CONCERNS/NEEDS_CONTEXT/BLOCKED` and a persistent reviewer with `Critical/Important/Minor` severities).
- **Consumer project constitution** (`docs/CONSTITUTION.md`, opt-in via `/setup` with a template in the shared kit): permanent principles that the 6 writing agents read and cite (`constitution-check.md`), and that **lens A enforces** (violating an explicit principle = gap with a line citation). Verified end to end.
- **`/spec-drift`** (new read-only command): spec↔code drift for `implementada` (implemented) specs — fresh subagents check every criterion against today's code (`vigente ✓ / derivado ✗ / no verificable` — current / drifted / not verifiable, with evidence) → `docs/roadmap/DRIFT.md` plus an offer to run `/pm-cycle` on whatever drifted. Verified end to end.
- **Optional Given/When/Then criteria** (`- [ ] [GWT] CA-XX — Dado…, Cuando…, Entonces…`): spec template, analyst/discovery offer them for observable behaviour, qa translates them 1:1 into E2E tests, and **`coverage-check.py` requires them** in the test plan (new tests, including GWT without a test plan = red).
- **`debug-root-cause` skill**: systematic 4-phase debugging with mandatory evidence (minimal reproduction → isolation → tested hypothesis → fix + regression); `/dev-cycle` triggers it on qa's 3rd red BEFORE giving up — so the question that reaches the user comes with a diagnosis.
- **`docs/observability.md`**: positioning of cost (usage-meter) vs live activity (Agent-Monitor-style monitors), with hook coexistence verified.
- Backlog: `subagent-personas` draft spec (domain profiles for the fresh subagent).
- Two-lens adversarial review passed in 2 attempts: 21 findings from attempt 1 fixed and verified 21/21 (including a brief parser tolerant of code blocks, a robust GWT regex, per-assigned-task measurement in the classic flow, a persistent reviewer across handoffs, and a proposed — not applied — fix in the 3rd-red hook). Suites: 45 pytest tests plus 6 repo suites green.

### Added — `workflow-polish` fast track (2026-08-12)

- **The 3 missing workflow disciplines** (completing the native method repertoire): (1) **discipline when RECEIVING a review** — the implementer verifies each gap before fixing it and **rebuts incorrect findings with evidence** (`descartado (rebatido)` — dismissed (rebutted) — arbitrated by the orchestrator; rebutting does not consume an attempt); (2) **PARALLEL dispatch of independent tasks** (`subagentes: true`): batches of at most 3 in per-task temporary worktrees, reintegration validated on `feature/<slug>` before review, and **honest per-batch measurement** (`(medido, lote)` — measured, batch — with proportional distribution); (3) **6-step branch CLOSING ritual** (final verification, per-task commits, PR summary derived from the ledger, integration asking when unclear, worktree and marker cleanup, final states). First **measured** fast track of the plugin (3m of AI, 16k billable tokens).

### Added — `plugin-dev` fast track (2026-08-12)

- **`plugin-dev` skill** (meta-skill for developing the plugin itself, covering ALL of its pieces): canonical process for creating/modifying agents, skills, commands, kits and hooks — decision tree for the type of piece, naming and collision rules, mandatory frontmatter (model tiering, minimal tools, `dependencies`), determinism (scripts with tests + exit codes) and degradation without blocking, TDD-ish validation in strict order (test first → `lint_plugin.py` → suites with the same invocation as CI → adversarial self-review), documentation obligations per type of piece, and a catalogue of **anti-patterns seen in real reviews** of this repo. Includes fill-in templates for agents, skills and commands (`templates/`) — the agent one empirically verified against the linter's parser; the command one with `description`/`argument-hint` frontmatter and `$ARGUMENTS`, like the real commands.
- Two-lens review passed: 7 findings fixed and re-verified, 2 of them critical (the cited pytest invocation did not pick up the script suites in `tests/`; inline comments in the agent template made the linter reject any agent created from it). **Measured** fast track: 10m of AI, ~49k billable tokens.

### Added — `subagent-personas` fast track (2026-08-12)

- **Domain personas for the fresh subagent** (closes the backlog spec noted in sdd-hardening): a SHORT catalogue of 6 profiles in `agent-kits/shared/personas/` (`frontend` · `backend` · `db` · `devops` · `test` · `docs` — priorities, typical pitfalls, and the quality and evidence each domain demands, ~10 lines per persona so the catalogue stays maintainable), an **optional** `- **Tipo**:` (type) field per task in the planner template (assigned only when the domain is clear; no type → generic subagent, as before) and **deterministic injection into the brief** by `task-brief.py` (a "Persona de dominio" section ahead of the task). Degrades without blocking: a label with no persona in the catalogue → warning + generic. Strict TDD (+7 tests, including regressions: an example `Tipo` inside a code block does not inject a persona; types containing `/` or `..` cannot escape the catalogue).
- Two-lens review passed: 1 real defect (the `Tipo` inside fences, caught by lens B by execution) plus 4 documentation gaps, all fixed and re-verified.

### Roadmap-wide verification (2026-08-12)

- **All 9 roadmap initiatives audited and consistent**: ledger-lint green across every `tasks.md`; states closed where the work had shipped (qa-agent and nemesis-sca-iac **reconciled with an explicit note** — their ledgers predate the canonical ledger discipline; agent-best-practices, qa-strict and token-diet → `completado`/`implementada` — completed/implemented); jira-granularity deliberately stays at `en-revision` (in review) (T-08, dry-run against PROJ, still pending).
- `roadmap-dashboard`: **fast-track** initiatives (with only a `tasks.md`) now show up in the dashboard and the metrics ("fast track" phase, title taken from the ledger, aggregated measured cost); states carrying an emoji (`completado ✅`) no longer raise false inconsistency warnings. New tests.

### Fixed

- `ledger-lint.py`: "Fase 3" and "Fase 3-bis" no longer collide in summary validation (regression test 9/9).

## [1.10.0] - 2026-08-11

### Added — `coste-generacion` initiative

- **`agent-kits/shared/usage-meter.py`** (+ 35 tests): measures the **real generation cost** of every cycle artifact and every task by reading the tokens from the session transcript's `usage` over windows (`start`/`close`/`status` per artifact, dedupe by response, sidechains included). Converts to € (`rates.json`, reliability rule) and to **AI-hours via a calibrated ratio** (median `tokens/hora` from `CALIBRATION.md` > uncalibrated default from `estimation-defaults.md`). Model confirmed with the user: **dates = context · tokens = measurement · hours = tokens × ratio** — never wall clock. Degrades to `fuente: estimado` (source: estimated) and never blocks the flow.
- **`generacion:` block** in the frontmatter of spec/evaluation/plan/tasks (evaluator and planner templates plus the lightweight fast-track `tasks.md`); analyst/evaluator/planner and `/dev-cycle` start/close the meter (no-overlap rule in the orchestrators).
- **`/roadmap-metrics` — "Process cost" section**: what it cost to *produce* each initiative's artifacts (kept separate from implementation cost); an honest "no data" for artifacts without the block, never a made-up 0.
- **Per-task measurement (Mode B)**: a marker per `T-XX`; **measured** AI-hours land as "actual" in the ledger (`(medido)` — measured) and in the Jira worklog, without touching the working-day/hour-bank arithmetic in `worklog.py`.
- **`/retro` calibrates the tokens→hour ratio**: `tokens/hora` column plus a "Ratio vigente (mediana de N muestras)" summary line in `CALIBRATION.md`, consumed by the evaluator and the meter.
- **Human-readable `XhYm` durations** (Jira style, fixed by the user: `32m` · `1h 32m` · `18h`): single `usage-meter.py fmt` helper, applied in frontmatter, reports and the review template (the machine-parsed ledger columns stay decimal, an exception declared in the spec).
- Two-lens adversarial review passed in 2 attempts (22 findings from attempt 1 fixed and verified 19/19 on attempt 2, including the calibration parser with `300k` notation, corrupt state, transcript truncation and invented "0 tok").

## [1.9.1] - 2026-08-11

Adjustments on top of 1.9.0 after the design run-in with the user: per-attempt tracing in the review worklog and an entry gate in `/dev-cycle`.

### Added
- **Per-attempt tracing in the review worklog** (`worklog.py --attempt N`, only with `--kind revision`): each pass of the reviewer→implementer loop is logged as **its own worklog entry** (duration and date per attempt, comment `"[revisión] intento N de 3 — T-XX"`), and `jira-state.json` stores `reviewAttempts: [{intento, fecha, horas}]` so `/retro` can see what each round cost. The total is still the sum (implementation + all reviews); without `--attempt` the behaviour matches 1.9.0. Tests in `tests/test_worklog.py` (13/13). The Jira comment remains single and final ("review passed in N attempt(s)").
- **Entry gate in `/dev-cycle` (Phase 0-bis):** on start it asks **full flow** vs **fast track** — or the user **states it explicitly** ("fast track"/"quick"/`rapido`, "full flow"/`completo`) and no question is asked. The fast track skips spec/evaluation/plan (it creates a lightweight `tasks.md` and goes straight to `implementer`) but **keeps** the two-lens adversarial review and `qa-gate`; the lightweight ledger still tracks progress, hours and the Jira dump. Meant for small changes that can be described in a sentence or two.

### Fixed
- **CI** (`.github/workflows/ci.yml`): wires in the 1.9.0 tests that were still missing (`test_lint_plugin`, `test_qa_gate`, `test_ledger_lint`) plus the `lint_plugin.py` step. ⚠️ This file has to be copied **by hand** into the repo (path protected for the remote tooling); the one published in 1.9.0 was still running only dashboard+worklog.

## [1.9.0] - 2026-08-10

Adoption of best practices from the top agent collections (reference agent collections and the official Claude Code best practices), hardening of qa and of the orchestrator with deterministic gates, a token diet, and Jira granularity per phase/task with review publishing. See `docs/roadmap/2026-08-10-agent-best-practices/`, `docs/roadmap/2026-08-10-qa-strict/`, `docs/roadmap/2026-08-10-token-diet/` and `docs/roadmap/2026-08-10-jira-granularity/`.

### Added (jira-granularity — granularity + review in Jira)
- **Selectable dump granularity** in `jira-sync` (`.claude/jira.json` → `granularidad: "tarea" | "fase"`; default `"tarea"`, does not break existing installs). **Phase mode**: one issue per phase with its `T-XX` items as a checklist in the description; per-task comment and worklog on the phase issue; checklist ticked with `editJiraIssue`; the phase is Done only when all its tasks are `completado` (completed).
- **Reviewer result → Jira** (`jira-sync` Step 9, Mode B only): the `/dev-cycle` reviewer emits output **structured per criterion** (`T-XX` → criterion → ✓/✗); a comment is posted with the **final result + "review passed in N attempt(s)"** against the fixed `agent-kits/shared/review-report.template.md` template, honouring the dump granularity. Idempotent (`reviewComentado`).
- **reviewer→implementer loop capped at 3 attempts** in `/dev-cycle` (same pattern as the qa→implementer loop): reviewer→fix→re-review; on the 3rd with gaps it stops and asks.
- **Review worklog** in `worklog.py`: new `--kind implementacion|revision`; the `[revisión]` entry accumulates all passes of the loop and carries a `worklogImpl`/`worklogRevision` breakdown in `jira-state.json` (for `/retro`) without distorting the daily cap or the issue total. Tests in `tests/test_worklog.py` (12/12).

### Added (token-diet — reducing token consumption)
- **`agent-kits/shared/read-discipline.md`**: reading discipline for recon (grep/glob before `Read`, `Read` with `limit`, ignore `node_modules`/`vendor`/lockfiles/minified files, sample patterns). Adopted by documenter, nemesis and evaluator in their recon via `$SHAREDKIT`.
- **`agent-kits/shared/output-discipline.md`**: output discipline in handoffs (agent's final message ≤ ~12 lines, data rather than a report; the detail lives in the artifacts). Adopted by evaluator, planner, implementer, qa and documenter.
- **Atlassian payload filtering**: a rule in `jira-sync` to request explicit `fields` and bound `maxResults` on every connector call (roadmap-live already did this).
- **Progressive disclosure**: the per-phase detail for documenter (writing guide → `agent-kits/documenter/redaction-guide.md`) and for nemesis (tool interpretation → `agent-kits/nemesis/interpretation.md`) is read on demand when entering that phase, not always.
- **`rates-verify` skill**: queries the official pricing docs (WebFetch) and writes `precioTokens` + `verificadoEl` into `.claude/rates.json`; never invents a price if it cannot read the docs. Offered in `/setup`; evaluator/planner stop flagging `⚠️ verificar` when the price is reliable and recent.

### Added (qa-strict — deterministic gates)
- **`agent-kits/qa/qa-gate.py`**: qa's green/red verdict is decided by a script with an exit code over `results.json` (0 failed, 0 unjustified flaky; justifications with real text via `--justify`). Absence of evidence is red. Tests in `tests/test_qa_gate.py` (8/8).
- **`agent-kits/shared/ledger-lint.py`**: mechanical validation of the `tasks.md` ledger (state vocabulary, `completado` ⟹ criteria ticked, summary adds up, unique IDs; legacy degrades to a warning). Invoked by implementer (DoD), qa (P1) and /dev-cycle. Tests in `tests/test_ledger_lint.py` (8/8).
- **`agent-kits/qa/coverage-check.py`**: criteria↔tests coverage gate — broken references in the "Cubre (tests)" field are errors; tasks with no coverage and unreferenced tests are listed for triage.
- **`hooks/ledger-lint-warn.sh` hook** (PostToolUse on `docs/roadmap/*/tasks.md`): runs ledger-lint in warning mode on every ledger edit; never blocks, exits silently without python3.
- **Strict Playwright** in the qa runner: `retries: 2` (flaky identified for the gate), `forbidOnly: true`, timeout configurable via `QA_TIMEOUT_MS`, traces on failure.
- **/dev-cycle**: qa→implementer correction loop **capped at 3 attempts** with an explicit counter (on the 3rd red: stop and ask), and adversarial review with **two lenses in parallel** (spec conformance · quality/robustness) with gap merging and dedupe.
- **Optional `API-xx` and `A11Y-xx` blocks** in the `test-plan.md` template (endpoint smoke tests with curl; accessibility with axe-core under opt-in); qa runs and reports them outside the gate threshold in this iteration.

### Added
- **Model tiering** across the 8 agents: `model` field proportional to complexity (wshobson's criterion) — `pdfy` = haiku; `documenter`/`qa`/`implementer`/`analyst`/`planner` = sonnet; `evaluator`/`nemesis` = opus.
- **`## ANTES DE CERRAR (DoD)` section** in the 8 agents: a definition of done with executable checks and the obligation to **show evidence** ("evidence over claims"). `qa` defines the explicit "green" threshold (0 `failed`, 0 unjustified `flaky` in `results.json`).
- **Adversarial diff review** in `/dev-cycle` (Mode B): a fresh-context subagent reviews the diff against the plan and reports only correctness/requirement gaps, before `qa`.
- **`agent-kits/shared/`**: shared fragments with a single source — `estimation-defaults.md` (estimation parameters) and `confluence-optin.md` (sync step) — referenced by `evaluator`, `planner`, `qa` and `documenter` (DRY).
- **Plugin linter** `scripts/lint_plugin.py` + tests (`tests/test_lint_plugin.py`), wired into CI: validates frontmatter (`model`, `tools`, `description`), name uniqueness, the `dependencies` graph (skills/kits/agents exist, no cycles) and warns about generic names at risk of collision in direct-copy-to-`.claude/` mode.

### Changed
- **Routing descriptions** for `evaluator`, `planner` and `nemesis` rewritten with trigger phrases ("Use it when…", nemesis with "PROACTIVELY") to improve auto-delegation; the routing/template detail moved into the prompt body.
- `evaluator` and `planner` read the estimation parameters from the shared fragment instead of duplicating the table; `qa`/`documenter` use the Confluence opt-in fragment.
- The `tools` frontmatter is documented with the rationale for each tool across the 8 agents (the "do not touch code" restriction remains semantic; `pdfy` is the only one without `Edit`).

### Fixed
- `planner.md`: duplicated "P7" step renumbered (P7 Jira / P8 Confluence).
- `nemesis.md`: removed the "§6/§11/§14/§17" references to a base system that did not travel with the plugin.
- Truncated templates completed: `agent-kits/evaluator/templates/evaluation.md` ("Next step" section) and `agent-kits/planner/templates/improvement-plan.md` ("Success metrics", "Changelog" and "Next step" sections).

## [1.8.0] - 2026-07-17

### Added
- **`analyst` agent** (requirements gathering): converses with the human choosing the technique (interview, examples, user stories, counterexamples) and **always** produces `spec.md` in a fixed format; iterates until the user approves and hands off to `evaluator`.
- **Shared budget config `.claude/rates.json`** (rate, token price, exchange rate, supervision ratio, margin, working day); read by `evaluator`, `planner` and `jira-sync`. Template in `agent-kits/evaluator/templates/rates.example.json`.
- **Actual vs estimated metrics**: `/roadmap-metrics` plus the generator's `--metrics-md` output (AI+supervision production, human hours and tokens, with deviations and a portfolio total).
- **`/retro`** (retrospective of a closed initiative) → `docs/roadmap/CALIBRATION.md`; the `evaluator` reads that history to **calibrate** future estimates (learning loop).
- **`/setup`** (onboarding in a single pass: rates + Confluence/Jira opt-ins).
- **`/roadmap-brief`** (portfolio one-pager to PDF via `to-pdf`) and **`/roadmap-live`** (live status from Jira: issues + hours logged by label; artifact or conversational).
- **`worklog.py` script** (part of the `jira-sync` kit) with tests: deterministic worklog computation, **daily** working-day cap and a **per-issue hour bank** (with re-banking); takes the arithmetic out of the prose. First-class **dry-run** mode in `jira-sync`.
- **CI** (`.github/workflows/ci.yml`): runs the tests, validates Python and JSON syntax, and checks version consistency (`release.py --check`). `release.py` warns if the CHANGELOG entry is missing.
- **Single reference for the Atlassian connector** (`docs/atlassian-connector-notes.md`) and a **table of config/state files** (rule 9 of `CONVENTIONS.md`).

### Changed
- `nemesis`: optional handoff (F8) to turn High/Critical findings into roadmap initiatives (via `analyst`/`evaluator`), connecting it to the chain.
- `implementer`/`jira-sync`: hour logging uses the `worklog.py` script rather than manual arithmetic.

## [1.6.0] - 2026-07-15

### Added
- **`jira-sync` skill**: dumps a plan (`tasks.md`) to Jira via the Atlassian connector (Rovo MCP). Offered **when the plan is created** (opt-in in `.claude/jira.json`, like Confluence). Destination picker with **dual mode**: interactive artifact in Cowork/desktop (`assets/jira-picker.template.html` — search projects, resolve issue keys/URLs, find a parent by key/text/JQL) and **conversational** in CLI/VS Code. The **issue type is derived from the parent's hierarchy** (Epic/Initiative → Task/Story; Task/Story → Subtask; no parent → standalone Task), discovered via metadata rather than hardcoded. It can **create a new epic** for the initiative. Idempotent via `.claude/jira-state.json`.
- **Automatic hour logging + closing in Jira**: on completing each task, `implementer` invokes `jira-sync` to log **AI time (exec.) + Supervision** (actual→estimate) and transition the issue to *Done* (transition discovered, not fixed). Configurable **daily working-day cap** (`horasJornada`, 8h/7h) with a **per-issue hour bank**: when the day is filled it asks (stop / continue / bank) and the excess is logged on later days, always dated to the current day (never post-dated).
- **`planner`'s `tasks.md` template** extended with **AI time (exec.)** and **Supervision** per task (on top of human time), and equivalent columns in the progress summary.

### Changed
- `planner` (offers the dump when creating the plan) and `implementer` (reflects progress) declare the `jira-sync` skill; `/dev-cycle` integrates it; `/pm-cycle` no longer duplicates the conversational Jira handoff.

## [1.5.1] - 2026-07-15

### Added
- **`scripts/release.py`**: bumps the version **consistently** in all three places (`plugin.json` and the two fields in `marketplace.json`), validates that they match and creates a commit + tag. Prevents the failure of forgetting `marketplace.json` (which leaves the client unable to see the update).
- **Dashboard tests** (`tests/` with fixtures) and **warnings** in `roadmap-dashboard`: the generator emits on `stderr` when it cannot read an expected field (possible label change in the templates) or detects state inconsistencies, with `--strict` for CI.

### Changed
- `docs/INSTALL.md`: warning about **not placing the git repo in a cloud-synced folder** (OneDrive/Dropbox…) because of lock/index conflicts, plus use of the release script.

## [1.5.0] - 2026-07-15

### Added
- **PM (product) role separated from development**: the **`/pm-cycle`** command (spec → evaluation; closes at the go/no-go gate and offers a handoff to `/dev-cycle`; opt-in outputs: PDF brief and a Jira epic) and **`/pm-backlog`** (prioritizes the portfolio by reading every `evaluation.md` → `docs/roadmap/BACKLOG.md`).
- **`roadmap-dashboard` skill** + **`/roadmap-status`** command: scans `docs/roadmap/*/` and generates a dashboard in **HTML** (local view), **Markdown** (for Confluence) or **JSON** with status, priority and budget per initiative.
- **`confluence-pull` skill** + **`/confluence-pull`** command: the **reverse** direction of publishing (Confluence → local `docs/`) for PMs without git; preserves the local frontmatter, warns about conflicts and confirms before writing. Reuses the `.claude/confluence-state.json` map.
- **Roadmap dashboard publishable to Confluence**: `confluence-publish` regenerates `dashboard.md` before publishing whenever `docs/roadmap/` changes, so a PM can see the real status without git.

### Changed
- Documentation and indexes (`CLAUDE.md`, `docs/README.md`) updated with the new commands and skills; Confluence sync described as **bidirectional**.

## [1.3.1] - 2026-07-10

### Added
- **`documenter` agent**: generates and maintains the project's technical and product documentation under `docs/`, with a structure **derived from the project itself** (it does not impose folder names; it derives them from the repo's layout and vocabulary). Covers index, RAG-INDEX, architecture, stack, system units, guides and product; idempotent; proposes a structure and confirms before writing. It runs **when a plan's cycle closes** (implementation done + `qa`'s automated tests green), as a handoff from `qa`, **not task by task**. Includes the `agent-kits/documenter` kit (`taxonomy.md` + generic format templates). Syncs the docs to Confluence (opt-in).
- **`implementer` agent**: implements an approved plan phase by phase (writes the project's real code, on a branch), marking `docs/roadmap/<…>/tasks.md` as the **canonical ledger** of per-task progress; honours guardrails and hands off to `qa`. It is the only agent that modifies code.
- **`/dev-cycle <objetivo>` command** (`commands/dev-cycle.md`): orchestrator that drives the chain by invoking each agent by name (without relying on auto-selection), with control gates (go/no-go, plan OK, qa green). Your `evaluator` and `planner` **always** generate the artifacts under `docs/roadmap/` (spec, evaluation, plan, tasks); planning is never delegated. **Optional external engine**: if the user asks for it, it delegates only **execution** (implementation/TDD/review) working against your `tasks.md`; if not, it uses the native chain (`implementer` + `qa`). No hard dependency on external engines.
- **Canonical ledger rule** (rule 8 of `CONVENTIONS.md` + a banner in the `tasks.md` template): a plan's progress is recorded only in `tasks.md`; any implementer — including external SDD orchestrators — must update it; their own ledgers are mirrors, not the source.

### Changed
- **Per-phase state transitions**: artifacts no longer stay at `borrador` (draft). `/dev-cycle` (and the agents when run standalone) move spec/evaluation/plan/tasks to the state that applies at each gate (go → spec `aprobada`/eval `completado`; implementation start → plan `en-progreso`; green close → plan `completado`/spec `implementada`; no-go/cancellation → `cancelado`/`obsoleta`). Map in rule 7 of `CONVENTIONS.md`.
- Work chain extended to `evaluator → planner → implementer → qa → documenter`; `qa` hands off to `documenter` once the tests are green.
- Documentation and indexes updated (`README.md`, `docs/README.md`, `docs/CONVENTIONS.md`, `CLAUDE.md`) with the new agents, the command and the with/without external-engine modes.

## [1.3.0] - 2026-07-10

### Added
- **Shared `confluence-publish` skill**: publishes/mirrors `docs/` to Confluence using the official Atlassian connector (Rovo MCP), with no bespoke integration. Guided assistant for non-technical people: connect → pick a space (with search) → browse the tree → pick a destination (space root or under an existing page) → name the project page → upload. Idempotent (creates/updates, does not duplicate).
- **Opt-in sync** in `planner`, `evaluator` and `qa` (new step "P7. Sync with Confluence"): when writing under `docs/`, they invoke the skill to reflect the changes. The first time it asks whether to sync; the decision is stored in `.claude/confluence.json` (`enabled: true/false`) and is not asked again.
- **Interactive tree browser** (`skills/confluence-publish/assets/tree-browser.template.html`): in Cowork/desktop it expands pages live via the connector; when a destination is picked it asks whether to use that page or create a child (with a name).
- **Conversational fallback** for the tree step in the Claude Code CLI and the VS Code extension (no artifact host).
- **Change detection without git**: `.claude/confluence-state.json` state manifest (content hash + `pageId` per document); publishes only what changed (create/update/obsolete), idempotent and independent of commits/dates.
- **`PostToolUse` hook** (`hooks/hooks.json` + `hooks/mark-docs-pending.sh`): deterministic trigger that, on editing under `docs/`, leaves a `.claude/.confluence-pending` marker (it does not publish; it excludes `docs/security-scan/`). The actual publishing is done by the skill.
- Example config `skills/confluence-publish/assets/confluence.example.json`.

### Changed
- Documentation updated (`README.md`, `docs/README.md`, `docs/INSTALL.md`, `CLAUDE.md`): new skill, registering the Atlassian connector per environment (Cowork vs CLI/VS Code), opt-in behaviour and compatibility matrix.
- Declared dependencies of `planner`, `evaluator` and `qa`: added the `confluence-publish` skill.

### Security
- `docs/security-scan/**` (sensitive data from the `nemesis` agent) is explicitly **excluded** from the Confluence sync.

### Notes / Limitations
- Deleting a `.md` does not delete the page in Confluence: the Atlassian connector exposes no delete/archive operation, so the page is marked as obsolete and listed for manual deletion.
- Syncing requires registering the Atlassian connector once per environment (see `docs/INSTALL.md`).

## [1.2.0] - earlier

Versions predating the introduction of this changelog: a bundle with the `nemesis`, `evaluator`, `planner`, `pdfy` and `qa` agents, and the shared `cybersecurity` and `to-pdf` skills. Packaged as a plugin + marketplace.

[5.1.0]: https://github.com/daycry/custom-agents/releases/tag/v5.1.0
[5.0.2]: https://github.com/daycry/custom-agents/releases/tag/v5.0.2
[5.0.1]: https://github.com/daycry/custom-agents/releases/tag/v5.0.1
[5.0.0]: https://github.com/daycry/custom-agents/releases/tag/v5.0.0
[4.2.0]: https://github.com/daycry/custom-agents/releases/tag/v4.2.0
[4.1.0]: https://github.com/daycry/custom-agents/releases/tag/v4.1.0
[4.0.0]: https://github.com/daycry/custom-agents/releases/tag/v4.0.0
[3.3.0]: https://github.com/daycry/custom-agents/releases/tag/v3.3.0
[3.2.3]: https://github.com/daycry/custom-agents/releases/tag/v3.2.3
[3.2.2]: https://github.com/daycry/custom-agents/releases/tag/v3.2.2
[3.2.1]: https://github.com/daycry/custom-agents/releases/tag/v3.2.1
[3.2.0]: https://github.com/daycry/custom-agents/releases/tag/v3.2.0
[3.1.0]: https://github.com/daycry/custom-agents/releases/tag/v3.1.0
[3.0.2]: https://github.com/daycry/custom-agents/releases/tag/v3.0.2
[3.0.1]: https://github.com/daycry/custom-agents/releases/tag/v3.0.1
[3.0.0]: https://github.com/daycry/custom-agents/releases/tag/v3.0.0
[2.3.0]: https://github.com/daycry/custom-agents/releases/tag/v2.3.0
[2.2.0]: https://github.com/daycry/custom-agents/releases/tag/v2.2.0
[2.1.0]: https://github.com/daycry/custom-agents/releases/tag/v2.1.0
[2.0.1]: https://github.com/daycry/custom-agents/releases/tag/v2.0.1
[2.0.0]: https://github.com/daycry/custom-agents/releases/tag/v2.0.0
[1.22.0]: https://github.com/daycry/custom-agents/releases/tag/v1.22.0
[1.21.1]: https://github.com/daycry/custom-agents/releases/tag/v1.21.1
[1.21.0]: https://github.com/daycry/custom-agents/releases/tag/v1.21.0
[1.20.2]: https://github.com/daycry/custom-agents/releases/tag/v1.20.2
[1.20.0]: https://github.com/daycry/custom-agents/releases/tag/v1.20.0
[1.19.0]: https://github.com/daycry/custom-agents/releases/tag/v1.19.0
[1.18.1]: https://github.com/daycry/custom-agents/releases/tag/v1.18.1
[1.18.0]: https://github.com/daycry/custom-agents/releases/tag/v1.18.0
[1.17.1]: https://github.com/daycry/custom-agents/releases/tag/v1.17.1
[1.17.0]: https://github.com/daycry/custom-agents/releases/tag/v1.17.0
[1.16.0]: https://github.com/daycry/custom-agents/releases/tag/v1.16.0
[1.15.0]: https://github.com/daycry/custom-agents/releases/tag/v1.15.0
[1.14.1]: https://github.com/daycry/custom-agents/releases/tag/v1.14.1
[1.14.0]: https://github.com/daycry/custom-agents/releases/tag/v1.14.0
[1.13.0]: https://github.com/daycry/custom-agents/releases/tag/v1.13.0
[1.12.0]: https://github.com/daycry/custom-agents/releases/tag/v1.12.0
[1.11.2]: https://github.com/daycry/custom-agents/releases/tag/v1.11.2
[1.11.1]: https://github.com/daycry/custom-agents/releases/tag/v1.11.1
[1.11.0]: https://github.com/daycry/custom-agents/releases/tag/v1.11.0
[1.8.0]: https://github.com/daycry/custom-agents/releases/tag/v1.8.0
[1.6.0]: https://github.com/daycry/custom-agents/releases/tag/v1.6.0
[1.5.1]: https://github.com/daycry/custom-agents/releases/tag/v1.5.1
[1.5.0]: https://github.com/daycry/custom-agents/releases/tag/v1.5.0
[1.3.1]: https://github.com/daycry/custom-agents/releases/tag/v1.3.1
[1.3.0]: https://github.com/daycry/custom-agents/releases/tag/v1.3.0
