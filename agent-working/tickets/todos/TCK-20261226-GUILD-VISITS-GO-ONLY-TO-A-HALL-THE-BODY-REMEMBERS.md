---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261226-GUILD-VISITS-GO-ONLY-TO-A-HALL-THE-BODY-REMEMBERS
phase: open
date: 2026-12-26
tags: []
---

# TCK-20261226-GUILD-VISITS-GO-ONLY-TO-A-HALL-THE-BODY-REMEMBERS

## Title
A guild visit goes only to a hall the body remembers (M1 item 4, slice S2b-ii PR B, visit row)

## Status
OPEN

## Tier
standard

## Type
feature

## Priority
P2

## Route
R3

## Estimate
files 5; src 1-150; layers 2

## Request Summary
PR B of the three in plan v2 (agent-working/stored_artifacts/TCK-20261210-SLEEP-GUILD-AND-ADVENTURE-TARGETS-COME-FROM-KNOWN-PLACES/plan.md), cut from TCK-20261210-SLEEP-GUILD-AND-ADVENTURE-TARGETS-COME-FROM-KNOWN-PLACES when that ticket was narrowed to PR A. The plan and its design-fit reply are approved: do not re-plan.

Cut from TCK-20261226-GUILD-TARGETS-COME-FROM-KNOWN-HALLS on 2026-12-26 (rpg-planner), which builds the sign holder, `sign_serves` and the MEMBERSHIP refusal. Start only when that ticket, TCK-20261226-QUESTS-CAN-BE-DONE-AND-ARE-PAID and TCK-20261208-BODIES-PURSUE-THE-QUESTS-THEY-HOLD are on main: the last two rewrite the visit scorer.

## Scope
- The guild visit scorer picks its hall with `known_building_of_kind(.., "town_hall", MEMBERSHIP)` and `sign_serves`, with the remembered position as the objective's position.
- A visit project that reaches a hall that does not serve the body writes the MEMBERSHIP refusal and ends.

## Out of Scope
- PR A (beds, gone places) and PR C (town).

## Acceptance Criteria
- [ ] Guild visit sets out only for a hall the body remembers; with none there is no goal.
- [ ] A remembered hall whose sign does not serve the body is not set out for; one taken over unseen is walked to once, refused and skipped inside the recheck window.
- [ ] The guild visit row leaves the true-map allow-list.
- [ ] Bible 04 matches.

## Related Tickets
- TCK-20261226-GUILD-TARGETS-COME-FROM-KNOWN-HALLS (the join half; goes first)
- TCK-20261210-SLEEP-GUILD-AND-ADVENTURE-TARGETS-COME-FROM-KNOWN-PLACES (PR A, done)
- TCK-20261226-TOWN-TARGETS-COME-FROM-KNOWN-PLACES (PR C; uses `sign_serves`)

## Related Docs
- docs/mechanics/04_strategic_cognition.md

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20261210-SLEEP-GUILD-AND-ADVENTURE-TARGETS-COME-FROM-KNOWN-PLACES/plan.md
- agent-working/stored_artifacts/TCK-20261210-SLEEP-GUILD-AND-ADVENTURE-TARGETS-COME-FROM-KNOWN-PLACES/design_fit_reply.md

## Related Code Areas
- src/ai/goals/scorers.py, src/ai/goals/guild_join_scorer.py, src/engine/known_places.py, src/engine/serves.py, src/core/cognition.py, src/engine/checkpoint_fields.py

## Assumptions / Open Questions
- agent-working/stored_artifacts/TCK-20261210-SLEEP-GUILD-AND-ADVENTURE-TARGETS-COME-FROM-KNOWN-PLACES/design_fit_reply.md, last paragraph: the holder has one writer; "holder not known" and "held by nobody" answering alike is said in the field's text.
- Plan section "The sign remembers the holder" says to confirm in code that a changed holder counts as a changed sign.
- Line numbers: re-check against main at start (plan section "Re-checked against 19770e06f").

## Durable state, lifecycle and clocks
`PlaceSign.holder` (new typed field, written by perception, arrival and start knowledge, refreshed on the next sight) and the `membership` purpose of `KnownPlace.refusals` (expires after `place_recheck_ticks`).

## Problem
Guild join and guild visit still pick the nearest hall on the true map.

## Approach
Pick the hall from known places with one rule for all kinds (`sign_serves`); learn a membership refusal at the door.

## Revert Path
Revert the PR. A checkpoint written with the new field is refused by the older code.

## Implementation Notes
**2026-12-28, rpg-planner (old tickets sorted for the creature-building milestone, owner #1093 8142389065): priority P1 -> P2.** Paused by the planner with known places B and C. Its blockers are all done. Keep in mind: The guild-need lookup from M1-PLACES-ARE-FOUND.

## Test Summary

## Files Changed

## Completion Summary
