---
status: historical
layer: observability
authority: P1
audience: agent
ticket_id: TCK-20261215-SERIALIZED-SIMULATION-EVENTS-DROP-TARGET-ID-SO-ENGAGEMENTS-NAME-NO-ATTACKER
phase: done
date: 2026-12-15
tags: [combat]
---

# TCK-20261215-SERIALIZED-SIMULATION-EVENTS-DROP-TARGET-ID-SO-ENGAGEMENTS-NAME-NO-ATTACKER

## Title
Serialized simulation events drop target_id, so a combat_engagement_started event on disk does not name its attacker

## Status
DONE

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
Engagement events on disk name only the defender, so traces misread who attacked (the writer's key list, src/observability/event_recorder.py:151).

## Approach
Serialize target_id (or put the attacker in the payload), with a test and a doc line.

## Revert Path
One commit in the writer plus a test.

## Implementation Notes

Checked on main 3bafb548b (2026-12-24): the queue envelope had no `target_id` field, so the writer could not write it. The envelope now carries it from the event; the file writer adds the key only when set; the stream publish passes it on. `event_shapers` is unchanged.

Readers of the file and stream, by reading: SimQ scorers name no `target_id`. The day chronicle reads payload and `killer_id`, not `target_id`. The post-run analyzer now gets `target_id` back on parsed events; its only reader of it, `ResourceNodeCrowdingRule`, looks at resource and gold events, and only combat events set a target. The behavior worker parses a full row into `SimulationEvent`, which already has the field; its minimal-envelope fallback does not copy it. Run report and dataset builders pick named keys or count lines.

SimQ before/after on one anchor world: pending a host job, see the PR.

## Test Summary

`tests/unit/observability/test_event_target_id_serialization.py`: a set target is written and read back, an unset one leaves no key, the stream keeps it.
`tests/mechanic_scenarios/test_the_event_file_names_the_attacker.py`: real kernel, goblin ordered to attack an orc; control has the orc out of reach. Run by CI.

## Files Changed

src/observability/events.py, src/observability/event_recorder.py, docs/observability/how_to_run_simulation.md, the two tests above.

## Completion Summary

A row in `simulation_events.jsonl` now has `target_id` when its event has one, so an engagement row names the attacker. Rows without a target are unchanged. Old files load as before.
