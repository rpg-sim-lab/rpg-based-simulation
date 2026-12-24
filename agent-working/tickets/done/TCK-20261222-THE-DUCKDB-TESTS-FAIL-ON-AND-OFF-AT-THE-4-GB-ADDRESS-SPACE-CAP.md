---
status: historical
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261222-THE-DUCKDB-TESTS-FAIL-ON-AND-OFF-AT-THE-4-GB-ADDRESS-SPACE-CAP
phase: done
date: 2026-12-22
tags: [testing]
---

# TCK-20261222-THE-DUCKDB-TESTS-FAIL-ON-AND-OFF-AT-THE-4-GB-ADDRESS-SPACE-CAP

## Title
The DuckDB tests fail on and off at the 4 GB address-space cap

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
files 3; src none expected; layers 1

## Request Summary
Source: finding from agent-working-planner-u24, 2026-12-22 (host runs q256 and q273). Status: open, not dispatched; may be picked up under #1093 8015742335.

Four tests in `tests/unit/observability` fail on some runs of unchanged code (base c061c8591: 3 failed in q256, 2 in q273) when the whole folder runs in one process. With `--resource-budget large` 1432 passed.

## Scope
- Find what one in-memory DuckDB connection reserves (about 1.95 GB of address space) and whether its thread count sets that.
- Make the four tests pass reliably, by the smallest change the measurement supports:
  `test_duckdb_query_service.py::{test_duckdb_worst_runs_query,test_duckdb_anomaly_summary_query}` and
  `test_phase9_mining.py::{test_query_service_executes_queries,test_pattern_mining_engine}`.
- Find out whether two failures in `tests/tools/test_duckdb_view.py` have the same cause: `test_views_and_queries_never_write_to_the_data_root` and
  `test_query_refuses_anything_but_one_read_statement[ATTACH 'x.db']`. If yes, the same fix covers them; if no, they get their own ticket.

## Out of Scope
- Raising the medium cap for every test.
- Changing how `src/observability` opens DuckDB. If the measurement points there, ask rpg-planner first.

## Acceptance Criteria
0. The ticket says what is known about the two `tests/tools` failures (changed by testing-planner, 2026-12-24, after q450).
1. The ticket records address space before and after the first DuckDB connection, at the default thread count and at one thread.
2. The whole folder in one process passes 3 times in a row under the default budget, with the four tests run and not skipped (3 in place of 5: changed by testing-planner, 2026-12-24, after q450, because the peak is 52% below the cap).
3. The peak address space in those runs is recorded, with its distance from the cap that applies to each of the four tests.
4. The CI job's own peak per worker is recorded, or the ticket says it was not measured.

## Related Tickets
- TCK-20261222-DUCKDB-CRASHES-THE-INTERPRETER-INSIDE-A-LARGE-UNIT-TEST-GROUP (DuckDB in a large unit test group; may share a cause with this one, not shown)
- TCK-20261111-KNOWLEDGE-INDEX-BUILD-MEMORY-BOUNDED (same kind of failure; those tests were marked large)
- TCK-20261222-THE-TWO-SLOW-CI-UNIT-JOBS-RUN-IN-PARALLEL-AND-TESTS-DO-NOT-SLEEP-OUT-THE-TICK-BUDGET (the CI job now uses parallel workers)

## Related Docs
- None found yet.

## Related Stored Artifacts
- None. Measurements: host runs q256, q273, q441 and q450.

## Related Code Areas
- `tests/conftest.py` (pytest_runtest_setup, RLIMIT_AS)
- `src/observability/analytics/query.py`, `src/observability/mining/dataset.py` (`duckdb.connect`)
- `.github/workflows/test.yml` (Run: tests/unit/observability)

## Assumptions / Open Questions
- The thread count as the cause is a guess, not measured.
- CI passes no `--resource-budget`, so the 4 GB cap applies there too. How close it runs is not measured. The job was green on #1231.

## Durable state, lifecycle and clocks
None.

