# Installation and deployment

**English** · [Español](../INSTALL.md)

## Modular architecture and project integrations

Core works with local `tasks.md` and `docs/`. Functions are bound in project `.claude/integrations.json`; Jira and Confluence are optional adapters. Projects can add Redmine, a wiki or other providers without changing core. A declaration neither connects accounts nor authorizes external effects.

The versioned `agent-kits/shared/modules.json` catalog resolves profiles and dependencies. Portable export and profiled Claude copies filter files; native plugins remain complete bundles. Shared caches are not modified to simulate per-project installation.

The [complete handbook](CUSTOMIZATION.md) details workflows, agents, commands, skills, tools, settings, artifacts, gates, Atlassian/Redmine examples and recovery. Provider-specific sections below describe optional adapters rather than core requirements. This update includes contract changes for the next major version; see [migration and limits](guides/operations.md).

> **How you type the commands.** In Claude Code, installed as a plugin, the real name carries the
> namespace: **`/custom-agents:setup`**, `/custom-agents:dev-cycle`, `/custom-agents:doctor`…
> In Codex, use the native adapter **`$custom-agents:custom-agents-setup`**, followed by its
> arguments, or select it in `/skills`. In OpenCode, the short form is used: **`/setup`**.
> This document uses the short form (`/setup`) for brevity.

Bundle of custom agents for Claude Code covering the lifecycle of an initiative (requirements → budget → plan → implementation → tests → documentation) with time/cost accounting and optional traceability in Jira/Confluence. Agents: **analyst** (requirements gathering), **evaluator** (evaluates/budgets), **planner** (plans), **implementer** (implements), **qa** (Playwright E2E), **documenter** (documentation) and **nemesis** (SAST+DAST audit). Shared skills: **cybersecurity**, **to-pdf**, **confluence-publish** (with its pull mode), **roadmap-dashboard** and **jira-sync**. Commands: **/setup**, **/pm-cycle**, **/dev-cycle**, **/pm-backlog**, **/roadmap-status**, **/roadmap-brief**, **/roadmap-live**, **/retro**; the pull mode of **confluence-publish** is requested in natural language («actualiza mis docs desde Confluence»).

Contents (everything hangs from the bundle root, which is deployed as `.claude/`):
- `agents/*.md` — agent definitions.
- `skills/<skill>/` — shared skills (some with `scripts/` and `assets/`).
- `commands/*.md` — orchestrator commands (`/…`).
- `agent-kits/<agent>/` — private per-agent toolkits/templates.
- `.claude-plugin/` — plugin and marketplace manifest (for option 3).
- `docs/` — documentation (not loaded as code; the loader ignores it). See [`README.md`](README.md) (index), [`FLOWS.md`](FLOWS.md) (diagrams), [`CONVENTIONS.md`](CONVENTIONS.md) and [`atlassian-connector-notes.md` (Spanish)](../atlassian-connector-notes.md).
- `.github/workflows/ci.yml` — CI (tests + syntax + version consistency).

Kit paths are resolved at runtime with a `find` over `$PWD/.claude` and `$HOME/.claude`, so **the agents work the same across the following three options**.

> ⚠️ **Do not clone the repository inside a cloud-synced folder** (OneDrive, Dropbox, Google Drive, iCloud…). The sync client and git step on each other: it locks `.lock` files and `.git` objects while uploading, causing errors like `Unable to create '.git/HEAD.lock'`, "index file corrupt" or half-read files. Clone it into a local path **outside** the synced area (e.g. `C:\dev\custom-agents` or `~/code/custom-agents`). If it is already in a synced folder and you see those errors: pause syncing, delete the `.git/*.lock` files, run `git status` to rebuild the index, and consider moving the repo out.

> ℹ️ **Windows — symbols in the console.** The plugin scripts print `✅ ⚠️ ❌`. Since the release that
> fixes `GOT-005` they reconfigure their output to UTF-8 at startup, so they do **not** blow up with
> `UnicodeEncodeError` even when the locale is `cp1252` (Spanish Windows) or the output goes to a
> pipe — which is how `release.py` launches its checks. On a modern console (Windows Terminal,
> PowerShell 7) the symbols render fine; on a **legacy console** (`cmd.exe` with an old codepage, or
> `PYTHONLEGACYWINDOWSSTDIO=1`) they show as odd characters (`âœ…`), not as `?` (measured): that is
> **expected** and only affects how the glyph is drawn — the verdict, the text and the exit code are
> correct. If it bothers you, run `chcp 65001` first, or use Windows Terminal.

