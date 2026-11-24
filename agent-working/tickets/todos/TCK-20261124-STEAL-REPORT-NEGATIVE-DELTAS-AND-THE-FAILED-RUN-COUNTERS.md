---
status: active
layer: performance
authority: P1
audience: agent
ticket_id: TCK-20261124-STEAL-REPORT-NEGATIVE-DELTAS-AND-THE-FAILED-RUN-COUNTERS
phase: open
date: 2026-11-24
tags: [performance]
---

# TCK-20261124-STEAL-REPORT-NEGATIVE-DELTAS-AND-THE-FAILED-RUN-COUNTERS

## Title
steal_report accepts negative and zero-wall inputs, and a failed run's final steal and swap counters are never recorded

## Status
OPEN

## Tier
hotfix

## Type
repair

## Priority
P3

## Request Summary
Owner direction (#715, newest lead-planner comment, on #1010): #1010 merges as is, and this follow-up carries the points of an external review of #1010 that lead checked against head `bf703c234` and found to hold. Perf track, `tools/perf` only, no `src/`.

## Scope
1. `steal_report` (`tools/perf/quiet_gate.py`, the `per_cpu` line after the unreadable-field return): a negative per-CPU delta or a negative aggregate delta (a counter that went backwards, such as a CPU that was offline or a wrapped or reset counter) is reported as a valid value today. Map it to the unavailable form, with a warning, like the missing-CPU case just above it.
2. The `pct` line divides by `len(cpus) * wall_s` without a guard: treat `wall_s <= 0` as unavailable (same form and a warning). `RunWatch._record` already floors `wall` at 1e-9, so this guards direct callers of `steal_report`.
3. `cmd_record` (`tools/perf/rerun_baselines.py`, the branch that returns on `done.returncode != 0 or not path.exists()`) returns before `watch.finish()`, so a failed run's final steal and swap counters are never recorded. Attempt `finish()` there for diagnostics only: the run stays invalid, writes no candidate, and the return code does not change; a `GateError` or `SwapMovedError` from that diagnostic `finish()` is caught and does not replace the original failure message. This is pre-existing, not from #1010.
4. Tests for each: negative per-CPU delta, negative aggregate delta, `wall_s` of 0 and of a negative value, and a failed measure run that still calls `finish()` and writes no candidate.

## Out of Scope
Detecting CPU-set changes or missing CPUs (already handled and tested). Persisting counters in the baseline lifecycle (later, if ever). Any `src/` change. Any timing run.

## Acceptance Criteria
- [ ] `steal_report` returns the unavailable form with a warning for a negative per-CPU delta, a negative aggregate delta, and `wall_s <= 0`; it never returns a negative `jiffies`, `pct` or `aggregate_jiffies`.
- [ ] A failed or output-less measure run attempts `finish()`; the run is still invalid, no candidate is written, the exit code is unchanged, and a `finish()` error does not mask the original failure.
- [ ] New unit tests for all four cases pass; `tests/unit/perf` passes; `mypy_gate` rc 0.

## Related Tickets
- TCK-20261118-CPU-STEAL-AND-SWAP-COUNTERS-IN-EVERY-TIMING-RECORD (the work being fixed, in #1010)
- TCK-20261116-TIMING-RUNS-SHARE-THEIR-CPUS-WITH-IDLE-SEATS

## Related Docs
- docs/performance/perf_baseline_policy.md (section 2.2)

## Related Stored Artifacts
None.

## Related Code Areas
- tools/perf/quiet_gate.py (`steal_report`)
- tools/perf/rerun_baselines.py (`cmd_record`)
- tests/unit/perf/test_quiet_gate.py

## Assumptions / Open Questions
- The unavailable form is the dict `steal_report` already returns for an unreadable field (all values `None`, a warning). A new warning string per cause is enough.
- Rides the next perf PR (the after-measurement one is fine), per lead.

## Durable state, lifecycle and clocks
N/A: tooling only. No durable state, no `src/` change; the counters are read from `/proc` and live for one run.

## Implementation Notes
Not started. Written against `bf703c234` (the lines cited by lead as :252, :254, :256 and :479-481 sit one or two lines apart in that tree).

## Test Summary

## Files Changed

## Completion Summary
