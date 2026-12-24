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

> **You need Kairos 0.7.0 or later to sign in.** With an older server, `kairos-mem login` says so and stops; the
> local memory of kairos-mem keeps working, and the
> [`mp_` keys](../../../skills/knowledge-services/references/kairos.md) you already have stay valid. Do not remove
> `read_key_file` or `write_key_file` until you have signed in.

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
   | OpenCode, or only the command | `npm i -g https://github.com/daycry/kairos-mem/releases/download/kairos-mem--v1.5.1/daycry-kairos-mem-1.5.1.tgz` and step 4 with `--client opencode` |

   Use kairos-mem 1.4.3 or later: it is the first version that hides the tokens of Kairos 0.7.0 (`mpo_…`) when they
   appear on their own in a conversation. On Windows, use 1.5.1 or later: it fixes a security flaw on Windows. In Codex, **approve its hooks** when it asks. Until then kairos-mem
   captures nothing.
2. Open a session so that the plugin registers where it is installed. custom-agents finds it through
   `KAIROS_MEM_BIN`, the PATH or `~/.kairos/install.json`, in that order.
3. Sign in from your terminal: `kairos-mem login --url <kairos-url>`. On the Kairos page, **select the project**,
   choose reading and writing if you will publish knowledge or send milestones, and how long the access lasts: 90, 180
   or 365 days. Without a browser on that computer, add `--device` and approve the code from another one.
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

To connect the Kairos MCP server to your client as well, follow
[the Kairos guide to signing in without a key](https://github.com/daycry/kairos/blob/v0.7.0/docs/install.md#connect-by-signing-in-without-a-key).

### In CI, or when you cannot sign in

Use a **CI token**. Someone who administers the project creates it in the Kairos portal. It starts with `mpo_` and goes in a
file, like an `mp_` key:

- For `read_key_file`, a token that can read is enough.
- `write_key_file` needs a **Read and write** token, even if you only capture: before sending anything, the plugin checks
  the capture policy, and it cannot read it with a write-only token.

The token **always expires** after 90, 180 or 365 days: Kairos then rejects it. Create another one and replace the file before that date;
`/custom-agents:doctor` warns 14 days ahead. Kairos 0.7.0 no longer creates `mp_` keys.

## Move from `mp_` keys to kairos-mem

1. Deliver what is pending: `episodic-sync.py --backend <id> --root . --status` shows the queue.
2. Follow steps 1 to 4 above with the same Kairos project. `--url` takes your current `base_url`.
3. Confirm that `kairos-mem status --json` shows that `resource` and that `project_id`. Then, in
   `.claude/knowledge-services/taxonomy.json`, remove `read_key_file` and `write_key_file` from the
   `config` of the backend. **Keep `base_url` and `project_id` exactly as they are**: they identify the
   local queue, and what is still pending stays there.
4. Run `/custom-agents:doctor`. With no key files configured, every call goes through kairos-mem.
5. When everything works, revoke the old keys in the Kairos portal, or ask its administrator to do it, and delete
   their files.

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
| Not signed in, or the session expired | `kairos-mem login` |
| `kairos-mem login` says that the server does not offer the login | Check the address in `--url`. If it is right, the server is older than Kairos 0.7.0: update it or stay on `mp_` keys |
| A CI token is about to expire, or Kairos rejects it | Create another one in the portal and replace the key file |
| Missing write permission | `kairos-mem login --scope write` |
| The project or the instance does not match the link | Compare `.kairos/project.json` with the `project_id` and `base_url` of the backend. Do not change `KAIROS_MEM_RESOURCE` to make them match: that would take your credential to the linked server |
| Milestones do not reach Kairos | `/custom-agents:doctor` gives the cause. New ones stay local and are retried on the next sync; `episodic-sync.py --backend <id> --root . --status` reports those already in the queue |
| Sessions are not captured in Codex | Approve the kairos-mem hooks |

The [Kairos adapter reference](../../../skills/knowledge-services/references/kairos.md) (Spanish) explains
each exit code and the queue.
