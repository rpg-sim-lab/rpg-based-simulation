---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261227-A-HELD-QUEST-TAKES-NO-PLACE-AMONG-THE-GOALS
phase: open
date: 2026-12-27
tags: [cognition]
---

# TCK-20261227-A-HELD-QUEST-TAKES-NO-PLACE-AMONG-THE-GOALS

## Title
One held quest takes no place among a body's goals, and the trim never drops it

## Status
OPEN

## Tier
standard

## Type
bug

## Priority
P1

## Route
R3

## Estimate
files 9; src 1-50; layers 2

## Request Summary
Follow-up of #1443, asked by the lead's review. A body's places for projects are 1 + mind // 5, times 0.8 above hunger or sleep debt 40, times 0.5 above 70, at least 1. Compiled people carry the default mind (intelligence 5, wisdom 5; read from the code, not counted in a world), so they have two places, and ONE for a good part of every day. With a quest held in that one place:
- the body takes up no goal that needs a new project, the fight with its own quarry included;
- with another project current, the capacity trim deletes the suspended quest without an end, as soon as hunger passes 40.

## Scope
1. One live record with its own clock (`runs_own_clock`: a held quest now, a plan step later) stays outside the count and outside the trim, the way one hunger and one sleep project already do in `live_projects_in_the_trim`. Which one, when there are several: the current one, else the newest by `created_tick`, ties by id.
2. Starting a goal (`has_project_capacity` in the strategic pass and in the guild scorer) reads that count.
3. Taking a quest at the hall keeps the full count of live projects, so that a body with one place does not collect quests.
4. Rule and limit in the strategic cognition chapter; the known limit in #1443 is closed.

## Out of Scope
The numbers of the capacity formula, plans, a limit on how many quests a body holds.

## Acceptance Criteria
- [ ] Real kernel, two kinds of body with one place and a held hunt: the body walks to its quarry and takes up the fight; the control (the same record as a plain project) does not.
- [ ] A body with one place, another project current and hunger above 40 still holds its quest after the trim, and goes back to it; the control loses it.
- [ ] A body with one place that holds a quest is offered no second one.
- [ ] A body with no quest behaves as before.

## Related Tickets
- TCK-20261208-BODIES-PURSUE-THE-QUESTS-THEY-HOLD (#1443, first)
- TCK-20261227-A-GOAL-NAMES-THE-RECORD-IT-PURSUES
- TCK-20261207-COGNITION-C2-PLANS-PAUSE-FOR-PRESSING-NEEDS-AND-RESUME-AT-THEIR-STEP (review finding 2)

## Related Docs
- docs/mechanics/04_strategic_cognition.md

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20261207-COGNITION-C2-PLANS-PAUSE-FOR-PRESSING-NEEDS-AND-RESUME-AT-THEIR-STEP/design_fit_review.md

## Related Code Areas
src/core/strategic.py; src/systems/strategic_systems/intelligence.py; src/systems/strategic_systems/detour.py; src/engine/pipeline_phases/capacity_enforcement.py; src/town/quest_offer.py; src/ai/goals/scorers.py

## Assumptions / Open Questions
None open. The lead offered "no hunt for a body with one place" as the fallback; that would shut out most people for part of each day, so the count is changed instead.

## Durable state, lifecycle and clocks
No new state. A held quest ends only by its own ends (done, paid, its deadline), never by the trim.

## Problem
A held quest blocks the fight it asks for, and can vanish without an end.

## Approach
Extend the exemption the needs already have; one function for the count.

## Revert Path
Revert the pull request; no migration.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
