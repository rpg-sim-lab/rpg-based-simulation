---
status: active
layer: engine
authority: P1
audience: agent
ticket_id: TCK-20261224-AN-ITEM-A-BODY-CANNOT-CARRY-HIDES-EVERYTHING-ELSE-ON-ITS-TILE
phase: open
date: 2026-12-24
tags: []
---

# TCK-20261224-AN-ITEM-A-BODY-CANNOT-CARRY-HIDES-EVERYTHING-ELSE-ON-ITS-TILE

## Title
A body that cannot carry the last item left on a tile cannot reach the older items or the corpse there

## Status
INPROGRESS

## Tier
standard

## Type
bug

## Priority
P2

## Route
R1

## Estimate
files 4; src small; layers 1

## Request Summary
Found by the independent review of TCK-20261118-A-DECAYING-CORPSE-DESTROYS-EVERY-ITEM-EXCEPT-GOLD-AND-MEAT-WITH-NO-SINK. A tile offers a body one thing. The ground-item lookup keeps only the last item left on each tile, and an item comes before any corpse. When that item does not fit in the body's inventory, the body is refused and is never offered the older items or the corpse. Nothing clears ground items, so the block can last for the rest of the run.

Review probe: a looter with a full inventory stood 60 ticks on a tile with a purse, an older item left after it, and a corpse holding coin. It took nothing. Without the ground items it took the corpse's coin.

## Scope
- A body is offered the first thing on its tile that it can take, as already happens between several corpses on one tile.
- Check a resource node too: the node comes first, before any item or corpse on its tile.

## Out of Scope
- Loot values, inventory sizes, prices and combat.
- Whether ground items decay, and whether bodies go looking for them.

## Acceptance Criteria
- A body with no room for the last item on a tile still takes the coin, an older item it has room for, or the corpse's goods there.
- A body with room for everything still gets everything; the order changes only for goods left when an undead rises (rpg-planner, option B, 2026-12-24).
- The choice does not depend on insertion order alone; two runs of one seed agree.

## Related Tickets
- TCK-20261118-A-DECAYING-CORPSE-DESTROYS-EVERY-ITEM-EXCEPT-GOLD-AND-MEAT-WITH-NO-SINK

## Related Docs
- `docs/engine/known_limitations.md` (the limits line)

## Related Stored Artifacts
- `agent-working/stored_artifacts/TCK-20261224-AN-ITEM-A-BODY-CANNOT-CARRY-HIDES-EVERYTHING-ELSE-ON-ITS-TILE/` (plan.md, investigation.md, test_plan.md)

## Related Code Areas
- `src/engine/spatial_query.py`, `src/engine/pipeline_phases/interactions.py`, `src/engine/carcass.py`

## Assumptions / Open Questions
- Not measured in a full world: how often a body meets this.

## Durable state, lifecycle and clocks
None: the choice is read from the state each tick.

## Problem
One item that a body cannot carry makes everything else on that tile unreachable for it.

## Approach
One `can_take` test lifted from `InteractionSystem.enforce`, and one picker in src/engine used by the router and `loot_refusal`: node, then ground items newest first (dropped_tick, purse before items in one tick, then id), then corpses; the first thing the body can take, and a held target is kept. The canonical ground-item record writes dropped_tick and source_entity_id for every item, in its own commit first. Plan: stored_artifacts plan.md.

## Revert Path
Revert the commit.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
