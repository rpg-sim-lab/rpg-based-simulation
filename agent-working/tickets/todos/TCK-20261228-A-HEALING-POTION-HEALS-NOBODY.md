---
status: active
layer: engine
authority: P1
audience: agent
ticket_id: TCK-20261228-A-HEALING-POTION-HEALS-NOBODY
phase: open
date: 2026-12-28
tags: []
---

# TCK-20261228-A-HEALING-POTION-HEALS-NOBODY

## Title
A healing potion is made, sold and carried, but no body can drink it and nothing reads how much it heals

## Status
OPEN

## Tier
standard

## Type
bug

## Priority
P2

## Route
R3

## Estimate
files 8; src small; layers 2

## Request Summary
Filed by rpg-planner on 2026-12-28 from a finding of lead-planner-u24, confirmed by reading the source; nothing was run.
`heal_amount` is stored on the item and shown, but no rule reads it, and no body has an action that drinks a potion: only food is consumed. Bodies craft, buy and carry potions for nothing. `docs/core/items_and_inventory.md` promises "Heal 20 HP".

## Scope
1. A body can drink a healing potion it carries: one item leaves the bag and health rises by the item's own amount, never above the maximum, through the typed transfer and the authoritative apply.
2. The decision comes from the brain: drinking is weighed against fighting on, leaving and resting, with values in data. It costs the body its action of that tick.
3. Open to every kind that can carry and use items, as the item data says; no role or kind exception.
4. The existing consume event names the item and the health gained.

## Out of Scope
- Permanent wounds (decided: DEV-005).
- New potions, other effects, potions for other bodies, prices.
- Teaching bodies to buy potions; the open food and gear errands stay as they are.

## Acceptance Criteria
- Real-kernel scene, at least two kinds: a hurt body with a potion drinks it, the potion is gone and its health rose by the item's amount. Control: the same body without one.
- An unhurt body keeps its potion.
- Losses of the tick settle before the heal, as chapter 01 says.

## Related Tickets
None found (search: potion, heal_amount, consume).

## Related Docs
- docs/core/items_and_inventory.md, docs/mechanics/01_entity_anatomy.md

## Related Stored Artifacts
None yet.

## Related Code Areas
- src/core/items.py, src/engine/apply.py, src/engine/tactical.py

## Assumptions / Open Questions
- Design v6 part P (rpg-designer, 2026-12-28): a body drinks when it is badly hurt and no enemy can hit it, or when nothing better is left; a scored option, no reflex. It need not wait for another part. Place: after the hunger and collapse tickets, before gear choice (G4), and after the owner's talent answer releases v6. A design-fit review is due if the plan adds a shared "use an item" step.
- Until then the limit line in docs/core/items_and_inventory.md names this ticket.

## Durable state, lifecycle and clocks
None expected: the bag and health exist already.

## Problem
src/core/items.py:98: `heal_amount` is written and displayed; no rule under `src/engine` reads it.

## Approach
Decided at the plan.

## Revert Path
Revert the PR; no stored state.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
