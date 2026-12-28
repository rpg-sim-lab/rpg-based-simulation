---
status: historical
layer: economy
authority: P2
audience: agent
ticket_id: TCK-20261228-A-FULL-SHOP-PAYS-FOR-GOODS-THAT-THEN-VANISH
artifact_type: test_plan
phase: done
date: 2026-12-28
tags: []
---

# Test plan (TCK-20261228-A-FULL-SHOP-PAYS-FOR-GOODS-THAT-THEN-VANISH)
Written at close: the ticket declares route R2 and these files were not written before the code.

## Proof plan
- Claim: nothing sold is lost: the seller is paid only for what the shop takes.
- Selected commands: the full kit q979 (unit, integration, architecture, SimQ suites, no marker filter); the covering files are `tests/unit/world/test_a_full_shop_buys_only_what_fits.py` and `tests/mechanic_scenarios/test_a_full_shop_buys_nothing.py`.
- Controls: a shop with room buys as before; two sellers in one tick at a shop with room for one.
- Not covered: how often a shop fills in long runs, and what empties one.
