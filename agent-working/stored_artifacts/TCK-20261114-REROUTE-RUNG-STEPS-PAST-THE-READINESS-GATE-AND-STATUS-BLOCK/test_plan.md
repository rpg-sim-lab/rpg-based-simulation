---
status: active
layer: combat
authority: P2
audience: agent
artifact_type: test_plan
ticket_id: TCK-20261114-REROUTE-RUNG-STEPS-PAST-THE-READINESS-GATE-AND-STATUS-BLOCK
phase: done
date: 2026-12-25
tags: [combat, legality, engine]
---

# Test plan

Real kernel, `run_with_control`, default flags, at least two kinds (goblin and orc). Stored walk target, step tile occupied, sidesteps closed, one free neighbour, `wait_count` 2.

| row | treatment | control | expected |
|---|---|---|---|
| exhausted, reroute | readiness below cost, no regeneration | fit body | holds its tile; control reroutes out |
| frozen; stunned | status staged | fit body | holds; control reroutes |
| exhausted and frozen, yield | higher priority than the occupant | fit body | nobody moves; control displaces and steps |
| refused past 5 beside a hostile | exhausted, engaged | fit body | no free swing, target dropped |
| recovery | regeneration on | none | steps once ready, `wait_count` 0 |
| HOLD recovery (10 ticks) | exhausted, HOLD, regeneration on | none | target kept, no congestion blocker, then steps (holds only under ruling c) |
| free swing, exhausted past 5 | refused, engaged | fit body steps away | no swing; the control is struck |
| free swing, occupancy past 5 | fit body, jam, engaged | fit body steps away | no swing (ruling b); the control is struck |

Every treatment row must fail on main. Then: unit engine, mechanic_scenarios, tools, architecture.
