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
2027-01-01, agreed with rpg-designer: one table only, and it waits until TCK-20261228-WEAK-PREY-TEACHES-NOTHING is about to merge, so that one batch before and one after can be compared.

1. Experience from fights by level gap, the opponent's level minus the winner's own level at that moment: how much was gained against weaker, equal and stronger opponents, per kind of winner, over all runs of the batch.
2. The table goes in the batch's technical report. A record that cannot be read gives "not measured" with the reason, never 0.

## Out of Scope
- Levels gained per kind: the daily report shows how many creatures of each kind reached the grown level.
- Any change in src/, data/ or config/.
- The daily report on issue 1355: the owner accepted its format as it stands (#1093 8060659718). testing-planner proposes a row at the next format review.
- The victim's health in the attack rows (TCK-20261226-THE-CAUSE-RECORD-SAYS-HOW-MUCH-HEALTH-A-HIT-LEFT, rpg-planner's).
- A limit or an alarm.

## Acceptance Criteria
1. Tests with built data: one gain with two opponents of different levels, a winner that has levelled before, a newcomer.
2. The experience per kind adds up to the sum of the fight gains in the same records.
3. A missing or unreadable record reads "not measured", and the cell's other numbers stay.
4. The runbook names the table.

## Related Tickets
- TCK-20261228-WEAK-PREY-TEACHES-NOTHING (this one waits for it)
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

## Durable state, lifecycle and clocks
None. The numbers are computed after a run, from its records.

## Problem
Nobody can see day by day whether the strong grow on the weak.

## Approach
Read the experience rows of the cause record, with the winner's own level carried along.

## Revert Path
Revert the commit. The batch's other numbers do not change.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
