---
status: active
layer: combat
authority: P2
audience: agent
ticket_id: TCK-20261229-A-LOST-FIGHT-EVENT-HAS-NO-READER-LEFT
phase: open
date: 2026-12-29
tags: []
---

# TCK-20261229-A-LOST-FIGHT-EVENT-HAS-NO-READER-LEFT

## Title
The event of a lost fight has no reader left

## Status
OPEN

## Tier
hotfix

## Type
chore

## Priority
P3

## Route
R1

## Estimate
files 4; src 0-30; layers 1

## Request Summary
The memory clean-up (TCK-20261224-COGNITION-CUTS-THAT-MOVE-THE-STATE-HASH-LAND-IN-ONE-PR) removes the habit bias, the last reader of the COMBAT_LOSS trigger event. It is still written.

## Scope
1. Check that nothing reads it (code, reports, SimQ, tests).
2. Remove it, or connect it: the card per creature (TCK-20261228-ONE-CARD-PER-CREATURE-HOLDS-TRUST-GRUDGE-AND-DEFEATS) counts defeats and may want exactly this moment. Decide after the card is on main.

## Out of Scope
The fight-ending event of the combat shaper.

## Acceptance Criteria
- [ ] The event has a reader, or it is gone with its tests.

## Related Tickets
- TCK-20261224-COGNITION-CUTS-THAT-MOVE-THE-STATE-HASH-LAND-IN-ONE-PR
- TCK-20261228-ONE-CARD-PER-CREATURE-HOLDS-TRUST-GRUDGE-AND-DEFEATS (first)

## Related Docs
None.

## Related Stored Artifacts
None (hotfix).

## Related Code Areas
src/engine/pipeline.py, src/engine/combat.py

## Assumptions / Open Questions
None.

## Durable state, lifecycle and clocks
None.

## Problem
A trigger event is written each lost fight and read by nobody.

## Approach
See Scope.

## Revert Path
Revert the commit.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
