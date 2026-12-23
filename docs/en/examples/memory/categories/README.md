# Project category examples

**English** · [Español](../../../../examples/memory/categories/README.md)

The JSON files are synthetic configuration requests, not complete taxonomies.
They do not activate connections or contain approved knowledge. The included templates
are examples that the tool copies to the project: the files the team uses
are kept outside the plugin.

| Request | Contributions | Purpose |
|---|---|---|
| [meetings.json](../../../../examples/memory/categories/meetings.json) | Human | Minutes with date, participants and agreements. |
| [faq.json](../../../../examples/memory/categories/faq.json) | Agent | Questions and answers checked against references. |
| [mixed.json](../../../../examples/memory/categories/mixed.json) | Both | Procedures with declared review and verification. |

In PowerShell, with the real paths already located:

```powershell
$OutputEncoding = [System.Text.UTF8Encoding]::new($false)
Get-Content -LiteralPath $CategoryExample -Raw -Encoding UTF8 |
  python $CategoryTool configure --root $ProjectRoot
```

Review the output and keep the hash. To apply the same request within the
authorized assignment, add `--apply --expected-sha256 <hash>` to the previous command.
In Bash, you can pass the JSON through stdin by redirecting from the chosen
file. Do not build commands with document content.

Guides: [Español](../../../../guides/knowledge-categories.md) and
[English](../../../guides/knowledge-categories.md).
