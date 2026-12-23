# `knowledge-curator` agent documentation

**English** · [Español](../../agents/knowledge-curator.md)

The only agent that **approves, rejects or requests changes** on knowledge proposed under
`docs/knowledge/candidates/`, and the **sole owner of the judgment and the transitions** to `docs/knowledge/approved/`
(`ADR-018`, `knowledge-services` T-04). The contract verdict (minimum evidence, `fuentes` (sources),
`tags`, denylist, `estado` (state) token) **is not an impression**: a deterministic script with an
exit code gives it.

```mermaid
flowchart LR
    IN["propose service<br/>pending + SHA · no estado"] --> P2["curator decides<br/>EXACT category"]
    P2 --> GATE{"curator-gate.py<br/>--decision approve"}
    GATE -->|"judgment resolved + valid contract"| APPLY["apply service<br/>original SHA + reason + metadata"]
    APPLY --> OK["verified destination<br/>intent + receipt / recover"]
    GATE -.->|"errors"| NC["needs_changes / rejected<br/>(or ask the user<br/>if contradiction/high impact)"]
    style OK fill:#e8f5e9,stroke:#81c784
    style NC fill:#fdecea,stroke:#ef9a9a
```

---

## 1. Input and output

- **Input:** candidates under `docs/knowledge/candidates/{pending,needs_changes}/`
  (proposed by the producers through the shared service) and the index of
  `docs/knowledge/approved/` together with the relevant accepted legacy entries (contradictions/duplicates). `rejected/` is
  **terminal** (gap 49/67 of the Phase 2 two-lens review): once there, a candidate
  only accepts `--decision reject` (idempotent) — the curator does not read it again for `approve`
  or `needs_changes`, and the Phase 4-bis trigger of `/dev-cycle` does not react to
  `rejected/**` either (`commands/dev-cycle.md`).
- **Output:** decisions persisted by `agent-kits/shared/knowledge-curation.py apply` on
  candidates/approved, with intent and receipt. Curator does not move/write by hand or incidentally
  modify the legacy store; it does not export to a backend or touch the roadmap. Needs changes keeps the
  proposal/reason, without editing in place; rejected is terminal.

## 2. How it works

Simple YAML links accept block and inline lists, with or without matching
quotes around their values. They keep the same IDs and the validation of evidence
and relations. Malformed quotes are not corrected in order to accept a link.
The [local recovery contract](../../roadmap/2026-10-07-catalog-capabilities/comparisons/memory-local-recovery-contract.md)
includes its regression test and keeps inherited authority separate from approval.

It loads the project taxonomy (`.claude/knowledge-services/taxonomy.json`, or the plugin
default) with `agent-kits/shared/knowledge-schema.py` and the index of what is already approved with
`agent-kits/shared/knowledge-index.py`. It decides the **exact category** of each candidate (one
`folder` can serve several categories — e.g. `PATTERN` and `GOTCHA` share `gotchas/` in the
plugin default — so only the Curator, which knows the category it approves with, can
compare the evidence against the right `min_evidence`; delegated from **gap 3** of the two-lens
review of T-01/T-02: the index requires final id/version/category/estado and validates the form,
but it does not prove semantic judgment or human approval).

It runs `agent-kits/knowledge-curator/curator-gate.py <candidato.md> --decision approve|reject|needs_changes
[--category KEY] --root . --json` for each candidate. `approve` requires the full contract:
`evidencia` (evidence) present and with rank ≥ `min_evidence` of the exact category, non-empty `fuentes`,
`tags` in the form `clave:valor` (key:value), no terms from the denylist (`taxonomy.json` → `denylist`), and
`estado` (if declared) only with the Spanish token **`aprobado`** (approved) —never
`approved`/`pending`/`needs_changes`/`rejected`, which are folder names of the candidate
flow, not values of `estado` (delegated from **gap 34** of the two-lens review of
T-02: the same token that `knowledge-index.py` requires on `approved/`); and no collision with
`approved/` (**gap 50**: neither an already indexed `id` nor a file with the same name in the destination
folder). `reject`/`needs_changes` **run none of that** (**gap 58**): no evidence, no
`fuentes`/`tags`, no denylist, no `estado` token; they do not even require `category` to be
declared (**gap 53** — if it is missing, the decision is still given, with only a non-blocking `aviso` (warning)); an
**invalid** `category` (declared but not present in `taxonomy.json`) is still a usage error
in all three decisions. The candidate must also live under
`docs/knowledge/candidates/{pending,needs_changes,rejected}/` of the `--root` (**gap 48**,
containment by `realpath`): any other path is a usage error, not a candidate.

