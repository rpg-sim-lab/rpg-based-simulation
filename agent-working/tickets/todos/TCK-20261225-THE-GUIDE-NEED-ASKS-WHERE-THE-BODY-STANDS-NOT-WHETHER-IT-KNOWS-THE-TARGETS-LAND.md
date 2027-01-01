---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261225-THE-GUIDE-NEED-ASKS-WHERE-THE-BODY-STANDS-NOT-WHETHER-IT-KNOWS-THE-TARGETS-LAND
phase: open
date: 2026-12-25
tags: []
---

# TCK-20261225-THE-GUIDE-NEED-ASKS-WHERE-THE-BODY-STANDS-NOT-WHETHER-IT-KNOWS-THE-TARGETS-LAND

## Title
The need for a guide asks where the body stands, not whether it knows the land it walks to

## Status
OPEN

## Tier
standard

## Type
bug

## Priority
P3

## Route
R2

## Estimate
files 4; src <50; layers 1

## Request Summary
Found by rpg-designer on 2026-12-25 while reading why human bands form; read in source by rpg-planner, nothing executed. The help need `guide_needed` gives as its reason "Target lies in unexplored region", but the test is only "there is a walk target and the body itself stands in no region". It never looks at the target or at what the body has visited.

## Scope
- The need is raised when the walk target lies in a region this body has not visited (`visited_regions` in its spatial memory).
  - Corrected 2026-12-29: `visited_regions` is removed by TCK-20261224-COGNITION-CUTS-THAT-MOVE-THE-STATE-HASH-LAND-IN-ONE-PR (nothing ever wrote it by default). This ticket reads the lands of the known places instead, or adds a record that is really written; "see the world" needs the same one.
- Decide with rpg-designer what a target in no region means.
- The cooperation contract's table of triggers says the same.

## Out of Scope
- The other three help needs, partner search and offer acceptance.
- #1365 (a carrier with no goal stays where it is); this lands apart from it.

## Acceptance Criteria
- [ ] Real kernel, at least two kinds that can ask for help: a body inside a region that walks to an unvisited region has the need; a body crossing a gap between two regions it has visited does not (control).
- [ ] The PR body gives offers and bands formed before and after in one world, because this changes how often bands form.

## Related Tickets
- TCK-20261225-A-SINGLE-ENEMY-KILLS-A-WHOLE-TOWN-ONE-PERSON-AT-A-TIME

## Related Docs
- docs/simulation/domains/cooperation_contract.md

## Related Stored Artifacts
None.

## Related Code Areas
- src/domains/cooperation/evaluators.py
- src/domains/memory/spatial_update.py

## Assumptions / Open Questions
- A new body has visited nothing, so it may ask for a guide on its first journey; check that this does not flood offers.

## Durable state, lifecycle and clocks
None new; it reads the regions the body has visited.

## Problem
Crossing a gap between regions asks for a guide, and a journey into unknown land from inside a region does not.

## Approach
Resolve the target's region and compare it with the body's own visited regions.

## Revert Path
Revert the PR that lands it.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
