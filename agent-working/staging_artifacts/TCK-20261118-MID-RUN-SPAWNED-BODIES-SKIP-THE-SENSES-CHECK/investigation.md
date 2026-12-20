---
status: active
layer: engine
authority: P2
audience: agent
ticket_id: TCK-20261118-MID-RUN-SPAWNED-BODIES-SKIP-THE-SENSES-CHECK
artifact_type: investigation
phase: inprogress
date: 2026-12-20
tags: []
---

# investigation for TCK-20261118-MID-RUN-SPAWNED-BODIES-SKIP-THE-SENSES-CHECK

Main c06874b56. Everything here was read in source; nothing was run.

## Corrections to the ticket
- No camp rolls bear, harpy or golem. `CampService` spawns nothing (`src/world/camp.py:22`). The three names are keys of `SPAWN_KIND_CATALOG_FACTION` (`generator.py:38-40`), a map keyed by **occupation label**, not species. No src caller passes them. `goblin_warrior`, `goblin_raider`, `orc_warrior` and `bandit` in the same map have no species entry either, for the same reason.
- The offspring methods are gone. The ticket omits `spawn_goblin`.
- Spawner species are Python literals. No data-file spawn table was found.

## (a) Spawn paths (`src/systems/world_systems/generator.py`) and mid-run callers
| method | species | src caller | flag (gate worlds) |
|---|---|---|---|
| `spawn_hero` | `hero_species_id()` = human | `certification/scenarios.py:52` | none; certification only |
| `spawn_monster` | argument | `certification/scenarios.py:75` (goblin) | certification only |
| | world_boss | `world/boss.py:169`, `world/calamity.py:84` | `ENABLE_WORLD_BOSS_SPAWN` OFF |
| | dragonkin | `world/boss.py:256` | `ENABLE_WORLD_BOSS_SPAWN` OFF |
| | `entity.kind` (open) | `world/creature_territory.py:67` | `ENABLE_CREATURE_TERRITORY_LIFECYCLE` OFF |
| `spawn_magical_demonic_entity` | magical_demonic_entity | `world/calamity.py:64` | `ENABLE_REPRODUCTION_MAGICAL_DEMONIC_PATH` OFF |
| `spawn_goblin` | goblin | none in src | - |

- tools/ also call `spawn_hero` and `spawn_goblin` (`entity_lifecycle_score.py`, `calibrate_simq.py`); both species are profiled.
- Flag defaults are OFF (`feature_flags.py`). The gate worlds (`tools/rpg_measure/paired.py:48`) pass no override. Not checked: an environment override.
- Other mid-run builds (`engine/risen.py`, `world/births.py`) already go through a checked build.

## (b) Behaviour today
- Kind with no species entry: `species_sense_profile` returns None; the gate logs DEBUG and uses baseline senses (`world/perception/gate.py:270-274`). No raise, no ERROR.
- Entry whose profile does not resolve: `SenseProfileError`; `perceives` catches it, logs ERROR, returns False (`engine/body_verdicts.py:54-57`).
- At load today: `sense_profile: null` raises (`content/repository.py:184-186`); a dangling profile raises only for a breeding species (`:226`, `:293`).
- `require_species_sense_profile` raises for both cases. `refuse_unprofiled_known_species` raises only for the broken entry and passes an unknown kind (`content/species_senses.py`). The campaign rebuild and scenario runner use the second, through `entities/checked_builder.species_builder`.
- `world_boss` and `magical_demonic_entity` are declared non-species kinds (`core/species.py:25-28`).
- Source scan `tests/unit/world/test_v2entitybuilder_sites_check_senses.py`: `generator.py` is allowlisted and names this ticket.
- All 14 species in content name a profile that exists.

## (d) bear, harpy, golem
- References: the faction map, 3 rows of `tests/architecture/name_switch_allowlist.yaml`, and `tests/unit/world/test_spawn_monster_catalog_faction.py`. No species entry, template, body model or diet.
- (i) Add entries: each needs body model, need, sense, cognition and drive profiles, rhythm and intelligence fields, plus property words, diet, edible_as and home range that tests require; it moves the species set and count pins (`test_catalog.py`, `test_species_home_range.py`), and the in-progress CONFLICT-05 ticket will add `fight_reasons`. No spawner would use them.
- (ii) Drop the rows: changes existing test parameters (`CAMP_KINDS`, the hostility test) and the architecture allowlist (testing-planner's path).
