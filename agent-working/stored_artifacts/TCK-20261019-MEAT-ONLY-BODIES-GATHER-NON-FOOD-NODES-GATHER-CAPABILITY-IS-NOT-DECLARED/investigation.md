---
status: historical
layer: simulation
authority: P2
audience: agent
ticket_id: TCK-20261019-MEAT-ONLY-BODIES-GATHER-NON-FOOD-NODES-GATHER-CAPABILITY-IS-NOT-DECLARED
artifact_type: investigation
tags: []
---

# Investigation — TCK-20261019-MEAT-ONLY-BODIES-GATHER-NON-FOOD-NODES-GATHER-CAPABILITY-IS-NOT-DECLARED

Read on origin/main 82626f450. Source read only; nothing was run.

- `_may_gather` (`src/ai/goals/scorers.py:87-89`) gates only food by diet; every other item passes for every body.
- The harvest goal picks the nearest known node, then rejects it (`scorers.py:75-78`).
- No other layer checks the body: `execute_interact` and `InteractionSystem.enforce` accept any entity.
- Node items in `src/core/registries.py` data: grass_cover and wild_berries (food), wood, herb, healing_flower, iron_ore, spirit_essence (not food). No node yields meat.
- Meat eaters: no hunger or food effect, since they eat none of the non-food items. Their time changes (less gathering walk and channel), so hunting and roaming counts may move.
- small_plant_eater depends on node gathering for graze.
- PR #1424 (not merged) sends bodies to places; it was not read beyond its file list. It shares `intelligence.py` and `core/strategic.py`, which this plan does not edit.
- Parity P0 touched: TOWN-010 (channeled harvest, `tests/unit/resource/test_harvest_channeling.py`, fixtures of kind "hero"), TOWN-011 and TOWN-012 (slot and weight abort), TOWN-104 (no divergence between the two harvest paths on capacity). None changes for a gatherer.
- The ticket carries a 2026-11-25 note moving it to the cognition-rework backlog; this plan follows rpg-planner's later brief.
