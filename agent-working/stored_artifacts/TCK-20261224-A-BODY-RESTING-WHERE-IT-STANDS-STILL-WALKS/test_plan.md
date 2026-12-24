---
status: active
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261224-A-BODY-RESTING-WHERE-IT-STANDS-STILL-WALKS
artifact_type: test_plan
tags: []
---

# Test plan

- `tests/unit/strategic/test_resting_in_place_never_walks.py`: slow and fast path, sleep and recover, material blocker, tactical arrival, controls naming a place.
- `tests/mechanic_scenarios/test_resting_in_place_never_walks_in_the_kernel.py`: a moved body stays; with the rule off it walks.
- Regression: the usual unit, scenario, integration, architecture and integrity directories, and mypy.