The gate **does not move files or detect semantic contradictions**: that is the agent's judgment. When there is
a contradiction with an entry already in `approved/` or with a relevant accepted legacy entry, or a **high-impact** candidate (it affects 2+
pieces, or rewrites a decision already made), the Curator **asks the user** before deciding —
it never resolves this alone.

## 3. Approval contract (`curator-gate.py`)

| Input | Output | Exit codes |
|---|---|---|
| candidate path + `--decision` + category (frontmatter or `--category`) + `--root` [+ `--id`] | `{decision, categoria, errores[], avisos[]}` (`--json`) or text | `0` decision allowed · `1` with blocking errors (only in `approve`) · `2` usage/invalid taxonomy/candidate does not exist/`rejected/` with a decision other than `reject` |

The `id` collision guard (gap 68 of the Phase 2 two-lens review) compares the `id`
in the frontmatter — or, if there is none, the one to be assigned via `--id <el-id>` — against the
`approved/` index; if the candidate does not declare `id` and `--id` is not passed either, the gate **does not
block** but adds an `aviso` (`avisos[]`, not `errores[]`) saying that the id collision has not been
checked. `--id` is validated before use (gaps 75/79): blank (`--id "   "`) is a **usage**
error (`exit 2`); it must have the form `[A-Za-z0-9._-]+` and start with the taxonomy's
`id_prefix.`; and if the frontmatter ALREADY has `id` and `--id` is a **different** value, it is a
blocking error (`exit 1`, `errores[]`) that names both — the gate no longer silently discards `--id`
and keeps the frontmatter one. The denylist (`denylist` in `taxonomy.json`) folds accents on
both sides of the comparison (`conversación` matches the term `conversacion` and vice versa, gap
64), accepts multi-word terms separated by space, hyphen or underscore (`chain of
thought` ≡ `chain-of-thought` ≡ `chain_of_thought`, gap 66/80) and only requires a word boundary on the
side of the term that starts/ends with a word character (`TODO:` fires even if
`limpiar` follows it without a space, gap 65) — the left boundary is also stricter than "not a letter": it only
fires after start of text, a space or sentence-opening punctuation, never after a
path/URL separator without a space (`https://x/TODO:1234` does not fire, gap 77), and the flexible separator between
words does not cross a markdown list boundary (`codigo\n- duplicado` does not fire, gap 78).

See `agent-kits/knowledge-curator/README.md` for the contract detail and
`agent-kits/knowledge-curator/test_curator_gate.py` for the covered cases.

## 4. Relationship with the rest of the chain

- **Producers propose, they never approve.** Architect/planner/implementer/debug-root-cause/qa/documenter,
  retro and bridge request `propose`; the service persists and Curator judges. Design/review/QA,
  Gold and repetition are evidence. A retro after the Gate delivers a handoff or leaves the path/ID pending.
- **`/dev-cycle` Phase 4-bis "Knowledge Gate" (T-06)** invokes the Curator on the candidates of an
  initiative **after** green QA and `documenter`, with an **honest omission** if there are no candidates.
- **Authority over the approved canonical corpus.** The Curator decides what enters `approved/`.
  External publication belongs to `knowledge-sync.py`, which gives the adapter
  only entries that are approved and authorized by `routing.<id>` in `taxonomy.json`.
  Optional capture of the journal and milestones uses `episodic-sync.py` with its own
  authorization and leaves the canonical corpus intact (E18 and E69 of `docs/agents/CONTRACTS.md`).

## 5. Guardrails

Optional category contracts require `required_metadata`,
`required_sections` with content and a declared origin compatible with
`allowed_producers`. The project
template helps with drafting; it does not replace this check or the approval.
`content_origin` and `proposed_by` are declarations, not authenticated identities.
The final correction keeps their original values even if it omits them; it cannot
change them. Workflows [W-28 to W-30](../guides/knowledge-categories.md) explain
how to prepare and review human, agent and mixed categories.

- **Proposal, judgment and persistence are separate.** Producers request `propose`; Curator
  decides and requests `apply_decision` bound to the SHA. Only the service persists/transitions.
  There is no Write/Edit fallback if the bundle is missing. The gate stays read-only.
- **The gate decides the contract, the agent decides the judgment.** It never approves with `errores != []`.
- **No export and no roadmap.** Outside `docs/knowledge/**`, it touches nothing.

## Common technical context

Apply `agent-kits/shared/capability-check.md` with your role and the package/areas of
the task. The selection shares criteria and scenarios from the ledger; consult
only the relevant maps/references. Stack-practices consolidates PHP/CodeIgniter,
Python and React. The role's methods, artifacts and gates keep their owner.
Without an available selector or guide, warn about the limit and continue with the task
contract; do not confuse selection with execution, tools or permissions.

## Shared persistence (Block 23; acceptance pending)

