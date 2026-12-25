---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261224-A-LODGED-BODY-STAYS-IN-BED-WITH-A-PRESSING-HUNGER-AND-AN-OPEN-WAY-TO-FOOD
phase: done
date: 2026-12-24
tags: []
---

# TCK-20261224-A-LODGED-BODY-STAYS-IN-BED-WITH-A-PRESSING-HUNGER-AND-AN-OPEN-WAY-TO-FOOD

## Title
A lodged body stays in bed with a pressing hunger and an open way to food

## Status
DONE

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
Traced: the woken body chose a goal but the walk step left the held REST task standing, so it counted as resting and a lodger's destination was stripped.

## Durable state, lifecycle and clocks
No new stored field. "Woken on the last tick" is read from the entity and the tick.

## Problem
A lodged body woken by a pressing hunger, with a way to food open, stayed in bed: it chose a hunger project, but its walk step kept the held rest, so its destination was stripped. See src/engine/tactical_objective.py:59 (the walk step).

## Approach
At the tactical step a sleeper never walks: a walk to a known place ends the sleep on the tick after the wake, after the goal pass; a search keeps it. A lodged body starts no second rest where it lies.

## Revert Path
Revert the PR: no data or stored state changes.

## Implementation Notes
- A woken sleeper gets the goal pass on the wake tick and its tactical decision on the next, so it is scheduled on both ticks.
- A walk off the body's own tile, one tile included, ends a held sleep or rest (`_end_held_sleep`); a SEARCH leg and a not-just-woken sleeper return an empty update.
- A lodger that holds a served rest gets no new one at building arrival (lodged here, REST here, outcome SUCCESS). Main starts a new act each decision and charges the bed again: 30 gold buys three beds in 27 ticks.
- `rest_in_place_update` returns None for a lodged body: the second brain run otherwise replaced the paid bed rest, which was refused for a body with no gold.
- Traced on the way (rpg-planner rulings 2026-12-25): a goblin with no known food walked its search asleep-debt high and collapsed 27 times in 1,000 ticks before the search rule; 0 after.
- Limits: with a biological cadence above 1 a get-up may come late or without a wake; REGROUP, LEASH and guard walks do not go through this step (older); no predator scenario was run.

After CI on PR #1333: the engine hands the strategic pass the woken ids (`interruption.woken_ids`), because systems may not import engine. A comment in `scheduler.py` was reworded ("when the body chooses"): the milestone closure check counts the word "pass" per line in that file, and the line held no placeholder.

## Test Summary
- 287 passed in the last short run (scenario, walk-step, finished-objective, blow-wakes, rest-in-place and every test naming building_arrival), head c2cd982f2; an earlier full list had 1422 passed.
- With the guard removed in a scratch tree, the with-gold scenario fails on its gold assert at both beds.
- Goblin with no known food, 1,000 ticks: 0 collapses, 0 moves while asleep.
- The active-objective kernel row shows the project completes; it does not exercise the guard.

## Files Changed
- src/engine/tactical_objective.py, tactical_rest.py, building_arrival.py, interruption.py, scheduler.py
- src/systems/strategic_systems/work_queue.py, intelligence.py
- docs/mechanics/04_strategic_cognition.md
- tests/mechanic_scenarios/test_a_hungry_sleeper_gets_up_to_eat.py, tests/unit/engine/test_a_walk_step_ends_a_held_sleep.py (new)
- tests/integration/observability/test_a_blow_wakes_a_sleeper_through_the_real_kernel.py
- tests/unit/engine/test_a_hit_wakes_a_sleeper.py, test_hunger_wakes_a_sleeper.py, test_rest_in_place.py

## Completion Summary
A sleeper woken by a pressing hunger gets up and eats; a sleeping body is not walked; a served bed rest is not charged again. Two follow-ups filed (a lodger that does not go back to its rest; no rest goal chooses a home).
