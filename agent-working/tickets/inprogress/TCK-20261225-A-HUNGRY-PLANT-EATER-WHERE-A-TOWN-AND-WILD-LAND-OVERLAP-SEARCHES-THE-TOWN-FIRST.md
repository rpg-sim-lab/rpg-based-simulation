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
- Decided (rpg-planner, 2027-01-02): for a body that does not keep coin, the rings start from ALL wild regions that hold its tile (homed: its home's tile), else the one `_start_region` gives, and inside a tier the town cells come last. Both in `src/engine/search_cells.py` (`_search_start`, `_town_cells_last`). The tiers and `_area_regions` use the same start. A caller's `rank` (curious walks) stays inside the town flag. `look_open` compares whole tiers, so the order inside a tier does not reach it. A look in a told region (`next_cell_in_region`) is unchanged.
- Tried and failed: town cells last with the rings unchanged (cover never taken by tick 900); tiers from only one wild region (rejected by the ruling).
- Acceptance 1 under a new name: `test_night_graze_a_grazer_with_cover_fifteen_tiles_off_leaves_it_until_starving_and_then_finds_it`, marker removed. Changed old row, rule: the night rule (a starving body searches at the short night reach), so "not taken before hunger reached `search_night_hunger_line`" replaces "not taken before dawn".
- Seen failing before the change: the scene row, the wolf row (both wild regions, town cells last) and the homed row. The human-with-coin row and the town-only row are guards and pass before and after.
- Moved pins: none measured (no world report or measurement run on this host).
- Finding, not changed: `test_a_finished_goal_is_followed_in_the_kernel.py`, the two `small_plant_eater-43` rows, fail on this branch with and without item 4. They pass when `_uses_town` is set back to not asking `keeps_coin` (87b6cd616, TCK-20261225-A-WILD-BODY-PLACED-ON-TOWN-GROUND-IS-TREATED-AS-A-TOWN-RESIDENT): the setup expects the hurt plant eater's twin to hold a goal.
- Left: that finding; Bible ch04, divergences and parity (plan step 3); acceptance 4 (daily world report).
- Decided (rpg-designer, 2027-01-02, after review): a body that keeps no coin is helped by no building, also one whose sign shows no service (town hall, healer hut), so the first search step never sends it to one (`_can_help_now`, `src/ai/goals/opening_steps.py`).
- Seen failing before this change: wolf and small plant eater took a known town hall as their first target.
- Changed old tests (rule of 2027-01-02, above): the two rule-0 rows of `test_search_step.py` that walked a wolf to a known smithy use a broke human; no assertion changed. Moved pins: none measured.

## Test Summary
`tests/unit/strategic` and `tests/unit/ai`: 1633 passed. `test_search_cells.py` and `test_grazing_on_plant_cover.py`: 68 passed. Search, curious-walk and errand scene and unit files by name: 349 passed, 2 failed (the finding above).

## Files Changed
- `src/engine/search_cells.py`
- `tests/unit/engine/test_search_cells.py`, `tests/mechanic_scenarios/test_grazing_on_plant_cover.py`

## Completion Summary

