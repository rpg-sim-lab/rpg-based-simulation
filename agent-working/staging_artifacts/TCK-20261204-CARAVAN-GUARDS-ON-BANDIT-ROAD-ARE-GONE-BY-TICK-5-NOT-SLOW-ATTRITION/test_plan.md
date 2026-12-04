---
status: active
layer: world
authority: P2
audience: agent
ticket_id: TCK-20261204-CARAVAN-GUARDS-ON-BANDIT-ROAD-ARE-GONE-BY-TICK-5-NOT-SLOW-ATTRITION
artifact_type: test_plan
tags: []
---

# Test plan: caravan-guard losses investigation

This is an investigation only: no behaviour changes, so no unit test is added or changed.
- **Evidence checks:** Step A's output is valid only when it is non-empty, has all 15 cell sections, and names its head and input.
- **Pre-registered readings** (G1, G2 and G3, plus the t3 line) are in plan.md, fixed before the run.
- **If a fix ticket follows** (C2, C3 or C4): it carries its own works/doesn't signal, which is guards alive at t60 and their HP curve, and a revert path.
