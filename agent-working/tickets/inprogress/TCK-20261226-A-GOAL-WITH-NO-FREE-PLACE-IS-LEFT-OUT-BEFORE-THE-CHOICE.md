---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261226-A-GOAL-WITH-NO-FREE-PLACE-IS-LEFT-OUT-BEFORE-THE-CHOICE
phase: inprogress
date: 2026-12-26
tags: []
---

# TCK-20261226-A-GOAL-WITH-NO-FREE-PLACE-IS-LEFT-OUT-BEFORE-THE-CHOICE

## Title
A goal with no free place is left out before the choice

## Status
INPROGRESS

## Tier
standard

## Type
bug

## Priority
P2

## Route
R3

## Estimate
files 5; src <100; layers 1

## Request Summary
When a body holds as many projects as it may, a goal that needs a new place can still win the choice. It is then refused and the whole pass is lost: the next best goal is not tried. Seen by codebase-implementer on main 19770e06f (crowded_frontier, seed 42, person 9: hunger below its escalation line won every 20 ticks from tick 451 to 591 and nothing started; read in a run whose file was overwritten, a rerun follows) and read before for the guild join. Ruled by rpg-designer on 2026-12-26 (read, nothing run).

## Scope
1. Before the pick, leave out every goal that would need a new place when none is free. A goal stays in when it has a live record of its kind or is an escalated need.
2. The next goal still needs the winner floor of 20 and the normal margin over the current project. Nothing is evicted; when none fits, the current project stays.
3. The trace names the goal that was left out and why ("no free place").
4. Same spot: a refused pick today returns only the boredom change and drops that pass's cleanup of exhausted leads. Carry it along.

## Out of Scope
- The guild visit's own pull: TCK-20261226-A-GUILD-VISIT-THAT-CAN-GIVE-NOTHING-IS-CHOSEN-AGAIN-AND-AGAIN.
- The limit itself, and any eviction.

## Acceptance Criteria
Real kernel, a person and a non-person kind, main as control:
- Limit full: the next goal that fits is taken.
- Limit full: a weaker goal that fits does not interrupt the current project.
- An escalated need is still let in.
- The cleanup of exhausted leads happens on such a pass.

## Related Tickets
- TCK-20261226-A-GUILD-VISIT-THAT-CAN-GIVE-NOTHING-IS-CHOSEN-AGAIN-AND-AGAIN (its count covers this one too)
- TCK-20261223-A-BODY-WITH-NO-ROOM-FOR-A-PROJECT-DOES-NOT-CHOOSE-THE-GUILD-JOIN (its scope 2 is covered by this rule; decide at the plan whether it closes here)
- TCK-20261020-A-ESCALATED-NEED-IS-NEVER-REFUSED-FOR-CAPACITY (done, divergence 2.137)

## Related Docs
- docs/mechanics/04_strategic_cognition.md ("Project Capacity Counts Live Projects")

## Related Stored Artifacts
None yet.

## Related Code Areas
- src/systems/strategic_systems/intelligence.py (the capacity gate), src/ai/goals/escalation.py

## Assumptions / Open Questions
None open.

## Durable state, lifecycle and clocks
None. The trace gets one more reason.

## Problem
A body whose places are full can choose, pass after pass, something it cannot start, and does nothing else instead.

## Approach
Plan to rpg-planner. After u24's own-land PR, which changes intelligence.py too.

## Revert Path
Revert the PR; no stored state changes.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