---

## Option 0 — The `npx` installer (Claude Code, Codex and OpenCode)

If you are going to use the plugin in **Codex** or **OpenCode** — or in several at once — the short
way is the installer. It detects the runtimes you have and lets you choose:

```bash
npx @daycry/custom-agents                                  # interactive menu
npx @daycry/custom-agents install                          # choose a runtime
npx @daycry/custom-agents install -p codex
npx @daycry/custom-agents install -p opencode
npx @daycry/custom-agents install -p claude-code,codex,opencode
npx @daycry/custom-agents install --all --scope user       # each runtime's global install
npx @daycry/custom-agents install -p codex --dry-run       # the plan, writing nothing
npx @daycry/custom-agents status                           # what is installed and where
npx @daycry/custom-agents uninstall -p opencode            # remove what it installed, and only that
```

**If npm is behind.** The npm registry can take a while to receive a version: check it with
`npm view @daycry/custom-agents version`. The [GitHub release](https://github.com/daycry/custom-agents/releases)
carries the same package, and the installer works the same from it:

```bash
npx --yes https://github.com/daycry/custom-agents/releases/download/v5.0.0/daycry-custom-agents-5.0.0.tgz install -p codex
npx --yes https://github.com/daycry/custom-agents/releases/download/v5.0.0/daycry-custom-agents-5.0.0.tgz install -p opencode
```

For another version, change the number in both parts of the address.

It is idempotent, it **merges** your JSON config instead of overwriting it, and it leaves a manifest
with the exact list of files written so `uninstall` touches nothing else. There is one per mode,
because in `project` scope both write to `<project>/.claude`: `.custom-agents-install.plugin.json`
(plugin mode, the default) and `.custom-agents-install.json` (`--mode copy`). Requires Node 18+ and installs no dependencies.

On **update** (installing again from a newer bundle), whatever the previous manifest recorded as its
own and the new bundle no longer ships —a retired skill or command— is removed from disk and from the
manifest, in OpenCode and Codex too. It is removed only if it still has the recorded bytes: a file
you modified is kept with a warning (and stays in the manifest), and anything outside the manifest
is left alone. It is the same rule `uninstall` follows.

Safety limits: CLIs (`claude`, `codex`) are looked up only in **absolute** PATH entries, never in
the current directory. An unreadable JSON file the installer has to merge stops that provider
without rewriting the file. Every write is atomic (a `0600` temporary file in the same directory,
`fsync` and `rename`, keeping the original's permissions): if another program has the file open and
the replacement is still blocked after a few retries, the installer **leaves it untouched** and
stops with an error naming it; close that program and run it again. On Windows, a file with the
read-only attribute is not touched either: the error says so and gives the fix (`attrib -R`).
Before publishing it checks
that the file is still the one it read: if you edited it in the meantime, the merge is redone on
your version or stops without overwriting it; in `uninstall`, whatever that edit kept from being
undone stays recorded in the manifest and running `uninstall` again finishes it (the manifest is
deleted once nothing is pending). `uninstall` isolates each provider: one provider's unverifiable
manifest does not prevent uninstalling the others (exit code 1). Links in your own layout (HOME,
dotfiles such as `~/.claude`, the `--dir` itself) are accepted; a link in what the installer
creates or deletes is rejected with `linked path segment not created by the installer`. From a
clone it copies the same files as the npm package (no `test_*.py` or caches). When an absolute
path is written into shareable project configuration (local `--source` without the CLI, Codex in
`project` scope), the summary warns about it.

**In Claude Code it installs the actual plugin**, it does not copy the bundle: it uses `claude plugin
marketplace add` + `claude plugin install` if the CLI is on your PATH and, if not, writes the same
registry it would (`plugins/installed_plugins.json` and `enabledPlugins`). That is what gives you
hooks, status line and the `/custom-agents:` namespace. In Codex it enables the plugin in your
`config.toml`, and in OpenCode it registers the hook adapter in `opencode.json`. `uninstall -p
opencode` removes that `plugins` entry if it is still intact and keeps yours (an entry you changed
is no longer the installer's and stays). If you upgrade from a version that wrote that entry
without recording it and `plugins` held only ours, the list is treated as the installer's and
uninstalling removes it entirely, as with a clean install.

```bash
npx @daycry/custom-agents install -p claude-code --mode copy     # the "classic" install: bundle in .claude/
npx @daycry/custom-agents install -p claude-code --source ./my-clone   # marketplace from a local path (development)
npx @daycry/custom-agents status                                 # actually registered? yes/no per runtime
```

`--mode copy` is the equivalent of **Options 1 and 2** below: it leaves the pieces there to be read,
but Claude Code does not read `hooks/hooks.json` outside an installed plugin, so there are no hooks,
no status line and no namespace. `CLAUDE_CONFIG_DIR` is honoured if you have it set.

**What works the same in each runtime and what degrades** (commands, hooks, guardrails, status line)
is in [`INTEROP.md`](INTEROP.md) — the degradation table is required reading before assuming a hook
or a guardrail is active outside Claude Code.

---

## Option 1 — Try it in a project (quick)

> **This is the equivalent of `--mode copy`: it does not install the plugin.** Copying the bundle
> into a `.claude/` puts the pieces where they are read (agents, skills, kits), but Claude Code only
> reads `hooks/hooks.json` inside an installed plugin: **no hooks, no status line and no
> `/custom-agents:` namespace**. Fine for developing the bundle itself; for real use, Option 0 or
> Option 3. `/doctor` flags it ⚠️ in the "hooks registrados" row and gives you the command.

Link (or copy) the bundle as the target project's `.claude/`:

```bash
# symlink (recommended for trying it out; reflects repo changes instantly)
ln -s "/path/to/repo/custom-agents" "/path/to/project/.claude"

# or copy
cp -r "/path/to/repo/custom-agents/." "/path/to/project/.claude/"
```

In Claude Code, inside the project: `/agents` to see them, and invoke them with `@analyst`, `@evaluator`, `@planner`, `@implementer`, `@qa`, `@nemesis` (or "use the … agent"). For the full flow, use the commands (`/setup`, `/pm-cycle`, `/dev-cycle`…).

---

## Option 2 — Personal reuse across all your projects (`~/.claude/`)

> Same caveat as Option 1: this is a `--mode copy` in your user folder, **no hooks, no status line
> and no namespace**. If what you want is every project with everything working, run
> `npx @daycry/custom-agents install -p claude-code --scope user` (Option 0) or use Option 3.

Copy the contents to your user folder; it becomes available in **all your projects** (precedence: if a project defines an agent with the same name, the project's wins):

```bash
cp -r "/path/to/repo/custom-agents/agents/."      "$HOME/.claude/agents/"
cp -r "/path/to/repo/custom-agents/skills/."      "$HOME/.claude/skills/"
cp -r "/path/to/repo/custom-agents/agent-kits/."  "$HOME/.claude/agent-kits/"
```

The path resolver finds the kits in `~/.claude/agent-kits/…` automatically.

---

## Option 3 — Plugin + marketplace (recommended, scalable and for teams)

The bundle already includes `.claude-plugin/plugin.json` and `.claude-plugin/marketplace.json`. Publish the repo to git (GitHub) and add it as a marketplace. Two ways depending on where you work:

**a) Claude Code CLI (terminal).** Open a terminal, launch `claude` and, inside the session:

```
/plugin marketplace add daycry/custom-agents
/plugin install custom-agents@daycry
```

**b) Claude Desktop / Cowork (UI).** **Customize** menu (sidebar) → **Plugins** tab. In Cowork, open the **Cowork** tab first. Under **Personal plugins**, the **"+"** button → **Add marketplace** → **Add from a repository** → paste the repo URL (`https://github.com/daycry/custom-agents.git`). Then **Install** on the `custom-agents` plugin.

After installing, the agents become available in **all projects** on the machine.

> **Namespacing (why Option 3 is preferred).** Installed as a plugin, Claude Code automatically **prefixes** everything with the plugin name: agents and commands are invoked as `custom-agents:evaluator`, `/custom-agents:dev-cycle`, etc. — as any well-packaged plugin does. This way they **never collide** with agents/commands from another plugin, even if they share a name. In contrast, with **Options 1 and 2** (copying the bundle into a `.claude/`) the names are "bare" (`evaluator`, `/dev-cycle`) and **can collide** with another `.claude/` using the same name. The linter warns about the most generic names (`setup`, `retro`, …) precisely for this reason. Rule of thumb: for real and team use, **install as a plugin** (Option 3); reserve Options 1/2 for developing the bundle itself.

> **Where each thing runs.** The **`/plugin …` commands only work in a Claude Code session** (terminal with `claude`), **not** in the regular chat box. **Sub-agents run only in Cowork** (in the regular chat they appear grayed out); **skills** work in web chat, Desktop Chat and Cowork.

> **Path caveat.** In Claude Code, `${CLAUDE_PLUGIN_ROOT}` is not expanded inside agent/skill markdown. That is why the agents do NOT use fixed paths: they resolve their kit with `find` over `$PWD/.claude` and `$HOME/.claude` (the latter covers both `~/.claude/` and the plugin cache `~/.claude/plugins/…`). This is the reason all three options work without touching anything.

---

## Updating the plugin after repo changes

**Golden rule:** Claude Code detects updates **by version number**, not by commit. If you publish changes without bumping the version, `update` will see nothing.

### When publishing (repo author)
1. Write the release notes in `CHANGELOG.md` (`## [Unreleased]`) and `CHANGELOG.es.md` (`## [Sin publicar]`) — **the script never invents notes**: if they are empty, it aborts.
2. Run the **complete mechanical release** (recommended). One step, and nothing is touched if anything fails before writing:

   ```bash
   python scripts/release.py 1.5.1 --dry-run   # prints the full plan without touching anything
   python scripts/release.py 1.5.1             # release: changelog + checks + bump + chmod + commit + tag v1.5.1
   python scripts/release.py --check           # consistent versions AND a [X.Y.Z] section in both CHANGELOGs
   ```

   What it does: (a) moves the content of `[Unreleased]`/`[Sin publicar]` to `## [1.5.1] - <today>` in **both** CHANGELOGs and adds the `[1.5.1]: …/releases/tag/v1.5.1` link (aborts if they are empty, unless `--allow-empty-notes`); (b) runs `scripts/lint_plugin.py` and `evals/check.py` and checks that every `*.MANUAL-COPY` matches its copy under `.github/` (aborts on failure; `--skip-checks` skips them); (c) bumps the version in the **three** places where it lives (`plugin.json`, and in `marketplace.json` both `metadata.version` and the plugin entry); (d) fixes with `git update-index --chmod=+x` any versioned `.sh` that arrived in mode `100644` (the usual Windows trap), with a warning; (e) `commit` `chore: release v1.5.1` + `tag v1.5.1`. `--no-git` only touches the files. Tests: `tests/test_release.py` (temporary git repo).

   If you prefer doing it by hand: edit those **three** fields to the **same** number and move the notes in both CHANGELOGs. If the versions do not match or do not increase, the client will not detect the update (this is the most common failure).
3. `git push origin HEAD && git push origin vX.Y.Z`. The `release.yml` workflow creates the GitHub Release with the notes from that CHANGELOG section and attaches the plugin and portable skills ZIPs, the npm tarball, and the handbook.

> Confirm before publishing with `python scripts/release.py --check` (consistent versions in both manifests and a section for the version in both CHANGELOGs).

### Publish the installer to npm as well

On `v*` tags, `release.yml` packs `@daycry/custom-agents` and attaches the `.tgz` to the GitHub Release. The npm job checks the tarball version against the tag and submits those same bytes to staging with `npm stage publish --access public --provenance`. It uses the `NPM_TOKEN` secret with staging permissions. If the secret is missing, the job warns and skips npm. If the version is already public, the `dist.integrity` check confirms it matches the tarball.

The version becomes available after a maintainer reviews the artifact in npm and approves it with 2FA through the **Staged Packages** tab or `npm stage approve <stage-id>`. The staging commands require Node 22.14 or later and npm 11.15 or later. [npm staged publishing guide](https://docs.npmjs.com/staged-publishing/)

**Recover a release that skipped npm.** Set `NPM_TOKEN` and open **Actions → Release → Run workflow** on the repository's default branch. Enter the published GitHub Release's `tag`. The manual run downloads its attached `.tgz` and verifies the attestation that the release workflow issued when it built that tag. If the attestation is missing or fails to match the tarball, the run stops before staging. [Verifying attestations with GitHub CLI](https://cli.github.com/manual/gh_attestation_verify)

After verifying the attestation, the staging step checks the package, version, and integrity. npm provenance records the manual run, and the artifact awaits the usual 2FA approval.

**Manual fallback.** Use the tarball attached to the GitHub Release and verify its integrity before publishing with an interactive 2FA session. For releases that predate the tarball asset, build it from a clean checkout of the tag. If you downloaded the tarball, save it in `dist/` and skip the `npm pack` line:

```bash
npm whoami --registry=https://registry.npmjs.org
node -e "require('node:fs').mkdirSync('dist',{recursive:true})"
npm pack --ignore-scripts --json --pack-destination ./dist
npm publish ./dist/daycry-custom-agents-X.Y.Z.tgz --access public --tag latest --registry=https://registry.npmjs.org
npm view @daycry/custom-agents@X.Y.Z version dist.integrity --json --registry=https://registry.npmjs.org
```

This package declares dual-use content: direct publishing requires an interactive 2FA session. Automation and OIDC require staging and promotion with 2FA. See [npm’s specific policy](https://docs.npmjs.com/policies/dual-use/).

Replace `X.Y.Z` with the exact `package.json` version. Before publishing, run `python -m pytest tests/test_npm_payload.py -q`: it exercises the extracted tarball, model projection, and linked PDFs. Compare `dist.integrity` with the `npm pack` result and check that `npm view @daycry/custom-agents dist-tags --json` points `latest` to the intended version. Running `--version` or `--help` from that tarball provides an additional check without installing the plugin into real profiles.

If `whoami` returns E401, renew authentication with `npm login --registry=https://registry.npmjs.org`. Complete login and any 2FA challenge through npm; keep credentials and codes out of the repository. Successful packing or a dry run does not establish publication. If the version already exists, check its integrity instead of trying to overwrite it. References: [npm publish](https://docs.npmjs.com/cli/v11/commands/npm-publish/) and [scoped public package publishing](https://docs.npmjs.com/creating-and-publishing-scoped-public-packages/).

### When updating — Claude Code CLI
In a `claude` session:

```
/plugin marketplace update daycry
/plugin update custom-agents@daycry
/reload-plugins
```

### When updating — Claude Desktop / Cowork (UI)
**Customize → Plugins**, locate the `daycry` marketplace and open its menu (**⋯**).

- If the **Update / Actualizar** button is enabled, use it.
- **If the update button appears disabled** (known case): **remove the marketplace and add it back** — menu **⋯ → Remove**, then **"+" → Add marketplace → Add from a repository** with the repo URL. That re-syncs the latest version. Reinstall the plugin if needed.

### If it still shows the old version (cache)
The cache lives in `~/.claude/plugins/cache/` (one folder per version). Reinstall:

```
/plugin uninstall custom-agents@daycry
/plugin install custom-agents@daycry
```

or, nuclear option, delete the cache and reinstall:

```
rm -rf ~/.claude/plugins/cache/
```

---

## Using the skills outside Claude Code (portable package)

The **skills** are markdown + Python and do not depend on the Claude Code runtime; agents, commands, hooks and the status line do. That is why the repo exports a **portable "skills-only" package** (multi-environment, no runtime of its own) you can use in **Codex, GitHub Copilot, Cursor, Jules** or any tool that reads [`AGENTS.md`](https://agents.md) or Cursor rules:

```bash
python3 scripts/export-skills.py --out dist/portable --format all   # claude | agents-md | cursor | all
python3 scripts/export-skills.py --check dist/portable              # validates the package (references, hash, no dangling `find`)
```

Every GitHub Release attaches the same package as `custom-agents-skills-portable-<version>.zip` (next to the plugin zip), so you do not need to clone the repo.

| Format | What it generates | How to use it |
|---|---|---|
| `claude` | `skills/` + `agent-kits/shared/` (only the cited fragments) + `README.md` | copy `skills/*` into `.claude/skills/` and `agent-kits/shared/` into `.claude/agent-kits/shared/` of a project without the plugin |
| `agents-md` | + a root `AGENTS.md` with the compact skill index ("read `skills/<n>/SKILL.md` when it applies") | Codex, Copilot, Jules… read `AGENTS.md` at the repo root (plain markdown, no frontmatter) |
| `cursor` | + `.cursor/rules/custom-agents-skills.mdc` (frontmatter `description` + `alwaysApply: false` → *Agent-Selected* rule) | Cursor attaches it when the request matches the description |

**What travels and what does not** is documented in the package's `README.md` (ES+EN, "what travels / what does not / why" table, sha256 content hash). Not included: `agents/`, `commands/`, `hooks/`, `statusline/`, private kits and the skills that are pointers to pieces that do not travel (`quick-implement`). **Paths:** in the copy, the `find` over `$PWD/.claude` and `$HOME/.claude` is rewritten to `find "${PORTABLE_ROOT:-.}"` — run from the folder holding `skills/` and `agent-kits/shared/` or export `PORTABLE_ROOT`; a skill citing something that did not travel degrades with a warning, never blocks. The package is deterministic (same input → same tree and hash) and `tests/test_export_skills.py` covers it.

---

## Atlassian connector (Jira & Confluence) — for `confluence-publish` (and its pull mode) and `jira-sync`

The same **official Atlassian connector (Rovo MCP)** serves three integrations, **all
opt-in** and independent: **Confluence** (`confluence-publish` uploads `docs/` and, in its pull mode,
downloads it) and **Jira** (`jira-sync` pushes the plan to issues, logs hours and marks them *Done*; `/roadmap-live`
reads live status). A single connector setup covers all three. Verified connector behaviors
in [`atlassian-connector-notes.md` (Spanish)](../atlassian-connector-notes.md).

The `confluence-publish` skill publishes/mirrors the documentation from `docs/` to Confluence, and the
`planner`, `evaluator`, `qa` and `documenter` agents invoke it when writing to `docs/` (the "Sync with
Confluence" step). It is **optional (opt-in)**: the first time, the skill asks whether you want to sync
with Confluence; if you say **no**, it remembers it (`"enabled": false` in `.claude/confluence.json`)
and never asks or syncs again. If you say **yes**, it connects and runs the assistant.
Everything goes through the **official Atlassian connector (Rovo MCP)** — there is no custom integration. If you are
going to use the sync, set up the connector **once** per environment:

- **Claude Desktop / Cowork (UI):** **Customize → Connectors** menu (or **Conectores**) → add
  **Atlassian (Jira & Confluence)** and complete the OAuth login. This is what the app uses.
- **Claude Code CLI (terminal):** register the remote MCP and authenticate:
  ```bash
  claude mcp add --transport http atlassian https://mcp.atlassian.com/v1/mcp
  # then, inside a `claude` session, follow the OAuth flow that appears
  ```
- **VS Code extension:** uses the same MCP configuration as Claude Code (the `claude mcp add`
  above works; the extension shares the CLI's MCP servers).

Behavior per environment:

- **Cowork / desktop:** the "choose where to publish" step opens an **interactive tree
  browser** (artifact) that expands pages live.
- **CLI / VS Code:** there is no artifact host, so that step is **conversational**
  (the skill lists spaces and pages as text and you pick by number). Everything else —creating/updating
  pages and the agents' sync— is **identical** across the three environments.

Notes:

- The first time, the skill guides you to choose a space and anchor (root or under a page) and
  saves the decision in the project's `.claude/confluence.json`; after that it is automatic.
- **Change detection without git:** the skill keeps a manifest `.claude/confluence-state.json`
  (content hash + `pageId` per document) and publishes only what changed (create/update/
  mark obsolete). It is idempotent and independent of commits or dates.
- **Optional hook (trigger):** the plugin includes a `PostToolUse` hook (`hooks/hooks.json`) that,
  when files under `docs/` are edited, leaves a `.claude/.confluence-pending` marker; it publishes nothing.
  The actual sync is done by the skill (honoring the opt-in). A plugin's hooks are activated
  when it is installed; after changes to `hooks/`, `/reload-plugins` is required.
- `docs/security-scan/**` is **never** synced (sensitive data from `nemesis`).
- The Atlassian connector does **not** allow deleting pages: when a `.md` is removed, the page is
  marked as obsolete and listed for manual deletion.

---

## `nemesis`-specific notes

- The active pentest ONLY operates against local/private hosts (`lib-guardrail.sh` guardrail). It never targets third parties.
- The first time, it checks its toolkit and ASKS FOR PERMISSION before installing what is missing (binaries in `~/.claude/security-tools/`, outside the repo).
- Reports in `docs/security-scan/<date>/index.html` of the audited project. That subpath goes in the project's `.gitignore` (findings are sensitive); the rest of `docs/` is versioned.
- Per-machine requirements: git, curl and python or php. The installer resolves the rest.

---

## Project technical memory (`docs/knowledge/`)

In a freshly installed project, `docs/knowledge/` **does not exist yet** — it is born empty and
gets populated over time, as `planner`/`implementer` cross the threshold of a design decision,
`debug-root-cause`/`qa` register a proven trap, and `/retro` closes initiatives with technical
learnings. There is no need to create it by hand or expect content from day one: see rule 10 of
[`CONVENTIONS.md`](CONVENTIONS.md). The `gotchas/` and `lessons/` folders (one file per entry,
same as `adr/`) are born **directly** on first write — without the `gotchas.md`/`LESSONS.md` stub
files that do exist in this repo (carried over from before the `docs/knowledge/adr/ADR-006-*`
split, because remote writes cannot delete them from a disk that already had them).

**What the plugin captures from every session — and how to turn it off (`memory-retrieval`).** With the
plugin loaded and a trace of it in the project (`docs/roadmap/`, `docs/knowledge/` or `.claude/dev.json`), the
`UserPromptSubmit` hook **does not store the text of your turns**: it redacts it (known-prefix keys, JWT, PEM,
`token=…`), extracts its `decisiones`/`pendientes` in memory and leaves only that, the turn counter and the
activity mark in `.claude/session-prompts-<session_id>.log`: unversioned (the hook itself seeds
`.claude/.gitignore`), `0600` and a 30-day purge. The journal entry (`docs/knowledge/journal/`, which **is**
versioned) is written from that state and, once written, removes it; its summary is deterministic (the
initiative and the extracted data), never one of your turns. Logs from earlier versions, which did store the
text, are converted (with random identifiers, never derived from the text) when the next session starts, or
before that session's entry is written. Controls: `<private>` anywhere in a turn keeps it out of everything; `.claude/dev.json`
`{"sesion": {"captura": false}}` turns capture off (logs are still converted and purged); `"journal": false` (or
`{"activo": false}`) turns the whole journal off and **deletes** the capture logs, legacy ones included, on the
next turn or startup (turning it off is not a pause: sessions without an entry yet lose their state);
`{"sesion": {"resumen": true}}` enables the AI summary (`claude -p --bare`, needs `ANTHROPIC_API_KEY`; off by
default). **Plugin doctrine:** the `evaluator` estimates from day one with the 9 calibration lessons that
travel in `agent-kits/evaluator/assets/doctrina/` (`knowledge-find.py --doctrina`); nothing is copied into your
`docs/knowledge/`. **Closing an initiative:** `/dev-cycle` does not declare an initiative closed without its
`/retro` (`retro-gate.py`: `retro.md` + row in `CALIBRATION.md`). Rule 10 of [`CONVENTIONS.md`](CONVENTIONS.md).

---

## Observability and session monitors

The plugin measures **cost** (tokens/€/hours per artifact and task — `usage-meter`); to see
**live session activity** (tools, subagents, kanban) you can install an external monitor
alongside it, such as Claude-Code-Agent-Monitor: both sets of hooks coexist without interfering.
Details and a cheat sheet of "where to look for what": [`observability.md`](observability.md).


### Ownership, recovery and npm review

See [the security and recovery guide](guides/audit-remediation.md) for signed inventories, legacy reconciliation, dual-use disclosure, 2FA publication and npm appeals. Packing is not publication approval.
