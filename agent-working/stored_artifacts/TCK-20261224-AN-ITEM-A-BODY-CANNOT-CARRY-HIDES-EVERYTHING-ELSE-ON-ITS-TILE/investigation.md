---
status: active
layer: engine
authority: P1
audience: agent
ticket_id: TCK-20261224-AN-ITEM-A-BODY-CANNOT-CARRY-HIDES-EVERYTHING-ELSE-ON-ITS-TILE
artifact_type: investigation
tags: []
---

# Investigation

- The lookup keeps one item per exact position: `_get_ground_item_map` = `{g.position: g for g in ground_items.values()}`, so the last item inserted wins. `_target_at` checks the node, then that item, then the corpse; a refused item ends the search.
- The refusal is in `InteractionSystem.enforce`: an empty node resets; `_proposed_items` None (a corpse with nothing for this looter) resets; `can_add_items` False resets, and only an unknown id is counted. Corpses are refused there for lack of room as well, so `lootable_corpse` (which checks only `corpse_take(...).nothing`) does not cover room.
- Lookup callers: `_target_at`; `food_observation.loot_refusal` (mirrors the router's order and is tied to it by tests/unit/ai/test_food_observation.py); `executor._batch_views` -> worker states; tests/unit/engine/test_decayed_body_leaves_its_goods.py:123. known_places uses node and corpse only.
- Ids: a purse takes corpse.id = 1_000_000 + entity id (apply_plan.py:100); items take `next_item_instance_id` (small). Decay path (corpse_goods.leave_decayed_goods) inserts the purse last; the risen path (risen.py:87) inserts it first. Highest id alone would therefore differ from today on the risen path and for two decays on one tile; option B (dropped_tick, then purse, then id) differs only on the risen path.
- `to_canonical_dict` writes dropped_tick and source_entity_id only for a purse, so an ordering that reads dropped_tick would rest on state the hash does not see. Fixed in commit 1.
- Restore: checkpoint.py writes `ground_items` canonically; no reader that rebuilds `GroundItemState` from that data was found in a first look. To confirm at code time (snapshot load, replay, worker packets carry frozen objects).
- Target switch already resets a channel (enforce: proposed != current -> INTERACTION_RESET).
- Import direction: src/ai imports src/engine today (food_observation imports spatial_query, carcass), so the picker goes in src/engine.
