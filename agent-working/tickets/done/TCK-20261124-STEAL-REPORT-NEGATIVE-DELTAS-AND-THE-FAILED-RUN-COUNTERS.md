---
status: historical
layer: performance
authority: P1
audience: agent
ticket_id: TCK-20261124-STEAL-REPORT-NEGATIVE-DELTAS-AND-THE-FAILED-RUN-COUNTERS
phase: done
date: 2026-11-24
tags: [performance]
---

# TCK-20261124-STEAL-REPORT-NEGATIVE-DELTAS-AND-THE-FAILED-RUN-COUNTERS

## Title
steal_report accepts negative and zero-wall inputs, and a failed run's final steal and swap counters are never recorded

## Status
DONE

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
- [x] `steal_report` returns the unavailable form with a warning for a negative per-CPU delta, a negative aggregate delta, and `wall_s <= 0`; it never returns a negative `jiffies`, `pct` or `aggregate_jiffies`.
- [x] A failed or output-less measure run attempts `finish()`; the run is still invalid, no candidate is written, the exit code is unchanged, and a `finish()` error does not mask the original failure.
- [x] New unit tests for all four cases pass; `tests/unit/perf` passes; `mypy_gate` rc 0.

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
Done 2026-11-29, hand-orchestrated by perf-planner (the perf-implementer seat is closed). `steal_report` builds its unavailable form through `_steal_unavailable`, with one warning per cause. `cmd_record` calls `_report_failed_run_counters`, which closes the watch, catches `GateError` (`SwapMovedError` is a subclass) and prints `watch.fields` to stderr. `perf_baseline_policy.md` section 2.2 states both behaviours. The docs search also named the invalidation ledger, the identity schema, the clause inventory, tick_cost_growth.md and parity_ledger/infrastructure.yaml by file path only; none describes the changed behaviour, so none was edited.

## Test Summary
`pytest tests/unit/perf`: 450 passed (includes 4 unavailable-report cases and 6 failed-run cases). `codebase.gates.mypy_gate` rc 0. `codebase.health check`: OK; its new and worse rows are all report-only duplicate blocks under `src/`.

## Files Changed
`tools/perf/quiet_gate.py`, `tools/perf/rerun_baselines.py`, `tests/unit/perf/test_quiet_gate.py`, `docs/performance/perf_baseline_policy.md`.

## Completion Summary
A steal report with a counter that went backwards or a non-positive wall time is now unavailable with a warning, and a failed measure run prints its steal and swap counters. No exit code, candidate or `src/` behaviour changed; no timing run.
