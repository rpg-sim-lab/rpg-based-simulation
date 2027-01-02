---
status: active
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261213-A-SLEEPING-BODY-DOES-NOT-CHANGE-ITS-PROJECT
artifact_type: test_plan
date: 2027-01-02
tags: []
---

# Test plan

## Proof Plan
- level: unit rows and a real-kernel scene
- proof kind: a sleeper keeps its goal and its tile, and a wake lets it choose again
- oracle source: rpg-designer 2027-01-02, rule 2; divergence 2.267 limit 8
- expected effect: no project change while asleep at debt 50 and 10; a hit and hunger 57 wake
- selected commands: `pytest tests/unit/strategic tests/mechanic_scenarios -k "sleep"`
