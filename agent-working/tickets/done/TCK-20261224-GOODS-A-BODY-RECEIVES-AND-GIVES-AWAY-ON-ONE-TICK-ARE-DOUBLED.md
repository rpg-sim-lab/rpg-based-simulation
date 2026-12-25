---
status: historical
layer: economy
authority: P1
audience: agent
ticket_id: TCK-20261224-GOODS-A-BODY-RECEIVES-AND-GIVES-AWAY-ON-ONE-TICK-ARE-DOUBLED
phase: done
date: 2026-12-24
tags: []
---

# TCK-20261224-GOODS-A-BODY-RECEIVES-AND-GIVES-AWAY-ON-ONE-TICK-ARE-DOUBLED

## Title
Goods a body receives and gives away on one tick are doubled

## Status
DONE

## Tier
standard

## Type
bug

## Priority
P2

## Route
R3

## Estimate
files 3; src small; layers 1

## Request Summary
Found by the independent review of TCK-20261224-A-BODY-THAT-PAYS-AND-DIES-ON-ONE-TICK-LEAVES-ITS-HEIR-COIN-IT-NO-LONGER-HAS and run again on main (3bafb548b) by rpg-implementer-ubuntu-3. It breaks the conservation of goods (EXCH-02).

A body that loots 3 wood and puts 3 wood in its home storage on one tick ends with 3 wood, and the storage has 3 more. The tick's changes are merged into one update, and the apply step takes items out before it puts items in. The removal finds nothing, and the wood then arrives.

Not reachable in play today, as far as read: nothing in the game calls the home storage deposit, and a body does one act a tick. It becomes real with the first pair of a receipt and a gift on one tick.

What would make it reachable: any change that lets a body give away, on one tick, goods it did not hold when the tick began. Today a sale, a craft and a carried meal each pick their goods from the bag as it was at the start of the tick, so the removal always finds them. The traps are:
- calling the home storage deposit from the game;
- picking goods for a sale, craft, gift or meal from the tick's running stock instead of the bag at its start;
- two gifts of the same goods on one tick, with a receipt on that tick that covers the second.

Found while fixing TCK-20261224-A-TRANSFER-OF-SPLIT-STACKS-IS-ACCEPTED-WITH-TOO-LITTLE-ROOM-AND-THE-REST-IS-DESTROYED: the merged apply can also lose goods. The copy left by a removal that found nothing takes room, and a later receipt no longer fits. Smallest case: an empty bag (5 slots, weight 40) receives wood 3, stone 16, wood 11, wood 6 and berries 23 and gives away wood 2; in sequence it ends with wood 18, stone 16, berries 23, merged with wood 20 (2 doubled) and berries 20 (3 lost).
Reproduction: `test_a_removal_of_goods_received_on_the_same_tick_is_applied_as_in_the_sequence` in tests/unit/resource/test_split_stack_room.py, a strict xfail with this ticket id; the fix turns it red, then remove the mark.

## Scope
1. The merged update gives the same result as its parts applied in order. `InventoryUpdate.taking` already does this for an estate.
2. A test that receives and gives away on one tick, with a control on two ticks.

## Out of Scope
- Calling the home storage from the game.

## Acceptance Criteria
- Item totals match in the scene above. The test fails without the fix.

## Related Tickets
- TCK-20261224-A-BODY-THAT-PAYS-AND-DIES-ON-ONE-TICK-LEAVES-ITS-HEIR-COIN-IT-NO-LONGER-HAS

## Related Docs
- docs/mechanics/03_economic_laws.md, docs/mechanics/resource_conservation_contract.md

## Related Stored Artifacts
- none

## Related Code Areas
- src/core/update_models/inventory.py (`merge`, `taking`), src/core/inventory.py (`apply_update`), src/engine/economy.py

## Assumptions / Open Questions
- A shop sale can share a tick with a quest reward, not with a harvest or a loot completion. The fault is not reachable today: `plan_sale` takes from the bag as the tick began.
- `repair.py` removes a kit without a resolver: a named known limit.
- A new home storage has two sizes: TCK-20261225-A-NEW-HOME-STORAGE-HAS-TWO-SIZES-SO-A-HEAVY-FIRST-DEPOSIT-LOSES-GOODS.

## Durable state, lifecycle and clocks
No new durable state.

## Problem
A removal of goods that only arrive on the same tick finds nothing: a copy stays, and its room can push out a later receipt (src/core/inventory.py:184).

## Approach
What a removal cannot take from the bag is taken from what the same update adds.

## Revert Path
Revert the commit.

## Implementation Notes
`remove_then_carry` (core/inventory.py) takes removals from the bag and the shortfall from the update's adds; the apply step and the room check with removals both use it. The home storage's stock check and room check read the storage with this tick's staged changes (conservation.py); economy.py passes them in from both resolve calls.

## Test Summary
Home storage rows (two withdrawals; two deposits of which one fits; deposit then withdrawal), each against two ticks; real-kernel scenario (human and goblin, wood and stone, loot and gift on one tick against two ticks; a body dying that tick); all fail without the fix. tests/tools 8759 passed; architecture, unit resource and core 1441; unit engine 2665; unit observability and mechanic_scenarios 2032; none failed (not slow). mypy gate passes; health gate shows only report-only duplicate blocks.

## Files Changed
src/core/inventory.py, src/core/conservation.py, src/engine/economy.py, docs/engine/known_limitations.md, three test files, the storage-size ticket.

## Completion Summary
Goods received and given away on one tick are neither doubled nor lost. No state hash or pin moved.
