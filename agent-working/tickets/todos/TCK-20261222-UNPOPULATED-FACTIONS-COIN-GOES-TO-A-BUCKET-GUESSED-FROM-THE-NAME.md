---
status: active
layer: world
authority: P1
audience: agent
ticket_id: TCK-20261222-UNPOPULATED-FACTIONS-COIN-GOES-TO-A-BUCKET-GUESSED-FROM-THE-NAME
phase: open
date: 2026-12-22
tags: [economy, faction]
---

# TCK-20261222-UNPOPULATED-FACTIONS-COIN-GOES-TO-A-BUCKET-GUESSED-FROM-THE-NAME

## Title
A declared faction with no population gets its starting coin in a bucket guessed from its name, not its catalog bucket

## Status
OPEN (filed by rpg-implementer-ubuntu-3 on rpg-planner's ruling 4 of stage 8d; not dispatched)

## Tier
standard

## Type
bug

## Priority
P3

## Route
R2

## Estimate
files 5; src small; layers 1

## Request Summary
`_compile_factions` (`src/worldbuilding/compiler.py`) calls `get_faction_enum(id, context=context)`. The context knows a bucket only for factions that have a population (`src/worldassembly/resolver.py`, `_register_legacy_enums_and_regions`). Every other faction is placed by words in its name, and most names match none, so its 1,000 coin lands in NEUTRAL.

Counted from the committed resolved files of all 24 worlds (static read, 2026-12-22, catalog buckets as stage 8d sets them):

| faction | catalog bucket | guessed | worlds misplaced | worlds that are right |
|---|---|---|---|---|
| dwarven_mine_clan | TOWN_COUNCIL | NEUTRAL | 24 | none |
| moon_cult | MONSTER_HORDE | NEUTRAL | 24 | none |
| dragon_cult | MONSTER_HORDE | NEUTRAL | 24 | none |
| forest_wardens | TOWN_COUNCIL | NEUTRAL | 22 | frontier_extended, simq_scale_stress_seed42 |
| swamp_tribe | MONSTER_HORDE | NEUTRAL | 21 | frontier_marches, simq_scale_stress_seed42, swamp_border_world |
| bandit_company | MONSTER_HORDE | NEUTRAL | 16 | crowded_frontier, dungeon_crawl, frontier_extended, frontier_living_world, frontier_marches, generated_frontier_3_42, simq_scale_stress_seed42, urban_political |
| orc_clan | MONSTER_HORDE | NEUTRAL | 16 | crowded_frontier, frontier_extended, frontier_marches, generated_frontier_3_42, lifecycle_full_coverage_world, mechanic_scenario_combat_judgement_withdrawal, resource_dense_basin, simq_scale_stress_seed42 |
| undead_remnants | MONSTER_HORDE | NEUTRAL | 15 | dungeon_crawl, frontier_extended, frontier_living_world, frontier_marches, hero_guild_routing, lifecycle_full_coverage_world, quest_dense_frontier, simq_scale_stress_seed42, wilderness_survival |
| goblin_warband | MONSTER_HORDE | NEUTRAL | 14 | crowded_frontier, frontier_extended, frontier_living_world, frontier_marches, generated_frontier_3_42, hero_guild_routing, lifecycle_full_coverage_world, mechanic_scenario_combat_judgement_withdrawal, simq_routing_test, simq_scale_stress_seed42 |
| wild_beast_pack | MONSTER_HORDE | NEUTRAL | 11 | frontier_extended, frontier_living_world, frontier_marches, generated_frontier_3_42, highland_traverse, lifecycle_full_coverage_world, resource_dense_basin, sandbox_world, simq_routing_test, simq_scale_stress_seed42, swamp_border_world, unit_faction_tension, wilderness_survival |

## Scope
- The compiler places each declared faction's coin by its catalog bucket, populated or not.
- A before/after purse table for every world. The fix moves coin between purses (a town purse would gain the wardens' and dwarves' coin), so rpg-planner rules the amounts first.

## Out of Scope
- A typed treasury per catalog faction (M2).

## Acceptance Criteria
1. Every catalog faction's starting coin is in its `legacy_engine_bucket` in every world; total coin is unchanged.
2. A test fails when a catalog faction is placed by its name.

## Related Tickets
- TCK-20261222-M1-ITEM-8-STAGE-8D-A-TOWN-IS-HELD-BY-ITS-OWN-COUNCIL

## Related Docs
- docs/world_rules/material-economy/economy-exchange.md (EXCH-02)

## Related Stored Artifacts

## Related Code Areas
- src/worldbuilding/compiler.py (get_faction_enum, _compile_factions)
- src/worldassembly/resolver.py (_register_legacy_enums_and_regions)

## Assumptions / Open Questions
- Does an unpopulated faction need starting coin at all? For rpg-planner.

## Durable state, lifecycle and clocks
No new field; starting balances in `global_resources` change.

## Problem
Most declared factions' coin sits in the neutral treasury because no word in their name matches.

## Approach
Read the bucket from the catalog.

## Revert Path
Revert the PR.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
