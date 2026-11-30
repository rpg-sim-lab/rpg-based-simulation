---
status: active
layer: engine
authority: P2
audience: agent
ticket_id: TCK-20261129-A-BODY-KILLED-IN-THE-ACTIONS-PHASE-STILL-MOVES-AND-IS-KILLED-AGAIN
artifact_type: test_plan
tags: []
---

# Test plan

Written at close (hand-orchestrated close, 2026-11-30).

- tests/unit/movement/test_body_killed_this_tick_does_not_move.py: killed body takes no move and is not hit again; living control steps and pays its opportunity attack; skip path; guard table.
- Red: 2 of 4 fail without the fix. Green: 4 pass.
- XP file on 3b head 5d0fb3f10: red without the patch, green with it.
- S10 directories: tests/mechanic_scenarios, tests/unit, tests/integration, tests/architecture, tests/unit/engine checkpoint and digest.
