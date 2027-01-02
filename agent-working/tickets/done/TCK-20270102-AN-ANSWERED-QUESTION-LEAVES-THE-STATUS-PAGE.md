---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20270102-AN-ANSWERED-QUESTION-LEAVES-THE-STATUS-PAGE
phase: done
date: 2027-01-02
tags: [ai, observability]
---

# TCK-20270102-AN-ANSWERED-QUESTION-LEAVES-THE-STATUS-PAGE

## Title
An answered question leaves the status page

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
files 2; src 0; layers 1

## Request Summary
Seen on 2027-01-02: questions of one seat on the other host stayed on the page after they were answered and the PR was merged.

## Scope
Which PR a merge question belongs to, and which transcript record is an answer.

## Out of Scope
How the page looks.

## Acceptance Criteria
1. A question with the word "merge" that names exactly one PR is closed when that PR is merged or closed; in other questions a number stays context.
2. A message of the owner closes earlier questions also when its record has no `origin`. Output of a command he ran does not.

## Related Tickets
TCK-20270101-A-STATUS-PAGE-OF-ALL-SEATS-UPDATED-BY-THEIR-HOOKS

## Related Docs
None.

## Related Stored Artifacts
None.

## Related Code Areas
tools/sessions/seat_board.py

## Assumptions / Open Questions
None.

## Durable state, lifecycle and clocks
N/A: no src change.

## Problem
`tools/sessions/seat_board.py:100` gave a question without a merge command no PR. `tools/sessions/seat_board.py:162` read only `origin`, and on
the other host the owner's messages carry `turnOrigin` instead.

## Approach
Take the PR from the question; read the second field when the first is missing.

## Revert Path
Revert the commit; such questions stay on the page again.

## Implementation Notes
Transcripts of three days on this host hold 60 records with `turnOrigin` human and neither `origin` nor `promptSource`, 24 of them output of
commands run in the window. So a record without `origin` counts only when it has a `promptSource`.
The rules page row #1093 8158589888 (RPG work first) names both hosts since rpg-private#2 8287453775; it rides here.

## Test Summary
`tests/tools/test_seat_board.py` and `test_seat_board_post.py`: 82 passed, ten of them new cases for the two criteria.

## Files Changed
tools/sessions/seat_board.py, tests/tools/test_seat_board.py, agent-working/lead/rules_in_force.md

## Completion Summary
A question goes from the page when it is answered or its PR is merged, on both hosts.
