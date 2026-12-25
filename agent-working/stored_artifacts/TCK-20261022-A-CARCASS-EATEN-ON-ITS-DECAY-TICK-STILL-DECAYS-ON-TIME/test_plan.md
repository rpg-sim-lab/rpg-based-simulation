---
status: active
layer: economy
authority: P1
audience: agent
artifact_type: test_plan
ticket_id: TCK-20261022-A-CARCASS-EATEN-ON-ITS-DECAY-TICK-STILL-DECAYS-ON-TIME
phase: open
date: 2026-12-25
tags: []
---

# Test plan

- Real-kernel scenario with default flags: a carcass eaten on its decay tick is gone after that tick, the eater keeps the meal, the record holds the remainder. Two kinds of taker (an eater, and a looter of another kind). Control: the same meal with main's re-insert put back: the body is still there one tick later. The nobody-eats case is an extra row.
- Two takers on the decay tick; the tick before the decay tick; total before = taken + ground + decayed.
- Unit, in the re-added file: part meal; last meat eaten; part loot with coin and goods left (they reach the ground that tick); meat books balance in each.
- Unchanged: whole-body loot on the decay tick; a decayed body leaves its goods.
- Run: unit engine, resource, observability, pipeline; architecture; mechanic scenarios.
