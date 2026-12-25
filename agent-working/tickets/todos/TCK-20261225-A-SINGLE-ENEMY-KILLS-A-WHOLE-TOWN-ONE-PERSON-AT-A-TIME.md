---
status: active
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20261225-A-SINGLE-ENEMY-KILLS-A-WHOLE-TOWN-ONE-PERSON-AT-A-TIME
phase: open
date: 2026-12-25
tags: [combat, cognition]
---

# TCK-20261225-A-SINGLE-ENEMY-KILLS-A-WHOLE-TOWN-ONE-PERSON-AT-A-TIME

## Title
A single enemy kills a whole town, one person at a time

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
files 6; src M; layers 2

## Request Summary
Owner decision #1093 8059082474 on the daily world review of 2026-12-25 (#1355, item 2): find out why hero_guild_routing loses its whole town in both runs, and whether the world is meant to be that harsh.

## Scope
1. After the daily batch that holds #1356 (and #1363 if it is in), read hero_guild_routing again and say whether the picture below still holds.
2. Trace one killing in the real kernel (seed 43, ticks 80 to 1200): for each townsperson within sight or cry reach of a fight, what it knew, which goal it had, and why it did not join or leave.
3. Say why the undead of the haunted battlefield are in the town on day 3 (first hits near tick 4980): do they follow a victim, or walk there by a goal.
4. Say how the killer keeps its hit points between the fights, and whether its level rises (its blows grow from 17-23 to 22-26 in seed 43).
5. Give the owner a short answer with a recommendation: a missing behaviour (then which ticket holds it), or the world's own strength (then the numbers to change).

## Out of Scope
- Changing the strength of the goblin warlord or the undead before the behaviour is understood (survival numbers are not tuned now, #1093 7883066824).
- The code for joint defence: TCK-20261224-TOWN-DEFENCE-STEP-B-A-DEFENDER-COUNTS-ITS-COMPANIONS-AND-STRIKES-BACK.

## Acceptance Criteria
- The five answers are written here with their run and tick numbers.
- Each cause points to an existing ticket or a new one.
- The owner has the answer through the lead.

## Related Tickets
- TCK-20261224-TOWN-DEFENCE-STEP-B-A-DEFENDER-COUNTS-ITS-COMPANIONS-AND-STRIKES-BACK (likely the main fix)
- TCK-20261224-A-DEFENDER-THAT-IS-WINNING-DROPS-THE-FIGHT-WHEN-ITS-REPORT-RUNS-OUT
- TCK-20261223-A-HEALTHY-BODY-RUNS-FROM-ITS-OWN-VICTIM-BECAUSE-SAFETY-RETREAT-IGNORES-WHETHER-IT-CAN-WIN
- TCK-20261128-MEASURE-UNDEAD-RISINGS-ON-A-CELL-THAT-HAS-A-RISING-SOURCE

## Related Docs
- docs/mechanics/02_combat_laws.md, docs/mechanics/04_strategic_cognition.md

## Related Stored Artifacts
None yet.

## Related Code Areas
- src/engine (tactical decision, danger reports), src/ai/goals

## Assumptions / Open Questions
- That joint defence is what is missing is an inference from the fight rows, not traced.
- Design question for the owner, only if behaviour does not explain it: may one leader-strength enemy be able to empty a town of 16.

## Durable state, lifecycle and clocks
None planned; an investigation.

## Problem
Nightly batch run 51674504298 on main d1641d699, cause records of seeds 42 and 43 (7,200 ticks), read 2026-12-25:
- **Seed 43:** one body, goblin 22 (the warlord by its strength; the record holds no role), killed 14 of the 16 townspeople between ticks 133 and 2947, one after the other. Nine more goblins and six undead were in the world; they killed one each or none.
- **Seed 42:** 14 of 16 were killed by three undead (28, 30, 31) between ticks 5064 and 6359, again one after the other; the other two died on day 1.
- **Alone:** in 15 of the 32 killings nobody else hit the killer within 60 ticks of the death; in the other 17 one or two did.
- **Little answer:** 6 of the 32 never struck back from the first hit on. The others landed up to 14 blows of mostly 2 to 8 damage against 13 to 26 received.
- **Slowly:** most fights last 45 to 80 ticks and end after 5 to 9 hits, so there is time for others to come.

## Approach
Reading first (scope 1), then one trace; no tuning.

## Revert Path
Nothing to revert; a document-only result.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
