---
status: historical
layer: combat
authority: P2
audience: agent
ticket_id: TCK-20261231-A-SMALL-PUSH-COUNTS-OVER-THE-LEVELS
phase: done
date: 2026-12-31
tags: []
---

# TCK-20261231-A-SMALL-PUSH-COUNTS-OVER-THE-LEVELS

## Title
A small push counts over the levels

## Status
DONE

## Tier
standard

## Type
feature

## Priority
P2

## Route
R2

## Estimate
M

## Request Summary
Found by the fresh review of TCK-20261229-SPIRIT-TAKES-LEVEL-UP-POINTS and ruled by rpg-designer (2026-12-31): each level places whole points and is rounded by itself, so a push that is too small for a whole point vanishes at every level. For an attribute with weight 1 (perception, spirit) about 77 of 100 dwarves and 78 of 100 humans have exactly the usual number after five levels. A reason that vanishes every time does nothing.

## Scope
1. When the points are placed one by one, the fixed 0.5 in "weight / (points got + 0.5)" becomes a number d between 0.01 and 1: one seeded draw per body and attribute, stepped with the level (the fraction part of draw + level x 0.618). Nothing is stored, no memory of past points.
2. The step 0.618 and the least 0.01 are data beside the other numbers of the level-up choice; a wrong one stops the load.
3. The reasons the level_up event names stay readable: a point that only the rounding moved is not named as a reason.

## Out of Scope
New reasons, other weights, points already placed, more luck in a level.

## Acceptance Criteria
- Over 300 or more calculated bodies the average of every attribute stays as today, within 0.2 points after five levels.
- A body's total follows its own weights more closely than today, and spirit and perception spread. By calculation (10,000 bodies, ordinary random numbers, five levels): exactly the usual number of spirit falls from 78 to 28 of 100, the correlation with its own weight rises from 0.72 to 0.91.
- A small lasting push (0.2 on an attribute of weight 1) shows after five levels in the average of its bearers, and not today: control with the fixed 0.5.
- One real-kernel scene, two kinds: two bodies of one kind with different lives or tastes end with different spirit or perception after several levels.
- The PR body has the Watch / Wrong if line (taken over from spirit: wrong if every body of a kind has the same spirit after five levels) and the SimQ coverage line.

## Related Tickets
- TCK-20261229-SPIRIT-TAKES-LEVEL-UP-POINTS (before), TCK-20261229-EACH-KIND-GROWS-AT-ITS-OWN-PACE (after), TCK-20261229-INTELLIGENCE-AND-WISDOM-TAKE-POINTS-FROM-A-BODY-WITH-MAGIC (profits: small weights too)

## Related Docs
- docs/mechanics/01_entity_anatomy.md (Level Up Rewards), docs/mechanics/attribute_progression_contract.md

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261231-A-SMALL-PUSH-COUNTS-OVER-THE-LEVELS/

## Related Code Areas
- src/engine/level_up_choice.py; data/content/progression/progression_settings.yaml

## Assumptions / Open Questions
A fresh draw at every level was compared and is weaker (correlation 0.85). Tests that hold exact splits need the draw held still by data, not new numbers.

## Problem
See the summary.

## Approach
None

## Revert Path
Revert the pull request.

## Implementation Notes
- `level_up_choice.py`: `_roundings` gives d per open attribute and level (draw purpose 2, tick 0); `_place_points` takes it.
- Reasons: an attribute counts as raised only when it got more than its share and its summed weight share also asks for more than it, so a point from the rounding alone names no reason. When the rounding alone gave every extra point, no reason is given; when no attribute got more, all open ones are weighed, as before.
- Exact-split tests replace `_roundings` through `tests/helpers/level_up.hold_rounding_still`: data alone cannot hold the draw still. No expected split changed.
- Averages, five levels, human bodies, stepped minus fixed 0.5 (strength, vitality, endurance, agility, perception, spirit): over 300 bodies +0.03, -0.01, +0.10, +0.21, -0.23, -0.10; over 3000 bodies +0.01, +0.02, +0.07, +0.08, -0.09, -0.09. The test compares over 3000.
- SimQ coverage: the PR adds no new logic to record (the level_up event already carries points and reasons).
- Watch: how perception and spirit differ between bodies of one kind. Wrong if: every body of a kind has the same spirit after five levels, or the average of an attribute moves.

## Test Summary
On 5f4b658cea: integration, simulation quality and progression units 2,022 passed, 2 failed; all scenes 1,045 passed, 1 failed. All three failures are on the list of known failures of main (`test_bravery_quartile_combat_rate_2x`, `test_a_real_birth_produces_a_correctly_blended_genetic_profile_within_range`, `test_defeat_deaths_are_recorded_in_unscripted_corpus_play`). On 69c25d788f, before the review's repairs: 8,082 progression, content, core, quest, engine, combat, observability and architecture tests passed. mypy 0; health check OK; 17 import contracts kept.

## Files Changed
- data/content/progression/progression_settings.yaml
- docs/guidelines/intentional_divergences.md
- docs/mechanics/01_entity_anatomy.md
- docs/mechanics/attribute_progression_contract.md
- src/content/progression_settings.py
- src/content/settings_schema.py
- src/engine/level_up_choice.py
- tests/helpers/level_up.py
- tests/mechanic_scenarios/test_a_body_places_its_level_up_points_by_its_life.py
- tests/mechanic_scenarios/test_bodies_of_one_kind_round_their_points_apart.py
- tests/mechanic_scenarios/test_level_up_split_follows_bravery_through_the_real_tick.py
- tests/unit/progression/test_level_up_growth.py
- tests/unit/progression/test_level_up_rounding.py
- tests/unit/progression/test_leveling.py
- tests/unit/progression/test_progression_settings_in_data.py

## Completion Summary
A level's points are rounded by a number of the body's own that steps with the level, so a small lasting push shows over several levels. Reasons are named only for points the weights ask for. Fresh review: code correct, its notes on one scene, one rare reason and three document lines are repaired. By the last run the birth of two parents did not happen in the staged world; that test waits for a birth by chance and has its own ticket.
