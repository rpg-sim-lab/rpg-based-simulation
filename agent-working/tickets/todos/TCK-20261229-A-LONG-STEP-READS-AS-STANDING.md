---
status: active
layer: engine
authority: P1
audience: agent
ticket_id: TCK-20261229-A-LONG-STEP-READS-AS-STANDING
phase: open
date: 2026-12-29
tags: []
---

# TCK-20261229-A-LONG-STEP-READS-AS-STANDING

## Title
A very long step reads as standing still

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
"Has this body moved lately" asks a fixed 10 ticks in the reading of others' acts and in the errand rule. A loaded, hurt troll on rough ground can need more than 10 ticks for one tile and then reads as standing still.

## Out of Scope
The way-round count of a refused step. (That a refused step counted as an escape is gone: the brain writes an escape when the flight has ended, divergence 2.343.)

## Acceptance Criteria
- "Has this body moved lately" asks the walking clock whether the body is under way, as the noise it makes already does.

## Related Tickets
- TCK-20261228-ONE-WALKING-CLOCK-FOR-KIND-GROUND-LOAD-AND-WOUNDS

## Related Docs
docs/mechanics/02_combat_laws.md

## Related Stored Artifacts
None yet.

## Related Code Areas
the reading of others' acts; the errand rule

## Assumptions / Open Questions
The case is rare. Do it when that code is open anyway.

## Durable state, lifecycle and clocks
No new state.

## Problem
An attacker in the middle of a long step can look harmless.

## Approach
Replace the fixed window by the question that already exists.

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
