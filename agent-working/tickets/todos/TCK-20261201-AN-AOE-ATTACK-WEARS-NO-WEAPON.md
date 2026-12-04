---
status: active
layer: combat
authority: P2
audience: agent
ticket_id: TCK-20261201-AN-AOE-ATTACK-WEARS-NO-WEAPON
phase: open
date: 2026-12-01
tags: [combat]
---

# TCK-20261201-AN-AOE-ATTACK-WEARS-NO-WEAPON

## Title
An AOE attack wears no weapon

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

- resolve_aoe_attack builds attacker_equipment_upd, execute_aoe_attack never lifts it onto the attacker's update, so an AOE attack wears nothing (ch02 section 3 says -1.0 MAIN_HAND per attack). EXECUTED on main: row A of the wear/quest repro showed durability 0.0. No decision site emits AOE_ATTACK (text search), so the exposure is tests only.

## Scope
1. A repro on main, then the designer's ruling and a test; docs (ch02) and parity with it.

## Out of Scope
- The proposal strip (the parent ticket).

## Acceptance Criteria
- The repro is recorded; if it repeats, the fix follows the ruling.

## Related Tickets
- TCK-20261201-AN-ATTACKS-PROPOSAL-KEEPS-ITS-WEAPON-WEAR-AND-QUEST-PROGRESS-SO-BOTH-COUNT-TWICE

## Related Docs
- docs/mechanics/02_combat_laws.md

## Related Stored Artifacts
- /mnt/data2/rpg-measure/wear_quest/out_wear_quest.json (row A)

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
