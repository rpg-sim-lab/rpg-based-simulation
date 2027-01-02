---
status: historical
layer: combat
authority: P2
audience: agent
ticket_id: TCK-20270102-WOUNDS-HEAL-IN-KINDS
artifact_type: test_plan
tags: [combat]
---

# Test plan: wounds heal, in kinds

The "Acceptance Criteria Map" and the "Verify" line of each step in plan.md are the map. Around them:

| Run | New tests | Older tests to run |
|---|---|---|
| Rows, and the blow picks the kind | the rows and their load checks; sword, staff, skill and area blows; exactly 25 and 20 in 100 | units of content, combat, core, tactical; the blow scenes |
| The record, saves, hash | an old save loads with kinds from the data; the hash covers the new number | units of core, engine, kernel; checkpoint tests |
| Healing | pace, rest, scars, two wounds at once, starving, dead; a level-up on the same tick | units of engine, progression, observability |
| Scene | a person and a wolf, three wounds, with two controls | the wounded archer and the level-up scenes |
| Daily count, documents | counts by kind and by day | the daily report tests, document and parity checks |

On each pull request: the own scene, the slow files of the touched parts, mypy; CI is the full round.
