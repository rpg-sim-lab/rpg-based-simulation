---
status: active
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261225-A-TERRITORIAL-BODY-HOLDS-ITS-OWN-LAND
artifact_type: test_plan
date: 2026-12-26
tags: [cognition]
---

# Test plan: TCK-20261225-A-TERRITORIAL-BODY-HOLDS-ITS-OWN-LAND

Written at close; it lists what was run, not a plan made before the code.

- Unit: tests/unit/engine/test_own_land.py, the strategic unit tests, the checkpoint field and project end record tests.
- Real kernel: tests/mechanic_scenarios/test_a_territorial_body_holds_its_own_land.py, test_a_territorial_body_moves_its_home.py, test_a_newborn_answers_for_its_own.py, each with a control.
- Short kit: mypy gate, import contracts, architecture, the unit tree, scenes, the integration files naming a changed module. Full integration and slow tests: CI and nightly.
