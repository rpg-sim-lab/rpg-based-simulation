---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261229-THE-OWNER-TALKS-TO-THE-DOMAIN-SEATS-DIRECTLY-ON-U24
phase: done
date: 2026-12-29
tags: [process-improvement]
---

# TCK-20261229-THE-OWNER-TALKS-TO-THE-DOMAIN-SEATS-DIRECTLY-ON-U24

## Title
The guides say that on u24desktop the owner talks to the domain seats directly

## Status
DONE

## Tier
hotfix

## Type
chore

## Priority
P2

## Route
R0

## Estimate
files 3; src 0; layers 0

## Request Summary
Owner decision #1093 8177211410 (2026-12-29): on u24desktop designers ask the owner about their domain's logic and planners ask for their own merges, each in its own terminal. The guides still say that only the lead asks. Added the same day: the lead's four tasks in delivery on this host (#1093 8177692824).

## Scope
The rule in one place in the cross-session guide; the design-review and merge passages and the monitoring README point to it.

## Out of Scope
The ubuntu host. CLAUDE.md and the owner rules page (the lead's). The code of the Stop advisory, which is not switched on.

## Acceptance Criteria
1. No guide says for u24desktop that only the lead asks the owner.
2. Ubuntu's rule is unchanged.
3. The text claims no more than the decision: merges, pushes to main and deletions stay the owner's.

## Related Tickets
TCK-20261219-SEAT-COMMUNICATION-EPIC

## Related Docs
docs/guides/cross_session_messages.md, docs/guides/delivery_process.md, docs/agent-monitoring/README.md

## Related Stored Artifacts
None (hotfix).

## Related Code Areas
None.

## Assumptions / Open Questions
The decision names rpg-planner for merges; that it holds for every planner on the host is the lead's reading.

## Durable state, lifecycle and clocks
N/A: no src change.

## Problem
Seats that follow the guides would send the owner's questions through the lead again.

## Approach
One section holds the rule; the other texts cite it.

## Revert Path
Revert the commit.

## Implementation Notes
The Stop advisory would block the asks this decision wants. It does not run; both texts now say what it must learn first.

## Test Summary
Text only. Five test files of tests/tools that read these guides ran with the light runner; the three of tests/docs run in the host check of the branch and in CI.

## Files Changed
- `docs/guides/cross_session_messages.md`
- `docs/guides/delivery_process.md`
- `docs/agent-monitoring/README.md`

## Completion Summary
The guides match the owner's two decisions for u24desktop; ubuntu is unchanged.
