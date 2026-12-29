---
status: active
layer: combat
authority: P1
audience: agent
artifact_type: test_plan
ticket_id: TCK-20261229-LEAVING-A-FIGHT-IS-AN-ORDINARY-STEP
date: 2026-12-29
tags: []
---

# Test plan

- Unit: movement (step beside a hostile, retreat of both styles), the held flight's end (far enough: one memory per fled body; caught, turned to strike, or the pursuer dead: none; fewer pursuers: only the one left behind), legality (a blow below a full bar refused, the bypass by its new name), decision bids (no lethal term), event shapers.
- Scene, real kernel, two pairs of kinds: the step costs no health; a chase of at least 60 ticks has at most one blow per filled bar; old code fails it.
- Existing scenes that name the free blow: see the list from `git grep -il "free swing\|opportunity"` under tests.
- mypy over every changed source file; tests/unit/{movement,combat,tactical,engine,observability,strategy}, tests/mechanic_scenarios files found above, tests/simulation_quality for the event rows.
