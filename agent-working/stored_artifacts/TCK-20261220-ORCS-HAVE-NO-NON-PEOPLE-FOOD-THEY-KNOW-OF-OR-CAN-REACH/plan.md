---
status: active
layer: world
authority: P2
audience: agent
artifact_type: plan
ticket_id: TCK-20261220-ORCS-HAVE-NO-NON-PEOPLE-FOOD-THEY-KNOW-OF-OR-CAN-REACH
date: 2026-12-29
tags: []
---

# Implementation Plan — TCK-20261220-ORCS-HAVE-NO-NON-PEOPLE-FOOD-THEY-KNOW-OF-OR-CAN-REACH

## Summary

A body that starts in a region where its own people have a settlement or a camp knows that place and the food there that it can eat. The function that today gives townspeople their buildings (`_person_places` in `src/engine/known_places.py`) is widened to this one rule. The orc stronghold gets a camp place. Six berry thickets stand at written positions: 2 for the orcs, and 3 new ones beside the goblin camp's existing one, so 4 in all. A node cannot have a written position today, so an optional field for it comes first.

Nothing in this plan has been run. Behaviour was read from source, and positions were checked with a small script over the committed resolved worlds.

**Size.** Two worker runs on one branch, for one PR:
- Run A (steps 1 to 4): written node positions and the rule. No world changes.
- Run B (steps 5, 7 and 8): the data, the counts in tests, the scene, the docs. The planner writes the generated files anew (step 6) after step 5.

## Design decisions

### Where "this region is a camp of side X" stands: no new field
- **It is a camp** when the region holds a place of kind CAMP: `places` of a region in the module file, compiled to `RegionState.places` and `PlaceState.kind`.
- **It belongs to side X** through `controlling_faction` of the region's row in `data/content/world/runtime_regions.yaml`. The rows already say goblin_camp: goblin_warband, orc_stronghold: orc_clan.
- The body's side is `get_faction_id_str` in `src/content_semantics/faction.py`.

What cannot carry it:
- `RegionState.owner_faction_id` and `PlaceState.owner_faction_id` hold the old four-value side. Goblins, orcs, bandits and the swamp tribe are the same value there, so a bandit would pass for a goblin. Camps also have none at build.
- `settlement_region_types` goes by region type. Both camps are WILDERNESS, so all wild land would become a settlement, and homes and the hunger search read the table too.
- `creature_kind` of a camp place names a species, not a side, and it switches on camp growth, spawns and raids (`CampState`, built in `src/worldbuilding/compiler.py`).

`PlaceKind.CAMP` in code is the sort of place, an existing enum value. No kind, faction or role is named.

### Region bounds for a camp, the tile's owner for a town
A town keeps today's test: the region that owns the body's tile. A camp is tested by its bounds. Goblins are placed anywhere in the camp's box, and some of its tiles belong to `goblin_camp_edge` or, at x 120-125 in four worlds, to `haunted_battlefield`. By tile owner those goblins would know nothing.

### Newborns
`src/world/births.py` calls `starting_places` with the newborn's own position at its birth tick. A town child gets the buildings of the town it is born in, and nothing if born elsewhere. A camp child takes the same path: the camp's food as it looks at that tick, so a stripped thicket is not listed. `births.py` does not change.

### Thicket positions (first values, no tuning)

| Camp | Thickets | Farthest start tile (steps, without obstacles) |
|---|---|---|
| orc_stronghold, box 160,60 to 200,100 | (170, 80), (190, 80) | 30 |
| goblin_camp, box 95,20 to 125,55 | existing one, drawn inside 106,34 to 114,42; new (101, 27), (119, 27), (110, 50) | 22, for any draw of the existing one |

