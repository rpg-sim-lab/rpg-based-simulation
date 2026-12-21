---
status: active
layer: world
authority: P1
audience: agent
ticket_id: TCK-20261219-GOBLINS-AND-SMALL-PLANT-EATERS-DIE-OUT-IN-THE-GATE-WORLDS-AT-MAIN
phase: open
date: 2026-12-19
tags: []
---

# TCK-20261219-GOBLINS-AND-SMALL-PLANT-EATERS-DIE-OUT-IN-THE-GATE-WORLDS-AT-MAIN

## Title
Goblins and small plant eaters die out in the gate worlds within 7200 ticks at main

## Status
OPEN

## Tier
standard

## Type
bug

## Priority
P2

## Route
R2

## Estimate
files 4; src 1-150; layers 2

## Request Summary
Owner #1093 7859255892: base-identical STOP lines do not block a change, but are filed as main-state tickets. The R2 kits (q94 on d7d6e824, q100) show, identically at base and head, over 7200 ticks:
- crowded_frontier s42: goblin 9 -> 0 (also s123);
- frontier_living_world s42: goblin extinct; s123: goblin and small_plant_eater extinct; s456: small_plant_eater extinct.
Evidence: /mnt/data2/rpg-measure/food-taboos-r2/out_v1/kit.log and out_v5/kit.log, section F.

## Scope
Investigate the cause per kind (predation pressure, starvation, combat with people factions, births) and decide with rpg-designer whether each extinction is acceptable world dynamics or a defect; fix the defects.

## Out of Scope
People-on-people eating (TCK-20261219-PEOPLE-CULTURES-DECLARE-A-TABOO-ON-EATING-ANY-PEOPLE).

## Acceptance Criteria
Each extinction is either explained and accepted by rpg-designer (recorded) or no longer happens in the gate worlds at 7200 ticks; kit evidence per seed.

## Related Tickets
TCK-20261117-THE-GATE-REPORTS-ALIVE-COUNTS-PER-KIND-AND-A-POOLED-EXTINCTION-ROW-THAT-CAN-GO-RED; TCK-20261121-A-SMALL-PLANT-EATER-STARVES-IN-FRONTIER-LIVING-WORLD-WITHOUT-TRYING-TO-FORAGE; TCK-20261207-A-WOLF-BITES-A-SLEEPING-GOBLIN-EVERY-TWENTY-TICKS-WITHOUT-ENDING-THE-FIGHT.

## Related Docs
docs/mechanics/05_world_evolution.md; docs/world_rules/life-body/survival-needs.md.

## Related Stored Artifacts
None yet.

## Related Code Areas
Unknown until investigated (ecology, predation, foraging).

## Assumptions / Open Questions
May overlap the three related tickets; check them first and fold in if one already owns a cause.

## Durable state, lifecycle and clocks
None expected.

## Problem
Two kinds die out in the gate worlds at main.

## Approach
Investigate per kind and seed, then route each cause to its owning ticket or fix it here.

## Revert Path
Per fix.

## Implementation Notes
## Test Summary
## Files Changed
## Completion Summary
