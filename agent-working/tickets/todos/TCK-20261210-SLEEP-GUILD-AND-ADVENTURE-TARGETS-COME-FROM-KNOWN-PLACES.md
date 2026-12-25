---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261210-SLEEP-GUILD-AND-ADVENTURE-TARGETS-COME-FROM-KNOWN-PLACES
phase: open
date: 2026-12-10
tags: []
---

# TCK-20261210-SLEEP-GUILD-AND-ADVENTURE-TARGETS-COME-FROM-KNOWN-PLACES

## Title
Sleep, recovery, guild and adventure targets come from known places, and the last true-map town reads go (M1 item 4, slice S2b-ii)

## Status
OPEN

## Tier
standard

## Type
feature

## Priority
P1

## Request Summary
The second half of slice S2b of TCK-20261109-M1-PLACES-ARE-FOUND-FROM-PERCEPTION-AND-MEMORY. rpg-planner split S2b on 2026-12-10 to keep branches short. S2b-i, TCK-20261210-SUBJECTS-FIND-WORK-SHOPS-AND-TOWN-FROM-THEIR-KNOWN-PLACES, does work and shop finding, the no-knowledge fallback, the arrival recheck and the F1 static allowlist test. This ticket removes the remaining decision-path true-map reads, which S2b-i's F1 test lists with reason "S2B_II". F1 reaches 0 at its close. Under owner R3 (#1045 7451903965). Not dispatched until S2b-i lands.

## Scope
The sites, inspected on origin/main 771d0c525 by lane A (line numbers approximate; re-check at plan time):
1. Sleep and Recover inn targets: scorers.py about :115 and :294 (nearest_building "inn").
2. GuildNeed town_hall: scorers.py about :376.
3. Adventure: adventure_scorer.py about :286-:295.
4. The town_center-as-target sites: scorers.py about :195, :276, :298, :338.
5. ~~The nearest_town_tile return legs~~: removed, not moved, by TCK-20261225-A-BODY-WITH-GOODS-AND-NO-GOAL-IS-WALKED-TO-THE-NEAREST-TOWN. The F1 test's S2B_II count is 9 (was 15) from that change.
Each moves to the known-place readers, with the S2b-i fallback and recheck rules, or gets an owner-ruled behaviour.

## Out of Scope
- S2b-i's sites.
- S3 (leads, GuildAction.visit, the starvation record's a column).
- src/town/shop.py ShopService picking the first functional shop in dict order at the door. That's an action-time check, flagged by lane A 2026-12-10 and not changed here; a separate ticket if wanted.

## Acceptance Criteria
- S2b-i's F1 test prints 0 remaining S2B_II entries, and F2 = 0 on the own-job.
- Gate-world digest moves are named before the S10. The hunger rows run (the inn is a food place). Pin and expectation changes are owner asks.
- Bible 04, the parity rows and mechanisms.yaml match.

## Related Tickets
- TCK-20261109-M1-PLACES-ARE-FOUND-FROM-PERCEPTION-AND-MEMORY (parent)
- TCK-20261210-SUBJECTS-FIND-WORK-SHOPS-AND-TOWN-FROM-THEIR-KNOWN-PLACES (S2b-i)

## Related Docs
- docs/plans/systemic_world/m1_kernel_spec_items_2_6.md (own-job counts)
- docs/mechanics/04_strategic_cognition.md

## Related Stored Artifacts
- none yet

## Related Code Areas
- src/ai/goals/scorers.py, src/ai/goals/adventure_scorer.py, src/systems/strategic_systems/intelligence.py, src/systems/strategic_systems/redirection.py

## Assumptions / Open Questions
- It depends on S2b-i's fallback ruling (owner) and on its recheck and refusal rules.

## Durable state, lifecycle and clocks
None new expected. It reads the KnownPlace records and S2b-i's fields.

## Problem
Sleep, guild, adventure and town-centre targets still read the true map.

## Approach
Same as S2b-i: move each target to the known-place readers, with the owner-ruled fallback.

## Revert Path
Revert the slice PR.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
