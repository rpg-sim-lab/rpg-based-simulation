---
status: historical
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261224-THE-SCORE-A-BODY-KEEPS-ON-ITS-CURRENT-GOAL-IS-THIS-PASSS-SCORE
artifact_type: test_plan
phase: done
date: 2026-12-24
tags: [cognition]
---

# TCK-20261224-THE-SCORE-A-BODY-KEEPS-ON-ITS-CURRENT-GOAL-IS-THIS-PASSS-SCORE: test plan

## Proof Plan
- AC1, AC4: patch and merge unit tests in tests/unit/strategic/test_current_project_keeps_live_score.py.
- AC2: one parametrised test over the returns after scoring, plus the empty return; the worker fast path separately.
- AC3: a ProjectKind project and an unchanged score write nothing.
- AC5: tests/mechanic_scenarios/test_a_hungry_walkers_goal_score_rises_with_its_hunger.py, real kernel, with a control on an adventure project.
- level: unit and scenario.
- proof kind: behaviour tests with a control.
- oracle source: the ticket's AC1 to AC5 and ch04 "Project Switching Compares Live Scores".
- expected effect: the stored score of a current goal project follows this pass's utility; other projects and fields do not change.
- selected commands: pytest tests/unit/strategic/test_current_project_keeps_live_score.py tests/mechanic_scenarios/test_a_hungry_walkers_goal_score_rises_with_its_hunger.py
