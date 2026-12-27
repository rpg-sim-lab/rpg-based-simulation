---
status: active
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261227-THE-DAILY-REPORT-SHOWS-COLLAPSES-LEVEL-UPS-EMPTY-PURSES-AND-BLOCKED-INNS
phase: inprogress
date: 2026-12-27
tags: [testing, observability]
---

# TCK-20261227-THE-DAILY-REPORT-SHOWS-COLLAPSES-LEVEL-UPS-EMPTY-PURSES-AND-BLOCKED-INNS

## Title
The daily report shows collapses, level-ups, empty purses and blocked inns

## Status
INPROGRESS

## Tier
standard

## Type
feature

## Priority
P2

## Route
R1

## Estimate
files 8; src none; layers 1

## Request Summary
Source: lead-planner-u24 (collapses, level-ups) and rpg-designer through rpg-planner (purses, inns), 2026-12-27, after batch 52007441323. Status: owner go #1093 8110926466; planned.

Collapses from tiredness went from 5,654 to 12,031 between two batches and the daily report did not mention it.

## Scope
Four rows in "World at a glance", each last -> now over the runs both days have:
1. Collapsed from tiredness, per 100 living days.
2. Level-ups, per 100 living days; its line leaves "Not measured yet".
3. Living townspeople with less coin than a bed costs, at the end of each day.
4. Share of time in which all four tiles beside an inn are held, per day.

## Out of Scope
- The stability score and the danger column.
- Any change in `src/` or in the review record.

## Acceptance Criteria
1. Rows 1 and 2 come from the run's event counts; rows 3 and 4 from the review record, and only from a whole one.
2. The bed price is read from the game data, not written in the tool.
3. A batch without the numbers shows a dash and no zero.
4. On batch 52007441323 the rows equal a second count of the raw records made by testing-planner.
5. The posted comment stays inside the size limit.

## Related Tickets
- TCK-20261226-THE-DAILY-REPORT-SHOWS-ONE-DANGER-COLUMN-BESIDE-THE-STABILITY-SCORE
- TCK-20261227-A-BODY-THAT-CANNOT-PAY-FOR-A-BED-DOES-NOT-SLEEP-ON-THE-INNS-DOOR

## Related Docs
- docs/observability/review_record.md

## Related Stored Artifacts
None.

## Related Code Areas
- `tools/test_architecture/nightly_batch_activity.py`
- `tools/test_architecture/daily_report_sections.py`

## Assumptions / Open Questions
- Counts are per living day, because more survivors also mean more collapses.

## Durable state, lifecycle and clocks
None. Reporting tool only.

## Problem
The report leaves out how rested, how poor and how housed townspeople are.

## Approach
Add the four numbers to the run's summary block and one small table to the report.

## Revert Path
Revert the commit; old summaries stay readable.

## Implementation Notes

- `nightly_batch_town.TownSum` sums empty purses and held inns per span; `Activity` adds it to the `activity` block as `town` when it has a bed
  price, which `nightly_batch_record` reads from `src/engine/service_prices.py`.
- `daily_report_town` writes the sub-section "Rest, levels, money and inns"; "Not measured yet" keeps only where experience came from.
- Readings taken where the plan was not exact: a side that cannot be read for a share shows "–" in both share rows; with no readable run there is
  one "Day 1" column of dashes; the bed price in the label is today's, else the last batch's.

## Test Summary
New `test_nightly_batch_town.py` and `test_daily_report_town.py`, one page test in `test_daily_report_score.py`. Results: see the queued check.

## Files Changed
- `tools/test_architecture/`: `nightly_batch_town.py` and `daily_report_town.py` (new), `nightly_batch_activity.py`, `nightly_batch_record.py`,
  `daily_report_sections.py`
- `tests/unit/tools/`: `test_nightly_batch_town.py`, `test_daily_report_town.py` (new), `test_daily_report_score.py`
- `docs/testing/nightly_batch_runbook.md`

## Completion Summary
