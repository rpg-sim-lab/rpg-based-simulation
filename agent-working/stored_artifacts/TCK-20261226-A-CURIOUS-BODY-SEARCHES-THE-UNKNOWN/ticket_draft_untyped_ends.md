---
status: historical
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261226-A-CURIOUS-BODY-SEARCHES-THE-UNKNOWN
artifact_type: investigation
tags: [cognition]
---

# Ticket draft (for the planner to file; not filed)

# TCK-20261226-A-BACKOFF-END-STAMPS-NO-BLOCKER-AND-A-SHOPPING-ABANDON-IS-UNTYPED

## Title
The rejection-backoff end stamps no blocker, and the shopping abandon is untyped

## Status
OPEN

## Tier
standard

## Type
bug

## Priority
P2

## Route
R2

## Estimate
files 4; src S; layers 1

## Request Summary
Two gaps left beside the typed backoff end (planner ruling, 2026-12-26). Source reads only; nothing run.

## Scope
1. The rejection-backoff end (`ProjectEnd.REJECTED_OUT`) writes `ended_blocker_stamps` in the same update, as divergence 2.214 asks of every typed end of a resolve_blocker.
2. The shopping abandon on a missing or non-functional building (systems/strategic_systems/intelligence.py, about :1222-1235) ends through `end_record` with a typed reason and tick.

## Out of Scope
The backoff limit, the blocker suppression numbers, and any other end site.

## Acceptance Criteria
- [ ] A resolve_blocker ended by the backoff stamps its blocker's `last_project_end_tick` in the same update.
- [ ] A shopping project abandoned for its building carries `ended_by` and `ended_tick`.
- [ ] test_project_end_sites covers both sites.

## Related Tickets
- TCK-20261226-A-CURIOUS-BODY-SEARCHES-THE-UNKNOWN (its PR A adds REJECTED_OUT; do this after it)

## Related Docs
- docs/guidelines/intentional_divergences.md (2.214)

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261226-A-CURIOUS-BODY-SEARCHES-THE-UNKNOWN/plan.md

## Related Code Areas
src/systems/strategic_systems/intelligence.py, src/core/strategic.py

## Assumptions / Open Questions
The shopping reason: the existing `PLACE_GONE` looks right; confirm at planning.

## Durable state, lifecycle and clocks
No new field. `last_project_end_tick`, `ended_by` and `ended_tick` gain writers, so world hashes may move.

## Problem
A blocker can come back sooner after a backoff end than after other ends, and a shopping abandon leaves no record of why or when.

## Approach
Use the existing `end_record` and `ended_blocker_stamps`.

## Revert Path
Revert the pull request; no migration.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
