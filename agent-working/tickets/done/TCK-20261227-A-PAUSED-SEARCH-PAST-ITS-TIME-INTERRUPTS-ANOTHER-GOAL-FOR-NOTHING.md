---
status: historical
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261227-A-PAUSED-SEARCH-PAST-ITS-TIME-INTERRUPTS-ANOTHER-GOAL-FOR-NOTHING
phase: done
date: 2026-12-27
tags: [cognition]
---

# TCK-20261227-A-PAUSED-SEARCH-PAST-ITS-TIME-INTERRUPTS-ANOTHER-GOAL-FOR-NOTHING

## Title
A paused errand past its time ends before the choice

## Status
DONE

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
- [x] A body with a paused search past its time keeps its running goal; the search ends with TIME_SPENT.
- [x] Control: the same search inside its time is resumed by the margin rule.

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
- Decided: `expire_suspended` ends a suspended record whose active objective has a brief with `tick >= until_tick` (`ABANDONED` / `TIME_SPENT`), before any goal is scored. The comparison is the one the explore, ask and lesson rules use, so all three are covered. The held bids in `curiosity_scorer.py` are unchanged.
- Known edge, not tested: a paused search or ask that learned its place while paused and is past its time ends `TIME_SPENT`, where its own rule would say `ARRIVED`; an accepted lesson is the same.
- Seen failing before the change: the four past-time rows (the record was taken up again and stayed `ACTIVE`).
- Failing on 8911eb54d before this change, not touched here: seven rows of `test_project_lookup_live_record_first.py` (their scenes run at `world_time` 0, so the hunger search now ends in the dark) and `test_project_end_sites.py::test_the_files_that_end_a_project_are_the_known_ones` (`ai/goals/live_record_route.py` is not listed).
- Moved world pins: none measured. Old tests changed: none.
- Docs written after the build: Bible ch04, divergences 2.375 to 2.378, STRAT-386 to 389.

## Test Summary
- Units: `tests/unit/strategic/test_project_lookup_live_record_first.py`.
- Wide runs of the six tickets together (fast set). On c1e25be5c: units 17,401 passed, integration 1,429, arena and regression 409. On f58c0b3bf, after the review changes: mechanic scenes 1,178 passed; units of the brain, engine, observability and tools 9,390; tests of the tools 9,967; API, docs and architecture 1,389.
- What failed there: five arena tests, the 5k run and the bravery quartile, all known failures on main (rpg-planner owns them); one worker-sandbox test expects its folder under /tmp and passes there.

## Files Changed
- src/core/strategic.py
- tests/unit/strategic/test_project_lookup_live_record_first.py

## Completion Summary
A paused curious search, ask or lesson whose own time is over ends before the goals are scored, so it cannot interrupt the running goal only to end.

One that learned its place while paused also ends as out of time, not as arrived.
