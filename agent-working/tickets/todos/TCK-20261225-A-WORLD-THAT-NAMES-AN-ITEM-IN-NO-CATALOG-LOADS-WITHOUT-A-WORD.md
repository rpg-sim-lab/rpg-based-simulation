---
status: active
layer: world
authority: P1
audience: agent
ticket_id: TCK-20261225-A-WORLD-THAT-NAMES-AN-ITEM-IN-NO-CATALOG-LOADS-WITHOUT-A-WORD
phase: open
date: 2026-12-25
tags: []
---

# TCK-20261225-A-WORLD-THAT-NAMES-AN-ITEM-IN-NO-CATALOG-LOADS-WITHOUT-A-WORD

## Title
A world that names an item in no catalog loads without a word, and the item is then never taken

## Status
OPEN

## Tier
hotfix

## Type
bug

## Priority
P3

## Route
R2

## Estimate
files 4; src small; layers 2

## Request Summary
Since #1347 a tile offers a body the first thing it can take, so a node, ground item, chest or corpse item whose id is in no catalog is skipped silently. Before, the refusal was counted under `UNKNOWN_ITEM_REJECTION_KEY`. No load-time check was found for these ids (by reading): the catalog validator checks recipe ingredients and loot tables, and the world compiler falls back to the resource type for a yield. The current catalog's 21 resources name no unknown item.

## Scope
- A load-time check that every node's yield and every authored ground item, chest or corpse item names a catalog item, failing as loudly as recipes and loot tables do.
- `src/testing/scenario_runner.py`: its node yields `wood_log`; give it a real item.

## Out of Scope
- What a tile offers first; the picker's handling of an unknown id.

## Acceptance Criteria
- A world with an unknown node yield or authored item is refused at load, naming the id.
- Every shipped world still loads.

## Related Tickets
- TCK-20261224-AN-ITEM-A-BODY-CANNOT-CARRY-HIDES-EVERYTHING-ELSE-ON-ITS-TILE

## Related Docs
- `docs/content/pipeline_contract.md` (catalog validation)

## Related Stored Artifacts
None (hotfix).

## Related Code Areas
- `src/content/validator.py`, `src/worldbuilding/compiler.py`, `src/testing/scenario_runner.py`

## Assumptions / Open Questions
- Which of ground items, chests and corpses a world can author today is not traced.

## Durable state, lifecycle and clocks
None: a check at load.

## Problem
`src/core/inventory.py` refuses an unknown item id, and since #1347 the tile picker passes over it without counting it.

## Approach
Not designed.

## Revert Path
Revert the commit.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
