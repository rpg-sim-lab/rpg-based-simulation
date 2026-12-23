---
status: historical
layer: world
authority: P1
audience: agent
ticket_id: TCK-20261222-M1-ITEM-8-STAGE-8D-A-TOWN-IS-HELD-BY-ITS-OWN-COUNCIL
artifact_type: test_plan
tags: [faction, economy, social, world]
---

# Test plan: a town is held by its own council (8d)

Stage `first` has run and is green at 4f68bfb12 (ticket, Test Summary); `scoped` and `slow` have not. Steps 0 and 7 are done (investigation section 10). Further runs wait for a host gap from rpg-planner-ubuntu, one scoped pytest at a time.

## New tests

| test | proves |
|---|---|
| every committed world: each town region compiles with owner TOWN_COUNCIL | owner at build, read through the committed `compile_context.json` |
| a fresh resolve's `region_ownership` and `legacy_factions` equal the committed ones | a stale context fails (no test covers it today) |
| a town's declared owner wins over the default; an undeclared town gets the default; a wild region starts with no owner | the lookup |
| a merchant-held town at influence 100: no owner write and no event over several ticks | the every-tick re-take trap |
| an invader-held town is refused at build | the influence law would clear it |
| a trio member and a townsperson, each hit by a lizardfolk, choose to fight back or flee (the tactical choice, before the posture gate); a far lizardfolk that struck nobody is no enemy | the swamp-tribe fix (the townsperson case fails on BASE) |
| a liberated town and a liberated region with no town both go to the council, with event subject `TOWN_COUNCIL` | liberation |
| a council-held region at influence 100 emits no event and no owner write over several ticks | no repeat |
| tax, wage top-up and upkeep move `faction_town_council_gold`; `faction_hero_guild_gold` does not move | treasury |
| a world with populated wardens starts with the wardens' coin in the council purse | bucket move |
| `spawn_hero` and the trio are council bodies with occupation `hero` | bodies |
| wardens and council: declared, not hostile, attack illegal, both directions | re-keyed rows |
| `serves()` for every catalog faction against a council-held town equals the table | the orc change is pinned on purpose |
| `tests/mechanic_scenarios/test_a_council_town_refuses_an_orc_and_pays_its_own_through_kernel.py`, real kernel ticks: the council purse pays a townsperson's shift, an orc is not paid for the same shift (control: paid where nobody holds the town), a struck compiled worker strikes back at a lizardfolk, the least brave one and the first at bravery 0.0 are withheld by the posture gate, a compiled guard takes a weak lizardfolk as its target | the mechanic fires in a kernel run (rpg-planner, 12-22) |

Each test must fail on BASE for its own reason; the "wild region starts with no owner" case and the orc control pass on both and are guards.

## Existing tests expected to change

- Owner or key: `tests/integration/world/test_regional_sovereignty.py`, `tests/unit/world/test_sovereignty_events.py`, `tests/unit/worldbuilding/test_world_compiler.py`, `test_compiler_context.py`. Tests that build their own HERO_GUILD region by hand stay as they are.
- Ruling 3, done: `tests/unit/worldassembly/test_corpus_diversity.py` (`EXPECTED_DISTINCT_POPULATED_FACTIONS`), -1 in crowded_frontier, frontier_marches, simq_routing_test and urban_political (the other named worlds have no pin there).
- Run, do not edit: `tests/integration/combat/test_relation_combat_integration.py`. If it goes red, report it.

## Scoped runs

Widened by rpg-planner-ubuntu on 2026-12-22, because hero faction, relations, treasury and world dynamics are named across many directories. One pytest at a time, three stages:

1. **first:** the kernel scenario and the council relations tests on head; the scenario and the townsperson-hit test on BASE (red proof); diversity, corpus registry and committed-town tests.
2. **scoped**, without the slow marks: all of `tests/unit`, `tests/integration`, `tests/simulation_quality`, `tests/api`, `tests/regression`, `tests/arena`, `tests/mechanic_scenarios`, `tests/certification`, `tests/perf`, `tests/architecture`, `tests/static`, `tests/engine`, `tests/observability`, `tests/refactor`, the parity schema gate, and the `tests/tools` files that name a changed faction or world or read content. Then mypy, code health and import contracts.
3. **slow** (#1093 7709730784, listed in the PR body): the @slow tests of `mechanic_scenarios`, `arena`, `certification`, `unit/engine`, `unit/worldbuilding`, `unit/worldassembly` and `integration/world`, and the named @slow files elsewhere that use a changed world or faction.

Left out of slow: the slow SimQ grade anchors (the kit covers its 7), the perf timing tests, and files whose bodies and factions are hand-built and touch nothing 8d changes.

A red test that pins the old faction or owner is reported by id; its pin is not moved (ruling 3).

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
