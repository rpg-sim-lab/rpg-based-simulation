---
status: active
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261226-THE-DAILY-REPORT-SHOWS-ONE-DANGER-COLUMN-BESIDE-THE-STABILITY-SCORE
artifact_type: test_plan
date: 2026-12-26
tags: [testing, observability]
---

# Test plan

In `tests/unit/tools/test_nightly_batch_activity.py` (built records, in the style already there):
1. Blows and living ticks per span: a blow on tick 100 is in span 0 and on tick 101 in span 1; a blow on tick 0 is not counted; the tick a body dies on is no living tick for it; a span without anything is `[0, 0]`.
2. A `gone` mark and an unknown mark kind add no blow.

New `tests/unit/tools/test_daily_report_danger.py` (built cells):
3. Each of the five words.
4. Exactly on each limit: whole rate 2 is not `low`; 7 is `too much`; a last-day rate of just a third is `steady`, just under it `runs out`.
5. A day on which nobody lives: `–` for that day and `runs out`; nobody on any day: `–` and no word.
6. A creature born on day 2 counts only from then, through a built record.
7. A failed run, a missing block, a missing `ticks_per_day`, one full day only, and two runs with a different number of days each give `–` and no word; a measured world without blows gives `no fights` and no `–`.
8. One limit changed in the settings changes the word.

In `tests/unit/tools/test_daily_report_score.py`:
9. The page has the column and the sentence; the scores, the order of worlds and the history row are equal with and without the `danger` block.

Command: the queue kit `worker_check_kit.sh` with `TESTS_WANT=tests/unit/tools/test_nightly_batch_activity.py:tests/unit/tools/test_daily_report_danger.py:tests/unit/tools/test_daily_report_score.py:tests/unit/tools/test_nightly_batch_metrics.py`. No mypy on `tools/` files on this host ("not run"); CI decides.