## Problem
The medium budget caps the whole test process's address space (`tests/conftest.py:246`). All figures are kB of address space; the cap is 4,194,304.
- Before the first DuckDB test the process holds about 2,034,000; after it about 3,985,000.
- Under the cap its peak reached 4,193,584, which is 720 below it.
- Under the large budget the peak was 4,241,660 after the first DuckDB test and 4,468,916 by the last, so the folder needs more than the cap allows.

Resident memory stayed below 300,000, so this is reserved address space, not RAM.

Second finding, agent-working-planner-u24, 2026-12-24, host run q407 on b2409a876: 65 `tests/tools` files in one process gave 1465 passed, 2 failed, 12 skipped.
Both failures are the `test_duckdb_view.py` tests named in Scope; that file alone passes 15 of 15 on the same head. The address-space cap as the cause is not shown:
the tests drop the tool's error text. The `ATTACH` test got exit code 0 where a refusal (2) is expected.
The log is that of host run q407.

## Approach
Measured first. One malloc arena for the test process (`tests/conftest.py:192`); the cap stays and no `src` file changes.

## Revert Path
Revert the commit; only test files change.

## Implementation Notes
- 2026-12-24: `test_phase9_mining.py` in Scope is now `tests/unit/observability/test_simulation_mining_pipeline.py` (renamed by #1269). Same two tests.
- 2026-12-24: measured in one host run at 4bb166c53 (u24; peaks are VmPeak, kB; cap 4,194,304).
  - Folder, default DuckDB threads (6): fails at the cap 3 of 3. `test_query_service_executes_queries` and `test_pattern_mining_engine` each time, `test_duckdb_anomaly_summary_query` once; `OutOfMemoryException`, failed to allocate a block. Peak about 2.1 M before the first DuckDB test, 4.19 M after it.
  - Folder, DuckDB threads=1: 1433 passed, 1 skipped, 3 of 3. Peak 3.92 to 3.94 M, about 6% under the cap.
  - The two files alone, default: 15 passed 3 of 3, peak up to 3.70 M.
  - DuckDB without src, after the queries (median): default 3.74 M; threads 1/2/4 3.64/3.70/3.70 M; memory_limit 256MB 3.74 M; MALLOC_ARENA_MAX=1 0.64 M; threads=1 with arena 1 0.56 M. At a 657,412 cap the default fails and the last setting passes.
  - Inference: most of the reservation is glibc arenas. MALLOC_ARENA_MAX was not run on the folder; CI's core count was not measured.
- 2026-12-24: the fix is one malloc arena for the test process, set in `tests/conftest.py` with `mallopt` (where `mallopt` is missing, nothing changes). Not thread count (too little margin) and not marking the tests large (hides the cause). It applies to every test folder in the process; only the observability folder was measured locally, and CI's job times against main show the rest.

## Test Summary
Host job q450 at e3498c8ba, observability folder in one process, default budget, three runs (VmPeak, kB; cap 4,194,304):
- 1433 passed, 1 skipped, 0 failed in each; 146.23 / 143.73 / 139.17 s (median 143.73; without the limit 141.57).
- Before the first DuckDB test 1,383,548; after it 1,702,636 to 1,710,832.
- At the end 1,976,400 / 1,979,516 / 2,022,988: 52 to 53% below the cap.
- CI's own peak per worker was not measured.
- CI job times: the change is in no CI run yet. To be compared with main in the CI of the shared PR that carries it.

The two `tests/tools/test_duckdb_view.py` failures (q407):
- Their error text was not captured.
- The cap is the likely cause, from reading the code, not proven: `duckdb_view.main()` returns 0 when the views cannot be built and 1 when a query fails, so "0 instead of 2" fits a failed connect and "1 instead of 0" a failed query. The guard that refuses `ATTACH` is not shown to be broken.
- The arena limit covers `tests/tools` too. Both assertions print the tool's error text on main; if one fails again, that text decides, and it gets its own ticket.

## Files Changed
- `tests/conftest.py`


## Completion Summary
The test process uses one malloc arena. In three runs of the observability folder nothing failed and the peak stayed 52% below the 4 GB cap.
