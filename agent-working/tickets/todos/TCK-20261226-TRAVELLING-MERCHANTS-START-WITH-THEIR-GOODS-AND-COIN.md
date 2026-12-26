---
status: active
layer: economy
authority: P1
audience: agent
ticket_id: TCK-20261226-TRAVELLING-MERCHANTS-START-WITH-THEIR-GOODS-AND-COIN
phase: open
date: 2026-12-26
tags: []
---

# TCK-20261226-TRAVELLING-MERCHANTS-START-WITH-THEIR-GOODS-AND-COIN

## Title
Travelling merchants start with their goods and coin

## Status
OPEN

## Tier
standard

## Type
feature

## Priority
P3

## Route
R2

## Estimate
files 4; src S; layers 1

## Request Summary
The traveling_merchant archetype declares a pack (250 gold, potions, rations, a repair kit), but the travelling merchants placed by the trading company module start with nothing. TCK-20261126-THE-LEGACY-GUARD-SPAWN-PATH-GIVES-BODIES-NO-ARCHETYPE gives them the archetype and keeps today's empty start on purpose (rpg-designer, 2026-12-26), so that one change is measured at a time. This ticket ends that exception.

## Scope
- The merchants placed by a world module start with the pack their archetype declares.
- The "starts empty" exception beside the placement goes, and with it the label-only handling for merchants, if nothing else needs it.

## Out of Scope
- Weapons and armour for guards, adventurers and raiders: TCK-20261202-NO-GATE-WORLD-BODY-CARRIES-A-WEAPON-OR-ARMOUR-SO-WEAR-AND-REPAIR-ARE-UNEXERCISED.

## Acceptance Criteria
- A merchant in a shipped world starts with the declared goods and coin; a hero in the same world is unchanged.
- One kernel scenario shows what a merchant does with the goods, with a control.
- The added coin per world is stated in the PR body.

## Related Tickets
- TCK-20261126-THE-LEGACY-GUARD-SPAWN-PATH-GIVES-BODIES-NO-ARCHETYPE (first)

## Related Docs
- docs/mechanics/03_economic_laws.md

## Related Stored Artifacts
- None.

## Related Code Areas
- data/content/world_modules/trading_company_hub.yaml, data/content/entities/entity_archetypes.yaml

## Assumptions / Open Questions
- Richer merchants are also richer targets for robbers; disclose, do not tune.

## Durable state, lifecycle and clocks
- None: existing inventory, set at world creation.

## Problem
Merchants travel with nothing to sell.

## Approach
Remove the exception.

## Revert Path
Revert the merge commit.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
