---
status: historical
layer: ai
authority: P2
audience: agent
ticket_id: TCK-20261225-A-WILD-BODY-PLACED-ON-TOWN-GROUND-IS-TREATED-AS-A-TOWN-RESIDENT
phase: done
date: 2026-12-25
tags: []
---

# TCK-20261225-A-WILD-BODY-PLACED-ON-TOWN-GROUND-IS-TREATED-AS-A-TOWN-RESIDENT

## Title
A town draws only a body that keeps coin

## Status
DONE

## Tier
standard

## Type
bug

## Priority
P3

## Route
R2

## Estimate
files 4; src small; layers 1

## Request Summary
A home tile written at placement is not the same as living there. Raised by the independent review of the town-return change.

## Scope
Design question for rpg-designer: what makes a body a resident of a town. One rule for every kind; no town or species exception.

## Out of Scope
No code in this filing.

## Acceptance Criteria
1. A body that keeps no coin and was only placed inside a town region is not scored for the town return, and a resident still is (control).

## Related Tickets
- TCK-20261225-A-HUNGRY-PLANT-EATER-WHERE-A-TOWN-AND-WILD-LAND-OVERLAP-SEARCHES-THE-TOWN-FIRST (the same overlap)
- TCK-20261209-TOWN-RETURN-SCORES-BODIES-THAT-HAVE-NO-USE-FOR-A-TOWN

## Related Docs
docs/mechanics/04_strategic_cognition.md

## Related Stored Artifacts


## Related Code Areas
src/ai/goals/scorers.py (_uses_town); world placement

## Assumptions / Open Questions
Read, not run: the town return is scored for a body with no coin whose home_position lies in a settlement region. Placement keeps the placement tile as home (small_plant_eater and wolf species content). Region bounds overlap, and precedence can resolve a wild body's tile to a town.

## Durable state, lifecycle and clocks
To be decided with the design.

## Problem
A wild body placed on town ground is drawn to the town centre.

## Approach
A design answer first where one is named, then one rule for every kind.

## Revert Path
Revert the PR.

## Design answer (rpg-designer, 2027-01-02, read on main, not run)
- A town pulls only a body it can serve: `keeps_coin(body)`. The second way in `_uses_town` ("its home lies in a settlement") goes: a home tile says where a body was put, not what a town gives it. The "held against it" test stays. No new field for residents.
- Check first: a people's child keeps coin by its species like its parents, so it stays drawn to town; and nobody in the shipped worlds came in only by the home clause. If someone did, name the kind and ask rpg-designer.
- Proof: a wolf and a small plant eater placed on town ground get no town return; control: a human there does.
- Not here: a kept animal comes home because of a bond to its owner, not because of a tile.

## Implementation Notes
- Decided: `_uses_town` is `keeps_coin(body) and not held_against(...)`; the home clause and its two imports in `scorers.py` are gone.
- Changed old test, by rpg-designer's answer of 2027-01-02 (who uses a town is decided by keeping coin): `test_a_body_homed_in_a_settlement_is_scored_without_coin` is turned round and renamed `test_a_wild_body_placed_on_town_ground_is_not_scored` (wolf, small plant eater).
- Seen failing before the change: both rows scored 45.0.
- Tried and failed: nothing. Left: Bible ch04 and the parity ledger (plan step 3). Moved world pins: none measured (no long run).
- Changed old test: `test_a_finished_goal_is_followed_in_the_kernel.py`, plant eater row from seed 43 to 42. On seed 43 its only goal was the walk to the town centre, the fault this ticket removes; on seed 42 it rests to recover, as the row says.

## Test Summary
- Units: `tests/unit/ai/goals/test_a_town_return_needs_a_town_that_serves_the_body.py` (wild body on town ground not scored, resident scored). One seed of `test_a_finished_goal_is_followed_in_the_kernel.py` was changed: that plant eater's only goal had been the walk to town.
- Wide runs of the six tickets together (fast set). On c1e25be5c: units 17,401 passed, integration 1,429, arena and regression 409. On f58c0b3bf, after the review changes: mechanic scenes 1,178 passed; units of the brain, engine, observability and tools 9,390; tests of the tools 9,967; API, docs and architecture 1,389.
- What failed there: five arena tests, the 5k run and the bravery quartile, all known failures on main (rpg-planner owns them); one worker-sandbox test expects its folder under /tmp and passes there.

## Files Changed
- src/ai/goals/scorers.py
- tests/unit/ai/goals/test_a_town_return_needs_a_town_that_serves_the_body.py

## Completion Summary
The return to town is scored only for a body that keeps coin and only while the town is not held against it. Where a body was placed says nothing any more.
