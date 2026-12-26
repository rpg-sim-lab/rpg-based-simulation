---
status: active
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261226-A-MATERIAL-BLOCKER-NAMES-AN-ITEM-THE-BODY-REALLY-NEEDS
phase: open
artifact_type: test_plan
date: 2026-12-26
tags: []
---

# Test plan

## Real kernel, default flags, two kinds, each with a control
| scene | expected | control |
|---|---|---|
| a body harvests a node successfully | no blocker is filed | the same body with a full bag holds the inventory blocker |
| a resolve_blocker project's blocker is cleared | the project ends `BLOCKER_CLEARED` that tick | an uncleared blocker: the project goes on |
| (unit only) the smith files crafting blockers with a strategic update already staged | both survive | - |

## Unit
- Every writer's subject has an end (static list against the resolver and the quiet spell).
- Cases moved from the deleted resolver's tests.

## Then
Changed tests, tests/mechanic_scenarios (the fed-wolf scene), tests/unit/{strategic,engine,tools}, tests/architecture, mypy gate, code health.

## Added: the short cut deletion

- `test_a_harvester_weighs_its_goals_on_its_way.py`: wolf and seen prey (two offsets) with a no-prey control; hurt human breaks off to recover. Fails with the short cut restored.
- `test_a_harvester_answers_a_foe_that_has_struck.py`: renamed; a struck body only.
