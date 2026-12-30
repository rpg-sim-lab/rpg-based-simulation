---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261230-THE-DAILY-REPORT-SAYS-HOW-THE-RUNS-OF-A-TICKET-ENDED
phase: done
date: 2026-12-30
tags: [ai]
---

# TCK-20261230-THE-DAILY-REPORT-SAYS-HOW-THE-RUNS-OF-A-TICKET-ENDED

## Title
The daily report says how the worker runs of a ticket ended and no longer guesses a cause

## Status
DONE

## Tier
hotfix

## Type
bug

## Priority
P3

## Route
R1

## Estimate
files 5; src 0; layers 1

## Request Summary
agent-working-designer-u24, 2026-12-30: the report of 29 December said of two tickets that they were cut into steps that were too big. Most of their runs had ended while a test waited, which is by design.

## Scope
The warning about many worker runs for one ticket, and the count it needs in the day file.

## Out of Scope
The limit itself. Reports that are already posted.

## Acceptance Criteria
1. Runs that ended while a test waited do not count toward the limit.
2. The warning says how all runs of the ticket ended and names no cause.
3. A day file made before this change gives no such warning and no error.

## Related Tickets
TCK-20261228-A-DAILY-REPORT-ABOUT-THE-AGENTS-WORK-IS-POSTED-EACH-MORNING

## Related Docs
docs/agent-monitoring/README.md

## Related Stored Artifacts
None.

## Related Code Areas
tools/agent-monitoring/daily_report_render.py, tools/agent-monitoring/daily_report_numbers.py

## Assumptions / Open Questions
None.

## Durable state, lifecycle and clocks
N/A: no src change. The day file is a cache that can be made again; ticket_run_ends replaces ticket_runs in it.

## Problem
The cause and the advice were fixed text. Nothing checked them, and the day's own record said otherwise.

## Approach
The day file counts all runs of a ticket by how they ended. The warning uses that count.

## Revert Path
Revert the commit.

## Implementation Notes
None.

## Test Summary
Light run of the daily agent report's two changed test files: 70 passed. The report of 2026-12-29, printed again, no longer has the two warnings.

## Files Changed
tools/agent-monitoring/daily_report_render.py, tools/agent-monitoring/daily_report_numbers.py, tests/tools/test_daily_agent_report.py, tests/tools/test_daily_report_numbers.py, docs/agent-monitoring/README.md

## Completion Summary
The warning appears only for runs that did not just wait for a test, and says how they ended.
