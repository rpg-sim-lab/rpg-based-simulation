---
status: historical
layer: simulation
authority: P2
audience: agent
artifact_type: test_plan
ticket_id: TCK-20261212-EACH-BODY-HAS-A-HAZARD-TOLERANCE
date: 2027-01-01
tags: []
---

# Test plan

- Unit: the table's values, an unknown hazard name or a value outside 0 to 1 stops the load, a body without a species row takes the whole damage.
- Every shipped world: no start group is harmed by its own home.
- Real kernel: a human and a goblin on the same land; control, the same land at level 0.
- The tests that read the faction field change to the species rule.

## Proof Plan
- level: unit, content and one real-kernel scene
- proof kind: behaviour of the land's damage per kind, and a rule over the shipped worlds (nobody starts on land that harms him)
- oracle source: ch05 "Hazard Tolerance" and the species rows (shares 0, a half, 1)
- expected effect: on the same land a human loses half, a goblin nothing; no body of a shipped world starts on harmful land
- selected commands: `pytest tests/unit/world/test_hazard_tolerance.py tests/unit/worldassembly/test_home_land.py tests/mechanic_scenarios/test_land_takes_by_the_kind_that_stands_on_it.py`