All service operations return `(resultado, código)` (result, code) with `status`, `errores`,
`avisos` and verified relative paths: 0 confirmed operation; 1 rejected contract;
2 unverifiable usage/dependency/IO. The CLI offers JSON output and `--root <proyecto>`.

- `propose(root, filename, text, producer=...)`: Markdown through stdin in the CLI `propose
  --filename <nombre.md> --producer <rol>`; it redacts before creating the pending entry without a state,
  does not overwrite existing names and returns the SHA of the final bytes.
- `apply_decision(root, candidate, decision, expected_sha256=..., metadata=None,
  replacement_text=None, reason=..., decider="knowledge-curator")`: CLI `apply <ruta-relativa> --decision
  <decisión> --expected-sha256 <sha> --reason <motivo> [--metadata-json <objeto>] [--replacement-stdin]`.
  SHA and reason are mandatory; approve requires a valid/prefixed id, exact category, initial
  version 1, and final evidence/sources/tags and approved state. Index/collision errors block.
- `inspect_reference(root, candidate, expected_sha256, *, operation_id=None)`:
  read-only observation used by `/work-resume` for explicit associations
  in the ledger. It does not decide or persist; it does not clean staging or recover. A complete receipt
  does not certify QA or current approved bodies. It does not add a CLI subcommand.
- `recover(root, operation_id, decider="knowledge-curator")`: CLI `recover <operation-id>`.
  Recovers an existing intent without a new judgment or approval of changed content; a modified
  source is not deleted and a failure stays visibly pending.

- `recertify(root, id)`: CLI `recertify <id>`. For an entry already in `approved/` **without a receipt** (older
  than the receipts) it proposes a candidate in `pending/` with the same id, name, body and frontmatter (except
  `estado`, which is removed, and `recertifica_sha256: <hash de la entrada>`, which is added). It keeps the
  entry's `content_origin` and `proposed_by`; if the entry does not declare them, it does not attribute them. The curator
  judges it through the normal route: `curator-gate.py` gives no id or name collision and `apply approve` does not write
  `approved/`: it checks that the entry still has those bytes, that id, body and certifiable frontmatter
  (`fuentes`, `tags`, `category`, evidence, origin…) match and that it passes the approval rules, removes the
  candidate and leaves the receipt. It does not accept metadata or `--replacement-stdin`.
  - **Who decides.** The checks live in the gate and in `apply`, not in `recertify`: a candidate written
    by hand with `recertifica_sha256` goes through the same gates. `already_certified` (the entry already has a receipt:
    there is no second receipt) and `changed_after_certification` (the entry was edited outside the service after its
    receipt) block in all three places.
  - **Security decision.** An entry edited by hand after its receipt **is not recertified**, not even with
    a signal for the curator: approving its receipt would launder it, and the diff would be seen by someone who already trusts the
    service. The right route is to revert the edit or propose the content as a new entry through `propose`.
    A change of certifiable metadata in a recertification also goes through the normal proposal.
  - **Line endings and BOM.** The hash of a recertification (`recertifica_sha256` and the `target_sha256` of its
    receipt) ignores CRLF versus LF and the BOM, so that a receipt survives `autocrlf`. Earlier
    receipts store the hash of the raw bytes and are still valid: both forms are accepted. The Kairos
    adapter compares with the same normalized fingerprint.
  - Other rejections: `not_found` (id does not exist) and `recertify_body_changed` (redaction would change the body).
    Without this operation there is no other way to give a receipt to an old entry.

Only `approve` accepts `replacement_text` (CLI `--replacement-stdin`): a final correction,
redacted and validated, that keeps the original and both hashes in the intent. It does not edit
approved or change candidates in place for needs_changes/reject.

The immutable intent binds original/final bytes and policy/taxonomy. The destination is published
without overwriting, it is verified, and only then is the exact source removed and the final
receipt recorded. Approved can be visible before the receipt; there is no multi-file atomicity.
Curator returns the original candidate/SHA, operation-id and receipt to the owner of the
ledger according to `knowledge-write.md`; only that owner records the association for
resuming work. This does not extend Curator's permission over the roadmap.
The lock is cooperative and does not exclude external editors; a declared decider does not authenticate the actor
or guarantee a sandbox. The legacy store keeps bytes/states/authority without migration/reapproval.
Date/score/ranking do not resolve a contradiction; the Constitution prevails and conflict/high impact
require a traceable human resolution. Without the service, it reports the item as pending. Native and implementation
acceptance are pending. [Contract](../../roadmap/2026-10-07-catalog-capabilities/comparisons/memory-curation-contract.md).

## Context and reads

Apply the [shared discipline](../../../agent-kits/shared/read-discipline.md):
reuse current navigation, consult relevant sources and keep all the
role's criteria and gates. Receipts do not replace analysis, approval or tests.
[Measurement and examples](../TOKEN-EFFICIENCY.md).
