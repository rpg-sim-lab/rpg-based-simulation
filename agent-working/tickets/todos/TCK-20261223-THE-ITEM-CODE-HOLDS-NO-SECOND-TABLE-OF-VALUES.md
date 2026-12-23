---
status: active
layer: core
authority: P1
audience: agent
ticket_id: TCK-20261223-THE-ITEM-CODE-HOLDS-NO-SECOND-TABLE-OF-VALUES
phase: open
date: 2026-12-23
tags: []
---

# TCK-20261223-THE-ITEM-CODE-HOLDS-NO-SECOND-TABLE-OF-VALUES

## Title
The item code holds no second table of values

## Status
OPEN

## Tier
standard

## Type
refactor

## Priority
P2

## Route
R2

## Estimate
files 6; src S; layers 2

## Request Summary
The content is the only price source (EXCH-01), but the class body of `src/core/items.py` holds 19 items with their own values and weights. The content bootstrap replaces them, so a compiled world never uses them. They are still read in two cases: `ItemRegistry.bootstrap({})` and the hardcoded fallback bring them back, and a kernel on a hand-built state with observability OFF can read them in its first tick, before the pipeline import loads the content [read, not executed].

Split off from TCK-20261223-TESTS-RUN-THE-ENGINE-WITH-HARDCODED-ITEM-PRICES-INSTEAD-OF-THE-CONTENT-PRICES by rpg-planner-ubuntu, 2026-12-23: a step that changes no behaviour lands as its own PR, proven by equal state hashes (#1093 7951759750).

## Scope
1. The class-body table of `src/core/items.py` is empty.
2. `Kernel.__init__` loads the content explicitly, instead of only when observability is on.
3. LEGACY_FALLBACK in `src/core/registries.py` builds the core item table from the rows it already holds, whose values equal the content's.
4. A test that `src/core/items.py` holds no item values of its own; the test conftest docstring that names the 19 items is updated.

## Out of Scope
- Any change of a price, a weight or the content.
- The test table (the ticket above).

## Acceptance Criteria
- Per-tick state hashes are equal, base against head, on command-line runs: urban_political 42 1000t, unit_selfmodel_pilot 42 1000t and one world with crafting and shops (frontier_marches 42 200t).
- The same on one hand-built state with observability OFF (bench_harness or long_run_harness), from the first tick. If only that one differs, the work stops and the first differing tick and field go to rpg-planner-ubuntu.
- The kernel import passes the import contracts.
- The PR body and the docs say that the fallback mode loses steel_sword, stone and ancient_core, and what a process gets when the content cannot be loaded (`src/core/registries.py`, the fallback branch), before and after.

## Related Tickets
- TCK-20261223-TESTS-RUN-THE-ENGINE-WITH-HARDCODED-ITEM-PRICES-INSTEAD-OF-THE-CONTENT-PRICES (lands first)

## Related Docs
- docs/core/items_and_inventory.md section 1
- docs/mechanics/03_economic_laws.md section 4

## Related Stored Artifacts
The investigation of the ticket above, sections 1 and 3.

## Related Code Areas
- src/core/items.py
- src/core/registries.py
- src/engine/kernel.py

## Assumptions / Open Questions
- Starts after 8d has landed (rpg-planner-ubuntu).
- Tests that call `ItemRegistry.bootstrap({})` as a cleanup then get an empty table: test_price_comes_from_content.py, test_every_material_item_sells_as_spare.py.

## Durable state, lifecycle and clocks
None: the item table is static content.

## Problem
Two tables of item values exist, and import order decides which one a process reads.

## Approach
Empty the second table and load the content explicitly, with equal hashes as proof.

## Revert Path
Revert the PR.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
