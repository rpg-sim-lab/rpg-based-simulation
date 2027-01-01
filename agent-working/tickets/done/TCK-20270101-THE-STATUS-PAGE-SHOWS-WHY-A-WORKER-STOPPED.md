---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20270101-THE-STATUS-PAGE-SHOWS-WHY-A-WORKER-STOPPED
phase: done
date: 2027-01-01
tags: [ai, observability]
---

# TCK-20270101-THE-STATUS-PAGE-SHOWS-WHY-A-WORKER-STOPPED

## Title
The status page shows why a worker stopped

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
files 5; src 0; layers 1

## Request Summary
Asked by agent-working-designer-u24 for the owner: workers appear on the status page like seats, with their state and what they last
reported, and a ticket whose run ended without finishing stays visible.

## Scope
Three more fields per worker row (`state`, `last`, `text`), rows for unfinished runs, and one write of the page when a run ends.

## Out of Scope
Workers still write nothing themselves and have no hook.

## Acceptance Criteria
1. Each worker row has `state`, `last` (first sentence) and `text` (the run's report, cut at 2,000 characters, same secret scan); `last` and `text` are empty while it runs.
2. The newest run of a ticket that ended waiting for a test, with a question, blocked, stalled or failed is listed for at most 24 hours.
3. It goes as soon as a later run of the ticket exists, its branch has an open or merged PR, or its ticket is closed.
4. The supervisor starts the page's writer once when a run ends.

## Related Tickets
TCK-20270101-A-STATUS-PAGE-OF-ALL-SEATS-UPDATED-BY-THEIR-HOOKS

## Related Docs
docs/guides/cross_session_messages.md

## Related Stored Artifacts
None.

## Related Code Areas
tools/sessions/seat_board_workers.py, tools/sessions/seat_board_post.py, tools/sessions/headless_supervisor.py

## Assumptions / Open Questions
None.

## Durable state, lifecycle and clocks
N/A: no src change.

## Problem
`tools/sessions/seat_board_post.py:156` skipped every ended run, so a ticket that waited for a test or an answer was not on the page.

## Approach
Read the run records and the reports the workers already leave behind, in a module of its own.

## Revert Path
Revert the commit; the page shows running workers only, and its reader works without the fields.

## Implementation Notes
A run that died counts as failed. A run whose step is ok, or that was stopped on purpose, is not listed. The closed-ticket check was added
to the request: work bundled into another branch's PR has no PR of its own, so the PR check alone would have kept it on the page.

## Test Summary
Page tests 72 passed, worker tests 31, path guard 11. A reading of the real records without sending: three running workers, and six ended
runs of the day rightly left out, one of them only by the closed-ticket check.

## Files Changed
tools/sessions/seat_board_workers.py (new), tools/sessions/seat_board_post.py, tools/sessions/seat_board.py,
tools/sessions/headless_supervisor.py, tests/tools/test_seat_board_post.py

## Completion Summary
The page shows every worker with its state and last report, and unfinished tickets stay visible for a day.
