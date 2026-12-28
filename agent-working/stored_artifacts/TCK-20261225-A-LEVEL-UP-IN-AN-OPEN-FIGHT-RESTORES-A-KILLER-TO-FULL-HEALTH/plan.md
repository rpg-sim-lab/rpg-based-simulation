---
status: historical
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261225-A-LEVEL-UP-IN-AN-OPEN-FIGHT-RESTORES-A-KILLER-TO-FULL-HEALTH
artifact_type: plan
tags: [cognition]
date: 2026-12-27
---

# Plan: a level-up keeps the wounds

Rule (owner, #1093 8083793468): on a level-up maximum health rises by what the level gives, and current health by the same amount. Missing health stays missing. Every kind, every way of gaining a level. Stamina keeps its full refill.

1. `src/engine/apply.py`, `ApplyPath._compute_entity_changes`, the block "Refill only when the level REALLY rises": in place of `hp = new maximum`, current health becomes the health after this tick's losses plus the rise of the maximum in this recompute (never negative). `_health_after_refill` keeps its two guards: never above the maximum; a body the losses ended gains nothing. Name it for what it now does.
2. Several levels in one tick give the sum, because the recompute sees the old and the final maximum once.
3. The 20 health per level (`hp_per_level`, src/engine/evolution.py) is removed with its setting: it is a heal, not a rise of the maximum (ruling of rpg-planner, 2026-12-27).
4. Unit tests and one real-kernel scene with the old refill as the control (undead and person).
5. `docs/mechanics/01_entity_anatomy.md` (Level Up Rewards, Restore) and divergence 2.323; entry 2.259 points to it.

Scope guards: no new setting, no stored field, no kind, role or fight-state test, no new event (level-ups are recorded).

Design-fit: not triggered, because no durable record, shared mechanism or cross-domain seam is added.
