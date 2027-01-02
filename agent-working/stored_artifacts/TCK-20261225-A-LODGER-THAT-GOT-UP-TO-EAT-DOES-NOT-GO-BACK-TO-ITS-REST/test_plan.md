---
status: active
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261225-A-LODGER-THAT-GOT-UP-TO-EAT-DOES-NOT-GO-BACK-TO-ITS-REST
artifact_type: test_plan
date: 2027-01-02
tags: []
---

# Test plan

## Proof Plan
- level: unit and real-kernel scenes, human and goblin, inn and home
- proof kind: a body up from bed eats and sleeps again; the rest ends once as COMPLETED
- oracle source: ch04 and rpg-designer 2027-01-02, rules 1 and 3
- expected effect: one COMPLETED rest; control debt 15: none returns
- selected commands: `pytest tests/mechanic_scenarios -k "rest or sleep or lodg"`; `pytest tests/unit/ai tests/unit/strategic`
