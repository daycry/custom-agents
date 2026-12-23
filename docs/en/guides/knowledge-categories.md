# Categories and templates: contribute knowledge in a common format

**English** · [Español](../../guides/knowledge-categories.md)

A category organizes information the project wants to keep. It can be a decision, a
procedure, a solved problem, meeting minutes or an FAQ. Each project decides its own
categories; the plugin does not add `meetings` or `faq` by default.

A **template** helps with writing. A **contract** checks which information the document
must contain. An **approval** decides whether its content deserves to become part of the
knowledge. They are separate steps: meeting minutes can meet the format and still need
clarification about what was agreed.

## W-28. Define a category from its purpose

Ask the assistant:

> Create a meetings category for the minutes our team contributes. We want the date,
> participants, purpose, agreements and references. Save its template in the project
> and keep the other categories and connections.

The `knowledge-category-template` skill proposes the template and the block it would add to
`.claude/knowledge-services/taxonomy.json`. You can choose another folder or ask for changes
to the format. The assistant uses `category-template.py` to prepare a preview and then apply
it, tied to the hash of the files it observed. If something changed in between, you need a new
preview.

```mermaid
flowchart LR
    A[Purpose and contributors] --> B[Proposed category and format]
    B --> C[Preview of the files]
    C --> D[Project template]
    C --> E[Reference and contract in taxonomy.json]
```

For example:

```json
{
  "key": "meetings",
  "folder": "meetings",
  "min_evidence": "single_case",
  "inbox": "docs/meetings",
  "template": ".claude/knowledge-templates/meetings.md",
  "allowed_producers": ["human"],
  "required_metadata": ["date", "participants"],
  "required_sections": ["Purpose", "Agreements", "References"],
  "routing": {}
}
```

This is one element of `categories`, not a complete taxonomy that replaces the existing one.
Older contracts without the optional fields keep working.

| Property | What it is for |
|---|---|
| `key`, `min_evidence` | Name of the category and minimum evidence needed to approve an entry. |
| `folder` | Folder under `docs/knowledge/approved/` where entries are stored after curation. |
| `inbox` | Project folder with the original documents, separate from candidates and approved entries. |
| `template` | Markdown template in the project, outside the plugin. |
| `allowed_producers` | `human`, `agent` or both. |
| `required_metadata` | Frontmatter fields that must contain text or a list of non-empty strings. |
| `required_sections` | Headings that must have content, written without the `#` characters. |
| `routing` | Which external services the category can reach, and how. |

Paths cannot leave the project. A template can have empty frontmatter keys and sections, but
it must include `category` with the key of its category. Before an entry is proposed, its
evidence, sources and `key:value` tags are filled in. Sections are recognized by Markdown
headings from `#` to `######`; headings inside code or comments do not satisfy the contract.

The template does not run code or control the assistant. The template file and the validation
rules do different jobs: deleting the template affects future writing, but does not remove
entries that were already approved. To change an existing template through the skill, use a new
revision file and change the reference to it. The tool keeps any different files that already
exist.

Changing the contract affects new approvals. Before making it stricter, review the candidates
that are still pending.

## W-29. Check documents and propose candidates

Save the minutes in `docs/meetings/`, following the template. Then ask:

```text
/knowledge-category-check meetings
```

How the command appears depends on the runtime: Claude Code uses the plugin's namespace; Codex
has the command adapter as a skill; OpenCode keeps the short command. You can also ask in plain
language: "check the meetings category and tell me what is missing". See
[INTEROP](../INTEROP.md) for the native invocation.

The report distinguishes valid documents, format errors, origin conflicts and incomplete
inventories. It leaves the originals untouched and shows the fields or sections that need
attention. It does not activate any external service or ingestion process.

Each check reads up to 128 items from the folder, with four levels of subfolders, 256 KiB per
document and 2 MiB in total. `README.md` and names that start with a dot are ignored. If it goes
over a limit, the inventory is reported as incomplete and nothing can be proposed.

If you ask for the valid entries to be proposed, the command uses `--propose` together with the
hash of the check. The candidates are left in `docs/knowledge/candidates/pending/`, with the path
and SHA of the original source. The existing service keeps the producer and the declared origin;
`knowledge-curator` still decides on approval.

```mermaid
flowchart TD
    H[Someone saves original minutes] --> I[Configured inbox folder]
    I --> V[knowledge-category-check]
    V --> F{Contract met}
    F -- No --> E[Report for correcting the document]
    F -- Yes, and proposing was requested --> P[Pending candidate with source and SHA]
    P --> C[Review by knowledge-curator]
    C -- Approval --> K[Local approved knowledge]
    K -. Separately authorized publication .-> S[The project's external service]
```

Repeating the same proposal recognizes the identical pending candidate. A different collision is
reported without replacing it. A read limit, a file link or a modified source prevents the
proposal from being forced with the earlier preview.

## W-30. Agent FAQs and mixed categories

A `faq` category can use `allowed_producers: ["agent"]` and require `Question`, `Answer` and
`References`. Ask `documenter` or another existing producer to prepare answers from documentation
that can be checked. The agent consults the template, writes proposals and declares
`--origin agent`. You do not need to create another agent or install a provider for each
category.

For a mixed category, use `["human", "agent"]`. Each check declares the origin of its batch:
`--origin human` or `--origin agent`. The default is `human`, for documents contributed by a
person. A document that declares a different origin is flagged as a conflict; its label is not
changed to make it pass.

| Data | What it means |
|---|---|
| `allowed_producers` | Origins the category allows. |
| `content_origin` | Declared origin of the content: human or agent. |
| `proposed_by` | Producer that submitted the proposal to the service. |
| Approval | Later decision, with a reason and the candidate's SHA. |

A person can review content generated by an agent without becoming its author. These labels
describe the flow; they do not authenticate identities or prevent physical writes outside the
plugin's commands.

## Choose what reaches each tool

Existing routing is kept per category: `true` publishes in full, `false` excludes and `summary`
uses the summary. A new category has empty routing until you choose existing destinations; the
backend must also be enabled. Configuring, proposing, approving, exporting and indexing are
separate states.

The command does not run those external steps. It also does not add to the metadata sent to an
external service or change its publication receipts.

## Resolve a partial configuration

If the tool created the template but could not register the taxonomy, it returns `partial`. Keep
both observed files and get a new preview to resume. Do not delete the template to start over.
Copies of the taxonomy are saved in `.claude/knowledge-services/.category-backups/`, which has
its own ignore file.

Writing uses the curation service's cooperative lock and checks the observed files; it does not
block external editors that ignore that lock. The runnable examples are in
[example categories](../examples/memory/categories/README.md).
