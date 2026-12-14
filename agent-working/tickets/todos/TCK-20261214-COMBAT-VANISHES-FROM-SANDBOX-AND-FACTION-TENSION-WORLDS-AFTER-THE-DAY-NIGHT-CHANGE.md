---
status: active
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20261214-COMBAT-VANISHES-FROM-SANDBOX-AND-FACTION-TENSION-WORLDS-AFTER-THE-DAY-NIGHT-CHANGE
phase: open
date: 2026-12-14
tags: []
---

# TCK-20261214-COMBAT-VANISHES-FROM-SANDBOX-AND-FACTION-TENSION-WORLDS-AFTER-THE-DAY-NIGHT-CHANGE

## Title
Combat vanishes from sandbox_world and unit_faction_tension (seed 42, 1000 ticks) in 6 of 9 runs after the day/night change

## Status
OPEN

## Tier
standard

## Type
bug

## Priority
P1

## Route
R2

## Estimate
files 3; src 0-60; layers 2

## Request Summary
Found by the FACTION trace (lane A, 2026-12-14; script /mnt/data2/rpg-measure/faction-trace/held_trace.py 6d5cca7c, output held_trace.out 5f28dc01). Kept runs: before = stamp 1213-002920 on f2c89cdaf, after = stamp 1214-101356 on 5f3a0d0f1 (#1123 day/night), offsets k0..k8.
- sandbox_world_seed42_1000t and unit_faction_tension_seed42_1000t (identical counts): COMBAT score records go from 5-7 per run before to 0 in 6 of 9 runs after. The COMBAT pillar then gives no score, so these are 2 of the 22 rows held by the owner ruling (#1093 7687718968, correction 7687902546).
- Combat is RPG core (owner 11-24): a world where combat stops in most runs is a behaviour signal, not only a scoring artefact.

## Scope
1. From the kept outputs (no new simulation unless they are not enough, with its own ask), find what stops the fights: no hostile encounters (entities asleep or apart at the old fight times), encounters without an engage decision, or engagements that no longer emit combat_initiated.
2. Classify: defect (fix it, with a test that reproduces the no-combat case) or intended day/night behaviour (record it in docs/mechanics/02_combat_laws.md or the day/night doc, and in the re-anchor's held-rows note).
3. If fixed: re-measure the SimQ anchors for both keys.

## Out of Scope
- Combat balance and tuning.
- The other held rows (FACTION trace ticket) and the FACTION dead-rules defect.

## Acceptance Criteria
- The cause is named with evidence from the run outputs.
- Either a fix with a reproducing test plus a re-measured SimQ anchor sample on both keys, or a recorded behaviour finding with its doc line.
- The PR names its SimQ coverage.

## Related Tickets
- TCK-20261214-THE-FACTION-PILLAR-GIVES-NO-SCORE-IN-URBAN-POLITICAL-AFTER-THE-DAY-NIGHT-CHANGE (the trace that found it)
- TCK-20261214-SIMQ-ANCHORS-ARE-RE-MEASURED-AFTER-THE-DAY-NIGHT-CHANGE-AND-THE-NO-SCORE-FLIPS-STAY-HELD (#1125)
- TCK-20261109-M1-ACTIVITY-PERIOD-AND-HAZARD-TOLERANCE (#1123)
- TCK-20261214-RESTED-ORCS-WIPE-OUT-THE-CROWDED-VILLAGE-IN-DAYLIGHT (the other combat change after #1123)

## Related Docs
- docs/mechanics/02_combat_laws.md
- docs/mechanics/04_strategic_cognition.md

## Related Stored Artifacts
- /mnt/data2/rpg-measure/faction-trace/held_trace.out
- /mnt/data2/rpg-measure/simq-reanchor-kit/1214-101356/apply_ruled/held_22.tsv

## Related Code Areas
- src/domains/combat_engagement/
- src/simulation_quality/ (COMBAT scorer inputs)

## Assumptions / Open Questions
- Assumes the kept outputs hold enough positions/decisions to tell "never met" from "met, no fight"; if not, one small re-run needs its own ask.

## Durable state, lifecycle and clocks
N/A for the investigation; a fix that touches activity periods must keep the day/night clock rules of #1123.

## Problem
After #1123, two seed-42 worlds lose all combat records in most runs, so COMBAT stops scoring there.

## Approach
Trace the kept runs first, then decide between a fix and a recorded behaviour finding.

## Revert Path
A fix reverts as one commit; a behaviour finding is doc-only.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
