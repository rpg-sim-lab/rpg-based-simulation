---
status: active
layer: economy
authority: P1
audience: agent
ticket_id: TCK-20261223-THE-INN-STOCKS-BREAD-THAT-IS-NOT-A-CONTENT-ITEM
phase: open
date: 2026-12-23
tags: []
---

# TCK-20261223-THE-INN-STOCKS-BREAD-THAT-IS-NOT-A-CONTENT-ITEM

## Title
The inn stocks bread that is not a content item

## Status
OPEN

## Tier
hotfix

## Type
bug

## Priority
P3

## Route
R1

## Estimate
files 3; src 0; layers 1

## Request Summary
`data/content/world/buildings.yaml` declares the inn's stock as `{travel_ration: 20, bread: 10}`, but the content has no item `bread`. In a game run the item registry does not know it, so no body can buy it, carry it or eat it. Found by reading, 2026-12-23; no run was made to confirm it.

The tests hide it: until TCK-20261223-TESTS-RUN-THE-ENGINE-WITH-HARDCODED-ITEM-PRICES-INSTEAD-OF-THE-CONTENT-PRICES lands, they run with a hardcoded table in which bread is a real meal (30 hunger).

## Scope
1. rpg-planner and rpg-designer choose: declare bread as a content item (price, weight, hunger, food class), or remove it from the inn's stock.
2. Apply the choice in the content, and regenerate the compiled worlds that carry the stock.
3. Check whether the content validator should refuse a building stock that names an unknown item.

## Out of Scope
- The inn meal service: it is paid as a service and takes nothing from the stock.

## Acceptance Criteria
- Every item in every building's declared stock exists in the content.
- A test or the validator fails when a stock names an unknown item.

## Related Tickets
- TCK-20261223-TESTS-RUN-THE-ENGINE-WITH-HARDCODED-ITEM-PRICES-INSTEAD-OF-THE-CONTENT-PRICES (found there)
- TCK-20261009-FIRST-COIN-IS-DECLARED-WORLD-CONTENT-EXCH-02 (done; declared the stock)

## Related Docs
- docs/guidelines/intentional_divergences.md section 2.97
- docs/parity_ledger/town_resource.yaml (the entry on declared starting stock)

## Related Stored Artifacts
None.

## Related Code Areas
- data/content/world/buildings.yaml
- data/content/world/items.yaml
- src/core/inventory.py
- tests/unit/worldbuilding/test_first_coin_is_declared_content.py (expects the bread)

## Assumptions / Open Questions
- The choice in scope item 1 is open.
- Changing the stock changes compiled worlds, so state hashes and pins may move.

## Durable state, lifecycle and clocks
Building inventories in compiled worlds.

## Problem
The content sells an item it does not define.

## Approach
Decide, then change the content.

## Revert Path
Revert the PR.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
