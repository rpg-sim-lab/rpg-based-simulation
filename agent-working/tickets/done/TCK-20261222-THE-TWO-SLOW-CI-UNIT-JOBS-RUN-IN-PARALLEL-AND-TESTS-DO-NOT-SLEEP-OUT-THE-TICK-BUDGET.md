---
status: historical
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261222-THE-TWO-SLOW-CI-UNIT-JOBS-RUN-IN-PARALLEL-AND-TESTS-DO-NOT-SLEEP-OUT-THE-TICK-BUDGET
phase: done
date: 2026-12-22
tags: [testing, delivery, performance]
---

# TCK-20261222-THE-TWO-SLOW-CI-UNIT-JOBS-RUN-IN-PARALLEL-AND-TESTS-DO-NOT-SLEEP-OUT-THE-TICK-BUDGET

## Title
The two slow CI unit jobs run in parallel, and unit tests do not sleep out the tick budget

## Status
DONE

## Tier
standard

## Type
chore

## Priority
P2

## Route
R1

## Estimate
files 14; src none; layers 1

## Request Summary
Source: owner decision #1093 7946559057 (2026-12-22), options A and B of the CI unit-job time report. Status: approved and dispatched to testing-implementer-2. It is an exception to #1093 7609112756 for this item only.
"Unit · core / world" and "Unit · infra / observability" run their tests one at a time. Measured on a probe (3 runs each, median job time): core 643 -> 346 s and infra 431 -> 319 s with `-n auto`.

## Scope
1. Fix the unit tests that collide under `data/runs` when run in parallel:
   - `tests/unit/engine/test_replay_chunks_are_reproducible.py`: a fixed run id that several tests delete and rewrite. Use an id unique per test and worker. If the id is part of the compared bytes, keep it equal inside one comparison.
   - `tests/unit/engine/access_audit/test_audit_flag_and_equivalence.py`: two tests share the `crowded_frontier` seed 42 "off" id.
   - `tests/unit/engine/test_kernel_run_output_stays_out_of_data_runs.py`: it compares all of `data/runs` before and after. It must still fail if this kernel writes into the real `data/runs`.
   - `tests/unit/perf/test_profile_tick_contract.py` (latent, not seen failing): the same before/after comparison.
   - Search both jobs' paths for other fixed run ids whose folder a second test uses or removes, and fix or list each one.
2. Add `-n auto --dist loadgroup` to the head pytest calls of both jobs in `.github/workflows/test.yml`. Keep the job keys and the call layout. Decide for the base-checkout calls from how the existing parallel jobs do it, and say which way in the ticket.
3. Stop frame sleep in tests that do not assert pacing: `tests/unit/engine/lodging_kernel.py` (7 files use it) and `tests/unit/engine/test_scenario_runtime_service.py`. Use the existing `no_frame_pacing` flag. `ScenarioRuntimeService` builds its own Kernel in src (`scenario_runtime.py:424`), so set the flag from the test side. Do not lower `max_tick_budget_ms` to do it.

## Out of Scope
- Any `src/` change. If step 3 cannot be done without one, stop and ask testing-planner.
- Fewer seeds or repeats, shared scans, moving tests to Integration, splitting jobs (options C to F, not approved).
- Weakened or removed assertions, skips, and new serial-only steps.

## Acceptance Criteria
- AC1: five green parallel runs of each job on the same final head SHA (re-run the jobs, no new push). A red run is reported with its test id and restarts the count after the fix; it is never re-run away.
- AC2: pass and skip counts of every parallel run equal those of a serial CI run of the same tests. Push steps 1 and 3 first (serial run), then the `test.yml` change as the last commit; main may not be merged in between.
- AC3: for each changed `data/runs` test, a deliberate break shows it still catches what it guards (replay bytes differ; the audit changes the hash; a kernel writes into the real `data/runs`).
- AC4: no test that asserts pacing or timing loses it; list the assertions checked. The lodging and scenario tests' own assertions are unchanged.
- AC5: the tests that read `test.yml` pass, among them `tests/tools/test_ci_workflow_test_coverage.py`, the `tools/delivery/ci_lanes.py` test and `tests/architecture/test_ci_no_code_doc_reader_pins.py`.
- AC6: the PR body gives both jobs' time before and after, from these runs.

## Related Tickets
- TCK-20261019-CI-PR-WAIT-XDIST-IN-EXISTING-JOBS (done; the same change for three other jobs)
- TCK-20261020-UNIT-TESTS-SHARE-DATA-RUNS-DIRS-UNDER-XDIST (done; same bug class, other files)
- TCK-20261026-CI-DROP-THE-THREE-SERIAL-XDIST-STEPS (done)

