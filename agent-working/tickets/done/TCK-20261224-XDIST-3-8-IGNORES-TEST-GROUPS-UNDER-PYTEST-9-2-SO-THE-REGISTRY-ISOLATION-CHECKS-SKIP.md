---
status: historical
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261224-XDIST-3-8-IGNORES-TEST-GROUPS-UNDER-PYTEST-9-2-SO-THE-REGISTRY-ISOLATION-CHECKS-SKIP
phase: done
date: 2026-12-24
tags: []
---

# TCK-20261224-XDIST-3-8-IGNORES-TEST-GROUPS-UNDER-PYTEST-9-2-SO-THE-REGISTRY-ISOLATION-CHECKS-SKIP

## Title
pytest-xdist 3.8.0 ignores test groups under pytest 9.2.0, so the registry isolation checks hold together in CI only by chance

## Status
DONE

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

tests/unit/core/test_root_conftest_registry_isolation.py checks that each autouse registry fixture restores its registry. Each check is a pair of tests that must run in order on one worker, held together by an xdist group. On 3.8.0 the group is not applied; in CI the pairs hold together only by how the items happen to be distributed, and a split pair skipped its second half silently.
Cause (read; the split was then run, host job q370): xdist 3.8.0 puts the group name into `item._nodeid`. In pytest 9.2.0 `nodeid` is computed from `_id`, so that write has no effect. xdist 3.9.0 fixes it (its changelog, #1386).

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
- The PR's "Unit · core / world" job passes. (No falling skip count: CI was not skipping these checks in the runs seen.)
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
Four checks that protect test isolation run together in CI only by chance, and a split pair skipped without anything going red.

## Approach
Take the xdist release that fixes grouping, and make a broken pair fail instead of skip.

## Revert Path
Revert the PR.

## Implementation Notes
uv.lock: this host's uv 0.11.21 also rewrote unrelated lines, so the committed lock is main's with only uv's own pytest-xdist block and the dev specifier; CI's `uv sync --locked` accepts it. The original report came from a run with another worker count.

## Test Summary
Control, xdist 3.8.0 with the changed test, file alone, `--dist loadgroup` (q370): 3 of 9 fail with 3 workers and 1 of 9 with 4 workers, "the pair was split". CI at the test-only commit 6cad98f6e passed all 9 (run 51409048004), so CI's distribution happened not to split them.
Fixed, xdist 3.9.0 (q372): 9 of 9 pass with 3 and with 4 workers. Without workers: 9 passed (q367). CI at 24fc11b22 on 3.9.0: core/world 4914 passed, 3 skipped.

## Files Changed
tests/unit/core/test_root_conftest_registry_isolation.py; pyproject.toml; uv.lock

## Completion Summary
pytest-xdist pinned to 3.9.0; a split pair now fails instead of skipping.
