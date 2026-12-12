---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261212-A-WOUNDED-STARVING-BODY-WILL-NOT-EAT-WHAT-IT-CARRIES-WHILE-AN-IDLE-ENEMY-IS-IN-SIGHT
phase: open
date: 2026-12-12
tags: []
---

# TCK-20261212-A-WOUNDED-STARVING-BODY-WILL-NOT-EAT-WHAT-IT-CARRIES-WHILE-AN-IDLE-ENEMY-IS-IN-SIGHT

## Title
A wounded starving body will not eat what it carries while an idle enemy is in sight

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
files 5; src 1; layers 1

## Request Summary
Found 2026-12-12 on the branch of TCK-20261211-A-STARVING-BODY-THAT-KNOWS-NO-FOOD-WIDENS-ITS-SEARCH-AND-MAY-SEARCH-AT-NIGHT (executed: a per-tick probe of the test `test_a_real_meal_is_counted_and_scores_in_survival` staging, frontier_living_world seed 42).
- `eat_carried_update` (`src/engine/tactical_rest.py`) returns nothing when `in_danger` holds; `in_danger` is any of `present_threat_terms`, and WOUNDED (health ratio under 0.7) holds for any hostile in view, at any distance, moving or not.
- The worker (hp 2, hunger 100) gathered berries with an idle hostile 12 tiles away in view, did not eat, did not leave (past the starving line only an acting hostile outranks the need) and was killed at tick 109. Without the hostile in view it ate at tick 40 and lived.
- The gate is main's behaviour (memo row 88, shape S1: eat and rest in place keep the full terms). Better night sight only let the body see the hostile.

## Scope
Decide what may stop a starving body eating food it already carries or stands on, and make the code do it. Design question for rpg-designer and the owner.

## Out of Scope
- The night search and the night sight settings.

## Acceptance Criteria
- A wounded body past the starving line with food in its pack and only an idle, distant hostile in view has a defined, tested behaviour.

## Related Tickets
- TCK-20261211-A-STARVING-BODY-THAT-KNOWS-NO-FOOD-WIDENS-ITS-SEARCH-AND-MAY-SEARCH-AT-NIGHT

## Related Docs
- docs/mechanics/04_strategic_cognition.md (SURV-07 LAW P)

## Related Stored Artifacts
- None.

## Related Code Areas
- src/engine/tactical_rest.py, src/engine/tactical_threat.py

## Assumptions / Open Questions
- Whether rest in place and eat at a corpse should change the same way.

## Durable state, lifecycle and clocks
None expected.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
