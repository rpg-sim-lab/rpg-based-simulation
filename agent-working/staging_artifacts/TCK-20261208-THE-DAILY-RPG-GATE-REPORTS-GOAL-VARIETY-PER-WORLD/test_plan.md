---
status: active
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261208-THE-DAILY-RPG-GATE-REPORTS-GOAL-VARIETY-PER-WORLD
artifact_type: test_plan
phase: open
date: 2026-12-12
tags: [testing, cognition]
---

# test_plan for TCK-20261208-THE-DAILY-RPG-GATE-REPORTS-GOAL-VARIETY-PER-WORLD

- AC3: `tests/unit/tools/test_rpg_gate_cognition.py` (own issue created once, post once, post the return, a no-data world posted in and out, no baseline posts nothing, errors exit 0, no-data reasons, the real tool on a small replay).
- Workflow shape: `tests/static/test_ci_rpg_gate_workflow_shape.py`.
- AC1, AC2: the dispatch run, against main's scheduled run of the same simulation code.
- AC4: rpg-planner's review of the baseline's run id and sha.
