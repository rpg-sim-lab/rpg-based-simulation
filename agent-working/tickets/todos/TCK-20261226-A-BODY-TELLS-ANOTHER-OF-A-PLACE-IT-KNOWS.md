---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261226-A-BODY-TELLS-ANOTHER-OF-A-PLACE-IT-KNOWS
phase: open
date: 2026-12-26
tags: [cognition]
---

# TCK-20261226-A-BODY-TELLS-ANOTHER-OF-A-PLACE-IT-KNOWS

## Title
A body asks for news and is told of a place

## Status
OPEN

## Tier
standard

## Type
feature

## Priority
P1

## Route
R2

## Estimate
files 9; src M; layers 3

## Request Summary
Bodies cannot learn of a place from each other; a known place is only ever written from what the body saw itself. Owner decision #1093 8086210617 (2026-12-26): no ambition ships until a body has three really different ways to pursue it. Design: rpg-designer's page "Three ways per aim" (2026-12-26), kept in this ticket's Scope as far as it binds. Code facts were read on b62a4b05f, nothing run.

## Scope
1. The ask option of the curiosity scorer: when the body knows no place it has not visited. It asks a body in sight, or walks to a gathering place it knows (inn, hall).
2. The other body tells ONE place it knows and the asker does not, if they share a language. It is stored as an ordinary known place with who told it and when. No lies, no rumours; it can be out of date.
3. Nobody knows more: not again for a day.
4. New durable fact (who told it, when) on a known place: design-fit review on the plan before code; C4 beliefs must be able to use the same record.

## Out of Scope
Paid information. Beliefs, trust and false rumours (C4). Making the errand step (TCK-20261225-A-BODY-CAN-SET-OUT-FOR-A-PLACE-IT-KNOWS-OR-HAS-HEARD-OF) or copying it. Ambitions and plans. Anything elaborate on experience or levels: the owner reworks the levelling system soon.

## Acceptance Criteria
- [ ] Real kernel, default flags, two kinds or more: a body told of a place walks there afterwards; the control without a shared language learns nothing; a told place that is gone is given up on arrival.
- [ ] The record keeps teller and tick through save and load.

## Related Tickets
- TCK-20261225-A-BODY-CAN-SET-OUT-FOR-A-PLACE-IT-KNOWS-OR-HAS-HEARD-OF

## Related Docs
- docs/plans/systemic_world/cognition_milestone_design.md

## Related Stored Artifacts
None yet.

## Related Code Areas
src/core/cognition.py, src/engine/known_places.py

## Assumptions / Open Questions
Values are first values in data; no tuning run.

## Durable state, lifecycle and clocks
See Scope; the plan names every new record.

## Problem
Bodies cannot learn of a place from each other; a known place is only ever written from what the body saw itself.

## Approach
As in Scope; the plan decides the code.

## Revert Path
Revert the pull request; no migration.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
