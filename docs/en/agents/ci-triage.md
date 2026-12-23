# ci-triage

**English** · [Español](../../agents/ci-triage.md)

Use this agent when a continuous integration matrix gives contradictory results.
Its sheet identifies the smallest reproduction that separates two possible causes and the set
that must be repeated to check the fix. The sheet is returned in the conversation.

**Usage example**

> Diagnose this CI matrix. The two jobs validate the same revision. Windows
> reports two failures in 120 cases and Linux passes all 120. The Windows retry contains
> a single case. Say what is still open and what to repeat.

With `--diagnose --next`, the sheet separates the retry budget of each case.
For example, if one failure repeats and another disappears, the agent asks for a check
that discriminates between two causes of the first and verifies the recovery of the second. If a
case reaches the limit, it stops repeating it. To compare the stability of several
runs, use [outcome-evals](../../../skills/outcome-evals/SKILL.md) with `--stability`.

Attach the collection counts and the paths of the local XML files. The agent uses
[suite-evidence](../../../skills/suite-evidence/SKILL.md) to keep the cases omitted
from the retry, and the root cause analysis method to separate hypotheses from facts.
Without XML, it records the documented scope and the gaps. A later success does not remove
the history of the first failure. Fix tasks go back to the implementer and
interface tests go to [QA](qa.md).
