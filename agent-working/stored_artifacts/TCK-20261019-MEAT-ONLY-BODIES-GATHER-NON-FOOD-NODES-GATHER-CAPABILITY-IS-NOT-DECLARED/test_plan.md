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

- T1: predicate over every species in `species.yaml`: materials follow `tool_user` (troll and dragonkin refused); food follows diet; unknown kind not gated. No species list hard-coded beyond the content's own.
- T2: wolf, spider, small_plant_eater next to a wood node get no harvest goal; human does. small_plant_eater with wood nearer than grass still gets the grass node.
- T3: the provider offers no forbidden node; a material blocker gives a non-gatherer no destination.
- T4: a non-gatherer arriving on a node objective writes no INTERACT and ends WAY_CLOSED; a dispatched INTERACT fails CANNOT_GATHER and releases the task.
- T5: `enforce` with a forced INTERACT: no transfer, node charges unchanged, rejection counted.
- T6 (scene, needs PR #1424): a wolf and a human beside the same wood node, both after a visit. The human gathers; the wolf does not and goes on with something else instead of standing there. Control: the wolf's species with `tool_user`, where the wolf gathers.
- Existing, expected to change: `tests/unit/ai/test_hunt_steps.py` last assert (wolf on wood becomes 0). No trait pins change.
- Run: `tests/unit/{ai,content,engine,resource,world,strategic}`, `tests/integration`, `tests/mechanic_scenarios` (slow in touched domains), `tests/architecture` (true-map lookup and import rules), mypy, code-health gate.

## Watch after merge
Wood and ore taken by animals falls to none; wolves' time with no goal. Wrong if a tool user stops gathering. No full-world run before the merge (#1093 8024911069).
