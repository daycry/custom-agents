> Advanced reference. Start with the [step-by-step handbook](../CUSTOMIZATION.md). This chapter keeps the implementation and configuration contracts.

# 5. Customize the product without modifying the core

**English** · [Español](../../reference/customization.md)

## W-16. Decide where an extension lives

**Trigger:** the team needs another criterion, role, external system or tool.
**Context command:** `/work-context`; optional catalog with `/plugin-catalog`.
**Actors:** domain owner and technical team; the planner records the selection in the tasks
that use it. **Readers:** `project-pieces.py` and `capability-route.py`.

| Need | Suitable piece | Location/owner | Check before using it |
|---|---|---|---|
| Billing, legal or business criteria | Short persona | Project | Task type and brief limits |
| Specialist with its own objective and tools | Agent | Project runtime | Actual ID, contract and allowed tools |
| Method reused by several roles | Skill | Project, user or bundle module | Triggers, references and positive/negative cases |
| Sequence started by the user | Command | Runtime that supports custom commands | Inputs, decisions, outputs and handoffs |
| Permanent project rule | Instructions/constitution | Project | Native scope and precedence, without duplicating manuals |
| Programmatic operation | Tool or script with a contract | Project/runtime | Schema, exit codes, permissions and tests |
| Access to a service | MCP server or connector | Runtime/administrator | Trust, authentication, permissions and actual operations |
| Using a provider in the cycle | Adapter + binding | Project | Capabilities/events, destination, receipts and reconciliation |

Do not add an agent just to wrap a skill, or a skill just to list available tools. An MCP
configuration is not a workflow. A persona is not a user account. Extensions complement the
core's owners.

## Domain personas and people on the team

**Domain personas** are short profiles of criteria. For billing:

```markdown
# Billing persona
Check currency, taxes, rounding and billing period.
Require examples of corrections and a preserved audit trail.
Do not decide tax policy on your own or replace the department lead.
```

It is saved in `.claude/personas/billing.md`, the plugin's own convention, and the task is
labeled with `- **Tipo**: billing`. The brief prefers the project's persona, then the catalog's;
if there is none, it warns and continues. Creating this profile does not install native agents.
Do not copy a real person's private file to simulate their identity.

**People on the team** are real users with accounts, roles and permissions in the runtime and
the services. The administrator invites them through the provider's mechanisms. The team agrees
who approves scope, who can publish and who is responsible for each task. The plugin does not
create those identities. Assigning an issue to someone may notify them: that effect is previewed
and authorized.

## Add a project agent

In Claude Code, an example of a read-only specialist:

```markdown
---
name: project-billing-reviewer
description: Reviews billing and rounding rules; use it when reviewing changes to amounts.
tools: Read, Grep, Glob
model: sonnet
---
Review only the scope you receive. Return findings with file, line,
business case and evidence. Do not edit code, approve QA or publish.
```

Location: `.claude/agents/project-billing-reviewer.md`. In Codex, you declare a TOML agent in
`.codex/agents/` or a role in its configuration; OpenCode uses its own agent format in
`.opencode/agents/` or the corresponding configuration. Do not copy frontmatter from one runtime
to another as if its fields were universal. See
[folders, formats and inventory](../PROJECT-EXTENSIONS.md).

Minimal example of the standalone format recognized by the Codex reader:

```toml
name = "project-billing-reviewer"
description = "Reviews amounts and rounding with evidence from the project."
developer_instructions = "Review the scope you receive; return cited findings. Do not publish or change statuses."
```

The inventory recognizing the file does not certify that the runtime supports every field or
option of the installed version. Check the native agent and its effective restrictions. The chosen
model grants no tools or permissions.

## Add a project skill

The handbook's Redmine example comes with a
[reference skill](../examples/integrations/project-redmine/SKILL.md). Copy it to the runtime's
skills root: `.claude/skills/`, `.agents/skills/` for Codex or the folder supported by OpenCode. Do
not put it in the custom-agents cache.

A professional skill contains a unique name, a description with triggers, an objective, inputs,
steps, limits, errors and references loaded on demand. The instructions say what the capability
does; calculation, parsing and deterministic verdicts belong in tested scripts. If it depends on an
external tool, it declares that dependency and its explicit degradation.

For `project-redmine`, the minimum cases include missing configuration, read-only permissions, wrong
project, nonexistent transition, a partial batch and a timeout after creating. The example provided
is an initial contract to adapt, not a transport implementation that can be declared tested without
those trials.

## Add commands and rules

A project command can coordinate the skill above to publish a plan, but it must keep a single owner
per operation. In Claude, commands live in `.claude/commands/`; in OpenCode, in its command
folder/configuration. Codex does not get project commands just because you create that same folder:
it uses the native capabilities supported by the installed version, for example an invocable skill.
The plugin's inventory does not invent a command loader.

Permanent rules go in the project's native instructions and, for product principles, in
`docs/CONSTITUTION.md` if you choose to use it. Avoid pasting the whole handbook into the
instructions file: link the detail and load what is relevant. A local instruction must not relax
review, authorization or gates that the project has set as mandatory.

