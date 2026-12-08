---
status: historical
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261202-SLOW-POPULATION-PRESSURE-REGION-TEST-FAILS-AFTER-THE-SPAWN-PLACEMENT-CHANGE
artifact_type: investigation
---
# Investigation: why the population-pressure test produces no child after #1032
Written at close (2026-12-05) by rpg-implementer-3, from evidence gathered on 2026-12-04 before the fixture edit. The ticket was triaged as standard tier and no staging artifacts were made before work began; these three files record the work as it was done.

## Reproduction (executed)
`tests/integration/scenarios/test_demographics.py::test_population_pressure_region_responds_to_real_births` on a fresh `git archive` of main 183db2e9c (script /mnt/data2/rpg-measure/popressure/single_test.sh, frozen venv, `-B`): `1 failed in 1.14s` at `assert len(children) == 1` (0 children). Output /mnt/data2/rpg-measure/popressure/single_test.out (sha256 1c8e13d5).

## Cause (executed, read-only kit)
Kit evidence/cognition-tags-kit 7eef1b7f2, `tools/rpg_measure/cognition_tags_read.py newborn` (copies the test's steps 1 and 2, `birth_chance_per_check` 1.0 as the test does, and records what `EntityGenerator.free_spawn_position` returns or raises). Output /mnt/data2/rpg-measure/cognition_tags/newborn.json (sha256 74057c30):
- pregnancy: father 2, due tick 2610, litter 1 (step 1 works);
- world extent [0, 0, 1, 1] (the 1x1 region's inclusive bounds);
- all 4 in-world tiles: `near_live_body` true, `static_obstruction` none;
- `free_spawn_position((0.5, 0.5))` raised `NoFreeSpawnTileError: no clear spawn tile within 5 of (0.5, 0.5) at tick 2610`;
- one `NEWBORN_UNPLACED` world event (subject 1, litter slot 0); children of 1: none.

#1032 (c6a437959) made `free_spawn_position` require an in-world tile with no static obstruction and outside `_SPAWN_REACH` (1) of a live body. On a 1x1 region the two parents stand on (0.5, 0.5), so every in-world tile is within reach and the birth is unplaced (src/world/births.py). The law (LAW-POSITION-IN-WORLD) is correct; the fixture predates it. Owner ruling #1045 7436251301 item 4: widen the fixture, keep `== 1`.
