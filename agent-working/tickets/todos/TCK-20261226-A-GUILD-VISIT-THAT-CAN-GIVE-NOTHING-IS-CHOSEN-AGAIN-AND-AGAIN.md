---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261226-A-GUILD-VISIT-THAT-CAN-GIVE-NOTHING-IS-CHOSEN-AGAIN-AND-AGAIN
phase: open
date: 2026-12-26
tags: []
---

# TCK-20261226-A-GUILD-VISIT-THAT-CAN-GIVE-NOTHING-IS-CHOSEN-AGAIN-AND-AGAIN

## Title
A guild visit that can give nothing is chosen again and again

## Status
OPEN

## Tier
standard

## Type
bug

## Priority
P2

## Route
R3

## Estimate
files 5; src <60; layers 1

## Request Summary
Traced by codebase-implementer on 2026-12-26 on main 19770e06f and its parent (the same on both): crowded_frontier, seed 42, person 9, 600 ticks. The body goes to the guild 13 times by tick 392; the first two visits give a quest each, the last eleven give nothing.

## Scope
1. Count first, in the daily batch's worlds: visits per body and day, the share that gave nothing, and how often a pick was refused for lack of a place, by goal kind. The counts go to rpg-designer.
2. Ruled by rpg-designer, 2026-12-26 (read on main 19770e06f, nothing run). The visit pulls:
   - for a quest, only when the body holds no live quest and its other live projects number at most the limit minus 2, so that visit and quest both have a place. A running visit does not count against itself;
   - for news, when the body finished no visit in the last day (2,400 ticks, a value in guild_settings). The scorer does NOT read whether the guild has news, because the body cannot know. The time comes from the finished visit's ended_tick, so no new saved field; the plan confirms that a completed visit gets that stamp;
   - else not at all: score 0.
3. The visit applies the same quest rule through one shared question. A body holds at most ONE quest (a value in guild_settings): a stopgap until TCK-20261208-BODIES-PURSUE-THE-QUESTS-THEY-HOLD.

## Out of Scope
- The refused pick at the full limit: TCK-20261226-A-GOAL-WITH-NO-FREE-PLACE-IS-LEFT-OUT-BEFORE-THE-CHOICE.
- Giving a quest back after a time.
- The join (TCK-20261223-A-BODY-WITH-NO-ROOM-FOR-A-PROJECT-DOES-NOT-CHOOSE-THE-GUILD-JOIN).
- What a guild knows (TCK-20261217-GUILD-VEIN-RECORDS-FROM-MEMBER-REPORTS).

## Acceptance Criteria
Real kernel, main as control:
- With a quest in hand, no second visit within a day.
- A visit under way keeps its score when it holds the last place (today its score falls to 0 in the middle of the walk).
- A second quest is never given.
- A body without a quest and with room goes to the guild.

## Related Tickets
- TCK-20261208-BODIES-PURSUE-THE-QUESTS-THEY-HOLD (most likely why the two quests lie idle; no give-back rule before it is built, rpg-planner 2026-12-26)
- TCK-20261223-A-BODY-WITH-NO-ROOM-FOR-A-PROJECT-DOES-NOT-CHOOSE-THE-GUILD-JOIN
- TCK-20261207-GUILD-QUESTS-ARE-STORED-WITH-A-KIND-NO-GOAL-CAN-MATCH-AND-NEVER-BECOME-CURRENT (done)

## Related Docs
- docs/mechanics/04_strategic_cognition.md

## Related Stored Artifacts
None yet.

## Related Code Areas
- src/ai/goals/scorers.py (GuildNeedScorer), src/town/guild.py (GuildAction.visit), src/systems/strategic_systems/intelligence.py (the capacity gate)

## Assumptions / Open Questions
- Does a completed visit carry an ended_tick? The plan answers it.
- Both quests of the traced body (ticks 25 and 52) were still held at the last visit (tick 392); most likely because a quest never becomes the current project (TCK-20261208).

## Durable state, lifecycle and clocks
None expected.

## Problem
A person spends its choices on walks that bring nothing, and holds two of its three project places with quests it does not work on.

- The scorer asks whether the body has room for one more project. The visit's own project then takes that last place, so the visit finds no room for a quest (src/ai/goals/scorers.py, GuildNeedScorer; src/town/guild.py:64).
- The visit's news is a list of regions with veins; the body already knew the only one.
- From tick 92 the visit returns nothing each time, ends as COMPLETED after 1 to 14 ticks and is chosen again 40, later 20 ticks after.

## Approach
Count, plan to rpg-planner, one shared question. After recover, unless the plan gives a reason to go earlier.

## Revert Path
Revert the PR; no stored state changes.

## Implementation Notes
Probe and output: /data/vboxuser/tmp/kind-rerun (probe.py, old.jsonl, new.jsonl). One body in one world; how common it is is not measured.

## Test Summary

## Files Changed

## Completion Summary
