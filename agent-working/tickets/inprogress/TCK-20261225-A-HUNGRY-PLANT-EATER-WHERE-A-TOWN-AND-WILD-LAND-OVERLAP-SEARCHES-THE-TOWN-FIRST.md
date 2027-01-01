---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261225-A-HUNGRY-PLANT-EATER-WHERE-A-TOWN-AND-WILD-LAND-OVERLAP-SEARCHES-THE-TOWN-FIRST
phase: inprogress
date: 2026-12-25
tags: []
---

# TCK-20261225-A-HUNGRY-PLANT-EATER-WHERE-A-TOWN-AND-WILD-LAND-OVERLAP-SEARCHES-THE-TOWN-FIRST

## Title
A hungry plant eater standing where a town and wild land overlap searches the town first and does not reach the cover beside it

## Status
INPROGRESS

## Tier
standard

## Type
bug

## Priority
P2

## Route
R2

## Estimate
files 6; src medium; layers 1

## Request Summary
Found on the night-graze scene once the walk to town was removed (probe q579, head 7d5f3fb80): the search starts and runs, and never reaches food 15 tiles from the start.

## Scope
A searcher looks first where its kind's food can be, judged from what it knows (its ways to eat, the land it perceives), for every kind. No town exception and no grazer case.

rpg-designer's rule (2027-01-01, read on main after #1539, nothing run): **a place counts only for what it can give this body.**
1. "A town can feed it" is the existing question `keeps_coin(body)`: it can buy, sell or earn there. No kind, no new list.
2. A cell that any town holds is a town cell, also where wild land lies over it (rpg-designer, 2027-01-02; replaces "overlap counts as wild", with which the cover was reached only at tick 1,180).
3. For a body no town can feed, town cells come last inside their distance ring (rpg-designer, 2027-01-02). Last, not never: what it sees on the way it still takes.
4. For a body a town can feed, nothing changes.
5. Inside each group the order stays: nearest ring, then nearest unswept cell. The same order holds for a homed body inside its range. No new number, no new record.

## Out of Scope
The walk to the town centre (TCK-20261209-TOWN-RETURN-SCORES-BODIES-THAT-HAVE-NO-USE-FOR-A-TOWN). Judging wild land by what grows there: a creature should learn that, later.

## Acceptance Criteria
1. The row `test_night_graze_a_grazer_with_cover_fifteen_tiles_off_holds_too_dark_until_dawn_and_then_finds_it` is green and its marker removed.
2. The same start at (78,38): a small plant eater reaches the cover at (93,38) and eats; a wolf without prey in sight leaves the town-only cells for last. Control: a human with coin at the same tile looks in the town first, as today.
3. A body without coin that stands in a town-only region still finds a cell (the rule is wrong if it finds none).
4. After the merge, in the daily world report: starved per kind in frontier_living_world.

## Related Tickets
- TCK-20261217-REGION-SEARCH-RECHECK-AND-LOOK-END-GAPS
- TCK-20261217-AREA-SEARCH-SECOND-KIND-NEEDS-POLICY-SIGHT-AND-BRAIN-CHOICE

## Related Docs
docs/mechanics/04_strategic_cognition.md

## Related Stored Artifacts
Trail: /mnt/data2/rpg-measure/goal-sweep/out_grazetrail1/head.out

## Related Code Areas
src/engine/search_cells.py; data/worlds/frontier_living_world/world.yaml (region_precedence)

## Assumptions / Open Questions
Measured, frontier_living_world seed 42: the body stands at (78,38), inside trading_hometown (town), near_forest and wolf_den (wild). LOC-08 precedence resolves the tile to trading_hometown, and the search takes that region's tier first. It holds hunger/search from t271 to t900, with no blocker. From t600 it walks x 45-76, y 12-36 (all inside the town), never past x=76. The cover is at (93,38), in wolf_den only.

## Durable state, lifecycle and clocks
To be decided with the design.

## Problem
A starving body sweeps a town for 600 ticks with food 15 tiles away.

## Approach
A design answer first, then one rule for every kind.

## Revert Path
Revert the PR.

## Implementation Notes
No code landed. Both forms tried on a520bef76's parent (8911eb54d), in `src/engine/search_cells.py`, and both reverted; the row keeps its marker.
- Tried 1, the plan as written (rings unchanged; for a body that does not keep coin, a cell whose centre a settlement region holds comes after the others of its tier): the cover is not taken by tick 900. The first tier of an unhomed body is built from the one region that holds it, here trading_hometown, so its cells are town cells and the order inside it barely moves.
- Tried 2, tried 1 plus: for a body with no coin, the tiers start from a wild region that holds its tile (smallest id) in place of the town: the cover is taken before tick 600, so the row's night assertion (all night charges 2) fails. The investigation measured tick 468 for this form.
- Open question for rpg-designer through rpg-planner: does the start region change for a body with no coin (the plan says the rings do not change, and then acceptance 1 is not met); and if it does, what should the row assert about ticks before 600.
- Left: the whole of item 4 and its rows (wolf, human with coin, coinless body in a town-only region). Wiring that worked for the order: wrap the sort key of `next_search_target` (a caller's `rank` inside the town flag), with `keeps_coin` from `src.engine.serves` and `settings.settlement_region_types`.

## Test Summary


## Files Changed


## Completion Summary

