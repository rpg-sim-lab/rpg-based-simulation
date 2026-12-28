---
status: historical
layer: economy
authority: P2
audience: agent
ticket_id: TCK-20261226-BUY-AND-SELL-USE-THE-SHOP-THE-BODY-STANDS-AT
artifact_type: plan
phase: done
date: 2026-12-28
tags: []
---

# Plan (TCK-20261226-BUY-AND-SELL-USE-THE-SHOP-THE-BODY-STANDS-AT)
Written at close: the ticket declares route R2 and these files were not written before the code.

1. One helper, `shop_at(entity, buildings)` in `src/town/shop.py`: the nearest functional shop within Manhattan distance 2, then the lowest id.
2. `buy_item` and `sell_item` use it. The callers pass the buildings, so no new read of the true map appears.
3. Revert: revert the commit.
