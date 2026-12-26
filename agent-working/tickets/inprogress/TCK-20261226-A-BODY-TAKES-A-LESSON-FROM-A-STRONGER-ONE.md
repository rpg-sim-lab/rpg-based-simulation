---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261226-A-BODY-TAKES-A-LESSON-FROM-A-STRONGER-ONE
phase: open
date: 2026-12-26
tags: [cognition]
---

# TCK-20261226-A-BODY-TAKES-A-LESSON-FROM-A-STRONGER-ONE

## Title
A body takes a lesson from a stronger one

## Status
INPROGRESS

## Tier
standard

## Type
feature

## Priority
P1

## Route
R2

## Estimate
files 9; src M; layers 3

## Request Summary
There is a TRAIN action, but nothing starts it, and it teaches a recipe, not strength. Owner decision #1093 8086210617 (2026-12-26): no ambition ships until a body has three really different ways to pursue it. Design: rpg-designer's page "Three ways per aim" (2026-12-26), kept in this ticket's Scope as far as it binds. Code facts were read on b62a4b05f, nothing run.

## Scope
1. A scored goal: the larger of duty and aggression, times how far the body is below the teacher.
2. The teacher is a body it perceives now that can be asked (awake, not lodged, in no fight), is not hostile, understands it and is at least one level above; no trainer role. Willing means not hostile and the price paid; there is no answer decision. A price in data is paid to the teacher.
3. One lesson a day, never above one level below the teacher, one plain amount of experience in data (owner, 2026-12-26: use simple).
4. The day of the last lesson is a durable fact: design-fit review on the plan.
5. The existing TRAIN act is left for recipes.

## Out of Scope
Teaching skills. Any formula for the amount. Making the errand step (TCK-20261225-A-BODY-CAN-SET-OUT-FOR-A-PLACE-IT-KNOWS-OR-HAS-HEARD-OF) or copying it. Ambitions and plans. Anything elaborate on experience or levels: the owner reworks the levelling system soon.

## Acceptance Criteria
- [ ] Real kernel, default flags, two kinds or more: a weaker body walks to a stronger one, pays and gains; the second lesson on the same day is refused; a body never reaches the teacher's level by lessons (a level caused by same-tick fight XP is accepted); the control without coin gets no lesson.

## Related Tickets
- TCK-20261225-A-BODY-CAN-SET-OUT-FOR-A-PLACE-IT-KNOWS-OR-HAS-HEARD-OF

## Related Docs
- docs/plans/systemic_world/cognition_milestone_design.md

## Related Stored Artifacts
None yet.

## Related Code Areas
src/engine/domain/core_actions.py, src/ai/goals/

## Assumptions / Open Questions
Values are first values in data; no tuning run. No seeded levels, so day 1 has no lesson.

PR Watch: a lesson counts as a way once the daily batch shows lessons (accepted LESSON transfers per world per day); 0 everywhere means not yet a way.

The `ErrandSearch` -> `ErrandBrief` rename waits for search B and news on main (rpg-planner).

## Durable state, lifecycle and clocks
No new record and no new field. The day of the last lesson is the transfer's `transaction_id` `lesson:{student}:{tick // TICKS_PER_DAY}` in `processed_transaction_ids` (not pruned; any future pruning must keep the current day's ids). The errand's time limit is the existing brief's `until_tick` (`ErrandSearch`, old name kept). The rest after an end is read from the ended project records.

## Problem
There is a TRAIN action, but nothing starts it, and it teaches a recipe, not strength.

## Approach
As in Scope; the plan decides the code.

## Revert Path
Revert the pull request; no migration.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
