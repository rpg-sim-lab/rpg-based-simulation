---
status: active
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261225-THE-LONG-RUN-WATCH-AND-THE-5K-TEST-ARE-READ-ONCE-AFTER-THE-SCORED-BRAIN-LANDS
phase: open
date: 2026-12-25
tags: []
---

# TCK-20261225-THE-LONG-RUN-WATCH-AND-THE-5K-TEST-ARE-READ-ONCE-AFTER-THE-SCORED-BRAIN-LANDS

## Title
The decision-76 watch and the 5k behaviour test are read once, or retired, after the scored brain lands

## Status
OPEN

## Tier
standard

## Type
chore

## Priority
P2

## Route
R0

## Estimate
files 3; src none; layers 1

## Request Summary
Filed on rpg-planner's review of the milestone 1 disclosure list (#1389). Rows G6a and G6b disclose the decision-76 cumulative watch and the 5k behaviour test as not measured, and neither had an owning ticket of its own.

## Scope
After scored brain PR 2 and #1352 are on main, decide for each item (the decision-76 watch, the 5k behaviour test): read and re-record it once, or retire it because the daily batch (#1093 8024911069) replaces it, with the evidence. rpg-planner decides, at the next milestone review.

## Out of Scope
Any tuning.

## Acceptance Criteria
- [ ] Each of the two items has a recorded decision: re-recorded once, or retired with the evidence that the daily batch replaces it.

## Related Tickets
- TCK-20261109-M1-RECORD-AND-M1-DISCLOSURE

## Related Docs
- docs/plans/systemic_world/m1_disclosure.md

## Related Stored Artifacts
None.

## Related Code Areas
tools/test_architecture/ (gate)

## Assumptions / Open Questions
None.

## Durable state, lifecycle and clocks
None.

## Problem
Two done conditions of milestone 1 are listed as not measured with no ticket that owns reading them.

## Approach
Wait for the two changes to land, then decide per item.

## Revert Path
Revert the commit that records the decision.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
