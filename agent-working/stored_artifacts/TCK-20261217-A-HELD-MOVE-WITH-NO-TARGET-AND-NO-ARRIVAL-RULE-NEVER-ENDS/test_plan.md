---
status: active
layer: engine
authority: P1
audience: agent
ticket_id: TCK-20261217-A-HELD-MOVE-WITH-NO-TARGET-AND-NO-ARRIVAL-RULE-NEVER-ENDS
artifact_type: test_plan
tags: [combat]
---

# Test Plan

- Unit: `tests/unit/engine/test_move_completes_on_arriving_in_its_area.py` (the reversed assertions, STALEMATE_BREAK, a live named entity keeps the hold).
- Kit: touched domains with slow tests, contracts, mypy, ruff, the held-move headline, a SimQ sample, the hunger fix arm, twins.
- Acceptance probe: in the three s42 worlds at 5000 ticks, LONG stationary no-target holds ON their point are 0 on head; OFF-point holds are reported.
