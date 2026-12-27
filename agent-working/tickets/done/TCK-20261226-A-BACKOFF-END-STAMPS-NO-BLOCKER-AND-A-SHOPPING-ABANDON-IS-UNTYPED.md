---
status: historical
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261226-A-BACKOFF-END-STAMPS-NO-BLOCKER-AND-A-SHOPPING-ABANDON-IS-UNTYPED
phase: done
date: 2026-12-26
tags: [cognition]
---

# TCK-20261226-A-BACKOFF-END-STAMPS-NO-BLOCKER-AND-A-SHOPPING-ABANDON-IS-UNTYPED

## Title
The rejection-backoff end stamps no blocker, and the shopping abandon is untyped

## Status
DONE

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
- [x] A resolve_blocker ended by the backoff stamps its blocker's `last_project_end_tick` in the same update.
- [x] A shopping project abandoned for its building carries `ended_by` and `ended_tick`.
- [x] test_project_end_sites covers both sites.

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
Built inside TCK-20261227-A-GOAL-NAMES-THE-RECORD-IT-PURSUES (#1460, main 5561bdd4c), step 2; divergence 2.315. No artifacts of its own: the plan is in that ticket.

## Test Summary
`test_rejection_backoff.py` asserts the stamp (blocker, tick 100); `test_domain_8_economy.py` asserts `PLACE_GONE` and the tick; `test_project_end_sites.py` checks that every end site passes a tick and stamps the blocker. All ran in host run q960.

## Files Changed
See TCK-20261227-A-GOAL-NAMES-THE-RECORD-IT-PURSUES.

## Completion Summary
The rejection-backoff end stamps its blocker, and a shopping trip whose shop no longer works ends with `PLACE_GONE` and the tick.
