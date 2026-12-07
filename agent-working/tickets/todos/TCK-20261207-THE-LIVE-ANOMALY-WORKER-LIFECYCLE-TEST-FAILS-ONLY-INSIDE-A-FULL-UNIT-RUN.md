---
status: active
layer: observability
authority: P1
audience: agent
ticket_id: TCK-20261207-THE-LIVE-ANOMALY-WORKER-LIFECYCLE-TEST-FAILS-ONLY-INSIDE-A-FULL-UNIT-RUN
phase: open
date: 2026-12-07
tags: []
---

# TCK-20261207-THE-LIVE-ANOMALY-WORKER-LIFECYCLE-TEST-FAILS-ONLY-INSIDE-A-FULL-UNIT-RUN

## Title
The live anomaly worker's lifecycle test reads DEGRADED instead of RUNNING inside a full tests/unit run, and passes when run alone

## Status
OPEN

## Tier
standard

## Type
bug

## Priority
P3

## Request Summary
`tests/unit/observability/test_live_anomaly_worker.py::test_worker_lifecycle_in_process` fails inside full `tests/unit` runs and passes in isolation. Filed by rpg-planner.

Evidence, from lane A's M1 item 4 S1 chains (executed):
- **Fails inside a full tests/unit run:**
  - on da44fcff3 (chain_final);
  - on e80a08881 (chain_final2).
  - Status is 'DEGRADED' where 'RUNNING' is expected, with a worker WARNING about memory.
- **Passes:**
  - alone, 3 of 3 on e80a08881 (about 1.1 s each);
  - on main 27ebb86b8, in a 19-id run.
- It was also listed as a known local red on main in #1070's local runs (af7c7b87a).

No known-red entry or ticket owns it today.

## Scope
1. Find why the worker reports DEGRADED under a long single-process unit run, by reading the worker's health rule and its memory threshold. Possible causes: the process RSS after thousands of tests crosses the worker's memory line, or a timing window.
2. Make the test independent of the process's accumulated state: give it its own threshold or an injected memory reader, and keep the assertion.
3. A test that the lifecycle reads RUNNING regardless of the host's memory use.

## Out of Scope
- The worker's production thresholds, unless the cause shows they are wrong. That would be its own value ask.

## Acceptance Criteria
- The cause is named, with file:line.
- The test passes inside a full `tests/unit` run on two consecutive runs.
- Its assertion is not weakened.

## Related Tickets
- TCK-20261206-SUBJECTS-REMEMBER-THE-PLACES-THEY-PERCEIVE-AS-TYPED-KNOWN-PLACES (where it was seen)

## Related Docs
- docs/observability/

## Related Stored Artifacts
- /mnt/data2/rpg-measure/known-places/chain_final/unit.out and chain_final2/unit.out (the full-run failures)
- chain_final2/anomaly1-3.out (the isolated passes)

## Related Code Areas
- src/observability/ (the live anomaly worker), tests/unit/observability/test_live_anomaly_worker.py

## Assumptions / Open Questions
- "Memory pressure" is inferred from the WARNING text. The cause has not been read.

## Durable state, lifecycle and clocks
The worker's own status lifecycle (RUNNING / DEGRADED) is the subject. No new durable state is expected.

## Problem
A test depends on the test process's accumulated memory or timing, so it fails only in full runs.

## Approach
Read the health rule, then isolate the test from process-wide state without weakening it.

## Revert Path
Revert the commit.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
