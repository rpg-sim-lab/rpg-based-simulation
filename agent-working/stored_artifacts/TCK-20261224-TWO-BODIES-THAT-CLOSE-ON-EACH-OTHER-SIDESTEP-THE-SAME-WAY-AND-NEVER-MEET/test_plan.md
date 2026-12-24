---
status: active
layer: combat
authority: P2
audience: agent
ticket_id: TCK-20261224-TWO-BODIES-THAT-CLOSE-ON-EACH-OTHER-SIDESTEP-THE-SAME-WAY-AND-NEVER-MEET
artifact_type: test_plan
tags: [combat]
---

# Test plan

`tests/unit/engine/test_closing_bodies_meet.py`, real kernel, default flags; each control switches the two rules off.

- Two bodies: row, column, both with ids swapped, two diagonals; a blow lands, and none in the control.
- Three bodies (the recorded shape); wait count stays within the bound.
- Rule A holds as an arrival and the pursuit ends next tick.
- A fleeing body with a claimed step still sidesteps; a pursuer whose target moves away still steps.
- Two runs of one seed are equal.
- Regression: unit, mechanic_scenarios (slow too), integration, architecture, integrity, and mypy.
