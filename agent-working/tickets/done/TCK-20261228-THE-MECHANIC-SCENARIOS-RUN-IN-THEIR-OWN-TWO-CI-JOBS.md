---
status: historical
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261228-THE-MECHANIC-SCENARIOS-RUN-IN-THEIR-OWN-TWO-CI-JOBS
phase: done
date: 2026-12-28
tags: [testing]
---

# TCK-20261228-THE-MECHANIC-SCENARIOS-RUN-IN-THEIR-OWN-TWO-CI-JOBS

## Title
The mechanic scenarios run in their own two CI jobs

## Status
DONE

## Tier
standard

## Type
repair

## Priority
P1

## Route
R1

## Estimate
files 9; src 0; layers 1

## Request Summary
Source: finding of lead-planner-u24, 2026-12-28: the job "Perf / cert / arena" reaches its 15-minute limit on PR #1474 and on main, with no failed test. Status: built now, it holds up merges.

## Scope
1. The mechanic scenarios leave the job `perf-cert-arena`. The existing job `scenario-lane` is their only home, in two parallel halves.
2. The routing gets simpler: the scenarios run when the scenario classifier says so, whether the perf job runs or not.
3. The tools and tests that knew "covered by perf-cert-arena" follow.
4. `scenario-lane` gets a time limit; it had none.

## Out of Scope
- The limit of `perf-cert-arena`: it stays at 15 minutes until TCK-20261224-THE-PERF-CERT-ARENA-JOB-CAP-IS-SET-FROM-THE-PARALLEL-RUNS-ON-MAIN lowers it.
- Any change to a scenario or to what counts as slow.

## Acceptance Criteria
1. Every scenario test file runs in exactly one half, also a file added later.
2. The scenarios run for the same changed paths as before.
3. On the PR each half and `perf-cert-arena` end well under their limits; the times are stated.
4. No time limit is raised.
5. The close check and the lane forecast report the scenario job by its own result.

## Related Tickets
- TCK-20261224-THE-PERF-CERT-ARENA-JOB-REACHES-ITS-TIME-CAP-BECAUSE-OF-THE-SCENARIOS (done)
- TCK-20261224-THE-PERF-CERT-ARENA-JOB-CAP-IS-SET-FROM-THE-PARALLEL-RUNS-ON-MAIN

## Related Docs
- docs/testing/migration_ci_lanes.md

## Related Stored Artifacts
None.

## Related Code Areas
- `.github/workflows/test.yml`
- `tools/test_architecture/scenario_lane_paths.py`

## Assumptions / Open Questions
None.

## Durable state, lifecycle and clocks
N/A: no src change

## Problem
The scenarios grew until the job ends near its limit, and on a slow runner it is cut although every test passes.

## Approach
Use the scenario job that already exists, split its files into two halves, and drop the rule that let the perf job cover them.

## Revert Path
Revert the commit; the scenarios run in `perf-cert-arena` again.

## Implementation Notes
- `perf-cert-arena` runs one serial step and writes its junit file itself. `scenario-lane` runs in two halves with a 15-minute limit; no other limit changed.
- Each half names `tests/mechanic_scenarios` and ignores the other half's files, so the lane parsers still see the job (plan.md, "Changes made while building").
- The close check reads every matrix leg in its unchanged-re-sync walk, and no longer says "covered by perf-cert-arena".
- `impact_report` takes the scenario job's trigger state from the classifier.
- `docs/testing/migration_ci_lanes.md` has no sentence saying the perf job runs the scenarios, so it is unchanged. The dated reference
  `current_test_system_overview.md` is left as written.

## Test Summary
Worker, on 43d7bc7bb7: 227 tests passed in 8 static and tools test files. testing-planner: the two halves hold 72 and 72 of the 144 scenario files.
The queued host check (q1005) did not run: a game measurement had the host. These tests check tooling and run no simulation; the PR's own checks run all of them, with the type check. First PR run (7e1c13de0c): scenario halves 5 min 12 s and 5 min 38 s, `perf-cert-arena` 3 min 38 s. One check failed, rightly: the two synthetic scenario examples still declared `perf-cert-arena` as their job; both now declare `scenario-lane`. The plan's test list had missed `tests/unit/tools/test_scenario_examples_lane.py`.

## Files Changed
- `.github/workflows/test.yml`
- `tools/test_architecture/scenario_lane_paths.py`
- `tools/test_architecture/impact_report.py`
- `tools/gate_checks/post_close_check.py`
- `tests/unit/tools/test_scenario_lane_paths.py`
- `tests/unit/tools/test_impact_report.py`
- `tests/tools/test_post_close_check.py`
- `tests/tools/test_delivery_ci_lanes.py`
- `tests/static/test_ci_perf_tripwire_step.py`
- `tests/static/test_ci_step_summary_reporting.py`
- `tests/mechanic_scenarios/synthetic_examples/test_scenario_helper_examples.py`
- `tests/mechanic_scenarios/synthetic_examples/test_staging_examples.py`
- `docs/plans/test_architecture/roadmap.md`
- `agent-working/tickets/todos/TCK-20261224-THE-PERF-CERT-ARENA-JOB-CAP-IS-SET-FROM-THE-PARALLEL-RUNS-ON-MAIN.md`

## Completion Summary
The mechanic scenarios run in the job "Scenario lane", in two parallel halves; "Perf / cert / arena" keeps its serial tests and its 15-minute limit. Built by worker run r20261228151052-f7ce35 (13 min, 1.30 USD).
Left: TCK-20261224-THE-PERF-CERT-ARENA-JOB-CAP-IS-SET-FROM-THE-PARALLEL-RUNS-ON-MAIN lowers the limit after 20 runs on main.