## W-17. Add a tool or an MCP server

**Main actor:** project administrator or developer.
**Inventory commands:** `/work-context`, `/doctor`; native MCP commands depend on the runtime.
**Skill:** `delivery-practices` to review delivery and permission limits; the project's adapter for
business operations.

| Step | Action | Evidence needed |
|---|---|---|
| 1 | Define the missing operation | Example of input, output and effect; not "connect everything" |
| 2 | Look for an official or maintained connector and review its contract | Owner, license, maintenance and compatibility |
| 3 | Choose scope and authentication | Correct account and project; secrets in a secure store |
| 4 | Declare the server in the runtime | Valid config; not yet proof of a connection |
| 5 | Connect/authorize with the runtime's mechanisms | Session and list of available operations |
| 6 | Run a bounded trial read | Result from the expected destination and error handling |
| 7 | Add an adapter and binding if it takes part in the cycle | Capabilities/events match what was tested |
| 8 | Preview a pilot write and authorize it | Confirmed receipt and tested reconciliation |
| 9 | Repeat the tests when the version/permissions change | Availability is not deduced from an old inventory |

A local script does not become a native tool by being in just any folder. OpenCode recognizes custom
tool sources; Claude and Codex expose tools according to their runtime/MCP contracts. The extensions
reader does not import scripts, run exports or install packages to discover what they contain.

### Example MCP declarations

These endpoints use `.invalid`: they are safe examples that must be replaced with the actual,
approved endpoint. They are not installable servers or verified connections.

Claude Code, project `.mcp.json`:

```json
{
  "mcpServers": {
    "corporate-wiki": {
      "type": "http",
      "url": "https://wiki.example.invalid/mcp"
    }
  }
}
```

Codex, MCP configuration block:

```toml
[mcp_servers.corporate_wiki]
url = "https://wiki.example.invalid/mcp"
```

OpenCode, example of the format with one `mcp` block per server:

```json
{
  "mcp": {
    "corporate-wiki": {
      "type": "remote",
      "url": "https://wiki.example.invalid/mcp",
      "enabled": true
    }
  }
}
```

Use the schema of the installed version. The inventory also recognizes OpenCode V2 surfaces such as
`mcp.servers`; recognizing both does not establish a native precedence. Do not change the format just
to get rid of an inventory warning.

Official configuration sources: [Claude Code MCP](https://code.claude.com/docs/en/mcp),
[Codex MCP](https://learn.chatgpt.com/docs/extend/mcp?surface=cli) and
[OpenCode MCP](https://opencode.ai/docs/mcp-servers/). Each runtime keeps its own authentication,
trust policy and effective permissions.

## Direct binding to a tool

A binding can use `adapter: {"kind":"tool","name":"actual-name","origin":"session"}`. It is suitable
only if the workflow can check the contract of that operation: schema, purpose, destination,
authorizations and receipts. A discovered name does not prove that a tool covers all of a provider's
capabilities. For a process with several steps, a skill adapter is usually clearer.

## Profiles and selective delivery

Logical view, without installing or writing configuration:

```powershell
node --input-type=module -e "import {resolveSelection} from './install/modules.mjs'; console.log(JSON.stringify(resolveSelection({profile:'core',include:['jira']}),null,2))"
python agent-kits/shared/module-selection.py --profile core --with jira
```

Portable skills export, from the plugin checkout:

```powershell
python scripts/export-skills.py --profile core --with jira --out dist/area-skills --format all
python scripts/export-skills.py --check dist/area-skills
```

Claude copy delivery, with the explicit limitations of that mode:

```powershell
node install/install.mjs install -p claude-code --mode copy --profile core --with jira --dir <project> --dry-run
```

After reviewing the plan, run it without `--dry-run`. Copy mode does not by itself register hooks,
statusline or the plugin namespace. Destinations with foreign or modified files are rejected before
copying; profile changes remove only intact own files. The selection is kept when you reinstall
without flags.

Native plugins are complete bundles. An incompatible partial request is rejected before registering or
writing; the shared cache is not customized. The OpenCode installer does not support partial selection;
use the complete bundle or the portable skills package, depending on what you need. A portable package
is not equivalent to the complete installed cycle.

## Conflicts, selection and maintenance

Use your own names, such as `project-redmine`, to avoid collisions. The reader keeps sources and IDs and
shows duplicates; it does not decide a universal precedence between runtimes. The planner records
extension IDs in `Extensiones` and their source in `Procedencia de extensiones`. The brief revalidates the
selection before using it.

If `.claude/pieces.json` exists, the inventory compares its hashes and declares ownership/modification,
without adopting or overwriting files. It is not an extension runner.

Version the project's contracts, examples and tests. Keep operational state and credentials out of the
repository. When retiring an extension, check which tasks reference it and leave an alternative or a
warning; do not silently replace its name with another capability that behaves differently.
