---
status: historical
layer: economy
authority: P1
audience: agent
ticket_id: TCK-20261224-A-TRANSFER-OF-SPLIT-STACKS-IS-ACCEPTED-WITH-TOO-LITTLE-ROOM-AND-THE-REST-IS-DESTROYED
phase: done
date: 2026-12-24
tags: []
---

# TCK-20261224-A-TRANSFER-OF-SPLIT-STACKS-IS-ACCEPTED-WITH-TOO-LITTLE-ROOM-AND-THE-REST-IS-DESTROYED

## Title
A transfer of several stacks of one item is accepted with too little room, and what does not fit is destroyed

## Status
DONE

## Tier
standard

## Type
bug

## Priority
P1

## Route
R2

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
The room check and the apply step placed goods by different code. The check counted the same free space again for each stack of one transfer and looked only at the first stack of an item, so it accepted goods that did not fit, and the apply step destroyed the rest. (before the fix: src/core/inventory.py:80, `can_add_items`).

## Approach
One placement function, `place_stacks`, places all stacks of a transfer together against one working bag (top up every part-full stack of the item, then open new stacks, unit by unit under one weight rule with a small stated tolerance). The room checks (`can_add_items`, `can_add_item`, `can_add_items_with_removals`) and the apply step (`apply_update`) all use it, and removals use one shared `remove_stacks`. What the check accepts, the apply step stores in full. Entry point and signature of `can_add_items` unchanged.

## Revert Path
Revert the PR: the room check and the apply step go back to their own placement code; no data or state shape changes.

## Implementation Notes
- Weight: `units_that_fit` is the one rule for how many units fit; a sum of float weights may be up to 1e-6 over the limit and still fit, so an exact fit with weights like 0.2 fits whichever order the sum was built in. A weightless item always fits (the old apply loop divided by zero for a bag already over its limit); a bag over its limit takes nothing with weight, as before.
- Shop purchase: `can_add_item` said yes with a full stack of the item and no free slot. The purchase is checked again in resolve (`inventory_full` for SHOP_BUY), so the paid item was refused there, not destroyed: the fault was a yes that is refused later. The home storage deposit used the same check; it is now the shared one too.
- Home storage reads the storage as it was when the tick began, so two deposits or two withdrawals on one tick could pass on the same space or goods. Nothing in the game produces a HOME_STORAGE transfer today (`HomeStorageService.transfer_to_home` and `transfer_from_home` have no caller in src), so it cannot happen now.
- Estate: the estate goes to one heir only (the named heir, else the default heir by bond). A refused INHERIT is not offered to anyone else: nothing is debited, and all of it stays on the dead body's own inventory. The scenario shows it with a death of old age, the one death where the estate moves today; that death leaves no corpse, so the refused goods are counted but out of reach. A starved body's heir gets nothing (the corpse takes the goods first); a killed body's heir inherits. Both filed as TCK-20261224-A-BODY-THAT-STARVES-LEAVES-ITS-HEIR-NOTHING-AND-GOODS-LEFT-AFTER-OLD-AGE-ARE-OUT-OF-REACH (measured with the real kernel, numbers there).
- A looter refused at a corpse leaves the corpse as it was; it may try again on a later tick. That retry belongs to TCK-20261224-AN-ITEM-A-BODY-CANNOT-CARRY-HIDES-EVERYTHING-ELSE-ON-ITS-TILE.
- Several transfers of one body in one tick are checked on the running bag and applied once as a merged update, every removal before every add. Where removals take only goods held when the tick began, the merged apply equals the sequence (property test, zero mismatches). Goods received and given away on the same tick can be doubled or lost; that is TCK-20261224-GOODS-A-BODY-RECEIVES-AND-GIVES-AWAY-ON-ONE-TICK-ARE-DOUBLED (lines added there; a strict xfail reproduces it).
- An apply step called without a check still drops what does not fit, as before (out of scope).

## Test Summary
- tests/unit/resource/test_split_stack_room.py: 9 passed, 1 strict xfail (the same-tick receive-and-give case, on its own ticket).
- tests/mechanic_scenarios/test_split_stack_transfers_conserve_goods.py (real kernel, run_with_control, a human looter and a goblin heir): 2 passed; both fail on the old inventory code (8 wood destroyed).
- State hashes of frontier_living_world, frontier_marches and simq_scale_stress_seed42, seed 42, 300 ticks: equal to the old code on every tick, run again on the tree merged with main d1641d699.
- On that tree codebase.health is OK and the import contracts are 17 kept, 0 broken.
- Not slow: tests/unit/resource, economy, core, engine, the resource-conservation kernel test and the heir scenarios: 3439 passed; 3 failed under two workers and passed alone (a digest audit test, a guild flag test, the heir scenario).
## Files Changed
- src/core/inventory.py
- tests/unit/resource/test_split_stack_room.py (new)
- tests/mechanic_scenarios/test_split_stack_transfers_conserve_goods.py (new)
- docs/engine/known_limitations.md (split-stack line removed; doubled-goods line says doubled or lost; inheritance line added)
- agent-working/tickets/todos/: the doubled-goods ticket (loss case added) and the new inheritance ticket

## Completion Summary
What the room check accepts, the apply step now stores in full: both use one placement function, so a looter or an heir with too little room is refused and the goods stay where they were. No state hash moves in the three gate worlds. Found on the way and filed, not fixed here: goods received and given away on one tick can be doubled or lost (existing ticket, strict xfail); a starved body's heir gets nothing and goods left after a death of old age are out of reach (new ticket, with rpg-planner's ruling).
Parity: rows RPG-RES-003/004/005/201 and TOWN-011/012/013 cover this behaviour; not edited (ledger updates are per milestone).
