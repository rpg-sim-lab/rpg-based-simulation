---
status: historical
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261229-THE-DAILY-REPORT-SHOWS-HOW-OFTEN-FIGHTS-START
phase: done
date: 2026-12-29
tags: []
---

# TCK-20261229-THE-DAILY-REPORT-SHOWS-HOW-OFTEN-FIGHTS-START

## Title
The daily report shows how often fights start

## Status
DONE

## Tier
hotfix

## Type
feature

## Priority
P2

## Route
R1

## Estimate
files 4; src none; layers 1

## Request Summary
Source: point 8 of the one simulation plan the owner approved (#1093 8152485659); rpg-planner confirmed the count on 2026-12-28. Status: built. Nobody could see in the daily report whether fights start more or less often after a change.

## Scope
One row "Fights started, per 100 living days", last and now side by side, for all kinds of creature together.

## Out of Scope
- By kind or by reason: waits for TCK-20261228-A-FIGHT-RECORDS-WHY-IT-STARTED-AND-HOW-IT-ENDED (rpg-planner says when it is on main).
- Any change in src/, data/ or config/, an alarm or a limit.

## Acceptance Criteria
1. The row divides `combat_engagement_started` by the living days of all creatures, the runs added first; a run that cannot be read gives a dash, never 0.
2. The report says what a start is, and that #1477 may raise the number by itself.
3. The runbook says what the count misses.
4. The first daily report after the merge shows the row (testing-planner reads it).

## Related Tickets
- TCK-20261227-THE-DAILY-REPORT-SHOWS-COLLAPSES-LEVEL-UPS-EMPTY-PURSES-AND-BLOCKED-INNS
- TCK-20261228-A-FIGHT-RECORDS-WHY-IT-STARTED-AND-HOW-IT-ENDED

## Related Docs
- docs/testing/nightly_batch_runbook.md

## Related Stored Artifacts
None (hotfix).

## Related Code Areas
- tools/test_architecture/daily_report_town.py

## Assumptions / Open Questions
None.

## Durable state, lifecycle and clocks
None. The row is computed from the saved counts of a run.

## Problem
The report shows blows per day by world, but not how often a fight starts, so an effect of a change on starting fights is invisible.

## Approach
A third entry in the existing list of rates; no new reader and no new data.

## Revert Path
Revert the commit; nothing stored changes.

## Implementation Notes
The game writes the event when a body at full health is hit. An attack on a body already hurt, and a miss, are not counted; a body that healed fully counts again. The row's foot and the runbook say so. Built by testing-planner by hand: one list entry, smaller than a worker's start.
The saved "before" runs of the creature milestone (commit 7b9e9965e, 24 runs each) read 723, 673 and 666 starts: 37, 34 and 35 per 100 living days.

## Test Summary
The tests run in the PR's own checks; this row imports no `src` and runs no simulation. The same tests are also asked for on this computer (job q1018), which waits behind game measurements.
Real data: over two saved batches on 7b9e9965e the row reads 37 → 34, equal to a separate count from the summaries.

## Files Changed
- tools/test_architecture/daily_report_town.py
- tests/unit/tools/test_daily_report_town.py
- tests/unit/tools/test_daily_report_score.py
- docs/testing/nightly_batch_runbook.md

## Completion Summary
The daily report has a row "Fights started, per 100 living days". Its foot says what a start is and that #1477 may raise it. Acceptance criterion 4 is open until the first daily report after the merge; testing-planner reads it. By kind and by reason waits for TCK-20261228-A-FIGHT-RECORDS-WHY-IT-STARTED-AND-HOW-IT-ENDED.
