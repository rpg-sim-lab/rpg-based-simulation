---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261228-ONE-BODY-TELLS-ANOTHER-OF-ONE-PLACE-FACE-TO-FACE
phase: open
date: 2026-12-28
tags: [cognition, social]
---

# TCK-20261228-ONE-BODY-TELLS-ANOTHER-OF-ONE-PLACE-FACE-TO-FACE

## Title
One body tells another of one place, face to face

## Status
OPEN

## Tier
standard

## Type
feature

## Priority
P2

## Route
R2

## Estimate
files 6; src 20-80; layers 2

## Request Summary
Owner approved the one simulation plan on 2026-12-28 (#1093 8152485659). Milestone 2, third of three ways to "see the world": follow news.

## Scope
1. Two bodies near each other that are at peace: one may tell the other of one place it knows.
2. The listener keeps the place with who said it, as heard and not as seen.
3. A body with the aim may go and look; what it finds confirms or ends the news.

## Out of Scope
- News about persons, reputation, lies (milestone 4 and later).
- News over distance, a hub, a whole clan that knows at once.

## Acceptance Criteria
- Real-kernel scene with at least two kinds, a final result and a control. The listener goes to the place; control: the same body, nobody told it, does not.
- A place that was heard of and is gone does not send it a second time.

## Related Tickets
- TCK-20261228-A-BODY-VISITS-A-PLACE-IT-KNOWS-TO-SEE-IT-AGAIN
- TCK-20261228-ONE-CARD-PER-CREATURE-HOLDS-TRUST-GRUDGE-AND-DEFEATS

## Related Docs
- docs/plans/systemic_world/simulation_master_plan.md (milestone 2)
- docs/world_rules/README.md

## Related Stored Artifacts
None yet.

## Related Code Areas
- src/cognition/
- src/ai/goals/

## Assumptions / Open Questions
- Check first which way of asking for a place exists already (paid news, asking after a workplace) and reuse it.

## Durable state, lifecycle and clocks
One known place with its source and age, in the memory of places.

## Problem
What one creature knows never reaches another by talk.

## Approach
Decided at the plan.

## Revert Path
Revert the PR.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
