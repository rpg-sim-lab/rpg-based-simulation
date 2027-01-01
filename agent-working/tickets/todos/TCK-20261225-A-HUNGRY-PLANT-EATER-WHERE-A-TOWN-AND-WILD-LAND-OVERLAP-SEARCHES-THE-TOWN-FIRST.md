---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261225-A-HUNGRY-PLANT-EATER-WHERE-A-TOWN-AND-WILD-LAND-OVERLAP-SEARCHES-THE-TOWN-FIRST
phase: open
date: 2026-12-25
tags: []
---

# TCK-20261225-A-HUNGRY-PLANT-EATER-WHERE-A-TOWN-AND-WILD-LAND-OVERLAP-SEARCHES-THE-TOWN-FIRST

## Title
A hungry plant eater standing where a town and wild land overlap searches the town first and does not reach the cover beside it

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
files 6; src medium; layers 1

## Request Summary
Found on the night-graze scene once the walk to town was removed (probe q579, head 7d5f3fb80): the search starts and runs, and never reaches food 15 tiles from the start.

## Scope
A searcher looks first where its kind's food can be, judged from what it knows (its ways to eat, the land it perceives), for every kind. No town exception and no grazer case.

rpg-designer's rule (2027-01-01, read on main after #1539, nothing run): **a place counts only for what it can give this body.**
1. "A town can feed it" is the existing question `keeps_coin(body)`: it can buy, sell or earn there. No kind, no new list.
2. Overlap counts as wild. For this rule a tile is town land only if every region that holds it is of a settlement type (`settlement_region_types`). The body at (78,38) therefore stands on wild land too: its first tier is made from the wild regions there (near_forest, wolf_den), not from the one region that wins the tile. A tile that lies only in a town starts from that.
3. For a body no town can feed, town-only cells come after all other cells of its whole search area, whatever the ring. Last, not never: what it sees on the way it still takes. A wolf in the middle of a town walks out first.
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


## Test Summary


## Files Changed


## Completion Summary

