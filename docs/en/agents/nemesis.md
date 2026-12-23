# `nemesis` system documentation

**English** · [Español](../../agents/nemesis.md)

End-to-end cybersecurity audit for Claude Code: static code analysis (SAST) + local active pentest (DAST), with persistent memory between audits and a visual report for each run. It is designed to audit **your own local environments**, never third-party systems.

---

## 1. Overview

The system has three components that work in layers:

| Layer | What it is | Location |
|------|--------|-----------|
| **Agent `nemesis`** | Orchestrator. It supervises the complete flow, talks with the user, maintains the memory and delivers the report. | `agents/nemesis.md` |
| **Skill `cybersecurity`** | SAST engine. Static analysis of the code in 8 dimensions with specialist agents in parallel. | `skills/cybersecurity/` |
| **Toolkit `nemesis`** | DAST engine + report generation. Scripts for local active pentest and HTML rendering. | `agent-kits/nemesis/tools/` and `agent-kits/nemesis/report/` |

The central idea: `nemesis` is the conductor. It calls the skill to read the code, launches the toolkit against the running application, merges both results into a single `findings.json` and turns it into a navigable `index.html` report. Everything is recorded so that the next run can compare trends.

---

## 2. The `nemesis` agent (orchestrator)

**Role.** It acts as an external auditor that combines SAST and DAST, keeps memory between audits and delivers a visual report with a fixed format.

**Personality.** In the chat it adopts the tone of a provocative, direct pentester (it needles you so that you fix things), but with strict limits: the jab is always aimed at the code and never at the person, it uses correct Spanish without emojis, and real evidence backs each claim. That tone lives only in the conversation; `findings.json` and the HTML report stay professional and sober.

**Tools it uses:** Read, Grep, Glob, Bash, Write, Edit, WebFetch, Agent.

### Invariant rules (non-negotiable)

