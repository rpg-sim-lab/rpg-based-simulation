---
status: historical
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261212-A-MEAT-EATER-SEES-FOOD-ON-A-MEATLESS-CARCASS-AND-AN-OFF-CENTRE-MARK-IS-PAST-THE-PROBE-DISTANCE
phase: done
date: 2026-12-12
tags: []
---

# TCK-20261212-A-MEAT-EATER-SEES-FOOD-ON-A-MEATLESS-CARCASS-AND-AN-OFF-CENTRE-MARK-IS-PAST-THE-PROBE-DISTANCE

## Title
A meat-only eater sees food on a carcass that holds no meat, and an off-centre search mark's far corner is past the probe's distance

## Status
DONE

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

None new.

## Problem

A meat eater walked to a carcass that held nothing it eats, because any food on it counted. A search mark off the centre of a cell could call ground searched that the body had not seen.

## Approach

A carcass shows food by what the seeing body eats, the same choice the eating step makes. A cell counts as searched only when its corners are within the distance the senses were asked about.

## Revert Path

Revert the PR.

## Implementation Notes

Commit `04966a25512e2e640d35195d846bc8c7c261d7a2`.

- Decided: a carcass shows food by the seeing body's diet (`appraisal.first_meal`, the meal the eating action takes), so `carcass_sign` now takes the body. A centred search cell is full only when every corner of the whole cell is within `search_cell_tiles` of the snapped target.
- Tried and failed: the first off-centre unit test blocked one tile only and the target snapped to a corner-favourable tile; it now blocks a row so the snap is fixed.
- Left to do: docs (rpg-planner).
- Moved pins: none seen in the runs listed under Test Summary.
- Changed old tests, each with its rule: `test_known_places_gone_and_carcass_sign.py` ("any food item counts" is now "what this body's diet takes", PERC-02/SURV-06); `test_hunt_steps.py` and `test_loot_respects_the_food_taboos.py` pass the seeing body to `carcass_sign` (signature only).

## Test Summary

Scene 6 (two tests) in `test_a_hungry_hunter_goes_after_the_prey_it_senses.py`; unit tests in `test_search_cells.py` and `test_known_places_gone_and_carcass_sign.py`. Counts for the whole batch are in the other ticket of this batch.

## Files Changed

- src/engine/appraisal.py (`first_meal`), src/engine/known_places.py (`carcass_sign`), src/engine/search_cells.py
- docs: ch04, divergence 2.383, TOWN-205

## Completion Summary

A meat eater passes by a carcass without meat for it, and a cell is marked searched only when it was. The two limit lines in ch04 are gone.
