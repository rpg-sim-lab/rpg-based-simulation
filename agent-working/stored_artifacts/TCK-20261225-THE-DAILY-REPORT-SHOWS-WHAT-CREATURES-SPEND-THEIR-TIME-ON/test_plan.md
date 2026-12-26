---
status: active
layer: testing
authority: P1
audience: agent
artifact_type: test_plan
ticket_id: TCK-20261225-THE-DAILY-REPORT-SHOWS-WHAT-CREATURES-SPEND-THEIR-TIME-ON
date: 2026-12-26
tags: [testing]
---

# Test plan

- Built records (`tests/unit/tools/test_nightly_batch_activity.py`): living ticks and the death tick, a gone body and a body missing from a key,
  project against objective name, unlisted names, tiles per day, median and lowest goals, a column with fewer than three, both-days cover, not measured.
- Record states (`test_nightly_batch_record.py`): no summary for a record that is not whole; none in the cell when the record stops before the end.
- Second count (`test_nightly_batch_metrics.py`, short real run): living ticks per species and row and tiles per species from the live state at every
  tick equal the summary from the record. It shares only the name-to-row list with the code under test.

## Proof Plan
Level: unit, plus one short real-kernel run.
Proof kind: built records; a second count from the live state.
Oracle source: the ticket's acceptance criteria and the live state at every tick.
Expected effect: the table's numbers equal the second count; a record that is not whole reads "not measured".
Selected commands: pytest on `tests/unit/tools/test_nightly_batch_*.py` and `test_daily_report*.py`.
