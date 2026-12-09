# Custom Agents demo recording script

**Running time** 60 seconds · **Language** English

Use the fictional orders fixture in [scripts/demo/fixture](../../scripts/demo/fixture). Show a clean terminal with a generic prompt. Hide account details, notifications, and local paths. Keep the **Illustrative** label on the model-driven scenes and **Captured output** visible on the scenes reproduced from the fixture.

| Time | Show | Narration or caption |
|---|---|---|
| 00–10 | `/custom-agents:pm-cycle` and the order note with a comma and quotes | “Start with a small request. We want an orders export with a fixed header order that preserves commas and quotes in a field.” |
| 10–20 | The illustrative estimate and the owner's go decision | “The evaluation describes the effort and budget. The project owner decides whether to proceed.” |
| 20–30 | `/custom-agents:dev-cycle` and the approved plan | “The plan records what to implement and how to verify it. Each task carries its check.” |
| 30–41 | Run `python check_csv.py` from the fixture and show the actual CSV output | “Here’s a round-trip check. The field still contains the original comma and quotes.” |
| 41–48 | Show the fixture's `tasks.md` and the captured ledger lint result | “The ledger records the passing implementation check and keeps the separate review task open.” |
| 48–53 | Illustrative invocation of `/custom-agents:roadmap-status` | “Check where the change stands before moving on.” |
| 53–60 | Captured progress report and the repository quickstart | “The progress report reads the state from the task ledger. Try it on a small change in your own project.” |

Review the recording, captions, and metadata before sharing. The CSV and helper output can be captured without starting a model or contacting a service.

## Reproduce the SVG locally

Run these commands from the repository root using Python:

```sh
python scripts/demo/capture.py
python scripts/demo/render_terminal_svg.py scripts/demo/demo-script.json -o docs/demo/demo.svg
```

The [source transcript](../../scripts/demo/demo-script.json) includes the captured output and marks the illustrative scenes.
