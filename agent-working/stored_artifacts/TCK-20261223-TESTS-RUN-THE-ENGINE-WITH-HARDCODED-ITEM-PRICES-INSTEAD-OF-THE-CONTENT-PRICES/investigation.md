---
status: active
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261223-TESTS-RUN-THE-ENGINE-WITH-HARDCODED-ITEM-PRICES-INSTEAD-OF-THE-CONTENT-PRICES
artifact_type: investigation
tags: []
---

# Investigation

Labels: [executed] measured in this worktree at b25047742 (no test run, no ticks); [read] code reading; [kit] from evidence/same_seed_split_findings.txt.

## 1. What the test table is
`_take_src_snapshot` (tests/conftest.py) builds `{**content, **hardcoded}` and an autouse fixture installs it before and after every test. The hardcoded side is the class-body table of `src/core/items.py`. [executed] 40 content items, 19 hardcoded, 50 in the test table. Source: evidence/item_table_field_diff.txt.

### Every field that differs (hardcoded, now used by tests -> content, used by the game)
| item | value | weight |
|---|---|---|
| herb | 1 -> 3 | 0.1 -> 1.0 |
| iron_ore | 1 -> 12 | 2.0 -> 1.0 |
| iron_sword | 1 -> 80 | 5.0 -> 3.0 |
| steel_sword | 1 -> 144 | 6.0 -> 3.0 |
| leather_armor | 1 -> 25 | same |
| wooden_staff | 1 -> 10 | same |
| stone | 1 -> 2 | same |
| wood | 1 -> 2 | same |
| ancient_core | same | same |

Name, kind, stack size and properties are equal on all nine shared items.

### Ten ids exist only in the hardcoded table
ORE, WOOD, bread, gold, gold_coin, healing_potion, iron_dagger, iron_plate, ore, wooden_club. In the game they are unknown items: nothing can add them to an inventory, they price at 10, weigh nothing and give no equipment bonus. In tests they are real items.

## 2. What the differences reach [read]
- value: `MarketSystem.calculate_price` (buy, sell), `possession.py` estimated value, `ShopService.buy_item` multiplier.
- weight: `InventoryService.calculate_total_weight` and `can_add_item(s)` (the 50 kg limit), and `leveling.py`, which totals equipment weight when it derives stats. So weight changes both what fits and a body's derived stats.
- presence: `can_add_item(s)` refuses an unknown id; `food_hunger_recovery` is 0 for it.

So moving only the prices leaves tests on another table than the game. The acceptance criterion (equal per-tick hashes) is only guaranteed when weight moves too.

## 3. When a run gets the content table [executed: import probes]
- `import src.engine.kernel` leaves the 19 hardcoded items in place. The content table arrives as an import side effect of `src.core.registries` (`import src.engine.pipeline` brings it: 40 items).
- Command-line worlds and the API compile a world first, and the compiler imports the registries. `Kernel.__init__` also imports them when observability is not OFF. Those runs are on content values from the first tick.
- [read, not executed] A kernel on a hand-built state with observability OFF, in a process that imported nothing else (`src/perf/bench_harness.py`, `long_run_harness.py`, `certification/harness.py` have 19 items after import), gets the content table only when `_phase_resolution` imports the pipeline. Its first tick's scheduling and collection phases can read the hardcoded table. The table then depends on import order. Whether any such run reads a differing item in that window is not measured.
- The fixture docstring says `refine()` calls `ItemRegistry.bootstrap` on every run. No call in src does (also [kit]).

## 4. Tests that can be affected
- Upper bound [executed, static]: 1,482 test files can reach `src.core.items` through some import, 481 of them import the kernel, pipeline or apply path directly or through a test helper. List: evidence/tests_that_can_reach_the_item_table.txt (evidence/reach_scan.py).
- Already on content values: tests that start calibrate_simq or the CLI in a subprocess; tests/simulation_quality/test_grade_regression.py (it reads saved reports).
- Corpus guards that run in-process against command-line pins: tests/unit/worldassembly/test_corpus_diversity.py. [kit] 13 of 15 shared runs are hash-identical to their cell on every tick; urban_political 42 1000t and unit_selfmodel_pilot 42 1000t are not.
- tests/regression/test_behavioral_5k.py is in-process and slow (testing-planner named it). [executed] Red on main already; content values move quest_active_count 15.52 -> 16.02 through one herb sale at tick 1188 (ticket, Test Summary).

### The list of reds [executed: census, 79 of 79 directories, 2026-12-24]
No red comes from the item table. The static expectations below were checked by the run: the tests that held unknown ids were the bulk of the 17 GitHub reds and are corrected (plan.md step 3, evidence/unknown_item_id_verdicts.md); the tests that declare their own items stayed green. The census reds that remain (4) and the slow-lane reds (6) have causes that do not read a changed item: ticket, Test Summary.
| test | static expectation | result |
|---|---|---|
| tests/tools/test_root_conftest_lazy_src.py `..._equals_the_old_module_level_computation` | restates `{**post, **pre}` | changed with the conftest |
| tests/integration/kernel/test_race_conditions_v2.py | own items: stays green | green |
| tests/unit/resource/test_domain_8_economy.py, test_economy_hardening.py, test_buy_price_independent_of_host_timing.py | own prices: stay green | green |
| tests holding bread, WOOD, ORE, gold_coin, iron_plate and so on | unknown id: the bulk of the reds | corrected or ruled per file |

### Tests that want the hardcoded table on purpose
Found by reading: only the LEGACY_FALLBACK tests (tests/unit/core/test_registry_parity.py, test_catalog_fallback.py, test_registry_bridge.py and others that call `seed_phase1_content(None, LEGACY_FALLBACK)`), and tests that call `ItemRegistry.bootstrap({})` as a cleanup (test_price_comes_from_content.py, test_every_material_item_sells_as_spare.py). They reach the table through `bootstrap({})`, not through the conftest overlay. test_registry_parity.py already states that value and weight differ and skips them. No test found that wants iron_ore at 1 gold for its own sake; the conftest comment ("many tests depend on") concerns weight 2.0.

## 5. Findings outside the ticket (reported to rpg-planner, not fixed here)
1. The inn's declared stock is `bread: 10` (data/content/world/buildings.yaml), and bread is not a content item. The stock entry can be neither bought nor eaten in the game.
2. `ROGUE.starting_gear` names iron_dagger, unknown to the content. No src code was found that equips `starting_gear` (the metadata presenter reads the class registry), so it is dormant.
3. `BlacksmithSystem.RECIPES` outputs items the content lacks (iron_plate and others). Its own comment already records this; dormant in compiled worlds.
4. The import-order window of section 3.
