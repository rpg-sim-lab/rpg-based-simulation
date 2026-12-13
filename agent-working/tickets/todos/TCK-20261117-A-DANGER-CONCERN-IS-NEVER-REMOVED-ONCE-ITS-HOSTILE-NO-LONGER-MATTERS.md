---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261117-A-DANGER-CONCERN-IS-NEVER-REMOVED-ONCE-ITS-HOSTILE-NO-LONGER-MATTERS
phase: open
date: 2026-11-17
tags: []
---

# TCK-20261117-A-DANGER-CONCERN-IS-NEVER-REMOVED-ONCE-ITS-HOSTILE-NO-LONGER-MATTERS

## Title
A danger_hostile concern is never removed or refreshed once its hostile no longer matters

## Status
OPEN

## Tier
standard

## Type
bug

## Priority
P2

## Request Summary
Found by lane D's Read A (simq_routing_test s42): entity 3's concern danger_hostile_21 (urgency 0.8) was added at t=87 and never removed or refreshed, through a whole harvesting project (t=137-237). Durable state with no defined lifecycle end, against CLAUDE.md's Durable State rule.

SECOND INSTANCE, probable, not yet checked (rpg-planner-ubuntu via the ubuntu lead, 2026-11-18): on main, hero_guild_routing s42 entity 25 stays in danger-while-harvesting for ticks 276-975. Step 2's count must confirm or rule out that this is the same never-removed concern.

Filed by rpg-planner during M1 Phase 1 (owner #715 6936893143: deeper issues found now are filed and fixed in Phase 3 unless they are hard errors). rpg-designer ruled the class.

## Scope
1. Find the concern writers and any decay or removal path.
2. Count, with no behaviour change, how long danger concerns outlive their hostile (out of sight, dead, far).
3. The designer rules the end rule before code.

## Out of Scope
- Any change in Phase 1 unless it is found to be a hard error.

## Acceptance Criteria
- A danger concern has a defined end (decay or removal), with a test.
- The counts are reported.
- After the end rule lands, re-read COGNITION on simq_routing s42 500t and 1000t and urban_political s123 500t. If they are back to no-data, retire the known-red entries; if not, report the remaining acted_against_top_danger episodes to rpg-planner before any re-anchor. (Added 2026-12-05 by rpg-planner-ubuntu on rpg-planner's behalf, #1045 7441625200; this ticket owns the three COGNITION grade-stability known reds in tools/test_architecture/slow_known_reds.yaml, moved from TCK-20261117-THE-COGNITION-SCORER-COUNTS-ONE-STALE-DIVERGENCE-ONCE-PER-TICK, expiring 2026-12-31.)
- The same re-read covers hero_guild_routing s42 1000t COGNITION, under the same retire-or-report rule. (Added 2026-12-06 by rpg-planner, ruling #1045 7453327418 row 6.) This row reads C −0.0188 on main d9e144669 and on the pre-#1068 tree 096cd7414 alike, from 3 `decision_divergence_detected` episodes (bodies 2, 3 and 5, ticks 178-319); r5 reading #1045 7452869930 §3. It is the same class as the three rows above. Its known-red entry moves here from TCK-20261024-SIMQ-V1-HELD-ROWS-NEED-A-CAUSE through the escorts owner ask, not through this ticket.

## Related Tickets
- TCK-20261109-MILESTONE-1-KINDS-BY-PROPERTIES-EPIC
- TCK-20261020-SUSPENDED-PROJECTS-ARE-NEVER-RESUMED-SLOT-LEAK (sibling: a lifecycle with no end)

## Related Docs
- docs/mechanics/04_strategic_cognition.md

## Related Stored Artifacts
- none yet

## Related Code Areas
- as named in the Request Summary

## Assumptions / Open Questions
- Line numbers are from the M1 Phase 1 branches on 2026-11-17; re-check before acting.

## Implementation Notes
- 2026-12-12 (testing-planner, from a run on main eb424007a): hero_guild_routing s42 1000t COGNITION now has no data: 2 events, raw -4.0, loop_detected true. The known-red entry covers a score near 2.6891, so this is past its 20% limit. The same key at 500t fell from 220 events (#747) to 2. Dated by testing-planner from the nightly junit files: passes at S on 19043cc2b (12-05); C with 3 events from 096cd7414 (#1072, the COGNITION scorer counts a stale cause once per tick; the only commit in that window); no-data with 2 events from cbe8613c4 (#1087, S2a; also the only one). Ruling (rpg-planner): the fall is #1072's intended scorer correction, since the old S counted one stale cause every tick. Accepted; the anchor waits for the combined re-anchor. The known-red entry stays until then, with these dates.
- Binding M1 rule: species reads via species_of(), label reads via occupation_of(); never read `kind`.
- 2026-12-13 (TCK-20261212-ONE-COMBINED-SIMQ-RE-ANCHOR-OF-ALL-PILLARS-WITH-SURVIVAL): the grade anchors of all 81 keys were re-measured on f2c89cdaf. Its four COGNITION known-red entries passed and are retired; the concern-lifecycle defect itself is not touched. Closing this ticket is rpg-planner's call.

## Test Summary

## Files Changed

## Completion Summary
