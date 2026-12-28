---
status: historical
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261227-A-WORKER-TEST-FAILS-WHEN-THE-TEST-PROCESS-IS-OVER-512-MB
phase: done
date: 2026-12-27
tags: [testing]
---

# TCK-20261227-A-WORKER-TEST-FAILS-WHEN-THE-TEST-PROCESS-IS-OVER-512-MB

## Title
A worker test fails when the test process is over 512 MB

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
files 1; src none; layers 1

## Request Summary
`test_worker_lifecycle_in_process` was the one red of 15,682 unit tests in the full run of #1449 (host job q931, 2026-12-27): "memory 512.7MB exceeds limit 512.0MB", status DEGRADED instead of RUNNING. The worker measures the whole process, so in a long run the test judges the memory of all tests before it. It has been red in long runs before (TCK-20261117-TWO-OBSERVABILITY-TESTS-FAIL-ONLY-AFTER-A-LONG-SAME-PROCESS-RUN).

## Scope
The test starts its worker without a memory limit: it checks start, processing and stop, not memory.

## Out of Scope
The worker's limit and what it measures. No test covers the limit itself, before or after this change.

## Acceptance Criteria
- [x] The test passes whatever the size of the process it runs in.

## Related Tickets
- TCK-20261117-TWO-OBSERVABILITY-TESTS-FAIL-ONLY-AFTER-A-LONG-SAME-PROCESS-RUN
- TCK-20261208-THE-EXTRACTOR-CHARACTERIZATION-AND-AGENT-ORCHESTRATION-TESTS-FAIL-ONLY-IN-A-LONG-SAME-PROCESS-RUN

## Related Docs
None.

## Related Stored Artifacts
None (hotfix).

## Related Code Areas
tests/unit/observability/test_live_anomaly_worker.py; src/observability/anomaly/worker.py

## Assumptions / Open Questions
None.

## Durable state, lifecycle and clocks
None.

## Problem
A test that has nothing to do with memory fails by chance in every long test run: the worker compares the whole process with its limit (`src/observability/anomaly/worker.py:371`).

## Approach
Set `max_memory_mb` to infinity in that test's worker config.

## Revert Path
Revert the commit.

## Implementation Notes
One argument in the test's `LiveWorkerConfig`; no source change.

## Test Summary
Host job q936 at ca024c74f: the worker's test file and the registry completeness test, 23 passed.

## Files Changed
- tests/unit/observability/test_live_anomaly_worker.py

## Completion Summary
The lifecycle test no longer depends on how much memory the test process has used before it.