- 10 charges each, as the existing thicket and `default_charges` of `berry_thicket`.
- The two orc thickets are 20 steps apart. The new goblin ones are at least 18 from each other and at least 8 from any tile the existing one can take.
- **Ground:** both camps have hazard 3.0 of kind NATURAL_TERRAIN, to which goblin_warband and orc_clan are immune (`hazard_immunities` in the faction data). This plan reads "without hazard" as harmless to the side that eats there; no tile of either camp has hazard 0.
- **Checked in all 10 worlds below:** each position is owned by its own camp's region, not by haunted_battlefield, bandit_road, wolf_den or swamp_border_territory.
- The existing camp food test looks 8 tiles around the camp place (110, 38). The new thickets are 12 or more away, so its answer stays goblin_camp_edge.

### Worlds written anew: 10

| World | Goblin camp | Orc stronghold | Daily batch |
|---|---|---|---|
| frontier_living_world | yes | no | yes |
| crowded_frontier | yes | yes | yes |
| frontier_extended | yes | yes | yes |
| frontier_marches | yes | yes | yes |
| generated_frontier_3_42 | yes | yes | yes |
| lifecycle_full_coverage_world | yes | yes | yes |
| hero_guild_routing | yes | no | yes |
| resource_dense_basin | no | yes | yes |
| simq_routing_test | yes | no | no |
| simq_scale_stress_seed42 | yes | yes | no |

`resource_dense_basin` is missing from the investigation's table, but it uses `orc_clan_territory` and has the five orcs. The other four daily worlds (urban_political, swamp_border_world, sandbox_world, highland_traverse) have neither camp and must not change.

### What moves
- The module and content fingerprints of the 10 worlds, and `created_at` in their provenance manifest.
- Their resolved spec, compile context, compile report (node count and hashes) and rows in `config/simulation_quality/corpus_registry.yaml`.
- Node ids: only new ones at the end of each world's list. The compiler numbers nodes in list order and draws each position from that number, so a node inserted in the middle would move every later one.
- What camp members know at the start, and so everything after tick 0 in those worlds.
- A body whose drawn start tile is now a thicket is moved by the existing spawn rule.

There is no new state on a body, no checkpoint field and no hash scheme change. No catalog file changes; that would move the catalog fingerprint of every world.

## Steps

### Step 1 — A node recipe can say where the node stands (run A)
**Files:** `src/worldbuilding/recipe.py`, `src/worldbuilding/schema.py`, `src/worldassembly/resolver.py`

**Change:**
- `ResourceRecipeSpec` has `resource_type`, `count`, `region`, `density` and `respawn_policy`, and refuses unknown fields. Add optional `id` (string) and `position` (two integers), both default None. `PlaceRecipeSpec` already has a `position` of this shape. Correct the description of `count` too: it says number of nodes, but the compiler uses it as the node's charges.
- `ResourceNodeSpec` gets the same optional `position`, default None.
- In the resolver's `resource_recipes` merge, pass `position` through and add it to the provenance details only when set. The id is read with `getattr(res, 'id', …)`; once the field exists that returns None, so use `res.id or f"res_{idx}"`. The same expression stands in the block that builds the module validation spec: change both.
- The resolver does not sort: the order that protects ids and draws is the compiler's (step 2).

**Other writers of this list:** the `resource_recipes` merge, the count-map merge, and `with_cover_patches`. The last two never set a position.

**Do NOT touch:** the count-map path, `with_cover_patches`, and `density`/`respawn_policy`.

**Verify:** test_plan rows A1-A4; `test_resolved_snapshot_freshness.py` stays green with no file rewritten, because the resolved YAML leaves out unset fields.

### Step 2 — The compiler puts such a node on its tile (run A)
**Files:** `src/worldbuilding/compiler.py`, new `tests/unit/worldbuilding/test_authored_node_position.py`, `docs/mechanics/06_worldbuilding_foundation.md`

