---
status: active
layer: engine
authority: P1
audience: agent
ticket_id: TCK-20261217-A-HELD-MOVE-WITH-NO-TARGET-AND-NO-ARRIVAL-RULE-NEVER-ENDS
artifact_type: investigation
tags: [combat]
---

# Investigation

Read at a4d5ac101 (inspected, not executed).

## Writers of a held ENTITY_MOVE with no target_id
PANIC_RETREAT (tactical.py:286, :560), SAFETY_PRESSURE_RETREAT (:327), REGROUP (:384), STALEMATE_BREAK (tactical_hold.py:67), LEASH_RETURN (:83), KEEP_WALKING (:113), AVOID_HOSTILE (:136), FLEE_THREAT / KEEP_DISTANCE (tactical_avoid.py:50).

## End rules
All have an arrival rule except STALEMATE_BREAK. Wakes only re-decide; an empty brain answer keeps the task. KEEP_WALKING can miss its exact tile (inferred).

## Observed (crowded_frontier s42, q72 body dumps)
Body 19 on 30186b082: STALEMATE_BREAK for 690 ticks on its own tile. Base body 9: 40 ticks, fractional point.

## Found after q75

The near-wild walk harness staged a no-target move and relied on it being held for ever (q79 trace). It now keeps ordering `KEEP_WALKING`.
