---
status: active
layer: testing
authority: P1
audience: agent
artifact_type: test_plan
ticket_id: TCK-20261225-THE-DAILY-REPORT-SHOWS-A-STABILITY-SCORE-AND-THE-WORLD-AT-A-GLANCE
date: 2026-12-25
tags: [testing]
---

# Test Plan

Written at close. Unit tests in `tests/unit/tools/test_daily_report_score.py` (new) and `test_daily_report.py`, on small made-up batches.

## Proof Plan
- level: unit; no simulation run
- proof kind: example tests with fixed inputs, plus the report rendered from the two saved batches
- oracle source: the ticket's acceptance criteria and the accepted draft on issue 1355
- expected effect: the saved batches give 44 to 49 and the draft's world scores; a missing number prints as a dash, never 0
- selected commands: pytest tests/unit/tools/test_daily_report.py tests/unit/tools/test_daily_report_score.py tests/unit/tools/test_nightly_batch_runs.py tests/unit/tools/test_nightly_batch_watch.py and the workflow tests in tests/static
