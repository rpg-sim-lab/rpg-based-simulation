---
status: historical
layer: economy
authority: P1
audience: agent
ticket_id: TCK-20261226-BUY-AND-SELL-USE-THE-SHOP-THE-BODY-STANDS-AT
phase: done
date: 2026-12-26
tags: []
---

# TCK-20261226-BUY-AND-SELL-USE-THE-SHOP-THE-BODY-STANDS-AT

## Title
Buy and sell use the shop the body stands at, not the first shop in the list

## Status
DONE

## Tier
hotfix

## Type
bug

## Priority
P2

## Route
R2

## Estimate
files 3; src small; layers 1

## Request Summary
`ShopService.buy_item` and `sell_item` took the first functional shop in `state.buildings` and then checked its distance, so a body
standing at any other shop could neither buy nor sell.

## Scope
One shared helper, `shop_at`, used by both.

## Out of Scope
The gear goal (TCK-20261226-SHOPS-CARRY-GEAR-AND-BODIES-BUY-BETTER-GEAR). `ShopSystem.enforce` and the SELL action, which already use the building reached.

## Acceptance Criteria
- [x] With two shops, a body at the second buys and sells there.
- [x] At no shop, both return None, as before.
- [x] The affected tests pass.

## Related Tickets
TCK-20261226-SHOPS-CARRY-GEAR-AND-BODIES-BUY-BETTER-GEAR

## Related Docs
docs/simulation/town_contract.md

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261226-BUY-AND-SELL-USE-THE-SHOP-THE-BODY-STANDS-AT/ (plan and test plan, written at close)

## Related Code Areas
src/town/shop.py

## Assumptions / Open Questions
The gear plan's commit 1 gives `buy_item`/`sell_item` a shop-building argument. It is not added here: no caller has a building to pass, and a
required argument or a new buildings read in the action-intent adapter would move existing test callers and allowlist pins.

## Durable state, lifecycle and clocks
None.

## Problem
A body at a shop that was not first in the list was refused.

## Approach
`shop_at(entity, buildings)` returns the nearest functional shop within Manhattan distance 2, then the lowest id. It takes the buildings from its two
callers, so the true-map reads stay where they were.

## Revert Path
Revert the commit.

## Implementation Notes
Callers: `ActionIntentAdapter` BUY_ITEM (no building in its payload) and `ShopAction.buy`/`sell`. `sell_item` has no other caller in `src/`.
Four compiled worlds have two shops (frontier_extended, frontier_living_world, swamp_border_world, urban_political): a body at the second shop there was refused and now trades at it. The rule takes the shop the body stands at, so it does not rely on a count.

## Test Summary
Full kit q979 on 8ccd41518: unit 15966 passed, 1 failed (a unit test's shop started over the default shelf limits; its limits are now the content shop's, no assert touched); integration 1494 passed, 1 failed (bravery quartile, which fails on the base too); architecture 409 and SimQ 655 passed; mypy 0 new, import contracts 17 kept.

## Files Changed
- src/town/shop.py
- tests/unit/world/test_shop_resolves_through_service_reach.py
- docs/simulation/town_contract.md

## Completion Summary
`buy_item` and `sell_item` use the shop the body stands at (`shop_at`); a two-shop test covers it.
