---
status: historical
layer: combat
authority: P2
audience: agent
ticket_id: TCK-20261201-AN-AOE-ATTACK-WEARS-NO-WEAPON
phase: done
date: 2026-12-01
tags: [combat]
---

# TCK-20261201-AN-AOE-ATTACK-WEARS-NO-WEAPON

## Title
An AOE attack wears no weapon

## Status
DONE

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
None: closed without implementation.

## Files Changed
none — decision-only

## Completion Summary
Closed without implementation after the 2026-12-25 to-do review.

## Disposition
DUPLICATE

## Disposition Rationale
Merged into TCK-20261201-AN-ORDINARY-ATTACK-NEVER-WEARS-THE-DEFENDERS-ARMOUR, which carries what is left: an area attack wears no weapon; record the repro and, if it repeats, fix it with the same ruling. Evidence for the merge: Same missing wear step as the armour ticket, filed from the same ruling; fix both together. Read on commit b8ad79791; nothing was run.

Approved by the owner on 2026-12-25 (#1093 8067514804):

```
Owner decision, 2026-12-25: to-do review.
He approved closing all 57 listed tickets
- TCK-20261201-AN-AOE-ATTACK-WEARS-NO-WEAPON: merge into TCK-20261201-AN-ORDINARY-ATTACK-NEVER-WEARS-THE-DEFENDERS-ARMOUR
```
