---
status: active
layer: economy
authority: P1
audience: agent
ticket_id: TCK-20261224-A-TRANSFER-OF-SPLIT-STACKS-IS-ACCEPTED-WITH-TOO-LITTLE-ROOM-AND-THE-REST-IS-DESTROYED
phase: open
date: 2026-12-24
tags: []
---

# TCK-20261224-A-TRANSFER-OF-SPLIT-STACKS-IS-ACCEPTED-WITH-TOO-LITTLE-ROOM-AND-THE-REST-IS-DESTROYED

## Title
A transfer of several stacks of one item is accepted with too little room, and what does not fit is destroyed

## Status
OPEN

## Tier
standard

## Type
bug

## Priority
P1

## Route
R1

## Estimate
files 3; src small; layers 1

## Request Summary
Found by the independent review of TCK-20261224-A-BODY-THAT-PAYS-AND-DIES-ON-ONE-TICK-LEAVES-ITS-HEIR-COIN-IT-NO-LONGER-HAS and run again on main (3bafb548b) by rpg-implementer-ubuntu-3. It breaks the conservation of goods (EXCH-02).

A body with one free slot takes stacks of 7, 8 and 13 wood (28; a stack holds 20). The room check says yes. The body ends with 20 and 8 are gone. The same happens to a looter at a corpse and to an heir.

The room check fills each new stack against the inventory, but does not add what it filled to its working copy, so it counts the same free space again for the next stack.

Which paths reach it today (read in code; the first two were also run):
- Looting a corpse: yes. A bag can hold two part-full stacks of one item, because a sale or a meal takes from the first stack. The corpse keeps those stacks.
- An estate: yes, for the same reason.
- A chest or goods on the ground: the same check, when they hold several stacks of one item.
- Trade, craft, harvest, wages: no. Each hands over one stack per item.
- Home storage: the same check, but nothing in the game calls it today.

A second fault in the same check: it looks at the first stack of the item only, so a bag with a full stack and a part-full one is refused although it has room.

## Scope
1. The room check counts the space an earlier stack of the same transfer already took.
2. Tests for a looter and an heir, with a control that has room. World totals of the item must match.

## Out of Scope
- Taking part of a transfer that does not fit: today a transfer goes whole or not at all.

## Acceptance Criteria
- The transfer is refused when the goods do not fit, and the total stays the same. The test fails without the fix.

## Related Tickets
- TCK-20261224-A-BODY-THAT-PAYS-AND-DIES-ON-ONE-TICK-LEAVES-ITS-HEIR-COIN-IT-NO-LONGER-HAS

## Related Docs
- docs/mechanics/03_economic_laws.md, docs/mechanics/resource_conservation_contract.md

## Related Stored Artifacts
- none

## Related Code Areas
- src/core/inventory.py (`can_add_items`, `apply_update`)

## Assumptions / Open Questions
- How often split stacks reach a body with little room in a real run is not known.

## Durable state, lifecycle and clocks
No new durable state.

## Problem
## Approach
## Revert Path
## Implementation Notes
## Test Summary
## Files Changed
## Completion Summary