The authorization guardrail is the pillar of the system. The active component (DAST) only fires against local or private hosts: `localhost`, `127.0.0.1`, `::1`, `*.test`, `*.local`, `*.internal`, and private ranges (`10.x`, `172.16-31.x`, `192.168.x`, `169.254.x`, `host.docker.internal`). Any external target is rejected at script level through `lib-guardrail.sh` (see [Which targets are accepted](#which-targets-are-accepted)). Active SQLi exploitation with `sqlmap` requires the user's explicit opt-in on a specific parameter. All evidence that contains secrets is redacted (`first4****last4`). In addition, the agent never installs tools silently and never modifies the code of the audited project: it writes artifacts in `docs/security-scan/`, with the single exception of adding its exact exclusion to the root `.gitignore`.

---

## 3. Persistent memory — `docs/security-scan/`

Inside the `docs/` folder of the audited project, `nemesis` creates and maintains this structure (`docs/security-scan/` goes in the project's `.gitignore` because the findings are sensitive; the rest of `docs/` is versioned):

```
docs/security-scan/
├── .gitignore          # ignores binaries and sensitive data (raw/)
├── config.md           # target local URL, default scope, authorization record
├── STATE.md            # current posture: last scan, score, open findings, next steps
├── MEMORY.md           # historical index of scans (date · score · grade · summary · link)
└── YYYY-MM-DD_HHMM/    # one folder per run
    ├── index.html          # visual report (fixed format)
    ├── findings.json       # normalized data
    ├── active-scan.json    # own DAST output
    ├── static-audit.md     # SAST output
    └── raw/                # raw dumps from the external tools
```

Each session opens by reading `STATE.md` + `MEMORY.md` (or runs onboarding if it is the first time) and closes by updating both. This lets the report show the **trend** in each run: what was fixed, what is still open and what came back.

---

## 4. Audit flow (7 phases)

1. **Reception/opening** — reads the existing memory; sets target and scope from `config.md` or the prompt.
2. **SAST (code)** — runs the skill `cybersecurity` on the project → `static-audit.md`.
3. **DAST (live target)** — only if there is a local target and the scope includes it. Runs `active-scan.sh` (own harness, curl only) and `run-external.sh` (nuclei, httpx, testssl, nikto, wafw00f). SQLi only with opt-in.
4. **Normalization** — merges SAST + DAST into a single `findings.json`, deduplicates cross-source findings, computes counts, scores per area, weighted global score, grade A–F and trend vs. the previous scan.
5. **Report** — generates the HTML with `build-report.php` (or a node/python fallback) by injecting the JSON into `template.html`.
6. **Delivery** — summarizes score/grade, counts by severity, top findings and the path of `index.html`.
7. **Closeout** — updates `STATE.md` + `MEMORY.md`.

**Grade scale:** A ≥ 90, B ≥ 75, C ≥ 50, D ≥ 25, F < 25.

### Toolkit check (before DAST)

Before any DAST, the agent runs `check-tools.sh` to see which tools are installed. If any is missing, it **stops and asks for permission**, and shows the exact list and what each tool is for; it only installs (through `install-tools.sh`, in `~/.claude/security-tools/`, outside the repo) if the user accepts. If the user declines, it continues with what is available: the own harness works with curl alone, and the report declares which areas were left with partial coverage.

---

## 5. The skill `cybersecurity` (SAST engine)

Static analysis of the code in **8 dimensions**. It launches specialist agents in parallel with weighted scoring (0–100):

1. Vulnerability detection (OWASP Top 10:2021, CWE Top 25:2024)
2. Scan for hardcoded secrets / credentials
3. Dependency and supply chain analysis
4. Infrastructure as code (IaC) security
5. Threat intelligence (malware/backdoor/C2, MITRE ATT&CK mapping)
6. Authorization and access control verification
7. Audit of AI-generated code
8. Compliance mapping (PCI, HIPAA, SOC2, GDPR)

The internal flow is: **GATHER** (detects stack, entry points and trust boundaries) → **ANALYZE** (8 specialists in a single parallel message; **in series** when nemesis cannot dispatch subagents —launched from `/dev-cycle`, which does not nest, or without the `Agent` tool—: it goes through them one by one itself and declares it in the report) → **RECOMMEND** (aggregates scores, chains attack paths, maps compliance) → **EXECUTE** (structured report with prioritized remediation). It includes framework-aware false positive suppression and STRIDE threat modeling.

The skill relies on a broad reference library in `skills/cybersecurity/references/`: patterns per language (Python, JS/TS, Java, Go, Rust, Ruby, PHP, C/C++, C#, Swift/Kotlin, Shell), IaC patterns (Terraform, Docker, Kubernetes, GitHub Actions), vulnerability taxonomy, compliance matrix, threat intelligence, scoring rubric and false positive suppression rules.

---

## 6. The `nemesis` toolkit (`agent-kits/nemesis/`)

### `tools/` — DAST engine

| File | Function |
|---------|---------|
| `check-tools.sh` | Checks which tools are installed (exit code = number missing). |
| `install-tools.sh` | Python 3.10+ wrapper; it only installs authorized names from a catalog with hashes. |
| `pick_asset.py` | Asset maintenance utility; the installer uses the reviewed lock exclusively. |
| `lib-guardrail.sh` | Authorization gate: it only allows local/private hosts. |
| `active-scan.sh` | Own DAST harness, no dependencies (curl only). |
| `run-external.sh` | Guardrailed wrappers for nuclei, httpx, testssl, nikto, wafw00f, sqlmap (DAST). |
| `run-static.sh` | Static scanners **without guardrail** (there is no host): `trivy fs` (deps) + `hadolint` (iac). |
| `catalog.md` | Declarative catalog of the library of installable tools. |

#### Which targets are accepted

`lib-guardrail.sh` decides with an allowlist: it rejects with exit code 3 whatever it does not recognize.

| | Accepted | Rejected |
|---|---|---|
| Form | `http(s)://host[:port][/path][?query]`, or a bare `host[:port]` (it becomes `http://`, or `https://` with port 443) | Any other scheme, credentials (`user@host`), paths without a scheme, ranges (`10.0.0.0/8`), any comma (also in the query), spaces, control characters, quotes, backslash, `$`, backtick, braces or non-ASCII characters |
| Address | IPv4 with four decimal octets in 127/8, 10/8, 172.16/12, 192.168/16 or 169.254/16; `0.0.0.0` (this machine); `::1`, with or without brackets | Any other, `169.254.169.254` (cloud metadata), and the short, octal, hexadecimal or integer forms |
| Name | `localhost`, `host.docker.internal` and well-formed names in `.test`, `.local`, `.localhost` or `.internal`, with underscores allowed (`mi_app.test`) | Any other, and the metadata names `metadata.google.internal` and `instance-data.ec2.internal` |

**Characters you must encode.** A local URL that worked before is rejected if its path or query has one of those characters. Write it encoded: `ids=1,2` becomes `ids=1%2C2`, `{id}` becomes `%7Bid%7D` and `?$filter=` becomes `?%24filter=`. The rejection message names the character and its code.

The tools receive the URL rebuilt from what was checked, as a single argument.

**Redirects.** `active-scan.sh`, `httpx` and `testssl` do not follow them. `wafw00f`, `nuclei` and `sqlmap` get the option that disables them, and `nikto` keeps the connection to the target. Environment and system proxies are ignored.

**Limits.** DNS is not resolved: a local name that points to a public address passes. A `nuclei` template can have its own host written in it. `nikto` can send the target, as a parameter, a public URL for a remote inclusion test. `nuclei` asks its provider whether there are new versions. Your own `httpx` or `nuclei` configuration in the user folder can change their options.

**Tool library** (all open source, defensive use):

- **Release binaries** (per OS/arch): `nuclei` (templates), `httpx` (fingerprint), `ffuf` (content), `gitleaks` (secrets), `trivy` (dependency SCA → `deps`), `hadolint` (Dockerfile lint → `iac`).
- **Script tools** (archive of the pinned commit, SHA-256 and runtime): `testssl.sh` (TLS), `sqlmap` (SQLi, opt-in), `nikto` (server).
- **Python wheels with hashes**, in a private destination: `wafw00f` (WAF detection).

`trivy` and `hadolint` are **static** (they scan the project tree): they run in the SAST phase through `run-static.sh`, not against a host, and their findings are merged into the existing areas `deps` and `iac` (no schema or report changes). `trivy` downloads its CVE database on first use.

The binaries live in `~/.claude/security-tools/`, outside the repo and gitignored. The catalog is `tools-lock.json`; versions, migration and maintenance are in [the remediation guide](../guides/nemesis-remediation.md). `--force` does not overwrite files that are foreign or modified.

### `report/` — report generation

- `schema.md` — the data contract of `findings.json` (see below).
- `template.html` — visual report template, fixed format.
- `build-report.php` — merges `findings.json` + template → `index.html`.

---

## 7. Data contract — `findings.json`

Each scan produces a single `findings.json` with this shape (summarized):

- **`meta`** — project, target_url, scan_id, date, scope (`full`/`quick`/`diff`/`dast`), authorization, tools used, `overall_score` (0–100), `grade` (A–F) and a one-sentence `verdict`.
- **`counts`** — count by severity: critical, high, medium, low, info.
- **`areas[]`** — score per area (vuln, authz, secrets, deps, dast…) with its weight and summary.
- **`findings[]`** — each finding with id, title, severity, confidence, area, CWE, OWASP, source (sast/dast), location and four didactic fields: **what it is, why it matters, how it is exploited and how it is fixed**, plus redacted evidence.
- **`trend`** (optional) — comparison with the previous scan: new, fixed and recurring ids.

Contract rules: severities and areas always in lowercase, evidence always redacted, and the report tolerates missing fields (trend, target_url, evidence).

---

## 8. How to invoke it

Inside the project to audit, in Claude Code:

- `usa el agente nemesis` ("use the nemesis agent")
- `nemesis, audita este proyecto` ("nemesis, audit this project")
- `activa nemesis contra https://miapp.test` ("activate nemesis against https://miapp.test")

The first time it does a quick onboarding: it confirms the local URL and the authorization, and checks the toolkit (it asks for permission before it installs anything). The reports stay in `docs/security-scan/<fecha>/index.html` (`<fecha>` = date) of the audited project, and that folder goes in `.gitignore` because the findings are sensitive.

**Requirements per machine:** git, curl and python or php. The installer resolves the rest.
## Common technical context

Apply `agent-kits/shared/capability-check.md` with your role and the package/areas of
the task. The selection shares the ledger's criteria and scenarios; read
only the relevant maps/references. Stack-practices consolidates PHP/CodeIgniter,
Python and React. The role's methods, artifacts and gates keep their owner.
If no selector or guide is available, warn about the limit and continue with the
task contract; do not confuse selection with execution, tools or permissions.

## Context and reads

Apply the [shared discipline](../../../agent-kits/shared/read-discipline.md):
reuse current navigation, read relevant sources and keep all the
criteria and gates of the role. Receipts do not replace analysis, approval or tests.
[Measurement and examples](../TOKEN-EFFICIENCY.md).

### Write limits and remediation

Nemesis writes its artifacts in `docs/security-scan/**`. It may add only the line `docs/security-scan/` to the root `.gitignore`, and it preserves the existing rules. If a remediation spec has to be created, it hands off to `analyst` with sanitized information; it does not create the spec and does not copy sensitive evidence to the roadmap.
