---
status: active
layer: observability
authority: P2
audience: agent
artifact_type: test_plan
ticket_id: TCK-20261224-A-DAY-CHRONICLE-LISTS-DEATHS-KILLS-BIRTHS-AND-TRADES-WITH-CAUSES
phase: open
date: 2026-12-25
tags: []
---

# Test plan

- `tests/unit/api/test_world_chronicle_route.py`: real kernel through the routes (criteria 1, 3, 6).
- `tests/unit/observability/test_chronicle_store.py`: bounds, oldest day first, losses counted (criterion 2).
- `tests/unit/api/test_engine_manager.py`: the death total.

Rechecked on 2026-12-25 against main after #1310: 46 passed.
