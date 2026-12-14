---
status: historical
layer: combat
authority: P2
audience: agent
ticket_id: TCK-20261214-TOWN-AND-BEAST-PACK-CHOOSE-TO-ENGAGE-AND-STAND-ADJACENT-BUT-EVERY-COMBAT-UPDATE-IS-REJECTED
artifact_type: test_plan
tags: []
---

# Test plan

Written at close (2026-12-14) from the ticket, the run outputs and the planner rulings, not before the change.

- Unit (`test_engagement_candidates.py`): wary wolf gets no posture but records risk; real enemy chosen over a nearer wolf; hunter gets a posture toward prey; a recent hit gives one with no other target; a real enemy keeps it over the biter.
- Integration (`test_phase4_combat_engagement_phase.py`): daytime hostile gets a posture; the same hostile unperceived at night gets none.
- Access audit: the static-read pin.
- Affected directories with ruff, code health and mypy (check_v4); changed files again (check_v5).
- SimQ anchor sample on the head.
