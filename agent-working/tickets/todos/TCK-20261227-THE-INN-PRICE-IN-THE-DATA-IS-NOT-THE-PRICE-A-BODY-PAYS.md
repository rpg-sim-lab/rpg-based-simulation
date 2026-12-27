---
status: active
layer: economy
authority: P2
audience: agent
ticket_id: TCK-20261227-THE-INN-PRICE-IN-THE-DATA-IS-NOT-THE-PRICE-A-BODY-PAYS
phase: open
date: 2026-12-27
tags: []
---

# TCK-20261227-THE-INN-PRICE-IN-THE-DATA-IS-NOT-THE-PRICE-A-BODY-PAYS

## Title
The inn price in the data is not the price a body pays

## Status
OPEN

## Tier
hotfix

## Type
bug

## Priority
P3

## Route
R2

## Estimate
files 4; src <50; layers 1

## Request Summary
Found by testing-planner, 2026-12-27: the content row `inn_service` says `gold_cost: 15`, but the game charges the code constant `REST_PRICE_GOLD` (10).

## Scope
- One price, read from the data; the constant goes. The value stays 10, so no body pays more than today.
- Check the other rows of data/content/world/services.yaml the same way and list what each one is read by.

## Out of Scope
- Changing any price.

## Acceptance Criteria
- [ ] A bed costs what the data row says; changing the row changes the price.

## Related Tickets
None.

## Related Docs
- docs/mechanics/03_economic_laws.md

## Related Stored Artifacts
None.

## Related Code Areas
- data/content/world/services.yaml

## Assumptions / Open Questions
Waits: trade and work come fourth in the owner's order (#1093 8118261397).

## Durable state, lifecycle and clocks
None.

## Problem
The data states a price the game does not use.

## Approach
Read the row where the bed is paid.

## Revert Path
Revert the PR that lands it.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
