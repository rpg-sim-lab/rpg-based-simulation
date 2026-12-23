---
status: active
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261223-TESTS-RUN-THE-ENGINE-WITH-HARDCODED-ITEM-PRICES-INSTEAD-OF-THE-CONTENT-PRICES
artifact_type: plan
tags: []
---

# Plan

Accepted at 34baf8a7a by testing-planner and rpg-planner-ubuntu (2026-12-23) with changes; this text holds them. This PR changes no file under src, data or config.

## Step 1. The test table is the content table (code first, no census before it)
tests/conftest.py: the snapshot keeps the item table as the content bootstrap left it. The overlay and the false docstring go; the import hook stays as it is.
- Weights move with the prices. Prices alone would leave iron_ore at 2.0 and iron_sword at 5.0 against the game's 1.0 and 3.0, and weight feeds capacity and derived stats.
- The ten legacy-only ids leave the test table (table below).
- The fixture docstring says that `ItemRegistry.bootstrap({})` still brings the 19 hardcoded items back, as in the game, until TCK-20261223-THE-ITEM-CODE-HOLDS-NO-SECOND-TABLE-OF-VALUES lands.

### The ten legacy-only ids
None is a content item, so after this PR each is an unknown item in a test, as in the game. No list of them is kept in the conftest. A test that needs one follows the rule in the last column.

| id | test files that name it (upper bound, text search) | what happens |
|---|---|---|
| ORE | 3 | wrong case or wrong name for a content id: the test uses `iron_ore` |
| WOOD | 17 | wrong case: the test uses `wood` |
| ore | 9 | the test uses `iron_ore`; `ore` as a perception or module word is not an item and stays |
| bread | 14 | the test uses the content food `travel_ration`, unless it needs bread's numbers; the inn's bread is TCK-20261223-THE-INN-STOCKS-BREAD-THAT-IS-NOT-A-CONTENT-ITEM |
| healing_potion | 5 | the test uses the content potion `small_potion`, or declares its own item |
| gold | 50 (nearly all are the coin purse, not the item) | the purse is untouched; a test that holds gold as an item declares it |
| gold_coin | 7 | an invented item: the test declares it |
| iron_dagger, wooden_club | 1 each | an invented item: the test declares it, or uses a content weapon |
| iron_plate | 4 | an invented item: the test declares it, or uses a content armour |

## Step 2. The guard
A test compares the table seen inside a test, after the fixtures, with the game's. The reference is built in a fresh subprocess that imports what a command-line run imports, not from the conftest. Same set of ids, every field. It is shown failing on today's conftest first.

## Step 3. The reds
The list comes from a dispatched test.yml run on this branch, minus the reds of main's run at the same base. A job that did not run is reported, not taken as green. Each red goes to rpg-planner-ubuntu with its cause: value, weight or legacy id. Rules for a correction:
- No new skip, xfail or known-red entry, and no looser assertion. No pin is edited.
- An invented item is declared in a function-scoped fixture, through one small helper in tests/helpers.
- Where the expected number is a game rule, rpg-planner-ubuntu rules it.
- A real economy defect gets its own ticket.

### Tests whose result changes
From test.yml run 51291517230 (42d750ba0) against main's run 51290818712 (1f2487adb, all green): 17 reds, and the same jobs ran in both. The two jobs skipped here (Scenario lane, Code health SARIF) are skipped on main too. Slow tests are not in that run. No red is caused by a price. Nothing below is changed until rpg-planner-ubuntu rules.

Group A, restates an old weight (iron_ore 2.0 in the test, 1.0 in the game):
| test | proposal |
|---|---|
| tests/unit/resource/test_inventory_hardening.py test_inventory_weight_preservation_delta | limit 5.0 -> 2.5: two ore fit, the third does not |
| tests/unit/resource/test_inventory_serialization.py test_inventory_limits | weight limit 10.0 -> 5.0, still 5 of 10 ore; its slot part uses bread, see group B |
| tests/unit/resource/test_item_inventory_contract.py test_inventory_capacity_limits | limit 10.0 -> 5.0: 1 wood and 4 ore; its slot part uses bread, see group B |
| tests/unit/resource/test_loot_aborts_when_overweight.py test_a_ground_item_heavier_than_the_weight_limit_is_not_picked_up | limit 1.5 -> 0.5 |

Group B, names an id the content does not have (nothing is wrong with the engine: an unknown item is refused):
| test | id | proposal |
|---|---|---|
| tests/unit/core/test_hardening_e5.py test_cross_tick_idempotency, test_in_tick_idempotency | gold_coin | a content item |
| tests/unit/core/test_migration_proof.py test_corpse_looting_parity | gold_coin | a content item that stacks to the quantity used |
| tests/unit/core/test_interaction_recovery.py test_channeled_looting_one_shot | gold | a content item |
| tests/mechanic_scenarios/test_natural_aging_old_age_dispatch.py (the succession test), tests/simulation_quality/test_heir_inventory_transfer_corpus.py | healing_potion | small_potion. The sword is lost too because an estate moves whole or not at all |
| tests/unit/engine/test_known_places_gone_and_carcass_sign.py, tests/unit/observability/test_sleep_ledger.py, three of tests/unit/observability/test_starvation_death_record.py | bread | travel_ration: same weight 0.2, hunger 30 and class prepared |
| tests/unit/domains/campaigns/test_campaign_orchestrator.py (survivor combat stats) | iron_plate | declared item (defence 15) |
| tests/unit/core/test_rpg_math.py test_stat_recalculation | iron_plate, and the weight of iron_sword | declared item (defence 15, weight 12); see group C |

Group C, the expected number needs a ruling:
| test | question |
|---|---|
| tests/unit/core/test_rpg_math.py test_stat_recalculation | move cost 12.4 = 10 + 17/5 - 1 with the old sword weight 5.0. The formula stays; with the game's 3.0 it gives 12.0 |

### Green tests that prove less than before
A green test that names one of the ten ids can pass only because the item is unknown. Found by reading the 18 such greens in the nine directories of run 1; the other directories wait for the rest of the census.
| test | why | proposal |
|---|---|---|
| tests/unit/resource/test_resource_conservation_regression.py test_corpse_conservation_full_inventory | gold_coin is refused as unknown, not because the slot is taken | a content item |
| tests/unit/core/test_interaction_recovery.py test_weight_pressure_enforcement | ore is refused as unknown, not for its weight | iron_ore and a lower limit |
| tests/unit/resource/test_equipment_chests_storage.py test_auto_equip_ranking | bread ranks 0 because it is unknown | travel_ration |
| tests/unit/observability/test_starvation_death_record.py test_a_diet_restricted_kind_lists_only_its_ways (its wolf line) | bread is no food at all, so the diet is not tested | travel_ration |

## Step 4. Docs
docs/core/items_and_inventory.md section 1 (what the hardcoded table is, and which table tests use); the list of changed expectations in the ticket.

## Out of this PR
`src/core/items.py` without values of its own, the content import in `Kernel.__init__` and the fallback mode: TCK-20261223-THE-ITEM-CODE-HOLDS-NO-SECOND-TABLE-OF-VALUES, after 8d.

## Scope guards
The game's prices do not change. No SimQ or grade pin is edited. Two filings ride along, unfixed: the inn's bread and the meal from two stacks. The findings of investigation section 5 are not fixed here.

## Acceptance map
| criterion | step |
|---|---|
| equal hashes, guard against command line, both worlds | 1, test_plan after-code 3 |
| a test fails when a test value differs from content | 2 |
| every changed expectation listed with its reason | 3 |

## Revert path
Revert the PR.
