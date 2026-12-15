---
status: active
layer: observability
authority: P1
audience: agent
ticket_id: TCK-20261215-SERIALIZED-SIMULATION-EVENTS-DROP-TARGET-ID-SO-ENGAGEMENTS-NAME-NO-ATTACKER
phase: open
date: 2026-12-15
tags: [combat]
---

# TCK-20261215-SERIALIZED-SIMULATION-EVENTS-DROP-TARGET-ID-SO-ENGAGEMENTS-NAME-NO-ATTACKER

## Title
Serialized simulation events drop target_id, so a combat_engagement_started event on disk does not name its attacker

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
files 3; src 1-5; layers 1

## Request Summary
Found during TCK-20261215-TRACE-THE-FIVE-SIMQ-CELLS-THE-HELD-PURSUIT-FIX-MOVED-WITHOUT-A-TRACE (q58, lane A; rpg-planner checked it at 9e5e06b1d, inspected and executed-read). `src/observability/event_shapers.py` (~L255) builds `combat_engagement_started` with `entity_id` = the defender and `target_id` = the attacker, and `SimulationEvent` has a `target_id` field (`src/observability/events.py:71`). The written `simulation_events.jsonl` rows carry no `target_id` key (keys: entity_id, event_category, event_id, event_type, message, payload, related_entity_ids, run_id, severity, source_system, tick). The attacker is therefore only recoverable from `combat_initiated.attacker_id` or `entity_killed.killer_id`. rpg-planner misread the defender as the attacker because of it. The event fires once per full-hp defender, not per attack, which is by design; that part needs only a docstring line.

## Scope
1. Find where SimulationEvent is serialized to jsonl, and write `target_id` when it is set (or put the attacker id in the payload, whichever the event contract prefers; one rule for all events).
2. Test: a serialized combat_engagement_started row names its attacker.
3. Docs: the event schema doc / observability contract states entity_id = defender and target_id = attacker for engagement events, and that the event fires once per full-hp defender.

## Out of Scope
- Changing when the event fires.
- SimQ scorers (check none reads a missing target_id; if one would start to, re-measure an anchor sample).

## Acceptance Criteria
- Every serialized event with a set target_id carries it on disk; a test proves it for combat_engagement_started.
- The doc names the sides of the engagement events.
- SimQ extraction output is byte-equal before and after on one anchor world, or any change is reported.

## Related Tickets
- TCK-20261215-TRACE-THE-FIVE-SIMQ-CELLS-THE-HELD-PURSUIT-FIX-MOVED-WITHOUT-A-TRACE (where it was found)

## Related Docs
- docs/observability/

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20261215-TRACE-THE-FIVE-SIMQ-CELLS-THE-HELD-PURSUIT-FIX-MOVED-WITHOUT-A-TRACE/investigation.md

## Related Code Areas
- src/observability/events.py, src/observability/event_shapers.py, the event jsonl writer

## Assumptions / Open Questions
- Not an M1 item; pickup when a lane is free.

## Durable state, lifecycle and clocks
N/A: event serialization only.

## Problem
Engagement events on disk name only the defender, so traces misread who attacked.

## Approach
Serialize target_id (or put the attacker in the payload), with a test and a doc line.

## Revert Path
One commit in the writer plus a test.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
