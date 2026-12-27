---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261226-A-CURIOUS-BODY-SEARCHES-THE-UNKNOWN
phase: inprogress
date: 2026-12-26
tags: [cognition]
---

# TCK-20261226-A-CURIOUS-BODY-SEARCHES-THE-UNKNOWN

## Title
A curious body searches the unknown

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
files 16; src M; layers 4

## Request Summary
The walk over unseen cells exists, but only a hungry body starts it, and the step is written for food. Owner decision #1093 8086210617 (2026-12-26): no ambition ships until a body has three really different ways to pursue it. Design: rpg-designer's page "Three ways per aim" (2026-12-26), kept in this ticket's Scope as far as it binds. Code facts were read on b62a4b05f, nothing run.

## Scope
1. One option of the curiosity scorer (built with visiting a known place): the direction in which the body knows least; bravery raises it.
2. It calls the existing cell walk with its own opening test and its own end: a new place found, or half a day used up. The hunger step is not changed.
3. Who: any body with a curiosity drive above none.

## Out of Scope
Area search for materials. Telling others what was found. Making the errand step (TCK-20261225-A-BODY-CAN-SET-OUT-FOR-A-PLACE-IT-KNOWS-OR-HAS-HEARD-OF) or copying it. Ambitions and plans. Anything elaborate on experience or levels: the owner reworks the levelling system soon.

## Acceptance Criteria
- [ ] Real kernel, default flags, two kinds or more: a curious, fed body finds a place it did not know and stops; the control without the drive does not set out; hunger or danger ends the walk.

## Related Tickets
- TCK-20261225-A-BODY-CAN-SET-OUT-FOR-A-PLACE-IT-KNOWS-OR-HAS-HEARD-OF

## Related Docs
- docs/plans/systemic_world/cognition_milestone_design.md

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261226-A-CURIOUS-BODY-SEARCHES-THE-UNKNOWN/ (investigation.md, plan.md, test_plan.md)

## Related Code Areas
src/engine/search_cells.py, src/ai/goals/live_record_route.py

## Assumptions / Open Questions
Values are first values in data; no tuning run.

Limit (planner, 2026-12-26): a homed body searches only inside its leash, so a village body may soon be searched out.

## Durable state, lifecycle and clocks
See Scope; the plan names every new record.

## Problem
The walk over unseen cells exists, but only a hungry body starts it, and the step is written for food.

## Approach
A second curiosity option (`search_unknown`) whose errand target is the ground. An act spec table says what each act needs; a typed brief on the objective holds what the body knew and when the walk is spent; the walk uses the food search's cells, ordered toward where the body knows least, and marks them. No asking or telling, no hunger-step change, no new drive-profile data, no tuning.

## Revert Path
Revert the pull request; no migration.

## Implementation Notes
- `strategy/errand.py`: `ErrandActSpec` table (`present`, `at_place`, `on_the_way`, `moving`, `marks_cells`), `walking_errand`, `TIME_SPENT`. The `strategy` layer is below `engine`, so whether ground remains is handed in as `GroundRemains` (`engine/ground_walk.ground_remains`: the held leg first, so no cells are ranked while it is unswept). `errand_end` asks the act on the way before `present`, so a find on the last cell is ARRIVED. The strategic pass calls `live_record_route.errand_record_closed` (systems do not import engine outside the pinned exceptions).
- `ErrandSearch` on `ObjectiveState.errand_search` (canonical omit while None; checkpoint rule).
- `search_cells.walks_cells`, `next_search_target(rank, usable)`; arrival marks stay hunger-only. `known_places.walk_probe` is the sight test for marks and bid.
- `engine/ground_walk.py`: cell order by compass sector (eight), next and held leg.
- Scorer: options tried from the highest bid (ties by row order), so the next leg is looked for only when the search would win; neutral bravery is `neutral_bravery` in `curiosity_settings` data. `bid_per_bravery` applies to (bravery - 0.5), as `press_on_bravery_weight` does, so a timid body prefers a visit and a brave one a search.
- A walk ends `PLACE_GONE` once the body cannot see to search (`ground_walk.can_see_to_search`, shared with the bid); a search objective with no brief or option row raises `ValueError`.
- Leash limit: a homed body searches only inside its leash, so it may soon be searched out.
- Approved expectation edits (rpg-planner review):
  - `test_errand_settings.py` options: `[visit_building]` -> `[visit_building, search_unknown]` (new data row; test renamed `..._the_two_options`).
  - `test_checkpoint_group_fields.py` FIELD_RULES set: + `errand_search` (new durable field).
  - `test_project_end_record.py` ProjectEnd set: + `TIME_SPENT` (new end).
  - Visit scene: visit claims read `_visits` / `_visit_ended` (errands whose target is not `unexplored`), since a curious body may now also search.

- Carried onto main 1ddba4015d (after PR A, quests, #1446). `unbound_files` 300 -> 299.
- Planner rule: `town/quest_offer.quest_budget` judges project capacity without the body's own live GUILD visit record; the scorer's condition is unchanged. The visit's test asserted `guild_settings().visit_utility`, which main no longer has; it now asserts the hall's quest bid.
- Rejection-backoff tests for a held quest brought over from `trial-search-a-quests`.
- `search_started` / `search_ended` (owner #1093 8111058491): `observability/extraction/strategy._search_events`, emitted through `StrategyShaper` from the tick's project records. No existing event said it (`StrategicProjectChanged` carries ids only and SimQ reads it as `project_started`, also when a project ends).

## Test Summary
Result: nothing run on this head yet; code health rc 0. q866, q901, q902 and q903 ran on the pre-main branch.

## Files Changed
- src/core/strategic.py, src/strategy/errand.py, src/ai/goals/base.py, src/ai/goals/curiosity_scorer.py, src/ai/goals/live_record_route.py
- src/engine/ground_walk.py (new), src/engine/search_cells.py, src/engine/known_places.py, src/engine/checkpoint_fields.py
- src/systems/strategic_systems/intelligence.py, src/content/settings_schema.py, data/content/strategy/curiosity_settings.yaml
- tests/unit/engine/test_errand_search.py, tests/mechanic_scenarios/test_a_curious_body_searches_the_unknown.py (new)
- tests/mechanic_scenarios/test_a_body_sets_out_for_a_place_it_knows.py, tests/unit/content/test_errand_settings.py, tests/unit/engine/test_checkpoint_group_fields.py, tests/unit/strategic/test_project_end_record.py
- docs/mechanics/04_strategic_cognition.md, docs/guidelines/intentional_divergences.md, registries/mechanisms.yaml
- src/town/quest_offer.py, src/observability/extraction/strategy.py, src/observability/shapers/strategy.py, src/ai/goals/scorers.py
- tests/unit/ai/test_guild_need_scorer.py, tests/unit/engine/decision/test_decide.py, tests/unit/engine/test_errand_step.py, tests/unit/tools/test_mechanism_registry_completeness_check.py
- tests/unit/quest/test_quest_rejection_backoff.py, tests/unit/observability/test_search_events.py (new)
- docs/mechanics/content_usage_matrix.md, docs/simulation/quest_contract.md, docs/event_ledger/entity.yaml, docs/simulation_quality/event_type_coverage.md
- agent-working/stored_artifacts/TCK-20261226-A-CURIOUS-BODY-SEARCHES-THE-UNKNOWN/plan.md, agent-working/tickets (todos -> inprogress)

## Completion Summary
Implemented: the search_unknown option, its ground errand, brief, ends and cell marks (plan steps 4-8). Not verified: no test or mypy run on this head yet (q866, q901, q902, q903 ran on the pre-main branch); import contracts and code health pass.
