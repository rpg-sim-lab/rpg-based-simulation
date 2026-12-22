---
status: active
layer: world
authority: P1
audience: agent
ticket_id: TCK-20261222-M1-ITEM-8-STAGE-8D-A-TOWN-IS-HELD-BY-ITS-OWN-COUNCIL
artifact_type: test_plan
tags: [faction, economy, social, world]
---

# Test plan: a town is held by its own council (8d)

No test here has run; steps 0 and 7 have (investigation section 10). All runs wait for a host gap from rpg-planner-ubuntu, one scoped pytest at a time.

## New tests

| test | proves |
|---|---|
| every committed world: each town region compiles with owner TOWN_COUNCIL | owner at build, read through the committed `compile_context.json` |
| a fresh resolve's `region_ownership` and `legacy_factions` equal the committed ones | a stale context fails (no test covers it today) |
| a town's declared owner wins over the default; an undeclared town gets the default; a wild region starts with no owner | the lookup |
| a merchant-held town at influence 100: no owner write and no event over several ticks | the every-tick re-take trap |
| an invader-held town is refused at build | the influence law would clear it |
| a trio member and a townsperson, each hit by a lizardfolk, fight back or flee; a far lizardfolk that struck nobody is no enemy | the swamp-tribe fix (the townsperson case fails on BASE) |
| a liberated town and a liberated region with no town both go to the council, with event subject `TOWN_COUNCIL` | liberation |
| a council-held region at influence 100 emits no event and no owner write over several ticks | no repeat |
| tax, wage top-up and upkeep move `faction_town_council_gold`; `faction_hero_guild_gold` does not move | treasury |
| a world with populated wardens starts with the wardens' coin in the council purse | bucket move |
| `spawn_hero` and the trio are council bodies with occupation `hero` | bodies |
| wardens and council: declared, not hostile, attack illegal, both directions | re-keyed rows |
| `serves()` for every catalog faction against a council-held town equals the table | the orc change is pinned on purpose |
| `tests/mechanic_scenarios/test_a_council_town_refuses_an_orc_and_pays_its_own_through_kernel.py`, real kernel ticks: the council purse pays a townsperson's shift, an orc is not paid for the same shift (control: paid where nobody holds the town), a struck townsperson answers a lizardfolk | the mechanic fires in a kernel run (rpg-planner, 12-22) |

Each test must fail on BASE for its own reason; the "wild region starts with no owner" case and the orc control pass on both and are guards.

## Existing tests expected to change

- Owner or key: `tests/integration/world/test_regional_sovereignty.py`, `tests/unit/world/test_sovereignty_events.py`, `tests/unit/worldbuilding/test_world_compiler.py`, `test_compiler_context.py`. Tests that build their own HERO_GUILD region by hand stay as they are.
- Ruling 3, done: `tests/unit/worldassembly/test_corpus_diversity.py` (`EXPECTED_DISTINCT_POPULATED_FACTIONS`)., -1 in crowded_frontier, frontier_marches, simq_routing_test and urban_political (the other named worlds have no pin there).
- Run, do not edit: `tests/integration/combat/test_relation_combat_integration.py`. If it goes red, report it.

## Scoped runs

1. `tests/unit/resource`, `tests/unit/world`, `tests/unit/worldbuilding`, `tests/unit/worldassembly`, `tests/integration/world`, `tests/integration/worldassembly`.
2. `tests/integration/combat`, `tests/unit/engine` legality files, `tests/certification`, `tests/perf` scenario builders.
3. `tests/architecture`, content validation, the parity schema gate, `tests/tools/test_corpus_registry.py`.
4. The @slow tests of every domain touched, at least `tests/mechanic_scenarios` (#1093 7709730784), listed in the PR body.

## Compiled check (host gap)

All 24 worlds, BASE and head: every treasury key, `total_coin`, town owners, populations per faction. Compare with the t0 table. Also `is_hostile_compat` and `serves()` from the real service against the static tables.

## Behaviour kit

As in the ticket: after R3b's kit, on a base with #1203, 7,200 ticks, 3 gate worlds at seed 42, deaths and pairs at seeds 42 and 123, hunger rows. Extra rows:
- coin residual per tick, 0 in each arm;
- credits and debits on `faction_hero_guild_gold` after t0, 0 at head;
- orc-trio pairs and orc trades, meals and shifts in towns, BASE and head (crowded_frontier);
- liberated regions and their owner.

- one cell of frontier_marches, seed 42, 7,200 ticks, BASE and head: town-lizardfolk and trio-lizardfolk fights, and deaths by cause;
- the SimQ anchors of the three worlds with lizardfolk and townspeople, 200 ticks: 3 of swamp_border_world, 3 of frontier_marches, 1 of simq_scale_stress_seed42. Outside tolerance: stop, no re-pin.

Stop and report: a pillar outside tolerance, or a new people-on-people pair other than the one ruling 2 covers.
