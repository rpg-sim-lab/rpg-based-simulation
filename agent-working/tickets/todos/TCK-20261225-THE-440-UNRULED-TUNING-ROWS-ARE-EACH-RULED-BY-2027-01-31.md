---
status: active
layer: architecture
authority: P1
audience: agent
ticket_id: TCK-20261225-THE-440-UNRULED-TUNING-ROWS-ARE-EACH-RULED-BY-2027-01-31
phase: open
date: 2026-12-25
tags: []
---

# TCK-20261225-THE-440-UNRULED-TUNING-ROWS-ARE-EACH-RULED-BY-2027-01-31

## Title
The 440 unruled tuning-literal rows are each ruled by 2027-01-31

## Status
OPEN

## Tier
standard

## Type
chore

## Priority
P2

## Route
R2

## Estimate
files 2; src none for the rulings; layers 1

## Request Summary
Filed at the close of milestone 1 (#1093 8066747749). On record commit e5ba1823ee29baf9bee12a31e16d0d753d82d4c0 the tuning-literal allow-list (design principle P7) has 443 rows, 440 of them unruled.

## Scope
Each unruled row is ruled by 2027-01-31: a tuning value, or not one, with a reason. A row ruled as tuning moves into data when its file is next changed. Work in batches by folder; each batch is hash-equal. The rulings are rpg-planner's.

Also in this work, outside the allow-list (rpg-planner, 2026-12-26): the staff reach and attack rows at `src/core/items.py:76` and `:92`
(`wooden_staff`, `apprentice_staff`) move into content.

## Out of Scope
Changing any value; tuning.

## Acceptance Criteria
- [ ] By 2027-01-31 no row of tests/architecture/tuning_literal_allowlist.yaml is unruled; each row has rpg-planner's ruling.
- [ ] Every batch that touches src/ leaves the state hash equal.

## Related Tickets
- TCK-20261109-M1-RECORD-AND-M1-DISCLOSURE

## Related Docs
- docs/plans/systemic_world/m1_disclosure.md

## Related Stored Artifacts
None.

## Related Code Areas
- tests/architecture/tuning_literal_allowlist.yaml

## Assumptions / Open Questions
The allow-list is testing's path; its edits go through its owner.

## Durable state, lifecycle and clocks
None.

## Problem
440 literals are neither ruled as tuning values nor cleared, so the tuning principle cannot be checked for them.

## Approach
Rule folder by folder; move a tuning value into data when its file is next changed.

## Revert Path
Revert the batch commit.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
