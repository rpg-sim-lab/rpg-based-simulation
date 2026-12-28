---
status: active
layer: observability
authority: P1
audience: agent
ticket_id: TCK-20261226-A-SHIFT-WORKED-WITHOUT-PAY-LEAVES-NO-TRACE
phase: open
date: 2026-12-26
tags: []
---

# TCK-20261226-A-SHIFT-WORKED-WITHOUT-PAY-LEAVES-NO-TRACE

## Title
A shift worked without pay leaves no trace, and no record shows a town's coin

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
files 5; src 1-150; layers 2

## Request Summary
When the payer's purse is short, a worker works its shift unpaid and nothing records it. The daily batch also holds no town treasury. Since towns pay for quests (#1429), nobody can see whether wages stop because of it.

## Scope
- A typed event for a refused wage: who, which building, which payer, the amount.
- The daily review record carries the treasury of each populated faction once per sample.
- testing-planner adds both to the daily report.

## Out of Scope
- Any change to who is paid, or in which order.

## Acceptance Criteria
- [ ] A town with an empty purse gives one event per unpaid shift; a town with coin gives none (control).
- [ ] The review record's treasury equals the state's at the same tick.
- [ ] State hashes with and without the change are equal.

## Related Tickets
- TCK-20261226-QUESTS-CAN-BE-DONE-AND-ARE-PAID (#1429, why this is wanted)

## Related Docs
- docs/mechanics/03_economic_laws.md

## Related Stored Artifacts
None yet.

## Related Code Areas
- src/engine/work_shift.py, the review record writer, docs/observability/review_record.md

## Assumptions / Open Questions
testing-planner checked all files of batch 51892200015 on 2026-12-26: no wage field or event, and only a hash of global_resources. Until this lands it counts +6 gold steps.

## Durable state, lifecycle and clocks
One event per refused wage, kept in the run's event record. No new state in the world.

## Problem
An unpaid shift and a town running out of coin are both invisible in the daily batch.

## Approach
Emit from the place that already knows the wage was rejected; read the treasury where the record samples bodies.

## Revert Path
Revert the PR.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
