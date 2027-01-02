---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261214-RESTED-ORCS-WIPE-OUT-THE-CROWDED-VILLAGE-IN-DAYLIGHT
phase: open
date: 2026-12-14
tags: []
---

# TCK-20261214-RESTED-ORCS-WIPE-OUT-THE-CROWDED-VILLAGE-IN-DAYLIGHT

## Title
Rested orcs wipe out the crowded_frontier human village in daylight

## Status
OPEN

## Tier
standard

## Type
bug

## Priority
P2

## Route
R2

## Estimate
files 4; src 0-60; layers 2

## Request Summary
Seen in the day/night rerun day_night_v5 (2026-12-14, head 5c16f75fe vs base f737a204d, seeds 43-46, crowded_frontier at 12,000 ticks; table /mnt/data2/rpg-measure/day-night/measure_v5/table_v5.out sha 24be90f3):
- Villages with humans wiped out: base 1 of 12, head 3 of 12 (crowded s43, s44, s46; s43 already by the end of day 0).
- Day-0 human deaths killed by orcs in crowded: 6 -> 26 (s43 1->15, s44 4->9, s45 0, s46 1->2); all killers 47 -> 50. Stage 2 (head 063d9d105, before the nap fix) had 20, with 1 of 12 wiped out.
- The orc kills fall at hours 7-20, many inside the town (0-30 tiles from town_center, about 180-215 from the orc spawn region), with the killer's project combat_engage, resolve_blocker, town_return or none.
- Cause not proven. Most of the kill rise (6 -> 20) came with the day/night change itself, before the nap fix (stage 2); the nap fix (4ff3da426) can explain at most 20 -> 26, though the wipe-outs rose (1 -> 3 of 12) only after it. Four seeds in the stress world; this may be a balance effect, not a defect.

## Scope
1. A spy on crowded s43 and s44 head: for each orc that kills a human on day 0, its project and goal history from spawn to its first kill, and why it is near the village (which goal picked the destination).
2. Classify: an intended motive (owner rule: combat has many motives; uneaten kills are not bad by default) or a defect, such as a goal that targets human places for every kind (see TCK-20261209) or a destination with no reason.
3. If a defect: fix it at its source and re-measure crowded s43-46. If a motive: record it as a known effect, and send the wipe-out rate to the designer as a balance question.

## Out of Scope
- The sleep window, fatigue and nap rules (divergence 2.267).
- Balance tuning without the designer's ruling.

## Acceptance Criteria
- The spy result names, for each day-0 orc killer, the goal that brought it to the village.
- Either a fix with crowded wipe-outs back to the base level on s43-46, or a recorded known effect plus a designer ruling.
- The PR names its SimQ coverage.

## Related Tickets
- TCK-20261109-M1-ACTIVITY-PERIOD-AND-HAZARD-TOLERANCE, TCK-20261123 (the day/night change)
- TCK-20261117-RECOVER-SCORER-FALLS-BACK-TO-THE-TOWN-CENTRE-AT-ANY-DISTANCE (the nap fix and the earlier orc-to-inn trace)
- TCK-20261209 (town return, retreat and guild send every kind to human places)

## Related Docs
- docs/mechanics/04_strategic_cognition.md
- docs/guidelines/intentional_divergences.md (2.267, 2.268)

## Related Stored Artifacts
None.

## Related Code Areas
- src/engine/pipeline_phases/actions.py (the rested-sleep completion), the strategic scorers for town_return, resolve_blocker and combat_engage

## Assumptions / Open Questions
- How much is the day/night change, how much the nap fix, how much seed noise? The spy compares base f737a204d, 063d9d105 and the head on s43.

## Durable state, lifecycle and clocks
No new durable state expected; the spy reads existing project and goal history.

## Problem
In crowded_frontier, after the nap fix, orcs kill most of the human village by day, and 3 of 12 villages are wiped out against 1 before.

## Approach
Spy first, classify motive vs defect, then fix at the source or record a known effect with a designer ruling.

## Revert Path
Revert the fix commit, if there is one; the spy is read-only.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary

## Age Check 2027-01-02
Read against main f988ec2a3, nothing run. Cause never proven and the goals changed since. Before building: `crowded_frontier` seeds 43 and 44, the goal that brought each orc that kills on the first day. Read with TCK-20261223-ORCS-AND-HEROES-MEET-EARLIER.
