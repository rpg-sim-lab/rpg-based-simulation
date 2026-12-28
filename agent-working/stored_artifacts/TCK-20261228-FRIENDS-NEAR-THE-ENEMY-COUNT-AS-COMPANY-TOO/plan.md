---
status: active
layer: combat
authority: P1
audience: agent
artifact_type: plan
ticket_id: TCK-20261228-FRIENDS-NEAR-THE-ENEMY-COUNT-AS-COMPANY-TOO
date: 2026-12-28
tags: [cognition, combat]
---

# Plan

1. **Data.** `power_settings.yaml`: `company_enemy_radius_tiles: 6` with a comment. The same field in the settings record in `src/content/schema.py` (like `company_radius_tiles`: required, strict, at least 1) and in `src/content/power_settings.py`.
2. **One function.** In `power_judgement.py`: `_near_enough(body, friend, enemy, rules)` returns True when `body` is within `company_radius_tiles` of `friend` or within `company_enemy_radius_tiles` of `enemy` (Manhattan). `_company` calls it with friend = other, enemy = observer; `_own_company` with friend = observer, enemy = other. Both keep the distance test before the perception gate, and nothing else in them changes. Correct both docstrings and the field description.
3. **Do not touch** `_reads_alike`, `_sides_with`, `_gated`, the clamp, the numbers 4 and 2, or any caller.
4. **Tests** as in test_plan.md. A test that fails because it held the old distance is changed only if its own text states the old rule; list each one. Any other failure: stop and report.
5. **Docs.** Chapter 04, 13.2: the Company bullet, both sub-bullets, and one sentence that a shared enemy alone never makes a companion. One new divergence entry 2.325, class Intentional Gameplay Change, naming the scene. Mechanism registry: only if the entry for the power judgement states the distance.
6. Correct the ticket. Do not close it; the planner does.

Design-fit: not due. No stored field, no new shared mechanism; the one judgement keeps its shape.
