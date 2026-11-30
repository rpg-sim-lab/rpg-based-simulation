---
status: active
layer: engine
authority: P2
audience: agent
ticket_id: TCK-20261129-A-BODY-KILLED-IN-THE-ACTIONS-PHASE-STILL-MOVES-AND-IS-KILLED-AGAIN
artifact_type: investigation
tags: []
---

# Investigation: why a body killed in the actions phase still moved

Written at close (hand-orchestrated close, 2026-11-30).

- The movement phase skips bodies by the tick-start snapshot, so a body killed in the actions phase still took its queued step (PANIC_RETREAT).
- `MovementSystem.resolve_move` opportunity attack then killed it again and merged a second KILL_REWARD; apply has no dedup (conservation.py:205-216).
- Latent on main (the engagement hold read the hitter's task); exposed by PERC-02b/3b (#1024).
- Executed: the two XP tests on 3b head 5d0fb3f10 fail unpatched (got 20, got 0) and pass with the movement.py patch.
- Later phases read the snapshot too; tagged A (interaction_routing, paid_information) or B (position_swaps, guild_visit, occupancy), inspected only.
