---
status: historical
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261225-NO-REST-GOAL-CHOOSES-A-HOME-SO-AN-INTERRUPTED-REST-AT-HOME-IS-DROPPED
phase: done
date: 2026-12-25
tags: []
---

# TCK-20261225-NO-REST-GOAL-CHOOSES-A-HOME-SO-AN-INTERRUPTED-REST-AT-HOME-IS-DROPPED

## Title
A rest goal finds its bed by the service a place shows, so a home is a bed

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
files 4; src under 60 lines; layers 2

## Request Summary
Found while testing TCK-20261224-A-LODGED-BODY-STAYS-IN-BED-WITH-A-PRESSING-HUNGER-AND-AN-OPEN-WAY-TO-FOOD (rpg-planner 2026-12-25). Waits until after the scored brain.

## Scope
Lodging serves a rest at an inn or a home, but the sleep and recover goals and the adventure scorer only ever name the nearest inn. A body that leaves a home bed (to eat) has its suspended rest replaced by "rest where you stand" (ended SUPERSEDED_BY_TARGET) and never goes back.

## Out of Scope
The scored brain.

## Acceptance Criteria
1. Through the real kernel, a lodger in a home leaves to eat, goes back to that bed and the rest completes once. Control: rested before it leaves, it does not return.
2. The rule is the same for every kind a home serves.

## Related Tickets
- TCK-20261224-A-LODGED-BODY-STAYS-IN-BED-WITH-A-PRESSING-HUNGER-AND-AN-OPEN-WAY-TO-FOOD

overlap scan: 2 hits at most, none duplicate (the other need tickets of this batch, or other goals)

## Related Docs
- docs/mechanics/04_strategic_cognition.md (recovering goes only to a bed that is a way)

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261225-A-LODGER-THAT-GOT-UP-TO-EAT-DOES-NOT-GO-BACK-TO-ITS-REST/ (plan, investigation)

## Related Code Areas
- src/ai/goals/scorers.py, src/ai/goals/adventure_scorer.py, src/engine/building_services.py

## Assumptions / Open Questions
How a running world puts a body to bed in a home today (read, not run): the REST service covers inn and home, so a rest first executed on a tile in reach of a home takes its bed. Nothing chooses a home to walk to. Whether compiled worlds place homes near where bodies rest was not checked.

## Durable state, lifecycle and clocks
Not decided; existing project and objective records are involved.

## Problem
src/ai/goals/scorers.py:129 asks only for the nearest "inn", while src/engine/building_services.py:36 serves REST at an inn or a home.

## Approach
Decide whether the rest goals offer any building that admits the body, or a live rest keeps a destination that is still a way.

## Revert Path
Revert the commit.

## Implementation Notes
- Decided: `known_bed` takes the nearest known place whose sign shows REST (`known_places.known_rest_place`); a lodger's own building no longer has to be an inn. `BED_KINDS` is gone: `rest_in_place_update` reads `SERVICE_KINDS["REST"]`, the table the sign is written from.
- Tried and failed: nothing.
- Left: homes have no owner, so any person with coin for a bed is admitted and pays; no shipped world has a home. The kernel scenes with a home bed are in `tests/mechanic_scenarios/test_a_broken_rest_is_taken_up_again.py` (later commits).
- Moved pins: none seen.
- Changed old test: `test_a_home_is_not_an_inn_and_a_body...` is now `test_a_home_is_a_bed_by_its_sign...` (plan rule 4: a home is a bed).
## Test Summary
- `tests/unit/engine/test_a_bed_is_chosen_from_known_places.py`; the home bed rows of `tests/mechanic_scenarios/test_a_broken_rest_is_taken_up_again.py`.

- Wide run on 6b33bf44a with main 15252e3c7 (tests/unit, integration, mechanic_scenarios, api, visual_assets, architecture, cli, tools, not slow): 33,393 passed, 10 failed. Three were pins of the removed need (repaired, pass); six pass when run alone; `test_bravery_quartile_combat_rate_2x` is red on main.

## Files Changed
- src/ai/goals/ways.py, src/engine/known_places.py, src/engine/tactical_rest.py

## Completion Summary
A rest goal finds its bed by the service a place shows, so a home is a bed like an inn. No shipped world has a home yet, and homes have no owner.
