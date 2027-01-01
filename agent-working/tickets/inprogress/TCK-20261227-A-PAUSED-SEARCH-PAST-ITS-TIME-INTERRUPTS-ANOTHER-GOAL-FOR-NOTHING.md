---
status: active
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261227-A-PAUSED-SEARCH-PAST-ITS-TIME-INTERRUPTS-ANOTHER-GOAL-FOR-NOTHING
phase: inprogress
date: 2026-12-27
tags: [cognition]
---

# TCK-20261227-A-PAUSED-SEARCH-PAST-ITS-TIME-INTERRUPTS-ANOTHER-GOAL-FOR-NOTHING

## Title
A paused search whose time is over still interrupts another goal, and ends at once

## Status
INPROGRESS

## Tier
hotfix

## Type
bug

## Priority
P3

## Route
R2

## Estimate
files 3; src <50; layers 1

## Request Summary
Found by the finished-diff check of PR #1456 together with the curious search (main aaf70e86e); read in the code, not measured.
1. A curious search may be resumed after its 1200 ticks are over. It suspends the running goal, then ends with TIME_SPENT at the next goal pass (`_held_search` does not read `until_tick`). A paused project expires after 200 ticks, so this needs a pause near the end of the search.
2. A resumed search heads for its old leg even when another search swept that leg meanwhile, until the next goal pass (`_resumed_at_candidate`).

## Scope
- A held search past its `until_tick` is ended, not resumed, before it can win against the running goal.
- One test row of the resume margin (divergence 2.322) with an explore errand; today's rows use a hunger search only.

## Out of Scope
- Item 2: at most one goal pass (10 ticks) of walking; kept as it is unless item 1's change also covers it.

## Acceptance Criteria
- [ ] A body with a paused search past its time keeps its running goal; the search ends with TIME_SPENT.
- [ ] Control: the same search inside its time is resumed by the margin rule.

## Related Tickets
- TCK-20261226-A-CURIOUS-BODY-SEARCHES-THE-UNKNOWN
- TCK-20261226-A-SUSPENDED-PROJECT-IS-RESUMED-WITHOUT-A-MARGIN-OVER-THE-CURRENT-ONE

## Related Docs
- docs/mechanics/04_strategic_cognition.md

## Related Stored Artifacts
None.

## Related Code Areas
- src/ai/goals/curiosity_scorer.py
- src/ai/goals/live_record_route.py

## Assumptions / Open Questions
How often it happens is not known.

## Durable state, lifecycle and clocks
No new state; `ErrandSearch.until_tick` exists.

## Problem
A body drops what it does for a search that ends one pass later.

## Approach
Read the end tick where a held search is offered again.

## Revert Path
Revert the PR that lands it.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
