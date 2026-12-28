---
status: historical
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261226-A-BODY-TAKES-A-LESSON-FROM-A-STRONGER-ONE
phase: done
date: 2026-12-26
tags: [cognition]
---

# TCK-20261226-A-BODY-TAKES-A-LESSON-FROM-A-STRONGER-ONE

## Title
A body takes a lesson from a stronger one

## Status
DONE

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
- [x] Real kernel, default flags, two kinds or more: a weaker body walks to a stronger one, pays and gains; the second lesson on the same day is refused; a body never reaches the teacher's level by lessons (a level caused by same-tick fight XP is accepted); the control without coin gets no lesson.

## Related Tickets
- TCK-20261225-A-BODY-CAN-SET-OUT-FOR-A-PLACE-IT-KNOWS-OR-HAS-HEARD-OF

## Related Docs
- docs/plans/systemic_world/cognition_milestone_design.md

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261226-A-BODY-TAKES-A-LESSON-FROM-A-STRONGER-ONE/

## Related Code Areas
src/engine/domain/core_actions.py, src/ai/goals/

## Assumptions / Open Questions
Limit: an errand whose set-out day already had a lesson ends `arrived`, so it takes no second lesson after midnight.
Values are first values in data; no tuning run. No seeded levels, so day 1 has no lesson.

PR Watch: a lesson counts as a way once the daily batch shows lessons (accepted LESSON transfers per world per day); 0 everywhere means not yet a way.

The `ErrandSearch` -> `ErrandBrief` rename is its own commit, made once search B and news were on main (rpg-planner); the field `errand_search` keeps its name.

## Durable state, lifecycle and clocks
No new record and no new field. The day of the last lesson is the transfer's `transaction_id` `lesson:{student}:{tick // TICKS_PER_DAY}` in `processed_transaction_ids` (not pruned; any future pruning must keep the current day's ids). The errand's time limit is the existing brief's `until_tick` (`ErrandSearch`, old name kept). The rest after an end is read from the ended project records.

## Problem
There is a TRAIN action, but nothing starts it, and it teaches a recipe, not strength.

## Approach
A `strength` goal bids an errand (act `lesson`) toward the nearest perceived stronger body; within 2 tiles one `LESSON` transfer pays the price and gives XP, fixed at plan time. Left out: skills, trainer roles, the teacher's time, teachers out of sight.

## Revert Path
Revert the pull request; no migration.

## Implementation Notes
- `engine/lesson.py` (grant, `find_teacher`, `plan_lesson`, task); `LESSON` in the router, resolver (`_paid_work_result`, `_lesson_result`) and ended-held reasons.
- `strategy/errand.py`: act `lesson` (`_taught`; `_buy` renamed `_offered`). `engine/errand_ways.py`: `Way`/`WAYS` with `from_reach`; `tactical_objective._walk_or_use`.
- `ai/goals/strength_scorer.py`, `GoalKind.STRENGTH`; `strength_settings` content family; `evolution.xp_multiplier`.
- A lesson is paid only out of coin above the kept-back reserve (`engine.coin_reserve`), so it competes with better gear for the same spare coin. Deviations: plan.md.
- `engine/gear_ways` is renamed `engine/errand_ways`; `strength_errand_started` / `strength_errand_ended` record the errand on changes only.
- Kit step: regenerate the `compile_context.json` files (catalog fingerprint moves).


## Test Summary
Full run q982 on b4a6a7fc6b (FAILED): scenarios 923 passed 5 xfailed, unit 15991 passed 2 failed, integration 1491 passed 5 failed, architecture 409, simq 652 passed 3 failed, mypy 0 new, health OK, imports 17; the lesson's causes were fixed (worker read of the processed ids, two resolver coverage guards). Small run q992 on 831b0f563b (lesson-small FAILED, one known red): scenes 39, named files 1359 passed 1 skipped (executor equivalence among them), architecture 409, simq 654 passed 1 failed, mypy 0 new, health OK, imports 17. Known red: test_a_real_birth_produces_a_correctly_blended_genetic_profile_within_range (seed 42) is red on main 60f4fb750 without the lesson (slow run 52208901732, listed in slow_known_reds.yaml since #1469), green on base 2ce92d372, red on this head; one run each. The test waits for a birth by chance (TCK-20261227-THE-BIRTH-TEST-WAITS-FOR-A-BIRTH-BY-CHANCE). Whether lessons change the number of births was not measured.
The kernel scene shows one lesson within a day, the coin control, the ceiling and two students of one teacher; the refusal of a second lesson on one day is shown by a unit test.

## Files Changed
- config/simulation_quality/scoring_weights.yaml
- data/content/strategy/activity_settings.yaml
- data/content/strategy/gear_settings.yaml
- data/content/strategy/strength_settings.yaml
- docs/guidelines/intentional_divergences.md
- docs/mechanics/01_entity_anatomy.md
- docs/mechanics/04_strategic_cognition.md
- docs/mechanics/content_usage_matrix.md
- docs/simulation_quality/event_type_coverage.md
- registries/mechanisms.yaml
- src/ai/goals/__init__.py
- src/ai/goals/base.py
- src/ai/goals/curiosity_scorer.py
- src/ai/goals/gear_scorer.py
- src/ai/goals/live_record_route.py
- src/ai/goals/strength_scorer.py
- src/content/matrix_settings.py
- src/content/repository.py
- src/content/settings_schema.py
- src/content/strength_settings.py
- src/core/conservation.py
- src/core/strategic.py
- src/engine/domain/action_router.py
- src/engine/errand_ways.py
- src/engine/evolution.py
- src/engine/lesson.py
- src/engine/news.py
- src/engine/pipeline_phases/actions.py
- src/engine/tactical_objective.py
- src/observability/extraction/strategy.py
- src/observability/rpg_gate_metrics.py
- src/strategy/errand.py
- tests/mechanic_scenarios/test_a_body_takes_a_lesson.py
- tests/mechanic_scenarios/test_a_curious_body_searches_the_unknown.py
- tests/unit/content/test_gear_settings.py
- tests/unit/content/test_strength_settings.py
- tests/unit/engine/test_ask_errand.py
- tests/unit/engine/test_errand_search.py
- tests/unit/engine/test_gear_buy_errand.py
- tests/unit/engine/test_lesson.py
- tests/unit/engine/test_news.py
- tests/unit/observability/test_lesson_events.py
- tests/unit/resource/test_conservation_rejection_paths.py
- tests/unit/resource/test_resolver_every_accepted_result_balances.py
- tools/rpg_measure/goal_classes.json
- data/worlds/*/resolved/ (regenerated)

## Completion Summary
A body with a duty or aggression drive walks to a stronger body it sees, pays it from its spare coin and gains experience, once a day and never to the teacher's level. The errand's start and end are events. The bid values (40 base, 45 cap) are first values, unmeasured.
