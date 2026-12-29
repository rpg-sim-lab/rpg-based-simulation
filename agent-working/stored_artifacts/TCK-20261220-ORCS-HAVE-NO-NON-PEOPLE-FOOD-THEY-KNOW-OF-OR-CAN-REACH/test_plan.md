---
status: active
layer: world
authority: P2
audience: agent
artifact_type: test_plan
ticket_id: TCK-20261220-ORCS-HAVE-NO-NON-PEOPLE-FOOD-THEY-KNOW-OF-OR-CAN-REACH
date: 2026-12-29
tags: []
---

# Test Plan

Row numbers are the ones plan.md uses. Nothing here has been run.

## A. A node with a written position
New file `tests/unit/worldbuilding/test_authored_node_position.py`.

| Row | Case | Expected |
|---|---|---|
| A1 | recipe with `id` and `position` | the resolved node carries both |
| A2 | recipe without them | id is `res_<n>` as before; the rendered YAML has no `position` key |
| A3 | compile a spec with the positioned node in the middle of the list | the other nodes have the same ids and tiles as without it; the positioned one is numbered last |
| A4 | two modules with recipes and no ids | the existing duplicate id error still names the id |
| A5 | compile a node with a position | it stands on that tile, with the declared charges and yield |
| A6 | the same world with and without the written node | every other node keeps its id and position |
| A7 | tile owned by another region, or outside the region | `InvalidWorldSpecError` naming node and tile |
| A8 | two written nodes on one tile | `InvalidWorldSpecError` |
| A9 | a one-tile-wide region where a draw would land on the written tile | the drawn node takes another tile |

## B. The rule
New file `tests/unit/engine/test_own_peoples_places.py`. Rows B2-B8 use small hand-built states with the real region ids, so the side comes from the real content row. Reuse the helpers of `test_known_places_writer.py`.

| Row | Case | Expected |
|---|---|---|
| B1 | `declared_holder` for goblin_camp, orc_stronghold, and a region without a row | goblin_warband, orc_clan, None |
| B2 | a goblin of the goblin side and an orc of the orc side, each in its camp, thicket more than 10 tiles from home | each knows the thicket |
| B3 | another side in a camp's region: a bandit in the goblin camp; an orc in the goblin camp; a body without a side in a camp held by `neutral` | nothing from the camp |
| B4 | a lone goblin of the goblin side in wild land, thicket 15 tiles away | nothing |
| B5 | a wild kind that eats plants, in the camp's region, one thicket 8 tiles from home and one 15 | knows the first only |
| B6 | a town person, with buildings in and out of town | exactly the town's buildings, whatever its side, as before |
| B7 | a camp member on a tile owned by an overlapping region; a thicket inside both the camp and the 10 tiles from home | knows the camp's thickets; each is listed once |
| B8 | a newborn of a camp at a later tick; the same with a stripped thicket; a child of the same side born outside the camp | knows it, seen at the birth tick; not the stripped one; nothing from the camp |

B3 must fail if sides are compared through the old four-value faction. Check that once by hand and say so in the PR.

### Over the real worlds
Same file, compiled worlds, seeds 42 and 43.

| Row | Case | Expected |
|---|---|---|
| B9 | all 12 daily worlds, every body whose start tile a settlement owns | its known places are exactly the buildings of that region (if it keeps coin) plus what its home radius gives. The old rule is written out in the test, not imported |
| B10 | the 8 daily worlds with a camp, every body of the side that holds the camp and starts in it | knows at least one node it can eat from, at most 30 steps away; the test also asserts that it found 9 goblins and 5 orcs where declared |
| B11 | the same worlds | 4 thickets in the goblin camp and 2 in the orc stronghold, 10 charges each, at least 8 steps apart |
| B12 | the same thickets | the ground hazard is one the camp's side is immune to |
| B13 | every region with a CAMP place in the daily worlds | it has a declared holder, so no camp silently teaches nothing |

**Townspeople, second proof.** For the PR body, dump every body's starting places in the 12 worlds on the base and on the head, and compare. Only goblins and orcs in a camp may differ.

## C. The scene
New file `tests/mechanic_scenarios/test_a_camp_member_walks_to_the_food_its_people_know.py`.

