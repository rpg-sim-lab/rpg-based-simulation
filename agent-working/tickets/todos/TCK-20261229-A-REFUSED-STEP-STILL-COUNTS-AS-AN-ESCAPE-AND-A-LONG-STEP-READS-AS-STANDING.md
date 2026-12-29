---
status: active
layer: engine
authority: P1
audience: agent
ticket_id: TCK-20261229-A-REFUSED-STEP-STILL-COUNTS-AS-AN-ESCAPE-AND-A-LONG-STEP-READS-AS-STANDING
phase: open
date: 2026-12-29
tags: []
---

# TCK-20261229-A-REFUSED-STEP-STILL-COUNTS-AS-AN-ESCAPE-AND-A-LONG-STEP-READS-AS-STANDING

## Title
Two small gaps left by the walking clock: a refused step still counts as an escape, and a very long step reads as standing still

## Status
OPEN

## Tier
standard

## Type
bug

## Priority
P3

## Route
R3

## Estimate
files 4; src 20-60; layers 1

## Request Summary
Found by the fresh review and the design check of the walking clock (divergence 2.336).

## Scope
1. A step that is refused because its tile was taken gives back place, time and stamina. A fleeing body whose step is refused is still recorded as having escaped, and it learns from that flight. The first of the two is older than the walking clock.
2. "Has this body moved lately" asks a fixed 10 ticks in the reading of others' acts and in the errand rule. A loaded, hurt troll on rough ground can need more than 10 ticks for one tile and then reads as standing still.

## Out of Scope
The free swing drawn by a refused step; the way-round count.

## Acceptance Criteria
- A refused flight step leaves no escape record and no learning; the same step not refused leaves both (two kinds, control).
- The second gap asks the walking clock whether the body is under way, as the noise it makes already does.

## Related Tickets
- TCK-20261228-ONE-WALKING-CLOCK-FOR-KIND-GROUND-LOAD-AND-WOUNDS

## Related Docs
docs/mechanics/02_combat_laws.md

## Related Stored Artifacts
None yet.

## Related Code Areas
the occupancy phase; the movement phase's escape record; the reading of others' acts; the errand rule

## Assumptions / Open Questions
Both cases are rare. Do them when that code is open anyway.

## Durable state, lifecycle and clocks
No new state.

## Problem
A body can believe it got away when it did not move, and an attacker in the middle of a long step can look harmless.

## Approach
Take the escape record back with the step; replace the fixed window by the question that already exists.

## Revert Path
Revert the PR.

## Implementation Notes
Not started.

## Test Summary
Not started.

## Files Changed
None yet.

## Completion Summary
Not started.
