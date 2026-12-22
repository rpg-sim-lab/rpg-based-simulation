---
status: active
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261222-THE-TWO-SLOW-CI-UNIT-JOBS-RUN-IN-PARALLEL-AND-TESTS-DO-NOT-SLEEP-OUT-THE-TICK-BUDGET
phase: inprogress
date: 2026-12-22
tags: [testing, delivery, performance]
---

# Plan

## Commit 1: test fixes (serial CI run)
1. `engine/test_replay_chunks_are_reproducible.py`: run id gets `_{os.getpid()}`. No run id is written into a chunk (module docstring), so the byte comparison is unaffected.
2. `engine/access_audit/test_audit_flag_and_equivalence.py`: run id gets `_{os.getpid()}` (workers differ; one worker runs serially).
3. `engine/test_kernel_run_output_stays_out_of_data_runs.py`: replace `_runs() == before` with "`data/runs/<this kernel's run id>` does not exist"; keep the `base_dir` assertion. Limit: a write under data/runs outside the run's own folder is no longer seen.
4. `perf/test_profile_tick_contract.py`: monkeypatch `kernel.new_run_id` to a pid-unique id, assert no `chunk_*.json` under that one folder.
5. Search result, same class: `observability/warehouse/test_phase24_behavior_metric_ingestion.py` shares the fixed folder `tests/warehouse_run_repo_test` between two tests that remove it -> `tmp_path`.
6. `engine/test_canonical_digest_equals_reference.py`: id is `..._{id(self)}`, which two workers could repeat -> add the pid (cheap, not seen failing).
7. `engine/lodging_kernel.py`: `Kernel(..., flags={"no_frame_pacing": True})`. `max_tick_budget_ms` unchanged.
8. `engine/test_scenario_runtime_service.py`: autouse fixture wraps `ScenarioRuntimeService._build_kernel` and sets `kernel._no_frame_pacing = True` on the result. No src change. (The run manifest of these kernels still says paced; no test reads it.)

## Commit 2 (last): `.github/workflows/test.yml`
`-n auto --dist loadgroup` on every head pytest call of both jobs, including the pinned doc-reader call in unit-infra. Job keys and call layout unchanged. Base-checkout calls stay as they are: they are `--collect-only`, and the existing parallel jobs leave theirs without `-n`.

## Runs
- Draft PRs set `run_code_lanes=false`, so the unit jobs would not run. Proposal: open the PR ready for review.
- Commit 1 pushed alone: serial counts. Commit 2: parallel. Then re-run the two jobs 4 more times on that head (AC1). No main merge in between. A red is reported by test id and restarts the count.
- AC3 breaks: local, one test file at a time, on a host-queue job that testing-planner approves. Breaks are not committed.
