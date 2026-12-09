# Run through scripts/demo/record.py from the sample fixture.
Set Shell bash
Set Width 1280
Set Height 720
Set FontSize 24
# Keep the capture rate within reach so VHS preserves the scene timings.
Set Framerate 16
Set Theme "TokyoNight"
Set Padding 44
Set TypingSpeed 1ms

Hide
Wait+Line /(\$|^>) *$/
Type `export HOME="$DEMO_HOME" USERPROFILE="$DEMO_HOME"; PS1='> '; initiative=docs/roadmap/2026-01-01-orders-csv; scene() { printf '\033[H\033[2J\033[36m%s\033[0m\n\n' "$1"; }; captured() { scene 'Captured output'; printf '%s\n\n' "$1"; }; clear`
Enter
Wait+Line /^> *$/

# 00–07 · Request
Type `scene Illustrative; printf '%s\n' '/custom-agents:pm-cycle Add CSV export for orders'`
Enter
Wait+Screen /(?m)^.custom-agents:pm-cycle Add CSV export for orders *$/
Show
Sleep 7s

# 07–15 · Acceptance criteria
Hide
Type `captured 'spec.md | Acceptance criteria'; sed -n '\@^## Acceptance criteria@,\@^## @s@^- \[x\] @- @p' "$initiative/spec.md"`
Enter
Wait+Screen /(?m)^- Preserve commas and quotes in order notes\. *$/
Show
Sleep 8s

# 15–25 · Budget and decision
Hide
Type `captured 'evaluation.md | Budget summary'; sed -n '\@^## Budget summary@,\@^## @{ \@^|@p; }; s@^- \*\*Verdict\*\*: \*\*\(.*\)\*\*@Verdict: \1@p' "$initiative/evaluation.md"`
Enter
Wait+Screen /(?m)^Verdict: go *$/
Show
Sleep 10s

# 25–34 · Approved plan and initial task states
Hide
Type `captured 'improvement-plan.md → tasks.md'; sed -n '\@^## Approved plan@,\@^## @{ \@^|@p; }' "$initiative/improvement-plan.md"`
Enter
Wait+Screen /(?m)^\| T-02 .*Review the export.*Planned/
Show
Sleep 9s

# 34–43 · Review gap
Hide
Type `captured 'tasks.md | Two-lens review'; sed -n '\@^## Revisión de dos lentes@,\@^## @s@\*\*@@gp' "$initiative/tasks.md"`
Enter
Wait+Screen /(?m)^- Verdict: gaps *$/
Show
Sleep 9s

# 43–54 · Review follow-up and checks
Hide
Type `captured 'tasks.md | Review follow-up'; sed -n '\@^## Review follow-up@,$s@^- \*\*Resolved\*\*@Resolved@p' "$initiative/tasks.md"; printf '\n%s\n' '$ python check_csv.py'; "$DEMO_PYTHON" -B check_csv.py && "$DEMO_PYTHON" -B ledger-lint.py "$initiative/tasks.md" > ledger-result.txt && printf '%s\n' 'ledger-lint exit status: 0'`
Enter
Wait+Screen /(?m)^ledger-lint exit status: 0 *$/
Show
Sleep 11s

# 54–60 · Roadmap status
Hide
Type `captured '/custom-agents:roadmap-status'; report=$("$DEMO_PYTHON" -B build_dashboard.py --root docs/roadmap --json 2> dashboard-result.txt) && printf '%s\n' "$report" | "$DEMO_PYTHON" -B -c 'import json, sys; row, = json.load(sys.stdin); print("{titulo} | {tareas[completadas]}/{tareas[total]} tasks complete".format(**row))'`
Enter
Wait+Screen /(?m)^Orders CSV export \| [0-9]+.[0-9]+ tasks complete *$/
Show
Sleep 6s
