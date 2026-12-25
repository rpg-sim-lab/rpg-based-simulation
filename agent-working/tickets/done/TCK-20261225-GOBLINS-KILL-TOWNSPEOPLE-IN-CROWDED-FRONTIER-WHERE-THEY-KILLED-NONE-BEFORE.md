---
status: historical
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20261225-GOBLINS-KILL-TOWNSPEOPLE-IN-CROWDED-FRONTIER-WHERE-THEY-KILLED-NONE-BEFORE
phase: done
date: 2026-12-25
tags: []
---

# TCK-20261225-GOBLINS-KILL-TOWNSPEOPLE-IN-CROWDED-FRONTIER-WHERE-THEY-KILLED-NONE-BEFORE

## Title
Goblins kill townspeople in crowded_frontier, where they killed none before: find which change did it and whether it is right

## Status
DONE

## Tier
standard

## Type
bug

## Priority
P2

## Route
R2

## Estimate
files 4; src 1-50; layers 2

## Request Summary
Daily batch 51674504298 on main d1641d699, reported by testing-planner 2026-12-25, against proof run 51570909385 (bfb9d6e15).

## Scope
- Compare seed 42 with seed 42, the only seed both runs have. Take the 17 kills of townspeople by goblins and trace the first few: who started it, at what distance, on what reading of the other's strength.
- Name the change between bfb9d6e15 and d1641d699 that brings them. Learned species danger (#1275) is the suspect only because it is on the watch list; it is not shown.
- Rule per finding: a goblin raid the rules intend stays; a fight a goblin should not have picked, or one a townsperson should have fled, gets its own fix.

## Out of Scope
Balance tuning of deaths (owner #1093 7883066824). The scored brain's fight and flight rules, which replace part of this path.

## Acceptance Criteria
- [ ] The cause is named with at least three traced kills, or shown to be seed noise with two more seeds of each side.
- [ ] A defect found gets a scenario with a control; an intended change is recorded as such here and the ticket closes without code.

## Related Tickets
- TCK-20261214-RESTED-ORCS-WIPE-OUT-THE-CROWDED-VILLAGE-IN-DAYLIGHT
- TCK-20261224-TOWN-DEFENCE-STEP-B-A-DEFENDER-COUNTS-ITS-COMPANIONS-AND-STRIKES-BACK

## Related Docs
- docs/mechanics/02_combat_laws.md
- docs/mechanics/04_strategic_cognition.md

## Related Stored Artifacts

## Related Code Areas
- src/engine/tactical.py
- src/domains/combat_engagement/

## Assumptions / Open Questions
One seed per world on the before side, so this may be noise. Re-measure after the scored brain lands before spending time on the old path.

## Durable state, lifecycle and clocks
None: an investigation.

## Problem
In crowded_frontier people's deaths rose from 18 to 35 (seed 43: 36), and goblins kill 17 townspeople where they killed none. Over all worlds persons killed by persons rose from 139 to 181 (goblins and orcs included), while humans killed by humans went from 68 to 66. No person ate a person.

## Approach
Read the two batch records; no run. Closed as "one goblin that grows by winning; cause not shown" (rpg-planner).

## Revert Path
Nothing to revert: ticket text only.

## Implementation Notes
Finding: one goblin (body 30) makes 15 of 17 townsperson kills at seed 42 and 5 of 8 at seed 43. Its median strike per 1000 ticks goes 8, 16, 21, 27, 33 (seed 42). Before, the same body first fought at tick 3651, was met by up to 6 opponents and died after 6 strikes.

| kill (seed 42) | ticks | started by | victim dealt | victim took |
|---|---|---|---|---|
| townsperson 21 | 1461 to 1522 | goblin | 8 | 51 |
| townsperson 11 | 1711 to 2006 | goblin | 0 | 137 |
| townsperson 9 | 2062 to 2209 | townsperson | 32 | 131 |

First strike per goblin and townsperson pair, goblin/townsperson: before 6/12; after 21/11 (seed 42) and 12/19 (seed 43). The level-up change #1316 is not shown as the cause: non-hero bodies already gained 5 strength and 5 vitality per level before it; it does let a brave goblin take up to 8 strength.

**Not known:** the cause; why the townspeople met this goblin alone; and there is no second seed from before, so chance is not ruled out either.

**Reopen when** one body makes more than half of the townsperson kills of a world that has 10 or more of them in a daily batch. Then answer from the review record (#1327): for each kill the distance of the nearest three townspeople, whether they held a report of the attacker, and the killer's level.

**Open question for the levelling owner (rpg-planner), not this ticket:** its strike goes from 8 to 33 in 5,000 ticks, though a much weaker opponent should give little XP; rpg-planner reads that on the next batch.

No body ate another, so no stop rule applies. That townspeople meet such a goblin one or two at a time belongs to town defence and the scored brain.

## Test Summary
No code. Known gap: cause not shown; the records hold no positions, strength readings or levels.

## Files Changed
This ticket and its artifacts.

## Completion Summary
One goblin that grows by winning; cause not shown. No replay; reopen on the trigger above.

