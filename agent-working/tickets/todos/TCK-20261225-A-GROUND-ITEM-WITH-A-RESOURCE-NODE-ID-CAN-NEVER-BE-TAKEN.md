---
status: active
layer: engine
authority: P1
audience: agent
ticket_id: TCK-20261225-A-GROUND-ITEM-WITH-A-RESOURCE-NODE-ID-CAN-NEVER-BE-TAKEN
phase: open
date: 2026-12-25
tags: []
---

# TCK-20261225-A-GROUND-ITEM-WITH-A-RESOURCE-NODE-ID-CAN-NEVER-BE-TAKEN

## Title
A ground item or purse with the same id as a resource node can never be taken

## Status
OPEN

## Tier
hotfix

## Type
bug

## Priority
P3

## Route
R3

## Estimate
files 3; src small; layers 1

## Request Summary
Found while making a tile offer the first takeable thing (TCK-20261224-AN-ITEM-A-BODY-CANNOT-CARRY-HIDES-EVERYTHING-ELSE-ON-ITS-TILE). Resource nodes, ground items and corpses are numbered apart, and `InteractionSystem` looks an id up as a node first. Found by reading the code only; not reproduced in a run.

## Scope
- A target that is a ground item or a purse is acted on as that thing, whatever node ids exist.

## Out of Scope
- What a tile offers first, loot values, inventory rules.

## Acceptance Criteria
- A ground item whose id equals a node's id can be taken, and the node can still be harvested.
- Two runs of one seed agree.

## Related Tickets
- TCK-20261224-AN-ITEM-A-BODY-CANNOT-CARRY-HIDES-EVERYTHING-ELSE-ON-ITS-TILE

## Related Docs
None yet.

## Related Stored Artifacts
None (hotfix).

## Related Code Areas
- `src/engine/interaction.py` (`can_take`, `enforce`), `src/engine/corpse_goods.py`, `src/worldbuilding/compiler.py`

## Assumptions / Open Questions
- Reach: a compiled world numbers nodes from 10000, and dropped items take `next_item_instance_id`, which starts at 1, so a long enough run reaches the node range. A purse takes its corpse's id (1000000 + entity id), so it needs a node numbered that high.

## Durable state, lifecycle and clocks
Not yet designed. A fix may change how a held target is recorded.

## Problem
`src/engine/interaction.py` resolves a target id as a node first, so a ground item with a node's id is never reached.

## Approach
Not chosen: one id space, or a target that carries its kind.

## Revert Path
Revert the commit.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
