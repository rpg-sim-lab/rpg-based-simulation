---
status: historical
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261223-A-BODY-WITH-NO-ROOM-FOR-A-PROJECT-DOES-NOT-CHOOSE-THE-GUILD-JOIN
phase: done
date: 2026-12-23
tags: []
---

# TCK-20261223-A-BODY-WITH-NO-ROOM-FOR-A-PROJECT-DOES-NOT-CHOOSE-THE-GUILD-JOIN

## Title
A body with no room for another project does not choose the guild join it cannot start

## Status
DONE

## Tier
standard

## Type
bug

## Priority
P3

## Route
R2

## Estimate
files 3; src 3-10; layers 1

## Request Summary
Found by the independent src review of the guild fix (b26e82664), read and confirmed by rpg-planner-ubuntu on 2026-12-23. Not run; how often it happens is not measured. The defect is older than that fix.
- `GuildNeedScorer` (src/ai/goals/scorers.py) returns 0 when `has_project_capacity` is false. `GuildJoinScorer` (src/ai/goals/guild_join_scorer.py) has no such check.
- When the join wins at the cap, the gate in src/systems/strategic_systems/intelligence.py (about :1506) returns an empty update. The next best goal is not tried on that pass.

## Scope
1. Count first, over the gate worlds: strategic passes where `guild_join` wins and the capacity gate returns nothing, per body.
2. If any: `GuildJoinScorer` returns 0 without capacity, like the visit, unless the body already has a join project to continue.
3. Ask rpg-designer first whether a full body should drop something to join instead. Default: no, it waits.

## Out of Scope
- A general rule that the gate tries the next candidate (any goal can meet this gate; name it to rpg-designer, do not build it here).
- The join and visit values.

## Acceptance Criteria
- The count is in the ticket.
- A body at its cap with a suspended project resumes that project instead of doing nothing; a control shows the old behaviour.
- A body with a running join project still finishes it at the cap.
- Divergence, parity and ch04 or ch07 text follow the change.

## Related Tickets
- TCK-20261222-A-BODY-DRAWN-TO-A-GUILD-JOINS-IT-WHEN-THE-QUEST-VISIT-TIES
- TCK-20261222-A-GOAL-AIMED-AT-A-PLACE-WEIGHS-THE-BODYS-OWN-GIVE-UPS-THERE (another reason a winning join does nothing)
- TCK-20260921-COGNITION-CAPACITY-ENFORCEMENT-CONDITIONAL-ON-OTHER-UPDATES

overlap scan: by file text only (todos for the project cap), no duplicate; search_docs was not used because a measurement kit was running.

## Related Docs
- docs/mechanics/04_strategic_cognition.md
- docs/mechanics/07_social_political_dynamics.md

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261226-A-GOAL-WITH-NO-FREE-PLACE-IS-LEFT-OUT-BEFORE-THE-CHOICE/

## Related Code Areas
- src/ai/goals/guild_join_scorer.py, src/systems/strategic_systems/intelligence.py

## Assumptions / Open Questions
- Lands after the guild fix. If the count is 0 in every gate world, close with the count.

## Durable state, lifecycle and clocks
No new durable state.

## Problem
At its project cap a body can choose to join a guild, start nothing, and also not go back to the work it had paused.

## Approach
Count, ask rpg-designer, then give the join the visit's own capacity check.

## Revert Path
Revert the one commit.

## Implementation Notes
Closed by TCK-20261226-A-GOAL-WITH-NO-FREE-PLACE-IS-LEFT-OUT-BEFORE-THE-CHOICE (rpg-planner, 2026-12-26): the general rule it asks for replaces this ticket's scope 2 (and lifts its "Out of Scope" line on a general rule). No count was made, so acceptance criterion 1 is dropped. The join scorer is unchanged: the competition leaves the join out when no place is free.

## Test Summary
tests/mechanic_scenarios/test_guild_join_through_kernel.py: a full body leaves the join out and resumes its rest; it fails without the change.

## Files Changed
See TCK-20261226-A-GOAL-WITH-NO-FREE-PLACE-IS-LEFT-OUT-BEFORE-THE-CHOICE.

## Completion Summary
A body with no free place no longer chooses a guild join it cannot start.
