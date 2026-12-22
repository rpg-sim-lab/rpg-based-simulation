---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261222-A-BODY-DRAWN-TO-A-GUILD-JOINS-IT-WHEN-THE-QUEST-VISIT-TIES
phase: open
date: 2026-12-22
tags: [cognition, social]
---

# TCK-20261222-A-BODY-DRAWN-TO-A-GUILD-JOINS-IT-WHEN-THE-QUEST-VISIT-TIES

## Title
A body drawn to a guild joins it when the quest visit ties

## Status
BLOCKED

## Tier
standard

## Type
bug

## Priority
P1

## Route
R2

## Estimate
files 6; src <=50; layers 1

## Request Summary
Fix the defect found by TCK-20261222-NO-BODY-JOINS-A-GUILD-IN-ANY-MEASURED-SIMQ-RUN-FIND-THE-CAUSE. Child of TCK-20261109-M1-THE-HERO-IS-WORK-AND-THE-GUILD-IS-MEMBERSHIP. BLOCKED on rpg-designer's choice between the options below.

## Scope
The fix that rpg-planner rules, one of:
- A: the join comes first on a tie.
- B: the quest visit scores 0 until the body is a member.
- C: a utility changes (rpg-designer's question).

This ticket does not pick one.

## Out of Scope
Open points from the diagnosis, listed so they are not lost:
1. Whether a full run joins with the quest flag OFF (not measured).
2. Why some eligible bodies rarely compete (unit_selfmodel_pilot: 2 and 4 competitions in 1000 ticks; crowded_frontier body 33: 8 in 2000, all won by combat_engage).

Not a gap: generated_frontier_3_42, simq_scale_stress_seed42 and swamp_border_world do not list `hero_adventurers`, so their eligible bodies have no guild, which is correct by G7; frontier_marches has one eligible body 230 tiles from its hall.

## Acceptance Criteria
- The strict xfail in tests/mechanic_scenarios/test_guild_join_through_kernel.py is removed and the case passes with the flag ON.
- A full crowded_frontier run records a join, or this ticket states why not.
- The two stale texts are corrected: the `GuildNeedScorer` docstring (src/ai/goals/scorers.py) and the `ENABLE_GUILD_QUEST_GENERATION` comment (src/domains/optimization/feature_flags.py).
- The limits lines in ch07 section 7, divergence 2.280 and SOC-282 are updated.

## Related Tickets
- TCK-20261222-NO-BODY-JOINS-A-GUILD-IN-ANY-MEASURED-SIMQ-RUN-FIND-THE-CAUSE (diagnosis, done)
- TCK-20261109-M1-THE-HERO-IS-WORK-AND-THE-GUILD-IS-MEMBERSHIP (parent)

## Related Docs
- docs/mechanics/07_social_political_dynamics.md
- docs/guidelines/intentional_divergences.md (2.280)

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20261222-NO-BODY-JOINS-A-GUILD-IN-ANY-MEASURED-SIMQ-RUN-FIND-THE-CAUSE/

## Related Code Areas
- src/ai/goals/guild_join_scorer.py, src/ai/goals/scorers.py
- src/core/strategic.py (GoalKind tie order), src/systems/strategic_systems/intelligence.py

## Assumptions / Open Questions
- Which option: rpg-designer (rpg-planner recommends A).
- This is a behaviour PR; it waits for a landing window.

## Durable state, lifecycle and clocks
Not known until the option is ruled; none of A, B or C is expected to add a record.

## Problem
With `ENABLE_GUILD_QUEST_GENERATION` ON (the kernel's default) the quest visit and the join both score 25.0 (src/ai/goals/guild_join_scorer.py:32), and name order decides: `guild` sorts before `guild_join`. The visit won an exact tie with the join 35 times in crowded_frontier (bodies 31, 32) and 23 times in unit_selfmodel_pilot (bodies 15, 14).

## Approach
Waits for the ruling.

## Revert Path
Revert the fix commit and restore the strict xfail.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
