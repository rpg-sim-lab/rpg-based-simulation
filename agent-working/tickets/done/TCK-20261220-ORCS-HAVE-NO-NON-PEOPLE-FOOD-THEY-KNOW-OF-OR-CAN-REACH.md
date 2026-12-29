---
status: historical
layer: world
authority: P1
audience: agent
ticket_id: TCK-20261220-ORCS-HAVE-NO-NON-PEOPLE-FOOD-THEY-KNOW-OF-OR-CAN-REACH
phase: done
date: 2026-12-20
tags: []
---

# TCK-20261220-ORCS-HAVE-NO-NON-PEOPLE-FOOD-THEY-KNOW-OF-OR-CAN-REACH

## Title
Orcs have no non-people food they know of or can reach

## Status
DONE

## Tier
standard

## Type
bug

## Priority
P2

## Route
R2

## Estimate
files 10; src 0-80; layers 2

## Request Summary
Found by the people-taboo behaviour kit v5 (q112, head bdc2fe840 against base ca6a3f470, console /mnt/data2/rpg-measure/lib/host_runs/q112/console.log, section 4). Drafted by rpg-implementer-2 and filed by rpg-planner.

At t0 every orc body in crowded_frontier (seeds 42, 123 and 456) has 2 edible nodes, both unknown to it and 79-129 tiles away (Manhattan). It has no non-people prey, no known food place and nothing carried. At base the orcs lived on people carcasses. Owner #1093 7859255892 point 2 ("People must not eat other people") removes that food. At head on seed 42, orcs 34, 35 and 37 died (COMBAT, hunger 100) having taken no non-people food, and the orc kind died out. Orcs that survived on the other seeds lived on carried berries.

