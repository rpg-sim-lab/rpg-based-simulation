---
status: active
layer: economy
authority: P1
audience: agent
ticket_id: TCK-20261201-A-STILL-BODY-ON-A-NODE-GATHERS-ONE-POINT-A-TICK-WITHOUT-ACTING
phase: open
date: 2026-12-01
tags: [economy]
---

# TCK-20261201-A-STILL-BODY-ON-A-NODE-GATHERS-ONE-POINT-A-TICK-WITHOUT-ACTING

## Title
A still body whose navigation target is a node gathers one point a tick without acting, about ten times the act's rate, and may gain a point from a tile away

## Status
OPEN

## Tier
standard

## Type
bug

## Priority
P2

## Request Summary
Filed by rpg-planner on 2026-12-01 from rpg-designer's read of gather_distance_diag (run by lane C, S9 #715 7302855394; out_base/diag.txt 09752884, out_fix/diag.txt 6bf1c93d, /mnt/data2/rpg-measure/act_strip/gdiag_gd1). Post-M1. Pre-existing: executed on main 86cf9178 and on the strip head 2bebc51e, frontier_living_world, seed 42, 300 ticks. The strip doesn't change it.

Executed:
- A gather has two progress rates. By a routed act: +1 on the strip (+2 on main) about every 11 ticks. With no routed act at all: +1 per tick, for a body that stands still. Examples on the strip: body 4 at node 10000, 9 points from no act in ticks 268 to 277; body 50 at node 10006, 13 of 14 points with no act, about 15 ticks a gather, where the same bodies by acts take 88 to 99 ticks.
- Share of progress points with no routed act: main 136 of 249, strip 163 of 246. So more than half of the progress in that world comes without acts, on both versions.
- Distance: every completed gather stood at 0 or 1 tile from its node (no candidate more than 1 tile away at either the tick-start or the new position). Five rises with no act and the target more than 1 tile away happened on both arms, identical: a node at 2 tiles (tick 74) and corpses at 2, 3, 5 and 6 tiles; none completed in 300 ticks. A gather completed from a distance was NOT seen.

By reading only, cause not captured: `InteractionPhase.route_interaction_intent` (src/engine/pipeline_phases/interactions.py) stages +1 for a body whose navigation target is a node, ground item or corpse tile, with no position check.

## Scope
1. First step, read-only: capture which phase stages the act-less rise (staged update per phase, plain = spied).
2. rpg-designer rules which rate is the law before any fix: an act costs readiness 100, so the act rate is the stated one and the act-less one pays nothing. The Bible chapter that should say it is named in the same step.
3. The fix and its red tests through the real tick, after 2.

## Out of Scope
- The act-proposal strip and its gather windows. Any claim of remote gathering.

## Acceptance Criteria
- The phase is captured and recorded; the law for both rates is written in the Bible; the tests fail on main and pass after the fix on both executor routes; a paired own job reports gathers and starvation.

## Related Tickets
- TCK-20261201-AN-ATTACKS-PROPOSAL-KEEPS-ITS-WEAPON-WEAR-AND-QUEST-PROGRESS-SO-BOTH-COUNT-TWICE (found while measuring it)
- TCK-20261201-A-GATHER-STARTED-BY-AN-ARRIVAL-DECISION-COUNTS-ITS-FIRST-PROGRESS-TWICE
- TCK-20261201-THE-TOWN-FALLBACK-RESETS-A-GATHERER-THAT-CARRIES-AN-ITEM
- overlap scan: search_docs, graphify query and a grep of open tickets for route_interaction_intent and InteractionPhase, 2026-12-01; no open duplicate.

## Related Docs
- docs/mechanics/03_economic_laws.md

## Related Stored Artifacts
- /mnt/data2/rpg-measure/act_strip/gdiag_gd1

## Related Code Areas
- src/engine/pipeline_phases/interactions.py, src/engine/interaction.py, src/engine/domain/core_actions.py

## Assumptions / Open Questions
- Which rate is the law: rpg-designer (Bible).

## Durable state, lifecycle and clocks
- InteractionComponent.progress is durable; it advances every tick on the act-less path.

## Problem
More than half of a world's gathering progress costs no act, readiness or time.

## Approach
Capture the writer, then the designer's ruling, then the fix.

## Revert Path
Revert the fix commit.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
