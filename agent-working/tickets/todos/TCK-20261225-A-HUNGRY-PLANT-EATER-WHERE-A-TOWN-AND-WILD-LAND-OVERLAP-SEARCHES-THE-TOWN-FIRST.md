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
A searcher looks first where its kind's food can be, judged from what it knows (its ways to eat, the land it perceives), for every kind. No town exception and no grazer case. Design question for rpg-designer first; no code yet.

## Out of Scope
The walk to the town centre (TCK-20261209-TOWN-RETURN-SCORES-BODIES-THAT-HAVE-NO-USE-FOR-A-TOWN).

## Acceptance Criteria
1. The row `test_night_graze_a_grazer_with_cover_fifteen_tiles_off_holds_too_dark_until_dawn_and_then_finds_it` is green and its marker removed.
2. One other kind with a different way to eat passes the same shape, with a control.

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

