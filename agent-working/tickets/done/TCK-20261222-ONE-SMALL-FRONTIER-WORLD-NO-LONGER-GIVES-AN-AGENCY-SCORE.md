---
status: historical
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261222-ONE-SMALL-FRONTIER-WORLD-NO-LONGER-GIVES-AN-AGENCY-SCORE
phase: done
date: 2026-12-22
tags: []
---

# TCK-20261222-ONE-SMALL-FRONTIER-WORLD-NO-LONGER-GIVES-AN-AGENCY-SCORE

## Title
`generated_frontier_3_42_seed456_200t` gives no AGENCY score any more: find which change stopped its route events

## Status
DONE

## Tier
hotfix

## Type
bug

## Priority
P3

## Route
R0

## Estimate
files 1-3; src none; layers 1

## Request Summary
Asked by lead-planner-u24 at the merge check of #1230. The score was B 0.0778 and is now no-data; the re-pin records it and does not explain it.

## Scope
1. Find the first commit on main where this run key emits no AGENCY event.
2. Say whether the change is intended (the body now does something else at tick 90) or a lost behaviour.

## Out of Scope
- Any src change, pin change or scorer change. A defect gets its own ticket.

## Acceptance Criteria
1. The commit and the reason are recorded here, with the task and goal of entity 31 around tick 90 before and after.
2. If the cause is not worth a bisect, the ticket says why and closes.

## Related Tickets
- TCK-20261221-SIMQ-ANCHOR-TOLERANCES-COME-FROM-THE-MEASURED-RUN-SPREAD-NOT-ONE-RUN (#1230)

## Related Docs
- docs/simulation_quality/

## Related Stored Artifacts
- none

## Related Code Areas
- src/simulation_quality/, src/engine/

## Assumptions / Open Questions
- Only one run key and one entity are involved, so this may be ordinary variation. Expected value is low; do it when the lane is free.

## Durable state, lifecycle and clocks
N/A: investigation only.

## Problem
The old score came from 3 events (route_selected, action_executed, route_family_first_use) by entity 31 at tick 90 of the #1116 run (reported by rpg-implementer, read by a subagent, not re-checked). None of the 9 offsets of CI run 51050927715 (a166462ad) gives a score.
Last explicit count of 3: 5f3a0d0f1. Indirect: the anchor still passed at 8701f6b36 and was red at b18564299. Zero at c06874b56 and 40516c415. The search was not exhaustive.

## Approach
Start with the commits between 8701f6b36 and b18564299 and read their diffs before running anything; then one 200-tick run per candidate.

## Revert Path
Nothing to revert.

## Implementation Notes

## Test Summary
None: closed without implementation.

## Files Changed
none — decision-only

## Completion Summary
Closed without implementation after the 2026-12-25 to-do review.

## Disposition
DECISION-RECORDED

## Disposition Rationale
Only a moved score on one tiny run: nobody traces a score because it moved (#1093 8052302838; the re-pin that recorded it is commit cfef502b2). The cause was not bisected.

Approved by the owner on 2026-12-25 (#1093 8067514804):

```
Owner decision, 2026-12-25: to-do review.
He approved closing all 57 listed tickets
- TCK-20261222-ONE-SMALL-FRONTIER-WORLD-NO-LONGER-GIVES-AN-AGENCY-SCORE: close, retired
```
