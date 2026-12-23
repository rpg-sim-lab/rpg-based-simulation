---
status: active
layer: observability
authority: P1
audience: agent
ticket_id: TCK-20261222-DUCKDB-CRASHES-THE-INTERPRETER-INSIDE-A-LARGE-UNIT-TEST-GROUP
phase: open
date: 2026-12-22
tags: [observability, testing]
---

# TCK-20261222-DUCKDB-CRASHES-THE-INTERPRETER-INSIDE-A-LARGE-UNIT-TEST-GROUP

## Title
DuckDB crashes the Python interpreter when its tests run inside a large unit-test group; the same files pass alone

## Status
OPEN

## Tier
standard

## Type
bug

## Priority
P3

## Route
R1

## Estimate
files 3; src S; layers 1

## Request Summary
Seen twice on the ubuntu host on 2026-12-22, in stage 8a's wide tests (head e5d27ff14, Python 3.13, duckdb 2.0.1 by uv.lock). pytest was running tests/unit/domains and tests/unit/observability as one process:
- Run 1: `Fatal Python error: Segmentation fault` in tests/unit/observability/test_duckdb_query_service.py::test_duckdb_anomaly_summary_query, at src/observability/analytics/query.py:96.
- Run 2, without that file: one test failed, then `Fatal Python error: Aborted` in tests/unit/observability/test_phase9_mining.py::test_pattern_mining_engine, at src/observability/mining/dataset.py:392.
- Alone, both files pass (3 and 12 tests). Without both, the group passes (5983 passed, 1 skipped).
In both traces a second thread was serving in `socketserver.serve_forever`, so an earlier test had left an HTTP server thread running. That is an observation, not a cause.

A crash ends the whole process, so every later test in the group is lost. Seats now leave the two files out of the group and run them on their own. Logs on that host: /data/vboxuser/8a-merged-unit-domains.out, /data/vboxuser/8a-merged-rerun-a-domains.out.

## Scope
1. Reproduce with the smallest group that still crashes; bisect the files that run before it.
2. Find the cause: connection use across threads, connections left open by earlier tests, memory pressure, or a duckdb 2.0.1 fault. Test the leftover server thread as one candidate.
3. Fix it in the code or the fixture; if it is upstream, pin or report it and say so here.

## Out of Scope
- Other tests in the two folders, and the analytics features themselves.

## Acceptance Criteria
- tests/unit/domains and tests/unit/observability pass as one process, three times in a row, with both files included.
- The cause is written down with evidence, or the ticket says what was ruled out.
- If a test leaves a server thread or a connection open, that test closes it.

## Related Tickets
- TCK-20261222-M1-ITEM-8-STAGE-8A-A-JOB-CHANGE-WRITES-THE-OCCUPATION: where it was seen; it does not touch this code.

## Related Docs
- docs/testing/test_taxonomy.md

## Related Stored Artifacts
- none

## Related Code Areas
- src/observability/analytics/query.py, src/observability/mining/dataset.py, src/observability/mining/patterns.py
- tests/unit/observability/test_duckdb_query_service.py, tests/unit/observability/test_phase9_mining.py

## Assumptions / Open Questions
- Not checked: whether CI or the other host crashes too (CI splits the groups differently), and whether live use of the analytics service can crash the same way. The second would raise the priority.

## Durable state, lifecycle and clocks
None.

## Problem
A native crash in two observability tests stops a whole test group and hides every later result.

## Approach
Reduce the group to a small reproduction, then fix the shared resource or the version.

## Revert Path
Revert the commit.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
