---
status: active
layer: economy
authority: P1
audience: agent
artifact_type: investigation
ticket_id: TCK-20261224-GOODS-A-BODY-RECEIVES-AND-GIVES-AWAY-ON-ONE-TICK-ARE-DOUBLED
phase: open
date: 2026-12-25
tags: []
---

# Investigation (main 105ab6070; goods branch rpg-ubuntu-2-estate-goods at 2563f96c7)

- `InventoryService.apply_update` removes from the start bag, then places the adds. A removal the start bag cannot cover is dropped, so the adds arrive whole.
- `can_add_items_with_removals`, the resolver's room check, does the same.
- `InventoryUpdate.merge` concatenates, and callers do not agree on which side is earlier (`economy.py` puts the new result first; `town_resolution.py` the earlier one). So the fix should not depend on merge order.
- The strict xfail in `tests/unit/resource/test_split_stack_room.py` is the red test.
- The goods branch changes `conservation.py` only; `InventoryUpdate.taking` is unchanged.
- Not reachable in play (ticket): no pinned run should move.