**C1, for a goblin and an orc.** World frontier_extended, which has both. Use `run_with_control`, which runs each arm through `run_scenario` with the default flags. No own kernel.

**Both arms:**
- The body: of the side's bodies in the camp, the one that starts farthest from a thicket, at its own start tile. Choose it among those with no thicket in their home radius, or the control would know one too.
- It is alone, at dawn, hungry, with an empty inventory and no coin, and its other needs are at rest. Camp spawning is off (`camps` emptied). Buildings and nodes stay.
- Its memory of places is emptied and written again by `with_starting_knowledge`. Starting knowledge is written at compile time, so the control cannot be made by switching a rule off during the run.

**The one difference:** in the control the region's CAMP place is taken away before the memory is written again, so the camp is not declared as its people's.

**`check_setup`:** alive, alone, hungry, no coin, no food carried; no thicket in sight. The treatment knows its camp's thickets; the control knows no food place.

**Final result, treatment:**
- hunger is below its staged value;
- a thicket the body knew at the start has fewer charges;
- the body's last walk ended at that thicket.

**Final result, control:**
- it is on a search when the treatment eats;
- it has not eaten by then. It may find a thicket later; that is allowed and is printed.

Start with a window of 200 ticks: up to 30 steps, the decision cadence of 20 ticks and 8 ticks to gather. If the treatment needs longer, set the window from the measured time and write the reason beside it. Run the treatment twice and compare the tick of the meal.

If the treatment does not eat, stop and report. Do not move the body closer or raise its hunger until it passes.

## Pins that need a new number

| Test | Now | New | Why |
|---|---|---|---|
| `test_wild_food_node.py`, `WILD_FOOD_REGIONS` and `CHARGES_BY_REGION` | no camp regions | add goblin_camp: 10, orc_stronghold: 10 | thickets stand there now |
| same file, `_forest_food_nodes` | leaves out goblin_camp_edge | leaves out goblin_camp too | it counts the forest's own patch |
| same file, need path report in frontier_living_world | 2 food nodes | 5 | 1 forest, 4 camp |
| `test_first_coin_is_declared_content.py`, crowded_frontier food owners | forest_edge, goblin_camp_edge | plus goblin_camp 3 times and orc_stronghold twice | the new thickets |
| `test_forage_loop_wild_food.py`, filter for the camp's patches | the edge box | the whole goblin camp box | the scene is about the forest's patch |
| `test_true_map_place_lookups_have_an_allowlist.py` | row for `_person_places` | the new function name, plus a row for a node helper if there is one | the function is replaced; no new kind of reader |

## Must stay green without an edit
- `tests/unit/engine/test_known_places_writer.py`, with its radius of 10 and its settlement rows.
- `tests/unit/worldbuilding/test_camp_has_wild_food_in_range.py`: the source stays goblin_camp_edge, and an orc camp without `creature_kind` is no `CampState`.
- `tests/unit/worldassembly/test_region_precedence.py`; `tests/unit/worldbuilding/test_place_wiring.py`.
- `tests/unit/engine/test_food_taboos_read_by_the_diet_check.py`.
- `tests/mechanic_scenarios/test_nobody_walks_into_a_hazard_to_stabilise_it.py`: its goblin now lives near more thickets.
- `tests/unit/strategic/test_opportunities.py`.

## What to run
- **Run A:** the new file; `tests/unit/worldbuilding`, `tests/unit/worldassembly`, `tests/unit/worldmodules`, `tests/integration/worldassembly`; mypy; the code-health gate; `tests/architecture`.
- **Run B:** all of the above, plus `tests/unit/engine`, `tests/unit/strategic`, `tests/unit/world`, `tests/unit/content`, `tests/tools/test_corpus_registry.py`, `tests/certification/test_world_compile_determinism.py`, all of `tests/mechanic_scenarios`, and the slow tests of these domains.
- Every run needs a host slot. CI covers the rest.
- No full-world run before the merge.

## After the merge: the next daily batch

| Number | Before |
|---|---|
| orcs and goblins that starved | 6 |
| orcs that lived a day without a meal | 15 of 38 |
| goblins that lived a day without a meal | 3 of 31 |
