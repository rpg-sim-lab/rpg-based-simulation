---
status: active
layer: observability
authority: P2
audience: agent
ticket_id: TCK-20261224-A-HEAL-ON-THE-TICK-OF-A-HIT-HIDES-THE-HIT-FROM-THE-EVENT-STREAM
artifact_type: test_plan
date: 2026-12-25
tags: [combat]
---

# test_plan: TCK-20261224-A-HEAL-ON-THE-TICK-OF-A-HIT-HIDES-THE-HIT-FROM-THE-EVENT-STREAM

## Proof
| claim | test |
|---|---|
| a heal does not hide a hit | scenario, default flags, two kinds: hit 7 beside heal 10, and the control without the heal, show the same `combat_damage` |
| the land does not hide a hit | the same hit on hazardous land shows 7, and `hazard_drain_applied` shows the drain |
| two attackers give two rows | shaper unit test |
| drain or hunger alone is no hit | existing exclusion tests |
| near-death and lethality follow the health rule | unit tests with a heal beside the hit |
| a body killed beside a large heal does not abandon | agency unit test |

Item 3 is done (f0705bb49): both shaper test files build real `CombatUpdate`s, 59 passed, no expected value changed.
