---
status: active
layer: world
authority: P1
audience: agent
ticket_id: TCK-20261204-TERRAIN-HAZARD-DRAIN-KILLS-WITHIN-SECONDS-NOT-OVER-A-CAMPAIGN
phase: inprogress
date: 2026-12-24
tags: []
---

# Investigation

- The only code that computes the drain is `EnvironmentService.calculate_hazard_drain`, called by `WorldDynamicsSystem.resolve_dynamics` for every living body on every tick. Nothing else in `src/` repeats the formula.
- Shipped worlds with hazardous regions: frontier_living_world 5 (levels 2 to 4), frontier_marches 7, frontier_extended 8, crowded_frontier 3, urban_political none.
- Readers of the drain (death ledger, event shapers, extractor, lifecycle attribution) key on `hazard_damage` or `outcome_kind` of the tick; none assumes a loss on every tick.
- Found by the independent review: a starving body at 2 HP that loses 1 HP to the land and 1 HP to hunger on one tick stood at 0 HP, alive, with no cause. The flaw is older than this change (the land writes `alive_set` True before the hunger loss is taken, and the patch kept it); the old drain ended the body on the next tick, the new one may not come for many. All five writers of `alive_set` in `engine/combat.py` have the same shape, so a surviving hit plus hunger could do it too. All six writers write True only where their own loss leaves the body above 0 HP, so none relies on True at 0.
- Limit found by the review: where trauma is above 50 a region's level grows 0.01 per tick. The rate then changes every tick and the whole points drift from the exact loss (60 max_hp from level 3.0: 182 to 330 ticks against 275). Sent to rpg-designer through the planner; stated as a limit in 2.291.
