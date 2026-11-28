---
status: active
layer: simulation
authority: P3
audience: agent
ticket_id: TCK-20261128-ATTRIBUTE-THE-CROWDED-FRONTIER-ENGAGEMENT-DROP-AFTER-THE-PERCEPTION-CALIBRATION
phase: open
date: 2026-11-28
tags: [combat]
---

# TCK-20261128-ATTRIBUTE-THE-CROWDED-FRONTIER-ENGAGEMENT-DROP-AFTER-THE-PERCEPTION-CALIBRATION

## Title
Attribute the crowded_frontier engagement drop after the perception calibration (gate effect or path divergence).

## Status
OPEN

## Tier
standard

## Type
chore

## Priority
P3

## Request Summary
Filed by rpg-planner on 2026-11-28, deferred (SKIPPABLE balance follow-up, owner 7186989213), from rpg-designer's calibration run read (sha 52d4175e). In the calibration own-job (#715 GO 7238294011; BASE ac759e0ba, FIX bbce8de04; 3 gate worlds × s42 × 1000 t), engagements started fell 144→97 in crowded_frontier while rising 129→222 (frontier_living_world) and 69→85 (urban_political). One seed cannot separate a gate effect from path divergence (the gate change diverges the run at once). There is no avoid/retreat counter, so "earlier sight leads to avoiding" is NOT MEASURED. Hostile pairs fell in crowded (1662→1361) and urban (681→623), yet urban's engagements rose, so they don't explain it.

## Scope
- Run crowded_frontier s43-s46 on both arms with a declined/aborted-engagement counter added to the kit (evidence branch only).
- Report whether the drop is consistent across seeds and what declines it.

## Out of Scope
- Tuning the perception settings or combat on this evidence (balance after M1).

## Acceptance Criteria
- Engagements per seed on both arms for s43-s46, plus declined/aborted-engagement counts; the read says gate effect, path divergence, or unattributed.

## Related Tickets
- TCK-20261128-AN-ORDINARY-OBSERVER-CANNOT-SEE-A-STILL-SMALL-BODY-OR-A-MEDIUM-ONE-AT-NIGHT
- overlap scan: none known.

## Related Docs
- data/content/perception/perception_settings.yaml

## Related Stored Artifacts
- /mnt/data2/rpg-measure/perc_calib_run/run_go1/fix_launch.log

## Related Code Areas
- tools/rpg_measure perception calibration kit (evidence/perception-gate-calibration-kit @ 9622465db)

## Assumptions / Open Questions
- None.

## Durable state, lifecycle and clocks
- None (measurement only).

## Implementation Notes
- Not started.

## Test Summary
- None.

## Files Changed
- None.

## Completion Summary
- None.
