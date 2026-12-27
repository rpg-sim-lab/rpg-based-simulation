---
status: active
layer: combat
authority: P1
artifact_type: test_plan
audience: agent
ticket_id: TCK-20261226-A-WOUNDED-ARCHER-LOSES-ITS-REACH
phase: open
date: 2026-12-26
tags: [combat]
---

# TCK-20261226-A-WOUNDED-ARCHER-LOSES-ITS-REACH: Test plan

## Proof Plan
| Claim | Proof | Level |
|---|---|---|
| A wounded archer keeps its reach and shoots from it | `test_a_wounded_archer_keeps_its_reach.py`, goblin archer and lizardfolk shaman, real kernel, default flags | scenario |
| Under the old rule it walks up | the same scenes, `old_rule` arm (the recompute starts from 1) | control |
| A level change keeps it | `test_a_level_change_keeps_the_reach` | scenario |
| Spawn records it; take-off and broken weapon give it back; hash, read-only view, pickle, old checkpoint | `test_own_reach_survives_a_recompute.py` | unit |
| Nothing else moves | kit: architecture, unit domains, mechanic scenarios, mypy, health, imports | suite |

Watch after merge: kills by goblin archers.
