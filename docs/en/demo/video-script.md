# Custom Agents demo recording script

**English** · [Español](../../demo/video-script.md)

**Running time** 60 seconds · **Language** English

Use the fictional orders fixture in [scripts/demo/fixture](../../../scripts/demo/fixture). Show a clean terminal with a generic prompt. Hide account details, notifications, and local paths. Keep **Illustrative** on the opening request and **Captured output** on the six scenes reproduced from the fixture.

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

The [source transcript](../../../scripts/demo/demo-script.json) includes fixture excerpts, the CSV check output, and the initiative title and counts read from the dashboard's JSON. The capture script and VHS tape add `ledger-lint exit status: 0` after a successful run. The linter writes its own summary in Spanish, which the scene omits.

## Regenerate the video

Run from the repository root with Python, Bash, VHS, ttyd, and FFmpeg available. On Windows, use Bash from Git for Windows and install the recording tools with WinGet.

```powershell
winget install --id charmbracelet.vhs -e
winget install --id tsl0922.ttyd -e
winget install --id Gyan.FFmpeg.Essentials -e
```

On macOS or Linux, use `brew install vhs` or install VHS, ttyd, and FFmpeg from your distribution's packages. VHS uses Chrome or Chromium to render the terminal. If the recording tools are outside `PATH`, set `DEMO_TOOLS_PATH` to their directories, separated by `;` on Windows or `:` on macOS and Linux. [VHS installation instructions](https://github.com/charmbracelet/vhs#installation)

```sh
python scripts/demo/record.py
```

The recorder runs [the tape](../../demo/demo.tape) in a temporary copy of the fixture and saves `custom-agents-demo.mp4` and `custom-agents-demo.gif` under `dist/demo/`. VHS keeps access to the caller's profile for its browser and launches Bash without startup files. While the recording is hidden, the tape assigns the shell a temporary home and sets a generic prompt. Git ignores `dist/demo/`. The recorder checks that both files exist, that the GIF is nonempty, and that the MP4 is larger than 100 KB and smaller than 20 MB before publishing the files locally.
