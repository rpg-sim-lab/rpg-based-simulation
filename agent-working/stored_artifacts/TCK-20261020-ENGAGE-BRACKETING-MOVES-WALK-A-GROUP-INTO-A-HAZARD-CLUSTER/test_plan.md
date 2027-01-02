---
status: historical
layer: strategy
authority: P2
audience: agent
artifact_type: test_plan
ticket_id: TCK-20261020-ENGAGE-BRACKETING-MOVES-WALK-A-GROUP-INTO-A-HAZARD-CLUSTER
date: 2027-01-02
tags: []
---

# Test plan

- Real kernel with a control: a human leaves the bracketing place on harmful land alone, a goblin takes it; at level 0 both take it.
- Unit, for each of the four places: from harmless ground not taken; from equally harmful ground taken; taken by a body that endures the land.

## Proof Plan
- level: unit rows and one real-kernel scene
- proof kind: failing first, with controls that differ in one thing
- oracle source: Bible ch04 "No Fighting Place On Worse Land"
- expected effect: no step onto worse land for a better place in a fight
- selected commands: `tests/unit/engine/test_fighting_place_on_worse_land.py`, `tests/mechanic_scenarios/test_no_step_onto_worse_land_for_a_better_fighting_place.py`
