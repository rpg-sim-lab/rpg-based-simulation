---
status: active
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261222-THE-DUCKDB-TESTS-FAIL-ON-AND-OFF-AT-THE-4-GB-ADDRESS-SPACE-CAP
phase: open
date: 2026-12-22
tags: []
---

# TCK-20261222-THE-DUCKDB-TESTS-FAIL-ON-AND-OFF-AT-THE-4-GB-ADDRESS-SPACE-CAP

## Title
The DuckDB tests fail on and off at the 4 GB address-space cap

## Status
OPEN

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
Source: finding from agent-working-planner-u24, 2026-12-22 (host runs q256 and q273). Status: open, not dispatched; #1093 7609112756 holds todo pickups until M1 closes.

Four tests in `tests/unit/observability` fail on some runs of unchanged code (base c061c8591: 3 failed in q256, 2 in q273) when the whole folder runs in one process. With `--resource-budget large` 1432 passed.

## Scope
- Find what one in-memory DuckDB connection reserves (about 1.95 GB of address space) and whether its thread count sets that.
- Make the four tests pass reliably, by the smallest change the measurement supports:
  `test_duckdb_query_service.py::{test_duckdb_worst_runs_query,test_duckdb_anomaly_summary_query}` and
  `test_phase9_mining.py::{test_query_service_executes_queries,test_pattern_mining_engine}`.

## Out of Scope
- Raising the medium cap for every test.
- Changing how `src/observability` opens DuckDB. If the measurement points there, ask rpg-planner first.

## Acceptance Criteria
1. The ticket records address space before and after the first DuckDB connection, at the default thread count and at one thread.
2. The whole folder in one process passes 5 times in a row under the default budget, with the four tests run and not skipped.
3. The peak address space in those runs is recorded, with its distance from the cap that applies to each of the four tests.
4. The CI job's own peak per worker is recorded, or the ticket says it was not measured.

## Related Tickets
- TCK-20261222-DUCKDB-CRASHES-THE-INTERPRETER-INSIDE-A-LARGE-UNIT-TEST-GROUP (DuckDB in a large unit test group; may share a cause with this one, not shown)
- TCK-20261111-KNOWLEDGE-INDEX-BUILD-MEMORY-BOUNDED (same kind of failure; those tests were marked large)
- TCK-20261222-THE-TWO-SLOW-CI-UNIT-JOBS-RUN-IN-PARALLEL-AND-TESTS-DO-NOT-SLEEP-OUT-THE-TICK-BUDGET (the CI job now uses parallel workers)

## Related Docs
- None found yet.

## Related Stored Artifacts
- None. Measurements: `/mnt/data2/tmp-u24/awr/lazyc/vmsize1/*.vm`, `/mnt/data2/rpg-measure/lib/host_runs/q273/console.log`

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
All figures are kB of address space; the cap is 4,194,304.
- Before the first DuckDB test the process holds about 2,034,000; after it about 3,985,000.
- Under the cap its peak reached 4,193,584, which is 720 below it.
- Under the large budget the peak was 4,241,660 after the first DuckDB test and 4,468,916 by the last, so the folder needs more than the cap allows.

Resident memory stayed below 300,000, so this is reserved address space, not RAM.

## Approach
Measure first. Likely fix: mark the four tests `resource_budget_large`, as was done for the knowledge-index build tests. The marker also raises their time limit from 60 s to 600 s.

## Revert Path
Revert the commit; only test files are expected to change.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
