---
status: historical
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261226-A-BACKOFF-END-STAMPS-NO-BLOCKER-AND-A-SHOPPING-ABANDON-IS-UNTYPED
artifact_type: test_plan
tags: [cognition]
date: 2026-12-27
---

# TCK-20261226-A-BACKOFF-END-STAMPS-NO-BLOCKER-AND-A-SHOPPING-ABANDON-IS-UNTYPED: test plan

Written at close, 2026-12-27.

Level: unit, run in host run q960 on `2201f5bc0a`.

| Point | Test |
|---|---|
| the backoff end stamps the blocker in the same update | tests/unit/strategic/test_rejection_backoff.py |
| the shopping end carries `PLACE_GONE` and the tick | tests/unit/resource/test_domain_8_economy.py |
| every end site passes a tick and stamps | tests/unit/strategic/test_project_end_sites.py |
