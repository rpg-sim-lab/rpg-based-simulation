---
status: active
layer: economy
authority: P1
audience: agent
ticket_id: TCK-20261226-A-BODY-LEARNS-A-RECIPE-AND-CRAFTS-FOR-SALE
phase: open
date: 2026-12-26
tags: [cognition]
---

# TCK-20261226-A-BODY-LEARNS-A-RECIPE-AND-CRAFTS-FOR-SALE

## Title
A body learns a recipe, crafts at a workplace and sells the product

## Status
OPEN

## Tier
standard

## Type
feature

## Priority
P1

## Route
R2

## Estimate
files 12; src L; layers 3

## Request Summary
25 recipes and the crafting transfer exist, but no body in a compiled world knows a recipe, nothing walks to a workplace, and crafting checks no nearness. Owner decision #1093 8086210617 (2026-12-26): no ambition ships until a body has three really different ways to pursue it. Design: rpg-designer's page "Three ways per aim" (2026-12-26), kept in this ticket's Scope as far as it binds. Code facts were read on b62a4b05f, nothing run.

## Scope
1. PR 1, learning: bodies whose work is a craft start with their recipes (start data). Others learn from a body that knows one, at the workplace, for a price, in about a day, at most two in this first version. The existing teaching act is used, with nearness and "the teacher knows it" checked. The dead wholesale teaching at the smithy is removed.
2. PR 2, crafting: a scored goal, worth of the product less its materials as a share of coin wanted, or the wish for the product itself. Known recipe, materials in hand, known workplace. The product is sold by the selling goal; crafting scores no sale.
3. The selling goal keeps the materials of a known recipe unless very hungry (its part of this ticket).

## Out of Scope
Repair of gear. New recipes. Workshop ownership. Making the errand step (TCK-20261225-A-BODY-CAN-SET-OUT-FOR-A-PLACE-IT-KNOWS-OR-HAS-HEARD-OF) or copying it. Ambitions and plans. Anything elaborate on experience or levels: the owner reworks the levelling system soon.

## Acceptance Criteria
- [ ] Real kernel, default flags, two kinds or more: a smith with ore makes a blade at the smithy it knows and a shop buys it; the control without the recipe does not walk; a body far from the workplace cannot craft.
- [ ] A learner pays, learns one recipe and can use it; the third one is refused.
- [ ] Materials and coin are conserved.

## Related Tickets
- TCK-20261225-A-BODY-WITH-GOODS-IT-DOES-NOT-NEED-HAS-NO-GOAL-TO-SELL-OR-STORE-THEM
- TCK-20261007-SHOP-AND-BLACKSMITH-TOWN-PATHS-NEVER-RAN-IN-A-COMPILED-WORLD

## Related Docs
- docs/plans/systemic_world/cognition_milestone_design.md

## Related Stored Artifacts
None yet.

## Related Code Areas
src/engine/blacksmith.py, src/engine/intent/action_intent.py, data/content/

## Assumptions / Open Questions
Values are first values in data; no tuning run.

## Durable state, lifecycle and clocks
See Scope; the plan names every new record.

## Problem
25 recipes and the crafting transfer exist, but no body in a compiled world knows a recipe, nothing walks to a workplace, and crafting checks no nearness.

## Approach
As in Scope; the plan decides the code.

## Revert Path
Revert the pull request; no migration.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
