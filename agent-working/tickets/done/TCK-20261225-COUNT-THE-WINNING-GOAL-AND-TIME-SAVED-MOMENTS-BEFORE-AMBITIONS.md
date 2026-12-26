---
status: historical
layer: observability
authority: P1
audience: agent
ticket_id: TCK-20261225-COUNT-THE-WINNING-GOAL-AND-TIME-SAVED-MOMENTS-BEFORE-AMBITIONS
phase: done
date: 2026-12-25
tags: [cognition]
---

# TCK-20261225-COUNT-THE-WINNING-GOAL-AND-TIME-SAVED-MOMENTS-BEFORE-AMBITIONS

## Title
Count the winning goal and its score, and time saved moments, before ambitions

## Status
DONE

## Tier
standard

## Type
feature

## Priority
P2

## Route
R2

## Estimate
files 5; src S; layers 1

## Request Summary
Slice 3 of the cognition design's section A: the baseline that the later slices are read against. Approved by the owner on 2026-12-25 (#1093 8062534127).

## Scope
1. Per kind: which goal wins a goal pass and with what score.
2. How often bodies think, counted apart from the cost of one think.
3. About 60 saved moments at random ticks (town, fight, open land); one whole tick each, both versions from the same state, summed. Main before scored brain PR 2 is the base of the "at most twice" limit.
4. A one-page life story for one townsperson, hunter, wolf and grazer.
5. How long 60 game days (144,000 ticks) of a small world with 20 bodies take.

## Out of Scope
Any change to what a body does. Engine optimisation.

## Acceptance Criteria
- The counters change no simulation result: same state hash with and without them.
- The share of bodies whose best score sits below 25 and below 50 is reported per kind.
- The 60-day time is reported; if it is hours, the horizon is chosen again before slice 7.

## Related Tickets
- TCK-20261207-COGNITION-MILESTONE-AMBITIONS-PLANS-BELIEFS-AND-GROWTH-AFTER-M1
- TCK-20261225-A-BODY-HOLDS-ONE-AMBITION-AND-ITS-PLAN-BIDS-FOR-ITS-TIME

## Related Docs
docs/plans/systemic_world/cognition_milestone_design.md; docs/mechanics/04_strategic_cognition.md

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261225-COUNT-THE-WINNING-GOAL-AND-TIME-SAVED-MOMENTS-BEFORE-AMBITIONS/ (plan.md, report.md, goal_baseline_tables.md, life_stories.md, test_plan.md)

## Related Code Areas
tools/rpg_measure/goal_baseline_*.py; tests/tools/test_goal_baseline_*.py

## Assumptions / Open Questions
None beyond the first values in the build order.

## Durable state, lifecycle and clocks
None in the simulation state. The counters are observability output.

## Problem
Nobody knows how high the winning scores are, so the first bid of a plan (25 to 50) is a guess.

## Approach
Extend the records the daily runs already write; one small timing tool.

## Revert Path
Revert the merge commit.

## Implementation Notes
Tools only; no change in `src/`. The goal shares come from the existing `goal_choice_trace`, off by default.

## Test Summary
12 tests in the three files passed after merging main `5b5e01f1a`. Host job q664: final state hashes equal with and without the recording. Host job q668: the sixty-day timing sample.

## Files Changed
- tools/rpg_measure/goal_baseline_{common,report,run,timing}.py
- tests/tools/test_goal_baseline_{recording,report,timing}.py
- the stored artifacts above

## Completion Summary
Reported per kind: winning goal and score, shares of best scores under 25 and under 50, goal passes per living tick, one life story each for the bodies the worlds place. Sixty game days of a small world take about 2 h 3 min, so the horizon is to be chosen again before slice 7.

Left out, by the planner's rulings: the whole-tick timing from saved moments against scored brain PR 2 (scope 3, second half) was not run; the cost of fight ticks has its own ticket. No world places a hunter, so there is no hunter's life story. The table is measured at main `316a69d82`, before #1424 and #1430; a fresh one comes just before slice 5.
