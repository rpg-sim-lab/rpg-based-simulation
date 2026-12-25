---
status: active
layer: combat
authority: P2
audience: agent
ticket_id: TCK-20261225-A-CHASER-THAT-STEPS-ROUND-A-BODY-STEPS-AWAY-FROM-ITS-QUARRY
artifact_type: plan
tags: [combat]
---

# Plan (as ruled by rpg-planner)

1. `src/engine/closing_step.py`: `Quarry` gets the quarry's id, set by `quarry_of`, so only a closing move has one.
2. `src/engine/movement.py`: `StepQuery` carries the id; `_find_sidestep` leaves that body out of the hostile count; `_find_way_round_loop` gets the same query.
3. Scene and docs.
