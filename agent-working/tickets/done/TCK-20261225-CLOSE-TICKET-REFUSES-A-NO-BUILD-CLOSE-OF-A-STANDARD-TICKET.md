---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261225-CLOSE-TICKET-REFUSES-A-NO-BUILD-CLOSE-OF-A-STANDARD-TICKET
phase: done
date: 2026-12-25
tags: []
---

# TCK-20261225-CLOSE-TICKET-REFUSES-A-NO-BUILD-CLOSE-OF-A-STANDARD-TICKET

## Title
The close command refuses a valid no-build close of a standard ticket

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
Found while closing the tickets of the owner's to-do review (#1093 8067514804), and reported the same evening by codebase-planner. The close command failed a standard ticket closed with a valid `## Disposition` because it has no artifacts folder. The delivery guide says such a close needs none, and the done-checker already accepts it.

## Scope
The close command's artifacts check accepts a valid `## Disposition`.

## Out of Scope
The done-checker and the rules for a valid `## Disposition`.

## Acceptance Criteria
1. A standard ticket with a valid `## Disposition` and no artifacts folder passes.
2. An unknown value, or a rationale with no evidence, still fails.
3. A standard ticket without `## Disposition` and without artifacts still fails.

## Related Tickets
TCK-20261220-CLOSE-TICKET-ONE-COMMAND, TCK-20260930-DONE-CHECKER-DISPOSITION-CLOSURES

## Related Docs
docs/guides/delivery_process.md ("Closing a ticket with no implementation")

## Related Stored Artifacts
None (hotfix).

## Related Code Areas
tools/gate_checks/close_ticket.py

## Assumptions / Open Questions
None.

## Durable state, lifecycle and clocks
N/A: a check with no stored state.

## Problem
Two checks disagreed on the same close: the done-checker passed and the close command failed.

## Approach
The close command now asks the same shared check for the `## Disposition` section. A valid one skips the artifacts folder; anything else falls through to the old rule.

## Revert Path
Revert the commit.

## Implementation Notes
Whether `src/` was changed under a no-build close is still judged by the done-checker, which the command runs too.

## Test Summary
Close-command tests: 37 passed, 3 of them new (one valid no-build close, two invalid ones). tests/tools and tests/docs, not slow: 9526 passed, 34 skipped, 2 xfailed.

## Files Changed
tools/gate_checks/close_ticket.py, tests/tools/test_close_ticket.py

## Completion Summary
The 19 agent-working closes of the review ran through the fixed command and passed.
