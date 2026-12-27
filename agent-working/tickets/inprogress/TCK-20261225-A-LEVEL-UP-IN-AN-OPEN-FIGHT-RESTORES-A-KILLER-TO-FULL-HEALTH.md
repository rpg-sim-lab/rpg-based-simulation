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
INPROGRESS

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
rpg-designer's rule (2026-12-26; read in chapter 01, nothing run). It replaces the earlier "only in an open fight": most combat experience is paid when a fight closes, so the level comes just after the fight.
- On a level-up maximum health rises by what the level gives and current health by the same amount. Missing health stays missing. Every kind, every way of gaining a level.
- Stamina keeps its refill. Everything else about levelling stays.
- Chapter 01 "Level Up Rewards" (Restore) changes in the same PR, with a new divergence entry; 2.259 stays as history.
- Order: after TCK-20261213-RECOVER-NEVER-RESTS-AND-NEVER-COMPLETES; its own PR; not in one daily run with TCK-20261226-A-NEARLY-DEAD-FOE-IS-JUDGED-AS-STRONG-AS-ONE-AT-JUST-UNDER-HALF-HEALTH.

## Out of Scope
- The goblin's strength, and how much XP a kill gives.

## Acceptance Criteria
- [x] The owner has answered yes (#1093 8083793468).
- [ ] A wounded body that levels gains only the added health; twice in one tick: the sum of both.
- [ ] A body at full health is still at full health after a level.
- [ ] A body that levels in the tick it is killed stays dead.
- [ ] An undead and a person give the same result, in the real kernel, with the refill as the control.
- [ ] A level that adds no health leaves health unchanged.
- [ ] The PR body discloses: people lose the refill too, and hurt people stay weak longer after a fight.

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
Decided: a body keeps its wounds and gets only the extra health of the new level (#1093 8083793468, 2026-12-26). Starts after TCK-20261213-RECOVER-NEVER-RESTS-AND-NEVER-COMPLETES is on main; own PR.

## Revert Path
Revert the PR that lands it.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
