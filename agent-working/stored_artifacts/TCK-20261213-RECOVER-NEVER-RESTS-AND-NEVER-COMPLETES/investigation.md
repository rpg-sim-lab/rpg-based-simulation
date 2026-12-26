---
status: active
layer: strategy
authority: P1
audience: agent
artifact_type: investigation
ticket_id: TCK-20261213-RECOVER-NEVER-RESTS-AND-NEVER-COMPLETES
date: 2026-12-25
tags: []
---

# Investigation: recover (read at main dca88986a and PR 1394 head e5c4f534a, nothing run)

## The recover goal
- It starts below 90% health or 90% stamina (`RecoverScorer`), bid (1-health)*80 + (1-stamina)*40. Bed if the inn is a way, else the body's own tile; no own-tile rest beside a present threat.
- On arrival the step is empty: only hunger and fatigue have an arrival act. No completion test exists for recover.
- Resting rates today: natural healing doubles only while asleep; stamina regenerates at the resting rate only in movement mode HOLD.
- A held non-sleep act runs no brain unless the scheduler wakes it. A lodger keeps its bed only while its task is a rest, sleep or meal.

## HOLD
HOLD is a movement mode. The HOLD action is a no-op whose task ends on success; the mode stays until a walk decision resets it. It is used by a chokepoint guard, a wait for quarry and collapse.

## The adventure route's recover (follow-up, traced as far as the arrival)
- Route families `recover` and `own_survival` make a project of kind `recovery` with a `reach_service` objective.
- `reach_service` resolves to a move intent. On arrival the step orders a move to the tile the body stands on: no rest, no bed, no charge.
- An intent `REST_AT_INN` has a handler but no emitter was found in src.
- No completion test for kind `recovery` was found by search. Generic objective completion was not traced.
