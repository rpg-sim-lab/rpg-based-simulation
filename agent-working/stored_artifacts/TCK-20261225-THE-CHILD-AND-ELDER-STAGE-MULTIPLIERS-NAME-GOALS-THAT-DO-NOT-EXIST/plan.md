---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261225-THE-CHILD-AND-ELDER-STAGE-MULTIPLIERS-NAME-GOALS-THAT-DO-NOT-EXIST
artifact_type: plan
date: 2026-12-26
tags: []
---

# Plan: children and elders start fewer fights, and children are more curious

Written by rpg-planner from source on main 48958418380d21e3043f036c8c44a274d4ed6d37. Nothing was run.

## What is wrong
`LifeStageService.get_goal_multipliers` returns names that match no goal: `exploration` and `combat`. The score step looks the factor up by the goal's kind, so those two rows never apply.

## What will be true
| | child | adult | elder |
|---|---|---|---|
| wish to start a fight | x 0.2 | x 1 | x 0.5 |
| adventure and curiosity goals | x 1.5 | x 1 | x 1 |
| social, fatigue, harvesting | as today | as today | as today |
| fleeing, or striking back at a threat | as today | as today | as today |

## Steps
1. `data/content/strategy/decision_settings.yaml`: add `engage_motive_life_stage_factor: {CHILD: 0.2, ADULT: 1.0, ELDER: 0.5}` with one comment line. Same three keys and shape as `life_stage_answer_factor` in the danger settings.
2. `src/content/schema.py`, `DecisionSettingsDefinition`: the field, exactly the keys CHILD, ADULT and ELDER, each in [0, 1]. Copy the danger settings' check, or share one helper if the module length limit allows.
3. `src/core/decision_bids.py`, `BidRules`: the field as a read-only mapping. `motive_for_engaging` takes the factor as an argument and multiplies its result; it stays pure.
4. `src/engine/decision/motive.py`, `engage_motive`: pass the factor of `entity.identity.life_stage`. It is the only production caller.
5. `src/ai/life_stage.py`: key the table by `GoalKind`. Remove both `combat` rows. `exploration: 1.5` becomes `ADVENTURE_ROUTE: 1.5` and `CURIOSITY: 1.5`. If importing `GoalKind` there breaks an import contract, stop and ask.
6. `docs/mechanics/04_strategic_cognition.md`: two or three sentences where the engage motive is described. `docs/guidelines/intentional_divergences.md`: one entry; ask rpg-planner for its number. `docs/mechanics/content_usage_matrix.md` only if its test asks for it.

## Do not
- Do not touch `answer_bids`, `_strike_inputs`, any threat reading, or the floor.
- Do not move the other goal multipliers to data.
- Do not add a check for a kind, a role or a species.

## Tests
- Unit: every key of `get_goal_multipliers`, for every stage, is a `GoalKind`. Fails before the change.
- Unit: `engage_motive` for the same body as child, adult and elder is 0.2, 1 and 0.5 of the adult's.
- Unit: the schema refuses a missing stage, an unknown stage and a factor above 1.
- Scene, real kernel through `run_with_control` (`tests/helpers/scenario.py`), two kinds that fight on sight (one person kind, one other): an equal adult picks the fight, the child does not. The control is the adult. The final result asserted is who has struck.
- Scene: a child that is being hit flees when it has a way out and strikes back when cornered. It never stands still. Start from `test_a_cornered_body_answers_a_hit_from_beyond_its_reach_through_kernel.py`.
- Mutant to try: factor 1.0 for CHILD must turn the first scene red.

## Expected side effects
The catalog fingerprint moves, and with it the pins that hold it. World hashes move only where a child or an elder lives. Re-pin nothing silently: list each moved pin with its cause and send the list to rpg-planner.

With these numbers a child with a full bravery trait and full stamina wants a fight at 20, exactly the floor; every other child is below it. That is the motive alone: a chosen strike also carries the body's share of the enemy's danger, so a child still strikes a clearly weaker chosen enemy close by (about 7.5 + 16). An elder wants it at 20 to 50.

## Check of the design
No new durable state, no new shared mechanism, no seam between domains: `Design-fit: not triggered, because it adds one data row to an existing settings record`. Future readers: life stages per species may replace the three keys by the species' own row; that changes one lookup.

## PR body
- Say that children and elders now start fewer fights.
- `Watch: fights started by children and elders. Wrong if: a child under attack stands still, or grown hunters stop hunting.`

## Revert
Revert the merge commit.
