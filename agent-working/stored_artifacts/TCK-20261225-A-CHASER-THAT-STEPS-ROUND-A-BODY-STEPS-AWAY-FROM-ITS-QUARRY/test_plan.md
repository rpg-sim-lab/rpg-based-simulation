---
status: active
layer: combat
authority: P2
audience: agent
ticket_id: TCK-20261225-A-CHASER-THAT-STEPS-ROUND-A-BODY-STEPS-AWAY-FROM-ITS-QUARRY
artifact_type: test_plan
tags: [combat]
---

# Test plan

`tests/mechanic_scenarios/test_a_chaser_steps_round_a_body_toward_its_quarry.py`, real kernel through the shared runner, default flags, no town. Quarry and the body between are stunned; the chaser starts pursuing.

- Guard after an orc, hungry wolf after a person: the chaser strikes within 30 ticks. Expected red on main's `src/` (by reading).
- A second hostile beside the free tile, wolf only (the guard turns on the other enemy): the chaser takes (21,1). Control without it: (19,1). The control is expected red on main's `src/`; the treatment passes on both.
- `tests/unit/engine/test_sidestep_leaves_the_quarry_out.py`: `_find_sidestep` for both kinds with a second hostile, with the quarry alone, and with no quarry id.
- `tests/unit/engine/`, mypy.
