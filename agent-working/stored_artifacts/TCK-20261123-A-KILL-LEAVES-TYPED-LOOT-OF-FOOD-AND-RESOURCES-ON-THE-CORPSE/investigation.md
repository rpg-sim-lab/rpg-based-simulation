---
status: active
layer: world
authority: P1
audience: agent
artifact_type: investigation
ticket_id: TCK-20261123-A-KILL-LEAVES-TYPED-LOOT-OF-FOOD-AND-RESOURCES-ON-THE-CORPSE
phase: open
date: 2026-12-25
tags: []
---

# Investigation (main a384b475e; ticket is a month old, every fact rechecked)

| fact in the ticket | on main now |
|---|---|
| meat is put on the corpse at death | yes: `carcass.body_meat`, added in `ApplyPlanBuilder._body_of` (`apply_plan.py`, one call) |
| the corpse inventory is the loot | yes: `CorpseState.items` |
| `body_models.yaml` has no resource yields | yes; it has `meat_yield` per model, nine models |
| undead shares `spirit_body` with spirits | yes: needs a species override |
| diet gate might take a non-food item (item 6) | no: `kind_can_eat_item` is False for an item with no food class, and `corpse_meal` needs hunger recovery > 0. No change needed |
| items hide, bone, silk, scale, slime_gel | none exist (`wolf_pelt` and `beast_fang` are other items) |
| resources decay with the corpse | **not by itself**: `corpse_goods.corpse_remains` drops every stack except `raw_meat` to the ground at decay. Without a change, hide and bone would become ground items |

## Other readers of a corpse's stacks
- Rising (`risen.py`) consumes a corpse through `corpse_remains`: yields must leave there too.
- `economy._without_decay_of_looted_bodies` drops the decay record of a corpse looted on the same tick.
- Shop sale (`shop_sale.spare_quantity`) sells every `MATERIAL` item: yields become sellable at their base value (the approved values).
- The food taboo (`corpse_take`) refuses only `raw_meat`: a body may loot the bone of its own kind (take rule unchanged, ticket Scope 4).

## A nearly full bag (rpg-planner's question)
A corpse loot is all or nothing: `interaction.py` offers every takeable stack and `can_add_items` must fit them together; a refusal resets the channel. **So today's rule, unchanged, would give a nearly full bag nothing from the corpse, meat included, once bone or hide is added.** Eating at the corpse (`CORPSE_FOOD`) is not affected. PR #1347 (not merged) uses the same test to decide whether a tile offers the corpse at all, so such a body would skip the corpse.

## Other work in flight
- `rpg-implementer-ubuntu-2` goods/inheritance (2563f96c7, not on main): adds `_makes_body`; `_body_of` and its `body_meat(entity)` argument stay. The heir takes from the dead body's bag; yields are added only to the corpse, so hide and bone never go to an heir.
- #1347: `_offered_items` / `can_take` call `_proposed_items`.
- #1348: old age makes a corpse through the same step, so it yields too.
