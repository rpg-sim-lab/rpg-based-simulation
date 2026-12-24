---
status: historical
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261224-THE-PERF-CERT-ARENA-JOB-REACHES-ITS-TIME-CAP-BECAUSE-OF-THE-SCENARIOS
phase: done
date: 2026-12-24
tags: [testing]
---

# TCK-20261224-THE-PERF-CERT-ARENA-JOB-REACHES-ITS-TIME-CAP-BECAUSE-OF-THE-SCENARIOS

## Title
The mechanic scenarios run in parallel in CI, so that the "Perf / cert / arena" job stays well below its time cap

## Status
DONE

## Tier
hotfix

## Type
repair

## Priority
P1

## Route
R1

## Estimate
files 4; src 0; layers 1

## Request Summary
Source: rpg-planner, 2026-12-24 (#1313 was cut by the cap). Status: ready. No src, data or config change (#1093 8015742335).

The job's cap is 10 minutes. It was sized when the job's p95 was 262 s. On 2026-12-24 the finished runs took 381 to 587 s, and a run on the #1314 branch was cancelled at 610 s (run 51587938202: its test step took 523 s, the perf tripwire 45 s). All its tests run one after another in one step, and the mechanic scenarios grow with every behaviour PR. A cancelled job is red, so it stops PRs that have no defect.

## Scope
1. Measure from existing CI junit files how the test step's time divides over `tests/perf`, `tests/certification`, `tests/arena` and `tests/mechanic_scenarios`.
2. Run `tests/mechanic_scenarios` in its own pytest call with `-n auto --dist loadgroup`, as the other jobs do. Perf, certification and arena stay serial, because parallel load changes timings. Both calls must run and report even if the first one fails, and each writes its own junit file.
3. Raise the cap to 15 minutes in the same PR, and renew the sizing comment with the new measurements. The raise covers the runs until the parallel step has been measured on main; TCK-20261224-THE-PERF-CERT-ARENA-JOB-CAP-IS-SET-FROM-THE-PARALLEL-RUNS-ON-MAIN then sets the cap to twice the new p95, at most 15 minutes (decided by testing-planner, 2026-12-24, so that this ticket closes with its PR).
4. The `scenario-lane` job runs the same folder on other PRs: give it the same call if its time also comes near its cap; otherwise say so in the ticket.

## Out of Scope
- Removing or marking scenarios as slow.
- The perf tripwire and what it compares.

## Acceptance Criteria
1. The number of collected tests in the job is the same before and after (state both).
2. CI is green on the PR, with the scenarios run in parallel. A scenario that fails only in parallel is named with its cause; it goes into an xdist group, it is not skipped.
3. The job's time on the PR's own runs is stated, next to the numbers above, and is below half of the cap.
4. The checks that read this job's steps and junit files (`tests/static/test_ci_perf_tripwire_step.py`, `test_ci_step_summary_reporting.py`, `test_ci_narrow_path_filtered_jobs.py`, `test_ci_registry_resync_skip_jobs.py`, `tests/tools/test_delivery_ci_lanes.py`) still hold.

## Related Tickets
- TCK-20261224-THE-PERF-CERT-ARENA-JOB-CAP-IS-SET-FROM-THE-PARALLEL-RUNS-ON-MAIN (open: takes the cap raise back)
- TCK-20261224-SCENARIO-FILES-USE-ONE-SHARED-RUNNER-AND-ONE-GUIDE (done)
- TCK-20261011-PERF-M2-T03B-CI-PAIRED-STEP (done; it set the 10-minute cap)

## Related Docs
- `docs/plans/test_architecture/reference/current_test_system_overview.md` (table of CI jobs)

## Related Stored Artifacts
None.

## Related Code Areas
- `.github/workflows/test.yml`

## Assumptions / Open Questions
- That the scenarios cause the growth is inferred from the number of new scenario files; scope 1 measures it. If perf, certification or arena takes most of the time, stop and tell testing-planner.

## Durable state, lifecycle and clocks
N/A: no src change

## Problem
A growing serial test step reaches the job's time cap and turns PRs red without a defect. The cap is at `.github/workflows/test.yml:996`.

## Approach
Run the scenarios in parallel in their own step, and raise the cap for a short time with a fresh measurement.

## Revert Path
Revert the one commit; the job goes back to one serial step.

## Implementation Notes
- Scope 1: the job uploads no junit file (its report goes to the job summary only), so no stored junit gives the split. Estimate from the log of push run 51581710604: the test step took 376 s for 521 tests; perf, certification and arena come first and are about 140 to 170 of them (parse-only count of test functions outside `slow`), so about the first 90 to 120 s by the log's progress timestamps. The scenarios take most of the time. The exact split is read from the two steps of this PR's runs.
- Scope 2: two pytest steps, the scenario step with `if: always()`; `tools/ci_junit_merge.py` writes the one file the job summary reads.
- Scope 4: `scenario-lane` is left as it is. It sets no `timeout-minutes`, so GitHub's 360-minute default applies and its time is not near a cap.

## Test Summary
CI only; no local test run. PR run 51600137704 (head 91992c0f2 merged into main 1b94509f2), all checks green; no scenario failed in parallel. Same main, push run 51599082076, job 159483599983 (that job succeeded; the run itself was cancelled).

| | before | after |
|---|---|---|
| tests run | 523 (504 passed, 1 skipped, 17 xfailed, 1 xpassed) in 340 s | 147 serial in 102 s + 376 parallel in 192 s = 523 (504, 1, 17, 1) |
| deselected | 65 | 55 serial + 10 in the scenarios |
| collected | 588 | 588 |
| job | | 392 s, under half of the 900 s cap |

pytest-xdist prints no deselected number, so the 10 comes from a parse of the folder: the `slow` tests are `test_guild_join_through_kernel.py` (7, one of them in two parametrized cases), `test_region_lead_is_walked_and_searched_through_kernel.py` (2) and `test_entity_death_authority_boundary.py` (1).

## Files Changed
- `agent-working/tickets/todos/TCK-20261224-THE-PERF-CERT-ARENA-JOB-CAP-IS-SET-FROM-THE-PARALLEL-RUNS-ON-MAIN.md` (filed)
- `.github/workflows/test.yml`
- `tests/static/test_ci_perf_tripwire_step.py`
- `docs/plans/test_architecture/reference/current_test_system_overview.md`

## Completion Summary
The scenarios run in their own parallel step and the cap is 15 minutes, as a temporary raise that the cap-reset ticket takes back.
