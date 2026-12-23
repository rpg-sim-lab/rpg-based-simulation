---
status: historical
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261221-M1-R3B-ROLE-NAME-PRIVILEGES-AND-DEAD-ROLE-BRANCHES-ARE-REMOVED
phase: done
artifact_type: plan
date: 2026-12-22
tags: []
---

# TCK-20261221-M1-R3B-ROLE-NAME-PRIVILEGES-AND-DEAD-ROLE-BRANCHES-ARE-REMOVED — plan

Order, one commit per group. Pending rpg-planner approval; no code yet.
1. U-01: hostile -> continue, no role exception.
2. U-02: delete both role tests; cost fields stay at 0; record HIRE_SUPPORT unreachable.
3. R3-09: delete the else branch.
4. R3-14: delete the SHOPKEEPER, HERO, GUARD boosts; WORKER stays (R3-13).
5. R3-15: delete combat_lean end to end (builder, parent_*_role params, genetics parameter and _COMBAT_ATTRS, archetype_factory argument).
6. R3-06: delete get_aura_multipliers, its movement.py call and test_aura.py.
7. R3-07: delete the method, its unit test and the architecture pin (testing-planner); mechanisms.yaml entry (rpg-planner).
8. R3-24, U-03, U-04, U-09: delete.
9. Probe allowlist rows (testing-planner), Bible, parity, divergence 2.285 (recheck), kit prepared but not run.
