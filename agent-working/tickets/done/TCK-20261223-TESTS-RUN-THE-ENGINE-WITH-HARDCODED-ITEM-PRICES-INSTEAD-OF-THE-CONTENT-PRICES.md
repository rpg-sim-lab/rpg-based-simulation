---
status: historical
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261223-TESTS-RUN-THE-ENGINE-WITH-HARDCODED-ITEM-PRICES-INSTEAD-OF-THE-CONTENT-PRICES
phase: done
date: 2026-12-23
tags: []
---

# TCK-20261223-TESTS-RUN-THE-ENGINE-WITH-HARDCODED-ITEM-PRICES-INSTEAD-OF-THE-CONTENT-PRICES

## Title
Tests run the engine with hardcoded item prices instead of the content prices

## Status
DONE

## Tier
standard

## Type
bug

## Priority
P1

## Route
R1

## Estimate
files 6; src 0; layers 2

## Request Summary
Two runs of one commit and one seed ended differently (urban_political 42, 1000 ticks, commit 3b57a3401: SOCIAL 14.018 in the pytest guard, 13.776 in the measured k0 cell). The cause is the test setup, not the engine.

The autouse fixture `_reset_item_registry` in tests/conftest.py installs an item table in which the hardcoded defaults of src/core/items.py win over the content catalog. A default without a value is worth 1. A command-line run uses the catalog. So any test that runs the engine in-process sees other prices than the game:

| item | content value | value in tests |
|---|---|---|
| herb | 3 | 1 |
| iron_ore | 12 | 1 |
| iron_sword | 80 | 1 |
| steel_sword | 144 | 1 |
| leather_armor | 25 | 1 |
| wooden_staff | 10 | 1 |

The first sale of the run then pays another sum and the runs drift apart. Of the 15 runs that the guards share with the kit, per arm, 13 match their cell on every tick once each is paired with its own cell. The two that split do so at their first sale: urban_political 42 1000t (tick 689 on 3b57a3401, 859 on d4b3f3b4c) and unit_selfmodel_pilot 42 1000t (tick 687 on both).

Traced from saved kit data by rpg-planner-ubuntu, 2026-12-23. It is not the bug that PR #1241 fixes.

## Scope
1. Tests that run the engine (at least the corpus guards that compare with the SimQ pins) use the content values.
2. Decide what the hardcoded table is for: the content is the only price source by EXCH-01, so the better end state is that src/core/items.py holds no second set of values.
3. List the tests that rely on the hardcoded values, and correct them by reading, not by re-pinning blindly.

## Out of Scope
- The SimQ re-pin (TCK-20261223-SIMQ-PINS-ARE-RE-MEASURED-ONCE-ON-MAIN-AFTER-THE-ITEM-8-LANDING-CHAIN). It must know whether this has landed: the pins come from command-line runs.

## Acceptance Criteria
- urban_political 42 1000t and unit_selfmodel_pilot 42 1000t give the same per-tick state hashes in the pytest guard and in the command-line run at one commit.
- A test fails if an item's value in the test table differs from the content value.
- Every changed expectation is listed with its reason.

## Related Tickets
- TCK-20261223-SIMQ-PINS-ARE-RE-MEASURED-ONCE-ON-MAIN-AFTER-THE-ITEM-8-LANDING-CHAIN
- TCK-20261216-THE-SAME-COMMIT-SCORES-SIX-PILLARS-DIFFERENTLY-ON-CI-AND-THE-MEASURE-HOST (possibly the same cause; not checked)
- TCK-20260929-CATALOG-REGISTRY-TEST-LEAK (done)
- TCK-20261223-THE-ITEM-CODE-HOLDS-NO-SECOND-TABLE-OF-VALUES (scope item 2, its own PR after 8d)

## Related Docs
- docs/mechanics/03_economic_laws.md section 4

## Related Stored Artifacts
agent-working/staging_artifacts/TCK-20261223-TESTS-RUN-THE-ENGINE-WITH-HARDCODED-ITEM-PRICES-INSTEAD-OF-THE-CONTENT-PRICES/evidence/same_seed_split_findings.txt

## Related Code Areas
- tests/conftest.py
- src/core/items.py
- src/systems/economy_systems/market.py

