---
status: active
layer: observability
authority: P1
audience: agent
ticket_id: TCK-20261225-A-NEW-KIND-OF-CHRONICLE-ROW-NEEDS-NO-CHANGE-TO-THE-DAY-STORE
phase: open
date: 2026-12-25
tags: []
---

# TCK-20261225-A-NEW-KIND-OF-CHRONICLE-ROW-NEEDS-NO-CHANGE-TO-THE-DAY-STORE

## Title
A new kind of chronicle row needs no change to the day store

## Status
OPEN

## Tier
standard

## Type
refactor

## Priority
P3

## Route
R3

## Estimate
files 5; src S; layers 2

## Request Summary
The design-fit look-back on the day chronicle (PR #1310, run 2026-12-25 at the lead's request) returned COUPLED: the row has a closed list of kinds (death, birth, trade) with columns for each, and the store itself knows how deaths settle and that trades are dropped first.

## Scope
1. A row keeps its shared part (key, day, tick, order, kind, body, other body) and a typed detail per kind.
2. Each kind declares, in one place, how its rows are built, whether they settle later, and how early they are dropped from a full day; the store reads that and names no kind.
3. The two chronicle routes keep their answers for the three kinds of today.

## Out of Scope
Adding a kind (that is the ticket that triggers this one). The panels. Any simulation state.

## Acceptance Criteria
- [ ] A test kind is added without editing the store or the shared part of the row.
- [ ] Deaths, births and trades give the same rows and the same drop order as before.
- [ ] The store names no kind.

## Related Tickets
- TCK-20261224-A-DAY-CHRONICLE-LISTS-DEATHS-KILLS-BIRTHS-AND-TRADES-WITH-CAUSES
- TCK-20261224-THE-INSPECTOR-AND-CHRONICLE-PANELS-WAIT-FOR-THE-RENDERING-DECISION
- TCK-20261224-A-TRADE-EVENT-NAMES-THE-SHOP-THE-ITEM-AND-THE-PRICE

## Related Docs
`docs/observability/read_model_service_contract.md`, `docs/engine/contracts/api_protocol_contract.md`.

## Related Stored Artifacts
None yet.

## Related Code Areas
`src/observability/live/chronicle_rows.py`, `src/observability/live/chronicle_store.py`, `src/api/presenters/world_chronicle_presenter.py`, `src/api/routes/world_chronicle.py`

## Assumptions / Open Questions
- Not urgent: do it as the first step of the ticket that adds the next kind of row (a level-up, for example), not before.

## Durable state, lifecycle and clocks
None saved. The store lives in the server's memory and is cleared when a world is built or reset, so nothing has to be converted.

## Problem
To show one more kind of happening, a change has to touch the row type, the builder and the store's eviction.

## Approach
One declaration per kind; the store stays general.

## Revert Path
Revert the PR; nothing is saved.

## Implementation Notes
None yet.

## Test Summary
None yet.

## Files Changed
None yet.

## Completion Summary
None yet.
