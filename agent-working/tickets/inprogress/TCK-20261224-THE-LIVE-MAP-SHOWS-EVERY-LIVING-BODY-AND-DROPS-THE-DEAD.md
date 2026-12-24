---
status: active
layer: frontend
authority: P1
audience: agent
ticket_id: TCK-20261224-THE-LIVE-MAP-SHOWS-EVERY-LIVING-BODY-AND-DROPS-THE-DEAD
phase: inprogress
date: 2026-12-24
tags: []
---

# TCK-20261224-THE-LIVE-MAP-SHOWS-EVERY-LIVING-BODY-AND-DROPS-THE-DEAD

## Title
The live map shows every living body from the first message and drops a body that dies

## Status
INPROGRESS

## Tier
standard

## Type
bug

## Priority
P1

## Route
R2

## Estimate
files 6; src 1-150; layers 2

## Request Summary
Child 1 of TCK-20261224-EPIC-WATCHING-THE-WORLD-LIVE-MAP-BODY-INSPECTOR-AND-CHRONICLE. Sites were read on main 99249d9f9 by a survey (inspected, nothing run). Confirm each against a live server first.

## Scope
1. A body that dies in place is in neither `changed` nor `removed` (`src/api/read_model_cache.py`, the delta loop: `entity.combat.alive` is false and nothing is appended), so the client keeps drawing it. Send it as removed, once. `tests/unit/api/test_read_model_cache.py:124` pins today's result: read why before changing it.
2. The first websocket message is a summary the client ignores (`src/api/ws/stream.py:55-61`, `frontend/src/hooks/useSimulation.ts:195-200`), so a body appears only after its first change. Load every living body on connect and on reconnect.

## Out of Scope
- Any change to goal scoring, strategy, cognition, tactical or self-model code, or to the simulation. This is read models and frontend only.
- A new renderer, a new page layout or the HUD design system (parked HUD plan).

## Acceptance Criteria
1. API test: a body killed in place is reported removed exactly once.
2. Frontend test: after connect, the map holds every living body before any delta, and a removed body is gone.
3. Checked once on a running server; say which world.
4. CI green; one independent review.

## Related Tickets
- TCK-20261224-EPIC-WATCHING-THE-WORLD-LIVE-MAP-BODY-INSPECTOR-AND-CHRONICLE
- TCK-20261224-THE-BODY-INSPECTOR-SHOWS-WHY-A-BODY-ACTS-AND-WHAT-IT-BELIEVES

## Related Docs
- docs/plans/systemic_world/roadmap.md (section 12.6, P0)
- docs/core/state.md

## Related Stored Artifacts
None.

## Related Code Areas
src/api/read_model_cache.py, src/api/ws/stream.py, frontend/src/hooks/useSimulation.ts

## Assumptions / Open Questions
- The entity list is a bounded summary, so loading every body may need paging. Reuse the paged route.

## Durable state, lifecycle and clocks
None.

## Problem
The map draws the dead as living and misses bodies that have not changed yet.

## Approach
Fix the delta and the first load.

## Revert Path
Revert the PR.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
