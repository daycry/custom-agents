# Migrating to 5.0.0

[Español](../../guides/migration-5.0.md) · **English**

Version 5.0.0 connects custom-agents to Kairos through
[kairos-mem](https://github.com/daycry/kairos-mem), a separate plugin that signs in with Google and
captures sessions. **You do not have to change anything to update**: without Kairos everything stays
local, and an existing Kairos configuration with `mp_` keys keeps working.

| Your case | What to do |
|---|---|
| You do not use Kairos | [Update](#update) and read [what behaves differently](#what-behaves-differently) |
| You use Kairos with `mp_` keys | Update. Move to kairos-mem [when it suits you](#move-from-mp_-keys-to-kairos-mem) |
| You want to start using Kairos | Update and [connect a project](#connect-a-project-with-kairos-mem) |

> **Signing in with kairos-mem does not work yet** (23 December 2026). No published version of Kairos, 0.6.0
> included, accepts `kairos-mem login` so far. The local memory of kairos-mem does work. To connect to Kairos
> today, use [`mp_` keys](../../../skills/knowledge-services/references/kairos.md); if you already use them,
> **do not remove** `read_key_file` or `write_key_file` yet.

## Update

- **Claude Code:** `/plugin marketplace update daycry`, `/plugin update custom-agents@daycry` and
  `/reload-plugins`.
- **Codex and OpenCode:** run the installer again as described in the
  [installation guide](../INSTALL.md). It removes the pieces that the new version no longer ships and
  keeps the files you modified.

Then run `/custom-agents:doctor`. It is read-only and names the command that fixes each problem.

## What behaves differently

- **Fewer journal entries.** Subagent sessions and turns without changes no longer create one. Existing
  entries are not touched. `journal.py depurar` lists the old candidates and never deletes them.
- **A useful summary without AI.** A session outside an initiative gets counts and file names instead of
  a quote from the turn.
- **Old approved entries without a receipt.** `knowledge-sync` names
  `knowledge-curation.py recertify <id>`. The curator approves the candidate and the entry does not change.
- **Stricter redaction before sending.** If a text cannot be cleaned safely it is not sent, and the
  reason is shown.
- **MCP client identity.** Requests carry the User-Agent `custom-agents/<version>`. If a proxy filtered
  by `Python-urllib`, update that rule.

## Connect a project with kairos-mem

1. Install kairos-mem. It is not in the npm registry:

   | Client | Command |
   |---|---|
   | Claude Code | `claude plugin marketplace add daycry/kairos-mem` and `claude plugin install kairos-mem@kairos-mem` |
   | Codex | `codex plugin marketplace add daycry/kairos-mem` and `codex plugin add kairos-mem@kairos-mem` |
   | OpenCode, or only the command | `npm i -g https://github.com/daycry/kairos-mem/releases/download/kairos-mem--v1.0.0/daycry-kairos-mem-1.0.0.tgz` and step 4 with `--client opencode` |

   In Codex, **approve its hooks** when it asks. Until then kairos-mem captures nothing.
2. Open a session so that the plugin registers where it is installed. custom-agents finds it through
   `KAIROS_MEM_BIN`, the PATH or `~/.kairos/install.json`, in that order.
3. Sign in from your terminal: `kairos-mem login --url <kairos-url>`. To publish knowledge or send
   milestones, use `kairos-mem login --url <kairos-url> --scope write`. Without a browser, add `--device`.
4. From the project root, link it: `kairos-mem setup --url <kairos-url> --project <id>`. The two options go
   together. The command only shows a preview; if it is right, repeat it with `--yes` to apply it. In OpenCode
   add `--client opencode` to both: it also registers the plugin in its configuration. It writes
   `.kairos/project.json`, which has no secrets and can be committed.
5. Run `/custom-agents:setup` and choose a `kairos` backend, with the same `project_id` and without key files.
   If you set `base_url`, use the URL of the link. If Kairos is not on your machine or private network, also turn
   on `allow_remote`. Without that, custom-agents sends nothing: new items stay local.
6. Check it with `/custom-agents:doctor`.

If only the plugin is installed, the `kairos-mem` command may not be on your PATH. Ask the assistant to
"connect Kairos": the plugin's own skill guides the process.

## Move from `mp_` keys to kairos-mem

1. Deliver what is pending: `episodic-sync.py --backend <id> --root . --status` shows the queue.
2. Follow steps 1 to 4 above with the same Kairos project. `--url` takes your current `base_url`.
3. Confirm that `kairos-mem status --json` shows that `resource` and that `project_id`. Then, in
   `.claude/knowledge-services/taxonomy.json`, remove `read_key_file` and `write_key_file` from the
   `config` of the backend. **Keep `base_url` and `project_id` exactly as they are**: they identify the
   local queue, and what is still pending stays there.
4. Run `/custom-agents:doctor`. With no key files configured, every call goes through kairos-mem.
5. When everything works, ask the Kairos administrator to revoke the old keys and delete their files.

To go back, restore the two fields before revoking the keys.

## Who captures the sessions

custom-agents always saves its journal entry locally and asks kairos-mem whether it captured that
session. Our copy is discarded if it confirms it, or if kairos-mem is enabled and has capture turned off
(`"capture": "off"` in `.kairos/project.json`): then that session is not kept anywhere. If it does not answer,
the entry is kept: a duplicate is better than a lost session. Initiative milestones are not sessions and custom-agents still
sends them.

A session that starts without kairos-mem and is resumed with it counts as captured, so its earlier turns
are not in the journal. Enable kairos-mem between sessions, not in the middle of one.

## If something fails

| Symptom | Fix |
|---|---|
| `/doctor` does not find kairos-mem | Open a session with the plugin enabled, or set `KAIROS_MEM_BIN` |
| Not signed in, or the session expired | `kairos-mem login`, once [your Kairos accepts it](#migrating-to-500) |
| Missing write permission | `kairos-mem login --scope write` |
| The project or the instance does not match the link | Compare `.kairos/project.json` with the `project_id` and `base_url` of the backend. Do not change `KAIROS_MEM_RESOURCE` to make them match: that would take your credential to the linked server |
| Milestones do not reach Kairos | `/custom-agents:doctor` gives the cause. New ones stay local and are retried on the next sync; `episodic-sync.py --backend <id> --root . --status` reports those already in the queue |
| Sessions are not captured in Codex | Approve the kairos-mem hooks |

The [Kairos adapter reference](../../../skills/knowledge-services/references/kairos.md) (Spanish) explains
each exit code and the queue.