## Assumptions / Open Questions
- tests/conftest.py is shared: testing-planner reads the plan before the code.
- Its own PR, landed before the SimQ re-pin, with every moved test listed (rpg-planner, 2026-12-23).
- Dispatched to rpg-implementer-ubuntu-2 on 2026-12-23. The owner allowed this ticket before M1 closes (#1093 7984490664), as a foundation for other features; the hold on other todo pickups stands, so TCK-20261223-A-MEAL-FROM-FOOD-HELD-IN-TWO-STACKS-IS-RECORDED-WITH-NO-SOURCE is only filed by this PR, not fixed.
- Limit: src/core/items.py is in scope, but the game's own prices do not change. Proof: equal state hashes on command-line runs, base against head.

## Durable state, lifecycle and clocks
None.

## Problem
tests/conftest.py gave every test an item table in which the defaults hardcoded in src/core/items.py won over the content. An iron sword was worth 1 in a test and 80 in the game, and weights differed too. So one commit and one seed ran differently in a test and on the command line, while a guard compared the test run with a pin measured at game prices.

## Approach
- The test table is now the content table, as a command-line run loads it. A new guard compares the two, every id and every field.
- 17 tests that restated an old weight, or named an item the content does not have, use content items or declare the item they invent (tests/helpers/invented_items.py). No skip, no looser assertion, no pin edited.
- Tests that passed only because their item is unknown are corrected too. Two of them proved nothing on main either: test_broken_weapon_reverts_range (its bow exists in no table, so an `if` skipped every assertion) and test_mutation_boundary_strips_unauthorized_intents (it could not see a missing strip).
- No change under src, data or config: the game's prices stay as they are.

## Revert Path
Revert the PR.

## Implementation Notes
- 2026-12-23: 34baf8a7a4a5b065c1d363dd997d3bd0b939758e pushed to origin/rpg-ubuntu-test-item-prices (plain push, no PR) on the owner's yes in the seat window, so that testing-planner can read the plan. It holds no src or test change.
- 2026-12-23: census run 1 paused for 8d after 9 of 79 directories; progress and reds in evidence/run1, raw rows in /data/vboxuser/item-census/run1 on the ubuntu host.
- 2026-12-23: plan accepted by testing-planner and rpg-planner-ubuntu with changes. Scope item 2 moved to TCK-20261223-THE-ITEM-CODE-HOLDS-NO-SECOND-TABLE-OF-VALUES, so this PR changes no file under src, data or config. The approach order above (list before code) is replaced: code first, reds read from a dispatched test.yml run.
- 2026-12-23: 42d750ba0 (conftest change and guard) read and accepted by rpg-planner-ubuntu, pushed, test.yml dispatched: run 51291517230. Base for the red list: main 1f2487adb, run 51290818712.
- 2026-12-23, rulings of rpg-planner-ubuntu on the red list (plan.md step 3): A, B and D as proposed. A: each lowered limit sits between "fits" and "does not fit" by one unit. The two plate tests declare the item in a function-scoped fixture. C: 12.0 (docs/mechanics/01_entity_anatomy.md:47, 10 + 15/5 - 1); cite the line, correct the comments, keep the exact assertion. All tests that name an unknown item are read; the same kind is fixed here: evidence/unknown_item_id_verdicts.md. A and D tests name or assert the refusal reason.
- 2026-12-23: test corrections made. The 17 reds: groups A, B and C of plan.md step 3, as ruled. Every other test that named an unknown item has its verdict in evidence/unknown_item_id_verdicts.md. Invented item: tests/helpers/invented_items.py (iron_plate, defence 15, weight 12), declared in a function-scoped fixture by two tests. Two tests proved nothing on main either, and are fixed as the same kind: test_broken_weapon_reverts_range (its item exists in no table) and test_mutation_boundary_strips_unauthorized_intents.
- 2026-12-23: the guard run by name on the host (new and old conftest) is on hold until rpg-planner-ubuntu's word, after 8d's kit.
- 2026-12-24: host results read and accepted by rpg-planner-ubuntu (6b-f included). Filed TCK-20261224-A-LONG-RUN-THAT-RAISES-LEAVES-ITS-DRAIN-WORKERS-RUNNING. Folded in rpg-ubuntu-test-price-filing (de95188c5) and rpg-ubuntu-town-council-monitoring-rows (4b3e1f248) on its word; neither touches src, tests, data or config.

## Test Summary
- Guard shown failing on the old conftest, 2026-12-23. This was NOT a pytest run: a plain Python process loaded the conftest file, installed its item table as the fixture does, and called the guard's function.
  - tests/conftest.py of bc4cc7ba2: `FAIL items the game does not have`, 50 items in the test table.
  - tests/conftest.py of 42d750ba0: `PASS`, 40 items.
- test.yml run 51291517230 on 42d750ba0 against main's 51290818712: 17 reds, listed with causes in plan.md step 3. The guard: the core lane has 4,887 tests against main's 4,886, the same 3 skips, and the guard is not among its 6 reds. The log is quiet, so it does not print the guard's name.
- test.yml run 51322038060 on 480c10e48 against main's 51290818712 (1f2487adb): 0 failures, the same jobs ran, the same skips in every lane. The core lane has 4,884 passed against 4,883: the one added test is the guard. Slow tests are not in this run.
- Host runs 2026-12-23/24 on 99184030d (this branch before main 16a5ac86d, i.e. before stage 8d); rows in /data/vboxuser/item-census/resume on the ubuntu host. Read and accepted by rpg-planner-ubuntu, 2026-12-24.
  - Guard by name: green on the new conftest, red on bc4cc7ba2's (10 extra ids).
  - First acceptance criterion: urban_political 42 1000t and unit_selfmodel_pilot 42 1000t give the same state hash in the pytest run and the command-line run on all 1000 ticks, with the same pillars. On the old table they split at tick 689 and 688.
  - SOCIAL urban_political 42 1000t: 13.7756 in both runs (main 14.018, anchor 29.905: red on main too).
  - test_corpus_diversity.py: 29 of 32 slow green, the 3 reds are red on main too; 66 non-slow green. Observability: 161 passed.
  - Census, 79 of 79 directories: 458 green tests look up an item whose value or weight changed. 4 reds, none looks up a changed item: 3 in tests/simulation_quality/test_traceability_path.py (xdist workers share the fixed run id simq-traceability-test; CI runs that directory serially) and test_benchmark_record.py [hardware_class] (it sets class_c and the host is class_c; serial rerun: 70 passed, only this red).
  - Slow lane: 101 passed, 5 failed, 1 error, none from the item table. Executor equivalence frontier_living_world s44: the 600 s limit under load; alone and with no limit it passes in 441 s. The 3 tests of test_cert_long_run_stability.py: the 600 s limit, on the old conftest too. The error (QueueDrainWorker leak, 6 threads, at the teardown of a diet test): each timed-out certification test leaves 2 drain threads (src/perf/long_run_harness.py shuts its kernel down without a finally); the diet tests alone pass with 0 threads. Filed: TCK-20261224-A-LONG-RUN-THAT-RAISES-LEAVES-ITS-DRAIN-WORKERS-RUNNING.
  - tests/regression/test_behavioral_5k.py: already red on main (alive_avg 21.32 against 18.34 on every table; quest_active_count 15.52 against 6.16). Its baseline is not edited. Content prices move quest_active_count 15.52 -> 16.02. Traced on four tables: the old table as it was gives main's 15.52; the old table with content values, with content values and weights, and the corrected conftest are hash-identical on all 5000 ticks; the first tick that differs from the old table is 1188, where body 3 sells 10 herbs. That is the sell law (docs/mechanics/03_economic_laws.md, "Selling to Shops"): old max(1, 1 x 0.8) = 1 x 10 less 10% tax = 9 gold; new int(3 x 0.8) = 2 x 10 less tax = 18 gold.
- After main 16a5ac86d (stage 8d) was merged in, on 18a724c14:
  - test.yml run 51422925569: success, 19 jobs passed and 2 skipped, the same jobs and results as 51322038060.
  - The 32 slow test_corpus_diversity.py tests, one process each, on the ubuntu host 2026-12-24 (/data/vboxuser/item-census/after8d): 29 green, the same 3 reds as before 8d and on main, with the same numbers: urban_political_seed123_500t COGNITION gained data (anchor no-data); urban_political_seed42_1000t SOCIAL 13.7756 against 29.905; frontier_living_world_seed123_200t COMBAT 0.345 against 0.268. 66 non-slow green.

## Files Changed
- tests/conftest.py, tests/tools/test_root_conftest_lazy_src.py
- new: tests/unit/core/test_item_table_is_the_content_table.py, tests/helpers/invented_items.py
- 25 test files with corrected items or limits, listed with reasons in plan.md step 3 and evidence/unknown_item_id_verdicts.md
- docs/core/items_and_inventory.md

## Completion Summary
- Done. The tests now run on the content item table, the table a command-line run loads; a guard fails on any id or field that differs. All three acceptance criteria are met: equal per-tick hashes for urban_political 42 and unit_selfmodel_pilot 42 over 1000 ticks; the guard; every changed expectation listed (plan.md step 3, evidence/unknown_item_id_verdicts.md).
- No red comes from the corrected table (census 79 of 79, slow lane, corpus before and after 8d, test.yml). The reds that remain are red on main or have a cause outside the item table, each listed in the Test Summary.
- tests/regression/test_behavioral_5k.py was red on main and stays red; its baseline is not edited. Content prices move quest_active_count 15.52 -> 16.02 through one herb sale at tick 1188 under the sell law.
- Left open, filed: TCK-20261223-THE-ITEM-CODE-HOLDS-NO-SECOND-TABLE-OF-VALUES, TCK-20261223-THE-INN-STOCKS-BREAD-THAT-IS-NOT-A-CONTENT-ITEM, TCK-20261223-A-MEAL-FROM-FOOD-HELD-IN-TWO-STACKS-IS-RECORDED-WITH-NO-SOURCE, TCK-20261224-A-LONG-RUN-THAT-RAISES-LEAVES-ITS-DRAIN-WORKERS-RUNNING.
