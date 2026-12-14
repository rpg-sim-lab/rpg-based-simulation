---
status: historical
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261214-SIMQ-RUNTIME-SEED-OFFSETS-GIVE-FEWER-DISTINCT-TRAJECTORIES-THAN-OFFSETS
phase: done
date: 2026-12-14
tags: []
---

# TCK-20261214-SIMQ-RUNTIME-SEED-OFFSETS-GIVE-FEWER-DISTINCT-TRAJECTORIES-THAN-OFFSETS

## Title
SimQ runtime-seed offsets give fewer distinct trajectories than offsets, so spread counts overstate their samples: measure it per key

## Status
DONE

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
- Ruled (rpg-planner, 2026-12-14): intended. A witness's memory of an opponent carries observation noise (`combat_engagement/phase.py:217`, `perception.py:97`); a fresh look stays clean (`service.py:58`). Recorded in mechanics chapter 04 Section 13.9 and STRAT-372.
- The recommendation must say how many held cells have fewer than 2 distinct pillar outcomes over the offsets (rpg-planner): the effective sample is per key x pillar.

## Durable state, lifecycle and clocks
N/A (measurement only).

## Problem
Spread counts treat offsets as independent samples when many offsets play out the same. The runtime seed reaches few draws, for example `src/engine/tactical_destinations.py:92`.

## Approach
Measure per key, name the seeded draws, then recommend.

## Revert Path
Measurement only; nothing to revert.

## Implementation Notes
- Rulings (rpg-planner, 2026-12-14): recommendation points 1-4 of the investigation are accepted as the recording rules for the ONE re-anchor (#1093 7691408432). Keep k1..k8 and the mean; each of the 87 one-outcome cells is one observation ("1 outcome in 8") with no spread claim; the 16 others keep their distribution plus the scored and distinct counts; the 11 partial scorers wait for the min_events rule.
- Added by rpg-planner: the re-anchor values are measured on the main that holds #1128 and the min_events change, not taken from the pre-#1128 FACTION rows. The rules say how to record the values; they do not replace measuring them.
- Perturbing initial positions is not in this ticket; rpg-planner files it separately, after M1.
- Kit: branch `evidence/simq-offsets-kit`, commit 28f2c8b6e (never merged).
- Slip (2026-12-14): two pytest runs were started on the host with no slot ask or rpg-planner GO: the two combat-engagement test files (19 tests, about 1 s), then `tests/unit/tools` and `tests/architecture` (about 5 min) while lane B's q14 was about to run. From now on every pytest run waits for the GO.
- Slip (2026-12-14): before the capture kit was queued, one inline stdlib count was run over the kept `offsets.jsonl` (run output) without a host-queue ask. It read only; it showed 57 keys with 8 distinct end-state hashes and 10 keys with 1.

## Test Summary
- Capture: 648/648 cells rc 0, end-state hash equal to the kept row in 648/648.
- Two tests added for the ruled noise behaviour (`tests/unit/domains/combat_engagement/test_witnessed_combat.py`); that file and `test_power.py`: 19 passed. `tests/unit/tools`: 1627 passed; `tests/architecture`: 273 passed.

## Files Changed
- `docs/mechanics/04_strategic_cognition.md` (one paragraph, Section 13.9)
- `docs/parity_ledger/strategic_cognition.yaml` (STRAT-372)
- `tests/unit/domains/combat_engagement/test_witnessed_combat.py` (two tests)
- No `src/` change.

## Completion Summary
The runtime seed reaches only a few draws (guild lead sample, resource regrowth, births, rising, spawn levels, coming of age, anti-stalemate wander, observation noise). 52 of 81 anchor keys play out one body trajectory over eight offsets, and 87 of the 103 held cells have one pillar outcome. The offsets and the mean stay; one-outcome cells are recorded as one observation. Per-key table and held-cell table: stored artifacts of this ticket.
