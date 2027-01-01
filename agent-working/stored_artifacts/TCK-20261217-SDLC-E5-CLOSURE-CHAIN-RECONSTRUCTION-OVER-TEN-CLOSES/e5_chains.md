---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261217-SDLC-E5-CLOSURE-CHAIN-RECONSTRUCTION-OVER-TEN-CLOSES
artifact_type: investigation
tags: [ai, agent-monitoring, observability]
---

# Ten closes rebuilt from ticket to merge

Measured on 2027-01-01 on main 2d647e844c, with `closure_view.py e5`: the first ten closes with a record and a merged PR, by close
time, after the closure record landed (2026-12-17T14:43:44Z). They were chosen by time, not by result.

**Result: 10 of 10 chains are complete, against a target of at least 95%.**

| Closure | Session of | PR | CI checks | Decision | Missing |
|---|---|---|---|---|---|
| TCK-20261218-DELIVERY-PROCESS-EVIDENCE-TIERS#c1 | agent-working-planner-u24 | #1168 | 27 of 27 passed | merge | none |
| TCK-20261218-ROADMAP-RECORDS-M1-SLIMMING-AND-THE-POST-M1-PATH#c1 | rpg-planner | #1164 | 26 of 26 passed | merge | none |
| TCK-20261217-THE-STATE-DIGEST-PROBE-RECORDS-A-SINGLE-MEMBER-ENUM-AS-CONSTANT-NOT-UNEXERCISED#c1 | testing-implementer | #1165 | 27 of 27 passed | merge | none |
| TCK-20261218-PR-LIFECYCLE-DRAFT-UNTIL-REVIEWED#c1 | agent-working-planner-u24 | #1168 | 27 of 27 passed | merge | none |
| TCK-20261218-STALE-HYBRID-RETRIEVAL-CITES-AND-P6-SECOND-CONSUMER-LINE#c1 | rpg-planner | #1179 | 26 of 26 passed | merge | none |
| TCK-20261218-SEARCH-DOWNWEIGHT-WIDER-HISTORY-ON#c1 | agent-working-implementer-u24 | #1168 | 27 of 27 passed | merge | none |
| TCK-20261218-CLAUDE-MD-LEAD-MERGES-NO-GAME-CODE#c1 | agent-working-implementer-u24 | #1168 | 27 of 27 passed | merge | none |
| TCK-20261206-REGISTRY-CACHE-CODEBASE-REPORT-READERS#c1 | agent-working-implementer-u24 | #1169 | 27 of 27 passed | merge | none |
| TCK-20261218-CI-SKIP-HEAVY-JOBS-ON-NO-CODE-AND-DRAFT-PRS#c1 | testing-implementer | #1167 | 49 of 49 passed | merge | none |
| TCK-20261218-MONITORING-CLOSE-WEEK-BACKLOG-W44-W50#c1 | agent-working-implementer-u24 | #1171 | 49 of 49 passed | merge | none |

The full rows are in `e5_chains.jsonl`.

## Every close since then

Ten is a small sample, so the same view was also built over all closes up to the day of the measurement.

- 529 of 529 closes after the landing have all five links. (The view holds 530 records.)
- One close in the working log has no record:
  TCK-20261220-A-RUN-RECORDS-WHY-EACH-BODY-DIED-ATE-OR-STARVED-SO-KITS-STOP-WRITING-PROBES.
- Two closes have the same record number in two weeks (`duplicate_record`):
  TCK-20261115-PAIRED-PASS-RECORDS-THE-HOLD-LINE-AND-CHECKS-ITS-BASE and
  TCK-20261214-A-BEHAVIOUR-CHANGING-RPG-PR-RE-MEASURES-A-SIMQ-ANCHOR-SAMPLE-BEFORE-READINESS.

## What "complete" does not say

- Only merged closes are chosen, and a merge alone counts as the decision. So the PR and decision links can hardly be missing. What is
  really tested is that the session is recorded and that the PR, its checks and who merged it are found again.
- Of all 530 records, 517 rest on the merge alone, 11 also on an approval that was cited and found, and 2 on a GitHub review. Our
  reviews are PR comments, and the view does not count those.
- The CI link says that checks were found, not that they passed. 9 of 336 PRs show a failed check on the merged commit. None is a
  failed test: on GitHub they are older runs that were cancelled when a newer one started (#1174, #1175, #1180, #1188, #1227, #1231,
  #1288) or the check of the PR text (#1227, #1303, #1395). The view counts a cancelled run as a failure.

## Gaps and tickets

No ticket is filed.

- The weak decision link: naming the review comment would need a new process rule. New process tickets are held back
  (#1093 7836193209), and nobody has needed the link so far.
- Cancelled runs counted as failures: it changes no link, only the number of checks shown.
- The missing record and the two double records are 3 of 529, and the view names each of them.
