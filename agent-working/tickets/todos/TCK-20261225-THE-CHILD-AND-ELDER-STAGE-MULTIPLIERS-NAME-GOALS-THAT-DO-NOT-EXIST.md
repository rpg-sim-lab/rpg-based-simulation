---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261225-THE-CHILD-AND-ELDER-STAGE-MULTIPLIERS-NAME-GOALS-THAT-DO-NOT-EXIST
phase: open
date: 2026-12-25
tags: [lifecycle]
---

# TCK-20261225-THE-CHILD-AND-ELDER-STAGE-MULTIPLIERS-NAME-GOALS-THAT-DO-NOT-EXIST

## Title
The child and elder stage multipliers name goals that do not exist, so neither is held back from fights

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
files 9; src 1-50; layers 2

## Request Summary
`LifeStageService.get_goal_multipliers` is applied to goal scores by `score.kind`. Its `exploration` and `combat` rows match no `GoalKind`, so a child's exploration is not raised and neither children (0.2) nor elders (0.5) are held back from fights. `social`, `fatigue` and `harvesting` work. Read from source, nothing run. rpg-planner ruled: its own small PR, after scored brain PR 2 and before the life-stages data work.

## Scope
1. The goal table is keyed by `GoalKind` members. `exploration` becomes `ADVENTURE_ROUTE` and `CURIOSITY`; `combat` leaves the table.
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

## Related Code Areas
src/ai/life_stage.py; src/ai/score_modifiers.py

## Assumptions / Open Questions
- 2026-12-26 (rpg-planner, read from source on main 489584183): a factor in the goal table alone would not hold a child back. The tactical pass bids a chosen fight from `engage_motive` directly and never sees the goal table. So the factor sits in the motive.
- A hunt for food bids the hunger project's score, not the motive, so hunting is unchanged.
- Kept aside for the first worker on u24; the lead says when it may start.

## Durable state, lifecycle and clocks
None new.

## Problem
Two rows of the stage table match no goal.

## Approach
Key the table by goal kind members.

## Revert Path
Revert the PR.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
