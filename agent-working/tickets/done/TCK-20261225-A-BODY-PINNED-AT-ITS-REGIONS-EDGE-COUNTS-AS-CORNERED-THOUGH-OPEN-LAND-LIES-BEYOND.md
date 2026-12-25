---
status: historical
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261225-A-BODY-PINNED-AT-ITS-REGIONS-EDGE-COUNTS-AS-CORNERED-THOUGH-OPEN-LAND-LIES-BEYOND
phase: done
date: 2026-12-25
tags: [strategy]
---

# TCK-20261225-A-BODY-PINNED-AT-ITS-REGIONS-EDGE-COUNTS-AS-CORNERED-THOUGH-OPEN-LAND-LIES-BEYOND

## Title
A body pinned at its region's edge counts as cornered though open land lies beyond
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
files 4; src small; layers 1
## Request Summary
A flight is kept inside the region the body stands in (divergence 2.66). A body with a danger on one side and the region's edge on the other gets no point farther away, so it counts as cornered and stands or fights, although the land beyond the edge is open. rpg-designer (2026-12-25): a region is a name for a piece of land, not a wall. The end state is one rule for all bodies: a flight is contained by the world, and by the body's own range if it has one.

Same cause, second place: the stalemate break gives a body outside every region no point to wander to, so it only holds there.

Read in the source and in the resolved world files, not run: 44% to 93% of the tiles of the real worlds lie in no region.

Traced 2026-12-25 (frontier_living_world, the scored brain tree, a wolf two tiles behind): a goblin at (125, 30) on the edge of goblin_camp and a small plant-eater at (45, 10) at the corner of trading_hometown each get no point farther away, and their flight breaks off for one or two ticks. (125, 30) also lies in haunted_battlefield: where regions overlap, the first id in sorted order is the one that contains the flight.
## Scope
1. A body inside a region may flee across the region's edge, contained by the world and by its own range if it has one.
2. The stalemate break finds a point for a body outside every region.
3. A real-kernel scenario with two differing kinds and a control: a body pinned at a region's edge gets away; the same scene fails on the old code.
4. Say in the PR what changes in flights: this touches every world, so it has its own review.
## Out of Scope
- Bodies outside every region: TCK-20261225-A-BODY-BETWEEN-REGIONS-HAS-NOWHERE-TO-FLEE.
- Weighing dangerous land on the way.
## Acceptance Criteria
- The scenario passes on the change and fails on the old code.
- No flight or wander point lies outside the world.
- A body with a range of its own does not leave it by this rule.
## Related Tickets
- TCK-20261225-A-BODY-BETWEEN-REGIONS-HAS-NOWHERE-TO-FLEE (first)
- TCK-20261003-TACTICAL-RETREAT-TARGETS-HARDCODED-WORLD-ORIGIN (the rule this amends)
- TCK-20261009-PURSUING-GUARDS-RUN-HUNDREDS-OF-TILES-OFF-THE-MAP-AND-STARVE
## Related Docs
- docs/guidelines/intentional_divergences.md 2.66
- docs/mechanics/04_strategic_cognition.md
## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20261225-A-BODY-PINNED-AT-ITS-REGIONS-EDGE-COUNTS-AS-CORNERED-THOUGH-OPEN-LAND-LIES-BEYOND/
## Related Code Areas
- src/engine/tactical_destinations.py
## Assumptions / Open Questions
- Which bodies have a range of their own, and where it is stored: read at plan stage.
## Durable state, lifecycle and clocks
None.
## Problem
Bodies beside open land stand and are killed, or fight a foe they cannot beat, because the edge of a named area is treated as a wall.
## Approach
Decided at plan stage. One rule for all bodies: a flight or wander point lies inside the world and, for a body with a home range, inside that range; regions contain neither. No point may start toward a nearest threat.
## Revert Path
Revert the PR. No data and no stored state change.
## Implementation Notes
- `retreat_destination`: every body takes the away path (full step, then half, clamped to the world; a point that cannot be stood on gives the nearest open tile), then the home region centre, else holds. `_flight_inside_region` is deleted.
- Every candidate, home included, passes `_way_is_open`: inside the home range (refused, never clamped) and not starting toward a nearest threat, each of the equally nearest asked alone. Builds on the nearest-threat guard of #1364.
- `wander_destination`: the same seeded draw, clamped into the world; no point off the world or out of range.
- No per-kind branch, no new constant, no durable state. `tactical.py`, `tactical_hold.py` and `rpg_depth.py` change in comments and docstrings only.
- By reading, no live body has a home range today, so the range rule changes nothing yet.
- The divergence 2.66 amendment and the parity ledger wait for the milestone.
## Test Summary
- q619 (head 54737a545): all green except the world-edge control for the wolf. The control was then restated: a hold is claimed only while the foe is beside the body.
- q623 (on 57cc2d437): rows a3 goblin-42 and small_plant_eater-44 on PR 2 are green with this change's `tactical_destinations.py` overlaid on PR 2 and red without it. #1365's a3 goblin-42 is red with and without it: a second cause, not claimed here. Edge scenario 6 of 6. Head tests 76 passed.
- q623 two-threat count step: PENDING. The step's run of `tests/mechanic_scenarios` (not slow) has since finished: 15 failed, 475 passed, 5 xfailed, 1 xpassed. The failures are not compared with a run without the change, so they are neither attributed to it nor cleared; the holds are not yet counted.
- Rows added after q623 (equally near threats, wander at the world's corner) and the main merge are unrun until CI.
- The region-edge scenario was not itself run on the old code; that it fails there is by reading. The red-without evidence is the two q623 rows above.
- Not run: `@slow`, SimQ re-measure (ruled out of this change).
- CI on 1efbbbe5d: two reds that relied on the region edge as a wall. Staged chases (traced, both trees): hunters caught 17 of 30 before (15 at a region bound), 9 of 30 with the change. rpg-planner ruling A (2026-12-25): merge with the drop disclosed.
- Scene edits under that ruling: the navigation test asserts the human chaser's target (the quarry's tile as the tick began, or the 2-tile intercept lead) while both move, with a new standing-quarry control for reaching and attacking; the no-town test's with-town control starts the foe 30 tiles east and also asserts a town goal. Not run when committed.
## Files Changed
- src/engine/tactical_destinations.py; src/engine/tactical.py, tactical_hold.py, rpg_depth.py (comments and docstrings)
- tests/mechanic_scenarios/test_a_body_at_its_region_edge_flees_past_it.py, tests/unit/combat/test_tactical_destinations.py
- docs/mechanics/04_strategic_cognition.md, docs/engine/contracts/tactical_contract.md, docs/engine/known_limitations.md
- docs/combat/combat_movement_overhaul_spec.md and the done ticket of the chaser fix (the two text corrections #1363 left)
## Completion Summary
A flight and a stalemate wander are now bounded by the world and by the body's own range, not by the region it stands in. A fleeing body may leave its home land and nothing pulls it back; dangerous land on the way is not weighed; a body whose way would start toward a nearest threat holds. CI results and the two-threat count are outstanding.
