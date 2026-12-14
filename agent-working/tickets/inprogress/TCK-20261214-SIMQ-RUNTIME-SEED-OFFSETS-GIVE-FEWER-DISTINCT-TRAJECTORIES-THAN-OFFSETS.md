---
status: active
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261214-SIMQ-RUNTIME-SEED-OFFSETS-GIVE-FEWER-DISTINCT-TRAJECTORIES-THAN-OFFSETS
phase: inprogress
date: 2026-12-14
tags: []
---

# TCK-20261214-SIMQ-RUNTIME-SEED-OFFSETS-GIVE-FEWER-DISTINCT-TRAJECTORIES-THAN-OFFSETS

## Title
SimQ runtime-seed offsets give fewer distinct trajectories than offsets, so spread counts overstate their samples: measure it per key

## Status
INPROGRESS

## Tier
standard

## Type
bug

## Priority
P1

## Route
R1

## Estimate
files 3; src 0; layers 1

## Request Summary
Found by the combat-vanishes trace (lane B, 2026-12-14; /mnt/data2/rpg-measure/combat-trace/analyse_offsets.out a8aa117b). In sandbox_world and unit_faction_tension s42_1000t, the SimQ runtime-seed offsets (anchor seed + k, as in TCK-20261209-SIX-SEED-DEPENDENT-CORPUS-GRADE-ANCHORS-MOVE-TO-THEIR-EIGHT-SEED-MEAN) give end-state hashes that differ for every k. Yet body movement, hp, sleep, hunger, task, engagement decisions and combat updates are identical across all k up to t600, and identical throughout for groups of k: before {1},{2,3,5,6},{4},{7}; after {1},{2,3,4,5,6},{7}.
This is not a determinism break: each offset is reproducible, with hashes equal to the kept runs. It is a sampling question. The runtime seed reaches few draws that move bodies, so "scored in N of 9 offsets" and offset means rest on 3-4 trajectories, not 9.

- Owner ruling #1093 7691408432 (amends 7690021739): all 103 held SimQ rows (81 FACTION + 22 score/no-score flips) stay at their committed anchors until this ticket AND TCK-20261214-A-PILLAR-STOPS-FLIPPING-TO-NO-SCORE-ON-TWO-VERSUS-THREE-EVENTS land; then ONE re-anchor of those keys. This ticket's result must say how the held cells are to be scored in that re-anchor.

## Scope
1. For every anchor key: the number of distinct movement/combat trajectories among its offsets, and the first tick where offsets differ. Use a cheap fingerprint, for example a per-tick hash of body positions, tasks and hp, from an existing capture hook; this needs its own host ask.
2. Name which runtime draws the seed actually reaches, by code read (file:line).
3. Recommend: keep offsets, weight by distinct trajectories, or perturb earlier (e.g. initial positions). The owner rules via the lead.

## Out of Scope
- Changing the min_events rule (TCK-20261214-A-PILLAR-STOPS-FLIPPING-TO-NO-SCORE-ON-TWO-VERSUS-THREE-EVENTS uses this ticket's table).
- Any simulation behaviour change.

## Acceptance Criteria
- A per-key table of distinct trajectories and the first-divergence tick.
- The seeded draws are named.
- A recommendation with its effect on the held-rows re-anchor (#1093 7690021739).

## Related Tickets
- TCK-20261214-A-PILLAR-STOPS-FLIPPING-TO-NO-SCORE-ON-TWO-VERSUS-THREE-EVENTS
- TCK-20261214-COMBAT-VANISHES-FROM-SANDBOX-AND-FACTION-TENSION-WORLDS-AFTER-THE-DAY-NIGHT-CHANGE
- TCK-20261209-SIX-SEED-DEPENDENT-CORPUS-GRADE-ANCHORS-MOVE-TO-THEIR-EIGHT-SEED-MEAN
- TCK-20261206-SINGLE-TRIAL-200T-CORPUS-GRADE-VERDICTS-FLIP-ON-SMALL-TRAJECTORY-CHANGES

## Related Docs
- docs/simulation_quality/

## Related Stored Artifacts
- /mnt/data2/rpg-measure/combat-trace/analyse_offsets.out

## Related Code Areas
- tools/rpg_measure/single_trial_spread/
- src/simulation_quality/

## Assumptions / Open Questions
- Two keys only so far; other keys may vary more.
- Open for rpg-planner (ruled with the recommendation; no change until then): a witness to a fight gets a noisy estimate in its opponent memory (`combat_engagement/phase.py:217`), which later `evaluate` calls blend, while a fresh look carries no noise (`service.py:58` passes no state). rpg-planner leans towards intended.
- The recommendation must say how many held cells have fewer than 2 distinct pillar outcomes over the offsets (rpg-planner): the effective sample is per key x pillar.

## Durable state, lifecycle and clocks
N/A (measurement only).

## Problem
Spread counts treat offsets as independent samples when many offsets play out the same.

## Approach
Measure per key, name the seeded draws, then recommend.

## Revert Path
Measurement only; nothing to revert.

## Implementation Notes
- Slip (2026-12-14): before the capture kit was queued, one inline stdlib count was run over the kept `offsets.jsonl` (run output) without a host-queue ask. It read only; it showed 57 keys with 8 distinct end-state hashes and 10 keys with 1.

## Test Summary

## Files Changed

## Completion Summary
