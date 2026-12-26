---
status: active
layer: strategy
authority: P1
artifact_type: plan
audience: agent
ticket_id: TCK-20261226-A-BODY-PUTS-ON-THE-BETTER-THING-IT-CARRIES
phase: open
date: 2026-12-26
tags: [cognition]
---

# TCK-20261226-A-BODY-PUTS-ON-THE-BETTER-THING-IT-CARRIES: Plan

Shape ruled by rpg-planner 2026-12-26: act on the spot, the wish to buy is the goal. No goal, bid, held action or new durable field.

1. `EquipmentService.best_wear`; `engine/wear.py` (choice, handler, slot release).
2. `gear_at_hand` beside the meal; issued under `not due`, after the meal; reflex `EQUIP_CARRIED`.
3. "EQUIP" as a survival action; a failed EQUIP ends its task.
4. Ownership at apply through `EquipmentUpdate.wear`; slot cleared when the item leaves the bag.
5. `wear_min_gain` on body models; registry binding; mechanics 01, items doc, divergence 2.302.

## Deviations
Plain `slot_updates` are not ownership-checked (see the ticket). `execute_survival` returns the EQUIP update from its final line.
A weapon shorter than the own reach is weighed down (`wear_reach_loss`, body model), after rpg-planner's read of the first commit.
