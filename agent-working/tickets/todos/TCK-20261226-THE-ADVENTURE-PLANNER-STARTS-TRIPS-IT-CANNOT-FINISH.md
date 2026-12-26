---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261226-THE-ADVENTURE-PLANNER-STARTS-TRIPS-IT-CANNOT-FINISH
phase: open
date: 2026-12-26
tags: [cognition]
---

# TCK-20261226-THE-ADVENTURE-PLANNER-STARTS-TRIPS-IT-CANNOT-FINISH

## Title
The adventure planner starts trips it cannot finish

## Status
OPEN

## Tier
standard

## Type
bug

## Priority
P1

## Route
R2

## Estimate
files 5; src S; layers 1

## Request Summary
The planner offers buying gear, crafting and asking for services. They can win a choice, but their target is a service name without a place, so no walk starts; crafting is offered for recipes the body does not know and then refused. Owner decision #1093 8086210617 (2026-12-26): no ambition ships until a body has three really different ways to pursue it. Design: rpg-designer's page "Three ways per aim" (2026-12-26), kept in this ticket's Scope as far as it binds. Code facts were read on b62a4b05f, nothing run.

## Scope
1. No option is offered whose act has no place to go or cannot be carried out by this body: buy upgrade, craft upgrade, recover by a service.
2. Give up the family, not the case: the ways that replace them are goals of their own. State in the plan which of the 16 families stay (gather, ask information if it can act) and which are removed from the generator; a removed family's dead scoring goes with it.
3. Form a party is the partner ticket's; leave it.

## Out of Scope
Repairing the planner so that it carries these trips: the new goals do that.

## Acceptance Criteria
- [ ] Real kernel, default flags, two kinds or more: a body for which one of these won before does something else now; the control on the old rule stands still.
- [ ] No family is generated without an executable act: a test over all generated families.
- [ ] The share of time without progress before and after, from the daily report.

## Related Tickets
- TCK-20261117-MATERIAL-AND-PARTNER-BLOCKERS-NAME-A-SUBJECT-NOTHING-CAN-MATCH

## Related Docs
- docs/plans/systemic_world/cognition_milestone_design.md

## Related Stored Artifacts
None yet.

## Related Code Areas
src/domains/adventure/

## Assumptions / Open Questions
Values are first values in data; no tuning run.

## Durable state, lifecycle and clocks
See Scope; the plan names every new record.

## Problem
The planner offers buying gear, crafting and asking for services. They can win a choice, but their target is a service name without a place, so no walk starts; crafting is offered for recipes the body does not know and then refused.

## Approach
As in Scope; the plan decides the code.

## Revert Path
Revert the pull request; no migration.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
