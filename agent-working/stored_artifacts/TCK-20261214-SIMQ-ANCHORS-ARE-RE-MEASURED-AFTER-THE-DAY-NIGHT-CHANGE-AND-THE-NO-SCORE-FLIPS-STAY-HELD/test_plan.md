---
status: historical
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261214-SIMQ-ANCHORS-ARE-RE-MEASURED-AFTER-THE-DAY-NIGHT-CHANGE-AND-THE-NO-SCORE-FLIPS-STAY-HELD
artifact_type: test_plan
phase: done
date: 2026-12-14
tags: [simulation-quality, calibration, corpus]
---

# Test plan

Written at close.

- No code changes; the changed file is a fixture.
- Run `tests/simulation_quality`, `tests/tools` and the other test files that read `grade_anchors.json` on the branch head.
- The anchor comparisons skip without `data/calibration/`; the q3 runs are the measurement behind the values, and these tests check the fixture's shape and its readers.
