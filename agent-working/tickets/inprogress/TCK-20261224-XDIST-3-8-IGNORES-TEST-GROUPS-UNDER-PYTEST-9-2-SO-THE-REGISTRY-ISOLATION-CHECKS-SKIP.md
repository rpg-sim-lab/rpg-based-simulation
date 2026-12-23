---
status: active
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261224-XDIST-3-8-IGNORES-TEST-GROUPS-UNDER-PYTEST-9-2-SO-THE-REGISTRY-ISOLATION-CHECKS-SKIP
phase: inprogress
date: 2026-12-24
tags: []
---

# TCK-20261224-XDIST-3-8-IGNORES-TEST-GROUPS-UNDER-PYTEST-9-2-SO-THE-REGISTRY-ISOLATION-CHECKS-SKIP

## Title
pytest-xdist 3.8.0 ignores test groups under pytest 9.2.0, so the registry isolation checks skip in CI

## Status
INPROGRESS

## Tier
hotfix

## Type
bug

## Priority
P2

## Route
R1

## Estimate
files 4; src none; layers 1

## Request Summary
Source: rpg-implementer-ubuntu-2 through rpg-planner-ubuntu, 2026-12-23; cause traced by testing-planner, 2026-12-24. Status: ready, for testing-implementer.
A defect of landed work (#1238), found after it merged; not a todo pickup under the hold #1093 7609112756.

tests/unit/core/test_root_conftest_registry_isolation.py checks that each autouse registry fixture restores its registry. Each check is a pair of tests that must run in order on one worker, held together by an xdist group. Under `-n ... --dist loadgroup` the pairs are split, and the second half skips itself. CI runs exactly that way.

Cause (read, not executed): xdist 3.8.0 puts the group name into `item._nodeid`. In pytest 9.2.0 `nodeid` is computed from `_id`, so that write has no effect. xdist 3.9.0 fixes it (its changelog, #1386).

## Scope
1. Show the skips on the current pins first (-n 3 --dist loadgroup) and keep the output.
2. Move pytest-xdist to 3.9.0 in pyproject.toml and uv.lock, and nothing else that the lock does not need.
3. The second half of a pair FAILS when its first half was collected in the same session but did not run before it in this process. It may still skip when the first half was deselected (a single test run by hand).
4. Correct the module docstring if its wording no longer fits.

## Out of Scope
- The other 14 updates of #1201, prek included.
- The fixtures in tests/conftest.py; the item table (TCK-20261223-TESTS-RUN-THE-ENGINE-WITH-HARDCODED-ITEM-PRICES-INSTEAD-OF-THE-CONTENT-PRICES).

## Acceptance Criteria
- With xdist 3.8.0 and the changed test, the file fails under -n 3 --dist loadgroup (control).
- With xdist 3.9.0, 9 of 9 pass under -n 3 --dist loadgroup, and 9 of 9 without workers.
- The PR's "Unit · core / world" job passes, and its skipped count falls by the number of isolation checks that skipped before (main run 51280816917: 3 skipped in all).
- The lock diff is limited to pytest-xdist and what it requires.

## Related Tickets
- TCK-20261221-ROOT-CONFTEST-LAZY-SRC-IMPORT (#1238)

## Related Docs
- docs/testing/test_taxonomy.md

## Related Code Areas
- tests/unit/core/test_root_conftest_registry_isolation.py
- pyproject.toml, uv.lock
- tests/static/test_ci_xdist_in_critical_path_jobs.py (its docstring says loadgroup honours xdist_group)

## Assumptions / Open Questions
- This file is the only user of xdist_group on main (grep, 2026-12-24).
- `uv lock` and local pytest runs go through the host queue; the host is busy tonight, so prefer CI. The control needs one local run or a throwaway CI run.
- After the merge the shared environments on both hosts need a `uv sync`; the leads arrange it.

## Durable state, lifecycle and clocks
None.

## Related Stored Artifacts
None.

## Problem
Four checks that protect test isolation do not run reliably in CI, and nothing goes red.

## Approach
Take the xdist release that fixes grouping, and make a broken pair fail instead of skip.

## Revert Path
Revert the PR.

## Implementation Notes
(to fill)

## Test Summary
(to fill)

## Files Changed
(to fill)

## Completion Summary
(to fill)
