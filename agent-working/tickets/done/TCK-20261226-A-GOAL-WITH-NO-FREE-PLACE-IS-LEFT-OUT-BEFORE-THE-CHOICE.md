---
status: historical
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261226-A-GOAL-WITH-NO-FREE-PLACE-IS-LEFT-OUT-BEFORE-THE-CHOICE
phase: done
date: 2026-12-26
tags: []
---

# TCK-20261226-A-GOAL-WITH-NO-FREE-PLACE-IS-LEFT-OUT-BEFORE-THE-CHOICE

## Title
A goal with no free place is left out before the choice

## Status
DONE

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
- TCK-20261226-A-SUSPENDED-PROJECT-IS-RESUMED-WITHOUT-A-MARGIN-OVER-THE-CURRENT-ONE (filed, P3)
- TCK-20261226-THE-SWITCH-CHECK-COMPARES-RAW-SCORES-ACROSS-TWO-SCORE-SCALES (filed, P2)
- TCK-20261028-MAPPED-GOAL-KINDS-NEVER-MATCH-THEIR-OWN-PROJECT-RECORDS (note added)

## Related Docs
- docs/mechanics/04_strategic_cognition.md ("No Free Place")
- docs/observability/goal_choice_trace_contract.md
- docs/engine/known_limitations.md 1.9

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261226-A-GOAL-WITH-NO-FREE-PLACE-IS-LEFT-OUT-BEFORE-THE-CHOICE/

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
- The competition leaves a goal out before the pick (`needs_a_new_place`); the capacity check after the pick is deleted.
- Rulings of rpg-planner (2026-12-26): a goal picked because a higher one was left out resumes its suspended record only through the switch check; a ProjectKind current project goes on when a goal it serves comes up (`current_project_serves`), with an escalated need still tried; new trace outcomes `no_free_place` and `served_by_current`.
- `GuildNeedScorer` keeps its own capacity check (left: that scorer is being rewritten).
- Divergence row, number at the milestone: "With every project place taken, the competition leaves out goals that would need a new place before the pick (was: the winner was refused after it and the pass did nothing)". Verification: tests/integration/strategic/test_a_goal_with_no_free_place_is_left_out_before_the_choice.py.

## Test Summary
- tests/integration/strategic/test_a_goal_with_no_free_place_is_left_out_before_the_choice.py: real kernel, human and wolf; the margin and cleanup rows fail without the change.
- tests/mechanic_scenarios/test_guild_join_through_kernel.py: the full-places row (fails without the change).
- Unit: tests/unit/strategic/test_current_project_keeps_live_score.py, tests/unit/observability/test_goal_choice_trace.py. Guards and trace kernel test pass; tests/unit/tools passes.
- The escalated-need scene passes without the change too: it guards the admission, it is not evidence of the fix.

## Files Changed
src/systems/strategic_systems/intelligence.py, src/ai/goals/live_record_route.py, src/core/active_goal_choice_trace.py, src/observability/cognition/goal_choice_trace.py and its writer; tests and docs as above.

## Completion Summary
A body with every project place taken now takes the next goal that fits, or goes on with its project, and keeps its lead cleanup.
