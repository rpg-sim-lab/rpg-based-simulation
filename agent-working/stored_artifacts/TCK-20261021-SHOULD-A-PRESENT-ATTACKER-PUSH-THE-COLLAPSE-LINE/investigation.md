---
status: active
layer: ai
authority: P1
audience: agent
artifact_type: investigation
ticket_id: TCK-20261021-SHOULD-A-PRESENT-ATTACKER-PUSH-THE-COLLAPSE-LINE
date: 2026-12-25
tags: []
---

# Investigation: does the collapse already come before a present attacker

- `TacticalDecisionSystem.evaluate_entity_intent` returns the collapse right after the legality guard, before it reads any neighbour.
- The existing collapse test reduces the world to one subject, so no test held the case with an attacker beside it.
- The same gate is in the same place on the open scored-brain branch (c2113cdb6), read and run there once for information.
