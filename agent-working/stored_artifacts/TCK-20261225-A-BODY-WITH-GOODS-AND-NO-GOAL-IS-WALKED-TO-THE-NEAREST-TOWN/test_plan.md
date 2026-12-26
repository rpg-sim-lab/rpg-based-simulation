---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261225-A-BODY-WITH-GOODS-AND-NO-GOAL-IS-WALKED-TO-THE-NEAREST-TOWN
artifact_type: test_plan
phase: open
date: 2026-12-25
tags: [strategy]
---

# Test plan

- Real-kernel scenario `tests/mechanic_scenarios/test_a_body_with_goods_and_no_goal_stays_where_it_is.py`, default flags: goods alone move nobody (control: empty bag, same tiles); a bag past half still goes by TOWN_RETURN; a carrier with a need keeps the need's target; a stored town-tile target that nothing renews is not held for ever; a goal pointing at a suppressed tile is not written and the body decides again.
- The same file once against main's src, to show the first row is red there.
- Unit: no walk is written for a loaded body by the strategic pass or the redirection pass; a gatherer carrying an item keeps its progress over a twentieth tick (also run against main's src); the true-map allowlist count drops from 15 to 9.
- Affected: unit/strategic, unit/ai, unit/engine, the mutation baseline records test.

## Proof Plan
- level: unit and real-kernel mechanic scenario
- proof kind: behaviour with the same test on main's src
- oracle source: the designer ruling rpg-planner dispatched on 2026-12-25
- expected effect: a body with goods and no goal stays where it is
- selected commands: pytest on the scenario and tests/unit/strategic/test_intelligence_routine_blockers.py
