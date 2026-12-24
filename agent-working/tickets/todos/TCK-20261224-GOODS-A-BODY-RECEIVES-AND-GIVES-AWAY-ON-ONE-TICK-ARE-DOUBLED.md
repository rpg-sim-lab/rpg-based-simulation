---
status: active
layer: economy
authority: P1
audience: agent
ticket_id: TCK-20261224-GOODS-A-BODY-RECEIVES-AND-GIVES-AWAY-ON-ONE-TICK-ARE-DOUBLED
phase: open
date: 2026-12-24
tags: []
---

# TCK-20261224-GOODS-A-BODY-RECEIVES-AND-GIVES-AWAY-ON-ONE-TICK-ARE-DOUBLED

## Title
Goods a body receives and gives away on one tick are doubled

## Status
OPEN

## Tier
standard

## Type
bug

## Priority
P2

## Route
R1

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
- Whether a shop sale can share a tick with a harvest or a loot was not checked.

## Durable state, lifecycle and clocks
No new durable state.

## Problem
## Approach
## Revert Path
## Implementation Notes
## Test Summary
## Files Changed
## Completion Summary
