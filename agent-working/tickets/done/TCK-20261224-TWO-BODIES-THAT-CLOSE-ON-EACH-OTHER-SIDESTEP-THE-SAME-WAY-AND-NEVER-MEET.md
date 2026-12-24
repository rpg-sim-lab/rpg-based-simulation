---
status: historical
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20261224-TWO-BODIES-THAT-CLOSE-ON-EACH-OTHER-SIDESTEP-THE-SAME-WAY-AND-NEVER-MEET
phase: done
date: 2026-12-24
tags: [combat]
---

# TCK-20261224-TWO-BODIES-THAT-CLOSE-ON-EACH-OTHER-SIDESTEP-THE-SAME-WAY-AND-NEVER-MEET

## Title
Two bodies that close on each other sidestep the same way every tick and never meet, so the fight drifts across the map

## Status
DONE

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

Traced cause (executed: host jobs q410, q411, same events as the recorded run; q413 for two bodies alone). Body 5, an ally also chasing 14, has the lower id, is routed first and steps onto the middle tile (35, y) every tick. That claim refuses 13's and 14's direct step (IDEMPOTENCY_VIOLATION), and both sidestep to y + 1: 13 by the listed-first tie, 14 because the sort counts hostiles at tick-start positions, where 5 touches (36, y - 1) (inspected). Two bodies alone that hold pursuits and start diagonal dance with no refused step at all: each steps onto the other diagonal.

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
Two bodies that want to fight each other can walk side by side, or swap diagonals, for many ticks and never meet, and take their followers with them.

## Approach
A closing body does not step when a target that is closing on it has come into reach this tick, and waits out a same-tick claim beside its target instead of sidestepping.

## Revert Path
Revert the PR; no stored field changes.

## Implementation Notes
Two rules in `src/engine/closing_step.py`, for pursuit, intercept and bracketing only, on the movement phase's working state, nothing stored (approved by rpg-planner):
- A: the target has already moved this tick, its own held move is a closing move on this body, and it now stands in attack reach: no step, counted as an arrival (no wait, oscillation or failure). A target that only passes by, closes on a third body or flees is stepped after as before (narrowed after a traced hunt: the hunter stopped beside prey walking past).
- B: the step is refused by a same-tick claim on a tile orthogonally beside the target: wait instead of sidestepping, only below wait count 2 (the reroute rung).
Scope item 3 (frequency counts on standard worlds) is not done: before/after counts are waived (#1093 8024911069).

Tuning-literal ruling (rpg-planner, on the #1312 red): "Class law, reference bible. The value is not new: the congestion ladder on main already reroutes at wait_count >= 2, and your PR gives that number one name that both places read." Condition: the Bible states it (02 combat laws).

## Test Summary
`tests/unit/engine/test_closing_bodies_meet.py`: the real kernel with default flags, hero against monster, row, column and diagonal pairs and the recorded three-body shape, each with a rules-off control; the arrival pair mirrored so each kind holds once; a passing, a third-body and a fleeing target are stepped after. `tests/unit/engine/test_held_pursuit_redecided.py` turns the two rules off for its release test and controls, which stage the lock from before them. The live-target scenario counts in two chase arenas, one per pursuer, with a frozen-target control, and keeps the meeting arena without a count: two bodies that close on each other now meet in 3 to 7 pursuit ticks a side. Run by CI on PR #1312; no full-world run (#1093 8024911069).

## Files Changed
- src/engine/closing_step.py (new), src/engine/movement.py, src/engine/pipeline_phases/movement.py
- tests/unit/engine/test_closing_bodies_meet.py (new)
- docs/mechanics/02_combat_laws.md, docs/combat/combat_movement_overhaul_spec.md
- tests/unit/engine/test_held_pursuit_redecided.py, tests/mechanic_scenarios/test_entity_target_navigation_tracks_live_position_through_kernel.py
- registries/mechanisms.yaml (`closing_step.py` cited under `movement`), tests/architecture/tuning_literal_allowlist.yaml
- tests/unit/tools/test_mechanism_registry_completeness_check.py (main's file plus the owner's floor, #1093 8036690460)

## Completion Summary
Two bodies that close on each other now meet: a body whose target came into reach this tick holds, and a step refused by a claim beside the target is waited out below the reroute wait count. Left for the milestone: parity row COMB-012 and a divergence line. Not filed: the yield rung has no claim check of its own (there before this change). Reviews: two read-only passes up to f0f854c83 one on f0f854c83..dafd3745a, and rpg-planner's read of the narrowed rule at c7015b668.
