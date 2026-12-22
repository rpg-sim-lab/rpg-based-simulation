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
Fix the defect found by TCK-20261222-NO-BODY-JOINS-A-GUILD-IN-ANY-MEASURED-SIMQ-RUN-FIND-THE-CAUSE. Child of TCK-20261109-M1-THE-HERO-IS-WORK-AND-THE-GUILD-IS-MEMBERSHIP. The design is ruled (rpg-designer, C, 2026-12-22). BLOCKED: the code waits for a landing window.

## Scope
rpg-designer ruled C (a utility changes) on 2026-12-22.
- `join_utility` 25 -> 26.0 in data/content/strategy/guild_settings.yaml.
- The visit's literal 25.0 moves from src into guild_settings.yaml beside it.
- A load check: join > visit, else the content fails to load with a clear message.
- No general tie rule.
- Text: the `GuildNeedScorer` docstring, the feature_flags.py comment, parity docs/parity_ledger/strategic_cognition.yaml (about line 3295) and the tests/unit/worldassembly/test_corpus_diversity.py comments that say the flag is OFF.

Rejected:
- A (the join comes first on a tie) and B (the visit scores 0 until the body is a member): the order would still rest on a kind name, and only on an exact tie, which boredom can break by accident.

The PR for this change discloses that the join is now chosen first however far the hall is (230 tiles in frontier_marches), and that 26 also beats any goal scoring between 25 and 26. The change is behaviour and content: it needs a divergence entry, parity SOC-282, the ch07 limits line, and its tuning-literal rows go to rpg-planner-ubuntu.

## Out of Scope
Open points from the diagnosis, listed so they are not lost:
1. Whether a full run joins with the quest flag OFF (not measured).
2. Why some eligible bodies rarely compete (unit_selfmodel_pilot: 2 and 4 competitions in 1000 ticks; crowded_frontier body 33: 8 in 2000, all won by combat_engage).

Not a gap: generated_frontier_3_42, simq_scale_stress_seed42 and swamp_border_world do not list `hero_adventurers`, so their eligible bodies have no guild, which is correct by G7; frontier_marches has one eligible body 230 tiles from its hall.

## Acceptance Criteria
- The strict xfail in tests/mechanic_scenarios/test_guild_join_through_kernel.py is removed and the case passes with the flag ON.
- A full crowded_frontier run records a join, or this ticket states why not.
- The two stale texts are corrected: the `GuildNeedScorer` docstring (src/ai/goals/scorers.py) and the `ENABLE_GUILD_QUEST_GENERATION` comment (src/domains/optimization/feature_flags.py).
- With the quest flag ON, an eligible hero joins, then goes on visiting.
- A hero whose hall cannot be reached still visits; the join does not starve visits.
- A world without a guild is unchanged.
- The load check fails on join <= visit.
- Before the code, checked by reading and answered in this ticket: can a factor that applies to only one of the two (boredom, continuation, capacity) still put the visit above 26?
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
- Open: whether a one-sided factor can still put the visit above 26 (see Acceptance Criteria).
- This is a behaviour PR; it waits for a landing window.

## Durable state, lifecycle and clocks
No record is added; two utility values live in content.

## Problem
With `ENABLE_GUILD_QUEST_GENERATION` ON (the kernel's default) the quest visit and the join both score 25.0 (src/ai/goals/guild_join_scorer.py:32), and name order decides: `guild` sorts before `guild_join`. The visit won an exact tie with the join 35 times in crowded_frontier (bodies 31, 32) and 23 times in unit_selfmodel_pilot (bodies 15, 14).

## Approach
Raise the join above the visit in content and check the order at load. Waits for a landing window.

## Revert Path
Revert the fix commit and restore the strict xfail.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
