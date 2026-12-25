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
1. Count first, in the daily batch's worlds: visits per body, how many give nothing, and how long quests stay held without being the current project.
2. The visit is weighed by what it can give: no pull when the guild has neither a quest the body has room for nor news it lacks. The scorer and the visit ask ONE shared question.
3. rpg-designer rules on the open questions below before code.

## Out of Scope
- The join (TCK-20261223-A-BODY-WITH-NO-ROOM-FOR-A-PROJECT-DOES-NOT-CHOOSE-THE-GUILD-JOIN).
- What a guild knows (TCK-20261217-GUILD-VEIN-RECORDS-FROM-MEMBER-REPORTS).

## Acceptance Criteria
- Real kernel, main as control: a body with two quests and the known lead does not go to the guild; one with room for a quest does; one that lacks a lead does.
- A body that ends a quest is drawn to the guild again.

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
- How long may a quest be held without work on it? Both quests (ticks 25 and 52) were still held at the last visit (tick 392), 340 ticks and more later. Why nothing comes of them is not diagnosed.
- With two quests and a fatigue project held, hunger below its escalation line wins the choice every 20 ticks (451 to 591; read in a first run whose file was overwritten, a rerun follows) and nothing starts, because a need is let past the cap only from that line on (divergence 2.137). The next best goal is not tried. Keep, or try the next one?

## Durable state, lifecycle and clocks
None expected.

## Problem
A person spends its choices on walks that bring nothing, and holds two of its three project places with quests it does not work on.

- The scorer asks whether the body has room for one more project. The visit's own project then takes that last place, so the visit finds no room for a quest (src/ai/goals/scorers.py, GuildNeedScorer; src/town/guild.py:64).
- The visit's news is a list of regions with veins; the body already knew the only one.
- From tick 92 the visit returns nothing each time, ends as COMPLETED after 1 to 14 ticks and is chosen again 40, later 20 ticks after.

## Approach
Count, ruling, one shared question.

## Revert Path
Revert the PR; no stored state changes.

## Implementation Notes
Probe and output: /data/vboxuser/tmp/kind-rerun (probe.py, old.jsonl, new.jsonl). One body in one world; how common it is is not measured.

## Test Summary

## Files Changed

## Completion Summary
