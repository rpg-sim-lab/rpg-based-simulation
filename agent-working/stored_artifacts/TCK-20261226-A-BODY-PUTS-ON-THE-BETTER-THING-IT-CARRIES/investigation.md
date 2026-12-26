---
status: active
layer: strategy
authority: P1
artifact_type: investigation
audience: agent
ticket_id: TCK-20261226-A-BODY-PUTS-ON-THE-BETTER-THING-IT-CARRIES
phase: open
date: 2026-12-26
tags: [cognition]
---

# TCK-20261226-A-BODY-PUTS-ON-THE-BETTER-THING-IT-CARRIES: Investigation

Inspected only; nothing run.

- No engine caller of `EquipmentService.auto_equip` / `should_replace`. The only slot writer in play was the flag-off progression resolver.
- Guards carry `iron_sword` and `leather_armor` from their kit; no body in a checked-in compile context starts wearing gear.
- `EquipmentPatch` applied slots with no check; `apply.py` recomputes attack, defence, health, range and step cost on any equipment update.
- A slot is a reference: the item stays in the bag, so wearing changes no item count.
- The meal at hand is a reflex under `not due` (`tactical_rest.food_at_hand`), carried out by `execute_survival`.
- Range start value: handled by the own-reach ticket. No spawn path sets `move_cost`, so a body starts at 10.0.
- `body_states` (injured) stretches step time through `step_cost`; it does not write `move_cost`, so it stacks with worn weight.
- Who can wear is already data: body model `equipment_slots`.
