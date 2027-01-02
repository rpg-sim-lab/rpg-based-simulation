---
status: active
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261225-NO-REST-GOAL-CHOOSES-A-HOME-SO-AN-INTERRUPTED-REST-AT-HOME-IS-DROPPED
artifact_type: test_plan
date: 2027-01-02
tags: []
---

# Test plan

## Proof Plan
- level: unit rows and a real-kernel scene
- proof kind: a known home is chosen as a bed by its service
- oracle source: rpg-designer 2027-01-02, rule 4
- expected effect: the body with coin sleeps at home; without coin on the ground
- selected commands: `pytest tests/unit -k "bed or home"`
