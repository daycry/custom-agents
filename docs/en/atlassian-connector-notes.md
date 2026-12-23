# Atlassian connector (Rovo MCP): verified facts

**English** · [Español](../atlassian-connector-notes.md)

The **single** reference for the connector behaviors that the skills (`confluence-publish`
and its pull mode, `jira-sync`, `roadmap-dashboard`/live) rely on. Verified against a real
instance (2026-07). If the connector changes, update it HERE and check the skills that cite it.

## General
- Tool names carry the prefix `mcp__<uuid>__…`; the uuid varies by installation. Resolve the names at runtime and do not persist them in templates (pass the JSON configuration to the `agent-kits/shared/render-artifact.py` helper; do not replace markers in HTML).
- `cloudId` comes from `getAccessibleAtlassianResources` (the site hostname is also accepted).

## Jira
- **`searchJiraIssuesUsingJql`**: REQUIRES `searchResultMode: "issues"`. It rejects JQL **without a restriction** ("unbounded queries") → always limit the query (`project = "KEY"`, `labels = "..."`, `key = X`). The issues come in **`issues.nodes`** (sometimes `issues[]`); parse tolerantly. Each issue includes `fields.issuetype.hierarchyLevel` and `fields.project`.
- **`getVisibleJiraProjects`**: use `searchString` + `maxResults`; it returns `{ values: [...] }`. There can be >1000 projects: never list without a filter.
- **Type hierarchy** (by `hierarchyLevel`, NOT by name — names vary by instance/language): 2=Initiative, 1=Epic, 0=Task/Story, −1=Subtask (`subtask:true`). A level 0 issue **cannot** be the parent of another level 0 issue → its children are subtasks.
- **`createJiraIssue`**: `projectKey`, `issueTypeName` and `summary` are required; `parent` places the issue under another one (required for subtasks); labels/priority/custom fields go through `additional_fields`. Check the required fields with `getJiraIssueTypeMetaWithFields(requiredFieldsOnly:true)` before creating. It accepts `contentFormat: "markdown"` in the description (including a `- [ ]` checklist) and preserves it; `editJiraIssue(fields.description, markdown)` that marks `- [x]` rewrites the full description, without loss.
- **Default assignment:** if the project has a "default assignee" enabled, a `createJiraIssue` without an explicit `assignee` can be auto-assigned to another team member (with a notification) — always set `assignee` explicitly when creating (your own accountId through `atlassianUserInfo`, or unassigned) instead of relying on the project default.
- Worklogs: `addWorklogToJiraIssue` — several entries on the same issue **coexist** (they do not overwrite each other): `timespent` accumulates the sum in seconds and `timetracking.timeSpent` shows it in a readable format. Comments: `addCommentToJiraIssue` accepts markdown (including tables and blockquotes) and it reads back unchanged; inside a table cell, escape `|` as `\|` or it breaks the row. Transitions: discover them with `getTransitionsForJiraIssue` and resolve the closing one by `to.statusCategory.key == "done"` — **never** by the name of the transition or of the target state (they vary by workflow/language, e.g. a "Done" transition to a localized "HECHO" state), nor by a fixed id.

## Confluence
- **`createConfluencePage`** accepts `contentFormat: "markdown"` (including tables) and renders it natively; `spaceId` is numeric or a key; `parentId` must be a **page**. Without `parentId` → root of the space.
- **Page deletion does not exist** through the connector: mark the page as obsolete + delete it manually.
- The YAML frontmatter of .md files **does not survive** the round trip **faithfully** → the pull mode of `confluence-publish` preserves the local frontmatter and replaces only the body.
- Tree: `getConfluencePageDescendants` (by levels, `depth`/`limit`); spaces: `getConfluenceSpaces` (includes `homepageId`).

## Artifacts (Cowork)
- `window.cowork.callMcpTool(name, args)` returns `{content, structuredContent, isError}`; read `structuredContent ?? JSON.parse(content[0].text)`.
- Only Cowork/desktop has an artifact host; in CLI/VS Code the skills use their conversational mode.

Local artifact serialization updated on 2026-11-06; this is not a new test against the Atlassian service.
