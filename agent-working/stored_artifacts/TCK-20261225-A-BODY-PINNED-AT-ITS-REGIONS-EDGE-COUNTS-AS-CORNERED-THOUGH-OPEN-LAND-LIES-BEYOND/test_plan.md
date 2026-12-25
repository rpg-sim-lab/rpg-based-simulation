---
status: active
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261225-A-BODY-PINNED-AT-ITS-REGIONS-EDGE-COUNTS-AS-CORNERED-THOUGH-OPEN-LAND-LIES-BEYOND
artifact_type: test_plan
tags: [strategy]
---

# Test plan

Written at close.

## Tests in the diff
- `tests/mechanic_scenarios/test_a_body_at_its_region_edge_flees_past_it.py` (frontier_living_world, real kernel, default flags; a person and a wolf): at a region edge the body gets away; control mid-region gives the plain step; control at the world's edge gets no point, never leaves the world, and keeps its tile while the foe is beside it (at least 10 rows).
- `tests/unit/combat/test_tactical_destinations.py`: crossing an edge, overlap tile, world edge holds, ranged body (flight, home, wander), threats on two sides, two equally nearest threats, wander at the world's corner, home behind the threat, wander past an edge and between regions, tile search skipping a refused tile. The two equally-nearest and world-corner rows were uncommitted when this was written. Two old rows changed: home fallback, and a blocked point in a region now gives an open tile.

## Host jobs
- q619: all green except the world-edge control for the wolf. The control was then restated (hold claimed only while the foe is beside the body).
- q623: PENDING. Proof rows (scored-brain a3 goblin-42 and small_plant_eater-44, with and without the changed file; #1365 a3 goblin-42), the scenario at head, and a count of two-threat holds. Result: PENDING.

## Not run
`@slow`, SimQ re-measure (ruled out of this change).
