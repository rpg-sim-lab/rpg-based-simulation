---
status: active
layer: economy
authority: P1
audience: agent
ticket_id: TCK-20261228-A-FULL-SHOP-PAYS-FOR-GOODS-THAT-THEN-VANISH
phase: open
date: 2026-12-28
tags: []
---

# TCK-20261228-A-FULL-SHOP-PAYS-FOR-GOODS-THAT-THEN-VANISH

## Title
A shop buys only what its shelves can hold, and its shelves hold more than a backpack

## Status
INPROGRESS

## Tier
hotfix

## Type
bug

## Priority
P1

## Route
R2

## Estimate
files 6; src 30 to 80 lines; layers 2

## Request Summary
When a body sells to a shop with too little room, the shop pays for every unit and the units that do not fit are lost. Found by the scenario run of the gear buying branch (host job q973).

## Scope
1. **The sale law.** The resolver of a shop sale refuses a sale that does not fit the shop as this tick stands (earlier sales of the same tick count), with the reason code the home storage deposit already uses. The home storage branch is the pattern.
2. **The sale plan.** `plan_sale` offers only the units that fit and prices only those; with no room it returns None, which already ends the errand on arrival.
3. **The room is data.** A building kind may declare its shelf room (slots and weight) in data/content/world/buildings.yaml; without it the present 16 slots and 50 weight stay. The shop gets 40 slots and 200 weight as first values.

## Out of Scope
- What empties a shop over time (restocking, consumption, trade between towns).
- Item weights.

## Acceptance Criteria
- Shop nearly full: the seller keeps what did not fit and is paid only for what was taken; coin and goods add up over both sides.
- Two sellers in one tick at a shop with room for one: nothing is lost.
- Shop full: no sale, no coin moves, the errand ends and is not taken up again every tick.
- Control: a shop with room buys as before.
- The two scenes that lost goods in q973 pass unchanged: the one-sale scene (S1 SELL) and the heir scene after the trades of the death tick.
- The room declared in data is the room of the compiled shop.

## Related Tickets
- TCK-20261226-SHOPS-CARRY-GEAR-AND-BODIES-BUY-BETTER-GEAR (needs this: its stock fills the shop to 48 of 50)
- TCK-20261226-BUY-AND-SELL-USE-THE-SHOP-THE-BODY-STANDS-AT

## Related Docs
- docs/mechanics/03_economic_laws.md, "Selling to Shops"
- docs/simulation/town_contract.md

## Related Stored Artifacts
None

## Related Code Areas
- src/core/conservation.py, src/engine/shop_sale.py, src/core/inventory.py, src/worldbuilding/compiler.py, src/worldassembly/building_profile.py, src/content/schema.py

## Assumptions / Open Questions
- Cause read in the code, and consistent with the counts of q973; not reproduced on its own.
- On main a shop starts at 17 of 50, so it is full after 33 units of wood or ore; how often that happens in long runs is not known.

## Durable state, lifecycle and clocks
None new: the inventory of a building already stores its slots and weight limit.

## Problem
`_shop_sell_result` checks the purse and the seller's goods, not the shop's room; applying the update then drops what does not fit.

## Approach
Give the shop sale the room check of the home storage deposit, cut the plan to what fits, and declare the shelf room in data.

## Revert Path
Revert the commit of this ticket.

## Implementation Notes
`conservation._shelves_now` gives the resolver the shop's inventory as the tick stands; `plan_sale` cuts with the same placement the apply step uses; the door verdict (`known_places`) also refuses a body whose spare goods the shelves can hold none of, so the errand is not taken up again at once. A sale refused only by a same-tick race files the seller's capacity blocker, as the home storage deposit does.

## Test Summary

## Files Changed

## Completion Summary
