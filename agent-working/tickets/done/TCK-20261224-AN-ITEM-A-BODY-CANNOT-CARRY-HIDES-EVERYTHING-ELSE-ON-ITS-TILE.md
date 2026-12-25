---
status: historical
layer: engine
authority: P1
audience: agent
ticket_id: TCK-20261224-AN-ITEM-A-BODY-CANNOT-CARRY-HIDES-EVERYTHING-ELSE-ON-ITS-TILE
phase: done
date: 2026-12-24
tags: []
---

# TCK-20261224-AN-ITEM-A-BODY-CANNOT-CARRY-HIDES-EVERYTHING-ELSE-ON-ITS-TILE

## Title
A body that cannot carry the last item left on a tile cannot reach the older items or the corpse there

## Status
DONE

## Tier
standard

## Type
bug

## Priority
P2

## Route
R3

## Estimate
files 4; src small; layers 1

## Request Summary
Found by the independent review of TCK-20261118-A-DECAYING-CORPSE-DESTROYS-EVERY-ITEM-EXCEPT-GOLD-AND-MEAT-WITH-NO-SINK. A tile offers a body one thing. The ground-item lookup keeps only the last item left on each tile, and an item comes before any corpse. When that item does not fit in the body's inventory, the body is refused and is never offered the older items or the corpse. Nothing clears ground items, so the block can last for the rest of the run.

Review probe: a looter with a full inventory stood 60 ticks on a tile with a purse, an older item left after it, and a corpse holding coin. It took nothing. Without the ground items it took the corpse's coin.

## Scope
- A body is offered the first thing on its tile that it can take, as already happens between several corpses on one tile.
- Check a resource node too: the node comes first, before any item or corpse on its tile.

## Out of Scope
- Loot values, inventory sizes, prices and combat.
- Whether ground items decay, and whether bodies go looking for them.

## Acceptance Criteria
- A body with no room for the last item on a tile still takes the coin, an older item it has room for, or the corpse's goods there.
- A body with room for everything still gets everything; the order changes only for goods left when an undead rises (rpg-planner, option B, 2026-12-24).
- The choice does not depend on insertion order alone; two runs of one seed agree.

## Related Tickets
- TCK-20261225-A-GROUND-ITEM-WITH-A-RESOURCE-NODE-ID-CAN-NEVER-BE-TAKEN (filed here, open, P3: found by reading while moving the lookup)
- TCK-20261118-A-DECAYING-CORPSE-DESTROYS-EVERY-ITEM-EXCEPT-GOLD-AND-MEAT-WITH-NO-SINK

## Related Docs
- `docs/engine/known_limitations.md` (the limits line)

## Related Stored Artifacts
- `agent-working/stored_artifacts/TCK-20261224-AN-ITEM-A-BODY-CANNOT-CARRY-HIDES-EVERYTHING-ELSE-ON-ITS-TILE/` (plan.md, investigation.md, test_plan.md)

## Related Code Areas
- `src/engine/spatial_query.py`, `src/engine/pipeline_phases/interactions.py`, `src/engine/carcass.py`

## Assumptions / Open Questions
- Not measured in a full world: how often a body meets this.

## Durable state, lifecycle and clocks
None: the choice is read from the state each tick.

## Problem
One item that a body cannot carry makes everything else on that tile unreachable for it.

## Approach
One `can_take` test lifted from `InteractionSystem.enforce`, and one picker in src/engine used by the router and `loot_refusal`: node, then ground items newest first (dropped_tick, purse before items in one tick, then id), then corpses; the first thing the body can take, and a held target is kept. The canonical ground-item record writes dropped_tick and source_entity_id for every item, in its own commit first. Plan: stored_artifacts plan.md.

## Revert Path
Revert the commit.

