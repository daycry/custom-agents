# Custom Agents demo recording script

**Running time** 60 seconds · **Language** English

Use the fictional orders fixture in [scripts/demo/fixture](../../scripts/demo/fixture). Show a clean terminal with a generic prompt. Hide account details, notifications, and local paths. Keep **Illustrative** on the opening request and **Captured output** on the six scenes reproduced from the fixture.

| Time | Show | Narration or caption |
|---|---|---|
| 00–07 | `/custom-agents:pm-cycle Add CSV export for orders` | “Start with a small request for a CSV export.” |
| 07–15 | Acceptance criteria in `spec.md` | “Agree on the header order and preserve commas and quotes in notes.” |
| 15–25 | Budget table and go verdict in `evaluation.md` | “Estimate hours, euros, and tokens so the owner can decide whether to proceed.” |
| 25–34 | Approved plan and initial task states | “Approve the plan and record the export and review as separate tasks.” |
| 34–43 | The gap and verdict in the first review | “The review calls for a round-trip check on the quoted field.” |
| 43–54 | Review follow-up, actual CSV check, and ledger lint exit status | “The CSV reader recovers the original note. The ledger check also passes.” |
| 54–60 | The initiative row from `/custom-agents:roadmap-status` | “The roadmap reads the task ledger and shows two of two tasks complete.” |

Review the recording, captions, and metadata before sharing. The CSV and helper output can be captured without starting a model or contacting a service.

## Reproduce the SVG locally

Run these commands from the repository root using Python:

```sh
python scripts/demo/capture.py
python scripts/demo/render_terminal_svg.py scripts/demo/demo-script.json -o docs/demo/demo.svg
```

The [source transcript](../../scripts/demo/demo-script.json) includes fixture excerpts, the CSV check output, the ledger lint result, and the initiative title and counts read from the dashboard's JSON.
