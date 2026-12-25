---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261201-THE-TOWN-FALLBACK-RESETS-A-GATHERER-THAT-CARRIES-AN-ITEM
artifact_type: plan
date: 2026-12-25
tags: []
---

# Plan: the gatherer that lost its progress

Written after the close, 2026-12-25: this ticket was closed inside the #1365 batch with no artifacts folder. This file records what happened; nothing here was written before the work.

- No plan of its own. The designer's ruling that rpg-planner dispatched on 2026-12-25 (a body with goods and no goal stays where it is) removes the fallback, and the work was done by TCK-20261225-A-BODY-WITH-GOODS-AND-NO-GOAL-IS-WALKED-TO-THE-NEAREST-TOWN; its plan is that ticket's.
- Revert: revert the #1365 merge (c1deaa678); no state migration.