## Implementation Notes
- `src/engine/tile_offer.py` (`first_takeable`) is the one picker; the router and `food_observation.loot_refusal` use it. `InteractionSystem.can_take` and `enforce` read one refusal (`_offered_items` + `InventoryService.can_add_items`); no second room rule.
- Order: held target, node, ground items (dropped_tick, purse before items in a tick, id; all descending), corpses (the mapped one, then highest id).
- A held target that is still on the tile and no longer takeable is still routed, so `enforce` resets the channel as before.
- When nothing on the tile can be taken the body gets no target. It keeps its own goals: in a traced run a body stood 19 ticks and then walked off to another target; it is offered the tile again only if routed there again. Not measured further, no fix here.
- The canonical ground-item record writes dropped_tick and source_entity_id for every item (own commit). No code rebuilds a ground item from a checkpoint (checkpoint.py only writes it), so the save/restore test rebuilds from the canonical data itself; no restore path added.
- Only an unknown item id is counted on refusal (`INTERACTION_UNKNOWN_ITEM`, read by tests only); such an item is no longer picked, so that count falls. INTERACTION_RESET falls when a held target is kept.
- Found, not changed: node ids and ground-item ids are separate counters and `enforce` resolves an id as a node first; `can_take` follows `enforce`.
- PR body, under Review notes (#1093 8039611449, rpg-planner's request): "Watch: bodies take goods and corpse loot from tiles where the last item does not fit them (the report does not count this today). Wrong if a new V6 or V8 break appears, or loot takes fall in several worlds."
- Run data (S12): the deleted run ids are filed in `.claude/handover/codebase-implementer-cleaned-runs-2026-12-25.txt` (main checkout).
- PR body (rpg-planner): state hashes move in every world with an item on the ground, because the canonical record now holds `dropped_tick` and `source_entity_id`; no pinned hash value moved.
- CI on #1347: a fixture node yielded `wood_log`, no catalog item, so the picker skipped it; the fixture now yields `wood`, assertions unchanged. `tile_offer.py::first_takeable` is bound under `interaction_channeling` (rpg-planner's ruling).

## Test Summary
- `tests/mechanic_scenarios/test_an_item_a_body_cannot_carry_hides_nothing_else.py`: human and wolf, older item / purse / corpse under an item that does not fit, control with room; 6 pass, all 6 fail without the change.
- `tests/unit/engine/test_a_tile_offers_the_first_thing_a_body_can_take.py`: can_take against enforce, order, held target, nothing takeable, canonical record rebuild, sequential against concurrent hash.
- `tests/unit/ai/test_food_observation.py`: fixture item `berries` (an unknown id, now never picked) changed to `wood`; expectations unchanged.
- Four rows added to the true-map lookup allowlist for the moved reads; two stale digest-allowlist rows removed. No pinned hash value changed.
- mypy against the baseline and `codebase.health check`: clean (report-only duplicate findings in untouched files).
- Final run (`-n 2`: unit engine/ai/resource, mechanic_scenarios, architecture, integration kernel/pipeline, integrity) with other sessions' tests on the host: 4413 passed, 2 failed, both pass run alone. `test_defeat_deaths_are_recorded_in_unscripted_corpus_play` hit the test time limit. `test_1000_tick_determinism` hashes differed under `-n 2`; load is the likely cause, not proven.
- `test_1000_tick_determinism` compares two runs that may slow down at different moments on a busy computer. Alone on 805020060 it failed; it also fails on main 67bfd834f (governor mode changes in one kernel only); with audit_mode on, on 805020060, it passes. `docs/engine/deterministic_execution.md` ("What runs today") says that without audit_mode the governor's mode follows the wall clock.

## Files Changed
src/engine/{tile_offer (new), interaction, spatial_query, carcass, pipeline_phases/interactions}.py; src/ai/goals/food_observation.py; src/core/models/world_records.py; docs/engine/known_limitations.md; tests above.

## Completion Summary
A tile now offers a body the first thing on it that the body can take, so one item it cannot carry no longer hides older items, the corpse or their goods. Not measured in a full world how often this happens.
