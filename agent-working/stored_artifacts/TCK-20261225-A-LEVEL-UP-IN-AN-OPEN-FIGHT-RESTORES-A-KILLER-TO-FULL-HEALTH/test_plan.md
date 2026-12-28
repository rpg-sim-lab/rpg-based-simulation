---
status: historical
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261225-A-LEVEL-UP-IN-AN-OPEN-FIGHT-RESTORES-A-KILLER-TO-FULL-HEALTH
artifact_type: test_plan
tags: [cognition]
date: 2026-12-27
---

# Test plan

| Case | Where |
|---|---|
| Wounded body gains only the added health; stamina full | `tests/unit/engine/test_xp_without_a_level_does_not_refill.py` |
| Two levels in one tick give the sum | same |
| Full health stays full | same |
| Killed in the tick it levels stays dead | same |
| A level that adds no maximum health changes no health | same |
| Person and undead in the real kernel, old refill as control | `tests/mechanic_scenarios/test_a_level_up_keeps_the_wounds.py` |
| Losses still settle before gains | `tests/unit/engine/test_losses_settle_before_heals.py` |

Run: `tests/unit`, `tests/integration`, `tests/mechanic_scenarios`, `tests/tools` and mypy, queued on the commit.
