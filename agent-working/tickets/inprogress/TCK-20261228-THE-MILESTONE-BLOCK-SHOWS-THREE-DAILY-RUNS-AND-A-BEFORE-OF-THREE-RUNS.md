---
status: active
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261228-THE-MILESTONE-BLOCK-SHOWS-THREE-DAILY-RUNS-AND-A-BEFORE-OF-THREE-RUNS
phase: open
date: 2026-12-28
tags: []
---

# TCK-20261228-THE-MILESTONE-BLOCK-SHOWS-THREE-DAILY-RUNS-AND-A-BEFORE-OF-THREE-RUNS

## Title
The milestone block shows the last three daily runs and a "before" of three runs

## Status
INPROGRESS

## Tier
standard

## Type
feature

## Priority
P1

## Route
R1

## Estimate
files 6; src 0; layers 1

## Request Summary
Source: owner decision #1093 8143554847 (2026-12-28), sent by rpg-planner. Status: filed, built after TCK-20261228-THE-DAILY-REPORT-SHOWS-HOW-FAR-CREATURES-OF-ONE-KIND-GROW-APART is on main.
The target, 10 in 100 same-kind pairs apart, counts only when it holds on three daily runs in a row. The "before" value is taken over three daily runs too. By chance alone the share was 8 in 100 one day and 3 the next.

## Scope
1. Pairs table: the last three daily runs side by side, each with its share and its number of pairs, for all kinds together and by kind.
2. One line: whether all three runs reach the target for all kinds together. With fewer than three readable runs it says how many are there and does not claim the target.
3. The "before" file holds three runs, each with its own run id, date and numbers, printed as three values and never as one average.
4. The writing command takes three summaries and refuses fewer, a repeated run, a run without the numbers and runs with different limits.
5. The target (10) comes from the settings file.

## Out of Scope
- The five brother pairs, which come from a scene.
- Any balance change.

## Acceptance Criteria
1. Three runs at or over the target say reached; two of three say not reached.
2. A missing or unreadable run in between is shown as a dash and breaks the row of three; it is never skipped silently.
3. Each "before" run is printed with its own numbers.
4. Runs or a "before" with other limits show a dash.
5. The posted comment stays inside its size limit.

## Related Tickets
- TCK-20261228-THE-DAILY-REPORT-SHOWS-HOW-FAR-CREATURES-OF-ONE-KIND-GROW-APART
- TCK-20261228-CREATURES-GROW-AND-FIGHT-IN-THEIR-OWN-WAY-EPIC

## Related Docs
- docs/testing/nightly_batch_runbook.md

## Related Stored Artifacts
None yet.

## Related Code Areas
- `tools/test_architecture/daily_report_growth.py`
- `tools/test_architecture/daily_report_gather.py`

## Assumptions / Open Questions
- "Daily runs in a row" means consecutive scheduled batches of the report. A hand-started batch does not count.
- The two earlier runs are read from their batch summaries on GitHub (kept 30 days), so nothing is added to the posted report.
- rpg-planner sends the three "before" run ids after the hunger and collapse changes and before the level-up points.

## Durable state, lifecycle and clocks
None. Reporting only; the "before" file leaves with the milestone.

## Problem
One day's share moves too much by chance to say that the target is reached.

## Approach
Read the summaries of the scheduled runs of the two days before, and hold three runs in the "before" file.

## Revert Path
Revert the commit; the block shows last and now again.

## Implementation Notes
- A column is one calendar day of the report with that day's newest scheduled batch, or a dash. Each column covers all runs of its own batch, no longer only the runs two batches share.
- The target is judged on exact counts for all kinds together; `target_percent` is in `daily_report_activity.yaml` and is not part of a run's `growth` block.
- The "before" file is `{"runs": [...]}` with three entries. No file exists yet; rpg-planner sends the run ids later.
- `DailyRun.scheduled` is `None` when today's event cannot be looked up. A failed day lookup ends the walk with one problem line.

## Test Summary
Queued check not yet run.

## Files Changed
- `tools/test_architecture/daily_report_growth.py`, `daily_report_gather.py`, `daily_report_post.py`, `daily_report_sections.py`, `daily_report_text.py`, `nightly_batch_activity.py`
- `tools/test_architecture/nightly_batch/daily_report_activity.yaml`
- `tests/unit/tools/test_daily_report_growth.py`, `test_daily_report.py`, `test_nightly_batch_growth.py`
- `docs/testing/nightly_batch_runbook.md`

## Completion Summary
Not started.
