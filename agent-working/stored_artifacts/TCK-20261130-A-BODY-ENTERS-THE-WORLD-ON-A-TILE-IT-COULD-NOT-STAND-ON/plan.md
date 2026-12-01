---
status: active
layer: world
authority: P2
audience: agent
ticket_id: TCK-20261130-A-BODY-ENTERS-THE-WORLD-ON-A-TILE-IT-COULD-NOT-STAND-ON
artifact_type: plan
tags: []
---

# Plan: a body enters the world only on a tile it could stand on

Written before implementation (2026-11-30, rpg-implementer-3). Source: the ticket (from rpg-planner-tickets-6 at ccd4c2b61), designer addendum drafts/rpg-designer-k4-k5-final-read-addendum.md Q2 (4189fe35). Branch rpg-body-enters-on-a-standable-tile off origin/main 6cfa69591, worktree /mnt/data2/rpg-wt/spawn-tile. Nothing run; the mechanism below is INSPECTED on main.

## Mechanism (inspected)
`EntityGenerator.free_spawn_position` (src/systems/world_systems/generator.py:106-123) walks `_SPAWN_OFFSETS` (radius 5, ring then y then x) and returns the first tile not in `claimed | _tiles_near_live_entities(state)`. It never asks whether the tile is inside the world, a wall, a blocked tile or a building. `legality.static_obstruction(tile, state)` (src/engine/legality.py:77, public alias :100, already imported by src/engine/lodging.py:26) returns None only for a tile that can be stood on (it checks `is_inside_world`, WALL terrain, `blocked_tiles`, `building_tiles`).

## Callers of `free_spawn_position` (all through two spawn_* methods, plus births and risings)
- src/world/births.py:204 catches NoFreeSpawnTileError (NEWBORN_UNPLACED event).
- src/engine/risen.py:62 catches it (skips the rising).
- generator.py:174 (spawn_monster) and :234 (the goblin spawn) do NOT catch. Their callers: src/world/boss.py:149 and :261, src/world/calamity.py:82, src/world/creature_territory.py:65, src/certification/scenarios.py:74. None of them catches the exception.

## Change
1. In `free_spawn_position`, a candidate tile is also required to have `static_obstruction((bx+dx, by+dy), state) is None`. Order, radius 5 and the (0,0) offset unchanged. No clear tile still raises NoFreeSpawnTileError. Import: `from src.engine.legality import static_obstruction` inside systems (src/systems/strategic_systems already imports src.engine; I will check `python -m codebase.structure.import_contracts report` and the import-layer baseline, and say which route was used; no silent pin). If legality imports create a cycle with the generator, fall back to a local import and say so.
2. The two uncaught callers. The ticket asks me to show they cannot now crash a tick or to handle it typed. Proposed: the three world sites that spawn at a declared position (boss.py x2, calamity.py, creature_territory.py) catch NoFreeSpawnTileError and skip that spawn (a typed WorldEvent where one exists for the category, else a plain skip like the rising). I want your ruling on this (Q1 below) before I touch four files.
3. A lodged mother: a mother inside a building stands on a building tile. Today the birth search starts at her own tile's ring 2 and may place the newborn on a tile at distance 2 that is itself a building tile; with the fix the search skips building tiles, so a mother in a building births on the nearest tile that is not a building tile (possibly outside it). I will pin that by a test as the ticket asks, and describe it as the behaviour the law states.

## Questions for rpg-planner / designer
- Q1: the fix applies to every spawn_* caller, not only births and risings, since the function is shared. Boss and calamity spawns at a region centre or a computed (cx, cy) may land on a building or blocked tile today; they would now shift to the nearest standable tile (or skip on no tile). Is a changed boss position inside the law's intent (yes by its text), and do you want the caller catches (item 2) in this ticket? Hashes then move in worlds with a boss, calamity or territory spawn on a non-standable tile, not only births beside an edge.
- Q2: the ticket's STOP rule says a moved hash in a world with no mid-run add is a STOP. I read it as: a world with boss/calamity/territory spawns counts as a mid-run add, and I will name for every moved pin whether the world had such a spawn and where I read it. Say if that is wrong.

