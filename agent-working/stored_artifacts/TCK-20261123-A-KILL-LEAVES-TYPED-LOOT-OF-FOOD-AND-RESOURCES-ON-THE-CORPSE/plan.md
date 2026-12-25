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
- `items.yaml`: `hide` (value 2, {small 0, medium 1, large 2}), `bone` (1, {0,1,2}), `silk` (2, {1,2,3}), `scale` (3, {0,1,2}), `slime_gel` (1, {1,2,3}). Category `material`, new fields `quantity_by_size` and `rots_with_corpse`. Weight and stack size: the material defaults (1.0, 20).
- `body_models.yaml`, new field `yields` (item ids, default empty): standard, small and large humanoid [bone]; quadruped_predator and small_quadruped [hide, bone]; arachnid [silk]; winged_reptilian [scale, bone]; amorphous [slime_gel]; spirit_body none.
- `species.yaml`, new optional field `yields`, which **replaces** the body's: lizardfolk [scale, bone]; troll [hide, bone]; undead [bone] (no meat already, its body declares none).
- Load check (`content/validator.py`): a yielded id is an item with `quantity_by_size`, `rots_with_corpse` and no food class; sizes are the known bands.

## 2. Death step
`carcass.body_yield(entity)`: the species' yields, else the body model's; quantity from the item's table at the body's size; a zero or undeclared size gives no stack. `apply_plan.py` passes `body_meat(entity) + body_yield(entity)` where it passes the meat today. No name in code; cause of death plays no part.

## 3. Rot with the corpse
New item property `rots_with_corpse` (bool, default false), true on hide, bone, silk, scale and slime_gel. It says only that; `quantity_by_size` only sizes a yield. The load check requires a yielded item to declare both.
`corpse_remains` returns the stacks of such items as `rotted` instead of ground items. `world_dynamics` (decay) and `risen` (rising) write one `RESOURCE_DECAYED` world event per corpse and item, as `MEAT_DECAYED` is written; the looted-same-tick filter in `economy.py` covers both. `raw_meat` keeps its own path, events and numbers: declaring the property on it would still need its name to pick its event.
An item records no origin, so a stack of one of these that a looter carried and died holding rots with its corpse too, as carried raw meat does today. No origin field on the corpse.

## 4. Taking with a nearly full bag: waiting for a ruling
rpg-planner-ubuntu asked rpg-planner whether a corpse looter takes what fits, for every stack, as an heir does (planner's recommendation; no item property involved). Not to be coded before the answer. Fixed either way:
- What stays is counted by quantity, not by item id: `_corpse_result` today keeps a stack only if its id was not taken, which would destroy the second of two stacks of one item (carried bone and yielded bone), or the rest of a part-taken stack.
- A test holds it: corpse before = taken + left, with two stacks of one item.
- The what-fits helper is the goods branch's `_what_fits` (`core/conservation.py`, rpg-ubuntu-2-estate-goods); no second one.

## Seams (added or changed, called from outside their module)
| seam | signature | callers |
|---|---|---|
| new | `carcass.body_yield(entity: EntityState) -> List[ItemStack]` | `apply_plan.py` |
| new | `core/items.rots_with_corpse(item_id: str) -> bool` | `corpse_goods.py`, `world_dynamics.py` |
| changed | `corpse_goods.corpse_remains(corpse, tick, next_item_id) -> CorpseRemains`, new field `rotted: tuple[ItemStack, ...]` (stacks that rot; no longer in `ground_items`) | `risen.py`; `corpse_goods.leave_decayed_goods` |
| new value | `WorldEventCategory.RESOURCE_DECAYED`, payload `{item_id: str, quantity: float, cause: "decay" or "risen"}`, subject the corpse id | written by `world_dynamics.py`, `risen.py`; filtered in `economy.py` |

`world_dynamics.py` reads the corpse's stacks itself, as it does for meat; it does not go through `corpse_remains`.

## Files
`content/schema.py`, `content/validator.py`, `core/items.py`, `engine/carcass.py`, `engine/apply_plan.py`, `engine/corpse_goods.py`, `engine/world_dynamics.py`, `engine/risen.py`, `engine/economy.py`, `engine/interaction.py`, `domains/world_emergence/schema.py`, three data files. Docs: ch03 3.2 (yields, rot, the take rule as ruled), ch05 (corpse decay); limits line if one is found. No ledger or divergence edit; rows named in the PR body.

## Order
Ubuntu-2's goods PR lands first (old age, #1348, is in main); merge main, then code on top of it. #1347 first or second: after whichever merge, section 4 is checked against `can_take`.

## Disclosed in the PR body
State hashes move wherever a body dies. More corpses hold something to loot or sell, so looting and coin may shift (not measured). A skeleton-like risen body yields bone again when it dies.

## Design-fit
New content fields on body, species and item, and a shared rule (rots with the corpse) read by decay and rising: `architecture-reviewer` design-fit before code.
