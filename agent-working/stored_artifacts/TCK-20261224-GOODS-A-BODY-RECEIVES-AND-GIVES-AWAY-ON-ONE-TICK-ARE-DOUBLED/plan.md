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

Result: item totals equal the parts applied in order, whatever side `merge` put first. A removal larger than bag plus adds takes what there is, as today.

No new state or seam, no design-fit. No state hash or pin is expected to move (only an update whose removal the start bag cannot cover changes). Code after the goods branch is in main.
