---
status: active
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261214-THE-FIRST-GITHUB-ACTIONS-MEASUREMENT-STAGE-IS-CALIBRATED-AGAINST-THE-HOST-BEFORE-ANY-REAL-STAGE
phase: open
date: 2026-12-14
tags: []
---

# TCK-20261214-THE-FIRST-GITHUB-ACTIONS-MEASUREMENT-STAGE-IS-CALIBRATED-AGAINST-THE-HOST-BEFORE-ANY-REAL-STAGE

## Title
The first GitHub Actions measurement stage is calibrated against the host before any real stage

## Status
OPEN

## Tier
standard

## Type
chore

## Priority
P2

## Request Summary
`.github/workflows/rpg-stage.yml` can only be dispatched once it is on `main`, so its calibration could not run in `TCK-20261213-A-MEASUREMENT-STAGE-RUNS-ITS-CELLS-IN-PARALLEL-ON-GITHUB-ACTIONS`.

## Scope
- Dispatch one cell: crowded_frontier, seed 43, 12000 ticks, base `f737a204dcf92b1b97d4dba4f6f33fe0fa4da4c8`, kit `f8a873c76d48a53ead5736b16a946920222c2832`.
- Compare with the host cell: final_hash `428b90bfeb1d8ec0f4e1cda3ddf3c4f067cc7e6833a4becacc9100b282e97beb`, uv.lock sha256 `a38b8a031ce471314069dcaab5f6f991876a433174927c8d546c549febe40f2f`, sys.version `3.13.14 (main, Jun 11 2026, 04:03:13) [Clang 22.1.3]`. env_digest differs by design.
- Then one small stage (2 worlds x 2 seeds x 2 arms), its table compared byte for byte with the same cells' host table.

## Out of Scope
Running the open day/night stage.

## Acceptance Criteria
- The calibration cell gives the same final_hash on host and runner, with the Python build and the lock hash recorded for both. A mismatch stops the route and is reported.
- The small stage ends green; its table matches the host table byte for byte, or the differences are explained.
- The kit record (shas, inputs, run id) is in this ticket's notes.

## Related Tickets
- TCK-20261213-A-MEASUREMENT-STAGE-RUNS-ITS-CELLS-IN-PARALLEL-ON-GITHUB-ACTIONS

## Related Docs
tools/rpg_measure/README.md

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261213-A-MEASUREMENT-STAGE-RUNS-ITS-CELLS-IN-PARALLEL-ON-GITHUB-ACTIONS

## Related Code Areas
.github/workflows/rpg-stage.yml

## Assumptions / Open Questions
- An arm tree from before the `lint` dependency group may reject `--no-group lint`.
- The dispatch is rpg-planner's go, after the owner merges.

## Durable state, lifecycle and clocks
None in the simulation. Run artifacts live on GitHub for 30 days.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
