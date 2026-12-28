---
status: active
layer: economy
authority: P2
audience: agent
ticket_id: TCK-20261201-A-STILL-BODY-ON-A-NODE-GATHERS-ONE-POINT-A-TICK-WITHOUT-ACTING
phase: open
artifact_type: investigation
date: 2026-12-26
tags: [economy]
---

# Investigation (main eb7b9d669, by reading; the ticket's finding and rpg-implementer-ubuntu-3's probe are by real ticks)

Progress is added by three places:
1. `InteractionPhase.route_interaction_intent`: +1 for any dirty body whose navigation target is a node, ground item or corpse tile. No position, task or choice check.
2. `tactical_objective._reach_location_step`: the arrival decision stages the INTERACT task and +1, paying nothing.
3. `CoreActions.execute_interact`: the act, +1 and readiness -100. No reach check. It refuses a non-node id (SOURCE_MISSING).
`systems/world_systems/harvesting.py` also adds progress and has no importer.

Held work = `task.work_kind == ENTITY_ACT` and `payload.action == INTERACT` (the scheduler runs no brain for it). `tactical_objective._harvest_at_node` calls the act from a decision and stages no task.
Nothing chooses a ground item or corpse for looting: those are taken only by path 1 (rpg-planner confirmed, ruling A).
A shift uses the same record (`kind="work"`, target a building id, which can equal a node id).
