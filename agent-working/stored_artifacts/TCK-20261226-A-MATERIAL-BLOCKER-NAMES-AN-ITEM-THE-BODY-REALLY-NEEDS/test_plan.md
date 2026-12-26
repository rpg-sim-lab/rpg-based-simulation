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
| the smith finds materials short with a strategic update already staged (`craft_target` staged by the test; no live writer) | both survive | without the smith the staged update is the same |

## Unit
- A checkpoint holding the three retired subjects: removed on the first pass; an item-named material blocker stays (control).
- Every writer's subject has an end (static list against the resolver and the quiet spell).
- Cases moved from the deleted resolver's tests.

## Then
Changed tests, tests/mechanic_scenarios (the fed-wolf scene), tests/unit/{strategic,engine,tools}, tests/architecture, mypy gate, code health.
