---
status: active
layer: strategy
authority: P2
audience: agent
artifact_type: test_plan
ticket_id: TCK-20261226-A-WALK-ENDS-WITH-THE-GOAL-IT-BELONGS-TO
date: 2026-12-26
tags: [cognition]
---

# test_plan: TCK-20261226-A-WALK-ENDS-WITH-THE-GOAL-IT-BELONGS-TO

- Real kernel: two kinds, two goals (hunger and rest): after the goal ends the body holds no target and stays, also pushed off; control without the rule walks back.
- A suspended goal keeps its walk; a new goal in the same tick keeps its walk, also at the same tile; another clear (rest, hold) is not undone; a held move ends.
- Real kernel, two kinds: a body's project ends in mid-flight, the threat stays. The distance to the threat does not shrink and it goes on fleeing (not only that a target is or is not set).
- Real kernel, two kinds: the threat goes away, the project has ended: the leftover flight point is cleared and the body does not walk to it.
- A group follower whose own project ends still keeps up with its group (a scene row or a read line).
- `tests/mechanic_scenarios/test_a_body_with_goods_and_no_goal_stays_where_it_is.py` stays green.
- Whole unit, scenario and named integration trees (movement changes).
