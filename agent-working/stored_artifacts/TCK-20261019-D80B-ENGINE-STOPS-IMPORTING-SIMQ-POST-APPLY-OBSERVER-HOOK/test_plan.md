---
status: active
layer: architecture
authority: P1
audience: agent
ticket_id: TCK-20261019-D80B-ENGINE-STOPS-IMPORTING-SIMQ-POST-APPLY-OBSERVER-HOOK
artifact_type: test_plan
date: 2027-01-01
tags: [observability]
---

# Test plan

## New tests
1. `tests/unit/engine/test_run_observer.py`: no observer with OFF; each factory gets the run id and run dir; a None factory result is skipped; envelopes reach two observers in order; one raising observer does not stop the other and is counted; `close` runs once per observer, also when an earlier one raises; a raising factory stops construction and closes those already built.
2. Shutdown order (rpg-planner): with a normal observer, the drain thread has ended and every recorded envelope was delivered before `close` is called. Keep the `Thread` object (`recorder._worker._thread`) from before the shutdown and check that object inside `close`. `worker.is_alive()` proves nothing: `stop()` clears the reference even when the thread still runs. No sleeps.
   Second case: `SimQRunObserver.on_envelope` after `close` does not raise.
3. `tests/codebase/test_kernel_sites_pass_run_observers.py`: reads `src/` and `tools/` with `ast`. Every `Kernel(...)` call, every `ScenarioRuntimeService(...)` call and every `ScenarioCheckpointer.restore(...)` call passes `run_observers`, or is on a list of exceptions with a reason. An exception whose call is gone fails too. Show that it can fail: a planted call without the argument is reported.
4. The API still serves the hub: with the lifespan running, `get_quality_hub()` is not None and is the hub of the kernel's observer.

## Changed tests
`tests/simulation_quality/test_kernel_simq_integration.py`, `test_traceability_path.py`, `test_pillars_table.py` (calls `build_quality_wiring`; a broken `pillars.yaml` now means that the factory returns None, and the intact control stays), `tests/unit/observability/test_event_recorder_quality_fn.py` (keeps its file name), `test_event_recorder_lossless_file.py`, `tests/perf/test_simq_isolation_overhead.py`. Each keeps what it asserts, and the tests in `test_kernel_simq_integration.py` keep their names (the parity ledger cites them). The tests that expect no hub (broker mode, scoring disabled, overhead arm (a)) must pass the standard observers too, or they pass for the wrong reason. The overhead test must pass the observers in both arms, or it compares nothing with nothing.

## Checks before the push
- `pytest` on `tests/unit/engine`, `tests/unit/observability`, `tests/simulation_quality`, `tests/codebase`, `tests/api`, the scenario and campaign tests, `tests/architecture/test_off_mode_imports_no_heavy_observability.py`, all with `-m "not slow"`.
- `tests/tools/test_perf_inventories_committed_in_sync.py`.
- `make lint-imports`, `python3 -m codebase.health check`, `python -m codebase.gates.mypy_gate`.
- Merge origin/main in before the last check.

## Proof: nothing changed (one host slot, agreed first)
Two arms from one main commit: A = that commit, B = the same commit with the PR. One gate world, seed 42, 300 ticks. The same pins as the gate's kernel in both arms; arm B passes the standard observers. The script goes to an `evidence/` branch, not into the PR.

| Comparison | Must hold |
|---|---|
| A against A, ON | score file and report equal. Fields that hold a time or a generated id may be left out; name them before arm B runs |
| A against B, ON | final hash equal; the same number of rows in `simulation_events.jsonl`; score file and report equal; no dropped events |
| A against B, OFF | final hash equal, and equal to the ON hash |
| B, ON | the score file is not empty, or the comparison proves nothing |

If A against A differs in anything else, stop and report: the comparison cannot carry the claim.
