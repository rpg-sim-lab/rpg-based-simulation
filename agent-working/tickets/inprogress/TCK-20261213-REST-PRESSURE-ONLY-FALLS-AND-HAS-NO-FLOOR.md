---
status: active
layer: core
authority: P1
audience: agent
ticket_id: TCK-20261213-REST-PRESSURE-ONLY-FALLS-AND-HAS-NO-FLOOR
phase: inprogress
date: 2026-12-13
tags: []
---

# TCK-20261213-REST-PRESSURE-ONLY-FALLS-AND-HAS-NO-FLOOR

## Title
Rest pressure only falls and has no floor, so readers gated on it never fire

## Status
INPROGRESS

## Tier
standard

## Type
bug

## Priority
P2

## Route
R2

## Estimate
files 6; src 10-60; layers 2

## Request Summary
Seen by rpg-implementer in the orc nap rows of the day/night rerun (2026-12-13, crowded_frontier head s45): `BiologicalComponent.rest_pressure`, declared 0..100 (`src/core/state.py:140`), reads about -111,000. Found by grep, not run:
- It is written in `src/engine/patches.py:137` as value + delta, with no clamp.
- The only deltas in src are negative: `core_actions.py:116` (-10) and `:130` (-30). Every rest or sleep execution lowers it, and nothing found raises it.
- Its readers gate on > 70 or > 80 (`routine.py:45`, `work_queue.py:102`, `perception.py:116`), so those branches are dead in any run past the first rests.

## Scope
1. Confirm by a short run, per kind, the field's range over a run and whether any reader ever sees it above 70.
2. Decide with the designer, as a design question, what rest pressure means next to sleep debt: one source of truth, or a separate pressure with a rise. Do not add a new tuning value without that ruling.
3. Then either derive it, clamp it to its declared range with a defined rise, or retire it and repoint its readers at sleep debt.

## Out of Scope
- Sleep debt, collapse and wake rules (divergences 2.115, 2.267).

## Acceptance Criteria
- The field stays inside its declared range in a test that runs many rests.
- Each reader has a test that reaches its branch, or the field and its dead branches are removed.
- Bible 01 states what the field is, or no longer mentions it; parity ledger updated.
- The PR names its SimQ coverage.

## Related Tickets
- TCK-20261117-RECOVER-SCORER-FALLS-BACK-TO-THE-TOWN-CENTRE-AT-ANY-DISTANCE (the rest-loop fix, where it was seen)
- TCK-20260902-ATTRIBUTE-CLAMP-WIRING-GAP (an earlier patch-writer clamp gap)

## Related Docs
- docs/mechanics/01_entity_anatomy.md

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261225-A-LODGER-THAT-GOT-UP-TO-EAT-DOES-NOT-GO-BACK-TO-ITS-REST/ (plan, investigation)

## Related Code Areas
- src/core/state.py, src/engine/patches.py, src/engine/core_actions.py, routine.py, work_queue.py, perception.py

## Assumptions / Open Questions
- Whether the gated branches ever ran on main: likely only before a body's first rests.

## Durable state, lifecycle and clocks
`rest_pressure` is durable body state; this ticket gives it a defined range and lifecycle, or removes it.

## Problem
A 0..100 field only ever falls, without a floor, so the logic that reads it is dead.

## Approach
Measure, get the design ruling, then clamp-and-rise, derive, or retire.

## Revert Path
Revert the one commit; the field goes back to unbounded.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
