---
status: active
layer: economy
authority: P2
audience: agent
ticket_id: TCK-20261201-A-STILL-BODY-ON-A-NODE-GATHERS-ONE-POINT-A-TICK-WITHOUT-ACTING
phase: open
artifact_type: test_plan
date: 2026-12-26
tags: [economy]
---

# Test plan

One real-kernel file, local and worker route. Each row has its control.
| Row | Expected | Control |
|---|---|---|
| Node of 15, body beside it with the task | item after one act and 15 points; readiness paid once | same body without the task: progress 0 |
| Walk target on the node, other task | nothing | the row above |
| Held task, node 2 and 6 tiles away | nothing, readiness unspent, task ends OUT_OF_RANGE | 1 tile: gathers |
| Arrival decision, then act | never 2 points in a tick | - |
| Untouched body (no other update) | gains 1 every tick | - |
| Task changes to flight; to attack | progress 0 | small hit: progress kept (today's line) |
| Hit of 10 or more | progress 0 | small hit |
| Node emptied by another body | progress 0; two bodies each progress, the last charge goes to one | two charges: both get one |
| Corpse on the worker's node tile | not started | - |
| One body, one corpse, walk target | same tick as main | - |
| Stunned (unit) | progress 0 | not stunned |

Numbers expected to move: `test_interaction_system` (node routing by target), `test_act_proposal_interaction_once_through_the_real_tick`, `test_a_gatherer_with_goods_keeps_its_progress_through_the_real_tick`, resource conservation and depletion timings; the meal test (first meal earlier or equal). Found by running the suites; any other move is reported.

At the end, once: one small world, about 600 ticks, seed 42, base against head: gathers per kind. First-meal tick of the one-body scene before and after.
