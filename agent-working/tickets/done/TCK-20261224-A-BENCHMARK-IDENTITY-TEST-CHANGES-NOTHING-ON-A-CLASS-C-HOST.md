---
status: historical
layer: performance
authority: P1
audience: agent
ticket_id: TCK-20261224-A-BENCHMARK-IDENTITY-TEST-CHANGES-NOTHING-ON-A-CLASS-C-HOST
phase: done
date: 2026-12-24
tags: []
---

# TCK-20261224-A-BENCHMARK-IDENTITY-TEST-CHANGES-NOTHING-ON-A-CLASS-C-HOST

## Title
A benchmark identity test changes nothing on a class C host, so it fails there

## Status
DONE

## Tier
hotfix

## Type
bug

## Priority
P2

## Route
R0

## Estimate
files 1; src 0; layers 1

## Request Summary
`tests/unit/perf/test_benchmark_record.py::test_a_blocking_identity_difference_is_inconclusive_and_names_the_field[runtime-change2-...hardware_class]` builds its record from this host's detected hardware class and "changes" it to `class_c`; on a host detected as `class_c` nothing changes and the case fails. Found while running tests/unit/perf for TCK-20261224-A-LONG-RUN-THAT-RAISES-LEAVES-ITS-DRAIN-WORKERS-RUNNING; rpg-planner-ubuntu asked for the fix in the same PR.

## Scope
- The hardware-class case changes the class to one other than the record's own, on any host. No pinned host class, no skip.
- Check the other cases of the list for the same host dependence.

## Out of Scope
- `compare()` and the record schema.

## Acceptance Criteria
- Every case of the list changes its section on any host (asserted in the test).
- The test passes on this host.

## Related Tickets
- TCK-20261224-A-LONG-RUN-THAT-RAISES-LEAVES-ITS-DRAIN-WORKERS-RUNNING (found there)

## Related Docs
None.

## Related Stored Artifacts
None (hotfix).

## Related Code Areas
- tests/unit/perf/test_benchmark_record.py

## Assumptions / Open Questions
None.

## Durable state, lifecycle and clocks
None: test-only change.

## Problem
`tests/unit/perf/test_benchmark_record.py:253` on main sets `hardware_class` to `class_c`, a value the host itself can have.

## Approach
A case may give a function of the record's section; the hardware-class and CPU-affinity cases pick the first of two values that differs from the record's own. The test asserts that the section really changed.

## Revert Path
Revert the one commit.

## Implementation Notes
- Same host dependence found in the CPU-affinity case (`4-5`: a run pinned to cores 4-5 would change nothing); fixed the same way. The other cases change fixed values (seed, profile hash, contract, entity count, CPU model text, dependency fingerprint, worker count, tier, observer level) to values no host produces.

## Test Summary
- tests/unit/perf/test_benchmark_record.py with the harness test file: 74 passed on this host (detected class C), where the hardware-class case failed before. Each case now asserts that its section changed.

## Files Changed
- tests/unit/perf/test_benchmark_record.py

## Completion Summary
The hardware-class and CPU-affinity cases now change their field to a value other than the record's own, so the test holds on any host, and it asserts that each case changed something.
