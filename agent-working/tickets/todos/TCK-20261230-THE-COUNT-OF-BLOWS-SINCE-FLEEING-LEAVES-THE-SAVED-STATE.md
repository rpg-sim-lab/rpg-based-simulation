---
status: active
layer: engine
authority: P2
audience: agent
ticket_id: TCK-20261230-THE-COUNT-OF-BLOWS-SINCE-FLEEING-LEAVES-THE-SAVED-STATE
phase: open
date: 2026-12-30
tags: []
---

# TCK-20261230-THE-COUNT-OF-BLOWS-SINCE-FLEEING-LEAVES-THE-SAVED-STATE

## Title
The count of blows since fleeing leaves the saved state

## Status
OPEN

## Tier
hotfix

## Type
chore

## Priority
P3

## Route
R1

## Estimate
files 7; src 0-40; layers 2

## Request Summary
The decision to flee will reckon with the blows to come and no longer count those already taken (TCK-20261225-A-SLOWED-BODY-WEIGHS-FLIGHT-AS-IF-IT-COULD-STILL-RUN). The saved count then has no reader.

## Scope
1. Check that nothing reads it.
2. Remove the field, its writer and its row in the state doc; old saves still load.
3. It moves the state's hash scheme: ride with the next change that does.

## Out of Scope
The other fields of a fight's record.

## Acceptance Criteria
- [ ] No reader and no writer left; an old save loads.
- [ ] Equality run: same course of the world before and after.

## Related Tickets
- TCK-20261225-A-SLOWED-BODY-WEIGHS-FLIGHT-AS-IF-IT-COULD-STILL-RUN (first)

## Related Docs
docs/core/state.md

## Related Stored Artifacts
The plan of TCK-20261225-A-SLOWED-BODY-WEIGHS-FLIGHT-AS-IF-IT-COULD-STILL-RUN (follow-ups).

## Related Code Areas
The fight record, its phase, the checkpoint fields

## Assumptions / Open Questions
None.

## Durable state, lifecycle and clocks
One field of the fight record goes; hash scheme moves.

## Problem
A stored value nobody reads.

## Approach
Remove it together with another change of the saved form.

## Revert Path
Revert the pull request.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
