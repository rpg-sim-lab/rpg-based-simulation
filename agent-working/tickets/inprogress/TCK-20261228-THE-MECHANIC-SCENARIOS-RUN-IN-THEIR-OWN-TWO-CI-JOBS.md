---
status: active
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261228-THE-MECHANIC-SCENARIOS-RUN-IN-THEIR-OWN-TWO-CI-JOBS
phase: open
date: 2026-12-28
tags: [testing]
---

# TCK-20261228-THE-MECHANIC-SCENARIOS-RUN-IN-THEIR-OWN-TWO-CI-JOBS

## Title
The mechanic scenarios run in their own two CI jobs

## Status
INPROGRESS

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
Not started.

## Test Summary
Not started.

## Files Changed
None yet.

## Completion Summary
Not started.