## Tests (repro first, a unit test, seconds)
tests/unit/world/test_free_spawn_position_stands_on_a_standable_tile.py (the exact name may follow the nearest existing test dir):
1. Repro: a state with declared regions whose extent starts at y = 10 and a living mother at (71, 10): `free_spawn_position((71,10), state)` returns a tile with `static_obstruction(tile, state) is None`. Written to FAIL on main (today (69, 8), OUT_OF_BOUNDS) and pass after.
2. Twins: a candidate on a building tile, one on a blocked tile and one on a WALL tile: the search skips each and returns the next standable tile in the same order.
3. Control: an interior mother returns today's tile unchanged (same tile as before the fix).
4. No clear tile: every tile within radius 5 non-standable raises NoFreeSpawnTileError.
5. The lodged mother: a mother on a building tile births on a non-building tile.
6. The two uncaught callers: a unit test per caller that the exception cannot crash a tick (by item 2's decision).
7. Kernel: a birth on an edge row ends inside the world, with V5 (no entity outside the world) 0 in the state after; mutant (drop the `static_obstruction` test): the repro fails.

## Docs
One sentence of law in docs/mechanics/06_worldbuilding_foundation.md (or the ch04 scheduling neighbour): "A body enters the world only on a tile it could stand on: inside the world, and not a wall, a blocked tile or a building." A divergence entry (Bug Fix), a parity row (substrate.yaml, after the current last id), and a limits line: bodies already outside are not moved.

## Gates, expected hashes, STOP
S10 order after the unit repro: tests/unit/world and tests/unit/engine, then unit, integration, architecture, mechanic_scenarios, checkpoint/digest by name, mypy, health, import contracts. Expected: hashes move only in worlds with a mid-run add beside an edge, wall or building; a moved hash in a world with no mid-run add is a STOP; a repin is an owner ask. No host use until you send the slot.

## Update 2026-11-30: built to the designer's rulings (drafts/rpg-designer-spawn-tile-caller-rulings.md, 6cad6b52) - all UNRUN
- generator.py: `static_obstruction` check (top-level import `src.engine.legality`; the cycle risk is UNCHECKED until the first run).
- boss.py regional boss and lair occupant: `continue` on NoFreeSpawnTileError, nothing marked. calamity.py `_spawn_world_boss` returns []. creature_territory.py: no mob and delta 0.0. certification/scenarios.py: no catch.
- Numbers: divergence 2.252 (2.251 is the newborn branch's), parity SUB-404; renumber after the slot's main merge. STRAT/SUB row stays `missing` until green, then verified before the close.
- Q2 STOP rule for each moved pin: the first add whose tile changed (tick, body, site, old tile, old tile's static_obstruction reason, new tile); a moved pin with none, or whose changed adds all had a standable old tile, is a STOP.
- Expectations: in the test file docstring.

## Note: a spawn that raises still consumes an entity id (inspected, not run)
`spawn_monster` takes `get_next_id()` BEFORE it calls `free_spawn_position` (the builder call is `V2EntityBuilder(entity_id)...location(*self.free_spawn_position(pos, state))`, with `entity_id` drawn first, generator.py around :140-175), so a raise leaves the id consumed by the generator instance. The generator is built per tick/check (`EntityGenerator.for_state` or per call), and ApplyPath advances `next_entity_id` only past ids that were ADDED, so a failed spawn does not move the state's id counter: the next tick's generator starts from the state's `next_entity_id` again. Hence a boss or territory spawn that fails repeatedly does not move later ids by itself; within ONE tick a skipped spawn can shift the ids of later spawns of the same generator (a later boss, lair or mob gets a higher id than it would have). This is to be checked at the first run (which world, which site), and a hash that moved only by such a shift is named as that, not as a position change.

## Update 2026-11-30 (planner GO, unrun): layering and code-health shapes
- Layering: `_static_obstruction` moved unchanged into `src/core/standable_tile.py` (public name `static_obstruction`, core-only imports: `ReasonCode`, `is_inside_world`); `src/engine/legality.py` imports it and keeps both `_static_obstruction` and `static_obstruction`, so lodging.py and legality's own caller are unchanged. The generator imports it from core. No pin; nothing patches `legality._static_obstruction` (grepped: only legality itself calls it). The contract text bans systems -> engine, and core is not banned, so no allowed-list edit.
- Code health: one shared `EntityGenerator.try_spawn_monster(...) -> Optional[EntityState]` (catches NoFreeSpawnTileError); boss and lair `continue` on None, calamity returns [], territory delta 0.0. Same behaviour as the per-site try/except it replaces.

## Update 2026-11-30 (planner ruling): the shared `try_spawn_monster` is withdrawn
It made the species guard (test_occupation_field K6c) and the spawn-site ratchet (tests/architecture/test_spawn_sites_declare_source.py) blind to four sites, so both guards must pass unchanged. Each world site calls `generator.spawn_monster(...)` literally inside its own `try/except NoFreeSpawnTileError`; `_crossing_mob_and_delta` holds the territory one. The extracted `_as_region_boss`, `_as_lair_occupant` and `_crossing_mob_and_delta` and the core module stay. The scope_files pin (+1 for src/core/standable_tile.py) is not edited here; the planner adds it to the owner ask.

Written at close (2026-11-30): this plan was written before implementation (2026-11-30); the dated Update sections record the later rulings and the withdrawn helper.
