---
status: historical
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261225-TESTS-THAT-COMPARE-TWO-KERNELS-DO-NOT-DEPEND-ON-THE-LOAD-OF-THE-MACHINE
phase: done
date: 2026-12-25
tags: [testing]
---

# TCK-20261225-TESTS-THAT-COMPARE-TWO-KERNELS-DO-NOT-DEPEND-ON-THE-LOAD-OF-THE-MACHINE

## Title
Tests that compare the end state of two kernels give the same answer on a busy machine

## Status
DONE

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

Two paths let a slow kernel diverge (read in the code):
- M1: the governor mode comes from the previous tick's measured milliseconds (`src/engine/signal_source.py`; clamped to half the budget up to tick 5).
- M2: `PhaseBudgetGovernor` (`src/engine/phase_governor.py`) reads the previous tick's `locomotion` milliseconds against absolute 10 and 15 ms limits (also 0.3 and 0.5 of the budget), from the second tick, in NORMAL too, so scan policy and movement budget can change with no mode change.

`audit_mode` zeroes the signals both read.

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
- `agent-working/stored_artifacts/TCK-20261225-TESTS-THAT-COMPARE-TWO-KERNELS-DO-NOT-DEPEND-ON-THE-LOAD-OF-THE-MACHINE/` (investigation, plan, test_plan; written at close)

## Related Code Areas
- `tests/integration/kernel/`, `tests/unit/kernel/`, `tests/perf/`, `tests/helpers/`
- `src/engine/signal_source.py`, `src/engine/phase_governor.py`, `src/engine/kernel.py` (read only)

## Assumptions / Open Questions
- Until this lands, the same mode changes in both kernels do not make a red a finding: M2 changes the budgets with no mode change. A red of an unaudited, unpinned comparison is a finding only if it also shows on a run where neither path can act.
- The outputs are on the ubuntu host under /data/vboxuser/tmp/det-item2/out/.

## Durable state, lifecycle and clocks
N/A: no src change

## Problem
A determinism test is red because of the load of the machine (`src/engine/signal_source.py:60` feeds the governor the previous tick's measured time), so a real difference can be taken for noise.

## Approach
Take the clock out of the comparison with the setting the engine already has.

## Revert Path
Revert the commit; tests only.

## Implementation Notes
Changed tests pass `audit_mode` to both kernels, run the second one under `tests/helpers/slow_clock.py` (step of twice the tick budget), and add a control: one more hp on an entity (`tests/helpers/planted_change.py`) turns the hash comparison red. `audit_mode` does not change the executor choice (`Kernel.__init__` chooses by `max_worker_count`), so the worker test also asserts a packet ran on a pool thread.

Changed:
- `test_long_run_determinism`: unaudited, 1000 ticks, both paths open.
- `test_worker_equivalence::test_authoritative_equivalence`: unaudited, 10 ticks, both paths open.
- `test_determinism_suite::test_reproducibility`: unaudited, 10 ticks, both paths open; the last of the 10 runs is slowed.
- `test_dirty_parity`: unaudited, 100 ticks, both paths open.
- `tests/helpers/replay_diff.py`: same profile and ticks as `test_reproducibility`.

Not changed:
- `test_determinism_suite::test_local_vs_concurrent_equivalence`: 5 ticks, clamp; no move target (brain cadence 10 never due for ids 1, 2; not adjacent), so no locomotion.
- `test_worker_equivalence::test_zero_worker_fallback_equivalence`: 1 tick, no previous measurement.
- `test_seed_stability`: 5 ticks, clamp; no locomotion (same reason as above); the other two tests run 1 tick.
- `test_executor_determinism`: 1 tick in both tests, no previous measurement.
- `tests/certification/test_event_observability_parity`: 5 ticks, clamp; one entity, no hostile, brain never due, so no locomotion.
- `test_operational_flags`: `_run_with_flags` (3 ticks, was unpinned) is now in audit_mode with the compared runs slowed; the governor is not what it tests, and a planted-hp run is the control. The other comparison in the file is 1 tick with no history (compute 0, no phase costs), left unchanged.
- `test_the_cause_record_changes_nothing_through_the_real_kernel`: `build_kernel` is pinned and audited.
- `test_replay_chunks_are_reproducible`: `build_kernel`, pinned and audited.
- `test_replay_chunks_are_equal_across_hash_seeds`: `build_kernel`, pinned and audited.
- `test_observability_mode_determinism`: `build_kernel`, pinned and audited.
- `test_beds_survive_a_checkpoint_restore`: hashes compared before the restored kernel ticks; no two-run comparison.
- `test_kernel_boundaries`: one kernel.
- `test_milestone_a_closure`: one kernel, no hash comparison.

## Test Summary
At e20bdce09, host job q616 (serial, 2G, real kernel). Before = the same tests with the `audit_mode` literals removed (src equals main): 2 failed, 26 passed. After = the head: 40 passed.

- Red before, green after: `test_1000_tick_determinism` (the two long-run hashes differ) and `test_dirty_set_vs_full_scan_parity` (entity 1 position mismatch, (20.0, 20.0) against (10.0, 11.0)).
- Not shown weak, setting changed as a precaution: `test_authoritative_equivalence` (worker equivalence), `test_reproducibility`, the slow replay in `test_replay_diff`, the flag tests in `test_operational_flags`. They passed before the change with the same slow clock.
- Each changed test has a control with a planted or real state difference that turns the comparison red.

The before run does not include `test_scenario_runner_arms_and_pinning.py` (the after run does). The planner (testing-planner) read the diff and approved closing. Outputs: `/mnt/data2/rpg-measure/testing-branch-scope/two_kernels_v2_e20bdce09584085a7b0072ce30712d0a9c1e8c51/`.

## Files Changed

- `tests/unit/core/test_operational_flags.py`
- `test_dirty_parity` also: each kernel now gets its own initial state, built twice from equal seeds; with the shared object the full-scan flag reached the optimized kernel's first tick.
- `tests/helpers/slow_clock.py`, `tests/helpers/planted_change.py` (new)
- `tests/helpers/replay_diff.py`, `tests/unit/tools/test_replay_diff.py`
- `tests/integration/kernel/test_long_run_determinism.py`, `tests/integration/kernel/test_determinism_suite.py`
- `tests/unit/kernel/test_worker_equivalence.py`, `tests/perf/test_dirty_parity.py`
- `tests/unit/tools/test_scenario_runner_arms_and_pinning.py` (imports the moved helper)

## Completion Summary
Closed. The comparisons of two kernels where the clock can act run in `audit_mode`, each with a control that turns it red; the other files are listed with a reason in Implementation Notes. Tests and test helpers only; no `src/` change. Only two tests were shown red before the change. No doc was found to have become wrong (`tools/gate_checks/docs_search.py`; the three perf inventory `--check` runs match).
