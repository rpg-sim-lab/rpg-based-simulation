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
- q623 (on 57cc2d437): a3 goblin-42 and small_plant_eater-44 on PR 2 are green with the changed `tactical_destinations.py` overlaid and red without. #1365's a3 goblin-42 is red with and without (second cause, not claimed). Edge scenario 6 of 6; head tests 76 passed. Two-threat count step: PENDING. The step's run of `tests/mechanic_scenarios` (not slow) has since finished: 15 failed, 475 passed, 5 xfailed, 1 xpassed. The failures are not compared with a run without the change, so they are neither attributed to it nor cleared; the holds are not yet counted.
- Rows added after q623 and the main merge are unrun until CI.

## Not run
`@slow`, SimQ re-measure (ruled out of this change).
