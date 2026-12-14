---
status: historical
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261208-THE-DAILY-RPG-GATE-REPORTS-GOAL-VARIETY-PER-WORLD
artifact_type: test_plan
phase: done
date: 2026-12-12
tags: [testing, cognition]
---

# test_plan for TCK-20261208-THE-DAILY-RPG-GATE-REPORTS-GOAL-VARIETY-PER-WORLD

- AC3: `tests/unit/tools/test_rpg_gate_cognition.py` (own issue created once, post once, post the return, a no-data world posted in and out, no baseline posts nothing, errors exit 0, no-data reasons, the real tool on a small replay).
- Workflow shape: `tests/static/test_ci_rpg_gate_workflow_shape.py`.
- AC1, AC2: the dispatch run, against main's scheduled run of the same simulation code.
- AC4: rpg-planner's review of the baseline's run id and sha.

## Proof Plan

Written at close (2026-12-13) from the tests and runs that happened; the plan above is the one written before implementation.

| criterion | level | proof kind | oracle source | expected effect | selected commands |
|---|---|---|---|---|---|
| 1 | CI dispatch | job and step timings of one run | ticket AC1 | added steps cost seconds, not minutes | `gh api .../actions/runs/49039252896/jobs` |
| 2 | CI dispatch | documents and finding rows compared with a control run | main's scheduled run 49025027723 of the same simulation code | no validity row differs | `gh run download` of both runs, then a JSON comparison |
| 3 | unit | example tests on fixture jsons with a fake issue client | ticket AC3 | posts once per change, exits 0 on errors | `pytest tests/unit/tools/test_rpg_gate_cognition.py` |
| 4 | review | owner-domain review | rpg-planner | provenance accepted | none |
