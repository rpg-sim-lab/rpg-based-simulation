---
status: active
layer: testing
authority: P1
audience: agent
artifact_type: test_plan
ticket_id: TCK-20261224-THE-DAILY-BATCH-RUNS-TWELVE-WORLDS-WITH-TWO-SEEDS
date: 2026-12-24
tags: [testing]
---

# Test plan

## Proof Plan

- Level: unit tests of the plan, collect and report steps; one GitHub dispatch of the whole workflow on the branch.
- Proof kind: before and after behaviour on made-up cells, with a control; a real run for run times.
- Oracle source: owner #1093 8024911069 and the ticket's acceptance criteria.
- Expected effect: a large death rise and an extinction raise no alarm; a crashed cell and a person eaten by a person do; a cell that did not
  run reads "not run"; every job holds both seeds of one world.
- Selected commands: `pytest tests/unit/tools/test_nightly_batch_compare.py tests/unit/tools/test_nightly_batch_runs.py
  tests/unit/tools/test_nightly_batch_metrics.py tests/tools/test_behaviour_kit*.py` (in CI), then `gh workflow run nightly-batch.yml --ref
  testing-daily-batch`.
