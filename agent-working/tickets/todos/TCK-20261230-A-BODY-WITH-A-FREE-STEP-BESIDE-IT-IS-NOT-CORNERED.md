---
status: active
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261230-A-BODY-WITH-A-FREE-STEP-BESIDE-IT-IS-NOT-CORNERED
phase: open
date: 2026-12-30
tags: []
---

# TCK-20261230-A-BODY-WITH-A-FREE-STEP-BESIDE-IT-IS-NOT-CORNERED

## Title
A body with a free step beside it is not cornered

## Status
OPEN

## Tier
standard

## Type
bug

## Priority
P3

## Route
R1

## Estimate
files 7; src 60-150; layers 1

## Request Summary
The way out is looked for only straight away from the foe. A body with its back to the edge of the world, a wall or water counts as cornered although the tiles beside it are free, and a body held in by its own friends counts as walled in. Asked by rpg-designer (2026-12-25), cut out of TCK-20261225-A-SLOWED-BODY-WEIGHS-FLIGHT-AS-IF-IT-COULD-STILL-RUN, which asks how fast and not where.

## Scope
1. One question for the world's edge, wall, water and bodies: is there a step onto a neighbour tile that brings the body farther from the foe, or not nearer with open ground behind it?
2. It replaces the test that looks straight away only. The flight walks the tile the decision found, so that both agree. The way home stays the last choice.
3. A tile counts as open when it is free, or when the push of today would really move the one on it (the same function, so that decision and walk agree). Everything else is closed. No new rule that friends step aside (rpg-designer, 2026-12-30).
4. The daily run counts bodies held in by their own side.

## Out of Scope
Taking cover. Paces.

## Acceptance Criteria
- [ ] Real kernel, two kinds: a timid body on the last row of the world with free tiles beside it leaves along the edge; in a true corner it strikes.
- [ ] The same rule for a wall and water, and for a friend the push of today would move.

## Related Tickets
- TCK-20261225-A-SLOWED-BODY-WEIGHS-FLIGHT-AS-IF-IT-COULD-STILL-RUN (first)

## Related Docs
docs/mechanics/04 (flight)

## Related Stored Artifacts
The plan of TCK-20261225-A-SLOWED-BODY-WEIGHS-FLIGHT-AS-IF-IT-COULD-STILL-RUN (follow-ups).

## Related Code Areas
The tactical destinations and the decision's way-out test

## Assumptions / Open Questions
None. If the daily run shows bodies held in by their own side visibly often, it goes back to rpg-designer: one of the same side who is not fighting, sleeping or held then makes room, through the existing priority.

## Durable state, lifecycle and clocks
Nothing new is stored.

## Problem
A body fights to the death on an open shore because the only direction it looks is water.

## Approach
One question, asked by the decision and walked by the flight.

## Revert Path
Revert the pull request.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary

## Age Check 2027-01-02
Read against main f988ec2a3, nothing run. Still so: the way out is looked for only straight away from the foe (`tactical_destinations.py:68-86, 130-146`).
