---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20270102-THE-STATUS-PAGE-TELLS-TWO-DESIGNERS-OF-ONE-DOMAIN-APART
phase: done
date: 2027-01-02
tags: [ai, process-improvement, governance]
---

# TCK-20270102-THE-STATUS-PAGE-TELLS-TWO-DESIGNERS-OF-ONE-DOMAIN-APART

## Title
The status page tells two designers of one domain apart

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
The owner asked that the new seats are registered on the status page and follow its rules.

## Scope
1. A seat whose role name does not start with its domain carries its own first word on the page: `hud-designer` is "HUD designer", `viewer-designer` stays "Designer".
2. A test over the real roster: no two seats of one host share a line.
3. The guide says what a new seat needs to be on the page.

## Out of Scope
The artifact that shows the page (changed by hand, it is no file of this repository); implementer seats, which the page leaves out.

## Acceptance Criteria
- Both designers of the viewer domain have their own line and their own questions.
- The labels of all older seats are unchanged.

## Related Tickets
- TCK-20270101-A-STATUS-PAGE-OF-ALL-SEATS-UPDATED-BY-THEIR-HOOKS
- TCK-20270102-THE-VIEWER-DOMAIN-GETS-A-HUD-DESIGNER-SEAT

## Related Docs
- docs/guides/cross_session_messages.md

## Related Stored Artifacts
none (hotfix)

## Related Code Areas
tools/sessions/seat_board.py, tools/sessions/seat_board_post.py

## Assumptions / Open Questions
none

## Durable state, lifecycle and clocks
none

## Problem
Readers of the page key a seat and its question by host, domain and function. With two designers in one domain one question could hide the other.

## Approach
The writer gives such a seat a label of its own; the format of the page stays the same.

## Revert Path
Revert the commit; the next status change writes the old labels.

## Implementation Notes
none

## Test Summary
- Status page suites: 89 passed, 7 of them new.

## Files Changed
tools/sessions/seat_board.py, tools/sessions/seat_board_post.py, tests/tools/test_seat_board.py, docs/guides/cross_session_messages.md

## Completion Summary
Every seat of a host has its own line and its own questions on the status page.
