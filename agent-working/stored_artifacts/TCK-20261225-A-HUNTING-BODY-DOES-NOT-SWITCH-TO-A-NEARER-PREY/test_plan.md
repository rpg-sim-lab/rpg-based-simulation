---
status: active
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261225-A-HUNTING-BODY-DOES-NOT-SWITCH-TO-A-NEARER-PREY
artifact_type: test_plan
date: 2027-01-02
tags: []
---

# Test plan

## Proof Plan
- level: real kernel scene with a control, and unit rows
- proof kind: the same scene differs in one thing and ends differently
- oracle source: the quarry rule in chapter 04, Hunting
- expected effect: a switch to clearly nearer prey, none between two at about equal distance, none once the quarry is hurt
- selected commands: `pytest tests/mechanic_scenarios/test_a_hungry_hunter_goes_after_the_prey_it_senses.py tests/unit/ai tests/unit/engine`
