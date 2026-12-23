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

No code until rpg-planner returns testing-planner's reading.

## Step 1. Census (runs 0 to 3 of test_plan.md)
Fill the red list in investigation.md section 4. Rule each red: wrong expectation (corrected with its reason), fixture that needs an invented item (declares it itself), or real defect (own ticket). No pin is edited.

## Step 2. The test table is the content table
tests/conftest.py: the snapshot keeps the table as the content bootstrap left it; the overlay and the false docstring go.
- **Weights move too.** Prices alone would leave iron_ore at 2.0 and iron_sword at 5.0 against the game's 1.0 and 3.0, and weight feeds capacity and derived stats.
- **The ten legacy-only ids go too.** A test that wants an invented item declares it, as test_race_conditions_v2.py does, through one small helper in tests/helpers. If only the id is wrong (WOOD for wood), the test uses the content id.
- Fallback if run 1 shows the legacy ids are most of the reds: land values and weights here, keep the ten ids in a named list in the conftest, and take them out in a second ticket. The new guard then covers the shared items.

## Step 3. No second set of values in src/core/items.py (scope item 2)
Recommended: empty the class-body table. The content is the only source (EXCH-01).
- `bootstrap({})` then gives an empty table. LEGACY_FALLBACK in src/core/registries.py builds the core table from the legacy rows it already holds, whose values equal the content's (herb 3, iron_ore 12; test_registry_parity.py asserts it). Those rows lack steel_sword, stone and ancient_core, so the fallback mode loses these three.
- `Kernel.__init__` must then load the content explicitly instead of only when observability is on; otherwise the window of investigation section 3 reads an empty table instead of the old one. It is one import that every kernel already makes by its first resolution phase.
- Proof: test_plan "After code" item 4. If any hash differs, step 3 stops and comes back to the planner.
- Smaller alternative: leave src alone and land steps 1, 2 and 4. The second set of values then stays, reachable only by the fallback and by that window.

## Step 4. Guard and docs
The equality guard; docs/core/items_and_inventory.md section 1 (the "18 items" note); docs/mechanics/03_economic_laws.md section 4 only if step 3 lands; this ticket's list of changed expectations.

## Scope guards
The game's prices do not change. No SimQ or grade pin is edited. The filing of TCK-20261223-A-MEAL-FROM-FOOD-HELD-IN-TWO-STACKS-IS-RECORDED-WITH-NO-SOURCE rides along, unfixed. Findings of investigation section 5 are not fixed here.

## Decisions asked
1. Weights and legacy ids move with the prices (recommended), or prices only.
2. Step 3 in this PR (recommended, subject to equal hashes), or conftest only.
3. The host slot for runs 0 and 1.

## Acceptance map
| criterion | step |
|---|---|
| equal hashes, guard against command line, both worlds | 2, test_plan after-code 3 |
| a test fails when a test value differs from content | 4 |
| every changed expectation listed with its reason | 1 |

## Revert path
Revert the PR.