**Change:** in "Compile resources" of `WorldCompiler.compile`:
- The loop numbers the nodes without a position first, in list order, then those with one, in list order. So a positioned node anywhere in any spec source leaves the other nodes' ids and tiles as they are.
- A node with a position stands there, with no draw.
- Raise `InvalidWorldSpecError`, naming world, node and tile, when the declared region does not own the tile (same lookup as `_draw_free_tile`) or when two written nodes share a tile.
- Add all written tiles to the `taken` set given to `_draw_free_tile`, so no such draw lands on one. Kinds with uniform placement skip that function and may share a tile, as today; leave that.
- Bible chapter 06 gets one bullet beside "A Node Yields A Real Item": a node may declare its tile, what is refused, and that such nodes come last.

**Other writers of `resource_nodes` at compile:** only this loop. It numbers from 10000 in list order, so drawn nodes keep their numbers and draws.

**Do NOT touch:** the RNG keys, the draws of other nodes, building and body placement.

**Verify:** rows A5-A9.

### Step 3 — Read the declared side of a region (run A)
**Files:** `src/content_semantics/faction.py`

**Change:** add `declared_holder(region_id)` to `FactionSemanticsService`: the `controlling_faction` of the region's content row, or None when there is no row or no value. `region_holder` reads the same value through it, with the same result.

**Do NOT touch:** `region_holder_bucket`, the default town owner, the refusal of invader-held towns.

**Verify:** row B1; existing faction and town-holder tests.

### Step 4 — One rule for towns and camps (run A)
**Files:** `src/engine/known_places.py`, new `tests/unit/engine/test_own_peoples_places.py`, `tests/unit/engine/test_true_map_place_lookups_have_an_allowlist.py`

**Change:** replace `_person_places` with `_own_peoples_places`, called from `starting_places` in its place.
1. A small helper returns the region where the body's own people live and in which it starts, or None:
   - the region that owns its tile, if `is_settlement` and `keeps_coin(entity)`: today's town test, unchanged;
   - else the first region in state order whose bounds hold its position, which holds a CAMP place, and whose `declared_holder` equals `get_faction_id_str(entity)`. A camp held by `neutral` belongs to nobody: `get_faction_id_str` returns the same word for a body without a side. Only this helper calls `declared_holder` for the rule, so a typed owner of regions replaces it in one place.
2. For that region, return:
   - its buildings, if `keeps_coin(entity)`, by today's loop;
   - the nodes inside its bounds that the body can eat from.

The node test (`node_sign(...).food_visible` and `can_eat_item`) stands in `_homed_places` today. Move it into one small helper that both functions use. A place found by both rules must be listed once in `starting_places`. Update the docstring to give the rule.

The allowlist test names each function that may read the true map. Its row for `_person_places` takes the new name, and each new function there that reads nodes gets a row, all with the reason `KNOWN_PLACE_MODULE`.

**Side for towns:** the town test does not ask for a side today, and any coin-keeping body that starts in a town knows its buildings. That stays, because townspeople must start with exactly what they know now.

**Why towns do not change:** no committed world has a food node inside a settlement's box, so the node part adds nothing there. Row B9 proves it on every daily world.

**Other writers of `known_places` in memory:** the perception and arrival phase, news, and `forget`. They run after the start and are untouched. Records stay bounded by `known_places_per_kind` (8); 4 thickets fit.

**Gap to write in the docstring and Bible 04:** in towns the test is coin, not the side, so "own people" is not yet asked there; a typed owner of regions can close it.

**Limit to write in the docstring:** the side is the one declared in content, so a camp that changes hands keeps its declared side until regions hold a typed owner.

**Do NOT touch:** `home_food_radius_tiles` (10), `is_settlement`, `settlement_region_types`, `births.py`, any reader of known places.

**Verify:** rows B2-B9 (B9 compiles the daily worlds; no camp row there yet); `tests/unit/engine/test_known_places_writer.py` stays green unedited.

### Step 5 — The orc camp and the thickets (run B)
**Files:** `data/content/world_modules/orc_clan_territory.yaml`, `data/content/world_modules/goblin_camp_forage.yaml`

