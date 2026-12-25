---
status: active
layer: world
authority: P1
audience: agent
artifact_type: plan
ticket_id: TCK-20261123-A-KILL-LEAVES-TYPED-LOOT-OF-FOOD-AND-RESOURCES-ON-THE-CORPSE
phase: open
date: 2026-12-25
tags: []
---

# Plan

## 1. Content
- `items.yaml`: `hide` (value 2, {small 0, medium 1, large 2}), `bone` (1, {0,1,2}), `silk` (2, {1,2,3}), `scale` (3, {0,1,2}), `slime_gel` (1, {1,2,3}). Category `material`, new field `quantity_by_size`. Weight and stack size: the material defaults (1.0, 20).
- `body_models.yaml`, new field `yields` (item ids, default empty): standard, small and large humanoid [bone]; quadruped_predator and small_quadruped [hide, bone]; arachnid [silk]; winged_reptilian [scale, bone]; amorphous [slime_gel]; spirit_body none.
- `species.yaml`, new optional field `yields`, which **replaces** the body's: lizardfolk [scale, bone]; troll [hide, bone]; undead [bone] (no meat already, its body declares none).
- Load check (`content/validator.py`): a yielded id is an item with `quantity_by_size` and no food class; sizes are the known bands.

## 2. Death step
`carcass.body_yield(entity)`: the species' yields, else the body model's; quantity from the item's table at the body's size; a zero or undeclared size gives no stack. `apply_plan.py` passes `body_meat(entity) + body_yield(entity)` where it passes the meat today. No name in code; cause of death plays no part.

## 3. Rot with the corpse
A **body product** is an item whose definition has `quantity_by_size`. `corpse_remains` returns body products as `rotted` (item id, quantity) instead of ground items. `world_dynamics` (decay) and `risen` (rising) write one `RESOURCE_DECAYED` world event per corpse and item, as `MEAT_DECAYED` is written; the looted-same-tick filter in `economy.py` covers both.
Consequence, accepted by rule: an item records no origin, so a body product a looter carried and died holding rots with its corpse too, as carried raw meat does today.

## 4. A nearly full bag still gets the meat
In `InteractionSystem._proposed_items`, corpse only: when the whole take does not fit, offer the other stacks (main's all-or-nothing rule for them) plus each body product that still fits, in item id order; the rest stays on the corpse. If that offers nothing and the corpse has no coin, offer the whole take, refused as today. `_corpse_result` already keeps the stacks not taken. With no yields no corpse holds a body product (none has another source), so this equals main. One function, so #1347's `can_take` follows it.

## Seams (added or changed, called from outside their module)
| seam | signature | callers |
|---|---|---|
| new | `carcass.body_yield(entity: EntityState) -> List[ItemStack]` | `apply_plan.py` |
| new | `carcass.is_body_product(item_id: str) -> bool` | `corpse_goods.py`, `world_dynamics.py`, `interaction.py` |
| changed | `corpse_goods.corpse_remains(corpse, tick, next_item_id) -> CorpseRemains`, new field `rotted: tuple[ItemStack, ...]` (body products; no longer in `ground_items`) | `risen.py`; `corpse_goods.leave_decayed_goods` |
| new value | `WorldEventCategory.RESOURCE_DECAYED`, payload `{item_id: str, quantity: float, cause: "decay" or "risen"}`, subject the corpse id | written by `world_dynamics.py`, `risen.py`; filtered in `economy.py` |

`world_dynamics.py` reads the corpse's stacks itself, as it does for meat; it does not go through `corpse_remains`.

## Files
`content/schema.py`, `content/validator.py`, `engine/carcass.py`, `engine/apply_plan.py`, `engine/corpse_goods.py`, `engine/world_dynamics.py`, `engine/risen.py`, `engine/economy.py`, `engine/interaction.py`, `domains/world_emergence/schema.py`, three data files. Docs: ch03 3.2 (yields, rot, partial take), ch05 (corpse decay); limits line if one is found. No ledger or divergence edit; rows named in the PR body.

## Order
Inheritance (ubuntu-2) lands first; merge main, then code on top of `_makes_body`. #1347 first or second: after whichever merge, section 4 is checked against `can_take`.

## Disclosed in the PR body
State hashes move wherever a body dies. More corpses hold something to loot or sell, so looting and coin may shift (not measured). A skeleton-like risen body yields bone again when it dies.

## Design-fit
New content fields on body, species and item, and a shared rule (body product) read by the death step, decay, rising and loot: `architecture-reviewer` design-fit before code.
