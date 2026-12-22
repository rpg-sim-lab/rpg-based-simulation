---
status: active
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261221-ROOT-CONFTEST-LAZY-SRC-IMPORT
phase: inprogress
date: 2026-12-21
tags: [testing, process-improvement]
---

# TCK-20261221-ROOT-CONFTEST-LAZY-SRC-IMPORT

## Title
Root tests/conftest.py imports src only for tests that use src, so tools/docs tests collect with no src import

## Status
INPROGRESS

## Tier
standard

## Type
refactor

## Priority
P2

## Route
R2

## Estimate
files 2; src 0; layers 1

## Request Summary
Unblocks TCK-20261220-PREFLIGHT-ALLOWLIST-NO-SRC-IMPORT (WS6A, owner #1093 7884061139): tests/conftest.py imports src at module level, so every test file collects src and the no-src allowlist is 0 of 357. rpg-planner (owner of tests/**) ruled option (c) on 2026-12-21: make the root conftest lazy, not --noconftest (drops root hooks, breaks CI semantics) and not splitting fixtures into domain conftests (a directory could silently lose isolation). Implemented by agent-working-implementer-u24 in its own small PR; rpg-planner is the BLOCKING reviewer. Filed by agent-working-planner-u24; status: dispatched.

## Scope
1. tests/conftest.py: move the src imports (src.core.items, src.core.registries and the other registry/kernel modules the 5 autouse isolation fixtures use) out of module level.
2. Each autouse reset returns early when its module is not already in sys.modules, so a test that never imports src never imports it through the conftest.
3. Canonical snapshots: today the conftest captures ItemRegistry state BEFORE `import src.core.registries` bootstraps the catalog (lines 1-23), then builds _CANONICAL_ITEMS from pre- and post-bootstrap state. That ordering must be kept: take both snapshots at the first point src is about to be imported (e.g. a collection hook such as pytest_pycollect_makemodule / pytest_collect_file for a module outside tests/tools and tests/docs, or the first fixture call, whichever comes before any test module's own src import). Find out first why line 11 is module-level (git log / blame, TCK-20260809-TEST-ISOLATION-RESOURCE-REGISTRY-RESET) and write the finding in investigation.md.
4. Root hooks (pytest_addoption, timeout setup/teardown, collection_modifyitems) stay as they are.

## Out of Scope
The allowlist tool itself (TCK-20261220-PREFLIGHT-ALLOWLIST-NO-SRC-IMPORT); domain conftests; rpg_light.sh flags; any src/ change.

## Acceptance Criteria
1. `python -X importtime -m pytest --collect-only -q tests/tools tests/docs` (or an equivalent sys.modules check in a test) shows no `src.` module imported.
2. The canonical ItemRegistry/ResourceRegistry snapshots are byte-identical to today's (a test asserts the snapshot equals the one computed the current way, in a src-using test).
3. Each of the 5 autouse isolation fixtures still resets its state in a src-using test (one test per fixture: dirty the state, next test sees it reset).
4. Evidence: one host kit running tests/unit + tests/integration + tests/architecture at base and at head; failing test ids compared (not counts); no new red id. rpg-planner gives the slot.
5. rpg-planner review recorded as BLOCKING approval in the ticket before the PR.

## Related Tickets
TCK-20261220-PREFLIGHT-ALLOWLIST-NO-SRC-IMPORT (blocked on this), TCK-20260809-TEST-ISOLATION-RESOURCE-REGISTRY-RESET, TCK-20261219-SEAT-COMMUNICATION-EPIC

## Related Docs
docs/testing/test_taxonomy.md

## Related Stored Artifacts
agent-working/agent-orchestration/ws0-reconciliation-2026-12-20.md (WS6A)

## Related Code Areas
tests/conftest.py

## Assumptions / Open Questions
A test module that imports src at its top runs before any fixture: the snapshot must be taken before that import, which is why Scope 3 names a collection hook.

## Durable state, lifecycle and clocks
None: test-process registry state only, reset per test as today.

## Problem
Every test, even tools/docs ones, imports and bootstraps src through the root conftest, so no test file can run off-host without a slot.

## Approach
Lazy src imports and sys.modules-guarded resets in the root conftest, with the canonical snapshots taken at first src import in the same order as today.

## Revert Path
Revert the conftest commit; module-level imports return.

## Implementation Notes
Built 2026-12-21 on branch agent-working-root-conftest-lazy-src (dispatch from agent-working-planner-u24; rpg-planner BLOCKING reviewer). Finding (investigation.md): the module-level import dates from one commit, 6e25d4f28 (#19, 2026-07-02); its comments say why: ItemRegistry must be read BEFORE `import src.core.registries` bootstraps the catalog, so the canonical state can be built as post-bootstrap items overlaid with pre-bootstrap values. Design: the snapshot code is now `_take_src_snapshot()`, run by a sys.meta_path finder at the moment `src` is first about to be imported (a test module imports src at collection, before any fixture, so a collection hook or fixture is too late for tools tests that import src at their top); it removes itself and returns None, so the triggering import proceeds. If src is already in sys.modules when the conftest loads, it snapshots at once. The five registry fixtures keep their names and restore through `_SNAPSHOT` only when it exists; the mocked-rng kernel fixture returns early when src was never imported (no Kernel can exist). Known limit: a test that imports src only inside its body and builds a mock-rng Kernel in a process where nothing imported src earlier is not redirected to tmp_path; the only tools/docs/static test that builds a Kernel (test_perf_scenarios_placement.py) imports src at its top.

## Test Summary
- q239 (2026-12-22, base e9fa821db vs head 96f5d3215, `-m "not slow"`, 69 chunks each, collected = ran: 14887 base, 14896 head, no INTERNALERROR): **FAIL**. Red at head only: `tests/unit/world/test_spawn_monster_catalog_faction.py::test_disabling_control_without_the_table_goblin_loses_endurance` (`module 'src' has no attribute 'systems'`; passes at base). Cause: the finder ran the snapshot inside `find_spec` for `src`, so Python executed `src` a second time and the subpackages already loaded were not attributes of the new module. Fixed by running the snapshot after the `src` package body through the normal spec; regression test in `tests/tools/test_root_conftest_lazy_src.py`. Needs a new comparison run at the new head.
- q239 red at base only: `tests/unit/observability/test_duckdb_query_service.py::test_duckdb_anomaly_summary_query`, `_duckdb.OutOfMemoryException` (a 256 KiB block allocation failed), an environment failure; it passed at head.
- 8 ids red at both sides.
- 2026-12-22 light runs of `tests/tools/test_root_conftest_lazy_src.py` at d391fed41: 7 passed (7.9 s). In the first run `test_a_run_of_src_free_tests_imports_no_src` hit the 60 s medium budget (45 s in the second), while queue job q253 ran and `/proc/pressure/io` full avg300 was still 18%; alone it takes under 1 s. Read as host I/O load (inference); test unchanged.
- q256 (head 516317f1f): rc=0; one red at head only, `test_duckdb_worst_runs_query` (DuckDB out of memory); 3 other DuckDB tests out of memory at base and head. Scope MemoryMax=5G, no swap; `memory.peak` not recorded. The head `tests/unit/observability` chunk took 164.64 s against 135.97 s at base.
- q265 (base c061c8591, head 516317f1f): `test_duckdb_worst_runs_query` alone passed 3/3 at each side (MemoryMax=2G per run), so the q256 red does not reproduce alone.

## Files Changed

## Completion Summary
