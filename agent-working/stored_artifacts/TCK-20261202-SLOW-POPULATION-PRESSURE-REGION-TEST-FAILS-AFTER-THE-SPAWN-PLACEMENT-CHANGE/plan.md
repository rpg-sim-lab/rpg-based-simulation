---
status: historical
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261202-SLOW-POPULATION-PRESSURE-REGION-TEST-FAILS-AFTER-THE-SPAWN-PLACEMENT-CHANGE
artifact_type: plan
---
# Plan: widen the population-pressure fixture region
Written at close (2026-12-05) by rpg-implementer-3; the change it describes was made on 2026-12-04 (commit af7c7b87a on branch slow-reds-test-edits-1212) under rpg-planner's dispatch and the owner ruling #1045 7436251301 item 4.

1. `tests/integration/scenarios/test_demographics.py`, `test_population_pressure_region_responds_to_real_births`: region `bounds_=(0, 0, 1, 1)` becomes `(0, 0, 2, 2)`, so tiles (2, y) and (x, 2) lie in the world and outside `_SPAWN_REACH` of the parents at (0.5, 0.5). The docstring states why (#1032, LAW-POSITION-IN-WORLD).
2. `assert len(children) == 1` and every other assertion stay unchanged.
3. No src, data, pin or baseline change.
