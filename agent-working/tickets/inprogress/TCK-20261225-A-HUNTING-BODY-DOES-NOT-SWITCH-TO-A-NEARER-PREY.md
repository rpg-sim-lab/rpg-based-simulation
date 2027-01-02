---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261225-A-HUNTING-BODY-DOES-NOT-SWITCH-TO-A-NEARER-PREY
phase: open
date: 2026-12-25
tags: []
---

# TCK-20261225-A-HUNTING-BODY-DOES-NOT-SWITCH-TO-A-NEARER-PREY

## Title
A hunting body does not switch to a nearer prey

## Status
OPEN

## Tier
standard

## Type
bug

## Priority
P2

## Route
R2

## Estimate
files 3; src small; layers 1

## Request Summary
With the scored brain the swing follows the chosen target, so a hunter with a hunt on prey x no longer strikes a prey y that is nearer (accepted loss, rpg-planner ruling on q501). The ruling asked whether the next strategic pass can then choose y. Read from the code, not run: it does not choose y for being nearer.

## Scope
- A hunting body with a nearer prey in view can re-point its hunt, decided by the strategic pass (not by tactical scoring).

## Out of Scope
Letting the swing hit a body that is not the chosen target.

## Acceptance Criteria
1. Through the kernel: a hunter with a hunt on x and a clearly nearer prey y comes to hunt y, or the ruling that it keeps x is recorded.
2. A hunter does not flip between two preys at near-equal distance.

## Related Tickets
TCK-20261209-EVERY-ACTION-IS-A-SCORED-BRAIN-DECISION-WITH-PER-KIND-DATA

## Related Docs
docs/mechanics/04_strategic_cognition.md

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261209-EVERY-ACTION-IS-A-SCORED-BRAIN-DECISION-WITH-PER-KIND-DATA/plan.md

## Related Code Areas
src/systems/strategic_systems/; tests/unit/tactical/test_surv07_hunt_project_grid.py

## Assumptions / Open Questions
Inferred from the code: a hunger-to-hunger switch needs the lock to expire and a score above the current one plus the retention margin, the live score replaces the current one for the same kind, and an entity target is never re-pointed.

## Durable state, lifecycle and clocks
None new expected: the hunt project already holds its target.

## Problem
A hunter walks past food at its side toward the prey it named earlier.

## Approach
Confirm with a kernel trace first, then decide where the pass re-reads which prey is nearest.

## Revert Path
Revert the PR.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
