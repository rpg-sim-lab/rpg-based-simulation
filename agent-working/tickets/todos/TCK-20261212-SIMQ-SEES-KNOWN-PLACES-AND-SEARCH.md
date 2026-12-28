---
status: active
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261212-SIMQ-SEES-KNOWN-PLACES-AND-SEARCH
phase: open
date: 2026-12-12
tags: [simulation-quality, observability]
---

# TCK-20261212-SIMQ-SEES-KNOWN-PLACES-AND-SEARCH

## Title
SimQ sees what bodies know and how their searches go

## Status
OPEN

## Tier
standard

## Type
feature

## Priority
P3

## Route
R2

## Estimate
files 10; src 150-400; layers 2

## Request Summary
From the SimQ audit (row 5, known places and search: GAP in the run, inspected). The search counts live in tests/helpers/search_observer.py and one-off kits. Owner decisions #1093 7608097334 and 7608108357: SimQ covers all critical M1 RPG logic, including event-data evidence beyond grades. Filed by rpg-planner.

## Scope
1. Move the search observer's counts into the run ledger as a typed tally (stuck, slow, too dark, no searchable food, searched out, missed in a swept cell, uncovered).
2. Events: a known place added, refused and forgotten; a search started, and ended with its reason.
3. A gate row with the declared hard bar: uncovered and unexplained misses at 0 (designer rulings c8261970, ade33dda).
4. Report-only: bodies at hunger 95 or more that know no food, by kind.

## Out of Scope
- Balance tuning of individual weights.
- A new pillar (owner design choice).
- Changes to the search rules.

## Acceptance Criteria
- The run output shows the search counts per kind; the gate row is red on a run with a planted unexplained miss.
- The existing tests read the same counts, not a second copy.
- Every new event has a weight row (or is report-only, on purpose) and an event-ledger doc entry; the PR names its SimQ coverage.

## Related Tickets
- TCK-20261211-SIMQ-COVERAGE-AUDIT-OF-EVERY-CRITICAL-M1-RPG-BEHAVIOUR
- TCK-20261211-SIMQ-EVENT-WEIGHTS-ARE-ONE-DATA-ROW-PER-EVENT-WITH-CATEGORY-DEFAULTS
- TCK-20261211-A-STARVING-BODY-THAT-KNOWS-NO-FOOD-WIDENS-ITS-SEARCH-AND-MAY-SEARCH-AT-NIGHT

## Related Docs
- docs/simulation_quality/, docs/event_ledger/

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20261211-SIMQ-COVERAGE-AUDIT-OF-EVERY-CRITICAL-M1-RPG-BEHAVIOUR/investigation.md

## Related Code Areas
- src/engine/known_places.py, src/engine/search_cells.py, tests/helpers/search_observer.py, src/observability/, src/simulation_quality/

## Assumptions / Open Questions
- Feeds INFORMATION or stays report-only: decide in the plan.
- Added positive rows must declare a rate under the weights ticket's formula, so this comes after that ticket.

## Durable state, lifecycle and clocks
No new engine state. Run-ledger counters only (per run, reset at run start).

## Problem
A body that searches forever or misses food in front of it is invisible in a run's output.

## Approach
Move the counts into the ledger, then the gate row, then any scoring row.

## Revert Path
Revert the slice PR.

## Implementation Notes
**2026-12-28, rpg-planner (old tickets sorted for the creature-building milestone, owner #1093 8142389065): priority P1 -> P3.** As above. Each new part records its own event.

## Test Summary

## Files Changed

## Completion Summary
