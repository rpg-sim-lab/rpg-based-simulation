---
status: historical
layer: simulation
authority: P2
audience: agent
ticket_id: TCK-20261019-MEAT-ONLY-BODIES-GATHER-NON-FOOD-NODES-GATHER-CAPABILITY-IS-NOT-DECLARED
artifact_type: test_plan
tags: []
---

# Test Plan — TCK-20261019-MEAT-ONLY-BODIES-GATHER-NON-FOOD-NODES-GATHER-CAPABILITY-IS-NOT-DECLARED

New tests use real catalog species and compiled-style bodies.

- T1: predicate over every species in `species.yaml`: materials follow the trait; food follows diet; unknown kind not gated. No species list hard-coded beyond the content's own.
- T2: wolf, spider, small_plant_eater next to a wood node get no harvest goal; human does. small_plant_eater with wood nearer than grass still gets the grass node.
- T3: the provider offers no forbidden node; a material blocker gives a non-gatherer no destination.
- T4: a non-gatherer arriving on a node objective writes no INTERACT and ends WAY_CLOSED; a dispatched INTERACT fails CANNOT_GATHER and releases the task.
- T5: `enforce` with a forced INTERACT: no transfer, node charges unchanged, rejection counted.
- T6 (existing, expected to change): `tests/unit/ai/test_hunt_steps.py` last assert (wolf on wood becomes 0); `tests/unit/content/test_resolvers.py:274-286` (human trait count 5 to 6 and order list); species trait pins in `test_catalog.py`, `test_layered_catalog.py`, `test_kind_properties.py`, `test_archetype_preservation.py` to be checked.
- Run: `tests/unit/{ai,content,engine,resource,world,strategic}`, `tests/integration`, `tests/mechanic_scenarios` (slow in touched domains), `tests/architecture` (true-map lookup and import rules), mypy, code-health gate.
- T7: re-measure seeds 44 and 45 (frontier_living_world, 5000t) against main: node transfers by meat-only bodies (expected 0), meat-only INTERACT ticks, their hunger and kills. Needs a host slot.
