---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261225-THE-CHILD-AND-ELDER-STAGE-MULTIPLIERS-NAME-GOALS-THAT-DO-NOT-EXIST
artifact_type: investigation
date: 2026-12-26
tags: []
---

# Investigation: stage multipliers that match no goal

Written at close by the worker, from the plan, the review and the test runs.

## Why the two rows matched nothing
`LifeStageService.get_goal_multipliers` was keyed by free names. The score step looks a factor up by the goal's kind. `exploration` and `combat` are not goal kinds, so those rows never applied.

## Why the factor sits in the motive
The tactical pass bids a chosen fight from `engage_motive` directly and never reads the goal table. A factor in the table alone would not have held a child back.

## Who reads the motive
- The engage goal.
- A chosen strike, including one already under way, so a child or an elder breaks off such a fight earlier.

The answer to a danger report must not read it: it has its own life-stage factor, so it starts from `fight_wish`. The review found that an elder's reported answer was otherwise halved; fixed.

## Adventure score
The review found that 1.5 on a child's adventure score could pass every need. That row was dropped; only curiosity is raised.
