---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261227-THE-ADVENTURE-RECOVERY-ROUTE-STOPS-BESIDE-ITS-SPOT-AND-DOES-NOT-REST
phase: open
date: 2026-12-27
tags: []
---

# TCK-20261227-THE-ADVENTURE-RECOVERY-ROUTE-STOPS-BESIDE-ITS-SPOT-AND-DOES-NOT-REST

## Title
The adventure recovery route stops one step from its spot and starts no rest

## Status
OPEN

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
The adventure route's recover family walks to the same place as the recover goal, stops within one step of it and starts no rest there (known limit in divergence 2.319). The recover goal itself now rests awake and ends (divergence 2.320).

## Scope
A body on the adventure recovery route reaches its spot and rests by the same act and the same end lines as the recover goal.

## Out of Scope
Where the route sends a body; healing rates; the recover goal.

## Acceptance Criteria
- A hurt body on the route rests awake at its spot or bed and its project ends at the recover end lines.

## Related Tickets
- TCK-20261213-RECOVER-NEVER-RESTS-AND-NEVER-COMPLETES

## Related Docs
- docs/guidelines/intentional_divergences.md (2.319, 2.320)
- docs/mechanics/04_strategic_cognition.md

## Related Stored Artifacts
- none

## Related Code Areas
- src/ai/goals/adventure_scorer.py
- src/engine/tactical_rest.py

## Assumptions / Open Questions
- Read in source during the recover ticket; not executed.
- `_awake_rest_ends`, the scheduler's wake and `lodging.let_go_of_dropped_rests` tie an awake rest to a current recover project, so a rest held for the adventure route's project would end at once: this ticket must widen that one test (`active_recover_project`).

## Durable state, lifecycle and clocks
No new durable field is expected.

## Problem
The route arrives and nothing happens.

## Approach
Reuse the recover goal's awake rest and end test.

## Revert Path
Revert the one commit; no data migration.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
