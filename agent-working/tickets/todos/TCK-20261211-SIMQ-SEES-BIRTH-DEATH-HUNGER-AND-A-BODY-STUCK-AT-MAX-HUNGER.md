---
status: active
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261211-SIMQ-SEES-BIRTH-DEATH-HUNGER-AND-A-BODY-STUCK-AT-MAX-HUNGER
phase: open
date: 2026-12-11
tags: []
---

# TCK-20261211-SIMQ-SEES-BIRTH-DEATH-HUNGER-AND-A-BODY-STUCK-AT-MAX-HUNGER

## Title
SimQ sees births, deaths by cause, meals, and a living body stuck at max hunger

## Status
OPEN

## Tier
standard

## Type
feature

## Priority
P1

## Request Summary
From the SimQ audit (lane B 743c0a2a1, inspected): birth is PARTIAL (demographic_birth carries only kind); hunger and eating is PARTIAL (no meal event; biological_state_changed fires on change only and no scorer reads it); alive-and-starving is a GAP (the S2b-i crowded_frontier orcs sat at hunger 100 for about 3100 ticks with every grade green). Max hunger not killing is BY DESIGN (src/engine/starvation.py death_ticks 6000 from line 95), so the gap is detection, not the rule. Owner decisions #1093 7608097334 and 7608108357 (SimQ covers all critical M1 RPG logic, including event-data evidence beyond grades). Filed by rpg-planner.

## Scope
1. Events: demographic_birth gains parent, source and cause; demographic_mortality gains cause; a meal_eaten event (who, what, hunger before and after).
2. Run-ledger counters: ticks at or above the starving line per body; last-meal tick.
3. Gate row V9: no living body at hunger >= 95 for more than K ticks without an accepted food transfer. K lives in data/. The crowded_frontier S2b-i orcs are its test case.
4. Event-data checks in the E2E/gate reads: births and deaths by cause and kind, meals per body-day.
5. Wire the new events into existing pillars by category (after the weights ticket if it has landed; otherwise by its rule).

## Out of Scope
Balance tuning of individual weights. Known places, search, work, shops, inns and reflexes (separate gap tickets after #1098 lands).

## Acceptance Criteria
- V9 fires on the S2b-i orc case and is quiet on a fed world; the new fields are in the event ledger docs; the gate and E2E reads assert on event data.
- Every new event has a weight row and an event-ledger doc entry. The PR names its SimQ coverage.

## Related Tickets
- TCK-20261211-SIMQ-COVERAGE-AUDIT-OF-EVERY-CRITICAL-M1-RPG-BEHAVIOUR

## Related Docs
- docs/simulation_quality/, docs/event_ledger/

## Related Stored Artifacts
- The audit's investigation.md (on landing)

## Related Code Areas
- src/simulation_quality/, src/observability/, config/simulation_quality/

## Assumptions / Open Questions
- Ordered after the weights ticket where practical.

## Durable state, lifecycle and clocks
None beyond the run-ledger counters (per run, reset at run start).

## Problem
SimQ cannot see these behaviours, or sees them only as grades.

## Approach
Events plus event-data checks, then pillar wiring.

## Revert Path
Revert the slice PR.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
