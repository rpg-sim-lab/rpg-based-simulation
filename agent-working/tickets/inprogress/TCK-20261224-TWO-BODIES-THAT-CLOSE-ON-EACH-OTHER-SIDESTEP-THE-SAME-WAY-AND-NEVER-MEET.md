---
status: active
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20261224-TWO-BODIES-THAT-CLOSE-ON-EACH-OTHER-SIDESTEP-THE-SAME-WAY-AND-NEVER-MEET
phase: open
date: 2026-12-24
tags: [combat]
---

# TCK-20261224-TWO-BODIES-THAT-CLOSE-ON-EACH-OTHER-SIDESTEP-THE-SAME-WAY-AND-NEVER-MEET

## Title
Two bodies that close on each other sidestep the same way every tick and never meet, so the fight drifts across the map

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
files 4; src 5-20; layers 1

## Request Summary
Found by rpg-implementer-3 in host job q375 (2026-12-24, frontier_living_world seed 123, head c25326c88, executed). Bodies 13 and 14 pursue each other two tiles apart, at (34, y) and (36, y). From tick 43 to tick 63 both take one step south per tick, side by side, and never close. They end in old_mine, whose terrain drain then kills 13 and eight others who followed. The movement code is the same on main; main's run of this cell has no such drift of 4 ticks or more among the ten bodies recorded.

Likely cause (inspected, not proved): `MovementSystem._find_sidestep` lists `(x, y + 1)` before `(x, y - 1)`, and sorts by engaged hostiles, then by distance to the target. When the two stand on the same row, both sidesteps are equally far, so the first one listed wins for both bodies. Both go to y + 1, stand on the same row again, and repeat. Why the direct step to the free tile between them is refused is not known yet.

## Scope
1. Trace the refusal of the direct step in the recorded case: the reason code each body gets for (35, y), per tick, ticks 40 to 64.
2. Prove or drop the tie-break cause above.
3. Measure how often it happens on the standard worlds: runs of 4 ticks or more in which two bodies pursue each other, stay within 3 tiles and do not close.
4. Fix it with one general, deterministic rule, so that two bodies that want to meet do meet. No case, kind or world exception (#1093 7651419538).
5. Update the congestion ladder text, the parity row and a divergence line if behaviour changes.

## Out of Scope
- Hazard avoidance (TCK-20261020-ENGAGE-BRACKETING-MOVES-WALK-A-GROUP-INTO-A-HAZARD-CLUSTER) and the drain scale (TCK-20261204-TERRAIN-HAZARD-DRAIN-KILLS-WITHIN-SECONDS-NOT-OVER-A-CAMPAIGN).
- The stalemate counter (TCK-20261215-THE-PURSUIT-STALEMATE-COUNTER-COUNTS-DECISIONS-NOT-LOST-GROUND).
- The reroute rung's missing checks (TCK-20261114-REROUTE-RUNG-STEPS-PAST-THE-READINESS-GATE-AND-STATUS-BLOCK).

## Acceptance Criteria
- A test in which two bodies pursue each other from two tiles apart on one row, with free tiles around them, ends with them adjacent within a stated number of ticks. It fails on the old code.
- The same test on one column passes, and with the two ids swapped.
- The count from Scope 3 is recorded before and after.
- Equal state hashes for two runs of one seed.

## Related Tickets
- TCK-20261223-A-DUE-BODY-CAN-MISS-ITS-GOAL-PASS-BECAUSE-THE-SWEEP-GIVES-ONE-SLOT (its trace found this)
- TCK-20261020-ENGAGE-BRACKETING-MOVES-WALK-A-GROUP-INTO-A-HAZARD-CLUSTER
- TCK-20261215-THE-PURSUIT-STALEMATE-COUNTER-COUNTS-DECISIONS-NOT-LOST-GROUND
- TCK-20261114-REROUTE-RUNG-STEPS-PAST-THE-READINESS-GATE-AND-STATUS-BLOCK

## Related Docs
- docs/combat/combat_movement_overhaul_spec.md, section 3
- docs/mechanics/02_combat_laws.md
- docs/parity_ledger/combat_movement.yaml (COMB-012)

## Related Stored Artifacts
Host files, not tracked: /mnt/data2/rpg-measure/goal-sweep/out_hazard1 (cells/head.json, summary.txt).

## Related Code Areas
- src/engine/movement.py (`_find_sidestep`, `_resolve_move_ladder`)

## Assumptions / Open Questions
- After M1 unless the lead ranks it in.
- Open: the direct step may be refused by the tile claim of the other mover, or by the free-swing rule. Scope 1 decides, and the fix may belong there instead of in the sidestep.

## Durable state, lifecycle and clocks
None expected. A rule that needs memory of the last sidestep must use the existing navigation fields.

## Problem
Two bodies that want to fight each other can walk side by side for 20 ticks instead of meeting, and take their followers with them.

## Approach
Find out why the direct step is refused, then fix the rule that keeps both bodies in step.

## Revert Path
Revert the PR; no stored field changes.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
