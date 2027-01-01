---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20270101-THE-STATUS-PAGE-REPLACES-THE-WAITING-MESSAGE-TO-THE-LEAD
phase: done
date: 2027-01-01
tags: [ai, governance]
---

# TCK-20270101-THE-STATUS-PAGE-REPLACES-THE-WAITING-MESSAGE-TO-THE-LEAD

## Title
The status page replaces the waiting message to the lead

## Status
DONE

## Tier
hotfix

## Type
docs

## Priority
P2

## Route
R0

## Estimate
files 2; src 0; layers 1

## Request Summary
Owner decision rpg-private#2 8279975866, handed over by agent-working-designer-u24: a seat no longer tells the lead that it waits for the
owner, because the status page shows it.

## Scope
The row #1093 8177211410 of the common rules page and "Who asks the owner" in the message guide.

## Out of Scope
What a planner sends its lead before a merge ask (#1093 8177692824).

## Acceptance Criteria
1. Both texts say that a seat sends its lead nothing for an ask, with the decision's id.
2. The change is merged only after a real question was seen to appear on the page and to go away, on each host.

## Related Tickets
TCK-20270101-A-STATUS-PAGE-OF-ALL-SEATS-UPDATED-BY-THEIR-HOOKS

## Related Docs
docs/guides/cross_session_messages.md, agent-working/lead/rules_in_force.md

## Related Stored Artifacts
None.

## Related Code Areas
None.

## Assumptions / Open Questions
None.

## Durable state, lifecycle and clocks
N/A: no src change.

## Problem
N/A: no defect. The message repeated what the page now shows.

## Approach
One sentence in the two places that held the old one.

## Revert Path
Revert the commit; the seats send the message again.

## Implementation Notes
Seen on 2027-01-01: a merge question was on the page about 15 seconds after the seat's message and gone 39 seconds after the merge. The decision let ubuntu keep the
message until its seats were on the page; that was the case the same evening (two questions gone with the next save after their merges), so the
texts, first written for u24 only, now hold for both hosts.

## Test Summary
The format check of the rules pages is OK; the test files that name the two documents pass.

## Files Changed
agent-working/lead/rules_in_force.md; docs/guides/cross_session_messages.md; a note in TCK-20270101-A-STATUS-PAGE-OF-ALL-SEATS-UPDATED-BY-THEIR-HOOKS

## Completion Summary
Seats on both hosts ask the owner in their own window and send the lead nothing for it.
