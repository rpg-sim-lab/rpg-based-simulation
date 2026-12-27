---
status: active
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261226-THE-DAILY-REPORT-SHOWS-ONE-DANGER-COLUMN-BESIDE-THE-STABILITY-SCORE
artifact_type: investigation
date: 2026-12-26
tags: [testing, observability]
---

# Investigation

Read on main 059e9d805 by testing-planner, before any code.

- `Activity` (`nightly_batch_activity.py`) is fed every row of a review record. A `mark` of kind `fight` is one victim hit in one tick; the marks of a tick come before its tick row. `Activity` reads only `gone` marks today.
- `Activity` does not know the length of a day. The record's header has none. The summary cell has `ticks_per_day` (2400), and the report uses that. So the counts are kept in fixed spans of ticks and the report adds spans into days.
- The `activity` block exists only for a whole record. The stop before the run's end is handled where the block is attached to the cell.
- Section 2's world table is `_world_rows` in `daily_report_sections.py`. It reads `f.compare.now.worlds`. `picker.cells` leaves out runs that failed (`error`), so a failed run must be looked up in `summary["cells"]`.
- An earlier batch's block has no spans. The column reads only today's batch, so nothing compares the two days.
- Readers of the block: `daily_report_activity.py`, `nightly_batch_record.py`, and the tests `test_nightly_batch_activity.py`, `test_daily_report_score.py`, `test_nightly_batch_metrics.py`. A new key breaks none of them by reading; the tests confirm it.
