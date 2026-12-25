---
status: historical
layer: simulation
authority: P2
audience: agent
ticket_id: TCK-20261128-ATTRIBUTE-THE-CROWDED-FRONTIER-ENGAGEMENT-DROP-AFTER-THE-PERCEPTION-CALIBRATION
phase: done
date: 2026-11-28
tags: [combat]
---

# TCK-20261128-ATTRIBUTE-THE-CROWDED-FRONTIER-ENGAGEMENT-DROP-AFTER-THE-PERCEPTION-CALIBRATION

## Title
Attribute the crowded_frontier engagement drop after the perception calibration (gate effect or path divergence).

## Status
DONE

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
- 2026-11-30 (rpg-designer 4189fe35 Q3; recorded by rpg-planner; #715 7269352202, executed by the ubuntu lead): from 937a8af59 to a6500f95e, spanning #1026, #1027 and #1024 (not separable by the rows; 5 seeds per world), the O2 deaths over seeds 42-46: crowded_frontier STARVATION 3 -> 0, COMBAT 126 -> 149 (up in 5 of 5 seeds), HAZARD 23 -> 12, DEFEAT 12 -> 9; frontier_living_world 0 -> 0, 117 -> 147 (5 of 5), 58 -> 39, 6 -> 7; urban_political 1 -> 0, 54 -> 46 (up in 1 of 5), 11 -> 8, 3 -> 2. Same question as this ticket (why perception changes move combat), post-M1, not a HARD row. When it is read: combat by motive, no person split.
- Not started.

## Test Summary
None: closed without implementation.

## Files Changed
none — decision-only

## Completion Summary
Closed without implementation after the 2026-12-25 to-do review.

## Disposition
DECISION-RECORDED

## Disposition Rationale
A one-seed balance read on old code (calibration run read sha 52d4175e); combat changed since (commit a166462ad), and balance shifts are only listed daily (#1093 8024911069). No engagement counts for seeds 43 to 46 were taken.

Approved by the owner on 2026-12-25 (#1093 8067514804):

```
Owner decision, 2026-12-25: to-do review.
He approved closing all 57 listed tickets
- TCK-20261128-ATTRIBUTE-THE-CROWDED-FRONTIER-ENGAGEMENT-DROP-AFTER-THE-PERCEPTION-CALIBRATION: close, retired
```
