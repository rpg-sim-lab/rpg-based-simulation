---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261225-THE-CHILD-AND-ELDER-STAGE-MULTIPLIERS-NAME-GOALS-THAT-DO-NOT-EXIST
phase: done
date: 2026-12-25
tags: [lifecycle]
---

# TCK-20261225-THE-CHILD-AND-ELDER-STAGE-MULTIPLIERS-NAME-GOALS-THAT-DO-NOT-EXIST

## Title
The child and elder stage multipliers name goals that do not exist, so neither is held back from fights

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
files 9; src 1-50; layers 2

## Request Summary
`LifeStageService.get_goal_multipliers` is applied to goal scores by `score.kind`. Its `exploration` and `combat` rows match no `GoalKind`, so a child's exploration is not raised and neither children (0.2) nor elders (0.5) are held back from fights. `social`, `fatigue` and `harvesting` work. Read from source, nothing run. rpg-planner ruled: its own small PR, after scored brain PR 2 and before the life-stages data work.

## Scope
1. The goal table is keyed by `GoalKind` members. `exploration` becomes `CURIOSITY` (not `ADVENTURE_ROUTE`: that score already reaches 100, and times 1.5 it would beat every need); `combat` leaves the table.
2. The wish to START a fight is turned down by life stage in the one place that wish is computed (`engage_motive`), from a new data row, so the goal and the tactical choice read the same number.
3. The answer to a threat is not touched: a child that is hit still flees or strikes back.
Steps, files and tests: `agent-working/stored_artifacts/TCK-20261225-THE-CHILD-AND-ELDER-STAGE-MULTIPLIERS-NAME-GOALS-THAT-DO-NOT-EXIST/plan.md`.

## Out of Scope
Moving the multipliers to data. The unused names in `PersonalityService.get_goal_modifiers` (cognition clean-up C0, D-a). Life stages per species.

## Acceptance Criteria
1. Every key of the table is a goal kind (unit test).
2. Real kernel: a child beside an enemy does not take a fight an equal adult takes.
3. Real kernel: a child that is attacked still defends itself or flees; "avoid fighting" never means "stands still".
4. The PR body says children and elders now start fewer fights.

## Related Tickets
- TCK-20261225-LIFE-STAGES-ARE-DECLARED-PER-SPECIES-AND-FOUNDERS-START-AT-SPREAD-AGES

## Related Docs
docs/mechanics/04_strategic_cognition.md

## Related Stored Artifacts
`agent-working/stored_artifacts/TCK-20261225-THE-CHILD-AND-ELDER-STAGE-MULTIPLIERS-NAME-GOALS-THAT-DO-NOT-EXIST/` (plan.md, investigation.md, test_plan.md)

## Related Code Areas
src/ai/life_stage.py; src/ai/score_modifiers.py

## Assumptions / Open Questions
- 2026-12-26 (rpg-planner, read from source on main 489584183): a factor in the goal table alone would not hold a child back. The tactical pass bids a chosen fight from `engage_motive` directly and never sees the goal table. So the factor sits in the motive.
- A hunt for food bids the hunger project's score, not the motive, so hunting is unchanged.
- First background worker on u24 (#1093 8094049737).

## Durable state, lifecycle and clocks
None new.

## Problem
Two rows of the stage table match no goal.

## Approach
Key the table by goal kind members.

## Revert Path
Revert the PR.

## Implementation Notes
- `decision_settings.yaml` carries `engage_motive_life_stage_factor`; `engage_motive` is `fight_wish` (bravery, stamina) times the body's factor. An answer to a danger report starts from `fight_wish`, since it has its own life-stage factor. The goal table is keyed by `GoalKind`; its `combat` rows are gone and `exploration` became `CURIOSITY`.
- The factor also applies to a fight the body chose and is already in, so a child or an elder breaks off such a fight earlier.
- Limit: a very brave child still starts a fight with an equal (from about bravery 0.9 at safety 0.5, about 0.6 at safety 0).
- The life-stage row's shape and check are in `src/content/life_stage_factors.py`, shared with the danger settings (`schema.py` is at its line cap).
- Limit (rpg-planner): a child still strikes a clearly weaker chosen enemy close by, since its share of the near danger (about 7.5) plus the motive 16 passes the floor of 20. Acceptance 2 is about an equal enemy.
- Accepted limit: with a report held and the attacker in view, an elder may walk to the reported place instead of turning to the attacker.

## Test Summary
- New: the key check of the goal table; the motive by life stage; the schema refusals; an elder's reported answer equals an adult's; scenes in `test_a_child_starts_fewer_fights_through_kernel.py` (child and elder against adult, child against the factor at 1; a hit child runs or strikes back).
- The hit-child scenes guard behaviour this change leaves alone, so they pass with and without it.
- Run results: q883 on f96aea68cc35257b1cf278f38bf6711e34196097: 5865 passed, 3 skipped, 0 failed; mypy 0 on 8 files.

## Files Changed
- `data/content/strategy/decision_settings.yaml`
- `src/content/life_stage_factors.py`, `src/content/schema.py`, `src/content/decision_settings.py`
- `src/core/decision_bids.py`, `src/engine/decision/motive.py`, `src/ai/life_stage.py`, `src/ai/goals/scorers.py`
- `tests/unit/engine/test_danger_reports.py`
- `tests/unit/ai/test_life_stage_goal_multipliers.py`, `tests/unit/content/test_decision_settings.py`, `tests/unit/core/test_decision_bids.py`, `tests/unit/engine/decision/test_strike_candidates.py`
- `tests/mechanic_scenarios/test_a_child_starts_fewer_fights_through_kernel.py`
- `docs/mechanics/04_strategic_cognition.md`, `docs/guidelines/intentional_divergences.md`

## Completion Summary
The goal table is keyed by goal kinds, and a data row turns down the wish to start a fight for children (0.2) and elders (0.5). Children are more curious. The answer to a threat is unchanged.
