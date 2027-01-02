---
status: active
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261212-A-MEAT-EATER-SEES-FOOD-ON-A-MEATLESS-CARCASS-AND-AN-OFF-CENTRE-MARK-IS-PAST-THE-PROBE-DISTANCE
artifact_type: test_plan
date: 2027-01-02
tags: []
---

# Test plan

## Proof Plan
- level: real kernel scene with a control, and unit rows
- proof kind: the same scene differs in one thing and ends differently
- oracle source: the two limit lines chapter 04 carried for this ticket
- expected effect: a meat eater passes by a carcass without meat for it, and a cell seen only in part stays unsearched
- selected commands: `pytest tests/mechanic_scenarios/test_a_hungry_hunter_goes_after_the_prey_it_senses.py tests/unit/ai tests/unit/engine`
