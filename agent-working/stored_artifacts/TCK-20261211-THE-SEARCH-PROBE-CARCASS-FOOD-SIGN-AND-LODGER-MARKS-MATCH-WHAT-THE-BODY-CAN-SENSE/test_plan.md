---
status: active
layer: strategy
authority: P2
audience: agent
artifact_type: test_plan
ticket_id: TCK-20261211-THE-SEARCH-PROBE-CARCASS-FOOD-SIGN-AND-LODGER-MARKS-MATCH-WHAT-THE-BODY-CAN-SENSE
tags: []
---

# test plan

Written after the code (2026-12-12).

| Claim | Test |
|---|---|
| gear-only carcass shows no food | tests/unit/engine/test_known_places_gone_and_carcass_sign.py |
| probe asks at the worst-case centre-mark distance | tests/unit/engine/test_search_cells.py (passes on old code) |
| lodger writes no proximity or arrival mark | tests/unit/engine/test_search_cells.py |
| future refusal locks nothing; a fresh refusal replaces it | tests/unit/engine/test_search_cells.py |
| with_refusals reads the settings passed | tests/unit/engine/test_search_cells.py |
| 5a, 5c stay not reproduced | tests/unit/ai/test_search_step.py |

Not covered: the settings argument at the `_known_places_write` call site.

Runs: mypy first, import contracts, code health, tests/unit (ai, engine, world, observability, strategic, tactical), registry pins, tests/architecture, tests/integration, tests/mechanic_scenarios; then the three gate worlds base against head.
