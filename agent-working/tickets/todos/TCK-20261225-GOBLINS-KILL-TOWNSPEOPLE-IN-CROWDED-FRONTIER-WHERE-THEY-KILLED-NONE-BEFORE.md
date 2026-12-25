---
status: active
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20261225-GOBLINS-KILL-TOWNSPEOPLE-IN-CROWDED-FRONTIER-WHERE-THEY-KILLED-NONE-BEFORE
phase: open
date: 2026-12-25
tags: []
---

# TCK-20261225-GOBLINS-KILL-TOWNSPEOPLE-IN-CROWDED-FRONTIER-WHERE-THEY-KILLED-NONE-BEFORE

## Title
Goblins kill townspeople in crowded_frontier, where they killed none before: find which change did it and whether it is right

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
None known; the trace decides.

## Problem
In crowded_frontier people's deaths rose from 18 to 35 (seed 43: 36), and goblins kill 17 townspeople where they killed none. Over all worlds persons killed by persons rose from 139 to 181 (goblins and orcs included), while humans killed by humans went from 68 to 66. No person ate a person.

## Approach
Trace first, on the batch's own records where they suffice; a new run only for what they cannot answer.

## Revert Path
Revert the PR.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
