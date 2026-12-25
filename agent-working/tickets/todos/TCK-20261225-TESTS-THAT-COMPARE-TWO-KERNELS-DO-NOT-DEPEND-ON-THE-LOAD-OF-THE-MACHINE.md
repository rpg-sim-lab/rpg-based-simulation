---
status: active
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261225-TESTS-THAT-COMPARE-TWO-KERNELS-DO-NOT-DEPEND-ON-THE-LOAD-OF-THE-MACHINE
phase: open
date: 2026-12-25
tags: [testing]
---

# TCK-20261225-TESTS-THAT-COMPARE-TWO-KERNELS-DO-NOT-DEPEND-ON-THE-LOAD-OF-THE-MACHINE

## Title
Tests that compare the end state of two kernels give the same answer on a busy machine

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
files 6; src none; layers 1

## Request Summary
Source: finding of rpg-planner-ubuntu, 2026-12-25, measured by codebase-implementer on ubuntu. Status: ready.

`test_1000_tick_determinism` runs two kernels and compares their state hashes. The governor picks its mode from the wall clock, so on a busy machine one kernel can change its mode and the other not, and the hashes differ. Measured at load 7:

| code | setting | result |
|---|---|---|
| main 67bfd834f | as it is | red; kernel 1 NORMAL to CONSTRAINED at tick 756 and back at 767, kernel 2 no change |
| branch 805020060 | as it is | red; three mode changes in kernel 1, none in kernel 2 |
| branch 805020060 | `audit_mode` on | green, no mode change; both kernels end on 9251eef8, the hash of the undisturbed kernel in both red runs |

## Scope
1. Run that test with `audit_mode` on.
2. Check the other tests that compare the states of two kernel runs. Found by a search for a state hash and a kernel in a file with no audit or pinned setting, not confirmed: `test_seed_stability`, `test_worker_equivalence`, `test_operational_flags`, `test_executor_determinism`, `test_the_cause_record_changes_nothing_through_the_real_kernel`, `test_determinism_suite`, `test_dirty_parity`, `test_kernel_boundaries`, `test_replay_chunks_are_reproducible`, `test_replay_chunks_are_equal_across_hash_seeds`, `test_beds_survive_a_checkpoint_restore`, `test_observability_mode_determinism`, `test_milestone_a_closure`, `test_event_observability_parity`. Write one line per file: weak and changed, or why not.
3. Leave a test alone when the governor is what it tests.

## Out of Scope
- Any change in `src/`, and the governor's use of the clock.
- Retries, longer limits, or a comparison that allows a difference.

## Acceptance Criteria
1. A changed test fails before and passes after, when one of its two kernels is made slow on purpose, so the proof does not need a busy machine.
2. A changed test still goes red for a real difference: a control run with another seed or a planted change of state.
3. The ticket holds the list of point 2 with a reason per file.

## Related Tickets
- TCK-20261006-PERF-GOVERNOR-WALL-CLOCK-INPUTS-DETERMINISTIC-PROXY

## Related Docs
- `docs/engine/deterministic_execution.md`

## Related Stored Artifacts
None

## Related Code Areas
- `tests/integration/kernel/`

## Assumptions / Open Questions
- Until this lands, a red of these tests is a finding only when both kernels had the same mode changes.
- The outputs are on the ubuntu host under /data/vboxuser/tmp/det-item2/out/.

## Durable state, lifecycle and clocks
N/A: no src change

## Problem
A determinism test is red because of the load of the machine, so a real difference can be taken for noise.

## Approach
Take the clock out of the comparison with the setting the engine already has.

## Revert Path
Revert the commit; tests only.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
