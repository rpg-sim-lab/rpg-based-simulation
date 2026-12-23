---
status: historical
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261221-ROOT-CONFTEST-LAZY-SRC-IMPORT
phase: done
date: 2026-12-21
tags: [testing, process-improvement]
---

# TCK-20261221-ROOT-CONFTEST-LAZY-SRC-IMPORT

## Title
Root tests/conftest.py imports src only for tests that use src, so tools/docs tests collect with no src import

## Status
DONE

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
   (2026-12-22: the comparison is q256 at 516317f1f. After merging main (8858107a3, merged head 88d7feabc) unit + integration + architecture are not re-run: the merge was clean, main did not touch `tests/conftest.py` since c061c8591, and the PR's CI runs the full lanes on the merged head.)
5. rpg-planner review recorded as BLOCKING approval in the ticket before the PR.
   (2026-12-23: APPROVED, `tests/` part, at c3d537c37f24021e78f6e4b917c9e80415e225bd; again at 3c7894c844b5c7066dd7888e8608a3f34c71f795 after the test file moved.)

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
Built 2026-12-21 on branch agent-working-root-conftest-lazy-src (dispatch from agent-working-planner-u24; rpg-planner BLOCKING reviewer). Finding (investigation.md): the module-level import dates from one commit, 6e25d4f28 (#19, 2026-07-02); its comments say why: ItemRegistry must be read BEFORE `import src.core.registries` bootstraps the catalog, so the canonical state can be built as post-bootstrap items overlaid with pre-bootstrap values. Design: the snapshot code is now `_take_src_snapshot()`, run by a sys.meta_path finder at the moment `src` is first about to be imported (a test module imports src at collection, before any fixture, so a collection hook or fixture is too late for tools tests that import src at their top); it removes itself and returns None, so the triggering import proceeds. If src is already in sys.modules when the conftest loads, it snapshots at once. The five registry fixtures keep their names and restore through `_SNAPSHOT` only when it exists; the mocked-rng kernel fixture returns early when src was never imported (no Kernel can exist). Late redirect (2026-12-23, c3d537c37): when nothing has imported src at a test's setup, the mocked-rng kernel fixture arms a second `sys.meta_path` finder for that test only; if the test body first imports `src.engine.kernel`, the finder installs the same tmp_path redirect (`new_run_id` and `RunArtifactRepository`) right after that module's body runs, and it is removed at teardown if it never fired. A test that imports src only in its bodies is therefore redirected too, and runs alone.
- Docs search at close names `docs/architecture/observability_hot_path_safety_contract.md` (it cites `tests/conftest.py`): read, its `_observability_worker_thread_sentinel` statement is unchanged and still true; no doc edit.

## Test Summary
- q239 (2026-12-22, base e9fa821db vs head 96f5d3215, `-m "not slow"`, 69 chunks each, collected = ran: 14887 base, 14896 head, no INTERNALERROR): **FAIL**. Red at head only: `tests/unit/world/test_spawn_monster_catalog_faction.py::test_disabling_control_without_the_table_goblin_loses_endurance` (`module 'src' has no attribute 'systems'`; passes at base). Cause: the finder ran the snapshot inside `find_spec` for `src`, so Python executed `src` a second time and the subpackages already loaded were not attributes of the new module. Fixed by running the snapshot after the `src` package body through the normal spec; regression test in `tests/tools/test_root_conftest_lazy_src.py`. Needs a new comparison run at the new head.
- q239 red at base only: `tests/unit/observability/test_duckdb_query_service.py::test_duckdb_anomaly_summary_query`, `_duckdb.OutOfMemoryException` (a 256 KiB block allocation failed), an environment failure; it passed at head.
- 8 ids red at both sides.
- 2026-12-22 light runs of `tests/tools/test_root_conftest_lazy_src.py` at d391fed41: 7 passed (7.9 s). In the first run `test_a_run_of_src_free_tests_imports_no_src` hit the 60 s medium budget (45 s in the second), while queue job q253 ran and `/proc/pressure/io` full avg300 was still 18%; alone it takes under 1 s. Read as host I/O load (inference); test unchanged.
- q256 (base c061c8591, head 516317f1f, `-m "not slow"`, 69 chunks each, collected = sum of results): 14949 base (14919 passed, 9 failed, 19 skipped, 2 xfailed), 14958 head (14927 passed, 10 failed, 19 skipped, 2 xfailed). 9 ids red at both sides (3 of them DuckDB), none at base only, one at head only: `test_duckdb_worst_runs_query`. Scope MemoryMax=5G, no swap. q239 above stays a fail; q256 is the comparison for the fixed head.
- q265 (base c061c8591, head 516317f1f): `test_duckdb_worst_runs_query` alone passed 3/3 at each side (MemoryMax=2G per run), so the q256 red does not reproduce alone.
- q273 (base c061c8591, head 516317f1f, the `tests/unit/observability` chunk with q256's command, MemoryMax=5G, no swap). Arm A (default budget, 4 GB `RLIMIT_AS`) stayed **red on both sides**: base 2 failed / 1430 passed, head 3 failed / 1429 passed (1 skipped, 1 deselected each). Why: the process reaches the address-space cap (VmPeak 4,193,584 to 4,194,264 kB against 4,194,304) at the DuckDB tests. Arm B (`--resource-budget large`, 8 GB): 1432 passed on both sides. VmSize before the first DuckDB test: 2034296 kB base, 2034408 kB head. Scope `memory.peak` 403 to 598 MB, so RAM was not the limit. Durations show no steady direction (A 148 s base, 142 s head; B 182 s base, 204 s head). Output: `/mnt/data2/tmp-u24/awr/lazyc/vmsize1/` (kept).
- The DuckDB reds: these four tests need more than the 4 GB address-space cap leaves them; which ones fail varies on unchanged code. Follow-up: TCK-20261222-THE-DUCKDB-TESTS-FAIL-ON-AND-OFF-AT-THE-4-GB-ADDRESS-SPACE-CAP (testing-planner; not on main yet). The cap is not changed here.
- rpg-planner cleared the DuckDB question on 516317f1f (relayed by agent-working-planner-u24, 2026-12-22). The clear covers the DuckDB reds only; it is not the AC5 approval of the change.
- q282 (merged head 88d7feabc, main 8858107a3; the root-conftest isolation unit tests and `tests/unit/observability`, `-m "not slow"`, MemoryMax=2G): 1439 passed, 2 failed, 1 skipped, 1 deselected. The 2 reds are `test_query_service_executes_queries` and `test_pattern_mining_engine` (two of the four DuckDB tests); rerun with `--resource-budget large`: 2 passed. That rerun was of the two alone in a fresh process, so the proof for the cap is q273's arm B (the whole folder, 8 GB cap, 1432 passed on both sides); see TCK-20261222-THE-DUCKDB-TESTS-FAIL-ON-AND-OFF-AT-THE-4-GB-ADDRESS-SPACE-CAP.
- Light run at 88d7feabc, the `tests/tools` and `tests/static` files naming conftest (the lazy tests included): 169 passed.
- rpg-planner's AC5 read of fae5e356b was NEEDS_CHANGES, in its words: "A test file that imports src only in its bodies now fails when run alone if its first test imports src.engine.kernel. Executed: tests/cli/test_infra_isolation.py alone passes on main c43df02e0 and errors on the head." By reading, the same held for two files in `tests/unit/worldassembly/` (`test_hero_guild_routing_population_stability.py`, `test_throttled_kernel_smoke.py`). The cause was the known limit of the first build: the fixture failed the test instead of redirecting. Fixed at c3d537c37 (see Implementation Notes).
- 2026-12-23 light run of `tests/tools/test_root_conftest_lazy_src.py` at the fix: 10 passed.
- q294 (head c3d537c37): the first test of each of the 54 files that import no src at collection, each alone in its own process: 54 green, 0 red, 0 not run.
- PR #1238 review: no CI lane ran the AC3 file (the unit lanes in `test.yml` list paths one by one and `tests/unit/` itself is not listed), so it moved to `tests/unit/core/`, which the core/world lane runs; no assertion or workflow change. It also turned `tests/tools/test_ci_workflow_test_coverage.py` red at 3cedc0485 (`ci_test_dir_covered:tests/unit`; seen in the CI run's Tools a–e lane: 1 failed, 3120 passed); after the move that file and the lazy tests: 42 passed (light run).
- q301 (head 3c7894c844b5c7066dd7888e8608a3f34c71f795): the moved file alone, one process: 9 passed, 0 skipped.

## Files Changed
`tests/conftest.py`, `tests/tools/test_root_conftest_lazy_src.py`, `tests/unit/core/test_root_conftest_registry_isolation.py`.

## Completion Summary
The root conftest imports `src` only when a test does; the canonical registry snapshots are taken at the first `src` import. AC5: rpg-planner APPROVED the `tests/` part at c3d537c37f24021e78f6e4b917c9e80415e225bd (2026-12-23). For the approval it read the diff fae5e356b..c3d537c37 under `tests/` and the q294 result; it ran no test itself and did not review the part of the branch outside `tests/`. After the move for PR #1238, rpg-planner APPROVED `tests/` at 3c7894c844b5c7066dd7888e8608a3f34c71f795 (rename into `tests/unit/core/` plus one docstring path), conditional on q301 showing 9 passed, 0 skipped, which it did. A later commit under `tests/` needs a new read.
