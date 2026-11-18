# Draft selection criteria for option (b), widening positives. NOT APPLIED; needs owner approval first.
Qualifying commit: on origin/main, a merged PR whose subject names a defect fix in src/ (words fix, no longer, never, stale,
leak, stall, loops), that closes a ticket describing a defect found AFTER an earlier merge, and where a single earlier PR can
be named as the introducer from the ticket text itself (not from my reading of the code).
Pre-fix input: the tree at the introducing PR's merge commit, scope = the src files of the introducing PR (top 8 by changed lines),
same audit form as the other cases. Exclude any case whose introducing PR exceeds 800 src lines or whose defect needs a run to see.
Selection is done by listing all candidates by date BEFORE reading any reviewer output, taking them in date order (newest first
from 2026-10-01) until 10 are reached; no skipping by difficulty. Scoring: same rubric form; the cause sentence for each new case
is written from the fix ticket's own text and committed before its first run. Keep rule unchanged.
