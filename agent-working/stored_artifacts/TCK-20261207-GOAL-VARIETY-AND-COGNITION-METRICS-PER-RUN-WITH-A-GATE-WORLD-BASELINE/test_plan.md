---
status: active
layer: observability
authority: P2
audience: agent
ticket_id: TCK-20261207-GOAL-VARIETY-AND-COGNITION-METRICS-PER-RUN-WITH-A-GATE-WORLD-BASELINE
artifact_type: test_plan
tags: []
---

# Test plan

tests/tools/test_cognition_metrics.py: goal time against an independent read of the real A1 fixture; synthetic replays for next-goal, clear, death, literal none, unknown kinds, variety, directives; state metrics; within-kind spread; byte stability; exit 2; no src import.

## Added (2026-12-07)

- Removing the null fields from the real chunk changes no share.
- Movement purpose is separate from goal time; a target clear touches no goal.
- The two synthetic clear/literal-none cases are restated on project writes.

## Added later (2026-12-07)

- Created-vs-current: an independent read of the real chunk, and a synthetic never-current project.
- Refactor proof: same tests, and byte comparison of both report files on the held replay.
