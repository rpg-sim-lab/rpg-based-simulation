---
status: historical
layer: economy
authority: P2
audience: agent
ticket_id: TCK-20261226-BUY-AND-SELL-USE-THE-SHOP-THE-BODY-STANDS-AT
artifact_type: test_plan
phase: done
date: 2026-12-28
tags: []
---

# Test plan (TCK-20261226-BUY-AND-SELL-USE-THE-SHOP-THE-BODY-STANDS-AT)
Written at close: the ticket declares route R2 and these files were not written before the code.

## Proof plan
- Claim: a body at a second shop can buy and sell there; at no shop both return None.
- Selected commands: the full kit q979 (unit, integration, architecture, SimQ suites, no marker filter); the covering file is `tests/unit/world/test_shop_resolves_through_service_reach.py`.
- Not covered: a run of a compiled two-shop world.
