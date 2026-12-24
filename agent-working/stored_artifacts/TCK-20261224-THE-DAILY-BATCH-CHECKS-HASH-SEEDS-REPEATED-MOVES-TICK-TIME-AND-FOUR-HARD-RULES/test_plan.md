---
status: active
layer: testing
authority: P1
audience: agent
artifact_type: test_plan
ticket_id: TCK-20261224-THE-DAILY-BATCH-CHECKS-HASH-SEEDS-REPEATED-MOVES-TICK-TIME-AND-FOUR-HARD-RULES
date: 2026-12-24
tags: [testing]
---

# Test plan

## Proof Plan

- Level: unit tests of each check on records in the replay's shape, one short real-kernel replay walk, then one GitHub dispatch.
- Proof kind: each check fires on one case and stays quiet on its control.
- Oracle source: the ticket's acceptance criteria and rpg-planner's answers in plan.md.
- Expected effect: a planted state difference and a broken hard rule alarm; a kiting body, a guard and an approaching walk stay quiet; a check
  that cannot read its data says "not read" and the report is red.
- Selected commands: `pytest tests/unit/tools/test_nightly_batch_*.py` (in CI), then `gh workflow run nightly-batch.yml --ref
  testing-batch-checks` after testing-planner agrees.
