---
status: historical
layer: economy
authority: P2
audience: agent
ticket_id: TCK-20261228-A-FULL-SHOP-PAYS-FOR-GOODS-THAT-THEN-VANISH
artifact_type: plan
phase: done
date: 2026-12-28
tags: []
---

# Plan (TCK-20261228-A-FULL-SHOP-PAYS-FOR-GOODS-THAT-THEN-VANISH)
Written at close: the ticket declares route R2 and these files were not written before the code.

1. `conservation._shop_sell_result` refuses a sale that does not fit the shop as the tick stands.
2. `shop_sale.plan_sale` cuts the units to what fits and prices only those.
3. `known_places` refuses at the door a body whose spare goods none fit, so the errand is not taken up again.
4. Shelf room is data per building kind; the shop gets 40 slots and 200 weight.
5. Revert: revert this ticket's commits and regenerate the resolved worlds.
