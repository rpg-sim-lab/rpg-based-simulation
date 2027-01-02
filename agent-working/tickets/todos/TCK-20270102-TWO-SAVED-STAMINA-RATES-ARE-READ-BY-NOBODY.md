---
status: active
layer: simulation
authority: P2
audience: agent
ticket_id: TCK-20270102-TWO-SAVED-STAMINA-RATES-ARE-READ-BY-NOBODY
phase: open
date: 2027-01-02
tags: []
---

# TCK-20270102-TWO-SAVED-STAMINA-RATES-ARE-READ-BY-NOBODY

## Title
The two saved stamina rates that nobody reads are removed

## Status
OPEN

## Tier
hotfix

## Type
cleanup

## Priority
P3

## Request Summary
The rates at which stamina comes back are values in content since TCK-20261229-WORK-COSTS-STAMINA-AND-A-BLOW-LEAVES-NO-REST. The body still saves two fields, `regen_rate` and `rest_regen_rate`, which nothing reads for a decision.

## Scope
Both fields go from the stamina component, the builder and the copy in the apply step. An older save that holds them still loads.

## Out of Scope
The rates themselves; the regrowth rate of plants and ore, which has a similar name.

## Acceptance Criteria
- No field of the two is left; a save from before loads (test).
- A short run gives the same states as before.

## Related Tickets
- TCK-20261229-WORK-COSTS-STAMINA-AND-A-BLOW-LEAVES-NO-REST

## Related Docs
None.

## Related Stored Artifacts
None.

## Related Code Areas
stamina component, entity builder, apply step, checkpoint

## Assumptions / Open Questions
- Ride with the next change that raises the digest version anyway.
