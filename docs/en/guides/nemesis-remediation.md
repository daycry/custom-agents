# Security remediation: views, PDF, CI and optional tools

**English** · [Español](../../guides/nemesis-remediation.md)

This guide explains the changes from the Nemesis review of November 6, 2026. The confirmed fix prevents Jira or Confluence data from being interpreted as executable HTML. The other three measures strengthen PDF conversion, the GitHub workflows and the optional installation of audit tools.

## How Jira and Confluence data is shown

Names, titles and errors are inserted as text. A title that contains HTML tags is shown literally; it does not create elements or run events. The selection keeps the original identifier of the issue or page.

The views remain optional. The corresponding skill uses the connector authorized by the project; this change adds no MCP server or credentials. To create a view, prepare a local JSON file and use the bundle's renderer:

```bash
python3 agent-kits/shared/render-artifact.py --template jira-live --config config.json > view.html
```

Example `config.json`:

```json
{"SERVER_SEARCH":"connector-name","CLOUD_ID":"site-id","LABEL":"example-initiative","TITULO":"Team plan"}
```

The other `--template` values are `jira-picker` and `confluence-tree`; their fields are in the skills' references. Do not replace markers by concatenating text. The renderer validates the fields, limits the size and serializes the configuration so that it cannot close the script block. If the helper is missing, use the conversational flow.

```mermaid
flowchart LR
    A[JSON configuration] --> B[Validated renderer]
    B --> C[HTML view]
    D[Authorized connector] --> E[External data]
    E --> F[Text nodes]
    F --> C
    C --> G[Selection by identifier]
```

## How to convert documents to PDF

The script keeps Chromium's sandbox, disables JavaScript and blocks network resources by default. Writing is still atomic: the destination PDF is replaced only after the new output has been generated.

Copy every `.mjs` file in `skills/to-pdf/scripts/`, its `package.json` and `skills/to-pdf/assets/theme.css` to a tools folder outside the project. Install the dependencies there, following the skill. Copying only `to-pdf.mjs` is not enough: it uses two helper modules.

```bash
node to-pdf.mjs document.md --out document.pdf
```

For trusted documents that need remote images or fonts, authorize each specific HTTPS origin. Repeat the option if there are several:

```bash
node to-pdf.mjs document.html --allow-origin https://assets.example.org
```

This option rejects credentials, paths, parameters and schemes other than HTTPS. All other origins and local files stay blocked. Blocked resources produce a warning; review the PDF if images are missing. Working without network access also affects local images in the Markdown: embed them as data or use an authorized HTTPS origin.

`--allow-js` explicitly enables JavaScript for trusted documents. `--unsafe-no-sandbox` lets Chromium run without its sandbox only when the environment requires it; it prints a warning and is never enabled automatically after a failure. Avoid this exception in normal use. The resource policy is a defense in the renderer, not network isolation from the operating system or a service for processing hostile HTML. Do not enable JavaScript for unknown documents.

## What changes in GitHub Actions

External actions are pinned to complete commits. Updating them requires reviewing the new commit and its inputs; mutable tags are not resolved during the run.

| Workflow | Permissions and secrets |
|---|---|
| CI | `contents: read`; checkout without persisting credentials. |
| Optional headless | The Anthropic key is only in the two steps that call the model. The gate before them knows only whether it exists. Claude CLI is pinned to `2.1.311`. |
| Release, build | Read-only. Prepares the files to be published. |
| Release, GitHub publication | A separate job downloads those files and publishes them with `contents: write`; it does not run project scripts. |
| Release, provenance and npm | One job attests the origin of the npm package. Another prepares it with a repository script and is the only one that receives `NPM_TOKEN`; without that secret, it skips the step with a warning. Neither can write to the repository. |

Each workflow has an identical `*.yml.MANUAL-COPY` in the root. Do not change just one copy. The tests check parity and permission limits. Static validation of the release workflow is not the same as publishing a release; validation of headless is not the same as spending model calls.

## How to install Nemesis's optional tools

They are not installed when the plugin loads. The agent asks for authorization before running the installer.

Requirements: Python 3.10 or later; Bash for the wrapper and the script-tool launchers. Native binaries can be installed directly with Python. testssl needs Bash and OpenSSL; nikto needs Perl; wafw00f needs a working pip in the chosen Python. The tools may need other resources when they are used, for example vulnerability databases or templates: those downloads are outside the installer's verification.

