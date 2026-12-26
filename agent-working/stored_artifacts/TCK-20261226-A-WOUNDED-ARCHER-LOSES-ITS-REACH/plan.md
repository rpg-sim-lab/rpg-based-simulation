---
status: active
layer: combat
authority: P1
artifact_type: plan
audience: agent
ticket_id: TCK-20261226-A-WOUNDED-ARCHER-LOSES-ITS-REACH
phase: open
date: 2026-12-26
tags: [combat]
---

# TCK-20261226-A-WOUNDED-ARCHER-LOSES-ITS-REACH: Plan

1. `CombatComponent.base_range: int = 1`, last field; canonical key only when not 1.
2. Spawn helper writes it from the spawned `range`.
3. Recompute takes `base_range`; `apply.py` passes it.
4. `FIELD_RULES` row, fill 1.
5. Docs: mechanics 01 and 02, core state.

## Deviations
Three existing shape pins were edited to name the new field, approved by rpg-planner (2026-12-26).
