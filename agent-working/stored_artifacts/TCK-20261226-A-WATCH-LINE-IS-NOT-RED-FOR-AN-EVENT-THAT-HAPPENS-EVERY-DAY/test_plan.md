---
status: active
layer: testing
authority: P1
audience: agent
artifact_type: test_plan
ticket_id: TCK-20261226-A-WATCH-LINE-IS-NOT-RED-FOR-AN-EVENT-THAT-HAPPENS-EVERY-DAY
date: 2026-12-26
tags: [testing]
---

# Test plan

## Proof Plan
Level: unit, on built cells and saved batch counts.
Proof kind: example tests with a planted wrong event.
Oracle source: the ticket's acceptance criteria.
Expected effect: a line whose `wrong` event is also in the last good batch is never red; a new event still is.
Selected commands: pytest on `tests/unit/tools/test_nightly_batch_watch.py` and `test_daily_report_score.py`; ruff and mypy on the changed tools files.

- Built batches: new event, event also in the last good batch, unreadable cells, no cells, no last good batch.
- Saved counts of batches 51674504298 and 51853933233 (`tests/fixtures/watch_lines/`), trimmed to the four lines' names.
- A planted `InvariantViolation` turns its line red.
- History table with two batches of one date.
