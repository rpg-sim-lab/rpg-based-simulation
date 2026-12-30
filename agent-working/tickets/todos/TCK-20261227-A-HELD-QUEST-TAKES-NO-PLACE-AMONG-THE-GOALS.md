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
P2

## Route
R3

## Estimate
files 14; src 1-50; layers 3

## Request Summary
Follow-up of #1443, asked by the lead's review. **Corrected on 2026-12-27:** the capacity formula (1 + mind // 5, cut by hunger and sleep debt) is written but nothing in src calls it (TCK-20261027-HUNGER-CAPACITY-DERIVATION-HAS-NO-LIVE-CALLER). Every body has the default three places. So today a held quest matters only to a body with three live projects: it then takes up no goal that needs a new project, the fight with its own quarry included, and the capacity trim may delete the suspended quest without an end.

Once the formula is connected most bodies have two places or one, and this becomes common. So this ticket lands before that connection. Order: this one, TCK-20261227-A-KINDS-MIND-COMES-FROM-ITS-SPECIES-DATA, then part 2 of TCK-20261027. All three before slice 6 of the cognition work.

## Scope
1. One live record with its own clock (`runs_own_clock`: a held quest now, a plan step later) stays outside the count and outside the trim, the way one hunger and one sleep project already do in `live_projects_in_the_trim`. Which one, when there are several: the current one, else the newest by `created_tick`, ties by id.
2. Starting a goal (`has_project_capacity` in the strategic pass and in the guild scorer) reads that count.
3. Taking a quest at the hall keeps the full count of live projects, so that a body with one place does not collect quests.
4. Rule and limit in the strategic cognition chapter; the known limit in #1443 is closed.

## Out of Scope
The numbers of the capacity formula, plans, a limit on how many quests a body holds.

## Acceptance Criteria
- [ ] Real kernel, two kinds of body with one place and a held hunt: the body walks to its quarry and takes up the fight; the control (the same record with the exemption switched off) does not.
- [ ] A body with one place, another project current still holds its quest after the trim, and goes back to it; the control loses it.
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
None open. The lead offered "no hunt for a body with one place" as the fallback; once the formula is connected that would shut out most people for part of each day, so the count is changed instead.

## Durable state, lifecycle and clocks
No new state. A held quest ends only by its own ends (done, paid, its deadline), never by the trim.

## Problem
A held quest blocks the fight it asks for, and can vanish without an end.

## Approach
Extend the exemption the needs already have; one function for the count.

## Revert Path
Revert the pull request; no migration.

## Implementation Notes
Count before this change (batch 52407962993 on 380d9b03a3, 12 worlds, seeds 42 and 43, 7,200 ticks each): 922 quests created, 885 taken, 892 finished. highland_traverse has none on both seeds; swamp_border_world finishes 30 of 37 and 30 of 34. This change should let taken quests lead, so read the same three numbers after it. From the replay records of the same batch: at least 740 of the finished quests were the goal of the moment when they were paid (the rest cannot be told from the coin). Median 32 ticks on the quest and 28 tiles; pursuit takes 0.9% of all goal time. Every quest was the same one, "Survey the Woods": it is the only quest with a progress rule below level 6, and nobody passes level 3.


## Test Summary

## Files Changed

## Completion Summary