First, consult the catalog without installing anything or accessing the network:

```bash
python3 agent-kits/nemesis/tools/install-tools.py --list
```

After authorizing it, install only the tools you need:

```bash
bash agent-kits/nemesis/tools/install-tools.sh --only gitleaks,hadolint
```

`SECURITY_TOOLS_DIR` lets you choose a folder outside any Git repository. If it is not set, `~/.claude/security-tools` is used. Paths redirected by links are not accepted, nor is a final folder that other users can write to on POSIX. The lock coordinates runs of this installer; it is not a barrier against another malicious process in the same account.

```mermaid
flowchart TD
    A[Installation authorized] --> B[Plugin catalog]
    B --> C[Pinned version and platform]
    C --> D[Bounded HTTPS download]
    D --> E{SHA-256 matches}
    E -->|No| X[Reject without publishing the tool]
    E -->|Yes| F[Validate files and prepare own folder]
    F --> G[Publish binary or launcher]
    G --> H[Save ownership and integrity receipt]
```

### What it means for a tool to be verified

`tools-lock.json` pins versions, revisions, URLs and SHA-256 hashes. The binaries use assets from specific releases. testssl, sqlmap and nikto use archives of the pinned commit; HEAD is not cloned and `git pull` is not run. testssl comes from its current official repository, `testssl/testssl.sh`.

wafw00f uses a private directory per installation, with its dependencies pinned in `wafw00f-requirements.txt`. pip runs in isolation, accepts only wheels with a hash, and neither resolves new dependencies nor modifies global packages. The launcher loads that directory with the chosen Python and avoids creating bytecode. This folder is a private package destination, not a virtual environment independent of the interpreter.

The hashes are reviewed anchors inside the plugin. They detect changes from those bytes; they do not certify that the upstream software is benign. A new version requires review by the maintainer. If the compression of an upstream archive changes, the installer rejects the hash even if the intended code is the same; there is no unverified fallback.

The installer rejects escaping paths, links, special files, ambiguous names and archives that exceed the limits. It does not run the downloaded binaries to ask for their version. A platform without a pinned asset is skipped with an error, and a binary for another architecture is not used. The process continues with the remaining tools and ends with a nonzero code if there were failures.

### Earlier installations and failures

An earlier file without a new receipt is considered foreign. It is kept, even with `--force`. A managed tool whose binary or script tree has changed is also kept, and its automatic replacement is refused. `--force` only reinstalls a managed tool that is still intact. The agent's availability check may find earlier tools in PATH; their presence does not establish this integrity contract.

To migrate, keep your old folder and choose a new, empty `SECURITY_TOOLS_DIR`. Verify the result before changing PATH. The old installation is neither deleted nor adopted automatically.

If preparation is interrupted, version directories without a launcher may remain in `vendor/`; the installer neither runs them nor removes them automatically. If writing the receipt fails after a file has been published, the next run rejects it as unknown or modified. Inspect the state or use a new folder; do not force adoption by editing the receipt. Earlier versions are kept for review; there is no automatic cleanup.

## What has been checked and the limits of the evidence

The tests use synthetic Jira/Confluence metadata and tools. The DOM tests run in Edge/Chromium with their own temporary profile; they do not prove the permissions of the Cowork host. The installer tests contact no targets, install no real tools and do not replace an audit of the upstream projects. The real PDF conversion test is documented separately in the ledger.

The status, the fresh-context review and the CI results are in [the remediation ledger](../../roadmap/2026-11-06-nemesis-remediation/tasks.md) (in Spanish). A security review does not guarantee the absence of malware, and this one does not establish why npm rejected a publication.

## Sources and pin maintenance

Consulted on November 6, 2026: [GitHub Actions security](https://docs.github.com/en/actions/reference/security/secure-use), [Puppeteer request interception](https://pptr.dev/guides/request-interception/), [Page API](https://pptr.dev/api/puppeteer.page), [official testssl](https://github.com/testssl/testssl.sh/releases). Each tool keeps its source URL in `tools-lock.json`; the wheels include PyPI metadata and URLs. To renew a pin, verify the release/commit, the asset for each platform and its digest; update the lock, run the regression tests and submit the diff for review.
