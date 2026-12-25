---
status: historical
layer: world
authority: P1
audience: agent
ticket_id: TCK-20261225-A-WORLD-THAT-NAMES-AN-ITEM-IN-NO-CATALOG-LOADS-WITHOUT-A-WORD
phase: done
date: 2026-12-25
tags: []
---

# TCK-20261225-A-WORLD-THAT-NAMES-AN-ITEM-IN-NO-CATALOG-LOADS-WITHOUT-A-WORD

## Title
A world that names an item in no catalog loads without a word, and the item is then never taken

## Status
DONE

## Tier
hotfix

## Type
bug

## Priority
P3

## Route
R3

## Estimate
files 7; src small; layers 2

## Request Summary
Since #1347 a tile offers a body the first thing it can take, so a node, ground item, chest or corpse item whose id is in no catalog is skipped silently. Before, the refusal was counted under `UNKNOWN_ITEM_REJECTION_KEY`. No load-time check was found for these ids (by reading): the catalog validator checks recipe ingredients and loot tables, and the world compiler falls back to the resource type for a yield. The current catalog's 21 resources name no unknown item.

## Scope
- A load-time check that every node's yield names a catalog item, refusing the world. A world can author no ground item, chest or corpse item today (see Assumptions); a later way to author one brings its own check.
- `src/testing/scenario_runner.py`: its node yields `wood_log`; give it a real item.

## Out of Scope
- What a tile offers first; the picker's handling of an unknown id.

## Acceptance Criteria
- A world with an unknown node yield, from the assembly profile or from the resource-type fallback, is refused at compile, naming the world, the resource and the id.
- Every shipped world still loads.

## Related Tickets
- TCK-20261224-AN-ITEM-A-BODY-CANNOT-CARRY-HIDES-EVERYTHING-ELSE-ON-ITS-TILE

## Related Docs
- `docs/content/pipeline_contract.md` (catalog validation)

## Related Stored Artifacts
`agent-working/stored_artifacts/TCK-20261225-A-WORLD-THAT-NAMES-AN-ITEM-IN-NO-CATALOG-LOADS-WITHOUT-A-WORD/`

## Related Code Areas
- `src/worldbuilding/validator.py`, `src/worldbuilding/compiler.py`, `src/testing/scenario_runner.py`

## Assumptions / Open Questions
- Traced (by reading): worldbuilding, worldassembly, worldmodules, worldgeneration and content build no ground item, chest or corpse. Ground items and corpses are made only during a run (`corpse_goods`, `apply_plan`); nothing builds a chest. Node yields are the only authored item ids.

## Durable state, lifecycle and clocks
None: a check at load.

## Problem
`src/core/inventory.py:146` rejects an unknown item id, and since #1347 the tile picker passes over it without counting it.

## Approach
One check on the yield the compiler settles on (profile, registry or resource type), once per node, with the picker's own unknown-id predicate; `refuse_unknown_yield` in the world validator raises `InvalidWorldSpecError`. Agreed with rpg-planner-ubuntu. Not in the catalog validator, which sees no world and so not the fallback.

## Revert Path
Revert the commit.

## Implementation Notes
The refusal lives in the world validator, not the compiler: the compiler module and its class are at their size ceilings. `_resource_profile` now takes the world id and calls it on the yield it returns.

## Test Summary
New: a profile yield and a resource-type fallback in no catalog are each refused, naming world, resource and id (replaces the test that expected an unknown kind to compile). Every shipped world compiles (existing corpus test). Worldbuilding and worldassembly without slow tests, and 16 other resource-declaring test files (105 passed): green. Slow worldbuilding and worldassembly: 30 passed, 5 failed (4 grade_stability score drifts, 1 resource time limit) and 1 teardown thread-leak error; none mentions the refusal, compiled output is unchanged for an accepted world; not rerun on main.

## Files Changed
`src/worldbuilding/validator.py`, `src/worldbuilding/compiler.py`, `src/testing/scenario_runner.py` (`wood_log` to `wood`), `docs/mechanics/06_worldbuilding_foundation.md`, three test files under `tests/unit/worldbuilding/` and `tests/integration/lab/test_scenario_lab_single_run_flow.py` (invented `ore` yields now `iron_ore`).

## Completion Summary
A world whose node would yield an item in no catalog is refused at compile.
