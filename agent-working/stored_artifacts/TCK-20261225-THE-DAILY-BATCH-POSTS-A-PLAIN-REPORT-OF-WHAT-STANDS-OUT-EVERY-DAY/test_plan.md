---
status: active
layer: testing
authority: P1
audience: agent
artifact_type: test_plan
ticket_id: TCK-20261225-THE-DAILY-BATCH-POSTS-A-PLAIN-REPORT-OF-WHAT-STANDS-OUT-EVERY-DAY
date: 2026-12-25
tags: [testing]
---

# Test Plan

Unit tests in `tests/unit/tools/test_daily_report.py`, on made-up batches and on a slimmed fixture cut from the two saved runs.

## Proof Plan
- level: unit; the workflow shape is read as YAML
- proof kind: example tests with fixed inputs, plus a dry run on two saved batches
- oracle source: the ticket's acceptance criteria and counts the testing planner recomputed from the saved summaries
- expected effect: the saved batches give starvation, the lost town and the hazard gain; only `post-report` can write to issues
- selected commands: pytest tests/unit/tools/test_daily_report.py tests/unit/tools/test_nightly_batch_runs.py tests/unit/tools/test_nightly_batch_watch.py and the workflow tests in tests/static
