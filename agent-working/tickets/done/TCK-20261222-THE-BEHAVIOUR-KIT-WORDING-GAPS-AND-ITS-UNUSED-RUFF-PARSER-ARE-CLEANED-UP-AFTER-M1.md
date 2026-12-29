---
status: historical
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261222-THE-BEHAVIOUR-KIT-WORDING-GAPS-AND-ITS-UNUSED-RUFF-PARSER-ARE-CLEANED-UP-AFTER-M1
phase: done
date: 2026-12-22
tags: [testing]
---

# TCK-20261222-THE-BEHAVIOUR-KIT-WORDING-GAPS-AND-ITS-UNUSED-RUFF-PARSER-ARE-CLEANED-UP-AFTER-M1

## Title
The behaviour kit wording gaps and its unused ruff parser are cleaned up after M1

## Status
DONE

## Tier
hotfix

## Type
chore

## Priority
P3

## Route
R1

## Estimate
files 5; src 0; layers 1

## Request Summary
Items 2, 3 and 5 of TCK-20261220-THE-BEHAVIOUR-KIT-REPORT-SAYS-WHAT-RAN-FROM-THE-RUN-OUTPUT-AND-READS-PLAINLY. They are wording and cleanup, and no M1 exception covers them (#1093 7609112756), so they are HELD until M1 closes.

## Scope
1. The console line "(0 clean, 1 findings, 2 stop, 9 host busy...)" reads as counts; label it as the exit-code legend.
2. report.md writes "absent" for a helper file missing at the kitted head; write "not present at <sha>".
3. `parse_ruff` (static_stage.py) has no production caller after #1182; remove it and point tests/tools/test_behaviour_kit_parts.py at `parse_ruff_values`.

## Out of Scope
Selection rules; the ruff matcher.

## Acceptance Criteria
- Tests pin the legend line and the "not present at" wording.
- `parse_ruff` is gone and CI is green.

## Related Tickets
TCK-20261220-THE-BEHAVIOUR-KIT-REPORT-SAYS-WHAT-RAN-FROM-THE-RUN-OUTPUT-AND-READS-PLAINLY

## Related Docs
docs/plans/test_architecture/standard_behaviour_kit.md

## Related Stored Artifacts
None.

## Related Code Areas
tools/test_architecture/behaviour_kit/{preflight.py,static_stage.py,templates/host_job.sh.tmpl}; tests/tools/

## Assumptions / Open Questions
None.

## Durable state, lifecycle and clocks
None.

## Problem
tools/test_architecture/behaviour_kit/preflight.py:141 writes "absent" without the sha, the exit-code legend reads as counts, and static_stage.py:51 keeps a parser nothing calls.

## Approach
Change the two wordings and delete the parser.

## Revert Path
Revert the PR.

## Implementation Notes

## Test Summary
None: closed without implementation.

## Files Changed
none — decision-only

## Completion Summary
Closed without implementation after the 2026-12-25 to-do review.

## Disposition
WONT-DO

## Disposition Rationale
Wording clean-up of the per-PR behaviour kit, which one scenario per PR replaces (#1093 8024911069 a).

Approved by the owner on 2026-12-25 (#1093 8067514804):

```
Owner decision, 2026-12-25: to-do review.
He approved closing all 57 listed tickets
- TCK-20261222-THE-BEHAVIOUR-KIT-WORDING-GAPS-AND-ITS-UNUSED-RUFF-PARSER-ARE-CLEANED-UP-AFTER-M1: close, retired
```