2026-12-20 (rpg-planner, from q128 on head 283e0068a vs base debcc1822, console /mnt/data2/rpg-measure/lib/host_runs/q128/console.log and lane B's trail read): goblins show the same mechanism. In crowded_frontier s456, goblin eid 30 was the base run's only goblin alive at the end, and it lived on a looted human carcass (ate eid 5 from tick 501 to 1981, then town meals). At head it refused human carcasses at ticks 161 and 280, ate and acquired nothing else, was at the starving line from 951, and was killed (COMBAT, undead eid 39) at 1000, so the goblin kind died out. The scope therefore covers goblin_warband bodies as well as orcs. This is separate from the goblin extinctions that also happen at base (TCK-20261219-GOBLINS-AND-SMALL-PLANT-EATERS-...).

Free to start (2026-12-29): the people taboo is merged (PR 1176), and food scarcity needs no owner ask (#1093 7883066824).

2026-12-25 (rpg-planner, daily batch run 51674504298 at d1641d699; food rows are taken when hunger reaches 95, 247 to 4,392 ticks before the death; no food place was in reach in any of them; read from the records, nothing run): goblin 22 (crowded_frontier s43, dies t3323, last meal t929), goblin 40 (crowded_frontier s43, t3951, never ate), goblin 17 (lifecycle_full_coverage_world s42, t5084, last meal t1094), orc 27 (lifecycle_full_coverage_world s42, t4254, never ate). All four knew no way to eat, while the world offered FORAGE and WORK_SHIFT.

## Scope
One rule for starting knowledge in towns and camps (below), and its data. Give the camps of orcs and goblins (goblin_warband), in every world of the daily batch that has them, a non-people food place their members know from the start. The taboo does not change.

## Out of Scope
The people taboo and food_taboos data. Orc diet rules beyond adding a reachable source. Other kinds' extinctions (TCK-20261219-GOBLINS-AND-SMALL-PLANT-EATERS-DIE-OUT-IN-THE-GATE-WORLDS-AT-MAIN).

## Acceptance Criteria
1. In every world of the daily batch, each orc and goblin body of a camp knows at least one non-people food place at the start, within reach before the starving line.
2. One real-kernel scene, two kinds: a hungry member of a camp goes to the food place it knows and eats; a member of a camp without the row, the control, does not know it. Hunger deaths of orcs and goblins are read in the next daily batch (#1093 8024911069: no full-world run before the merge).
3. Food amounts and distances live in data files (#715 6997644382).
4. food_taboos is unchanged.
5. The people taboo is unchanged, and so is any culture's declared taboo list.

## Related Tickets
TCK-20261219-PEOPLE-CULTURES-DECLARE-A-TABOO-ON-EATING-ANY-PEOPLE; TCK-20261219-GOBLINS-AND-SMALL-PLANT-EATERS-DIE-OUT-IN-THE-GATE-WORLDS-AT-MAIN.

## Related Docs
docs/mechanics/03_economic_laws.md; docs/world_rules/life-body/survival-needs.md.

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261220-ORCS-HAVE-NO-NON-PEOPLE-FOOD-THEY-KNOW-OF-OR-CAN-REACH/

## Related Code Areas
World and content data for crowded_frontier (resource nodes, orc home region). Code only if the search cannot find a placed node.

## Assumptions / Open Questions
Whether the fix is a placed node, a known food place or prey is for the plan and rpg-designer.

## Durable state, lifecycle and clocks
No new record: the known places a body starts with. They are written once, when the body enters the world.

## Problem
Once people are not food, orcs starve: nothing else they can eat is known to them or near them.

## Approach
Read the crowded_frontier world data for the orc home region. Give each camp a non-people food place within reach that its members know from the start, in data; use the way bodies already know places at the start. Read the next daily batch.

## Revert Path
Revert the data change.

## Implementation Notes
### The rule (rpg-designer, 2026-12-29)
"A body that starts in a region where its own people have a settlement or a camp knows that place and the food there that it can eat." One rule and one function for towns and camps. Which regions are a camp, and of whom, stands in data.
1. "Own people" is the side that holds the camp, not the species. A bandit in a goblin camp's region or a lone goblin elsewhere gets nothing from it. Wild kinds have no camp and keep the 10 tiles from home.
2. It is a starting memory and can be wrong later; nobody is told of stock or regrowth. A newborn of a camp gets whatever a newborn of a town gets today, nothing new.
3. Thickets: 2 in the orc stronghold, 4 in the goblin camp, placed apart, on ground without hazard (the swamp thicket of frontier_marches does not count). First values, no tuning; a camp should not live on berries alone.
4. Scene (real kernel): the camp's body that starts farthest from a thicket, hungry, no coin, walks there and eats. Control: the same body with the camp not declared as its people's; it searches.
The next daily batch is read against: orcs and goblins that starved (6), and bodies that lived a day without a meal (orcs 15 of 38, goblins 3 of 31).

**2026-12-29, rpg-designer, batch 52419198389 (main 380d9b03a, 12 worlds, 2 seeds):** 6 of the 8 starved bodies are orcs or goblins (lifecycle_full_coverage_world s42 orcs 27 and 30; s43 orc 27, goblins 14 and 20; frontier_marches s43 orc 43). Five never ate. They searched 1,200 to 3,250 ticks over 325 to 636 tiles. When very hungry each knew no food place and no way to eat, while the world offered an inn meal to all six and forage to three. 15 of 38 orcs lived a day or more without a meal (8 of 36 in the batch before).
**The designer's view of the content:** SURV-06 asks for a way within reach, so the camp of a kind has a food place its members know from the start, as data.

**2026-12-29, daily batches read:** hunger deaths in batch 52407962993 (main 380d9b03a3): orcs 4, goblins 2, of 8 in all; three batches on 7b9e9965e: orcs 1 to 3, goblins 1 to 5. None of the 8 carried food or had any it could eat within 20 tiles when it crossed the starving line. Three of the 8, all orcs, died on a rest or recover goal instead of looking for food. Priority stays P2.

**2026-12-28, rpg-planner (old tickets sorted for the creature-building milestone, owner #1093 8142389065): priority P1 -> P2.** On 12-25 two goblins and two orcs died knowing no way to eat while foraging and work existed. So the cause may be knowledge, not food; search, known places and news landed since (#1424, #1457, #1462). Keep in mind: The four rows go to the 89-bodies trace. Check: goblin and orc hunger deaths in the next daily batch.
**Build, run A (plan steps 1 to 4):** a resource recipe can say its node's `id` and `position`; `_own_peoples_places` gives towns and camps one starting rule. The tile draws moved to `src/worldbuilding/node_placement.py` to stay inside the code health limits (plan.md, "Changed while building"). No world changes yet.

**Build, run B (plan steps 5, 7 and 8):** the data rows and the ten rebuilt worlds, the food node counts in three test files, the camp scene, KNOW-05, SURV-06 and divergence 2.345.

## Test Summary
- q1233 (1953172f88; world building and assembly, starting places, camp and forage scenes, the list of worlds, tools): 3,113 passed, 20 failed. 18 rows of one test paired nodes with their regions in recipe order, while nodes on written tiles are numbered last; one check in the scene's control asked for a search at one exact tick; one is a time-out that depends on how busy the host is.
- q1245 (b2a56ae75e; both files after the repair, and that time-out): 192 passed, no type error.
- Starting places on old and new code (q1248, q1249; every shipped world, seeds 42 to 44): besides the new thickets and camp places, one goblin starts on another tile in seed 42 and one in seed 44, in six worlds, because a thicket stands on its old tile. The pinned spread of start places (0.659, now 0.675) and one sample map picture follow; the online checks found both.
- Type check: no error in changed source files that is not in the baseline.
- Code health, import contracts and the static registry scans: clean.

## Files Changed
- config/simulation_quality/corpus_registry.yaml
- data/content/world_modules/goblin_camp_forage.yaml
- data/content/world_modules/orc_clan_territory.yaml
- docs/guidelines/intentional_divergences.md
- docs/mechanics/04_strategic_cognition.md
- docs/mechanics/06_worldbuilding_foundation.md
- docs/parity_ledger/town_resource.yaml
- docs/world_rules/knowledge-agency/knowledge-information.md
- docs/world_rules/life-body/survival-needs.md
- src/content_semantics/faction.py
- src/engine/known_places.py
- src/worldassembly/resolver.py
- src/worldbuilding/compiler.py
- src/worldbuilding/node_placement.py
- src/worldbuilding/recipe.py
- src/worldbuilding/schema.py
- tests/mechanic_scenarios/test_a_camp_member_walks_to_the_food_its_people_know.py
- tests/mechanic_scenarios/test_forage_loop_wild_food.py
- tests/unit/engine/test_own_peoples_places.py
- tests/unit/engine/test_true_map_place_lookups_have_an_allowlist.py
- docs/assets/sample_map/README.md, docs/assets/sample_map/frontier_camp_ruin_exact_x1.png
- tests/unit/rendering/test_density.py
- tests/unit/tools/test_mechanism_registry_completeness_check.py
- tests/unit/worldbuilding/test_authored_node_position.py
- tests/unit/worldbuilding/test_first_coin_is_declared_content.py
- tests/unit/worldbuilding/test_wild_food_node.py
- data/worlds: 50 files of the rebuilt worlds

## Completion Summary
A body that starts in a town or camp of its own people knows that place's food, and with coin its buildings, by one rule. The orc stronghold and the goblin camp hold thickets on written tiles, and ten worlds are rebuilt. The hunger deaths of orcs and goblins are read in the first daily batch after the merge, against 6 on 12-29.
