---
status: historical
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261115-ENGINE-AND-API-TESTS-LEAVE-THEIR-RUN-DIRECTORIES-BEHIND
phase: done
date: 2026-11-15
tags: []
---

# TCK-20261115-ENGINE-AND-API-TESTS-LEAVE-THEIR-RUN-DIRECTORIES-BEHIND

## Title
Tests in tests/integration/scenarios, tests/unit/engine and tests/api build real kernels under default run ids and leave every run directory in data/runs

## Status
DONE

## Tier
standard

## Type
bug

## Priority
P3

## Route
R1

## Estimate
(files 4; src 0; layers 1)

## Request Summary
Found during the restore-id hotfix's local test pass on 2026-11-15 (TCK-20261115-A-RESTORED-SCENARIO-SHARES-ONE-RUN-DIRECTORY-PER-SPEC; rpg-implementer-ubuntu, worktree rpg-ubuntu-restore at 943a3323b). Filed by rpg-planner-ubuntu at lead-planner's ask.

data/runs was empty before one serial pass of -m "not slow" over those three directories, and held 199 run dirs after it, read at 20:3x. 190 have default ids (run_<n>_<n>_<n>_<hash>). None of them is restored_*: the restore fix's own cleanup works.

Grouped by run_manifest.json scenario_name, read-only, and mapped to the test files that set that name on origin/main:

| scenario_name | dirs | test file |
|---|---|---|
| lodging | 50 | tests/unit/engine/lodging_kernel.py |
| PROD_SMALL | 34 | generic profile name; the producers are not yet narrowed |
| test_scenario | 26 | ScenarioRuntimeService runs on the test spec (tests/integration/scenarios/test_scenario_runtime_service.py and siblings) |
| differentiation-test | 26 | tests/integration/scenarios/test_entity_differentiation.py |
| test | 20 | generic; not yet narrowed |
| cli_default | 12 | tests/api/test_api_key_auth.py |
| proof_digest_test | 5 | tests/unit/engine/test_proof_digest_contract.py |
| digest_test | 5 | tests/unit/engine/test_kernel_digest_via_scheduler.py |
| auth-test | 5 | tests/api/test_api_key_auth.py |
| admission-test | 5 | tests/api/test_admission_control.py |
| PROD_DEFAULT | 4 | generic; not yet narrowed |
| information_seeking_wiring | 2 | tests/integration/scenarios/test_information_seeking_wiring.py |
| hunger-test | 2 | tests/integration/scenarios/test_hunger_satiation.py |
| test-force-full-scan-boot-* | 3 | tests/unit/engine/test_runtime_status.py |

Effects:
- every local run of these suites leaves about 200 dirs in a worktree's data/runs;
- CI runners are ephemeral, so CI isn't affected;
- the leftovers are mixed into the run data that sessions must clean by run id, and a session can't tell them from its own;
- deleting them needs an owner go, which repeats per run.

