---
status: active
layer: economy
authority: P1
audience: agent
artifact_type: investigation
ticket_id: TCK-20261225-A-LOOTER-TAKES-WHAT-FITS-FROM-A-CORPSE-AND-THE-REST-STAYS
phase: open
date: 2026-12-25
tags: []
---

# Investigation (main 105ab6070; #1347 and rpg-implementer-ubuntu-2's goods branch read at their heads)

- `interaction.py`: a corpse offers `corpse_take(...).items` (taboo meat already out) and `InventoryService.can_add_items` must fit them all, else the channel resets. #1347's `can_take` and `first_takeable` use the same pair.
- `conservation._corpse_result`: moves `intent.items_add`, refuses when the running bag cannot hold all, and keeps a corpse stack only if its item id was not taken. With a part take that destroys the second stack of an item, or the rest of a stack.
- Goods branch: `conservation._what_fits(bag, stacks)` is the fitted part by unit, over `place_stacks`; `_inherit_result` takes it from the running bag.
- `can_add_items([])` is True: an empty fitted offer must be told apart from an empty corpse, or a full body channels for ever on a corpse with no coin.
- `place_stacks` leaves an unknown item id over, so it no longer blocks; its rejection event is raised today only when the whole take is refused.
- `food_observation.corpse_food_taken` reports the whole take as the food gained: it would over-report a part take. `loot_refusal` counts only what the taboo leaves: unchanged.
- `run_ledger` meat books already separate a part-looted body from one taken whole.
- A body a transfer touched on its decay tick is kept that tick (`leave_decayed_goods`): existing rule, unchanged.
