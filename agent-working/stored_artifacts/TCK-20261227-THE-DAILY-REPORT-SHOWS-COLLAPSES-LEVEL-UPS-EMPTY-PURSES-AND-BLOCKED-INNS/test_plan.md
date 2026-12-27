---
status: active
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261227-THE-DAILY-REPORT-SHOWS-COLLAPSES-LEVEL-UPS-EMPTY-PURSES-AND-BLOCKED-INNS
artifact_type: test_plan
date: 2026-12-27
tags: [testing, observability]
---

# Test plan

`tests/unit/tools/test_nightly_batch_town.py` (new), built rows:
- An inn with four bodies beside it is held; with three, or with one of the four dead, lodged or on a diagonal tile, it is not. Two inns, one held, give half.
- Gold one below the price is poor, gold equal to the price is not. A bandit and a wolf are not townspeople.
- `poor` and `townspeople` are read at the last tick of the span, not summed; ticks of a span that is not full give no row.
- `Activity` without a bed price has no `town` key and its other numbers are unchanged; with one it has.
- `_new_sum` hands over the price the game charges, and still makes a sum when the price cannot be read.

`tests/unit/tools/test_daily_report_town.py` (new), built cells:
- Each of the four rows with hand-computed numbers; two runs are added before the division.
- An event missing from `events` is 0; a missing `events`, `activity` or `town` is `–` on that side only, and never 0.
- A batch from before this change as "last": the two rates show, the two shares are `–`.
- The bed price printed is the one in the block.
- Runs of different length and a day that is no multiple of the span: `–`.

`tests/unit/tools/test_daily_report_score.py`: the page has the sub-section, and "Not measured yet" no longer names level-ups.

Run by testing-planner: the four numbers on batches 51892200015 and 52007441323 against a separate count, and the size of the page.
