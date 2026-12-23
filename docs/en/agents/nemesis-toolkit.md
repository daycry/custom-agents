# nemesis — cybersecurity audit system

**English** · [Español](../../agents/nemesis-toolkit.md)

It orchestrates **SAST** (skill `cybersecurity`) + **DAST/local active pentest** with **persistent memory** and a
**visual report** (`index.html`) for each audit. It is designed to audit **your own local environments**.

## Pieces
```
.claude/agents/nemesis.md      # the orchestrator agent (supervisor + onboarding + memory)
.claude/agent-kits/nemesis/
├── tools/
│   ├── check-tools.sh      # checks which tools are present (the agent asks for permission before installing)
│   ├── install-tools.sh    # wrapper of the Python installer with hashes
│   ├── install-tools.py    # ownership, integrity, extraction and publication
│   ├── tools-lock.json     # reviewed versions/commits/assets/SHA-256
│   ├── wafw00f-requirements.txt # pinned wheels, always LF
│   ├── pick_asset.py       # maintenance utility, not used to select at install time
│   ├── lib-guardrail.sh    # authorization gate: local/private hosts only
│   ├── active-scan.sh      # own DAST harness (curl only, no dependencies)
│   ├── run-external.sh     # wrappers for nuclei/httpx/testssl/nikto/wafw00f/sqlmap (guardrailed)
│   ├── catalog.md          # the library of installable tools
│   └── .gitignore          # never versions bin/ vendor/ or downloads
└── report/
    ├── template.html       # visual/didactic report (FIXED format)
    ├── build-report.php    # findings.json + template -> index.html
    └── schema.md           # findings.json data contract
```
Tool binaries → `~/.claude/security-tools/` (outside the repo). Memory and reports → `docs/security-scan/` inside `docs/` of the audited project (that subpath is gitignored).

## Usage
1. Activate the agent: *"usa el agente nemesis"* ("use the nemesis agent") or *"audita la seguridad de este proyecto"* ("audit the security of this project").
2. First time: onboarding (confirms the local URL + authorization). Installs the toolkit if it is missing.
3. Run the audit (SAST + DAST). It generates `docs/security-scan/<fecha>/index.html` (`<fecha>` = date).
4. Open the report. In later scans you will see the **trend** (new/fixed/recurring).

Install the toolkit manually:
```bash
bash .claude/agent-kits/nemesis/tools/install-tools.sh --only gitleaks,hadolint
```

## Security / authorization
DAST **only** targets local/private hosts (`lib-guardrail.sh`); it rejects any external target.
`sqlmap` (active exploitation) requires explicit opt-in. Evidence that contains secrets is redacted.
It is not meant for attacking third-party systems.

Requires Python 3.10+. The installation does not adopt or overwrite old tools that have no receipt, and it rejects local modifications even with `--force`. Read [the remediation guide](../guides/nemesis-remediation.md) before you migrate or update pins.
