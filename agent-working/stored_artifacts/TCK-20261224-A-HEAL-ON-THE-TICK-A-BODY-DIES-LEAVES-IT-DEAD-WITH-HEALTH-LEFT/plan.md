---
status: active
layer: engine
authority: P1
audience: agent
ticket_id: TCK-20261224-A-HEAL-ON-THE-TICK-A-BODY-DIES-LEAVES-IT-DEAD-WITH-HEALTH-LEFT
artifact_type: plan
date: 2026-12-24
tags: [combat, lifecycle]
---

# plan: TCK-20261224-A-HEAL-ON-THE-TICK-A-BODY-DIES-LEAVES-IT-DEAD-WITH-HEALTH-LEFT

Approved by rpg-planner-ubuntu before code.

1. `src/core/health_rule.py`: `losses_of(update)` and `settle_health(hp, update, max_hp)`. No new field: hits are in `damage_taken`, the land in `hazard_damage`, heals are what is left of `hp_delta`.
2. The apply step decides: `CombatPatch` settles health and life follows it. Hunger and natural healing join in the passive step beside it. The level-up refill skips a body that is dead; its condition line is not edited (rpg-level-up-gains-read-no-role changes it).
3. The steps that name a death earlier read losses only: the land step, near-death hardening, and the working bodies of the actions and movement passes (`ApplyPath._apply_mid_tick`).
4. The death ledger reads the hits, not the net.
5. Chapter 01, Death Attribution.

Not done: divergences 2.256 and 2.291 and the parity ledger (milestone pass).
