---
status: active
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20261229-A-BODY-THAT-BACKS-OFF-KEEPS-ITS-COURSE
phase: open
date: 2026-12-29
tags: []
---

# TCK-20261229-A-BODY-THAT-BACKS-OFF-KEEPS-ITS-COURSE

## Title
A body that backs off keeps its course until its next decision

## Status
OPEN

## Tier
hotfix

## Type
bug

## Priority
P2

## Route
R2

## Estimate
files 5; src 10-50; layers 1

## Request Summary
A body that backs away from an enemy turns back to it on the next tick, so backing away is pointless. Kept from the careful-step ticket (rpg-designer, 2026-12-29), which is dropped because the free blow is gone (#1093 8178325408).

## Scope
1. First check in the real kernel, on the walking clock, that it still happens; if not, close with the evidence.
2. A decided step away is held until it arrives or the next decision. A hit or a new threat still wakes the body.

## Out of Scope
The fixed kiting distance; any price for leaving.

## Acceptance Criteria
- [ ] A scene with two kinds: the body goes on away until its next decision; the old code turns back.
- [ ] A hit on the way makes it decide at once.

## Related Tickets
- TCK-20261228-A-CAREFUL-STEP-OUT-OF-REACH-FOR-ANY-BODY
- TCK-20261228-ONE-WALKING-CLOCK-FOR-KIND-GROUND-LOAD-AND-WOUNDS (first)

## Related Docs
docs/mechanics/04_strategic_cognition.md

## Related Stored Artifacts
None (hotfix).

## Related Code Areas
src/engine/tactical_approach.py, src/engine/candidate_selector.py

## Assumptions / Open Questions
It may already be repaired by the walking clock.

## Durable state, lifecycle and clocks
None added.

## Problem
Backing away has no effect.

## Approach
To be written after the check.

## Revert Path
Revert the commit.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
