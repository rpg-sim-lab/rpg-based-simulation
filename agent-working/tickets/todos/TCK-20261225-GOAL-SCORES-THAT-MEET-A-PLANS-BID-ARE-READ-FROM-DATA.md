---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261225-GOAL-SCORES-THAT-MEET-A-PLANS-BID-ARE-READ-FROM-DATA
phase: open
date: 2026-12-25
tags: [cognition]
---

# TCK-20261225-GOAL-SCORES-THAT-MEET-A-PLANS-BID-ARE-READ-FROM-DATA

## Title
The goal scores that compete with a plan's bid are read from data

## Status
OPEN

## Tier
standard

## Type
refactor

## Priority
P2

## Route
R2

## Estimate
files 5; src M; layers 2

## Request Summary
The owner wants thinking logic that may change to live in data, though not everything (#1093 8062534127, end). The goal scorers hold about 54 decimal numbers in code by a rough count (lead), for example 50 / distance and 40 + bravery x 40. Approved by the owner on 2026-12-25 (#1093 8062534127).

## Scope
1. Move the numbers of the goal scores that compete with "follow my plan" (25 to 50) into a data file, checked when loaded. rpg-designer names the list and the rule for what is data and what stays code.
2. The shape of a formula stays in code; its numbers move.
3. Together with slice 3's counts, since both read the same scores.

## Out of Scope
Changing any value. A move of every number at once: each later slice moves the numbers it touches, in a commit of its own that changes nothing in the world, before its behaviour change. Scored brain PR 2 does not wait for this.

## Acceptance Criteria
- Same state hash before and after, on the gate worlds.
- A missing or misspelled entry fails at load, with a test.
- A second value set given by data only changes a choice in a unit test.

## Related Tickets
- TCK-20261207-COGNITION-MILESTONE-AMBITIONS-PLANS-BELIEFS-AND-GROWTH-AFTER-M1
- TCK-20261225-A-BODY-HOLDS-ONE-AMBITION-AND-ITS-PLAN-BIDS-FOR-ITS-TIME (after this one)
- TCK-20261225-COUNT-THE-WINNING-GOAL-AND-TIME-SAVED-MOMENTS-BEFORE-AMBITIONS

## Related Docs
docs/plans/systemic_world/cognition_build_order.md; docs/mechanics/04_strategic_cognition.md

## Related Stored Artifacts
None yet.

## Related Code Areas
Named in plan.md, read on the tree of the day.

## Assumptions / Open Questions
The list and the rule: rpg-designer. Starts after scored brain PR 2, #1365 and the known-places PRs, which edit the same lines.

## Durable state, lifecycle and clocks
None.

## Problem
The bid of a plan cannot be balanced against numbers spread through code.

## Approach
One typed settings object per scorer family, read once at load, as other settings are.

## Revert Path
Revert the merge commit.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
