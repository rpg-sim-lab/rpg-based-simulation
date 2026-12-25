---
status: active
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261225-A-LEVEL-UP-IN-AN-OPEN-FIGHT-RESTORES-A-KILLER-TO-FULL-HEALTH
phase: open
date: 2026-12-25
tags: []
---

# TCK-20261225-A-LEVEL-UP-IN-AN-OPEN-FIGHT-RESTORES-A-KILLER-TO-FULL-HEALTH

## Title
A level-up in the middle of a fight restores a killer to full health

## Status
OPEN

## Tier
standard

## Type
feature

## Priority
P2

## Route
R2

## Estimate
files 4; src <50; layers 1

## Request Summary
In the trace of a goblin that killed 14 of 16 townspeople (hero_guild_routing, seed 43), it rose a level at tick 431 with 33 health and stood at 129 afterwards. The rule is written that way, so it is not a bug. It lets a killer meet each next victim fresh.

Second evidence, the first daily batch with the scored brain (run 51853933233, main 19770e06f, 24 runs). Health is not recorded, so it is modelled from the hits taken, the level rows and the natural healing rate at its awake speed, with 20 to 40 health added per level:

| Kind | Bodies, of them levelled | Level-ups | Hurt by a tenth or more at the level-up | Missing health restored by level-ups | Natural healing, at most | Not explained by either |
|---|---|---|---|---|---|---|
| Undead | 61, 42 | 61 | 38 to 40 | about 1,900 | about 1,000 | 3 to 67 |
| Orcs | 60, 32 | 45 | 29 | about 2,150 | about 1,300 | 9 to 56 |

Almost every level-up came within 50 ticks of the body's own fight; a further blow by or against the body followed within 50 ticks in 23 of 61 (undead) and 17 of 45 (orcs). On this evidence rpg-designer asked for the owner question to go out now.

## Scope
- Decide with rpg-designer and the owner whether a level-up during an open fight should add only the health it gains, and restore in full outside a fight.
- If yes: one rule for every kind, with a scenario for at least two kinds and a control.

## Out of Scope
- The goblin's strength, and how much XP a kill gives.

## Acceptance Criteria
- [ ] The owner has answered.
- [ ] If the answer is yes, the Bible chapter, the code and a scenario with two kinds agree.

## Related Tickets
- TCK-20261225-A-SINGLE-ENEMY-KILLS-A-WHOLE-TOWN-ONE-PERSON-AT-A-TIME
- TCK-20261224-TOWN-DEFENCE-STEP-B-A-DEFENDER-COUNTS-ITS-COMPANIONS-AND-STRIKES-BACK

## Related Docs
- docs/mechanics/01_entity_anatomy.md (Level Up Rewards)
- docs/guidelines/intentional_divergences.md (2.259)

## Related Stored Artifacts
None.

## Related Code Areas
- src/engine/level_up_choice.py

## Assumptions / Open Questions
- rpg-designer prefers the change (2026-12-25), but it alters the Bible, so it is an owner question.
- Not checked: whether tick 431 fell inside a fight or between two victims. Fight XP is paid when a fight closes; only the small kill bonus lands at the blow.

## Durable state, lifecycle and clocks
No new state expected: whether a fight is open is already recorded.

## Problem
A strong body that kills one person at a time gets a full recovery from the killing itself.

## Approach
Not decided. Wait for the owner's answer.

## Revert Path
Revert the PR that lands it.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
