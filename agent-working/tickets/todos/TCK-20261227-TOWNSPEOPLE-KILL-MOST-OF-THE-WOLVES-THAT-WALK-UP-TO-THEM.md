---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261227-TOWNSPEOPLE-KILL-MOST-OF-THE-WOLVES-THAT-WALK-UP-TO-THEM
phase: open
date: 2026-12-27
tags: []
---

# TCK-20261227-TOWNSPEOPLE-KILL-MOST-OF-THE-WOLVES-THAT-WALK-UP-TO-THEM

## Title
Townspeople kill most of the wolves that walk up to them

## Status
OPEN

## Tier
standard

## Type
bug

## Priority
P3

## Route
R2

## Estimate
files 3; src XS; layers 1

## Request Summary
Found by the lead in the daily batch 52007441323 (main 1e02979e1) against 51892200015: 6 of 70 wolves are left (21 before), and wolves killed by townspeople in fights rose from 10 to 32.

First reading of the review records, 14 runs in 7 worlds, both batches:
- Newer batch: 80 separate fights between a person and a wolf. In 57 the wolf had covered clearly more ground than the person in the 60 ticks before the first blow, in 10 the person had. Older batch: 130 fights, 68 and 27.
- The person strikes the first blow in 64 of 80 (104 of 130 before).
- So people do not mostly walk out to the wolf. The wolf comes to them and they hit it first. There are fewer fights than before, but far more of them end with a dead wolf (31 against 10 in these runs), 16 in swamp_border_world and 10 in sandbox_world.

Not known: whether the wolf comes to hunt, passes through, or defends its land.

## Scope
1. For the 31 kills: what goal the wolf held on its way, who helped the person, and how many people struck it.
2. Compare the end of the fight with the older batch: health at the first blow, and whether the wolf tried to leave.
3. Say which change explains it (candidates: #1409 help values, #1408 own land), then ask rpg-designer if a rule is needed.

## Out of Scope
- Tuning survival rates (#1093 7883066824).
- Wolf deaths from hazards (35 before, 36 now).

## Acceptance Criteria
- A table of the kills by the wolf's goal, the number of attackers and whether it tried to leave.
- One sentence that names the cause, or says that it is not found.

## Related Tickets
- TCK-20261226-A-BODY-LOOKS-FOR-A-FIGHT-IT-CAN-WIN (would keep a lone wolf from walking up to a group)

## Related Docs
- docs/mechanics/04_strategic_cognition.md

## Related Stored Artifacts
None.

## Related Code Areas
- src/engine/own_land.py
- src/engine/side_defence.py

## Assumptions / Open Questions
Filed, not dispatched (#1093 8086210617: new fight problems are filed). Read it again after the fight-it-can-win change.

## Durable state, lifecycle and clocks
None.

## Problem
Wolves nearly die out in three days, and most fights they lose are ones they walk into.

## Approach
Read the records first; no change to code before the cause is named.

## Revert Path
Nothing to revert: a reading.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary

## Age Check 2027-01-02
Read against main f988ec2a3, nothing run. Changed: a wild creature needs a real reason to fight (TCK-20261229-THE-FIGHT-GOAL-PICKS-A-NEAR-BEAST-THAT-IS-NO-ENEMY). Before building: count wolf deaths by the wolf's goal and the attacker in a current daily batch.
