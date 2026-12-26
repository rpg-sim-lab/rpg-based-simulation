---
status: active
layer: observability
authority: P1
audience: agent
ticket_id: TCK-20261225-COUNT-THE-WINNING-GOAL-AND-TIME-SAVED-MOMENTS-BEFORE-AMBITIONS
artifact_type: test_plan
tags: []
date: 2026-12-26
phase: open
---

# Test plan

Written at close, not before the code.

- `tests/tools/test_goal_baseline_recording.py`, `test_goal_baseline_report.py`, `test_goal_baseline_timing.py`: the recording and the arithmetic of the tools.
- Host job q664: each world's final state hash compared with and without the recording; one saved moment loaded and ticked on both versions.
- Host job q668: 4,800 ticks timed for the sixty-day estimate.
- No `src/` change, so no scenario run or pin.
