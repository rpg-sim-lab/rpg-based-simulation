---
status: active
layer: engine
authority: P2
audience: agent
ticket_id: TCK-20261129-A-BODY-KILLED-IN-THE-ACTIONS-PHASE-STILL-MOVES-AND-IS-KILLED-AGAIN
artifact_type: plan
tags: []
---

# Plan: a body killed earlier in the tick takes no move

Written at close (hand-orchestrated close, 2026-11-30): this records the approach as built.

1. In `MovementPhase.route_movement_intent`, after the tick-start liveness guard, skip a body whose merged update kills it (`_killed_this_tick`).
2. `_killed_this_tick` applies the merged update with the one apply rule (`ApplyPath._apply_entity_update`) and reads alive/active. An update with no combat and no lifecycle part returns False without applying.
3. Movement only. Later phases (position_swaps, interaction_routing, guild_visit, paid_information, occupancy) are tagged in the ticket, not changed.
4. Docs: Bible ch02 note, divergence 2.231, parity COMB-362.