## Scope
1. Narrow the three generic names (PROD_SMALL, test, PROD_DEFAULT) to their producing tests, by a recording plugin over one serial run or by a read of the kernel-building helpers. Don't guess.
2. Per producer, the smallest fix that keeps the test's meaning:
   - give the kernel its own artifact dir under tmp_path, if the kernel or repo takes a base_dir;
   - or record the run id the kernel actually used (kernel._run_id) and remove exactly that dir after the test, with the opt-in pattern in tests/named_run_dirs.py (#926 and the restore-id hotfix).
   Never clean by glob or time window: a parallel worker's or another session's run must never be touched.
3. A guard test, or a conftest check, that asserts a suite run leaves no new data/runs entry it didn't name.

## Out of Scope
- Deleting the existing leftover dirs. That's the owner's delete list.
- tools/ and the sim measurement tools, which clean their own runs by run id (owner #715 6893767224).

## Acceptance Criteria
1. In one serial -m "not slow" pass over the three directories, no kernel built inside the test process leaves a folder in data/runs; the folders that API server subprocesses leave are listed below.
2. The same under -n 2 --dist loadgroup.
3. No test's assertions change. No sim hash changes, since run ids are names only.

testing-planner changed criteria 1 and 2 on 2026-12-24 after the second run (they read "leaves data/runs exactly as it found it"). First run: 352 folders. After the change: 11, all from API server subprocesses:

| file | folders |
|---|---|
| tests/api/test_ws_protocol.py | 5 |
| tests/api/test_rest_parity.py | 2 |
| tests/api/test_live_entity_inspection.py | 1 |
| tests/api/test_live_health_api.py | 1 |
| tests/api/test_live_observability_status.py | 1 |
| tests/api/test_observability_websocket.py | 1 |

No follow-up ticket (testing-planner's call).

## Related Tickets
TCK-20261115-A-RESTORED-SCENARIO-SHARES-ONE-RUN-DIRECTORY-PER-SPEC; TCK-20261115-WORLD-FARM-RUNS-WORLDS-SIDE-BY-SIDE-WITHOUT-CLASHING (tests/named_run_dirs.py); TCK-20261115-AN-EXPLICIT-RUN-ID-DELETES-AN-EXISTING-RUN-DIRECTORY.

## Related Docs
docs/testing/test_taxonomy.md

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261115-ENGINE-AND-API-TESTS-LEAVE-THEIR-RUN-DIRECTORIES-BEHIND/

## Related Code Areas
tests/unit/engine/lodging_kernel.py; tests/api/test_api_key_auth.py; tests/api/test_admission_control.py; tests/integration/scenarios/; tests/named_run_dirs.py; src/observability/reporting/artifact_repository.py (base_dir)

## Assumptions / Open Questions
Q1: does RunArtifactRepository's base_dir reach Kernel construction in these tests? If so, a tmp_path base_dir is the simplest fix.

## Durable state, lifecycle and clocks
None. Test only.

## Problem
A kernel that draws its own run id left one folder per test in data/runs, mixed with run data that sessions clean by run id.

## Approach
The root conftest sends that output to a pytest temp folder and removes it when the test or module ends. One place, so a new test needs nothing.

## Revert Path
Revert the commit.

## Implementation Notes
Done by agent-working-implementer-u24-2, on loan to testing-planner (#1093 8019519134), 2026-12-24.

The `real_data_runs` marker text in pyproject.toml is one step out of date (it says every other test's output goes to tmp_path; only default-id and mocked-rng kernels do). Left unchanged: the implementing seat's loan excludes that file (#1093 8019519134); testing-implementer can correct it later.

## Test Summary
Runs of 2026-12-24, on the branch before its rebase onto main 20ab251a5:
- serial: 2760 passed, 4 skipped, 30 deselected; 11 folders left.
- -n 2 --dist loadgroup: 2760 passed, 4 skipped; 11 folders left.
Not run on main 20ab251a5, and only these three directories were run: the shared PR's CI covers both.

Correction (2026-12-25): the runs above did not cover `tests/tools`. CI of the shared PR turned 5 tests red in `test_entity_lifecycle_score.py` and `test_simq_long_run_observation.py`: `tools/entity_lifecycle_score.py` built a Kernel on a default run id and then read `data/runs/<run_id>`, which the redirect leaves empty. The tool now passes its own unique run id.

Searched for the same pattern (a Kernel without `run_id`, then a read of a hard-coded `data/runs` path, in `tests`, `tools` and `src`; slow tests included). The redirect moves what goes through the artifact repository, so only a hard-coded path breaks:
- Hit, fixed: `tools/entity_lifecycle_score.py`.
- Hit, fixed in the test: the campaign mode of `tools/calibrate_simq.py` appends each episode's events from `data/runs/<episode_run_id>`, and the episode Kernel (built in `src/engine/scenario_runtime.py`) has a default id. Under the test redirect the files were skipped without a message, and `test_calibrate_simq_campaign_profile_runs_multiple_episodes` (slow) still passed. It now carries `real_data_runs`, asserts that a merged line comes from each episode's run, and removes its folders by exact name. Outside tests nothing changes.
- Hit, fixed in the test (found by CI, missed by the search because the Kernel is built inside a profiling tool): `test_profile_tick_contract.py`'s replay-run test patches the run id and looks for `data/runs/<id>`. It now carries `real_data_runs` and still removes its own two folders. No other slow test with a `data/runs` path was left (searched).
- Ruled out: `tools/personality_audit.py` reads `data/runs`, but no test imports it. `balance_measure.py`, `execution_census.py`, the `perf/profile_*` tools, `_profiling_common.py` and `release/generate_release_proof.py` read no `data/runs` path.
- Ruled out: `src/api/routes/decisions.py` reads `data/runs`; its tests patch those symbols. The Kernel's own recorders and the SimQ wiring get the folder from the artifact repository. The sweeper, mining and lab paths pass explicit run ids. `calibrate_simq.py`'s own runs pass a run id.
- Ruled out: the tests with a `data/runs` literal that build a default-id Kernel do not read that folder (`test_run_artifact_flow.py`) or test the redirect on purpose (`test_kernel_run_output_stays_out_of_data_runs.py`, `test_default_run_id_cannot_collide.py`).

Proof of the correction (host job at daecf3086, 2026-12-25): the five test files that hold the six CI reds and the redirect tests, slow tests included, 63 passed, 0 failed. Control, the campaign test without its marker: failed as intended, no event of the episode's run was merged (the merged lines carried only `unknown_run`). Code-health check on the merge with main 108685e7c (cb195e095): passed; the only new or worse rows are four report-only duplicate-block findings in `src/observability`.

## Files Changed
tests/conftest.py; tests/unit/engine/test_default_run_id_cannot_collide.py; tests/unit/engine/test_kernel_feature_flags_propagation.py; tests/unit/engine/test_kernel_run_output_stays_out_of_data_runs.py; tools/entity_lifecycle_score.py; tests/integration/tools/test_calibrate_simq_campaign_mode.py; tests/unit/perf/test_profile_tick_contract.py

## Completion Summary
Kernels built inside the test process on a default run id no longer write into data/runs. Server subprocesses still do (11 folders per pass, listed above). Scratch of the first run (/mnt/data2/tmp-u24/awi2-rundirs/run1) deleted after its numbers were copied here, as testing-planner allowed.
