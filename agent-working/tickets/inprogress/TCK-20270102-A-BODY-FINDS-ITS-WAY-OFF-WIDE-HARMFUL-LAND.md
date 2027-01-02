---
status: active
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20270102-A-BODY-FINDS-ITS-WAY-OFF-WIDE-HARMFUL-LAND
phase: open
date: 2027-01-02
tags: []
---

# TCK-20270102-A-BODY-FINDS-ITS-WAY-OFF-WIDE-HARMFUL-LAND

## Title
A body finds its way off wide harmful land, and searches calm ground first

## Status
OPEN

## Tier
standard

## Type
bug

## Priority
P1

## Request Summary
Two faults, both run on main 662bb7303 (investigation.md of TCK-20261222-A-NEED-WALK-WEIGHS-A-KNOWN-DANGER-ON-ITS-ROUTE, part d):
- A hungry wolf on harmful land searches on across it until it is dead (tick 239), even with calm land 8 tiles away. The choice of the next ground to search never asks the land.
- A fed wolf 40 tiles from calm land stands still and dies: the goal to leave the land finds no tile to offer.

## Scope
1. A hunger search takes ground that does not harm the body first, by what it perceives or knows.
2. The goal to leave bad land always has somewhere to go while the body can walk.

## Out of Scope
Detours round bad land. The price of land itself.

## Acceptance Criteria
- Real kernel: the hungry wolf with calm land 8 tiles away lives; on harmless land it searches exactly as before.
- Real kernel: the fed wolf far inside bad land walks, and leaves it if its health allows.

## Related Tickets
- TCK-20261222-A-NEED-WALK-WEIGHS-A-KNOWN-DANGER-ON-ITS-ROUTE (same batch and plan)

## Related Docs
- docs/mechanics/04_strategic_cognition.md; docs/guidelines/intentional_divergences.md 2.371

## Related Code Areas
- src/engine/search_cells.py, src/ai/goals/opening_steps.py, src/ai/goals/leave_land_scorer.py, src/engine/rest_tile.py

## Durable state, lifecycle and clocks
None expected.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
