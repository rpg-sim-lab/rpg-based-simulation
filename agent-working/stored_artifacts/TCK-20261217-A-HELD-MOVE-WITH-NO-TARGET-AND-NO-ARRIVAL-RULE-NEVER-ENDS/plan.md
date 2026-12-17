---
status: active
layer: engine
authority: P1
audience: agent
ticket_id: TCK-20261217-A-HELD-MOVE-WITH-NO-TARGET-AND-NO-ARRIVAL-RULE-NEVER-ENDS
artifact_type: plan
tags: [combat]
---

# Plan

Ruled by rpg-planner 2026-12-17: alternative A, narrowed.

1. In `MovementCandidateSelector.arrived_in_area`, a move with no target_id and no arrival rule of its own ends within one tile of its target_position.
2. Every move with its own rule keeps it; KEEP_WALKING's exact-point rule moves into the same function.
3. Docs: kernel.md, tactical_contract.md section 5, divergence 2.274 and the 2.113 / 2.273 text, COMB-371.

Not taken: B (end after N ticks without progress); it is filed only if the kit shows an OFF-point hold of 20 ticks or more.
