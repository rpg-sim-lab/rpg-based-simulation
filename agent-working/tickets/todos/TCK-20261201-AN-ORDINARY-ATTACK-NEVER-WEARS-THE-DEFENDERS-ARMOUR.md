---
status: active
layer: combat
authority: P2
audience: agent
ticket_id: TCK-20261201-AN-ORDINARY-ATTACK-NEVER-WEARS-THE-DEFENDERS-ARMOUR
phase: open
date: 2026-12-01
tags: [combat]
---

# TCK-20261201-AN-ORDINARY-ATTACK-NEVER-WEARS-THE-DEFENDERS-ARMOUR

## Title
An ordinary attack never wears the defender's armour

## Status
OPEN

## Tier
standard

## Type
bug

## Priority
P3

## Request Summary
Filed by rpg-planner on 2026-12-01, post-M1, on rpg-designer's ruling (drafts/rpg-designer-act-proposal-applied-twice-ruling.md, 8020e8fb), found reading TCK-20261201-AN-ATTACKS-PROPOSAL-KEEPS-ITS-WEAPON-WEAR-AND-QUEST-PROGRESS-SO-BOTH-COUNT-TWICE. INSPECTED on bb1e4a661. Out of that ticket's scope.

- EXECUTED on main bb1e4a661 (lane A, S9 7286733194, out_wear_quest_skill.json a682d997 row D): a landed ATTACK (victim 1000 to 979) leaves HEAD, LEGS and TORSO durability at 100.0, against ch02 section 3's -0.5 per slot. INSPECTED (designer, addendum 300e4b2e): execute_attack never lifts combat_up.equipment_upd onto the defender's update; any filled slot decays, so the placeholder item ids in the row don't matter. Not part of the act-proposal branch, where row D's expectation is 0.0 on main and branch.

## Scope
1. A repro on main, then the designer's ruling and a test; docs (ch02) and parity with it.

2. rpg-planner decision 2026-12-28: done inside part G1 of the character building design (each thing is its own; #1093 8139326136), not before it, because G1 moves wear from the place on the body to the thing itself. G1's one rule for every kind of landed attack: 1 for the weapon, 0.5 for each piece of armour and for the shield. It also covers the area attack below; whether an opportunity attack wears gear today is to be checked there.

## Out of Scope
- The proposal strip (the parent ticket).

## Acceptance Criteria
- The repro is recorded; if it repeats, the fix follows the ruling.

## Related Tickets
- TCK-20261201-AN-ATTACKS-PROPOSAL-KEEPS-ITS-WEAPON-WEAR-AND-QUEST-PROGRESS-SO-BOTH-COUNT-TWICE

## Related Docs
- docs/mechanics/02_combat_laws.md
- docs/plans/systemic_world/character_building_design.md (gear part)

## Related Stored Artifacts
- /mnt/data2/rpg-measure/wear_quest/out_wear_quest_skill.json (row D)

## Related Code Areas
- src/engine/domain/aoe_actions.py, src/engine/domain/skill_actions.py, src/engine/combat.py

## Assumptions / Open Questions
None.

## Durable state, lifecycle and clocks
- None new.

## Problem
## Approach
## Revert Path
## Implementation Notes
## Test Summary
## Files Changed
## Completion Summary

## Carried From Closed Tickets
- Carries TCK-20261201-AN-AOE-ATTACK-WEARS-NO-WEAPON: an area attack wears no weapon; record the repro and, if it repeats, fix it with the same ruling.
