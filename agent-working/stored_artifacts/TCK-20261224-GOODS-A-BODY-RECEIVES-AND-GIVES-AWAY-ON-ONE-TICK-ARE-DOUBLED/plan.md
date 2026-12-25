---
status: active
layer: economy
authority: P1
audience: agent
artifact_type: plan
ticket_id: TCK-20261224-GOODS-A-BODY-RECEIVES-AND-GIVES-AWAY-ON-ONE-TICK-ARE-DOUBLED
phase: open
date: 2026-12-25
tags: []
---

# Plan

`core/inventory.py`: one function does "remove, then carry the shortfall into the adds": remove `items_remove` from the start bag; what could not be taken, per item id, is subtracted from `items_add`. `apply_update` and `can_add_items_with_removals` both use it. `merge` and `taking` are unchanged.

Result: item totals equal the parts applied in order, whatever side `merge` put first, **as long as every accepted removal was checked against goods held at that moment**. (A removal that came before the receipt and found nothing would, in order, leave the receipt whole; this rule shrinks it.) With several adds of one item, they shrink in the bag order of the adds, and an add that reaches zero is dropped. A removal larger than bag plus adds takes what there is, as today.

## Who produces a removal (planner point 1)
Checked against the running bag or stock: sale (`_shop_sell_result`, also the progression resolver's `broken_mug`), craft and blacksmith (`CRAFTING`), carried meal, corpse meal (against the corpse), shop buy (`_stock_now` counts staged stock), storage deposit (the depositor's running bag), estate (`taking`). `repair.py` removes a kit the start bag holds, with no resolver.

**Not fully: `HOME_STORAGE` withdrawal** (`conservation.py`) checks the storage as the tick began and ignores what was already staged, so two withdrawals on one tick can both be accepted for one stock. The goods are doubled today, with or without this fix. Nothing in the game calls the withdrawal. Code waits for the planner's ruling.

No new state or seam, no design-fit. No state hash or pin is expected to move (only an update whose removal the start bag cannot cover changes). Code after the goods branch is in main.

## The storage as the tick stands (planner ruling, 2026-12-25)
One running view of a home storage serves both the withdrawal's stock check and the deposit's room check. Rows: two withdrawals; two deposits of which only one fits; a deposit then a withdrawal on one tick. Each has a two-tick control. `repair.py` stays a named known limit.
