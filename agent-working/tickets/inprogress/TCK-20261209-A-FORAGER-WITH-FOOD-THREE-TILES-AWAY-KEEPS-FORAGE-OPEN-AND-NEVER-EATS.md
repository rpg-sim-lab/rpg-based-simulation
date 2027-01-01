---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261209-A-FORAGER-WITH-FOOD-THREE-TILES-AWAY-KEEPS-FORAGE-OPEN-AND-NEVER-EATS
phase: inprogress
date: 2026-12-09
tags: [cognition]
---

# TCK-20261209-A-FORAGER-WITH-FOOD-THREE-TILES-AWAY-KEEPS-FORAGE-OPEN-AND-NEVER-EATS

## Title
A goblin with food 3 tiles away keeps its forage step open for 1376 ticks and does not eat

## Status
INPROGRESS

## Tier
standard

## Type
bug

## Priority
P2

## Request Summary
Found by the S2a episode diagnostic on arm a (#1045 7547161721; head e518e20ae). In crowded_frontier s42, goblin id 30 had a hunger episode from t1470 to t3351 (1882 ticks), classed SLOW_SEARCH. The oracle food was 3 tiles away at tier 0. open:forage was open for 1376 ticks and open:search for 6. USE_OPEN_NO_EAT (info) for crowded_frontier is 6662 ticks.

rpg-designer (2026-12-09) ruled this a USE-chain question on the forage chain, not S2a's search. It does not block S2a. The look comes after the S2a bundle.

Filed by rpg-planner on 2026-12-09.

## Scope
1. A trace first (its own S9), on the main head after S2a lands, or on the S2a head if it has not landed: goblin 30 in crowded_frontier s42 from t1470 to t3351. For each decision it records the forage target node, the node's state (charges, owner, reachable) and the move.
2. From the trace, name the cause in investigation.md: for example a target that is not reachable, a node that is empty but still chosen, a gather step that never completes, or a held-by-other interleave.
3. The fix and its tests follow the cause. Bible, parity and mechanisms.yaml rows go in the same change.

## Out of Scope
- S2a's search rules.
- Food balance or yields.

## Acceptance Criteria
- The cause is named with trace rows (executed).
- After the fix, a body with forage open and food within reach eats within a bounded number of ticks (a test with the bound named in plan.md), and USE_OPEN_NO_EAT falls on the gate worlds.
- The hunger rows (11-19 rule) show no rise. Test-expectation changes are owner asks.

## Related Tickets
- TCK-20261207-SUBJECTS-CHOOSE-FOOD-FROM-THEIR-KNOWN-PLACES
- TCK-20261121-A-SMALL-PLANT-EATER-STARVES-IN-FRONTIER-LIVING-WORLD-WITHOUT-TRYING-TO-FORAGE

## Related Docs
- docs/mechanics/04_strategic_cognition.md
- docs/mechanics/03_economic_laws.md

## Related Stored Artifacts
- /mnt/data2/rpg-measure/known-places/s2a_episode_v1_a/table.out (crowded_frontier, ep id 30)

## Related Code Areas
- src/ai/goals/opening_steps.py (forage step), the harvest/gather path

## Assumptions / Open Questions
- The episode classes come from the designer's read b8aa2483, which counts open steps, not what the body did. The cause is unknown until the trace.
- Runs need an S9.

## Durable state, lifecycle and clocks
None expected; named in plan.md if the fix needs any.

## Problem
A hungry forager near food does not eat for over a day.

## Approach
Trace, then name the cause, then fix it with tests.

## Revert Path
Revert the fix commit.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
