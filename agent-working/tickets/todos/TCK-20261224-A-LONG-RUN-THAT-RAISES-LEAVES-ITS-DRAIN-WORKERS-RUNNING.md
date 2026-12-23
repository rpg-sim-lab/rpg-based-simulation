---
status: active
layer: performance
authority: P1
audience: agent
ticket_id: TCK-20261224-A-LONG-RUN-THAT-RAISES-LEAVES-ITS-DRAIN-WORKERS-RUNNING
phase: open
date: 2026-12-24
tags: []
---

# TCK-20261224-A-LONG-RUN-THAT-RAISES-LEAVES-ITS-DRAIN-WORKERS-RUNNING

## Title
A long run that raises leaves its drain workers running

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
files 2; src 1-150; layers 1

## Request Summary
`src/perf/long_run_harness.py` builds a `Kernel` in `execute_run` (line 204) and in `verify_determinism_parity` (lines 401 and 408) and calls `kernel.shutdown()` only on the normal path (lines 273, 404, 411), with no `finally`. When a run raises (a test time limit, a failed invariant), the kernel's `QueueDrainWorker` threads keep running.

Measured 2026-12-24 on the ubuntu host (/data/vboxuser/item-census/resume/followups/certification_old.threads.tsv): the three tests of tests/certification/test_cert_long_run_stability.py hit the 600 s resource limit and left 2 drain threads each (0 -> 2 -> 4 -> 6). The session sentinel of TCK-20260610-THREAD-LEAK-CONFTEST then failed at the teardown of an unrelated test (tests/unit/worldbuilding/test_every_compiled_body_has_a_declared_diet.py), which run alone passes with 0 threads. The same happens with the conftest before TCK-20261223-TESTS-RUN-THE-ENGINE-WITH-HARDCODED-ITEM-PRICES-INSTEAD-OF-THE-CONTENT-PRICES.

## Scope
1. Every kernel the harness builds is shut down whether its run returns or raises.
2. A test: after a harness run that raises, no `QueueDrainWorker` thread is left.

## Out of Scope
- The 600 s time of the certification tests on a loaded host.
- The sentinel itself.

## Acceptance Criteria
- A harness run that raises leaves no drain worker running (new test).
- The certification tests are unchanged in what they assert.

## Related Tickets
- TCK-20260610-THREAD-LEAK-CONFTEST (done; the sentinel that reports it)
- TCK-20261223-TESTS-RUN-THE-ENGINE-WITH-HARDCODED-ITEM-PRICES-INSTEAD-OF-THE-CONTENT-PRICES (found there)

## Related Docs
- docs/architecture/observability_hot_path_safety_contract.md section 6 (worker lifecycle)

## Related Stored Artifacts

## Related Code Areas
- src/perf/long_run_harness.py
- tests/certification/test_cert_long_run_stability.py

## Assumptions / Open Questions
- Whether a raised run should still compute a final hash: not needed for the fix; shut down and re-raise.

## Durable state, lifecycle and clocks
No durable state. Thread lifecycle only.

## Problem
A long run that raises leaves its drain threads running, and the leak is reported against whichever test runs last.

## Approach
Shut each kernel down in a `finally`, and add the test.

## Revert Path
Revert the one commit.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
