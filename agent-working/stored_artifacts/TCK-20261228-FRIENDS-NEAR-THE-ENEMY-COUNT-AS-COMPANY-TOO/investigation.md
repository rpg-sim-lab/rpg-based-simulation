---
status: active
layer: combat
authority: P1
audience: agent
artifact_type: investigation
ticket_id: TCK-20261228-FRIENDS-NEAR-THE-ENEMY-COUNT-AS-COMPANY-TOO
date: 2026-12-28
tags: [cognition, combat]
---

# Investigation: which friends count

Read on main 933d37155; nothing was run.

- `judge_power` is the one judgement. `_company` counts the other's side around the other, `_own_company` the observer's side around the observer; each has its own copy of the distance test with `company_radius_tiles` (4).
- Membership is separate and stays: `_reads_alike` for the other's side, `_sides_with` for the observer's own (same faction, same `can_eat` answer, not just stepped away).
- Both counts read the uncapped perceived set and stop at `company_min_bodies` (2), so body order does not matter.
- Three bodies at 1 tile on different sides of one enemy are 2 apart and already count. The rule changes the approach, when friends come from different sides and are 5 to 12 tiles apart.
- Three sides: a third faction is in neither membership test, so the wider distance cannot bring it in. One body can never be in both counts unless it already is today.
- The same distance for the other's side is a real change: enemies close to the observer but far from their friend now count. A lone body between two enemies judges them as two sooner.