## Related Docs
- docs/testing/test_taxonomy.md
- docs/guides/delivery_process.md

## Related Stored Artifacts
- none (the report is a main-checkout handover file: `.claude/handover/testing-implementer-2.ci-unit-job-times.md`)

## Related Code Areas
- .github/workflows/test.yml
- tests/unit/engine/
- tests/unit/perf/test_profile_tick_contract.py

## Assumptions / Open Questions
- Three probe runs cannot show every race, hence five runs in AC1.

## Durable state, lifecycle and clocks
None. No simulation state or behaviour changes.

## Problem
Both jobs run serially and are the longest in the pipeline (510-575 s for the longest on the last four green main runs; Integration 382-417 s). Job definitions: .github/workflows/test.yml:1.

## Approach
Isolate the colliding tests, turn off frame pacing where no test asserts it, then switch both jobs to xdist.

## Revert Path
Revert the `test.yml` commit to go back to serial; the test fixes are safe to keep.

## Implementation Notes
- Serial run 51033115771 (workflow_dispatch, 920ff2d6e, green): core 4846 passed / 3 skipped; infra 5380 passed / 2 skipped (17 calls).
- `-n auto --dist loadgroup` is on all 19 head pytest calls of the two jobs (1 core, 18 infra including the pinned doc-reader call).
- Base-checkout calls stay without `-n`: they are `--collect-only`, and the other parallel jobs leave theirs the same way.
- The kernel-output test runs in a private cwd with every `data/` entry except `runs` linked in (the kernel loads `data/content` from the cwd).
- `lodging_kernel` has 16 importing files, not 7: 14 in `unit/engine`, one in `unit/strategic`, one in `unit/tactical` (both run in unit-gameplay). The scenario-test kernels' manifests still say paced.

## Test Summary
- AC1/AC2: five parallel runs of each job on 3d59f3f22 (run 51036004744, the first run and four re-runs), all green, all with the serial counts (core 4846/3 skipped, infra 5380/2).
- AC6 job seconds. Serial (run 51033115771, one sample): core 661, infra 579. Parallel attempts 1-5: core 379, 255, 246, 299, 285 (median 285); infra 245, 370, 359, 364, 355 (median 359).
- AC5: Tools a-e, Tools f-z and Architecture / docs / static were green on both runs.
- Pinned doc-reader call (draft PR #1227, run 51051940713 on 510baf8ad, two attempts): green, per call 3 / 1661+1 skipped / 122 passed, equal to serial draft runs 50976544894 and 50971865882.
- AC3 (host job q260, two archives of 920ff2d6e, one with four deliberate breaks): without the breaks 46 passed; with them 15 failed, 31 passed. Every break fails on the guarded assertion.

| Break (only in the broken tree) | Guarding test | Failing assertion |
|---|---|---|
| `replay_form` returns the update unchanged | `test_replay_chunks_are_reproducible.py`, byte-equality tests (lines 138, 150, 155, 196) | `assert ['chunk_0000.json'] == []` (the chunks of two runs differ) |
| the audit hook returns a changed update | `test_audit_on_and_off_give_the_same_hash_and_event_count`, both worlds (line 68) | `on_hash == off_hash` |
| the kernel writes `data/runs/stray_write` | `test_a_kernel_on_a_mocked_rng_writes_no_run_folder_into_the_real_data_runs` (line 35) | `assert not (tmp_path / "data" / "runs").exists()` |
| the profile tool writes a chunk into the run folder | `test_a_tiny_replay_run_records_...` (line 137) | `assert not list(own_runs[0].glob("chunk_*.json"))` |

- AC4: the 16 `lodging_kernel` importers and `test_scenario_runtime_service.py` hold no timing or pacing assertion (grep for clock, elapsed, duration, budget and pacing names). Their assertions are unchanged; tests that set or read frame pacing elsewhere are untouched.

## Files Changed
- .github/workflows/test.yml
- tests/unit/engine/test_replay_chunks_are_reproducible.py
- tests/unit/engine/access_audit/test_audit_flag_and_equivalence.py
- tests/unit/engine/test_canonical_digest_equals_reference.py
- tests/unit/engine/test_kernel_run_output_stays_out_of_data_runs.py
- tests/unit/engine/lodging_kernel.py
- tests/unit/engine/test_scenario_runtime_service.py
- tests/unit/perf/test_profile_tick_contract.py
- tests/unit/observability/warehouse/test_phase24_behavior_metric_ingestion.py

## Completion Summary
Both unit jobs run their tests with xdist, the tests that shared a run folder no longer do, and the lodging and scenario tests no longer sleep out the tick budget. Median job time in five runs: core 285 s (serial sample 661 s), infra 359 s (serial sample 579 s); infra varied between 245 and 370 s. No src change.
