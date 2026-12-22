---
status: active
layer: performance
authority: P1
audience: agent
ticket_id: TCK-20261221-THE-POWER-SEAM-CALLERS-RAISE-TICK-WALL-TIME-UP-TO-57-PERCENT
phase: open
date: 2026-12-21
tags: [performance, regression]
---

# TCK-20261221-THE-POWER-SEAM-CALLERS-RAISE-TICK-WALL-TIME-UP-TO-57-PERCENT

## Title
The power-seam callers raise tick wall time up to 57 percent

## Status
OPEN

## Tier
standard

## Type
repair

## Priority
P2

## Route
R2

## Estimate
files 3; src 30-100; layers 1

## Request Summary
Filed by rpg-planner 2026-12-21 from lane A's final kit q213 (TCK-20261122-EVERY-CAN-I-WIN-JUDGEMENT-GOES-THROUGH-ONE-POWER-SEAM, head eb6a5aa91, base c04e5e299). It is a flag only: owner rule #715 7277753834 allows no engine optimisation now, so PR2 lands with the cost disclosed. Tick wall (no spy, 600 ticks, seed 42, 3 interleaved repeats, median of per-run medians), base -> head:
- crowded_frontier 31.4 -> 33.2 ms (+5.5%)
- urban_political 33.9 -> 36.1 ms (+6.4%)
- frontier_living_world 57.0 -> 89.2 ms (+56.6%)

judge_power calls per tick at head: FLW s42 27.7, FLW s123 36.1 (max 157 in one tick); crowded_frontier 2.6 and 10.1. Inferred, not profiled: repeated judge_power calls per target in target scoring, each re-reading perception and the faction verdict.

## Scope
- Profile one FLW s42 run at the main sha where PR2 merged; name the top call paths under judge_power.
- Propose the fix, e.g. one judgement per (observer, target, tick) reused by every caller in that tick. Behaviour must not change: same final hash on the gate worlds.
- Waits for the owner's lift of #715 7277753834, or for an owner ask via the lead if the cost blocks M1 runs.

## Out of Scope
- Changing what judge_power decides.

## Acceptance Criteria
- A profile names the cost; the fix brings FLW back within 10% of the pre-PR2 wall time with equal final hashes.

## Related Tickets
TCK-20261122-EVERY-CAN-I-WIN-JUDGEMENT-GOES-THROUGH-ONE-POWER-SEAM

## Related Docs
docs/engine/performance_contract.md

## Related Stored Artifacts
Kit output /mnt/data2/rpg-measure/power-bands/out_final_v2 (q213).

## Related Code Areas
src/engine/power_judgement.py

## Assumptions / Open Questions
The cause is inferred from call counts, not profiled.

## Durable state, lifecycle and clocks
None: a per-tick cache must not outlive the tick.

## Problem
PR2's judge_power callers raise tick wall time by up to 57% in frontier_living_world.

## Approach
Profile first, then reuse per-tick judgements with a final-hash-equal guard.

## Revert Path
Revert the cache commit; behaviour is unchanged by design.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
