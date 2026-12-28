---
status: active
layer: engine
authority: P1
audience: agent
ticket_id: TCK-20261226-NOTHING-CHOOSES-TO-LOOT-A-GROUND-ITEM-OR-A-CORPSE
phase: open
date: 2026-12-26
tags: []
---

# TCK-20261226-NOTHING-CHOOSES-TO-LOOT-A-GROUND-ITEM-OR-A-CORPSE

## Title
Nothing chooses to loot a ground item or a corpse: it happens only by the walk target, also from a distance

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
files 8; src medium; layers 2

## Request Summary
Filed by rpg-implementer-ubuntu-3 while fixing the gathering rate (rpg-planner ruling, 2026-12-26). No goal or intent names a ground item or a corpse for looting. They are taken only when some body's navigation target happens to be that tile: one point a tick, with no position check.

## Scope
Shape given by rpg-planner:
1. A normal scored goal (bid 20-45).
2. Target: a corpse or ground item the body sees or remembers.
3. The pull is what the item is worth to the body (food when hungry, gear better than worn, else its price); its own kill first. The dead body's heir rule stays above it.
4. Point 5 of rpg-designer's gathering ruling (looting follows the held-work rule with its own times) lands in the same PR, and the walk-over looting is removed there.

5. rpg-planner note 2026-12-28: this ticket is also part L1 of the character building design (gear from the dead, on purpose; owner #1093 8141162664). No second ticket for L1. For gear, "worth to the body" uses the same judgement of "better than worn" as gear buying, not a second one, and a corpse it remembers counts as well as one it sees.

## Out of Scope
Selling and recipes. New things entering the world (part L2), rarity and origin labels. Order: with the "three ways to gear" work, after the fight, collapse and stuck tickets; not tied to selling any more, and not to the ubuntu host (off since 2026-12-27).

## Acceptance Criteria
- A body loots only what it chose; a walk target alone takes nothing; real-kernel rows with controls.

## Related Tickets
- TCK-20261201-A-STILL-BODY-ON-A-NODE-GATHERS-ONE-POINT-A-TICK-WITHOUT-ACTING

## Related Docs
- docs/mechanics/03_economic_laws.md
- docs/plans/systemic_world/character_building_design.md (L1)

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20261201-A-STILL-BODY-ON-A-NODE-GATHERS-ONE-POINT-A-TICK-WITHOUT-ACTING

## Related Code Areas
- src/engine/pipeline_phases/interactions.py, src/engine/tile_offer.py, src/ai/goals

## Assumptions / Open Questions
- A new goal is a shared mechanism: design-fit review of its plan.

## Durable state, lifecycle and clocks
None decided; the plan says.

## Problem
Looting is a side effect of walking, not a decision.

## Approach
As in Scope.

## Revert Path
Revert the change.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
