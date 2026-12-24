---
status: historical
layer: economy
authority: P1
audience: agent
artifact_type: test_plan
ticket_id: TCK-20261224-A-BODY-THAT-PAYS-AND-DIES-ON-ONE-TICK-LEAVES-ITS-HEIR-COIN-IT-NO-LONGER-HAS
phase: done
date: 2026-12-24
tags: []
---

# Test plan

- Real engine, one tick, default flags, shared runner: four humans and a wolf, each with an heir. The heir must hold exactly what the same body holds in the control, and the world's coin and items must match. It fails on the old code.
- From the resource phase to the apply step, by old age and by a killing blow, with the heir settled before and after the body: no trade, pays, is paid, loses an item, gains items, spends everything.
- Limits, unchanged: a full heir takes nothing; an heir that dies on the same tick keeps what it inherits.
- A loot aimed at the body on its death tick finds nothing.
