---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20270101-THE-STATUS-PAGE-TEST-NO-LONGER-DEPENDS-ON-THE-CLOCK
phase: done
date: 2027-01-01
tags: [ai, observability]
---

# TCK-20270101-THE-STATUS-PAGE-TEST-NO-LONGER-DEPENDS-ON-THE-CLOCK

## Title
The status page test no longer depends on the clock

## Status
DONE

## Tier
hotfix

## Type
bug

## Priority
P2

## Route
R1

## Estimate
files 1; src 0; layers 1

## Request Summary
Found by rpg-planner-ubuntu: one test of the status page fails on every branch since 2027-01-01 13:00 UTC and turns "Tools · f–z" red.

## Scope
The helper that writes a seat file in this test.

## Out of Scope
The page itself; its code is right.

## Acceptance Criteria
1. The test passes at any time of any later day.
2. No other line changes.

## Related Tickets
TCK-20270101-A-STATUS-PAGE-OF-ALL-SEATS-UPDATED-BY-THEIR-HOOKS

## Related Docs
None.

## Related Stored Artifacts
None.

## Related Code Areas
tests/tools/test_seat_board_post.py

## Assumptions / Open Questions
None.

## Durable state, lifecycle and clocks
N/A: no src change.

## Problem
`tests/tools/test_seat_board_post.py:76` wrote a seat file with the real time of day, while the test's page was written at a fixed time.
Once the real clock was more than an hour past it, the page rightly counted as out of date.

## Approach
Give the seat file the same fixed time.

## Revert Path
Revert the commit.

## Implementation Notes
Only the health line reads the age of a file; the other tests of the page pass their own time.

## Test Summary
Before: 1 failed, 29 passed. After: both test files of the page pass.

## Files Changed
tests/tools/test_seat_board_post.py

## Completion Summary
The test passes again, whatever the time of day.
