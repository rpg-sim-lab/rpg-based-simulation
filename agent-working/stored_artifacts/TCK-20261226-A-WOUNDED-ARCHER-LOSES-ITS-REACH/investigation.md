---
status: active
layer: combat
authority: P1
artifact_type: investigation
audience: agent
ticket_id: TCK-20261226-A-WOUNDED-ARCHER-LOSES-ITS-REACH
phase: open
date: 2026-12-26
tags: [combat]
---

# TCK-20261226-A-WOUNDED-ARCHER-LOSES-ITS-REACH: Investigation

- `recalculate_combat_stats` sets `atk_range = 1` and only a MAIN_HAND weapon with `range` replaces it. `apply.py` writes the result to `combat.range` on a wound, level, equipment, attribute, skill, trait or class change.
- `base_hp/atk/def/evasion` have one writer, `builder._with_residual_base_terms`, reached by every spawn path that opts in with `spawn_combat_stats_are_final()`.
- `range` had no base term.
- `survivor_rebuild` calls the recompute without any base term; `CarryForward` holds no reach.
- Checkpoint schema: a new slotted field must be last and have a `FIELD_RULES` row.
- Archetypes with reach over 1: 9 of 30.
- PROG-127 already records that spawn and recompute disagree on attack range and `Move_Cost`.
