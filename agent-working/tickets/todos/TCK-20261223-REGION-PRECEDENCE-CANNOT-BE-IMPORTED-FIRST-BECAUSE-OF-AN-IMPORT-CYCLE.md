---
status: active
layer: world
authority: P1
audience: agent
ticket_id: TCK-20261223-REGION-PRECEDENCE-CANNOT-BE-IMPORTED-FIRST-BECAUSE-OF-AN-IMPORT-CYCLE
phase: open
date: 2026-12-23
tags: []
---

# TCK-20261223-REGION-PRECEDENCE-CANNOT-BE-IMPORTED-FIRST-BECAUSE-OF-AN-IMPORT-CYCLE

## Title
`src.worldassembly.region_precedence` cannot be imported first, because of an import cycle with `src.worldbuilding`

## Status
OPEN

## Tier
hotfix

## Type
bug

## Priority
P3

## Route
R2

## Estimate
files 3; src 1-150; layers 1

## Request Summary
An import pass over all 931 modules of `src`, each imported alone, fails on one module on main d4b3f3b4c and on the town-defence head 985c787b8 (host job q286, 2026-12-23): `src.worldassembly.region_precedence`, with "cannot import name 'first_region_at' from partially initialized module".

The cycle (read in the source): `region_precedence` imports `src.worldbuilding.schema`; that runs `src/worldbuilding/__init__.py`, which imports `WorldCompiler`; `src/worldbuilding/compiler.py` line 38 imports `first_region_at` from `region_precedence`, which has not finished loading. It dates from c932cf393 (#357, 2026-10-06). Programs work today only because something else imports `src.worldbuilding` first.

## Scope
- `first_region_at` does what `src/core/region_resolution.py::resolve_region_among` already does (first region in order whose inclusive bounds contain the point). Use the core function at the two call sites in `compiler.py`, delete `first_region_at`, and the cycle is gone.
- A test that imports `src.worldassembly.region_precedence` first in a fresh process.

## Out of Scope
- Other import cycles, and what `src/worldbuilding/__init__.py` re-exports.
- An import-each-module gate in CI (a question for testing-planner).

## Acceptance Criteria
- [ ] `python -c "import src.worldassembly.region_precedence"` succeeds in a fresh process; the test fails on the old code.
- [ ] One function decides which region owns a tile; the compiler and the runtime lookup both call it.
- [ ] Compiled worlds are unchanged (the existing world-build and region-precedence tests pass with no edited expectation).

## Related Tickets
- None. Found by the town-defence step A test kit (`step_a_test_kit_v3.sh`).

## Related Docs
- docs/world/assembly_contract.md (Region Precedence Contract, LOC-08)
- docs/mechanics/06_worldbuilding_foundation.md

## Related Stored Artifacts

## Related Code Areas
- src/worldbuilding/compiler.py
- src/worldassembly/region_precedence.py
- src/core/region_resolution.py

## Assumptions / Open Questions
- The two functions were compared by reading, not by running them side by side.
- `resolve_region_among` is typed for `RegionState`; the compiler passes `RegionSpec`. The type hint may need a small protocol.

## Durable state, lifecycle and clocks
None.

## Problem
A module fails to import unless another package was imported before it.

## Approach
Call the one core rule from the compiler and delete the copy.

## Revert Path
Revert the PR.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
