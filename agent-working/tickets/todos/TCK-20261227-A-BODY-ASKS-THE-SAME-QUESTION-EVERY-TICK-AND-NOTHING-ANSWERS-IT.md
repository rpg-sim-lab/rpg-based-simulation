---
status: active
layer: simulation
authority: P2
audience: agent
ticket_id: TCK-20261227-A-BODY-ASKS-THE-SAME-QUESTION-EVERY-TICK-AND-NOTHING-ANSWERS-IT
phase: open
date: 2026-12-27
tags: []
---

# TCK-20261227-A-BODY-ASKS-THE-SAME-QUESTION-EVERY-TICK-AND-NOTHING-ANSWERS-IT

## Title
A body asks the same question every tick, and nothing answers it

## Status
OPEN

## Tier
standard

## Type
bug

## Priority
P3

## Route
R2

## Estimate
files 4; src S; layers 1

## Request Summary
Found by testing-planner in the daily batch 52007441323 (main 1e02979e1) against 51892200015: `route_new_query` events went from 43,692 in 1 of 24 runs to 365,057 in 5 (frontier_marches both seeds, generated_frontier both, swamp_border_world s42), 8 to 12 a tick. It lifts the SimQ INFORMATION score there (frontier_marches s42, 1,000 ticks: 1.39 -> 26.34).

Read in the code by rpg-planner on main c9100ff92, not run:
- `InformationBeliefPhase` (src/domains/information/phase.py, step 3) takes a body's first unknown and routes a query for it on every tick while the unknown stays. It keeps no memory of having asked.
- The routed intent is carried out only by `InformationIntentExecutionPhase`, whose flag ENABLE_INFORMATION_INTENT_EXECUTION is OFF by default. So the body's behaviour does not change; the event repeats and work is spent.
- One writer of unknowns is a contradicted lead (`lead_contradiction.py`). An unknown leaves only when a fact for it arrives or the memory of five is full.

Not known: why it spread to five runs.

## Scope
1. A question is asked once, then again only after a time held in data or when the body reaches somebody new who may know.
2. An unknown that nobody can answer ends.
3. Decide what happens with the flag: the asking is connected to an action the brain chooses, or the routing is not done while nothing can carry it out.

## Out of Scope
- The price of news and who is paid: TCK-20261130-A-PAID-INFORMATION-PURCHASE-CHARGES-NOBODY-BECAUSE-ITS-SOURCE-IS-A-BODY-NOT-A-BUILDING.
- The SimQ INFORMATION weights.

## Acceptance Criteria
- Real-kernel scenario, two kinds: a body with an unknown nobody can answer asks at most once per data period; control: an unknown somebody near can answer is asked and then known.
- The events per tick in the five runs named above fall below one, and the SimQ INFORMATION change is stated.

## Related Tickets
- TCK-20261130-A-PAID-INFORMATION-PURCHASE-CHARGES-NOBODY-BECAUSE-ITS-SOURCE-IS-A-BODY-NOT-A-BUILDING

## Related Docs
- docs/guides/feature_flags.md
- docs/simulation_quality/event_type_coverage.md

## Related Stored Artifacts
None yet.

## Related Code Areas
- src/domains/information/phase.py
- src/engine/pipeline_phases/information_intent_execution.py
- src/engine/pipeline_phases/lead_contradiction.py

## Assumptions / Open Questions
- P3 because no body acts on it. Until it is fixed, INFORMATION scores of the five runs are not comparable with older batches.
- Best done together with the news tickets, which give a body a real way to ask.

## Durable state, lifecycle and clocks
The time of the last question may need a stored field; to be decided in the plan (design review first if so).

## Problem
A body with one open question asks it again every tick (src/domains/information/phase.py:91) and nothing carries the question out.

## Approach
To be planned.

## Revert Path
Revert the PR.

## Implementation Notes
Batch 52407962993 (main 380d9b03a3, 12 worlds, seeds 42 and 43): 480,139 `route_new_query` events in 7 of 24 runs. Three batches on 7b9e9965e with other seeds: 242,050 to 397,175 in 4 or 5 runs. frontier_marches seed 42 has 109,620 where all three had none. Still all or nothing per run; the files do not say which bodies ask.


## Test Summary

## Files Changed

## Completion Summary
