---
status: historical
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261225-A-LODGER-THAT-GOT-UP-TO-EAT-DOES-NOT-GO-BACK-TO-ITS-REST
phase: done
date: 2026-12-25
tags: []
---

# TCK-20261225-A-LODGER-THAT-GOT-UP-TO-EAT-DOES-NOT-GO-BACK-TO-ITS-REST

## Title
A body that got up still tired goes back to bed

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
Cut from TCK-20261224-A-LODGED-BODY-STAYS-IN-BED-WITH-A-PRESSING-HUNGER-AND-AN-OPEN-WAY-TO-FOOD (rpg-planner 2026-12-25). Comes after the scored brain, which decides how the next goal is chosen.

## Scope
The choice of the next goal after the meal: a suspended rest with sleep debt still high is resumed or chosen again.

## Out of Scope
Getting up to eat (done by the source ticket). Homes as a rest place (TCK-20261225-NO-REST-GOAL-CHOOSES-A-HOME-SO-AN-INTERRUPTED-REST-AT-HOME-IS-DROPPED).

## Acceptance Criteria
1. Through the real kernel, a lodger leaves to eat, goes back to its bed and the rest completes once. Control: rested before it leaves, it does not return.
2. The rule is the same for every kind.

## Related Tickets
- TCK-20261224-A-LODGED-BODY-STAYS-IN-BED-WITH-A-PRESSING-HUNGER-AND-AN-OPEN-WAY-TO-FOOD

overlap scan: 2 hits at most, none duplicate (the other need tickets of this batch, or other goals)

## Related Docs
- docs/mechanics/04_strategic_cognition.md

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261225-A-LODGER-THAT-GOT-UP-TO-EAT-DOES-NOT-GO-BACK-TO-ITS-REST/ (plan, investigation)

## Related Code Areas
- src/ai/goals/, src/strategy/

## Assumptions / Open Questions
Why the human resumes and the goblin does not is not established.

## Durable state, lifecycle and clocks
No new record. A rest set aside ends as completed once the body is up and under the start line of 20 (data); its time limit runs only while the body is up.

## Problem
Traced 2026-12-25 on inn beds, same start and meal: the human resumes its rest (back in bed by tick 70, debt falling about 0.1 a tick, so it would complete near tick 410). For the goblin a town_return project takes over at tick 60; the rest stays SUSPENDED, ends SUSPENSION_EXPIRED at tick 220, and the body is still in town at tick 302. On a home bed the human's rest ended SUPERSEDED_BY_TARGET at tick 180, replaced by resting on the ground.

## Approach
The pull to town counts hunger, pack and wounds, never tiredness: a town centre gives no sleep. A body that is up with a sleep debt of 20 or more goes back to bed; under 20 its set-aside rest is completed.

## Revert Path
Revert the commit.

## Implementation Notes
- Decided: the return to town counts hunger, pack and wounds, no sleep debt (`TownScorer`). The start line of 20 is data (`rest_start_debt`, `SLEEP_DEBT.start_line`). A SUSPENDED rest of a body that is up with a debt under it is written COMPLETED in the expiry pass (`rests_finished_up`), without an `ended_by`, like the other completed rests.
- Scenes: human and goblin, inn and home, debt 40 (up, a meal, back in the same bed, one completed rest) and control debt 15.
- Changed old test: `test_town_scorer_bridge` expected the sleep debt in the town's score (59); now 49.5.
- Checks on the whole step: 6,547 passed (units of strategic, ai, engine, content; the rest, sleep, lodging, bed, town and hunger scenes), then the changed test.
- Moved pins: none seen; no whole world was run.
## Test Summary
- `tests/mechanic_scenarios/test_a_broken_rest_is_taken_up_again.py`.
- SimQ: no scorer reads this yet; the sleep ledger records each sleep and the strategic events record each end of a project.

- Wide run on 6b33bf44a with main 15252e3c7 (tests/unit, integration, mechanic_scenarios, api, visual_assets, architecture, cli, tools, not slow): 33,393 passed, 10 failed. Three were pins of the removed need (repaired, pass); six pass when run alone; `test_bravery_quartile_combat_rate_2x` is red on main.

## Files Changed
- src/ai/goals/scorers.py, src/strategy/resting_in_place.py, src/engine/sleep_debt.py, src/content/schema.py, data/content/strategy/activity_settings.yaml, src/systems/strategic_systems/intelligence.py

## Completion Summary
A body that gets up to eat and is still tired goes back to its bed, and the rest completes once. One that slept enough does not return. Tiredness no longer pulls a body to the town centre, where there is no sleep.
