---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20270101-THE-DAILY-REPORT-SAYS-WHO-A-STOPPED-WORKER-ASKED-AND-IF-ITS-TICKET-WENT-ON
phase: done
date: 2027-01-01
tags: [ai, governance]
---

# TCK-20270101-THE-DAILY-REPORT-SAYS-WHO-A-STOPPED-WORKER-ASKED-AND-IF-ITS-TICKET-WENT-ON

## Title
The daily report says who a stopped worker asked and if its ticket went on

## Status
DONE

## Tier
hotfix

## Type
feature

## Priority
P3

## Route
R1

## Estimate
files 4; src 0; layers 1

## Request Summary
Owner decision #1093 8241164791: the daily agent report says for the worker runs that stopped early who each question was for and whether the ticket was finished later.

## Scope
The line "worker runs stopped early" in the warnings and in the numbers table.

## Out of Scope
Day files that already exist are not made again; they keep the old line.

## Acceptance Criteria
1. A run that stopped with a question names the seat it asked.
2. The warning counts how many of the stopped runs' tickets are finished on main, went on in a new run, or still wait.
3. The last column names only the planners whose tickets still wait, and says so when none does.
4. Only the form of a seat name is taken from the worker's own field; no other text of a worker reaches the report.

## Related Tickets
TCK-20261228-A-DAILY-REPORT-ABOUT-THE-AGENTS-WORK-IS-POSTED-EACH-MORNING

## Related Docs
None.

## Related Stored Artifacts
None.

## Related Code Areas
tools/agent-monitoring/daily_report_numbers.py, tools/agent-monitoring/daily_report_render.py

## Assumptions / Open Questions
None open.

## Durable state, lifecycle and clocks
N/A: no src change.

## Problem
N/A: no defect. The line read as if the owner had to answer something, although the planner answers and the work goes on.

## Approach
The worker's run record already holds who was asked. Whether a ticket went on is read when the day file is made: done on main, or a later run of the same ticket.

## Revert Path
Revert the commit; the line has its old wording again.

## Implementation Notes
The state is that of the moment the day file is made, usually the next morning, so a ticket that still waits there may go on later.

## Test Summary
All three daily report test files pass. Tried on the real runs of 2026-12-31: every stopped run's ticket had gone on.

## Files Changed
tools/agent-monitoring/daily_report_numbers.py, daily_report_render.py; tests/tools/test_daily_agent_report.py, test_daily_report_numbers.py

## Completion Summary
The daily report says who was asked and what became of the tickets, and names a planner only when a ticket still waits.
