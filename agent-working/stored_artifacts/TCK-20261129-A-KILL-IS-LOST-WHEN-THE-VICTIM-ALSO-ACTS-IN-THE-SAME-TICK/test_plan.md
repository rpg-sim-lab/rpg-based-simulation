---
status: active
layer: engine
authority: P2
audience: agent
ticket_id: TCK-20261129-A-KILL-IS-LOST-WHEN-THE-VICTIM-ALSO-ACTS-IN-THE-SAME-TICK
artifact_type: test_plan
tags: []
---

# Test plan: same-tick kill survives the victim's action

*Written at close (hand-orchestrated, owner-directed, #715 7254824036 option A1): reconstructs what was done, not a pre-implementation plan.*

File `tests/mechanic_scenarios/test_same_tick_kill_survives_victim_action.py` (5 tests): the no-victim-action control; kill + reward with the victim acting (legality); rejection still recorded; readiness (non-lethal hit kept, rejection recorded, at the phase); no-self-update (stubbed `execute_action`, at the phase).
Executed: 5 pass with the fix, 4 fail without it (the control passes both ways). Gate: tests/unit, integration, architecture, mechanic_scenarios not slow/extra_slow, mypy gate, import contracts, health gate.
