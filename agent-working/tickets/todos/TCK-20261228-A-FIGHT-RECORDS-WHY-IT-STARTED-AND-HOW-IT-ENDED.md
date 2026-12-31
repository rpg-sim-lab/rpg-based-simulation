---
status: active
layer: observability
authority: P1
audience: agent
ticket_id: TCK-20261228-A-FIGHT-RECORDS-WHY-IT-STARTED-AND-HOW-IT-ENDED
phase: open
date: 2026-12-28
tags: [combat, observability]
---

# TCK-20261228-A-FIGHT-RECORDS-WHY-IT-STARTED-AND-HOW-IT-ENDED

## Title
A fight records why it started and how it ended, and a failed act that is tried again is recorded

## Status
OPEN

## Tier
standard

## Type
feature

## Priority
P2

## Route
R2

## Estimate
files 6; src 20-80; layers 2

## Request Summary
Owner approved the one simulation plan on 2026-12-28 (#1093 8152485659). Point 8. Events for the start and the end of a fight exist already; what they carry of the reason and the outcome is checked at the plan and only the missing part is added.

## Scope
1. The start names its reason in fixed words: hunts to eat, was hit, helps its own, hostile kind, defends its land or young, chosen target of an errand.
2. The end names its outcome: one died, one fled and got away, both left, stopped by something else.
3. An act that failed and is tried again at the same place records that once per repeat, with the reason of the failure.
4. The daily report shows fight starts per 100 creature-days, by reason. testing-planner owns the report; it gets the record and the wording.
- One function returns why a body has a reason against another (hit it, enemy, prey, its side's attacker). The event reads it, and `side_is_only_reason` becomes a question to it, so no reason is worked out twice (design check of the own-side change, 2026-12-29).

## Out of Scope
- Any change of who fights.
- Scores: a weight row or an unscored reason, no tuning.

## Acceptance Criteria
- Unit tests for each reason and each outcome.
- Real-kernel scene with at least two kinds, a final result and a control.
- Fewer fights and fewer creatures can be told apart in one daily report.

## Related Tickets
- TCK-20261226-A-GUILD-VISIT-THAT-CAN-GIVE-NOTHING-IS-CHOSEN-AGAIN-AND-AGAIN
- TCK-20261228-A-KINDS-BLUEPRINT-LISTS-WHO-IT-IS-HOSTILE-TO

## Related Docs
- docs/plans/systemic_world/simulation_master_plan.md (milestone 1)

## Related Stored Artifacts
None yet.

## Related Code Areas
- src/observability/
- src/domains/combat_engagement/

## Assumptions / Open Questions
- The record for the viewer never informs a creature.
- If the daily report needs its own change, it is testing-planner's ticket.

## Durable state, lifecycle and clocks
Events only; no state a decision reads.

## Problem
Fewer fights can mean wiser creatures or an empty wild; today the report cannot tell.

## Approach
Extend the two events that exist; one new event for the repeated failure.

## Revert Path
Revert the PR.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
