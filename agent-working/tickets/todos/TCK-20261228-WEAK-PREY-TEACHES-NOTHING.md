---
status: active
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20261228-WEAK-PREY-TEACHES-NOTHING
phase: open
date: 2026-12-28
tags: [progression, combat]
---

# TCK-20261228-WEAK-PREY-TEACHES-NOTHING

## Title
Weak prey teaches nothing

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
files 4; src <20; layers 1

## Request Summary
Owner approved the one simulation plan on 2026-12-28 (#1093 8152485659). Milestone 2, the brake of the aim "grow strong". It ships together with that aim.

## Scope
1. What a body learns from a fight goes down to nothing when the other was far weaker. The factor exists (levels and power band of the two bodies); its floor of 0.25 is what lets harmless prey always pay.
2. It holds for every kind and every way a fight ends in experience.
3. The aim "grow strong" sees it, by what the body knows, and looks for something better.

## Out of Scope
- The pace of levels (held).
- A limit on levels.

## Acceptance Criteria
- Real-kernel scene with at least two kinds, a final result and a control. A strong body that kills ten weak ones learns nothing; a weak one that does the same learns.
- No creature is named in code.

## Related Tickets
- TCK-20261204-RESUME-THE-LEVELLING-PACE-AFTER-THE-FIGHT-SUPPLY-WORK

## Related Docs
- docs/plans/systemic_world/simulation_master_plan.md (milestone 2)
- docs/mechanics/01_entity_anatomy.md (Combat Experience)

## Related Stored Artifacts
None yet.

## Related Code Areas
- src/domains/progression/
- data/

## Assumptions / Open Questions
- The rule that a grant is at least 1 when the amount is above 0 must not bring harmless prey back.

## Durable state, lifecycle and clocks
None.

## Problem
The experience of a fight never falls below a quarter for a weaker enemy, so a body can grow without end on harmless prey.

## Approach
Change the floor of the existing factor, in data if that is enough.

## Revert Path
Revert the PR.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
