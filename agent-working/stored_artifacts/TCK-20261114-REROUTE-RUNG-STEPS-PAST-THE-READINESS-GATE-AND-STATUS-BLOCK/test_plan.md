---
status: active
layer: combat
authority: P2
audience: agent
ticket_id: TCK-20261114-REROUTE-RUNG-STEPS-PAST-THE-READINESS-GATE-AND-STATUS-BLOCK
phase: inprogress
date: 2026-12-25
tags: [combat, legality, engine]
---

# Test plan

Real kernel, `run_with_control`, default flags, at least two kinds (human and goblin). Stored walk target, step tile occupied, sidesteps closed, one free neighbour, `wait_count` 2.

| row | treatment | control | expected |
|---|---|---|---|
| exhausted, reroute | readiness below cost, no regeneration | fit body | holds its tile; control reroutes out |
| frozen; stunned | status staged | fit body | holds; control reroutes |
| exhausted and frozen, yield | higher priority than the occupant | fit body | nobody moves; control displaces and steps |
| refused past 5 beside a hostile | exhausted, engaged | fit body | no free swing, target dropped |
| recovery | regeneration on | none | steps once ready, `wait_count` 0 |

Every treatment row must fail on main. Then: unit engine, mechanic_scenarios, tools, architecture.