**Change, orc_clan_territory:** under region `orc_stronghold`:
```yaml
    places:
      - id: "orc_stronghold_camp"
        kind: "camp"
        position: [180, 80]
```
with a comment that `creature_kind` is left out on purpose, so no camp growth, spawn or raid starts. At module level:
```yaml
resource_recipes:
  - {id: "orc_stronghold_thicket_west", resource_type: "berry_thicket", count: 10, region: "orc_stronghold", position: [170, 80]}
  - {id: "orc_stronghold_thicket_east", resource_type: "berry_thicket", count: 10, region: "orc_stronghold", position: [190, 80]}
```
**Change, goblin_camp_forage:**
```yaml
resource_recipes:
  - {id: "goblin_camp_thicket_north_west", resource_type: "berry_thicket", count: 10, region: "goblin_camp", position: [101, 27]}
  - {id: "goblin_camp_thicket_north_east", resource_type: "berry_thicket", count: 10, region: "goblin_camp", position: [119, 27]}
  - {id: "goblin_camp_thicket_south", resource_type: "berry_thicket", count: 10, region: "goblin_camp", position: [110, 50]}
```
`goblin_camp` belongs to `goblin_camp_conflict`, which this module requires. The resolver adds only the composition's prefix to a recipe's region, and all 9 goblin worlds use both modules. Bring the module's description up to date.

**Do NOT touch:** `berry_thicket` in `resources.yaml`, the existing `resources:` maps, `runtime_regions.yaml`, `perception_settings.yaml`, species, factions, food taboos.

**Verify:** rows B10-B12, after step 6.

### Step 6 — Write the generated files anew (run B)
**Files:** `data/worlds/<world>/resolved/` (5 files each) and `data/worlds/<world>/world_compile_report.json` for the 10 worlds; `config/simulation_quality/corpus_registry.yaml`

**Change:** by command only, never by hand. For each world, `make world-resolve WORLD=<world>`, then `make world-compile WORLD=<world>`. After all ten, `make simq-corpus-registry`. These import `src`, so they need the host slot.

Read the diff. Each resolved world may differ only by its new nodes at the end and, with orcs, the camp place. If another world changes, or a drawn node moves, stop and report it.

**Verify:** `test_resolved_snapshot_freshness.py`, `tests/tools/test_corpus_registry.py`.

### Step 7 — Tests that count food nodes (run B)
**Files:** `tests/unit/worldbuilding/test_wild_food_node.py`, `tests/unit/worldbuilding/test_first_coin_is_declared_content.py`, `tests/mechanic_scenarios/test_forage_loop_wild_food.py`

**Change:** new numbers only, as listed under "Pins" in test_plan.md. In the forage scene, widen the box that filters out the camp's patches from the edge region to the whole goblin camp, so the scene stays the forest's patch alone.

**Do NOT touch:** any threshold or outcome. If another test goes red, report it with its cause; do not re-pin it.

**Verify:** those three files, then the affected directories in test_plan.md.

### Step 8 — The scene and the docs (run B)
**Files:** new `tests/mechanic_scenarios/test_a_camp_member_walks_to_the_food_its_people_know.py`; `docs/mechanics/04_strategic_cognition.md`; `docs/world_rules/knowledge-agency/knowledge-information.md`; `docs/world_rules/life-body/survival-needs.md`; `docs/guidelines/intentional_divergences.md`

**Change:**
- The scene as test_plan.md describes it.
- Bible chapter 04, "Known places": starting knowledge is the one rule for towns and camps, the wild kinds' 10 tiles, and where the camp and its side are declared.
- KNOW-05, "Amendment, starting knowledge": it says a creature knows the food places in its home range and "nothing else". Add the designer's rule with its date, and extend the "Reading in code" paragraph.
- SURV-06, "Camps of people-kinds have food within their range": the orc camp and the thicket counts, first values.
- Divergence row 2.345, because the KNOW-05 line changes: class `Intentional Gameplay Change`, `Verification` naming the scene and the unit file. Check that the number is still free.

