---
status: active
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261229-A-BAD-FEELING-LOWERS-A-PARTNERS-TRUST
phase: open
date: 2026-12-29
tags: []
---

# TCK-20261229-A-BAD-FEELING-LOWERS-A-PARTNERS-TRUST

## Title
A bad feeling toward somebody lowers how much a body wants it as a partner

## Status
OPEN

## Tier
hotfix

## Type
bug

## Priority
P2

## Route
R1

## Estimate
files 5; src 0-30; layers 1

## Request Summary
When a body chooses whom to work with, it takes the higher of its trust and its feeling toward the other. A body that has a bad feeling and no trust yet still counts the other as neutral. Seen by lead-planner-u24 at the merge check of the trust change (2026-12-29); cut out of TCK-20261228-ONE-CARD-PER-CREATURE-HOLDS-TRUST-GRUDGE-AND-DEFEATS, which changes no choice.

## Scope
1. The choice of a partner reads the card once: a good feeling may raise trust as today, a bad feeling lowers it. One rule, no threshold.
2. The same question for every other reader of trust and feeling together; list them, change only those that ask the same.

## Out of Scope
How trust and feeling change. The grudge, which has its own term.

## Acceptance Criteria
- Unit rows: bad feeling and no trust = below a stranger; good feeling = as today; no feeling = as today; bad feeling and high trust = between the two.
- One real-kernel scene, two kinds: a body asks the neutral stranger and not the one it dislikes. Control: without the feeling it asks the nearer one.

## Related Tickets
- TCK-20261228-ONE-CARD-PER-CREATURE-HOLDS-TRUST-GRUDGE-AND-DEFEATS (first)

## Related Docs
docs/mechanics/07 (social memory); docs/world_rules (trust and feeling)

## Related Stored Artifacts
None (hotfix).

## Related Code Areas
The evaluators of cooperation; the card's read functions

## Assumptions / Open Questions
None.

## Durable state, lifecycle and clocks
Nothing new is stored.

## Problem
Disliking somebody has no effect on whom a body picks as a partner.

## Approach
Combine both values of the card in one read function.

## Revert Path
Revert the pull request.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
