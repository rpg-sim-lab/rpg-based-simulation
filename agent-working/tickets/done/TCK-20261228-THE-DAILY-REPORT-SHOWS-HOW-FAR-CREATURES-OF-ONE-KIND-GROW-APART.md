---
status: historical
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261228-THE-DAILY-REPORT-SHOWS-HOW-FAR-CREATURES-OF-ONE-KIND-GROW-APART
phase: done
date: 2026-12-28
tags: [testing, observability]
---

# TCK-20261228-THE-DAILY-REPORT-SHOWS-HOW-FAR-CREATURES-OF-ONE-KIND-GROW-APART

## Title
The daily report shows how far creatures of one kind grow apart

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
files 9; src none; layers 1

## Request Summary
Source: rpg-planner, 2026-12-28, for the creature milestone the owner approved (#1093 8142743587). Status: planned.

The milestone "Creatures grow and fight in their own way" is done when at least 10 in 100 same-kind pairs at one level are 10% or more apart in full health. The daily report must show that number, by kind, beside a fixed "before".

## Scope
One sub-section in "World at a glance", by kind and for all kinds together, with the columns before, last and now:
1. Pairs of the same kind, work and level (2 or more) that are 10% or more apart in full health, as a share, with the number of pairs.
2. Creatures at level 3 or more, as a share, with the highest level reached.
3. A small file with the numbers of one chosen run is the "before"; a command writes it from a batch's summary.

## Out of Scope
- The five pairs of brothers: they come from a scene, not from the daily worlds, and never enter this number.
- Skills used, blows grazed, runs out of breath, births by rank: a row comes when the game records the event.
- The gap in damage per blow: see investigation.
- Choosing the "before" run and writing its file: on the day rpg-planner names it.
- Any change in `src/` or in the review record; the stability score; an alarm.

## Acceptance Criteria
1. Both numbers come from a whole review record and stand by kind and for all kinds.
2. The two limits (10%, level 2) and the level of row 2 come from the settings file.
3. Without a "before" file the column is not there; a day that cannot be read shows a dash and no zero.
4. A "before" made with other limits is not compared: it shows a dash.
5. On batches 52007441323 and 52174106328 the pairs equal testing-planner's second count (13 of 165, 10 of 397).
6. The posted comment stays inside the size limit.

## Related Tickets
- TCK-20261228-CREATURES-GROW-AND-FIGHT-IN-THEIR-OWN-WAY-EPIC
- TCK-20261227-THE-DAILY-REPORT-SHOWS-COLLAPSES-LEVEL-UPS-EMPTY-PURSES-AND-BLOCKED-INNS

## Related Docs
- docs/observability/review_record.md
- docs/testing/nightly_batch_runbook.md

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20261228-THE-DAILY-REPORT-SHOWS-HOW-FAR-CREATURES-OF-ONE-KIND-GROW-APART/

## Related Code Areas
- `tools/test_architecture/nightly_batch_activity.py`
- `tools/test_architecture/daily_report_sections.py`

## Assumptions / Open Questions
- Dead creatures count with their last level and full health: a run is 3 days and most deaths are on day 1.

## Durable state, lifecycle and clocks
None. Reporting tool only. The "before" file is written once and leaves with the milestone.

## Problem
Nobody can see from the daily report whether creatures of one kind grow apart.

## Approach
Add the pair and level counts to the run's summary block and one sub-section to the report.

## Revert Path
Revert the commit; old summaries stay readable.

## Implementation Notes
Plan steps 1 to 6 built. The run's sum is `activity.growth` in the summary; the tables are in `daily_report_growth.py`.
- Added to the plan: when no run and no "before" file has the numbers, the sub-section is one "Not measured" line, because the table titles take their limits from the block.
- "Today's limits" are those of today's runs; without any, the earlier batch's, then the "before" file's.
- `daily_report_town._percent` is now `percent`, shared with the new module.
- The "before" file is not created (rpg-planner names the run).

## Test Summary
Queue job q989 on 1af019c5ce: 229 tests passed (the report, batch summary, slow workflow shape and slow report files). mypy: no error in new code; one error in `slow_regression_report.py` line 215, a line that is the same on main.
Real data: the pairs equal testing-planner's own count on both batches, 13 of 165 (52007441323) and 10 of 397 (52174106328). The rendered page is 13,278 bytes. All other activity numbers of 52174106328 are the same as in CI for 24 of 24 runs.

## Files Changed
- `tools/test_architecture/nightly_batch_growth.py` (new), `daily_report_growth.py` (new)
- `tools/test_architecture/nightly_batch_activity.py`, `nightly_batch/daily_report_activity.yaml`
- `tools/test_architecture/daily_report_sections.py`, `daily_report_town.py`
- `docs/testing/nightly_batch_runbook.md`
- `tests/unit/tools/test_nightly_batch_growth.py` (new), `test_daily_report_growth.py` (new), `test_daily_report_score.py`

## Completion Summary
The daily report shows, by kind and for all kinds, how many same-kind pairs are apart and how many creatures reached level 3. Built by worker run r20261228072731-989c6e. Three runs side by side and a "before" of three runs (owner #1093 8143554847) follow in TCK-20261228-THE-MILESTONE-BLOCK-SHOWS-THREE-DAILY-RUNS-AND-A-BEFORE-OF-THREE-RUNS.
