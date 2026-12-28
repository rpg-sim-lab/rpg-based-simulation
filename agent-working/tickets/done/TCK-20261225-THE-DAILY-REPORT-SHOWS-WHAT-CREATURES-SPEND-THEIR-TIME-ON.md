---
status: historical
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261225-THE-DAILY-REPORT-SHOWS-WHAT-CREATURES-SPEND-THEIR-TIME-ON
phase: done
date: 2026-12-25
tags: [testing]
---

# TCK-20261225-THE-DAILY-REPORT-SHOWS-WHAT-CREATURES-SPEND-THEIR-TIME-ON

## Title
The daily report shows time per goal, time without a goal, distance moved and different goals per creature

## Status
DONE

## Tier
standard

## Type
feature

## Priority
P2

## Route
R1

## Estimate
files 5; src none; layers 1

## Request Summary
Source: owner decisions #1093 8059060089, 8059404168, 8059994775 and 8060659718 (the format is accepted as drafted), sent by lead-planner-u24. Status: open.

The accepted draft lists these numbers under "Not measured yet". The review record holds them (rpg-planner, 2026-12-25), so nothing new has to be recorded in the game.

## Scope
1. A small summary per run, computed in the same job from its review record, by kind, with small kinds together:
   - share of living ticks per kind of goal, with "no goal" as its own row;
   - tiles walked per creature per living day, the median;
   - different goals per creature that lived a full day, median and lowest.
2. The summary is in the batch's kept files. The report shows the numbers in the folded part, beside the last batch, and drops their rows from "Not measured yet".
3. One line in the report says that "no goal" is not the same as idle: a creature without a goal can still act.

## Out of Scope
- Any change in src/, data/ or config/. New sections or scores.
- Truly idle and stuck creatures, and a hit rate: not in the accepted format (hits are recorded, misses are not).

## Acceptance Criteria
1. Tests with built records for each number, a creature that dies early, and a cut or missing record, which reads "not measured".
2. One real cell: the numbers agree with a second count made in a different way. Time and size are in the ticket.
3. testing-planner decides, from the first batches with the full record, whether the full record is still uploaded beside the summary.
4. rpg-planner has seen the first table and says whether the goal names read well.
5. The diff changes nothing in src/, data/ or config/.

## Related Tickets
- TCK-20261225-THE-DAILY-REPORT-SHOWS-A-STABILITY-SCORE-AND-THE-WORLD-AT-A-GLANCE
- TCK-20261225-THE-DAILY-BATCH-KEEPS-THE-REVIEW-RECORD-OF-ITS-RUNS (must be on main first)

## Related Docs
- `docs/observability/review_record.md`
- `docs/testing/nightly_batch_runbook.md`

## Related Stored Artifacts
- `agent-working/stored_artifacts/TCK-20261225-THE-DAILY-REPORT-SHOWS-WHAT-CREATURES-SPEND-THEIR-TIME-ON/`

## Related Code Areas
- `tools/test_architecture/nightly_batch_record.py`
- `tools/test_architecture/daily_report_text.py`

## Assumptions / Open Questions
- PR #1352 removes a common goal, so "no goal" will rise on that day. That is expected.

## Durable state, lifecycle and clocks
None. The numbers are computed after a run, from its records.

## Problem
The report shows who lives and dies, but not what creatures do all day.

## Approach
Read the review record once per run and keep only a small table.

## Revert Path
Revert the commit. The rows go back to "Not measured yet".

## Implementation Notes
Rulings of testing-planner on the plan (2026-12-25):
- Acceptance criterion 2 is met in the short real-kernel test `tests/unit/tools/test_nightly_batch_metrics.py`: each body's goal and position are read
  from the live state at every tick and compared exactly with the summary computed from the record. No probe of a full cell. Time and size of a full
  cell come from the first batch that has the record. If the slice of ticks has too few goals, this ticket says so.
- `project_kind` names the activity; `objective_kind` only when the project is missing or generic. Rule and list are in a settings file.
- "Train" has its own row (11 rows); "Other" over 5% of living time names its two largest raw names; "No goal" is not one of the different goals.
- AC4 met (testing-planner, 2026-12-26): rpg-planner saw the first table (batch 51892200015) and asked for one row, "Stuck, looking for a way"
  (`resolve_blocker`), above "Other"; 12 rows now. The record holds no kind of blocker, so none is named.
- Cost on that batch: 5.7 s CPU to sum all 24 runs, about 0.24 s per run; a recount of living ticks differs from the batch's by under 0.05%.
- AC3 decided (testing-planner, 2026-12-26): keep uploading the full review records beside the summary, 14 days as now. A whole batch is only
  6.2 MB, and the full records answer what the summary cannot (whether fights end, who stands idle beside an enemy).
- Size on batch 51892200015: the activity block is 36 kB for all 24 runs; the full review records are 6.2 MB.
- Plan and code order: code starts when the shared non-game PR (review record) is merged, on a branch from main.


## Test Summary
q796 on 0554bdc8 (report, nightly-batch, doc-reader tests): 977 passed, 2 failed, both wrong expectations in new tests; corrected afterwards, not rerun on the
host (testing-planner): the PR's CI is their first green run. The real-kernel test of the second count passed in that run.

## Files Changed
- New: `nightly_batch_activity.py`, `daily_report_activity.py`, `nightly_batch/daily_report_activity.yaml`, `test_nightly_batch_activity.py`.
- Changed: the record, runs, report section and text modules, their tests, `docs/testing/nightly_batch_runbook.md`.

## Completion Summary
The daily report has a "What creatures do" table: time per goal, distance walked and different goals, per kind and overall. Built once on the real
records of batch 51892200015. Left open for the first batch with the block: testing-planner reads the first report.