**Do NOT touch:** the parity ledger, which is updated once per milestone.

**Verify:** row C1 and the doc checks.

## Scope Guards
- No change to food taboos, the people taboo, diets, need rates, regrowth, charges or search settings.
- No camp growth, spawn or raid for the orcs: no `creature_kind`.
- No starting knowledge for bodies spawned by a camp during play. They get none today.
- No camp for the bandit road or the swamp tribe.
- No prey, inns or trade for camps.
- No tuning of the thickets before the next daily batch.
- No new event type, body field or feature flag.

## Dependency Map
- Step 2 needs 1. Step 4 needs 3. Step 5 needs 2. Step 6 needs 5. Step 7 needs 6. Step 8 needs 4 and 6.
- Steps 3-4 do not depend on steps 1-2.
- Run A can be merged alone: it changes no world.

## Acceptance Criteria Map
| AC from ticket | Implemented by step(s) | Verified by test |
|---|---|---|
| 1. In every daily-batch world each orc and goblin body of a camp knows a non-people food place at the start, within reach | 4, 5, 6 | B10, over the 8 daily worlds with a camp, seeds 42 and 43, at most 30 steps away |
| 2. One real-kernel scene, two kinds, with a control | 4, 5, 8 | C1; hunger deaths are read in the next daily batch |
| 3. Food amounts and distances in data files | 5 | B11 reads counts and positions from the compiled data; review confirms no number in `src` |
| 4. `food_taboos` unchanged | none, guard | existing `test_food_taboos_read_by_the_diet_check.py`; no diff in species or faction data |
| 5. People taboo and cultures' lists unchanged | none, guard | as AC 4 |

On reach: hunger rises 0.05 a tick for ordinary people (comment in `need_profiles.yaml`), about 1,900 ticks to the starving line. A walk of 30 steps is far inside that. The scene measures the real time.

## Anti-Drift Notes
- One function. Do not add a camp function beside the town one.
- Do not compare sides through the old four-value faction.
- Do not test a camp by the tile's owner.
- The compiler numbers nodes with a position last. Otherwise other nodes move and unrelated tests go red.
- The four thickets give about 48 berries a day and nine goblins want about 72. The designer does not want a camp to live on berries alone, so do not add more.
- These worlds behave differently after tick 0, so graded SimQ anchors may move. The PR body gives a sample against main, a `Watch: ... Wrong if: ...` line and the `SimQ coverage` line.

## Answered questions
rpg-designer, 2026-12-29: both readings are right.
1. Designer: "4 in the goblin camp" is read as 4 in all, with the existing one. If 4 new ones are meant, step 5 gets one more row.
2. Designer: "ground without hazard" is read as harmless to the camp's own side, since both camps are hazard 3.0 throughout.

## Changed while building (run A)

- Steps 1-2: the written-tile checks and the tile draws are in the new `src/worldbuilding/node_placement.py` (`draw_tile_owned_by`, `draw_free_tile`, the placement constants), and the compiler's resource step is its own function, `_compile_resources`. Left where they were, the module, class and function length limits of the code health check were passed. `test_wild_food_node.py` changes its import only.
- Parity ledger rows in `town_resource.yaml` still name `_draw_tile_owned_by` in `compiler.py`; the ledger is updated once per milestone.
- Step 4: the known places section of Bible 04 is written in run A; step 8 keeps the scene, KNOW-05, SURV-06 and the divergence row.

## Design check
2026-12-29, architecture-reviewer: FIT_WITH_NOTES, no new durable record. Its notes are in the steps: ordering in the compiler, no neutral holder, one caller of the declared side, a check that every camp region has a declared side.

## Future tickets, not in this plan
- Whether the bandit road and the swamp tribe's land are camps too.
- Whether bodies a camp spawns during play should know its food.

## Revert Path
Revert the PR as a whole: code, module data and generated files together. No saved state needs converting. To drop only the rule, revert step 4 and leave the thickets as ordinary wild food.
