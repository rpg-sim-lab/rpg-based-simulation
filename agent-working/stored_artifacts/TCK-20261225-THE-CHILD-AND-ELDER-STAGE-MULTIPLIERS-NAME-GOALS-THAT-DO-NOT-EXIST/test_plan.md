---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261225-THE-CHILD-AND-ELDER-STAGE-MULTIPLIERS-NAME-GOALS-THAT-DO-NOT-EXIST
artifact_type: test_plan
date: 2026-12-26
tags: []
---

# Test plan: children and elders start fewer fights

Written at close by the worker, from the plan, the review and the test runs.

## By acceptance criterion
1. `tests/unit/ai/test_life_stage_goal_multipliers.py`: every key of the table, for every stage, is a goal kind.
2. `tests/mechanic_scenarios/test_a_child_starts_fewer_fights_through_kernel.py`: child and elder against an equal adult, and the child factor set to 1 as control.
3. Same file: a child that is hit runs or strikes back. These guard unchanged behaviour and pass with and without the change.
4. PR body: written by rpg-planner.

## Also
Unit tests for the motive by life stage, the schema refusals, and an elder's reported answer equal to an adult's.

## Result
Queue job q883 on f96aea68cc35257b1cf278f38bf6711e34196097: 5865 passed, 3 skipped, 0 failed; mypy 0 on 8 files.
Earlier q878 on cb22a99c788fb97b5baaff7b7ca1b31c701bb6fa: 1771 passed, 2 failed (a new wolf scene whose setup never held; replaced by a goblin).
