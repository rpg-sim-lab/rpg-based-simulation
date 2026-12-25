---
status: active
layer: engine
authority: P1
audience: agent
ticket_id: TCK-20261224-AN-ITEM-A-BODY-CANNOT-CARRY-HIDES-EVERYTHING-ELSE-ON-ITS-TILE
artifact_type: plan
tags: []
---

# Plan

Review: rpg-planner-ubuntu. Order rule: rpg-planner, option B (relayed 2026-12-24). Code starts only when rpg-planner-ubuntu says the split-stack room-check fix (TCK-20261224-A-TRANSFER-OF-SPLIT-STACKS-IS-ACCEPTED-..., rpg-implementer-ubuntu-2, after #1320) can be built on.

## Rule
A tile offers a body the first thing on it that the body can take. The order is: the resource node, then the ground items newest first, then the corpse the map holds, then the other corpses on the tile by highest id. "Newest first" means: higher `dropped_tick` first; within one tick the purse before the items; then the higher id. "Can take" is today's refusal test, read from one place. An empty node (`remaining_charges <= 0`) or a node whose yield does not fit cannot be taken. Where bodies go and what they want does not change.

## Steps
Commit 1, the canonical key only (no behaviour change):
1. `GroundItemState.to_canonical_dict` (src/core/models/world_records.py) writes `dropped_tick` and `source_entity_id` for every record, not only for a purse. Check every path that rebuilds a `GroundItemState` from data (checkpoint, snapshot, worker packet) and confirm it reads both fields back. If no path rebuilds the record from data, say so in the PR body.
2. Re-pin only the state hashes of worlds that have items on the ground, and list each pin and its old and new value. The field is the reason.

Commit 2, the behaviour:
3. `InteractionSystem.can_take(state, entity, target_id) -> bool` in src/engine/interaction.py: the refusal that `enforce` applies today (empty node, `_proposed_items` is None, `InventoryService.can_add_items` is False), as a pure read with no counter and no trace. `enforce` calls it, so its counting stays where it is today.
4. `SpatialQueryService._get_ground_item_map` becomes position -> a tuple of items in the order above, under the same cache key. `get_ground_item_at` returns the first one, which changes nothing for any caller. The new shape also goes to the access-audit cache list (src/engine/access_audit/observe.py), the worker cache (`worker_protocol._ground_item_map_cache`, `executor._batch_views`) and the `state.py` cache field.
5. One picker in src/engine (src/ai may import the engine, not the other way round; check tests/architecture/test_phase18_import_boundaries.py and the import-linter contracts): `first_takeable(state, entity, pos) -> Optional[int]`. `InteractionPhase._target_at` and `food_observation.loot_refusal` both use it. loot_refusal reports a corpse only when the picker reaches that corpse.
6. Held target: if the body's current `interaction.target_node_id` is still on the tile and can be taken, the picker keeps it. A newer item landing does not switch the target, so the channel is not reset (today a target switch resets it: INTERACTION_RESET). This changes today's behaviour only when an item lands mid-channel. Say so in the PR body.
7. When nothing on the tile can be taken, the body gets no target, as it does today when the tile is empty. Record in the ticket what the scenario shows it does next (whether it keeps walking to the tile every tick). No fix here.
8. Docs: one limits line in docs/engine/known_limitations.md (the order, the held target, and nothing-fits leaves the body without a target). No parity or divergence edits; name the rows in the PR body.

## Effects to name in the PR body
- The criterion now reads: a body with room for everything still gets everything; the order changes only for goods left when an undead rises (risen.py inserts the purse first, and option B puts it first, as the decay path already does).
- Counts: capacity refusals count nothing today. An item with an unknown id can no longer be picked, so `UNKNOWN_ITEM_REJECTION_KEY` can fall (read only by tests: test_interaction_unknown_item_diagnostic, test_interaction_recovery, test_resource_conservation_regression). INTERACTION_RESET falls when the held target is kept.
- The hash pins that move at each of the two commits.

## Acceptance map
- AC1 (no room for the last item, still takes coin, an older item or the corpse): scenario S1, unit U2.
- AC2 (room for everything: same take): scenario control S2; risen-path order U4.
- AC3 (deterministic, not insertion order alone): U3 (order key), H1 (sequential = parallel hash), R1 (save/restore).

## Scope guards
No change to loot values, inventory sizes, decay, or where bodies go. No second capacity rule. -2 owns the room check and the apply step; this ticket owns what a tile offers.
