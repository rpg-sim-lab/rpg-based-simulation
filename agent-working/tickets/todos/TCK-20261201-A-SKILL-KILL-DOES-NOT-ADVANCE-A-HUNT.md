---
status: active
layer: combat
authority: P2
audience: agent
ticket_id: TCK-20261201-A-SKILL-KILL-DOES-NOT-ADVANCE-A-HUNT
phase: open
date: 2026-12-01
tags: [combat]
---

# TCK-20261201-A-SKILL-KILL-DOES-NOT-ADVANCE-A-HUNT

## Title
A kill by a skill does not advance a HUNT quest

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

- execute_skill has no evaluate_combat_victory, which ATTACK and AOE call, so a skill kill doesn't count for HUNT (INSPECTED; not executed, and no skill landed in the repro).

## Scope
1. A repro on main, then the designer's ruling and a test; docs (ch02) and parity with it.

## Out of Scope
- The proposal strip (the parent ticket).

## Acceptance Criteria
- The repro is recorded; if it repeats, the fix follows the ruling.

## Related Tickets
- TCK-20261201-AN-ATTACKS-PROPOSAL-KEEPS-ITS-WEAPON-WEAR-AND-QUEST-PROGRESS-SO-BOTH-COUNT-TWICE

Noted 2026-12-25: `QuestResolutionSystem.evaluate_combat_victory` is called only at src/engine/domain/combat_actions.py:79 and src/engine/domain/aoe_actions.py:87; the skill blow does not call it.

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
