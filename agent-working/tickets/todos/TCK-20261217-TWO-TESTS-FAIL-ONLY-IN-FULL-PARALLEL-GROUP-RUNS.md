---
status: active
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261217-TWO-TESTS-FAIL-ONLY-IN-FULL-PARALLEL-GROUP-RUNS
phase: open
date: 2026-12-17
tags: []
---

# TCK-20261217-TWO-TESTS-FAIL-ONLY-IN-FULL-PARALLEL-GROUP-RUNS

## Title
Two tests fail only in full parallel group runs and pass alone

## Status
OPEN

## Tier
standard

## Type
bug

## Priority
P2

## Route
R1

## Estimate
files 3; src 0-30; layers 1

## Request Summary
Behaviour-PR kits keep listing two reds that fail only in a full `-n 2` group run and pass when rerun alone, on head and base
alike. Each time, a planner has to rule them pre-existing by hand. Filed by rpg-planner 2026-12-17 from lane B's q75 report.
1. `tests/integration/observability/test_gate_validity_checks_fire_through_the_real_kernel.py::test_v5_fires_for_an_alive_entity_that_acts_outside_the_world_extent`
   fails with `assert 0 > 0` (line 178). It failed in q72's group run on 6cec8cf6e and in q75's group run on fe6ed0b79. It passed in
   q69's and older group runs. It passes alone on every tree.
2. `tests/unit/engine/test_kernel_run_output_stays_out_of_data_runs.py::test_a_kernel_on_a_mocked_rng_writes_no_run_folder_into_the_real_data_runs`
   finds one extra run folder. It failed in q75's group run and in older full group runs on other trees (places-s3 s9_v3,
   held-pursuit final_v6). It passed in q72's group run. It passes alone. Inferred, not shown: a parallel test writes into the
   real `data/runs` while this test counts it.

## Scope
1. Find what each test shares with a parallel worker (global state, the real data/runs folder, the RNG, module caches) and make
   the test isolated. For example, count only run folders created by this test's own kernel, or use a tmp run root.
2. Reproduce first: a group run that fails, then the same group with the fix passing at least 3 times.

## Out of Scope
- Any change to the V5 gate check or to the kernel's run-output behaviour, unless the cause is shown to be there. If it is, stop
  and ask rpg-planner.

## Acceptance Criteria
- Both tests pass in 3 consecutive full `-n 2` group runs of their domain on one tree.
- The cause of each failure is named in the ticket, shown and not inferred.

## Related Tickets
- TCK-20261116-A-TEST-KERNEL-DOES-NOT-DEGRADE-BECAUSE-AN-EARLIER-TEST-USED-MEMORY (an earlier test-order dependence).
- TCK-20261019-RPG-GATE-EVERY-VALIDITY-ROW-HAS-A-KERNEL-POSITIVE (origin of the V5 positive).

## Related Docs
- docs/testing/test_taxonomy.md

## Related Stored Artifacts
- q72 and q75 group-run outputs under `/mnt/data2/rpg-measure/held-end/`.

## Related Code Areas
- The two test files above; their fixtures and conftest.

## Assumptions / Open Questions
- Is the V5 failure order-dependent (an earlier test leaves state behind) or a race? Not known.

## Durable state, lifecycle and clocks
None.

## Problem
Two tests fail only in full parallel group runs, so every behaviour-PR kit needs a hand ruling on them.

## Approach
Reproduce in a group run, find the shared state, and isolate each test.

## Revert Path
Revert the test-only commits.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
