---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261212-A-MEAT-EATER-SEES-FOOD-ON-A-MEATLESS-CARCASS-AND-AN-OFF-CENTRE-MARK-IS-PAST-THE-PROBE-DISTANCE
phase: open
date: 2026-12-12
tags: []
---

# TCK-20261212-A-MEAT-EATER-SEES-FOOD-ON-A-MEATLESS-CARCASS-AND-AN-OFF-CENTRE-MARK-IS-PAST-THE-PROBE-DISTANCE

## Title
A meat-only eater sees food on a carcass that holds no meat, and an off-centre search mark's far corner is past the probe's distance

## Status
OPEN

## Tier
standard

## Type
bug

## Priority
P2

## Request Summary
Two older defects found by the fresh-eyes review of TCK-20261211-THE-SEARCH-PROBE-CARCASS-FOOD-SIGN-AND-LODGER-MARKS-MATCH-WHAT-THE-BODY-CAN-SENSE and ruled out of that PR by rpg-planner (2026-12-12). Found by reading the code at e9c7189ba; neither was executed.
1. `carcass_sign` shows food for any food item on the body. `_usable_carcass` checks the dead kind's meat and the subject's `raw_meat` diet but never the items, and `corpse_meal` needs an item the body can eat. A carcass with, say, bread and no meat left therefore draws a meat-only eater, the meal returns nothing (SOURCE_DEPLETED), and a re-sight writes `food_visible` again until the corpse decays.
2. A proximity mark may be written within `search_mark_tiles` of the cell's snapped target. With cell (3,3), the centre tile (28,28) blocked and the snap at (29,28), a body at (31,28) marks the cell, and the far corner (24,24) is 11 Manhattan tiles away. The probe asks at 10, and `is_partial_mark` is False, so a food miss there would count as `unexplained` (a hard bar).

## Scope
A failing test for each, then the fix. Name the gate-world effect of each.

## Out of Scope
The perception gate itself; engine optimisation.

## Acceptance Criteria
- A meat-only eater does not choose a carcass whose only food it cannot eat.
- No non-PARTIAL mark has a corner farther from the marking body than the distance the probe asked about.
- Bible 04 limit lines citing this ticket are removed.

## Related Tickets
- TCK-20261211-THE-SEARCH-PROBE-CARCASS-FOOD-SIGN-AND-LODGER-MARKS-MATCH-WHAT-THE-BODY-CAN-SENSE

## Related Docs
- docs/mechanics/04_strategic_cognition.md

## Related Stored Artifacts
- none

## Related Code Areas
- src/engine/known_places.py, src/engine/search_cells.py, src/domain/core_actions.py

## Assumptions / Open Questions
Whether the sign should record the food class, or the reader should judge it, is a design choice for planning.

## Durable state, lifecycle and clocks
To be settled in the plan (a per-class food sign would be durable).

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
