---
status: active
layer: strategy
authority: P1
audience: agent
artifact_type: test_plan
ticket_id: TCK-20261109-M1-RETIRE-ROLE-KIND-AND-FACTION-NAME-BRANCHES-IN-STAGES
date: 2026-12-17
tags: []
---

# Test plan: stage R1, option C (DRAFT)

## Expectation changes (need rpg-planner's yes)
- `tests/unit/world/test_spawned_entity_validity.py:40-41` `..._and_a_positive_leash`: becomes "has a home at the spawn point and no leash" (`== 0`), renamed to match.
- `tests/unit/worldbuilding/test_camp_has_wild_food_in_range.py:13, :38`: import rename only; same figure, same assertions.

## New
- One test per spawn call (`spawn_monster`, `spawn_magical_demonic_entity`, `spawn_goblin`): home set, `leash_radius == 0`.

## Unchanged and run as regression
Tests that set a leash by hand (mob leashing, rpg_depth, way_in_range, search cells, known places) keep passing: the mechanism is not touched.

## Kit test groups
`tests/unit/world`, `tests/unit/worldbuilding`, `tests/unit/entities`, `tests/unit/movement`, `tests/unit/ai`, `tests/unit/engine`, `tests/certification`, `tests/mechanic_scenarios` (@slow included), `tests/architecture`, plus mypy, ruff, import contracts, code health.
