---
status: historical
layer: core
authority: P1
audience: agent
ticket_id: TCK-20261223-THE-ITEM-CODE-HOLDS-NO-SECOND-TABLE-OF-VALUES
phase: done
date: 2026-12-23
tags: []
---

# TCK-20261223-THE-ITEM-CODE-HOLDS-NO-SECOND-TABLE-OF-VALUES

## Title
The item code holds no second table of values

## Status
DONE

## Tier
standard

## Type
refactor

## Priority
P2

## Route
R3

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
- Per-tick state hashes are equal, base against head, on one compiled world with crafting and shops (frontier_marches 42 200t). Reduced from three runs by rpg-planner-ubuntu, 2026-12-24 (#1093 8024911069: one scenario).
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
- **The premise about the first tick is wrong on today's main.** `Kernel.__init__` imports the event recorder whatever the observability mode, and that reaches the registries through world_emergence and the world compiler. So the content was loaded when the kernel was constructed, and no tick read the class-body table. What was open is the time between importing the kernel and constructing it: a state built there saw iron ore at 1 gold and weight 2.0. The kernel module now imports the registries at its top, so the load no longer hangs on that chain.
- `bootstrap({})` empties the table. The `_backup_items` copy is removed: with an empty class body it would have saved whatever the first load brought.
- The fallback core table is built from the 20 fallback rows through the same `bootstrap` path; all 20 equal the content in every field.
- **What a process gets without readable content, main -> here:** no content folder: 19 old items -> 20 fallback items, and a kernel run stops with an error on both. Only `items.yaml` unreadable: 19 old items -> no item. The run went on without a warning on both; TCK-20261223-A-CATALOG-REFUSED-AT-WARMUP-STOPS-THE-KERNEL-INSTEAD-OF-A-WARNING, in the same PR, makes the kernel refuse it.
- Not touched: `ItemRegistry.bootstrap` still names eight items with their own attack, defence or healing numbers.

## Test Summary
Result: per-tick state hashes equal main's on all 200 ticks, in frontier_marches 42 (last 72821e4b1a0b; measured again with the other ticket's change after a merge of main and a package update: 8a7f8966a672, equal) and in a hand-built run with observability off (last 3129246a156a). Control: between kernel import and construction, iron ore is 1 gold, weight 2.0 on main and 12 gold, weight 1.0 here.
- 1392 passed, 1 skipped: tests/unit/{core,content,resource,runtime} and the changed tests. mypy gate clean, import contracts 17 kept, 0 broken. The rest is left to CI.
- Independent review: no fault in the src change. Applied: true wording about the eight numbers left in the item code, a pin on them, two outdated doc lines. Not reachable today: a worker process started without fork would know no item (src/engine/worker_manager.py).

## Files Changed
src/core/{items,registries}.py, src/engine/kernel.py, tests/conftest.py, four tests, a new test of the item code, items_and_inventory.md, the tuning register, one divergence note.

## Completion Summary
The content catalog is the only table of item values. No state hash changes on a compiled world or a hand-built one.
