---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261225-A-BODY-PINNED-AT-ITS-REGIONS-EDGE-COUNTS-AS-CORNERED-THOUGH-OPEN-LAND-LIES-BEYOND
phase: open
date: 2026-12-25
tags: [strategy]
---

# TCK-20261225-A-BODY-PINNED-AT-ITS-REGIONS-EDGE-COUNTS-AS-CORNERED-THOUGH-OPEN-LAND-LIES-BEYOND

## Title
A body pinned at its region's edge counts as cornered though open land lies beyond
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
files 4; src small; layers 1
## Request Summary
A flight is kept inside the region the body stands in (divergence 2.66). A body with a danger on one side and the region's edge on the other gets no point farther away, so it counts as cornered and stands or fights, although the land beyond the edge is open. rpg-designer (2026-12-25): a region is a name for a piece of land, not a wall. The end state is one rule for all bodies: a flight is contained by the world, and by the body's own range if it has one.

Same cause, second place: the stalemate break gives a body outside every region no point to wander to, so it only holds there.

Read in the source and in the resolved world files, not run: 44% to 93% of the tiles of the real worlds lie in no region.

Traced 2026-12-25 (frontier_living_world, the scored brain tree, a wolf two tiles behind): a goblin at (125, 30) on the edge of goblin_camp and a small plant-eater at (45, 10) at the corner of trading_hometown each get no point farther away, and their flight breaks off for one or two ticks. (125, 30) also lies in haunted_battlefield: where regions overlap, the first id in sorted order is the one that contains the flight.
## Scope
1. A body inside a region may flee across the region's edge, contained by the world and by its own range if it has one.
2. The stalemate break finds a point for a body outside every region.
3. A real-kernel scenario with two differing kinds and a control: a body pinned at a region's edge gets away; the same scene fails on the old code.
4. Say in the PR what changes in flights: this touches every world, so it has its own review.
## Out of Scope
- Bodies outside every region: TCK-20261225-A-BODY-BETWEEN-REGIONS-HAS-NOWHERE-TO-FLEE.
- Weighing dangerous land on the way.
## Acceptance Criteria
- The scenario passes on the change and fails on the old code.
- No flight or wander point lies outside the world.
- A body with a range of its own does not leave it by this rule.
## Related Tickets
- TCK-20261225-A-BODY-BETWEEN-REGIONS-HAS-NOWHERE-TO-FLEE (first)
- TCK-20261003-TACTICAL-RETREAT-TARGETS-HARDCODED-WORLD-ORIGIN (the rule this amends)
- TCK-20261009-PURSUING-GUARDS-RUN-HUNDREDS-OF-TILES-OFF-THE-MAP-AND-STARVE
## Related Docs
- docs/guidelines/intentional_divergences.md 2.66
- docs/mechanics/04_strategic_cognition.md
## Related Stored Artifacts
None yet.
## Related Code Areas
- src/engine/tactical_destinations.py
## Assumptions / Open Questions
- Which bodies have a range of their own, and where it is stored: read at plan stage.
## Durable state, lifecycle and clocks
None.
## Problem
Bodies beside open land stand and are killed, or fight a foe they cannot beat, because the edge of a named area is treated as a wall.
## Approach
Decided at plan stage.
## Revert Path
Revert the PR.
## Implementation Notes
## Test Summary
## Files Changed
## Completion Summary
