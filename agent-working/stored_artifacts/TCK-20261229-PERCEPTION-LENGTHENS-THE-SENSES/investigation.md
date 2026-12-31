---
status: active
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20261229-PERCEPTION-LENGTHENS-THE-SENSES
artifact_type: investigation
date: 2026-12-31
tags: []
---

# Investigation: perception lengthens the senses

Read by rpg-planner on 2026-12-31, on the code with endurance and agility open.

- Every sense goes through one gate, `PerceptionGate.can_perceive`. It takes the distance from its caller and lets the signal fall 4% a tile. Four places ask it: seeing a body, hearing a cry, noticing a place, seeing one's own search cell. Touch is judged apart, by the tiles between the bodies.
- With a normal body's senses, a normal body is seen by day at 11 tiles, more than the ten tiles anybody looks around; at night 6.5. A small body by day 6.5. So a longer sense shows at night, for small bodies, for places and for cries.
- What perception does today: one more lead kept per three points, a little more certainty about an opponent's strength, and "poor perception" below 4. The certainty stays as it is.
- Nobody is born with a perception other than 5: no spawn table, stat profile or birth sets it. `attribute_bias: perception: high` in two stat profiles is read by no code. A kind's sharp senses are its sense words, so counting from 5 does not count them twice.
- The species words `perception: high` and so on are read by the level-up choice only. They were without effect while perception was closed.
- What an attribute point gives is one data table (`attribute_uses`), read by the function `attribute_amount`; a new use is a new word in its list and a reader.
