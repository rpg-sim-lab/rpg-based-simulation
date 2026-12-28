---
status: historical
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261225-A-TERRITORIAL-BODY-HOLDS-ITS-OWN-LAND
phase: done
date: 2026-12-25
tags: [cognition]
---

# TCK-20261225-A-TERRITORIAL-BODY-HOLDS-ITS-OWN-LAND

## Title
A territorial body holds its own land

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
files 8; src M; layers 2

## Request Summary
Slice 4, third PR: a wolf has a territory trait but no goal to stay on its land, look it over or drive others off. Approved by the owner on 2026-12-25 (#1093 8062534127).

## Scope
The design and rpg-planner's rulings: docs/plans/systemic_world/own_land_goal_design.md. Bounds: a scored goal, never a leash; which kinds hold land is a trait in data; the land is what the body remembers as its own; it fails when the land has not fed the body for some days (number in data), so that a hungry wolf leaves.

## Out of Scope
Setting out to find new land (a later slice; here the home only moves to where the body last ate). Driving off trespassers (a later owner question: it makes the land near towns more deadly). Faction regions.

## Acceptance Criteria
- Real kernel, two kinds: a territorial body that has wandered off returns and keeps to its land; one without the trait does not; one whose land has not fed it for the given days takes the place of its next meal elsewhere as its home, never inside a settlement; a meal elsewhere before that changes nothing.
- The eight tests of the design.
- A second, different case is added by a data row only, with no code change.

## Related Tickets
- TCK-20261207-COGNITION-MILESTONE-AMBITIONS-PLANS-BELIEFS-AND-GROWTH-AFTER-M1
- TCK-20261225-A-BODY-CAN-SET-OUT-FOR-A-PLACE-IT-KNOWS-OR-HAS-HEARD-OF

## Related Docs
docs/plans/systemic_world/own_land_goal_design.md; docs/plans/systemic_world/cognition_milestone_design.md; docs/mechanics/04_strategic_cognition.md

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261225-A-TERRITORIAL-BODY-HOLDS-ITS-OWN-LAND/plan.md (with the design-fit reply)

## Related Code Areas
Named in plan.md, read on the tree of the day.

## Assumptions / Open Questions
None. A wolf's first land is its birth or placement tile.

## Durable state, lifecycle and clocks
One new saved fact beside the home: the tick when the land last fed the body. A design-fit reply on plan.md comes before code.

A second saved value, no new field: `ProjectEnd.ARRIVED`. Only the own-land arrival writes it, through `end_record`, with `ended_tick`; the rounds read it to leave a reached point alone until the next period (`point_period_ticks`), on the land or off it, so a body may be out for up to one period after its last point. A save from before it only means one extra round. Ended records are not trimmed (only live projects are): each rounds walk leaves one, up to eight points a day per body; the measured count after a game day is in the test summary.

## Problem
Wild animals only flee, feed and stand still.

## Approach
As the design says.

## Revert Path
Revert the merge commit.

## Implementation Notes

**Fixed after review.** The scorer asked whether a point was open with the current project's purpose, so a point the walk had given up on read open between rounds; it now asks with the walk's own.

**Found while testing: what a body does about a call depends on whether it hears it or sees the attacker.** A grown pup that only hears the cry does not know who
attacks and goes to look; one that sees the attacker weighs its strength and, against a stronger one, does not go. The rule is the same before and after this change.
The rounds change where a young body stands when it grows up, so they change what it knows, not whether it cares. A round cannot be wholly out of sight and inside
hearing of one call (ring 10 tiles against a band of 10 to 20), so the scenario fixes only the point of the current period.
- Three checkpoint pins list the new field home_fed_tick: a new, approved field is listed, no assertion changes (rpg-planner pin decision, #1045 7580614369).

## Test Summary
Short kit on ce79bae2c: mypy gate 0 new, import contracts 17 kept, architecture 406, unit 14900 (one completeness pin lowered after), 247 other named tests, scenes 625 and one
control then rewritten, 202 tests in the integration files naming a changed module; code health rc 0. Rerun on c5dcdfc65 of the newborn scenes and the completeness test:
23 passed. Full integration and slow tests are left to CI and the nightly run.

## Files Changed
- data/content/living/own_land.yaml
- data/content/strategy/activity_settings.yaml
- docs/mechanics/04_strategic_cognition.md
- registries/mechanisms.yaml
- src/ai/goals/__init__.py
- src/ai/goals/live_record_route.py
- src/ai/goals/own_land_scorer.py
- src/content/matrix.py
- src/content/own_land_settings.py
- src/content/profile_lookups.py
- src/content/repository.py
- src/content/schema.py
- src/core/arrival.py
- src/core/navigation_component.py
- src/core/strategic.py
- src/core/updates.py
- src/domains/world_emergence/schema.py
- src/engine/apply.py
- src/engine/checkpoint_fields.py
- src/engine/economy.py
- src/engine/own_land.py
- src/engine/patches.py
- src/entities/archetype_factory.py
- src/observability/run_ledger.py
- src/systems/strategic_systems/intelligence.py
- src/systems/world_systems/generator.py
- src/world/motivation/pressure_resolver.py
- tests/architecture/tuning_literal_allowlist.yaml
- tests/mechanic_scenarios/test_a_newborn_answers_for_its_own.py
- tests/mechanic_scenarios/test_a_territorial_body_holds_its_own_land.py
- tests/mechanic_scenarios/test_a_territorial_body_moves_its_home.py
- tests/unit/engine/test_checkpoint_fields.py
- tests/unit/engine/test_checkpoint_group_fields.py
- tests/unit/engine/test_own_land.py
- tests/unit/entities/test_newborn_home.py
- tests/unit/strategic/test_project_end_record.py
- tests/unit/tools/test_mechanism_atlas_regenerate.py
- tests/unit/tools/test_mechanism_registry_completeness_check.py

## Completion Summary
A territorial body bids to walk its own land like any other goal, and its home moves to where it last ate when the land has not fed it for the days in data.

Known limits (also in the PR body):
- A body may be out up to one period (`point_period_ticks`) after its last point.
- The boredom tax applies to the rounds; a night animal's rounds are weak by day.
- With nothing to eat, the food search stands still for about 300 ticks and leaving is left to the need goal.
- A body whose known node no longer exists spent about 580 ticks on resolve_blocker (for the known-places work).
- A fed wolf later takes up gathering stone and blocks on it (TCK-20261019-MEAT-ONLY-BODIES-GATHER-NON-FOOD-NODES-GATHER-CAPABILITY-IS-NOT-DECLARED).
- Ended records after one game day, 10 bodies with a land: arrived records per living body median 3, most 5 (measured on an earlier head of this branch).
- An arrived record is kept for the body's life, up to eight a game day: about 240 per wolf in 30 days (TCK-20261020-TERMINAL-PROJECTS-ARE-RECORDS-WITH-NO-RETENTION-BOUND).
- An old save loads (home_fed_tick filled as none); loading a newer save with older code was not tested. Revert is the merge commit.
