---
status: historical
layer: simulation
authority: P1
audience: agent
artifact_type: test_plan
ticket_id: TCK-20261227-A-PLACED-BODY-CARRIES-ITS-ARCHETYPES-NEED-AND-DRIVE-PROFILE
date: 2026-12-27
tags: [simulation-quality]
---

# test plan

Written at close; the tests planned before the code are in plan.md, "Tests".

- Real kernel: tests/mechanic_scenarios/test_a_placed_body_is_as_cautious_as_its_profile.py (human, goblin, a label-only hero; each with the ids removed as control).
- tests/unit/engine/test_placed_bodies_carry_profile_ids.py, tests/unit/worldassembly/test_label_only_recipes.py, tests/unit/engine/test_pressure_perception_consumers.py.
- One full run, then the failed tests again with tests/simulation_quality. Results: the ticket's Test Summary.
