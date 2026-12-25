---
status: active
layer: engine
authority: P1
audience: agent
ticket_id: TCK-20261225-A-BODY-BETWEEN-REGIONS-HAS-NOWHERE-TO-FLEE
artifact_type: test_plan
phase: open
date: 2026-12-25
tags: []
---

# Test plan

Unit rows in tests/unit/combat/test_tactical_destinations.py; real-kernel scenario tests/mechanic_scenarios/test_a_hurt_body_between_regions_flees_the_threat.py on the head and on main's src; affected unit/combat, unit/tactical, unit/engine.

## Proof Plan
- level: unit and real-kernel mechanic scenario
- proof kind: behaviour with a control arm (the same scene on main's src, and inside a region)
- oracle source: rpg-planner's and rpg-designer's ruling of 2026-12-25, recorded in the ticket
- expected effect: a hurt body between regions gets farther from the foe
- selected commands: pytest on the flight scenario, tests/unit/combat/test_tactical_destinations.py and tests/unit/tactical/test_held_panic_falls_through.py
