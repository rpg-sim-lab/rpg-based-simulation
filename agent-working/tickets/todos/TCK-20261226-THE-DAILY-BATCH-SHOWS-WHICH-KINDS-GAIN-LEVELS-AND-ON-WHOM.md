---
status: active
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261226-THE-DAILY-BATCH-SHOWS-WHICH-KINDS-GAIN-LEVELS-AND-ON-WHOM
phase: open
date: 2026-12-26
tags: [testing]
---

# TCK-20261226-THE-DAILY-BATCH-SHOWS-WHICH-KINDS-GAIN-LEVELS-AND-ON-WHOM

## Title
The daily batch shows which kinds gain levels, and against how strong opponents

## Status
OPEN

## Tier
standard

## Type
feature

## Priority
P2

## Route
R1

## Estimate
files 4; src none; layers 1

## Request Summary
Source: rpg-planner asked for it on 2026-12-26, for rpg-designer. Status: open.

rpg-designer wants to see whether the strong keep growing on the weak. The cause record already holds every level and every gain of experience with its opponents, but the technical report shows only one sum of level-ups per world.

## Scope
1. Per kind, over all runs of the batch: levels gained, bodies that gained at least one, and all bodies of that kind, newcomers included.
2. Experience from fights by level gap, the opponent's level minus the winner's own level at that moment: how much was gained against weaker, equal and stronger opponents, per kind of winner.
3. Both tables go in the batch's technical report. A record that cannot be read gives "not measured" with the reason, never 0.

## Out of Scope
- Any change in src/, data/ or config/.
- The daily report on issue 1355: the owner accepted its format as it stands (#1093 8060659718). testing-planner proposes a row at the next format review.
- The victim's health in the attack rows (TCK-20261226-THE-CAUSE-RECORD-SAYS-HOW-MUCH-HEALTH-A-HIT-LEFT, rpg-planner's).
- A limit or an alarm.

## Acceptance Criteria
1. Tests with built data: a body that gains two levels counts as one body, a kind that gains none shows 0, a newcomer counts, one gain with two opponents of different levels, and a winner that has levelled before.
2. On the saved records of batch 51853933233 the first table gives undead 61 levels on 42 bodies, orcs 45 on 32 and goblins 74 on 57 (rpg-planner's count), or the difference is explained.
3. The experience per kind adds up to the sum of the fight gains in the same records.
4. A missing or unreadable record reads "not measured", and the cell's other numbers stay.
5. The runbook names both tables.

## Related Tickets
- TCK-20261225-THE-DAILY-BATCH-COUNTS-LEVEL-UPS-INHERITANCES-AND-ACTIONS-BY-DEAD-BODIES
- TCK-20261225-THE-DAILY-BATCH-COUNTS-QUESTS-CREATED-TAKEN-AND-FINISHED
- TCK-20261211-SIMQ-SEES-WHY-EACH-FIGHT-STARTED-AND-HOW-BODIES-LEVEL

## Related Docs
- `docs/testing/nightly_batch_runbook.md`
- `docs/observability/cause_record.md`

## Related Stored Artifacts
None yet.

## Related Code Areas
- `tools/test_architecture/nightly_batch_logic.py`
- `tools/test_architecture/nightly_batch_metrics.py`
- `tools/rpg_measure/cause_record_reader.py`

## Assumptions / Open Questions
- The rows of experience name each opponent and its level but not the winner's own level: carry that forward from the winner's body row and level rows. Check the order of rows within one tick first.
- If the second table makes the change large, do the first alone and file the rest.

## Durable state, lifecycle and clocks
None. The numbers are computed after a run, from its records.

## Problem
Nobody can see day by day whether the strong grow on the weak.

## Approach
Read the level and experience rows of the cause record per kind.

## Revert Path
Revert the commit. The batch's other numbers do not change.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
