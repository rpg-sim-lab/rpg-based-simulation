---
status: active
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261224-THE-PERF-CERT-ARENA-JOB-CAP-IS-SET-FROM-THE-PARALLEL-RUNS-ON-MAIN
phase: open
date: 2026-12-24
tags: [testing]
---

# TCK-20261224-THE-PERF-CERT-ARENA-JOB-CAP-IS-SET-FROM-THE-PARALLEL-RUNS-ON-MAIN

## Title
The "Perf / cert / arena" job cap is set from the job's p95 on main once the scenarios run in parallel

## Status
OPEN

## Tier
hotfix

## Type
chore

## Priority
P3

## Route
R1

## Estimate
files 2; src 0; layers 1

## Request Summary
Source: testing-planner, 2026-12-24. The cap was raised from 10 to 15 minutes as a temporary measure. A cap raise names the ticket that takes it back (#715 6785100551); this is that ticket. Status: waiting for 20 finished runs on main.
The 20 runs count from the merge of TCK-20261228-THE-MECHANIC-SCENARIOS-RUN-IN-THEIR-OWN-TWO-CI-JOBS, which takes the scenarios out of the job.

## Scope
1. After 20 finished runs of the job on main, set the cap to twice the new p95, at most 15 minutes.
2. Renew the sizing comment in the workflow with those measurements, and the number the shape test holds.

## Out of Scope
- What the job runs and how it is split.

## Acceptance Criteria
1. The 20 runs and their p95 are stated.
2. `timeout-minutes` is twice that p95, rounded up to whole minutes, and at most 15.
3. `tests/static/test_ci_perf_tripwire_step.py` holds the new number.

## Related Tickets
- TCK-20261224-THE-PERF-CERT-ARENA-JOB-REACHES-ITS-TIME-CAP-BECAUSE-OF-THE-SCENARIOS (done)

## Related Docs
None.

## Related Stored Artifacts
None.

## Related Code Areas
- `.github/workflows/test.yml`

## Assumptions / Open Questions
None.

## Durable state, lifecycle and clocks
N/A: no src change

## Problem
The 15-minute cap was not sized from a measurement of the parallel job.

## Approach
Measure the job on main and set the cap from the p95.

## Revert Path
Revert the one commit.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
