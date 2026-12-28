---
status: historical
layer: economy
authority: P2
audience: agent
ticket_id: TCK-20261226-SHOPS-CARRY-GEAR-AND-BODIES-BUY-BETTER-GEAR
artifact_type: test_plan
phase: done
date: 2026-12-28
tags: [cognition]
---

Written at close.

## Proof Plan
- Level: real kernel (mechanic scenario) and unit.
- Proof kind: treatment against control.
- Oracle source: the plan's rules (buy only with coin above the reserve, a known shop, a better piece).
- Expected effect: the body walks, buys once, wears the piece; coin and items are conserved.
- Selection: `tests/mechanic_scenarios/test_a_body_buys_better_gear.py`, `tests/unit/engine/test_gear_buy_errand.py`, `tests/unit/engine/test_gear_offer.py`, `tests/unit/content/test_gear_settings.py`, `tests/unit/observability/test_gear_buy_events.py`.
