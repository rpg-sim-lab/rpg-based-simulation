---
status: active
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261214-THE-FACTION-PILLAR-GIVES-NO-SCORE-IN-URBAN-POLITICAL-AFTER-THE-DAY-NIGHT-CHANGE
phase: open
date: 2026-12-14
tags: []
---

# TCK-20261214-THE-FACTION-PILLAR-GIVES-NO-SCORE-IN-URBAN-POLITICAL-AFTER-THE-DAY-NIGHT-CHANGE

## Title
The FACTION pillar gives no score in urban_political after the day/night change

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
files 3; src 0-40; layers 1

## Request Summary
Measured 2026-12-14 by rpg-implementer with kit df8b2aa9 (evidence/held-simq-cells-remeasure-kit b4f8dc62): q1 on main 5f3a0d0f1 (after #1123, day/night) and q2 on 22a3deb6d (its parent). Table /mnt/data2/rpg-measure/held-simq-cells/drift_table.out (script 79f05db4). 22a3deb6d equals the anchors' f2c89cdaf on all 22 cells; after #1123 offset0 fails 10.
- FACTION, urban_political s123_500t: anchor C -0.0022; before #1123 offset0 -0.0022 (mean scored on 2 of 8 offsets); after, no score on any offset.
- FACTION, urban_political s42_1000t: anchor C -0.0608; before -0.0604 (8 of 8); after, no score on offset0, 3 of 8 offsets scored.
A pillar that stops scoring may be a scorer defect (an input it needs no longer appears) rather than behaviour.

## Scope
1. Find which FACTION input is missing on 5f3a0d0f1 for these two keys (the scorer's no-data condition), from the q1/q2 rows and a FACTION-only re-score of the kept outputs.
2. Classify: a scorer that should still score (defect: fix it), or a world where faction activity truly stops at these lengths (behaviour: record it, and the re-anchor takes 'no data').
3. Report before the 81-key re-anchor is judged.
4. Held rows from the q3 re-anchor (owner ruling #1093 7687718968): 22 rows flip between a score and no score after #1123 and stay at their committed anchors, like FACTION: COGNITION 10, dungeon NARRATIVE 3, ECONOMY 3, COMBAT 3, SURVIVAL 3 (the ruling comment said SURVIVAL 4, COMBAT 2: a summary miscount; recounted from moved_rows.tsv and confirmed by lane A's q4 verify). The row list is in the re-anchor fixture PR (lane A, from /mnt/data2/rpg-measure/simq-reanchor-kit/1214-101356/apply/). Apply the same input trace to each pillar: name the missing input, then classify as scorer defect or behaviour. A sibling ticket may split them off if the causes differ from FACTION's.

## Out of Scope
- Re-anchoring other pillars (beyond deciding the 22 held rows above).
- Faction balance.

## Acceptance Criteria
- The missing input is named, with evidence.
- Either a scorer fix with a test that reproduces the no-score case, or a recorded behaviour finding the re-anchor cites.
- The PR names its SimQ coverage.

## Related Tickets
- TCK-20261212-ONE-COMBINED-SIMQ-RE-ANCHOR-OF-ALL-PILLARS-WITH-SURVIVAL
- TCK-20261109-M1-ACTIVITY-PERIOD-AND-HAZARD-TOLERANCE (#1123)
- TCK-20260806-SIMQ-FACTION-LIFECYCLE-TRAJECTORY

## Related Docs
- docs/simulation_quality/current_state.md
- docs/guides/delivery_process.md

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20261212-ONE-COMBINED-SIMQ-RE-ANCHOR-OF-ALL-PILLARS-WITH-SURVIVAL (provenance.tsv)

## Related Code Areas
- src/simulation_quality/ (FACTION scorer / FactionShaper)

## Assumptions / Open Questions
- Whether faction events fall because factions act less at night, or because an event the scorer counts is no longer emitted.

## Durable state, lifecycle and clocks
N/A: an investigation; any fix changes scoring only.

## Problem
After #1123, FACTION gives no score in urban_political on both measured keys, where it scored before.

## Approach
Trace the no-data path on the kept outputs, classify defect vs behaviour, then fix or record.

## Revert Path
Revert the fix commit, if any.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
