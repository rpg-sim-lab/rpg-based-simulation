---
status: historical
layer: strategy
authority: P2
audience: agent
artifact_type: test_plan
ticket_id: TCK-20261225-THE-REGION-STABILIZATION-GOAL-WALKS-BODIES-INTO-THE-DANGER-AND-CHANGES-NOTHING
date: 2026-12-25
tags: [cognition]
---

# Test plan

Written at close (the plan's step list carried the tests).

- Unit: a live record of a retired kind ends GOAL_RETIRED in the expiry pass, and a body whose current project is retired holds the next goal after the same pass (tests/unit/strategic/test_retired_goal_records.py).
- Real kernel: tests/mechanic_scenarios/test_nobody_walks_into_a_hazard_to_stabilise_it.py: townsperson, goblin, hungry goblin, old save.
- Control: the first two cases on main before the change, where they are expected to fail.
- Static and CI: mypy, code health, import contracts, the CI lanes.
