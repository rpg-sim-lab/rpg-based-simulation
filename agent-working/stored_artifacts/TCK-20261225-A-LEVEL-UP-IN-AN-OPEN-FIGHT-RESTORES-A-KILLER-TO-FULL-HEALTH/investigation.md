---
status: historical
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261225-A-LEVEL-UP-IN-AN-OPEN-FIGHT-RESTORES-A-KILLER-TO-FULL-HEALTH
artifact_type: investigation
tags: [cognition]
date: 2026-12-27
---

# Investigation

- Health was written twice on a level: `EvolutionSystem.evaluate` added `hp_per_level` (20) per level, and the apply step set health to the new maximum.
- The maximum is derived from the attributes and gear; it reads neither the level nor `hp_per_level`, so the 20 was a heal (ruling of rpg-planner, 2026-12-27: remove it).
- `ApplyPath._apply_entity_update_to_dict` sees the body's tick-start maximum and the recomputed one, so several levels in one tick give one difference.
- No other place under `src` refills health on a level.
