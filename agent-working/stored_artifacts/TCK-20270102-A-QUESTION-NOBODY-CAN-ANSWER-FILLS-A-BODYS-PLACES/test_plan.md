---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20270102-A-QUESTION-NOBODY-CAN-ANSWER-FILLS-A-BODYS-PLACES
artifact_type: test_plan
date: 2027-01-02
tags: [cognition]
---

# Test plan

## Proof Plan
- level: unit rows and one real-kernel scene with control, human and goblin
- proof kind: a question without anybody to ask takes no place; with a known informant it is asked once and ends
- oracle source: rpg-designer 2027-01-02, rules 1 to 4
- expected effect: meal at the same tick with and without an open question
- selected commands: `pytest tests/unit/cognition tests/unit/strategic tests/unit/domains/information tests/integration/scenarios/test_information_seeking_wiring.py` and the new scene

Rows: an informant the body has no card of is not asked; a dead one is not asked; second decision starts no second project; refused, nobody left, time limit, answered: each ends it; quiet spell before and after; an old checkpoint with the field and three stuck projects.
