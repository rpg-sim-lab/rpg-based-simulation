---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261226-TOWN-TARGETS-COME-FROM-KNOWN-PLACES
phase: open
date: 2026-12-26
tags: []
---

# TCK-20261226-TOWN-TARGETS-COME-FROM-KNOWN-PLACES

## Title
Town, retreat, blocker and adventure-ask targets come from the remembered town (M1 item 4, slice S2b-ii PR C)

## Status
OPEN

## Tier
standard

## Type
feature

## Priority
P2

## Route
R2

## Estimate
files 10; src 1-150; layers 2

## Request Summary
PR C of the three in plan v2 (agent-working/stored_artifacts/TCK-20261210-SLEEP-GUILD-AND-ADVENTURE-TARGETS-COME-FROM-KNOWN-PLACES/plan.md), cut from TCK-20261210-SLEEP-GUILD-AND-ADVENTURE-TARGETS-COME-FROM-KNOWN-PLACES when that ticket was narrowed to PR A. It removes the last true-map decision reads. The plan and its design-fit reply are approved: do not re-plan.

## Scope
As written in agent-working/stored_artifacts/TCK-20261210-SLEEP-GUILD-AND-ADVENTURE-TARGETS-COME-FROM-KNOWN-PLACES/plan.md:
- "Three PRs", row C (allow-list 4 to 0: town, retreat, blocker, adventure ask).
- "Rows": town, retreat, blocker, adventure ask, and the paragraph "The town".
- "A place that is gone" is PR A's and is already built.
- "Tests": the goblin and wolf retreat case; the hunger rows.
- "Re-checked against 19770e06f": the retreat scorer changed on main, and the measured wolf blocker case.

## Out of Scope
- PR A (beds, gone places) and PR B (halls).
- Writing a home for a body at compile (plan, "The town").

## Acceptance Criteria
- [ ] Town, retreat, blocker and adventure-ask targets come from the plan's town rule or the stated fallback; a body that knows none makes no goal (retreat: tactical flight acts).
- [ ] The true-map allow-list test prints 0 remaining S2B_II entries, and F2 = 0 on the own-job.
- [ ] Gate-world digest moves and the hunger rows are watched in the daily world review after merge (#1093 8024911069). Pin and expectation changes are asked first.
- [ ] Bible 04, the parity rows and mechanisms.yaml match.

## Related Tickets
- TCK-20261210-SLEEP-GUILD-AND-ADVENTURE-TARGETS-COME-FROM-KNOWN-PLACES (PR A, done)
- TCK-20261226-GUILD-TARGETS-COME-FROM-KNOWN-HALLS (PR B; supplies `sign_serves`, so it goes first)
- TCK-20261117-MATERIAL-AND-PARTNER-BLOCKERS-NAME-A-SUBJECT-NOTHING-CAN-MATCH (the unmatched blocker stays)

## Related Docs
- docs/mechanics/04_strategic_cognition.md

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20261210-SLEEP-GUILD-AND-ADVENTURE-TARGETS-COME-FROM-KNOWN-PLACES/plan.md
- agent-working/stored_artifacts/TCK-20261210-SLEEP-GUILD-AND-ADVENTURE-TARGETS-COME-FROM-KNOWN-PLACES/design_fit_reply.md

## Related Code Areas
- src/ai/goals/scorers.py, src/ai/goals/adventure_scorer.py, src/engine/known_places.py

## Assumptions / Open Questions
- Retreat does not test whether the way leads past the threat (ruled, plan "Retreat and the threat").
- The retreat scorer now bids `flee_bid` on main; re-read it before the change.

## Durable state, lifecycle and clocks
No new record or field: reads `KnownPlace`, `PlaceSign.holder` (PR B), `strategic.home_region_id` and `navigation.home_position`.

## Problem
Town, retreat, blocker and adventure-ask targets still read `state.town_center` from the true map.

## Approach
One town rule over known places: the home settlement's remembered building, else the nearest remembered settlement building whose sign serves the body, else nothing.

## Revert Path
Revert the PR; no saved field is added.

## Implementation Notes
**2026-12-28, rpg-planner (old tickets sorted for the creature-building milestone, owner #1093 8142389065): priority P1 -> P2.** Parked. Town targets are parked by the owner. Keep in mind: Takes in 9.

## Test Summary

## Files Changed

## Completion Summary
