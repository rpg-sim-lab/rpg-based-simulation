---
status: active
layer: strategy
authority: P2
audience: agent
artifact_type: test_plan
ticket_id: TCK-20270101-A-HUNGRY-BODY-WITH-COIN-STANDS-ALL-NIGHT-AT-A-PLACE-THAT-GIVES-NO-MEAL
date: 2027-01-02
tags: []
---

# Test plan
The scenes, rows and controls are in plan.md, per ticket.

## Proof Plan
- level: unit rows and real-kernel scenes
- proof kind: the fault shown first, each scene with a control that differs in one thing
- oracle source: Bible ch04 and rpg-designer's rules in the tickets
- expected effect: no body stands over 100 ticks awake on one tile for food it cannot get
- selected commands: the new scene files, `tests/unit/ai/test_search_step.py`, `tests/unit/ai/test_opening_steps.py`, `tests/unit/engine/test_search_cells.py`, `tests/unit/engine/test_errand_search.py`
