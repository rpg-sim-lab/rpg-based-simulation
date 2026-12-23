---
status: active
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261223-TESTS-RUN-THE-ENGINE-WITH-HARDCODED-ITEM-PRICES-INSTEAD-OF-THE-CONTENT-PRICES
phase: inprogress
date: 2026-12-23
tags: []
---

# TCK-20261223-TESTS-RUN-THE-ENGINE-WITH-HARDCODED-ITEM-PRICES-INSTEAD-OF-THE-CONTENT-PRICES

## Title
Tests run the engine with hardcoded item prices instead of the content prices

## Status
INPROGRESS

## Tier
standard

## Type
bug

## Priority
P1

## Route
R1

## Estimate
files 6; src S; layers 2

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

## Test Summary
- Guard shown failing on the old conftest, 2026-12-23. This was NOT a pytest run: a plain Python process loaded the conftest file, installed its item table as the fixture does, and called the guard's function.
  - tests/conftest.py of bc4cc7ba2: `FAIL items the game does not have`, 50 items in the test table.
  - tests/conftest.py of 42d750ba0: `PASS`, 40 items.
- test.yml run 51291517230 on 42d750ba0 against main's 51290818712: 17 reds, listed with causes in plan.md step 3. The guard: the core lane has 4,887 tests against main's 4,886, the same 3 skips, and the guard is not among its 6 reds. The log is quiet, so it does not print the guard's name.
- test.yml run 51322038060 on 480c10e48 against main's 51290818712 (1f2487adb): 0 failures, the same jobs ran, the same skips in every lane. The core lane has 4,884 passed against 4,883: the one added test is the guard. Slow tests are not in this run.
- Not done yet, waiting for rpg-planner-ubuntu's "resume" after 8d's kit, in its order of 2026-12-23: (1) the guard by name on the host with the new and the old conftest, (2) the equal state hashes of the first acceptance criterion, (3) the slow tests, all of test_corpus_diversity.py included, (4) the rest of census run 1, then run 2.
- If the PR goes before the census is complete:
  - Resting on nine of 79 directories only: the count of green tests that look up an item whose value or weight changed (470 so far). In the other 70 directories such a test can be green and nobody has looked at whether it still proves what its name says.
  - Not measured at all before run 2: the cause of each census red by table (value, weight or missing id). The causes of the 17 GitHub reds in plan.md step 3 come from reading.
  - Not resting on the census: which non-slow tests go red (test.yml covers the lanes it runs), and the tests that name an unknown item (static scan of the test files, evidence/unknown_item_id_verdicts.md).

## Files Changed
- tests/conftest.py, tests/tools/test_root_conftest_lazy_src.py
- new: tests/unit/core/test_item_table_is_the_content_table.py, tests/helpers/invented_items.py
- 25 test files with corrected items or limits, listed with reasons in plan.md step 3 and evidence/unknown_item_id_verdicts.md
- docs/core/items_and_inventory.md

## Completion Summary
