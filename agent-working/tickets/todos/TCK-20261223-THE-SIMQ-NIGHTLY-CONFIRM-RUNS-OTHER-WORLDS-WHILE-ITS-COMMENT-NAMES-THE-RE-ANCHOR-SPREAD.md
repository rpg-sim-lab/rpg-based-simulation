---
status: active
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261223-THE-SIMQ-NIGHTLY-CONFIRM-RUNS-OTHER-WORLDS-WHILE-ITS-COMMENT-NAMES-THE-RE-ANCHOR-SPREAD
phase: open
date: 2026-12-23
tags: [simulation-quality, calibration]
---

# TCK-20261223-THE-SIMQ-NIGHTLY-CONFIRM-RUNS-OTHER-WORLDS-WHILE-ITS-COMMENT-NAMES-THE-RE-ANCHOR-SPREAD

## Title
The SimQ nightly's confirm run compiles eight other worlds, while its comment names the re-anchor spread, which keeps one world

## Status
OPEN

## Tier
hotfix

## Type
bug

## Priority
P3

## Route
R1

## Estimate
files 3; src none; layers 1

## Request Summary
`simq_nightly.py` `confirm_key` runs `calibrate_simq --seed <anchor seed + k>` for k = 1 to 8. `calibrate_simq` uses that one seed both to compile the world and to run it, so each k is a different world. The re-anchor spread kit keeps the anchor's world and varies only the runtime seed. The comment on `SPREAD_OFFSETS` says the two are the same. Found by testing-planner on 2026-12-23.

## Scope
1. Correct the comment on `SPREAD_OFFSETS` and the Confirm bullet in `audit_workflow.md` section 6: confirm varies the world and the run together; its scores are compared only with the other sha of the same confirm run, never with a pin or a re-anchor spread.
2. Print the same sentence in the confirm report.

## Out of Scope
- Changing the confirm method. Old and new sha run the same eight seeds, so the median move between them is a fair comparison. A separate runtime seed would need a new `calibrate_simq` option, which older shas do not have.
- Any pin or tolerance.

## Acceptance Criteria
- The comment, the document and the confirm report all state what the seed varies.
- A test pins that the confirm report carries the sentence.

## Related Tickets
- TCK-20261220-SIMQ-RUNS-EVERY-ANCHOR-NIGHTLY-ON-MAIN-AND-NAMES-THE-MERGES-BEHIND-A-MOVE
- TCK-20261214-SIMQ-RUNTIME-SEED-OFFSETS-GIVE-FEWER-DISTINCT-TRAJECTORIES-THAN-OFFSETS

## Related Docs
- docs/simulation_quality/audit_workflow.md

## Related Stored Artifacts
None

## Related Code Areas
- tools/rpg_measure/simq_nightly.py
- tools/calibrate_simq.py
- tests/tools/test_simq_nightly.py

## Assumptions / Open Questions
None

## Durable state, lifecycle and clocks
No durable state.

## Problem
A reader who trusts the comment compares a confirm median with a pin's spread. The two come from different worlds.

## Approach
Say what the run does, in the three places a reader looks.

## Revert Path
Revert the PR.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
