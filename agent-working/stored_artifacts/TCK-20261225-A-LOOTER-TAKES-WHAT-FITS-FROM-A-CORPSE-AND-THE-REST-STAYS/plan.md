---
status: active
layer: economy
authority: P1
audience: agent
artifact_type: plan
ticket_id: TCK-20261225-A-LOOTER-TAKES-WHAT-FITS-FROM-A-CORPSE-AND-THE-REST-STAYS
phase: open
date: 2026-12-25
tags: []
---

# Plan

Code starts after the goods PR and #1347 are in main.

1. `core/inventory.py`: move `_what_fits` here as `what_fits(bag, stacks)`; the heir imports it. No second fitting rule.
2. `engine/carcass.py`: `corpse_offer(taker, state, corpse) -> Optional[List[ItemStack]]`: `corpse_take`, sorted: stacks this body may eat first (`appraisal.kind_can_eat_item`; taboo meat is already out), then by item kind in one declared tuple `(CONSUMABLE, WEAPON, ARMOR, MATERIAL, CURRENCY, OTHER)`, ties by item id; then `what_fits` against the taker's bag. None when the corpse holds nothing for the taker (as now), or holds items of which none fits and no coin.
3. `engine/interaction.py`: the corpse branch of `_proposed_items` returns `corpse_offer`. So `can_take`, the tile picker and `enforce` follow it. When a corpse holds an unknown item id, the rejection event is still raised, once: when the intent is emitted, or at the reset when nothing is offered.
4. `core/conservation.py`, `_corpse_result`: take `what_fits(running bag, intent.items_add)`, as the heir does, so an earlier transfer of the tick that filled the bag leaves a part, not a refusal; refused `INVENTORY_FULL` only when nothing fits and there is no coin. The corpse is debited per item id by quantity; it is removed when nothing is left.
5. `ai/goals/food_observation.py`: `corpse_food_taken` reads `corpse_offer`.

The corpse keeps its `decay_tick`; the rest is open to the next looter and leaves by today's decay path. Nothing is remembered about a refusal: `can_take` reads the bag and the corpse each time.

The take does not depend on the order of the stacks on the corpse. `corpse_offer` reads the bag at the start of the tick; the resolver fits again with the running bag, and the corpse is debited by that second result, not by the intent.

Design-fit: FIT (2026-12-25). Its note for kill loot: a later quest item would rank as OTHER, last; the quest ticket checks it is not left behind.

## Seams
| seam | signature | callers |
|---|---|---|
| moved | `core.inventory.what_fits(bag: InventoryComponent, stacks: List[ItemStack]) -> List[ItemStack]` | `conservation.py` (heir, looter), `carcass.py` |
| new | `carcass.corpse_offer(taker: EntityState, state: AuthoritativeState, corpse: CorpseState) -> Optional[List[ItemStack]]` | `interaction.py`, `food_observation.py` |

## Docs
ch03 3.2 "Looting": a looter takes what fits, by unit, food it may eat first; the rest stays. No ledger or divergence edit; rows named in the PR body.

## Disclosed in the PR body
The take rule changes against #715 7097645868. State hashes move where a bag was too full for a whole corpse. Such bodies now gain goods, coin and food (how often: not measured).
