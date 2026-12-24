---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261224-A-LODGED-BODY-STAYS-IN-BED-WITH-A-PRESSING-HUNGER-AND-AN-OPEN-WAY-TO-FOOD
phase: open
date: 2026-12-24
tags: []
---

# TCK-20261224-A-LODGED-BODY-STAYS-IN-BED-WITH-A-PRESSING-HUNGER-AND-AN-OPEN-WAY-TO-FOOD

## Title
A lodged body stays in bed with a pressing hunger and an open way to food

## Status
OPEN

## Tier
standard

## Type
bug

## Priority
P1

## Route
R2

## Estimate
files 4; src under 40 lines; layers 2

## Request Summary
Found while writing a kernel case for TCK-20261122-A-RESOLVED-OBJECTIVE-PULLS-A-FLEEING-SUBJECT-BACK-TOWARD-IT (#1276 review item 4, rpg-planner 2026-12-24). It predates that change: origin/main 367ccc237 does the same.

## Scope
A lodged body woken by a hunger past the SURV-07 onset, with a way to food open, leaves its bed to eat. Find why it does not (cause not traced).

## Out of Scope
The flight hold and the scored brain.

## Acceptance Criteria
1. Through the real kernel, a lodged body with a pressing hunger and an open way to food gets up, walks to the food and eats, at an inn and at a home, for at least two kinds. Control: below the hunger onset it stays in bed. Control: with no known food and no gold it stays in bed.
2. A held sleep ends for a walk to a known way, not for a SEARCH: a body with no known food sleeps on to rested and searches after (rpg-planner 2026-12-25; the goblin no-food collapsed body equals main over 1,000 ticks).

Cut 2026-12-25 (rpg-planner): "and returns; the rest project completes once" was removed. Going back to the rest is decided by how the next goal is chosen, not by getting up (rows in the filed ticket): TCK-20261225-A-LODGER-THAT-GOT-UP-TO-EAT-DOES-NOT-GO-BACK-TO-ITS-REST. A body that gets up to eat may lose the rest of its paid night.

Only lodged bodies were affected: a human resting rough already got up on the unfixed code.

## Related Tickets
- TCK-20261122-A-RESOLVED-OBJECTIVE-PULLS-A-FLEEING-SUBJECT-BACK-TOWARD-IT
- TCK-20261011-HUNGER-WAKES-A-SLEEPER

## Related Docs
- docs/mechanics/04_strategic_cognition.md section 1
- docs/guidelines/intentional_divergences.md 2.115, 2.155

## Related Stored Artifacts
Reproduction: commit bd8c4e736 (in #1276's history), cases test_a_lodger_leaving_unrested_to_eat_walks_back_to_that_bed and its control, in tests/mechanic_scenarios/test_decided_flight_holds_and_resolved_goals_do_not_pull.py.

## Related Code Areas
- src/engine/scheduler.py (_is_need_woken), src/engine/lodging.py, src/engine/tactical_objective.py

## Assumptions / Open Questions
The way to food is read as open because the control (rested) ate from the same bush. Whether the unrested body's hunger objective has a step is not traced.

## Durable state, lifecycle and clocks
Not decided; existing project and objective records are involved.

## Problem
Staging: a hero (gold 100) lodged at a home with a bed and no meal, one known berry bush 6 tiles south, hunger set to 70 in bed, sleep debt 40. Trace, the same at bd8c4e736 (q403) and on main (q404):
- t3: lodged, REST, debt 39.8, hunger 70.0, current project p1 (fatigue, ACTIVE, objective RESOLVED).
- t10: current proj_hunger_9, p1 SUSPENDED, still REST in bed; the same at t20 and t30, task reason None.
- t210: still in bed, hunger 80.4, debt 19.1, p1 ABANDONED.
- Control (debt cleared): left at t3, walked to the bush by t18, hunger 41.4 at t30.

## Approach
Trace the decision of the woken lodger first.

## Revert Path
Revert the commit.

## Implementation Notes
## Test Summary
## Files Changed
## Completion Summary
