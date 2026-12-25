---
status: historical
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261224-A-FLEEING-BODY-DECIDES-AGAIN-ON-THE-TICK-AFTER-ITS-FLIGHT-LEG-ENDS
artifact_type: investigation
date: 2026-12-24
tags: [cognition]
---

# Investigation: flight leg

Written at close of the code step. Read on main 6a6b62baf: `_critical_item` in the scheduler decides whether an item is brain work; `execute_brain` is shared by the sequential executor and the worker, so one change covers both; `tracked_move_completion_update` is the idle task plus cleared target; `last_moved_tick` is stamped by the movement apply path with the tick that stepped, so the next scheduler pass sees tick - 1.
