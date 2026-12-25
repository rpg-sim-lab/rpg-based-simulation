---
status: active
layer: economy
authority: P1
audience: agent
artifact_type: investigation
ticket_id: TCK-20261123-A-KILL-LEAVES-TYPED-LOOT-OF-FOOD-AND-RESOURCES-ON-THE-CORPSE
phase: inprogress
date: 2026-12-25
tags: []
---

## First reply, 2026-12-25T04:07:41.664Z

Plan read: b18b1ce1e

```
DESIGN-FIT TCK-20261123-A-KILL-LEAVES-TYPED-LOOT-OF-FOOD-AND-RESOURCES-ON-THE-CORPSE
Identity: item_id stacks in CorpseState.items; no new record
Lifecycle: made at death; leaves by loot, or cleared at decay/rising by world_dynamics/risen
Consumers: content-only test-kind probe unchanged yes; found only 1
Coupling: `quantity_by_size` also means "rots with any corpse" (carried ones too) and "may be taken partially"
Accepted coupling: none (7097645868 covers corpse rot, not these)
Seams: none
Principles: P5, P7 met; P6 concern (quantity field carries lifecycle)
Verdict: OWNER_DECISION
Reason: The plan deliberately ties both behaviours to the sizing field without an owner ruling; the owner should accept that, or the planner should declare the property separately in item data.
```

## Second reply, 2026-12-25T04:10:26.276Z

Plan read: deaa2c22a

```
DESIGN-FIT TCK-20261123-A-KILL-LEAVES-TYPED-LOOT-OF-FOOD-AND-RESOURCES-ON-THE-CORPSE
Identity: item_id stacks in CorpseState.items; no new record
Lifecycle: made at death; leaves by loot, or cleared at decay/rising by world_dynamics/risen
Consumers: content-only test-kind probe unchanged yes; found only 1
Coupling: load check requires every yielded item to rot with the corpse
Accepted coupling: 7097645868
Seams: none
Principles: P5, P6, P7 met
Verdict: FIT
Reason: `rots_with_corpse` now declares rot separately from yield sizing, and the one remaining tie between yields and rot is the owner-approved rotting rule.

Scope: sections 1 to 3; the partial-take ticket was not reviewed.
```
