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
Filled from the GitHub run, then checked against the census (runs 1 and 2) when the planner says resume. So far 16, from the nine directories of run 1: evidence/run1/reds_so_far.txt.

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
