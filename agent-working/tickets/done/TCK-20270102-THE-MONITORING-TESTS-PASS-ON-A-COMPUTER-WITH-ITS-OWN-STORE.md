---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20270102-THE-MONITORING-TESTS-PASS-ON-A-COMPUTER-WITH-ITS-OWN-STORE
phase: done
date: 2027-01-02
tags: [ai, process-improvement]
---

# TCK-20270102-THE-MONITORING-TESTS-PASS-ON-A-COMPUTER-WITH-ITS-OWN-STORE

## Title
The monitoring tests also pass on a computer that keeps its own monitoring rows

## Status
DONE

## Tier
hotfix

## Type
bug

## Priority
P3

## Route
R1

## Estimate
files 4; src 0; layers 1

## Request Summary
Reported by the ubuntu lead at 15252e3c7: five tests fail on a seat's computer while CI is green.

## Scope
1. `capture_lines` in `tools/agent-monitoring/manifest.py` reads the rows that exist only in the host store.
2. The test that builds the manifest twice uses the frozen copy that its neighbour already uses.
3. The pilot isolation tests, which share probe files, run in one process.

## Out of Scope
How rows are written, exported or folded.

## Acceptance Criteria
- `capture_lines` returns the rows of git shards and of the host store; a test fails without the repair.
- The reported tests pass on u24, which has a host store.

## Related Tickets
- TCK-20261222-MONITORING-STORE-SWITCH-AND-WEEK-FOLD
- TCK-20260919-AGENT-MONITORING-MANIFEST-REPRODUCIBILITY-CI-FAILURE

## Related Docs
- docs/agent-monitoring/README.md

## Related Stored Artifacts
none (hotfix)

## Related Code Areas
tools/agent-monitoring/

## Assumptions / Open Questions
none

## Durable state, lifecycle and clocks
none

## Problem
Since the host store was switched on, a reader can get store rows in place of a file. `capture_lines` passed them to `open()`, which takes only a path, so it failed on every computer with a store. CI has no store.

## Approach
Call the object's own `open`, as the other readers do. The store object already offers it.

## Revert Path
Revert the commit.

## Implementation Notes
Found on the way: another test built the manifest of the live data twice and failed when a session's hooks wrote a row in between.

## Test Summary
- New test in `test_monitoring_store_only.py`: fails without the repair with the reported error, passes with it.
- Host u24, which has a store: 40 passed in the three monitoring test files; the two reported files 8 passed (host job q1677, 33e4c083a8).

## Files Changed
tools/agent-monitoring/manifest.py, tests/tools/test_monitoring_store_only.py, tests/tools/test_agent_monitoring_manifest.py, tests/agent_replay/test_pilot_isolation.py

## Completion Summary
The line capture reads host store rows like shard rows, so the reported tests pass on a computer with its own store. Two tests that depended on nobody else writing are steady now.
