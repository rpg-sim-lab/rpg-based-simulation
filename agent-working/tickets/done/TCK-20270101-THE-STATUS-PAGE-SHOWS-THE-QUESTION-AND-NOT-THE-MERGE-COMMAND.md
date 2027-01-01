---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20270101-THE-STATUS-PAGE-SHOWS-THE-QUESTION-AND-NOT-THE-MERGE-COMMAND
phase: done
date: 2027-01-01
tags: [ai, observability]
---

# TCK-20270101-THE-STATUS-PAGE-SHOWS-THE-QUESTION-AND-NOT-THE-MERGE-COMMAND

## Title
The status page shows the question and not the merge command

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
files 4; src 0; layers 1

## Request Summary
Seen on the first day of the status page, when the second host joined: some merge questions stood there as a bare command, and a host without
a test queue reported on every page that the queue could not be read.

## Scope
The text of a merge ask, and the meaning of a missing queue folder.

## Out of Scope
What counts as an ask and what closes it.

## Acceptance Criteria
1. A message with a merge command that does not end with a question shows the last question naming that PR, else "Merge PR #n?".
2. A host that sets no queue folder has no queue and reports nothing unread; an unreadable folder is still named.

## Related Tickets
TCK-20270101-A-STATUS-PAGE-OF-ALL-SEATS-UPDATED-BY-THEIR-HOOKS

## Related Docs
None.

## Related Stored Artifacts
None.

## Related Code Areas
tools/sessions/seat_board.py, tools/sessions/seat_board_post.py

## Assumptions / Open Questions
None.

## Durable state, lifecycle and clocks
N/A: no src change.

## Problem
`tools/sessions/seat_board.py:89` used the command as the text when the last paragraph was no question;
`tools/sessions/seat_board_post.py:170` treated a missing folder setting as a read error.

## Approach
Look for the question in the whole message; treat "not set" as "this host has none".

## Revert Path
Revert the commit; the page works as before.

## Implementation Notes
A PR number is matched as a whole, so a question about #410 is not taken for #41.

## Test Summary
`tests/tools/test_seat_board.py` and `test_seat_board_post.py` cover both criteria; 67 passed with the path guard.

## Files Changed
tools/sessions/seat_board.py, tools/sessions/seat_board_post.py, tests/tools/test_seat_board.py, tests/tools/test_seat_board_post.py

## Completion Summary
The owner reads a question on the page, also when a seat puts its text after the command.
