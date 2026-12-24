---
status: active
layer: observability
authority: P1
audience: agent
ticket_id: TCK-20261224-A-TRADE-EVENT-NAMES-THE-SHOP-THE-ITEM-AND-THE-PRICE
phase: open
date: 2026-12-24
tags: []
---

# TCK-20261224-A-TRADE-EVENT-NAMES-THE-SHOP-THE-ITEM-AND-THE-PRICE

## Title
A trade event names the shop, the item and the price

## Status
OPEN

## Tier
standard

## Type
feature

## Priority
P3

## Route
R1

## Estimate
files 5; src small; layers 1

## Request Summary
Found while planning the day chronicle (TCK-20261224-A-DAY-CHRONICLE-LISTS-DEATHS-KILLS-BIRTHS-AND-TRADES-WITH-CAUSES, plan a4e94f3e5; read in code by rpg-implementer-ubuntu-2, not run). `shop_transaction` and `trade_executed` are both emitted for each accepted shop trade, and both carry only bought or sold. So the chronicle can say "body 12 bought", and not what, where or for how much.

## Scope
1. Say where the facts are still known. The plan found: the accepted intent's result keeps the shop's id; the per-trade transfer (items, gold, price multiplier) is cleared after it is resolved.
2. `shop_transaction` carries the shop id, item id, quantity and gold. The shaper only reads; the resolver hands it a typed record.
3. The chronicle's trade row shows them.

## Out of Scope
- Body-to-body trade: it does not exist.
- Any price or shop rule. Removing `trade_executed` (name its readers in the PR body; do not cut it here).

## Acceptance Criteria
1. Through the real kernel, one purchase and one sale each give one `shop_transaction` with the shop, item, quantity and gold, equal to what the body and the shop gained and lost.
2. The state hash is the same before and after the change.
3. The chronicle row shows them; an old event without the fields still reads.

## Related Tickets
- TCK-20261224-A-DAY-CHRONICLE-LISTS-DEATHS-KILLS-BIRTHS-AND-TRADES-WITH-CAUSES (first)

## Related Docs
- docs/engine/contracts/api_protocol_contract.md
- docs/mechanics/03_economic_laws.md

## Related Stored Artifacts
None.

## Related Code Areas
src/observability/event_shapers.py, src/observability/live/, src/core/conservation.py

## Assumptions / Open Questions
- Whether SimQ's economy scorer reads these events by count only: check first.

## Durable state, lifecycle and clocks
None. An event payload only.

## Problem
A trade is recorded without its content, so nobody can follow what a town sells.

## Approach
Pass the resolved trade's facts to the existing event.

## Revert Path
Revert the PR.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
