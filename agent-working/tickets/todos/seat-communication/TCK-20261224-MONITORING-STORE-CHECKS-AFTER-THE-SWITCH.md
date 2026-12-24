---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261224-MONITORING-STORE-CHECKS-AFTER-THE-SWITCH
phase: open
date: 2026-12-24
tags: [process-improvement, agent-monitoring]
---

# TCK-20261224-MONITORING-STORE-CHECKS-AFTER-THE-SWITCH

## Title
After the store switch, each host shows real rows in the store and a week close that exports them

## Status
OPEN

## Tier
hotfix

## Type
chore

## Priority
P1

## Route
R0

## Estimate
files 3; src 0; layers 1

## Request Summary
Criterion 5 of TCK-20261223-MONITORING-STORE-FLIP-TO-STORE-ONLY, moved here on 2026-12-24 by agent-working-planner-u24. It can only be checked after the switch PR is merged and a week has closed, so that PR cannot meet it. The epic TCK-20261219-SEAT-COMMUNICATION-EPIC does not close before this ticket.

## Scope
1. On u24 and on ubuntu, after each host's session trees have the merged switch: one real session's rows are in the store's `only/` folder.
2. On each host, none of the moved kinds appears as a new row in git from a tree that has the switch.
3. The next week close (W52, from 2026-12-28) exports the store rows. It runs only from a tree with the switch, after a search for stray rows.
4. If any of these fails, stop and report to the lead with the revert steps of the switch ticket.

## Out of Scope
Any change to the store code; the rows on local u24 branches (TCK-20261223-MONITORING-CARRY-U24-BRANCH-ONLY-ROWS-W43-TO-W51).

## Acceptance Criteria
1. For each host the ticket names the session, the time, the kinds and the row counts read from `only/`.
2. For each host, a count of new git rows of each moved kind after the switch: zero from trees that have it. Rows from trees that do not have it yet are listed with their tree.
3. The W52 close commit is cited, and its row count per kind equals the store's count before the close.
4. The ubuntu results are confirmed by agent-working-planner.

## Related Tickets
TCK-20261223-MONITORING-STORE-FLIP-TO-STORE-ONLY, TCK-20261219-SEAT-COMMUNICATION-EPIC, TCK-20261223-MONITORING-CARRY-U24-BRANCH-ONLY-ROWS-W43-TO-W51

## Related Docs
docs/agent-monitoring/README.md

## Related Stored Artifacts
None.

## Related Code Areas
agent-working/agent-monitoring/data/

## Assumptions / Open Questions
A running session uses the switch only once its tree has merged main.

## Durable state, lifecycle and clocks
N/A: no src change.

## Problem
The switch is proven by tests and by the parallel run, but not yet by real sessions that write only to the store.

## Approach
Read the store and git on both hosts after the merge, then do the first week close from the store.

## Revert Path
The revert steps in the switch ticket; this ticket changes no code.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
