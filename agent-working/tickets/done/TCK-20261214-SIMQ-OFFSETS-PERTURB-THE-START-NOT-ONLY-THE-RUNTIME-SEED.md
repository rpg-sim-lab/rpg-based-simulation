---
status: historical
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261214-SIMQ-OFFSETS-PERTURB-THE-START-NOT-ONLY-THE-RUNTIME-SEED
phase: done
date: 2026-12-14
tags: []
---

# TCK-20261214-SIMQ-OFFSETS-PERTURB-THE-START-NOT-ONLY-THE-RUNTIME-SEED

## Title
SimQ anchor spread perturbs the start of a run (for example, initial positions), not only the runtime seed, so short keys show real sensitivity

## Status
DONE

## Tier
standard

## Type
feature

## Priority
P3

## Route
R2

## Estimate
files 5; src 40-150; layers 2

## Request Summary
From q13 (TCK-20261214-SIMQ-RUNTIME-SEED-OFFSETS-GIVE-FEWER-DISTINCT-TRAJECTORIES-THAN-OFFSETS, lane A, held_join out 859c31d7): 87 of 103 held cells give one outcome over the 8 runtime-seed offsets. 52 of 81 keys give one body trajectory, because the runtime seed reaches few draws inside short horizons. Lane A's point 5: perturbing earlier gives real sensitivity, but it changes compilation and every anchor. rpg-planner ruled it out of the current re-anchor and filed it here, for after M1.

## Scope
1. Design a start perturbation that keeps the world's identity (the same compiled world), for example a small jitter in initial positions or in the order of the first tick, seeded per offset.
2. Measure how many keys then give 2 or more outcomes, against q13's runtime-only figure.
3. If it is adopted: a full re-anchor, with owner sign-off, because every anchor moves.

## Out of Scope
- The current one re-anchor (owner #1093 7691408432) and its recording rules (one observation per one-outcome cell).

## Acceptance Criteria
- A measured comparison of distinct outcomes per key: runtime-only versus start-perturbed.
- No anchor changes without an owner decision.

## Related Tickets
- TCK-20261214-SIMQ-RUNTIME-SEED-OFFSETS-GIVE-FEWER-DISTINCT-TRAJECTORIES-THAN-OFFSETS
- TCK-20261214-A-PILLAR-STOPS-FLIPPING-TO-NO-SCORE-ON-TWO-VERSUS-THREE-EVENTS
- TCK-20260915-SIMQ-CORPUS-BLIND-TO-SCALE-DEPENDENT-BEHAVIOR

## Related Docs
- docs/simulation_quality/

## Related Stored Artifacts
- The offsets ticket's stored artifacts (per_key.tsv, held_join.tsv).

## Related Code Areas
- tools/calibrate_simq.py, src/simulation_quality/

## Assumptions / Open Questions
- Whether a start jitter is fair to the "same world" meaning of an anchor key is a design question.

## Durable state, lifecycle and clocks
N/A: a measurement setting, not world state.

## Problem
The runtime seed offsets give one outcome in most cells, so the anchor spread says little.

## Approach
Perturb the start of a run, within the same compiled world, and measure the gain before adopting it.

## Revert Path
One commit, plus the previous anchors kept.

## Implementation Notes
- 2026-12-16, from the re-anchor's stage 7 (rpg-planner-ubuntu, #634 7766986756, a finding only): the runtime-seed offsets leave scored streams byte-identical on about half of the keys. Distinct outcomes per row over k0..k8 is 1 on 82 of 115 rows. On the 3-key byte check (selfmodel_probe_seed42_200t, highland_traverse_seed123_200t, highland_traverse_seed42_200t), the k4/k5/k6 `quality_scores.jsonl` rows match byte for byte once `event_id` is stripped, while `end_state_hash` differs for every offset. So the offset changes world state that no scorer reads inside the horizon. Use this as a second baseline for Scope item 2: count byte-identical scored streams per key as well as distinct outcomes.

## Test Summary
None: closed without implementation.

## Files Changed
none — decision-only

## Completion Summary
Closed without implementation after the 2026-12-25 to-do review.

## Disposition
DECISION-RECORDED

## Disposition Rationale
It only sharpens small score differences, which nobody acts on now (#1093 8052302838; commit 0fc9a4713). The comparison it asks for was not made.

Approved by the owner on 2026-12-25 (#1093 8067514804):

```
Owner decision, 2026-12-25: to-do review.
He approved closing all 57 listed tickets
- TCK-20261214-SIMQ-OFFSETS-PERTURB-THE-START-NOT-ONLY-THE-RUNTIME-SEED: close, retired
```
